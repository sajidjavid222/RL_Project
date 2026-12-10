#!/bin/zsh
# How far the training has got. Safe to run at any time.
cd ~/RL_Project/raptor_retrain/run
setopt null_glob
done=(experiments/cf34/*/*/0000/return.json.set); total=$(ls teachers | wc -l | tr -d ' ')
echo "teachers finished: ${#done} of $total"
pgrep -f foundation_policy_pre_training >/dev/null && echo "teachers running: $(pgrep -f foundation_policy_pre_training | wc -l | tr -d ' ')"
pgrep -f foundation_policy_post_training >/dev/null && echo "distillation running"
ps -axo stat,command | grep foundation_policy | grep -v grep | grep -q '^T' && echo "PAUSED (run resume.sh to continue)"
tail -3 logs/progress.txt
[[ -f logs/student.log ]] && grep -E "Student Mean|Teacher Mean" logs/student.log | tail -1 | cut -c1-90
