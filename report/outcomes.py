"""How every real flight of the three compared configurations ended, as logged by the flight script (meta.json).
Standard missions only (hover 1 m 20 s, rectangle, figure-8, helix). Run: python3 outcomes.py"""
import collections, csv, glob, json, os
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STD = {"hover 1 m 20 s", "rectangle 1x1 m at 1 m, 3 s moves + 1 s holds", "figure8 x1 at 1 m, 8 s/lap x1",
       "helix r0.5 m 0.5->1.3 m, 2 turns of 8 s"}
CFG = {("pid-stock", "TDoA2"): "pid", ("raptor", "TWR"): "prev", ("raptor-cf34", "TWR"): "cf34"}
COUNT_AS_COMPLETED = {"20261202-182300"}   # user's rule: scored over the 22.7 s before telemetry froze


def category(res):
    r = res.lower()
    if r == "completed":
        return "completed"
    if "no state estimate" in r or "lps lost" in r or "stale" in r:
        return "positioning / telemetry lost"
    if "upside down" in r:
        return "flipped"
    if "from the setpoint" in r:
        return "too far from setpoint"
    if "ctrl-c" in r:
        return "stopped by operator"
    if "battery" in r:
        return "low battery"
    return "other"


tab = collections.defaultdict(collections.Counter)
completed = []
for m in sorted(glob.glob(os.path.join(ROOT, "lps_flight", "runs", "*", "meta.json"))):
    if "_sim" in m:
        continue
    j = json.load(open(m))
    if j.get("source") != "flight" or j.get("mission_name") not in STD:
        continue
    c = CFG.get((j.get("controller"), j.get("lps_mode")))
    if c is None:
        continue
    rid = os.path.basename(os.path.dirname(m))[:15]
    cat = "completed" if rid in COUNT_AS_COMPLETED else category(j.get("result", ""))
    tab[c][cat] += 1
    tab[c]["attempts"] += 1
    tab[(c, j["mission"])][cat] += 1
    tab[(c, j["mission"])]["attempts"] += 1
    if cat == "completed":
        rows = list(csv.DictReader(open(os.path.join(os.path.dirname(m), "flight.csv"))))
        f = lambda k: np.array([float(q[k]) if q[k] not in ("", "nan") else np.nan for q in rows])
        t = f("t")
        sc = np.isin(np.array([q["phase"] for q in rows]), j["scored"])
        sco = dict(rms=100 * j["score"]["rms"], rms_xy=100 * j["score"]["rms_xy"], rms_z=100 * j["score"]["rms_z"], seconds=j["score"]["seconds"])
        if rid in COUNT_AS_COMPLETED:              # scored over the 22.7 s before telemetry froze (make_figures.py)
            sco = dict(rms=15.949, rms_xy=13.119, rms_z=9.071, seconds=22.68)
            sc &= t < t[sc][0] + 22.68
        completed.append(dict(id=rid, ctrl=c, mission=j["mission"], vbat=float(np.nanmean(f("vbat")[sc])), **sco))
out = {str(k): dict(v) for k, v in tab.items()}
json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "outcomes.json"), "w"), indent=1)
json.dump(completed, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "completed_runs.json"), "w"), indent=1)
for k in ("pid", "prev", "cf34"):
    print(k, dict(tab[k]))
for k in sorted((k for k in tab if isinstance(k, tuple)), key=str):
    print(k, tab[k]["attempts"], tab[k]["completed"])
