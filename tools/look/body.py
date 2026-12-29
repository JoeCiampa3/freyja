"""The figure's body: Freyja's MakeHuman v4 mesh in the model's zero pose, with relaxed fingers, texture coordinates and per-body weights.

The posture comes from tools/envelope/skin.py (the rest maps that put every joint centre on the model's), so the look and the sim pane's skin
agree wherever this module does not reshape on purpose. It reshapes three things, all display only: the fingers curl to a relaxed hand, the upper
eyelids come down a little, and the shoulders the zero pose squares off are rounded."""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from envelope import skin

from . import geom

REPO = Path(__file__).resolve().parents[2]
BODY_OBJ = REPO / "data/makehuman/freyja-body-v4.obj"
HELPERS = REPO / "data/makehuman/freyja-body-v4-helpers.obj"
BASE = REPO / "data/makehuman/base.obj"
N = skin.BODY_VERTICES


@dataclass
class Body:
    V: np.ndarray                                                  # (n, 3) m, the model's world frame at q = 0
    W: np.ndarray                                                  # (n, bodies)
    F: np.ndarray
    VT: np.ndarray
    FT: np.ndarray
    bodies: list
    origins: np.ndarray                                            # (bodies, 3)
    joints: dict                                                   # {helper joint cube: centre in the zero pose, m} (eyes and fingers)
    helpers: dict                                                  # {helper group: (vertex positions in the zero pose, faces)}

    def col(self, name) -> int:
        return self.bodies.index(name)

    def weight(self, *names) -> np.ndarray:
        """The summed weight of the named bodies; a bilateral stem (`thigh`) counts both sides."""
        return self.W[:, [i for i, b in enumerate(self.bodies) if b in names or b.rsplit("_", 1)[0] in names]].sum(1)

    def joint(self, body) -> np.ndarray:
        return self.origins[self.col(body)]


def helper_groups(path=BASE) -> dict:
    """{group: quads} of base.obj's helper groups, 0-based."""
    out, g = {}, None
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("g "):
            g = line.split()[1]
        elif line.startswith("f ") and g != "body":
            c = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
            out.setdefault(g, []).append(c if len(c) == 4 else c + c[-1:])
    return {k: np.array(v) for k, v in out.items()}


def to_workbench(V_dm: np.ndarray, ref_obj: np.ndarray, ref_wb: np.ndarray) -> np.ndarray:
    """The body's OBJ frame (dm; x left, y up, z anterior) -> the workbench frame (mm; x anterior, y up, z right). The height offset is read off the
    two committed copies of the body."""
    turn = lambda P: 100.0 * np.c_[P[:, 2], P[:, 1], -P[:, 0]]     # noqa: E731
    return turn(V_dm) + (ref_wb - turn(ref_obj)).mean(0)


def _rot(axis, angle):
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(angle) * K + (1 - np.cos(angle)) * K @ K


def curl_fingers(V, weights, J, curl, spread=1.0) -> np.ndarray:
    """Turn each finger's three bones about its own knuckle axis, hinge by hinge, with MakeHuman's weights. J: joint cube centres in V's frame.
    curl: {finger number: (deg at each of the three joints)}. The knuckle axis runs across the palm (index to little finger knuckle).
    spread: how much of each finger's fan away from the middle finger stays (1 as sculpted, 0 all parallel to it)."""
    out = V.copy()
    unit = lambda d: d / np.linalg.norm(d)                         # noqa: E731
    for side, s in ((".L", "l"), (".R", "r")):
        at = lambda f, k: J[f"joint-{s}-finger-{f}-{k}"]           # noqa: E731, B023
        up = unit(np.cross(at(3, 1) - J[f"joint-{s}-hand"], at(2, 1) - at(5, 1)))
        # the palm's side is the way the sculpt's own middle finger already bends
        up = up * np.sign((unit(at(3, 4) - at(3, 3)) - unit(at(3, 2) - at(3, 1))) @ up)
        flat = lambda f: (lambda d: d - up * (d @ up))(at(f, 4) - at(f, 1))                       # noqa: E731, B023
        for f, degs in curl.items():
            along = unit(at(f, 4) - at(f, 1))
            axis = unit(np.cross(along, up if f != 1 else up + 0.8 * unit(at(2, 1) - at(5, 1)) * -1))
            R, t = np.eye(3), np.zeros(3)
            fan = np.arctan2(np.cross(flat(f), flat(3)) @ up, flat(f) @ flat(3)) * (1 - spread) if f != 1 else 0.0
            for k, d in enumerate(degs):
                p = at(f, k + 1)
                Rk = _rot(axis, np.radians(d))
                if k == 0:
                    Rk = Rk @ _rot(up, fan)
                t = t + R @ (p - Rk @ p)
                R = R @ Rk
                pairs = np.array([q for q in weights[f"finger{f}-{k + 1}{side}"] if q[0] < len(V)], float)
                i, w = pairs[:, 0].astype(int), pairs[:, 1:]
                out[i] += w * ((V[i] @ R.T + t) - V[i])
    return out


def lower_lids(A, weights, J, deg) -> np.ndarray:
    """Turn the upper eyelids down about the eyeballs' centres by `deg`, with MakeHuman's lid weights (the lash helpers carry them too). The sculpt's
    lids stand wide open, which reads as a stare. A is in the workbench frame (z right), body and helper vertices."""
    out = A.copy()
    for side, s in ((".L", "l"), (".R", "r")):
        c = J[f"joint-{s}-eye"]
        R = _rot([0.0, 0.0, 1.0], -np.radians(deg))
        pairs = np.array(weights["orbicularis03" + side], float)
        i, w = pairs[:, 0].astype(int), pairs[:, 1:]
        out[i] += w * ((A[i] - c) @ R.T + c - A[i])
    return out


def round_shoulders(V, F, origins, names, slope=0.16, narrow=0.010, iters=14) -> np.ndarray:
    """The sculpt stands with its arms out; dropping them to the model's straight-down zero pose leaves a square, raised shoulder. Here the cap is
    averaged with its neighbours, its top is sloped down towards the arm, and the deltoid comes in by `narrow` m. The joint centres do not move."""
    A = geom.umbrella(F, len(V))
    out = V.copy()
    for side in ("right", "left"):
        c = origins[names.index(f"upper_arm_{side}")]
        sg = np.sign(c[1])
        g = geom.smoothstep(-np.linalg.norm((V - c) * [1.0, 1.0, 0.8], axis=1), -0.150, -0.050)[:, None]
        for _ in range(iters):
            out = out + 0.6 * g * (A @ out - out)
        y = sg * out[:, 1]
        up = geom.smoothstep(out[:, 2], c[2] - 0.075, c[2] + 0.030)
        drop = slope * np.clip(y - 0.105, 0.0, None) * up
        out[:, 2] -= drop
        outer = geom.smoothstep(y, 0.150, 0.225) * geom.smoothstep(out[:, 2], c[2] - 0.170, c[2] - 0.060)
        out[:, 1] -= sg * narrow * outer
    return out


def load(curl=None, spread=1.0, lids_deg=0.0, shoulders=True) -> Body:
    """The body in the model's zero pose. With no curl, no lids and shoulders=False it is the sim pane's skin, vertex for vertex."""
    ref, VT, F, FT = geom.read_obj_uv(BODY_OBJ)
    wb = skin.workbench_mesh()
    H = np.array([[float(t) for t in ln.split()[1:4]] for ln in Path(HELPERS).read_text(encoding="utf-8").splitlines() if ln.startswith("v ")])
    A = np.vstack([wb, to_workbench(H, ref, wb)])
    groups = helper_groups()
    J = {g: A[np.unique(q)].mean(0) for g, q in groups.items() if g.startswith("joint-")}
    weights = json.loads(skin.WEIGHTS.read_text(encoding="utf-8"))["weights"]
    A = lower_lids(A, weights, J, lids_deg)
    if curl:
        A[:N] = curl_fingers(A[:N], weights, J, curl, spread)
    origins = skin.body_origins()
    names = [n for n, _ in origins]
    W, _ = skin.body_weights(weights, skin.bone_bodies(skin.load_map()), names)
    W /= W.sum(1, keepdims=True)
    maps = skin.rest_maps(skin.joint_points())
    P = skin.to_model_m(A[:N])
    V = np.einsum("nb,nbk->nk", W, np.stack([maps[b].apply(P) for b in names], 1))
    origin_xyz = np.array([o for _, o in origins])
    if shoulders:
        V = round_shoulders(V, F, origin_xyz, names)
    at = lambda b, p: maps[b].apply(skin.to_model_m(p))            # noqa: E731
    head = [g for g in groups if g.startswith("helper-") and any(k in g for k in ("eye", "teeth", "tongue", "hair"))]
    helpers = {g: (lambda u, inv: (at("head_and_neck", A[u]), inv.reshape(-1, 4)))(*np.unique(groups[g], return_inverse=True)) for g in head}
    joints = {g: at("head_and_neck", p)[0] for g, p in J.items() if "eye" in g or "head" in g}
    return Body(V, W, F, VT, FT, names, origin_xyz, joints, helpers)
