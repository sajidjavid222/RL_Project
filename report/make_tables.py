"""LaTeX tables for the report, generated from derived.json (make_figures.py) and outcomes.json (outcomes.py), so
no number is typed by hand. Run: python3 make_tables.py"""
import csv, json, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
D = json.load(open(os.path.join(HERE, "derived.json")))
O = json.load(open(os.path.join(HERE, "outcomes.json")))
SEL = D["selected"]
DIRS = {r["id"]: r["dir"] for lst in json.load(open(os.path.join(HERE, "selected_runs.json"))).values() for r in lst}
CTRL = ["pid", "prev", "cf34"]
CNAME = {"pid": "Stock PID (TDoA2)", "prev": "Previous RAPTOR (TWR)", "cf34": "RAPTOR-CF34 (TWR)"}
MIS = ["hover", "rectangle", "figure8", "helix"]
MNAME = {"hover": "Hover, 20\\,s", "rectangle": "Rectangle", "figure8": "Figure-8", "helix": "Helix"}


def w(name, s):
    open(os.path.join(HERE, "tables", name), "w").write(s)


def scored_z(r):
    """mean and spread of the height error over the scored part (cm), and mean battery voltage there."""
    rows = list(csv.DictReader(open(os.path.join(DIRS[r["id"]], "flight.csv"))))
    meta = json.load(open(os.path.join(DIRS[r["id"]], "meta.json")))
    f = lambda k: np.array([float(q[k]) if q[k] not in ("", "nan") else np.nan for q in rows])
    t, ez, rz, vb = f("t"), f("est_z"), f("ref_z"), f("vbat")
    m = np.isin(np.array([q["phase"] for q in rows]), meta["scored"])
    m &= t < t[m][0] + r["seconds"] + 1e-6
    e = 100 * (ez - rz)[m]
    return float(np.nanmean(e)), float(np.nanstd(e)), float(np.nanmean(vb[m])), float(np.nanmin(vb[m]))


def sgn(x):
    return f"${'+' if x >= 0 else '-'}${abs(x):.1f}"


def mean(c, mis, key):
    return float(np.mean([r[key] for r in SEL[f"{c}/{mis}"]]))


# ---------------------------------------------------------------- main result table
best = {m: min(CTRL, key=lambda c: mean(c, m, "rms")) for m in MIS}
s = []
for m in MIS:
    cells = []
    for c in CTRL:
        v = f"{mean(c, m, 'rms'):.1f}"
        runs = " / ".join(f"{r['rms']:.1f}" for r in SEL[f"{c}/{m}"])
        v = f"\\textbf{{{v}}}" if best[m] == c else v
        cells.append(f"{v} & {{\\footnotesize ({runs})}}")
    s.append(f"{MNAME[m]} & " + " & ".join(cells) + " \\\\")
w("main.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- per-run table
s = []
for c in CTRL:
    s.append(f"\\multicolumn{{10}}{{l}}{{\\textit{{{CNAME[c]}}}}} \\\\")
    for m in MIS:
        for k, r in enumerate(SEL[f"{c}/{m}"]):
            zm, zs, vm, vmin = scored_z(r)
            mark = "$^\\ddagger$" if r["id"] == "20261202-182300" else ""
            s.append(f"{MNAME[m] if k == 0 else ''} & \\texttt{{{r['id']}}}{mark} & {r['seconds']:.1f} & {r['rms']:.1f} & {r['rms_xy']:.1f} & "
                     f"{r['rms_z']:.1f} & {sgn(zm)} & {r['max']:.1f} & {vm:.2f} & {vmin:.2f} \\\\")
    if c != "cf34":
        s.append("\\midrule")
w("per_run.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- axis split (sideways xy, height z) for all three
s = []
for m in MIS:
    xy = [f"{mean(c, m, 'rms_xy'):.1f}" for c in CTRL]
    z = [f"{mean(c, m, 'rms_z'):.1f}" for c in CTRL]
    s.append(f"{MNAME[m]} & " + " & ".join(xy) + " & " + " & ".join(z) + " \\\\")
w("axes.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- height bias and spread, per run, compact
s = []
for m in MIS:
    cells = []
    for c in CTRL:
        v = [scored_z(r) for r in SEL[f"{c}/{m}"]]
        cells.append(" / ".join(sgn(x[0]) for x in v))
        cells.append(" / ".join(f"{x[1]:.1f}" for x in v))
    s.append(f"{MNAME[m]} & " + " & ".join(cells) + " \\\\")
w("height_bias.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- lag
s = []
for c in CTRL:
    for rid, v in D["lag"].items():
        if v["ctrl"] != c:
            continue
        r = next(x for x in SEL[f"{c}/figure8"] if x["id"] == rid)
        s.append(f"{CNAME[c]} & \\texttt{{{rid}}} & {v['lag_s']:.2f} & {v['xy_rms_cm']:.1f} & {v['xy_rms_after_shift_cm']:.1f} & "
                 f"{100 * (1 - v['xy_rms_after_shift_cm'] / v['xy_rms_cm']):.0f}\\,\\% \\\\")
w("lag.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- battery per cell
s = []
for m in MIS:
    cells = []
    for c in CTRL:
        cells.append(" / ".join(f"{scored_z(r)[2]:.2f}" for r in SEL[f"{c}/{m}"]))
    s.append(f"{MNAME[m]} & " + " & ".join(cells) + " \\\\")
w("battery.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- outcomes
cats = ["completed", "positioning / telemetry lost", "too far from setpoint", "flipped", "stopped by operator", "low battery"]
s = []
for cat in cats:
    s.append(f"{cat.capitalize()} & " + " & ".join(str(O[c].get(cat, 0)) for c in CTRL) + " \\\\")
s.append("\\midrule")
s.append("All attempts & " + " & ".join(str(O[c]["attempts"]) for c in CTRL) + " \\\\")
w("outcomes.tex", "\n".join(s) + "\n")
s = []
for m in MIS:
    s.append(f"{MNAME[m]} & " + " & ".join(f"{O[str((c, m))].get('completed', 0)} / {O[str((c, m))]['attempts']}" for c in CTRL) + " \\\\")
w("outcomes_mission.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- every completed run
comp = json.load(open(os.path.join(HERE, "completed_runs.json")))
chosen = {r["id"] for lst in SEL.values() for r in lst}
s = []
for c in CTRL:
    s.append(f"\\multicolumn{{7}}{{l}}{{\\textit{{{CNAME[c]}}}}} \\\\")
    for m in MIS:
        for r in sorted((r for r in comp if r["ctrl"] == c and r["mission"] == m), key=lambda r: r["rms"]):
            mark = "$^\\ddagger$" if r["id"] == "20261202-182300" else ""
            star = "\\checkmark" if r["id"] in chosen else ""
            s.append(f"{MNAME[m]} & \\texttt{{{r['id']}}}{mark} & {r['rms']:.1f} & {r['rms_xy']:.1f} & {r['rms_z']:.1f} & {r['vbat']:.2f} & {star} \\\\")
    if c != "cf34":
        s.append("\\midrule")
w("completed.tex", "\n".join(s) + "\n")

# ---------------------------------------------------------------- anchors
s = []
for i, p in sorted(D["lab"]["anchors"].items(), key=lambda kv: int(kv[0])):
    s.append(f"A{i} & {p[0]:.2f} & {p[1]:.2f} & {p[2]:.2f} & {'ceiling' if p[2] > 1.4 else 'floor'} \\\\")
w("anchors.tex", "\n".join(s) + "\n")
print("tables:", sorted(os.listdir(os.path.join(HERE, "tables"))))
for f in ("main.tex", "axes.tex", "lag.tex", "outcomes.tex", "outcomes_mission.tex", "battery.tex", "height_bias.tex"):
    print("==", f); print(open(os.path.join(HERE, "tables", f)).read())
