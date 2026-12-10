#!/bin/zsh
# Train every teacher, four at a time, then hand over to stage 2 (distillation). Safe to restart: finished teachers are skipped.
cd ~/RL_Project/raptor_retrain
export RAPTOR_BIN=$PWD/run/bin/foundation_policy_pre_training
echo "$(date '+%F %H:%M:%S') stage 1 started" >> run/logs/progress.txt
ls run/teachers | sed 's/.json//' | sort -n | xargs -P4 -I{} ./teacher_worker.sh $PWD/run {}
echo "$(date '+%F %H:%M:%S') stage 1 finished" >> run/logs/progress.txt
[[ -x ./stage2.sh ]] && ./stage2.sh
