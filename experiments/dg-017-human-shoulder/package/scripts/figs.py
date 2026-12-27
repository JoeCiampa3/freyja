"""dg-017: puts the pictures together. Needs render_body.py's shots in the scratch folder for the first two. Writes figures/*.jpg|png."""
import json, tempfile
from pathlib import Path
import matplotlib
import numpy as np
from PIL import Image
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.spatial import ConvexHull
import fit
from fit import Fit, PKG, SJC, AXIS, POINT, samp, rot, angle, ring, F as FIELD, O, HH, WHEEL_R, WHEEL_H, NECK, CORE, NECK_TO
from paths import direction
POSED = ["reach", "face", "side", "overhead"]; OUT = Path(tempfile.gettempdir()) / "dg017"; A = PKG / "figures"; INK, GREY = "#22252a", "#6b7078"; NAME = "hinge-free-10-0-40x52x26-2"
plt.rcParams.update({"font.size": 12, "text.color": INK, "axes.labelcolor": INK, "xtick.color": GREY, "ytick.color": GREY, "axes.edgecolor": "#c9ccd1"}); L = json.loads((PKG / f"data/fit/{NAME}.json").read_text()); P0 = json.loads((PKG / "data/paths.json").read_text())["rows"]


def sheet(rows, cols, kind, size, path, foot, sub=None):
    f, ax = plt.subplots(len(rows), len(cols), figsize=size, squeeze=False)
    for i, (r, k) in enumerate(rows):
        for j, c in enumerate(cols):
            a = ax[i, j]; a.imshow(np.asarray(Image.open(OUT / (f"pose-{k}-{POSED[j]}-0.png" if kind == "pose" else f"wear-{k}-hanging-{j}.png")))); a.set_xticks([]); a.set_yticks([]); [s.set_visible(False) for s in a.spines.values()]
            if i == 0:
                a.set_title(c, fontsize=14, weight="bold")
            if j == 0:
                a.set_ylabel(r, fontsize=14, weight="bold")
            if sub:
                a.text(.02, .03, sub(k, j), transform=a.transAxes, fontsize=12, bbox=dict(fc="white", ec="none", alpha=.85, pad=3))
    f.text(.5, .008, foot, ha="center", fontsize=12); f.tight_layout(rect=(0, .03, 1, 1), h_pad=.4, w_pad=.4); f.savefig(A / path, dpi=115, pil_kwargs={"quality": 88}); plt.close(f)


def poses():
    n = ["reaching forward", "hand to face", "out to the side", "overhead"]

    def sub(k, j):
        if k == "human":
            return "where a human's arm would be"
        v = [(P0[s]["fixed (today)"][n[j]] if k == "today" else L["poses_mm"][s][n[j]]) for s in ("group", "subject")]; return f"{min(v):.0f} to {max(v):.0f} mm off"
    sheet([("Human", "human"), ("Freyja today", "today"), ("One hinge\nbehind the ribs", "blade")], ["Reaching forward", "Hand to face", "Arm out to the side", "Overhead"], "pose", (17, 13.4), "poses.jpg", "Blue: a human's shoulder and elbow (12-person average). Orange: hers. The two numbers use two sets of human data. Creases at the raised shoulder come from the drawing.", sub)


def wear():
    sheet([("Her sculpt", "bare"), ("Over the hinge\nlayout", "blade"), ("Over memo 166b's\nlayout", "slim")], ["Front", "Three-quarter", "Side", "Back"], "wear", (15, 11.8), "over-the-drive.jpg", "Skin pushed out only where a part would show through, with 5 mm to cover it. Arms hanging from the sculpt's own joint; the drive is on her right side only. Motors, arm structure and rib changes are not in it.")


def mechanism():
    F = Fit(True); g, c1, c2, fx, ca, k = F.solids(np.array(L["v"])); b = np.cross(g.u, g.a2); cyl = lambda o, w, r, lo, hi: (lambda M: o + ring(r, (hi - lo) / 2) @ M.T + (lo + hi) / 2 * w)(np.column_stack([*np.linalg.svd(w[None])[2][1:], w]))           # noqa: E731
    grid = np.stack(np.meshgrid(*[O[i] + HH * np.arange(n) for i, n in enumerate(FIELD["skin"].shape)], indexing="ij"), -1); skin, rib = FIELD["skin"] > -5, (FIELD["wall"] < 0) & (FIELD["skin"] > -5)
    f, ax = plt.subplots(1, 3, figsize=(17, 6.6), gridspec_kw={"width_ratios": [1, 1, 1]}); y, z, x = grid[0, :, 0, 1], grid[0, 0, :, 2], grid[:, 0, 0, 0]
    for a, (title, e, p, view) in zip(ax, (("From behind, arm hanging", 0, 45, "back"), ("From behind, arm raised to the side", 120, 10, "back"), ("From above, arm hanging", 0, 45, "top"))):
        B = rot(AXIS, np.radians(float(angle(e, p, F.k) - angle(0, 0, F.k)))); Q = B.T @ direction(e, p); _, R1, R = F.top(g, c1, c2, B[None], Q[None]); R1, R = R1[0], R[0]; o2 = c1 + R1 @ (c2 - c1); top = o2 - R @ c2
        carry = lambda X: (X + SJC - POINT) @ B.T + POINT; proj = (lambda X: np.c_[-X[:, 1], X[:, 2]]) if view == "back" else (lambda X: np.c_[-X[:, 1], X[:, 0]])                          # noqa: E731
        if view == "back":
            for m, c in ((skin.any(0), "#f3e3d7"), (rib.any(0), "#d9dde2")):
                a.contourf(-y, z, m.T.astype(float), levels=[.5, 1.5], colors=[c])
        else:
            s = (z > SJC[2] - 45) & (z < SJC[2] + 25)
            for m, c in ((skin[:, :, s].any(2), "#f3e3d7"), (rib[:, :, s].any(2), "#d9dde2")):
                a.contourf(-y, x, m.astype(float), levels=[.5, 1.5], colors=[c])
        W = grid.reshape(-1, 3); loc = ((W - POINT) @ B + POINT - SJC - top) @ R + SJC; flesh = (samp("arm", loc) > -5).reshape(skin.shape)
        a.contourf(*((-y, z, flesh.any(0).T.astype(float)) if view == "back" else (-y, x, flesh[:, :, s].any(2).astype(float))), levels=[.5, 1.5], colors=["#efd8c8"])

        def poly(X, c, lab=None, z_=3, al=.85):
            q = proj(X); h = ConvexHull(q); a.fill(*q[h.vertices].T, fc=c, ec="white", lw=1, alpha=al, zorder=z_, label=lab)
        arm = np.vstack([top + ring(NECK, .1) @ np.column_stack([*np.linalg.svd(Q[None])[2][1:], Q]).T + t * Q for t in (0, NECK_TO)]); core = np.vstack([top + ring(CORE, .1) @ np.column_stack([*np.linalg.svd(Q[None])[2][1:], Q]).T + t * Q for t in (NECK_TO, 135)])
        poly(carry(core), "#aab4c0", None, 2); poly(carry(arm), "#aab4c0", "arm bone", 2)
        poly(cyl(POINT, AXIS, 20.0, 0.0, 88.0), "#3a3f47", "the hinge (hollow, ropes inside)", 4.5); poly(carry(cyl(c1, g.u, WHEEL_R, *fx[0][:2])), "#2a78d6", "pitch wheel", 4); poly(carry(cyl(o2, R1 @ g.a2, WHEEL_R, k - WHEEL_H, k + WHEEL_H)), "#eb6834", "roll wheel, at the shoulder's centre", 5); a.set_aspect("equal"); a.set_title(title, fontsize=14, weight="bold")
        if view == "top":
            a.text(240, 120, "front", ha="right", fontsize=12, color=GREY); a.text(240, -112, "back", ha="right", fontsize=12, color=GREY)
        m = proj(np.vstack([POINT + 12 * AXIS, carry((c1 + (fx[0][0] + fx[0][1]) / 2 * g.u)[None]), carry(np.zeros((1, 3)))])); a.plot(*m.T, color="#1baf7a", lw=5, alpha=.9, zorder=2.5, solid_capstyle="round", label="the carrier (her shoulder blade)"); a.set_xticks([]); a.set_yticks([]); [s_.set_visible(False) for s_ in a.spines.values()]
        a.set_xlim(-5, 330 if view == "back" else 250); a.set_ylim((-260, 75) if view == "back" else (-120, 135))
    h, l_ = ax[0].get_legend_handles_labels(); f.legend(h, l_, loc="lower center", ncol=5, frameon=False, fontsize=12); f.text(.5, .075, "Beige: her body. Grey: her ribs. Drawn to scale from the fitted layout; motors (inside the ribs) and ropes not drawn. The middle line of her body is at the left edge.", ha="center", fontsize=12); f.tight_layout(rect=(0, .1, 1, 1)); f.savefig(A / "mechanism.png", dpi=115); plt.close(f)


if __name__ == "__main__":
    A.mkdir(exist_ok=True); poses(); wear(); mechanism()
