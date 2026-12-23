"""The package's figures, from data/results/*.json. Writes figures/summary.png and the four panels singly.

Entry point: python figure.py
Colours: the first three categorical slots of the house chart palette (blue, orange, aqua), fixed order; text in text inks.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

PKG = Path(__file__).resolve().parent.parent
RES = PKG / "data" / "results"
FIG = PKG / "figures"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, INK2, GRID, BAND = "#191919", "#666666", "#e4e4e4", "#eef6ee"

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "axes.edgecolor": GRID, "axes.labelcolor": INK2,
                     "xtick.color": INK2, "ytick.color": INK2, "text.color": INK, "axes.spines.top": False,
                     "axes.spines.right": False, "svg.hashsalt": "dg-011"})


def load(name):
    return json.loads((RES / name).read_text(encoding="utf-8"))


def merge(summary, names):
    """min, median-ish and max of r over several summary keys."""
    lo = min(summary[n]["min"] for n in names)
    hi = max(summary[n]["max"] for n in names)
    n = sum(summary[n]["n"] for n in names)
    return lo, hi, n


def range_panel(ax, rows, title, xmax):
    """rows: (label, (lo, hi) on mean inputs, (lo, hi) on design values)."""
    ax.axvspan(1.0, 2.0, color=BAND, zorder=0)
    ax.axvline(1.0, color=INK2, lw=1, zorder=1)
    ax.axvline(2.0, color=INK2, lw=1, ls=(0, (3, 3)), zorder=1)
    for i, (label, mean, design) in enumerate(rows):
        y = len(rows) - 1 - i
        for (lo, hi), dy, col in ((mean, 0.17, BLUE), (design, -0.17, ORANGE)):
            ax.plot([lo, min(hi, xmax)], [y + dy, y + dy], color=col, lw=6, solid_capstyle="round", zorder=3)
            ax.text(min(hi, xmax) + 0.05, y + dy, f"{lo:.2f} to {hi:.2f}", va="center", ha="left", fontsize=8.5, color=INK2)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], color=INK)
    ax.set_xlim(0.5, xmax + 0.75)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("real strength in the published tests, divided by what the rule predicts")
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=22)
    ax.text(0.75, len(rows) - 0.42, "unsafe", ha="center", va="bottom", fontsize=8.5, color=INK2)
    ax.text(1.5, len(rows) - 0.42, "safe, not wasteful", ha="center", va="bottom", fontsize=8.5, color=INK2)
    ax.text(min(2.6, xmax), len(rows) - 0.42, "over twice too careful", ha="center", va="bottom", fontsize=8.5, color=INK2)
    ax.grid(axis="x", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def panel_laminates(ax):
    s = load("laminates.json")["summary"]

    def pair(names_fmt):
        return (merge(s, [n.format(b="mean") for n in names_fmt])[:2], merge(s, [n.format(b="design") for n in names_fmt])[:2])

    rows = [
        ("Textbook: first ply to fail", *pair(["L1 tsai-wu first ply|{b}|unnotched"])),
        ("Shortcut: fibre strain from\na one-direction strip", *pair(["L2 fibre strain, 0 deg coupon|{b}|unnotched"])),
        ("Coupons of a different,\nsofter laminate", *pair(["L3 tested strain, ref qi|{b}|unnotched", "N-c open-hole strain, ref qi|{b}|open hole"])),
        ("Coupons of the hardest\nlaminate stand in", *pair(["L3 tested strain, ref hard|{b}|unnotched", "N-c open-hole strain, ref hard|{b}|open hole"])),
        ("Coupons of the laminate\nitself (recommended)", *pair_own()),
        ("Hole: metal habit,\nfull peak stress", *pair(["N-a full Kt, ref own|{b}|open hole"])),
    ]
    range_panel(ax, rows, "Laminates: 24 published cases, two prepregs", 3.2)


def pair_own():
    cases = load("laminates.json")["cases"]
    out = []
    for b in ("mean", "design"):
        rs = []
        for row in cases:
            key = ("L3 tested strain, ref own|" if row["test"].startswith("UN") else "N-c open-hole strain, ref own|") + b
            rs.append(row["r"][key])
        out.append((min(rs), max(rs)))
    return out[0], out[1]


def panel_forged(ax):
    s = load("forged.json")["summary"]

    def pair(prefix):
        out = []
        for b in ("mean", "design"):
            keys = [k for k in s if k.startswith(f"{prefix}|{b}|")]
            out.append(merge(s, keys)[:2])
        return out[0], out[1]

    rows = [("Metal habit: full peak\nstress at the hole", *pair("F0 full Kt")),
            ("Plain coupon, stress on\nwhat is left beside the hole", *pair("F1 net section")),
            ("Plain coupon and a coupon\nwith a hole (recommended)", *pair("F1n net section, notched coupon"))]
    range_panel(ax, rows, "Forged carbon: 23 published cases, one material", 3.2)


def panel_basis(ax):
    t = load("basis.json")["table"]["0.9"]
    ns = sorted(int(n) for n in t)
    for cv, col, name in (("cv5", BLUE, "careful: 5 % scatter"), ("cv10", ORANGE, "10 % scatter"), ("cv15", AQUA, "rough: 15 % scatter")):
        ys = [100 * t[str(n)][cv] for n in ns]
        ax.plot(ns, ys, color=col, lw=2, marker="o", ms=5, zorder=3)
        ax.text(ns[-1] + 0.6, ys[-1], name, va="center", fontsize=8.5, color=INK2)
    ax.axhline(50, color=INK2, lw=1, ls=(0, (3, 3)))
    ax.text(30, 47, "below half: too few coupons to be worth it", ha="right", va="top", fontsize=8.5, color=INK2)
    ax.axvline(10, color=GRID, lw=6, zorder=1)
    ax.text(10, 22, "plan: 10", ha="center", fontsize=8.5, color=INK2)
    ax.set_xlim(2, 41)
    ax.set_ylim(0, 100)
    ax.set_xticks([3, 6, 10, 18, 30])
    ax.set_xlabel("coupons tested per property")
    ax.set_ylabel("usable strength, % of the average")
    ax.set_title("More coupons, more usable strength", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def panel_fatigue(ax):
    f = load("fatigue.json")
    xs = [10 ** (i / 4) for i in range(0, 33)]
    for slope, col, name in ((f["lines"]["slope_tension_only"], BLUE, "pull only"),
                             (f["lines"]["slope_with_compression"], ORANGE, "any push in the cycle")):
        ys = [100 * (1 - slope * math.log10(x)) for x in xs]
        ax.plot(xs, ys, color=col, lw=2, zorder=3)
        ax.text(xs[-1] * 1.4, ys[-1], name, va="center", fontsize=8.5, color=INK2)
    for p in f["points"]:
        col = BLUE if 0 <= p["R"] <= 1 else ORANGE
        if p["outcome"] == "survivor":
            ax.plot(p["cycles"], 100 * p["share"], marker="o", ms=7, mfc="white", mec=col, mew=1.6, zorder=4)
        else:
            ax.plot(p["cycles"], 100 * p["share"], marker="X", ms=8, mfc=col, mec="white", mew=0.8, zorder=5)
    ax.plot([], [], marker="X", ms=8, mfc=INK2, mec="white", ls="", label="broke")
    ax.plot([], [], marker="o", ms=7, mfc="white", mec=INK2, mew=1.6, ls="", label="still whole when stopped")
    ax.legend(loc="lower left", frameon=False, fontsize=8.5)
    ax.axvspan(1e6, 1e8, color="#f4f4f4", zorder=0)
    ax.text(1e7, 96, "no test data read\nbeyond a million cycles", ha="center", va="top", fontsize=8.5, color=INK2)
    ax.set_xscale("log")
    ax.set_xlim(1, 3e9)
    ax.set_ylim(0, 100)
    ax.set_xticks([1, 1e2, 1e4, 1e6, 1e8])
    ax.set_xlabel("load cycles")
    ax.set_ylabel("peak load, % of one-time strength")
    ax.set_title("Repeated load: the two lines and the published points", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(length=0)


def panel_holes(ax):
    """Hole size: measured strength of one laminate with five hole sizes against the two hole rules (average inputs)."""
    import numpy as np

    import cfrplib as c
    H = c.load_cases()["hole_size"]
    hs = load("hole_size.json")["mean"]
    un, oh = c.val(H["unnotched"] + ".mean"), c.val(H["coupon"] + ".mean")
    d0, dc, kt = hs["d0_mm"], hs["coupon_hole_mm"], H["kt_inf"]
    ds = np.geomspace(2.0, 70.0, 120)
    ax.plot(ds, [un * c.point_stress_ratio(d, 5.0 * d, d0, kt) for d in ds], color=BLUE, lw=2, zorder=3)
    ax.plot([2.0, 70.0], [oh, oh], color=ORANGE, lw=2, zorder=3)
    ax.plot(ds, [un / (kt * c.finite_width_factor(d, 5.0 * d)) for d in ds], color=AQUA, lw=2, zorder=3)
    pts = [(r["hole_mm"], r["measured_MPa"]) for r in hs["cases"]]
    ax.plot([p[0] for p in pts], [p[1] for p in pts], "o", ms=8, color=INK, mec="white", mew=2, zorder=5)
    ax.plot([dc], [oh], "o", ms=11, mfc="white", mec=INK, mew=2, zorder=5)
    ax.annotate("the coupon's hole\n(both rules start here)", (dc, oh), xytext=(dc * 1.75, oh + 95), fontsize=8.5, color=INK2, ha="center",
                arrowprops={"arrowstyle": "-", "color": INK2, "lw": 0.8})
    ax.text(72, oh + 12, "coupon value used for\nany hole: unsafe when\nthe hole is bigger", color=INK, fontsize=8.5, va="center")
    ax.text(72, un * c.point_stress_ratio(70, 350, d0, kt) + 6, "read a fixed distance\nin from the hole edge:\nfollows the tests", color=INK, fontsize=8.5, va="bottom")
    ax.text(72, un / (kt * c.finite_width_factor(70, 350)) - 6, "read the peak at the\nedge: wasteful for\nsmall holes", color=INK, fontsize=8.5, va="top")
    ax.text(3.45, 478, "tests", color=INK, fontsize=8.5, va="center")
    ax.set_xscale("log")
    ax.set_xticks([3.2, 6.4, 12.7, 25.4, 50.8])
    ax.set_xticklabels(["3.2", "6.4", "12.7", "25.4", "50.8"])
    ax.minorticks_off()
    ax.set_xlim(2.0, 70.0)
    ax.set_ylim(250, 620)
    ax.set_xlabel("hole diameter, mm (strip five times as wide)")
    ax.set_ylabel("stress at failure, MPa")
    ax.set_title("A bigger hole is weaker than the coupon's hole says", loc="left", fontsize=11, color=INK)
    ax.grid(axis="y", color=GRID, lw=0.8, zorder=0)
    ax.set_axisbelow(True)


def legend_strip(fig):
    fig.text(0.012, 0.965, "How close each rule comes to published tests", fontsize=14, color=INK, weight="bold")
    fig.patches.extend([plt.Rectangle((0.014, 0.928), 0.022, 0.009, transform=fig.transFigure, color=BLUE),
                        plt.Rectangle((0.30, 0.928), 0.022, 0.009, transform=fig.transFigure, color=ORANGE)])
    fig.text(0.04, 0.927, "rule fed with average coupon results", fontsize=9.5, color=INK2)
    fig.text(0.326, 0.927, "rule fed with the cautious value the method uses (average less a margin for scatter)", fontsize=9.5, color=INK2)


def main():
    FIG.mkdir(exist_ok=True)
    fig, axes = plt.subplots(2, 2, figsize=(15, 10.2), gridspec_kw={"height_ratios": [1.25, 1]})
    panel_laminates(axes[0][0])
    panel_forged(axes[0][1])
    panel_basis(axes[1][0])
    panel_fatigue(axes[1][1])
    legend_strip(fig)
    fig.tight_layout(rect=(0, 0, 1, 0.915), w_pad=3, h_pad=2.5)
    fig.savefig(FIG / "summary.png", dpi=130, metadata={"Software": None})
    plt.close(fig)
    for name, fn, size in (("laminates", panel_laminates, (8.5, 5.4)), ("forged", panel_forged, (8.5, 3.6)),
                           ("coupon-count", panel_basis, (7.5, 4.2)), ("fatigue", panel_fatigue, (7.5, 4.2)),
                           ("holes", panel_holes, (9.2, 4.6))):
        fig, ax = plt.subplots(figsize=size)
        fn(ax)
        fig.tight_layout()
        fig.savefig(FIG / f"{name}.png", dpi=130, metadata={"Software": None})
        plt.close(fig)
    print("figures:", sorted(p.name for p in FIG.glob("*.png")))


if __name__ == "__main__":
    main()
