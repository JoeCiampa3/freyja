"""Memo 166b: her skin over the drive with the shoulder joint where the sculpt has it, arm hanging or raised. Display only.

The look (tools/look) bends the chest so that the sculpt's shoulder lands on the model's joint, which memo 154 found 42 mm too far forward. The fits never used that joint.
Here the bend is off and both arms hang from the sculpt's joint. The fits' chest frame is the same chest leaned 3.57 degrees about the joint (rigid fit of the two skins, 0.3 mm rms)."""
import json
import os
import sys

import figure as fg  # first: it picks MuJoCo's off-screen renderer
import mujoco as mj
import numpy as np
from PIL import Image
from scipy.spatial import cKDTree

from envelope import skin
from figure import bodymod, film, geom, lm
from joint import IN
from motion import AX, HERE, Human, human, robot, rot
from render_out import OUT

_raw, _org = skin.joint_points, skin.body_origins


def _pts():
    """The sculpt's joints, with the shoulders further in when JOINT_IN_MM asks for it (memo 166d). Workbench frame: z is to her right."""
    p = _raw()
    if IN:
        for k, side in (("mesh", -1), ("mesh_l", 1)):
            p["sjc"][k] = p["sjc"][k] + np.array([0, 0, side * IN])
    return p


_T = skin.rest_maps(_pts(), shoulder_ramp=False)["thorax"]
DELTA = {s: _T.apply(skin.to_model_m(_pts()["sjc"][m]))[0] - skin.to_model_m(_pts()["sjc"][z])[0] for s, m, z in (("right", "mesh", "zp"), ("left", "mesh_l", "zp_l"))}
ARM = ("upper_arm_", "forearm_", "hand_")


def points():
    p = _pts()
    for n in ("sjc", "ejc", "wjc"):
        for s, z in (("right", "zp"), ("left", "zp_l")):
            d = DELTA[s] * 1000; p[n][z] = p[n][z] + np.array([d[0], d[2], -d[1]])            # model x forward, y left, z up -> workbench x forward, y up, z right
    return p


def origins():
    return [(n, np.array(o) + (DELTA[n.split("_")[-1]] if n.startswith(ARM) else 0)) for n, o in _org()]


skin.joint_points, skin.body_origins = points, origins
NAMES = [n for n, _ in origins()]; C = dict(origins())["upper_arm_right"]; JT, JA = NAMES.index("thorax"), NAMES.index("upper_arm_right")
LEAN = rot(np.array([0, 1.0, 0]), np.radians(3.57))                                           # figure's chest -> fits' chest frame
POSES = {"sculpt": (37.44, 8.71, 2, 8), "hanging": (0, 0, 0, 5), "walking": (25, 80, 0, 15), "reach": (90, 80, 10, 8), "face": (60, 70, 20, 130), "side": (90, 10, 80, 8), "overhead": (150, 45, 85, 8), "table": (45, 70, 5, 70)}


def solids(b, d):
    """The layout's cylinders for a fits-frame arm direction, in the figure's frame, mm from the joint: (point, axis, lo, hi, r, name)."""
    c1, c2 = np.array(b["pitch_axis_mm"]), np.array(b["roll_axis_mm"]); q1 = float(AX.q_of(d)[0][0]); R1 = AX.Rp(q1); o2, a2 = c1 + R1 @ (c2 - c1), R1 @ AX.a2; k = b["roll_part"]; B = LEAN.T
    out = [(B @ c1, B @ AX.u1, lo, hi, r, "pitch") for lo, hi, r in b["fixed"]] + [(B @ c1, B @ AX.u1, lo, hi, r, "ropes") for lo, hi, r in b["carried"]]
    steps = b.get("roll_steps") or [(k[2] - k[1], k[2] + k[1], k[0])]
    return out + [(B @ o2, B @ a2, lo, hi, r, "roll") for lo, hi, r in steps], B @ robot(d, c1, c2)


def cyl_sd(P, s):
    v = P - s[0]; h = v @ s[1]; a = np.maximum(s[2] - h, h - s[3]); r = np.linalg.norm(v - h[..., None] * s[1], axis=-1) - s[4]
    return np.minimum(np.maximum(a, r), 0) + np.hypot(np.maximum(a, 0), np.maximum(r, 0))


class Pose:
    """Vertices of the body in a pose: linear blend skinning as MuJoCo does it, with the arm's top end moved by D (mm)."""

    def __init__(self, name, D):
        e, p, tw, el = POSES[name]; self.D = np.asarray(D) / 1000; self.args = (e, p, tw, el); spec = lm.display_spec(1, figure_parts=[]); place(spec, self.D)
        m = spec.compile(); d = mj.MjData(m); d.qpos[:] = fg.qpos(m, e, p, tw, el); mj.mj_kinematics(m, d); i = [m.body(n).id for n in NAMES]
        self.X, self.R = d.xpos[i].copy(), d.xmat[i].reshape(-1, 3, 3).copy(); self.bind = np.array([o for _, o in origins()])

    def blend(self, W):
        return np.einsum("nb,bij->nij", W, self.R)

    def __call__(self, V, W):
        V = V + follow(V, W, self.D); return np.einsum("nb,bni->ni", W, np.einsum("bij,bnj->bni", self.R, V[None] - self.bind[:, None]) + self.X[:, None])


    def from_sculpt(self, W):
        """The rest shape whose skinning in this pose is the sculpt bent straight to the pose, once: bending to arms-down first and up again pinches the shoulder."""
        M = np.stack([SEEN["maps"][n].apply(SEEN["P"]) for n in NAMES], 1); T = M[:, JT]; g = 1 - geom.smoothstep(np.linalg.norm((T - C) * [0.8, 1, 0.8], axis=1), 0.02, 0.14); M[:, JT] += g[:, None] * self.D
        goal = np.einsum("nb,bni->ni", W, np.einsum("bij,nbj->bni", self.R, M - self.bind) + self.X[:, None]); off = np.einsum("nb,bi->ni", W, self.X - np.einsum("bij,bj->bi", self.R, self.bind))
        Q = np.linalg.solve(self.blend(W), (goal - off)[..., None])[..., 0]; V = Q.copy()
        for _ in range(8):
            V = Q - follow(V, W, self.D)
        return V


SEEN = {}
_maps, _to = skin.rest_maps, skin.to_model_m


def _see_maps(*a, **k):
    SEEN["maps"] = _maps(*a, **k); return SEEN["maps"]


def _see_points(v):
    out = _to(v)
    if len(out) > 10000:
        SEEN["P"] = out
    return out


skin.rest_maps, skin.to_model_m = _see_maps, _see_points


def follow(V, W, D):
    g = 1 - geom.smoothstep(np.linalg.norm((V - C) * [0.8, 1, 0.8], axis=1), 0.02, 0.14); return (W[:, JT] * g)[:, None] * D


def place(spec, D):
    for s in ("right", "left"):
        b = spec.body(f"upper_arm_{s}"); b.pos = np.array(b.pos) + DELTA[s] + (D if s == "right" else 0)


def inside(X, T, step=64):
    out = np.zeros(len(X)); T = T.astype(np.float32)
    for i in range(0, len(X), step):
        a, b, c = (T[None, :, k] - X[i:i + step, None].astype(np.float32) for k in range(3)); la, lb, lc = (np.sqrt(np.einsum("ijk,ijk->ij", v, v)) for v in (a, b, c)); e = lambda u, v: np.einsum("ijk,ijk->ij", u, v)      # noqa: E731
        out[i:i + step] = 2 * np.arctan2(e(a, np.cross(b, c)), la * lb * lc + e(a, b) * lc + e(b, c) * la + e(c, a) * lb).sum(1) / (4 * np.pi)
    return np.abs(out) > 0.5


def surface(s, step=4.0):
    e = np.cross(s[1], [0.3, 0.5, 0.8]); e /= np.linalg.norm(e); f = np.cross(s[1], e); th = np.arange(0, 2 * np.pi, step / s[4])[:, None]; rim = np.cos(th) * e + np.sin(th) * f
    return np.vstack([s[0] + t * s[1] + s[4] * rim for t in np.linspace(s[2], s[3], max(2, int((s[3] - s[2]) / step) + 1))] + [s[0] + t * s[1] + q * rim[::2] for t in (s[2], s[3]) for q in (0.3 * s[4], 0.7 * s[4])])


def measure(Vp, F, S, cover=5.0):
    """How far each kind of part, with its cover, stands out of the posed skin (mm), and where."""
    T = geom.triangles(F); X = (Vp - C) * 1000; full = X[T]; t = full[np.linalg.norm(full.mean(1), axis=1) < 170]; n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    t = t[~inside(t.mean(1) + n, full)]; k = 10; tree = cKDTree(np.vstack([t[:, 0] + i / k * (t[:, 1] - t[:, 0]) + j / k * (t[:, 2] - t[:, 0]) for i in range(k + 1) for j in range(k + 1 - i)])); out = {}
    for name in ("pitch", "ropes", "roll"):
        P = np.vstack([surface(s) for s in S if s[5] == name]); d = tree.query(P)[0]; v = np.where(inside(P, full), -d, d) + cover; j = int(v.argmax()); out[name] = (round(float(v[j]), 1), P[j].round().astype(int).tolist())
    return out


def cover_up(V, F, W, pose, S, cover=5.0, rounds=6):
    """Pull the skin out, in the pose, to the parts that would show through it: each uncovered point takes the nearest visible skin with it, the pull is eased into the skin round it,
    and the rest is done again. Then the move is carried back to the rest shape."""
    Vp = pose(V, W); T = geom.triangles(F); A = geom.umbrella(F, len(V)); X0 = (Vp - C) * 1000; m = np.flatnonzero(np.linalg.norm(X0, axis=1) < 175); X = X0.copy()
    P = np.vstack([surface(s) for s in S]); g = np.stack([sum(np.minimum.reduce([cyl_sd(P + e * k, s) for s in S]) * k for k in (1, -1)) / 2 for e in np.eye(3)], 1)
    P = P + cover * g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9); P = P[np.minimum.reduce([cyl_sd(P, s) for s in S]) > cover - 0.6]
    for _ in range(rounds):
        n = geom.normals(X, T); vis = m[~inside(X[m] + 1.5 * n[m], X[T])]; Q = P[~inside(P, X[T])]
        if not len(Q):
            break
        d, i = cKDTree(X[vis]).query(Q); pull = np.zeros_like(X); far = np.zeros(len(X))
        for j in np.argsort(d):
            pull[vis[i[j]]] = Q[j] - X[vis[i[j]]]; far[vis[i[j]]] = d[j]
        w = pull.copy(); keep = far > 0
        for _ in range(8):
            w = 0.5 * w + 0.5 * (A @ w); w[keep] = 0.5 * w[keep] + 0.5 * pull[keep]
        X = X + w
    return V + np.linalg.solve(pose.blend(W), ((X - X0) / 1000)[..., None])[..., 0], float(np.linalg.norm(X - X0, axis=1).max())


def draw(name, layout, rounded=False, views=(180, 135, 90, 0), tag=None, size=(760, 760), covered=True, t_mm=0.0):
    b = json.loads((HERE / layout).read_text()) if layout else None; e, p, tw, el = POSES[name]; from motion import direction
    d = LEAN @ direction(e, p); S, D = solids(b, d) if b else ([], np.zeros(3)); pose = Pose(name, D); info = {}; plain = bodymod.load; rs = bodymod.round_shoulders; bodymod.round_shoulders = lambda V, F, o, n: rs(V, F, o, n, narrow=0.0)

    def load(*a, **k):
        B = plain(*a, **{**k, "shoulders": rounded})
        if not rounded and e > 0:
            B.V = pose.from_sculpt(B.W)
        B.V = fg.thicken(B.V, B.F, t_mm, centre=C)
        if S:
            info.update(measure(pose(B.V, B.W), B.F, S))
            if covered:
                B.V, info["pushed"] = cover_up(B.V, B.F, B.W, pose, S)
        return B
    bodymod.load = load
    try:
        parts = fg.figure.build(lm.load_style(), 1)
    finally:
        bodymod.load, bodymod.round_shoulders = plain, rs
    P = []
    for q in parts:
        q.V = q.V + follow(q.V, q.W, D / 1000); P.append(q)
    spec = lm.display_spec(1, figure_parts=P); place(spec, D / 1000); st = film.Studio(*size, samples=12, spec=spec); st.pose(fg.qpos(st.model, e, p, tw, el))
    for i, az in enumerate(views):
        look = [0, 0, 1.38] if e < 100 else [0, 0, 1.43]; Image.fromarray(st.shot(film.Camera(look, 0.74 if e < 100 else 0.9, az, -2))).save(OUT / f"{tag or 'p'}-{name}-{i}.png")
    print(tag, name, info, flush=True); return info


if __name__ == "__main__":
    a = sys.argv; draw(a[1], a[2] if a[2] != "-" else None, "r" in a[3], tag=a[4], t_mm=float(a[5]) if len(a) > 5 else 0.0); sys.stdout.flush(); os._exit(0)
