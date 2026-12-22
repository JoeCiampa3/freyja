"""Mesh tools for the look: an OBJ with its texture coordinates, Catmull-Clark subdivision as a matrix, smoothing, tubes. Imports no mujoco."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy import sparse


def read_obj_uv(path):
    """(V (n, 3), VT (m, 2), F (k, 4), FT (k, 4)) of an all-quad OBJ, in file units, 0-based."""
    v, vt, f, ft = [], [], [], []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("v "):
            v.append([float(t) for t in line.split()[1:4]])
        elif line.startswith("vt "):
            vt.append([float(t) for t in line.split()[1:3]])
        elif line.startswith("f "):
            c = [t.split("/") for t in line.split()[1:]]
            if len(c) != 4:
                raise ValueError(f"{path}: a face with {len(c)} corners; the look reads quads only")
            f.append([int(t[0]) - 1 for t in c])
            ft.append([int(t[1]) - 1 for t in c])
    return np.array(v), np.array(vt), np.array(f), np.array(ft)


def _edges(F):
    """(edge ends (e, 2), the edge id of each face corner (k, 4): corner i's edge runs to corner i + 1, faces per edge)."""
    a, b = F.ravel(), np.roll(F, -1, axis=1).ravel()
    lo, hi = np.minimum(a, b), np.maximum(a, b)
    E, inv, count = np.unique(np.c_[lo, hi], axis=0, return_inverse=True, return_counts=True)
    return E, inv.reshape(F.shape), count


def _split(F, fe, n, ne):
    fp = n + ne + np.arange(len(F))
    return np.stack([np.stack([F[:, i], n + fe[:, i], fp, n + fe[:, (i + 3) % 4]], 1) for i in range(4)], 1).reshape(-1, 4)


def _coo(rows, cols, vals, shape):
    return sparse.csr_matrix((np.concatenate([np.broadcast_to(v, np.shape(r)).ravel() for v, r in zip(vals, rows)]),
                              (np.concatenate([np.ravel(r) for r in rows]), np.concatenate([np.ravel(c) for c in cols]))), shape=shape)


def linear_split(F, n):
    """Each quad into four with no smoothing (texture coordinates): (F2, S), new points = S @ old points."""
    E, fe, _ = _edges(F)
    ne, k = len(E), len(F)
    S = _coo([np.arange(n), n + np.arange(ne), n + np.arange(ne), np.repeat(n + ne + np.arange(k), 4)],
             [np.arange(n), E[:, 0], E[:, 1], F.ravel()], [1.0, 0.5, 0.5, 0.25], (n + ne + k, n))
    return _split(F, fe, n, ne), S


def catmull_clark(F, n):
    """One Catmull-Clark step on quads, open boundaries kept as curves: (F2, S), new points = S @ old points."""
    E, fe, count = _edges(F)
    ne, k = len(E), len(F)
    _, L = linear_split(F, n)
    face = L[n + ne:]
    inner = count == 2
    rows, cols = np.repeat(np.arange(k), 4), fe.ravel()
    ef = sparse.csr_matrix((np.ones(4 * k), (cols, rows)), shape=(ne, k))                       # edge <- its faces
    mid = L[n:n + ne]
    edge = sparse.diags(np.where(inner, 0.5, 1.0)) @ mid + sparse.diags(np.where(inner, 0.25, 0.0)) @ ef @ face
    vf = sparse.csr_matrix((np.ones(4 * k), (F.ravel(), rows)), shape=(n, k))
    val = np.maximum(np.asarray(vf.sum(1)).ravel(), 1.0)
    ve = sparse.csr_matrix((np.ones(2 * ne), (np.r_[E[:, 0], E[:, 1]], np.r_[np.arange(ne), np.arange(ne)])), shape=(n, ne))
    nedge = np.maximum(np.asarray(ve.sum(1)).ravel(), 1.0)
    B = ve @ sparse.diags((~inner).astype(float))
    nb = np.asarray(B.sum(1)).ravel()
    interior = nb == 0
    I = sparse.identity(n, format="csr")
    smooth = sparse.diags(1.0 / val ** 2) @ vf @ face + sparse.diags(2.0 / (val * nedge)) @ ve @ mid + sparse.diags((val - 3.0) / val) @ I
    bound = 0.5 * I + sparse.diags(0.5 / np.maximum(nb, 1.0)) @ B @ mid                         # 3/4 P + 1/8 of each boundary neighbour
    vert = sparse.diags(interior.astype(float)) @ smooth + sparse.diags((~interior).astype(float)) @ bound
    return _split(F, fe, n, ne), sparse.vstack([vert, edge, face]).tocsr()


def triangles(F):
    return np.concatenate([F[:, [0, 1, 2]], F[:, [0, 2, 3]]])


def normals(V, F):
    T = triangles(F) if F.shape[1] == 4 else F
    n = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
    out = np.zeros_like(V)
    for i in range(3):
        np.add.at(out, T[:, i], n)
    return out / np.maximum(np.linalg.norm(out, axis=1, keepdims=True), 1e-12)


def umbrella(F, n):
    """The row-normalised neighbour average matrix."""
    E, _, _ = _edges(F)
    A = sparse.csr_matrix((np.ones(2 * len(E)), (np.r_[E[:, 0], E[:, 1]], np.r_[E[:, 1], E[:, 0]])), shape=(n, n))
    return sparse.diags(1.0 / np.maximum(np.asarray(A.sum(1)).ravel(), 1.0)) @ A


def boundary_vertices(F, n):
    E, _, c = _edges(F)
    m = np.zeros(n, bool)
    m[E[c == 1].ravel()] = True
    return m


def submesh(F, keep_faces):
    """(faces renumbered, the old index of each new vertex) of the kept faces."""
    G = F[keep_faces]
    used, inv = np.unique(G, return_inverse=True)
    return inv.reshape(G.shape), used


def weld_uv(F, FT):
    """One index per (vertex, texture vertex) pair: (faces, vertex of each, texture vertex of each)."""
    pairs, inv = np.unique(np.c_[F.ravel(), FT.ravel()], axis=0, return_inverse=True)
    return inv.reshape(F.shape), pairs[:, 0], pairs[:, 1]


def tubes(P, radius, sides=3, flat=1.0, side_dir=None):
    """Tapered tubes along curves: P (s, k, 3), radius (s, k) or (k,); flat < 1 squashes them across `side_dir` (s, k, 3), the surface
    normal the strand lies on. Returns (V, T, strand of each vertex, length fraction of each vertex)."""
    s, k, _ = P.shape
    r = np.broadcast_to(radius, (s, k))
    t = np.gradient(P, axis=1)
    t /= np.maximum(np.linalg.norm(t, axis=2, keepdims=True), 1e-9)
    up = np.broadcast_to(np.array([0.0, 0.0, 1.0]) if side_dir is None else side_dir, P.shape)
    b = np.cross(t, up)
    b /= np.maximum(np.linalg.norm(b, axis=2, keepdims=True), 1e-9)
    n = np.cross(b, t)
    a = 2 * np.pi * np.arange(sides) / sides
    V = P[:, :, None] + r[:, :, None, None] * (np.cos(a)[:, None] * b[:, :, None] + flat * np.sin(a)[:, None] * n[:, :, None])
    idx = np.arange(s * k * sides).reshape(s, k, sides)
    q0, q1, q2, q3 = idx[:, :-1], np.roll(idx, -1, 2)[:, :-1], np.roll(idx, -1, 2)[:, 1:], idx[:, 1:]
    T = np.concatenate([np.stack([q0, q1, q2], -1).reshape(-1, 3), np.stack([q0, q2, q3], -1).reshape(-1, 3)])
    strand = np.repeat(np.arange(s), k * sides)
    frac = np.tile(np.repeat(np.linspace(0, 1, k), sides), s)
    return V.reshape(-1, 3), T, strand, frac


def raster(uv_corners, values, size, samples=12):
    """Values (k, 4, c) at quad corners painted over the texels their texture quads cover: (image (size, size, c), covered mask). Row 0 is v = 1
    (the image's top)."""
    a = (np.arange(samples) + 0.5) / samples
    s, t = [x.ravel() for x in np.meshgrid(a, a)]
    B = np.stack([(1 - s) * (1 - t), s * (1 - t), s * t, (1 - s) * t], 1)
    c = values.shape[2]
    acc, cnt = np.zeros((size * size, c)), np.zeros(size * size)
    for i in range(0, len(values), 20000):
        uv = np.einsum("qc,kcd->kqd", B, uv_corners[i:i + 20000]).reshape(-1, 2)
        x = np.einsum("qc,kcd->kqd", B, values[i:i + 20000]).reshape(-1, c)
        j = np.clip(((1 - uv[:, 1]) * size).astype(int), 0, size - 1) * size + np.clip((uv[:, 0] * size).astype(int), 0, size - 1)
        cnt += np.bincount(j, minlength=size * size)
        for d in range(c):
            acc[:, d] += np.bincount(j, x[:, d], minlength=size * size)
    m = cnt > 0
    acc[m] /= cnt[m, None]
    return acc.reshape(size, size, c), m.reshape(size, size)


def fill_holes(img, mask):
    """Every uncovered texel takes the nearest covered one's value, so no seam shows the background."""
    from scipy.ndimage import distance_transform_edt
    i = distance_transform_edt(~mask, return_distances=False, return_indices=True)
    return img[i[0], i[1]]


def smoothstep(x, a, b):
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)
