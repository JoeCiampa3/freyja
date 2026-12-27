"""Memo 164, picture 1: both joints cut open at real size. Writes docs/memos/memo164-assets/inside.png"""
import json
import math

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Circle, Polygon, Rectangle  # noqa: E402

from frame import HERE, ROOT  # noqa: E402

PITCH, ROLL, ROPE, BAD, BALL, ARM, MOTOR, INK = "#d1800b", "#2a7f62", "#1c4f9c", "#c62828", "#1f6fb2", "#d9b99b", "#2a7f62", "#222222"
R = 28.94
C = json.loads((HERE / "data/cables.json").read_text())
st = next(x for x in C["stack"] if x["roll_wheel_radius_mm"] == 23.0 and x["rope_mm"] == 1.5 and x["rope_lean_limit_deg"] == 20.0)
fig, axs = plt.subplots(1, 2, figsize=(15.5, 10))


def base(ax, title):
    ax.add_patch(Circle((0, 0), R, fc="#eaf2fa", ec=BALL, lw=2.5, zorder=1))
    ax.axvline(0, color="#888", lw=1, ls="-.", zorder=1)
    ax.set_aspect("equal"); ax.axis("off"); ax.set_title(title, fontsize=15, weight="bold", loc="left")


def note(ax, txt, xy, at, col=INK, ha="left"):
    ax.annotate(txt, xy, at, fontsize=12, color=col, ha=ha, va="center", zorder=20, arrowprops=dict(arrowstyle="-", color=col, lw=1.2))


# --- hollow joint: the plane the arm swings in. Pitch axis upright, lower end down
ax = axs[0]
base(ax, "A. Hollow joint")
a = math.radians(46.0)                                              # the hanging arm, from the axis's lower end
d, n = np.array([math.sin(a), -math.cos(a)]), np.array([math.cos(a), math.sin(a)])
ax.add_patch(Polygon([d * R - 22 * n, d * 88 - 22 * n, d * 88 + 22 * n, d * R + 22 * n], fc=ARM, ec="#8d6e53", lw=1.5, alpha=.6, zorder=2))
ax.text(*(d * 66 + n * 3), "arm,\nhanging\n(44 mm core)", ha="center", va="center", fontsize=12, zorder=21)
ax.add_patch(Rectangle((-24, 4), 48, 12, fc=PITCH, ec=PITCH, alpha=.55, lw=2, zorder=4))
ax.add_patch(Circle((0, 0), 24, fc=ROLL, ec=ROLL, alpha=.38, lw=2, zorder=3))
xs = np.linspace(-24, 24, 200); top = np.minimum(16, np.sqrt(np.maximum(0, 24 ** 2 - xs ** 2)))
ax.fill_between(xs, 4, np.maximum(4, top), where=top > 4, fc="none", ec=BAD, hatch="////", lw=0, zorder=6)
h, rho, gap = st["turn_onto_wheel_mm"], st["idler_radius_mm"], 4.0
L = st["twist_length_mm"]
for sg in (1, -1):
    c = np.array([sg * (gap / 2 + rho), -h])
    ax.add_patch(Circle(c, rho, fc="white", ec=ROPE, lw=2, zorder=7))
    best = min(np.radians(np.arange(20, 91, .5)), key=lambda p: abs((gap / 2 + rho * (1 - math.cos(p))) * math.cos(p) + (h - rho * math.sin(p)) * math.sin(p) - 23.0))
    th = np.linspace(0, best, 30)
    ax.plot(c[0] - sg * rho * np.cos(th), c[1] + rho * np.sin(th), color=ROPE, lw=2.6, zorder=8)
    e = np.array([c[0] - sg * rho * math.cos(best), c[1] + rho * math.sin(best)]); w = 23 * np.array([sg * math.cos(best), -math.sin(best)])
    ax.plot([e[0], w[0]], [e[1], w[1]], color=ROPE, lw=2.6, zorder=8)
    z = np.linspace(-h, -h - L, 40); ax.plot(sg * gap / 2 * np.cos(np.radians(232.6) * (z + h) / L), z, color=ROPE, lw=2.2, zorder=8)
c = np.array([-gap / 2 - rho, -h - L])
ax.add_patch(Circle(c, rho, fc="white", ec=ROPE, lw=2, zorder=7)); th = np.linspace(0, -math.pi / 2, 30)
ax.plot(c[0] + rho * np.cos(th), c[1] + rho * np.sin(th), color=ROPE, lw=2.6, zorder=8); ax.plot([c[0], -46], [c[1] - rho] * 2, color=ROPE, lw=2.6, zorder=8)
note(ax, "pitch wheel, 48 mm", (-20, 13), (-78, 24), PITCH)
note(ax, "roll wheel, 48 mm", (-20, -9), (-78, -4), ROLL)
note(ax, "they collide", (5, 10), (30, 37), BAD)
note(ax, "joint today,\n58 mm across", (-R * .72, R * .7), (-78, 42), BALL)
note(ax, "two small wheels turn\nthe ropes onto roll", (-15, -h), (-78, -25), ROPE)
note(ax, "ropes twist here,\n233° in all", (-2, -h - L / 2), (-78, -40), ROPE)
note(ax, "to the roll motor", (-42, -h - L - rho), (-78, -60), ROPE)
ax.annotate("", (-31, 0), (-31, -st["needed_mm"]), arrowprops=dict(arrowstyle="<->", color=BAD, lw=2), zorder=20)
ax.text(-33, -13, f"needs {st['needed_mm']:.0f} mm\nhas {R:.0f}", color=BAD, fontsize=12, weight="bold", ha="right", va="center", zorder=20, bbox=dict(fc="white", ec="none", pad=1))
ax.set_xlim(-80, 72); ax.set_ylim(-86, 52)

# --- double joint: the plane through both motor axes
ax = axs[1]
base(ax, "B. Double joint")
ax.add_patch(Rectangle((-24, 4), 48, 12, fc=PITCH, ec=PITCH, alpha=.55, lw=2, zorder=4))
ax.add_patch(Rectangle((-22, -R), 44, 2 * R, fc=ARM, ec="none", alpha=.0))
x0, s0 = -41.0, 52.0
ax.add_patch(Rectangle((x0 - 16, s0 - 43.5), 32, 87, fc=MOTOR, ec=MOTOR, alpha=.5, lw=2, zorder=5))
ax.text(x0, s0 + 8, "roll motor\n87 x 32 mm\n(rides along)", ha="center", va="center", fontsize=12, weight="bold", rotation=90, zorder=9)
wx = x0 + 16 + 6
ax.add_patch(Rectangle((wx - 6, s0 - 7.5), 12, 15, fc="white", ec=ROPE, lw=2, zorder=7))
ax.add_patch(Rectangle((wx - 6, -24), 12, 48, fc=ROLL, ec=ROLL, alpha=.4, lw=2, zorder=5))
for sg in (1, -1):
    ax.plot([wx, wx], [s0, 23], color=ROPE, lw=2.4, zorder=8)
ax.add_patch(Rectangle((-24, 4), 24 + wx + 6, 12, fc="none", ec=BAD, hatch="////", lw=0, zorder=9))
ax.axhline(0, xmin=.1, xmax=.85, color="#888", lw=1, ls="-.", zorder=1)
note(ax, "drum on the motor, 15 mm", (wx, s0), (4, 66), ROPE)
note(ax, "roll wheel, 48 mm", (wx + 2, -14), (-78, -30), ROLL)
note(ax, "pitch wheel, 48 mm", (20, 10), (32, 26), PITCH)
note(ax, "they collide here too", (-20, 10), (4, 48), BAD)
note(ax, "joint today,\n58 mm across", (R * .8, -R * .6), (34, -28), BALL)
note(ax, "roll and pitch still cross at the\nmiddle of the joint", (0, 0), (-34, -52), INK)
ax.annotate("", (0, s0 - 43.5 + 87), (0, R), arrowprops=dict(arrowstyle="-", color="none"))
ax.set_xlim(-80, 72); ax.set_ylim(-62, 104)
fig.text(.5, .015, "Drawn to scale, right shoulder, pitch axis upright. Wheels are 3:1 on 15 mm drums with 1.5 mm rope. Bearings and housings are left out: they would need room on top of this.", ha="center", fontsize=12, color="#444")
fig.tight_layout(rect=(0, .035, 1, 1))
out = ROOT / "docs/memos/memo164-assets/inside.png"; out.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(out, dpi=110)
