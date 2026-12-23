"""Memo 147 picture: estimated bends before each cable wears out, for the three options. Reads data/cable_life.json, writes figures/cable_life.png.

Entry point: python experiments/dg-008-spine-drive/memo147/scripts/figure.py
"""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

HERE = Path(__file__).resolve().parent
D = json.loads((HERE.parent / "data" / "cable_life.json").read_text(encoding="utf-8"))
OUT = HERE.parent / "figures" / "cable_life.png"

INK, INK2, GRID = "#191919", "#666666", "#e3e3e3"
SERIES = {"current": ("#257de0", "Where the cables are now"), "moved_in_follow": ("#f47230", "Moved in, pulleys shrink to match"),
          "moved_in_large_pair": ("#00b894", "Moved in, pulleys kept large")}
GROUPS = (("back", "Back cables"), ("front", "Front cables"), ("side", "Side cables"))


def k(n):
    return f"{n / 1000:.0f}k" if n >= 9500 else f"{n / 1000:.1f}k"


def main():
    per_day, target = D["bends_per_day"], D["bend_count"]
    fig, ax = plt.subplots(figsize=(10.5, 5.6), dpi=200)
    fig.patch.set_facecolor("white")
    y, ticks = 0.0, []
    for g, label in GROUPS:
        y0 = y
        for o in D["options"]:
            col, _ = SERIES[o["name"]]
            c = o["life"][g]["sector"]["cases"][o["life"][g]["everyday_case"]]
            lo, hi = sorted((c["set_a_8x19"]["cycles"], c["set_b_8x36_discard"]["cycles"]))
            ax.barh(y, hi - lo, left=lo, height=0.62, color=col, edgecolor="white", linewidth=1.5, zorder=3)
            ax.text(hi * 1.07, y, f"{k(lo)} to {k(hi)}", va="center", ha="left", fontsize=9, color=INK)
            y += 0.8
        m = D["options"][2]["life"][g]["mouth"]["cases"][D["options"][2]["life"][g]["everyday_case"]]
        mlo = min(m["set_a_8x19"]["cycles"], m["set_b_8x36_discard"]["cycles"])
        ax.plot([mlo], [y0 - 0.5], marker="v", ms=6, color=INK2, zorder=4)
        left = mlo > 1e5
        ax.text(mlo / 1.06 if left else mlo * 1.06, y0 - 0.5, f"bends along the column allow at least {k(mlo)}", fontsize=7.5, color=INK2, ha="right" if left else "left", va="center")
        ticks.append(((y0 + y - 0.8) / 2, label))
        y += 0.75
    ax.set_xscale("log")
    ax.set_xlim(3000, 1.6e6)
    ax.set_ylim(y - 0.6, -1.35)
    ax.set_yticks([t for t, _ in ticks])
    ax.set_yticklabels([lab for _, lab in ticks], fontsize=10.5, color=INK)
    ax.tick_params(axis="y", length=0)
    marks = [(per_day * 30.44, "1 month"), (per_day * 365 / 4, "3 months"), (per_day * 365, "1 year"), (target, "10 years: the target")]
    for x, lab in marks:
        ax.axvline(x, color=INK if x == target else GRID, lw=1.4 if x == target else 1.0, zorder=1)
        ax.text(x, -1.1, lab, fontsize=8.5, color=INK if x == target else INK2, ha="right" if x == target else "center", va="bottom",
                fontweight="bold" if x == target else "normal")
    ax.set_xticks([5000, 10000, 20000, 50000, 100000, 200000, 500000, 1000000])
    ax.set_xticklabels(["5k", "10k", "20k", "50k", "100k", "200k", "500k", "1M"], fontsize=9, color=INK2)
    ax.set_xlabel(f"Bends before the cable wears out on its pulley (calculated estimate, not a test). Time marks assume {per_day} full bends a day.", fontsize=9, color=INK2)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(axis="x", colors=INK2, length=3)
    ax.minorticks_off()
    handles = [plt.Rectangle((0, 0), 1, 1, color=c) for c, _ in SERIES.values()]
    fig.legend(handles, [n for _, n in SERIES.values()], loc="upper left", frameon=False, fontsize=9, labelcolor=INK, ncol=3, bbox_to_anchor=(0.008, 0.935))
    fig.suptitle("No option gets near the 10-year target. The side cables wear out first, and moving the cables in changes that little.",
                 x=0.012, ha="left", fontsize=11, color=INK, fontweight="bold")
    fig.tight_layout(rect=(0, 0, 1, 0.9))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, facecolor="white")
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
