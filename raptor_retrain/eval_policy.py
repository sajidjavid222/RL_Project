#!/usr/bin/env python3
"""Head-to-head in the flight simulator: the RAPTOR on the drone against a new policy, on a model of the real drone.
Same firmware logic, LPS noise model, safety checks and missions as fly_lps.py. Usage:
    python3 eval_policy.py <checkpoint.h5> [--seeds 3] [--quick]"""
import argparse, itertools, json, math, os, statistics as st, sys, warnings
import numpy as np
warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.expanduser("~/RL_Project/lps_flight"))
os.chdir(os.path.expanduser("~/RL_Project/lps_flight"))
import h5py, l2f, sim_lps, foundation_policy
from lps_common import add_mission_args

MASS, G = 0.03423, 9.81
MOTORS = (0.94, 1.10, 0.94, 1.02)           # thrust per motor relative to the mean, from the hover logs
BASE = (0.00352526, 0.01437313, 0.09223048)
J = (9.416556729130406e-06, 9.644051701582312e-06, 1.745951732253285e-05)
DRONE = dict(tw=1.5)

class DroneBackend(sim_lps.SimBackend):
    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        p = self.params.parameters[0]
        j = json.loads(l2f.parameters_to_json(self.dev, self.env.environments[0], p))
        d = j["dynamics"]; s = DRONE["tw"] * MASS * G / (4 * sum(BASE))
        d["mass"] = MASS
        d["rotor_thrust_coefficients"] = [[c * s * m for c in BASE] for m in MOTORS]
        jj = [v * 1.15 for v in J[:2]] + [J[2] * 1.15]
        d["J"] = [[jj[0], 0, 0], [0, jj[1], 0], [0, 0, jj[2]]]
        d["J_inv"] = [[1 / jj[0], 0, 0], [0, 1 / jj[1], 0], [0, 0, 1 / jj[2]]]
        l2f.parameters_from_json(self.dev, self.env.environments[0], json.dumps(j), p)
        self.params.parameters = [p]
sim_lps.SimBackend = DroneBackend

def load_new(path):
    """foundation_policy.load for the newer checkpoint layout (example/inputs/0), with the same self-test."""
    with h5py.File(path, "r") as f:
        model = foundation_policy.layer_dispatch(f["actor"])
        x, y = f["example"]["inputs"]["0"][()], f["example"]["outputs"]["0"][()]
    diff = float(np.abs(model.evaluate(x) - y).max())
    print(f"loaded {model.checkpoint_name}: observation {model.meta['environment']['observation'][:90]}... self-test max diff {diff:.1e}")
    assert diff < 1e-4
    return model

def mission_args(argv):
    p = argparse.ArgumentParser(); add_mission_args(p)
    a = p.parse_args(argv); a.start = [2.70, 3.36]; a.max_error = 1.0
    return a

MISSIONS = {"hover": ["--mission", "hover", "--height", "1", "--hover-time", "20"], "figure8": ["--mission", "figure8"]}

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("checkpoint"); ap.add_argument("--seeds", type=int, default=3)
    ap.add_argument("--quick", action="store_true"); ap.add_argument("--only-new", action="store_true")
    a = ap.parse_args()
    policies = {"new": load_new(a.checkpoint)}
    if not a.only_new:
        policies = {"current": foundation_policy.Raptor(), **policies}
    tws = (1.5,) if a.quick else (1.35, 1.5, 1.7, 2.0)
    noises = (1.0,) if a.quick else (1.0, 1.5)
    yaws = (0.0, 8.0) if a.quick else (0.0, 8.0, -8.0)
    print(f"{'mission':8s} {'T/W':>4s} {'noise':>5s} {'yaw':>4s} | " + " | ".join(f"{n:>7s}: done, RMS cm, worst tilt" for n in policies))
    totals = {n: [] for n in policies}
    for mission, tw, noise, yaw in itertools.product(MISSIONS, tws, noises, yaws):
        DRONE["tw"] = tw
        cells = []
        for name, policy in policies.items():
            rs = []
            for seed in range(a.seeds):
                r = sim_lps.simulate(mission_args(MISSIONS[mission]), policy, noise, 1.0, yaw, seed)
                rs.append(r)
            ok = sum(r["ok"] for r in rs)
            rms = [100 * r["score_true"]["rms"] for r in rs if r["score_true"] and math.isfinite(r["score_true"]["rms"])]
            med = st.median(rms) if rms else math.nan
            cells.append(f"{ok}/{len(rs)} {med:9.1f} {max(r['tilt'] for r in rs):6.0f} deg")
            totals[name].append((mission, ok, len(rs), med))
        print(f"{mission:8s} {tw:4.2f} {noise:5.1f} {yaw:4.0f} | " + " | ".join(f"{c:>33s}" for c in cells), flush=True)
    for name, t in totals.items():
        for m in MISSIONS:
            x = [r for r in t if r[0] == m]
            vals = [r[3] for r in x if math.isfinite(r[3])]
            print(f"{name:8s} {m:8s}: completed {sum(r[1] for r in x)}/{sum(r[2] for r in x)}, median RMS {st.median(vals) if vals else math.nan:.1f} cm")
main()
