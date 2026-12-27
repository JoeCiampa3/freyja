"""Memo 166: draw one row of a picture into a scratch folder. `render.py motion <variant>` or `render.py thick <mm>`; fig_*.py puts the rows together."""
import json
import os
import sys

import numpy as np
from PIL import Image, ImageDraw

from figure import C, film, parts, qpos, studio
from render_out import OUT
from motion import HERE, Human, direction, human, robot

OUT.mkdir(exist_ok=True)
POSES = [("reaching forward", 90, 80, 0, 8, 125), ("hand to face", 60, 70, 30, 130, 125), ("arm out to the side", 90, 10, -60, 8, 180), ("overhead", 150, 45, 0, 8, 180)]
LARM = 0.2554


def offsets(name):
    b = json.loads((HERE / "data/mech-7-1-0.json").read_text()); s = {"today": 0, "layout": 1}[name]
    return s * np.array(b["pitch_axis_mm"]), s * np.array(b["roll_axis_mm"])


def shift(name, e, p):
    return human(Human(), e, p) if name == "human" else robot(direction(e, p), *offsets(name))


def project(cam, P, size, fovy=28.0):
    a, el = np.radians([cam.azimuth, cam.elevation]); f = np.array([np.cos(el) * np.cos(a), np.cos(el) * np.sin(a), np.sin(el)])
    r = np.cross(f, [0, 0, 1.0]); r /= np.linalg.norm(r); u = np.cross(r, f); k = size[1] / 2 / np.tan(np.radians(fovy / 2))
    eye = cam.lookat - cam.distance * np.tan(np.radians(22.5)) / np.tan(np.radians(fovy / 2)) * f; v = np.asarray(P) - eye
    return size[0] / 2 + k * (v @ r) / (v @ f), size[1] / 2 - k * (v @ u) / (v @ f)


def motion(name, size=(520, 560)):
    P = parts(0); ims = []
    for title, e, p, tw, el, az in POSES:
        s = shift(name, e, p); st = studio(P, s, size); st.pose(qpos(st.model, e, p, tw, el))
        cam = film.Camera([0.08, -0.17, 1.42] if az < 150 else [0, -0.17, 1.47], 1.05 if e < 150 else 1.25, az, -2)
        im = Image.fromarray(st.shot(cam)).resize((2 * size[0], 2 * size[1]), Image.LANCZOS); dr = ImageDraw.Draw(im); d = direction(e, p)
        h = human(Human(), e, p) / 1000
        for sh, col in ((h, (0, 90, 200)), (s / 1000, (214, 84, 0))):
            if name == "human" and col[0]:
                continue
            a, b = (tuple(2 * np.array(project(cam, C + sh + k * d, size))) for k in (0, LARM))
            dr.line([a, b], fill=col, width=5)
            for q in (a, b):
                dr.ellipse([q[0] - 11, q[1] - 11, q[0] + 11, q[1] + 11], fill=col, outline="white", width=3)
        im.resize(size, Image.LANCZOS).save(OUT / f"motion-{name}-{len(ims)}.png"); ims.append(1); st.close()


def thick(t, rounded=False, size=(620, 520)):
    st = studio(parts(t, rounded=rounded), size=size); q = qpos(st.model, 8, 0); st.pose(q)
    for i, (az, at) in enumerate(((180, [0, 0, 1.40]), (90, [0, 0, 1.40]), (0, [0, 0, 1.40]))):
        Image.fromarray(st.shot(film.Camera(at, 0.80, az, -2))).save(OUT / f"thick-{t:g}{"r" * rounded}-{i}.png")


VIEWS = (180, 135, 90, 0)


def wearing(name, size=(520, 520)):
    """Her skin round what has to go inside: videos | videos-ball | videos-layout | fit | fit-ball | fit-layout. `fit` is the skin the parts are fitted in."""
    from motion import AX
    L = json.loads((HERE / "data/mech-7-1-0.json").read_text()); c1, c2, Q = np.array(L["pitch_axis_mm"]), np.array(L["roll_axis_mm"]), L["roll_part"]
    solids = {"ball": [(np.zeros(3), None, 0, 0, 28.94)], "layout": [(c1, AX.u1, *x) for x in L["fixed"] + L["carried"]] + [(c2, AX.a2, Q[2] - Q[1], Q[2] + Q[1], Q[0])]}.get(name.partition("-")[2])
    vid = name.startswith("videos"); st = studio(parts(0, rounded=vid, narrow=0.010, solids=solids), size=size); st.pose(qpos(st.model, 8, 0))
    for i, az in enumerate(VIEWS):
        Image.fromarray(st.shot(film.Camera([0, 0, 1.38], 0.74, az, -2))).save(OUT / f"wear-{name}-{i}.png")


if __name__ == "__main__":
    wearing(sys.argv[2]) if sys.argv[1] == "wear" else motion(sys.argv[2]) if sys.argv[1] == "motion" else thick(float(sys.argv[2]), len(sys.argv) > 3)
    sys.stdout.flush(); os._exit(0)
