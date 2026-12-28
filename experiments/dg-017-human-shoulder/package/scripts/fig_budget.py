"""Figure of memo 167e: her right shoulder from the front, the ribs' outline within the arm's width, and the arm's hard core at three states. Usage: fig_budget.py <out.png>"""
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from fall_map import core, dent
from fit import SJC, samp
from sidefall import UC
from scipy.ndimage import map_coordinates
from paths import PKG
C = dict(np.load(PKG / "data/cage.npz")); W = C["wall"].astype(np.float32) / 4; lo, h = C["origin"], float(C["h"]); INK, MUTED, BLUE, ORANGE = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834"
Y, Zz = np.meshgrid(np.arange(-26, 150, 1.5), np.arange(-235, 60, 1.5)); plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11})


def wall(x):
    P = SJC + np.stack([np.full(Y.shape, x), Y, Zz], -1).reshape(-1, 3); return map_coordinates(W, ((P - lo) / h).T, order=1, mode="nearest").reshape(Y.shape)


fig, axs = plt.subplots(1, 3, figsize=(11, 5.4), dpi=200, sharey=True)
for ax, (t, a, title) in zip(axs, ((0, 0, "Standing,\narm straight down"), (30, 0, "Side fall, shoulder 30 mm in,\narm straight down"), (8, 8, "Side fall, shoulder 8 mm in,\narm 8° out"))):
    o = -t * UC; rib = np.min([wall(o[0] + x) for x in np.arange(-20, 21, 5.0)], 0); d = dent(core(a, 0), 0, 0) if t == 0 else max(0.0, 2 - float(samp("wall", SJC + core(a, 0) + o).min()))
    ax.contourf(Y, Zz, rib, levels=[-1e3, 0], colors=["#e7e4dc"]); ax.contour(Y, Zz, rib, levels=[0], colors=[MUTED], linewidths=1.5)
    u = np.array([-np.sin(np.radians(a)), -np.cos(np.radians(a))]); n = np.array([-u[1], u[0]]); c = np.array([o[1], o[2]]); q = np.array([c + 25 * u + 22 * n, c + 230 * u + 22 * n, c + 230 * u - 22 * n, c + 25 * u - 22 * n])
    r = (Y - c[0]) * n[0] + (Zz - c[1]) * n[1]; s = (Y - c[0]) * u[0] + (Zz - c[1]) * u[1]; hit = (abs(r) < 22) & (s > 25) & (s < 230) & (rib < 0)
    ax.fill(*q.T, facecolor=BLUE, alpha=.35, edgecolor=BLUE, lw=1.5); ax.contourf(Y, Zz, hit.astype(float), levels=[.5, 2], colors=[ORANGE]); ax.plot(*c, "o", ms=7, color=INK)
    ax.set_title(title, loc="left", color=INK, fontsize=11.5); ax.text(146, -20, "her ribs" if t == 0 else f"ribs must\ngive {d:.0f} mm", ha="right", color=INK, fontsize=11); ax.set_aspect("equal"); ax.set_xlim(-65, 148); ax.set_ylim(-235, 55); ax.axis("off")
axs[0].text(-60, 5, "shoulder\njoint", color=INK, fontsize=10); axs[0].text(-62, -150, "arm's\nhard\ncore", color=INK, fontsize=10)
fig.tight_layout(rect=(0, 0, 1, .97)); fig.savefig(sys.argv[1])
