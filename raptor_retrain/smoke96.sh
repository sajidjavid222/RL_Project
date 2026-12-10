#!/bin/zsh
cd ~/RL_Project/raptor_retrain/probe
rm -rf student96; mkdir -p student96
date
RL_TOOLS_RUN_PATH=student96 /usr/bin/time -l nice -n 5 ./post_training_96 0 > logs/smoke96.log 2>&1
echo "smoke exit $?"
date
grep -E "#Batches" logs/smoke96.log | tail -5 | cut -c1-70
grep -E "maximum resident|peak memory|real" logs/smoke96.log | cut -c1-70
ls -la student96/checkpoint.h5 | cut -c30-
cd ..
python3 eval_policy.py $PWD/probe_student_8teachers.h5 --seeds 2 2>&1 | tail -56 | cut -c1-125
echo smoke-finished
