"""The shape look: the figure as a jointed mannequin, one smooth solid per model body with ball joints between them (memos 142b, 142c). Every solid is a
loft through the outlines of Freyja's own sculpt, so the proportions are hers; each moves rigidly with its body, so nothing stretches or pinches. Only the waist and the
shoes' toes bend.
Imports no mujoco."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree

from . import body as bodymod, clothes, geom
from .figure import Part, rigid

SIDES = ("right", "left")


def ball(c, r, rings=28, segs=48):
    """A sphere (or, with three radii, an ellipsoid) as quads."""
    a, b = np.linspace(0, np.pi, rings + 1), 2 * np.pi * np.arange(segs) / segs
    V = np.stack([np.outer(np.sin(a), np.cos(b)), np.outer(np.sin(a), np.sin(b)), np.outer(np.cos(a), np.ones(segs))], -1).reshape(-1, 3)
    return np.asarray(c) + V * r, grid(rings + 1, segs)


def grid(rows, ring):
    """The quads of a stack of rings, rings going round counter-clockwise and rows going down (faces outward)."""
    i = np.arange(rows * ring).reshape(rows, ring)
    j = np.roll(i, -1, 1)
    return np.stack([i[:-1], i[1:], j[1:], j[:-1]], -1).reshape(-1, 4)


def outline(P, zs, half, ring):
    """At each height of `zs`, the support function (rows, ring) of the points within `half` of it about their middle, and that middle (rows, 2)."""
    th = 2 * np.pi * np.arange(ring) / ring
    D = np.c_[np.cos(th), np.sin(th)]
    H, C = np.zeros((len(zs), ring)), np.zeros((len(zs), 2))
    for i, z in enumerate(zs):
        q = P[np.abs(P[:, 2] - z) < half][:, :2]
        if len(q) < 6:
            raise ValueError(f"no outline at height {z:.3f}")
        C[i] = (q.min(0) + q.max(0)) / 2
        H[i] = ((q - C[i]) @ D.T).max(0)
    return H, C


def loft(P, top, bottom, caps, inset=0.0, half=0.009, rows=90, ring=72, along=0.012, power=2.0, reach=None, around=0.035):
    """A closed solid through the outlines of the points P between the heights `bottom` and `top`, `inset` m inside them, its ends rounded over
    `caps` = (top, bottom) m. `along` is the smoothing over height, `reach` the heights the outlines are read between (the ends repeat beyond).
    `around` is the smoothing round the outline, in turns."""
    t = (1 - np.cos(np.linspace(0, np.pi, rows))) / 2
    z = top + (bottom - top) * (0.55 * t + 0.45 * np.linspace(0, 1, rows))
    lo, hi = reach or (bottom, top)
    g = np.linspace(hi, lo, 120)
    H, C = outline(P, g, half, ring)
    s = along / (abs(hi - lo) / 119)
    H, C = gaussian_filter1d(H, s, axis=0, mode="nearest"), gaussian_filter1d(C, s, axis=0, mode="nearest")
    H = gaussian_filter1d(H, around * ring, axis=1, mode="wrap")
    at = np.clip(z, lo, hi)
    H = np.stack([np.interp(at, g[::-1], H[::-1, k]) for k in range(ring)], 1) - inset
    C = np.stack([np.interp(at, g[::-1], C[::-1, k]) for k in (0, 1)], 1)
    th = 2 * np.pi * np.arange(ring) / ring
    dH = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (4 * np.pi / ring)
    X, Y = H * np.cos(th) - dH * np.sin(th), H * np.sin(th) + dH * np.cos(th)
    k = np.ones(rows)
    for d, e in ((top - z, caps[0]), (z - bottom, caps[1])):
        k *= np.clip(1 - np.clip(1 - d / e, 0, 1) ** power, 0, 1) ** (1 / power)
    V = np.stack([C[:, :1] + X * k[:, None], C[:, 1:] + Y * k[:, None], np.repeat(z[:, None], ring, 1)], -1)
    return V.reshape(-1, 3), grid(rows, ring)


def head_solid(P, c, relief=0.075, rings=110, segs=160, samples=2200):
    """The head as one smooth surface round its centre: brow, nose, lips and chin as gentle relief, no eyes or ears. `relief` (radians, seen from
    the centre) is the size of the smallest feature that stays."""
    d = P - c
    r = np.linalg.norm(d, axis=1)
    u = d / r[:, None]
    ear = (np.abs(P[:, 1]) > 0.050) & (P[:, 0] > -0.045) & (P[:, 0] < 0.026) & (P[:, 2] > c[2] - 0.062) & (P[:, 2] < c[2] + 0.045)
    near = cKDTree(u).query_ball_point(u, 0.10)
    outer = ~ear & np.array([r[i] > 0.95 * r[n].max() for i, n in enumerate(near)])                # the mouth, nostrils and eye sockets go inward
    u, r = u[outer], r[outer]
    i = np.arange(samples) + 0.5                                                                   # even directions over the sphere
    z, a = 1 - 2 * i / samples, np.pi * (1 + 5 ** 0.5) * i
    e = np.c_[np.sqrt(1 - z * z) * np.cos(a), np.sqrt(1 - z * z) * np.sin(a), z]
    dist, k = cKDTree(u).query(e)
    k = np.unique(k[dist < 0.06])
    surface = RBFInterpolator(u[k], r[k], neighbors=80, smoothing=1e-4, kernel="thin_plate_spline")   # bridges the ears' place
    S, F = ball((0, 0, 0), 1.0, rings, segs)
    v = surface(S)
    G = cKDTree(S).sparse_distance_matrix(cKDTree(S), 2.6 * relief, output_type="coo_matrix")
    area = np.sqrt(np.clip(1 - S[:, 2] ** 2, 0, 1)) + 1e-6
    w = np.exp(-0.5 * (G.data / relief) ** 2) * area[G.col]
    v = np.bincount(G.row, w * v[G.col], len(S)) / np.bincount(G.row, w, len(S))
    return c + S * v[:, None], F


def build(style, detail=1) -> list:
    B = bodymod.load({int(k): v for k, v in style["finger_curl_deg"].items()}, spread=style["finger_spread"])
    F, S = geom.catmull_clark(B.F, len(B.V))
    V, W = S @ B.V, S @ B.W
    weight = lambda *n: W[:, [i for i, b in enumerate(B.bodies) if b in n or b.rsplit("_", 1)[0] in n]].sum(1)   # noqa: E731
    out = {"shell": [], "joint": []}

    def add(kind, body, VF):
        out[kind].append((body, *VF))

    side = {s: np.sign(V[:, 1]) == (-1 if s == "right" else 1) for s in SIDES}
    arms = weight("upper_arm", "forearm", "hand")
    J = B.joint

    # trunk: above the armpits the outline runs in to the neck, and the shoulder caps sit outside it
    lsj, tj, cj, sj = J("pelvis")[2], J("abdomen")[2], J("thorax")[2], J("upper_arm_right")
    trunk = V[(arms < 0.35) & (weight("head_and_neck") < 0.6)]
    wide = np.interp(trunk[:, 2], [sj[2] - 0.08, sj[2], sj[2] + 0.055, cj, cj + 0.03], [0.150, 0.150, 0.118, 0.080, 0.060])
    trunk = np.c_[trunk[:, 0], np.clip(trunk[:, 1], -wide, wide), trunk[:, 2]]
    h = np.linspace(-0.040, 0.040, 21)                                                             # the shoulder girdle: a bar from shoulder to shoulder
    e, a = np.sqrt(style["girdle_m"] ** 2 - h ** 2), np.linspace(0, 2 * np.pi, 24, endpoint=False)[:, None]
    bar = np.stack([sj[0] + e * np.cos(a), style["collar_y_m"] - 0.034 + e * np.sin(a), sj[2] + h + 0 * a], -1).reshape(-1, 3)
    yoke = np.vstack([trunk, bar, bar * [1, -1, 1]])
    add("shell", "thorax", loft(yoke, cj + 0.026, tj + 0.018, (0.030, 0.040), along=0.022, around=0.05, power=2.2, reach=(tj + 0.02, cj + 0.010)))
    add("shell", "pelvis", loft(trunk, lsj + 0.040, 0.800, (0.026, 0.090), along=0.012, power=2.2, reach=(0.86, lsj + 0.04)))
    waist = loft(trunk, tj + 0.070, lsj - 0.010, (0.05, 0.05), inset=0.007, along=0.022, power=2.2)
    low, high = (geom.smoothstep(waist[0][:, 2], *z)[:, None] for z in ((lsj, lsj + 0.080), (tj - 0.050, tj + 0.030)))
    n = len(low)                                                                                   # the waist is the one soft piece: its ends stay with the pelvis and the chest
    add("shell", (1 - low) * rigid(n, B, "pelvis") + low * (1 - high) * rigid(n, B, "abdomen") + low * high * rigid(n, B, "thorax"), waist)
    hn = V[(weight("head_and_neck") > 0.5) & (V[:, 0] < 0.03)]
    add("shell", "head_and_neck", loft(hn, 1.535, cj - 0.020, (0.02, 0.02), inset=0.003, reach=(1.455, 1.480), along=0.008))
    add("shell", "head_and_neck", head_solid(V[(weight("head_and_neck") > 0.9) & (V[:, 2] > 1.478)], np.array([0.0, 0.0, 1.585])))

    for s in SIDES:
        hip, knee, ankle = (J(f"{b}_{s}") for b in ("thigh", "shank", "foot"))
        P = V[(weight("thigh", "shank", "pelvis") > 0.6) & side[s] & (arms < 0.3)]
        add("shell", f"thigh_{s}", loft(P, hip[2] - 0.010, knee[2] + 0.012, (0.055, 0.028), reach=(knee[2] + 0.012, 0.80), power=2.2))
        P = V[(weight("thigh", "shank", "foot") > 0.6) & side[s]]
        add("shell", f"shank_{s}", loft(P, knee[2] - 0.012, ankle[2] + 0.024, (0.028, 0.020), power=2.2))
        add("joint", f"shank_{s}", ball(knee - [0.004, 0, 0], style["knee_m"]))
        add("joint", f"foot_{s}", ball(ankle + [-0.006, 0, 0.004], style["ankle_m"]))
        sh, el, wr = (J(f"{b}_{s}") for b in ("upper_arm", "forearm", "hand"))
        A = V[(arms > 0.6) & side[s]]
        out_y = np.sign(sh[1])
        q = style["collar_m"]                                                                      # the dark ring between the chest and the shoulder cap
        add("joint", "thorax", ball([sh[0], out_y * style["collar_y_m"], sh[2]], [q, 0.35 * q, q]))
        r = style["shoulder_m"]
        c = sh - [0, 0.004 * out_y, 0]                                                    # the shoulder cap: a ball that runs down into the arm
        ring = ball((0, 0, 0), 1.0, 2, 40)[0][40:80] * [1, 0.95, 0]
        cap = np.vstack([c + ring * np.interp(h, [-0.115, -0.045, 0], [0.75 * r, 0.96 * r, r]) + [0, 0, h] for h in np.arange(-0.115, 0.02, 0.004)])
        U = np.vstack([A[A[:, 2] < sh[2] - 0.125], cap])
        add("shell", f"upper_arm_{s}", loft(U, sh[2] + r, el[2] + 0.011, (r, 0.022), reach=(el[2] + 0.011, sh[2]), half=0.012, along=0.022))
        add("shell", f"forearm_{s}", loft(A, el[2] - 0.011, wr[2] + 0.018, (0.024, 0.014), power=2.2))
        add("joint", f"forearm_{s}", ball(el, style["elbow_m"]))
        add("joint", f"hand_{s}", ball(wr + [0, 0, 0.004], style["wrist_m"]))
    parts = []
    for kind, solids in out.items():
        n, vs, fs, ws = 0, [], [], []
        for b, v, f in solids:
            vs.append(v), fs.append(f + n), ws.append(rigid(len(v), B, b) if isinstance(b, str) else b)
            n += len(v)
        parts.append(Part(kind, np.vstack(vs), geom.triangles(np.vstack(fs)), np.vstack(ws), rgba=(*style[f"{kind}_rgb"], 1), specular=style[f"{kind}_specular"], shininess=0.45))
    # hands: the sculpt's own, evened out
    for s in SIDES:
        hand = (weight("hand") > 0.5) & side[s] & (V[:, 2] < J(f"hand_{s}")[2] - 0.004)
        f, used = geom.submesh(F, hand[F].all(1))
        v = clothes.blur(V[used], f, 0.0030) @ V[used]
        f, M = geom.catmull_clark(f, len(v))
        parts.append(Part(f"hand_{s}", M @ v, geom.triangles(f), rigid(M.shape[0], B, f"hand_{s}"), rgba=(*style["shell_rgb"], 1), specular=style["shell_specular"], shininess=0.45))
        P = B.V[(B.weight("foot", "toe") > 0.35) & (np.sign(B.V[:, 1]) == (-1 if s == "right" else 1))]
        S2 = clothes.shoe(P, J(f"foot_{s}"), J(f"toe_{s}")[0], len(B.bodies), B.col(f"foot_{s}"), B.col(f"toe_{s}"))
        for k, kind in (("upper", "shell"), ("sole", "joint")):
            sv, sq, sw, _ = S2[k]
            parts.append(Part(f"{k}_{s}", sv, geom.triangles(sq), sw, rgba=(*style[f"{kind}_rgb"], 1), specular=style[f"{kind}_specular"], shininess=0.45))
    return parts
