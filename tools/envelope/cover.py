"""The skin cover by body region (memo 172; Joe, 2026-12-29: "by region everywhere"), in place of adr-0007 D4's flat 5 mm.

`data/envelope/skin_depth/skin-depths.csv` gives each region the depth of skin plus the fat of a lean athletic woman (capped at 10 mm; Joe's 7 mm over the
ribs), with its source and grade; `set_mm` holds Joe's own depth where it differs (the pelvis at 5 mm, memo 172c). `skin-regions.json` names the MakeHuman body vertices of each region; every export of the base mesh keeps that vertex order,
so the map carries to any later sculpt. A step between two regions is smoothed over the mesh's edges (SMOOTH_PASSES).

The inner skin is what stays outside every skin point's own ball: a point's margin is the least, over the skin, of (distance to the skin point less that point's
depth), with outside points counted negative. For one depth everywhere that is the signed distance less the depth, the old rule.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree

from . import field, meshio

TABLE = "data/envelope/skin_depth/skin-depths.csv"
REGIONS = "data/envelope/skin_depth/skin-regions.json"
SMOOTH_PASSES = 3              # of half the vertex and half the mean of its neighbours: about two edges, so no step stays between two regions
BIN_MM = 0.25                  # skin samples are grouped by depth in bins of this width, one tree a bin; the margin is good to half of it
GRID_MM = 2.0                  # the inside test's voxels
DEEP_MM = 14.0                 # deeper than this under the skin a grid's margins are interpolated (`on_grid`); past the greatest depth, so the inner skin itself is exact
FLAT_MESHES = ("freyja-body-v1", "freyja-body-v2", "freyja-body-v3")
SPACING_MM = 1.5               # skin sampling: a margin reads at most about spacing^2 / (2 x depth) long, 0.2 mm at 5 mm


def table(root, recommended=False) -> dict:
    """{region: the depth in use, mm}: Joe's setting (`set_mm`) where the table has one, else the recommended depth. recommended: that column alone."""
    with open(Path(root) / TABLE, newline="", encoding="utf-8") as fh:
        return {r["region"]: float((not recommended and r["set_mm"]) or r["recommended_mm"]) for r in csv.DictReader(fh)}


def region_list(regions: dict, n: int) -> list:
    """The region of every vertex 0..n-1; ValueError when a vertex has none or two."""
    out = [None] * n
    for name, ids in regions.items():
        for i in ids:
            if out[i] is not None:
                raise ValueError(f"vertex {i} is named twice: {out[i]} and {name}")
            out[i] = name
    missing = sum(r is None for r in out)
    if missing:
        raise ValueError(f"{missing} vertices have no region")
    return out


def regions(root) -> list:
    doc = json.loads((Path(root) / REGIONS).read_text(encoding="utf-8"))
    return region_list(doc["regions"], meshio.BODY_VERTICES)


def smooth(values, F, passes=SMOOTH_PASSES) -> np.ndarray:
    """`passes` times half the value and half the mean over the mesh neighbours."""
    n = len(values)
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]])
    a = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), (n, n)).tocsr()
    a.data[:] = 1.0
    deg = np.maximum(np.asarray(a.sum(axis=1)).ravel(), 1.0)
    out = np.asarray(values, float)
    for _ in range(passes):
        out = 0.5 * out + 0.5 * (a @ out) / deg
    return out


def vertex_depths(root, F, recommended=False) -> np.ndarray:
    t = table(root, recommended)
    return smooth([t[r] for r in regions(root)], np.asarray(F))


class Cover:
    """The cover field of a closed skin (V, F) with a depth at every vertex, in any frame."""

    def __init__(self, V, F, depth, spacing=SPACING_MM, watertight=True):
        self.V, self.F, self.depth = np.asarray(V, float), np.asarray(F), np.asarray(depth, float)
        if watertight and field.watertight(self.F)["boundary_edges"]:
            raise ValueError("the skin is not closed")
        P = field.sample_surface(np.c_[self.V, self.depth], self.F, spacing)      # the depth rides along as a fourth coordinate
        self.points, d = P[:, :3], P[:, 3]
        self.skin = cKDTree(self.points)
        b = np.floor(d / BIN_MM).astype(int)
        self.bins = [(float(d[b == k].mean()), cKDTree(self.points[b == k])) for k in np.unique(b)]
        self.d = d
        self.spacing, self._grid = spacing, None

    def distance(self, P) -> np.ndarray:
        """Unsigned distance to the skin."""
        return self.skin.query(np.atleast_2d(P), workers=-1)[0]

    def _winding(self, P) -> np.ndarray:
        """Inside the skin, by the solid angle of its triangles; blocks keep the memory flat."""
        T = self.V[self.F]
        out = np.empty(len(P))
        for i in range(0, len(P), 128):
            A = T[None] - P[i:i + 128, None, None]
            a, b, c = A[:, :, 0], A[:, :, 1], A[:, :, 2]
            la, lb, lc = (np.linalg.norm(x, axis=2) for x in (a, b, c))
            num = np.einsum("ijk,ijk->ij", a, np.cross(b, c))
            den = la * lb * lc + np.einsum("ijk,ijk->ij", a, b) * lc + np.einsum("ijk,ijk->ij", b, c) * la + np.einsum("ijk,ijk->ij", c, a) * lb
            out[i:i + 128] = np.arctan2(num, den).sum(axis=1)
        return np.abs(out) > np.pi

    def inside(self, P, distance=None) -> np.ndarray:
        """Inside the skin. A point farther from the skin than any point of its voxel can be from the voxel's centre is on the centre's side; the rest are counted
        exactly, by the winding number."""
        P = np.atleast_2d(np.asarray(P, float))
        d = self.distance(P) if distance is None else distance
        if self._grid is None:
            from skeleton import geometry as g
            o = self.V.min(0) - 2 * GRID_MM
            shape = tuple(np.ceil((self.V.max(0) + 2 * GRID_MM - o) / GRID_MM).astype(int))
            self._grid = o, g.voxel_inside(self.V, self.F, o, GRID_MM, shape)
        o, vox = self._grid
        i = np.floor((P - o) / GRID_MM).astype(int)
        there = np.all((i >= 0) & (i < vox.shape), axis=1)
        out = np.zeros(len(P), bool)
        out[there] = vox[tuple(i[there].T)]
        near = there & (d <= GRID_MM + self.spacing)                              # half a voxel's diagonal and the parity rays' offset come to 0.95 GRID_MM; the nearest sample adds its spacing
        if near.any():
            out[near] = self._winding(P[near])
        return out

    def margin(self, P, inside=None) -> np.ndarray:
        """The room left under the cover at P (n, 3), mm: positive inside the inner skin. Outside the skin it is minus (distance plus the nearest skin's depth)."""
        P = np.atleast_2d(np.asarray(P, float))
        dist, near = self.skin.query(P, workers=-1)
        ins = self.inside(P, dist) if inside is None else np.asarray(inside, bool)
        out = dist - self.d[near]
        for dep, tree in self.bins[::-1]:                                         # deepest first; the nearest skin is the least a bin can be away
            k = np.flatnonzero(dist - dep < out)
            if len(k):
                out[k] = np.minimum(out[k], tree.query(P[k], workers=-1)[0] - dep)
        if (~ins).any():
            out[~ins] = -(dist + self.d[near])[~ins]
        return out


def on_grid(C: Cover, o, h, sd, region) -> np.ndarray:
    """C's margin at the cell centres of a segment's grid (origin o, voxel h, skin distance sd). Exact on every cell of the region within DEEP_MM of the skin; deeper cells
    are interpolated from every second cell, where the margin is as smooth as the distance. Cells out of the region, or farther than that outside the skin, take
    sd less the greatest depth: nothing reads them but the interpolation at the region's edge."""
    sd = np.asarray(sd, float)
    out = sd - float(C.d.max())
    deep = region & (sd > DEEP_MM)
    near = ndimage.binary_dilation(region, iterations=2) & (np.abs(sd) <= DEEP_MM)
    centre = lambda idx: np.asarray(o, float) + h * (np.asarray(idx) + 0.5)
    if deep.any():
        coarse = np.stack(np.meshgrid(*[np.arange(0, n + 1, 2) for n in sd.shape], indexing="ij"), axis=-1)
        shape = coarse.shape[:3]
        used = ndimage.maximum_filter(np.pad(deep, [(0, 2)] * 3), size=5)[tuple(np.moveaxis(coarse, -1, 0))]        # the corners of the deep cells' coarse cells
        val = np.zeros(shape)
        val[used] = C.margin(centre(coarse[used]))
        idx = np.argwhere(deep)
        out[deep] = ndimage.map_coordinates(val, (idx / 2.0).T, order=1, mode="nearest")
    if near.any():
        out[near] = C.margin(centre(np.argwhere(near)), inside=sd[near] > 0)
    return out.astype(np.float32)


def depths_for(root, mesh_label: str, F):
    """The skin's depth at every vertex, or None for the sculpts that carry adr-0007 D4's one depth (v1 to v3)."""
    return None if Path(mesh_label).stem in FLAT_MESHES else vertex_depths(root, F)


def of_mesh(root, V, F, spacing=SPACING_MM, recommended=False) -> Cover:
    """The body's cover: the repo's region depths on the body (V, F), whose vertices are MakeHuman's in order."""
    return Cover(V, F, vertex_depths(root, F, recommended), spacing)
