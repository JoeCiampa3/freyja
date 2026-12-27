"""dg-017: her body with the layouts, one picture per call into a scratch folder (display only; memo 166's figure). render_body.py pose <human|today|blade> | wear <bare|blade|m166>."""
import json, os, sys, tempfile
from pathlib import Path
import numpy as np
from paths import PKG, ROOT, SJC
sys.path[:0] = [str(ROOT / "experiments/memo166-shoulder-shape")]
import fit
from fit import Fit, D0, rot, AXIS, POINT, angle
OUT = Path(tempfile.gettempdir()) / "dg017"; OUT.mkdir(exist_ok=True); LAYOUT = "hinge-free-10-0-40x52x26-2"
POSE = [("reaching forward", 90, 80, 0, 8, 125), ("hand to face", 60, 70, 30, 130, 125), ("arm out to the side", 90, 10, -60, 8, 180), ("overhead", 150, 45, 0, 8, 180)]


def shift(kind, e, p):
    from motion import Human, human, direction
    if kind == "human":
        return human(Human(), e, p)
    if kind == "today":
        return np.zeros(3)
    F = Fit(True); g, c1, c2, *_ = F.solids(np.array(json.loads((PKG / f"data/fit/{LAYOUT}.json").read_text())["v"])); B = rot(AXIS, np.radians(float(angle(e, p, F.k) - angle(0, 0, F.k)))); return F.top(g, c1, c2, B[None], (B.T @ direction(e, p))[None])[0][0]


def solids(kind):
    if kind == "bare":
        return None
    d = json.loads((PKG / f"data/fit/{LAYOUT if kind == 'blade' else 'fixed-u1-25-0-none-1'}.json").read_text()); g, c1, c2, fx, ca, k = Fit(kind == "blade").solids(np.array(d["v"])); S = [(c1, g.u, *x) for x in fx + ca] + [(c2, g.a2, k - fit.WHEEL_H, k + fit.WHEEL_H, fit.WHEEL_R)]
    return S + ([(POINT - SJC, AXIS, 0.0, 52.0, 20.0)] if kind == "blade" else [])


if __name__ == "__main__":
    from PIL import Image, ImageDraw
    from figure import C, film, parts, qpos, studio
    from render import project
    from motion import direction
    if sys.argv[1] == "pose":
        size = (520, 560); P = parts(0)
        for i, (t, e, p, tw, el, az) in enumerate(POSE):
            s, h = shift(sys.argv[2], e, p), shift("human", e, p); st = studio(P, s, size); st.pose(qpos(st.model, e, p, tw, el)); cam = film.Camera([0.08, -0.17, 1.42] if az < 150 else [0, -0.17, 1.47], 1.05 if e < 150 else 1.25, az, -2)
            im = Image.fromarray(st.shot(cam)).resize((2 * size[0], 2 * size[1]), Image.LANCZOS); dr = ImageDraw.Draw(im); d = direction(e, p)
            for v, col in ((h, (0, 90, 200)), (s, (214, 84, 0))):
                if sys.argv[2] == "human" and col[0]:
                    continue
                a, b = (tuple(2 * np.array(project(cam, C + v / 1000 + k * d, size))) for k in (0, 0.2554)); dr.line([a, b], fill=col, width=5); [dr.ellipse([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11], fill=col, outline="white", width=3) for q in (a, b)]
            im.save(OUT / f"pose-{sys.argv[2]}-{i}.png"); print(sys.argv[2], t, np.linalg.norm(s - h).round(1)); st.close()
    else:
        st = studio(parts(0, rounded=False, narrow=0.010, solids=solids(sys.argv[2])), size=(520, 520)); st.pose(qpos(st.model, 8, 0))
        for i, az in enumerate((180, 135, 90, 0)):
            Image.fromarray(st.shot(film.Camera([0, 0, 1.38], 0.74, az, -2))).save(OUT / f"wear-{sys.argv[2]}-{i}.png")
    sys.stdout.flush(); os._exit(0)
