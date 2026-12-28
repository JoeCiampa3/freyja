"""Memo 167b's picture: a front-on slice through her right shoulder at the joint, with the model's joint and where a woman's belongs. Run from the repo root; writes section.png beside this file."""
import json
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
V, F = [], []
for l in open("cad/workbench/mesh/freyja-body-v3-workbench.obj"):
    if l.startswith("v "): V.append([float(v) for v in l.split()[1:4]])                       # noqa: E701
    elif l.startswith("f "):
        i = [int(x.split("/")[0]) - 1 for x in l.split()[1:]]; F += [(i[0], i[k], i[k + 1]) for k in range(1, len(i) - 1)]
T = np.array(V)[np.array(F)]; T[:, :, 0] -= 15.5; seg = []                                    # x forward, y up, z to her right; the slice is x = 15.5, the joint's own
for t in T[(T[:, :, 0].min(1) < 0) & (T[:, :, 0].max(1) > 0)]:
    p = [a + (b - a) * a[0] / (a[0] - b[0]) for a, b in ((t[0], t[1]), (t[1], t[2]), (t[2], t[0])) if a[0] * b[0] < 0]
    if len(p) == 2: seg.append(p)                                                             # noqa: E701
R = json.loads(Path("experiments/dg-017-human-shoulder/package/data/joint_place.json").read_text()); best, now = R["best_mm"], R["today_mm"]; lo, hi = 165, 185
fig, ax = plt.subplots(figsize=(8, 6.4), dpi=200); [ax.plot([a[2], b[2]], [a[1], b[1]], color="#555", lw=2) for a, b in seg]; Y = 1349.3
ax.axvspan(lo, hi, ymin=0, ymax=1, color="#1a7f5a", alpha=0.10, lw=0)
for x, c, n, tx in ((now, "#c8500a", f"today: {now:.0f} mm\nfrom her midline", (268, 1392)), (best, "#1a7f5a", f"a woman's: about {best:.0f} mm\n(likely 165 to 185)", (70, 1392))):
    ax.add_patch(plt.Circle((x, Y), 22, fill=False, ec=c, lw=2.5)); ax.plot(x, Y, "o", color=c, ms=7); ax.annotate(n, (x, Y), tx, color=c, fontsize=11, ha="center", arrowprops=dict(arrowstyle="-", color=c, lw=1.2))
ax.plot(185.8, 1388.7, "^", color="#222", ms=8); ax.annotate("shoulder tip, 186 mm", (185.8, 1388.7), (196, 1424), fontsize=10, arrowprops=dict(arrowstyle="-", color="#222", lw=1))
ax.text(20, 1262, "chest", fontsize=11, color="#555"); ax.text(247, 1252, "arm, raised\nin the sculpt", fontsize=10, color="#555", ha="center")
ax.set(xlim=(0, 340), ylim=(1240, 1440), aspect="equal", xlabel="mm from her midline, towards her right"); ax.set_yticks([]); [ax.spines[s].set_visible(False) for s in ("top", "left", "right")]
ax.set_title("Slice through her right shoulder, seen from behind. Circles: a 44 mm upper-arm ball", fontsize=11, loc="left"); fig.tight_layout(); fig.savefig(Path(__file__).with_name("section.png"))
