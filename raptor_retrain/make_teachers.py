#!/usr/bin/env python3
"""Teacher definitions around the real drone. Each teacher is one fixed drone + one reference trajectory.
Usage: make_teachers.py <run folder> <number of teachers>"""
import json, math, os, random, sys
run, N = sys.argv[1], int(sys.argv[2])
ROOT = os.path.expanduser("~/RL_Project/raptor_retrain")
TEMPLATE = f"{ROOT}/rl_tools/src/raptor/dynamics_parameters/0.json"   # randomization off, right file layout
MODEL = f"{ROOT}/rl_tools/src/raptor/registry/crazyflie.json"
G = 9.81
MASS = 0.03423                       # weighed by the user 2026-11-06: Loco deck, 350 mAh battery, rubber
TW_RANGE = (1.25, 2.2)               # hover logs: 1.34 at 3.2 V under load, 1.9-2.1 at 3.7 V; teachers too weak to fly are dropped later
MOTOR_MEASURED = (0.94, 1.10, 0.94, 1.02)   # thrust per motor relative to the mean, from each motor's share in hover
J_MODEL = (9.416556729130406e-06, 9.644051701582312e-06, 1.745951732253285e-05)   # JSON output rounds these, so not from the file
rng = random.Random(34)

def hover_command(c, weight):        # c = thrust curve per motor [N] = c0 + c1 u + c2 u^2
    return (-c[1] + math.sqrt(c[1] ** 2 - 4 * c[2] * (c[0] - weight / 4))) / (2 * c[2])

def drone(tw, motors, j_scale=(1.15, 1.15), torque=4.665e-3, torque_spread=(1, 1, 1, 1), tilt=None, rising=0.0555, falling=0.2494, mass=MASS):
    d = json.load(open(MODEL))["dynamics"]
    base = d["rotor_thrust_coefficients"][0]
    s = tw * mass * G / (4 * sum(base))             # full-command thrust / weight = tw
    d["mass"] = mass
    d["rotor_thrust_coefficients"] = [[c * s * m for c in base] for m in motors]
    d["rotor_torque_constants"] = [torque * x for x in torque_spread]
    d["rotor_time_constants_rising"] = [rising] * 4
    d["rotor_time_constants_falling"] = [falling] * 4
    j = (J_MODEL[0] * j_scale[0], J_MODEL[1] * j_scale[0], J_MODEL[2] * j_scale[1])
    d["J"] = [[j[0], 0, 0], [0, j[1], 0], [0, 0, j[2]]]
    d["J_inv"] = [[1 / j[0], 0, 0], [0, 1 / j[1], 0], [0, 0, 1 / j[2]]]
    if tilt:                                        # motors knocked slightly out of line: a steady yaw push
        d["rotor_thrust_directions"] = [[a / math.hypot(a, b, 1), b / math.hypot(a, b, 1), 1 / math.hypot(a, b, 1)] for a, b in tilt]
    d["hovering_throttle_relative"] = hover_command([c * s for c in base], mass * G)
    return d

def reference(kind, r, tw=2.0):
    interval = r.uniform(9, 12) if tw < 1.4 else r.uniform(6.5, 10)   # little thrust left for fast turns near the bottom of the range
    p = {"A": 0.0, "B": 0.0, "C": 0.0, "a": 1.0, "b": 1.0, "c": 1.0, "interval": interval, "ramp_duration": r.uniform(0, 2)}
    if kind == 1:   p.update(A=1.0, a=1.0, B=0.5, b=2.0)                          # the demo figure-8 (1.35 m/s peak at 6.5 s/lap)
    elif kind == 2: p.update(A=0.5, a=2.0, B=1.0, b=1.0)                          # the same, turned 90 degrees
    elif kind == 3: p.update(A=0.5, a=1.0, B=r.uniform(0.25, 0.5), b=2.0, C=0.2)  # smaller, with height changes
    return {"type": "LISSAJOUS", "lissajous": p}

def write(path, dynamics, tw, kind, r, init_angle=None):
    t = json.load(open(TEMPLATE))
    t["dynamics"] = dynamics
    t["disturbances"]["random_force"] = {"mean": 0.0, "std": 0.02 * MASS * G}     # 2 % of the weight, a steady push per episode
    t["trajectory_parameters"] = reference(kind, r, tw)
    i = t["mdp"]["init"]
    i["max_position"] = 0.3; i["max_linear_velocity"] = 0.5; i["max_angular_velocity"] = 1.0
    i["max_angle"] = init_angle or math.radians(30 if tw < 1.4 else 45 if tw < 1.6 else 60)
    t["mdp"]["termination"].update(position_threshold=1.0, linear_velocity_threshold=2.0, angular_velocity_threshold=35.0)
    json.dump(t, open(path, "w"))

os.makedirs(f"{run}/teachers", exist_ok=True); os.makedirs(f"{run}/src/raptor/registry", exist_ok=True)
tws = [TW_RANGE[0] + (TW_RANGE[1] - TW_RANGE[0]) * (i + rng.random()) / N for i in range(N)]
rng.shuffle(tws)
index = []
for i, tw in enumerate(tws):
    if i % 2:                                                                     # half around the measured imbalance, half anywhere
        m = [x * rng.uniform(0.96, 1.04) for x in MOTOR_MEASURED]
    else:
        m = [rng.uniform(0.9, 1.1) for _ in range(4)]
    mean = sum(m) / 4; m = [x / mean for x in m]
    d = drone(tw, m, j_scale=(rng.uniform(1.0, 1.4), rng.uniform(1.0, 1.3)), torque=4.665e-3 * rng.uniform(0.8, 1.2),
              torque_spread=[rng.uniform(0.9, 1.1) for _ in range(4)], tilt=[(rng.uniform(-.035, .035), rng.uniform(-.035, .035)) for _ in range(4)],
              rising=0.0555 * rng.uniform(0.75, 1.3), falling=0.2494 * rng.uniform(0.7, 1.2), mass=MASS * rng.uniform(0.98, 1.02))
    kind = i % 4
    write(f"{run}/teachers/{i}.json", d, tw, kind, rng)
    index.append(dict(id=i, tw=round(tw, 3), motors=[round(x, 3) for x in m], kind=kind))
json.dump(index, open(f"{run}/teachers_index.json", "w"), indent=0)
for name, tw in (("eval_tw140", 1.4), ("eval_tw160", 1.6), ("eval_tw200", 2.0)):   # fixed test drones, scored during distillation
    write(f"{run}/src/raptor/registry/{name}.json", drone(tw, MOTOR_MEASURED), tw, 1, rng)
print(f"{N} teachers in {run}/teachers, thrust-to-weight {min(tws):.2f}-{max(tws):.2f}")
