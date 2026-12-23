"""Memo 153's three figures, from data/hip/joint_loads.json and the strides analysis/hip_joint.py reads.

    python analysis/hip_joint_figures.py            writes docs/memos/memo153-assets/*.png

Pictures only: every number in them is in joint_loads.json or is drawn from the same arrays by hip_joint.series.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import yaml  # noqa: E402
from matplotlib.patches import Circle, Rectangle  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import hip_joint as hj  # noqa: E402

OUT_DIR = "docs/memos/memo153-assets"
INK, INK2, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
BLUE_LIGHT = "#cce3fd"
LABEL = {"flexion": "Forward and back", "side": "Sideways", "rotation": "Thigh rotation"}
RULE_LABEL = {"walking_only": "Walking loads only", "rules_as_written": "Every motor at its limit at once,\nplus a stumble (today's rules)",
              "with_the_motors_of_record_0010": "The same, with the December\nmotors and the parts list's wheels"}
ALLOY_LABEL = {"al6061_t6": "6061 housing", "al7075_t6": "7075 housing"}


def _style(ax):
    for side in ("top", "right"):
        ax.spines[side].set_visible(False)
    for side in ("left", "bottom"):
        ax.spines[side].set_color(AXIS)
    ax.tick_params(colors=INK2, labelsize=9)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def _save(fig, path: Path):
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150, metadata={"Software": None}, facecolor="white")
    plt.close(fig)


def demand_figure(root: Path, out: Path):
    """Torque and speed on the three axes of record 0010's order through the stride: right legs only, so the phase is from that leg's heel strike."""
    s = hj.series(root, "turned")
    d = json.loads((root / hj.OUT).read_text(encoding="utf-8"))["demand"]["turned"]["a_filtered"]
    right = slice(0, None, 2)
    x = np.arange(s["torque"].shape[1])
    fig, axes = plt.subplots(2, 3, figsize=(11, 5.6), sharex=True, sharey="row")
    for j, name in enumerate(s["names"]):
        for row, (key, unit) in enumerate((("torque", "N m"), ("speed", "rad/s"))):
            ax = axes[row, j]
            y = s[key][right, :, j]
            lo, mid, hi = np.percentile(y, [5, 50, 95], axis=0)
            ax.fill_between(x, lo, hi, color=BLUE_LIGHT, linewidth=0)
            ax.plot(x, mid, color=BLUE, linewidth=2)
            ax.axhline(0, color=AXIS, linewidth=0.8)
            _style(ax)
            if row == 0:
                ax.set_title(LABEL[name], fontsize=11, color=INK, loc="left")
                ax.text(0.98, 0.96, f"hard stride {d[name]['torque_p95_nm']:.0f} N m\nworst stride {d[name]['torque_max_nm']:.0f} N m", transform=ax.transAxes,
                        ha="right", va="top", fontsize=9, color=INK2)
            else:
                ax.text(0.98, 0.96, f"fastest {d[name]['speed_max_rad_s']:.1f} rad/s", transform=ax.transAxes, ha="right", va="top", fontsize=9, color=INK2)
                ax.set_xlabel("Stride, % from heel strike", fontsize=9, color=INK2)
            if j == 0:
                ax.set_ylabel(f"{'Torque' if row == 0 else 'Speed'}, {unit}", fontsize=9, color=INK2)
    fig.suptitle("What the hip does in a walking stride at 1.4 m/s: middle stride (line) and 9 strides in 10 (band)", fontsize=11, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    _save(fig, out)


def ball_figure(root: Path, out: Path):
    d = json.loads((root / hj.OUT).read_text(encoding="utf-8"))
    best = d["smallest_ball"]["turned"]
    sets = list(RULE_LABEL)
    fig, ax = plt.subplots(figsize=(9, 3.9))
    h = 0.36
    for k, (alloy, color) in enumerate((("al6061_t6", BLUE), ("al7075_t6", ORANGE))):
        ys = [i + (k - 0.5) * (h + 0.03) for i in range(len(sets))]
        vals = [best[rs][alloy]["radius_mm"] for rs in sets]
        ax.barh(ys, vals, height=h, color=color, label=ALLOY_LABEL[alloy])
        for y, v in zip(ys, vals):
            ax.text(v + 0.6, y, f"{v:.0f} mm", va="center", fontsize=9, color=INK)
    for x, text in ((d["ball_today_mm"]["harmonia"], "kept free today\n(53 mm, the wheel)"), (d["ball_today_mm"]["december_fit"], "December fit\n(45 mm, assumed)")):
        ax.axvline(x, color=INK2, linewidth=1, linestyle=(0, (4, 3)))
        ax.text(x, -0.72, text, ha="center", va="bottom", fontsize=8.5, color=INK2)
    ax.set_yticks(range(len(sets)))
    ax.set_yticklabels([RULE_LABEL[rs] for rs in sets], fontsize=9.5, color=INK)
    ax.set_ylim(len(sets) - 0.45, -1.15)
    ax.set_xlim(0, 62)
    ax.set_xlabel("Radius of the ball that holds the joint's own bearings and housings, mm", fontsize=9, color=INK2)
    _style(ax)
    ax.grid(axis="y", visible=False)
    ax.grid(axis="x", color=GRID, linewidth=0.8)
    ax.legend(frameon=False, fontsize=9, loc="lower right")
    fig.tight_layout()
    _save(fig, out)


def _section(ax, b, axis_entry, alloy, end_mm, radius, title, refs):
    """A to-scale section through the joint centre along one pin: the pin, its two bearings and housing eyes, the crossing pin end-on, and the ball."""
    span, width, od, bore = axis_entry["span_mm"], b["B_mm"], b["D_mm"], b["d_mm"]
    wall = axis_entry["housing"][alloy]["wall_mm"]
    ax.add_patch(Rectangle((-(span / 2 + width / 2 + end_mm), -bore / 2), span + width + 2 * end_mm, bore, facecolor="#dedede", edgecolor=AXIS, linewidth=0.8))
    ax.add_patch(Circle((0, 0), bore / 2 + 3, facecolor="#dedede", edgecolor=AXIS, linewidth=0.8))
    ax.add_patch(Circle((0, 0), bore / 2, facecolor="white", edgecolor=AXIS, linewidth=0.8))
    for sign in (-1, 1):
        x0 = sign * span / 2 - width / 2
        for ysign in (-1, 1):
            y_in, y_out = ysign * bore / 2, ysign * od / 2
            ax.add_patch(Rectangle((x0, min(y_in, y_out)), width, abs(y_out - y_in), facecolor=BLUE, edgecolor="white", linewidth=1))
            y_w = ysign * (od / 2 + wall)
            ax.add_patch(Rectangle((x0, min(y_out, y_w)), width, abs(y_w - y_out), facecolor=ORANGE, edgecolor="white", linewidth=1))
    ax.add_patch(Circle((0, 0), radius, fill=False, edgecolor=INK, linewidth=1.6))
    for r, style in refs:
        ax.add_patch(Circle((0, 0), r, fill=False, edgecolor=INK2, linewidth=1, linestyle=style))
    ax.set_xlim(-60, 60)
    ax.set_ylim(-60, 60)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title(title, fontsize=10, color=INK)
    ax.text(0, -radius - 2.5, f"{radius:.0f} mm", ha="center", va="top", fontsize=9, color=INK)


def section_figure(root: Path, out: Path):
    d = json.loads((root / hj.OUT).read_text(encoding="utf-8"))
    inp = yaml.safe_load((root / hj.IN_JOINT).read_text(encoding="utf-8"))
    brgs = {b["id"]: b for b in yaml.safe_load((root / hj.IN_BEARINGS).read_text(encoding="utf-8"))["bearings"]}
    end = float(inp["housing"]["end_cover_mm"]["value"])
    refs = ((d["ball_today_mm"]["harmonia"], (0, (4, 3))),)
    cases = (("walking_only", "al6061_t6", "Walking loads only\n17 mm pin, 6061"), ("rules_as_written", "al7075_t6", "Today's rules\n25 mm pin, 7075"),
             ("rules_as_written", "al6061_t6", "Today's rules\n25 mm pin, 6061"))
    fig, axes = plt.subplots(1, 4, figsize=(13, 3.9))
    for ax, (rs, alloy, title) in zip(axes, cases):
        best = d["smallest_ball"]["turned"][rs][alloy]
        row = next(r for r in d["sizing"]["turned"][rs] if r["bearing"] == best["bearing"])
        worst = max((n for n in row["axes"] if n != "rotation"), key=lambda n: row["axes"][n]["housing"][alloy]["corner_radius_mm"])
        _section(ax, brgs[best["bearing"]], row["axes"][worst], alloy, end, best["radius_mm"], title, refs)
    ax = axes[3]
    w = d["wheels"]["flexion"]
    od, width = 2 * math.sqrt(w["rim_corner_mm"] ** 2 - (float(inp["drive"]["wheel_width_mm"]["value"]) / 2) ** 2), float(inp["drive"]["wheel_width_mm"]["value"])
    ax.add_patch(Rectangle((-width / 2, -od / 2), width, od, facecolor=AQUA, edgecolor="white", linewidth=1))
    ax.add_patch(Circle((0, 0), d["ball_today_mm"]["harmonia"], fill=False, edgecolor=INK2, linewidth=1, linestyle=(0, (4, 3))))
    ax.set_xlim(-60, 60)
    ax.set_ylim(-60, 60)
    ax.set_aspect("equal")
    ax.axis("off")
    ax.set_title("The forward-back wheel, edge on\n100 mm across, 35 mm thick", fontsize=10, color=INK)
    ax.text(0, -od / 2 - 6.5, f"wheel {w['disc_cm3']:.0f} cm3, ball {w['ball_cm3']:.0f} cm3", ha="center", va="top", fontsize=9, color=INK)
    handles = [Rectangle((0, 0), 1, 1, facecolor=BLUE), Rectangle((0, 0), 1, 1, facecolor=ORANGE), Rectangle((0, 0), 1, 1, facecolor="#dedede"), Rectangle((0, 0), 1, 1, facecolor=AQUA),
               plt.Line2D([], [], color=INK, linewidth=1.6), plt.Line2D([], [], color=INK2, linewidth=1, linestyle=(0, (4, 3)))]
    fig.legend(handles, ["bearing", "housing wall", "pin and cross", "cable wheel", "ball the joint needs", "ball kept free today (53 mm)"], loc="lower center", ncol=6, frameon=False, fontsize=9)
    fig.tight_layout(rect=(0, 0.07, 1, 1))
    _save(fig, out)


FIGURES = {"hip_demand.png": demand_figure, "hip_ball_by_rule.png": ball_figure, "hip_joint_section.png": section_figure}


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    if argv:
        print("hip_joint_figures.py takes no arguments", file=sys.stderr)
        return 2
    for name, make in FIGURES.items():
        make(ROOT, ROOT / OUT_DIR / name)
        print(f"wrote {OUT_DIR}/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
