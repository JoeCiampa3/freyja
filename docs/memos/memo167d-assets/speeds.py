"""Figure of memo 167d: motor-axis speeds from data/in17/gimbal_speed.json at an arm speed of 222 deg/s."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
HERE = Path(__file__).resolve().parent; D = json.loads((HERE.parents[2] / "experiments/dg-017-human-shoulder/package/data/in17/gimbal_speed.json").read_text())
INK, MUTED = "#0b0b0b", "#52514e"; plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})
ROWS = [("Today's axes, no hinge", "today", "#eb6834"), ("Hinge geared to roll, axes re-chosen", "geared, least twist, chosen on design", "#2a78d6")]
fig, ax = plt.subplots(figsize=(8.6, 4.2), dpi=200)
for j, k in enumerate(("twist", "pitch", "roll")):
    for i, (lab, key, c) in enumerate(ROWS):
        v = 221.8 * D[key]["design"][k]; y = j + (i - .5) * .36; ax.barh(y, v, .32, color=c, label=lab if j == 0 else None); ax.text(v - 6, y, f"{v:.0f}", va="center", ha="right", color="white", fontweight="bold")
ax.plot([240, 240], [-.45, .45], color=INK, lw=1.5, ls=(0, (4, 2))); ax.text(246, .43, "AK45-36's rated speed, 240", color=MUTED, fontsize=9.5, va="center")
ax.set_yticks(range(3), ["Twist", "Pitch", "Roll"], color=INK, fontsize=12); ax.invert_yaxis(); ax.set_xlim(0, 560); ax.set_xticks([]); ax.tick_params(length=0)
for s in ax.spines.values():
    s.set_visible(False)
ax.legend(frameon=False, loc="lower right", labelcolor=INK); ax.set_title("Fastest each shoulder motor must turn, degrees per second\n(arm at 222, the 47 design strokes, no slow-down)", loc="left", color=INK, fontsize=12)
fig.tight_layout(); fig.savefig(HERE / "speeds.png")
