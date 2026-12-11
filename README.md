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
<a href="#quick-start"><b>Quick start</b></a> ·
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

## Quick start

**Rehearse a mission in simulation** (needs the `l2f` Python package; `sim_lps.py` flies previous RAPTOR or L2F):

```sh
cd lps_flight
python3 sim_lps.py --policy raptor --mission figure8
python3 compare_flights.py --sim
```

**Evaluate RAPTOR-CF34 in simulation:**

```sh
cd raptor_retrain
python3 eval_policy.py "$PWD/run/logs/raptor-cf34-20261106/checkpoint.h5" --quick
```

**Fly the real drone** (needs cflib, a Crazyradio and the RAPTOR-CF34 firmware; always do the dry run first):

```sh
cd lps_flight
python3 fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --dry-run
python3 fly_lps.py --lps-mode twr --max-error 1.0 --policy raptor-cf34 --mission figure8
python3 compare_flights.py --since 20261030
```

**Rebuild the report and the figures on this page from the logs:**

```sh
cd report
python3 outcomes.py && python3 make_figures.py && python3 make_tables.py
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
| [bitcraze/crazyflie-lib-python](https://github.com/bitcraze/crazyflie-lib-python) (cflib) | `cabf8c32` | Radio link for the flight scripts | none |
| [bitcraze/crazyflie-clients-python](https://github.com/bitcraze/crazyflie-clients-python) | `7bbe1fa3` | cfclient | none |
| [rl-tools/l2f](https://github.com/rl-tools/l2f) | `3c065199` | L2F simulator | none |
| [arplaboratory/learning-to-fly](https://github.com/arplaboratory/learning-to-fly) | `d07592d5` | Learning-to-Fly reference | none |
| [rl-tools/rl-tools](https://github.com/rl-tools/rl-tools) | not recorded | RAPTOR training (local copy at `raptor_retrain/rl_tools`) | Applied by `raptor_retrain/apply_patches.py` |

</details>

We used four copies of `crazyflie-controller`, one per policy:

| Copy | Policy | Controller patch | Firmware patch | Policy weights (`external/blob/actor.h`) |
|---|---|---|---|---|
| `crazyflie-controller` | previous RAPTOR | `crazyflie-controller.patch` | yes | unchanged upstream blob |
| `crazyflie-controller-raptor-cf` | RAPTOR-CF34 | `crazyflie-controller-raptor-cf.patch` | yes | `raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h` |
| `crazyflie-controller-l2f` | Learning-to-Fly paper policy | `crazyflie-controller-l2f.patch` | yes | `upstream_patches/crazyflie-controller-l2f_actor.h` |
| `crazyflie-controller-l2f-td3` | TD3 actor | `crazyflie-controller-l2f-td3.patch` | no | `upstream_patches/crazyflie-controller-l2f-td3_actor.h` |

To rebuild the RAPTOR-CF34 firmware, run this from the repository root:

```sh
git clone https://github.com/rl-tools/crazyflie-controller crazyflie-controller-raptor-cf
cd crazyflie-controller-raptor-cf
git checkout 91939de9 && git submodule update --init --recursive
git apply ../upstream_patches/crazyflie-controller-raptor-cf.patch
git -C external/firmware apply ../../../upstream_patches/crazyflie-firmware_locodeck.patch
cp ../raptor_retrain/run/logs/raptor-cf34-20261106/checkpoint.h external/blob/actor.h
cd .. && lps_flight/build_firmware.sh crazyflie-controller-raptor-cf
```

## Requirements

- **Flight scripts:** cflib, a Crazyradio, and a Crazyflie 2.1 with the Loco Positioning deck and anchors.
- **Simulation harness:** the `l2f` Python package.
- **Report:** builds with `tectonic`; the figure scripts need numpy and matplotlib.

## Safety

The learned-controller firmware disables the stock supervisor. The motors run only while the ground station keeps
sending keep-alive packets (200 ms timeout). The ground station lands the drone on positioning or tracking-error
faults, a geofence breach, a low battery or an operator stop. Read `lps_flight/fly_lps.py` before flying.
