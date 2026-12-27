"""Memo 166: the look rounds the shoulders off when it draws her with the arms down, so the drawn skin and the skin the parts are fitted in differ. How far would
the joint stick out of each, arm hanging? Nearest point on a dense sample of the skin, signed by the winding number; 5 mm of cover included. Writes data/drawn-skin.json."""
import json
import os

import numpy as np
from scipy.spatial import cKDTree

from figure import C, _load, bodymod, geom
from motion import AX, HERE

L = json.loads((HERE / "data/mech-7-1-0.json").read_text()); c1, c2 = np.array(L["pitch_axis_mm"]), np.array(L["roll_axis_mm"]); U, A2 = AX.u1, AX.a2


def disc(o, ax, lo, hi, r):
    e = np.cross(ax, [0.3, 0.5, 0.8]); e /= np.linalg.norm(e); f = np.cross(ax, e); a = np.radians(np.arange(0, 360, 12))[:, None]; rim = np.cos(a) * e + np.sin(a) * f
    wall = [o + t * ax + r * rim for t in np.linspace(lo, hi, 8)]; caps = [o + t * ax + q * rim for t in (lo, hi) for q in np.linspace(0, r, 6)]
    return np.vstack(wall + caps)


g = np.random.default_rng(0).normal(size=(800, 3)); g /= np.linalg.norm(g, axis=1, keepdims=True)
PARTS = {"today's 58 mm joint": 28.94 * g, "pitch wheel": disc(c1, U, *L["fixed"][0]), "rope turn": disc(c1, U, *L["carried"][0]), "rope exit": disc(c1, U, *L["fixed"][1]),
         "roll wheel": disc(c2, A2, L["roll_part"][2] - L["roll_part"][1], L["roll_part"][2] + L["roll_part"][1], L["roll_part"][0])}


def skin(rounded, narrow):
    keep = bodymod.round_shoulders; bodymod.round_shoulders = lambda V, F, o, n: keep(V, F, o, n, narrow=narrow)
    try:
        B = _load({}, shoulders=rounded)
    finally:
        bodymod.round_shoulders = keep
    T = geom.triangles(B.F); V = (B.V - C) * 1000; full = V[T]; near = np.linalg.norm(full.mean(1), axis=1) < 160; t = full[near]
    n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    t = t[~inside(t.mean(1) + n, full)]                                                    # dropping the arm folds the armpit into the body: keep the outer surface only
    k = 12; P = np.vstack([t[:, 0] + i / k * (t[:, 1] - t[:, 0]) + j / k * (t[:, 2] - t[:, 0]) for i in range(k + 1) for j in range(k + 1 - i)]); return cKDTree(P), full


def inside(X, T, step=64):
    """Winding number of the whole closed body round each point, over one half."""
    out = np.zeros(len(X)); T = T.astype(np.float32)
    for i in range(0, len(X), step):
        a, b, c = (T[None, :, k] - X[i:i + step, None].astype(np.float32) for k in range(3)); la, lb, lc = (np.sqrt(np.einsum("ijk,ijk->ij", v, v)) for v in (a, b, c)); e = lambda u, v: np.einsum("ijk,ijk->ij", u, v)      # noqa: E731
        out[i:i + step] = 2 * np.arctan2(e(a, np.cross(b, c)), la * lb * lc + e(a, b) * lc + e(b, c) * la + e(c, a) * lb).sum(1) / (4 * np.pi)
    return np.abs(out) > 0.5

out = {}
for name, (r, nar) in {"sculpt, arms dropped": (False, 0), "drawn, not narrowed": (True, 0.0), "drawn, as in the videos": (True, 0.010)}.items():
    tree, full = skin(r, nar); out[name] = {}
    for k, X in PARTS.items():
        d = tree.query(X)[0]; v = np.where(inside(X, full), -d, d); j = int(v.argmax()); out[name][k] = {"out_mm": round(float(v[j]) + 5, 1), "at_mm": X[j].round(0).tolist()}
    print(name, out[name])
(HERE / "data/drawn-skin.json").write_text(json.dumps(out, indent=1) + "\n"); os._exit(0)
