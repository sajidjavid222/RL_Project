# dev/

Scripts that build the two PDFs and test the flight script without a drone.
They used to live in a temporary folder that was wiped; keep them here.

| File | What it does |
|---|---|
| `make_guide.py` | Builds `~/RL_Project/Crazyflie_LPS_Sim2Real_Guide.pdf` (run with `python3`). |
| `make_procedure.py` | Builds `~/RL_Project/Comparison_Flight_Procedure.pdf`; uses `trajectories_pdf.png`. |
| `plot_trajectories_pdf.py` | Redraws `trajectories_pdf.png` (the procedure's trajectory page). |
| `plot_trajectories.py` | Redraws `lps_flight/trajectories.png`. |
| `test_fly_sil.py` | Runs `fly_lps.py` against a fake Crazyflie flown by the L2F simulator. Flags: `--stock`, `--live 0,1,...`, `--moved N`, `--running-mode 1|2|3`, `--ctrl-c SECONDS`, then any `fly_lps.py` flags. Its runs go to `dev/harness_runs/`, never to `lps_flight/runs/`. |
| `patch_tdoa2.py` | The 12 Oct 2026 TDoA2 update of both generators (backups: `*_before_tdoa2.py`). |
| `patch_relative.py` | The 12 Oct 2026 update to relative missions (backups: `*_before_relative.py`). |
| `test_fly_sil.py --z-bias Z --start-xy X,Y` | Fake LPS height offset on the floor (TDoA2 read -0.33) and take-off point. |

Edit the generators directly for future changes, then rebuild:

    cd ~/RL_Project/dev
    python3 make_guide.py
    python3 make_procedure.py
