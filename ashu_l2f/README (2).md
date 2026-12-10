# Training an L2F policy for our Crazyflie

This is how we trained Learning-to-Fly (L2F) policies for our Crazyflie 2.1 (brushed motors, Loco Positioning
TDoA2) and prepared them for the paper's firmware. It goes from the flight logs to a firmware-ready `actor.h`.

**Status:** no policy is ready to fly yet. The latest policies hover robustly in simulation but their motor commands
oscillate hard (see [Status and open issues](#status-and-open-issues)).

Paper: Eschmann, Albani, Loianno, *Learning to Fly in Seconds* (RA-L 2024), `2311.13081v2.pdf`.

## Overview

| Step | What | Where |
|---|---|---|
| 1 | Compare stock PID and the paper policy on the real drone | `BlockA_completed_BlockC_all_runs/` |
| 2 | Identify our drone from the PID logs (battery → thrust, per-motor thrust) | `sim_params/` |
| 3 | Measure the LPS estimation noise from the logs | `sim_params/lps_noise.py` |
| 4 | Set up the rl-tools L2F simulator and patch it | `sim/rl-tools/` |
| 5 | Train with the paper's TD3 recipe on our drone model | `sim/l2f_train/` |
| 6 | Evaluate on our drone model at fixed battery levels and pick checkpoints | `sim/l2f_train/eval_all.sh` |
| 7 | Export to the firmware's `actor.h` and run its boot self-test | `sim/l2f_train/export_paper_firmware.py` |

Details: [sim_params/README.md](sim_params/README.md) covers the identification and noise, and
[sim/README.md](sim/README.md) covers the simulator, patches and every training batch.

## 1. Flight data

`BlockA_completed_BlockC_all_runs/` holds 8 stock-PID flights and 8 L2F flights (Oct 23) at 50 Hz, with `runs.csv`
as the index. The Oct 16 L2F flights flew on a nearly empty battery (2.8–3.0 V under load) and were moved to
`excluded_oct16_low_battery/`.

What the paper policy did on our drone:
- yaw settled at −24° to −34°;
- 10–15 cm steady xy offset;
- motor commands oscillating at about 7 Hz;
- full throttle 9–12% of the time;
- every helix flight crashed.

## 2. Identifying our drone (`sim_params/`)

```bash
cd sim_params && python3 fit_pid_logs.py ../BlockA_completed_BlockC_all_runs
```

From 2260 steady-hover PID samples:

| Quantity | Value |
|---|---|
| Hover throttle × battery voltage under load | 2.77 ± 0.07 V (constant) |
| Hover throttle | 0.78 at 3.55 V … 0.88 at 3.15 V |
| Thrust-to-weight | 1.15 at 3.0 V … 1.59 at 3.6 V (the paper's simulator assumed 2.25) |
| Per-motor thrust efficiency (M1–M4) | 0.939, 1.097, 0.959, 1.005 (M2 about 10% stronger) |

From the paper firmware's source: the learned controller writes `PWM = (action + 1) / 2` with **no battery
compensation**. So battery voltage maps directly onto thrust-to-weight, and that is what we randomize.

## 3. LPS noise (`sim_params/lps_noise.py`)

```bash
cd sim_params && python3 lps_noise.py ../BlockA_completed_BlockC_all_runs
```

- **Size:** position error about 1–2.3 cm, velocity error about 1.6–2.8 cm/s.
- **Timing:** correlated over about 0.18 s.
- **No measurable latency:** the onboard filter is IMU-driven, and the policy runs onboard.

Gyro noise isn't logged. The PID logs bound it to about 0.05 rad/s or less.

## 4. Simulator (`sim/`)

- **rl-tools** master @ `b32d998`, shallow clone in `sim/rl-tools/`.
- **OpenBLAS** comes from the miniforge package cache. Without it, training is about 30× slower.
- **Five local patches**, all described in [sim/README.md](sim/README.md#local-patches-to-rl-tools):
  1. per-rotor thrust jitter;
  2. thrust-to-weight allowed down to 1.05 (rl-tools refused below 1.5);
  3. hover throttle recomputed from the sampled dynamics every episode. rl-tools left it at a stale value (0.726 vs
     the true 0.806), which made every policy hover low;
  4. the paper's squared reward terms (`-DRL_TOOLS_L2F_REWARD_PAPER_SQUARED`);
  5. a time-correlated (Ornstein–Uhlenbeck) estimation error on the position and velocity observations.

## 5. Training recipe

The paper's TD3 recipe, ported from `arplaboratory/learning-to-fly` (`src/config/`, `src/steps/`):

| Part | Setting |
|---|---|
| Algorithm | TD3. Batch 256, critic update every 10 steps, actor every 20, γ 0.99, target noise 0.2 (clip 0.5), exploration noise 0.1 |
| Networks | Actor and critic 64 → 64, FAST_TANH. The critic also sees the disturbance force and rotor speeds |
| Observation | Position error, rotation matrix, velocity error, angular velocity, last 32 actions (146 inputs, the firmware format) |
| Episodes | 5 s at 100 Hz. Starts up to 0.2 m off, 90° tilt, 1 m/s, 1 rad/s, 10% started on target. Terminated at 0.6 m |
| Reward | `2 − 0.5 · (5·‖p‖² + 5·(1 − w²) + 0.01·‖v‖² + 0.04·Σ(u − u_hover)² + d_action·‖Δa‖)`, −100 on a crash |
| Reward curriculum | Every 100k steps: position ×1.2 (up to 40), velocity ×1.4 (up to 1), action ×1.4 (up to 4) |
| Noise schedule | From 500k steps, exploration and target noise ×0.9 every 100k |
| Resets | Critics re-initialized at 500k steps, actor at 600k |
| Our drone (`OURS`) | Identified per-motor thrust, thrust-to-weight U(1.25, 1.70), ±5% per-motor jitter, motor time constants 0.04–0.08 s up / 0.20–0.40 s down, torque constant 0.0040–0.0055 |
| Disturbances | Random constant force (std mg/20) and torque per episode |
| Sensor noise (`L2F_SENSOR_NOISE=1`) | Correlated position 1.5 cm and velocity 2.5 cm/s errors (τ 0.18 s), gyro 0.25 rad/s (a pessimistic stress level) |
| Steps | 3M, checkpoint every 100k |

Our changes to the paper's recipe:
- **Action weight ×4:** the action cost is measured in throttle [0, 1] instead of action [−1, 1].
- **No reward recalculation:** the paper recalculated stored rewards after each curriculum step. The rl-tools helper
  for this is stale, and the paper's ablation shows it matters little.
- **Crash penalty −100:** the paper had 0. In this simulator the full-strength reward otherwise makes crashing
  attractive.
- **Action-change penalty `d_action`:** the paper had none; without it our policies chatter.

Train 5 stock and 5 our-drone seeds in parallel (about 15–20 min for 20 runs on the 24-core machine):

```bash
cd sim
L2F_EXTRA_FLAGS="-DL2F_SENSOR_NOISE=1 -DL2F_D_ACTION=2" l2f_train/run.sh 3000000 5 32 2 1.25 1 noise_dA2 1 -100
```

`run.sh` arguments, in order: steps, seeds, action history, reward (2 = paper recipe), minimum thrust-to-weight,
curriculum (SAC only), run label, algorithm (1 = TD3), crash penalty. Logs go to `sim/runs/logs/` and checkpoints to
`sim/runs/main/<date>/no-hash_l2f_<stock|ours>_td3_.../<seed>/steps/<step>/checkpoint.{h,tar}`.

Training peaks around 0.8–1.2M steps and degrades once the reward weights reach full strength, so the last checkpoint
is usually not the best one.

## 6. Evaluation and checkpoint choice

Each checkpoint flies our drone model at fixed battery levels: thrust-to-weight 1.15 / 1.30 / 1.39 / 1.45 / 1.60,
about 3.0–3.6 V under load. There are 100 starts per level, up to 0.3 m / 15° / 0.3 m/s off, for hover and for a
Lissajous path. Metrics are taken over the last 3 s:

| Metric | Meaning |
|---|---|
| survival | Episodes that never crossed the termination limit |
| rms, xy offset | Position error, and the steady horizontal offset |
| yaw | Steady yaw angle |
| throttle step at 50 Hz | Mean change of each motor command over 20 ms, comparable to the real logs (PID 0.005, paper policy on our drone 0.12–0.18) |
| throttle std | Spread of each motor command |

```bash
cd sim
export L2F_NOISE_POS=0.015 L2F_NOISE_VEL=0.025 L2F_NOISE_TAU=0.18 L2F_NOISE_GYRO=0.25   # omit for noise-free
l2f_train/eval_all.sh noise_dA2 runs/eval/noise_dA2_900k.csv 900000
```

We sweep checkpoints from 0.5M to 1.5M and rank them by hover survival at 1.30–1.45. A candidate must also hold a
throttle step close to PID's.

## 7. Export to the paper firmware

```bash
cd sim
python3 l2f_train/export_paper_firmware.py <run>/steps/000000000900000/checkpoint.h exports/actor.h
g++ -std=c++17 -O2 -I rl_tools_paper_fw/include -DACTOR_HEADER="\"$PWD/exports/actor.h\"" \
    l2f_train/firmware_check/check_actor.cpp -o build/check_actor && build/check_actor
```

- **Format:** the exporter writes the `data/actor.h` format of `arplaboratory/learning_to_fly_controller`.
- **Reordering:** it reverses the action-history inputs, since the firmware stores them oldest-first and the
  simulator newest-first.
- **Built-in check:** it confirms the converted network matches the checkpoint (error around 1e-6).
- **Self-test:** `check_actor` compiles the header against the firmware's own rl_tools (`871b70b`, ARM layer code
  built on x86) and runs the firmware's boot self-test.
- **Flashing:** copy the result to `controller/data/actor.h` and build the firmware as usual.

## Results so far

Hover on our drone model, mean over 3.2–3.4 V under load:

| Policy | Noise in test | Survival | Error | Yaw | Throttle step / 20 ms |
|---|---|---|---|---|---|
| Paper policy (what we flew) | none | 60% | 0.24 m | −41° | 0.000 |
| TD3, our drone, s4 @ 900k (no sensor noise in training) | none | 86% | 0.10 m | −2° | 0.31 |
| TD3, stock, crash penalty, s1 @ 1.2M | none | 94% | 0.15 m | −3° | 0.33 |
| TD3, sensor noise + `d_action` 2, best checkpoints | full | 90–97% | 0.15–0.20 m | −7° to +7° | 0.14–0.32 |

The two noise-free candidates are in `sim/exports/` as `*_CHATTERS_NOT_FOR_FLIGHT.h`. They pass the firmware
self-test but must not be flown.

## Status and open issues

1. **Chatter.** Every TD3 policy we trained oscillates its motor commands by 0.14–0.42 throttle per 20 ms, against
   0.005 for PID. An action-change penalty of 2 only brings the median from 0.34 to 0.25.
2. **The real failure isn't reproduced yet.** In the real flights the paper policy's motor commands oscillate at
   **7.1–7.9 Hz, almost entirely in the pitch mode** (front vs back motors, about 0.13–0.20 throttle), with little in
   roll, yaw or thrust. In the simulator the same policy is smooth, even with realistic sensor noise.
   - **Likely causes:** the firmware's 500 Hz loop with action-history averaging (training runs at 100 Hz), the
     motor response, or the inertia difference. The paper's simulator used Jxx = 3.85e-6, the current Crazyflie
     model 9.4e-6. The pitch-only oscillation also points at something pitch-specific, such as mass distribution,
     the Loco deck, or a pitch-axis inertia or sensor difference.
   - **Next:** add a firmware-in-the-loop evaluation that reproduces this before training further.
3. **Trajectories.** Lissajous survival is near 0 for all TD3 policies; only hover is covered.
4. **Not identified from data:** mass (0.0306 kg placeholder), motor time constants, full-throttle thrust
   (extrapolated from the stock curve), and gyro noise.
5. **Before any flight:** take off with PID and hand over in the air, keep the battery above about 3.4 V at rest,
   and have a kill switch ready.
