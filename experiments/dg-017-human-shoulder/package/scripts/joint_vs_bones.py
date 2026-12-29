"""dg-017, memo 167f: the model's shoulder joint against the shoulder blade fitted to her (memo 108, wide rule), in the CAD workbench frame (mm: x forward, y up, z right), the frame of Joe's CAD picture.
Usage: joint_vs_bones.py <freyja-ribcage-girdle.obj> <freyja-ribcage-ribs.obj> <out.png>; the bone meshes stay out of git (data/skeleton/ATTRIBUTION.md). Prints the numbers and draws the front view."""
import json
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from paths import ROOT


def load(p):
    V, F, G, g = [], [], [], ""
    for ln in open(p):
        if ln.startswith("v "): V.append([float(x) for x in ln.split()[1:4]])                             # noqa: E701
        elif ln.startswith("o "): g = ln[2:].strip()                                                      # noqa: E701
        elif ln.startswith("f "):
            q = [int(t.split("/")[0]) - 1 for t in ln.split()[1:]]; F += [[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)]; G += [g] * (len(q) - 2)
    return np.array(V), np.array(F), np.array(G)


prm = {p["name"]: p["value"] for p in json.loads((ROOT / "cad/workbench/params.json").read_text())["parameters"]}; at = lambda n: np.array([prm[f"{n}_{k}"] for k in "xyz"])                     # noqa: E731
J, E = at("sjc"), at("ejc"); B = np.array(json.loads((ROOT / "data/skeleton/ribcage_fit.json").read_text())["fits"]["wide"]["landmarks"]["sjc_vs_fitted_humeral_head_right"]["fitted"])
V, F, G = load(sys.argv[1]); blade = V[np.unique(F[G == "right_scapula"])]; tip = blade[blade[:, 2].argmax()]; u = (E - J) / np.linalg.norm(E - J); w = J - B; a = np.arctan2((E - B)[2], -(E - B)[1])
turn = lambda v: np.array([v[0], v[1] * np.cos(a) - v[2] * np.sin(a), v[2] * np.cos(a) + v[1] * np.sin(a)]); low = B + turn(w)                                                              # noqa: E731
print("joint", J.round(1), "bone tip", tip.round(1), "ball centre", B, "| joint outside the tip", round(J[2] - tip[2], 1), "outside the ball centre", round(w[2], 1), "below it", round(-w[1], 1), "| along the arm", round(float(w @ u), 1), "off its line", round(float(np.linalg.norm(w - (w @ u) * u)), 1), "arm tilt", round(float(np.degrees(a)), 1), "| arm lowered about the ball centre: joint at", low.round(1), "| ball centre to elbow", round(float(np.linalg.norm(E - B)), 1))
INK, MUTED, BLUE, ORANGE = "#0b0b0b", "#52514e", "#2a78d6", "#eb6834"; plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 11}); fig, axs = plt.subplots(1, 2, figsize=(11, 6.2), dpi=200)
S, SF, _ = load(ROOT / "cad/workbench/mesh/freyja-body-v3-workbench.obj"); R, RF, _ = load(sys.argv[2])


def draw(ax, V, F, col, z, box=True):
    T = V[F]; T = T[(T[:, :, 2].max(1) > 40) & (T[:, :, 1].max(1) > 1080) & (T[:, :, 1].min(1) < 1480)]; T = T[T[:, :, 0].mean(1).argsort()]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); s = 0.72 + 0.28 * abs(n[:, 0]) / np.maximum(np.linalg.norm(n, axis=1), 1e-9); c = np.clip(np.array(matplotlib.colors.to_rgb(col)) * s[:, None], 0, 1) if box else col
    ax.add_collection(PolyCollection(np.stack([-T[:, :, 2], T[:, :, 1]], -1), facecolors=c, edgecolors=c, linewidths=.3, zorder=z))


for ax, t in zip(axs, ("The pose in your picture, arm tilted", "The same arm lowered about the real ball")):
    if ax is axs[0]: draw(ax, S, SF, "#efe2d6", 1, False)                                                 # noqa: E701
    draw(ax, R, RF, "#dcd8cd", 2); draw(ax, V, F, "#d9a39a", 3); e, j = (E, J) if ax is axs[0] else (B + turn(E - B), low)
    ax.plot([-B[2], -e[2]], [B[1], e[1]], color=MUTED, lw=2, ls=(0, (4, 3)), zorder=4); ax.plot(-B[2], B[1], "o", ms=13, color=BLUE, mec="white", mew=2, zorder=6); ax.plot(-j[2], j[1], "o", ms=11, color="white", mec=INK, mew=2, zorder=5)
    ax.axvline(-B[2], color=BLUE, lw=1, alpha=.6, zorder=4); ax.set_title(t, loc="left", color=INK, fontsize=12); ax.set_xlim(-345, -60); ax.set_ylim(1090, 1450); ax.set_aspect("equal"); ax.axis("off")
    ax.annotate("ball of the joint,\nfrom the bones", (-B[2] - 6, B[1] + 3), (-335, 1405), color=INK, arrowprops={"arrowstyle": "-", "color": MUTED}, zorder=7)
    ax.annotate("the model's joint" + (f"\n{w[2]:.0f} mm out, {-w[1]:.0f} mm down" if ax is axs[0] else f"\n{low[2] - B[2]:.0f} mm out, {B[1] - low[1]:.0f} mm down"), (-j[2] - 6, j[1]), (-335, 1330), color=INK, arrowprops={"arrowstyle": "-", "color": MUTED}, zorder=7)
    ax.text(-e[2] - 8, max(e[1], 1100) + 6, "to the elbow", color=INK, ha="right", fontsize=10)
fig.tight_layout(); fig.savefig(sys.argv[3])
