"""dg-016 figure 1: what room the right shoulder really has. Sections of the room field (geom.Shoulder.margin, bound T: parts fixed to the chest),
with the skin, the ribcage wall, the joint ball, the collarbone line and the pitch axis u1.

Writes package/figures/sections.png and package/data/sections.json (the numbers printed on the figure).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from geom import Shoulder  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

OUT = HERE.parent / "figures" / "sections.png"
DATA = HERE.parent / "data" / "sections.json"
H = 2.0


def plane_grid(origin, e1, e2, r1, r2):
    a = np.arange(r1[0], r1[1] + 1e-9, H)
    b = np.arange(r2[0], r2[1] + 1e-9, H)
    A, B = np.meshgrid(a, b, indexing="xy")
    P = origin + A[..., None] * e1 + B[..., None] * e2
    return a, b, P.reshape(-1, 3), A.shape


def main():
    s = Shoulder()
    ex, ey, ez = np.eye(3)
    mid = (s.sjc + s.pivot) / 2
    # the collarbone plane: contains the collarbone line and is as vertical as it can be
    n = np.cross(s.uc, ez)
    n /= np.linalg.norm(n)
    v_up = np.cross(n, s.uc)
    views = [
        ("From the front: slice through the shoulder joint centre", s.sjc * [1, 0, 0], -ey, ez, (0, 260), (-240, 60), "to her right (mm)", "up (mm)"),
        ("From above: slice at the height of the joint centre", s.sjc * [0, 0, 1], -ey, ex, (0, 260), (-120, 140), "to her right (mm)", "forward (mm)"),
        ("Along the collarbone: slice containing the collarbone line", s.pivot, s.uc, v_up, (-30, 230), (-200, 80), "along collarbone from sternum (mm)", "up (mm)"),
    ]
    fig, axs = plt.subplots(1, 3, figsize=(21, 7.2))
    out = {}
    for ax, (title, o, e1, e2, r1, r2, xl, yl) in zip(axs, views):
        a, b, P, shp = plane_grid(o, e1, e2, r1, r2)
        room_T = s.margin(P, "T").reshape(shp)
        skin = np.maximum(s.sd_thorax(P), s.sd_arm(P)).reshape(shp)
        thor = s.sd_thorax(P).reshape(shp)
        wall = s.wall(P).reshape(shp)
        spine = s.spine_sd(P).reshape(shp)
        ball = s.ball(P).reshape(shp)
        ax.contourf(a, b, np.where(np.isfinite(skin), 1.0, np.nan), levels=[0.5, 1.5], colors=["#f3ece4"])
        ax.contourf(a, b, np.where(skin > 0, 1.0, np.nan), levels=[0.5, 1.5], colors=["#ead9c8"])
        cs = ax.contourf(a, b, np.where(room_T >= 0, room_T, np.nan), levels=[0, 5, 10, 15, 20, 25, 30, 40, 60], cmap="YlGn")
        ax.contour(a, b, skin, levels=[0], colors="k", linewidths=1.6)
        ax.contour(a, b, np.where(np.isfinite(thor), thor, -50), levels=[0], colors="k", linewidths=0.6, linestyles=":")
        ax.contour(a, b, wall, levels=[0], colors="#b0402c", linewidths=2.0)
        ax.contour(a, b, spine, levels=[0], colors="#5b5b9a", linewidths=1.2)
        ax.contour(a, b, ball, levels=[0], colors="#1f6fb2", linewidths=1.5, linestyles="--")

        def uv(p):
            return float((p - o) @ e1), float((p - o) @ e2)
        for p, name, col in ((s.sjc, "joint centre", "#1f6fb2"), (s.pivot, "sternal pivot", "#444")):
            if abs(float((p - o) @ np.cross(e1, e2))) < 12:
                ax.plot(*uv(p), "o", color=col, ms=7)
                ax.annotate(name, uv(p), textcoords="offset points", xytext=(6, 8), fontsize=10, color=col)
        ax.plot(*zip(uv(s.pivot), uv(s.sjc)), "-", color="#444", lw=1.5, label="collarbone line (projected)")
        ax.plot(*zip(uv(s.sjc - 90 * s.u1), uv(s.sjc + 60 * s.u1)), "-", color="#d1800b", lw=1.5, label="pitch axis (projected)")
        ax.set_title(title, fontsize=12)
        ax.set_xlabel(xl)
        ax.set_ylabel(yl)
        ax.set_aspect("equal")
        ax.grid(alpha=0.25)
        out[title] = {"room_area_cm2_margin_ge_0": float((room_T >= 0).sum() * H * H / 100), "largest_margin_mm": float(np.nanmax(room_T))}
    axs[0].legend(loc="lower left", fontsize=9)
    cb = fig.colorbar(cs, ax=axs, shrink=0.75, pad=0.01)
    cb.set_label("room for a chest-fixed part: distance to the nearest limit (mm)\n(5 mm under the skin, 2 mm off the ribs)")
    fig.suptitle("Right shoulder today: skin (black), ribcage wall (red), spine column (purple), joint ball that clears every arm pose (blue dashes)", fontsize=13)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=110, bbox_inches="tight")
    DATA.parent.mkdir(parents=True, exist_ok=True)
    DATA.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
