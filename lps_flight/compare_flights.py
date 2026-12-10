#!/usr/bin/env python3
"""Compare tracking error between controllers flown on the same missions: the stock-firmware baseline,
RAPTOR and the Learning-to-Fly policy (any runs that fly_lps.py or sim_lps.py recorded).

    python3 compare_flights.py                        # every real flight in runs/
    python3 compare_flights.py --sim                  # every simulated run in runs/
    python3 compare_flights.py --since 20261012       # flights from that day on
    python3 compare_flights.py runs/<run> runs/<run>  # chosen runs

Runs are grouped by mission (its full name, so different heights or periods never mix) and by controller:
raptor, l2f, pid-stock (the stock firmware's PID), pid-rlt (the PID inside an rl-tools image), ... Writes
runs/compare_<time>/: summary.md (mean and spread per group), comparison.csv (one row per run) and one
plot per mission (top view, error over time, RMS per controller).

The error is the distance between the reference and the onboard LPS estimate over the mission's scored part
(the hover, the rectangle's moves and holds, the figure-eight, the helix), never take-off or landing. That
is all a real flight with LPS alone can measure; the estimate's own few-cm bias is invisible to it. For
simulated runs the true error is listed too.
"""
from __future__ import annotations

import argparse
import csv
import glob
import json
import math
import os
import re
import sys
from datetime import datetime

import numpy as np

from lps_common import RUNS_DIR, read_log, score

ORDER = ["pid-stock", "mellinger-stock", "indi-stock", "brescianini-stock",
         "pid-rlt", "mellinger-rlt", "indi-rlt", "brescianini-rlt", "raptor", "l2f", "l2f-td3"]
NAMES = {"raptor": "RAPTOR", "l2f": "Learning to Fly", "l2f-td3": "L2F TD3 retrain", "pid-stock": "PID (stock firmware)",
         "mellinger-stock": "Mellinger (stock)", "indi-stock": "INDI (stock)", "brescianini-stock": "Brescianini (stock)",
         "pid-rlt": "PID (rl-tools image)", "mellinger-rlt": "Mellinger (rl-tools image)",
         "indi-rlt": "INDI (rl-tools image)", "brescianini-rlt": "Brescianini (rl-tools image)"}
COLORS = {"pid-stock": "#2F6DB5", "raptor": "#D9822B", "l2f": "#2E9E5B", "l2f-td3": "#A23B2A", "mellinger-stock": "#7B4FB5",
          "indi-stock": "#B5476B", "brescianini-stock": "#8C6D31", "pid-rlt": "#5FA8E8"}


def group_label(meta):
    """Controller, plus the simulated condition when it is not the default one."""
    label = meta["controller"]
    if meta["source"] == "sim":
        for key, default, fmt in (("noise", 1.0, "noise ×{:g}"), ("mass_scale", 1.0, "mass ×{:g}"),
                                  ("yaw_error", 0.0, "heading error {:g}°")):
            if float(meta.get(key, default)) != default:
                label += " " + fmt.format(meta[key])
    return label


def display(label):
    base, _, condition = label.partition(" ")
    return NAMES.get(base, base) + (f" ({condition})" if condition else "")


def sort_key(label):
    base = label.split()[0]
    return (ORDER.index(base) if base in ORDER else len(ORDER), label)


def load_runs(dirs, source, since):
    runs = []
    for d in dirs:
        meta_path, csv_path = os.path.join(d, "meta.json"), os.path.join(d, "flight.csv")
        if not (os.path.isfile(meta_path) and os.path.isfile(csv_path)):
            continue
        with open(meta_path) as f:
            meta = json.load(f)
        if source and meta.get("source") != source:
            continue
        if since and os.path.basename(d.rstrip("/")) < since:
            continue
        try:
            cols = read_log(csv_path)
        except (ValueError, KeyError, IndexError) as e:  # e.g. a run cut short mid-write
            print(f"skipping {d}: unreadable flight.csv ({e})")
            continue
        if not len(cols["t"]):
            continue
        run = dict(dir=d, meta=meta, cols=cols, label=group_label(meta),
                   completed=meta.get("result") == "completed", score=score(cols, meta["scored"], "est"))
        if "true_x" in cols:
            run["score_true"] = score(cols, meta["scored"], "true")
        runs.append(run)
    return runs


def mean_sd(values):
    v = np.array([x for x in values if math.isfinite(x)])
    if not len(v):
        return "-"
    return f"{100 * v.mean():.1f}" + (f" ± {100 * v.std(ddof=1):.1f}" if len(v) > 1 else "")


def summarize(runs):
    lines = []
    for mission in sorted({r["meta"]["mission_name"] for r in runs}):
        rs = [r for r in runs if r["meta"]["mission_name"] == mission]
        sim = any("score_true" in r for r in rs)
        lines += [f"### {mission}", "",
                  "| Controller | Runs completed | RMS error [cm] | Horizontal [cm] | Vertical [cm] | Max [cm] |"
                  + (" True RMS (sim) [cm] |" if sim else ""),
                  "|---|---|---|---|---|---|" + ("---|" if sim else "")]
        for label in sorted({r["label"] for r in rs}, key=sort_key):
            g = [r for r in rs if r["label"] == label]
            done = [r for r in g if r["completed"]] or g  # an all-failed group still shows its numbers
            worst = max((r["score"]["max"] for r in done if math.isfinite(r["score"]["max"])), default=math.nan)
            worst = f"{100 * worst:.1f}" if math.isfinite(worst) else "-"
            row = (f"| {display(label)} | {sum(r['completed'] for r in g)} / {len(g)} | "
                   f"{mean_sd(r['score']['rms'] for r in done)} | {mean_sd(r['score']['rms_xy'] for r in done)} | "
                   f"{mean_sd(r['score']['rms_z'] for r in done)} | {worst} |")
            if sim:
                row += f" {mean_sd(r['score_true']['rms'] for r in done if 'score_true' in r)} |"
            lines.append(row)
        failed = [r for r in rs if not r["completed"]]
        for r in failed:
            lines.append(f"\n- {os.path.basename(r['dir'])}: {r['meta'].get('result')}")
        modes = sorted({r["meta"].get("lps_mode", "unknown (before TDoA2)") for r in rs if r["meta"]["source"] == "flight"})
        if len(modes) > 1:
            lines.append("\nNote: these runs did not all use the same LPS mode: " + "; ".join(modes))
        # max_error None: flown since 2026-10-30 without the off-target landing (it only reports)
        limits = {r["meta"]["max_error"] for r in rs if "max_error" in r["meta"]}
        if len(limits) > 1:
            lines.append("\nNote: these runs were not all flown with the same off-target limit ("
                         + ", ".join(f"{v:g} m" if v is not None else "none" for v in
                                     sorted(limits, key=lambda v: math.inf if v is None else v))
                         + "): runs completed are only comparable at one limit")
        noticed = [f"{os.path.basename(r['dir'])} ({'; '.join(r['meta']['notices'])})" for r in rs
                   if r["meta"].get("notices")]
        if noticed:
            lines.append("\nNote: in these runs a check fired that only reports (no landing or motor cut), so a run "
                         "counted as completed may include it: " + ", ".join(noticed))
        anchor_sets = sorted({tuple(r["meta"]["anchors_ranging"]) for r in rs if r["meta"].get("anchors_ranging")})
        if len(anchor_sets) > 1:
            lines.append("\nNote: these runs did not all range with the same anchors: "
                         + "; ".join(" ".join(map(str, a)) for a in anchor_sets))
        lines.append("")
    lines.append("Mean ± standard deviation over completed runs; max is the worst single sample of any of them. "
                 "Error = distance between the reference and the LPS estimate over the scored part of the mission.")
    return "\n".join(lines)


def slug(text):
    return re.sub(r"[^A-Za-z0-9.]+", "_", text).strip("_")


def plot_mission(mission, rs, out_png):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, (ax_top, ax_err, ax_bar) = plt.subplots(1, 3, figsize=(17, 5.5), gridspec_kw=dict(width_ratios=[1.1, 1.4, 0.8]))
    labels = sorted({r["label"] for r in rs}, key=sort_key)
    palette = iter(plt.rcParams["axes.prop_cycle"].by_key()["color"])
    color = {lab: COLORS.get(lab.split()[0]) or next(palette) for lab in labels}
    ref_run = rs[0]
    m0 = np.array([p in ref_run["meta"]["scored"] for p in ref_run["cols"]["phase"]])
    ref0 = np.stack([ref_run["cols"][f"ref_{k}"] for k in "xyz"], axis=1)[m0]
    ax_top.plot(ref0[:, 0], ref0[:, 1], "k--", lw=1.2, label="reference", zorder=5)
    shown = set()
    for r in rs:
        c = r["cols"]
        m = np.array([p in r["meta"]["scored"] for p in c["phase"]])
        if not m.any():
            continue
        ref = np.stack([c[f"ref_{k}"] for k in "xyz"], axis=1)[m]
        est = np.stack([c[f"est_{k}"] for k in "xyz"], axis=1)[m]
        n = min(len(ref), len(ref0))  # shift each run onto the first run's reference (hand-placed starts differ)
        shift = (ref[:n] - ref0[:n]).mean(axis=0) if n else np.zeros(3)
        lab = r["label"]
        name = display(lab) if lab not in shown else None
        shown.add(lab)
        ax_top.plot(est[:, 0] - shift[0], est[:, 1] - shift[1], color=color[lab], lw=1, alpha=0.85, label=name)
        t = c["t"][m] - c["t"][m][0]
        ax_err.plot(t, 100 * np.linalg.norm(est - ref, axis=1), color=color[lab], lw=0.9, alpha=0.85, label=name)
    ax_top.set_aspect("equal")
    ax_top.set_xlabel("x [m]")
    ax_top.set_ylabel("y [m]")
    ax_top.set_title("Top view (LPS estimate)")
    ax_top.grid(alpha=0.3)
    ax_top.legend(fontsize=8, loc="best")
    ax_err.set_xlabel("time into the scored part [s]")
    ax_err.set_ylabel("error [cm]")
    ax_err.set_title("Distance from the reference")
    ax_err.grid(alpha=0.3)
    ax_err.legend(fontsize=8, loc="upper right")
    for i, lab in enumerate(labels):
        vals = [100 * r["score"]["rms"] for r in rs if r["label"] == lab and r["completed"]
                and math.isfinite(r["score"]["rms"])]
        if vals:
            ax_bar.bar(i, np.mean(vals), color=color[lab], alpha=0.8, yerr=np.std(vals, ddof=1) if len(vals) > 1 else 0,
                       capsize=4)
            ax_bar.scatter([i] * len(vals), vals, color="k", s=10, zorder=3)
    ax_bar.set_xticks(range(len(labels)))
    ax_bar.set_xticklabels([display(lab) for lab in labels], rotation=20, ha="right", fontsize=8)
    ax_bar.set_ylabel("RMS error [cm]")
    ax_bar.set_title("RMS per run (completed runs)")
    ax_bar.grid(alpha=0.3, axis="y")
    fig.suptitle(mission)
    fig.tight_layout()
    fig.savefig(out_png, dpi=110)
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("runs", nargs="*", help="run directories (default: all of runs/)")
    p.add_argument("--sim", action="store_true", help="simulated runs instead of real flights")
    p.add_argument("--all", action="store_true", help="real and simulated runs together")
    p.add_argument("--since", help="only runs whose folder name is >= this, e.g. 20261012 or 20261012-1400")
    args = p.parse_args()

    explicit = bool(args.runs)
    dirs = args.runs or sorted(glob.glob(os.path.join(RUNS_DIR, "*")))
    source = None if (explicit or args.all) else ("sim" if args.sim else "flight")
    runs = load_runs(dirs, source, args.since)
    if not runs:
        what = "runs" if source is None else ("simulated runs" if source == "sim" else "real flights")
        sys.exit(f"no {what} with meta.json found in {RUNS_DIR if not explicit else 'the given folders'}")

    out = os.path.join(RUNS_DIR, f"compare_{datetime.now():%Y%m%d-%H%M%S}")
    os.makedirs(out)
    with open(os.path.join(out, "comparison.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["run", "source", "mission", "controller", "firmware", "result", "rms_cm", "rms_xy_cm", "rms_z_cm",
                    "max_cm", "scored_s", "true_rms_cm"])
        for r in runs:
            s, m = r["score"], r["meta"]
            w.writerow([os.path.basename(r["dir"]), m["source"], m["mission_name"], r["label"], m.get("firmware"),
                        m.get("result")] + [f"{100 * s[k]:.2f}" for k in ("rms", "rms_xy", "rms_z", "max")]
                       + [f"{s['seconds']:.1f}", f"{100 * r['score_true']['rms']:.2f}" if "score_true" in r else ""])
    summary = summarize(runs)
    with open(os.path.join(out, "summary.md"), "w") as f:
        f.write(f"# Tracking comparison, {len(runs)} runs\n\n{summary}\n")
    print(summary)
    for mission in sorted({r["meta"]["mission_name"] for r in runs}):
        plot_mission(mission, [r for r in runs if r["meta"]["mission_name"] == mission],
                     os.path.join(out, f"{slug(mission)}.png"))
    print(f"\n{len(runs)} runs -> {out}/  (summary.md, comparison.csv, one plot per mission)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
