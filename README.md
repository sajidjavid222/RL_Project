<div align="center">

<h1>RL_Project</h1>

<h3>Learned low-level control for a 34 g Crazyflie 2.1 that positions itself by UWB radio</h3>

<p>
<img alt="Drone: Crazyflie 2.1, 34.23 g" src="https://img.shields.io/badge/drone-Crazyflie_2.1_·_34.23_g-257de0?style=flat-square">
<img alt="Positioning: Loco Positioning, UWB two-way ranging, 8 anchors" src="https://img.shields.io/badge/positioning-UWB_LPS_·_TWR_·_8_anchors-00b894?style=flat-square">
<img alt="Policy: RAPTOR-CF34, 2,084-parameter GRU" src="https://img.shields.io/badge/policy-RAPTOR--CF34_·_2,084_params-f47230?style=flat-square">
<img alt="Logs: 184 real flights, 43 simulated" src="https://img.shields.io/badge/logs-184_real_·_43_simulated-59636e?style=flat-square">
<a href="report/raptor_cf34_report.pdf"><img alt="Technical report (PDF)" src="https://img.shields.io/badge/report-PDF-1f2328?style=flat-square"></a>
</p>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/hero-dark.png">
  <img alt="Top views of RAPTOR-CF34's best real flight of the rectangle, helix and figure-eight missions over the reference paths: 11.8, 11.9 and 20.7 cm RMS error" src="docs/figures/hero-light.png" width="100%">
</picture>

<sub>RAPTOR-CF34's best real flight of each moving mission, seen from above (runs 20261119-171333, 20261119-171007 and 20261119-162643).
The orange line is the drone's own onboard LPS position estimate; the error is measured against that estimate, not against motion capture.</sub>

<p>
<a href="#results"><b>Results</b></a> ·
<a href="#how-it-works"><b>How it works</b></a> ·
<a href="#setup-and-commands"><b>Setup and commands</b></a> ·
<a href="#repository-layout"><b>Repository</b></a> ·
<a href="report/raptor_cf34_report.pdf"><b>Report</b></a>
</p>

</div>

---

RAPTOR is a foundation policy for quadrotor control: a single recurrent network with 2,084 parameters that flies drones
from 32 g to 2.4 kg without retraining. This project flies it on a Crazyflie 2.1 that has no motion capture, only the
Loco Positioning System's ultra-wideband ranging, and asks a simple question: **if we retrain RAPTOR with the same method,
on drones and sensor inputs that match ours, does it track better?**

The repository holds everything needed to answer that and to check the answer:

- **One flight and simulation harness.** The same mission and safety loop drives either the real drone (`fly_lps.py`) or
  an L2F-based simulator (`sim_lps.py`), so every controller flies exactly the same streamed reference.
- **RAPTOR-CF34.** RAPTOR (called *previous RAPTOR* here) re-distilled from 96 soft actor-critic teachers centred on the
  measured drone. The network is unchanged; only the training data and the student's observation model differ.
- **The evidence.** Every flight and simulation log, the scripts that turn them into tables and figures, and a technical report.

## Results

<table>
<tr>
<td align="center" valign="top" width="25%"><h3>8.9 cm</h3>hover RMS error<br><sub>previous RAPTOR 15.6 · stock PID 15.0</sub></td>
<td align="center" valign="top" width="25%"><h3>20.9 cm</h3>figure-eight RMS error<br><sub>previous RAPTOR 27.1 · stock PID 47.1</sub></td>
<td align="center" valign="top" width="25%"><h3>−0.7 cm</h3>height offset, rectangle<br><sub>previous RAPTOR −6.1 cm, matched battery</sub></td>
<td align="center" valign="top" width="25%"><h3>0.17–0.20 s</h3>figure-eight lag<br><sub>both RAPTOR policies · stock PID about 0.6 s</sub></td>
</tr>
</table>

### Real flights

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/real-flights-dark.png">
  <img alt="Grouped bar chart of RMS tracking error per mission for stock PID, previous RAPTOR and RAPTOR-CF34" src="docs/figures/real-flights-light.png" width="100%">
</picture>

RMS tracking error in cm, the mean of the two best completed flights per mission and controller (lowest per row in bold):

| Mission | Stock PID · TDoA2 *(provisional)* | Previous RAPTOR · TWR | RAPTOR-CF34 · TWR |
|---|---:|---:|---:|
| Hover, 1 m for 20 s | 15.0 | 15.6 | **8.9** |
| Rectangle, 1 × 1 m | 18.5 | 14.5 | **12.8** |
| Helix, two turns | 35.1 | **11.2** | 12.3 |
| Figure-eight, one 8 s lap | 47.1 | 27.1 | **20.9** |

RAPTOR-CF34 has the lowest error in three of the four missions; in the helix the two RAPTOR policies are about a
centimetre apart. Read the numbers with three caveats in mind, all discussed in the report:

- **Small sample.** Two runs per cell, and the error is measured against the onboard UWB estimate, not ground truth.
- **Battery level is a confound.** RAPTOR-CF34's best figure-eight runs had a much fuller battery. At a low battery its
  figure-eight error was no better than previous RAPTOR's.
- **Positioning mode.** The stock PID flights were flown earlier with TDoA2 positioning; the RAPTOR flights used TWR.
  Treat the PID bars as provisional until PID is re-flown with TWR.

### Height and battery

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/height-vs-battery-dark.png">
  <img alt="Scatter plot of mean height offset against mean battery voltage for every completed real flight, by controller" src="docs/figures/height-vs-battery-light.png" width="100%">
</picture>

The clearest gain is in height. Previous RAPTOR sits 6–12 cm below its setpoint, and the sag grows as the battery drains
(r = +0.95 between battery voltage and height offset). RAPTOR-CF34 holds height to 2.9–3.9 cm RMS. Both policies lose
height at a low battery, so the fair comparison is at a matched voltage: in the rectangle (3.41 V against 3.44 V) the
mean offset is −6.1 cm for previous RAPTOR and −0.7 cm for RAPTOR-CF34, and in the helix (3.47 V against 3.49 V) it is
−7.2 cm against −0.1 cm.

### In simulation

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/figures/sim-thrust-to-weight-dark.png">
  <img alt="Small multiples of simulated RMS error against thrust-to-weight ratio for previous RAPTOR and RAPTOR-CF34, one panel per mission" src="docs/figures/sim-thrust-to-weight-light.png" width="100%">
</picture>

In a model of this drone, RAPTOR-CF34's advantage is largest when thrust is scarce. At a thrust-to-weight ratio of 1.25
it cuts the hover, rectangle and helix error by about 30 % (13.8 → 9.2, 14.7 → 10.1 and 14.2 → 10.0 cm); from 1.7
upward the two policies are level. In the figure-eight the two stay within 2 cm of each other at every ratio. The shaded
band, 1.25–1.8, is the range this drone flies at; it slides lower as the battery drains (about 1.9 at 3.7 V, 1.3 at 3.2 V).

## How it works

```mermaid
flowchart TB
    subgraph train["Training in simulation (RLtools)"]
        direction LR
        T["96 teacher drones<br/>T/W 1.25–2.2, measured<br/>motor imbalance"] -->|soft actor-critic| P["96 teacher<br/>policies"] -->|distil| S["RAPTOR-CF34<br/>2,084-param GRU"]
    end
    subgraph drone["On the Crazyflie"]
        direction LR
        A["8 UWB anchors<br/>two-way ranging"] -->|ranges| E["Onboard position<br/>estimate"] -->|tracking error| F["Policy<br/>at 100 Hz"] --> M["Motors"]
    end
    subgraph ground["Ground station"]
        direction LR
        G["fly_lps.py<br/>missions and safety loop"] --> L["runs/…/flight.csv"]
        G -.-|same loop| Sim["sim_lps.py<br/>L2F simulator"]
    end
    train -->|"checkpoint.h flashed as actor.h"| drone
    ground <-->|"reference and keep-alive ⇄ telemetry, over Crazyradio"| drone
```

The student sees the tracking error that our firmware computes, with sensor noise and a heading-estimate error added
during training, so its inputs in training match its inputs on the drone. The ground station streams the reference and
enforces the safety checks; the policy itself runs onboard.

### The four missions

Every mission is flown relative to the take-off point; the scored part is the stretch that enters the error.

| Mission | Command flags | Scored | What the drone does |
|---|---|---:|---|
| Hover | `--mission hover --height 1 --hover-time 20` | 20 s | Climbs to 1.0 m, holds still for 20 s and lands. |
| Rectangle | `--mission rectangle` | 28 s | At 1.0 m, seven straight 3 s moves around a 1 × 1 m square with a 1 s hold after each; up to 0.73 m/s. |
| Helix | `--mission helix` | 18 s | Two counter-clockwise 8 s turns of radius 0.5 m, climbing from 0.5 m to 1.3 m; up to 0.40 m/s. |
| Figure-eight | `--mission figure8` | 8 s | One 8 s lap at 1.0 m, ±1 m in x and ±0.54 m in y; up to 1.35 m/s. The hardest of the four. |

## Setup and commands

Everything was developed and flown on macOS (Apple Silicon M2, 8 GB) with zsh. The code blocks hold only commands, so
they can be pasted into a terminal as they are. You can stop after any step.

| Step | What it does | Needs |
|---|---|---|
| [1. Install](#1-install) | Tools and the two Python environments | Homebrew, Python 3.12 |
| [2. Simulate](#2-simulate) | Fly the four missions in the L2F simulator | step 1 |
| [3. Train RAPTOR-CF34](#3-train-raptor-cf34) | Teachers, distillation and the simulator check | step 1, about 7 h |
| [4. Build the firmware](#4-build-the-firmware) | One firmware image per controller | step 1 |
| [5. Fly the real drone](#5-fly-the-real-drone) | Flash, check and fly the four missions | steps 1 and 4, the hardware |
| [6. Analyse and rebuild the report](#6-analyse-and-rebuild-the-report) | Compare flights, rebuild the report and figures | step 1 |

**Hardware:** a Crazyflie 2.1 with the Loco Positioning deck, eight Loco Positioning anchors and a Crazyradio.

### 1. Install

Clone the repository to `~/RL_Project`; the training scripts and `eval_policy.py` expect it there.

```sh
git clone https://github.com/sajidjavid222/RL_Project ~/RL_Project
```

Command-line tools from Homebrew: CMake and HDF5 for training, libusb for the Crazyradio, tectonic for the report and
the Arm GNU toolchain for the firmware.

```sh
brew install cmake hdf5 libusb tectonic
brew install --cask gcc-arm-embedded
```

The firmware was built with Arm GNU Toolchain 14.3.Rel1; Homebrew now installs a newer release. If that fails to build
the firmware, install 14.3.Rel1 from Arm's download page.

The simulator, training checks, analysis and report run in the system `python3`. On a universal (Intel and Apple
Silicon) Python build, `l2f` compiles only with `ARCHFLAGS="-arch arm64"`.

```sh
ARCHFLAGS="-arch arm64" python3 -m pip install l2f==2.0.18
python3 -m pip install foundation-policy==1.0.2 ui-server numpy matplotlib h5py pyyaml reportlab
```

The flight scripts need cflib, which lives in a separate virtual environment with cfclient and cfloader. cfclient
`7bbe1fa3` pins cflib `3a35d220`, the version the flights used.

```sh
python3 -m venv ~/crazyflie/cfclient_venv
git clone https://github.com/bitcraze/crazyflie-clients-python ~/crazyflie/crazyflie-clients-python
git -C ~/crazyflie/crazyflie-clients-python checkout 7bbe1fa3
~/crazyflie/cfclient_venv/bin/pip install -e ~/crazyflie/crazyflie-clients-python
~/crazyflie/cfclient_venv/bin/pip install matplotlib
```

Check all three:

```sh
python3 -c "import l2f, foundation_policy, h5py; print('simulator ok')"
~/crazyflie/cfclient_venv/bin/python3 -c "import cflib; print('cflib ok')"
arm-none-eabi-gcc --version
```

| Environment | Used for | Versions used |
|---|---|---|
| `python3` | `sim_lps.py`, `eval_policy.py`, `compare_flights.py`, training and report scripts | Python 3.12.0, l2f 2.0.18, foundation-policy 1.0.2, ui-server 0.0.15, numpy 1.26.4, matplotlib 3.8.3, h5py 3.16.0 |
| `~/crazyflie/cfclient_venv/bin/python3` | `fly_lps.py`, `drone_console.py`, cfclient, cfloader | Python 3.12.0, cfclient 2025.2 (`7bbe1fa3`), cflib `3a35d220`, numpy 2.3.2, matplotlib 3.10.7 |
| Tools | firmware, training, report | Arm GNU Toolchain 14.3.Rel1, CMake 3.30.3, HDF5 and tectonic from Homebrew |

A script started in the wrong environment stops with a message naming the right one.

### 2. Simulate

`sim_lps.py` runs the same missions, safety checks and flight loop as the real flight script, with L2F physics, a
Python copy of the firmware's controller logic and LPS-like estimation errors. It flies previous RAPTOR (the default)
or the Learning-to-Fly policy. Each run writes `lps_flight/runs/<time>_sim_<mission>/` with `flight.csv`, `flight.png`
and `meta.json`.

The four missions with previous RAPTOR, then a comparison of the simulated runs:

```sh
cd ~/RL_Project/lps_flight
python3 sim_lps.py --mission hover --height 1 --hover-time 20
python3 sim_lps.py --mission rectangle
python3 sim_lps.py --mission helix
python3 sim_lps.py --mission figure8
python3 compare_flights.py --sim
```

Variations: the Learning-to-Fly policy; a worse LPS and a heavier drone; a drone that does not face +x; and a
robustness table over LPS noise, mass and heading error.

```sh
python3 sim_lps.py --policy l2f --actor ../upstream_patches/crazyflie-controller-l2f_actor.h --mission figure8
python3 sim_lps.py --mission figure8 --noise 2 --mass-scale 1.2
python3 sim_lps.py --mission figure8 --yaw-error 60
python3 sim_lps.py --mission figure8 --sweep
```

To watch a flight in 3D, start `ui-server` in a second terminal, open http://localhost:13337 and run:

```sh
python3 sim_lps.py --mission figure8 --ui
```

`sim_lps.py` cannot fly RAPTOR-CF34. `eval_policy.py` flies it against previous RAPTOR on a model of this drone
(34.23 g, measured motor imbalance). `--quick` uses a thrust-to-weight ratio of 1.5 only; the full run covers 1.35–2.0,
two LPS noise levels and heading errors of 0 and ±8°, with three seeds each.

```sh
cd ~/RL_Project/raptor_retrain
python3 eval_policy.py ~/RL_Project/raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h5 --quick
python3 eval_policy.py ~/RL_Project/raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h5
```

The thrust-to-weight figure in the results came from a separate six-seed sweep whose script was not kept; its numbers
are in `report/make_figures.py`.

### 3. Train RAPTOR-CF34

Training follows RAPTOR's two stages on a patched copy of RLtools. Stage 1 trains 96 soft actor-critic teachers, each
one fixed drone and reference path near the measured Crazyflie. Stage 2 distils them into the 2,084-parameter student
and then runs `eval_policy.py`. On the 8 GB M2 this took about 5 h for the teachers and 1.5 h for the distillation.

Get RLtools at the commit the firmware uses and apply our changes. `apply_patches.py` skips changes that are already
in place, so it is safe to run again.

```sh
cd ~/RL_Project/raptor_retrain
git clone https://github.com/rl-tools/rl-tools rl_tools
git -C rl_tools checkout 6bb2fda9
python3 apply_patches.py
```

Build the teacher trainer and RAPTOR's parameter sampler. Run the sampler once: `make_teachers.py` uses two of its
files (`dynamics_parameters/0.json` and `registry/crazyflie.json`) as templates.

```sh
cmake -S rl_tools -B rl_tools/build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=/opt/homebrew \
  -DRL_TOOLS_DISABLE_TESTS=ON -DRL_TOOLS_DISABLE_GIT_DIFF=ON -DRL_TOOLS_WARNINGS_AS_ERRORS=OFF \
  -DRL_TOOLS_RL_ENVIRONMENTS_DISABLE_MUJOCO=ON -DRL_TOOLS_DISABLE_TENSORBOARD=ON
cmake --build rl_tools/build --target foundation_policy_pre_training foundation_policy_pre_training_sample_dynamics_parameters -j4
(cd rl_tools && mkdir -p src/raptor/dynamics_parameters src/raptor/registry && build/src/raptor/foundation_policy_pre_training_sample_dynamics_parameters > /dev/null)
mkdir -p run/bin && cp rl_tools/build/src/raptor/foundation_policy_pre_training run/bin/
```

The teachers are already in `run/teachers/`. `make_teachers.py` (seed 34) regenerates exactly the same files from the
sampler's templates, so this step is optional:

```sh
python3 make_teachers.py run 96
```

Before training, open `stage2.sh` and change `name=raptor-cf34-20261106` to a new name; otherwise the checkpoint that
was flown is overwritten. Then start stage 1. It trains four teachers at a time, skips teachers that have finished (so
it can be restarted) and starts `stage2.sh` when all are done. Stage 2 keeps the teachers with a return of at least
300, builds the distillation for that number, trains the student and writes the simulator comparison to
`run/logs/eval.txt`.

```sh
caffeinate -is ./stage1.sh
```

From another terminal, `status.sh` shows how far it has got. Do not fly from the same Mac while training runs: the CPU
load can delay the keep-alive packets past 200 ms, which stops the motors. `pause.sh` freezes training and `resume.sh`
continues it.

```sh
cd ~/RL_Project/raptor_retrain
./status.sh
./pause.sh
./resume.sh
```

The student ends up in `run/logs/<name>/`: `checkpoint.h5` for `eval_policy.py`, and `checkpoint.h` for the firmware
(step 4).

### 4. Build the firmware

Each learned policy is compiled into its own copy of rl-tools' `crazyflie-controller`, so changing the policy means
flashing another image. The PID baseline runs on Bitcraze's stock firmware. `build_firmware.sh` works around a macOS
build problem (the kconfig merge needs GNU tools), checks that the learned controller and the expected checkpoint are in
the binary, and prints the flash command.

The three learned-policy images used in the results:

```sh
cd ~/RL_Project
for copy in crazyflie-controller crazyflie-controller-raptor-cf crazyflie-controller-l2f; do
  git clone https://github.com/rl-tools/crazyflie-controller $copy
  git -C $copy checkout 91939de9
  git -C $copy submodule update --init --recursive external/firmware external/rl_tools external/blob
  git -C $copy apply ../upstream_patches/$copy.patch
  git -C $copy/external/firmware apply ../../../upstream_patches/crazyflie-firmware_locodeck.patch
done
cp raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h crazyflie-controller-raptor-cf/external/blob/actor.h
cp upstream_patches/crazyflie-controller-l2f_actor.h crazyflie-controller-l2f/external/blob/actor.h
for copy in crazyflie-controller crazyflie-controller-raptor-cf crazyflie-controller-l2f; do lps_flight/build_firmware.sh $copy; done
```

The previous RAPTOR image keeps the policy that comes with the blob submodule. The L2F header is the Learning-to-Fly
paper's policy converted to the current checkpoint format; this rebuilds it and compares it with the committed one:

```sh
cd ~/RL_Project/lps_flight
python3 convert_l2f_actor.py l2f_paper_actor_2023.h /tmp/l2f_actor.h
cmp /tmp/l2f_actor.h ../upstream_patches/crazyflie-controller-l2f_actor.h && echo identical
```

The stock firmware for the PID flights:

```sh
cd ~/RL_Project
git clone https://github.com/bitcraze/crazyflie-firmware crazyflie/crazyflie-firmware
cd crazyflie/crazyflie-firmware
git checkout d89b0c7a
git submodule update --init --recursive
git apply ../../upstream_patches/bitcraze-crazyflie-firmware_macos-build.patch
make cf2_defconfig
make -j8
```

To fly a checkpoint you trained in step 3, copy its header into the RAPTOR-CF34 copy and build again. Also add its
name to `CHECKPOINTS` in `lps_flight/fly_lps.py`, so the pre-flight check can identify the image.

```sh
cd ~/RL_Project
NAME=raptor-cf34-20261106
cp raptor_retrain/run/logs/$NAME/checkpoint.h crazyflie-controller-raptor-cf/external/blob/actor.h
lps_flight/build_firmware.sh crazyflie-controller-raptor-cf
```

<details>
<summary><b>The TD3 image (built, not part of the results)</b></summary>
<br>

A TD3 actor trained with the Learning-to-Fly setup. Its trainer marked it not for flight because its motor commands
chatter. Its copy does not get the Loco deck patch.

```sh
cd ~/RL_Project
git clone https://github.com/rl-tools/crazyflie-controller crazyflie-controller-l2f-td3
git -C crazyflie-controller-l2f-td3 checkout 91939de9
git -C crazyflie-controller-l2f-td3 submodule update --init --recursive external/firmware external/rl_tools external/blob
git -C crazyflie-controller-l2f-td3 apply ../upstream_patches/crazyflie-controller-l2f-td3.patch
cp upstream_patches/crazyflie-controller-l2f-td3_actor.h crazyflie-controller-l2f-td3/external/blob/actor.h
lps_flight/build_firmware.sh crazyflie-controller-l2f-td3
```

</details>

### 5. Fly the real drone

Before every session:

- **Anchors:** switch on all eight. Their positions must be set and they must run in TWR mode; both are set in
  cfclient's Loco Positioning tab (`~/crazyflie/cfclient_venv/bin/cfclient`). The positions are exported to
  `new_lps_anchors.yaml`, which the flight script reads for the geofence. After changing the mode, close cfclient and
  restart the drone.
- **Radio:** close cfclient, which holds the radio, and plug in the Crazyradio.
- **Battery:** charge it fully. The script refuses to take off below 4.0 V at rest.
- **Take-off:** put the drone down inside the anchor area with its nose along LPS +x, and keep people out of the area
  during runs.

Set up each new terminal window:

```sh
cd ~/RL_Project/lps_flight
PY=~/crazyflie/cfclient_venv/bin/python3
CFL=~/crazyflie/cfclient_venv/bin/cfloader
URI=radio://0/80/2M/E7E7E7E7E7
```

Flash the image, then do the dry run straight away. The dry run identifies the image, which the drone names only to
the first program that connects after it starts. It also checks the LPS mode, battery and position, and the motors
never spin. Then fly the four missions; each flight waits for you to type `fly`. These are the RAPTOR-CF34 commands,
with the settings used for the results (`--lps-mode twr --max-error 1.0`):

```sh
$CFL flash ~/RL_Project/crazyflie-controller-raptor-cf/build/cf2.bin stm32-fw -w $URI
$PY fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --dry-run --watch 60
$PY fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --mission hover --height 1 --hover-time 20
$PY fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --mission rectangle
$PY fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --mission helix
$PY fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --mission figure8
```

For another controller, change the image and the flag:

| Controller | Image to flash | Flag |
|---|---|---|
| Stock PID | `~/RL_Project/crazyflie/crazyflie-firmware/build/cf2.bin` | `--controller pid` |
| Previous RAPTOR | `~/RL_Project/crazyflie-controller/build/cf2.bin` | `--policy raptor` |
| RAPTOR-CF34 | `~/RL_Project/crazyflie-controller-raptor-cf/build/cf2.bin` | `--policy raptor-cf34` |
| Learning-to-Fly | `~/RL_Project/crazyflie-controller-l2f/build/cf2.bin` | `--policy l2f` |

Without `--mission`, the script flies a short shakedown hover (0.5 m for 5 s). Every flight writes
`lps_flight/runs/<time>_flight_<mission>_<label>/` with `flight.csv`, `flight.png` and `meta.json`. The stock firmware
also offers `--controller mellinger`, `indi` and `brescianini`.

If cfloader cannot reach the drone, switch it off, hold the power button for about 3 s until the blue LEDs blink, and
run the same flash command without `-w $URI`. If `fly_lps.py` hangs at "connecting", stop it, close cfclient, restart
the drone and read its console:

```sh
$PY drone_console.py
```

### 6. Analyse and rebuild the report

Compare the real flights since the switch to TWR, or any runs you name (folder paths under `runs/`). Each comparison
is saved in `runs/compare_<time>/`.

```sh
cd ~/RL_Project/lps_flight
python3 compare_flights.py --since 20261030
python3 compare_flights.py runs/20261119-171333_flight_rectangle_raptor-cf34 runs/20261119-162643_flight_figure8_raptor-cf34
```

Rebuild the report and the figures on this page. `outcomes.py` sorts every real flight by how it ended.
`make_figures.py` draws the report figures from the runs listed in `selected_runs.json` (the best two completed runs per
mission and controller) and writes `derived.json`. `make_tables.py` writes the LaTeX tables, and
`make_readme_figures.py` redraws the figures on this page. The groups compared are set by `CFG` at the top of
`outcomes.py`; the PID group is still the TDoA2 flights.

```sh
cd ~/RL_Project/report
python3 outcomes.py
python3 make_figures.py
python3 make_tables.py
tectonic raptor_cf34_report.tex
python3 make_readme_figures.py
```

## Repository layout

| Path | Contents |
|---|---|
| `lps_flight/` | Flight harness. `fly_lps.py` flies a mission on the real drone, and `sim_lps.py` rehearses the same mission in the L2F simulator. `compare_flights.py` compares runs. `lps_common.py` holds the shared mission and safety loop. `build_firmware.sh` builds the learned-controller firmware on macOS. `runs/` has flight and simulation logs; `runs_excluded/` has runs left out of the analysis. |
| `dev/` | Scripts that build the flight-procedure and sim-to-real guide PDFs and redraw the trajectory plots. `test_fly_sil.py` runs `fly_lps.py` against a simulated Crazyflie. |
| `raptor_retrain/` | RAPTOR-CF34 training. `apply_patches.py` changes a local RLtools copy. `make_teachers.py` and `select_teachers.py` build the teacher population. `stage1.sh` trains the teachers and `stage2.sh` distils the student; `eval_policy.py` evaluates it. |
| `raptor_retrain/run/teachers/` | The 96 teacher drone configurations. |
| `raptor_retrain/run/logs/` | Teacher and student training logs. |
| `raptor_retrain/run/logs/raptor-cf34-20261106/` | The RAPTOR-CF34 checkpoint. `checkpoint.h` is the header flashed to the drone. |
| `report/` | Technical report (`raptor_cf34_report.tex`/`.pdf`) and the scripts that build its figures and tables (`outcomes.py`, `make_figures.py`, `make_tables.py`). `make_readme_figures.py` draws the figures on this page. |
| `docs/figures/` | The figures on this page, in light and dark versions. |
| `upstream_patches/` | Our changes to the upstream repositories (see below). |
| top level | LPS anchor positions (`*.yaml`) and the flight-procedure and sim-to-real guide PDFs. |

## Upstream code (not included)

The firmware and libraries come from other repositories. They are not copied here; our changes are kept as patches.

<details>
<summary><b>Upstream repositories and commits</b></summary>
<br>

| Repository | Commit | Used for | Our changes |
|---|---|---|---|
| [rl-tools/crazyflie-controller](https://github.com/rl-tools/crazyflie-controller) | `91939de9` | Out-of-tree firmware controller that runs the policy at 100 Hz | `upstream_patches/<copy>.patch` (see below) |
| ↳ submodule [rl-tools/crazyflie-firmware](https://github.com/rl-tools/crazyflie-firmware) | `d92f2b08` | Firmware for the learned controllers | `crazyflie-firmware_locodeck.patch`: Loco deck, ranging, syslink and radio-link driver changes |
| ↳ submodule [rl-tools/crazyflie-controller-blob](https://github.com/rl-tools/crazyflie-controller-blob) | `f546fa32` | Policy weights (`actor.h`) | Replaced per copy (see below) |
| ↳ submodule [rl-tools/rl-tools](https://github.com/rl-tools/rl-tools) | `6bb2fda9` | Inference executor | none |
| [bitcraze/crazyflie-firmware](https://github.com/bitcraze/crazyflie-firmware) | `d89b0c7a` | Stock firmware for the PID flights | `bitcraze-crazyflie-firmware_macos-build.patch`: a macOS build fix |
| [bitcraze/crazyflie-lib-python](https://github.com/bitcraze/crazyflie-lib-python) (cflib) | `3a35d220` | Radio link for the flight scripts (the version cfclient `7bbe1fa3` pins) | none |
| [bitcraze/crazyflie-clients-python](https://github.com/bitcraze/crazyflie-clients-python) | `7bbe1fa3` | cfclient | none |
| [rl-tools/l2f](https://github.com/rl-tools/l2f) | `3c065199` | L2F simulator | none |
| [arplaboratory/learning-to-fly](https://github.com/arplaboratory/learning-to-fly) | `d07592d5` | Learning-to-Fly reference | none |
| [rl-tools/rl-tools](https://github.com/rl-tools/rl-tools) | `6bb2fda9` | RAPTOR training (copy at `raptor_retrain/rl_tools`) | Applied by `raptor_retrain/apply_patches.py` |

</details>

We used four copies of `crazyflie-controller`, one per policy:

| Copy | Policy | Controller patch | Firmware patch | Policy weights (`external/blob/actor.h`) |
|---|---|---|---|---|
| `crazyflie-controller` | previous RAPTOR | `crazyflie-controller.patch` | yes | unchanged upstream blob |
| `crazyflie-controller-raptor-cf` | RAPTOR-CF34 | `crazyflie-controller-raptor-cf.patch` | yes | `raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h` |
| `crazyflie-controller-l2f` | Learning-to-Fly paper policy | `crazyflie-controller-l2f.patch` | yes | `upstream_patches/crazyflie-controller-l2f_actor.h` |
| `crazyflie-controller-l2f-td3` | TD3 actor | `crazyflie-controller-l2f-td3.patch` | no | `upstream_patches/crazyflie-controller-l2f-td3_actor.h` |

Step 4 of [Setup and commands](#setup-and-commands) builds all of them.

## Safety

The learned-controller firmware disables the stock supervisor. The motors run only while the ground station keeps
sending keep-alive packets (200 ms timeout). The ground station lands the drone on positioning or tracking-error
faults, a geofence breach, a low battery or an operator stop. Read `lps_flight/fly_lps.py` before flying.
