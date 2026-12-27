"""Memo 166: the clothed human-look figure (tools/look, display only) with two extra freedoms on her right side: the arm's top end moved by a vector, and the
shoulder thickened. Nothing here enters the model or a sizing number."""
import copy
import os
import sys

os.environ.setdefault("MUJOCO_GL", "egl")
import numpy as np  # noqa: E402

from motion import ROOT, direction  # noqa: E402

sys.path.insert(0, str(ROOT / "tools"))
from look import body as bodymod, film, geom, model as lm, figure  # noqa: E402

_load = bodymod.load
NAMES = [n for n, _ in __import__("envelope.skin", fromlist=["skin"]).body_origins()]
ORIG = {n: np.array(o) for n, o in __import__("envelope.skin", fromlist=["skin"]).body_origins()}
C = ORIG["upper_arm_right"]


def thicken(V, F, t_mm, centre=C, half=None):
    """Move the skin outward by t round the shoulder joint, full within 40 mm height either side and faded out over 65 mm along the chest, neck and arm."""
    if not t_mm:
        return V
    out = V.copy(); n = geom.normals(V, geom.triangles(F))
    for side in (-1, 1):
        c = centre * [1, -side * np.sign(centre[1]) * -1, 1]
        d = np.linalg.norm((V - c) * [1, 1, 0.9], axis=1)
        w = 1 - geom.smoothstep(d, 0.050, 0.115)
        w = w * geom.smoothstep(side * V[:, 1], 0.115, 0.165)
        m = w > 0
        nn = n.copy()
        for _ in range(12):                                   # smooth the push direction so the bulge has no creases
            nn[m] = 0.5 * nn[m] + 0.5 * (geom.umbrella(F, len(V)) @ nn)[m]
        nn /= np.maximum(1e-9, np.linalg.norm(nn, axis=1, keepdims=True))
        out += (w * t_mm / 1000)[:, None] * nn
    return out


def enclose(V, F, solids, cover=5.0, reach=70.0):
    """Push the skin of both shoulders outward just enough to cover the given solids with `cover` mm to spare, then ease the push into the skin round it.
    solids: (point, axis, lo, hi, radius) cylinders in mm from the shoulder joint, or (point, None, 0, 0, radius) balls."""
    A = geom.umbrella(F, len(V)); n = geom.normals(V, geom.triangles(F)); out = V.copy(); t = np.arange(0, reach, 0.5)
    for flip in (1, -1):
        M = np.array([1, flip, 1]); X = (V * M - C) * 1000; m = np.linalg.norm(X, axis=1) < 150; nn = n * M
        for _ in range(12):
            nn[m] = 0.5 * nn[m] + 0.5 * (A @ nn)[m]
        nn /= np.maximum(1e-9, np.linalg.norm(nn, axis=1, keepdims=True)); need = np.zeros(len(V)); P = X[m][:, None] + t[None, :, None] * nn[m][:, None]
        for o, ax, lo, hi, r in solids:
            v = P - o
            if ax is None:
                sd = np.linalg.norm(v, axis=-1) - r
            else:
                h = v @ ax; a = np.maximum(lo - h, h - hi); b = np.linalg.norm(v - h[..., None] * ax, axis=-1) - r; sd = np.minimum(np.maximum(a, b), 0) + np.hypot(np.maximum(a, 0), np.maximum(b, 0))
            near = sd < cover; far = np.where(near.any(1), t[near.shape[1] - 1 - near[:, ::-1].argmax(1)] + 0.5, 0); far[~near[:, :1].any(1) & (far > 0) & (near.argmax(1) * 0.5 > 3)] = 0        # a part further than 3 mm outside the skin along the normal belongs to other skin
            need[m] = np.maximum(need[m], far)
        w = need.copy()
        for _ in range(10):
            w = np.maximum(need, 0.5 * w + 0.5 * (A @ w))
        out += (w / 1000)[:, None] * (nn * M); print("skin pushed out by up to", round(float(need.max()), 1), "mm")
    return out


def parts(t_mm=0.0, detail=1, rounded=True, solids=None, narrow=0.0):
    def load(*a, **k):
        B = _load(*a, **{**k, "shoulders": rounded}); B.V = thicken(B.V, B.F, t_mm); B.V = enclose(B.V, B.F, solids) if solids else B.V; return B
    # the look also draws the outer shoulder 10 mm narrower: off unless asked for
    keep = bodymod.round_shoulders; bodymod.round_shoulders = lambda V, F, o, n: keep(V, F, o, n, narrow=narrow)
    bodymod.load = load
    try:
        return figure.build(lm.load_style(), detail)
    finally:
        bodymod.load, bodymod.round_shoulders = _load, keep


def studio(P, shift_mm=(0, 0, 0), size=(480, 560), samples=12, detail=1):
    """A studio with the right arm's top end moved by shift_mm (forward, left, up in the thorax) and the skin of the shoulder region following it."""
    D = np.asarray(shift_mm, float) / 1000; jt = NAMES.index("thorax")
    if np.any(D):
        Q = []
        for p in P:
            q = copy.copy(p); g = 1 - geom.smoothstep(np.linalg.norm((p.V - C) * [0.8, 1, 0.8], axis=1), 0.02, 0.14)
            q.V = p.V + (p.W[:, jt] * g)[:, None] * D; Q.append(q)
        P = Q
    spec = lm.display_spec(detail, figure_parts=P)
    b = spec.body("upper_arm_right"); b.pos = np.array(b.pos) + D
    return film.Studio(*size, samples=samples, spec=spec)


def qpos(m, elev, plane, twist=0.0, elbow=5.0, other=6.0):
    d = direction(elev, plane); q = m.qpos0.copy(); a = lambda n: m.jnt_qposadr[m.joint(n).id]           # noqa: E731
    q[a("shoulder_aa_right")] = np.arcsin(d[1]); q[a("shoulder_fe_right")] = np.arctan2(d[0], -d[2]); q[a("shoulder_ier_right")] = np.radians(twist)
    for n in ("elbow_fe_right", "elbow_right", "elbow_flexion_right"):
        try:
            q[a(n)] = np.radians(elbow)
        except KeyError:
            pass
    q[a("shoulder_aa_left")] = np.radians(-other)
    return q
