"""Per-level geometry of Freyja's spine, T7/8 to L5/S1, measured from the fitted meshes.

Usage: python levels.py [--mesh-dir DIR] [--out FILE] [--figure FILE]

Inputs (all in mm, frame x anterior, y up, z right; meshes decimated to about 2 mm):
  freyja-skeleton-discs.obj   the intervertebral discs (objects "T9-T10_intervertebral_disc" ...)
  freyja-skeleton-lumbar.obj  L2 to L5
  freyja-ribcage-spine.obj    C7, T1 to T12, L1
  freyja-skeleton-pelvis.obj  the sacrum ("sacrum_(NIH_3D_female)")
  data/skeleton/spine_column.json  body centres and spinous tips per vertebra (reused, not recomputed)

A "level" is the joint between vertebra U (above) and L (below): T7/8 ... L5/S1.

Disc (block "disc"), from the disc mesh alone:
  centre_mm      area-weighted centroid of the disc's surface.
  normal         smallest principal axis of the area-weighted surface covariance (the direction of
                 least extent), flipped to point up (+y).
  tilt_deg       signed sagittal angle from +y to the normal, positive when the normal's top leans
                 backward (toward -x): atan2(-n_x, n_y).
  Local frame    n = normal; ap = the unit vector in the x-y plane perpendicular to n, pointing
                 anterior; ml = ap x n (equal to +z up to the normal's small z component, kept so the
                 frame is orthonormal). Local coordinates are reported as [ap, n, ml] in mm with the
                 origin at the disc centre; a point behind the centre has negative ap.
  depth_mm, width_mm   1st to 99th percentile span of the disc's vertices along ap and ml.
  half_depth_ant_mm / half_depth_post_mm   99th percentile of ap, and minus the 1st percentile.
  thickness_mm   the footprint is rasterised on a 0.5 mm grid in (ap, ml); each triangle is
                 projected and every grid point it covers gets that triangle's height along n.
                 Local height = max - min of the heights at a grid point (cells hit at least twice).
                 mean = mean local height over the footprint (= volume / footprint area of the
                 raster); median also given; anterior / posterior = mean local height in the front
                 and back third of the ap span. volume_mm3 = signed-volume sum of the mesh, a check.
  footprint_area_mm2   area of the convex hull of the vertices projected on the (ap, ml) plane.

Endplates (block "endplates"): surface samples (each triangle sampled at about 0.5 mm; decimation
  leaves flat endplates with vertices only at the rim) of the vertebra within 3 mm of the disc face
  (beyond a plane fitted to the disc's upper or lower surface heights; 2 mm of overlap allowed), no
  more than 10 mm behind the disc's posterior edge and within the disc's half width + 6 mm.
  posterior_ap_mm = 1st percentile of ap of the face proper on the mid-line (|ml| < 8 mm, outward
  normal within 37 deg of pointing at the disc; the thoracic laminae's upper edges also lie in the
  band, which is why the band alone is not used; the rounded rim is excluded, so about 1 mm short).
  anterior_ap_mm = 99th percentile of ap of the band points in front of that; depth = anterior -
  posterior; width = 1st to 99th percentile of ml of the band points at least 3 mm in front of the
  posterior wall (clear of the pedicle roots).

Levers and gaps (block "local", level frame):
  anterior_rim_ap_mm   smaller of U's and L's endplate anterior_ap_mm.
  posterior_wall_ap_mm mean of U's and L's endplate posterior_ap_mm (disc's if an endplate fails).
  canal          per vertebra (U, L; not the sacrum): the mesh is cut by the plane through the
                 vertebra's body centre perpendicular to its axis, the mean of the normals of the
                 discs above and below it. The body centre used is the mid-point of those two disc
                 centres, not spine_column.json's body_centre_mm: on these meshes that point lies
                 3 to 19 mm anterior of the L2 to L5 bodies' own front-35 % centroid (it misses the
                 L4 and L5 bodies), so it cannot be the section origin; column.spine_column_check
                 reports the offsets. The section's segments are drawn on a
                 0.25 mm grid; empty space reached from the border is "outside"; the enclosed empty
                 component behind the body centre near the mid-line (|ml| of its centroid < 6 mm),
                 not containing the body centre, largest by area, is the canal. If none, the wall is
                 dilated by 0.25 mm steps up to 1 mm (closing gaps up to 2 mm), the canal grown back
                 by the same amount, and a note says so. centre_ap_mm (vertebra frame, from the body
                 centre), ap/ml diameters (pixel extents), inscribed_diameter_mm (twice the largest
                 distance-transform value), lamina_ap_mm (back of the canal on the mid-line),
                 lamina_back_ap_mm (first outside pixel behind it on the mid-line; at body-centre
                 height this can be the spinous root rather than the lamina). centre_local and
                 lamina_local_ap_mm give the same points in the level frame.
  spinous        tip_local of U and L (spine_column.json tips in the level frame), and
                 tip_local_mesh, the same rule (most posterior vertex) on these meshes. gap: closest
                 distance between U's and L's surfaces (each triangle sampled on a barycentric grid,
                 spacing about 0.5 mm) among points behind the level's lamina line by more than 5 mm
                 and within |ml| < 8 mm; mid-point of the closest pair in local coordinates.
                 signed_gap_mm: for each sample of one bone within 3 mm of the other, its offset
                 along the other's nearest outward normal; if the most negative is below -0.5 mm
                 (one sample spacing) the bones interpenetrate by about that much and it is
                 reported, else signed_gap_mm = gap_mm. The lamina line is the mean of U's and L's
                 lamina_local_ap_mm (posterior wall - 15 mm if neither canal was found).
  facets         left (ml < 0) and right (ml > 0): closest pair between U's and L's sampled surfaces
                 among points with 6 < |ml| < 30 mm and ap < posterior_wall_ap_mm; gap, signed gap,
                 mid-point and the unit vector from L's point to U's point, all local. When the gap
                 is under one sample spacing (touching or overlapping) the joining line is noise and
                 the direction is the mean outward normal of L's samples within 2 mm of the contact
                 instead (direction_source says which). patch_centroid_local and patch_extent_mm:
                 centroid and [ap, n, ml] extent of U's samples within gap + 1 mm of L (the contact
                 patch); where the bones overlap the closest pair is an arbitrary point of the
                 patch, so the patch centroid is the better facet location. For L5/S1 L is the
                 sacrum.
  transverse     per vertebra and side, the vertex of largest |ml| in the level frame and its ap.
                 Skipped for the sacrum.

Column (block "column" and per vertebra):
  pitch_mm       distance between consecutive disc centres, top to bottom; arc_from_l5s1_mm the
                 cumulative length of the disc-centre polyline measured from L5/S1.
  sacrum         S1 endplate: sacrum vertices within 3 mm below the L5/S1 disc's lower face and in
                 front of the disc's posterior edge; centroid, smallest principal axis (up), tilt.
  vertebrae      body_height_mm = distance between the disc centres above and below minus half of
                 each disc's mean thickness; bone_volume_mm3 from the signed-volume sum;
                 mass_if_solid_g at 1.25 g/cm3. Boundary and non-manifold edge counts are reported;
                 a mesh with any is not closed and its volume is approximate (flagged).

Rounding: mm, mm2, mm3, g and deg to 0.1; unit vectors to 0.001. Deterministic; no timestamps, no
absolute paths.
"""

import argparse
import hashlib
import json
import math
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import ConvexHull, cKDTree

REPO = Path(__file__).resolve().parents[4]
DEFAULT_MESH_DIR = "experiments/dg-005-spine-column/inputs/meshes"
DEFAULT_OUT = "experiments/dg-005-spine-column/package/data/levels.json"
DEFAULT_FIGURE = "experiments/dg-005-spine-column/package/figures/levels.png"
SPINE_COLUMN = "data/skeleton/spine_column.json"

OBJ_FILES = [
    "freyja-skeleton-discs.obj",
    "freyja-skeleton-lumbar.obj",
    "freyja-ribcage-spine.obj",
    "freyja-skeleton-pelvis.obj",
]

VERTEBRA_OBJECTS = {
    "T6": "sixth_thoracic_vertebra",
    "T7": "seventh_thoracic_vertebra",
    "T8": "eighth_thoracic_vertebra",
    "T9": "ninth_thoracic_vertebra",
    "T10": "tenth_thoracic_vertebra",
    "T11": "eleventh_thoracic_vertebra",
    "T12": "twelfth_thoracic_vertebra",
    "L1": "first_lumbar_vertebra",
    "L2": "second_lumbar_vertebra",
    "L3": "third_lumbar_vertebra",
    "L4": "fourth_lumbar_vertebra",
    "L5": "fifth_lumbar_vertebra",
    "S": "sacrum_(NIH_3D_female)",
}

LEVELS = [
    ("T7/8", "T7", "T8"),
    ("T8/9", "T8", "T9"),
    ("T9/10", "T9", "T10"),
    ("T10/11", "T10", "T11"),
    ("T11/12", "T11", "T12"),
    ("T12/L1", "T12", "L1"),
    ("L1/2", "L1", "L2"),
    ("L2/3", "L2", "L3"),
    ("L3/4", "L3", "L4"),
    ("L4/5", "L4", "L5"),
    ("L5/S1", "L5", "S"),
]
VERTEBRAE = ["T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]

DENSITY_G_PER_MM3 = 1.25e-3
ENDPLATE_BAND_MM = 3.0
ENDPLATE_OVERLAP_MM = 2.0
DISC_GRID_MM = 0.5
CANAL_GRID_MM = 0.25
SAMPLE_SPACING_MM = 0.5


# ---------------------------------------------------------------- mesh input

def read_obj(path):
    """Return {object name: (vertices (n, 3), faces (m, 3) indexing those vertices)}.

    OBJ indices are global and 1-based (negative = relative); polygons are fanned into triangles.
    """
    vertices = []
    faces = {}
    order = []
    current = None
    with open(path, "r", encoding="utf-8") as handle:
        for line in handle:
            if line.startswith("v "):
                vertices.append([float(t) for t in line.split()[1:4]])
            elif line.startswith("o "):
                current = line[2:].strip()
                faces[current] = []
                order.append(current)
            elif line.startswith("f "):
                idx = []
                for token in line.split()[1:]:
                    i = int(token.split("/")[0])
                    idx.append(i - 1 if i > 0 else len(vertices) + i)
                for k in range(1, len(idx) - 1):
                    faces[current].append([idx[0], idx[k], idx[k + 1]])
    vertices = np.array(vertices, dtype=float)
    meshes = {}
    for name in order:
        f = np.array(faces[name], dtype=int)
        used, inverse = np.unique(f, return_inverse=True)
        meshes[name] = (vertices[used], inverse.reshape(f.shape))
    return meshes


def sha12(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()[:12]


# ---------------------------------------------------------------- small geometry helpers

def unit(v):
    v = np.asarray(v, dtype=float)
    return v / np.linalg.norm(v)


def triangle_areas_centroids(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    areas = 0.5 * np.linalg.norm(np.cross(b - a, c - a), axis=1)
    return areas, (a + b + c) / 3.0


def signed_volume(v, f):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6.0)


def edge_defects(f):
    """(boundary edges, non-manifold edges) of a triangle mesh."""
    edges = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1)
    _, counts = np.unique(edges, axis=0, return_counts=True)
    return int((counts == 1).sum()), int((counts > 2).sum())


def surface_pca(v, f):
    """Area-weighted centroid and principal axes (columns, largest extent first) of a surface."""
    areas, cents = triangle_areas_centroids(v, f)
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    centre = (areas[:, None] * cents).sum(axis=0) / areas.sum()
    # second moment of each triangle about the centre: exact for a uniform triangle
    p, q, r = a - centre, b - centre, c - centre
    s = p + q + r
    m = (np.einsum("ni,nj->nij", s, s) + np.einsum("ni,nj->nij", p, p)
         + np.einsum("ni,nj->nij", q, q) + np.einsum("ni,nj->nij", r, r)) / 12.0
    cov = (areas[:, None, None] * m).sum(axis=0) / areas.sum()
    evals, evecs = np.linalg.eigh(cov)
    return centre, evecs[:, ::-1]


def frame_from_normal(n):
    """Orthonormal (n, ap, ml) with ap in the x-y plane, perpendicular to n, pointing anterior."""
    n = unit(n)
    ap = unit([n[1], -n[0], 0.0])
    if ap[0] < 0:
        ap = -ap
    ml = unit(np.cross(ap, n))
    return n, ap, ml


def tilt_deg(n):
    return math.degrees(math.atan2(-n[0], n[1]))


def to_local(points, origin, frame):
    """Points (k, 3) or (3,) to [ap, n, ml] in the frame (n, ap, ml) at origin."""
    n, ap, ml = frame
    d = np.asarray(points, dtype=float) - origin
    return np.stack([d @ ap, d @ n, d @ ml], axis=-1)


def sample_surface(v, f, keep=None):
    """Points on the surface: each triangle sampled on a barycentric grid of about 0.5 mm."""
    if keep is not None:
        f = f[keep]
    if len(f) == 0:
        return np.zeros((0, 3)), np.zeros((0, 3))
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    cross = np.cross(b - a, c - a)
    normals = cross / np.maximum(np.linalg.norm(cross, axis=1), 1e-12)[:, None]
    longest = np.max(np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1),
                               np.linalg.norm(a - c, axis=1)]), axis=0)
    steps = np.clip(np.ceil(longest / SAMPLE_SPACING_MM), 1, 20).astype(int)
    chunks = []
    chunk_normals = []
    for k in np.unique(steps):
        weights = []
        for i in range(k + 1):
            for j in range(k + 1 - i):
                weights.append((i / k, j / k, 1.0 - (i + j) / k))
        w = np.array(weights)
        s = steps == k
        pts = (w[:, 0][None, :, None] * a[s][:, None, :] + w[:, 1][None, :, None] * b[s][:, None, :]
               + w[:, 2][None, :, None] * c[s][:, None, :])
        chunks.append(pts.reshape(-1, 3))
        chunk_normals.append(np.repeat(normals[s], len(w), axis=0))
    return np.concatenate(chunks), np.concatenate(chunk_normals)


def closest_pair(p, q):
    """Indices and distance of the closest pair between point sets p and q."""
    tree = cKDTree(q)
    dist, idx = tree.query(p)
    i = int(np.argmin(dist))
    return i, int(idx[i]), float(dist[i])


# ---------------------------------------------------------------- disc

def measure_disc(v, f):
    centre, axes = surface_pca(v, f)
    n = axes[:, 2]
    if n[1] < 0:
        n = -n
    frame = frame_from_normal(n)
    local = to_local(v, centre, frame)
    ap_lo, ap_hi = np.percentile(local[:, 0], [1, 99])
    ml_lo, ml_hi = np.percentile(local[:, 2], [1, 99])

    # height raster over the footprint
    tri = local[f]
    g = DISC_GRID_MM
    ap0 = local[:, 0].min() - g
    ml0 = local[:, 2].min() - g
    n_ap = int(math.ceil((local[:, 0].max() - ap0) / g)) + 2
    n_ml = int(math.ceil((local[:, 2].max() - ml0) / g)) + 2
    hi = np.full((n_ap, n_ml), -np.inf)
    lo = np.full((n_ap, n_ml), np.inf)
    hits = np.zeros((n_ap, n_ml), dtype=int)
    for t in tri:
        x, h, y = t[:, 0], t[:, 1], t[:, 2]
        det = (x[1] - x[0]) * (y[2] - y[0]) - (x[2] - x[0]) * (y[1] - y[0])
        if abs(det) < 1e-9:
            continue
        i0 = max(int(math.floor((x.min() - ap0) / g)), 0)
        i1 = min(int(math.ceil((x.max() - ap0) / g)), n_ap - 1)
        j0 = max(int(math.floor((y.min() - ml0) / g)), 0)
        j1 = min(int(math.ceil((y.max() - ml0) / g)), n_ml - 1)
        ii, jj = np.meshgrid(np.arange(i0, i1 + 1), np.arange(j0, j1 + 1), indexing="ij")
        px = ap0 + ii * g
        py = ml0 + jj * g
        l1 = ((x[1] - px) * (y[2] - py) - (x[2] - px) * (y[1] - py)) / det
        l2 = ((x[2] - px) * (y[0] - py) - (x[0] - px) * (y[2] - py)) / det
        l3 = 1.0 - l1 - l2
        inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
        if not inside.any():
            continue
        hv = l1 * h[0] + l2 * h[1] + l3 * h[2]
        ci, cj, ch = ii[inside], jj[inside], hv[inside]
        np.maximum.at(hi, (ci, cj), ch)
        np.minimum.at(lo, (ci, cj), ch)
        np.add.at(hits, (ci, cj), 1)
    covered = hits >= 2
    height = np.where(covered, hi - lo, np.nan)
    ap_cells = ap0 + np.arange(n_ap) * g
    ml_cells = ml0 + np.arange(n_ml) * g
    AP, ML = np.meshgrid(ap_cells, ml_cells, indexing="ij")
    third = (ap_hi - ap_lo) / 3.0
    front = covered & (AP > ap_hi - third)
    back = covered & (AP < ap_lo + third)

    # planes through the upper and lower surface heights: h = a + b*ap + c*ml
    design = np.stack([np.ones(covered.sum()), AP[covered], ML[covered]], axis=1)
    top_plane = np.linalg.lstsq(design, hi[covered], rcond=None)[0]
    bottom_plane = np.linalg.lstsq(design, lo[covered], rcond=None)[0]

    hull = ConvexHull(local[:, [0, 2]])
    disc = {
        "centre_mm": centre,
        "normal": n,
        "tilt_deg": tilt_deg(n),
        "depth_mm": ap_hi - ap_lo,
        "width_mm": ml_hi - ml_lo,
        "half_depth_ant_mm": ap_hi,
        "half_depth_post_mm": -ap_lo,
        "thickness_mm": {
            "mean": float(np.nanmean(height)),
            "median": float(np.nanmedian(height)),
            "anterior": float(height[front].mean()),
            "posterior": float(height[back].mean()),
        },
        "footprint_area_mm2": float(hull.volume),
        "raster_area_mm2": float(covered.sum() * g * g),
        "volume_mm3": signed_volume(v, f),
    }
    return disc, frame, top_plane, bottom_plane


# ---------------------------------------------------------------- endplates

def measure_endplate(v, f, centre, frame, plane, side, disc):
    """Endplate of the vertebra facing the disc. side = +1 for the vertebra above, -1 below.

    Uses surface samples, not vertices: decimation leaves a flat endplate with vertices only at
    its rim, so vertices alone cannot show where the body's back wall is.
    """
    keep = near_triangles(v, f, centre, frame, (-30.0, 30.0), 1e9)
    samples, normals = sample_surface(v, f, keep)
    loc = to_local(samples, centre, frame)
    nrm = to_local(normals, np.zeros(3), frame)
    face = plane[0] + plane[1] * loc[:, 0] + plane[2] * loc[:, 2]
    beyond = side * (loc[:, 1] - face)
    keep = (beyond > -ENDPLATE_OVERLAP_MM) & (beyond < ENDPLATE_BAND_MM)
    keep &= loc[:, 0] > -disc["half_depth_post_mm"] - 10.0
    keep &= np.abs(loc[:, 2]) < 0.5 * disc["width_mm"] + 6.0
    # the endplate face proper: outward normal within about 37 deg of pointing at the disc
    facing = keep & (-side * nrm[:, 1] > 0.8) & (np.abs(loc[:, 2]) < 8.0)
    if keep.sum() < 20 or facing.sum() < 20:
        return None
    # posterior wall: back edge of the face on the mid-line (behind it, in the same band, the
    # thoracic laminae's upper edges can lie within 3 mm of the disc plane, so the band alone
    # cannot be used); the face excludes the rounded rim, so this is about 1 mm short
    posterior = float(np.percentile(loc[facing, 0], 1))
    pts = loc[keep & (loc[:, 0] >= posterior - 1.0)]
    anterior = float(np.percentile(pts[:, 0], 99))
    body = pts[pts[:, 0] > posterior + 3.0]
    ml_lo, ml_hi = np.percentile(body[:, 2], [1, 99])
    return {
        "anterior_ap_mm": anterior,
        "posterior_ap_mm": posterior,
        "endplate_depth_mm": anterior - posterior,
        "endplate_width_mm": float(ml_hi - ml_lo),
        "n_samples": int(len(pts)),
    }


# ---------------------------------------------------------------- canal

def section_segments(v, f, origin, normal):
    """Segments (k, 2, 3) where the plane through origin with this normal cuts the mesh."""
    d = (v - origin) @ normal
    da, db, dc = d[f[:, 0]], d[f[:, 1]], d[f[:, 2]]
    segs = []
    for t in np.nonzero((np.minimum(np.minimum(da, db), dc) < 0)
                        & (np.maximum(np.maximum(da, db), dc) > 0))[0]:
        idx = f[t]
        pts = []
        for i, j in ((0, 1), (1, 2), (2, 0)):
            di, dj = d[idx[i]], d[idx[j]]
            if (di < 0) != (dj < 0):
                s = di / (di - dj)
                pts.append(v[idx[i]] + s * (v[idx[j]] - v[idx[i]]))
        if len(pts) == 2:
            segs.append(pts)
    return np.array(segs)


CANAL_OFFSETS_MM = [0.0, 1.0, -1.0, 2.0, -2.0, 3.0, -3.0, 4.0, -4.0, 5.0, -5.0, 6.0, -6.0]


def measure_canal(v, f, body_centre, axis):
    """Canal in the section through the body centre; if it is open there even with 2 mm gaps
    closed, the plane is moved along the axis in 1 mm steps (up to 10 mm) and the move is noted."""
    frame = frame_from_normal(axis)
    for offset in CANAL_OFFSETS_MM:
        origin = body_centre + offset * frame[0]
        found = canal_in_section(v, f, origin, frame)
        if found is not None:
            out, centre3, lamina3 = found
            out["section_offset_mm"] = offset
            if offset:
                moved = ("canal open in the section through the body centre; section moved %+.0f mm "
                         "along the axis (+ = up)" % offset)
                out["note"] = moved if out["note"] is None else moved + "; " + out["note"]
            # report ap relative to the body centre, as asked (the move is along the axis only)
            return out, centre3, lamina3
    return ({"note": "no closed canal in sections within 6 mm of the body centre, even with 2 mm "
                     "gaps closed (the lamina and the pedicles are not cut by one plane)",
             "section_offset_mm": None}, None, None)


def canal_in_section(v, f, body_centre, frame):
    segs = section_segments(v, f, body_centre, frame[0])
    if len(segs) == 0:
        return None
    seg2 = to_local(segs.reshape(-1, 3), body_centre, frame)[:, [0, 2]].reshape(-1, 2, 2)
    g = CANAL_GRID_MM
    lo = seg2.reshape(-1, 2).min(axis=0) - 2.0
    hi = seg2.reshape(-1, 2).max(axis=0) + 2.0
    shape = tuple((np.ceil((hi - lo) / g)).astype(int) + 1)
    wall = np.zeros(shape, dtype=bool)
    for a, b in seg2:
        k = int(math.ceil(np.linalg.norm(b - a) / (g * 0.4))) + 1
        s = np.linspace(0.0, 1.0, k)[:, None]
        p = a + s * (b - a)
        ij = np.round((p - lo) / g).astype(int)
        wall[ij[:, 0], ij[:, 1]] = True
    ap_axis = lo[0] + np.arange(shape[0]) * g
    ml_axis = lo[1] + np.arange(shape[1]) * g
    centre_ij = tuple(np.round((np.zeros(2) - lo) / g).astype(int))
    mid_j = int(np.argmin(np.abs(ml_axis)))

    for r in range(0, 5):
        w = ndimage.binary_dilation(wall, iterations=r) if r else wall
        labels, count = ndimage.label(~w)
        border = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0],
                                               labels[:, -1]]))) - {0}
        body_label = labels[centre_ij]
        best = None
        for lab in range(1, count + 1):
            if lab in border or lab == body_label:
                continue
            ii, jj = np.nonzero(labels == lab)
            area = len(ii) * g * g
            c_ap = ap_axis[ii].mean()
            c_ml = ml_axis[jj].mean()
            ap_span = ap_axis[ii].max() - ap_axis[ii].min()
            ml_span = ml_axis[jj].max() - ml_axis[jj].min()
            on_midline = bool((jj == mid_j).any())
            # a canal: behind the body centre, on the mid-line, roughly centred, and of canal size
            # (larger spans are the space between a body and a separate lamina band)
            if (c_ap < -10.0 and abs(c_ml) < 4.0 and on_midline and 40.0 < area < 600.0
                    and ap_span < 30.0 and ml_span < 35.0):
                if best is None or area > best[0]:
                    best = (area, lab)
        if best is None:
            continue
        hole = labels == best[1]
        if r:
            hole = ndimage.binary_dilation(hole, iterations=r) & ~wall
        outside = np.isin(labels, list(border))
        if r:
            outside = ndimage.binary_dilation(outside, iterations=r) & ~wall
        ii, jj = np.nonzero(hole)
        dist = ndimage.distance_transform_edt(hole) * g
        out = {
            "centre_ap_mm": float(ap_axis[ii].mean()),
            "centre_ml_mm": float(ml_axis[jj].mean()),
            "ap_diameter_mm": float(ap_axis[ii].max() - ap_axis[ii].min() + g),
            "ml_diameter_mm": float(ml_axis[jj].max() - ml_axis[jj].min() + g),
            "inscribed_diameter_mm": float(2.0 * dist.max()),
            "area_mm2": float(len(ii) * g * g),
            "lamina_ap_mm": None,
            "lamina_back_ap_mm": None,
            "note": None,
        }
        if r:
            out["note"] = ("canal not closed in the section; wall dilated by %.2f mm "
                           "(gaps up to %.1f mm closed), canal grown back by the same" % (r * g, 2 * r * g))
        column = np.nonzero(hole[:, mid_j])[0]
        if len(column):
            i_back = int(column.min())
            out["lamina_ap_mm"] = float(ap_axis[i_back] - g / 2)
            behind = np.nonzero(outside[:i_back, mid_j])[0]
            if len(behind):
                out["lamina_back_ap_mm"] = float(ap_axis[int(behind.max())] + g / 2)
        centre3 = body_centre + out["centre_ap_mm"] * frame[1] + out["centre_ml_mm"] * frame[2]
        lamina3 = None
        if out["lamina_ap_mm"] is not None:
            lamina3 = body_centre + out["lamina_ap_mm"] * frame[1]
        return out, centre3, lamina3
    return None


# ---------------------------------------------------------------- per level, posterior elements

def near_triangles(v, f, centre, frame, n_range, ap_max):
    _, cents = triangle_areas_centroids(v, f)
    loc = to_local(cents, centre, frame)
    return (loc[:, 1] > n_range[0]) & (loc[:, 1] < n_range[1]) & (loc[:, 0] < ap_max)


def closest_in_region(pu, nu, pl, nl, mask_u, mask_l):
    """Closest pair between the U and L samples in the masks, and a signed gap.

    signed_gap: for every sample of one bone, the offset to its nearest sample of the other along
    that sample's outward normal; the most negative value over both bones if any is below -0.5 mm
    (one sample spacing: the surfaces interpenetrate by about that much), else the gap.
    """
    a, b = pu[mask_u], pl[mask_l]
    if len(a) == 0 or len(b) == 0:
        return None
    i, j, d = closest_pair(a, b)
    # only pairs closer than 3 mm: further apart, the nearest sample can sit on the far side of
    # the other bone and its normal says nothing about inside or outside
    dist_l, idx_l = cKDTree(b).query(a)
    into_l = np.einsum("ij,ij->i", a - b[idx_l], nl[mask_l][idx_l])[dist_l < 3.0]
    dist_u, idx_u = cKDTree(a).query(b)
    into_u = np.einsum("ij,ij->i", b - a[idx_u], nu[mask_u][idx_u])[dist_u < 3.0]
    deepest = float(min(np.append(into_l, d).min(), np.append(into_u, d).min()))
    signed = deepest if deepest < -SAMPLE_SPACING_MM else d
    return a[i], b[j], d, signed


# ---------------------------------------------------------------- rounding and output

UNIT_KEYS = {"normal", "direction", "n", "ap", "ml"}


def rounded(obj, key=None):
    if isinstance(obj, dict):
        return {k: rounded(val, k) for k, val in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [rounded(x, key) for x in list(obj)]
    if isinstance(obj, (float, np.floating)):
        digits = 3 if key in UNIT_KEYS else 1
        value = round(float(obj), digits)
        return 0.0 if value == 0 else value
    if isinstance(obj, np.integer):
        return int(obj)
    return obj


def compute(mesh_dir, spine_column_path):
    mesh_dir = Path(mesh_dir)
    meshes = {}
    inputs = {}
    for name in OBJ_FILES:
        path = mesh_dir / name
        inputs[name] = sha12(path)
        meshes.update(read_obj(path))
    inputs["spine_column.json"] = sha12(spine_column_path)
    column_data = json.loads(Path(spine_column_path).read_text(encoding="utf-8"))
    sc = {row["level"]: row for row in column_data["levels"]}

    def bone(label):
        return meshes[VERTEBRA_OBJECTS[label]]

    def disc_name(upper, lower):
        lower = "S1" if lower == "S" else lower
        return "%s-%s_intervertebral_disc" % (upper, lower)

    # discs T6-T7 ... L5-S1
    chain = ["T6"] + VERTEBRAE + ["S"]
    discs = {}
    for upper, lower in zip(chain[:-1], chain[1:]):
        v, f = meshes[disc_name(upper, lower)]
        discs[(upper, lower)] = measure_disc(v, f)

    # canal per vertebra; the section passes through the mid-point of the two disc centres (see
    # the docstring: spine_column.json's body centres miss the L4 and L5 bodies of these meshes)
    canals = {}
    section_origin = {}
    spine_column_check = []
    for k, label in enumerate(VERTEBRAE):
        above = discs[(chain[k], label)][0]
        below = discs[(label, chain[k + 2])][0]
        axis = unit(above["normal"] + below["normal"])
        origin = (above["centre_mm"] + below["centre_mm"]) / 2.0
        section_origin[label] = origin
        v, f = bone(label)
        canals[label] = measure_canal(v, f, origin, axis)
        # the same rules as tools/skeleton/fit.py body_centre and spine_column's tip, on these meshes
        x0, x1 = v[:, 0].min(), v[:, 0].max()
        front = v[(v[:, 0] > x1 - 0.35 * (x1 - x0)) & (np.abs(v[:, 2]) < 25.0)]
        spine_column_check.append({
            "vertebra": label,
            "body_centre_offset_mm": np.array(sc[label]["body_centre_mm"]) - front.mean(axis=0),
            "spinous_tip_offset_mm": np.array(sc[label]["spinous_tip"]["mm"])
            - v[int(np.argmin(v[:, 0]))],
            "body_centre_minus_disc_midpoint_mm": np.array(sc[label]["body_centre_mm"]) - origin,
        })

    levels = []
    for name, upper, lower in LEVELS:
        disc, frame, top_plane, bottom_plane = discs[(upper, lower)]
        c = disc["centre_mm"]
        vu, fu = bone(upper)
        vl, fl = bone(lower)
        ep_u = measure_endplate(vu, fu, c, frame, top_plane, +1, disc)
        ep_l = measure_endplate(vl, fl, c, frame, bottom_plane, -1, disc)
        endplates = {"upper": ep_u, "lower": ep_l, "note": None}
        if ep_u is None or ep_l is None:
            endplates["note"] = "endplate selection failed; disc footprint is the estimate"
        rims = [e["anterior_ap_mm"] for e in (ep_u, ep_l) if e]
        walls = [e["posterior_ap_mm"] for e in (ep_u, ep_l) if e]
        anterior_rim = min(rims) if rims else disc["half_depth_ant_mm"]
        posterior_wall = float(np.mean(walls)) if walls else -disc["half_depth_post_mm"]

        # canals of U and L in the level frame
        canal_block = {}
        lamina_aps = []
        for role, label in (("upper", upper), ("lower", lower)):
            if label == "S":
                canal_block[role] = {"note": "sacrum: skipped"}
                continue
            data, centre3, lamina3 = canals[label]
            entry = dict(data)
            if centre3 is not None:
                entry["centre_local"] = to_local(centre3, c, frame)
            if lamina3 is not None:
                entry["lamina_local_ap_mm"] = float(to_local(lamina3, c, frame)[0])
                lamina_aps.append(entry["lamina_local_ap_mm"])
            canal_block[role] = entry
        lamina_line = float(np.mean(lamina_aps)) if lamina_aps else posterior_wall - 15.0

        # surface samples of U and L near this level
        sel_u = near_triangles(vu, fu, c, frame, (-15.0, 80.0), posterior_wall + 2.0)
        sel_l = near_triangles(vl, fl, c, frame, (-80.0, 15.0), posterior_wall + 2.0)
        pu, nu = sample_surface(vu, fu, sel_u)
        pl, nl = sample_surface(vl, fl, sel_l)
        pu, nu = to_local(pu, c, frame), to_local(nu, np.zeros(3), frame)
        pl, nl = to_local(pl, c, frame), to_local(nl, np.zeros(3), frame)

        spin = closest_in_region(pu, nu, pl, nl,
                                 (pu[:, 0] < lamina_line - 5.0) & (np.abs(pu[:, 2]) < 8.0),
                                 (pl[:, 0] < lamina_line - 5.0) & (np.abs(pl[:, 2]) < 8.0))
        spinous = {
            "tip_local": {
                "upper": to_local(np.array(sc[upper]["spinous_tip"]["mm"]), c, frame)
                if upper in sc else None,
                "lower": to_local(np.array(sc[lower]["spinous_tip"]["mm"]), c, frame)
                if lower in sc else None,
            },
            "tip_local_mesh": {
                "upper": to_local(vu[int(np.argmin(vu[:, 0]))], c, frame),
                "lower": to_local(vl[int(np.argmin(vl[:, 0]))], c, frame) if lower != "S" else None,
            },
            "gap_mm": spin[2] if spin else None,
            "signed_gap_mm": spin[3] if spin else None,
            "gap_mid_local": (spin[0] + spin[1]) / 2 if spin else None,
            "region_ap_below_mm": lamina_line - 5.0,
        }

        facets = {}
        for side, sign in (("left", -1.0), ("right", 1.0)):
            mu = (pu[:, 0] < posterior_wall) & (sign * pu[:, 2] > 6.0) & (sign * pu[:, 2] < 30.0)
            mlo = (pl[:, 0] < posterior_wall) & (sign * pl[:, 2] > 6.0) & (sign * pl[:, 2] < 30.0)
            pair = closest_in_region(pu, nu, pl, nl, mu, mlo)
            if pair is None:
                facets[side] = None
                continue
            a, b, d, signed = pair
            # the contact patch: U's samples within 1 mm of L's surface (or inside it); with
            # overlapping bones the closest pair is an arbitrary point of this patch
            dist_ul, _ = cKDTree(pl[mlo]).query(pu[mu])
            patch = pu[mu][dist_ul < d + 1.0]
            if d > SAMPLE_SPACING_MM:
                direction, source = unit(a - b), "joining line, lower to upper"
            else:
                # touching or overlapping: the joining line is noise; use the lower bone's mean
                # outward normal within 2 mm of the contact instead
                near = mlo & (np.linalg.norm(pl - b, axis=1) < 2.0)
                direction, source = unit(nl[near].mean(axis=0)), "lower bone's surface normal"
            facets[side] = {
                "gap_mm": d,
                "signed_gap_mm": signed,
                "mid_local": (a + b) / 2,
                "patch_centroid_local": patch.mean(axis=0),
                "patch_extent_mm": np.ptp(patch, axis=0),
                "direction": direction,
                "direction_source": source,
            }

        transverse = {}
        for role, label, vv in (("upper", upper, vu), ("lower", lower, vl)):
            if label == "S":
                transverse[role] = None
                continue
            loc = to_local(vv, c, frame)
            il = int(np.argmin(loc[:, 2]))
            ir = int(np.argmax(loc[:, 2]))
            transverse[role] = {
                "left": {"ml_mm": float(loc[il, 2]), "ap_mm": float(loc[il, 0])},
                "right": {"ml_mm": float(loc[ir, 2]), "ap_mm": float(loc[ir, 0])},
            }

        levels.append({
            "level": name,
            "upper": upper,
            "lower": "S1" if lower == "S" else lower,
            "disc": disc,
            "frame": {"n": frame[0], "ap": frame[1], "ml": frame[2]},
            "endplates": endplates,
            "local": {
                "anterior_rim_ap_mm": anterior_rim,
                "posterior_wall_ap_mm": posterior_wall,
                "canal": canal_block,
                "spinous": spinous,
                "facets": facets,
                "transverse": transverse,
            },
        })

    # column bookkeeping
    centres = [lv["disc"]["centre_mm"] for lv in levels]
    pitches = [float(np.linalg.norm(a - b)) for a, b in zip(centres[:-1], centres[1:])]
    arc = [0.0]
    for p in reversed(pitches):
        arc.insert(0, arc[0] + p)
    for k, lv in enumerate(levels):
        lv["pitch_below_mm"] = pitches[k] if k < len(pitches) else None
        lv["arc_from_l5s1_mm"] = arc[k]

    # S1 endplate from the sacrum
    disc, frame, _, bottom_plane = discs[("L5", "S")]
    vs, fs = bone("S")
    loc = to_local(vs, disc["centre_mm"], frame)
    face = bottom_plane[0] + bottom_plane[1] * loc[:, 0] + bottom_plane[2] * loc[:, 2]
    below = face - loc[:, 1]
    keep = (below > -ENDPLATE_OVERLAP_MM) & (below < ENDPLATE_BAND_MM)
    keep &= (loc[:, 0] > -disc["half_depth_post_mm"]) & (np.abs(loc[:, 2]) < 0.5 * disc["width_mm"])
    pts = vs[keep]
    sacrum = {"n_vertices": int(len(pts))}
    if len(pts) >= 20:
        s_centre = pts.mean(axis=0)
        _, _, vt = np.linalg.svd(pts - s_centre)
        s_n = vt[2] if vt[2][1] > 0 else -vt[2]
        sacrum.update({"s1_endplate_centre_mm": s_centre, "normal": s_n, "tilt_deg": tilt_deg(s_n),
                       "angle_to_l5s1_disc_normal_deg": math.degrees(math.acos(
                           min(1.0, float(abs(s_n @ disc["normal"])))))})
    else:
        sacrum["note"] = "too few sacrum vertices near the L5/S1 disc"

    vertebrae = []
    for k, label in enumerate(VERTEBRAE):
        above = discs[(chain[k], label)][0]
        below = discs[(label, chain[k + 2])][0]
        v, f = bone(label)
        vol = signed_volume(v, f)
        hull_vol = ConvexHull(v).volume
        boundary, nonmanifold = edge_defects(f)
        flags = []
        if boundary or nonmanifold:
            flags.append("not closed: %d boundary, %d non-manifold edges; volume approximate"
                         % (boundary, nonmanifold))
        if vol <= 0 or vol > hull_vol:
            flags.append("signed volume implausible (%.0f mm3 vs hull %.0f mm3)" % (vol, hull_vol))
        data = canals[label][0]
        vertebrae.append({
            "vertebra": label,
            "body_height_mm": float(np.linalg.norm(above["centre_mm"] - below["centre_mm"])
                                    - 0.5 * above["thickness_mm"]["mean"]
                                    - 0.5 * below["thickness_mm"]["mean"]),
            "bone_volume_mm3": vol,
            "hull_volume_mm3": float(hull_vol),
            "mass_if_solid_g": vol * DENSITY_G_PER_MM3,
            "boundary_edges": boundary,
            "nonmanifold_edges": nonmanifold,
            "flags": flags,
            "canal": data,
        })

    result = {
        "schema": "dg-005-levels/1",
        "frame": "mm; global x anterior, y up, z right (CAD workbench, mesh posture); level-local "
                 "coordinates are [ap, n, ml] about the disc centre (see the script's docstring)",
        "generated_by": "experiments/dg-005-spine-column/package/scripts/levels.py",
        "inputs": inputs,
        "levels": levels,
        "vertebrae": vertebrae,
        "column": {
            "pitch_mm": pitches,
            "path_length_mm": float(sum(pitches)),
            "sacrum": sacrum,
            "density_kg_per_m3": 1250,
            "spine_column_check": spine_column_check,
        },
    }
    return rounded(result)


# ---------------------------------------------------------------- figure

def draw_figure(result, mesh_dir, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    meshes = {}
    for name in OBJ_FILES:
        meshes.update(read_obj(Path(mesh_dir) / name))
    fig, ax = plt.subplots(figsize=(6.5, 10.0))
    for label in VERTEBRAE + ["S"]:
        v, _ = meshes[VERTEBRA_OBJECTS[label]]
        sel = np.abs(v[:, 2]) < 3.0
        if label == "S":
            sel &= v[:, 1] > 940.0
        ax.scatter(v[sel, 0], v[sel, 1], s=1.5, color="0.55", linewidths=0)
        if label != "S":
            tip = v[int(np.argmin(v[:, 0]))]
            ax.plot(tip[0], tip[1], "^", mfc="none", color="#c0392b", ms=5)
    for lv in result["levels"]:
        name = "%s-%s_intervertebral_disc" % (lv["upper"], lv["lower"])
        v, _ = meshes[name]
        sel = np.abs(v[:, 2]) < 3.0
        ax.scatter(v[sel, 0], v[sel, 1], s=1.5, color="#e8a0a0", linewidths=0)
    ax.plot([], [], "^", mfc="none", color="#c0392b", ms=5, label="spinous tip, this mesh")
    for lv in result["levels"]:
        c = np.array(lv["disc"]["centre_mm"])
        n = np.array(lv["disc"]["normal"])
        ax.plot(c[0], c[1], "o", color="#1f5fbf", ms=4)
        ax.annotate("", xy=(c[0] + 15 * n[0], c[1] + 15 * n[1]), xytext=(c[0], c[1]),
                    arrowprops={"arrowstyle": "->", "color": "#1f5fbf", "lw": 1.0})
        ax.text(c[0] + 30, c[1], lv["level"], fontsize=7, va="center")
    tips = [lv for lv in json.loads((REPO / SPINE_COLUMN).read_text(encoding="utf-8"))["levels"]
            if lv["level"] in VERTEBRAE]
    ax.plot([t["spinous_tip"]["mm"][0] for t in tips], [t["spinous_tip"]["mm"][1] for t in tips],
            "^", color="#c0392b", ms=4, label="spinous tip, spine_column.json")
    for t in tips:
        ax.text(t["spinous_tip"]["mm"][0] - 4, t["spinous_tip"]["mm"][1], t["level"], fontsize=6,
                ha="right", va="center", color="#c0392b")
    canal_pts = []
    for lv in result["levels"]:
        entry = lv["local"]["canal"]["upper"]
        if "centre_local" in entry:
            n_, ap_, ml_ = (np.array(lv["frame"][k]) for k in ("n", "ap", "ml"))
            a, h, m = entry["centre_local"]
            canal_pts.append(np.array(lv["disc"]["centre_mm"]) + a * ap_ + h * n_ + m * ml_)
    if canal_pts:
        canal_pts = np.array(canal_pts)
        ax.plot(canal_pts[:, 0], canal_pts[:, 1], "s", color="#27ae60", ms=4, label="canal centre")
    ax.plot([], [], "o", color="#1f5fbf", ms=4, label="disc centre, normal (15 mm)")
    ax.set_aspect("equal")
    ax.set_xlabel("x anterior (mm)")
    ax.set_ylabel("y up (mm)")
    ax.set_title("Freyja spine T7 to sacrum, sagittal (|z| < 3 mm vertices)", fontsize=9)
    ax.legend(fontsize=7, loc="lower left")
    ax.grid(True, lw=0.3)
    fig.tight_layout()
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110, metadata={"Software": None})
    plt.close(fig)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--mesh-dir", default=DEFAULT_MESH_DIR,
                        help="directory with the four OBJ files (relative to the repo root)")
    parser.add_argument("--out", default=DEFAULT_OUT, help="output JSON (relative to the repo root)")
    parser.add_argument("--figure", default=DEFAULT_FIGURE, help="output PNG; '' to skip")
    args = parser.parse_args(argv)
    mesh_dir = REPO / args.mesh_dir
    result = compute(mesh_dir, REPO / SPINE_COLUMN)
    out = REPO / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(result, indent=1, sort_keys=True) + "\n", encoding="utf-8",
                   newline="\n")
    if args.figure:
        draw_figure(result, mesh_dir, REPO / args.figure)
    print("wrote %s (%d levels)" % (args.out, len(result["levels"])))


if __name__ == "__main__":
    main()
