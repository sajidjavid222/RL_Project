#!/usr/bin/env python3
"""Rehearse an LPS mission for the learned controller in the L2F simulator before flying it.

Runs the SAME mission, safety checks and flight loop as fly_lps.py (lps_common.run_mission). Only the
backend differs: L2F quadrotor physics with a floor, a Python copy of the firmware's learned-controller
logic (keep-alive gating, 25 % motor warm-up, error clipping, policy reset on activation, action clamp)
and the policy compiled into the firmware:
  * --policy raptor (default): RAPTOR, weights identical to ../crazyflie-controller (verify with --check-policy);
  * --policy l2f: the Learning-to-Fly paper policy built into ../crazyflie-controller-l2f, read straight from
    that copy's actor.h (checked against its self-test data on load).
State estimates get LPS-like errors calibrated from your logs (see LpsNoise).

    python3 sim_lps.py                            # hover mission -> runs/<time>_sim_hover/{flight.csv,flight.png}
    python3 sim_lps.py --policy l2f               # the same with the Learning-to-Fly paper policy
    python3 sim_lps.py --mission square --ui      # watch it live: run `ui-server`, open http://localhost:13337
    python3 sim_lps.py --mission figure8          # the demos: rectangle, figure8, helix (see lps_common.py)
    python3 sim_lps.py --noise 2 --mass-scale 1.2 # worse LPS, heavier drone
    python3 sim_lps.py --yaw-error 60             # drone not facing LPS +x when the estimator was reset
    python3 sim_lps.py --sweep                    # robustness table: LPS noise x mass x heading error
    python3 sim_lps.py --check-policy             # python RAPTOR vs firmware actor.h (weights + test sequence)

Needs python3 with l2f + foundation-policy (installed earlier), not the cfclient venv.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import time
from dataclasses import dataclass
from datetime import datetime

import numpy as np

from lps_common import (KEEPALIVE_TIMEOUT_S, MOTOR_WARMUP_S, POS_ERROR_CLIP_M, RUNS_DIR, VEL_ERROR_CLIP_MS,
                        WARMUP_ACTION, Estimate, FlightLog, Geofence, SafetyLimits, SafetyMonitor, add_mission_args,
                        load_anchors, mission_from_args, plot_flight, run_mission, score, tracking_stats, unique_dir,
                        write_meta)

try:
    import l2f
    from l2f import vector1 as V
    from foundation_policy import Raptor
except ImportError:
    sys.exit("l2f / foundation_policy not found - run this with python3 (not the cfclient venv)")

PROJECT = os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir)
FIRMWARE_ACTOR = os.path.join(PROJECT, "crazyflie-controller", "external", "blob", "actor.h")
L2F_FIRMWARE_ACTOR = os.path.join(PROJECT, "crazyflie-controller-l2f", "external", "blob", "actor.h")
HEX_FLOAT = re.compile(r"([-+]?)0[xX]([0-9A-Fa-f]*\.?[0-9A-Fa-f]*)[pP]([-+]?\d+)f?")


def read_checkpoint_arrays(src):
    """Every `memory[]` array of a current-format RLtools checkpoint, reshaped to its declared SHAPE."""
    blocks = re.findall(r"memory\[\] =\s*\{(.*?)\};\s*using SHAPE = [^<]*<unsigned long, ([\d, ]+)>", src, re.S)
    return [np.array([float.fromhex(f"{s}0x{m}p{e}") for s, m, e in HEX_FLOAT.findall(body)], dtype=np.float32)
            .reshape([int(v) for v in shape.split(",")]) for body, shape in blocks]


def mlp_forward(layers, x):
    for weights, biases, act in layers:
        x = x @ weights.T + biases
        if act == "FAST_TANH":  # rl_tools math::fast_tanh
            x = np.clip(x, -3.0, 3.0)
            x = x * (27 + x * x) / (27 + 9 * x * x)
        elif act == "TANH":
            x = np.tanh(x)
        elif act == "RELU":
            x = np.maximum(x, 0)
        elif act != "IDENTITY":
            raise ValueError(f"unsupported activation {act}")
        x = x.astype(np.float32)
    return x


class HistoryMLPPolicy:
    """A dense policy with an N-step action history (Learning to Fly), run the way crazyflie-controller's
    inference executor runs it at its native 100 Hz: the history is newest-first, reset to hover throttle,
    its newest slot is the previous action (the last 4 numbers of the firmware observation)."""
    HOVER_ACTION = 2 * 0.66 - 1  # the executor's reset value (HOVERING_THROTTLE = 0.66)

    def __init__(self, actor_h):
        src = open(actor_h).read()
        if "gru::" in src:
            raise SystemExit(f"{actor_h} is a recurrent policy; use --policy raptor")
        arrays = read_checkpoint_arrays(src)
        acts = re.findall(r"dense::Configuration<TYPE_POLICY, unsigned long, \d+, [^,]*?ActivationFunction::(\w+)", src)
        if len(arrays) != 2 * len(acts) + 2:
            raise SystemExit(f"unexpected checkpoint layout in {actor_h}")
        self.layers = [(arrays[2 * k], arrays[2 * k + 1], a) for k, a in enumerate(acts)]
        self.history = (self.layers[0][0].shape[1] - 18) // 4
        name = re.search(r'char name\[\] = "([^"]*)"', src)
        self.name = name.group(1) if name else os.path.basename(actor_h)
        inputs, outputs = arrays[-2], arrays[-1]  # the firmware's boot self-test data
        self.selftest = float(np.abs(mlp_forward(self.layers, inputs) - outputs).max())
        if self.selftest > 1e-5:
            raise SystemExit(f"{actor_h}: python evaluation does not match its self-test data ({self.selftest:.2e})")
        self.reset()

    def reset(self):
        self.hist = np.full((self.history, 4), self.HOVER_ACTION, dtype=np.float32)

    def evaluate_step(self, obs):
        o = np.asarray(obs, dtype=np.float32)[0]
        self.hist[0] = o[18:22]
        action = mlp_forward(self.layers, np.concatenate([o[:18], self.hist.ravel()])[None])
        self.hist[1:] = self.hist[:-1].copy()
        return action


def load_policy(args):
    if args.policy == "raptor":
        return Raptor()
    policy = HistoryMLPPolicy(args.actor or L2F_FIRMWARE_ACTOR)
    print(f"policy: {policy.name} ({policy.history}-step action history, self-test max |diff| "
          f"{policy.selftest:.1e})")
    return policy


# --------------------------------------------------------------------------- quaternions (w, x, y, z)

def quat_mul(a, b):
    aw, ax, ay, az = a
    bw, bx, by, bz = b
    return np.array([aw * bw - ax * bx - ay * by - az * bz,
                     aw * bx + ax * bw + ay * bz - az * by,
                     aw * by - ax * bz + ay * bw + az * bx,
                     aw * bz + ax * by - ay * bx + az * bw])


def quat_from_rotvec(v):
    angle = float(np.linalg.norm(v))
    if angle < 1e-12:
        return np.array([1.0, 0.0, 0.0, 0.0])
    return np.concatenate([[math.cos(angle / 2)], np.asarray(v) / angle * math.sin(angle / 2)])


def rotation_matrix(q):
    """Row-major rotation matrix, written exactly as the l2f inference executor does it."""
    qw, qx, qy, qz = q
    return np.array([1 - 2 * qy * qy - 2 * qz * qz, 2 * qx * qy - 2 * qw * qz, 2 * qx * qz + 2 * qw * qy,
                     2 * qx * qy + 2 * qw * qz, 1 - 2 * qx * qx - 2 * qz * qz, 2 * qy * qz - 2 * qw * qx,
                     2 * qx * qz - 2 * qw * qy, 2 * qy * qz + 2 * qw * qx, 1 - 2 * qx * qx - 2 * qy * qy])


def rpy_deg(q):
    qw, qx, qy, qz = q
    roll = math.atan2(2 * (qw * qx + qy * qz), 1 - 2 * (qx * qx + qy * qy))
    pitch = math.asin(max(-1.0, min(1.0, 2 * (qw * qy - qz * qx))))
    yaw = math.atan2(2 * (qw * qz + qx * qy), 1 - 2 * (qy * qy + qz * qz))
    return np.degrees([roll, pitch, yaw])


def firmware_observation(pos, q, vel, gyro, target_pos, target_vel, prev_action):
    """The 22-d policy input as rl_tools_controller.c (NORMAL mode) + the l2f executor build it:
    clipped position error, rotation matrix, clipped velocity error, body rates, previous action."""
    return np.concatenate([np.clip(pos - target_pos, -POS_ERROR_CLIP_M, POS_ERROR_CLIP_M),
                           rotation_matrix(q),
                           np.clip(vel - target_vel, -VEL_ERROR_CLIP_MS, VEL_ERROR_CLIP_MS),
                           gyro, prev_action])


# --------------------------------------------------------------------------- LPS estimate errors

@dataclass
class LpsNoise:
    """Errors of the onboard Kalman estimate when it is fed by LPS, applied to the true sim state.

    Calibrated from ~/crazyflie/flight_data_full*.csv (TWR, 8 anchors): raw ranges scatter 0.10-0.19 m
    around the onboard estimate with per-anchor biases of -0.02..-0.19 m, while the estimate itself
    moves only ~1.2 cm (x, y) / 2 cm (z) between 10 Hz samples in hover. So: small white noise on top
    of a slowly wandering bias of a few cm. `scale` multiplies every random term.
    """
    scale: float = 1.0
    pos_white: tuple = (0.008, 0.008, 0.014)  # m
    pos_bias: tuple = (0.04, 0.04, 0.05)      # m, Ornstein-Uhlenbeck std ...
    pos_bias_tau: float = 5.0                 # ... and correlation time [s]
    vel_white: float = 0.03                   # m/s
    vel_bias: float = 0.02                    # m/s (OU)
    vel_bias_tau: float = 0.5                 # s
    att_white_deg: float = 0.3
    gyro_white: float = 0.01                  # rad/s
    yaw_error_deg: float = 0.0                # constant heading error, not scaled (worst case: never corrected)


class NoiseState:
    def __init__(self, cfg, rng):
        self.cfg, self.rng = cfg, rng
        self.pos_b = rng.normal(size=3) * np.array(cfg.pos_bias) * cfg.scale
        self.vel_b = rng.normal(size=3) * cfg.vel_bias * cfg.scale

    def _ou(self, b, sigma, tau, dt):
        a = math.exp(-dt / tau)
        return b * a + np.asarray(sigma) * math.sqrt(1 - a * a) * self.rng.normal(size=3)

    def measure(self, pos, vel, q, omega, dt):
        c, s, r = self.cfg, self.cfg.scale, self.rng
        self.pos_b = self._ou(self.pos_b, np.array(c.pos_bias) * s, c.pos_bias_tau, dt)
        self.vel_b = self._ou(self.vel_b, c.vel_bias * s, c.vel_bias_tau, dt)
        pos_m = pos + self.pos_b + r.normal(size=3) * np.array(c.pos_white) * s
        vel_m = vel + self.vel_b + r.normal(size=3) * c.vel_white * s
        att_err = r.normal(size=3) * math.radians(c.att_white_deg) * s
        att_err[2] += math.radians(c.yaw_error_deg)
        q_m = quat_mul(quat_from_rotvec(att_err), q)  # error applied in the world frame
        gyro_m = omega + r.normal(size=3) * c.gyro_white * s
        return pos_m, vel_m, q_m, gyro_m


# --------------------------------------------------------------------------- simulated Crazyflie

class UiStream:
    """Streams the sim to ui-server, shifted so the take-off point is at the origin of the view."""

    def __init__(self, sim, offset_xy, url="ws://localhost:13337/backend"):
        from contextlib import ExitStack
        from websockets.sync.client import connect
        self.sim, self.offset = sim, offset_xy
        self.ui = l2f.UI()
        self._stack = ExitStack()
        try:
            self.ws = self._stack.enter_context(connect(url))
        except OSError:
            sys.exit(f"cannot reach ui-server at {url} - start it with `ui-server` first")
        self.ui.ns = json.loads(self.ws.recv())["data"]["namespace"]
        self.ws.send(V.set_ui_message(sim.dev, sim.env, self.ui))  # latched by l2f already
        params = json.loads(V.set_parameters_message(sim.dev, sim.env, sim.params, self.ui))
        params["latch"] = True  # ui-server replays latched messages to pages opened (or refreshed) later
        self.ws.send(json.dumps(params))
        self.view = V.VectorState()
        self.k = 0

    def send(self, motors):
        self.k += 1
        if self.k % 2:
            return
        self.view.assign(self.sim.state)
        s = self.view.states[0]
        s.position = [s.position[0] - self.offset[0], s.position[1] - self.offset[1], s.position[2]]
        self.ws.send(V.set_state_action_message(self.sim.dev, self.sim.env, self.sim.params, self.ui,
                                                self.view, motors[None].astype(np.float32)))

    def close(self):
        self._stack.close()


class SimBackend:
    """run_mission() backend: L2F physics + the firmware's learned-controller logic + RAPTOR."""
    extra_fields = ["m1", "m2", "m3", "m4", "sm", "true_x", "true_y", "true_z", "true_roll", "true_pitch", "true_yaw"]
    DT = 0.01  # L2F integration step = the policy's native 100 Hz

    def __init__(self, policy, start_xy, noise, seed=0, mass_scale=1.0, ui=False, realtime=False):
        self.dev = l2f.Device()
        self.env, self.params = V.VectorEnvironment(), V.VectorParameters()
        self.state, self.next_state, self.rng = V.VectorState(), V.VectorState(), V.VectorRng()
        V.initialize_environment(self.dev, self.env)
        V.initialize_rng(self.dev, self.rng, seed)
        V.sample_initial_parameters(self.dev, self.env, self.params, self.rng)  # nominal Crazyflie 2.1
        if mass_scale != 1.0:
            p = self.params.parameters[0]
            j = json.loads(l2f.parameters_to_json(self.dev, self.env.environments[0], p))
            j["dynamics"]["mass"] *= mass_scale
            l2f.parameters_from_json(self.dev, self.env.environments[0], json.dumps(j), p)
            self.params.parameters = [p]
        V.initial_state(self.dev, self.env, self.params, self.state)
        yaw0 = -math.radians(noise.yaw_error_deg)  # physically turned, while the estimator believes yaw = 0
        s = self.state.states[0]
        s.position = [start_xy[0], start_xy[1], 0.0]
        s.orientation = [math.cos(yaw0 / 2), 0.0, 0.0, math.sin(yaw0 / 2)]
        s.linear_velocity = [0.0, 0.0, 0.0]
        s.angular_velocity = [0.0, 0.0, 0.0]
        s.rpm = [0.0, 0.0, 0.0, 0.0]
        self.noise = NoiseState(noise, np.random.default_rng(seed))
        self.policy = policy
        self.policy.reset()
        self.t = 0.0
        # learned-controller state, as in rl_tools_controller.c
        self.last_keepalive = -math.inf
        self.warmup_start = 0.0
        self.prev_pre = self.prev_active = False
        self.target_pos = np.array([start_xy[0], start_xy[1], 0.0])
        self.target_vel = np.zeros(3)
        self.prev_action = np.zeros(4)
        self.motors = np.full(4, -1.0)
        self.active = False
        # outcome bookkeeping (ground truth)
        self.max_impact = 0.0
        self.max_tilt = 0.0
        self.ui = UiStream(self, start_xy) if ui else None
        self.realtime = realtime
        self.wall0 = time.monotonic()
        self._measure()

    # ---- backend interface used by run_mission
    def now(self):
        return self.t

    def wait_until(self, t):
        while self.t + 1e-9 < t:
            self._step()
            if self.realtime:
                time.sleep(max(0.0, self.wall0 + self.t - time.monotonic()))

    def estimate(self):
        return self.est

    def send(self, pos, vel, acc=None, phase=None):  # full-state setpoint + keep-alive (the policy ignores acc)
        self.target_pos = np.asarray(pos, dtype=float)
        self.target_vel = np.asarray(vel, dtype=float)
        self.last_keepalive = self.t

    def release(self, kill=False):  # keep-alives stop; the controller cuts the motors 200 ms later
        pass

    def extra(self):
        pos, rpy = self.true
        return {"m1": self.motors[0], "m2": self.motors[1], "m3": self.motors[2], "m4": self.motors[3],
                "sm": float(self.active), "true_x": pos[0], "true_y": pos[1], "true_z": pos[2],
                "true_roll": rpy[0], "true_pitch": rpy[1], "true_yaw": rpy[2]}

    # ---- simulation
    def coast(self, seconds):
        self.wait_until(self.t + seconds)

    def _measure(self):
        s = self.state.states[0]
        pos, q = np.array(s.position), np.array(s.orientation)
        self.meas = self.noise.measure(pos, np.array(s.linear_velocity), q, np.array(s.angular_velocity), self.DT)
        pos_m, vel_m, q_m, _ = self.meas
        self.est = Estimate(self.t, pos_m, vel_m, rpy_deg(q_m))
        rpy = rpy_deg(q)
        self.true = (pos, rpy)
        self.max_tilt = max(self.max_tilt, abs(rpy[0]), abs(rpy[1]))

    def _step(self):
        # learned-controller logic (NORMAL mode, keep-alive trigger), evaluated at the native 100 Hz
        pre = self.t - self.last_keepalive < KEEPALIVE_TIMEOUT_S
        if pre and not self.prev_pre:
            self.warmup_start = self.t
        active = pre and self.t - self.warmup_start > MOTOR_WARMUP_S
        if active and not self.prev_active:
            self.policy.reset()  # rl_tools_inference_applications_l2f_reset()
        self.prev_pre, self.prev_active, self.active = pre, active, active
        pos_m, vel_m, q_m, gyro_m = self.meas
        obs = firmware_observation(pos_m, q_m, vel_m, gyro_m, self.target_pos, self.target_vel, self.prev_action)
        action = np.clip(self.policy.evaluate_step(obs[None])[0], -1.0, 1.0)  # the executor clamps to [-1, 1]
        self.prev_action = action  # the policy also runs while the motors are off, as on the drone
        self.motors = action if active else np.full(4, WARMUP_ACTION if pre else -1.0)

        V.step(self.dev, self.env, self.params, self.state, self.motors[None].astype(np.float32),
               self.next_state, self.rng)
        self.state.assign(self.next_state)
        self._floor()
        self.t += self.DT
        self._measure()
        if self.ui:
            self.ui.send(self.motors)

    def _floor(self):
        """L2F has no ground: stop the drone at z = 0, level and at rest."""
        s = self.state.states[0]
        if s.position[2] >= 0.0:
            return
        self.max_impact = max(self.max_impact, -float(s.linear_velocity[2]))
        yaw = math.radians(rpy_deg(s.orientation)[2])
        s.position = [s.position[0], s.position[1], 0.0]
        s.linear_velocity = [0.0, 0.0, 0.0]
        s.angular_velocity = [0.0, 0.0, 0.0]
        s.orientation = [math.cos(yaw / 2), 0.0, 0.0, math.sin(yaw / 2)]


# --------------------------------------------------------------------------- runs

def simulate(args, policy, noise_scale, mass_scale, yaw_error, seed, csv_path=None, ui=False):
    anchors = load_anchors(args.anchors)
    fence = Geofence.from_anchors(anchors, args.margin, args.z_max)
    be = SimBackend(policy, args.start, LpsNoise(scale=noise_scale, yaw_error_deg=yaw_error), seed, mass_scale,
                    ui=ui, realtime=ui)
    fence.measure_from_floor(float(be.estimate().pos[2]))  # as fly_lps.py does
    mission = mission_from_args(args, be.estimate().pos)  # take off from the estimated position, like fly_lps.py
    outside = mission.outside(fence)
    if outside:
        raise SystemExit(f"mission leaves the geofence ({fence}) at {np.round(outside[0], 2)}")
    log = FlightLog(csv_path, be.extra_fields)
    # Every check acts here, unlike in real flights since 2026-10-30 (SafetyLimits.report_only): a simulated run that
    # would have landed or been cut must count as one, or the robustness sweep cannot tell survival from failure
    limits = SafetyLimits(max_error=args.max_error, report_only=frozenset())
    result = run_mission(be, mission, SafetyMonitor(fence, limits), log, quiet=not ui)
    be.coast(1.5)  # keep-alive timeout cuts the motors; let the drone come to rest
    log.close()
    if be.ui:
        be.ui.close()
    cols = log.columns()
    flying = tuple(p for p in set(cols["phase"]) if p not in ("spinup", "settle"))
    hover_rms, _ = tracking_stats(cols, "true", ("hover",))
    _, max_err = tracking_stats(cols, "true", flying)
    est_rms, _ = tracking_stats(cols, "est", ("hover",))
    ok = result == "completed" and be.max_tilt < 60 and be.max_impact < 2.0  # 2 m/s ~ a 20 cm drop
    return dict(ok=ok, result=result, hover_rms=hover_rms, est_hover_rms=est_rms, max_err=max_err,
                impact=be.max_impact, tilt=be.max_tilt, cols=cols, mission=mission, fence=fence, anchors=anchors,
                score_true=score(cols, mission.scored, "true"), score_est=score(cols, mission.scored, "est"))


def single(args, policy):
    tag = f"{datetime.now():%Y%m%d-%H%M%S}_sim_{args.mission}" + ("_l2f" if args.policy == "l2f" else "")
    for name, value, default in (("noise", args.noise, 1.0), ("mass", args.mass_scale, 1.0), ("yaw", args.yaw_error, 0.0)):
        if value != default:
            tag += f"_{name}{value:g}"
    out = unique_dir(os.path.join(RUNS_DIR, tag))
    csv_path = os.path.join(out, "flight.csv")
    if args.ui:
        print("streaming to ui-server at http://localhost:13337 (real time)")
    r = simulate(args, policy, args.noise, args.mass_scale, args.yaw_error, args.seed, csv_path, ui=args.ui)
    print(f"mission '{args.mission}' from ({args.start[0]:.2f}, {args.start[1]:.2f}), geofence {r['fence']}")
    print(r["mission"].describe())
    print(f"\nresult: {r['result']}  ->  {'OK' if r['ok'] else 'FAILED'}")
    st, se = r["score_true"], r["score_est"]
    print(f"  tracking error on {', '.join(r['mission'].scored) if len(r['mission'].scored) < 3 else 'the path'}"
          f" (true vs setpoint): RMS {100 * st['rms']:.1f} cm (horizontal {100 * st['rms_xy']:.1f},"
          f" vertical {100 * st['rms_z']:.1f}), max {100 * st['max']:.1f} cm"
          f"   (what the LPS estimate shows: RMS {100 * se['rms']:.1f} cm)")
    print(f"  worst error in flight: {100 * r['max_err']:.1f} cm   max tilt {r['tilt']:.1f} deg"
          f"   touchdown {r['impact']:.2f} m/s")
    title = (f"SIM {r['mission'].name} ({'Learning to Fly' if args.policy == 'l2f' else 'RAPTOR'}) | LPS noise "
             f"x{args.noise:g}, mass x{args.mass_scale:g}, heading error {args.yaw_error:g} deg | {r['result']}")
    plot_flight(r["cols"], os.path.join(out, "flight.png"), r["anchors"], r["fence"], title)
    m = r["mission"]
    write_meta(out, source="sim", mission=args.mission, mission_name=m.name, scored=list(m.scored),
               controller=args.policy, firmware="sim", result=r["result"], start=[float(v) for v in args.start],
               date=datetime.now().isoformat(timespec="seconds"), score=se, score_true=st, noise=args.noise,
               mass_scale=args.mass_scale, yaw_error=args.yaw_error, seed=args.seed, max_error=args.max_error)
    print(f"  log + plot: {out}/")
    return 0 if r["ok"] else 1


def failure(r):
    if r["result"] != "completed":
        return re.split(r"\d", r["result"])[0].rstrip(": ")  # e.g. 'landed early', 'motors cut: tilted'
    return "hard touchdown" if r["impact"] >= 2.0 else "tumbled"


def sweep(args, policy):
    configs = [(n, m, 0.0) for n in (0.0, 1.0, 2.0) for m in (1.0, 1.1, 1.2)]
    configs += [(1.0, 1.1, y) for y in (15.0, 30.0, 60.0, 90.0)]
    print(f"{'Learning to Fly' if args.policy == 'l2f' else 'RAPTOR'} policy, mission '{args.mission}', "
          f"{args.seeds} seeds per row; errors are true position vs setpoint\n")
    print(" LPS noise  mass   heading err |  ok  | hover RMS (median) | worst error | worst touchdown | failures")
    rows = []
    for noise, mass, yaw in configs:
        rs = [simulate(args, policy, noise, mass, yaw, seed) for seed in range(args.seeds)]
        fails = sorted({failure(r) for r in rs if not r["ok"]})
        hover = [r["hover_rms"] for r in rs if math.isfinite(r["hover_rms"])]
        hover = f"{100 * np.median(hover):5.1f} cm" if hover else "  never"
        print(f"   x{noise:<4g}   x{mass:<4g}   {yaw:5.0f} deg   | {sum(r['ok'] for r in rs)}/{len(rs)}  |"
              f"      {hover}     |  {100 * max(r['max_err'] for r in rs):6.1f} cm  |"
              f"    {max(r['impact'] for r in rs):4.2f} m/s     | {', '.join(fails) or '-'}")
        rows += [dict(noise=noise, mass=mass, yaw_error=yaw, seed=i, ok=r["ok"], result=r["result"],
                      hover_rms=r["hover_rms"], max_err=r["max_err"], impact=r["impact"], tilt=r["tilt"])
                 for i, r in enumerate(rs)]
    os.makedirs(RUNS_DIR, exist_ok=True)
    path = os.path.join(RUNS_DIR, f"{datetime.now():%Y%m%d-%H%M%S}_sweep_{args.mission}"
                                  f"{'_l2f' if args.policy == 'l2f' else ''}.csv")
    with open(path, "w") as f:
        f.write(",".join(rows[0]) + "\n")
        for r in rows:
            f.write(",".join(str(v) for v in r.values()) + "\n")
    print(f"\nper-run results: {path}")
    return 0


def check_policy(actor_h):
    """Is the Python RAPTOR the policy compiled into the firmware? Compares the weights, then runs the
    firmware checkpoint's own test sequence (500 steps x 2 sequences) through the Python implementation."""
    src = open(actor_h).read()
    arrays = read_checkpoint_arrays(src)
    name = re.search(r'char name\[\] = "([^"]*)"', src)
    print(f"firmware checkpoint: {name.group(1) if name else '?'}  ({actor_h})")
    policy = Raptor()
    if len(arrays) != 11 or len(policy.layers) != 3:
        print("actor.h is not the RAPTOR dense-GRU-dense layout - cannot compare (custom policy?)")
        return 1
    dense0, gru, dense1 = policy.layers
    ours = {"dense0.weights": dense0.weights, "dense0.biases": dense0.biases,
            "gru.weights_input": gru.weights_input, "gru.weights_hidden": gru.weights_hidden,
            "gru.biases_input": gru.biases_input, "gru.biases_hidden": gru.biases_hidden,
            "gru.initial_hidden_state": gru.initial_hidden_state,
            "dense1.weights": dense1.weights, "dense1.biases": dense1.biases}
    ok = True
    for (key, py), fw in zip(ours.items(), arrays[:9]):
        diff = float(np.abs(fw.ravel() - py.ravel()).max()) if fw.size == py.size else math.inf
        ok &= diff == 0.0
        print(f"  {key:26s} {fw.size:5d} values  max|firmware - python| = {diff:g}")
    x, y = arrays[9], arrays[10]
    policy.reset()
    out = np.stack([policy.evaluate_step(x[t]) for t in range(x.shape[0])])
    diff = float(np.abs(out - y).max())
    ok &= diff < 1e-5
    print(f"  test sequence {x.shape} -> {y.shape}: max|firmware reference - python| = {diff:.2e}")
    print("MATCH: the simulator flies the firmware's policy" if ok else "MISMATCH")
    return 0 if ok else 1


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_mission_args(p)
    g = p.add_argument_group("simulation")
    g.add_argument("--start", type=float, nargs=2, default=[2.70, 3.36], metavar=("X", "Y"),
                   help="true take-off point in the LPS frame (default: the take-off mark used for the comparison)")
    g.add_argument("--noise", type=float, default=1.0, help="LPS estimate error scale (0 = perfect state)")
    g.add_argument("--mass-scale", type=float, default=1.0, help="mass relative to the nominal 30.6 g")
    g.add_argument("--yaw-error", type=float, default=0.0, help="heading error at estimator reset [deg]")
    g.add_argument("--seed", type=int, default=0)
    g.add_argument("--max-error", type=float, default=SafetyLimits.max_error,
                   help="land when this far from the setpoint [m], as in fly_lps.py")
    g.add_argument("--ui", action="store_true", help="stream to ui-server in real time")
    g.add_argument("--sweep", action="store_true", help="robustness sweep instead of a single run")
    g.add_argument("--seeds", type=int, default=4, help="seeds per configuration in --sweep")
    g.add_argument("--policy", choices=["raptor", "l2f"], default="raptor",
                   help="raptor: ../crazyflie-controller; l2f: the Learning-to-Fly build in ../crazyflie-controller-l2f")
    g.add_argument("--actor", metavar="ACTOR_H", help="with --policy l2f: a different converted actor.h")
    g.add_argument("--check-policy", nargs="?", const=FIRMWARE_ACTOR, metavar="ACTOR_H",
                   help="compare the Python RAPTOR with the firmware's actor.h and exit")
    args = p.parse_args()

    if args.check_policy:
        return check_policy(args.check_policy)
    policy = load_policy(args)
    return sweep(args, policy) if args.sweep else single(args, policy)


if __name__ == "__main__":
    sys.exit(main())
