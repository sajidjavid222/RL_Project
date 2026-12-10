"""12 Oct 2026: update the guide (v1.3) and the procedure for TDoA2 + 8 anchors, the 1.0 m safety rule and the ceiling
measured from the floor reading. Edits make_guide.py and make_procedure.py in place (backups: *_before_tdoa2.py)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def patch(name, pairs):
    path = os.path.join(HERE, name)
    backup = path.replace(".py", "_before_tdoa2.py")
    if not os.path.exists(backup):
        shutil.copy(path, backup)
    s = open(backup).read()
    for old, new in pairs:
        n = s.count(old)
        if n != 1:
            sys.exit(f"{name}: expected 1 match, found {n}:\n{old[:160]}")
        s = s.replace(old, new)
    open(path, "w").write(s)
    print("patched", name)


SIM_TABLE_OLD = '''    ["Hover, 1.0 m for 20 s", "5.9 cm (true 8.5 cm)", "13.8 cm (true 16.4 cm)"],
    ["Rectangle", "6.2 cm (true 10.1 cm)", "13.9 cm (true 17.7 cm)"],
    ["Figure-eight", "13.9 cm (true 15.4 cm)", "16.8 cm (true 16.2 cm)"],
    ["Helix", "6.7 cm (true 8.8 cm)", "14.1 cm (true 16.5 cm)"],'''
SIM_TABLE_NEW = '''    ["Hover, 1.0 m for 20 s", "6.7 cm (true 10.0 cm)", "14.2 cm (true 17.6 cm)"],
    ["Rectangle", "7.0 cm (true 12.0 cm)", "14.4 cm (true 19.2 cm)"],
    ["Figure-eight", "14.2 cm (true 16.3 cm)", "17.1 cm (true 16.2 cm)"],
    ["Helix", "7.4 cm (true 10.2 cm)", "14.6 cm (true 17.6 cm)"],'''
SIM_CMDS_OLD = "\n".join(f"python3 sim_lps.py --policy {p} --noise 1.2 --mission {m}"
                         for p in ("raptor", "l2f") for m in ("hover --height 1.0 --hover-time 20", "rectangle", "helix",
                                                              "figure8"))
SIM_CMDS_NEW = SIM_CMDS_OLD.replace("--noise 1.2", "--noise 1.5")
PREFLIGHT_OLD = '''  LPS mode                    : TWR
  anchors ranging             : 0 1 2 4 5 6 7  (anchor file: 0 1 2 4 5 6 7)
  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.50] m'''
PREFLIGHT_NEW = '''  LPS mode running            : TDoA2
  anchors ranging             : 0 1 2 3 4 5 6 7  (anchor file: 0 1 2 3 4 5 6 7)
  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.61] m
                                (ceiling 1.50 m above the floor reading)'''

GUIDE = [
    ('"Version 1.2  ·  9 October 2026"', '"Version 1.3  ·  12 October 2026"'),
    ('''    ["Positioning", "7 working LPS anchors (anchor 3 is broken), TWR mode, positions in " +
     c("~/RL_Project/new_anchor_pos.yaml")],''',
     '''    ["Positioning", "8 LPS anchors in TDoA2 mode, positions in " + c("~/RL_Project/new_lps_anchors.yaml")],'''),
    ('''    ["Version", "1.2, 9 October 2026: the new 7-anchor layout and geofence (Section 4.1), and the comparison of "
     "the stock PID, RAPTOR and Learning to Fly on your demo trajectories (Section 14). Version 1.1 added the "
     "Learning-to-Fly paper policy (Section 13)."],''',
     '''    ["Version", "1.3, 12 October 2026: TDoA2 with all 8 anchors (Section 4), the safety rule at 1.0 m and the "
     "ceiling measured from the floor reading (Section 10.4). Version 1.2 added the comparison of the stock PID, "
     "RAPTOR and Learning to Fly (Section 14); 1.1 the Learning-to-Fly paper policy (Section 13)."],'''),
    ('''    "of the real flight script against a simulated Crazyflie on both kinds of firmware. <b>Nothing has been flashed "
    "or flown yet.</b> Anything marked <i>untested</i> has not been tried at all."))''',
     '''    "of the real flight script against a simulated Crazyflie on both kinds of firmware. The stock PID has been flown "
    "in TWR; those runs are kept aside, and the comparison starts again in TDoA2. RAPTOR and Learning to Fly have "
    "not been flown yet. Anything marked <i>untested</i> has not been tried at all."))'''),
    ('''    ["0", "One-time preparation", "Anchors re-laid out on 9 October 2026, 7 working (Section 4.1). To do: weigh "
     "the drone"],''',
     '''    ["0", "One-time preparation", "Anchors in TDoA2 since 12 October 2026, all 8 working (Section 4). To do: "
     "weigh the drone"],'''),
    ('''    ["–", "Comparison (Section 14)", "Set up and rehearsed in simulation"],''',
     '''    ["–", "Comparison (Section 14)", "Rehearsed in simulation; to be flown in TDoA2 (the TWR runs are kept aside)"],'''),
    ('''    [c("~/RL_Project/new_anchor_pos.yaml"), "Your anchor positions (7 working anchors), exported from cfclient's "
     "Loco Positioning tab. The old 8-anchor layout stays in " + c("~/locpos.yaml") + "."],''',
     '''    [c("~/RL_Project/new_lps_anchors.yaml"), "Your anchor positions (8 anchors, TDoA2), exported from cfclient's "
     "Loco Positioning tab. Older layouts: " + c("new_anchor_pos.yaml") + " and " + c("~/locpos.yaml") + "."],'''),
    ('''story.append(P(
    "Seven anchors are in use; <b>anchor 3 is broken</b>. The scripts read the positions from " +
    c("~/RL_Project/new_anchor_pos.yaml") + ", exported from cfclient's Loco Positioning tab on 9 October 2026. The "
    "previous 8-anchor layout stays in " + c("~/locpos.yaml") + "; the LPS noise model (Appendix F) was calibrated "
    "with it."))''',
     '''story.append(P(
    "All eight anchors are in use, in TDoA2 mode. The scripts read the positions from " +
    c("~/RL_Project/new_lps_anchors.yaml") + ", exported from cfclient's Loco Positioning tab on 12 October 2026. "
    "Earlier layouts stay in " + c("new_anchor_pos.yaml") + " (7 anchors, TWR) and " + c("~/locpos.yaml") + "."))'''),
    ('''    ["3", "broken", "", "", "7", "5.04", "1.00", "0.30"],''', '''    ["3", "5.04", "−0.80", "2.52", "7", "5.04", "1.00", "0.30"],'''),
    ('''    "anchors is missing and the height estimate degrades; a box around all the anchors would also let the drone get "
    "within 0.2 m of the side walls before the motors are cut. The floor of the geofence is at −0.30 m because the "
    "LPS height estimate can read slightly below zero on the ground."))''',
     '''    "anchors is missing and the height estimate degrades; a box around all the anchors would also let the drone get "
    "within 0.2 m of the side walls before the motors are cut. The ceiling, like every mission height, is measured "
    "from the floor reading at take-off (LPS often reads the floor at 0.1–0.2 m), so it is 1.5 m above that. The "
    "floor of the geofence is at −0.30 m because the height estimate can also read slightly below zero."))'''),
    ('''story.append(H3("What the broken anchor costs"))
story.append(P("How much more the anchor geometry amplifies ranging errors over the flight area (x 1.7–3.7 m, "
               "y 2.36–4.36 m), compared with the old 8-anchor layout:"))
story += spaced(table([
    ["Flight height", "Horizontal", "Height"],
    ["0.5 m", "+4 %", "+26 % (worst spot +42 %)"],
    ["1.0 m", "+5 %", "+13 %"],
    ["1.4 m", "+4 %", "no change"],
], [0.3, 0.3, 0.4]))
story.append(P("So rehearse with " + c("--noise 1.2") + " in the simulator while anchor 3 is broken. Once it is "
               "repaired, this layout is slightly better than the old one."))
story.append(callout(
    "note", "If an anchor moves, breaks or is repaired",
    "Export the positions again from cfclient's Loco Positioning tab into " + c("new_anchor_pos.yaml") + ", or pass "''',
     '''story.append(callout(
    "note", "If an anchor moves, breaks or is repaired",
    "Export the positions again from cfclient's Loco Positioning tab into " + c("new_lps_anchors.yaml") + ", or pass "'''),
    ('''story.append(P("LPS runs in two-way ranging (TWR) mode. The drone cycles through anchor IDs 0 to 7, so it still tries "
               "the broken anchor 3 once per cycle: about an eighth of the ranging time is lost, and the failed "
               "attempts are never used. Nothing needs changing in the firmware. The dry run (Section 9.1) prints the "
               "mode and the anchors in use."))''',
     '''story.append(P("The anchors run in <b>TDoA2</b> (time difference of arrival): they transmit in turn and the drone "
               "only listens, comparing arrival times. All three firmware images are built with the LPS mode on "
               "<i>auto</i>, so they switch to TDoA2 by themselves; nothing needs reflashing. The dry run prints the "
               "mode requested (auto) and the mode actually running, and " + c("fly_lps.py") + " refuses to fly "
               "unless TDoA2 is running (" + c("--lps-mode") + " changes that). Each run records its LPS mode, and "
               "the comparison warns if one mission mixes modes."))
story.append(callout(
    "untested", "The simulator's LPS noise was measured in TWR",
    "Appendix F's noise model comes from TWR flights. TDoA2 is usually somewhat noisier, especially in height. Until "
    "it is recalibrated from TDoA2 flights, rehearse with " + c("--noise 1.5") + "."))'''),
    ('''    [c("python3 sim_lps.py --mission figure8 --noise 1.2"), "Your figure-eight demo, with the LPS noise raised for "
     "the 7-anchor layout (Section 14)"],''',
     '''    [c("python3 sim_lps.py --mission figure8 --noise 1.5"), "Your figure-eight demo, with the LPS noise raised for "
     "TDoA2 (Section 4.2)"],'''),
    ('''    ["LPS mode", "Printed only (TWR, TDoA2, TDoA3 or auto)"],''',
     '''    ["LPS mode", "The mode actually running is TDoA2 (" + c("--lps-mode") + ")"],'''),
    ('''  LPS mode                    : TWR
  estimator                   : 2 (Kalman)
  controller                  : 6
  resetting the Kalman filter ... converged
  anchors ranging             : 0 1 2 4 5 6 7  (anchor file: 0 1 2 4 5 6 7)''',
     '''  LPS mode requested          : auto
  estimator                   : 2 (Kalman)
  controller                  : 6
  resetting the Kalman filter ... converged
  LPS mode running            : TDoA2
  anchors ranging             : 0 1 2 3 4 5 6 7  (anchor file: 0 1 2 3 4 5 6 7)'''),
    ('''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.50] m
...''',
     '''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.45] m
                                (ceiling 1.50 m above the floor reading)
...'''),
    ('''    ["More than 1.0 m from the target", "Cut the motors"],
    ["More than 0.5 m from the target for 0.3 s", "Land from where it is (cut the motors if already landing)"],''',
     '''    ["More than 1.0 m from the target", "Cut the motors (there is no gentler landing step before this; see below)"],'''),
    ('''               "later. On the stock firmware (Section 14) it sends a stop command and an emergency stop instead. "
               "Healthy simulated flights stay within about 25 cm of the target, well inside these limits."))''',
     '''               "later. On the stock firmware (Section 14) it sends a stop command and an emergency stop instead. "
               "There used to be a gentler rule, landing when 0.5 m off for 0.3 s; it stopped the stock PID, which "
               "trails fast targets by 0.5–0.8 m by design, so its limit is now 1.0 m for every controller "
               "(" + c("--max-error") + "), where the motor cut acts first. Simulated policy flights stay within "
               "about 35 cm of the target."))'''),
    ('''    "anchor dropouts (like anchor 3) can be tested.",''', '''    "anchor dropouts can be tested.",'''),
    ('''"shape, 6 s moves and 6 s holds", "Flies at 1.4 m: at 1.5 m it would sit just above the 1.5 m ceiling",''',
     '''"shape, 6 s moves and 6 s holds", "Flies at 1.4 m instead of 1.5 m, to stay under the 1.5 m ceiling",'''),
    ('''    ["Anchor positions", c("new_anchor_pos.yaml") + " in " + c("~/RL_Project") + ": anchors 0, 1, 2, 4, 5, 6, 7 "
     "(3 is broken)",''',
     '''    ["Anchor positions", c("new_lps_anchors.yaml") + " in " + c("~/RL_Project") + ": all 8 anchors",'''),
    ('''    ["Geofence", "x 0.50–4.54, y 1.50–5.30, height ≤ 1.50 m; motors cut 0.3 m beyond (Section 4.1)",
     c("--margin") + ", " + c("--z-max"), "Rarely"],''',
     '''    ["LPS mode", "TDoA2; the pre-flight check refuses any other", c("--lps-mode"),
     "Only if you switch the anchors to another mode"],
    ["Geofence", "x 0.50–4.54, y 1.50–5.30, ceiling 1.5 m above the floor reading; motors cut 0.3 m beyond "
     "(Section 4.1)", c("--margin") + ", " + c("--z-max"), "Rarely"],'''),
    ('''    ["Safety", "Lands if 0.5 m off target for 0.3 s; cuts at 1.0 m off or 60° tilt", c("--max-error") +''',
     '''    ["Safety", "Cuts the motors at 1.0 m off target or 60° tilt; no early landing below that", c("--max-error") +'''),
    ('''     "Use 1.2 while anchor 3 is broken"],''', '''     "Use 1.5 until it is recalibrated for TDoA2"],'''),
    ('''story.append(P("Optional, no drone needed. These all completed with the 7-anchor geofence and the noise raised to "
               "×1.2:"))''',
     '''story.append(P("Optional, no drone needed. These all completed with the 8 anchors and the noise raised to ×1.5 "
               "for TDoA2:"))'''),
    (SIM_CMDS_OLD, SIM_CMDS_NEW),
    (SIM_TABLE_OLD, SIM_TABLE_NEW),
    ('''    "<b>Anchors:</b> power the seven working anchors (0, 1, 2, 4, 5, 6, 7) and leave anchor 3 off.",''',
     '''    "<b>Anchors:</b> power all eight anchors, in TDoA2 mode.",'''),
    (PREFLIGHT_OLD, PREFLIGHT_NEW),
    ('''    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. On the stock firmware a cut also sends an "
    "emergency stop, which locks the drone until you power-cycle it.",''',
     '''    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. On the stock firmware a cut also sends an "
    "emergency stop, which locks the drone until you power-cycle it.",
    "<b>No early landing:</b> the script keeps flying up to 1.0 m off target and then cuts the motors, so the drone "
    "drops. The stock PID trails the figure-eight by up to about 0.8 m.",'''),
    ('''    [c("anchor N is in new_anchor_pos.yaml but is not ranging"), "That anchor is off, out of power or blocked",
     "Fix it; if it is gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor 3 is ranging but is not in new_anchor_pos.yaml"), "The broken anchor came back",
     "Switch it off; once it is repaired, export all 8 positions and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_anchor_pos.yaml says (...)"), "The anchors and the file disagree",''',
     '''    [c("LPS is running TWR, expected TDOA2"), "The anchors are not in TDoA2 mode",
     "Switch the anchors to TDoA2 (cfclient's LPS tab); the drone follows by itself"],
    [c("anchor N is in new_lps_anchors.yaml but is not ranging"), "That anchor is off, out of power or blocked",
     "Fix it; if it is gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_lps_anchors.yaml says (...)"), "The anchors and the file disagree",'''),
    ('''    [c("--anchors"), c("../new_anchor_pos.yaml"), "Anchor file: geofence, plots and the pre-flight anchor check"],''',
     '''    [c("--anchors"), c("../new_lps_anchors.yaml"), "Anchor file: geofence, plots and the pre-flight anchor check"],
    [c("--lps-mode"), "tdoa2", "LPS mode the anchors must be running: tdoa2, twr, tdoa3 or any"],'''),
    ('''    [c("--z-max"), "1.5", "Geofence ceiling [m]"],''', '''    [c("--z-max"), "1.5", "Geofence ceiling above the floor reading [m]"],'''),
    ('''    [c("--max-error"), "0.5", "Land when this far from the target for 0.3 s [m]"],''',
     '''    [c("--max-error"), "1.0", "Land when this far from the target for 0.3 s [m]; at 1.0 m the motor cut acts first"],'''),
    ('''    [c("--max-error"), "0.5", "As in " + c("fly_lps.py")],''', '''    [c("--max-error"), "1.0", "As in " + c("fly_lps.py")],'''),
    ('''               "stop only after a cut) and of the anchor check (passes with the 7 anchors; refuses when anchor 3 "
               "reappears, a position differs by 0.3 m, or anchor 5 stops)."))''',
     '''               "stop only after a cut) and of the anchor check (passes when the anchors match the file; refuses when "
               "an extra anchor appears, a position differs by 0.3 m, or an anchor stops). Version 1.3 added the LPS "
               "mode check (passes in TDoA2, refuses when TWR is running)."))'''),
    ('''story.append(P("This model was calibrated with the old 8-anchor layout. With anchor 3 broken, the geometry amplifies "
               "height errors by up to 26 % at 0.5 m (Section 4.1), so rehearse with " + c("--noise 1.2") + "."))''',
     '''story.append(P("This model was calibrated in TWR with the original 8-anchor layout. The anchors now run TDoA2, "
               "usually somewhat noisier, so rehearse with " + c("--noise 1.5") + " until the model is recalibrated "
               "from TDoA2 flight logs."))'''),
    ('''    ["Positioning", "Vicon motion capture", "LPS with 7 anchors, roughly 10–50× noisier"],''',
     '''    ["Positioning", "Vicon motion capture", "LPS with 8 anchors in TDoA2, roughly 10–50× noisier"],'''),
    ('''    ["TWR", "Two-way ranging: the LPS mode in which the drone measures its distance to each anchor."],''',
     '''    ["TWR", "Two-way ranging: the LPS mode in which the drone measures its distance to each anchor."],
    ["TDoA2", "Time difference of arrival: the LPS mode in which the anchors transmit and the drone only listens; "
     "the one used now."],'''),
    ('''FIG_COMPARE = os.path.join(RUNS, "compare_20261009-155733", "figure8_x1_at_1_m_8_s_lap_x1.png")''',
     '''FIG_COMPARE = os.path.join(RUNS, "compare_20261012-182949", "figure8_x1_at_1_m_8_s_lap_x1.png")'''),
]

PROC = [
    ('DATE = "9 October 2026"', 'DATE = "12 October 2026"'),
    ('''         P("Lab procedure · Crazyflie 2.1 with the Loco Positioning deck (7 anchors) · " + DATE, "Small"),''',
     '''         P("Lab procedure · Crazyflie 2.1 with the Loco Positioning deck (8 anchors, TDoA2) · " + DATE, "Small"),'''),
    ('''            "times: 12 scored flights per block, 36 in all. Plan on roughly an hour per block, including battery "
            "swaps.")]''',
     '''            "times: 12 scored flights per block, 36 in all. Plan on roughly an hour per block, including battery "
            "swaps. Runs flown before the switch to TDoA2 are kept in " + c("lps_flight/runs_excluded/twr_7anchors/") +
            " and are not compared.")]'''),
    ('''    ["Anchor positions", c("new_anchor_pos.yaml") + " in " + c("~/RL_Project") + ": anchors 0, 1, 2, 4, 5, 6, 7 "
     "(anchor 3 is broken)", "Export again from cfclient's LPS tab, or " + c("--anchors FILE"),
     "An anchor is moved, fixed or replaced"],
    ["Geofence", "0.5 m inside the area both anchor layers enclose: x 0.50–4.54, y 1.50–5.30, z ≤ 1.50 m; motors "
     "cut 0.3 m beyond", c("--margin") + ", " + c("--z-max"), "Rarely (see the box note below)"],''',
     '''    ["Anchor positions", c("new_lps_anchors.yaml") + " in " + c("~/RL_Project") + ": all 8 anchors",
     "Export again from cfclient's LPS tab, or " + c("--anchors FILE"), "An anchor is moved, fixed or replaced"],
    ["LPS mode", "TDoA2; the pre-flight check refuses any other", c("--lps-mode"),
     "Only if you switch the anchors to another mode"],
    ["Geofence", "0.5 m inside the area both anchor layers enclose: x 0.50–4.54, y 1.50–5.30; ceiling 1.5 m above "
     "the floor reading; motors cut 0.3 m beyond", c("--margin") + ", " + c("--z-max"),
     "Rarely (see the box note below)"],'''),
    ('''    ["Rectangle", "Your waypoints (absolute positions), 6 s moves + 6 s holds, 1.4 m", c("--height") +
     "; waypoints in " + c("lps_common.py") + " (" + c("RECTANGLE_WAYPOINTS") + ", line 143)",''',
     '''    ["Rectangle", "Your waypoints (absolute positions), 6 s moves + 6 s holds, 1.4 m", c("--height") +
     "; waypoints in " + c("lps_common.py") + " (" + c("RECTANGLE_WAYPOINTS") + ")",'''),
    ('''    ["Safety", "Lands if 0.5 m off target for 0.3 s; cuts at 1.0 m off or 60° tilt", c("--max-error") +
     "; the rest in " + c("lps_common.py") + " (" + c("SafetyLimits") + ", lines 366–373)", "Leave as is"],''',
     '''    ["Safety", "Cuts the motors at 1.0 m off target or 60° tilt; no early landing below that", c("--max-error") +
     " (now 1.0 m); the rest in " + c("lps_common.py") + " (" + c("SafetyLimits") + ")", "Leave as is"],'''),
    ('''     "Use 1.2 while anchor 3 is broken"],''', '''     "Use 1.5 until it is recalibrated for TDoA2"],'''),
    ('''    "(0.16–0.17 m in your first hover with the 7 anchors).",''',
     '''    "(0.09–0.17 m in your first flights). The geofence ceiling is measured from the same reading.",'''),
    ('''story.append(P("All 8 completed with the new anchors and 1.2× noise:"))''',
     '''story.append(P("All 8 completed with the 8 anchors and 1.5× noise (the noise model was measured in TWR; TDoA2 is "
               "usually somewhat noisier):"))'''),
    (SIM_CMDS_OLD, SIM_CMDS_NEW),
    ('''    "<b>Anchors:</b> power the seven working anchors (0, 1, 2, 4, 5, 6, 7) and leave anchor 3 off.",''',
     '''    "<b>Anchors:</b> power all eight anchors, in TDoA2 mode.",'''),
    (PREFLIGHT_OLD, PREFLIGHT_NEW),
    ('''story.append(P("Expect " + c("firmware : stock") + ", " + c("flying with : pid-stock") + ", the anchors line from "
               "step 3, and " + c("all checks passed") + ". Then fly this set <b>3 times</b>:"))''',
     '''story.append(P("Expect " + c("firmware : stock") + ", " + c("flying with : pid-stock") + ", the LPS mode and anchors "
               "lines from step 3, and " + c("all checks passed") + ". Then fly this set <b>3 times</b>:"))'''),
    ('''    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. After a cut on the stock firmware, "
    "power-cycle the drone, because the emergency stop locks it.",''',
     '''    "<b>Aborting:</b> Ctrl-C once lands; Ctrl-C twice cuts the motors. After a cut on the stock firmware, "
    "power-cycle the drone, because the emergency stop locks it.",
    "<b>No early landing:</b> the script keeps flying up to 1.0 m off target, then cuts the motors and the drone "
    "drops. The stock PID trails the figure-eight by up to about 0.8 m.",'''),
    ('''    [c("anchor N is in new_anchor_pos.yaml but is not ranging"), "That anchor is off, out of power or blocked; if "
     "it's gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor 3 is ranging but is not in new_anchor_pos.yaml"), "Switch anchor 3 off; once it's repaired, export "
     "all 8 positions and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_anchor_pos.yaml says (...)"), "Write the file's positions to the anchors "''',
     '''    [c("LPS is running TWR, expected TDOA2"), "Switch the anchors to TDoA2 (cfclient's LPS tab); the drone follows "
     "by itself"],
    [c("anchor N is in new_lps_anchors.yaml but is not ranging"), "That anchor is off, out of power or blocked; if "
     "it's gone for good, export the positions without it and re-fly every run you compare"],
    [c("anchor N: the drone uses (...), new_lps_anchors.yaml says (...)"), "Write the file's positions to the anchors "'''),
]

patch("make_guide.py", GUIDE)
patch("make_procedure.py", PROC)
