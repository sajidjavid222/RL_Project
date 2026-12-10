"""Shared pieces for flying a Crazyflie inside the LPS volume: learned policies (RAPTOR, Learning to Fly) on
the rl-tools firmware, or the classic controllers of the stock firmware, on exactly the same missions.

Used by fly_lps.py (real Crazyflie over cflib), sim_lps.py (L2F software-in-the-loop) and
compare_flights.py, so the simulator exercises exactly the mission, safety checks and flight loop that fly
the real drone, and every controller is scored against the same reference trajectory.
Needs only numpy + PyYAML (+ matplotlib for plots), which both the cfclient venv and python3 have.
"""
from __future__ import annotations

import csv
import math
import os
from dataclasses import dataclass

import numpy as np

# Behaviour of the learned controller, from rl_tools_controller.c (rl-tools/crazyflie-controller):
KEEPALIVE_TIMEOUT_S = 0.2   # motors are cut if no learned-controller packet arrives for 200 ms
MOTOR_WARMUP_S = 0.5        # after keep-alives start, motors idle at 25 % for 0.5 s before the policy flies
WARMUP_ACTION = -0.5        # that 25 % motor command as a normalized action: (a + 1) / 2 = 0.25
POS_ERROR_CLIP_M = 0.5      # rlt.pdlp: position error fed to the policy is clipped to +-0.5 m per axis
VEL_ERROR_CLIP_MS = 2.0     # rlt.vdlp: velocity error clipped to +-2 m/s per axis

# cfclient LPS-tab export of the anchors in use: all 8 anchors, TDoA2 from 2026-10-12, TWR since 2026-10-30 (same
# positions; the mode each run flew is in its meta.json). Earlier layouts:
# ../new_anchor_pos.yaml (7 anchors, anchor 3 broken, TWR) and ~/locpos.yaml (the original 8, TWR)
DEFAULT_ANCHORS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), os.pardir,
                                                "new_lps_anchors.yaml"))
RUNS_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "runs")

OK, LAND, BLIND, KILL = "ok", "land", "blind", "kill"  # BLIND: land without a usable state estimate


# --------------------------------------------------------------------------- anchors and geofence

def load_anchor_table(path=DEFAULT_ANCHORS):
    """{anchor id: (x, y, z)} from cfclient's LPS-tab export: {id: {x: .., y: .., z: ..}}."""
    import yaml
    with open(os.path.expanduser(path)) as f:
        data = yaml.safe_load(f)
    return {int(k): (float(data[k]["x"]), float(data[k]["y"]), float(data[k]["z"])) for k in sorted(data)}


def load_anchors(path=DEFAULT_ANCHORS):
    """Anchor positions (N x 3)."""
    return np.array(list(load_anchor_table(path).values()), dtype=float)


@dataclass
class Geofence:
    """Axis-aligned flight box inset from the anchor box (LPS accuracy degrades outside the anchors)."""
    lo: np.ndarray
    hi: np.ndarray

    @classmethod
    def from_anchors(cls, anchors, margin=0.5, z_max=1.5):
        """`margin` inside the anchors. With anchors at two heights (floor and ceiling), x and y are limited to
        the area both layers enclose: outside it one layer is missing and the height estimate degrades."""
        lo, hi = anchors.min(axis=0), anchors.max(axis=0)
        mid = (lo[2] + hi[2]) / 2
        layers = [anchors[anchors[:, 2] < mid], anchors[anchors[:, 2] >= mid]]
        if hi[2] - lo[2] > 1.0 and all(len(layer) >= 2 for layer in layers):
            lo = np.maximum(layers[0].min(axis=0), layers[1].min(axis=0))
            hi = np.minimum(layers[0].max(axis=0), layers[1].max(axis=0))
        lo, hi = lo + margin, hi - margin
        lo[2] = -0.3  # 0.3 m below the floor, measured from the floor reading (measure_from_floor)
        hi[2] = min(anchors[:, 2].max() - margin, z_max)
        return cls(lo, hi)

    def measure_from_floor(self, floor_z):
        """Count the geofence's floor and ceiling from the height LPS reads on the floor at take-off, like the mission
        heights: that reading is rarely 0 (TWR read 0.1-0.2 m, TDoA2 -0.33 m)."""
        self.lo[2] += floor_z
        self.hi[2] += floor_z

    def contains(self, p, slack=0.0):
        p = np.asarray(p, dtype=float)
        return bool(np.all(p >= self.lo - slack) and np.all(p <= self.hi + slack))

    def __str__(self):
        return (f"x [{self.lo[0]:.2f}, {self.hi[0]:.2f}]  y [{self.lo[1]:.2f}, {self.hi[1]:.2f}]  "
                f"z [{self.lo[2]:.2f}, {self.hi[2]:.2f}] m")


# --------------------------------------------------------------------------- missions

@dataclass
class Segment:
    """A straight move from start to end (a hold when they are equal), from rest to rest."""
    phase: str
    duration: float
    start: np.ndarray
    end: np.ndarray
    profile: str = "minjerk"  # or "hlc": the high-level commander's 7th-order go_to/takeoff/land profile

    def sample(self, t):
        """(position, velocity, acceleration) at t into the segment."""
        s = min(max(t / self.duration, 0.0), 1.0)
        if self.profile == "hlc":  # planner.c piecewise_plan_7th_order_no_jerk from rest to rest
            p = s**4 * (35 - 84 * s + 70 * s**2 - 20 * s**3)
            dp = s**3 * (140 - 420 * s + 420 * s**2 - 140 * s**3)
            ddp = s**2 * (420 - 1680 * s + 2100 * s**2 - 840 * s**3)
        else:
            p = s**3 * (10 - 15 * s + 6 * s**2)
            dp = s**2 * (30 - 60 * s + 30 * s**2)
            ddp = s * (60 - 180 * s + 120 * s**2)
        delta = self.end - self.start
        return self.start + delta * p, delta * dp / self.duration, delta * ddp / self.duration**2

    def points(self):
        return [self.start, self.end]


class CurveSegment:
    """Follows f(t) -> (position, velocity, acceleration) for `duration` seconds."""

    def __init__(self, phase, duration, f):
        self.phase, self.duration, self.f = phase, duration, f
        self.start = np.asarray(f(0.0)[0], dtype=float)
        self.end = np.asarray(f(duration)[0], dtype=float)

    def sample(self, t):
        return self.f(min(max(t, 0.0), self.duration))

    def points(self):
        return [self.f(t)[0] for t in np.linspace(0.0, self.duration, int(self.duration / 0.05) + 2)]


def move_time(a, b, v_max, t_min=1.0):
    """Duration of a minimum-jerk move whose peak speed (1.875 * distance / T) equals v_max."""
    return max(t_min, 1.875 * float(np.linalg.norm(np.asarray(b) - np.asarray(a))) / v_max)


def ramped_progress(t, cruise, ramp):
    """Progress along a curve that speeds up smoothly from rest for `ramp` s, runs at rate 1, and slows down to
    rest over the last `ramp` s; it covers `cruise` units in cruise + ramp seconds.
    Returns (progress, rate, d rate / dt)."""
    end = cruise + ramp
    if t < ramp:
        u = t / ramp
        return ramp * (u**3 - u**4 / 2), 3 * u**2 - 2 * u**3, (6 * u - 6 * u**2) / ramp
    if t > end - ramp:
        u = max(end - t, 0.0) / ramp
        return cruise - ramp * (u**3 - u**4 / 2), 3 * u**2 - 2 * u**3, -(6 * u - 6 * u**2) / ramp
    return ramp / 2 + t - ramp, 1.0, 0.0


# The demos in ../crazyflie/demo, as the high-level commander flew them on the stock firmware:
# lps_positions.py's 7 waypoints as offsets from its take-off point (2.50, 3.36): +1.2 m in x, then clockwise around a
# 2 x 2 m square, and back to the take-off point. Every mission is flown relative to wherever the drone takes off.
RECTANGLE_OFFSETS = [(1.2, 0.0), (1.2, -1.0), (-0.8, -1.0), (-0.8, 1.0), (1.2, 1.0), (1.2, 0.0), (0.0, 0.0)]
# Short version (2026-10-13, about as long as the hover): the demo's shape at half size (a 1 x 1 m square), 3 s moves
# and 1 s holds, so the peak speed is the demo's 0.73 m/s; the demo itself used scale 1, 6 s moves and 6 s holds.
RECTANGLE_SCALE, RECTANGLE_MOVE_S, RECTANGLE_HOLD_S = 0.5, 3.0, 1.0
FIGURE8_BEZIER = [  # eight_figure_sajid.py: x and y control points P1..P3 of each cubic piece (P0 = previous end)
    ((0.0, 1.0, 1.0), (0.0, 0.9, 0.0)),
    ((1.0, 0.5, 0.0), (-0.9, -0.5, 0.0)),
    ((-0.5, -1.0, -1.0), (0.5, 0.9, 0.0)),
    ((-1.0, 0.0, 0.0), (-0.9, 0.0, 0.0)),
]
DEMO_HEIGHT = {"rectangle": 1.0, "figure8": 1.0, "helix": 0.5}  # the rectangle demo flew at 1.5 m; the short
# version flies at the hover's 1.0 m
DEMO_PERIOD = {"figure8": 8.0, "helix": 8.0, "lissajous": 10.0}  # s per lap / per turn


def figure8_curve(origin, period, laps, scale):
    """eight_figure_sajid.py: 4 cubic Bezier pieces, starting and ending at rest at `origin` (x +-1 m, y +-0.54 m)."""
    pieces, p0 = [], np.zeros(2)
    for xs, ys in FIGURE8_BEZIER:
        pts = np.array([p0, *zip(xs, ys)])
        pieces.append(pts * scale)
        p0 = pts[3]
    ts = period / len(pieces)

    def f(t):
        k = min(int(t / ts), len(pieces) * laps - 1)
        u = min(t / ts - k, 1.0)
        b0, b1, b2, b3 = pieces[k % len(pieces)]
        pos = (1 - u)**3 * b0 + 3 * (1 - u)**2 * u * b1 + 3 * (1 - u) * u**2 * b2 + u**3 * b3
        vel = 3 * ((1 - u)**2 * (b1 - b0) + 2 * (1 - u) * u * (b2 - b1) + u**2 * (b3 - b2)) / ts
        acc = 6 * ((1 - u) * (b2 - 2 * b1 + b0) + u * (b3 - 2 * b2 + b1)) / ts**2
        return origin + [pos[0], pos[1], 0.0], np.array([vel[0], vel[1], 0.0]), np.array([acc[0], acc[1], 0.0])
    return period * laps, f


def helix_curve(start, radius, climb, turns, period, ramp=2.0):
    """helix_figure_sajid.py as the smooth curve its 72 short go_to steps approximate: counter-clockwise turns
    around a centre `radius` behind `start` in x, climbing `climb` in total, yaw held at 0."""
    w, cruise = 2 * math.pi / period, turns * period
    total = w * cruise

    def f(t):
        s, r, dr = ramped_progress(t, cruise, ramp)
        th, dth, ddth = w * s, w * r, w * dr
        c, sn = math.cos(th), math.sin(th)
        pos = start + [radius * (c - 1), radius * sn, climb * th / total]
        vel = np.array([-radius * sn * dth, radius * c * dth, climb * dth / total])
        acc = np.array([-radius * (sn * ddth + c * dth**2), radius * (c * ddth - sn * dth**2), climb * ddth / total])
        return pos, vel, acc
    return cruise + ramp, f


def lissajous_curve(origin, period, laps, scale, ramp=2.0):
    """The papers' figure-eight (rl_tools_controller.c FIGURE_EIGHT): x = s cos(phi), y = s sin(2 phi) / 2,
    phi = 2 pi t / T + pi / 2, so it starts and ends at `origin`; speeds up and slows down over `ramp` s."""
    w, cruise = 2 * math.pi / period, laps * period

    def f(t):
        s, r, dr = ramped_progress(t, cruise, ramp)
        ph, dph, ddph = w * s + math.pi / 2, w * r, w * dr
        pos = origin + [scale * math.cos(ph), scale * math.sin(2 * ph) / 2, 0.0]
        vel = np.array([-scale * math.sin(ph) * dph, scale * math.cos(2 * ph) * dph, 0.0])
        acc = np.array([-scale * (math.cos(ph) * dph**2 + math.sin(ph) * ddph),
                        scale * (-2 * math.sin(2 * ph) * dph**2 + math.cos(2 * ph) * ddph), 0.0])
        return pos, vel, acc
    return cruise + ramp, f


class Mission:
    def __init__(self, segments, ground_z, t_offset=0.0, name="", scored=(), origin=None):
        self.segments = segments
        self.origin = origin      # the take-off point every target is relative to
        self.ground_z = ground_z
        self.t_offset = t_offset
        self.duration = sum(s.duration for s in segments)
        self.name = name          # mission + parameters: runs with the same name are directly comparable
        self.scored = scored      # phases whose tracking error is the mission's score

    def sample(self, t):
        """(phase, position, velocity, acceleration) at flight time t; 'done' after the last segment."""
        t -= self.t_offset
        for seg in self.segments:
            if t < seg.duration:
                return (seg.phase, *seg.sample(t))
            t -= seg.duration
        return "done", self.segments[-1].end.copy(), np.zeros(3), np.zeros(3)

    def outside(self, fence):
        """Mission points outside the fence (straight segments: endpoints; curves: sampled every 0.05 s)."""
        return [p for s in self.segments for p in s.points() if not fence.contains(p)]

    def landing_from(self, pos, t_now, v_land=0.3, below=0.1):
        """Abort: descend straight down from `pos` to `below` m under the take-off height, so the drone reaches the
        floor even if its height estimate has drifted (LPS lost, or no estimate at all), and settle."""
        pos = np.asarray(pos, dtype=float).copy()
        ground = np.array([pos[0], pos[1], self.ground_z - below])
        return Mission([Segment("land", move_time(pos, ground, v_land, 1.5), pos, ground),
                        Segment("settle", 0.5, ground, ground)], self.ground_z, t_offset=t_now)

    def describe(self):
        lines, t = [f"  {self.name}, scored on: {', '.join(self.scored)}"], 0.0
        o = np.zeros(3) if self.origin is None else self.origin
        if self.origin is not None:
            lines.append(f"  origin = take-off point ({o[0]:.2f}, {o[1]:.2f}, {o[2]:.2f}); targets relative to it:")
        for s in self.segments:
            t += s.duration
            d = s.end - o
            lines.append(f"  {s.phase:9s} until t={t:5.1f} s  -> ({d[0]:+.2f}, {d[1]:+.2f}, {d[2]:+.2f})")
        return "\n".join(lines)


def build_mission(kind, start, height=None, hover_time=5.0, side=1.0, v_max=0.3, waypoints=None,
                  period=None, laps=1, scale=1.0, radius=0.5, climb=0.8, turns=2.0):
    """A mission that starts and ends on the ground at `start` (the estimated take-off position). Every target is
    relative to `start`: offsets in x and y, heights above the floor reading.

    hover / square / waypoints: our own missions. rectangle / figure8 / helix: the stock-firmware demos in
    ../crazyflie/demo with their geometry, heights and timing. lissajous: the papers' figure-eight benchmark.
    Take-off and landing are the same slow climb and descent for every mission and are never scored.
    """
    height = DEMO_HEIGHT.get(kind, 0.5) if height is None else height
    period = DEMO_PERIOD.get(kind, 8.0) if period is None else period
    ground = np.asarray(start, dtype=float).copy()
    air = ground + [0.0, 0.0, height]
    segs = [Segment("spinup", 1.5, ground, ground),  # 0.5 s motor warm-up, then the policy idles on the ground
            Segment("takeoff", move_time(ground, air, 0.25, 2.5), ground, air),
            Segment("hover", hover_time, air, air)]
    if kind == "hover":
        name, scored = f"hover {height:g} m {hover_time:g} s", ("hover",)
    elif kind in ("square", "waypoints", "rectangle"):
        if kind == "square":
            h = side / 2
            path = [air + [h, h, 0], air + [-h, h, 0], air + [-h, -h, 0], air + [h, -h, 0], air + [h, h, 0], air]
            name = f"square {side:g} m at {height:g} m, {v_max:g} m/s"
        elif kind == "waypoints":
            path = [ground + np.asarray(w, dtype=float) for w in waypoints] + [air]
            name = "waypoints " + " ".join(f"({w[0]:+g},{w[1]:+g},{w[2]:g})" for w in waypoints) + f", {v_max:g} m/s"
        else:
            path = [air + [RECTANGLE_SCALE * dx, RECTANGLE_SCALE * dy, 0.0] for dx, dy in RECTANGLE_OFFSETS]
            name = (f"rectangle {2 * RECTANGLE_SCALE:g}x{2 * RECTANGLE_SCALE:g} m at {height:g} m, "
                    f"{RECTANGLE_MOVE_S:g} s moves + {RECTANGLE_HOLD_S:g} s holds")
        prev = air
        for i, p in enumerate(path, 1):
            if kind == "rectangle":
                segs.append(Segment(f"goto{i}", RECTANGLE_MOVE_S, prev, p, profile="hlc"))
                segs.append(Segment(f"hold{i}", RECTANGLE_HOLD_S, p, p))
            else:
                segs.append(Segment(f"goto{i}", move_time(prev, p, v_max), prev, p))
                segs.append(Segment(f"hold{i}", 2.0, p, p))
            prev = p
        scored = tuple(s.phase for s in segs[3:])
        if np.linalg.norm(prev - air) > 0.05:  # waypoints that do not end above the take-off point
            segs.append(Segment("return", move_time(prev, air, v_max), prev, air))
            segs.append(Segment("hold", 2.0, air, air))
    else:
        if kind == "figure8":
            duration, f = figure8_curve(air, period, laps, scale)
            name = f"figure8 x{scale:g} at {height:g} m, {period:g} s/lap x{laps}"
        elif kind == "helix":
            duration, f = helix_curve(air, radius, climb, turns, period)
            name = f"helix r{radius:g} m {height:g}->{height + climb:g} m, {turns:g} turns of {period:g} s"
        elif kind == "lissajous":
            duration, f = lissajous_curve(air, period, laps, scale)
            name = f"lissajous x{scale:g} at {height:g} m, {period:g} s/lap x{laps}"
        else:
            raise ValueError(f"unknown mission {kind}")
        segs.append(CurveSegment(kind, duration, f))
        scored = (kind,)
        top = segs[-1].end
        segs.append(Segment("hold", 2.0, top, top))
        if np.linalg.norm(top - air) > 0.05:  # the helix ends higher than it started
            segs.append(Segment("descend", move_time(top, air, 0.25, 2.5), top, air))
    segs.append(Segment("land", move_time(air, ground, 0.25, 2.5), air, ground))
    segs.append(Segment("settle", 0.5, ground, ground))
    return Mission(segs, ground_z=ground[2], name=name, scored=scored, origin=ground)


MISSIONS = ["hover", "square", "waypoints", "rectangle", "figure8", "helix", "lissajous"]


def add_mission_args(parser):
    g = parser.add_argument_group("mission (same flags for fly_lps.py and sim_lps.py)")
    g.add_argument("--mission", choices=MISSIONS, default="hover",
                   help="rectangle, figure8, helix: the demos in ../crazyflie/demo; lissajous: the papers' figure-eight")
    g.add_argument("--height", type=float, help="take-off height above the start point [m] (default 0.5; "
                                                "rectangle 1.0, figure8 1.0, helix 0.5)")
    g.add_argument("--hover-time", type=float, default=5.0, help="hover after take-off [s]")
    g.add_argument("--side", type=float, default=1.0, help="square side length [m]")
    g.add_argument("--v-max", type=float, default=0.3, help="peak speed between waypoints [m/s]")
    g.add_argument("--waypoint", type=float, nargs=3, action="append", metavar=("DX", "DY", "H"),
                   help="--mission waypoints: offset from the take-off point and height above it [m] (repeat)")
    g.add_argument("--period", type=float, help="s per lap (figure8 8, lissajous 10) or per turn (helix 8)")
    g.add_argument("--laps", type=int, default=1, help="figure8 / lissajous laps")
    g.add_argument("--scale", type=float, default=1.0, help="figure8 / lissajous size (1 = x +-1 m)")
    g.add_argument("--radius", type=float, default=0.5, help="helix radius [m]")
    g.add_argument("--climb", type=float, default=0.8, help="helix climb [m]")
    g.add_argument("--turns", type=float, default=2.0, help="helix turns")
    g.add_argument("--anchors", default=DEFAULT_ANCHORS,
                   help="cfclient LPS anchor export (default ../new_lps_anchors.yaml)")
    g.add_argument("--margin", type=float, default=0.5, help="geofence inset from the anchor box [m]")
    g.add_argument("--z-max", type=float, default=1.5, help="geofence ceiling [m]")


def mission_from_args(args, start):
    if args.mission == "waypoints" and not args.waypoint:
        raise SystemExit("--mission waypoints needs at least one --waypoint DX DY H")
    return build_mission(args.mission, start, args.height, args.hover_time, args.side, args.v_max, args.waypoint,
                         args.period, args.laps, args.scale, args.radius, args.climb, args.turns)


# --------------------------------------------------------------------------- safety

@dataclass
class Estimate:
    t: float              # when it was received (backend clock)
    pos: np.ndarray       # m, LPS frame
    vel: np.ndarray       # m/s
    rpy: np.ndarray       # roll, pitch, yaw in degrees
    vbat: float = math.nan


@dataclass
class SafetyLimits:
    """What ends a mission early. Every problem lands the drone (the user's request, 2026-10-26, and again 2026-11-04);
    the motors are cut only when a landing cannot work: a drone upside down, one lying tilted on the floor after a
    crash, one still getting away from its landing path (or whose estimate jumped metres at once), or a second Ctrl-C.
    A lost radio link cannot be landed from here: the drone's keep-alive timeout stops its motors."""
    # Checks that only print a notice the first time they fire, and let the flight go on. None since 2026-11-04 (the
    # user's choice: every safety problem lands). From 2026-10-30 to then: no state estimate, 2 m away, 1.5 m off target
    report_only: frozenset = frozenset()
    fence_slack: float = 0.3      # m beyond the geofence -> land (on again 2026-11-04, the user's choice; off since
    # 2026-10-12. The pre-flight check refuses missions that leave the geofence, so a flight that does is off course)
    max_tilt_deg: float = 90.0    # roll or pitch beyond this: upside down, its thrust drives it into the floor -> cut
    # the motors. Below it nothing happens in the air (the user's choice, 2026-10-26; the learned policies were
    # trained from starts tilted up to 90 deg. Until then 60 deg ended the flight)
    crash_tilt_deg: float = 60.0  # tilted beyond this ...
    crash_height: float = 0.2     # ... within this many m of the floor ...
    crash_s: float = 0.5          # ... for this long -> crashed onto its side: cut the motors (it is already down)
    max_error: float = 1.5        # m from the setpoint -> land (the user's choice, 2026-10-26; Block A and the first
    # L2F flights used 1.0 m, which cut the motors)
    runaway_error: float = 2.0    # m from the setpoint -> cut the motors: by then the setpoint is the landing path and
    # the drone is flying away from it
    stale_s: float = 1.0          # no state estimate for this long -> blind landing: keep streaming a descent from
    # the last known position (the user's choice, 2026-10-26, was 0.5 s; works while the radio still carries
    # setpoints, a lost link stops the motors onboard)
    max_pos_std: float = 0.15     # m: the onboard filter's position uncertainty (normal TDoA2 flight: 3-5 cm). Above
    lps_lost_s: float = 0.3       # it for this long the LPS deck is not getting anchor measurements -> land
    min_vbat: float = 3.0         # V while flying, for low_vbat_s -> land before the firmware switches the drone off
    low_vbat_s: float = 1.0       # (after 5 s below 3.0 V: a power-off in the air, not a landing). 2026-11-04, the
    # user's choice; was 2.5 V, which in practice never fired. A weak battery sags to 3.1-3.3 V in a hover


def position_std(extra):
    """The onboard Kalman filter's largest position standard deviation [m]; 0 when it is not logged."""
    extra = extra or {}
    var = [v for v in (extra.get(k, math.nan) for k in ("varPX", "varPY", "varPZ")) if math.isfinite(v)]
    return math.sqrt(max(max(var), 0.0)) if var else 0.0


class SafetyMonitor:
    def __init__(self, fence, limits=None):
        self.fence = fence
        self.lim = limits or SafetyLimits()
        self.ground_z = None  # the floor reading at take-off (set by run_mission), for the crash check
        self.notices = []  # (time, reason): report-only checks that fired, the first time each did
        self._noticed = set()
        self.reset()

    def reset(self):
        self._crash_since = self._uncertain_since = self._low_vbat_since = None

    def _act(self, kind, verdict, now, why):
        """`verdict` from a check that acts; a report-only one notes its first firing and lets the flight go on."""
        if kind not in self.lim.report_only:
            return verdict, why
        if kind not in self._noticed:
            self._noticed.add(kind)
            self.notices.append((now, why))
        return None

    def check(self, now, est, ref, phase, extra=None):
        """(OK | LAND | BLIND | KILL, reason) for the latest estimate against the current setpoint. BLIND: there is no
        usable estimate, so land without feedback. `extra` carries the filter variances (varPX, varPY, varPZ)."""
        lim = self.lim
        if est is None:
            return BLIND, "no state estimate from the drone"
        if not np.all(np.isfinite(est.pos)):
            return BLIND, "invalid state estimate"
        verdicts = []  # in order of precedence: the first one that acts is returned
        if now - est.t > lim.stale_s:
            verdicts.append(self._act("no state estimate", BLIND, now, "no state estimate from the drone"))
        tilt = max(abs(est.rpy[0]), abs(est.rpy[1]))
        if tilt > lim.max_tilt_deg:
            verdicts.append(self._act("upside down", KILL, now, f"upside down (tilted {tilt:.0f} deg)"))
        on_floor = self.ground_z is not None and est.pos[2] < self.ground_z + lim.crash_height
        if tilt > lim.crash_tilt_deg and on_floor:
            if self._crash_since is None:
                self._crash_since = now
            if now - self._crash_since > lim.crash_s:
                verdicts.append(self._act("crashed", KILL, now, f"crashed (lying tilted {tilt:.0f} deg on the floor)"))
        else:
            self._crash_since = None
        err = float(np.linalg.norm(est.pos - ref))
        if err > lim.runaway_error:
            verdicts.append(self._act("flying away", KILL, now, f"flying away ({err:.2f} m from the setpoint)"))
        if err > lim.max_error:
            verdicts.append(self._act("off target", LAND, now, f"{err:.2f} m from the setpoint"))
        if lim.fence_slack is not None and not self.fence.contains(est.pos, lim.fence_slack):
            verdicts.append((LAND, f"left the geofence at ({est.pos[0]:.2f}, {est.pos[1]:.2f}, {est.pos[2]:.2f})"))
        std = position_std(extra)
        if std > lim.max_pos_std:
            if self._uncertain_since is None:
                self._uncertain_since = now
            if now - self._uncertain_since > lim.lps_lost_s:
                verdicts.append(self._act("LPS lost", LAND, now, f"LPS lost (position uncertainty {100 * std:.0f} cm)"))
        else:
            self._uncertain_since = None
        if phase not in ("spinup", "settle") and est.vbat < lim.min_vbat:
            if self._low_vbat_since is None:
                self._low_vbat_since = now
            if now - self._low_vbat_since > lim.low_vbat_s:
                verdicts.append((LAND, f"battery {est.vbat:.2f} V"))
        else:
            self._low_vbat_since = None
        return next((v for v in verdicts if v is not None), (OK, ""))


# --------------------------------------------------------------------------- the flight loop

def run_mission(backend, mission, monitor, log=None, rate_hz=50.0, quiet=False):
    """Stream setpoints (+ keep-alives on the rl-tools firmware) until the mission ends, then release the motors.

    The backend provides now(), wait_until(t), estimate() -> Estimate | None, send(pos, vel, acc, phase),
    release(kill) and extra() -> dict. A problem lands the drone (see SafetyLimits); without a state estimate the
    landing is blind: the descent is streamed from the last known position. Ctrl-C lands; a second Ctrl-C cuts the
    motors. Report-only checks (SafetyLimits.report_only) print a notice and the flight goes on. Returns
    'completed', 'landed early: <why>', 'stopped before take-off: <why>', 'motors cut: <why>' or
    'radio link lost: ...'.
    """
    period = 1.0 / rate_hz
    monitor.ground_z = mission.ground_z
    t0 = backend.now()
    active, result, k, next_status, est, notices_shown = mission, "completed", 0, 0.0, None, 0
    try:
        while True:
            try:
                t = backend.now() - t0
                if getattr(backend, "link_lost", None):  # nothing sent reaches the drone, whose keep-alive timeout
                    result = "radio link lost: the drone stopped its motors itself"  # has stopped its motors
                    if not quiet:
                        print(f"\n!! {result}")
                    break
                est = backend.estimate()
                phase, ref, vref, aref = active.sample(t)
                if phase == "done":
                    break
                verdict, why = monitor.check(backend.now(), est, ref, phase, backend.extra())
                for _, noticed in monitor.notices[notices_shown:]:
                    if not quiet:
                        print(f"\n!! {noticed} (report only: the flight goes on)")
                notices_shown = len(monitor.notices)
                if verdict == KILL:
                    result = f"motors cut: {why}"
                    if not quiet:
                        print(f"\n!! {result}")
                    break
                if verdict in (LAND, BLIND) and active is mission:  # once landing, keep landing
                    if phase == "spinup" or est is None:  # still on the ground, motors idling: just stop them
                        result = f"stopped before take-off: {why}"
                        if not quiet:
                            print(f"\n!! {result}")
                        break
                    blind = verdict == BLIND
                    result = f"landed early: {why}" + (" (blind landing)" if blind else "")
                    if not quiet:
                        print(f"\n!! {why} -> " + ("blind landing from the last known position" if blind else "landing")
                              + " (let it land; Ctrl-C now cuts the motors)")
                    active = mission.landing_from(est.pos, t)
                    monitor.reset()
                    continue
                backend.send(ref, vref, aref, phase)
                if log is not None:
                    log.write(t, phase, ref, vref, est, backend.extra())
                if not quiet and t >= next_status:
                    err = np.linalg.norm(est.pos - ref)
                    vbat = f"  vbat={est.vbat:4.2f} V" if math.isfinite(est.vbat) else ""
                    print(f"\r  t={t:5.1f}s {phase:8s} pos=({est.pos[0]:5.2f}, {est.pos[1]:5.2f}, {est.pos[2]:5.2f})"
                          f"  err={err:4.2f} m{vbat} ", end="", flush=True)
                    next_status += 0.5
                k += 1
                backend.wait_until(t0 + k * period)
            except KeyboardInterrupt:
                if active is mission and est is not None:
                    result = "landed early: Ctrl-C"
                    print("\n!! Ctrl-C -> landing (Ctrl-C again cuts the motors)")
                    active = mission.landing_from(est.pos, backend.now() - t0)
                    monitor.reset()
                else:
                    result = "motors cut: Ctrl-C"
                    print(f"\n!! {result}")
                    break
    finally:
        backend.release(kill=result.startswith("motors cut"))
        if not quiet:
            print()
    return result


# --------------------------------------------------------------------------- logging and plots

class FlightLog:
    BASE = ["t", "phase", "ref_x", "ref_y", "ref_z", "ref_vx", "ref_vy", "ref_vz",
            "est_x", "est_y", "est_z", "est_vx", "est_vy", "est_vz", "roll", "pitch", "yaw", "vbat"]

    def __init__(self, path=None, extra_fields=()):
        """Keeps every row in memory; also writes a CSV if `path` is given."""
        self.fields = self.BASE + list(extra_fields)
        self.rows = []
        self.path = path
        self._file = None
        if path:
            os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
            self._file = open(path, "w", newline="")
            self._writer = csv.writer(self._file)
            self._writer.writerow(self.fields)

    def write(self, t, phase, ref, vref, est, extra):
        nan3 = [math.nan] * 3
        row = [t, phase, *ref, *vref,
               *(est.pos if est else nan3), *(est.vel if est else nan3), *(est.rpy if est else nan3),
               est.vbat if est else math.nan]
        row += [extra.get(k, math.nan) for k in self.fields[len(self.BASE):]]
        self.rows.append(row)
        if self._file:
            self._writer.writerow([v if isinstance(v, str) else f"{float(v):.4f}" for v in row])

    def close(self):
        if self._file:
            self._file.close()
            self._file = None

    def columns(self):
        cols = {name: [r[i] for r in self.rows] for i, name in enumerate(self.fields)}
        return {k: (v if k == "phase" else np.asarray(v, dtype=float)) for k, v in cols.items()}


def read_log(path):
    with open(path) as f:
        rows = list(csv.DictReader(f))
    return {k: ([r[k] for r in rows] if k == "phase" else np.array([float(r[k]) for r in rows]))
            for k in rows[0]}


def tracking_stats(cols, source="est", phases=("hover",)):
    """RMS and max distance between `source` (est or true) and the setpoint over the given phases."""
    pos = np.stack([cols[f"{source}_x"], cols[f"{source}_y"], cols[f"{source}_z"]], axis=1)
    ref = np.stack([cols["ref_x"], cols["ref_y"], cols["ref_z"]], axis=1)
    err = np.linalg.norm(pos - ref, axis=1)
    mask = np.array([p in phases for p in cols["phase"]])
    if not mask.any():
        return math.nan, math.nan
    return float(np.sqrt(np.mean(err[mask] ** 2))), float(np.max(err[mask]))


def score(cols, scored, source="est"):
    """Tracking error over the scored phases, in metres: RMS (3-D, horizontal, vertical), max, and seconds."""
    d = np.stack([cols[f"{source}_{k}"] - cols[f"ref_{k}"] for k in "xyz"], axis=1)
    mask = np.array([p in scored for p in cols["phase"]]) & np.all(np.isfinite(d), axis=1)
    if not mask.any():
        return dict(rms=math.nan, rms_xy=math.nan, rms_z=math.nan, max=math.nan, seconds=0.0)
    d = d[mask]
    t = cols["t"][mask]
    return dict(rms=float(np.sqrt(np.mean(np.sum(d**2, axis=1)))),
                rms_xy=float(np.sqrt(np.mean(np.sum(d[:, :2]**2, axis=1)))),
                rms_z=float(np.sqrt(np.mean(d[:, 2]**2))),
                max=float(np.max(np.linalg.norm(d, axis=1))),
                seconds=float(t[-1] - t[0]))


def unique_dir(path):
    """`path`, or path_2, path_3, ... if a run folder of that name already exists."""
    k, candidate = 2, path
    while os.path.exists(candidate):
        candidate, k = f"{path}_{k}", k + 1
    return candidate


def write_meta(out_dir, **meta):
    """meta.json next to flight.csv: what flew what, for compare_flights.py."""
    import json
    os.makedirs(out_dir, exist_ok=True)
    with open(os.path.join(out_dir, "meta.json"), "w") as f:
        json.dump(meta, f, indent=2)


def plot_flight(cols, out_png, anchors=None, fence=None, title=""):
    """x/y/z against time (setpoint, LPS estimate, and ground truth in the sim) plus a top view."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle

    t, phases = cols["t"], cols["phase"]
    fig, axes = plt.subplots(2, 2, figsize=(13, 8))
    changes = [i for i in range(1, len(phases)) if phases[i] != phases[i - 1]]
    for ax, k in zip((axes[0, 0], axes[0, 1], axes[1, 0]), "xyz"):
        ax.plot(t, cols[f"ref_{k}"], "k--", lw=1, label="setpoint")
        ax.plot(t, cols[f"est_{k}"], color="C0", lw=1.2, label="LPS estimate")
        if f"true_{k}" in cols:
            ax.plot(t, cols[f"true_{k}"], color="C1", lw=1, label="true (sim)")
        for i in changes:
            ax.axvline(t[i], color="0.85", lw=0.8, zorder=0)
        ax.set_xlabel("t [s]")
        ax.set_ylabel(f"{k} [m]")
        ax.grid(alpha=0.3)
    for i in [0] + changes:
        axes[1, 0].annotate(phases[i], (t[i], 1.0), xycoords=("data", "axes fraction"), fontsize=7,
                            rotation=90, va="top", ha="right", color="0.4")
    axes[0, 0].legend(fontsize=8, loc="best")

    ax = axes[1, 1]  # top view, zoomed on the flight
    xy = np.concatenate([np.stack([cols[f"{s}_x"], cols[f"{s}_y"]], 1) for s in ("ref", "est")])
    xy = xy[np.all(np.isfinite(xy), axis=1)]
    lo, hi = xy.min(axis=0) - 0.4, xy.max(axis=0) + 0.4
    if fence is not None:
        ax.add_patch(Rectangle(fence.lo[:2], *(fence.hi[:2] - fence.lo[:2]), fill=False, ls=":", color="C3",
                               label="geofence"))
    if anchors is not None:
        shown = [i for i, a in enumerate(anchors) if np.all(a[:2] >= lo) and np.all(a[:2] <= hi)]
        if shown:
            ax.scatter(anchors[shown, 0], anchors[shown, 1], marker="^", color="C2", label="anchors")
    ax.plot(cols["ref_x"], cols["ref_y"], "k--", lw=1, label="setpoint")
    ax.plot(cols["est_x"], cols["est_y"], color="C0", lw=1, label="LPS estimate")
    if "true_x" in cols:
        ax.plot(cols["true_x"], cols["true_y"], color="C1", lw=1, label="true (sim)")
    ax.set_xlim(lo[0], hi[0])
    ax.set_ylim(lo[1], hi[1])
    ax.set_aspect("equal")
    ax.set_xlabel("x [m]")
    ax.set_ylabel("y [m]")
    ax.grid(alpha=0.3)
    ax.legend(fontsize=8, loc="best")
    fig.suptitle(title)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)
