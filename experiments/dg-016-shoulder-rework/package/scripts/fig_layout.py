"""dg-016 figure: where the two shoulder motors can go, three cases side by side, each from the front (top row) and from above (bottom row).

Column 1: inside the ribs, the nearest places that fit today, with each cable path to the joint (the lead layout).
Column 2: in the pocket outside the ribs with today's ribs (Joe's idea 1, with the roll motor beside it).
Column 3: the same with the ribcage wall cut back 30 mm.

Reads package/data/layout.json (layout.py). Writes package/figures/layout.png. The slices are those of fig_sections.py; motors, pulleys and
cables are drawn in projection onto each slice, so a part can appear to cross a line it passes in front of or behind.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from fig_sections import plane_grid  # noqa: E402
from geom import Shoulder  # noqa: E402

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Polygon  # noqa: E402

OUT = HERE.parent / "figures" / "layout.png"
DATA = HERE.parent / "data" / "layout.json"
CLOSURES = HERE.parent / "data" / "closures.json"
SMALL = {"id": "cubemars-ake60-8-kv80", "od": 69.0, "L": 25.0}
C_PITCH, C_ROLL, C_FALL, C_RIB, C_BALL, C_BAD = "#d1800b", "#2a7f62", "#7a3fa0", "#b0402c", "#1f6fb2", "#c0392b"


def hull_patch(ax, pts2, **kw):
    h = ConvexHull(pts2)
    ax.add_patch(Polygon(pts2[h.vertices], closed=True, **kw))


def backdrop(ax, s, o, e1, e2, r1, r2, relief=0.0):
    a, b, P, shp = plane_grid(o, e1, e2, r1, r2)
    skin = np.maximum(s.sd_thorax(P), s.sd_arm(P)).reshape(shp)
    wall = s.wall(P).reshape(shp)
    ball = s.ball(P).reshape(shp)
    ax.contourf(a, b, np.where(skin > 0, 1.0, np.nan), levels=[0.5, 1.5], colors=["#f1e4d6"])
    ax.contourf(a, b, np.where((wall < -relief) & (skin > 0), 1.0, np.nan), levels=[0.5, 1.5], colors=["#f7dcd5"])
    ax.contour(a, b, skin, levels=[0], colors="k", linewidths=1.6)
    if relief:
        ax.contour(a, b, wall, levels=[0], colors=C_RIB, linewidths=1.0, linestyles=":")
    ax.contour(a, b, wall + relief, levels=[0], colors=C_RIB, linewidths=2.0)
    ax.contour(a, b, ball, levels=[0], colors=C_BALL, linewidths=1.5, linestyles="--")
    ax.set_aspect("equal")
    ax.set_xlim(*r1)
    ax.set_ylim(*r2)
    ax.grid(alpha=0.2)


def motor(ax, uv, s, c, w, od, L, margin, col, label):
    ok = margin >= 0
    hull_patch(ax, uv(s.cylinder_points(c, w, od / 2, L, step=3.0)), facecolor=col if ok else C_BAD, alpha=0.55 if ok else 0.4, edgecolor=col if ok else C_BAD, lw=1.5,
               hatch=None if ok else "//")
    ax.annotate(f"{label}\n{margin:+.1f} mm", uv(c)[0], ha="center", va="center", fontsize=9.5, weight="bold")


def main():
    d = json.loads(DATA.read_text())
    s = Shoulder()
    ex, ey, ez = np.eye(3)
    od, L = d["unit_od_mm"], d["unit_length_mm"]
    lead, lay = d["inside"], d["inside"]["layout"]
    views = [("from the front", s.sjc * [1, 0, 0], -ey, ez, "to her right (mm)", "up (mm)", (-205, 15)),
             ("from above", s.sjc * [0, 0, 1], -ey, ex, "to her right (mm)", "forward (mm)", (-100, 120))]
    r1 = (20, 255)
    cases = []
    c_p, w_p, c_r, w_r, idler = (np.array(lay[k], float) for k in ("pitch_centre_mm", "pitch_axis", "roll_centre_mm", "roll_axis", "pole_mm"))
    used = lead["pitch"]
    cases.append(dict(title="1. Inside the ribs: both fit today, on her own side\n(pitch motor %.0f mm and roll motor %.0f mm from the joint;\nlines are lines of sight, the cable routes are not designed)" % (used["from_sjc_mm"], lead["roll"]["from_sjc_mm"]),
                      relief=0.0, pitch=(c_p, w_p, used["margin_mm"]), roll=(c_r, w_r, lead["roll"]["margin_mm"]), paths=True, fall=lead["fall"]["ball_travel_mm"] or 0.0))
    for key, head in (("0", "2. In the pocket, today's ribs: does not fit"), ("30", "3. In the pocket, ribs cut back 30 mm:\npitch fits, roll does not")):
        row = d["pocket"][key]
        pa, ra = row["pitch_any_axis"], row["roll_after_pitch"]
        cases.append(dict(title=head + "\n(side-fall travel left for the joint: %.0f mm of today's 45)" % (row["fall"]["chest_fixed_pitch_motor_mm"] or 0.0), relief=float(key),
                          pitch=(np.array(pa["centre_mm"], float), np.array(pa["axis_vector"], float), pa["margin_mm"]),
                          roll=(np.array(ra["centre_mm"], float), np.array(ra["axis_vector"], float), ra["margin_mm"]), paths=False, fall=row["fall"]["chest_fixed_pitch_motor_mm"] or 0.0))
    clos = json.loads(CLOSURES.read_text())["outside_the_ribs"][SMALL["id"]]["15"]["clear_of_the_fall_reservation"]
    cases[2] = dict(title="3. Behind the shoulder, beside the fall path: a smaller motor (69 mm)\nfits only with the ribs moved in 15 mm (today %.1f mm short);\nthe joint keeps its full side-fall travel" % -json.loads(CLOSURES.read_text())["outside_the_ribs"][SMALL["id"]]["0"]["clear_of_the_fall_reservation"]["margin_mm"],
                    relief=15.0, pitch=(np.array(clos["centre_mm"], float), np.array(clos["axis_vector"], float), clos["margin_mm"]), roll=None, paths=False, fall=clos["fall_travel_mm"] or 80.0,
                    size=(SMALL["od"], SMALL["L"]), label="one motor", sight=True)
    fig, axs = plt.subplots(2, 3, figsize=(21, 13.5))
    for j, case in enumerate(cases):
        for i, (name, o, e1, e2, xl, yl, r2) in enumerate(views):
            ax = axs[i, j]
            backdrop(ax, s, o, e1, e2, r1, r2, case["relief"])

            def uv(p, o=o, e1=e1, e2=e2):
                p = np.atleast_2d(p)
                return np.column_stack([(p - o) @ e1, (p - o) @ e2])
            if case["paths"]:
                ax.plot(*uv(np.array([case["pitch"][0], s.sjc])).T, "--", color=C_PITCH, lw=2.5, zorder=3)
                ax.plot(*uv(np.array([case["roll"][0], idler])).T, "--", color=C_ROLL, lw=2.5, zorder=3)
                ax.plot(*uv(np.array([idler, s.sjc])).T, ":", color=C_ROLL, lw=2.5, zorder=3)
                ax.plot(*uv(idler).T, "s", color=C_ROLL, ms=8, zorder=4)
                hull_patch(ax, uv(s.cylinder_points(s.sjc, s.u1, d["constants"]["BALL_RING"]["pitch_ring_radius_mm"], 5.0, step=2.0)), facecolor="none", edgecolor=C_PITCH, lw=2)
            if case.get("sight"):
                ax.plot(*uv(np.array([case["pitch"][0], s.sjc])).T, "--", color=C_PITCH, lw=2.5, zorder=3)
            motor(ax, uv, s, *case["pitch"][:2], *case.get("size", (od, L)), case["pitch"][2], C_PITCH, case.get("label", "pitch"))
            if case["roll"] is not None:
                motor(ax, uv, s, *case["roll"][:2], od, L, case["roll"][2], C_ROLL, "roll")
            ax.plot(*uv(s.sjc).T, "o", color=C_BALL, ms=6, zorder=5)
            p0 = s.sjc - s.R_B * s.uc
            if case["fall"] > 0.5:
                ax.annotate("", uv(p0 - case["fall"] * s.uc)[0], uv(p0)[0], arrowprops=dict(arrowstyle="-|>", color=C_FALL, lw=3), zorder=6)
            else:
                ax.plot(*uv(p0).T, "x", color=C_FALL, ms=12, mew=3, zorder=6)
            if i == 1:
                ax.set_xlabel(xl)
            ax.set_ylabel(yl)
            if i == 0:
                ax.set_title(case["title"], fontsize=12)
            ax.text(0.98, 0.03, name, transform=ax.transAxes, va="bottom", ha="right", fontsize=11, style="italic")
    handles = [plt.Line2D([], [], color="k", lw=1.6, label="skin"), plt.Line2D([], [], color=C_RIB, lw=2, label="ribcage wall (pink: inside the ribs; dotted: today's wall)"),
               plt.Line2D([], [], color=C_BALL, lw=1.5, ls="--", label="joint ball (kept clear for every arm pose)"),
               plt.Line2D([], [], color=C_PITCH, lw=3, label="pitch: motor, line of sight to the joint (dashed), ring inside the joint ball"),
               plt.Line2D([], [], color=C_ROLL, lw=3, label="roll: motor, line of sight to the ball (dashed), then along the pitch axis inside the ball (dotted, not designed)"),
               plt.Line2D([], [], color=C_FALL, lw=3, label="side-fall travel left for the joint (arrow; a cross means none)"),
               plt.Rectangle((0, 0), 1, 1, facecolor=C_BAD, alpha=0.4, hatch="//", edgecolor=C_BAD, label="motor that does not fit (number: how far into a limit)")]
    fig.legend(handles=handles, loc="lower center", ncol=3, fontsize=11, frameon=False)
    fig.suptitle("Right shoulder. Pictures 1 and 2: the 87 mm, 570 g motor for both axes. Picture 3: the 69 mm, 260 g motor. Numbers on a motor: room to spare with its mounts (+) or how far it is into a limit (-).\n"
                 "Top row from the front, bottom row from above. Parts are drawn in projection onto each slice.", fontsize=13)
    fig.tight_layout(rect=(0, 0.06, 1, 0.94))
    OUT.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT, dpi=100)
    print("wrote", OUT.name)


if __name__ == "__main__":
    main()
