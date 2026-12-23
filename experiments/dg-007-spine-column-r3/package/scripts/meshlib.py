"""Small mesh helpers for dg-007's twist fit (numpy and scipy only). Units mm.

read_obj        named objects from a Wavefront OBJ (global vertex indexing, polygons fanned to triangles)
sample_tris     points on triangles at a given spacing (barycentric grid)
voxelize        solid occupancy of a (nearly closed) triangle mesh: ray parity along x, y and z, majority of the three
slice_mesh      segments where a plane cuts a mesh
rotate          rotation of points about an axis line (Rodrigues)
cyl_sdist       signed distance from points to an annular cylinder solid given in axis coordinates
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import numpy as np


def sha12(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


def read_obj(path, keep=None):
    """{object name: (V (n,3) float, F (m,3) int)}; keep: optional predicate on the name."""
    verts, objs, cur = [], {}, None
    for line in Path(path).read_text(encoding="utf-8", errors="replace").splitlines():
        if line.startswith("v "):
            p = line.split()
            verts.append((float(p[1]), float(p[2]), float(p[3])))
        elif line.startswith("o ") or line.startswith("g "):
            cur = line[2:].strip()
            objs.setdefault(cur, [])
        elif line.startswith("f "):
            idx = [int(t.split("/")[0]) for t in line.split()[1:]]
            if cur is None:
                cur = "_default"
                objs.setdefault(cur, [])
            for k in range(1, len(idx) - 1):
                objs[cur].append((idx[0], idx[k], idx[k + 1]))
    V = np.asarray(verts, float)
    out = {}
    for name, faces in objs.items():
        if not faces or (keep is not None and not keep(name)):
            continue
        F = np.asarray(faces, int)
        F = np.where(F < 0, len(V) + F, F - 1)
        used, inv = np.unique(F, return_inverse=True)
        out[name] = (V[used], inv.reshape(F.shape))
    return out


def merge(meshes):
    vs, fs, n = [], [], 0
    for V, F in meshes:
        vs.append(V)
        fs.append(F + n)
        n += len(V)
    return np.vstack(vs), np.vstack(fs)


def crop(V, F, mask_fn):
    """Keep triangles whose centroid passes mask_fn((m,3) -> bool)."""
    keep = mask_fn(V[F].mean(axis=1))
    F2 = F[keep]
    used, inv = np.unique(F2, return_inverse=True)
    return V[used], inv.reshape(F2.shape)


def face_normals(V, F):
    n = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
    a = np.linalg.norm(n, axis=1)
    return n / np.maximum(a, 1e-12)[:, None], 0.5 * a


def sample_tris(V, F, spacing):
    """Points on every triangle, on a barycentric grid whose step is at most `spacing` along the longest edge."""
    T = V[F]
    e = np.max(np.linalg.norm(T[:, [1, 2, 0]] - T, axis=2), axis=1)
    m = np.maximum(1, np.ceil(e / spacing).astype(int))
    out = [V]
    for mm in np.unique(m):
        sel = T[m == mm]
        ij = [(i, j) for i in range(mm + 1) for j in range(mm + 1 - i)]
        b = np.array([(i / mm, j / mm, 1 - (i + j) / mm) for i, j in ij])
        out.append(np.einsum("kc,tcd->tkd", b, sel).reshape(-1, 3))
    return np.vstack(out)


def _parity(V, F, origin, shape, h, k):
    a, b = [i for i in range(3) if i != k]
    T = V[F]
    lo, hi = T.min(axis=1), T.max(axis=1)
    i0 = np.ceil((lo[:, a] - origin[a]) / h - 0.5).astype(int)
    i1 = np.floor((hi[:, a] - origin[a]) / h - 0.5).astype(int)
    j0 = np.ceil((lo[:, b] - origin[b]) / h - 0.5).astype(int)
    j1 = np.floor((hi[:, b] - origin[b]) / h - 0.5).astype(int)
    na, nb = np.maximum(i1 - i0 + 1, 0), np.maximum(j1 - j0 + 1, 0)
    cnt = na * nb
    tri = np.repeat(np.arange(len(F)), cnt)
    loc = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
    ia = i0[tri] + loc // np.maximum(nb[tri], 1)
    ib = j0[tri] + loc % np.maximum(nb[tri], 1)
    pa = origin[a] + (ia + 0.5) * h
    pb = origin[b] + (ib + 0.5) * h
    A, B, C = T[tri, 0], T[tri, 1], T[tri, 2]
    d = (B[:, a] - A[:, a]) * (C[:, b] - A[:, b]) - (C[:, a] - A[:, a]) * (B[:, b] - A[:, b])
    ok = np.abs(d) > 1e-12
    ds = np.where(ok, d, 1.0)
    u = ((pa - A[:, a]) * (C[:, b] - A[:, b]) - (C[:, a] - A[:, a]) * (pb - A[:, b])) / ds
    v = ((B[:, a] - A[:, a]) * (pb - A[:, b]) - (pa - A[:, a]) * (B[:, b] - A[:, b])) / ds
    inside = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (ia >= 0) & (ia < shape[a]) & (ib >= 0) & (ib < shape[b])
    pk = A[:, k] + u * (B[:, k] - A[:, k]) + v * (C[:, k] - A[:, k])
    c = np.clip(np.ceil((pk - origin[k]) / h - 0.5).astype(int), 0, shape[k])
    ext = list(shape)
    ext[k] += 1
    cntg = np.zeros(ext, np.int16)
    idx = [None, None, None]
    idx[a], idx[b], idx[k] = ia[inside], ib[inside], c[inside]
    np.add.at(cntg, tuple(idx), 1)
    occ = (np.cumsum(cntg, axis=k) % 2).astype(bool)
    sl = [slice(None)] * 3
    sl[k] = slice(0, shape[k])
    return occ[tuple(sl)]


def voxelize(V, F, origin, shape, h):
    """Occupancy of voxel centres origin + (i + 0.5) h. The grid is offset by a small fixed fraction of h so that no centre falls on a
    vertex plane. Parity along each axis, majority of the three (robust to the few boundary edges of the fitted meshes)."""
    o = np.asarray(origin, float) + h * np.array([1.37e-3, 2.91e-3, 4.43e-3])
    votes = sum(_parity(V, F, o, shape, h, k).astype(np.int8) for k in range(3))
    return votes >= 2


def slice_mesh(V, F, origin, normal):
    """(n, 2, 3) segments where the plane through origin with this normal cuts the mesh."""
    d = (V - origin) @ normal
    D = d[F]
    s = np.sign(D)
    s[s == 0] = 1
    cut = ~((s[:, 0] == s[:, 1]) & (s[:, 1] == s[:, 2]))
    T, D = V[F[cut]], D[cut]
    segs = []
    for (i, j) in ((0, 1), (1, 2), (2, 0)):
        di, dj = D[:, i], D[:, j]
        cross = (np.sign(di) != np.sign(dj)) & ~((di == 0) & (dj == 0))
        t = np.where(cross, di / np.where(cross, di - dj, 1), 0)
        p = T[:, i] + t[:, None] * (T[:, j] - T[:, i])
        segs.append(np.where(cross[:, None], p, np.nan))
    P = np.stack(segs, axis=1)
    out = []
    for row in P:
        q = row[~np.isnan(row[:, 0])]
        if len(q) >= 2:
            out.append(q[:2])
    return np.asarray(out).reshape(-1, 2, 3)


def rot_matrix(u, ang_rad):
    u = np.asarray(u, float) / np.linalg.norm(u)
    K = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
    return np.eye(3) + np.sin(ang_rad) * K + (1 - np.cos(ang_rad)) * K @ K


def rotate(P, point, u, ang_rad):
    R = rot_matrix(u, ang_rad)
    return (np.asarray(P) - point) @ R.T + point


def axis_coords(P, point, u):
    """(s, r): position along the axis from `point` and radial distance from the axis."""
    d = np.asarray(P) - point
    s = d @ u
    r = np.linalg.norm(d - s[:, None] * u, axis=1)
    return s, r


def cyl_sdist(s, r, s0, s1, r_in, r_out):
    """Signed distance in the (s, r) half-plane to the rectangle [s0, s1] x [r_in, r_out] (the annular solid): negative inside (depth)."""
    ds = np.maximum(s0 - s, s - s1)
    dr = np.maximum(r_in - r, r - r_out)
    out = np.hypot(np.maximum(ds, 0), np.maximum(dr, 0))
    inside = (ds <= 0) & (dr <= 0)
    return np.where(inside, np.maximum(ds, dr), out)


def cylinder_mesh(point, u, e1, s0, s1, r_out, r_in=0.0, n=72):
    """Closed annular (or solid) cylinder as triangles, for rendering."""
    e2 = np.cross(u, e1)
    t = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.cos(t)[:, None] * e1 + np.sin(t)[:, None] * e2
    V = []
    for s in (s0, s1):
        V.append(point + s * u + r_out * ring)
    for s in (s0, s1):
        V.append(point + s * u + max(r_in, 0.01) * ring)
    V = np.vstack(V)
    F = []
    oa, ob, ia, ib = 0, n, 2 * n, 3 * n
    for i in range(n):
        j = (i + 1) % n
        F += [(oa + i, oa + j, ob + j), (oa + i, ob + j, ob + i)]
        F += [(ia + i, ib + j, ia + j), (ia + i, ib + i, ib + j)]
        F += [(oa + i, ia + j, oa + j), (oa + i, ia + i, ia + j)]
        F += [(ob + i, ob + j, ib + j), (ob + i, ib + j, ib + i)]
    return V, np.asarray(F)
