"""Shaft torque each bend needs under each assumption, against what AKH70-48 motors can repeat. Reads repeated_peak.json, writes repeated_peak.png."""
import json
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
H = Path(__file__).resolve().parent
d = json.loads((H / "repeated_peak.json").read_text())["need"]
INK, SUB, LIGHT, DARK = "#1a1a19", "#5f5e5a", "#86b6ef", "#1c5cab"
rows = [("expected_x1", "Expected friction, no factor"), ("worst_x1", "Worst friction, no factor"), ("expected_x15", "Expected friction, 1.5 factor"), ("worst_x15", "Worst friction, 1.5 factor (today's rule)")]
groups = [("side", "Side bend"), ("fe", "Forward-back, cables where they are now"), ("fe_moved", "Forward-back, cables moved in (memo 147)")]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11, "text.color": INK})
fig, ax = plt.subplots(figsize=(10, 6.6), dpi=200)
y, top = 0.0, 0.0
for g, name in groups:
    ax.text(-4, y, name, ha="right", va="center", weight="bold"); y += 1
    for k, lab in rows:
        ax.barh(y, d[g][k], height=0.68, color=DARK if k == "worst_x15" else LIGHT)
        ax.text(-4, y, lab, ha="right", va="center", color=SUB)
        ax.text(d[g][k] + 3, y, f"{d[g][k]:.0f}", va="center", zorder=5, bbox=dict(fc="white", ec="none", pad=1.5)); y += 1
    y += 0.5
for x, lab in ((74, "74\none motor,\nrated"), (110, "110\none motor,\nmy estimate"), (220, "220\ntwo motors,\nmy estimate")):
    ax.plot([x, x], [-0.4, y - 0.9], color=INK, lw=1.3, ls=(0, (4, 3)) if x != 74 else "-", zorder=3)
    ax.text(x, -0.6, lab, ha="right" if x == 74 else ("left" if x == 110 else "center"), va="bottom", fontsize=10)
ax.set_ylim(y - 0.8, -2.4); ax.set_xlim(0, 325); ax.axis("off")
ax.text(-4, -1.4, "Torque at the spine shaft, N·m\nBare motor on the shaft, no pulley stage", ha="right", va="center", color=SUB, fontsize=10)
fig.subplots_adjust(left=0.42, right=0.99, top=0.99, bottom=0.01)
fig.savefig(H / "repeated_peak.png", facecolor="white")
