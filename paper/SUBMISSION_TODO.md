# IROS 2027 draft: submission TODO and claims to verify

Files: `main.tex`, `references.bib`, `ieeeconf.cls` (official PaperCept template, V1.6b), `main.pdf`.

**Build status.** The draft compiles with tectonic (XeTeX). It uses TeX Gyre Termes, a metric clone of Times. The result is **6 pages including references**, with about 7 lines spare at the end of the last column.

**Readability rewrite (4 Dec 2026).** The prose was rewritten to read as continuous, explained research writing:
- The italic "Hypothesis / Evidence / Interpretation / Threats" labels are now flowing paragraphs.
- The evaluation subsections are titled by hypothesis: V-B (H1), V-C (H2), V-D (H3). They are no longer "RQ1–RQ3".
- The original policy is always "previous RAPTOR". It is introduced as "the RAPTOR foundation policy (previous RAPTOR)" in the abstract and "which we call previous RAPTOR" in I. "Published" no longer appears anywhere.
- No numbers were added. These details were dropped for space and can return if a 7th page is bought:
  - the geofence coordinates (kept in a source comment);
  - Bitcraze's ~10 cm accuracy figure;
  - the individual safety thresholds (15 cm, 1.0–1.5 m, 1 s blind landing, 2 m);
  - the velocity, attitude and gyro terms of the simulated noise;
  - the lap durations by T/W, and "10 % of episodes start at rest";
  - the early distillation return (~600 by round 50);
  - the setpoint-lead results for rectangle, helix and hover (8.3→8.0, +0.5 cm);
  - the voltage→T/W examples in III-A (the Fig. 3 top axis shows the map);
  - two anecdotal failures: RAPTOR-CF34's unexplained upset at 3.0 V, and previous RAPTOR's helix swing from 12 to 98 cm. Both flights are still counted in the V-F totals.
- The pre-rewrite source is in the session scratchpad as `main_before_rewrite.tex`. That folder is temporary.

The draft has not been compiled with pdflatex + BibTeX, because pdflatex is not installed on this machine. The `\ifxetex` font block is skipped under pdflatex.

In the PDF, red `[TBD: ...]` marks a missing experiment or decision, and orange numbers are provisional stock-PID values.

## Submission TODO

### A. Placeholders in the text (`\tbd`, red)

| # | Section | Placeholder | Resolves with |
|---|---|---|---|
| 1 | Title block (non-anonymous branch) | confirm author list and order; advisor; corresponding author and e-mail | author decision |
| 2 | I. Introduction, end of the last contribution bullet | release? | a release sentence, or delete |
| 3 | V-A Experimental design | full protocol: ≥5 completed runs per controller × mission in a battery window; mean ± std over all completed runs, bootstrap CIs or Welch tests | re-flights (keep the best-two numbers for continuity) |
| 4 | V-C (H2) | ablation, dropping one change at a time: previous T/W range (1.5–5) at 34 g; equal motors; plain position/velocity inputs; no noise and no heading error; offset correction on all axes | simulation on the full grid; real flight on hover and figure-8 at matched voltage. Metrics: mean height offset, z RMS, total RMS, lag |
| 5 | V-D (H3) | real-flight setpoint lead: 0.1–0.2 s for both RAPTOR policies, about 0.6 s for the stock PID | figure-8 flights |
| 6 | V-E Classical baseline | Mellinger baseline in TWR | `--controller mellinger` on the stock firmware |
| 7 | V-F Flight outcomes | repair the Loco deck before re-flying | prerequisite for items 3–6 and section B |
| 8 | V-G Discussion | specialisation cost: RAPTOR-CF34 on T/W 2.5–5 or on previous RAPTOR's distribution | simulation |
| 9 | V-G Discussion | motion-capture ground truth for a subset of flights | optional experiment |
| 10 | Acknowledgment (non-anonymous only) | acknowledgments, if any | author decision |

### B. Provisional stock-PID values (`\prov`, orange): replace after the TWR re-fly

Every one of these lines carries the comment `% PROVISIONAL: PID measured in TDoA2; replace after TWR re-fly`. The paper text never mentions TDoA2.

**Table II (V-A).** The 12 PID cells:
- Total: 15.0, 18.5, 47.1, 35.1.
- Lateral: 8.2, 17.2, 44.6, 30.6.
- Vertical: 12.5, 6.8, 15.3, 16.8.
- Re-check the bold "lowest total" marks afterwards.

**Fig. 3.** The 8 PID points (hollow triangles):
- Replace them with (mean voltage, mean height offset) for every completed TWR PID run.
- Drop "(provisional)" from the legend.

**Table III.** The PID row: τ\* 0.59 / 0.63 s; as flown 43.3 / 45.8; lag removed 14.2 / 14.1; reduction 67 / 69 %.

**V-E Classical baseline.** The values to replace:
- Totals: 18.5, 47.1 and 35.1 cm.
- Height offsets −1.6 to +3.1 cm, with r = +0.04.
- Hover oscillation ±11–14 cm (1σ), with a 2.9–3.3 s period.
- Lag 0.59–0.63 s.
- Lag-removed lateral error: −67–69 %, to 14.1–14.2 cm.

These sentences depend on those values, so re-check them too:
- "highest total error in the rectangle, figure-8 and helix";
- "uncorrelated with voltage";
- "matching RAPTOR-CF34's 14.1–14.6 cm, so most of its figure-8 deficit is timing rather than path shape".

**V-F Flight outcomes.** The PID counts: 21 attempts; 8 completed; 7 hardware events; 3 tracking-error stops; 0 flips; 3 operator stops.

**V-D TBD.** "about 0.6 s for the stock PID" is taken from the provisional lag.

### C. Figures

**Do not use as they are.** These figures label the PID "Stock PID (TDoA2)":
- `report/figures/real_rms.pdf`
- `hover_height.pdf`
- `battery.pdf`
- `real_topviews.pdf`

Regenerate them with the label "Stock PID" after the TWR re-fly; the figure scripts were not edited. None of them is in the draft. The optional Fig. 4 (`hover_height`) needs this if you add it.

**Fig. 2** is redrawn in pgfplots from the normal-noise T/W sweep (fact sheet §8.6) instead of including `report/figures/sim_tw.pdf`. This keeps it legible at column width. If you switch back to the PDF, check its legibility at `\columnwidth`.

**Fig. 3** is new (pgfplots). After the full protocol, update its PID points (see B) and add the new runs.

### D. Space and held-back material

**Page budget.**
- About 7 lines are spare at the end of page 6.
- Fig. 3 now sits at the top of page 5 (left column), beside the H2 text that discusses it. Fig. 2 shares page 4 with Table II.
- The pending results (items A3–A6, A8) will need roughly 0.5–1 page. Either buy a 7th page, if IROS 2027 allows one, or cut. The details listed under "Readability rewrite" above are the first things to restore if a 7th page is bought.

**Held back for space:**
- Algorithm 1 (the distillation loop) is commented out in IV-C; the text states every step. Re-insert it if a 7th page is used.
- Table IV (tilt recovery and error budget) is folded into the text of V-C and V-D.
- The outcome table is folded into V-F.
- Fig. 4 is not included.
- The optional footnote on the two upstream training-code fixes is not included.

**References.**
- 25 are cited, which is the bottom of the 25–35 target.
- These 20 entries are in `references.bib` but uncited, so they don't print: sac2, td3, koch2019, kaufmann2022benchmark, panerati2021, loquercio2020, yu2017uposi, oconnell2022, chen2019lbc, openai2020, parisotto2016, teh2017, duan2016rl2, ledergerber2015, zhao2021bias, giernacki2017, preiss2017, forster2015, palossi2019, faessler2018.
- Good candidates to re-add with space:
  - koch2019 (I, II-A);
  - yu2017uposi and oconnell2022 (II-B);
  - chen2019lbc and duan2016rl2 (II-C);
  - preiss2017 and forster2015 (II-D).

### E. Venue and build

- **IROS 2027 call for papers.** Check the page limit and the extra-page policy, the review model (`\anontrue` is set for double-anonymous review), and the deadline. The deadline is listed as about 1 March 2027 but is unverified.
- **Final build.** Compile once with pdflatex + BibTeX on the official template, then run the PDF eXpress/PaperPlaza checks.
- **`% VERIFY` entries in `references.bib`.**
  - raptor: authors and venue.
  - rltools: venue.
  - bitcrazelps: URL.
  - cheeseman1955: year.
  - zhao2021bias: uncited.

## Claims to verify

1. **I, II-B. The RAPTOR summary:**
   - 1,000 SAC teachers;
   - a 2,084-parameter GRU student that adapts in context;
   - ten real quadrotors of 32 g–2.4 kg, flown zero-shot under motion capture;
   - the bib entry (authors, venue, arXiv 2509.11481).
2. **I, Table I. Previous RAPTOR's settings.**
   - "Only 16 of 1,000 resemble it" (T/W < 2 and mass < 50 g).
   - All of previous RAPTOR's settings come from the current upstream code and the checkpoint metadata, not from the April 2025 training log.
3. **Table I, RAPTOR-CF34 teachers.**
   - The fact sheet says "all" of them resemble the drone. By the T/W < 2 criterion, eq. (4) gives only 75–76 of 96.
   - The cell now reads "all 96, centred on it", and the criterion applies only to the 16 of 1,000 (asterisk).
   - Confirm that wording.
4. **Fig. 2.** The caption assumes each point aggregates 6 seeds (presumably the mean). §8.6 doesn't say whether it is a mean or a median.
5. **II. How the cited works are characterised:**
   - shi2019lander: "learn residual dynamics".
   - kumar2021rma: "adapt from recent history" and "inferring privileged factors from history".
   - lee2020: "distilling privileged teachers into deployable students".
   - pinto2018: "privileged critics".
   - zhang2023single: "span diverse quadcopters".
   - huang2023datt: "track agile trajectories adaptively".
   - song2023: "at the platform's limit".
   - lambert2019: listed among RL controllers mapping state to rotor commands, although it is model-based RL with MPC.
6. **II-D.** "Learned low-level control has mostly been evaluated with motion capture" is a generalisation with no citation.
7. **II-D, III-B. The estimator citations.**
   - mueller2017 is the attitude formulation the Crazyflie's EKF uses.
   - mueller2015 fuses UWB ranges with IMU data.
8. **I, II-D.** The bitcrazelps URL. The "about 10 cm accuracy" sentence was removed in the rewrite.
9. **III-B. The geofence.** It is described as "0.5 m inside the box of the floor-level anchors, and at most 1.5 m high", which is my reading:
   - The fact sheet says "0.5 m inside the anchor box".
   - But y 1.5–5.3 m only matches the floor anchors (y 1.0–5.8 m), not the full 8.2 m footprint.
10. **III-A, V-A, V-E. The stock PID** compensates for battery voltage and has integral action.
11. **III-A, Fig. 3 top axis. The voltage-to-T/W map.**
    - It uses hover-log points at 3.0, 3.2 and 3.7 V with linear interpolation.
    - 3.533 V → T/W 1.7 is my interpolation.
12. **IV-A. The simulator description** (check against the L2F code):
    - the rotor-speed setpoint u_i is linear in the action a_i;
    - e_R = 2 arccos(1 − |q_z|);
    - there is no floor, no ground effect, no battery sag and no estimator delay.
13. **IV-C.** "Previous RAPTOR's student saw plain position and velocity, which differ from these whenever the setpoint moves." This assumes previous RAPTOR's inputs were position and velocity relative to a fixed target, not the error to the moving setpoint.
14. **V-B (H1).** "The sag points to the controller rather than the estimate" is an inference: both policies share the estimator, firmware and missions, and RAPTOR-CF34 shows a near-zero offset at matched voltage. It is not a direct measurement.
15. **Interpretive phrases:**
    - "about a quarter" (26–29 %);
    - "most of its figure-8 deficit is timing rather than path shape" (stock PID);
    - "the lag behaves as a property of the reactive interface";
    - "data matching moves the support boundary rather than removing it", which rests on few, battery-confounded runs;
    - "the gain is thus concentrated in the vertical axis" (V-C);
    - "teachers of even the weakest drones did nearly as well" (635.7 vs 648.1 mean return, IV-B);
    - "so there estimation error dominates" (error budget: perfect position cuts hover, rectangle and helix error from 7.4–8.3 to 2.3–4.2 cm, V-D).
16. **V-F.** "Both policies flipped only near the floor" covers the standard missions. It leaves out RAPTOR-CF34's two flips during blind landings, on 35 s hovers outside the table. Confirm that framing, and the cheeseman1955 citation for ground effect.
17. **Abstract and Conclusion.** "About 0.2 s" summarises the measured 0.18–0.20 s, and "6–7 cm low" summarises −6.1 and −7.2 cm.
