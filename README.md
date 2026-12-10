# RL_Project: learned low-level control of a UWB-localised Crazyflie 2.1

This project flies learned low-level controllers on a 34 g Crazyflie 2.1 that is localised by the Loco Positioning System
(UWB two-way ranging, eight anchors), and compares them with the stock PID controller. It contains three things:

- **Flight and simulation harness.** One mission and safety loop drives either the real drone or an L2F-based
  simulator, so every controller flies exactly the same streamed reference.
- **RAPTOR-CF34.** The RAPTOR foundation policy (called *previous RAPTOR* here) is re-distilled from 96 teachers
  centred on the measured drone. It keeps the 2,084-parameter GRU student and changes only the training data and
  the student's observation model.
- **Results.** Flight logs, a technical report and an IROS 2027 paper draft.

## Repository layout

| Path | Contents |
|---|---|
| `lps_flight/` | Flight harness. `fly_lps.py` flies a mission on the real drone, and `sim_lps.py` rehearses the same mission in the L2F simulator. `compare_flights.py` compares runs. `lps_common.py` holds the shared mission and safety loop. `build_firmware.sh` builds the learned-controller firmware on macOS. `runs/` has flight and simulation logs; `runs_excluded/` has runs left out of the analysis. |
| `dev/` | Scripts that build the flight-procedure and sim-to-real guide PDFs, plus `harness_runs/`. |
| `raptor_retrain/` | RAPTOR-CF34 training. `apply_patches.py` changes a local RLtools copy. `make_teachers.py` and `select_teachers.py` build the teacher population. `stage1.sh` trains the teachers and `stage2.sh` distils the student; `eval_policy.py` evaluates it. |
| `raptor_retrain/run/teachers/` | The 96 teacher drone configurations. |
| `raptor_retrain/run/logs/` | Teacher and student training logs. |
| `raptor_retrain/run/logs/raptor-cf34-20261106/` | The RAPTOR-CF34 checkpoint. `checkpoint.h` is the header flashed to the drone. |
| `report/` | Technical report (`raptor_cf34_report.tex`/`.pdf`) and the scripts that build its figures and tables (`outcomes.py`, `make_figures.py`, `make_tables.py`). |
| `paper/` | IROS 2027 paper draft (`main.tex`, `references.bib`). It is work in progress; see `SUBMISSION_TODO.md`. |
| `upstream_patches/` | Our changes to the upstream repositories (see below). |
| `ashu_l2f/` | A TD3 actor header from a team member's L2F experiments. It is marked not for flight. |
| top level | LPS anchor positions (`*.yaml`), the flight-procedure and sim-to-real guide PDFs, archived runs (`BlockA_completed_BlockC_all_runs.zip`) and small L2F examples. |

## Upstream code (not included)

The firmware and libraries come from other repositories. They are not copied here; our changes are kept as patches.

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
- **Report and paper:** they build with `tectonic`.

## Safety

The learned-controller firmware disables the stock supervisor. The motors run only while the ground station keeps
sending keep-alive packets (200 ms timeout). The ground station lands the drone on positioning or tracking-error
faults, a geofence breach, a low battery or an operator stop. Read `lps_flight/fly_lps.py` before flying.
