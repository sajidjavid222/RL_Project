# Prompt: draft an IEEE IROS 2027 paper on RAPTOR-CF34

How to use it: paste everything below the line into a capable LLM. Or run it in Claude Code from `~/RL_Project`, so the model can also read `report/` (figures, tables and the long internal report). Every `\tbd{}` and `\prov{}` it leaves in the draft must be resolved before submission.

---

## 1. Role and task

You are a robotics researcher and an experienced IROS author. Draft a complete IEEE IROS 2027 conference paper in LaTeX about the project described below.

The paper must read as **research**. It asks a question about how a quadrotor *foundation policy* behaves when deployed at the edge of its training distribution. It states hypotheses, describes a method and an evaluation designed to test them, and draws conclusions within their limits. It must **not** read as a lab report that lists what was flown and what numbers came out.

Some experiments are still pending (Section 7). Write the paper as the final version will read, and mark every missing value or experiment with a visible placeholder (Section 2). Use only the facts in Section 8 and the references in Section 9.

## 2. Deliverables and format

1. **`main.tex`**, on the IEEE conference template that IROS uses:
   ```latex
   \documentclass[letterpaper, 10 pt, conference]{ieeeconf}
   \IEEEoverridecommandlockouts
   \overrideIEEEmargins
   \usepackage{graphicx,amsmath,amssymb,booktabs,multirow,xcolor,tikz,pgfplots,algorithm,algpseudocode,cite,url}
   \pgfplotsset{compat=1.17}
   \newcommand{\tbd}[1]{\textcolor{red}{[TBD: #1]}}     % missing experiment, value or decision
   \newcommand{\prov}[1]{\textcolor{orange}{#1}}          % provisional number (see rule 3)
   \newcommand{\cf}{RAPTOR-CF34}
   \newif\ifanon \anontrue   % \anonfalse for a single-blind or camera-ready version
   ```
2. **`references.bib`**, built only from Section 9. Put a `% VERIFY` comment line above every entry marked VERIFY there. Do not invent volume, page or DOI fields.
3. **Fig. 1 as TikZ** (system overview, Section 5/III). Draw the new height-offset figure (Section 6) with pgfplots, from the data in Section 8.8.
4. After the LaTeX, output two lists:
   - **Submission TODO**: every `\tbd` and `\prov`, with its section, plus every figure that must be regenerated.
   - **Claims to verify**: any sentence whose support you were unsure of.

**Venue and length.** IROS 2027: Florence, Italy, late September 2027. The paper deadline is listed as about 1 March 2027; this is unverified.
- Target 6 pages including figures, tables and references. Past IROS editions allowed 6 pages plus up to 2 extra pages at a charge.
- Check the official IROS 2027 call for papers for the page limit and the review model. ICRA 2027 uses double-anonymous review and an 8-page limit; IROS 2027 is not confirmed.
- Build both author blocks behind `\ifanon`. In the anonymous version, refer to the lab only as "our lab", and drop the acknowledgments.

**Authors (non-anonymous block).** Sajid Javid, Afreen Aijaz, Pradyuman Thakur, Ashutosh Bhardwaj. Indraprastha Institute of Information Technology Delhi (IIIT-Delhi), New Delhi, India. Add `\tbd{confirm author list and order; advisor; corresponding author and e-mail}`. Do not invent e-mails, grants or acknowledgments.

**Suggested PaperPlaza keywords:** Aerial Systems: Mechanics and Control; Reinforcement Learning; Imitation Learning; Machine Learning for Robot Control; Transfer Learning.

## 3. Ground rules (non-negotiable)

1. **Numbers.**
   - Use only the values in Section 8.
   - You may compute a simple difference or ratio from them; show the arithmetic in a LaTeX comment.
   - Never invent, extrapolate or round in a favourable direction.
2. **References.**
   - Cite only entries from Section 9; aim for 25–35 of them.
   - Every claim about another work must match its annotation in Section 9.
3. **Positioning mode: all three controllers are described as flying with UWB two-way ranging (TWR).** This is the authors' decision: the stock-PID flights will be re-flown in TWR.
   - Until then, wrap every number that comes from a real PID flight in `\prov{}`, followed by the comment `% PROVISIONAL: PID measured in TDoA2; replace after TWR re-fly`.
   - Do not mention TDoA2 anywhere in the paper text.
   - Simulation numbers are not affected.
4. **Metric honesty.**
   - Real-flight errors are measured against the onboard UWB/EKF estimate, not ground truth. Define this once as "tracking error with respect to the onboard estimate"; afterwards "tracking error" is fine. Never call it "accuracy" or "position error".
   - Simulation errors are measured against the true simulated position.
   - Whenever real and simulated numbers appear together, say which reference each uses.
5. **No causal attribution without the ablation** (pending). Use "consistent with" or "we hypothesise". Never write that a specific change "causes" or "is responsible for" a gain.
6. **State the confounds where they matter.**
   - Battery voltage (the effective thrust margin) whenever hover or figure-8 differences are discussed.
   - The selection rule (best two completed runs per cell) in the protocol and in every real-flight table caption.
7. **No priority claims or hype.**
   - No "first", "novel" as a self-label, "state-of-the-art", or "significantly": no statistical test is possible with n = 2.
   - No "robust" without naming the test that shows it.
8. **Names.**
   - "RAPTOR [raptor]" is the published method and paper.
   - "previous RAPTOR" is the published foundation-policy checkpoint we flew. Introduce it as "the published RAPTOR foundation policy [raptor], hereafter *previous RAPTOR*".
   - "RAPTOR-CF34" (`\cf`) is our re-distilled policy. Never write "new RAPTOR".
   - "stock PID" is the Crazyflie firmware's default cascaded PID controller.
9. **Provenance.** The previous RAPTOR's training settings come from the current upstream code and the checkpoint's metadata, not from a log of its April 2025 training run. Say so once (a footnote is fine).
10. **Style.**
    - IEEE style, concise, active voice ("we").
    - Present tense for the method, past tense for the experiments.
    - SI units with a thin space (`20\,cm`); a comma in numbers of 1,000 or more.
    - Reference every float in the text.
    - Captions are self-contained: they state the metric, its reference (estimate or truth), the sample and the selection rule.
    - Prose, not bullet lists, except the contribution list.

## 4. The research argument

### 4.1 Context and gap

- Learned low-level quadrotor controllers have moved from single-airframe policies to policies that transfer across airframes. Foundation policies are the furthest step. RAPTOR distils 1,000 privileged SAC teachers into one recurrent student with 2,084 parameters, which adapts in context to the drone it flies. It was flown zero-shot on 10 real quadrotors (32 g to 2.4 kg), with motion capture.
- That competence assumes two things: the deployed platform lies inside the support of the teacher distribution, and the deployed observation pipeline matches the one used in training. What happens at the edge of that support, with a non-motion-capture estimator, is not known. Nor is it known whether the remedy is more breadth or better alignment.
- Our platform sits at that edge on four axes:
  - **Thrust margin.** Effective T/W is 1.2–1.9, falling with battery voltage. Previous RAPTOR's teachers span T/W 1.5–5 (median 3.2), and only 16 of its 1,000 teachers resemble the drone.
  - **Motor asymmetry.** Per-motor thrust is 0.94–1.10 of the mean; every previous-RAPTOR teacher had equal motors.
  - **Estimator.** UWB/EKF estimates have centimetre-level noise and slow drift, and yaw is weakly observable because the drone has no magnetometer.
  - **Interface.** The firmware feeds the policy the error to a moving setpoint; the published student was trained on plain position and velocity.

### 4.2 Research questions and hypotheses

**Main question:** When a quadrotor foundation policy is deployed at the edge of its training support, what is the structure of its error? Which parts of that error can be removed by re-distilling the *same* algorithm and architecture on a deployment-matched teacher population and observation model?

- **RQ1 / H1, error structure.** The zero-shot error is dominated by *systematic* components, not by random spread. Here those are an altitude sag and a setpoint lag.
- **RQ2 / H2, the support boundary.** The altitude sag tracks the effective thrust margin relative to the lower T/W edge of the teacher distribution. Re-distilling with that edge moved (1.5 to 1.25) removes the sag within the new range and moves its onset to lower battery voltage. In simulation, the gains concentrate at low T/W and cost a little at high T/W.
- **RQ3 / H3, the limits of data matching.** The setpoint lag is unchanged by re-distillation. It comes from the reactive tracking-error interface and from unmodelled latency, so it calls for an interface-level remedy such as setpoint lead or reference preview.

**Evidence status.** Report exactly this; do not upgrade it.

- **H1: supported on real flights.**
  - Previous RAPTOR's height error is bias-dominated: its mean is −6.1 to −12.4 cm in 7 of 8 runs, while its spread is only 1.6–4.7 cm.
  - Its figure-8 lag is 0.18–0.20 s, and removing it cuts the lateral error by 26–29 %.
  - Both RAPTOR policies share the estimator, firmware and missions, and RAPTOR-CF34 shows no comparable offset at the same voltage. The sag is therefore a property of the controller, not of the estimate.
- **H2: supported, with caveats.**
  - At matched voltage and mission (rectangle 3.41 vs 3.44 V; helix 3.47 vs 3.49 V), the mean height offset was −6.1 and −7.2 cm for previous RAPTOR, against −0.7 and −0.1 cm for RAPTOR-CF34.
  - Across every completed run (one frozen-telemetry artefact excluded), each policy's offset correlates with battery voltage: r = +0.95 (n = 8) for previous RAPTOR and +0.76 (n = 14) for RAPTOR-CF34.
  - RAPTOR-CF34 sags too (4–18 cm) at 3.09–3.22 V, near the lower edge of its own training range (T/W ≈ 1.25–1.3).
  - The simulated T/W sweep and the tilt-recovery test agree.
  - Caveats: the voltage-to-T/W map is approximate, the missions are unbalanced across voltage, and the sample is small.
- **H3: supported for the lag itself.**
  - The lag is 0.17 s for RAPTOR-CF34 against 0.18–0.20 s for previous RAPTOR.
  - In simulation, a 0.10 s setpoint lead cuts the figure-8 error by about 20 %.
  - The real-flight lead test is `\tbd`.

### 4.3 Contributions

Use these, tightened, as the Introduction's bullet list.

1. **An error-structure analysis** of a quadrotor foundation policy deployed at the edge of its training support: a 34 g nano-quadrotor with UWB estimation and T/W 1.2–1.9.
   - It decomposes the error into bias and spread, lateral and vertical, and lag, and analyses it run by run against the thrust-margin proxy.
   - It shows that the zero-shot error is dominated by a thrust-margin-dependent altitude bias and by setpoint lag.
2. **A deployment-matched re-distillation recipe** that keeps RAPTOR's algorithm, its 2,084-parameter network and the firmware image. It has three parts:
   - a platform-centred teacher population (stratified thrust margin, measured actuator asymmetry, thrust-aware start and lap curricula);
   - observation-model alignment (the firmware's tracking-error interface, estimator-level noise, and heading error with label-consistent teacher-frame rotation);
   - lag-aware steady-state offset correction.

   It uses about 1/20 of the teacher experience (48 M steps against 1 B) and runs in about 6.6 h on a laptop.
3. **A shared sim/real evaluation harness and a real-flight study.**
   - The harness runs the same mission, safety and firmware-emulation code in simulation and in flight, with an LPS noise model identified from flight logs.
   - The study covers three controllers on four missions, with an account of every attempted flight and its failure mode.
   - It shows what deployment matching fixes (the altitude bias, within the new support) and what it does not (lag, low-margin take-off).

### 4.4 What the paper must not claim

- That RAPTOR-CF34 is a better foundation policy. It is a platform-specialised policy and is not tested on other platforms; generality cost is `\tbd`.
- That the figure-8 or hover gain in the totals is due to the method. Both are battery-confounded, and Section 8.8 gives the matched comparisons.
- That any single recipe component produced the height gain. The ablation is pending.
- That heading-error training improved robustness. A ±8° yaw error changed neither policy's simulated error by more than 0.3 cm.
- Any absolute accuracy, or comparability with RAPTOR's motion-capture numbers.
- That the PID comparison is like-for-like in feedforward. The stock PID uses position setpoints only.

## 5. Section-by-section specification

**Title.** Propose four candidates and use the first unless another is clearly better:
- "Deployment-Matched Re-Distillation of a Quadrotor Foundation Policy for a Low-Thrust-Margin, UWB-Localized Nano-Quadrotor"
- "What Re-Distillation Fixes: Bias, Lag, and Thrust Margin When a Quadrotor Foundation Policy Meets a 34 g Drone"
- "Moving the Edge of Support: Re-Distilling RAPTOR for a UWB-Localized Crazyflie"
- one of your own.

**Abstract** (150–200 words, one paragraph, no citations, no `\tbd`). Make five moves:
1. Context: foundation policies fly diverse quadrotors zero-shot.
2. Problem: deployment at the edge of their training support (34 g, T/W 1.2–1.9 varying with battery, uneven motors, UWB estimates).
3. Approach: the same algorithm and network, re-distilled on a deployment-matched teacher population and observation model (96 teachers, 48 M steps, about 6.6 h on a laptop).
4. Findings:
   - The zero-shot error is dominated by an altitude sag that grows as the battery drains, and by a 0.2 s lag.
   - At matched voltage, the re-distilled policy holds height within 1 cm where the published one sat 6–7 cm low.
   - The sag returns near the lower edge of the new training range, and the lag is unchanged.
   - You may add at most one headline-totals sentence, with "best two completed runs" stated.
5. Implication: data matching moves the support boundary rather than removing it; lag needs an interface-level fix.

Mention once that errors are measured against the onboard UWB estimate.

**I. Introduction** (about 0.9 page; six paragraphs).
- **P1, context.** Single-airframe RL control [hwangbo2017, koch2019, lambert2019]; transfer across airframes [molchanov2019, zhang2023single, huang2023datt]; training in seconds [l2f]; agile flight [kaufmann2023, song2023]. Then RAPTOR [raptor] as a foundation policy: a teacher–student distillation [sac, rusu2016] into a GRU [gru] student with in-context adaptation, validated with motion capture.
- **P2, gap.** Zero-shot transfer presumes the target lies inside the training support [tobin2017, peng2018]. Nano-quadrotors with UWB [mueller2015, bitcrazelps] stress four axes (Section 4.1); give the numbers, including that 16 of 1,000 teachers resemble the drone. It is unknown how the policy fails there, and whether more breadth or better alignment is the remedy.
- **P3.** The main question and RQ1–RQ3, stated as hypotheses in plain words.
- **P4, approach.** The algorithm and architecture stay fixed; only the training distribution and observation model change. Give the cost (96 teachers, 48 M steps, about 6.6 h on a MacBook Air M2) and the evaluation (shared harness; three controllers, four missions).
- **P5, findings preview.** One sentence per hypothesis, with the evidence status of Section 4.2, including the caveats.
- **P6.** The contributions as a 3-item bullet list (Section 4.3). Add a closing sentence on code and data release only if the authors confirm one: `\tbd{release?}`.

**II. Related Work** (about 0.6 page; four paragraphs with bold run-in heads). End each paragraph with how this work differs.
- **A. Learning-based low-level quadrotor control.** hwangbo2017, koch2019, lambert2019, molchanov2019, l2f, kaufmann2022benchmark (control abstractions), kaufmann2023, song2023, panerati2021.
  - *Differs:* we start from a cross-platform foundation policy and study its deployment edge.
- **B. Generalisation across platforms and conditions.** Domain randomisation [tobin2017, peng2018, loquercio2020]; learned or adaptive dynamics [shi2019lander, oconnell2022]; universal policies with online identification [yu2017uposi]; rapid adaptation [kumar2021rma]; cross-quadrotor controllers [zhang2023single, huang2023datt]; foundation policy [raptor].
  - *Differs:* these widen the training distribution; we examine the opposite move, narrowing it around a deployment target, and what that does and does not buy.
- **C. Privileged teacher–student learning and policy distillation.** chen2019lbc, lee2020, kumar2021rma, openai2020, pinto2018, rusu2016, parisotto2016, teh2017, dagger, duan2016rl2 (recurrent in-context adaptation).
  - *Differs:* our variable is the distillation data distribution and the match between the student's observation model and the deployed estimator and firmware, not the architecture.
- **D. Nano-quadrotors and UWB localisation.** giernacki2017, preiss2017, forster2015, palossi2019; UWB fusion [mueller2015, mueller2017, ledergerber2015, bitcrazelps]; UWB error structure [zhao2021bias].
  - *Differs:* learned low-level control is mostly evaluated with motion capture; we train for, and evaluate with, UWB estimates.

**III. System Design** (about 0.8 page).
- **Fig. 1** (TikZ, single column if it stays legible, otherwise `figure*`) has three parts:
  - *Offline (laptop):* measured platform model (mass, motor shares, T/W against battery, LPS noise) → teacher generator (96 drones × 4 reference paths) → Stage 1, 96 SAC teachers on the privileged 26-D state, 4 in parallel → Stage 2, behaviour cloning (10 rounds), then DAgger-style relabelling (390 rounds). The student gets the firmware-matched 22-D observation, noise, heading error and offset correction → 2,084-parameter GRU → exported C header → firmware.
  - *Online (Crazyflie 2.1):* 8 UWB anchors → Loco deck (TWR ranges) + IMU → EKF → observation builder (p̂ − p_ref, R̂, v̂ − v_ref, ω, a_{t−1}) → GRU policy at 100 Hz → 4 × PWM. Show the keep-alive gate. The ground station runs the mission generator (50 Hz full-state setpoints over the radio) and the safety supervisor.
  - *Simulation harness:* the same mission and safety code drives an L2F model of the drone with the fitted LPS noise model.
- **A. Platform.** Section 8.1: mass, MCU, motor shares, no battery compensation in the learned path (the PID path compensates), T/W against voltage, no magnetometer.
- **B. Positioning.** Loco Positioning System in TWR [bitcrazelps]: 8 anchors in two layers, footprint, geofence, EKF [mueller2015, mueller2017], and the measured σ. Fold the lab layout into the text or into Fig. 1.
- **C. Onboard policy execution.** RLtools inference executor [rltools] at 100 Hz; observation assembly; identical firmware for both RAPTOR policies; weight check (3.6 × 10⁻⁷).
- **D. Ground station and safety.** Setpoint streaming. State that the stock PID uses only the position part of the setpoint. The supervisor rules (land or cut) and the keep-alive timeout.
- **E. Shared simulation harness.** Section 8.2: the same code, the drone model, the noise model, and the pass criteria.

**IV. Methodology** (about 1.3 pages). Use this notation; the equations are given in LaTeX below.
- **A. Problem formulation.**
  - Platform parameters θ; training distribution p_train(θ) against deployment distribution p_dep(θ).
  - Dynamics (1); motor and thrust model with T/W scaling (2); reward (3); termination; episodes.
  - The student π_φ(a_t | o_{1:t}) is recurrent; the teachers μ_i see the privileged state s_t.
  - Frame re-distillation as choosing p_train and the observation model O so they cover p_dep.
- **B. Platform-centred teacher population.**
  - Stratified T/W (4).
  - Measured and random motor asymmetry; narrow ranges for mass, inertia, torque, tilt and motor time constants; a 2 % disturbance.
  - Thrust-aware curricula: start tilt and lap time depend on T/W.
  - The four-path Lissajous reference family (5).
  - Give the rationale for each choice in one clause, and compare against previous RAPTOR in Table I.
- **C. Teacher training.** SAC [sac, sac2] with the hyperparameters of Section 8.4; privileged observation [pinto2018]; best-checkpoint selection; compute.
- **D. Observation-model alignment and distillation.**
  - Tracking-error observation (6), computed exactly as in the firmware; noise; heading error with label-consistent teacher-frame rotation (7).
  - Lag-aware steady-state offset correction (8).
  - Distillation loss (9) and Algorithm 1: behaviour cloning, then on-policy DAgger-style relabelling [dagger] *without dataset aggregation*, trained on each round's data only; best-return student selection.
  - The student is trained from scratch, not initialised from previous RAPTOR.
- **E. Evaluation methodology.**
  - Time-weighted RMS against the estimate (10).
  - Lateral and vertical split; per-run vertical bias and spread (11).
  - Lag estimate and lag-removed error (12).
  - Battery voltage as the thrust-margin proxy, with the approximate map to T/W.
  - Outcome taxonomy.

```latex
% (1) rigid body, world frame; e3 = z axis; d_i = rotor i thrust direction (tilted <= ~2 deg); f_d constant per episode
\dot{\mathbf p}=\mathbf v,\quad m\dot{\mathbf v}=-mg\,\mathbf e_3+\mathbf R\textstyle\sum_{i=1}^{4}f_i\mathbf d_i+\mathbf f_{\mathrm d},\quad
\dot{\mathbf q}=\tfrac12\,\mathbf q\otimes(0,\boldsymbol\omega),\quad \mathbf J\dot{\boldsymbol\omega}=\boldsymbol\tau-\boldsymbol\omega\times\mathbf J\boldsymbol\omega
% (2) first-order motors (normalised rotor speed \bar u_i in [0,1]; setpoint u_i mapped linearly from a_i), quadratic thrust, T/W scaling
\dot{\bar u}_i=(u_i-\bar u_i)/T_i,\ T_i\in\{T_\uparrow,T_\downarrow\};\quad f_i=s\,\kappa_i\,(c_0+c_1\bar u_i+c_2\bar u_i^2);\quad
s=\frac{\lambda\,mg}{4\,(c_0+c_1+c_2)},\ \tfrac14\textstyle\sum_i\kappa_i=1\ \Rightarrow\ \sum_i f_i\big|_{\bar u_i=1}=\lambda mg
% (3) reward; e_R as implemented in L2F: 2 arccos(1-|q_z|); termination gives -100 and ends the episode
r_t=1.5-\lVert\mathbf p_t-\mathbf p^{\mathrm{ref}}_t\rVert-0.1\,e_{R,t}-\lVert\mathbf a_t-\mathbf a_{t-1}\rVert^2
% (4) stratified thrust-to-weight, pi a random permutation of teacher ids, N=96
\lambda_{\pi(i)}=1.25+0.95\,\frac{i+\xi_i}{N},\quad \xi_i\sim\mathcal U(0,1),\ i=0,\dots,N-1
% (5) Lissajous reference about the hover point; phase advances 2*pi per lap time T with a ramp-in of T_r
\mathbf p^{\mathrm{ref}}(t)=\mathbf p_0+\big(A\sin a\varphi(t),\,B\sin b\varphi(t),\,C\sin c\varphi(t)\big)
% (6) student observation (22-D), as assembled by the firmware; hats = estimate (training: truth + noise)
\mathbf o_t=\big[\mathrm{clip}(\hat{\mathbf p}_t-\mathbf p^{\mathrm{ref}}_t),\ \mathrm{vec}(\hat{\mathbf R}_t),\ \mathrm{clip}(\hat{\mathbf v}_t-\mathbf v^{\mathrm{ref}}_t),\ \tilde{\boldsymbol\omega}_t,\ \mathbf a_{t-1}\big]
% (7) heading error per episode; the student sees a yaw-rotated attitude, the teacher sees the whole world turned by psi
\hat{\mathbf q}=\mathbf q_z(\psi)\otimes\mathbf q,\ \psi\sim\mathcal U(-10^\circ,10^\circ);\quad
\mathbf o^{\mathrm T}_t=\big[\mathbf R_z(\psi)\mathbf e_p,\ \mathrm{vec}(\mathbf R_z(\psi)\mathbf R),\ \mathbf R_z(\psi)\mathbf e_v,\ \boldsymbol\omega,\ \mathbf a_{t-1},\ \bar{\mathbf u}\big]
% (8) per-teacher steady-state offset over steps 250-500, masked on moving axes (M_i = I for previous RAPTOR)
\mathbf b_i=\overline{(\mathbf p_t-\mathbf p^{\mathrm{ref}}_t)}_{t\in[250,500]},\qquad \tilde{\mathbf o}_{p,t}=\mathbf o_{p,t}-\mathbf M_i\mathbf b_i,\ \ \mathbf M_i=\mathrm{diag}(m_x,m_y,m_z),\ m_k=0\ \text{if the reference moves along }k
% (9) round-n imitation loss, BPTT over whole 500-step episodes; D_n rolled out by teacher i (n<=10) or by the student (n>10)
\mathcal L_n(\phi)=\frac{1}{|\mathcal D_n|}\sum_{(i,\tau)\in\mathcal D_n}\sum_{t=1}^{500}\big\lVert\pi_\phi(\mathbf o^{\tau}_{1:t})-\mu_i(\mathbf s^{\tau}_t)\big\rVert^2
% (10) time-weighted RMS tracking error against the onboard estimate (restrict the norm to xy or z for the split)
e_{\mathrm{RMS}}=\Big(\textstyle\sum_k\Delta t_k\lVert\hat{\mathbf p}_k-\mathbf p^{\mathrm{ref}}_k\rVert^2\big/\textstyle\sum_k\Delta t_k\Big)^{1/2}
% (11) per-run vertical bias and spread: bar e_z = mean(\hat z - z^ref), sigma_z = std; RMS_z^2 \approx bar e_z^2 + sigma_z^2
% (12) lag: best time shift of the setpoint, searched on a 5 ms grid; lag-removed lateral error = RMS_xy at tau*
\tau^\star=\arg\min_{\tau\in[0,1.5)\,\mathrm s}\mathrm{RMS}_{xy}\big(\hat{\mathbf p}(t),\mathbf p^{\mathrm{ref}}(t-\tau)\big)
```

Explain the heading-error design in one sentence. The teacher sees a consistent world turned by ψ, so it regulates the *estimated* yaw, as the student must, while still tilting in the true direction of the position error. Its label is therefore the right action for what the student perceives.

Explain the offset masking in one sentence. On an axis where the reference moves, the late-episode mean error is lag, not bias, and subtracting it would distort the student's position input.

**Algorithm 1** (distillation):
```
for round n = 1..400:
  for each teacher i (drone θ_i), 94 episodes:
    roll out on θ_i; actor = teacher if n ≤ 10 else student
    label each visited state with μ_i(s_t) from the true, noise-free state
  train student on this round's episodes only: loss (9), BPTT over 500 steps, batch 64, Adam 1e-4
  evaluate student on all 96 drones; keep it if its mean return is the best so far
```

**V. Evaluation** (about 2 pages).
- **A. Experimental design.**
  - Controllers: stock PID (battery-compensated, position-only setpoints), previous RAPTOR and RAPTOR-CF34 (same firmware), all in TWR (rule 3).
  - Missions: compact table (Section 8.3).
  - Real-flight protocol, with the current selection rule and the full protocol as `\tbd` (Section 7).
  - Simulation protocol (Section 8.6).
- Write subsections B–F to this pattern: **hypothesis → prediction → evidence → interpretation → threat to validity**.
- **B. RQ1: structure of the zero-shot error.** Use Section 8.7 (previous RAPTOR's columns, height bias, lag) and the simulated deficits at low T/W.
- **C. RQ2: re-distillation and the support boundary.**
  - The matched-voltage pairs, the height-offset-against-voltage figure (Section 6) and the correlations.
  - The totals, with the battery caveat.
  - The simulated T/W sweep, including the high-T/W cost; tilt recovery; heading robustness.
  - Ablation `\tbd`.
- **D. RQ3: what deployment matching leaves.**
  - The unchanged lag; the simulated setpoint lead; the error budget.
  - Real against simulated error and the unmodelled effects.
  - Floor-related flips, since the simulator has no floor or ground effect [cheeseman1955].
  - Real-flight lead `\tbd`.
- **E. Classical baseline.**
  - PID (`\prov`): no bias but large spread; hover oscillation; a 0.6 s figure-8 lag from missing feedforward; after the lag is removed, its lateral error equals RAPTOR-CF34's.
  - A feedforward baseline (Mellinger [mellinger2011]) is `\tbd`.
- **F. Flight outcomes and failure modes.**
  - Outcome table. Most incomplete flights were hardware events, so completion rate is not a controller metric.
  - The policy-related events.
- **G. Discussion and limitations** (prose).
  - Answer each RQ in one or two sentences.
  - Implications for deploying foundation policies:
    - check support coverage along the axes the deployment stresses, such as thrust margin, not only mass and size;
    - observation-model alignment is cheap;
    - lag needs interface or latency modelling, not data.
  - Limitations:
    - selection rule and small n;
    - battery not controlled;
    - no ground truth;
    - a simulator that favours RAPTOR-CF34;
    - previous-RAPTOR provenance;
    - 5 s training episodes against 32–50 s flights;
    - no battery sag, floor or estimator delay in training.

  An example of the tone wanted:

  > *Not this:* "In hover, RAPTOR-CF34 achieved 8.9 cm, compared with 15.6 cm for previous RAPTOR."
  >
  > *But this:* "If the zero-shot deficit stems from the platform lying at the lower thrust-margin edge of the teachers' support, it should appear as a systematic altitude deficit that grows as the battery drains, rather than as larger spread. Previous RAPTOR's height error is indeed bias-dominated: its mean offset is −6.1 to −12.4 cm in 7 of 8 runs, against a spread of 1.6–4.7 cm, and the offset shrinks with battery voltage (r = +0.95, Fig. X). Both policies fly with the same estimator, firmware and missions. At nearly identical voltage RAPTOR-CF34's offset is −0.7 and −0.1 cm (rectangle, helix), against −6.1 and −7.2 cm, so the sag is a property of the controller, not of the estimate."

**VI. Conclusion** (about 0.2 page). Give one paragraph that answers the main question; do not restate numbers beyond two or three key ones. Follow it with one sentence on future work:
- battery compensation, or battery sag in training;
- floor and take-off modelling;
- real-flight setpoint lead or reference preview;
- the ablation;
- motion-capture ground truth;
- fine-tuning from the published student;
- a second platform.

## 6. Floats plan (6 pages: at most about 6 floats besides Fig. 1)

| # | Float | Source | Priority |
|---|---|---|---|
| Fig. 1 | System overview | TikZ (Section 5/III) | must |
| Table I | Teacher population and student settings, previous RAPTOR vs RAPTOR-CF34 | Section 8.4 | must |
| Fig. 2 | Simulated RMS against T/W, both policies, four missions | `report/figures/sim_tw.pdf` | must |
| Table II | Real flights: total, lateral (xy) and vertical (z) RMS; 3 controllers × 4 missions; PID in `\prov` | Section 8.7 | must |
| Fig. 3 | **New:** per-run mean height offset against mean battery voltage, every completed run, three controllers (PID with hollow markers marked provisional). Add a top axis with the approximate T/W and vertical lines at T/W 1.5 and 1.25 (the two teacher minima). | pgfplots, Section 8.8 | must |
| Table III | Figure-8 lag and lag-removed lateral RMS (6 runs) | Section 8.7 | must |
| Table IV | Simulation: tilt recovery + error budget (combined) | Section 8.6 | should |
| Fig. 4 | Height error against time in the 20 s hover (bias vs oscillation) | `report/figures/hover_height.pdf` | optional |

Notes on the existing figures:
- The PDFs in `report/figures/` were drawn for a one-column report, so check that they are legible at `\columnwidth`.
- Figures with a PID legend (`real_rms`, `hover_height`, `battery`, `real_topviews`) label it "Stock PID (TDoA2)". Do not include them as they are: put "regenerate with PID label 'Stock PID' after the TWR re-fly" in the TODO list. Do not edit the figure scripts.
- Other available figures: `teachers.pdf` (T/W coverage of both teacher populations), `student_curve.pdf`, `lab_layout.pdf`, `missions.pdf`, `real_topviews.pdf`. Use them only if space allows.

## 7. Pending work (write as `\tbd{}` placeholders)

1. **Re-fly the stock PID in TWR** on all four missions; replace every `\prov` value.
2. **Full real-flight protocol.**
   - At least 5 completed runs per controller × mission.
   - Battery controlled: record the resting voltage and interleave controllers within a battery window.
   - Report mean ± std over *all* completed runs, keeping best-two for continuity, with a bootstrap CI or Welch test.
3. **Ablation**, in simulation on the full grid and in real flight on hover and figure-8 at matched voltage. Each variant drops one change:
   - previous RAPTOR's T/W range (1.5–5) at 34 g;
   - equal motors;
   - plain position and velocity inputs;
   - no input noise and no heading error;
   - offset correction on all axes.

   Metrics: mean height offset, z RMS, total RMS, lag.
4. **Setpoint lead in real flight**: 0.1–0.2 s for the RAPTOR policies, about 0.6 s for PID, on the figure-8.
5. **Feedforward classical baseline**: the firmware's Mellinger controller [mellinger2011] in TWR. The flight script already supports `--controller mellinger` on the stock firmware.
6. **Cost of specialisation** (simulation): fly RAPTOR-CF34 on drones outside its range (e.g. T/W 2.5–5, or the previous RAPTOR's distribution).
7. Optional:
   - motion-capture ground truth for a subset of flights;
   - fine-tuning from the published student instead of training from scratch;
   - a second platform.
8. **Hardware**: repair the Loco-deck fault behind most incomplete flights before items 1–5.

## 8. Facts (authoritative; use nothing else)

### 8.1 Platform and positioning
- **Drone.** Crazyflie 2.1 with the Loco Positioning deck (DWM1000 UWB) and a 350 mAh LiPo, 34.23 g as flown.
  - MCU: STM32F405. The drone has no magnetometer, so yaw is weakly observable.
  - Per-motor thrust relative to the mean: 0.94, 1.10, 0.94, 1.02, estimated from each motor's share of the command in hover.
- **Thrust margin.** The learned-controller path maps the policy output linearly to motor PWM with **no battery compensation**, so the effective T/W falls as the battery sags.
  - From hover logs, T/W is about 1.9 at 3.7 V, 1.3 at 3.2 V and 1.2 at 3.0 V. Linear interpolation (approximate): 3.10 V ≈ 1.25; 3.37 V ≈ 1.5; 3.47 V ≈ 1.6; 3.75 V ≈ 1.9.
  - The stock PID path *does* compensate for battery voltage.
- **Anchors and flight volume.** 8 UWB anchors (x, y, z in m):

  | Anchor | Position | Anchor | Position |
  |---|---|---|---|
  | A0 | (0, 1.0, 0.30) | A4 | (0, −0.8, 2.52) |
  | A1 | (0, 7.4, 2.64) | A5 | (0, 5.8, 0.30) |
  | A2 | (5.04, 5.8, 0.30) | A6 | (5.04, 7.4, 2.57) |
  | A3 | (5.04, −0.8, 2.52) | A7 | (5.04, 1.0, 0.30) |

  - Two layers: floor at 0.30 m, ceiling at 2.52–2.64 m. Footprint 5.04 × 8.2 m.
  - Geofence 0.5 m inside the anchor box: x 0.5–4.54 m, y 1.5–5.3 m, z ≤ 1.5 m.
  - 173 take-offs over the project, median take-off point (2.42, 3.37) m.
- **Estimation.** TWR ranges fused with the IMU by the onboard EKF.
  - Measured EKF position σ on our flights: about 4.9 cm. Bitcraze quotes about 10 cm accuracy for LPS.
  - LPS noise model fitted to the TWR flight logs:

    | Component | Value (x / y / z where given) |
    |---|---|
    | Slow position drift | 4 / 4 / 5 cm, 5 s time constant |
    | Position white noise | 0.8 / 0.8 / 1.4 cm |
    | Velocity | 3 cm/s, plus a slow 2 cm/s |
    | Attitude | 0.3° |
    | Gyro | 0.01 rad/s |

### 8.2 Onboard software, ground station, simulation harness
- **Onboard controller.** An out-of-tree controller in a Crazyflie firmware fork embeds the RLtools inference executor; the policy runs at 100 Hz.
  - Both RAPTOR policies use the identical firmware image; only the weights differ.
  - Flashed vs trained weights: largest output difference 3.6 × 10⁻⁷ over a 500-step test.
- **Onboard observation (22).** clip(p̂ − p_ref) (3); rotation matrix from the EKF quaternion (9); clip(v̂ − v_ref) (3); raw gyro in rad/s (3); previous action (4).
- **Onboard output.** 4 values in [−1, 1], mapped linearly to PWM.
- **Motor gating.** The fork disables the stock supervisor. The motors run only while keep-alive packets arrive (200 ms timeout). At start they idle at 25 % for 0.5 s, then the policy takes over.
- **Ground station** (Python, cflib).
  - The mission generator streams full-state setpoints (position, velocity, acceleration) at 50 Hz over the radio, the same stream for every controller.
  - The stock PID uses only the position part of the setpoint (no velocity or acceleration feedforward). The firmware's Mellinger controller would use both.
- **Safety supervisor.**
  - *Lands* on: LPS uncertainty > 15 cm; tracking error above a 1.0–1.5 m threshold; more than 0.3 m outside the geofence; battery < 3.0 V for 1 s; an operator stop.
  - *Lands blind* (a descent from the last known position) when there has been no estimate for 1 s.
  - *Cuts the motors* when upside down (> 90°), crashed on the floor, or 2 m off the landing path. The firmware cuts them on radio loss.
  - A pre-flight check verifies the anchor set and the identity of the flashed policy.
- **Simulation harness.**
  - The same mission and safety code drives an L2F-based backend that emulates the firmware's learned-controller logic (warm-up, output clipping).
  - The model is 34.23 g with the measured motor imbalance and the fitted LPS noise. The policy flies on the simulated estimate; errors are measured against the true state.
  - Pass criteria: the flight finishes its route, never tilts past 60°, and touches down below 2 m/s.

### 8.3 Missions

All missions are streamed by the same code to every controller. Each starts and ends on the floor at the take-off point, with a 1.5 s spin-up and a slow climb and landing that are never scored.

| Mission | Geometry | Scored / total | Peak speed |
|---|---|---|---|
| Hover | 1 m above take-off, 20 s | 20 / 37 s | 0 |
| Rectangle | 1 × 1 m at 1 m; 7 moves of 3 s with 1 s holds | 28 / 50 s | 0.73 m/s |
| Figure-8 | one 8 s lap at 1 m; x ±1 m, y ±0.54 m | 8 / 32 s | 1.34 m/s |
| Helix | radius 0.5 m, 0.5 → 1.3 m, two 8 s turns | 18 / 40.5 s | 0.40 m/s |

### 8.4 Method details (both RAPTOR policies unless stated)
- **Simulator.** L2F at 100 Hz: RK4 integration, first-order motors with separate rise and fall time constants, quadratic thrust. No floor or ground effect, no battery sag, no estimator delay.
- **MDP.**
  - Action a ∈ [−1, 1]⁴, mapped to rotor-speed setpoints.
  - Teacher observation (26), the privileged true state: position error 3, rotation matrix 9, velocity error 3, angular velocity 3, previous action 4, rotor speeds 4.
  - Student observation (22): the same without rotor speeds.
  - Reward as in (3): constant 1.5, position weight 1, orientation weight 0.1, action-change weight 1 per rotor.
  - Termination (reward −100): speed > 2 m/s, rotation rate > 35 rad/s, or position error > 1 m (RAPTOR-CF34) or 20 × rotor distance (previous RAPTOR).
  - Episodes of 500 steps (5 s); 10 % start at rest on the setpoint. γ = 0.99. Best possible return 750.
- **Teachers (SAC).**
  - Actor: MLP 3 × 64 ReLU, squashed Gaussian. Twin critics: 3 × 256. Polyak τ = 0.005.
  - Critic updated every step, actor every 2nd step. Batch 128.
  - Adam lr 3 × 10⁻⁴ (1 × 10⁻⁴ for α); target entropy −2; 10,000 warm-up steps; the replay buffer keeps every step.
  - Evaluated every 1 % of training over 100 episodes; best checkpoint kept.
- **Student.**
  - Dense(16, ReLU) → GRU(16) → Dense(4); 2,084 parameters, the same network in both policies.
  - Rounds 1–10: behaviour cloning (the teacher flies). Then the student flies and the teacher labels with its deterministic action from the true state.
  - Each round trains on that round's data only. MSE over whole 500-step sequences (BPTT), batch 64, Adam 1 × 10⁻⁴.
  - The student with the best mean return over all training drones is kept.
- **Steady-state offset.** Each teacher's mean position error over steps 250–500 of its evaluation is subtracted from the student's position input during distillation: on all axes for previous RAPTOR, only on axes where the reference does not move for RAPTOR-CF34.

**Table I material (teachers):**

| Setting | Previous RAPTOR | RAPTOR-CF34 |
|---|---|---|
| Mass | 20 g – 5 kg (median 885 g) | 34.23 g × U(0.98, 1.02) → 33.5–34.9 g |
| Thrust-to-weight | 1.5 – 5 (median 3.2) | 1.25 – 2.2, stratified (4); realised 1.255–2.200, median 1.72 |
| Motor balance | all four equal | odd ids: measured imbalance × U(0.96, 1.04) per motor; even ids: U(0.9, 1.1) per motor; normalised to mean 1 (strongest/weakest 1.04–1.27, median 1.17) |
| Inertia | very wide | Crazyflie model × U(1.0, 1.4) roll/pitch, × U(1.0, 1.3) yaw (Jxx 9.4–13.2, Jzz 17.5–22.7 × 10⁻⁶ kg m²) |
| Rotor torque constant | 0.005 – 0.05 | 4.665 × 10⁻³ × U(0.8, 1.2), × U(0.9, 1.1) per rotor; rotor tilt U(±0.035) rad per axis (about ±2°) |
| Motor time constants | rise 30–100 ms, fall 30–300 ms | rise 42–72 ms, fall 175–299 ms |
| Random push | 0.005–18.6 % of weight (median 2.8 %) | 2 % of weight (constant per episode) |
| Teachers × steps | 1,000 × 1 M (1 B) | 96 × 500 k (48 M) |
| Start state | tilt up to 90°; ±0.29 to ±2.3 m (scaled to size), ±1 m/s, ±1 rad/s | tilt up to 30° / 45° / 60° for T/W < 1.4 / < 1.6 / otherwise (15 / 20 / 61 teachers); ±0.3 m, ±0.5 m/s, ±1 rad/s |
| References | one rotated figure-8 in the current upstream code (April 2025 run unconfirmed) | 4 Lissajous paths (5), 24 teachers each, by id mod 4: hover (A = B = C = 0); demo figure-8 (A = 1 m, a = 1; B = 0.5 m, b = 2); rotated (A = 0.5, a = 2; B = 1, b = 1); small with height (A = 0.5, a = 1; B ~ U(0.25, 0.5), b = 2; C = 0.2 m, c = 1). Lap U(9, 12) s if T/W < 1.4, else U(6.5, 10) s; ramp-in U(0, 2) s. Each episode restarts the path, so a 5 s episode covers 33–77 % of a lap |
| Position limit | 20 × rotor distance | 1 m |
| Teachers resembling this drone | 16 of 1,000 (T/W < 2 and mass < 50 g) | all |

**Table I material (student):**

| Setting | Previous RAPTOR | RAPTOR-CF34 |
|---|---|---|
| Rounds × episodes | 1,000 × about 10 k | 400 × 9,024 (94 per teacher) |
| Position and velocity inputs | plain position and velocity | error to the moving setpoint, as computed by the firmware |
| Input noise (per step) | none | position 0.7 cm, velocity 3 cm/s, orientation 0.01, gyro 0.05 rad/s |
| Heading-estimate error | none | ψ ~ U(±10°) per episode; teacher frame rotated to match (7) |
| Offset correction | all axes | non-moving axes only (8) |
| Initialisation | — | from scratch |

**Compute and engineering (RAPTOR-CF34)**
- Teachers: 4 processes in parallel on a MacBook Air M2 (8 GB), 5 h 16 min, about 2,670 steps/s in aggregate.
- Distillation: one process, about 12 s per round, 82 min. Total about 6.6 h.
- Two upstream training-code issues were fixed (optional footnote): a missing optimiser initialisation that produced NaN after the first step, and a below-threshold teacher aborting the whole run.

### 8.5 Training outcomes (RAPTOR-CF34)
- **Teachers at their kept checkpoints** (mean evaluation return; share of episodes ended early):

  | Path | Return | Ended early |
  |---|---|---|
  | Hover | 682.3 | 0 % |
  | Demo figure-8 | 621.2 | 0.9 % |
  | Rotated figure-8 | 637.0 | 0.2 % |
  | Small figure-8 with height | 651.8 | 1.1 % |
  | All 96 | 648.1 | — |

  - All 96 teachers passed the acceptance threshold (return 300).
  - The 15 teachers with T/W < 1.4 averaged 635.7.
  - Returns at the last training step ranged from 389 to 695 (mean 620.5).
- **Student.**
  - Teacher-flown rounds: about 648.
  - The first student-flown round returned −56: it crashed within 0.5 s.
  - The return reached about 600 within about 50 rounds. The best was 644.8 at round 304 of 400, against the teachers' about 648.
  - 1.3 % of training episodes ended early (on the training drones, not held-out ones).

### 8.6 Simulation results (RMS cm against the **true** position; previous / CF34)
- **T/W sweep.** 4 missions × T/W {1.25, 1.35, 1.5, 1.7, 2.0} × noise {×1, ×1.5} × 6 seeds = 240 flights per policy. Normal noise shown:

  | T/W | Hover | Rectangle | Figure-8 | Helix |
  |---|---|---|---|---|
  | 1.25 | 13.8 / 9.2 | 14.7 / 10.1 | 19.0 / 19.5 | 14.2 / 10.0 |
  | 1.35 | 10.5 / 7.4 | 11.6 / 8.3 | 16.0 / 14.3 | 11.0 / 8.1 |
  | 1.5 | 8.5 / 7.4 | 9.6 / 8.3 | 14.2 / 13.0 | 9.1 / 8.2 |
  | 1.7 | 7.8 / 7.7 | 9.0 / 8.5 | 13.4 / 13.0 | 8.4 / 8.4 |
  | 2.0 | 7.7 / 7.9 | 8.7 / 8.6 | 13.0 / 13.3 | 8.2 / 8.6 |

  - From T/W 1.7 up, the two policies are within 0.5 cm in every mission.
  - Passed: 240 / 240 (previous) and 239 / 240 (CF34; one hard landing, rectangle, T/W 2.0, noise ×1.5).
  - CF34 had the lower error in 159 of 240 same-seed pairs.
- **Post-training grid.** Hover 20 s and figure-8; T/W {1.35, 1.5, 1.7, 2.0} × noise {×1.0, ×1.5} × yaw-estimate error {0, ±8°} × 3 seeds. All 72 flights per mission completed for both policies. Yaw error 0 shown:

  | T/W | Hover ×1.0 | Hover ×1.5 | Figure-8 ×1.0 | Figure-8 ×1.5 |
  |---|---|---|---|---|
  | 1.35 | 9.7 / 6.7 | 12.3 / 9.7 | 15.8 / 14.0 | 16.5 / 15.2 |
  | 1.5 | 8.5 / 6.2 | 11.2 / 8.7 | 14.5 / 13.4 | 15.7 / 15.0 |
  | 1.7 | 7.4 / 6.8 | 10.1 / 9.3 | 13.6 / 14.0 | 15.1 / 15.9 |
  | 2.0 | 7.0 / 7.0 | 9.7 / 10.0 | 13.0 / 14.6 | 15.0 / 17.0 |

  - Medians: hover 9.7 vs 7.9; figure-8 15.1 vs 14.8.
  - A ±8° yaw error changed no result by more than 0.3 cm, for either policy.
  - CF34's worst case relative to previous RAPTOR is T/W 2.0 with ×1.5 noise. This is the specialisation cost.
- **Tilt recovery.** Hold a point from a tilted start with ±0.3 m, ±0.5 m/s and ±1 rad/s offsets; 100 episodes per setting.
  - Up to 45°: 100 / 100 for both. At 60°: CF34 failed once (T/W 1.4).
  - Up to 90° (recovered of 100, previous / CF34): T/W 1.4: 78 / 90; T/W 1.6: 92 / 99; T/W 2.0: 98 / 100.
  - CF34 trained on starting tilts of at most 60°.
- **Error budget** (CF34, T/W 1.5; with LPS noise → with perfect position): hover 7.4 → 2.3; rectangle 8.3 → 4.1; helix 8.2 → 4.2; figure-8 13.0 → 11.7. In the first three, positioning noise is most of the error; in the figure-8 the controller, including its lag, is the limit.
- **Lag and setpoint lead** (CF34, simulation).
  - Predicted lag 0.08–0.10 s.
  - A 0.10 s lead: figure-8 13.0 → 10.4 cm at T/W 1.5 (about −20 % across T/W 1.35–2.0).
  - Rectangle 8.3 → 8.0 cm with a 0.05–0.10 s lead. Helix: no gain (+0.5 cm at 0.10 s). Hover: unchanged.
  - A 0.20 s lead is worse than none.
- **Caveat.** The harness uses the engine and drone model RAPTOR-CF34 trained on, so it favours CF34. The slow LPS drift was not in training.

### 8.7 Real flights (RMS cm against the onboard estimate; every PID value is `\prov`)

**Selection rule.** Per controller × mission: the mean of the two completed runs with the lowest error. "Completed" means the run finished its scored part.
- One previous-RAPTOR rectangle run (15.9 cm) was scored over the 22.7 s before its telemetry froze, and counted as completed; mark it ‡.
- RAPTOR-CF34 vs previous RAPTOR: −43 % (hover), −12 % (rectangle), −23 % (figure-8), +10 % (helix).

**Total error**, mean of the two selected runs with the run values in brackets:

| Mission | Stock PID `\prov` | Previous RAPTOR | RAPTOR-CF34 |
|---|---|---|---|
| Hover | 15.0 (14.3 / 15.7) | 15.6 (14.8 / 16.4) | 8.9 (8.0 / 9.8) |
| Rectangle | 18.5 (18.3 / 18.7) | 14.5 (13.0 / 15.9‡) | 12.8 (11.8 / 13.7) |
| Figure-8 | 47.1 (45.9 / 48.4) | 27.1 (25.3 / 28.8) | 20.9 (20.7 / 21.1) |
| Helix | 35.1 (28.9 / 41.2) | 11.2 (9.7 / 12.6) | 12.3 (11.9 / 12.7) |

**Lateral (xy) and vertical (z) error**, PID / previous / CF34:

| Mission | Lateral | Vertical |
|---|---|---|
| Hover | 8.2 / 11.5 / 7.6 | 12.5 / 10.5 / 3.9 |
| Rectangle | 17.2 / 12.0 / 12.4 | 6.8 / 8.1 / 2.9 |
| Figure-8 | 44.6 / 24.2 / 20.5 | 15.3 / 12.1 / 3.8 |
| Helix | 30.6 / 8.9 / 11.8 | 16.8 / 6.7 / 3.5 |

**Height error per selected run**: mean, negative below the setpoint (std), in cm:

| Mission | Stock PID `\prov` | Previous RAPTOR | RAPTOR-CF34 |
|---|---|---|---|
| Hover | +3.1 (10.8), +1.7 (13.6) | −10.2 (1.6), −10.0 (3.7) | +0.2 (1.2), −4.0 (5.2) |
| Rectangle | +0.6 (7.4), +0.3 (6.2) | −6.1 (3.7), −7.8 (4.7) | −0.7 (2.7), −0.3 (3.0) |
| Figure-8 | −0.6 (15.0), +2.0 (15.4) | −10.1 (4.5), −12.4 (4.5) | −1.6 (4.2), −1.1 (2.8) |
| Helix | +1.1 (11.1), −1.6 (22.4) | −1.9 (4.5), −7.2 (4.3) | +0.6 (3.5), −0.1 (3.4) |

- The stock PID oscillates vertically in the hover, ±11–14 cm (1σ), with a period of 2.9–3.3 s (`\prov`).

**Figure-8 lag** (the setpoint shift that best aligns the estimate; lateral RMS as flown → with the lag removed):

| Controller | Lag (s) | Run 1 | Run 2 | Lateral error removed |
|---|---|---|---|---|
| Stock PID `\prov` | 0.59 / 0.63 | 43.3 → 14.2 | 45.8 → 14.1 | 67 % / 69 % |
| Previous RAPTOR | 0.18 / 0.20 | 22.8 → 16.3 | 25.6 → 19.0 | 29 % / 26 % |
| RAPTOR-CF34 | 0.17 / 0.17 | 20.2 → 14.1 | 20.9 → 14.6 | 30 % / 30 % |

- The simulation predicted about 0.10 s of lag for CF34.
- With the lag removed, PID's lateral error (14.1–14.2 cm) matches CF34's (14.1–14.6 cm).

**Mean battery voltage per selected run** (V; same run order as above):

| Mission | PID `\prov` | Previous | CF34 |
|---|---|---|---|
| Hover | 3.41 / 3.53 | 3.26 / 3.30 | 3.72 / 3.22 |
| Rectangle | 3.16 / 3.21 | 3.41 / 3.32 | 3.44 / 3.60 |
| Figure-8 | 3.49 / 3.51 | 3.28 / 3.22 | 3.75 / 3.91 |
| Helix | 3.47 / 3.50 | 3.75 / 3.47 | 3.56 / 3.49 |

**Battery confound.**
- *Figure-8:* confounded. CF34's selected runs flew at 3.75 and 3.91 V, previous RAPTOR's at 3.22 and 3.28 V. CF34's other completed figure-8 runs, at 3.10–3.15 V, scored 28.6–31.9 cm, no better than previous RAPTOR's 25.3–28.8 cm at a slightly higher voltage.
- *Hover:* partly matched. CF34's run at 3.22 V (9.8 cm) beat both previous-RAPTOR runs at 3.26–3.30 V (14.8 and 16.4 cm).
- *Rectangle and helix:* voltages overlap (rectangle 3.44–3.60 vs 3.32–3.41 V; helix 3.49–3.56 vs 3.47–3.75 V), so these are the fairest comparisons. Totals: 12.8 vs 14.5 and 12.3 vs 11.2 cm, within 2 cm.
- *Height where batteries overlap:* CF34 2.7–3.5 cm z RMS (rectangle and helix, 3.44–3.56 V) vs previous 7.1–9.1 cm (3.32–3.47 V).

**Other completed CF34 runs, all on a weak battery:**
- Hover: 15.8 cm at 3.17 V (z 12.6); 13.0 at 3.14 V (z 5.7); 16.5 at 3.09 V (z 8.5).
- Figure-8: 28.6 at 3.15 V (z 14.4); 30.2 at 3.10 V (z 20.2); 31.9 at 3.12 V (z 18.8).

**Excluded run.** One more completed previous-RAPTOR figure-8 run (3.96 V) shows 124 cm because its telemetry froze. It is an artefact and is excluded from every analysis; mention it only if Fig. 3 or the battery figure would otherwise look incomplete.

**Outcomes of every attempt** on the standard missions (PID / previous / CF34; PID is `\prov`):

| Outcome | Count |
|---|---|
| Completed | 8 / 9 / 14 |
| Positioning or telemetry lost | 7 / 7 / 12 |
| Too far from setpoint | 3 / 4 / 1 |
| Flipped | 0 / 2 / 2 |
| Stopped by operator | 3 / 4 / 1 |
| Low battery | 0 / 0 / 1 |
| All attempts | 21 / 26 / 31 |

Completed / attempted per mission (PID / previous / CF34): hover 2/2, 2/7, 5/12; rectangle 2/10, 2/4, 2/6; figure-8 2/2, 3/8, 5/10; helix 2/7, 2/7, 2/3.

**Failure events.**
- Most incomplete flights were hardware events: the Loco deck went silent mid-flight (blind landing), or the drone stopped sending telemetry while the radio link stayed at 100 %.
- **RAPTOR-CF34:**
  - Two take-off flips on a weak battery (T/W ≈ 1.2). The drone sat tipped about 6° on its legs for about 2 s, then flipped at lift-off.
  - One unexplained upset at 3.0 V. The logged state was steady, and the gyro is not logged.
  - Two further flips 3–5 s into blind landings, after the deck died and the estimate jumped (speed 0.06 → 1.8 m/s in 0.1 s). These were on 35 s hovers outside the table, and are not policy failures.
- **Previous RAPTOR:**
  - One helix flight in which, with positioning healthy, a lateral swing grew from 12 to 98 cm until the safety checks ended it.
  - Two flips near the floor: one about 1 s into take-off (pitch past 70° at 0.12 m), one at touchdown.
- Both policies flipped only near the floor, consistent with training that has no floor.

**Simulation vs reality.** CF34's best figure-8 (3.75 V, T/W ≈ 1.7–1.9) scored 20.7 cm against the estimate, vs 13–14 cm against the truth in simulation at T/W 1.7–2.0. Its lag was 0.17 s, against 0.10 s predicted. Unmodelled effects:
- estimator delay;
- battery sag within a flight;
- floor and take-off;
- slow LPS drift beyond the fitted model;
- 5 s training episodes against 32–50 s flights.

**External reference points.**
- RAPTOR [raptor] reports 0.07–0.19 m (mean 0.11 m) tracking RMSE on 10 real quadrotors with motion capture. Not comparable with our estimate-relative errors.
- L2F [l2f]: TD3 with an asymmetric actor-critic and a reward curriculum, about 18 s (about 300 k steps) of training on a laptop, flown on a 27 g Crazyflie.

### 8.8 Height offset against battery voltage (every completed run except the frozen-telemetry artefact; data for Fig. 3)

Each entry is: mission, mean battery voltage (V) → mean height offset (std), in cm. Entries marked \* are the selected runs.

| Previous RAPTOR (n = 8) | RAPTOR-CF34 (n = 14) | Stock PID `\prov` (n = 8) |
|---|---|---|
| figure-8 3.22 → −12.4 (4.5)\* | hover 3.09 → −7.2 (4.5) | rectangle 3.16 → +0.6 (7.4)\* |
| hover 3.26 → −10.2 (1.6)\* | figure-8 3.10 → −17.6 (9.8) | rectangle 3.21 → +0.3 (6.2)\* |
| figure-8 3.28 → −10.1 (4.5)\* | figure-8 3.12 → −15.4 (10.8) | hover 3.41 → +3.1 (10.8)\* |
| hover 3.30 → −10.0 (3.7)\* | hover 3.14 → −5.0 (2.7) | helix 3.47 → +1.1 (11.1)\* |
| rectangle 3.32 → −7.8 (4.7)\*‡ | figure-8 3.15 → −11.9 (8.1) | figure-8 3.49 → −0.6 (15.0)\* |
| rectangle 3.41 → −6.1 (3.7)\* | hover 3.17 → −8.8 (9.1) | helix 3.50 → −1.6 (22.4)\* |
| helix 3.47 → −7.2 (4.3)\* | hover 3.22 → −4.0 (5.2)\* | figure-8 3.51 → +2.0 (15.4)\* |
| helix 3.75 → −1.9 (4.5)\* | rectangle 3.44 → −0.7 (2.7)\* | hover 3.53 → +1.7 (13.6)\* |
| | helix 3.49 → −0.1 (3.4)\* | |
| | helix 3.56 → +0.6 (3.5)\* | |
| | rectangle 3.60 → −0.3 (3.0)\* | |
| | hover 3.72 → +0.2 (1.2)\* | |
| | figure-8 3.75 → −1.6 (4.2)\* | |
| | figure-8 3.91 → −1.1 (2.8)\* | |

**Correlation of mean height offset with voltage:**
- Previous RAPTOR: r = +0.95 (slope +18.0 cm/V).
- RAPTOR-CF34: r = +0.76 (slope +16.4 cm/V).
- Stock PID: r = +0.04 (`\prov`). This is consistent with its battery-compensated thrust path and integral action; its vertical error is spread, not bias.

**Permitted summary** (do not sharpen it):
- Previous RAPTOR sat at least 6 cm low in every run at or below 3.47 V (T/W ≲ 1.6, near the lower edge of its teachers' 1.5–5 range), and −1.9 cm at 3.75 V.
- RAPTOR-CF34 stayed within ±1.6 cm in every run at or above 3.44 V. It sagged 4.0–17.6 cm only at 3.09–3.22 V (T/W ≈ 1.25–1.3, the lower edge of its 1.25–2.2 range).
- At matched voltage and mission: rectangle 3.41 vs 3.44 V gives −6.1 vs −0.7 cm; helix 3.47 vs 3.49 V gives −7.2 vs −0.1 cm.
- The data are consistent with the sag appearing as the effective thrust margin approaches the lower edge of each policy's teacher distribution. Re-distillation moved that boundary rather than removing it.

**Caveats to state alongside it:**
- There are no runs between 3.22 and 3.44 V for CF34, or between 3.47 and 3.75 V for previous RAPTOR, so neither onset can be pinned down.
- The voltage-to-T/W map is approximate.
- The missions are not balanced across voltages: CF34's weak-battery runs are hover and figure-8 only.
- The offsets are relative to the estimate.
- In the figure-8 at about 3.1–3.3 V, CF34 (−11.9 to −17.6 at 3.10–3.15 V) is no better than previous RAPTOR (−10.1 and −12.4 at 3.22–3.28 V).

## 9. References (cite only these; key → entry → use)

Learning method and tools
- `l2f`: J. Eschmann, D. Albani, G. Loianno, "Learning to Fly in Seconds," *IEEE Robotics and Automation Letters*, 2024 (arXiv:2311.13081). The L2F simulator; TD3 with an asymmetric actor-critic; seconds-scale training; a 27 g Crazyflie.
- `raptor` (VERIFY authors and venue): J. Eschmann, D. Albani, G. Loianno, "RAPTOR: A Foundation Policy for Quadrotor Control," arXiv:2509.11481, 2025. The foundation policy, as summarised in Section 4.1.
- `rltools` (VERIFY venue): J. Eschmann, D. Albani, G. Loianno, "RLtools: A Fast, Portable Deep Reinforcement Learning Library for Continuous Control," *Journal of Machine Learning Research*, 2024 (arXiv:2306.03530). The training library and on-device inference.
- `sac`: T. Haarnoja, A. Zhou, P. Abbeel, S. Levine, "Soft Actor-Critic: Off-Policy Maximum Entropy Deep Reinforcement Learning with a Stochastic Actor," ICML 2018.
- `sac2`: T. Haarnoja et al., "Soft Actor-Critic Algorithms and Applications," arXiv:1812.05905, 2018. Automatic temperature tuning.
- `td3`: S. Fujimoto, H. van Hoof, D. Meger, "Addressing Function Approximation Error in Actor-Critic Methods," ICML 2018.
- `pinto2018`: L. Pinto, M. Andrychowicz, P. Welinder, W. Zaremba, P. Abbeel, "Asymmetric Actor Critic for Image-Based Robot Learning," RSS 2018. Privileged critic.
- `dagger`: S. Ross, G. Gordon, D. Bagnell, "A Reduction of Imitation Learning and Structured Prediction to No-Regret Online Learning," AISTATS 2011.
- `gru`: K. Cho et al., "Learning Phrase Representations using RNN Encoder–Decoder for Statistical Machine Translation," EMNLP 2014.

Learning-based quadrotor control
- `hwangbo2017`: J. Hwangbo, I. Sa, R. Siegwart, M. Hutter, "Control of a Quadrotor with Reinforcement Learning," *IEEE RA-L*, 2017.
- `koch2019`: W. Koch, R. Mancuso, R. West, A. Bestavros, "Reinforcement Learning for UAV Attitude Control," *ACM Transactions on Cyber-Physical Systems*, 2019.
- `lambert2019`: N. O. Lambert, D. S. Drew, J. Yaconelli, S. Levine, R. Calandra, K. S. J. Pister, "Low-Level Control of a Quadrotor With Deep Model-Based Reinforcement Learning," *IEEE RA-L*, 2019. Crazyflie.
- `molchanov2019`: A. Molchanov, T. Chen, W. Hönig, J. A. Preiss, N. Ayanian, G. S. Sukhatme, "Sim-to-(Multi)-Real: Transfer of Low-Level Robust Control Policies to Multiple Quadrotors," IROS 2019. One policy, several quadrotors.
- `kaufmann2022benchmark`: E. Kaufmann, L. Bauersfeld, D. Scaramuzza, "A Benchmark Comparison of Learned Control Policies for Agile Quadrotor Flight," ICRA 2022. Control abstractions and action spaces.
- `kaufmann2023`: E. Kaufmann, L. Bauersfeld, A. Loquercio, M. Müller, V. Koltun, D. Scaramuzza, "Champion-Level Drone Racing Using Deep Reinforcement Learning," *Nature*, 2023.
- `song2023`: Y. Song, A. Romero, M. Müller, V. Koltun, D. Scaramuzza, "Reaching the Limit in Autonomous Racing: Optimal Control versus Reinforcement Learning," *Science Robotics*, 2023.
- `panerati2021`: J. Panerati, H. Zheng, S. Zhou, J. Xu, A. Prorok, A. P. Schoellig, "Learning to Fly—a Gym Environment with PyBullet Physics for Reinforcement Learning of Multi-agent Quadcopter Control," IROS 2021.

Generalisation and adaptation
- `tobin2017`: J. Tobin, R. Fong, A. Ray, J. Schneider, W. Zaremba, P. Abbeel, "Domain Randomization for Transferring Deep Neural Networks from Simulation to the Real World," IROS 2017.
- `peng2018`: X. B. Peng, M. Andrychowicz, W. Zaremba, P. Abbeel, "Sim-to-Real Transfer of Robotic Control with Dynamics Randomization," ICRA 2018.
- `loquercio2020`: A. Loquercio, E. Kaufmann, R. Ranftl, A. Dosovitskiy, V. Koltun, D. Scaramuzza, "Deep Drone Racing: From Simulation to Reality with Domain Randomization," *IEEE Transactions on Robotics*, 2020.
- `yu2017uposi`: W. Yu, J. Tan, C. K. Liu, G. Turk, "Preparing for the Unknown: Learning a Universal Policy with Online System Identification," RSS 2017.
- `kumar2021rma`: A. Kumar, Z. Fu, D. Pathak, J. Malik, "RMA: Rapid Motor Adaptation for Legged Robots," RSS 2021.
- `shi2019lander`: G. Shi, X. Shi, M. O'Connell, R. Yu, K. Azizzadenesheli, A. Anandkumar, Y. Yue, S.-J. Chung, "Neural Lander: Stable Drone Landing Control Using Learned Dynamics," ICRA 2019. Learned ground-effect residual.
- `oconnell2022`: M. O'Connell, G. Shi, X. Shi, K. Azizzadenesheli, A. Anandkumar, Y. Yue, S.-J. Chung, "Neural-Fly Enables Rapid Learning for Agile Flight in Strong Winds," *Science Robotics*, 2022.
- `zhang2023single`: D. Zhang, A. Loquercio, X. Wu, A. Kumar, J. Malik, M. W. Mueller, "Learning a Single Near-Hover Position Controller for Vastly Different Quadcopters," ICRA 2023.
- `huang2023datt`: K. Huang, R. Rana, A. Spitzer, G. Shi, B. Boots, "DATT: Deep Adaptive Trajectory Tracking for Quadrotor Control," CoRL 2023.

Teacher–student, distillation, in-context adaptation
- `chen2019lbc`: D. Chen, B. Zhou, V. Koltun, P. Krähenbühl, "Learning by Cheating," CoRL 2019.
- `lee2020`: J. Lee, J. Hwangbo, L. Wellhausen, V. Koltun, M. Hutter, "Learning Quadrupedal Locomotion over Challenging Terrain," *Science Robotics*, 2020.
- `openai2020`: OpenAI (M. Andrychowicz et al.), "Learning Dexterous In-Hand Manipulation," *International Journal of Robotics Research*, 2020.
- `rusu2016`: A. A. Rusu et al., "Policy Distillation," ICLR 2016.
- `parisotto2016`: E. Parisotto, J. L. Ba, R. Salakhutdinov, "Actor-Mimic: Deep Multitask and Transfer Reinforcement Learning," ICLR 2016.
- `teh2017`: Y. W. Teh et al., "Distral: Robust Multitask Reinforcement Learning," NeurIPS 2017.
- `duan2016rl2`: Y. Duan, J. Schulman, X. Chen, P. L. Bartlett, I. Sutskever, P. Abbeel, "RL²: Fast Reinforcement Learning via Slow Reinforcement Learning," arXiv:1611.02779, 2016.

Nano-quadrotors, UWB, state estimation
- `mueller2015`: M. W. Mueller, M. Hamer, R. D'Andrea, "Fusing Ultra-Wideband Range Measurements with Accelerometers and Rate Gyroscopes for Quadrocopter State Estimation," ICRA 2015.
- `mueller2017`: M. W. Mueller, M. Hehn, R. D'Andrea, "Covariance Correction Step for Kalman Filtering with an Attitude," *Journal of Guidance, Control, and Dynamics*, 2017. The Crazyflie's EKF attitude formulation.
- `ledergerber2015`: A. Ledergerber, M. Hamer, R. D'Andrea, "A Robot Self-Localization System Using One-Way Ultra-Wideband Communication," IROS 2015. TDoA-style UWB localisation.
- `zhao2021bias` (VERIFY): W. Zhao, J. Panerati, A. P. Schoellig, "Learning-Based Bias Correction for Time Difference of Arrival Ultra-Wideband Localization of Resource-Constrained Mobile Robots," *IEEE RA-L*, 2021.
- `bitcrazelps` (VERIFY URL): Bitcraze AB, "Loco Positioning System," online documentation, https://www.bitcraze.io/documentation/system/positioning/loco-positioning-system/.
- `giernacki2017`: W. Giernacki, M. Skwierczyński, W. Witwicki, P. Wroński, P. Kozierski, "Crazyflie 2.0 Quadrotor as a Platform for Research and Education in Robotics and Control Engineering," MMAR 2017.
- `preiss2017`: J. A. Preiss, W. Hönig, G. S. Sukhatme, N. Ayanian, "Crazyswarm: A Large Nano-Quadcopter Swarm," ICRA 2017.
- `forster2015`: J. Förster, "System Identification of the Crazyflie 2.0 Nano Quadrocopter," Bachelor's thesis, ETH Zurich, 2015.
- `palossi2019`: D. Palossi, A. Loquercio, F. Conti, E. Flamand, D. Scaramuzza, L. Benini, "A 64-mW DNN-Based Visual Navigation Engine for Autonomous Nano-Drones," *IEEE Internet of Things Journal*, 2019.

Classical control and aerodynamics
- `mellinger2011`: D. Mellinger, V. Kumar, "Minimum Snap Trajectory Generation and Control for Quadrotors," ICRA 2011.
- `faessler2018`: M. Faessler, A. Franchi, D. Scaramuzza, "Differential Flatness of Quadrotor Dynamics Subject to Rotor Drag for Accurate Tracking of High-Speed Trajectories," *IEEE RA-L*, 2018.
- `cheeseman1955` (VERIFY year): I. C. Cheeseman, W. E. Bennett, "The Effect of the Ground on a Helicopter Rotor in Forward Flight," Aeronautical Research Council R&M 3021, 1955. Ground effect.

## 10. Before you finish

Check each item, and fix the draft if one fails:
- [ ] Every number appears in Section 8 or is a shown derivation.
- [ ] Every PID real-flight number is in `\prov{}`, and TDoA2 is never mentioned.
- [ ] Every real-flight table caption states the selection rule and the reference (onboard estimate).
- [ ] The battery confound is mentioned wherever hover or figure-8 totals are compared.
- [ ] H1–H3 are stated in the Introduction and answered in V-G and the Conclusion, with the evidence status of Section 4.2.
- [ ] No sentence attributes the height gain to a single component.
- [ ] The Related Work paragraphs each end with a "differs" sentence.
- [ ] The names follow rule 8. "New RAPTOR" never appears.
- [ ] The draft compiles with pdflatex and BibTeX, and fits the page target. If it is over, shorten Related Work and fold Table IV into the text first.

Then output `main.tex`, `references.bib`, the **Submission TODO** list and the **Claims to verify** list.
