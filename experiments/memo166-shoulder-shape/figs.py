"""Memo 166: put the pictures together. Needs render.py's rows in the scratch folder. Writes docs/memos/memo166-assets/."""
import json

import matplotlib
import numpy as np
from PIL import Image

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from motion import AX, HERE, ROOT, layout, POSES  # noqa: E402
from render_out import OUT  # noqa: E402

A = ROOT / "docs/memos/memo166-assets"; A.mkdir(parents=True, exist_ok=True); INK, GREY = "#22252a", "#6b7078"
plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": "#c9ccd1"})
im = lambda n: np.asarray(Image.open(OUT / f"{n}.png"))                                 # noqa: E731
M = json.loads((HERE / "data/motion.json").read_text())


def sheet(rows, cols, name, tag, size, path, foot, sub=None):
    f, ax = plt.subplots(len(rows), len(cols), figsize=size, squeeze=False)
    for i, (r, k) in enumerate(rows):
        for j, c in enumerate(cols):
            a = ax[i, j]; a.imshow(im(f"{name}-{k}-{j}")); a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]
            if i == 0:
                a.set_title(c, fontsize=14, weight="bold")
            if j == 0:
                a.set_ylabel(r, fontsize=14, weight="bold")
            if sub:
                a.text(.02, .03, sub(k, j), transform=a.transAxes, fontsize=11, bbox=dict(fc="white", ec="none", alpha=.85, pad=3))
    f.text(.5, .008, foot, ha="center", fontsize=12); f.tight_layout(rect=(0, .03, 1, 1), h_pad=.4, w_pad=.4); f.savefig(A / path, dpi=125, pil_kwargs={"quality": 88}); plt.close(f)


def motion():
    names = ["reaching forward", "hand to face", "out to the side", "overhead"]; L = layout(HERE / "data/mech-7-1-0.json")

    def sub(k, j):
        if k == "human":
            return "where a human's arm would be"
        g, s = ((np.linalg.norm(M["today"][t][names[j]]) if k == "today" else L[t][names[j]]) for t in ("group", "subject"))
        return f"{min(g, s):.0f} to {max(g, s):.0f} mm off"
    sheet([("Human", "human"), ("Freyja today", "today"), ("Axes moved in and up", "layout")], ["Reaching forward", "Hand to face", "Arm out to the side", "Overhead"], "motion", None, (17, 14.3), "poses.jpg",
          "Blue: a human's shoulder and elbow (12-person average). Orange: hers. The two numbers use two sets of human data. Creases at the raised shoulder come from the drawing, not the joint.", sub)


def thick():
    sheet([("Today", "0"), ("+5 mm", "5"), ("+10 mm", "10"), ("+15 mm", "15")], ["Front", "Side", "Back"], "thick", None, (14, 16.2), "thicker-shoulders.jpg", "Her sculpt with the arms lowered, then both shoulders thickened all round the joint, fading out along the arm, chest and neck.")


def wearing():
    sheet([("As the videos\ndraw her", "videos"), ("Same, over\ntoday's joint", "videos-ball"), ("Same, over the\nlayout found", "videos-layout"), ("The sculpt, arms\nlowered", "fit"), ("Sculpt, over the\nlayout found", "fit-layout")],
          ["Front", "Three-quarter", "Side", "Back"], "wear", None, (15, 19), "over-the-drive.jpg", "Skin pushed out only where a part would show through, with 5 mm to cover it. Arms hanging. Motors, collarbone and arm structure are not in it.")


def offsets():
    f, ax = plt.subplots(1, 4, figsize=(15, 4.2), sharey=True); col = {"pitch-roll": "#2a78d6", "roll-twist": "#eb6834"}
    for a, n in zip(ax, ["reaching forward", "hand to face", "out to the side", "overhead"]):
        t0 = np.linalg.norm(M["today"]["group"][n]); a.axhline(t0, color=GREY, lw=1, ls=(0, (4, 3)))
        for k, c in col.items():
            P = sorted([(r["mm"], r["group"][n]) for r in M["offsets"] if r["kind"] == k] + [(0, t0)]); a.plot(*zip(*P), color=c, lw=2, marker="o", ms=6, label={"pitch-roll": "gap between pitch and roll", "roll-twist": "gap between roll and twist"}[k])
        a.set_title(n[0].upper() + n[1:], fontsize=13, weight="bold"); a.set_ylim(0, 130); a.grid(axis="y", color="#eceef0"); a.set_axisbelow(True); [a.spines[s].set_visible(False) for s in ("top", "right")]
    ax[0].set_ylabel("arm's distance from a human's, mm"); ax[0].text(-20, np.linalg.norm(M["today"]["group"]["reaching forward"]) + 27, "dashed: today", color=GREY, fontsize=11)
    h, l = ax[0].get_legend_handles_labels(); f.legend(h, l, loc="lower center", ncol=2, frameon=False); f.text(.5, .1, "offset in mm; minus and plus are the two directions", ha="center", color=INK); f.tight_layout(rect=(0, .14, 1, 1)); f.savefig(A / "offsets.png", dpi=125); plt.close(f)


def inside():
    import sys
    sys.path.insert(0, str(HERE.parent / "memo164-shoulder-roll"))
    from matplotlib.patches import Rectangle, Circle
    from load import load
    import fig_outside as fo
    s = load()["room"].s; L = json.loads((HERE / "data/mech-7-1-0.json").read_text()); c1, c2 = np.array(L["pitch_axis_mm"]), np.array(L["roll_axis_mm"]); U, N, A2 = AX.u1, AX.n, AX.a2
    PIT, ROL, ROPE, RIB = "#d1800b", "#1d8a66", "#2f6fd0", "#8a8f98"; f = plt.figure(figsize=(17, 8.2)); a = f.add_axes([.02, .07, .47, .84])
    n, u = np.meshgrid(np.arange(-75, 105, 1.0), np.arange(-115, 62, 1.0)); P = s.sjc + c1 + n.ravel()[:, None] * N + u.ravel()[:, None] * U; q = lambda v: v.reshape(n.shape)       # noqa: E731
    skin = np.maximum(np.maximum(s.sd_thorax(P), s.sd_arm(P)), s.ball(P) + s.t); a.contourf(n, u, q(skin), [0, 1e4], colors=["#f4e3d6"]); a.contour(n, u, q(skin), [0], colors=["#b08a6d"], linewidths=2)
    w = q(s.wall(P)); a.contourf(n, u, w, [-1e4, 0], colors=["#dfe1e5"]); a.contour(n, u, w, [0], colors=[RIB], linewidths=2)
    for (lo, hi, r), c in [(x, PIT if i == 0 else ROPE) for i, x in enumerate(L["fixed"])] + [(x, ROPE) for x in L["carried"]]:
        a.add_patch(Rectangle((-r, lo), 2 * r, hi - lo, fc=c, ec=c, alpha=.55, lw=2))
    o = (c2 - c1) @ N; a.add_patch(Circle((o, 0), L["roll_part"][0], fc=ROL, ec=ROL, alpha=.5, lw=2)); top = -c1; tn, tu = top @ N, top @ U; d = np.array([0, 0, -1.0]); a.plot([tn, tn + 90 * (d @ N)], [tu, tu + 90 * (d @ U)], color=INK, lw=1.5, ls="--")
    a.plot([0, 0], [-112, 55], color=INK, lw=1, ls="-."); a.plot(tn, tu, "o", color=INK, ms=8); a.set_xlim(-100, 104); a.set_ylim(-115, 61); a.set_aspect("equal"); a.axis("off"); a.set_title("Cut through the shoulder along the pitch axis, to scale", fontsize=15, weight="bold")

    def lab(t, xy, at, c=INK):
        a.annotate(t, xy, at, fontsize=12.5, color=INK, arrowprops=dict(arrowstyle="-", color=c, lw=1.4), va="center", bbox=dict(fc="white", ec="none", alpha=.9, pad=2))
    lab("roll wheel and bearing", (o - 18, 14), (-99, 40), ROL); lab("ropes turn onto roll here", (-14, -32), (-99, -22), ROPE); lab("pitch wheel and bearing", (-24, -50), (-99, -66), PIT); lab("ropes leave into the chest", (-8, -80), (-99, -88), ROPE)
    lab("where her arm turns today", (tn, tu), (44, 32)); lab("arm, hanging", (tn + 60 * (d @ N), tu + 60 * (d @ U)), (58, -88))
    i = np.argwhere(w < -4); lab("ribs", (0, -108), (22, -103), RIB) if len(i) else None
    lay = fo.lay; ctr = s.sjc + c1

    def cyl(lo, hi, r):
        return lambda P: lay.cyl_sd(P, ctr + .5 * (lo + hi) * U, U, r, hi - lo)
    parts = [(cyl(*L["fixed"][0]), PIT), (lambda P: lay.cyl_sd(P, s.sjc + c2 + L["roll_part"][2] * A2, A2, L["roll_part"][0], 2 * L["roll_part"][1]), ROL), (cyl(*L["carried"][0]), ROPE), (cyl(*L["fixed"][1]), ROPE)]
    for k, (t, eye) in enumerate((("From the front", (1, -.25, .1)), ("From the side", (.25, -1, .15)), ("From above", (.15, -.2, 1)), ("From behind", (-1, -.4, .15)))):
        b = f.add_axes([.52 + .235 * (k % 2), .49 - .45 * (k // 2), .23, .41]); b.imshow(fo.view((0., 0.), parts, eye), origin="lower"); b.axis("off"); b.set_title(t, fontsize=13, weight="bold")
    f.text(.5, .015, "Parts seen through the skin, arm hanging. With room for yoke and clearance. Not drawn: motors, the collarbone, the stop that takes a fall.", ha="center", fontsize=12.5); f.savefig(A / "inside.png", dpi=125); plt.close(f)


if __name__ == "__main__":
    motion(); thick(); wearing(); offsets(); inside()
