"""Memo 156 figure: the two small pitch motors behind the shoulder, the dent they need, the roll motor inside the ribs. Writes docs/memos/memo156-assets/shoulder-pitch.png."""
import json
import sys

import numpy as np

from places import HERE, ROOT, Room, SIZES, lay
from scipy.spatial import ConvexHull

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

PITCH, ROLL, FALL, RIB, BALL, SPINE, DENT = "#d1800b", "#2a7f62", "#7a3fa0", "#b0402c", "#1f6fb2", "#6b7280", "#f3c623"


def main(case="fixed-SS-60-2"):
    room = Room()
    s, G = room.s, room.G
    mot = json.loads((HERE / f"data/places/{case}.json").read_text())
    roll = json.loads((HERE / "data/roll_inside.json").read_text())["places"][0]
    fig, axs = plt.subplots(1, 2, figsize=(15, 8.6))
    ey, ex, ez = np.array([0, -1.0, 0]), np.array([1.0, 0, 0]), np.array([0, 0, 1.0])
    for ax, name, e2, o, r2, yl in ((axs[0], "Seen from behind her right shoulder, straight on", ez, np.array([-20.0, 0, 0]), (-215, 15), "up (mm)"),
                                    (axs[1], "Seen from above, cut at the lower motor", ex, np.array([0, 0, -118.0]), (-95, 135), "forward (mm)")):
        a, b = np.meshgrid(np.arange(0, 240, 1.0), np.arange(*r2, 1.0))
        P = o + a.ravel()[:, None] * ey + b.ravel()[:, None] * e2
        skin = np.maximum(s.sd_thorax(P), s.sd_arm(P)).reshape(a.shape)
        wall = s.wall(P).reshape(a.shape)
        spine = np.min([f(P) for f, _ in s.spine], axis=0).reshape(a.shape)
        dent = np.full(len(P), 1e3)
        for R, t in room.moves(60.0):
            dent = np.minimum(dent, np.linalg.norm((P - t) @ R - s.sjc, axis=1) - s.R_B - s.rib_gap)
        for m in mot["best"]["motors"]:
            od, L = SIZES[m["unit"]]
            dent = np.minimum(dent, lay.cyl_sd(P, np.array(m["centre"]), np.array(m["axis"]), od / 2 + 3, L + 6) - s.rib_gap)
        dent = dent.reshape(a.shape)
        ax.contourf(a, b, np.where(skin > 0, 1.0, np.nan), levels=[0.5, 1.5], colors=["#f1e4d6"])
        ax.contourf(a, b, np.where((wall < 0) & (skin > 0), 1.0, np.nan), levels=[0.5, 1.5], colors=["#f7dcd5"])
        ax.contourf(a, b, np.where((wall < 0) & (skin > 0) & (dent < 0), 1.0, np.nan), levels=[0.5, 1.5], colors=[DENT], alpha=0.75)
        ax.contourf(a, b, np.where((spine < 0) & (skin > 0), 1.0, np.nan), levels=[0.5, 1.5], colors=[SPINE], alpha=0.45)
        ax.contour(a, b, skin, levels=[0], colors="k", linewidths=1.6)
        ax.contour(a, b, wall, levels=[0], colors=RIB, linewidths=2)

        def uv(X, e2=e2, o=o):
            X = np.atleast_2d(X) - o
            return np.column_stack([X @ ey, X @ e2])

        def body(c, w, od, L, col, txt, dy=0):
            q = uv(s.cylinder_points(np.array(c), np.array(w), od / 2, L, step=3.0))
            ax.add_patch(Polygon(q[ConvexHull(q).vertices], closed=True, facecolor=col, alpha=0.5, edgecolor=col, lw=2, zorder=3))
            ax.plot(*np.vstack([uv(c), uv(s.sjc)]).T, "--", color=col, lw=2, zorder=4)
            x, y = uv(c)[0]
            ax.text(x, y + dy, txt, ha="center", va="center", fontsize=11, weight="bold", zorder=6)
        for i, m in enumerate(mot["best"]["motors"]):
            up = m["centre"][2] > -80
            body(m["centre"], m["axis"], *SIZES[m["unit"]], PITCH, "pitch, upper" if up else "pitch, lower", (0 if ax is axs[0] else (-9 if up else 9)))
        body(roll["centre"], roll["axis"], *SIZES["B"], ROLL, "roll")
        th = np.linspace(0, 2 * np.pi, 100)
        x, y = uv(s.sjc)[0]
        ax.plot(x + s.R_B * np.cos(th), y + s.R_B * np.sin(th), "--", color=BALL, lw=2, zorder=5)
        ax.plot(x, y, "o", color=BALL, zorder=6)
        p0 = s.sjc - s.R_B * s.uc
        ax.annotate("", uv(p0 - 60 * s.uc)[0], uv(p0)[0], arrowprops=dict(arrowstyle="-|>", color=FALL, lw=3.5), zorder=7)
        ax.set(aspect="equal", xlim=(0, 240), ylim=r2, xlabel="from her midline to her right (mm)", ylabel=yl)
        ax.set_title(name, fontsize=13)
        ax.grid(alpha=0.2)
    h = [plt.Rectangle((0, 0), 1, 1, facecolor=c, alpha=al, label=t) for c, al, t in ((PITCH, .5, "the two 69 mm pitch motors, outside the ribs"), (ROLL, .5, "the 87 mm roll motor, inside the ribs"), (DENT, .75, "the dent: rib room given up"),
         ("#f7dcd5", 1, "inside the ribs"), (SPINE, .45, "room kept for the spine"))]
    h += [plt.Line2D([], [], color=RIB, lw=2, label="ribs today"), plt.Line2D([], [], color=BALL, lw=2, ls="--", label="shoulder joint"), plt.Line2D([], [], color=FALL, lw=3.5, label="60 mm of side-fall travel, kept clear"),
          plt.Line2D([], [], color="k", lw=1.6, ls="--", label="straight line from each motor to the joint")]
    fig.legend(handles=h, loc="lower center", ncol=3, fontsize=11.5, frameon=False)
    fig.tight_layout(rect=(0, 0.12, 1, 1))
    out = ROOT / "docs/memos/memo156-assets/shoulder-pitch.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=120)


if __name__ == "__main__":
    main(*sys.argv[1:])
