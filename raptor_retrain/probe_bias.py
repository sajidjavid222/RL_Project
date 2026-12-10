#!/usr/bin/env python3
"""Where does a policy's error go? Mean and spread per axis in the simulator. Usage: probe_bias.py <checkpoint.h5>"""
import sys, os, numpy as np, math
sys.argv, path = [sys.argv[0], "x"], sys.argv[1]
src = open(os.path.expanduser("~/RL_Project/raptor_retrain/eval_policy.py")).read().rsplit("main()", 1)[0]
exec(src)
for name, pol in (("current", foundation_policy.Raptor()), ("new", load_new(path))):
    for tw in (1.5,):
        DRONE["tw"] = tw
        for m in MISSIONS:
            r = sim_lps.simulate(mission_args(MISSIONS[m]), pol, 1.0, 1.0, 0.0, 0)
            c = r["cols"]; ph = np.array(c["phase"]); sel = np.isin(ph, ["hover"] if m == "hover" else ["figure8"])
            e = {a: np.array(c["true_" + a])[sel] - np.array(c["ref_" + a])[sel] for a in "xyz"}
            mot = np.array([c[f"m{i}"] for i in range(1, 5)])[:, sel]
            print(f"{name:8s} {m:8s} T/W {tw}: mean error x {100*e['x'].mean():6.1f} y {100*e['y'].mean():6.1f} z {100*e['z'].mean():6.1f} cm | spread x {100*e['x'].std():5.1f} y {100*e['y'].std():5.1f} z {100*e['z'].std():5.1f} cm | yaw {np.mean(np.array(c['true_yaw'])[sel]):5.1f} deg | command {(mot.mean()+1)/2:.3f}")
