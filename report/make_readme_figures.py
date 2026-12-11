"""Figures for the GitHub README, each in a light and a dark version (the README picks one with <picture>).
Everything is read from the report's own data (derived.json, written by make_figures.py) and the flight logs in
lps_flight/runs, so run make_figures.py first if the flights change.

    python3 make_readme_figures.py   ->  ../docs/figures/<name>-light.png and <name>-dark.png
"""
import csv
import glob
import json
import os

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import FancyBboxPatch, Patch, Rectangle  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "docs", "figures")
RUNS = os.path.join(ROOT, "lps_flight", "runs")
D = json.load(open(os.path.join(HERE, "derived.json")))

# Categorical slots 1-3 of the reference palette, validated all-pairs for both GitHub surfaces (#ffffff, #0d1117).
# Inks and hairlines follow GitHub's own light and dark themes so the figures sit on the page.
THEMES = {
    "light": dict(bg="#ffffff", ink="#1f2328", ink2="#59636e", grid="#eaeef2", axis="#c2c8cf", track="#d6dce3",
                  band="#f3f5f7", c={"prev": "#257de0", "cf34": "#f47230", "pid": "#00b894"}),
    "dark": dict(bg="#0d1117", ink="#e6edf3", ink2="#9198a1", grid="#21262d", axis="#3d444d", track="#30363d",
                 band="#161b22", c={"prev": "#338ced", "cf34": "#e76624", "pid": "#00a888"}),
}
CTRL = ["pid", "prev", "cf34"]
NAME = {"pid": "Stock PID", "prev": "Previous RAPTOR", "cf34": "RAPTOR-CF34"}
LPS = {"pid": "TDoA2, provisional", "prev": "TWR", "cf34": "TWR"}
MARK = {"pid": "s", "prev": "o", "cf34": "D"}
MIS = ["hover", "rectangle", "helix", "figure8"]  # the order they are flown in
MLABEL = {"hover": "Hover", "rectangle": "Rectangle", "helix": "Helix", "figure8": "Figure-eight"}
W = 8.8  # inches at 100 dpi = 880 px, about GitHub's README column; saved at 2x

plt.rcParams.update({"font.family": ["Helvetica Neue", "Arial", "DejaVu Sans"], "font.size": 10.5,
                     "axes.spines.top": False, "axes.spines.right": False, "figure.dpi": 100,
                     "axes.titlesize": 11, "axes.titleweight": "bold", "legend.frameon": False})


def run_dir(rid):
    found = glob.glob(os.path.join(RUNS, rid + "_flight_*"))
    if len(found) != 1:
        raise SystemExit(f"run {rid}: expected one folder, found {found}")
    return found[0]


def load(rid, seconds=None):
    """The scored part of a flight (cut where the report cuts it), positions relative to the take-off point."""
    d = run_dir(rid)
    rows = list(csv.DictReader(open(os.path.join(d, "flight.csv"))))
    meta = json.load(open(os.path.join(d, "meta.json")))

    def col(k):
        return np.array([float(q[k]) if q[k] not in ("", "nan") else np.nan for q in rows])
    t = col("t")
    m = np.isin(np.array([q["phase"] for q in rows]), meta["scored"])
    if seconds is not None:
        m &= t < t[m][0] + seconds + 1e-6
    o = meta["start"]
    return dict(t=t[m] - t[m][0], ex=col("est_x")[m] - o[0], ey=col("est_y")[m] - o[1], ez=col("est_z")[m],
                rx=col("ref_x")[m] - o[0], ry=col("ref_y")[m] - o[1], rz=col("ref_z")[m], vbat=col("vbat")[m])


def style_axes(ax, th, grid_axis="both"):
    ax.set_facecolor(th["bg"])
    for s in ("left", "bottom"):
        ax.spines[s].set_color(th["axis"])
        ax.spines[s].set_linewidth(0.8)
    ax.tick_params(colors=th["ink2"], labelcolor=th["ink2"], length=0, pad=5)
    ax.grid(axis=grid_axis, color=th["grid"], linewidth=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.xaxis.label.set_color(th["ink2"])
    ax.yaxis.label.set_color(th["ink2"])


def header(fig, th, title, subtitle, top=0.965):
    fig.text(0.012, top, title, color=th["ink"], fontsize=13.5, fontweight="bold", va="top")
    fig.text(0.012, top - 0.075 * 3.6 / fig.get_figheight(), subtitle, color=th["ink2"], fontsize=9.6, va="top")


def save(fig, name, theme):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, f"{name}-{theme}.png")
    fig.savefig(path, dpi=200, facecolor=fig.get_facecolor())
    plt.close(fig)
    return path


def rounded_bar(ax, x, h, w, color, fig):
    """A column with a 4 px rounded data end and a square foot on the baseline."""
    fig.canvas.draw()
    bbox = ax.get_window_extent()
    dx = np.diff(ax.get_xlim())[0] / bbox.width   # data units per pixel
    dy = np.diff(ax.get_ylim())[0] / bbox.height
    r = 4 * dx
    ax.add_patch(FancyBboxPatch((x - w / 2, 0), w, h, boxstyle=f"round,pad=0,rounding_size={r}",
                                mutation_aspect=dy / dx, facecolor=color, edgecolor="none", zorder=3))
    ax.add_patch(Rectangle((x - w / 2, 0), w, min(h, 5 * dy), facecolor=color, edgecolor="none", zorder=3))


# ----------------------------------------------------------------------------- hero: RAPTOR-CF34's real flights
def best(c, mis):
    return min(D["selected"][f"{c}/{mis}"], key=lambda r: r["rms"])


def hero(theme):
    th = THEMES[theme]
    views = {"rectangle": ((-0.75, 0.95), (-0.85, 0.85)), "helix": ((-1.2, 0.2), (-0.85, 0.85)),
             "figure8": ((-1.3, 1.3), (-0.85, 0.85))}
    ratios = [views[m][0][1] - views[m][0][0] for m in ("rectangle", "helix", "figure8")]  # same scale, same height
    fig, axs = plt.subplots(1, 3, figsize=(W, 3.35), gridspec_kw=dict(width_ratios=ratios, wspace=0.06))
    fig.patch.set_facecolor(th["bg"])
    for ax, mis in zip(axs, ("rectangle", "helix", "figure8")):
        r = best("cf34", mis)
        a = load(r["id"], r["seconds"])
        ax.set_facecolor(th["bg"])
        ax.set_aspect("equal")
        (x0, x1), (y0, y1) = views[mis]
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        for v in np.arange(-1.5, 1.51, 0.5):
            ax.axvline(v, color=th["grid"], lw=0.8, zorder=0)
            ax.axhline(v, color=th["grid"], lw=0.8, zorder=0)
        ax.plot(a["rx"], a["ry"], color=th["track"], lw=7, solid_capstyle="round", solid_joinstyle="round", zorder=1)
        ax.plot(a["ex"], a["ey"], color=th["c"]["cf34"], lw=1.6, solid_joinstyle="round", zorder=2)
        ax.plot([0], [0], marker="^", ms=8, color=th["ink"], mec=th["bg"], mew=1.5, zorder=4)
        for s in ax.spines.values():
            s.set_visible(False)
        ax.set_xticks([])
        ax.set_yticks([])
        ax.text(0.0, 1.13, MLABEL[mis], transform=ax.transAxes, color=th["ink"], fontsize=11.5,
                fontweight="bold", va="bottom")
        ax.text(0.0, 1.03, f"{r['rms']:.1f} cm RMS error", transform=ax.transAxes, color=th["ink2"],
                fontsize=9.2, va="bottom")
    # 0.5 m scale bar in the empty lower-left corner of the figure-eight
    ax = axs[2]
    ax.plot([-1.25, -0.75], [-0.76, -0.76], color=th["ink2"], lw=1.5, solid_capstyle="butt")
    ax.text(-0.68, -0.76, "0.5 m", color=th["ink2"], fontsize=8.8, ha="left", va="center")
    handles = [Line2D([], [], color=th["track"], lw=7, solid_capstyle="round"),
               Line2D([], [], color=th["c"]["cf34"], lw=1.6),
               Line2D([], [], marker="^", ls="", ms=8, color=th["ink"], mec=th["bg"])]
    leg = fig.legend(handles, ["reference", "RAPTOR-CF34, real flight (onboard LPS estimate)", "take-off point"],
                     loc="lower center", ncol=3, bbox_to_anchor=(0.5, -0.005), fontsize=9.3, handlelength=2.2,
                     columnspacing=1.8)
    for t in leg.get_texts():
        t.set_color(th["ink2"])
    fig.subplots_adjust(left=0.01, right=0.99, top=0.83, bottom=0.12)
    return save(fig, "hero", theme)


# ----------------------------------------------------------------------------- real-flight error per mission
def real_rms(theme):
    th = THEMES[theme]
    fig, ax = plt.subplots(figsize=(W, 3.9))
    fig.patch.set_facecolor(th["bg"])
    style_axes(ax, th, grid_axis="y")
    groups = np.arange(len(MIS))
    ax.set_xlim(-0.5, len(MIS) - 0.5)
    top = max(r["rms"] for c in CTRL for m in MIS for r in D["selected"][f"{c}/{m}"])
    ax.set_ylim(0, np.ceil(top / 10) * 10 + 2)
    fig.subplots_adjust(left=0.075, right=0.99, top=0.70, bottom=0.10)
    fig.canvas.draw()
    px = np.diff(ax.get_xlim())[0] / ax.get_window_extent().width
    bw, gap = 24 * px, 2 * px
    for g, mis in zip(groups, MIS):
        for k, c in enumerate(CTRL):
            v = [r["rms"] for r in D["selected"][f"{c}/{mis}"]]
            x = g + (k - 1) * (bw + gap)
            rounded_bar(ax, x, float(np.mean(v)), bw, th["c"][c], fig)
            ax.plot([x, x], [min(v), max(v)], color=th["ink"], lw=1.1, alpha=0.75, zorder=4,
                    solid_capstyle="butt")
            for y in (min(v), max(v)):
                ax.plot([x - bw * 0.22, x + bw * 0.22], [y, y], color=th["ink"], lw=1.1, alpha=0.75, zorder=4)
    ax.set_xticks(groups, [MLABEL[m] for m in MIS], color=th["ink"], fontsize=10.5)
    ax.set_ylabel("RMS tracking error (cm)")
    handles = [Patch(facecolor=th["c"][c], edgecolor="none") for c in CTRL]
    leg = ax.legend(handles, [f"{NAME[c]}  ·  {LPS[c]}" for c in CTRL], loc="lower left", ncol=3,
                    bbox_to_anchor=(0.0, 1.02), fontsize=9.6, handlelength=1.1, columnspacing=1.6,
                    borderaxespad=0.0)
    for t in leg.get_texts():
        t.set_color(th["ink"])
    header(fig, th, "Tracking error on the real drone",
           "Bar: mean of the two best completed flights per mission; line: the two flights. Error: reference vs "
           "the onboard LPS estimate.")
    return save(fig, "real-flights", theme)


# ----------------------------------------------------------------------------- height offset vs battery voltage
def height_points():
    """(battery voltage, mean height offset) per completed flight. A flight whose logged height estimate never
    changes over the scored part is left out: its telemetry froze (the report's note on 20261030-195339)."""
    pts = {c: [] for c in CTRL}
    for r in D["completed_runs"]:
        a = load(r["id"], r["seconds"])
        if np.nanstd(a["ez"]) < 1e-6:
            print(f"left out {r['id']} ({r['ctrl']} {r['mission']}): height estimate frozen at {a['ez'][0]:.2f} m")
            continue
        pts[r["ctrl"]].append((float(np.nanmean(a["vbat"])), float(np.nanmean(100 * (a["ez"] - a["rz"])))))
    return {c: np.array(v) for c, v in pts.items()}


def battery(theme, pts):
    th = THEMES[theme]
    fig, ax = plt.subplots(figsize=(W, 4.0))
    fig.patch.set_facecolor(th["bg"])
    style_axes(ax, th)
    ax.axhline(0, color=th["axis"], lw=1.0, zorder=1)
    labels = []
    for c in CTRL:
        p = pts[c]
        rr = np.corrcoef(p[:, 0], p[:, 1])[0, 1]
        ax.scatter(p[:, 0], p[:, 1], s=62, marker=MARK[c], color=th["c"][c], edgecolors=th["bg"], linewidths=1.6,
                   zorder=3 + 10 / len(p))  # the smaller groups on top, so no point hides under a larger group
        labels.append(f"{NAME[c]}  ·  {LPS[c]}   (n = {len(p)}, r = {rr:+.2f})")
    ax.set_xlabel("mean battery voltage over the scored part (V)")
    ax.set_ylabel("mean height offset (cm)")
    handles = [Line2D([], [], marker=MARK[c], ls="", ms=8, color=th["c"][c], mec=th["bg"], mew=1.2) for c in CTRL]
    leg = ax.legend(handles, labels, loc="lower left", ncol=1, bbox_to_anchor=(0.0, 1.02), fontsize=9.4,
                    handletextpad=0.4, borderaxespad=0.0, labelspacing=0.35)
    for t in leg.get_texts():
        t.set_color(th["ink"])
    fig.subplots_adjust(left=0.075, right=0.99, top=0.66, bottom=0.13)
    header(fig, th, "Height offset against battery voltage",
           "Every completed real flight of the four demo missions (one with frozen telemetry left out). "
           "Offset: height estimate minus reference.")
    return save(fig, "height-vs-battery", theme)


# ----------------------------------------------------------------------------- simulator: error vs thrust-to-weight
def sim_tw(theme):
    th = THEMES[theme]
    sim = {float(k): v for k, v in D["sim"].items()}
    tws = sorted(sim)
    fig, axs = plt.subplots(1, 4, figsize=(W, 3.35), sharey=True, gridspec_kw=dict(wspace=0.12))
    fig.patch.set_facecolor(th["bg"])
    for ax, mis in zip(axs, MIS):
        style_axes(ax, th, grid_axis="y")
        ax.axvspan(1.25, 1.8, color=th["band"], zorder=0, lw=0)
        for k, c in ((0, "prev"), (1, "cf34")):
            ax.plot(tws, [sim[t][mis][k] for t in tws], color=th["c"][c], lw=2, marker=MARK[c], ms=6.5,
                    mec=th["bg"], mew=1.4, zorder=3, solid_capstyle="round")
        ax.set_title(MLABEL[mis], color=th["ink"], loc="left", fontsize=10.5)
        ax.set_xticks([1.25, 1.5, 1.75, 2.0], ["1.25", "1.5", "1.75", "2.0"])
        ax.set_xlim(1.2, 2.05)
        ax.set_ylim(0, 21)
    axs[0].set_ylabel("RMS error (cm)")
    axs[0].text(1.27, 1.0, "this drone\nin flight", color=th["ink2"], fontsize=8.6, va="bottom")
    fig.text(0.5, 0.025, "thrust-to-weight ratio of the simulated drone", color=th["ink2"], ha="center",
             fontsize=10)
    handles = [Line2D([], [], color=th["c"][c], lw=2, marker=MARK[c], ms=6.5, mec=th["bg"]) for c in ("prev", "cf34")]
    leg = fig.legend(handles, [NAME["prev"], NAME["cf34"]], loc="upper left", ncol=2, bbox_to_anchor=(0.003, 0.80),
                     fontsize=9.6, handlelength=2.2, columnspacing=1.6)
    for t in leg.get_texts():
        t.set_color(th["ink"])
    fig.subplots_adjust(left=0.07, right=0.99, top=0.62, bottom=0.17)
    header(fig, th, "Simulated tracking error against thrust-to-weight",
           "A model of this drone (34.23 g, measured motor imbalance), six same-seed runs per point, normal LPS "
           "noise; error vs the true position.")
    return save(fig, "sim-thrust-to-weight", theme)


if __name__ == "__main__":
    pts = height_points()
    for theme in THEMES:
        for path in (hero(theme), real_rms(theme), battery(theme, pts), sim_tw(theme)):
            print("wrote", os.path.relpath(path, ROOT))
    for c in CTRL:
        p = pts[c]
        print(f"{c}: n={len(p)}  r(voltage, height offset)={np.corrcoef(p[:, 0], p[:, 1])[0, 1]:+.2f}")
