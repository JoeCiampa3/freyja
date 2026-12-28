"""Memo 166c's pictures (and memo 166d's, with JOINT_IN_MM and LAYOUT set): the shoulder from above in a side fall, and how far the ribs must give by travel. Reads data/sidefall.json."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from sidefall import IN, HERE, CORE_R, b, c1, c2, dent, drive, core, json, np, s, turn, uc, BODY, U, A2  # noqa: E402,F401  first: import paths
from motion import ROOT  # noqa: E402

ORANGE, BLUE, SKIN, INK, GREY, RED = "#eb6834", "#2a78d6", "#f4e3d6", "#22252a", "#6b7078", "#c62828"
plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY}); OUT = ROOT / "docs/memos/memo166-assets"
x, y = np.meshgrid(np.arange(-75, 125, 1.0), np.arange(-62, 175, 1.0)); Z = np.arange(-72, 48, 4.0)


def silhouette(f):
    return np.logical_or.reduce([f(np.column_stack([x.ravel(), y.ravel(), np.full(x.size, z)])) for z in Z]).reshape(x.shape)


def level(z):
    X = np.column_stack([x.ravel(), y.ravel(), np.full(x.size, z)]); w = s.wall(s.sjc + X).reshape(x.shape); k = np.maximum(s.sd_thorax(s.sjc + X), s.sd_arm(s.sjc + X)); return w, np.where(np.isfinite(k), k, -9).reshape(x.shape)


TAG = f"-in{IN:g}" if IN else ""; f, ax = plt.subplots(1, 3, figsize=(15, 5.6)); z0 = -40.0; w, skin = level(z0)
for a, (t, deg, name, sub) in zip(ax, ((0, 0, "Standing", f"ribs set in {dent(BODY, 0):.0f} mm"), (45, 0, "Pushed in 45 mm, straight", f"ribs would have to give {dent(BODY, 45):.0f} mm"), (45, 28, "Pushed in 45 mm, turning 28°", f"still {dent(BODY, 0):.0f} mm"))):
    put = lambda which: silhouette(lambda X: which((X + t * uc) @ turn(deg), 0.0))      # noqa: E731,B023
    a.contourf(-y, x, skin, levels=[0, 1e3], colors=[SKIN]); a.contour(-y, x, skin, levels=[0], colors=["#b08a6d"], linewidths=1.5)
    a.contourf(-y, x, w, levels=[-1e3, 0], colors=["#dfe3e8"]); D = put(drive); a.contourf(-y, x, D, levels=[.5, 2], colors=[BLUE], alpha=.55); a.contour(-y, x, D, levels=[.5], colors=[BLUE], linewidths=1.5)
    n = np.logical_or.reduce([(lambda X: (s.wall(s.sjc + X) < 0) & drive((X + t * uc) @ turn(deg), 0.0))(np.column_stack([x.ravel(), y.ravel(), np.full(x.size, z)])) for z in Z]).reshape(x.shape)
    a.contourf(-y, x, n, levels=[.5, 2], colors=[ORANGE], alpha=.95); a.contour(-y, x, w, levels=[0], colors=[INK], linewidths=2.2); j = -t * uc; a.plot(-j[1], j[0], "o", color=INK, ms=7)
    a.set_aspect("equal"); a.axis("off"); a.set_xlim(-172, 60); a.set_ylim(-72, 122); a.set_title(f"{name}\n{sub}", fontsize=14, weight="bold")
    a.text(-150, -30, "inside\nthe ribs", color=GREY, ha="center"); a.annotate("", (12, -58), (52, -58), arrowprops=dict(arrowstyle="-|>", color=RED, lw=3)) if t else None
ax[0].annotate("shoulder joint", (0, 0), (-20, -66), arrowprops=dict(arrowstyle="-", color=INK)); ax[0].text(-12, 74, "pitch wheel\nand bearings", color=INK, ha="left"); ax[1].text(32, -70, "the fall", color=RED, ha="center"); ax[0].text(58, 112, "front", color=GREY, ha="right"); ax[0].text(58, -70, "back", color=GREY, ha="right")
f.text(.5, .02, "Her right shoulder from above. Blue: the drive, seen through. Orange: where it is inside the ribs. Black line: the ribs, 40 mm below the joint. Skin drawn as it stands, not squashed by the fall.", ha="center", color=GREY); f.tight_layout(rect=(0, .05, 1, 1)); f.savefig(OUT / f"side-fall-from-above{TAG}.png", dpi=110)
if IN:
    raise SystemExit

r = json.loads((HERE / "data/sidefall.json").read_text()); t = r["travel_mm"]; f, a = plt.subplots(figsize=(10, 5.6))
up = np.maximum.accumulate  # the ribs do not spring back
for v, c, lab, dy in ((r["dent_mm"]["0"], ORANGE, "new drive, pushed straight in", 0), (r["arm_core_hanging_mm"], GREY, "the hanging arm itself,\ntoday's design too", -1), (r["dent_mm"]["28"], BLUE, "new drive, turning as it goes in", 1.5), (r["today_ball_only_mm"], INK, "today's joint alone", -1)):
    a.plot(t, up(v), color=c, lw=2.4); a.text(61, v[-1] + dy, lab, va="center", color=INK)
for k, n in ((29, "force limit 40 kN"), (45, "room today's\nribs leave"), (57, "force limit 20 kN\n(today's plan)")):
    a.axvline(k, color="#c9ced6", lw=1, zorder=0); a.text(k, 41.5, n, ha="center", va="top", color=GREY, fontsize=10, bbox=dict(fc="white", ec="none", pad=1))
a.set_xlim(0, 60); a.set_ylim(0, 42); a.set_xlabel("how far the shoulder is pushed in (mm)"); a.set_ylabel("how far the ribs must give (mm)"); [a.spines[q].set_visible(False) for q in ("top", "right")]; f.tight_layout(); f.subplots_adjust(right=.72); f.savefig(OUT / "side-fall-ribs.png", dpi=120)
