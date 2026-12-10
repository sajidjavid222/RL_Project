#!/usr/bin/env python3
"""Pick each teacher's best saved checkpoint and list those good enough to teach. Usage: select_teachers.py <run> [min return]"""
import glob, json, os, sys
run = sys.argv[1]; MIN = float(sys.argv[2]) if len(sys.argv) > 2 else 300
rows = []; dropped = []
for p in glob.glob(f"{run}/experiments/cf34/*/*/0000/return.json"):
    seed = os.path.dirname(p); tid = seed.split("/")[-2]
    ev = {e["step"]: e["returns_mean"] for e in json.load(open(p))}
    saved = [s for s in sorted(os.listdir(f"{seed}/steps")) if os.path.exists(f"{seed}/steps/{s}/checkpoint.h5") and int(s) > 0 and int(s) in ev]
    if not saved:
        dropped.append((tid, None)); continue
    best = max(saved, key=lambda s: ev[int(s)])
    (rows if ev[int(best)] >= MIN else dropped).append((tid, best, ev[int(best)]) if ev[int(best)] >= MIN else (tid, ev[int(best)]))
rows.sort(key=lambda r: r[2])                       # distillation reads from the end: best last
os.makedirs(f"{run}/src/raptor", exist_ok=True)
open(f"{run}/src/raptor/checkpoints_cf34.txt", "w").write("".join(f"{t},{s}\n" for t, s, _ in rows))
print(len(rows))
print(f"kept {len(rows)}, dropped {len(dropped)}: {sorted(dropped, key=str)[:20]}", file=sys.stderr)
