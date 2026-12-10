"""The four comparison trajectories as a portrait figure drawn at its printed size (17 cm wide) for the PDF."""
import sys

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.gridspec import GridSpec
from matplotlib.lines import Line2D
from matplotlib.patches import Rectangle

sys.path.insert(0, "/Users/sajidjavid/RL_Project/lps_flight")
from lps_common import build_mission  # noqa: E402

OUT = sys.argv[1] if len(sys.argv) > 1 else "trajectories_pdf.png"
START = np.zeros(3)  # every mission is relative to the take-off point: draw it at the origin
SURFACE, INK, INK2, MUTED, GRID, AXIS = "#ffffff", "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7"
SCORED, OTHER = "#2a78d6", "#86b6ef"   # one hue, two steps (validated as an ordinal ramp)

MISSIONS = [
    ("hover", dict(height=1.0, hover_time=20), "Hover", "1.0 m above the take-off point for 20 s"),
    ("rectangle", {}, "Rectangle", "7 moves of 3 s at 1.0 m, each followed by a 1 s hold"),
    ("helix", {}, "Helix", "2 counter-clockwise turns of 8 s, radius 0.5 m, climbing 0.5 → 1.3 m"),
    ("figure8", {}, "Figure-eight", "1 lap of 8 s at 1.0 m: right loop clockwise, left loop counter-clockwise"),
]

plt.rcParams.update({"font.size": 7.2, "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED,
                     "ytick.color": MUTED, "xtick.labelsize": 6.4, "ytick.labelsize": 6.4,
                     "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "axes.linewidth": 0.6,
                     "xtick.major.width": 0.6, "ytick.major.width": 0.6, "xtick.major.size": 2.5,
                     "ytick.major.size": 2.5})
fig = plt.figure(figsize=(6.69, 9.15))
outer = GridSpec(4, 1, figure=fig, hspace=0.66, top=0.915, bottom=0.045, left=0.075, right=0.985)


def runs(mask):
    edges = np.flatnonzero(np.diff(np.r_[0, mask.astype(int), 0]))
    return list(zip(edges[::2], edges[1::2]))


def draw(ax, x, y, scored, lw=1.6):
    for a, b in runs(~scored):
        ax.plot(x[max(a - 1, 0):b + 1], y[max(a - 1, 0):b + 1], color=OTHER, lw=lw * 0.85, ls=(0, (3.5, 1.8)),
                zorder=2)
    for a, b in runs(scored):
        ax.plot(x[a:b], y[a:b], color=SCORED, lw=lw, solid_capstyle="round", zorder=3)


def arrows(ax, P, idx):
    for i in idx:
        ax.annotate("", xy=P[i + 1, :2], xytext=P[i - 1, :2], zorder=4,
                    arrowprops=dict(arrowstyle="-|>", color=SCORED, lw=0, mutation_scale=8))


def style(ax):
    ax.grid(color=GRID, lw=0.5)
    ax.set_axisbelow(True)


for row, (kind, kw, title, sub) in enumerate(MISSIONS):
    inner = outer[row].subgridspec(2, 2, width_ratios=[0.78, 2.27], wspace=0.24, hspace=0.18)
    top = fig.add_subplot(inner[:, 0])
    ax_h = fig.add_subplot(inner[0, 1])
    ax_v = fig.add_subplot(inner[1, 1], sharex=ax_h)
    m = build_mission(kind, START, **kw)
    t = np.arange(0.0, m.duration, 0.01)
    S = [m.sample(v) for v in t]
    phase = np.array([s[0] for s in S])
    P = np.array([s[1] for s in S])
    speed = np.linalg.norm(np.array([s[2] for s in S]), axis=1)
    scored = np.isin(phase, m.scored)

    # top view
    draw(top, P[:, 0], P[:, 1], scored)
    top.plot(*START[:2], marker="^", ms=6, color=INK, ls="none", zorder=5)
    if kind == "rectangle":
        ends = {}
        for name in [p for p in m.scored if p.startswith("goto")]:
            k = np.flatnonzero(phase == name)[-1]
            ends.setdefault((round(P[k, 0], 2), round(P[k, 1], 2)), []).append(name[4:])
        for (x, y), names in ends.items():
            top.annotate("·".join(names), (x, y), xytext=(7 if x > 0.2 else -7, 6 if y >= 0 else -10),
                         textcoords="offset points", color=INK, fontsize=6.6, fontweight="bold", ha="center")
        arrows(top, P, [int(np.mean(np.flatnonzero(phase == p))) for p in m.scored if p.startswith("goto")])
    elif kind == "helix":
        k = np.flatnonzero(scored)
        arrows(top, P, k[[len(k) // 8, 3 * len(k) // 8, 5 * len(k) // 8]])
        top.plot(START[0] - 0.5, START[1], marker="+", ms=5, color=MUTED, zorder=2)
    elif kind == "figure8":
        k = np.flatnonzero(scored)
        arrows(top, P, k[[len(k) // 9, 3 * len(k) // 9, 5 * len(k) // 9, 7 * len(k) // 9]])
    top.set_xlim(-1.35, 1.55)
    top.set_ylim(-1.45, 1.45)
    top.set_aspect("equal")
    top.set_anchor("NW")
    top.set_xticks([-1, 0, 1])
    top.set_yticks([-1, 0, 1])
    top.set_xlabel("x from take-off [m]", labelpad=1)
    top.set_ylabel("y from take-off [m]", labelpad=1)
    style(top)

    # height and speed (one axis each)
    for ax, values, label, ymax in ((ax_h, P[:, 2] - START[2], "height [m]", 1.85), (ax_v, speed, "speed [m/s]", 1.6)):
        draw(ax, t, values, scored, lw=1.4)
        a, b = runs(scored)[0][0], runs(scored)[-1][1] - 1
        for v in (t[a], t[b]):
            ax.axvline(v, color=AXIS, lw=0.6, zorder=1)
        ax.set_xlim(0, m.duration)
        ax.set_ylim(0, ymax)
        ax.set_ylabel(label, labelpad=2)
        style(ax)
        if ax is ax_h:
            ax.annotate("scored", ((t[a] + t[b]) / 2, ymax * 0.97), ha="center", va="top", color=INK2, fontsize=6.6)
            plt.setp(ax.get_xticklabels(), visible=False)
        elif speed[scored].max() > 0.01:
            ax.annotate(f"peak {speed[scored].max():.2f} m/s", (t[scored][np.argmax(speed[scored])],
                        speed[scored].max()), xytext=(0, 3), textcoords="offset points", ha="center",
                        color=INK2, fontsize=6.6)
    ax_v.set_xlabel("time since the motors were started [s]", labelpad=1)

    # block title above the row
    y1 = outer[row].get_position(fig).y1
    fig.text(0.075, y1 + 0.027, title, fontsize=9, fontweight="bold", color=INK, va="bottom")
    fig.text(0.075, y1 + 0.009, f"{sub} · {m.duration:.0f} s from motors on to off", fontsize=7.2, color=INK2,
             va="bottom")

handles = [Line2D([], [], color=SCORED, lw=1.6, label="scored"),
           Line2D([], [], color=OTHER, lw=1.4, ls=(0, (3.5, 1.8)), label="not scored: take-off, landing, moving back"),
           Line2D([], [], color=INK, marker="^", ms=6, ls="none", label="take-off point: the origin of every mission")]
fig.legend(handles=handles, loc="upper left", ncol=2, frameon=False, fontsize=6.9, bbox_to_anchor=(0.06, 0.998),
           handlelength=2.2, columnspacing=2.0, labelcolor=INK)
fig.savefig(OUT, dpi=220, facecolor=SURFACE)
print("wrote", OUT)
