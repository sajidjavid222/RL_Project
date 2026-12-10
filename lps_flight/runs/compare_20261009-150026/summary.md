# Tracking comparison, 8 runs

### figure8 x1 at 1 m, 8 s/lap x1

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR | 1 / 1 | 13.8 | 12.5 | 5.7 | 27.2 | 14.9 |
| Learning to Fly | 1 / 1 | 16.7 | 16.2 | 4.1 | 34.6 | 16.3 |

### helix r0.5 m 0.5->1.3 m, 2 turns of 8 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR | 1 / 1 | 6.4 | 4.2 | 4.8 | 15.1 | 8.0 |
| Learning to Fly | 1 / 1 | 13.9 | 13.3 | 4.2 | 22.2 | 15.8 |

### hover 1 m 20 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR | 1 / 1 | 5.5 | 2.8 | 4.7 | 13.4 | 7.6 |
| Learning to Fly | 1 / 1 | 13.5 | 12.9 | 4.2 | 22.5 | 15.7 |

### rectangle at 1.4 m

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR | 1 / 1 | 5.8 | 3.2 | 4.8 | 12.1 | 8.9 |
| Learning to Fly | 1 / 1 | 13.7 | 13.0 | 4.2 | 22.9 | 16.7 |

Mean ± standard deviation over completed runs; max is the worst single sample of any of them. Error = distance between the reference and the LPS estimate over the scored part of the mission.
