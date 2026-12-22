"""dg-013: the pictures. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/figures.py     -> package/figures/column_views.png, stiffness_kept.png

column_views.png: side view and back view of the column T9 to the sacrum, round 3's bosses against the lead layout (final.json).
  Side view: the plane 9 mm right of the mid-line, where the right back and right front tubes run. Bone is the cut of the bone meshes
  in that plane; the 10 mm line is the true 3D distance-from-bone field (conlib.field) cut by the same plane, so a boss that crosses
  it in the picture is over the allowance in 3D at that plane. The skin is the body mesh's samples within 4 mm of the plane.
  Back view: seen from behind. Bone and the 10 mm line are the least of the 3D field along the front-back direction (the outline of the
  bone and of its 10 mm envelope); the skin is the trunk's outline. Only the side tubes are drawn: the back tubes lie over the bone
  in this view.
  Each boss is coloured by its 3D reach from the scorer (not by the picture): green within 10 mm, amber over 10 but within 11, red
  over 11, with the number written beside it. Between the ears the lead layout has only the lined cable, drawn at its 3 mm radius.
stiffness_kept.png: share of round 3's cable stiffness the lead layout keeps at each level.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.lines import Line2D  # noqa: E402
from matplotlib.patches import Patch, Polygon  # noqa: E402

GOOD, WARN, CRIT = "#0aac23", "#fbb315", "#dc3c3d"
INK, INK2, GRID, BONE, SKIN = "#191919", "#666666", "#e7e7e7", "#d9d4c7", "#8a6fb0"
Z_SIDE = 9.0


def quad(a, b, r):
    u = (b - a) / np.linalg.norm(b - a)
    n = np.array([-u[1], u[0]]) * r
    return np.array([a + n, b + n, b - n, a - n])


def layouts():
    """Round 3 as drawn, and the bushed plate ear at its smallest passing allowance (frontier.json pick `bushed_ear`)."""
    p = json.loads((cl.DATA / "frontier.json").read_text(encoding="utf-8"))["picks"]["bushed_ear"]
    lv = p["levers_mm"]
    lead = cl.make_layout(p["kind"], lv["back"], lv["front"], lv["side"], front_ml=lv["front_pair_half_spacing"], back_ml=lv["back_pair_half_spacing"])
    return [("Round 3 as drawn", cl.r3_layout("print55"), "print55"), ("Bushes in metal plate ears, moved in", lead, p["kind"])]


def draw(ax, view, layout, kind, title):
    lo, d = cl.field()
    V = cl.VOX
    xs = lo[0] + (np.arange(d.shape[0]) + 0.5) * V
    ys = lo[1] + (np.arange(d.shape[1]) + 0.5) * V
    zs = lo[2] + (np.arange(d.shape[2]) + 0.5) * V
    _, _, S, _ = cl.posed("upright")
    R = cl.reach(layout, kind, exact=True)
    K = cl.KINDS[kind]
    if view == "side":
        k = int(np.argmin(abs(zs - Z_SIDE)))
        F, h = d[:, :, k].T, xs
        m = abs(S[:, 2] - Z_SIDE) < 4.0
        ax.plot(S[m, 0], S[m, 1], ".", ms=1.6, color=SKIN, zorder=1)
        tendons, hc = ("back_R", "front_R"), 0
    else:
        F, h = d.min(axis=0), zs
        yb = np.arange(ys[0], ys[-1], 4.0)
        ok = abs(S[:, 2]) < 259
        for sgn in (-1, 1):
            e = [(sgn * np.max(sgn * S[ok & (abs(S[:, 1] - y) < 2.0), 2]), y) for y in yb if (ok & (abs(S[:, 1] - y) < 2.0)).any()]
            e = np.array(e)
            ax.plot(e[:, 0], e[:, 1], "-", lw=1.6, color=SKIN, zorder=1)
        tendons, hc = ("side_L", "side_R"), 2
        ax.text(0, ys[0] + 32, "the skin at the sides is 49 mm or more from\nthese bosses, outside this picture", fontsize=6.5, color=INK2, ha="center")
    ax.contourf(h, ys, F, levels=[-1, 0.25], colors=[BONE], zorder=2)
    ax.contour(h, ys, F, levels=[cl.ALLOWANCE], colors=[INK], linewidths=1.0, linestyles="--", zorder=3)
    for (v, tn), (top, bot) in cl.segments(layout).items():
        if tn not in tendons:
            continue
        r = R[(v, tn)]["reach"]
        col = GOOD if r <= cl.ALLOWANCE + 1e-9 else (WARN if r <= 11.0 + 1e-9 else CRIT)
        a, b = np.array([top[hc], top[1]]), np.array([bot[hc], bot[1]])
        if K["ear"] > 1e6:
            ax.add_patch(Polygon(quad(a, b, K["r_end"]), closed=True, fc=col, ec="white", lw=0.6, zorder=4))
        else:
            u = (b - a) / np.linalg.norm(b - a)
            ax.add_patch(Polygon(quad(a, b, K["r_mid"]), closed=True, fc=col, ec="none", alpha=0.45, zorder=4))
            for p0, p1 in ((a, a + K["ear"] * u), (b - K["ear"] * u, b)):
                ax.add_patch(Polygon(quad(p0, p1, K["r_end"]), closed=True, fc=col, ec="white", lw=0.6, zorder=5))
        mid = (a + b) / 2
        if view == "side":
            off = -9 if tn.startswith("back") else 9
        else:
            off = -9 if tn.endswith("_L") else 9
        ax.text(mid[0] + off, mid[1], f"{r:.1f}" + (" over" if col != GOOD else ""), ha="right" if off < 0 else "left", va="center", fontsize=6.5, color=INK, zorder=5,
                bbox={"fc": "white", "ec": "none", "pad": 0.6, "alpha": 0.8})
    g = cl.geo()
    for i, v in enumerate(cl.VERTS):
        c = g[cl.MOVING[min(i, 8)]]["c"]
        y = float(c[1]) + (18 if i < 9 else -14)
        ax.text(ax_lim[view][0] + 4, y, v, fontsize=7, color=INK2, va="center")
    ax.set_xlim(*ax_lim[view])
    ax.set_ylim(ys[0] + 25, ys[-1] - 10)
    ax.set_aspect("equal")
    ax.set_title(title, fontsize=9, color=INK, loc="left")
    ax.tick_params(labelsize=7, colors=INK2)
    for s in ax.spines.values():
        s.set_color("#c2c2c2")
    ax.set_xlabel("mm, back is left" if view == "side" else "mm, seen from behind", fontsize=7, color=INK2)


ax_lim = {}


def column_views():
    lo, d = cl.field()
    _, _, S, _ = cl.posed("upright")
    yy = (lo[1] + 25, lo[1] + d.shape[1] * cl.VOX - 10)
    m = (abs(S[:, 2] - Z_SIDE) < 4) & (S[:, 1] > yy[0]) & (S[:, 1] < yy[1])
    ax_lim["side"] = (float(S[m, 0].min()) - 8, float(S[m, 0].min()) + 150)
    ax_lim["back"] = (-90.0, 90.0)
    fig, axs = plt.subplots(1, 4, figsize=(15, 8.2), gridspec_kw={"width_ratios": [158, 158, 180, 180]})
    L = layouts()
    draw(axs[0], "side", L[0][1], L[0][2], "Side view. " + L[0][0])
    draw(axs[1], "side", L[1][1], L[1][2], "Side view. " + L[1][0])
    draw(axs[2], "back", L[0][1], L[0][2], "Back view. " + L[0][0])
    draw(axs[3], "back", L[1][1], L[1][2], "Back view. " + L[1][0])
    for a in axs[1:]:
        a.set_yticklabels([])
    axs[0].set_ylabel("height, mm", fontsize=7, color=INK2)
    fig.legend(handles=[Patch(fc=BONE, label="bone"), Line2D([], [], color=INK, ls="--", lw=1, label="10 mm from the bone (the allowance)"),
                        Line2D([], [], color=SKIN, lw=1.6, label="skin"), Patch(fc=GOOD, label="cable boss within 10 mm"),
                        Patch(fc=WARN, label="over 10, within 11 mm ('over')"), Patch(fc=CRIT, label="over 11 mm ('over')")],
               loc="lower center", ncol=6, fontsize=8, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.suptitle("Cable bosses against the bone, the 10 mm allowance and the skin. Numbers are each boss's furthest point from bone in mm (3D).",
                 fontsize=10.5, color=INK, x=0.01, ha="left")
    fig.tight_layout(rect=(0, 0.05, 1, 0.96))
    cl.FIG.mkdir(exist_ok=True)
    fig.savefig(cl.FIG / "column_views.png", dpi=170, facecolor="white")
    plt.close(fig)


def stiffness():
    P = json.loads((cl.DATA / "frontier.json").read_text(encoding="utf-8"))["picks"]
    k = {"forward_back": P["bushed_ear"]["forward_back_kept"], "side": P["bushed_ear"]["side_kept"]}
    fig, axs = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
    x = np.arange(9)
    for ax, key, name in ((axs[0], "forward_back", "Forward and back bending"), (axs[1], "side", "Side bending")):
        ax.axhline(1.0, color="#c2c2c2", lw=1)
        ax.text(8.45, 1.01, "round 3", fontsize=7, color=INK2, ha="right", va="bottom")
        for nm, src, col in (("bushed ear, 11 mm", k[key], "#2a78d6"),):
            ax.plot(x, src, "-o", lw=2, ms=6, color=col, mec="white", mew=1.5)
            for xi, v in zip(x, src):
                ax.text(xi, v - 0.06, f"{100 * v:.0f} %", ha="center", va="top", fontsize=7, color=INK)
        ax.set_xticks(x, cl.MOVING, fontsize=7, rotation=30)
        ax.set_ylim(0, 1.15)
        ax.set_title(name, fontsize=9, loc="left", color=INK)
        ax.grid(axis="y", color=GRID, lw=0.6)
        ax.tick_params(labelsize=7, colors=INK2)
        for s in ("top", "right", "left"):
            ax.spines[s].set_visible(False)
        ax.spines["bottom"].set_color("#c2c2c2")
    axs[0].set_ylabel("share of round 3's cable stiffness kept", fontsize=7.5, color=INK2)
    fig.suptitle("What moving the cables in costs: cable stiffness kept at each level, bushed metal ears at 11 mm (1.0 = round 3's layout)", fontsize=10, x=0.01, ha="left", color=INK)
    fig.tight_layout(rect=(0, 0, 1, 0.93))
    fig.savefig(cl.FIG / "stiffness_kept.png", dpi=170, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    cl.check_meshes()
    column_views()
    stiffness()
    print("figures written")
