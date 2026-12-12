"""Mesh, section and voxel helpers for the published-skeleton fit (memo 108). numpy and scipy only.

Frames: everything here works in the CAD workbench frame (ISB, mm: x anterior, y up, z right; `cad/workbench/params.json`), the frame of the
converted body mesh `cad/workbench/mesh/freyja-body-v3-workbench.obj`. BodyParts3D comes in as x to the body's left, y posterior, z up, mm.
"""
from __future__ import annotations

import struct
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import Delaunay

# BodyParts3D (x left, y posterior, z up) -> ISB (x anterior, y up, z right): (x, y, z) -> (-y, z, -x). A proper rotation (det +1).
BP3D_TO_ISB = np.array([[0.0, -1.0, 0.0],
                        [0.0, 0.0, 1.0],
                        [-1.0, 0.0, 0.0]])


def bp3d_to_isb(v):
    return np.asarray(v, float) @ BP3D_TO_ISB.T


# ---------------------------------------------------------------- reading and writing
def read_stl(path):
    """Binary or ASCII STL -> (vertices, faces), vertices merged on 1e-4 mm."""
    b = Path(path).read_bytes()
    n = struct.unpack("<I", b[80:84])[0] if len(b) >= 84 else -1
    if 84 + 50 * n == len(b):
        a = np.frombuffer(b[84:84 + 50 * n], dtype=np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")]))
        tri = a["v"].astype(float).reshape(-1, 3)
    elif b.lstrip()[:5].lower() == b"solid":
        rows = [ln.split()[1:4] for ln in b.decode("ascii", "replace").splitlines() if ln.lstrip().startswith("vertex")]
        tri = np.array(rows, float)
        if len(tri) % 3:
            raise ValueError(f"{Path(path).name}: an ASCII STL facet without three vertices")
    else:
        raise ValueError(f"{Path(path).name}: not an STL")
    v, inv = np.unique(tri.round(4), axis=0, return_inverse=True)
    return v, inv.reshape(-1, 3)


def components(v, f):
    """The mesh's connected pieces (faces sharing a vertex), each as (vertices, faces), largest by face count first."""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    f = np.asarray(f)
    rows = np.r_[f[:, 0], f[:, 1], f[:, 2]]
    cols = np.r_[f[:, 1], f[:, 2], f[:, 0]]
    n, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(len(v), len(v))), directed=False)
    flab = lab[f[:, 0]]
    out = []
    for c in np.argsort(-np.bincount(flab, minlength=n)):
        ff = f[flab == c]
        if not len(ff):
            continue
        used = np.unique(ff)
        remap = np.full(len(v), -1)
        remap[used] = np.arange(len(used))
        out.append((np.asarray(v)[used], remap[ff]))
    return out


def read_obj(path):
    """OBJ -> (vertices, triangles); polygons are fanned."""
    V, F = [], []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                V.append([float(t) for t in line.split()[1:4]])
            elif line.startswith("f "):
                idx = [int(t.split("/")[0]) - 1 for t in line.split()[1:]]
                F += [[idx[0], idx[k], idx[k + 1]] for k in range(1, len(idx) - 1)]
    return np.array(V, float), np.array(F, int)


def write_obj(path, groups, header):
    """groups: [(name, vertices, faces)], one `o` object each; header: comment lines. 0.01 mm, LF."""
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        for line in header:
            fh.write(f"# {line}\n")
        base = 1
        for name, v, f in groups:
            fh.write(f"o {name}\n")
            fh.write("".join(f"v {p[0]:.2f} {p[1]:.2f} {p[2]:.2f}\n" for p in v))
            fh.write("".join(f"f {t[0]} {t[1]} {t[2]}\n" for t in np.asarray(f) + base))
            base += len(v)


# ---------------------------------------------------------------- closed-mesh measures
def mesh_volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def mesh_area(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1).sum())


def decimate(v, f, cell):
    """Vertex clustering on a `cell` mm grid: merged vertices at their mean, degenerate and repeated faces dropped."""
    key = np.floor(v / cell).astype(np.int64)
    uk, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.ravel()
    nv = np.zeros((len(uk), 3))
    np.add.at(nv, inv, v)
    nv /= np.bincount(inv)[:, None]
    nf = inv[f]
    nf = nf[(nf[:, 0] != nf[:, 1]) & (nf[:, 1] != nf[:, 2]) & (nf[:, 0] != nf[:, 2])]
    keep = np.sort(np.unique(np.sort(nf, 1), axis=0, return_index=True)[1])
    nf = nf[keep]
    used = np.unique(nf)
    remap = np.full(len(nv), -1)
    remap[used] = np.arange(len(used))
    return nv[used], remap[nf]


def sphere_fit(P):
    """Least-squares sphere through points: (centre, radius)."""
    A = np.c_[2 * P, np.ones(len(P))]
    s = np.linalg.lstsq(A, (P ** 2).sum(1), rcond=None)[0]
    c = s[:3]
    return c, float(np.sqrt(s[3] + c @ c))


# ---------------------------------------------------------------- horizontal sections (y = h)
def section_loops(V, F, h):
    """Closed loops of the section y = h, chained by mesh edge, each an (n, 2) array of (x, z)."""
    d = V[:, 1] - h
    d = np.where(d == 0, 1e-9, d)
    s = d[F] > 0
    Fm = F[s.any(1) & ~s.all(1)]
    if not len(Fm):
        return []
    E = np.stack([np.sort(Fm[:, [a, b]], 1) for a, b in ((0, 1), (1, 2), (2, 0))], 1)
    cross = (d[E[:, :, 0]] > 0) != (d[E[:, :, 1]] > 0)
    pairs = E[cross].reshape(-1, 2, 2)
    n = len(V) + 1
    uk, inv = np.unique((pairs[:, :, 0].astype(np.int64) * n + pairs[:, :, 1]).ravel(), return_inverse=True)
    inv = inv.reshape(-1, 2)
    ea, eb = uk // n, uk % n
    t = d[ea] / (d[ea] - d[eb])
    P = (V[ea] + (V[eb] - V[ea]) * t[:, None])[:, [0, 2]]
    adj = [[] for _ in range(len(uk))]
    for a, b in inv:
        adj[a].append(b)
        adj[b].append(a)
    seen = np.zeros(len(uk), bool)
    out = []
    for s0 in range(len(uk)):
        if seen[s0]:
            continue
        loop, prev, cur = [s0], -1, s0
        seen[s0] = True
        while True:
            nxt = [k for k in adj[cur] if k != prev and not seen[k]]
            if not nxt:
                break
            prev, cur = cur, nxt[0]
            seen[cur] = True
            loop.append(cur)
        if len(loop) >= 8:
            out.append(P[loop])
    return out


def loop_area(L):
    x, z = L[:, 0], L[:, 1]
    return 0.5 * abs(np.dot(x, np.roll(z, 1)) - np.dot(z, np.roll(x, 1)))


def loop_contains(L, p):
    x, z = L[:, 0], L[:, 1]
    x2, z2 = np.roll(x, -1), np.roll(z, -1)
    dz = np.where(z2 != z, z2 - z, 1e-30)
    c = ((z > p[1]) != (z2 > p[1])) & (p[0] < (x2 - x) * (p[1] - z) / dz + x)
    return bool(c.sum() % 2)


def torso_loop(V, F, h):
    """The torso's outer skin at height h: the largest section loop that contains a point of the midline (so a separate arm loop never wins,
    and an inner surface never beats the outer one)."""
    Ls = section_loops(V, F, h)
    if not Ls:
        return None
    allp = np.vstack(Ls)
    mid = allp[np.abs(allp[:, 1]) < 15][:, 0]
    best = None
    for xc in (np.linspace(mid.min(), mid.max(), 9)[1:-1] if len(mid) else []):
        for L in Ls:
            if loop_contains(L, (xc, 0.0)) and (best is None or loop_area(L) > loop_area(best)):
                best = L
    return best


def midline_extent(L):
    """(front, back): the largest and smallest x where the loop crosses z = 0."""
    A, B = L, np.roll(L, -1, 0)
    c = (A[:, 1] * B[:, 1]) <= 0
    den = np.where(A[c, 1] != B[c, 1], A[c, 1] - B[c, 1], 1.0)
    x = A[c, 0] + (B[c, 0] - A[c, 0]) * (A[c, 1] / den)
    return float(x.max()), float(x.min())


def polar(L, c, thetas):
    """Nearest crossing radius from centre c (x, z) along each angle (0 = anterior, 90 deg = right); nan where the ray misses."""
    A = L - c
    e = np.roll(L, -1, axis=0) - L
    out = []
    for th in thetas:
        d = np.array([np.cos(th), np.sin(th)])
        den = d[0] * e[:, 1] - d[1] * e[:, 0]
        with np.errstate(divide="ignore", invalid="ignore"):
            t = (A[:, 0] * e[:, 1] - A[:, 1] * e[:, 0]) / den
            u = (A[:, 0] * d[1] - A[:, 1] * d[0]) / den
        ok = (t > 0) & (u >= 0) & (u <= 1) & np.isfinite(t)
        out.append(t[ok].min() if ok.any() else np.nan)
    return np.array(out)


# ---------------------------------------------------------------- voxels
@dataclass(frozen=True)
class Grid:
    o: np.ndarray          # lower corner, mm
    h: float               # cell, mm
    shape: tuple

    def centres(self, axis):
        return self.o[axis] + self.h * (np.arange(self.shape[axis]) + 0.5)

    def litres(self, mask):
        return float(mask.sum() * self.h ** 3 / 1e6)


def voxel_inside(v, f, o, h, shape):
    """Cells of the grid o + h (i + 1/2) inside a closed mesh, by the parity of +x ray crossings (vectorised over triangles)."""
    nx, ny, nz = shape
    T = np.asarray(v, float)[np.asarray(f)]
    jy, jz = 0.1234 * h, 0.0567 * h          # irrational-ish offsets keep the rays off mesh vertices and edges
    y = T[:, :, 1] - (o[1] + jy)
    z = T[:, :, 2] - (o[2] + jz)
    j0 = np.ceil(y.min(1) / h - 0.5).astype(int)
    j1 = np.floor(y.max(1) / h - 0.5).astype(int)
    k0 = np.ceil(z.min(1) / h - 0.5).astype(int)
    k1 = np.floor(z.max(1) / h - 0.5).astype(int)
    nj, nk = np.clip(j1 - j0 + 1, 0, None), np.clip(k1 - k0 + 1, 0, None)
    cnt = nj * nk
    keep = cnt > 0
    T, j0, k0, nk, cnt = T[keep], j0[keep], k0[keep], nk[keep], cnt[keep]
    inside = np.zeros((ny * nz, nx + 1), np.int8)
    if len(T):
        ti = np.repeat(np.arange(len(T)), cnt)
        off = np.arange(cnt.sum()) - np.repeat(np.cumsum(cnt) - cnt, cnt)
        J, K = j0[ti] + off // nk[ti], k0[ti] + off % nk[ti]
        Y, Z = o[1] + jy + h * (J + 0.5), o[2] + jz + h * (K + 0.5)
        P0, P1, P2 = T[ti, 0], T[ti, 1], T[ti, 2]
        den = (P1[:, 1] - P0[:, 1]) * (P2[:, 2] - P0[:, 2]) - (P2[:, 1] - P0[:, 1]) * (P1[:, 2] - P0[:, 2])
        with np.errstate(divide="ignore", invalid="ignore"):
            l1 = ((Y - P0[:, 1]) * (P2[:, 2] - P0[:, 2]) - (P2[:, 1] - P0[:, 1]) * (Z - P0[:, 2])) / den
            l2 = ((P1[:, 1] - P0[:, 1]) * (Z - P0[:, 2]) - (Y - P0[:, 1]) * (P1[:, 2] - P0[:, 2])) / den
            ok = (den != 0) & (l1 >= 0) & (l2 >= 0) & (l1 + l2 <= 1) & (J >= 0) & (J < ny) & (K >= 0) & (K < nz)
        X = P0[ok, 0] + l1[ok] * (P1[ok, 0] - P0[ok, 0]) + l2[ok] * (P2[ok, 0] - P0[ok, 0])
        xi = np.clip(np.ceil((X - o[0]) / h - 0.5).astype(int), 0, nx)
        np.add.at(inside, (J[ok] * nz + K[ok], xi), 1)
    filled = (np.cumsum(inside, axis=1)[:, :nx] % 2).astype(bool)
    return filled.reshape(ny, nz, nx).transpose(2, 0, 1)


def grow(mask, grid, t):
    """Cells within t mm of the mask (the mask itself when t is 0)."""
    if t <= 0:
        return mask
    return ndimage.distance_transform_edt(~mask) * grid.h <= t


def section_hull(points, grid, half):
    """For each grid row in y: the 2D convex hull (x, z) of the points within `half` mm of that height, as cells."""
    xc, yc, zc = grid.centres(0), grid.centres(1), grid.centres(2)
    Xg, Zg = np.meshgrid(xc, zc, indexing="ij")
    Q = np.c_[Xg.ravel(), Zg.ravel()]
    m = np.zeros(grid.shape, bool)
    for j, y in enumerate(yc):
        P = points[np.abs(points[:, 1] - y) < half][:, [0, 2]]
        if len(P) < 4:
            continue
        P = P[:: max(1, len(P) // 4000)]
        try:
            D = Delaunay(P)
        except Exception:      # collinear or too few distinct points: no hull at this row
            continue
        m[:, j, :] = (D.find_simplex(Q) >= 0).reshape(len(xc), len(zc))
    return m
