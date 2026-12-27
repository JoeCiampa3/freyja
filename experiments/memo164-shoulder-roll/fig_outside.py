"""Memo 164, picture 2: her right shoulder from outside, parts at real size. Rays through the body fields, one per pixel. Writes
docs/memos/memo164-assets/outside.png"""
import json

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import Rectangle  # noqa: E402

from frame import HERE, ROOT, Axes  # noqa: E402
from load import load  # noqa: E402
import layout as lay  # noqa: E402

room = load()["room"]; s, G = room.s, room.G
ax_ = Axes(s); B0 = np.column_stack([s.u1, ax_.a2, ax_.n])
PM = json.loads((HERE / "data/check-pitch.json").read_text())["60"]
RD = json.loads((HERE / "data/check-rider.json").read_text())
STEP, FAR = 2.0, 230.0


def view(q, parts, eye):
    """parts: [(sdf(P), colour)]. Skin is drawn see-through."""
    e = np.asarray(eye, float); e /= np.linalg.norm(e)                       # from the body toward the eye
    right = np.cross([0, 0, 1.0], e); right /= np.linalg.norm(right); up = np.cross(e, right)
    c = s.sjc + np.array([0, 45.0, -45.0])
    u, v = np.meshgrid(np.arange(-150, 151, 1.5), np.arange(-150, 171, 1.5))
    R = ax_.R(*q); base = c + u.ravel()[:, None] * right + v.ravel()[:, None] * up
    n = len(base); hit, ph = np.full(n, np.nan), np.full((len(parts), n), np.nan)

    def body(P):
        return np.maximum.reduce([s.sd_thorax(P), s.sd_arm(P, R), s.ball(P) + s.t])
    for t in np.arange(FAR, -FAR, -STEP):
        P = base + t * e
        f = np.isnan(hit); hit[np.where(f)[0][body(P[f]) > 0]] = t
        for k, (fn, _) in enumerate(parts):
            f = np.isnan(ph[k]); ph[k][np.where(f)[0][fn(P[f]) < 0]] = t

    def shade(depth, colour):
        D = depth.reshape(u.shape); gy, gx = np.gradient(np.where(np.isnan(D), np.nanmin(D) if np.isfinite(D).any() else 0, D), 1.5)
        from scipy.ndimage import gaussian_filter
        gx, gy = gaussian_filter(gx, 1.2), gaussian_filter(gy, 1.2)
        l = (0.45 * gx * -1 + 0.5 * -gy + 0.75) / np.sqrt(1 + gx ** 2 + gy ** 2)
        return np.clip(0.45 + 0.62 * np.clip(l, 0, 1), 0, 1)[..., None] * np.array(matplotlib.colors.to_rgb(colour))
    img = np.ones(u.shape + (3,)); has = ~np.isnan(hit).reshape(u.shape)
    img[has] = shade(hit, "#e8c3a4")[has]
    for k, (_, col) in enumerate(parts):
        on = ~np.isnan(ph[k]).reshape(u.shape); sh = np.clip(shade(ph[k], col), 0, 1)
        front = on & (~has | (np.nan_to_num(ph[k], nan=-1e9) > np.nan_to_num(hit, nan=-1e9)).reshape(u.shape))
        img[on & ~front] = 0.62 * img[on & ~front] + 0.38 * sh[on & ~front]
        img[front] = sh[front]
    return np.clip(img, 0, 1)


def pitch_motor(P):
    return lay.cyl_sd(P, np.array(PM["centre"]), np.array(PM["axis"]), 34.5, 25.0)


def ball(P):
    return np.linalg.norm(P - s.sjc, axis=1) - s.R_B


def rider(name, q):
    x = np.array(RD[name]["x"]); Rp = ax_.Rp(q[0]); c = s.sjc + Rp @ (B0 @ x); w = Rp @ ax_.a2
    return lambda P: lay.cyl_sd(P, c, w, 43.5, 32.0)


P_, R_, J_ = "#d1800b", "#1d8a66", "#2f6fd0"
geared, direct = "geared 3:1, clear of everything", "on the roll axis, clear of the arm, back"
hang = (0.0, 0.0)
D = load()["D"]; fwd = np.array([0.94, -0.34, 0.0]); g = ax_.q_of(D[np.argmax(D @ fwd)]); g = (float(g[0][0]), float(g[1][0]))
scenes = [("Pitch motor in line with the pitch axis", hang, [(ball, J_), (pitch_motor, P_)], (1.0, -.55, .15), f"inside the skin, but the ribs dent {PM['dent_mm']:.0f} mm"),
          ("Roll motor riding, geared 3:1", hang, [(rider(geared, hang), R_), (pitch_motor, P_)], (-.25, -.2, 1.0), f"seen from above: stands out {RD[geared]['bulge_arm_hanging_mm']:.0f} mm"),
          ("The same, arm reaching forward", g, [(rider(geared, g), R_), (pitch_motor, P_)], (-1.0, -.7, .2), "seen from behind: it goes round with the arm"),
          ("Roll motor straight on the roll axis", hang, [(rider(direct, hang), R_), (pitch_motor, P_)], (-1.0, -.7, .2), f"stands out {RD[direct]['bulge_arm_hanging_mm']:.0f} to {RD[direct]['bulge_worst_mm']:.0f} mm, half strong enough")]
if __name__ == "__main__":
    fig, axs = plt.subplots(1, 4, figsize=(19, 6.4))
    for a, (t, q, parts, eye, sub) in zip(axs, scenes):
        a.imshow(view(q, parts, eye), origin="lower"); a.axis("off"); a.set_title(t, fontsize=14, weight="bold"); a.text(.5, -.03, sub, transform=a.transAxes, ha="center", va="top", fontsize=13)
    fig.legend(handles=[Rectangle((0, 0), 1, 1, fc=c, label=l) for c, l in ((P_, "69 mm pitch motor"), (R_, "87 mm roll motor"), (J_, "the 58 mm joint"))], loc="lower center", ncol=3, fontsize=13, frameon=False)
    fig.tight_layout(rect=(0, .07, 1, 1))
    out = ROOT / "docs/memos/memo164-assets/outside.png"; out.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out, dpi=110); print("reach pose q", np.degrees(g))
