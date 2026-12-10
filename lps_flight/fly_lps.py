#!/usr/bin/env python3
"""Fly a mission on a Crazyflie 2.1 with the Loco Positioning deck: a learned policy (RAPTOR or the
Learning-to-Fly paper policy) on the rl-tools firmware, or a classic controller on the stock firmware, on
exactly the same streamed reference, so they can be compared afterwards (compare_flights.py).

Needs cflib, so run it with the cfclient venv:

    PY=~/crazyflie/cfclient_venv/bin/python3
    $PY fly_lps.py --dry-run                              # checks + live position; never sends a motor command
    $PY fly_lps.py --policy raptor                        # RAPTOR image: take off, hover 0.5 m for 5 s, land
    $PY fly_lps.py --policy raptor --mission figure8      # the figure-eight demo with RAPTOR
    $PY fly_lps.py --controller pid --mission figure8     # stock image: the same reference, PID baseline

Missions (same flags in sim_lps.py): hover, square, waypoints; the stock-firmware demos in ../crazyflie/demo:
rectangle (lps_positions.py), figure8 (eight_figure_sajid.py), helix (helix_figure_sajid.py); and lissajous,
the papers' figure-eight. Rehearse a learned policy first:  python3 sim_lps.py <same mission flags>

Firmware images (cfloader flash <image> stm32-fw -w radio://0/80/2M/E7E7E7E7E7):
  stock    ~/crazyflie/crazyflie-firmware/build/cf2.bin   --controller pid | mellinger | indi | brescianini
  RAPTOR   ../crazyflie-controller/build/cf2.bin          --policy raptor
  RAPTOR retrained for this drone (../raptor_retrain)
           ../crazyflie-controller-raptor-cf/build/cf2.bin  --policy raptor-cf34
  L2F      ../crazyflie-controller-l2f/build/cf2.bin      --policy l2f
  L2F TD3  ../crazyflie-controller-l2f-td3/build/cf2.bin  --policy l2f-td3  (retrained in ashu_l2f; its trainer
           marked it NOT FOR FLIGHT because its motor commands chatter)
The RAPTOR and L2F images built on 2026-10-28 (evening) survive a failing Loco deck: a received frame with an
impossible length is dropped instead of overflowing the receive buffer (a hard fault in flight); the deck task handles
at most 4 interrupts before pausing 5 ms, so a chip stuck raising its interrupt line cannot starve the radio task (an
assert in radiolink.c); a full radio receive queue drops the packet instead of asserting; the deck's interrupt pin has a
pull-down; and the chip is checked every 0.3 s and configured again when it has lost its configuration. Log counters
loco.reconfigs / badFrames / irqBackoff and radio.rxDropped are summed up after each flight. The images flown before
are kept next to build/ as cf2_raptor_20261008_flashed.bin and cf2_l2f_100hz_20261015_flashed.bin (with .elf files
to decode a crash report). The images built on 2026-10-30 also keep garbage out of the estimator in TWR: an impossible
distance, a distance far from the median of that anchor's recent ones, or an anchor position that is impossible or has
moved (twr.implausible / medianRej / badAnchorPos); and a full queue or a checksum error between the radio chip and the
main processor drops that packet instead of asserting, which would cut the motors (bitcraze/crazyflie-firmware#1690,
backported; syslink.rxDropped / chksumErr). The 2026-10-29 images are kept as cf2_raptor_v4_20261029.bin and
cf2_l2f_v4_20261029.bin.
The drone cannot be asked which policy image it carries, so --policy names it; it labels the run. Each image names its
policy in its start-up messages, which the drone sends only to the first program that connects after it is switched on
or flashed: run this script first, and the pre-flight check refuses a --policy that does not match the image.
The rl-tools images contain the classic controllers too: --controller pid on them flies the firmware's PID
through the learned controller's pipeline (rlt.orig), without reflashing.

How the learned controller is driven (rl_tools_controller.c, NORMAL mode):
  * The motors run only while "learned controller" keep-alive packets arrive (CRTP port 7, channel 1,
    payload 0x01); 200 ms without one -> motors off. That timeout is the ONLY way the motors stop:
    the rl-tools firmware fork disables the Crazyflie supervisor (no arming, no tumble/crash
    detection, the emergency-stop packet does nothing). So this script runs its own checks, and
    every problem lands the drone (the user's choice, 2026-11-04): LPS lost (position uncertainty
    > 15 cm), 1.5 m from the setpoint (--max-error), 0.3 m outside the geofence, battery below
    3.0 V for 1 s, Ctrl-C; no state estimate for 1 s, or an invalid one, lands blind (a descent
    streamed from the last known position). The motors are cut only where a landing cannot work:
    upside down (tilt > 90 deg), lying tilted on the floor after a crash, still 2 m from the
    landing path (or an estimate that jumped metres at once), a second Ctrl-C. A lost radio link
    stops them too: no script can land a drone it cannot reach, so the firmware cuts. A battery
    below --min-vbat (4.0 V) at rest refuses the take-off. The checks: SafetyLimits in
    lps_common.py; the pre-flight summary lists them.
  * The target comes from ordinary full-state setpoints (position + velocity) streamed alongside.
  * When keep-alives start, the motors idle at 25 % for 0.5 s, then the policy takes over.
On the stock firmware the same setpoints drive the selected controller and no keep-alives are sent. The
motors stay off until take-off; a safety cut is a stop setpoint plus an emergency stop (restart the drone
afterwards), and the firmware's own supervisor also catches tumbling. The stock PID ignores the velocity in
the setpoints (as it did in your demos); Mellinger also uses the velocity and the acceleration.

Anchors: the pre-flight check compares the anchors the drone is ranging with, and the positions it received
from them, with the anchor file (default ../new_lps_anchors.yaml, which sets the geofence and the plots), and
refuses to fly on any difference, so every run of a comparison uses the same anchors.

Before flying:
  1. Flash the image you want (see above); fly all missions with one image before switching.
  2. Drone on the floor inside the anchor volume with its FRONT POINTING ALONG LPS +x: the policies hold
     yaw 0 and the Kalman filter assumes yaw 0 at reset. In simulation a 60 deg error makes RAPTOR spiral.
  3. Charged battery, area clear, cfclient closed (it would compete for the radio), finger on Ctrl-C.
"""
from __future__ import annotations

import argparse
import math
import os
import signal
import struct
import sys
import threading
import time
from datetime import datetime

import numpy as np

from lps_common import (RUNS_DIR, Estimate, FlightLog, Geofence, SafetyLimits, SafetyMonitor, add_mission_args,
                        load_anchor_table, mission_from_args, plot_flight, position_std, run_mission, score,
                        unique_dir, write_meta)

try:
    import cflib.crtp
    from cflib.crazyflie import Crazyflie
    from cflib.crazyflie.log import LogConfig
    from cflib.crazyflie.mem import MemoryElement
    from cflib.crazyflie.syncCrazyflie import SyncCrazyflie
    from cflib.crtp.crtpstack import CRTPPacket, CRTPPort
except ImportError:
    sys.exit("cflib not found - run this with the cfclient venv: ~/crazyflie/cfclient_venv/bin/python3 fly_lps.py")

META_COMMAND_CHANNEL = 1      # crtp_commander.c
META_LEARNED_CONTROLLER = 1   # metaLearnedController -> rl_tools_controller_packet_received()
CONTROLLER_OOT = 6            # ControllerTypeOot in the fork's controller.h
ESTIMATOR_KALMAN = 2
LPS_MODES = {0: "auto", 1: "TWR", 2: "TDoA2", 3: "TDoA3"}
LPS_TWR = 1

# --controller -> rlt.orig on the rl-tools images (0 = the learned policy), and stabilizer.controller on the
# stock firmware (ControllerType: 1 PID, 2 Mellinger, 3 INDI, 4 Brescianini)
CONTROLLERS = {"policy": 0, "pid": 1, "mellinger": 2, "indi": 3, "brescianini": 4}

# Learned-controller parameters for streamed-setpoint flight (see rl_tools_controller.c)
RLT_PARAMS = {
    "rlt.wn": 0,             # NORMAL mode: the target is the streamed setpoint
    "rlt.trigger": 0,        # motors gated by the learned-controller keep-alive packet
    "rlt.gate": 1,           # without keep-alives: motors off (not the PID fallback)
    "rlt.smo": 0,            # no motor override
    "rlt.orig": 0,           # 0: fly the learned policy; 1-4: a classic controller (set from --controller)
    "rlt.ht": 0,             # hand-test mode off
    "rlt.motor_warmup": 1,   # 0.5 s at 25 % before the policy takes over
    "rlt.motor_div": 1.0,    # full motor authority
    "rlt.pdlp": 0.5,         # position error clip [m]
    "rlt.vdlp": 2.0,         # velocity error clip [m/s]
    "rlt.vcmdm": 1.0,
    "rlt.vcmdp": 0.0,
}

# What each rl-tools image prints when it starts ("Checkpoint: <name>", rl_tools_controller.c): the policy it carries
# (the names are in each copy's external/blob/actor.h)
CHECKPOINTS = {
    "raptor": "logs/2025-04-19_16-16-17",
    "raptor-cf34": "logs/raptor-cf34-20261106",
    "l2f": "l2f-paper/2023_10_25_15_52_51_d+o+a+r+h+c+f+w+e-_001_actor_000000003000000",
    "l2f-td3": "ashu-td3-NOT-FOR-FLIGHT/no-hash_l2f_stock_td3_h32_r2_c1_pen100_default_default_0001_steps_000000001200000",
}

# Drone console lines worth showing (lower case): test failures, warnings, asserts ("Assert failed at <file>:<line>"),
# hard faults, watchdog resets, the Loco deck driver's messages
CONSOLE_PROBLEM_KEYS = ("fail", "warning", "assert", "watchdog", "hardfault", "dwm:", "out of bounds")

# supervisor.info bits worth showing (stock firmware; the rl-tools fork never updates them)
SUPERVISOR_BITS = {0x0002: "armed", 0x0008: "can fly", 0x0020: "TUMBLED", 0x0040: "LOCKED", 0x0080: "CRASHED"}


class CrazyflieBackend:
    """run_mission() backend for a real Crazyflie; estimates arrive through cflib log callbacks."""

    def __init__(self, cf, log_names, stock):
        self.cf = cf
        self.stock = stock
        self.log_names = log_names
        self._lock = threading.Lock()
        self._est = None
        self._att = (np.full(3, math.nan), math.nan)
        self._extra = {}
        self._keepalive = CRTPPacket()
        self._keepalive.set_header(CRTPPort.COMMANDER_GENERIC, META_COMMAND_CHANNEL)
        self._keepalive.data = struct.pack("<B", META_LEARNED_CONTROLLER)
        self.extra_fields = ["varPX", "varPY", "varPZ", "m1", "m2", "m3", "m4", "ctrl_tx", "ctrl_ty", "ctrl_tz",
                             "sup" if stock else "sm", "link_q", "ack_age", "down_pps", "lps_rx", "lps_est", "deck_spi", "deck_reconfigs",
                             "deck_bad_frames", "deck_irq_backoff", "radio_rx_dropped", "twr_implausible",
                             "twr_median_rej", "twr_bad_anchor_pos", "syslink_rx_dropped", "syslink_checksum_errors"]
        self._configs = []
        # Radio health, to tell a lost radio link from a Crazyflie that stopped sending: cflib's link quality (% of
        # packets acknowledged without retries, over the last 100), when the last acknowledgement arrived, and how
        # many acknowledgements per second carried data from the drone (counted by cflib's radio thread, so it also
        # tells a silent drone from data that reached the radio but not this script)
        self._ack = (math.nan, None)
        self._down = [math.nan, math.nan]  # acknowledgements per second, fraction of them carrying data
        self.link_lost = None
        if hasattr(cf, "link_statistics"):
            cf.link_statistics.link_quality_updated.add_callback(self._on_ack)
            if hasattr(cf.link_statistics, "downlink_congestion_updated"):
                cf.link_statistics.downlink_rate_updated.add_callback(self._on_down_rate)
                cf.link_statistics.downlink_congestion_updated.add_callback(self._on_down_data)
        if hasattr(cf, "connection_lost"):
            cf.connection_lost.add_callback(self._on_link_lost)

    # ---- logging
    def _add(self, conf, name, fetch_as):
        if name in self.log_names:  # firmware versions differ; a missing variable would fail the whole block
            conf.add_variable(name, fetch_as)

    def start_logging(self):
        state = LogConfig("lpsState", period_in_ms=20)
        for v in ("x", "y", "z", "vx", "vy", "vz"):
            state.add_variable(f"stateEstimate.{v}", "float")
        att = LogConfig("lpsAtt", period_in_ms=20)
        for v in ("roll", "pitch", "yaw"):
            att.add_variable(f"stabilizer.{v}", "float")
        att.add_variable("pm.vbat", "FP16")
        slow = LogConfig("lpsSlow", period_in_ms=100)
        for v in ("varPX", "varPY", "varPZ"):
            slow.add_variable(f"kalman.{v}", "float")
        self._add(slow, "loco.mode", "uint8_t")  # the LPS mode actually running (the loco.mode param may be auto)
        if self.stock:  # motor PWM, supervisor state, the setpoint the controller received
            for i in range(1, 5):
                self._add(att, f"motor.m{i}", "uint16_t")
            self._add(att, "supervisor.info", "uint16_t")
            for v in ("x", "y", "z"):
                self._add(slow, f"ctrltarget.{v}", "float")
        else:  # motor commands, gate state, the learned controller's own target
            for i in range(1, 5):
                self._add(att, f"rltm.m{i}", "FP16")
            self._add(att, "rltrp.sm", "uint8_t")
            for v in ("x", "y", "z"):
                self._add(slow, f"rlttp.{v}", "float")
        # Loco deck health, per second: anchor packets received, TDoA measurements passed to the estimator, SPI reads
        # (ranging.state would list the anchors heard, but the TDoA2 tag never updates it: it always reads 0)
        diag = LogConfig("lpsDiag", period_in_ms=100)
        self._add(diag, "tdoaEngine.stRx", "float")
        self._add(diag, "tdoaEngine.stEst", "float")
        self._add(diag, "loco.spiRe", "float")
        # In TWR the TDoA engine is idle and those two read 0. The TWR tag counts instead, per anchor, the rangings it
        # tried in the last second and the % that succeeded: the rangings that succeeded stand in for lps_rx
        twr = LogConfig("lpsTwr", period_in_ms=500)
        for i in range(8):
            self._add(twr, f"twr.rangingPerSec{i}", "uint8_t")
            self._add(twr, f"twr.rangingSuccessRate{i}", "uint8_t")
        # Counters of the 2026-10-28 firmware, cumulative since start-up: deck chip re-configurations, received frames
        # dropped for an impossible length, deck-task pauses (stuck interrupt line or a flood), radio packets dropped
        counters = LogConfig("lpsCount", period_in_ms=500)
        for name in ("loco.reconfigs", "loco.badFrames", "loco.irqBackoff"):
            self._add(counters, name, "uint32_t")
        self._add(counters, "radio.rxDropped", "uint16_t")
        # ... and of the 2026-10-30 firmware: TWR distances and anchor positions kept from the estimator as garbage, and
        # packets from the radio chip dropped instead of asserting (one more would not fit the block above: 26 bytes)
        counters2 = LogConfig("lpsCount2", period_in_ms=500)
        for name in ("twr.implausible", "twr.medianRej", "twr.badAnchorPos", "syslink.rxDropped", "syslink.chksumErr"):
            self._add(counters2, name, "uint32_t")
        blocks = [(state, self._on_state), (att, self._on_att), (slow, self._on_slow)]
        if diag.variables:
            blocks.append((diag, self._on_diag))
        if twr.variables:
            blocks.append((twr, self._on_twr))
        if counters.variables:
            blocks.append((counters, self._on_counters))
        if counters2.variables:
            blocks.append((counters2, self._on_counters))
        for conf, cb in blocks:
            self.cf.log.add_config(conf)
            conf.data_received_cb.add_callback(cb)
            conf.start()
            self._configs.append(conf)

    def stop_logging(self):
        if self.link_dead():  # nothing would get through; every attempt blocks cflib for up to 2 s
            return
        try:
            for conf in self._configs:
                conf.stop()
        except KeyboardInterrupt:
            pass

    def _on_state(self, ts, data, conf):
        now = time.monotonic()
        pos = np.array([data["stateEstimate.x"], data["stateEstimate.y"], data["stateEstimate.z"]])
        vel = np.array([data["stateEstimate.vx"], data["stateEstimate.vy"], data["stateEstimate.vz"]])
        with self._lock:
            rpy, vbat = self._att
            self._est = Estimate(now, pos, vel, rpy.copy(), vbat)

    def _on_att(self, ts, data, conf):
        with self._lock:
            self._att = (np.array([data["stabilizer.roll"], data["stabilizer.pitch"], data["stabilizer.yaw"]]),
                         data["pm.vbat"])
            for i in range(1, 5):
                if f"rltm.m{i}" in data:
                    self._extra[f"m{i}"] = data[f"rltm.m{i}"]
                elif f"motor.m{i}" in data:
                    self._extra[f"m{i}"] = data[f"motor.m{i}"] / 65535
            if "rltrp.sm" in data:
                self._extra["sm"] = data["rltrp.sm"]
            if "supervisor.info" in data:
                self._extra["sup"] = data["supervisor.info"]

    def _on_slow(self, ts, data, conf):
        with self._lock:
            for v in ("varPX", "varPY", "varPZ"):
                self._extra[v] = data[f"kalman.{v}"]
            if "loco.mode" in data:
                self._extra["lps_mode"] = data["loco.mode"]
            for v in ("x", "y", "z"):
                for name in (f"rlttp.{v}", f"ctrltarget.{v}"):
                    if name in data:
                        self._extra[f"ctrl_t{v}"] = data[name]

    def _on_diag(self, ts, data, conf):
        with self._lock:
            if "loco.spiRe" in data:
                self._extra["deck_spi"] = data["loco.spiRe"]
            if self._extra.get("lps_mode") == LPS_TWR:  # _on_twr fills in lps_rx; TWR has no measurement count
                self._extra["lps_est"] = math.nan
                return
            for name, field in (("tdoaEngine.stRx", "lps_rx"), ("tdoaEngine.stEst", "lps_est")):
                if name in data:
                    self._extra[field] = data[name]

    def _on_twr(self, ts, data, conf):
        rangings = sum(data[f"twr.rangingPerSec{i}"] * data[f"twr.rangingSuccessRate{i}"] / 100 for i in range(8)
                       if f"twr.rangingPerSec{i}" in data and f"twr.rangingSuccessRate{i}" in data)
        with self._lock:
            if self._extra.get("lps_mode") == LPS_TWR:
                self._extra["lps_rx"] = rangings

    def _on_counters(self, ts, data, conf):
        with self._lock:
            for name, field in (("loco.reconfigs", "deck_reconfigs"), ("loco.badFrames", "deck_bad_frames"),
                                ("loco.irqBackoff", "deck_irq_backoff"), ("radio.rxDropped", "radio_rx_dropped"),
                                ("twr.implausible", "twr_implausible"), ("twr.medianRej", "twr_median_rej"),
                                ("twr.badAnchorPos", "twr_bad_anchor_pos"), ("syslink.rxDropped", "syslink_rx_dropped"),
                                ("syslink.chksumErr", "syslink_checksum_errors")):
                if name in data:
                    self._extra[field] = data[name]

    def link_dead(self):
        """cflib reported the link lost, or nothing was acknowledged for 0.5 s: anything sent would only block."""
        _, t = self._ack
        return self.link_lost is not None or (t is not None and time.monotonic() - t > 0.5)

    def _on_ack(self, quality):  # cflib's radio thread, once per acknowledged packet
        self._ack = (quality, time.monotonic())

    def _on_down_rate(self, rate):  # cflib's radio thread, every 0.1 s
        self._down[0] = rate

    def _on_down_data(self, fraction):
        self._down[1] = fraction

    def _on_link_lost(self, uri, why):
        self.link_lost = why

    # ---- backend interface used by run_mission
    def now(self):
        return time.monotonic()

    def wait_until(self, t):
        delay = t - time.monotonic()
        if delay > 0:
            time.sleep(delay)

    def estimate(self):
        with self._lock:
            return self._est

    def extra(self):
        with self._lock:
            out = dict(self._extra)
        quality, t = self._ack
        out["link_q"] = quality
        out["ack_age"] = 1000 * (time.monotonic() - t) if t is not None else math.nan
        out["down_pps"] = self._down[0] * self._down[1]  # data packets per second from the drone
        return out

    def send(self, pos, vel, acc, phase):
        if self.stock and phase == "spinup":
            self.cf.commander.send_setpoint(0.0, 0.0, 0.0, 0)  # zero thrust: motors off, PID reset until take-off
            return
        self.cf.commander.send_full_state_setpoint([float(v) for v in pos], [float(v) for v in vel],
                                                   [float(v) for v in acc], [0.0, 0.0, 0.0, 1.0], 0.0, 0.0, 0.0)
        if not self.stock:
            self.cf.send_packet(self._keepalive)

    def release(self, kill=False):
        # rl-tools: the keep-alives stop with this call, so the firmware cuts the motors 200 ms later; the stop
        # setpoint is ignored by the learned controller but leaves the commander in a clean state.
        # Stock: the stop setpoint cuts the motors at once; after a safety cut an emergency stop locks them too.
        # With the radio link down nothing gets through (cflib blocks up to 2 s per packet): the drone stops its motors
        # itself (rl-tools: keep-alive timeout, 200 ms; stock: commander timeout)
        if self.link_dead():
            print("\n(release: the radio link is down, nothing sent; the drone stops its motors itself)")
            return
        previous = signal.signal(signal.SIGINT, signal.SIG_IGN)  # see main(): a Ctrl-C must not interrupt a send
        try:
            self.cf.commander.send_stop_setpoint()
            if kill and self.stock:
                self.cf.loc.send_emergency_stop()
            self.cf.commander.send_notify_setpoint_stop()
        except Exception as e:  # the link may already be gone; the motors stop anyway
            print(f"(release: {e})")
        finally:
            signal.signal(signal.SIGINT, previous)


# --------------------------------------------------------------------------- pre-flight

def param(cf, name):
    return cf.param.get_value(name)


def set_param(cf, name, value, timeout=2.0):
    """Write a parameter and wait until the Crazyflie confirms the new value."""
    cf.param.set_value(name, value)
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if abs(float(param(cf, name)) - float(value)) < 1e-4:
                return
        except (TypeError, ValueError, KeyError):
            pass
        time.sleep(0.05)
    raise RuntimeError(f"could not set {name} = {value} (reads {param(cf, name)})")


def run_label(args, stock):
    """What flew: raptor / l2f, or e.g. pid-stock (stock firmware) and pid-rlt (inside an rl-tools image)."""
    if args.controller == "policy":
        return args.policy or "policy"
    return f"{args.controller}-{'stock' if stock else 'rlt'}"


def radio_diagnosis(cols, link_lost, restarted=False):
    """After a flight that lost its state estimates: did the radio link drop, did the Crazyflie stop sending, or
    did its data stop reaching this script?"""
    if link_lost:
        return f"radio: the link dropped (cflib: {link_lost})"
    age = cols["ack_age"][-1] if len(cols["t"]) else math.nan
    if not math.isfinite(age):
        return "radio: no link statistics recorded"
    if age >= 100:
        return f"radio: nothing acknowledged for {age:.0f} ms before the cut - the link dropped"
    up = f"radio: the link was up (last packet acknowledged {age:.0f} ms before the cut)"
    if restarted:
        return up + " and the Crazyflie restarted: its console printed a start-up during the flight (console.txt)"
    # data packets per second the radio received from 0.1 to 1 s after the drone's last new value
    live = np.column_stack([cols[k] for k in ("est_x", "est_y", "est_z", "roll", "pitch", "vbat")])
    changed = np.flatnonzero(np.any(np.diff(live, axis=0) != 0, axis=1))
    last = changed[-1] + 1 if len(changed) else 0
    down = cols["down_pps"][last + 5:last + 50] if "down_pps" in cols else []
    down = [v for v in down if math.isfinite(v)]
    if not down:
        return up + " but the Crazyflie sent no data - it went silent (reset or power loss?), not a radio-range problem"
    if max(down) < 5:
        return (up + f" but the Crazyflie sent nothing at all after t = {cols['t'][last]:.2f} s (at most "
                f"{max(down):.0f} data packets/s, normally ~120): its main processor stopped (hang, reset or power "
                "dip) while its radio chip kept answering")
    return (up + f" and the Crazyflie kept sending ({np.median(down):.0f} data packets/s after t = "
            f"{cols['t'][last]:.2f} s), but its data stopped reaching this script: a laptop-side (cflib) problem")


def lps_diagnosis(cols, twr=False):
    """After an 'LPS lost' landing: did the deck stop hearing the anchors, stop turning their packets into
    measurements, or did the estimator stop accepting the measurements? In TWR, lps_rx counts the rangings that
    succeeded and there is no measurement count."""
    if "lps_rx" not in cols or not np.isfinite(cols["lps_rx"]).any():
        return "LPS: no deck statistics recorded"
    std = np.sqrt(np.max([cols[k] for k in ("varPX", "varPY", "varPZ")], axis=0))
    lost = np.flatnonzero(std > 0.08)
    if not len(lost):
        return "LPS: the position uncertainty never passed 8 cm in the log"
    t = cols["t"][lost[0]]
    after = cols["t"] >= t + 0.5  # the deck's counters are per-second rates, refreshed once a second

    def rate(name):
        v = cols[name]
        return (np.nanpercentile(v, 90) if np.isfinite(v).any() else math.nan,
                np.nanmedian(v[after]) if np.isfinite(v[after]).any() else math.nan)
    rx_ok, rx = rate("lps_rx")
    est_ok, est = rate("lps_est")
    if not math.isfinite(rx):
        return f"LPS: lost at t = {t:.1f} s; no deck statistics after that"
    heard = "completed" if twr else "received"
    unit = "rangings/s" if twr else "anchor packets/s"
    if rx < max(20, 0.2 * rx_ok):
        return (f"LPS: from t = {t:.1f} s the deck {heard} {rx:.0f} {unit} (normally {rx_ok:.0f}): it "
                "stopped hearing the anchors - deck, antenna, radio noise or power - not an estimator problem")
    if twr:
        return (f"LPS: from t = {t:.1f} s the deck kept completing {rx:.0f} rangings/s, so its distances stopped "
                "reaching the estimator or the estimator stopped accepting them")
    if math.isfinite(est) and est < max(20, 0.2 * est_ok):
        return (f"LPS: from t = {t:.1f} s the deck still received {rx:.0f} anchor packets/s but passed {est:.0f} "
                f"measurements/s to the estimator (normally {est_ok:.0f})")
    return (f"LPS: from t = {t:.1f} s the deck kept receiving ({rx:.0f} packets/s) and measuring ({est:.0f}/s), so "
            "the estimator itself stopped accepting the measurements (outlier filter)")


def wait_for_estimator(be, timeout=10.0):
    """After a Kalman reset, wait until the position variance settles (cflib example criterion)."""
    hist = {k: [] for k in ("varPX", "varPY", "varPZ")}
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        time.sleep(0.1)
        extra = be.extra()
        for k in hist:
            if k in extra:
                hist[k] = (hist[k] + [extra[k]])[-10:]
        if all(len(h) == 10 and max(h) - min(h) < 0.001 for h in hist.values()):
            return True
    return False


def read_lps_anchors(cf, timeout=3.0):
    """({id: position} the drone has received from its anchors, [ids it is ranging with]) from the LPS memory,
    read the way cfclient's LPS tab reads it; None if the memory cannot be read."""
    mems = cf.mem.get_mems(MemoryElement.TYPE_LOCO2)
    if not mems:
        return None
    mem, done = mems[0], threading.Event()
    for update in (mem.update_id_list, mem.update_data, mem.update_active_id_list):
        done.clear()
        update(lambda _mem: done.set())
        if not done.wait(timeout):
            return None
    return ({i: tuple(a.position) for i, a in mem.anchor_data.items() if a.is_valid},
            sorted(mem.active_anchor_ids))


def check_anchors(cf, table, path):
    """The drone's anchors against the anchor file. Returns (problems, ids the drone is ranging with)."""
    lps = read_lps_anchors(cf)
    if lps is None:
        print("  anchors                     : could not read the LPS anchor memory (not checked)")
        return [], None
    positions, active = lps

    def fmt(p):
        return f"({p[0]:.2f}, {p[1]:.2f}, {p[2]:.2f})"

    print(f"  anchors ranging             : {' '.join(map(str, active)) or 'none'}  "
          f"(anchor file: {' '.join(map(str, table))})")
    problems = []
    for i, pos in table.items():
        if i not in active:
            problems.append(f"anchor {i} is in {os.path.basename(path)} but is not ranging (powered? blocked?)")
        elif i not in positions:
            problems.append(f"anchor {i} has not sent its position to the drone yet: wait a few seconds, retry")
        elif np.linalg.norm(np.subtract(positions[i], pos)) > 0.05:
            problems.append(f"anchor {i}: the drone uses {fmt(positions[i])}, {os.path.basename(path)} says {fmt(pos)}: "
                            "write the positions to the anchors (cfclient LPS tab) or export them to the file again")
    for i in active:
        if i not in table:
            problems.append(f"anchor {i} is ranging but is not in {os.path.basename(path)}: switch it off, or export "
                            "the anchor positions again (and keep the same anchors for every run you compare)")
    return problems, active


def safety_limits(args):
    """The in-flight limits, with --max-error (land that far from the setpoint) when given."""
    if args.max_error is None:
        return SafetyLimits()
    return SafetyLimits(max_error=args.max_error, report_only=SafetyLimits.report_only - {"off target"})


def describe_limits(lim):
    """One line per response, for the pre-flight summary."""
    lands = [f"LPS lost (uncertainty > {100 * lim.max_pos_std:.0f} cm)", f"{lim.max_error:g} m off the setpoint",
             f"no estimate for {lim.stale_s:g} s (blind)", f"battery < {lim.min_vbat:g} V for {lim.low_vbat_s:g} s",
             "Ctrl-C"]
    if lim.fence_slack is not None:
        lands.insert(2, f"{lim.fence_slack:g} m outside the geofence")
    cuts = [f"upside down (> {lim.max_tilt_deg:g} deg)", "crashed on the floor",
            f"{lim.runaway_error:g} m off (the landing is not working, or the estimate jumped)", "Ctrl-C twice"]
    names = {"LPS lost": lands[0], "off target": lands[1]}
    report = sorted(lim.report_only)
    return ("  safety: lands on " + ", ".join(lands) + "\n          cuts the motors on " + ", ".join(cuts)
            + ("\n          only reports: " + ", ".join(names.get(n, n) for n in report) if report else ""))


def image_checkpoint(console):
    """The policy checkpoint the drone named when it started, or None: it does so only once, right after power-on."""
    names = [line.split("Checkpoint:", 1)[1].strip() for line in "".join(console).splitlines() if "Checkpoint:" in line]
    return names[-1] if names else None


def preflight(scf, be, fence, args, table, console=()):
    """Read-only checks (plus a Kalman reset). Returns (problems, estimate on the ground, anchors ranging)."""
    cf = scf.cf
    param_names = {f"{g}.{n}" for g, names in cf.param.toc.toc.items() for n in names}
    problems = []

    print(f"  firmware                    : {'stock (classic controllers)' if be.stock else 'rl-tools (learned controller)'}")
    if args.controller == "policy":
        if be.stock:
            problems.append("stock firmware has no learned policy: flash ../crazyflie-controller/build/cf2.bin "
                            "(RAPTOR) or ../crazyflie-controller-l2f/build/cf2.bin (L2F), or fly --controller pid")
        elif args.policy is None:
            problems.append("which policy image is flashed? add --policy raptor, raptor-cf34, l2f or l2f-td3")
    print(f"  flying with                 : {run_label(args, be.stock)}")
    if not be.stock:  # --policy only labels the run: check it against the policy the image named at start-up
        checkpoint = image_checkpoint(console)
        carries = next((p for p, name in CHECKPOINTS.items() if name == checkpoint), None)
        if checkpoint is None:
            print("  policy image                : not verified (the drone names it only right after it is switched on)")
        else:
            print(f"  policy image                : {carries or 'unknown'} ({checkpoint})")
            if carries is not None and args.policy is not None and carries != args.policy:
                problems.append(f"the drone carries the {carries} image (it started with 'Checkpoint: {checkpoint}'), "
                                f"not {args.policy}: flash the {args.policy} image, or pass --policy {carries}")
    # A failed power-on self-test leaves the radio, parameters and logs working but never starts the stabilizer,
    # the estimator or the LPS deck: the estimate then reads exactly 0 and the LPS mode stays 'auto'
    passed = param(cf, "system.selftestPassed") if "system.selftestPassed" in param_names else None
    if passed is not None:
        print(f"  power-on self-test          : {'passed' if passed == '1' else 'FAILED'}")
        if passed != "1":
            report = [line.strip() for line in "".join(console).splitlines() if "abs diff" in line
                      or any(key in line.lower() for key in CONSOLE_PROBLEM_KEYS)]
            for line in report:
                print(f"    drone console: {line}")
            if not report:
                print("    (the drone prints its test results only once, right after it is switched on)")
            problems.append("the Crazyflie failed its power-on self-test, so its estimator, controller and LPS never "
                            "started: switch it off and on, then run this again")
            return problems, None, []
    loco = param(cf, "deck.bcLoco") if "deck.bcLoco" in param_names else "0"
    print(f"  Loco Positioning deck       : {'detected' if loco == '1' else 'NOT detected'}")
    if loco != "1":
        problems.append("Loco Positioning deck not detected")
    mode = int(param(cf, "loco.mode")) if "loco.mode" in param_names else -1
    print(f"  LPS mode requested          : {LPS_MODES.get(mode, mode)}")
    estimator = int(param(cf, "stabilizer.estimator"))
    print(f"  estimator                   : {estimator} {'(Kalman)' if estimator == ESTIMATOR_KALMAN else '<- expected 2 (Kalman)'}")
    if estimator != ESTIMATOR_KALMAN:
        problems.append(f"estimator is {estimator}, expected 2 (Kalman)")
    controller = int(param(cf, "stabilizer.controller"))
    want = CONTROLLERS[args.controller] if be.stock else CONTROLLER_OOT
    print(f"  controller                  : {controller}" + ("" if controller == want else f" (will be set to {want})"))

    print("  resetting the Kalman filter ...", end=" ", flush=True)
    cf.param.set_value("kalman.resetEstimation", "1")
    time.sleep(0.1)
    cf.param.set_value("kalman.resetEstimation", "0")
    converged = wait_for_estimator(be)
    print("converged" if converged else "did NOT converge")
    if not converged:
        problems.append("position estimate did not converge (anchors powered? LPS mode right?)")
    running = be.extra().get("lps_mode")
    running = LPS_MODES.get(int(running), str(running)) if running is not None else "unknown"
    print(f"  LPS mode running            : {running}")
    if args.lps_mode != "any" and running.lower() != args.lps_mode:
        problems.append(f"LPS is running {running}, expected {args.lps_mode.upper()} (anchors in the right mode? "
                        "or pass --lps-mode)")
    anchor_problems, active = check_anchors(cf, table, args.anchors)
    problems += anchor_problems

    if be.stock and "sup" in be.extra():
        info = int(be.extra()["sup"])
        flags = [name for bit, name in SUPERVISOR_BITS.items() if info & bit]
        print(f"  supervisor                  : {', '.join(flags) or 'not ready yet'} (info 0x{info:04x})")
        if info & 0x00E0:
            problems.append("the supervisor reports tumbled / locked / crashed: power-cycle the Crazyflie")

    est = be.estimate()
    if est is None:
        problems.append("no state estimate received")
        return problems, None, active
    speed = float(np.linalg.norm(est.vel))
    print(f"  position                    : ({est.pos[0]:.2f}, {est.pos[1]:.2f}, {est.pos[2]:.2f}) m,"
          f" speed {speed:.2f} m/s, roll/pitch {est.rpy[0]:.1f}/{est.rpy[1]:.1f} deg, yaw {est.rpy[2]:.1f} deg")
    print(f"  battery                     : {est.vbat:.2f} V")
    fence.measure_from_floor(float(est.pos[2]))  # heights count from where the drone stands, whatever LPS reads there
    print(f"  geofence                    : {fence}  (heights from the take-off reading)")
    if not fence.contains(est.pos):
        problems.append(f"the take-off point ({est.pos[0]:.2f}, {est.pos[1]:.2f}) is outside the geofence")
    if speed > 0.15:
        problems.append(f"the estimate is moving ({speed:.2f} m/s): wait for LPS to settle")
    if max(abs(est.rpy[0]), abs(est.rpy[1])) > 10:
        problems.append("the drone is not level")
    if not est.vbat >= args.min_vbat:
        problems.append(f"battery {est.vbat:.2f} V < {args.min_vbat} V")
    return problems, est, active


def configure_controller(cf, stock, controller):
    if stock:
        set_param(cf, "stabilizer.controller", CONTROLLERS[controller])
        cf.platform.send_arming_request(True)  # needed only if the firmware was built to require arming
        print(f"  stock controller set: {controller} (stabilizer.controller = {CONTROLLERS[controller]}), arming requested")
        return
    params = dict(RLT_PARAMS, **{"rlt.orig": CONTROLLERS[controller]})
    for name, value in params.items():
        set_param(cf, name, value)
    set_param(cf, "stabilizer.controller", CONTROLLER_OOT)
    what = "the learned policy" if controller == "policy" else f"the firmware's {controller} (rlt.orig = {params['rlt.orig']})"
    print(f"  rl-tools controller configured: {what}; {len(params)} rlt.* params verified, controller = OutOfTree")


def watch(be, fence, seconds, console=()):
    """Live estimate. A problem (drone silent, radio, LPS) gets a line of its own when it starts and when it ends, so
    a glitch while you press on the deck or move the battery lead is not overwritten; the worst values come last.
    Returns the problems seen. A lost radio link ends the watch: cflib does not reconnect."""
    print(f"\nlive estimate for {seconds:.0f} s (dry run - no setpoints or keep-alives are sent):")
    t0 = time.monotonic()
    shown, seen = set(), set()
    console_seen = len(console)
    unit = "rangings/s" if be.extra().get("lps_mode") == LPS_TWR else "anchor packets/s"  # what lps_rx counts
    worst = {"drone packets/s": math.inf, unit: math.inf, "LPS uncertainty cm": 0.0,
             "estimate age ms": 0.0, "radio %": math.inf}
    while time.monotonic() < t0 + seconds:
        if be.link_lost:
            print(f"\n  t={time.monotonic() - t0:5.1f} s  !! radio link lost (cflib: {be.link_lost}): watch ended, "
                  "run it again to go on")
            seen.add("radio link lost")
            break
        text = "".join(console[console_seen:])
        console_seen = len(console)
        if "is up and running" in text:
            print(f"\n  t={time.monotonic() - t0:5.1f} s  !! the Crazyflie restarted: its console printed a start-up")
            seen.add("Crazyflie restarted")
        est = be.estimate()
        if est is not None:
            age = time.monotonic() - est.t
            inside = "inside" if fence.contains(est.pos) else "OUTSIDE"
            extra = be.extra()
            q, pps, rx = extra["link_q"], extra["down_pps"], extra.get("lps_rx", math.nan)
            ack = extra["ack_age"]
            std = position_std(extra)
            for key, value, low in (("drone packets/s", pps, True), (unit, rx, True),
                                    ("LPS uncertainty cm", 100 * std, False), ("estimate age ms", 1000 * age, False),
                                    ("radio %", q, True)):
                if math.isfinite(value):
                    worst[key] = min(worst[key], value) if low else max(worst[key], value)
            problems = {"no new estimate": age > 0.3, "drone silent": pps < 30 and ack < 100, "radio": q < 90,
                        "no radio acknowledgements": ack > 100, "LPS uncertain": std > 0.08,
                        "deck hears no anchors": rx < 20}
            now_bad = {k for k, bad in problems.items() if bad}
            seen |= now_bad
            if now_bad != shown:
                what = ", ".join(sorted(now_bad)) if now_bad else "all normal again"
                print(f"\n  t={time.monotonic() - t0:5.1f} s  {'!! ' if now_bad else ''}{what}"
                      f"  (estimate age {1000 * age:.0f} ms, drone {pps:.0f} packets/s, radio {q:.0f}%, "
                      f"LPS ±{100 * std:.0f} cm, deck {rx:.0f} {unit})")
                shown = now_bad
            radio = f" | radio {q:3.0f}%" if math.isfinite(q) else ""
            radio += f" {pps:3.0f} pkt/s" if math.isfinite(pps) else ""
            lps = f" | LPS ±{100 * std:2.0f} cm"
            lps += f" {rx:3.0f} rx/s" if math.isfinite(rx) else ""
            print(f"\r  pos=({est.pos[0]:5.2f}, {est.pos[1]:5.2f}, {est.pos[2]:5.2f}) yaw={est.rpy[2]:5.1f}"
                  f" vbat={est.vbat:4.2f}V age={1000 * age:3.0f}ms{radio}{lps} | {inside} ", end="", flush=True)
        time.sleep(0.25)
    print("\n  worst over the watch: " + ", ".join(f"{k} {v:.0f}" for k, v in worst.items() if math.isfinite(v)))
    return seen


# --------------------------------------------------------------------------- main

def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    add_mission_args(p)
    g = p.add_argument_group("flight")
    g.add_argument("--lps-mode", choices=["tdoa2", "twr", "tdoa3", "any"], default="tdoa2",
                   help="LPS mode the anchors run; the pre-flight check refuses to fly in any other (default tdoa2)")
    g.add_argument("--controller", choices=list(CONTROLLERS), default="policy",
                   help="policy: the learned policy of the flashed rl-tools image (default); pid / mellinger / indi / "
                        "brescianini: a classic controller of the stock firmware (or the copy in an rl-tools image)")
    g.add_argument("--policy", choices=["raptor", "raptor-cf34", "l2f", "l2f-td3"],
                   help="which learned-policy image is flashed (labels the run)")
    g.add_argument("--uri", default="radio://0/80/2M/E7E7E7E7E7")
    g.add_argument("--dry-run", action="store_true", help="checks + live position only; motors never spin")
    g.add_argument("--watch", type=float, default=10.0, help="seconds of live position in --dry-run")
    g.add_argument("--min-vbat", type=float, default=4.0,
                   help="minimum resting battery voltage to take off [V] (default 4.0: a charged battery; one that "
                        "starts lower sags to 3.1-3.3 V in the air, with little thrust left)")
    g.add_argument("--max-error", type=float,
                   help=f"land when this far from the setpoint [m] (default {SafetyLimits.max_error:g}; e.g. 0.5 for "
                        "L2F tests)")
    g.add_argument("--yes", action="store_true", help="skip the interactive 'fly' confirmation")
    args = p.parse_args()

    table = load_anchor_table(args.anchors)
    anchors = np.array(list(table.values()))
    fence = Geofence.from_anchors(anchors, args.margin, args.z_max)
    cflib.crtp.init_drivers()
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "cache")
    cf = Crazyflie(rw_cache=cache)
    console = []  # the drone's console text: right after power-on it starts with the self-test report
    cf.console.receivedChar.add_callback(console.append)
    print(f"connecting to {args.uri} ...")
    previous_sigint = signal.getsignal(signal.SIGINT)
    with SyncCrazyflie(args.uri, cf=cf) as scf:
        scf.wait_for_params()
        cf = scf.cf
        param_names = {f"{g}.{n}" for g, names in cf.param.toc.toc.items() for n in names}
        log_names = {f"{g}.{n}" for g, names in cf.log.toc.toc.items() for n in names}
        be = CrazyflieBackend(cf, log_names, stock="rlt.wn" not in param_names)
        be.start_logging()
        try:
            print("pre-flight:")
            problems, est, active = preflight(scf, be, fence, args, table, console)
            mission = mission_from_args(args, est.pos) if est is not None else None
            if mission is not None:
                outside = mission.outside(fence)
                if outside:
                    d = np.round(outside[0] - est.pos, 2)
                    problems.append(f"from this take-off point the mission leaves the geofence {fence}, at offset "
                                    f"({d[0]:+.2f}, {d[1]:+.2f}, {d[2]:+.2f}) m: start further from that edge")
                print(f"\nmission '{args.mission}' ({mission.duration:.1f} s):\n{mission.describe()}")
                print(describe_limits(safety_limits(args)))
            for msg in problems:
                print(f"  !! {msg}")

            if args.dry_run:
                console_at_watch = len(console)
                seen = watch(be, fence, args.watch, console)
                for line in "".join(console[console_at_watch:]).splitlines():
                    if any(key in line.lower() for key in CONSOLE_PROBLEM_KEYS):
                        print(f"    drone console: {line.strip()}")
                if seen:
                    problems.append("during the watch: " + ", ".join(sorted(seen)))
                    print(f"  !! {problems[-1]}")
                print("dry run finished" + (" - fix the problems above before flying" if problems else
                                            " - all checks passed"))
                return 1 if problems else 0
            if problems:
                print("not flying.")
                return 1

            configure_controller(cf, be.stock, args.controller)
            if not args.yes:
                answer = input("\nprops on, area clear, drone facing LPS +x? type 'fly' to take off: ")
                if answer.strip().lower() != "fly":
                    print("aborted.")
                    return 1
            try:
                for i in (3, 2, 1):
                    print(f"  {i} ...", flush=True)
                    time.sleep(1)
            except KeyboardInterrupt:
                print("aborted.")
                return 1

            label = run_label(args, be.stock)
            stamp = datetime.now()
            out = unique_dir(os.path.join(RUNS_DIR, f"{stamp:%Y%m%d-%H%M%S}_flight_{args.mission}_{label}"))
            log = FlightLog(os.path.join(out, "flight.csv"), be.extra_fields)
            monitor = SafetyMonitor(fence, safety_limits(args))
            console_at_start = len(console)
            monitor_t0 = be.now()  # the notices' times, counted from the start of the mission like the log's
            result = run_mission(be, mission, monitor, log)
            try:
                time.sleep(0.5)  # keep-alive timeout -> motors off
            except KeyboardInterrupt:
                pass  # the flight is over: a Ctrl-C now must not lose the log summary and console
            log.close()
        finally:
            # Ctrl-C is ignored from here until the link is closed: interrupting a cflib send leaves its send lock
            # taken, and stopping the logs and closing the link would then wait forever (the motors stop anyway)
            signal.signal(signal.SIGINT, signal.SIG_IGN)
            be.stop_logging()
    signal.signal(signal.SIGINT, previous_sigint)

    cols = log.columns()
    # The drone's console during the flight: a start-up message there means it restarted in the air
    during = "".join(console[console_at_start:])
    with open(os.path.join(out, "console.txt"), "w") as f:
        f.write("".join(console[:console_at_start]) + "\n---- mission start (fly_lps.py) ----\n" + during)
    restarted = "is up and running" in during
    if be.link_lost and result != "completed" and not result.startswith("radio link lost"):
        print(f"(the script's own verdict: {result})")  # nothing the script sent after that reached the drone
        result = "radio link lost: the drone stopped its motors itself"
    print(f"result: {result}")
    # Report-only checks that fired (they neither land nor cut, see SafetyLimits.report_only)
    noticed = [f"{why} at t = {t - monitor_t0:.1f} s" for t, why in monitor.notices] if monitor.notices else []
    if noticed:
        print("  checks that fired (report only): " + "; ".join(noticed))
    reasons = result + " " + " ".join(why for _, why in monitor.notices)
    if "no state estimate" in reasons or be.link_lost:
        print(f"  {radio_diagnosis(cols, be.link_lost, restarted)}")
    elif restarted:
        print("  !! the Crazyflie restarted during the flight: its console printed a start-up (console.txt)")
    if "LPS lost" in reasons:
        print(f"  {lps_diagnosis(cols, twr=be.extra().get('lps_mode') == LPS_TWR)}")
    for line in during.splitlines():
        if any(key in line.lower() for key in CONSOLE_PROBLEM_KEYS):
            print(f"    drone console: {line.strip()}")
    # A Loco deck radio chip back at its power-on registers (e.g. after a power glitch): the images built on
    # 2026-10-28 configure it again; older ones never do, and the deck hears nothing until the Crazyflie restarts
    deck_reset = "lost its configuration" in during
    if deck_reset and "configured again" not in during:
        print("  !! the Loco deck's radio chip reset during the flight and stays deaf until the Crazyflie restarts: "
              "switch the drone off and on before the next flight")
    # The Kalman filter resets itself to the origin when its state leaves its bounds (a garbage measurement): the
    # estimate then jumps metres in one step, which the safety checks see as flying away
    if "out of bounds" in during:
        print("  !! the drone's Kalman filter went out of bounds and reset itself to the origin: the position estimate "
              "jumped (a corrupted distance or anchor position from the deck), the drone did not fly there")
    # After a crash (hard fault, failed assert, watchdog) the drone restarts with a failed self-test: nothing runs
    crashed = "hardfault" in during.lower() or "resumed after" in during
    # The 2026-10-28 firmware's deck and radio counters, as differences over the flight
    names = {"deck_reconfigs": "deck chip re-configurations", "deck_bad_frames": "bad frames dropped",
             "deck_irq_backoff": "deck-task pauses (stuck interrupt line or flooding)",
             "radio_rx_dropped": "radio packets dropped", "twr_implausible": "impossible TWR distances dropped",
             "twr_median_rej": "TWR distances stopped by the median check",
             "twr_bad_anchor_pos": "impossible anchor positions ignored",
             "syslink_rx_dropped": "radio-chip packets dropped (queue full)",
             "syslink_checksum_errors": "radio-chip packets dropped (checksum error)"}
    counts = {}
    for field in names:
        v = cols[field][np.isfinite(cols[field])] if field in cols else []
        if len(v):
            counts[field] = int(v[-1] - v[0])
    if any(counts.values()):
        print("  during the flight: " + ", ".join(f"{names[f]} {n}" for f, n in counts.items() if n))
    if crashed:
        print("  !! the Crazyflie crashed during the flight and restarted with a failed self-test: switch it off and on "
              "before the next flight")
    if be.stock and result.startswith("motors cut"):
        print("  emergency stop sent: power-cycle the Crazyflie before the next flight")
    s = score(cols, mission.scored) if len(cols["t"]) else None
    write_meta(out, source="flight", mission=args.mission, mission_name=mission.name, scored=list(mission.scored),
               controller=label, firmware="stock" if be.stock else "rl-tools", result=result,
               start=[round(float(v), 3) for v in est.pos], date=stamp.isoformat(timespec="seconds"), score=s,
               anchors_file=os.path.abspath(args.anchors), anchors_ranging=active, max_error=monitor.lim.max_error,
               lps_mode=LPS_MODES.get(int(be.extra().get("lps_mode", -1)), "unknown"), link_lost=be.link_lost,
               drone_restarted=restarted, drone_crashed=crashed, deck_reset=deck_reset, firmware_counts=counts,
               checkpoint=image_checkpoint(console), report_only=sorted(monitor.lim.report_only), notices=noticed)
    if s is not None:
        print(f"  tracking error, {mission.name} (LPS estimate vs setpoint): RMS {100 * s['rms']:.1f} cm "
              f"(horizontal {100 * s['rms_xy']:.1f}, vertical {100 * s['rms_z']:.1f}), max {100 * s['max']:.1f} cm")
        try:  # the log and meta.json are already saved; a Ctrl-C left over from the flight only costs the plot
            plot_flight(cols, os.path.join(out, "flight.png"), anchors, fence,
                        f"FLIGHT {mission.name} | {label} | {result}")
        except KeyboardInterrupt:
            print("  (plot skipped: Ctrl-C)")
    print(f"  log + plot: {out}/")
    return 0 if result == "completed" else 1


if __name__ == "__main__":
    sys.exit(main())
