"""Exercise fly_lps.py end-to-end against a fake Crazyflie whose 'firmware' is the L2F sim (real time).

Run with system python3; cflib (pure python) is borrowed from the cfclient venv's site-packages.
argv: [--stock] [--selftest-fail] [--ctrl-c SECONDS]
      [--telemetry-stop S | --host-stall S | --restart S | --radio-loss S | --lps-loss S | --lps-reject S]
      [--glitch S | --dry-link-loss S | --dry-restart S] [fly_lps args...]
--stock: the fake drone looks like the stock firmware (no rlt.* params or logs, no keep-alives: setpoints alone
drive it, a stop setpoint cuts the motors). Its "classic controller" is still RAPTOR: this tests the script's
stock code path, not PID flight.
"""
import os
import signal
import sys
import threading
import time
import types

sys.path.append("/Users/sajidjavid/crazyflie/cfclient_venv/lib/python3.12/site-packages")
sys.path.insert(0, "/Users/sajidjavid/RL_Project/lps_flight")
import numpy as np  # noqa: E402

import fly_lps  # noqa: E402
import sim_lps  # noqa: E402
from cflib.crtp.crtpstack import CRTPPort  # noqa: E402
from foundation_policy import Raptor  # noqa: E402

STATS = {"keepalives": 0, "bad_packets": 0, "setpoints": 0, "zero_thrust": 0, "stops": 0, "arming": 0,
         "estops": 0, "param_writes": [], "acc_nonzero": 0}
STOCK = "--stock" in sys.argv
if STOCK:
    sys.argv.remove("--stock")
SELFTEST_FAIL = "--selftest-fail" in sys.argv  # the fake drone failed its power-on self-test: nothing runs
if SELFTEST_FAIL:
    sys.argv.remove("--selftest-fail")


def _take(flag, default=None):  # harness-only option with a value, removed before fly_lps sees argv
    if flag in sys.argv:
        i = sys.argv.index(flag)
        value = sys.argv[i + 1]
        del sys.argv[i:i + 2]
        return value
    return default


LIVE = _take("--live")    # anchor ids the fake drone ranges with, e.g. 0,1,2,3,4,5,6,7 (default: the file's)
MOVED = _take("--moved")  # anchor id whose position on the drone differs from the file by 0.3 m
LPS_MODE = int(_take("--running-mode", "2"))  # what the fake deck reports in the loco.mode log (2 = TDoA2, 1 = TWR)
Z_BIAS = float(_take("--z-bias", "0"))  # constant offset of the fake LPS height estimate (TDoA2 read the floor at -0.33)
START_XY = [float(v) for v in _take("--start-xy", "2.70,3.36").split(",")]
# Seconds after the first setpoint: the fake drone stops sending log data while its radio keeps acknowledging
# packets (7 of the 10 Block A stale cuts) / nothing gets through either way, and cflib reports the link lost
# 0.35 s later (the other 3)
TELEMETRY_STOP = _take("--telemetry-stop")
RADIO_LOSS = _take("--radio-loss")
LPS_LOSS = _take("--lps-loss")  # seconds after the first setpoint: the anchors stop reaching the deck, so the filter's
# position uncertainty grows (variance 1e-4 + 0.04 t^2 m^2: 15 cm after 0.75 s)
LPS_REJECT = _take("--lps-reject")  # seconds: as --lps-loss, but the deck keeps receiving and measuring (the
# estimator rejects everything)
GLITCH = _take("--glitch")  # seconds after connecting (dry runs too): the drone goes silent for 1.5 s, then the deck
# hears no anchors for 1.5 s
DRY_LINK_LOSS = _take("--dry-link-loss")  # seconds after connecting: the radio stops answering for good
DRY_RESTART = _take("--dry-restart")  # seconds after connecting: the drone goes silent, its console prints a start-up
HOST_STALL = _take("--host-stall")  # seconds: the drone keeps sending, but its log data stops reaching the script
SLOW_RELEASE = "--slow-release" in sys.argv  # the stop setpoints take 0.5 s each, like cflib on a struggling link
if SLOW_RELEASE:
    sys.argv.remove("--slow-release")
RESTART = _take("--restart")  # seconds: the drone goes silent and its console prints a start-up 0.5 s later
LOW_BATTERY = "--low-battery" in sys.argv  # from 6 s after the first setpoint the battery reads 2.9 V (charged: 4.1)
if LOW_BATTERY:
    sys.argv.remove("--low-battery")
KALMAN_RESET = _take("--kalman-reset")  # seconds after the first setpoint: a garbage measurement throws the Kalman
# filter out of bounds, it resets itself and the estimate jumps to the origin (20261030-185533)
BOOT = _take("--boot")  # raptor, l2f or l2f-td3: the fake drone was switched on just before and sends that image's
# start-up messages, which name its policy (default: none, like a drone that has been on for a while)
# what the deck reports while it hears no anchors: no TDoA packets, and in TWR every ranging fails
DECK_DEAF = {"tdoaEngine.stRx": 0.0, "tdoaEngine.stEst": 0.0, **{f"twr.rangingSuccessRate{i}": 0 for i in range(8)}}


class FakeCaller:
    def __init__(self):
        self.callbacks = []

    def add_callback(self, cb):
        self.callbacks.append(cb)

    def call(self, *args):
        for cb in list(self.callbacks):
            cb(*args)


class Firmware:
    """SimBackend stepped in real time; keep-alives and setpoints arrive separately, like on the drone."""

    def __init__(self):
        self.sim = sim_lps.SimBackend(Raptor(), START_XY, sim_lps.LpsNoise(), seed=1)
        if Z_BIAS:  # bias the estimate both the fake firmware's controller and the script see, as on the real drone
            measure = self.sim.noise.measure

            def biased(*a, **k):
                pos, vel, q, gyro = measure(*a, **k)
                return pos + [0.0, 0.0, Z_BIAS], vel, q, gyro
            self.sim.noise.measure = biased
            self.sim._measure()
        self.lock = threading.Lock()
        self.running = True
        self.configs = []
        self.flight_t0 = None  # first full-state setpoint
        self.t_created = time.monotonic()
        self.link_quality = FakeCaller()
        self.downlink_rate = FakeCaller()
        self.downlink_data = FakeCaller()
        self.connection_lost = FakeCaller()
        self.console = None  # the script's console Caller, set by FakeSync
        self._lost_reported = False
        self._restart_printed = False
        self._deck_reset_printed = False
        self._kalman_reset_printed = False
        threading.Thread(target=self._physics, daemon=True).start()
        threading.Thread(target=self._logs, daemon=True).start()

    def since_flight(self):
        return time.monotonic() - self.flight_t0 if self.flight_t0 is not None else -1.0

    def radio_down_for(self):
        """Seconds since the radio stopped answering (negative while it still answers)."""
        down = [-1.0]
        if RADIO_LOSS is not None:
            down.append(self.since_flight() - float(RADIO_LOSS) if self.flight_t0 is not None else -1.0)
        if DRY_LINK_LOSS is not None:
            down.append(time.monotonic() - self.t_created - float(DRY_LINK_LOSS))
        return max(down)

    def radio_up(self):
        return self.radio_down_for() < 0

    def after(self, seconds):
        return seconds is not None and self.since_flight() >= float(seconds)

    def _physics(self):
        t0 = time.monotonic()
        while self.running:
            with self.lock:
                self.sim._step()
                t_sim = self.sim.t
            time.sleep(max(0.0, t0 + t_sim - time.monotonic()))

    def _logs(self):
        k = 0
        while self.running:
            time.sleep(0.02)
            k += 1
            if self.radio_up():
                self.link_quality.call(100.0)
            elif not self._lost_reported and self.radio_down_for() >= 0.35:
                self._lost_reported = True
                self.connection_lost.call("radio://0/80/2M/E7E7E7E7E7", "Too many packets lost")
            g = time.monotonic() - self.t_created - float(GLITCH) if GLITCH is not None else -1.0
            r = time.monotonic() - self.t_created - float(DRY_RESTART) if DRY_RESTART is not None else -1.0
            silent = self.after(TELEMETRY_STOP) or self.after(RESTART) or 0 <= g < 1.5 or r >= 0
            if k % 5 == 0 and self.radio_up():  # cflib's radio statistics, every 0.1 s: ~300 acks/s, 40 % with data
                self.downlink_rate.call(300.0)
                self.downlink_data.call(0.0 if silent else 0.4)
            restart_due = (RESTART is not None and self.after(float(RESTART) + 0.5)) or r >= 0.5
            if restart_due and not self._restart_printed and self.console is not None:
                self._restart_printed = True
                for text in ("SYS: ----------------------------\n", "SYS: Crazyflie 2.1 is up and running!\n",
                             "SYS: The system resumed after watchdog timeout [WARNING]\n",
                             "SYS: watchdogNormalStart [FAIL]\n", "SYS: The system resumed after a failed assert "
                             "[WARNING]\n", "SYS: Hardfault. r0: , r1: 6, r2: 1, r3: 20002A82, r12: , lr: 800BA9B, "
                             "pc: AAE09D36, psr: 20000000\n", "SYS: cfAssertNormalStart [FAIL]\n"):
                    self.console.receivedChar.call(text)
            if (LPS_LOSS is not None and self.after(float(LPS_LOSS) + 2.0) and not self._deck_reset_printed
                    and self.console is not None):  # the firmware's DW1000 watchdog, 2 s without packets
                self._deck_reset_printed = True
                self.console.receivedChar.call("DWM: Watchdog: DW1000 lost its configuration (CHAN_CTRL mismatch)\n")
            if not self.radio_up() or silent or self.after(HOST_STALL):
                continue
            with self.lock:
                s = self.sim
                est = s.est
                data = {
                    "stateEstimate.x": est.pos[0], "stateEstimate.y": est.pos[1], "stateEstimate.z": est.pos[2],
                    "stateEstimate.vx": est.vel[0], "stateEstimate.vy": est.vel[1], "stateEstimate.vz": est.vel[2],
                    "stabilizer.roll": est.rpy[0], "stabilizer.pitch": est.rpy[1], "stabilizer.yaw": est.rpy[2],
                    "pm.vbat": 2.9 if LOW_BATTERY and self.since_flight() > 6 else 4.1, "rltrp.sm": int(s.active),
                    "kalman.varPX": 1e-4, "kalman.varPY": 1e-4, "kalman.varPZ": 1e-4,
                    "rlttp.x": s.target_pos[0], "rlttp.y": s.target_pos[1], "rlttp.z": s.target_pos[2],
                    "ctrltarget.x": s.target_pos[0], "ctrltarget.y": s.target_pos[1], "ctrltarget.z": s.target_pos[2],
                    "supervisor.info": 0x000F, "loco.mode": LPS_MODE, "tdoaEngine.stRx": 480.0, "tdoaEngine.stEst": 470.0,
                    "loco.spiRe": 900.0, "loco.reconfigs": 2, "loco.badFrames": 7, "loco.irqBackoff": 0,
                    "radio.rxDropped": 0, "twr.implausible": 1, "twr.medianRej": 30, "twr.badAnchorPos": 0,
                    "syslink.rxDropped": 0, "syslink.chksumErr": 0,
                }
                for i in range(4):
                    data[f"rltm.m{i + 1}"] = (s.motors[i] + 1) / 2
                    data[f"motor.m{i + 1}"] = int(65535 * (s.motors[i] + 1) / 2)
            for i in range(8):  # the TWR tag's statistics: ~30 rangings/s tried per anchor, 95 % succeed; 0 in TDoA
                data[f"twr.rangingPerSec{i}"] = 30 if LPS_MODE == 1 else 0
                data[f"twr.rangingSuccessRate{i}"] = 95 if LPS_MODE == 1 else 0
            if LPS_MODE == 1:  # the TDoA engine is idle in TWR
                data.update({"tdoaEngine.stRx": 0.0, "tdoaEngine.stEst": 0.0})
            for start, deaf in ((LPS_LOSS, True), (LPS_REJECT, False)):
                if start is not None and self.since_flight() >= float(start):
                    var = 1e-4 + 0.04 * (self.since_flight() - float(start)) ** 2
                    data.update({"kalman.varPX": var, "kalman.varPY": var, "kalman.varPZ": var})
                    if deaf:
                        # the 2026-10-28 firmware re-configures the chip and drops its garbage frames
                        data.update({**DECK_DEAF, "loco.reconfigs": 3, "loco.badFrames": 12, "twr.implausible": 5,
                                     "syslink.chksumErr": 2})
            if self.after(KALMAN_RESET):
                data.update({"stateEstimate.x": 0.0, "stateEstimate.y": 0.0, "stateEstimate.z": 0.0})
                if not self._kalman_reset_printed and self.console is not None:
                    self._kalman_reset_printed = True
                    self.console.receivedChar.call("ESTKALMAN: State out of bounds, resetting\n")
            if 1.5 <= g < 3.0:
                var = 1e-4 + 0.04 * (g - 1.5) ** 2
                data.update({"kalman.varPX": var, "kalman.varPY": var, "kalman.varPZ": var, **DECK_DEAF})
            if SELFTEST_FAIL:  # the stabilizer, estimator and LPS tasks never started
                data.update({v: 0.0 for v in data if v.split(".")[0] in ("stateEstimate", "stabilizer", "kalman")})
                data["loco.mode"] = 0
            for conf in list(self.configs):
                if conf.started and k % max(1, conf.period // 20) == 0:
                    sub = {v: data[v] for v in conf.variables}
                    for cb in conf.callbacks:
                        cb(int(1000 * time.monotonic()), sub, conf)


class FakeLogConfig:
    def __init__(self, name, period_in_ms):
        self.name, self.period, self.variables, self.callbacks, self.started = name, period_in_ms, [], [], False
        self.data_received_cb = types.SimpleNamespace(add_callback=self.callbacks.append)

    def add_variable(self, name, fetch_as="float"):
        self.variables.append(name)

    def start(self):
        self.started = True

    def stop(self):
        self.started = False


class FakeParam:
    def __init__(self, fw):
        self.fw = fw
        self.values = {"deck.bcLoco": 1, "loco.mode": 1, "stabilizer.estimator": 2,
                       "stabilizer.controller": 0 if STOCK else 6, "kalman.resetEstimation": 0,
                       "system.selftestPassed": 0 if SELFTEST_FAIL else 1}
        if not STOCK:
            self.values.update({k: 99 for k in fly_lps.RLT_PARAMS})  # wrong on purpose: script must set them
        groups = {}
        for name in self.values:
            g, n = name.split(".")
            groups.setdefault(g, {})[n] = None
        self.toc = types.SimpleNamespace(toc=groups)

    def get_value(self, name):
        return str(self.values[name])

    def set_value(self, name, value):
        STATS["param_writes"].append((name, value))
        threading.Timer(0.03, self.values.__setitem__, (name, value)).start()  # confirmed asynchronously


class FakeCommander:
    def __init__(self, fw):
        self.fw = fw

    def send_full_state_setpoint(self, pos, vel, acc, orientation, rr, pr, yr):
        assert len(pos) == 3 and len(vel) == 3 and len(acc) == 3 and list(orientation) == [0, 0, 0, 1]
        if self.fw.flight_t0 is None:
            self.fw.flight_t0 = time.monotonic()
        if not self.fw.radio_up():
            return
        STATS["setpoints"] += 1
        STATS["acc_nonzero"] += any(abs(a) > 1e-6 for a in acc)
        with self.fw.lock:
            self.fw.sim.target_pos = np.array(pos, dtype=float)
            self.fw.sim.target_vel = np.array(vel, dtype=float)
            if STOCK:  # the stock controller flies whenever setpoints arrive
                self.fw.sim.last_keepalive = self.fw.sim.t

    def send_setpoint(self, roll, pitch, yawrate, thrust):
        assert STOCK and thrust == 0, "only zero-thrust RPYT setpoints are expected (stock spin-up)"
        STATS["zero_thrust"] += 1

    def send_stop_setpoint(self):
        if SLOW_RELEASE:
            time.sleep(0.5)
        if not self.fw.radio_up():
            return
        STATS["stops"] += 1
        with self.fw.lock:
            self.fw.sim.last_keepalive = -1e9  # motors off at once (stock); the rl-tools fork ignores it, but
            # the keep-alives have stopped too, so its motors stop within 200 ms either way

    def send_notify_setpoint_stop(self):
        pass


class FakeLoco2:
    """cflib LocoMemory2 stand-in: positions the drone got from its anchors, and the ids it ranges with."""

    def __init__(self):
        from lps_common import load_anchor_table
        table = load_anchor_table()
        live = [int(i) for i in LIVE.split(",")] if LIVE else list(table)
        self.anchor_data, self.active_anchor_ids = {}, []
        self._live = live
        for i in range(8):
            pos = table.get(i, (0.0, 0.0, 0.0))
            if MOVED is not None and i == int(MOVED):
                pos = (pos[0], pos[1] + 0.3, pos[2])
            self.anchor_data[i] = types.SimpleNamespace(position=pos, is_valid=i in live)

    def _later(self, cb):
        threading.Timer(0.02, cb, (self,)).start()

    def update_id_list(self, cb):
        self._later(cb)

    def update_data(self, cb):
        self._later(cb)

    def update_active_id_list(self, cb):
        self.active_anchor_ids = list(self._live)
        self._later(cb)


class FakeCf:
    def __init__(self):
        self.fw = Firmware()
        self.param = FakeParam(self.fw)
        self.commander = FakeCommander(self.fw)
        loco2 = FakeLoco2()
        self.mem = types.SimpleNamespace(get_mems=lambda t: (loco2,) if t == 0x13 else ())
        self.platform = types.SimpleNamespace(send_arming_request=lambda arm: STATS.__setitem__("arming", STATS["arming"] + 1))
        self.loc = types.SimpleNamespace(send_emergency_stop=lambda: STATS.__setitem__("estops", STATS["estops"] + 1))
        self.link_statistics = types.SimpleNamespace(link_quality_updated=self.fw.link_quality,
                                                     downlink_rate_updated=self.fw.downlink_rate,
                                                     downlink_congestion_updated=self.fw.downlink_data)
        self.connection_lost = self.fw.connection_lost
        names = ["stateEstimate.x", "stateEstimate.y", "stateEstimate.z", "stateEstimate.vx", "stateEstimate.vy",
                 "stateEstimate.vz", "stabilizer.roll", "stabilizer.pitch", "stabilizer.yaw", "pm.vbat",
                 "kalman.varPX", "kalman.varPY", "kalman.varPZ", "ctrltarget.x", "ctrltarget.y", "ctrltarget.z",
                 "loco.mode", "tdoaEngine.stRx", "tdoaEngine.stEst", "loco.spiRe", "loco.reconfigs", "loco.badFrames",
                 "loco.irqBackoff", "radio.rxDropped"]
        names += [f"twr.rangingPerSec{i}" for i in range(8)] + [f"twr.rangingSuccessRate{i}" for i in range(8)]
        names += ["twr.implausible", "twr.medianRej", "twr.badAnchorPos", "syslink.rxDropped", "syslink.chksumErr"]
        if STOCK:
            names += ["motor.m1", "motor.m2", "motor.m3", "motor.m4", "supervisor.info"]
        else:
            names += ["rltm.m1", "rltm.m2", "rltm.m3", "rltm.m4", "rltrp.sm", "rlttp.x", "rlttp.y", "rlttp.z"]
        toc = {}
        for name in names:
            g, n = name.split(".")
            toc.setdefault(g, {})[n] = None
        self.log = types.SimpleNamespace(toc=types.SimpleNamespace(toc=toc), add_config=self.fw.configs.append)

    def send_packet(self, pk):
        if not self.fw.radio_up():
            return
        # the learned-controller keep-alive: CRTP port 7 (generic commander), channel 1 (meta), payload 0x01
        if not STOCK and pk.port == CRTPPort.COMMANDER_GENERIC and pk.channel == 1 and bytes(pk.data) == b"\x01":
            STATS["keepalives"] += 1
            with self.fw.lock:
                self.fw.sim.last_keepalive = self.fw.sim.t
        else:
            STATS["bad_packets"] += 1


class FakeSync:
    def __init__(self, uri, cf=None):
        self.cf = FakeCf()
        self._console = cf.console if cf is not None else None
        self.cf.fw.console = self._console

    def __enter__(self):
        if SELFTEST_FAIL and self._console is not None:  # what a drone switched on just before prints
            for text in ("SYS: Crazyflie 2.1 is up and running!\n", "RLtools controller test, abs diff: 0.000001\n",
                         "SYS: About to run tests in system.c.\n", "deck [FAIL]\n", "SYS: Free heap: 12345 bytes\n"):
                self._console.receivedChar.call(text)
        if BOOT is not None and self._console is not None:
            for text in ("SYS: Crazyflie 2.1 is up and running!\n", f"Checkpoint: {fly_lps.CHECKPOINTS[BOOT]}\n",
                         "RLtools controller test, abs diff: 0.000001\n"):
                self._console.receivedChar.call(text)
        return self

    def __exit__(self, *exc):
        time.sleep(0.5)
        self.cf.fw.running = False

    def wait_for_params(self):
        pass


fly_lps.RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "harness_runs")  # keep fake flights
# out of lps_flight/runs, where compare_flights.py would take them for real ones
fly_lps.SyncCrazyflie = FakeSync
fly_lps.Crazyflie = lambda rw_cache=None: types.SimpleNamespace(console=types.SimpleNamespace(receivedChar=FakeCaller()))
fly_lps.LogConfig = FakeLogConfig
fly_lps.cflib.crtp.init_drivers = lambda: None

signal.signal(signal.SIGINT, signal.default_int_handler)  # background jobs start with SIGINT ignored
argv = sys.argv[1:]
while argv[:1] == ["--ctrl-c"]:
    delay = float(argv[1])
    argv = argv[2:]
    threading.Timer(delay, os.kill, (os.getpid(), signal.SIGINT)).start()
sys.argv = ["fly_lps.py"] + argv
fake = {}
_orig = FakeSync.__init__


def _capture(self, uri, cf=None):
    _orig(self, uri, cf)
    fake["fw"] = self.cf.fw


FakeSync.__init__ = _capture
code = fly_lps.main()
sim = fake["fw"].sim
print(f"\n[harness] exit code {code}; keep-alives {STATS['keepalives']}, setpoints {STATS['setpoints']}, "
      f"unexpected packets {STATS['bad_packets']}")
writes = dict(STATS["param_writes"])
print(f"[harness] {'STOCK' if STOCK else 'rl-tools'} fake: rlt params written: "
      f"{sorted(n for n in writes if n.startswith('rlt.')) == sorted(fly_lps.RLT_PARAMS)}, rlt.orig = {writes.get('rlt.orig')}, "
      f"stabilizer.controller = {writes.get('stabilizer.controller')}")
print(f"[harness] zero-thrust setpoints {STATS['zero_thrust']}, stop setpoints {STATS['stops']}, arming requests "
      f"{STATS['arming']}, emergency stops {STATS['estops']}, setpoints with acceleration {STATS['acc_nonzero']}")
print(f"[harness] ground truth: final z {sim.state.states[0].position[2]:.3f} m, max tilt {sim.max_tilt:.1f} deg, "
      f"max touchdown {sim.max_impact:.2f} m/s, motors at end {np.round(sim.motors, 2)}")
