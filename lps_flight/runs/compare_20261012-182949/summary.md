# Tracking comparison, 8 runs

### figure8 x1 at 1 m, 8 s/lap x1

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.5) | 1 / 1 | 14.2 | 12.9 | 6.1 | 29.7 | 16.3 |
| Learning to Fly (noise ×1.5) | 1 / 1 | 17.1 | 16.6 | 4.3 | 35.0 | 16.2 |

### helix r0.5 m 0.5->1.3 m, 2 turns of 8 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.5) | 1 / 1 | 7.4 | 5.1 | 5.3 | 19.8 | 10.2 |
| Learning to Fly (noise ×1.5) | 1 / 1 | 14.6 | 14.1 | 4.0 | 25.7 | 17.6 |

### hover 1 m 20 s

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.5) | 1 / 1 | 6.7 | 4.1 | 5.2 | 18.0 | 10.0 |
| Learning to Fly (noise ×1.5) | 1 / 1 | 14.2 | 13.7 | 4.0 | 26.3 | 17.6 |

### rectangle at 1.4 m

| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] | True RMS (sim) [cm] |
|---|---|---|---|---|---|---|
| RAPTOR (noise ×1.5) | 1 / 1 | 7.0 | 4.4 | 5.4 | 15.9 | 12.0 |
| Learning to Fly (noise ×1.5) | 1 / 1 | 14.4 | 13.9 | 3.8 | 26.8 | 19.2 |

Mean ± standard deviation over completed runs; max is the worst single sample of any of them. Error = distance between the reference and the LPS estimate over the scored part of the mission.
