# Tracking comparison, 8 runs

### figure8 x1 at 1 m, 8 s/lap x1

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.2) | 1 / 1 | 13.9 | 12.6 | 5.8 | 28.2 | 15.4 |
| Learning to Fly (noise ×1.2) | 1 / 1 | 16.8 | 16.4 | 4.0 | 34.8 | 16.2 |

### helix r0.5 m 0.5->1.3 m, 2 turns of 8 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.2) | 1 / 1 | 6.7 | 4.6 | 4.9 | 17.0 | 8.8 |
| Learning to Fly (noise ×1.2) | 1 / 1 | 14.1 | 13.6 | 3.9 | 23.6 | 16.5 |

### hover 1 m 20 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.2) | 1 / 1 | 5.9 | 3.3 | 4.8 | 15.2 | 8.5 |
| Learning to Fly (noise ×1.2) | 1 / 1 | 13.8 | 13.2 | 3.9 | 24.0 | 16.4 |

### rectangle at 1.4 m

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.2) | 1 / 1 | 6.2 | 3.7 | 5.0 | 13.6 | 10.1 |
| Learning to Fly (noise ×1.2) | 1 / 1 | 13.9 | 13.4 | 3.8 | 24.5 | 17.7 |

Mean ± standard deviation over completed runs; max is the worst single sample of any of them. Error = distance between the reference and the LPS estimate over the scored part of the mission.
