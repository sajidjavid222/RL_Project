#!/bin/zsh
# Distillation: keep the teachers that can fly, build for that count, train the student. Safe to restart.
cd ~/RL_Project/raptor_retrain
run=$PWD/run; name=raptor-cf34-20261106
N=$(python3 select_teachers.py $run 300 2>> $run/logs/progress.txt)
(( N >= 30 )) || { echo "$(date '+%F %H:%M:%S') only $N teachers passed, stopping" >> $run/logs/progress.txt; exit 1; }
EPISODES=$(( (9000 + N - 1) / N ))                 # RAPTOR's own volume: about 10,000 episodes per round
echo "$(date '+%F %H:%M:%S') stage 2: $N teachers, $EPISODES episodes each" >> $run/logs/progress.txt
cmake -S rl_tools -B rl_tools/build -DCMAKE_CXX_FLAGS="-DRAPTOR_RETRAIN_YAW_ERROR_MAX=0.1745 -DRL_TOOLS_NUM_TEACHERS=$N -DRAPTOR_N_EPOCH=${RAPTOR_EPOCHS:-400} -DRAPTOR_TF_EPOCHS=10 -DRL_TOOLS_NUM_EPISODES=$EPISODES" > $run/logs/stage2_build.log 2>&1
cmake --build rl_tools/build --target foundation_policy_post_training -j4 >> $run/logs/stage2_build.log 2>&1 || { echo "$(date '+%F %H:%M:%S') build failed" >> $run/logs/progress.txt; exit 1; }
cp rl_tools/build/src/raptor/foundation_policy_post_training $run/bin/
cd $run
ln -sfn experiments 1k-experiments
(cd src/raptor && ln -sfn ../../teachers dynamics_parameters_cf34)
mkdir -p logs/$name
RL_TOOLS_RUN_PATH=logs/$name nice -n 10 bin/foundation_policy_post_training 0 > logs/student.log 2>&1
echo "$(date '+%F %H:%M:%S') stage 2 finished (exit $?): $(grep -E 'Best return' logs/student.log | tail -1)" >> logs/progress.txt
cd ~/RL_Project/raptor_retrain
[[ -f run/logs/$name/checkpoint.h5 ]] && nice -n 10 python3 eval_policy.py $PWD/run/logs/$name/checkpoint.h5 > run/logs/eval.txt 2>&1
echo "$(date '+%F %H:%M:%S') simulator comparison finished: run/logs/eval.txt" >> run/logs/progress.txt
