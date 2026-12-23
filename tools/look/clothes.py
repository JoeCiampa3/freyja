"""The figure's clothes: a long-sleeved top and leggings grown off the body, and lofted trainers. Every garment is a skin of its own that takes the
body's weights, so it moves with the model's bodies. The body under them is cut away: what a garment covers does not exist in the look."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import gaussian_filter1d
from scipy.spatial import cKDTree

from . import geom

FLOOR = 0.0


def blur(V, F, sigma):
    """The surface's Gaussian average over `sigma` m, as a row-stochastic matrix weighted by area, between points that face the same way: unlike the
    plain neighbour average it does not depend on how finely the sculptor meshed a feature."""
    from scipy import sparse
    n = geom.normals(V, F)
    T = geom.triangles(F)
    a = np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1)
    area = np.bincount(T.ravel(), np.repeat(a, 3), len(V))
    D = cKDTree(V).sparse_distance_matrix(cKDTree(V), 2.6 * sigma, output_type="coo_matrix")
    r, c = np.r_[D.row, np.arange(len(V))], np.r_[D.col, np.arange(len(V))]
    d = np.r_[D.data, np.zeros(len(V))]
    w = np.exp(-0.5 * (d / sigma) ** 2) * area[c] * np.clip((n[r] * n[c]).sum(1), 0, None) ** 2
    G = sparse.csr_matrix((w, (r, c)), shape=(len(V), len(V)))
    return sparse.diags(1.0 / np.asarray(G.sum(1)).ravel()) @ G


def shell(V, F, W, keep, offset, iters=20, relax=0.5, subdiv=1, soften=0.0, taut=None):
    """A garment over the faces `keep`: the body's surface without detail finer than `soften` m, drawn taut (averaging over `taut` m bridges the hollows) and never
    closer than `offset` (n,) m along its normal. Returns (V, F, W) after subdivision."""
    f, used = geom.submesh(F, keep)
    v, off = V[used], offset[used]
    A = geom.umbrella(f, len(used))
    G = blur(v, f, max(soften, 0.006))
    if soften:
        g = G @ v
        v = g + G @ (v - g)                                        # the second term gives back what the average shrinks
    if taut:
        G = blur(v, f, taut)
    nrm = geom.normals(v, f)
    edge = geom.boundary_vertices(f, len(used))
    p = v + nrm * off[:, None]
    for _ in range(iters):
        q = p + relax * (G @ p - p)
        q[edge] = p[edge]
        d = ((q - v) * nrm).sum(1)
        p = q + nrm * np.maximum(off - d, 0.0)[:, None]
    if taut:
        for _ in range(3):                                         # and a last even pass, free of the body
            q = G @ p
            p = p + 0.6 * (~edge)[:, None] * (q + G @ (p - q) - p)
    w = W[used]
    for _ in range(3):                                             # cloth bends a little softer than skin
        w = 0.5 * w + 0.5 * (A @ w)
    for _ in range(subdiv):
        f, S = geom.catmull_clark(f, len(p))
        p, w = S @ p, S @ w
    return p, f, w


def clip(T, field):
    """Cut a triangle mesh where `field` (n,) crosses zero, keeping field >= 0: (T2, S, on_cut); new points = S @ old points. A clean straight hem
    does not depend on where the mesh's edges run."""
    from scipy import sparse
    n = len(field)
    inside = field >= 0
    c = inside[T].sum(1)
    out, pairs = [T[c == 3]], {}

    def cut(a, b):
        lo, hi = np.minimum(a, b), np.maximum(a, b)
        return lo * n + hi
    need = []
    for want in (1, 2):
        t = T[c == want]
        k = np.argmax(inside[t] if want == 1 else ~inside[t], axis=1)                             # the lone corner first
        t = np.stack([t[np.arange(len(t)), (k + i) % 3] for i in range(3)], 1)
        e1, e2 = cut(t[:, 0], t[:, 1]), cut(t[:, 0], t[:, 2])
        need += [e1, e2]
        pairs[want] = (t, e1, e2)
    keys = np.unique(np.concatenate(need))
    at = lambda e: n + np.searchsorted(keys, e)                                                   # noqa: E731
    t, e1, e2 = pairs[1]
    out.append(np.stack([t[:, 0], at(e1), at(e2)], 1))
    t, e1, e2 = pairs[2]
    out += [np.stack([at(e1), t[:, 1], t[:, 2]], 1), np.stack([at(e1), t[:, 2], at(e2)], 1)]
    lo, hi = keys // n, keys % n
    f = field[lo] / (field[lo] - field[hi])
    m = len(keys)
    S = sparse.vstack([sparse.identity(n, format="csr"),
                       sparse.csr_matrix((np.r_[1 - f, f], (np.r_[np.arange(m), np.arange(m)], np.r_[lo, hi])), shape=(m, n))]).tocsr()
    T2 = np.vstack(out)
    used, inv = np.unique(T2, return_inverse=True)
    return inv.reshape(-1, 3), S[used], used >= n


def hem(V, T, on_cut, depth=0.0045):
    """Fold the cut edges inwards by `depth`, so a hem reads as cloth with a thickness: (V, T, source vertex of each)."""
    n = geom.normals(V, T)
    e = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
    e = e[on_cut[e].all(1)]
    lone = ~(cKDTree(np.sort(e, 1)).query(np.sort(e, 1), k=2)[0][:, 1] == 0)                      # an edge two triangles share is not a hem
    e = e[lone]
    b = np.unique(e)
    new = np.full(len(V), -1)
    new[b] = len(V) + np.arange(len(b))
    a, c = e[:, 0], e[:, 1]
    return np.vstack([V, V[b] - n[b] * depth]), np.vstack([T, np.c_[c, a, new[a]], np.c_[c, new[a], new[c]]]), np.r_[np.arange(len(V)), b]


def world_at(c0, axis, across, q, z):
    return np.c_[c0 + q[:, :1] * axis + q[:, 1:] * across, z]


# ---- the trainers --------------------------------------------------------------------------------------------------------------------------

def shoe(P, ankle, toe_x, nb, foot, toe, top=0.088, thick=0.0045, sole=0.024, slices=56, ring=48):
    """One trainer over the foot's vertices P (m, zero pose, sole on z = 0): {"upper", "sole", "laces"}: (V, F or T, W, extra). Each slice across
    the foot takes the support function of the foot's outline there (the toes read as one toe box), padded by `thick`."""
    P = P[P[:, 2] < top]
    xy = P[:, :2]
    c0 = xy.mean(0)
    axis = np.linalg.svd(xy - c0, full_matrices=False)[2][0]
    axis = axis * np.sign(axis[0])
    across = np.array([-axis[1], axis[0]])
    s, u, z = (xy - c0) @ axis, (xy - c0) @ across, P[:, 2]
    lo, hi = s.min() - thick, s.max() + thick + 0.004
    S = lo + (hi - lo) * (1 - np.cos(np.linspace(0, np.pi, slices))) / 2                          # finer at heel and toe
    S = 0.5 * S + 0.5 * np.linspace(lo, hi, slices)
    th = 2 * np.pi * np.arange(ring) / ring
    D = np.c_[np.cos(th), np.sin(th)]
    H, C = np.zeros((slices, ring)), np.zeros((slices, 2))
    inner = np.clip(S, s.min() + 0.012, s.max() - 0.012)
    for i, x in enumerate(inner):
        q = np.c_[u, z][np.abs(s - x) < 0.011]
        C[i] = [(q[:, 0].min() + q[:, 0].max()) / 2, 0.0]
        H[i] = ((q - C[i]) @ D.T).max(0)
    C[:, 0] = gaussian_filter1d(C[:, 0], 2.0, mode="nearest")
    # a toe box is taller than the toes: the hull with a flat ellipse (the larger of two support functions is the hull's, so it stays convex)
    H = np.maximum(H, np.sqrt((0.80 * np.maximum(H[:, :1], H[:, ring // 2:ring // 2 + 1]) * np.cos(th)) ** 2 + (0.037 * np.clip(np.sin(th), 0, 1)) ** 2))
    H = gaussian_filter1d(gaussian_filter1d(H, 2.6, axis=0, mode="nearest"), 2.0, axis=1, mode="wrap")
    dH = (np.roll(H, -1, 1) - np.roll(H, 1, 1)) / (2 * 2 * np.pi / ring)
    H = H + thick
    Y = C[:, :1] + H * np.cos(th) - dH * np.sin(th)
    Z = H * np.sin(th) + dH * np.cos(th)
    r = 0.030                                                                                     # the ends close over a rounded heel and toe
    e0, e1 = np.clip((S - lo) / r, 0, 1), np.clip((hi - S) / (1.7 * r), 0, 1)
    cap = np.sqrt(np.clip(1 - (1 - e0) ** 2, 0, 1)) * np.sqrt(np.clip(1 - (1 - e1) ** 2.8, 0, 1))
    cz = np.sqrt(np.clip(1 - (1 - e1) ** 2.6, 0, 1)) * (0.35 + 0.65 * np.sqrt(np.clip(1 - (1 - e0) ** 2, 0, 1)))
    Y = C[:, :1] + (Y - C[:, :1]) * cap[:, None]
    Z = np.maximum(Z * cz[:, None], 0.010)

    def world(sv, uv, zv):
        g = c0 + np.multiply.outer(sv, axis) + np.multiply.outer(uv, across)
        return np.concatenate([g, np.asarray(zv)[..., None]], -1)

    def weights(X):
        w = np.zeros((len(X), nb))
        t = geom.smoothstep(X[:, 0], toe_x - 0.016, toe_x + 0.016)
        w[:, toe], w[:, foot] = t, 1 - t
        return w

    spring = 0.012 * geom.smoothstep(S, hi - 0.080, hi) ** 1.5 + 0.004 * geom.smoothstep(-S, -lo - 0.03, -lo)
    lift = lambda z, i: z + spring[i] * np.clip(1 - z / 0.12, 0, 1)                               # noqa: E731
    i = np.repeat(np.arange(slices), ring).reshape(slices, ring)
    up = np.stack([world(S[k], Y[k], lift(Z[k], k)) for k in range(slices)])
    idx = np.arange(slices * ring).reshape(slices, ring)
    q = np.stack([idx[:-1], np.roll(idx, -1, 1)[:-1], np.roll(idx, -1, 1)[1:], idx[1:]], -1).reshape(-1, 4)
    upper = up.reshape(-1, 3)
    s_of, th_of = np.repeat(S, ring), np.tile(th, slices)

    # the sole: the upper's outline seen from above, pushed out a little and raised through a rounded profile
    from scipy.spatial import ConvexHull
    pts = np.c_[s_of, up[..., :2].reshape(-1, 2) @ across - c0 @ across]
    hull = pts[ConvexHull(pts).vertices]
    hull = np.vstack([hull, hull[:1]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(hull, axis=0), axis=1))]
    m = 120
    o = np.stack([np.interp(np.arange(m) / m * d[-1], d, hull[:, i]) for i in (0, 1)], 1)
    o = gaussian_filter1d(o, 1.6, axis=0, mode="wrap")
    g = np.roll(o, -1, 0) - np.roll(o, 1, 0)
    nrm = np.c_[g[:, 1], -g[:, 0]] / np.linalg.norm(g, axis=1, keepdims=True)
    mid = o.mean(0)
    prof = [(None, 0.0, 0.0), (None, 0.0, 0.5), (-0.008, 0.0, 1), (-0.0015, 0.0012, 1), (0.0030, 0.005, 1), (0.0036, 0.012, 1), (0.0030, sole - 0.003, 1),
            (0.0008, sole, 1), (-0.010, sole - 0.002, 1)]
    rows = []
    for push, zz, k in prof:
        at = mid + (o - mid) * k * 0.9 if push is None else o + nrm * push
        lft = 0.012 * geom.smoothstep(at[:, 0], hi - 0.080, hi) ** 1.5 + 0.004 * geom.smoothstep(-at[:, 0], -lo - 0.03, -lo)
        rows.append(world_at(c0, axis, across, at, zz + lft * (1 - zz / 0.12)))
    sole_v = np.concatenate(rows)
    idx = np.arange(len(prof) * m).reshape(len(prof), m)
    qs = np.stack([idx[:-1], np.roll(idx, -1, 1)[:-1], np.roll(idx, -1, 1)[1:], idx[1:]], -1).reshape(-1, 4)

    # laces: short bars over the instep, each on the upper's own surface
    tree = cKDTree(np.c_[s_of, th_of])
    s_ank = float((np.asarray(ankle[:2]) - c0) @ axis)
    bars = []
    for k in range(6):
        sc = s_ank + 0.046 + 0.0125 * k
        a = np.linspace(-1, 1, 15)
        _, j = tree.query(np.c_[np.full(15, sc), np.pi / 2 + a * (0.62 - 0.03 * k)], k=6)
        x = gaussian_filter1d(upper[j].mean(1), 1.0, axis=0, mode="nearest")
        nn = x - np.r_[c0 + axis * sc, 0.02]
        bars.append(x + nn / np.linalg.norm(nn, axis=1, keepdims=True) * 0.0012)
    LV, LT, _, _ = geom.tubes(np.array(bars), np.full(15, 0.0027), sides=6)
    return {"upper": (upper, q, weights(upper), np.c_[s_of - s_ank, th_of]), "sole": (sole_v, qs, weights(sole_v), sole_v[:, 2:]),
            "laces": (LV, LT, weights(LV), None)}
