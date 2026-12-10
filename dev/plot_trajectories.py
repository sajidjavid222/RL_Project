"""Draw the four comparison trajectories (top view, height, speed) from lps_common's mission definitions."""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

sys.path.insert(0, "/Users/sajidjavid/RL_Project/lps_flight")
from lps_common import build_mission  # noqa: E402

OUT = "/Users/sajidjavid/RL_Project/lps_flight/trajectories.png"
START = np.zeros(3)  # every mission is relative to the take-off point: draw it at the origin
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
SCORED, OTHER = "#2a78d6", "#86b6ef"   # one hue, two steps (validated as an ordinal ramp)

MISSIONS = [
    ("hover", dict(height=1.0, hover_time=20), "Hover", "1.0 m above the take-off point for 20 s"),
    ("rectangle", {}, "Rectangle", "7 moves of 3 s at 1.0 m, each followed by a 1 s hold"),
    ("helix", {}, "Helix", "2 turns of 8 s, radius 0.5 m, climbing 0.5 → 1.3 m"),
    ("figure8", {}, "Figure-eight", "1 lap of 8 s at 1.0 m, ±1 m in x, ±0.54 m in y"),
]

plt.rcParams.update({"font.size": 9, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED,
                     "ytick.color": MUTED, "axes.titlecolor": INK, "figure.facecolor": SURFACE,
                     "axes.facecolor": SURFACE})
fig, axes = plt.subplots(3, 4, figsize=(16, 11.6), gridspec_kw=dict(
    height_ratios=[1.6, 0.8, 0.8], hspace=0.36, wspace=0.22, left=0.05, right=0.985, top=0.86, bottom=0.06))


def runs(mask):
    """(start, stop) index pairs of the True stretches in mask."""
    edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def draw(ax, x, y, scored):
    for a, b in runs(~scored):
        ax.plot(x[max(a - 1, 0):b + 1], y[max(a - 1, 0):b + 1], color=OTHER, lw=1.8, ls=(0, (4, 2)),
                solid_capstyle="round", zorder=2)
    for a, b in runs(scored):
        ax.plot(x[a:b], y[a:b], color=SCORED, lw=2.2, solid_capstyle="round", zorder=3)


def arrows(ax, P, idx):
    for i in idx:
        ax.annotate("", xy=P[i + 1, :2], xytext=P[i - 1, :2], zorder=4,
                    arrowprops=dict(arrowstyle="-|>", color=SCORED, lw=0, mutation_scale=14))


for col, (kind, kw, title, sub) in enumerate(MISSIONS):
    m = build_mission(kind, START, **kw)
    t = np.arange(0.0, m.duration, 0.01)
    S = [m.sample(v) for v in t]
    phase = np.array([s[0] for s in S])
    P = np.array([s[1] for s in S])
    speed = np.linalg.norm(np.array([s[2] for s in S]), axis=1)
    scored = np.isin(phase, m.scored)

    # --- top view
    ax = axes[0, col]
    draw(ax, P[:, 0], P[:, 1], scored)
    ax.plot(*START[:2], marker="^", ms=9, color=INK, ls="none", zorder=5)
    if kind == "hover":
        ax.annotate("take off, hover 1.0 m up for 20 s,\nland on the same spot", START[:2], xytext=(0, -52),
                    textcoords="offset points", color=INK2, fontsize=8.5, ha="center",
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    elif kind == "rectangle":
        ends = {}
        for name in [p for p in m.scored if p.startswith("goto")]:
            k = np.flatnonzero(phase == name)[-1]
            ends.setdefault((round(P[k, 0], 2), round(P[k, 1], 2)), []).append(name[4:])
        for (x, y), names in ends.items():
            dx = 10 if x > 0.2 else -12
            dy = 9 if y >= 0 else -14
            ax.annotate(" · ".join(names), (x, y), xytext=(dx, dy), textcoords="offset points", color=INK,
                        fontsize=9, fontweight="bold", ha="center")
        mids = [int(np.mean(np.flatnonzero(phase == p))) for p in m.scored if p.startswith("goto")]
        arrows(ax, P, mids)
    elif kind == "helix":
        k = np.flatnonzero(scored)
        arrows(ax, P, k[[len(k) // 8, 3 * len(k) // 8, 5 * len(k) // 8]])
        ax.annotate("centre", (START[0] - 0.5, START[1]), xytext=(0, -14), textcoords="offset points",
                    ha="center", va="center", color=MUTED, fontsize=8)
        ax.plot(START[0] - 0.5, START[1], marker="+", ms=8, color=MUTED, zorder=2)
    else:
        k = np.flatnonzero(scored)
        arrows(ax, P, k[[len(k) // 9, 3 * len(k) // 9, 5 * len(k) // 9, 7 * len(k) // 9]])
        ax.annotate("starts and ends here,\nout to the right first", START[:2], xytext=(0, 64),
                    textcoords="offset points", color=INK2, fontsize=8.5, ha="center", va="bottom",
                    arrowprops=dict(arrowstyle="-", color=MUTED, lw=0.8))
    ax.set_xlim(-1.35, 1.55)
    ax.set_ylim(-1.45, 1.45)
    ax.set_aspect("equal")
    ax.set_xlabel("x from the take-off point [m]")
    if col == 0:
        ax.set_ylabel("y from the take-off point [m]  (top view)")
    ax.grid(color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    ax.set_title(f"{title}\n\n", fontsize=12, fontweight="bold", loc="left")
    ax.text(0, 1.02, f"{sub}\n{m.duration:.0f} s from motors on to motors off", transform=ax.transAxes,
            color=INK2, fontsize=9, va="bottom", linespacing=1.4)

    # --- height and speed against time (one axis each)
    for row, values, label, top in ((1, P[:, 2] - START[2], "height [m]", 1.6), (2, speed, "speed [m/s]", 1.5)):
        ax = axes[row, col]
        draw(ax, t, values, scored)
        ax.set_xlim(0, m.duration)
        ax.set_ylim(0, top)
        ax.grid(color=GRID, lw=0.6)
        ax.set_axisbelow(True)
        if col == 0:
            ax.set_ylabel(label)
        if row == 2:
            ax.set_xlabel("time since the script started the motors [s]")
        a, b = runs(scored)[0][0], runs(scored)[-1][1] - 1
        if row == 1:
            ax.annotate("scored", ((t[a] + t[b]) / 2, top * 0.93), ha="center", color=INK2, fontsize=8.5)
            for v in (t[a], t[b]):
                ax.axvline(v, color=AXIS, lw=0.8, zorder=1)
        else:
            for v in (t[a], t[b]):
                ax.axvline(v, color=AXIS, lw=0.8, zorder=1)
            if speed[scored].max() > 0.01:
                ax.annotate(f"peak {speed[scored].max():.2f} m/s", (t[scored][np.argmax(speed[scored])],
                            speed[scored].max()), xytext=(0, 6), textcoords="offset points", ha="center",
                            color=INK2, fontsize=8.5)
            else:
                ax.annotate("holds still", ((t[a] + t[b]) / 2, 0.05), ha="center", color=INK2, fontsize=8.5)

handles = [Line2D([], [], color=SCORED, lw=2.2, label="scored: the part compared between controllers"),
           Line2D([], [], color=OTHER, lw=1.8, ls=(0, (4, 2)), label="not scored: take-off, landing, moving back"),
           Line2D([], [], color=INK, marker="^", ms=9, ls="none", label="take-off point: the origin of every mission")]
fig.legend(handles=handles, loc="upper left", ncol=4, frameon=False, fontsize=9.5, bbox_to_anchor=(0.04, 0.957),
           labelcolor=INK)
fig.suptitle("The four comparison trajectories, relative to wherever the drone takes off", fontsize=14, fontweight="bold",
             color=INK, x=0.05, ha="left", y=0.985)
fig.savefig(OUT, dpi=115, facecolor=SURFACE)
print("wrote", OUT)
