"""dg-017, memo 167c's picture: her right shoulder from above, standing and 45 mm into a side fall, with a hinge layout's parts. Usage: fig_fall.py <fit name> <turn at 45 mm, deg> <out.png>."""
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from scipy.spatial import ConvexHull
import fit
from fit import F, O, HH, SJC, UC
from sidefall import solids, upright
P = solids(sys.argv[1]); turn = float(sys.argv[2]); k = int(round((SJC[2] - O[2]) / HH)); xs = O[0] + HH * np.arange(F["skin"].shape[0]) - SJC[0]; ys = O[1] + HH * np.arange(F["skin"].shape[1]) - SJC[1]
fig, ax = plt.subplots(1, 2, figsize=(11, 6), dpi=200, sharey=True); COL = {"pitch": "#c8500a", "ropes": "#c8500a", "roll": "#2b62b8", "tube": "#1a7f5a"}; LAB = {"pitch": "pitch wheel", "roll": "roll wheel", "tube": "hinge tube"}
for a, (t, turn_, head) in zip(ax, ((0, 0, "Standing"), (45, turn, f"45 mm into a side fall, turned {turn:.0f}°"))):
    a.contour(-ys, xs, F["skin"][:, :, k] + 5, levels=[0], colors="#888", linewidths=2); a.contour(-ys, xs, F["wall"][:, :, k], levels=[0], colors="#222", linewidths=2.5)
    for n, q in P.items():
        if n == "ball": continue                                                              # noqa: E701
        X = q @ upright(turn_).T - t * UC; X = np.c_[-X[:, 1], X[:, 0]]; h = X[ConvexHull(X).vertices]; a.fill(*h.T, fc=COL[n] + "55", ec=COL[n], lw=1.5)
        if n in LAB and t == 0:
            c = X.mean(0); tx = {"pitch": (-60, 78), "roll": (45, 62), "tube": (30, -72)}[n]; a.annotate(LAB[n], c, tx, color=COL[n], fontsize=11, ha="center", arrowprops=dict(arrowstyle="-", color=COL[n]))
    c = -t * UC; a.plot(-c[1], c[0], "o", color="#111", ms=6); a.set_title(head, loc="left", fontsize=12); a.set(aspect="equal", xlim=(-125, 70), ylim=(-122, 100)); a.axis("off")
ax[0].text(-120, -121, "black: ribs, grey: chest skin (cut off at the arm), dot: shoulder joint\nseen from above, front is up, her right is right", fontsize=10, color="#333", va="bottom"); fig.tight_layout(); fig.savefig(sys.argv[3])
