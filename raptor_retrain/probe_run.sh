#!/bin/zsh
# Second rehearsal: distil the first eight finished real teachers, then compare in the simulator.
cd ~/RL_Project/raptor_retrain
setopt null_glob
while true; do f=(run/experiments/cf34/*/*/0000/return.json.set); (( ${#f} >= 8 )) && break; sleep 10; done
cd probe
python3 - <<'PY'
import glob, json, os
rows = []
for p in glob.glob("../run/experiments/cf34/*/*/0000/return.json.set"):
    seed = os.path.dirname(p); tid = seed.split("/")[-2]
    ev = {e["step"]: e["returns_mean"] for e in json.load(open(seed + "/return.json"))}
    saved = [s for s in sorted(os.listdir(seed + "/steps")) if int(s) > 0 and os.path.exists(f"{seed}/steps/{s}/checkpoint.h5") and int(s) in ev]
    best = max(saved, key=lambda s: ev[int(s)]); rows.append((tid, best, ev[int(best)]))
rows = sorted(rows, key=lambda r: int(r[0]))[:8]
rows.sort(key=lambda r: r[2])
open("src/raptor/checkpoints_cf34.txt", "w").write("".join(f"{t},{s}\n" for t, s, _ in rows))
print("teachers", [(r[0], round(r[2])) for r in rows])
PY
rm -rf student; mkdir -p student
date
RL_TOOLS_RUN_PATH=student nice -n 5 ./post_training_bin 0 > logs/probe.log 2>&1
date
grep -E "Student Mean" logs/probe.log | tail -1 | cut -c1-90
cd ..
python3 probe_bias.py $PWD/probe/student/checkpoint.h5 2>&1 | tail -4 | cut -c1-140
python3 eval_policy.py $PWD/probe/student/checkpoint.h5 --quick --seeds 2 2>&1 | tail -9 | cut -c1-125
echo probe-finished
