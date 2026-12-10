"""Figures and derived numbers for the RAPTOR-CF34 report. Everything is read from the project's own data:
flight logs (lps_flight/runs), the mission generator and anchor file (lps_flight/lps_common.py), the teacher
registry and training logs (raptor_retrain/run), and the student curve. Run: python3 make_figures.py"""
import csv, glob, json, os, re, sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D  # noqa: F401

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figures")
sys.path.insert(0, os.path.join(ROOT, "lps_flight"))
import lps_common as lc  # noqa: E402

C = {"pid": "#8C8C8C", "prev": "#4472C4", "cf34": "#ED7D31"}
LBL = {"pid": "Stock PID (TDoA2)", "prev": "Previous RAPTOR (TWR)", "cf34": "RAPTOR-CF34 (TWR)"}
MIS = ["hover", "rectangle", "figure8", "helix"]
MNAME = {"hover": "Hover (20 s)", "rectangle": "Rectangle", "figure8": "Figure-8", "helix": "Helix"}
plt.rcParams.update({"font.size": 9, "axes.titlesize": 9.5, "axes.labelsize": 9, "legend.fontsize": 8,
                     "xtick.labelsize": 8, "ytick.labelsize": 8, "axes.spines.top": False, "axes.spines.right": False,
                     "savefig.bbox": "tight", "savefig.pad_inches": 0.02, "font.family": "serif",
                     "mathtext.fontset": "cm"})
TEAL, DTEAL = "#3EADA7", "#1F7A75"
out = {}


def save(fig, name):
    fig.savefig(os.path.join(FIG, name))
    plt.close(fig)


def load_run(d):
    rows = list(csv.DictReader(open(os.path.join(d, "flight.csv"))))
    meta = json.load(open(os.path.join(d, "meta.json")))
    keys = ["t", "ref_x", "ref_y", "ref_z", "est_x", "est_y", "est_z", "vbat", "m1", "m2", "m3", "m4"]
    a = {k: np.array([float(r[k]) if r[k] not in ("", "nan") else np.nan for r in rows]) for k in keys}
    a["phase"] = np.array([r["phase"] for r in rows])
    a["scored"] = np.isin(a["phase"], meta.get("scored") or [])
    a["start"] = np.array(meta["start"])
    return a, meta


# ------------------------------------------------------------------ selected runs (best two completed per cell)
sel = json.load(open(os.path.join(HERE, "selected_runs.json")))
# user's table rule: 182300 counted as completed and scored over the 22.7 s before its telemetry froze
for r in sel["prev/rectangle"]:
    if r["id"] == "20261202-182300":
        r.update(rms=15.949, rms_xy=13.119, rms_z=9.071, max=43.985, seconds=22.68, note="scored over the 22.7 s before telemetry froze")
runs = {}
for key, lst in sel.items():
    for r in lst:
        a, m = load_run(r["dir"])
        if r["id"] == "20261202-182300":           # cut the frozen tail
            est = np.c_[a["est_x"], a["est_y"], a["est_z"]]
            same = np.r_[False, np.all(np.diff(est, axis=0) == 0, axis=1)]
            run = 0
            for i, s in enumerate(same):
                run = run + 1 if s else 0
                if run >= 10:
                    a["scored"][i - 9:] = False
                    break
        r["fc"] = m.get("firmware_counts") or {}
        runs[r["id"]] = a
out["selected"] = {k: [{kk: v for kk, v in r.items() if kk != "dir"} for r in lst] for k, lst in sel.items()}


# ------------------------------------------------------------------ figure-8 lag: shift that best aligns est with ref
def lag_of(a):
    m = a["scored"]
    t = a["t"][m]
    ex, ey = a["est_x"][m], a["est_y"][m]
    best = (None, 1e9)
    for tau in np.arange(0.0, 1.5, 0.005):
        rx = np.interp(t - tau, a["t"], a["ref_x"])
        ry = np.interp(t - tau, a["t"], a["ref_y"])
        e = np.sqrt(np.mean((ex - rx) ** 2 + (ey - ry) ** 2))
        if e < best[1]:
            best = (tau, e)
    e0 = np.sqrt(np.mean((ex - a["ref_x"][m]) ** 2 + (ey - a["ref_y"][m]) ** 2))
    return best[0], 100 * best[1], 100 * e0


out["lag"] = {}
for c in ("pid", "prev", "cf34"):
    for r in sel[f"{c}/figure8"]:
        tau, e_shift, e0 = lag_of(runs[r["id"]])
        out["lag"][r["id"]] = dict(ctrl=c, lag_s=round(tau, 3), xy_rms_cm=round(e0, 1), xy_rms_after_shift_cm=round(e_shift, 1))
print("figure-8 lag:", out["lag"])

# ------------------------------------------------------------------ Fig: real-flight RMS bars with per-run dots
fig, ax = plt.subplots(figsize=(6.3, 2.6))
w = 0.26
for i, mis in enumerate(MIS):
    for j, c in enumerate(("pid", "prev", "cf34")):
        v = [r["rms"] for r in sel[f"{c}/{mis}"]]
        x = i + (j - 1) * w
        ax.bar(x, np.mean(v), w * 0.92, color=C[c], label=LBL[c] if i == 0 else None, zorder=2)
        ax.scatter([x - 0.04, x + 0.04], v, s=9, color="k", zorder=3)
        ax.text(x, max(np.mean(v), max(v)) + 1.0, f"{np.mean(v):.1f}", ha="center", va="bottom", fontsize=7)
ax.set_xticks(range(4), [MNAME[m] for m in MIS])
ax.set_ylabel("RMS error vs LPS estimate (cm)")
ax.set_ylim(0, 54)
ax.grid(axis="y", color="#E6E6E6", zorder=0)
ax.legend(frameon=False, ncol=3, loc="upper left", bbox_to_anchor=(0, 1.13))
save(fig, "real_rms.pdf")

# ------------------------------------------------------------------ Fig: height error over the 20 s hovers
fig, axs = plt.subplots(1, 3, figsize=(6.3, 1.9), sharey=True)
for ax, c in zip(axs, ("pid", "prev", "cf34")):
    for k, r in enumerate(sel[f"{c}/hover"]):
        a = runs[r["id"]]
        m = a["scored"]
        t = a["t"][m] - a["t"][m][0]
        ax.plot(t, 100 * (a["est_z"][m] - a["ref_z"][m]), color=C[c], lw=1.0, alpha=1.0 if k == 0 else 0.55,
                label=f"{r['id'][-6:]}, {r['vbat_mean']:.2f} V")
    ax.axhline(0, color="k", lw=0.6)
    ax.set_title(LBL[c], color=C[c] if c != "pid" else "#595959")
    ax.set_xlabel("time in hover (s)")
    ax.legend(frameon=True, framealpha=0.9, edgecolor="none", loc="upper right", fontsize=6.5)
    ax.grid(color="#EEEEEE")
axs[0].set_ylabel("height error (cm)")
axs[0].set_ylim(-28, 34)
save(fig, "hover_height.pdf")

# ------------------------------------------------------------------ Fig: top views of the best real runs
fig, axs = plt.subplots(3, 3, figsize=(6.3, 6.0))
for i, mis in enumerate(("rectangle", "figure8", "helix")):
    for j, c in enumerate(("pid", "prev", "cf34")):
        ax = axs[i, j]
        r = sel[f"{c}/{mis}"][0]
        a = runs[r["id"]]
        m = a["scored"]
        o = a["start"]
        ax.plot(a["ref_y"][m] - o[1], a["ref_x"][m] - o[0], color="k", lw=1.0, ls="--", label="setpoint")
        ax.plot(a["est_y"][m] - o[1], a["est_x"][m] - o[0], color=C[c], lw=1.2, label="LPS estimate")
        ax.set_aspect("equal")
        ax.set_xlim(-0.9, 0.9)
        ax.set_ylim(-1.6, 1.25) if mis == "figure8" else ax.set_ylim(-1.15, 0.85)
        ax.set_xticks([-0.5, 0.5] if mis == "figure8" else [-0.5, 0.0, 0.5])
        ax.invert_yaxis()
        ax.grid(color="#EEEEEE")
        if i == 0:
            ax.set_title(LBL[c], color=C[c] if c != "pid" else "#595959")
        if j == 0:
            ax.set_ylabel(f"{MNAME[mis]}\nx (m)")
        if i == 2:
            ax.set_xlabel("y (m)")
        top = mis != "helix"
        ax.text(0.03, 0.97 if top else 0.03, f"run {r['id'][-6:]}\nRMS {r['rms']:.1f} cm", transform=ax.transAxes,
                fontsize=7, va="top" if top else "bottom")
h, l = axs[0, 0].get_legend_handles_labels()
h[1] = plt.Line2D([], [], color="#595959", lw=1.2)
fig.legend(h, ["setpoint", "LPS estimate (colour = controller)"], frameon=False, ncol=2, loc="lower center",
           bbox_to_anchor=(0.5, -0.03), fontsize=8)
save(fig, "real_topviews.pdf")

# ------------------------------------------------------------------ Fig: simulator error vs thrust-to-weight
# 6 same-seed runs per setting, normal noise, RMS vs true position (cm): previous / RAPTOR-CF34
sim = {1.25: dict(hover=(13.8, 9.2), figure8=(19.0, 19.5), rectangle=(14.7, 10.1), helix=(14.2, 10.0)),
       1.35: dict(hover=(10.5, 7.4), figure8=(16.0, 14.3), rectangle=(11.6, 8.3), helix=(11.0, 8.1)),
       1.5: dict(hover=(8.5, 7.4), figure8=(14.2, 13.0), rectangle=(9.6, 8.3), helix=(9.1, 8.2)),
       1.7: dict(hover=(7.8, 7.7), figure8=(13.4, 13.0), rectangle=(9.0, 8.5), helix=(8.4, 8.4)),
       2.0: dict(hover=(7.7, 7.9), figure8=(13.0, 13.3), rectangle=(8.7, 8.6), helix=(8.2, 8.6))}
out["sim"] = {str(k): v for k, v in sim.items()}
tws = sorted(sim)
fig, axs = plt.subplots(1, 4, figsize=(6.3, 1.9), sharey=True)
for ax, mis in zip(axs, MIS):
    ax.plot(tws, [sim[t][mis][0] for t in tws], "o--", color=C["prev"], ms=3.5, lw=1.2, label="Previous RAPTOR")
    ax.plot(tws, [sim[t][mis][1] for t in tws], "s-", color=C["cf34"], ms=3.5, lw=1.4, label="RAPTOR-CF34")
    ax.set_title(MNAME[mis].replace(" (20 s)", ""))
    ax.set_xticks([1.25, 1.5, 1.75, 2.0], ["1.25", "1.5", "1.75", "2.0"])
    ax.grid(color="#EEEEEE")
    ax.set_ylim(0, 21)
axs[0].set_ylabel("RMS error (cm)")
fig.supxlabel("thrust-to-weight ratio of the simulated drone", fontsize=9, y=-0.06)
fig.legend(*axs[0].get_legend_handles_labels(), frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 0.98), fontsize=8)
save(fig, "sim_tw.pdf")

# ------------------------------------------------------------------ Fig: student distillation curve
cur = json.load(open(os.path.join(HERE, "data", "student_curve.json")))   # parsed from raptor_retrain/run/logs
rd = np.array([p["round"] for p in cur]) + 1
ret = np.array([p["ret"] for p in cur])
who = np.array([p["who"] for p in cur])
loss = np.array([p["loss"] for p in cur])
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.1), gridspec_kw=dict(wspace=0.38))
t_m = who == "Teacher"
a1.plot(rd[t_m], ret[t_m], color="#8C8C8C", lw=2, label="teachers fly (cloning)")
a1.plot(rd[~t_m], ret[~t_m], color=C["cf34"], lw=0.9, label="student flies (DAgger)")
b = int(np.argmax(np.where(~t_m, ret, -1e9)))
a1.scatter([rd[b]], [ret[b]], color="#C55A11", zorder=3, s=14)
a1.annotate(f"best {ret[b]:.1f} (round {rd[b]})", (rd[b], ret[b]), xytext=(rd[b] - 160, 470), fontsize=7,
            arrowprops=dict(arrowstyle="-", lw=0.6))
a1.axhline(750, color="k", lw=0.5, ls=":")
a1.set_xlabel("distillation round")
a1.set_ylabel("mean return")
a1.set_ylim(-100, 780)
a1.legend(frameon=False, loc="lower right", fontsize=7, bbox_to_anchor=(1.0, 0.08))
a1.grid(color="#EEEEEE")
a2.semilogy(rd, loss, color=DTEAL, lw=0.9)
a2.set_xlabel("distillation round")
a2.set_ylabel("imitation loss (MSE)")
a2.grid(color="#EEEEEE")
save(fig, "student_curve.pdf")
out["student"] = dict(rounds=int(rd.max()), best_round=int(rd[b]), best_return=float(ret[b]),
                      teacher_return_first10=float(np.mean(ret[t_m])), first_student_return=float(ret[~t_m][0]))

# ------------------------------------------------------------------ Fig: RAPTOR-CF34 teachers (T/W, imbalance, return)
RUN = os.path.join(ROOT, "raptor_retrain", "run")
idx = json.load(open(os.path.join(RUN, "teachers_index.json")))
rets = {}
for line in open(os.path.join(RUN, "logs", "progress.txt")):
    mm = re.search(r"teacher (\d+): Step: 500000/500000 Mean return: ([\d.]+)", line)
    if mm:
        rets[int(mm.group(1))] = float(mm.group(2))
tw = np.array([t["tw"] for t in idx])
kind = np.array([t["kind"] for t in idx])                     # reference path: 0 hover, 1 demo figure-8, 2 rotated, 3 small + height
meas = np.array([t["id"] % 2 == 1 for t in idx])              # make_teachers.py: odd ids around the measured imbalance
imb = np.array([max(t["motors"]) / min(t["motors"]) for t in idx])
rr = np.array([rets.get(t["id"], np.nan) for t in idx])
masses, inert = [], []
for t in idx:
    d = json.load(open(os.path.join(RUN, "teachers", f"{t['id']}.json")))["dynamics"]
    masses.append(d["mass"])
    inert.append(d["J"][0][0])
masses = np.array(masses)
out["teachers"] = dict(n=len(idx), tw_min=float(tw.min()), tw_max=float(tw.max()), tw_median=float(np.median(tw)),
                       mass_min_g=1000 * float(masses.min()), mass_max_g=1000 * float(masses.max()),
                       n_measured_imbalance=int(meas.sum()), n_random_imbalance=int((~meas).sum()),
                       n_per_path=[int((kind == k).sum()) for k in range(4)],
                       final_return_mean=float(np.nanmean(rr)), final_return_min=float(np.nanmin(rr)),
                       final_return_max=float(np.nanmax(rr)), n_returns=int(np.isfinite(rr).sum()))
fig, (a1, a2) = plt.subplots(1, 2, figsize=(6.3, 2.3), gridspec_kw=dict(wspace=0.32))
a1.hlines(2.0, 1.5, 5.0, color=C["prev"], lw=6, alpha=0.85)
a1.plot([3.2], [2.0], "|", color="k", ms=12)
a1.text(2.0, 2.22, "previous RAPTOR: 1,000 teachers,\nT/W 1.5–5 (median 3.2)", va="bottom", fontsize=7)
a1.scatter(tw, 1.0 + 0.12 * (kind - 1.5), s=7, color=C["cf34"], zorder=3)
a1.text(2.35, 1.0, "RAPTOR-CF34: 96 teachers,\nT/W 1.25–2.2", va="center", fontsize=7)
a1.axvspan(1.25, 1.8, color=TEAL, alpha=0.18, lw=0)
a1.text(1.52, 0.27, "this drone\nin flight", ha="center", va="bottom", fontsize=7, color=DTEAL)
a1.set_xlim(1.0, 7.2)
a1.set_ylim(0.2, 2.9)
a1.set_yticks([])
a1.spines["left"].set_visible(False)
a1.set_xlabel("thrust-to-weight ratio")
for k, lab, mk in ((True, "near measured imbalance (± 4 %)", "o"), (False, "random imbalance (± 10 %)", "^")):
    s = meas == k
    a2.scatter(tw[s], rr[s], s=10, marker=mk, color=C["cf34"] if k else DTEAL, label=lab, alpha=0.85)
a2.set_xlabel("teacher thrust-to-weight ratio")
a2.set_ylabel("mean return at step 500k")
a2.grid(color="#EEEEEE")
a2.legend(frameon=False, fontsize=7, loc="lower left", bbox_to_anchor=(0.0, 1.0), ncol=1)
save(fig, "teachers.pdf")

# ------------------------------------------------------------------ Fig: lab layout (top view)
table = lc.load_anchor_table(os.path.join(ROOT, "new_lps_anchors.yaml"))
A = np.array([table[i] for i in sorted(table)])
ids = sorted(table)
fence = lc.Geofence.from_anchors(A, 0.5, 1.5)
mid = (A[:, 2].min() + A[:, 2].max()) / 2
starts = []
for m in sorted(glob.glob(os.path.join(ROOT, "lps_flight", "runs", "*", "meta.json"))):
    if "_sim" in m:
        continue
    s = json.load(open(m)).get("start")
    if s is not None:
        starts.append(s[:2])
starts = np.array(starts)
med = np.median(starts, axis=0)
fig, ax = plt.subplots(figsize=(5.2, 3.4))
lo = [max(A[A[:, 2] < mid][:, k].min(), A[A[:, 2] >= mid][:, k].min()) for k in (0, 1)]
hi = [min(A[A[:, 2] < mid][:, k].max(), A[A[:, 2] >= mid][:, k].max()) for k in (0, 1)]
ax.add_patch(plt.Rectangle((lo[1], lo[0]), hi[1] - lo[1], hi[0] - lo[0], color="#E9F7F6", lw=0, zorder=0,
                           label="area both anchor layers enclose"))
ax.add_patch(plt.Rectangle((fence.lo[1], fence.lo[0]), fence.hi[1] - fence.lo[1], fence.hi[0] - fence.lo[0],
                           fill=False, ec=DTEAL, ls="--", lw=1.2, label="geofence (0.5 m inside)"))
ax.scatter(starts[:, 1], starts[:, 0], s=4, color="k", alpha=0.35, label=f"take-off points ({len(starts)} flights)", zorder=3)
for kind_, f in (("rectangle", None), ("figure8", None), ("helix", None)):
    mis = lc.build_mission(kind_, np.array([med[0], med[1], 0.0]))
    pts = np.array([mis.sample(t)[1] for t in np.arange(0, mis.duration, 0.05)
                    if mis.sample(t)[0] in mis.scored or mis.sample(t)[0].startswith(("goto", "hold"))])
    ax.plot(pts[:, 1], pts[:, 0], color=TEAL, lw=1.0, zorder=2, label="mission paths" if kind_ == "rectangle" else None)
for i, p in zip(ids, A):
    ceil = p[2] >= mid
    ax.scatter(p[1], p[0], marker="v" if ceil else "^", s=55, color=DTEAL if ceil else "white", edgecolors=DTEAL,
               lw=1.3, zorder=4)
    ax.text(p[1], p[0] + (-0.28 if p[0] < 2.5 else 0.42), f"A{i} ({p[2]:.2f} m)", ha="center", fontsize=7)
ax.scatter([], [], marker="v", color=DTEAL, label="ceiling anchor")
ax.scatter([], [], marker="^", color="white", edgecolors=DTEAL, label="floor anchor")
ax.set_xlim(-1.6, 8.2)
ax.set_ylim(5.75, -0.7)
ax.set_aspect("equal")
ax.set_xlabel("LPS y (m)")
ax.set_ylabel("LPS x (m)")
ax.legend(frameon=False, fontsize=6.5, loc="center left", bbox_to_anchor=(1.01, 0.5))
save(fig, "lab_layout.pdf")
out["lab"] = dict(fence_lo=fence.lo.round(2).tolist(), fence_hi=fence.hi.round(2).tolist(), n_starts=len(starts),
                  start_median=med.round(2).tolist(), start_min=starts.min(0).round(2).tolist(), start_max=starts.max(0).round(2).tolist(),
                  anchors={int(i): [round(float(v), 2) for v in p] for i, p in zip(ids, A)})

# ------------------------------------------------------------------ Fig: missions in 3-D, as generated by the flight code
fig = plt.figure(figsize=(6.3, 1.9))
for k, mis in enumerate(MIS):
    ax = fig.add_subplot(1, 4, k + 1, projection="3d")
    m = lc.build_mission(mis, np.zeros(3), height=1.0 if mis == "hover" else None, hover_time=20.0 if mis == "hover" else 5.0)
    ts = np.arange(0, m.duration, 0.02)
    S = [m.sample(t) for t in ts]
    P = np.array([s[1] for s in S])
    sc = np.array([s[0] in m.scored for s in S])
    ax.plot(P[~sc, 1], P[~sc, 0], P[~sc, 2], color="#A6A6A6", lw=1.0)
    ax.plot(P[sc, 1], P[sc, 0], P[sc, 2], color=DTEAL, lw=1.5)
    ax.plot(P[sc, 1], P[sc, 0], 0 * P[sc, 2], color="#D9D9D9", lw=0.8)
    ax.scatter([0], [0], [0], color="k", s=8)
    ax.set_title(f"{MNAME[mis].replace(' (20 s)', '')}\n{sc.mean() * m.duration:.0f} s scored of {m.duration:.0f} s", fontsize=8, pad=-2)
    ax.set_xlim(-1, 1); ax.set_ylim(-1, 1); ax.set_zlim(0, 1.4)
    ax.set_xticks([-1, 0, 1]); ax.set_yticks([-1, 0, 1]); ax.set_zticks([0, 0.5, 1.0])
    ax.tick_params(labelsize=6, pad=-2)
    ax.view_init(elev=22, azim=-58)
    ax.set_box_aspect((1, 1, 0.75))
save(fig, "missions.pdf")

# ------------------------------------------------------------------ Fig: every completed run, error vs battery voltage
comp = json.load(open(os.path.join(HERE, "completed_runs.json")))   # written by outcomes.py
chosen = {r["id"] for lst in sel.values() for r in lst}
fig, axs = plt.subplots(1, 4, figsize=(6.3, 2.0), sharey=True)
for ax, mis in zip(axs, MIS):
    for c, mk in (("pid", "s"), ("prev", "o"), ("cf34", "D")):
        pts = [r for r in comp if r["ctrl"] == c and r["mission"] == mis]
        for r in pts:
            y = min(r["rms"], 52)
            ax.scatter(r["vbat"], y, s=16 if r["id"] in chosen else 12, marker=mk, color=C[c] if r["id"] in chosen else "white",
                       edgecolors=C[c], lw=1.0, zorder=3, label=None)
            if r["rms"] > 52:
                ax.annotate(f"{r['rms']:.0f} cm", (r["vbat"], 52), xytext=(r["vbat"] - 0.33, 38), fontsize=6.5,
                            arrowprops=dict(arrowstyle="->", lw=0.6))
    ax.set_title(MNAME[mis].replace(" (20 s)", ""))
    ax.set_xlim(3.0, 4.0)
    ax.set_xticks([3.0, 3.5, 4.0])
    ax.grid(color="#EEEEEE")
    ax.set_ylim(0, 54)
axs[0].set_ylabel("RMS error (cm)")
fig.supxlabel("mean battery voltage over the scored part (V)", fontsize=9, y=-0.08)
hs = [plt.Line2D([], [], marker=mk, ls="", color=C[c], label=LBL[c]) for c, mk in (("pid", "s"), ("prev", "o"), ("cf34", "D"))]
hs.append(plt.Line2D([], [], marker="o", ls="", color="white", markeredgecolor="#595959", label="completed, not among the best two"))
fig.legend(handles=hs, frameon=False, ncol=2, loc="lower center", bbox_to_anchor=(0.5, 0.98), fontsize=7.5)
save(fig, "battery.pdf")
out["completed_runs"] = comp

json.dump(out, open(os.path.join(HERE, "derived.json"), "w"), indent=1)
print("teachers:", out["teachers"])
print("student:", out["student"])
print("lab:", {k: v for k, v in out["lab"].items() if k != "anchors"})
print("figures:", sorted(os.listdir(FIG)))
