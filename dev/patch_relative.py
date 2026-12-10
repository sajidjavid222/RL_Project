"""12 Oct 2026 (2): every mission relative to the take-off point, heights and the geofence's z measured from the take-off
reading, no floor-height check. Edits make_guide.py (v1.4) and make_procedure.py in place (backups: *_before_relative.py)."""
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))


def patch(name, pairs):
    path = os.path.join(HERE, name)
    backup = path.replace(".py", "_before_relative.py")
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


AREA = "x 1.5–3.3, y 2.5–4.3"
PREFLIGHT_OLD = '''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.61] m
                                (ceiling 1.50 m above the floor reading)'''
PREFLIGHT_NEW = '''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.63, 1.17] m
                                (heights from the take-off reading)'''
BATTERY_OLD = '''one set of the four missions is about 3.8 min of flight (hover 37 s, rectangle 1 min 55 s, '''
BATTERY_NEW = '''one set of the four missions is about 3.7 min of flight (hover 37 s, rectangle 1 min 52 s, '''

COMMON_SETTINGS = [
    ('''    ["Take-off spot", "Wherever the drone sits (read from LPS); the simulator starts at (2.70, 3.36)",
     "Move the drone; " + c("--start X Y") + " in the simulator", "Always use <b>(2.70, 3.36)</b>"],''',
     f'''    ["Take-off spot", "Anywhere with {AREA}: every mission is flown relative to the take-off point, and from "
     "there all four fit inside the geofence", "Move the drone; " + c("--start X Y") + " in the simulator",
     "Roughly the same area for every controller"],'''),
]

PROC = COMMON_SETTINGS + [
    ('''    ["Geofence", "0.5 m inside the area both anchor layers enclose: x 0.50–4.54, y 1.50–5.30; ceiling 1.5 m above "
     "the floor reading; motors cut 0.3 m beyond", c("--margin") + ", " + c("--z-max"),''',
     '''    ["Geofence", "0.5 m inside the area both anchor layers enclose: x 0.50–4.54, y 1.50–5.30; heights from 0.3 m "
     "below to 1.5 m above the take-off reading; motors cut 0.3 m beyond", c("--margin") + ", " + c("--z-max"),'''),
    ('''    ["Rectangle", "Your waypoints (absolute positions), 6 s moves + 6 s holds, 1.4 m", c("--height") +
     "; waypoints in " + c("lps_common.py") + " (" + c("RECTANGLE_WAYPOINTS") + ")",
     "Only if your test area moves"],''',
     '''    ["Rectangle", "Your demo's 7 waypoints as offsets from the take-off point, 6 s moves + 6 s holds, 1.4 m",
     c("--height") + "; offsets in " + c("lps_common.py") + " (" + c("RECTANGLE_OFFSETS") + ")", "–"],'''),
    ('''    "<b>Heights</b> are measured above the drone's LPS height on the floor, which can read up to about 0.2 m "
    "(0.09–0.17 m in your first flights). The geofence ceiling is measured from the same reading.",
    "<b>Why (2.70, 3.36):</b> it's the middle of the anchors and the centre of the box your demo scripts draw "
    "(x 1.4–4.0, y 2.06–4.66). From there every path stays inside that box; in simulation every flight kept at "
    "least 12 cm from its edges. From the old spot (2.50, 3.36), the figure-eight reaches the edge at x = 1.4.",''',
     f'''    "<b>The take-off point is the origin</b> of every mission: each target is an offset from where the drone "
    "stands, and heights count from whatever LPS reads there (0.1–0.2 m in TWR, −0.33 m in your first TDoA2 try). "
    "The pre-flight check refuses only if, from that point, the mission would leave the geofence; from anywhere with "
    "{AREA} all four missions fit.",'''),
    (BATTERY_OLD, BATTERY_NEW),
    ('''    "<b>Mark the take-off spot</b> (first session only). Start the live position readout below (on the RAPTOR or "
    "L2F firmware, use " + c("$PY fly_lps.py --policy raptor --dry-run --watch 60") + " instead). While the position "
    "prints, slide the drone on the floor until it reads x 2.70, y 3.36, then tape the spot.",''',
     f'''    "<b>Take-off spot:</b> start the live position readout below (on the RAPTOR or L2F firmware, use " +
    c("$PY fly_lps.py --policy raptor --dry-run --watch 60") + " instead) and put the drone on the floor anywhere "
    "with {AREA}, clear of obstacles. It needn't be the same spot every time: every mission is flown relative to "
    "wherever the drone takes off.",'''),
    (PREFLIGHT_OLD, PREFLIGHT_NEW),
    ('''    "itself before every flight, so just keep the drone still on the mark until it prints " + c("converged") + ".",''',
     '''    "itself before every flight, so just keep the drone still until it prints " + c("converged") + ".",'''),
    ('''    "<b>Each flight:</b> drone on the mark facing +x, run the command, read the pre-flight output, type " +''',
     '''    "<b>Each flight:</b> drone on the floor in the take-off area, facing +x; run the command, read the pre-flight "
    "output, type " +'''),
    ('''    [c("mission leaves the geofence"), "The drone isn't on the mark, or a waypoint is outside x 0.50–4.54, "
     "y 1.50–5.30"],
    [c("put the drone on the floor") + ", " + c("not level") + " or " + c("estimate is moving"),''',
     f'''    [c("from this take-off point the mission leaves the geofence ..."), "Move the drone away from the edge it "
     "names; all four missions fit from {AREA}"],
    [c("the take-off point (x, y) is outside the geofence"), "Move the drone inside x 0.50–4.54, y 1.50–5.30"],
    [c("not level") + " or " + c("estimate is moving"),'''),
    ('''    "<b>Rectangle (115 s):</b> climbs to 1.4 m, then 7 straight moves of 6 s, each followed by a 6 s hold: out along "
    "+x to (3.7, 3.36), clockwise around the 2 × 2 m square, back to (3.7, 3.36) and to (2.5, 3.36). 84 s scored; "''',
     '''    "<b>Rectangle (112 s):</b> climbs to 1.4 m, then 7 straight moves of 6 s, each followed by a 6 s hold: 1.2 m "
    "along +x, clockwise around a 2 × 2 m square, back to the +x side and then to the take-off point. 84 s scored; "'''),
    ('''    "<b>Helix (41 s):</b> climbs to 0.5 m, then two counter-clockwise circles of radius 0.5 m around (2.2, 3.36), "''',
     '''    "<b>Helix (41 s):</b> climbs to 0.5 m, then two counter-clockwise circles of radius 0.5 m around a point 0.5 m "
    "on the −x side of the take-off point, "'''),
    ('''then one 8 s lap from and back to the mark: the right loop "''', '''then one 8 s lap from and back to the take-off point: the right loop "'''),
    ('''story += [PageBreak(), figure(FIG_TRAJ, "The four comparison trajectories from the take-off mark (2.70, 3.36): the "''',
     '''story += [PageBreak(), figure(FIG_TRAJ, "The four comparison trajectories relative to the take-off point: the "'''),
]

GUIDE = COMMON_SETTINGS + [
    ('"Version 1.3  ·  12 October 2026"', '"Version 1.4  ·  12 October 2026"'),
    ('''    ["Version", "1.3, 12 October 2026: TDoA2 with all 8 anchors (Section 4), the safety rule at 1.0 m and the "
     "ceiling measured from the floor reading (Section 10.4). Version 1.2 added the comparison of the stock PID, "
     "RAPTOR and Learning to Fly (Section 14); 1.1 the Learning-to-Fly paper policy (Section 13)."],''',
     '''    ["Version", "1.4, 12 October 2026: every mission flown relative to the take-off point, heights measured from "
     "the take-off reading, no floor-height check (Sections 4.4, 9.1, 14). 1.3: TDoA2 with all 8 anchors and the "
     "safety rule at 1.0 m. 1.2: the comparison of the stock PID, RAPTOR and Learning to Fly; 1.1: the "
     "Learning-to-Fly paper policy."],'''),
    ('''      "checks with the drone on the take-off mark at (2.70, 3.36), front pointing along LPS +x; and fly the first "''',
     f'''      "checks with the drone on the floor in the take-off area ({AREA}), front pointing along LPS +x; and fly "
      "the first "'''),
    ('''within 0.2 m of the side walls before the motors are cut. The ceiling, like every mission height, is measured "
    "from the floor reading at take-off (LPS often reads the floor at 0.1–0.2 m), so it is 1.5 m above that. The "
    "floor of the geofence is at −0.30 m because the height estimate can also read slightly below zero."))''',
     '''within 0.2 m of the side walls before the motors are cut. Its floor and ceiling, like every mission height, are "
    "measured from the height LPS reads where the drone takes off, which is rarely 0 (0.1–0.2 m in TWR, −0.33 m in "
    "a first TDoA2 test): the drone may fly from 0.3 m below to 1.5 m above that reading."))'''),
    ('''    "Clear the area. Mark the take-off spot at <b>(2.70, 3.36)</b>: the middle of the anchors and the centre of the "
    "box your demo scripts draw (Section 14.2). Mark the +x direction too, so the drone can be placed facing it every "
    "time: +x points from anchor 0 at (0, 1.0) towards anchor 7 at (5.04, 1.0).",''',
     f'''    "Clear the area. Every mission is flown relative to the take-off point, so the drone can take off anywhere; "
    "with <b>{AREA}</b> all four comparison missions fit inside the geofence. Mark the +x direction on the floor, "
    "so the drone can be placed facing it every time: +x points from anchor 0 at (0, 1.0) towards anchor 7 at "
    "(5.04, 1.0).",'''),
    ('''story.append(P("The simulated drone starts on the take-off mark at (2.70, 3.36); " + c("--start X Y") + " moves it. "''',
     '''story.append(P("The simulated drone takes off at (2.70, 3.36); " + c("--start X Y") + " moves it. "'''),
    ('''story.append(P("Put the drone on the take-off mark at (2.70, 3.36), front pointing along LPS +x, props on. Then run "''',
     '''story.append(P("Put the drone on the floor in the take-off area (Section 4.4), front pointing along LPS +x, props "
               "on. Then run "'''),
    ('''    ["Position", "Inside the geofence"],''',
     '''    ["Take-off point", "Its x and y are inside the geofence; its height reading becomes the zero of every mission "
     "height"],'''),
    ('''    ["On the floor", "Height within ±0.25 m"],\n''', ''),
    ('''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.30, 1.45] m
                                (ceiling 1.50 m above the floor reading)''',
     '''  geofence                    : x [0.50, 4.54]  y [1.50, 5.30]  z [-0.35, 1.45] m
                                (heights from the take-off reading)'''),
    ('''    ["5. Waypoints", c("--mission waypoints --waypoint X Y Z") + " (repeat)", "Smooth moves, no overshoot"],''',
     '''    ["5. Waypoints", c("--mission waypoints --waypoint DX DY H") + " (repeat)", "Smooth moves, no overshoot"],'''),
    ('''story.append(P("Waypoints are absolute LPS coordinates. After the last one the drone returns above the take-off "
               "point and lands there.''',
     '''story.append(P("Waypoints are offsets from the take-off point plus a height above it (DX DY H). After the last one "
               "the drone returns above the take-off point and lands there.'''),
    ('''    [c("rectangle"), c("lps_positions.py"), "The same 7 waypoints in room coordinates, the onboard planner's move "
     "shape, 6 s moves and 6 s holds", "Flies at 1.4 m instead of 1.5 m, to stay under the 1.5 m ceiling",
     "115 s"],''',
     '''    [c("rectangle"), c("lps_positions.py"), "The same 7 waypoints, as offsets from the take-off point, the onboard "
     "planner's move shape, 6 s moves and 6 s holds", "Flies at 1.4 m instead of 1.5 m, to stay under the 1.5 m "
     "ceiling; starts wherever the drone takes off (the demo took off at (2.50, 3.36))", "112 s"],'''),
    ('''    ["Geofence", "x 0.50–4.54, y 1.50–5.30, ceiling 1.5 m above the floor reading; motors cut 0.3 m beyond "
     "(Section 4.1)", c("--margin") + ", " + c("--z-max"), "Rarely"],''',
     '''    ["Geofence", "x 0.50–4.54, y 1.50–5.30; heights from 0.3 m below to 1.5 m above the take-off reading; motors "
     "cut 0.3 m beyond (Section 4.1)", c("--margin") + ", " + c("--z-max"), "Rarely"],'''),
    ('''    ["Rectangle", "Your waypoints (absolute), 6 s moves and 6 s holds, 1.4 m", c("--height") + "; waypoints in " +
     c("RECTANGLE_WAYPOINTS") + " (" + c("lps_common.py") + ")", "Only if your test area moves"],''',
     '''    ["Rectangle", "Your demo's 7 waypoints as offsets from the take-off point, 6 s moves and 6 s holds, 1.4 m",
     c("--height") + "; offsets in " + c("RECTANGLE_OFFSETS") + " (" + c("lps_common.py") + ")", "–"],'''),
    ('''    "<b>Heights</b> are measured above the drone's LPS height on the floor, which reads about 0.0–0.08 m.",
    "<b>Why (2.70, 3.36):</b> it is the middle of the anchors and the centre of the box your demo scripts draw "
    "(x 1.4–4.0 m, y 2.06–4.66 m). From there every path stays inside that box, at least 12 cm from its edges in "
    "simulation; from the old spot (2.50, 3.36) the figure-eight reaches its edge at x = 1.4.",''',
     f'''    "<b>The take-off point is the origin</b> of every mission: each target is an offset from where the drone "
    "stands, and heights count from whatever LPS reads there. The pre-flight check refuses only if, from that point, "
    "the mission would leave the geofence; from anywhere with {AREA} all four missions fit.",'''),
    (BATTERY_OLD, BATTERY_NEW),
    ('''    "<b>Take-off mark</b> (first session only): start the live position readout below and slide the drone on the "
    "floor until it reads x 2.70, y 3.36; tape the spot.",''',
     f'''    "<b>Take-off spot:</b> start the live position readout below and put the drone on the floor anywhere with "
    "{AREA}, clear of obstacles. It needn't be the same spot every time.",'''),
    (PREFLIGHT_OLD, PREFLIGHT_NEW),
    ('''story.append(P("The script resets the position estimate before every flight, so just keep the drone still on the "
               "mark until it prints " + c("converged") + "."))''',
     '''story.append(P("The script resets the position estimate before every flight, so just keep the drone still until "
               "it prints " + c("converged") + "."))'''),
    ('''    "<b>Each flight:</b> drone on the mark facing +x, run the command, read the pre-flight output, type " +''',
     '''    "<b>Each flight:</b> drone on the floor in the take-off area, facing +x; run the command, read the pre-flight "
    "output, type " +'''),
    ('''    ["Mission leaves the geofence", "The drone is not on the mark, or a waypoint is outside x 0.50–4.54, "
     "y 1.50–5.30", "Put it on the mark at (2.70, 3.36), or move the waypoint inwards"],''',
     f'''    [c("from this take-off point the mission leaves the geofence ..."), "The drone is too close to the edge the "
     "message names", "Move it away from that edge; all four missions fit from {AREA}"],
    [c("the take-off point (x, y) is outside the geofence"), "The drone stands outside x 0.50–4.54, y 1.50–5.30",
     "Move it inside"],'''),
    ('''    [c("--waypoint X Y Z"), "", "Absolute LPS waypoint; repeat for more"],''',
     '''    [c("--waypoint DX DY H"), "", "Offset from the take-off point and height above it [m]; repeat for more"],'''),
    ('''    [c("--start X Y"), "2.70 3.36", "True take-off point in the LPS frame (the take-off mark)"],''',
     '''    [c("--start X Y"), "2.70 3.36", "True take-off point in the LPS frame"],'''),
]

patch("make_guide.py", GUIDE)
patch("make_procedure.py", PROC)
