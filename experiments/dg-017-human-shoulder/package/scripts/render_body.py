"""dg-017: her body with the layouts, one picture per call into a scratch folder (display only; memo 166b's posed figure, which hangs the arm from the sculpt's own joint).
render_body.py pose <human|today|blade> <reach|face|side|overhead> | wear <bare|blade|slim>. `slim` is memo 166b's layout."""
import json, os, sys, tempfile
from pathlib import Path
import numpy as np
from paths import PKG, ROOT, SJC
import fit
from fit import Fit, rot, AXIS, POINT, angle
sys.path[:0] = [str(ROOT / "experiments/memo166-shoulder-shape")]
OUT = Path(tempfile.gettempdir()) / "dg017"; OUT.mkdir(exist_ok=True); LAYOUT = "hinge-free-10-0-40x52x26-2"; HINGE_TUBE = (0.0, 52.0, 20.0)
VIEW = {"reach": 135, "face": 135, "side": 180, "overhead": 180}


def blade(e, p):
    """The hinge layout's cylinders in a pose, chest frame, mm from the shoulder centre, and where the arm's top end goes."""
    F = Fit(True); g, c1, c2, fx, ca, k = F.solids(np.array(json.loads((PKG / f"data/fit/{LAYOUT}.json").read_text())["v"])); from paths import direction
    B = rot(AXIS, np.radians(float(angle(e, p, F.k) - angle(0, 0, F.k)))); Q = B.T @ direction(e, p); D, R1, _ = F.top(g, c1, c2, B[None], Q[None]); R1 = R1[0]; at = lambda x: B @ (x + SJC - POINT) + POINT - SJC                      # noqa: E731
    S = [(at(c1), B @ g.u, *s, "pitch") for s in fx] + [(at(c1), B @ g.u, *s, "ropes") for s in ca] + [(at(c1 + R1 @ (c2 - c1)), B @ R1 @ g.a2, k - fit.WHEEL_H, k + fit.WHEEL_H, fit.WHEEL_R, "roll")]
    return S + [(POINT - SJC, AXIS, *HINGE_TUBE, "pitch")], D[0]


if __name__ == "__main__":
    import posed
    from motion import Human, human
    from render import project
    from PIL import Image, ImageDraw
    posed.OUT = OUT; kind, who = sys.argv[1:3]; name = sys.argv[3] if kind == "pose" else "hanging"; e, p, *_ = posed.POSES[name]; T = posed.LEAN.T; own = posed.solids; shift = {"human": lambda: human(Human(), e, p), "today": lambda: np.zeros(3), "blade": lambda: blade(e, p)[1]}

    def solids(b, d):
        if who == "slim":
            return own(b, d)
        S, D = blade(e, p) if who == "blade" else ([], shift[who]()); return [(T @ o, T @ a, lo, hi, r, n) for o, a, lo, hi, r, n in S], T @ D
    posed.solids = solids; views = (VIEW[name],) if kind == "pose" else (180, 135, 90, 0)
    posed.draw(name, None if who == "bare" else str(ROOT / "experiments/memo166-shoulder-shape/data/slim-0-25-0-1.json"), views=views, tag=f"{kind}-{who}")
    if kind == "pose":
        f = OUT / f"pose-{who}-{name}-0.png"; im = Image.open(f).convert("RGB"); im = im.resize((2 * im.width, 2 * im.height), Image.LANCZOS); dr = ImageDraw.Draw(im); cam = posed.film.Camera([0, 0, 1.38 if e < 100 else 1.43], 0.74 if e < 100 else 0.9, views[0], -2)
        from motion import direction
        d = T @ posed.LEAN @ direction(e, p)
        for w, col in (("human", (0, 90, 200)), (who, (214, 84, 0)))[: 1 if who == "human" else 2]:
            a, b = (tuple(2 * np.array(project(cam, posed.C + T @ shift[w]() / 1000 + k * d, (760, 760)))) for k in (0, 0.2554)); dr.line([a, b], fill=col, width=5); [dr.ellipse([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11], fill=col, outline="white", width=3) for q in (a, b)]
        im.save(f); print(who, name, "off a human", np.linalg.norm(shift[who]() - shift["human"]()).round(1))
    sys.stdout.flush(); os._exit(0)
