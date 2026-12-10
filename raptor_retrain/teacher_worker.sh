#!/bin/zsh
# One teacher: skipped if already finished, so the run can be restarted safely. Usage: teacher_worker.sh <run> <id>
setopt null_glob; run=$1; id=$2; cd $run
[[ -n $(echo experiments/cf34/*/$id/0000/return.json.set) ]] && exit 0
rm -rf experiments/cf34/*/$id
RL_TOOLS_EXTRACK_EXPERIMENT=cf34 nice -n 10 $RAPTOR_BIN teachers/$id.json > logs/teacher_$id.log 2>&1
find experiments/cf34/*/$id -name "trajectories.json.gz" -delete 2>/dev/null
find experiments/cf34/*/$id -name "nn_analytics.json.gz" -delete 2>/dev/null
echo "$(date '+%H:%M:%S') teacher $id: $(grep -E '^Step:' logs/teacher_$id.log | tail -1 | cut -c1-70)" >> logs/progress.txt
