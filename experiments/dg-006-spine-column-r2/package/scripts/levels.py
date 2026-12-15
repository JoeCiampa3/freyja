"""Per-level geometry of Freyja's spine, T7/8 to L5/S1, measured from the fitted meshes.

Usage: python levels.py [--mesh-dir DIR] [--out FILE] [--figure FILE]
Mesh files: --mesh-dir (default inputs/meshes/) first; a file missing there is read from the repo-relative
cad/workbench/mesh/skeleton/ or cad/workbench/mesh/ribcage/ (mesh_path), where a reviewer's export carries them.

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
                 centres, not spine_column.json's body_centre_mm (round 1: on its stale meshes that
                 point missed the L4 and L5 bodies; round 2: on the regenerated meshes it lies within
                 1.05 mm of their front-35 % centroid, and 4 to 9 mm anterior of the disc mid-point by
                 its definition; the mid-point is kept so the sections match round 1's);
                 column.spine_column_check reports the offsets. The section's segments are drawn on a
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

Round 2 (dg-006-spine-column-r2). Copied from round 1's script; round 1's keys and rules are unchanged except where noted
below, so round 1's spinelib.levels() reads the output unchanged. Meshes: regenerated from the committed fit
(package/data/levels_note.md). Added:

  canal entries  front_ap_mm: front of the canal on the mid-line (the posterior body wall), section frame.
  canal fallback where the mid-body section never closes (L5: the pedicles and the lamina are not cut by one plane), the
                 vertebra's entry in canals is the projected canal below, with lamina_back_ap_mm taken at the tendon line
                 (|ml| = 9 mm, round 1's BACK_ML) and a note saying so.
  sacrum canal   the level's lower canal at L5/S1 (round 1: "sacrum: skipped"): round 1's section rule in planes parallel to
                 the L5/S1 disc, 2 to 35 mm below its centre in 1 mm steps; the first closed canal (sacral_canal). Because
                 the lamina line now includes it, L5/S1's spinous gap region moves slightly.
  solid sections section_solid: the section's segments rasterised at 0.25 mm and dilated one pixel; each enclosed empty
                 component is bone or void by an 8-ray parity vote (the meshes are not closed); dilation is raised up to
                 1 mm if a gap lets the inside of the bone reach the border. The drawn wall adds about 0.25 mm on every face.
  body_section   per vertebra (vertebrae[].body_section) at "mid" (the plane through the disc-centre mid-point,
                 perpendicular to the mean of the two disc normals, the canal plane of round 1) and "upper_endplate" /
                 "lower_endplate" (planes parallel to each disc, 3 mm inside the endplate face, the face taken at the disc
                 centre +- half its mean thickness) [design 3 mm]. The body is the bone component at the section origin, cut
                 at the first non-bone pixel behind the origin on the mid-line (posterior_wall_ap_mm, the canal's front),
                 holes filled (hole_area_mm2 reports the endplate dimple). depth = anterior - wall; width = ml extent over
                 the front two thirds of the depth (the pedicles and transverse roots join the back third); largest
                 inscribed circle by distance transform: diameter and centre [ap, ml] from the section origin, which lies
                 on the disc-centre line (mid) or on the disc normal through the disc centre (endplates). S1 (column.sacrum):
                 3 mm and 15 mm below the L5/S1 endplate face, parallel to the disc; its width includes the alae.
  centre_passage per vertebra: the line from the disc centre below to the disc centre above; sections perpendicular to it
                 every 1 mm; at each station where the line is inside the body outline (body_section's region, dimples
                 filled), the distance to the outline's edge (the side walls, the front, and the canal's front wall). The
                 stations within 2 mm of where the line meets each endplate are left out of the minimum (the plane cuts the
                 curved face obliquely there) [design]. clear_diameter = 2 x the smallest distance; max_diameter = clear -
                 2 x 5 mm wall [design, goal brief]; limiting station and wall direction; the profile. S1: from 25 mm below
                 the endplate face up to the L5/S1 disc centre along the disc normal [design], plus the largest blind bore
                 10 mm deep from the top [design].
  canal_projected per vertebra: the union of solid sections every 1 mm over the slab between the two disc centres (along
                 the mid plane's normal), and the enclosed hole behind the body (round 1's size rules): the straight
                 passage along the axis through the whole vertebra. inscribed diameter and centre, front and lamina (mid-line),
                 and lamina_back_ap_at_tendon_ml_mm: the first outside pixel behind the hole at |ml| = 9 mm, mean of both
                 sides. In the lumbar spine this line meets the articular processes, so it is the back of the facet pillar,
                 not of the lamina.
  canal_level    per level: upper and lower canal (mid section, and projected) in the level frame; the canal point at the
                 level = the line through U's and L's canal centres cut by the disc plane (centre_global_mm,
                 centre_local); plan_distance_disc_to_canal_mm = hypot(ap, ml) of that point.
  canal_front    per level: distance from the disc centre to the canal's front wall = -posterior_wall_ap_mm (round 1's
                 endplate rule), and the U and L section fronts in the level frame.
  windows        per level, round 1 candidates.py's definitions on this geometry: back_lever_window_mm = [|lamina back| -
                 2 (lower vertebra's canal, else upper's; 36 mm if none), |spinous tip| - 12] (tip: mesh, lower vertebra
                 else upper); the same window with the tendon-line lamina; front rim (anterior_rim_ap_mm) and the front tendon
                 at rim + 6 (FRONT_BOSS); side edge (disc width / 2) and side tendon at + 6 (SIDE_BOSS); facet ap / ml (mean of
                 the two patch centroids, |ml|); transverse ml (smallest |ml| of the four tips); the spinous signed gap.
  chord_path     column.chord_path: per level the disc centre and the canal point (global mm) and the level's unit axes
                 n, ap, ml; polyline lengths T9/10 to L5/S1 through each.
  spine_column_check  adds body_centre_offset_norm_mm and within_1mm per vertebra, a pass flag over T7..L5 and over
                 T9..L5, and the maximum. The residual is decimation (fullres_check.py: 0.01 mm at full resolution).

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
DEFAULT_MESH_DIR = "experiments/dg-006-spine-column-r2/inputs/meshes"
DEFAULT_OUT = "experiments/dg-006-spine-column-r2/package/data/levels.json"
DEFAULT_FIGURE = "experiments/dg-006-spine-column-r2/package/figures/levels.png"
SPINE_COLUMN = "data/skeleton/spine_column.json"

OBJ_FILES = [
    "freyja-skeleton-discs.obj",
    "freyja-skeleton-lumbar.obj",
    "freyja-ribcage-spine.obj",
    "freyja-skeleton-pelvis.obj",
]

FALLBACK_MESH_DIRS = ["cad/workbench/mesh/skeleton", "cad/workbench/mesh/ribcage"]   # repo-relative, where the workbench keeps the four OBJ files


def mesh_path(mesh_dir, name):
    """The OBJ file `name`: mesh_dir/name if it exists, else the first of FALLBACK_MESH_DIRS (repo-relative) that holds it, else
    mesh_dir/name (so the caller's error names the primary path). A reviewer's export carries the meshes under cad/workbench/mesh/...
    (`fy agents package --include`), not under inputs/meshes/."""
    p = Path(mesh_dir) / name
    if p.exists():
        return p
    for d in FALLBACK_MESH_DIRS:
        q = REPO / d / name
        if q.exists():
            return q
    return p


def mesh_files_missing(mesh_dir):
    return [name for name in OBJ_FILES if not mesh_path(mesh_dir, name).exists()]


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
ORDER_INDEX = {name: k for k, (name, _, _) in enumerate(LEVELS)}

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
            "front_ap_mm": None,
            "note": None,
        }
        if r:
            out["note"] = ("canal not closed in the section; wall dilated by %.2f mm "
                           "(gaps up to %.1f mm closed), canal grown back by the same" % (r * g, 2 * r * g))
        column = np.nonzero(hole[:, mid_j])[0]
        if len(column):
            i_back = int(column.min())
            out["lamina_ap_mm"] = float(ap_axis[i_back] - g / 2)
            out["front_ap_mm"] = float(ap_axis[int(column.max())] + g / 2)
            behind = np.nonzero(outside[:i_back, mid_j])[0]
            if len(behind):
                out["lamina_back_ap_mm"] = float(ap_axis[int(behind.max())] + g / 2)
        centre3 = body_centre + out["centre_ap_mm"] * frame[1] + out["centre_ml_mm"] * frame[2]
        lamina3 = None
        if out["lamina_ap_mm"] is not None:
            lamina3 = body_centre + out["lamina_ap_mm"] * frame[1]
        return out, centre3, lamina3
    return None


# ---------------------------------------------------------------- round 2: solid sections

SOLID_GRID_MM = 0.25
SOLID_LO = np.array([-95.0, -75.0])     # [ap, ml] of the section raster's first pixel, mm from the section origin
SOLID_HI = np.array([55.0, 75.0])
PASSAGE_WALL_MM = 5.0                   # bone kept around a centre passage [design] (goal brief)
ENDPLATE_INSET_MM = 3.0                 # endplate sections lie this far inside the endplate face [design]
PASSAGE_STEP_MM = 1.0
PASSAGE_END_TRIM_MM = 2.0              # stations this close to where the line meets an endplate are not walls [design]
SACRUM_PASSAGE_DEPTH_MM = 25.0          # the S1 "passage" runs this far down from the endplate face [design]
SACRUM_BLIND_BORE_MM = 10.0             # S1 has no second endplate: the blind bore reported is this deep [design]
BACK_ML_MM = 9.0                        # round 1 candidates.BACK_ML: the back tendon's offset beside the mid-line [design]
TIP_COVER_MM = 12.0                     # round 1 candidates.TIP_COVER [design]
FRONT_BOSS_MM = 6.0                     # round 1 candidates.FRONT_BOSS [design]
SIDE_BOSS_MM = 6.0                      # round 1 candidates.SIDE_BOSS [design]
LAMINA_ASSUMED_MM = 36.0                # round 1 candidates.back_lever_window's fallback when no lamina is measured [design]


def _grid_axes():
    g = SOLID_GRID_MM
    shape = tuple((np.ceil((SOLID_HI - SOLID_LO) / g)).astype(int) + 1)
    return SOLID_LO[0] + np.arange(shape[0]) * g, SOLID_LO[1] + np.arange(shape[1]) * g, shape


AP_AXIS, ML_AXIS, SOLID_SHAPE = _grid_axes()


def _ray_parity(p, d, seg2):
    """Number of segments a ray from p along d crosses (t > 0)."""
    a, b = seg2[:, 0], seg2[:, 1]
    e = b - a
    den = d[0] * e[:, 1] - d[1] * e[:, 0]
    ok = np.abs(den) > 1e-12
    w = a - p
    t = (w[:, 0] * e[:, 1] - w[:, 1] * e[:, 0]) / np.where(ok, den, 1.0)
    s = (w[:, 0] * d[1] - w[:, 1] * d[0]) / np.where(ok, den, 1.0)
    return int((ok & (t > 0) & (s >= 0) & (s < 1)).sum())


RAY_DIRS = [np.array([math.cos(a), math.sin(a)]) for a in np.linspace(0.1, 2 * math.pi + 0.1, 9)[:-1]]


def section_solid(v, f, origin, frame):
    """Bone in the plane through origin with normal frame[0], as a boolean raster over [ap, ml] (AP_AXIS, ML_AXIS).

    The section's segments are drawn as wall (dilated one pixel, 0.25 mm, to close the decimated mesh's small gaps; more, up to
    1 mm, if the pixel at the origin would otherwise connect to the border although the rays say it is inside bone). Every enclosed
    empty component is classified by ray parity: from its deepest pixel, rays in 8 directions count the section's segments crossed;
    an odd majority is bone (filled), an even one is a void (canal, dimple, foramen). The meshes are not closed (20 to 75 boundary
    edges each), so a single ray could miscount; the majority vote absorbs that. Returns (solid, voids, outside, n_segments), or
    None when the plane misses the bone.
    """
    segs = section_segments(v, f, origin, frame[0])
    if len(segs) == 0:
        return None
    seg2 = to_local(segs.reshape(-1, 3), origin, frame)[:, [0, 2]].reshape(-1, 2, 2)
    g = SOLID_GRID_MM
    wall = np.zeros(SOLID_SHAPE, dtype=bool)
    for a, b in seg2:
        k = int(math.ceil(np.linalg.norm(b - a) / (g * 0.4))) + 1
        s = np.linspace(0.0, 1.0, k)[:, None]
        p = a + s * (b - a)
        ij = np.round((p - SOLID_LO) / g).astype(int)
        good = (ij[:, 0] >= 0) & (ij[:, 0] < SOLID_SHAPE[0]) & (ij[:, 1] >= 0) & (ij[:, 1] < SOLID_SHAPE[1])
        wall[ij[good, 0], ij[good, 1]] = True
    for r in (1, 2, 3, 4):
        w = ndimage.binary_dilation(wall, iterations=r)
        labels, count = ndimage.label(~w)
        border = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
        solid = w.copy()
        voids = np.zeros_like(w)
        for lab in range(1, count + 1):
            if lab in border:
                continue
            comp = labels == lab
            dist = ndimage.distance_transform_edt(comp)
            i, j = np.unravel_index(int(np.argmax(dist)), dist.shape)
            p = np.array([AP_AXIS[i], ML_AXIS[j]])
            odd = sum(_ray_parity(p, d, seg2) % 2 for d in RAY_DIRS)
            if odd >= 5:
                solid |= comp
            else:
                voids |= comp
        if r:
            # grow the void and the outside back by the dilation, so walls keep their drawn thickness (one pixel)
            outside = np.isin(labels, list(border))
            outside = ndimage.binary_dilation(outside, iterations=r - 1) & ~wall if r > 1 else outside
            voids = ndimage.binary_dilation(voids, iterations=r - 1) & ~wall if r > 1 else voids
            solid = ~(outside | voids)
        oi, oj = np.round((np.zeros(2) - SOLID_LO) / g).astype(int)
        if not outside[oi, oj]:
            return solid, voids, outside, len(seg2)
        # the origin reads as outside: inside bone by the rays? then a gap leaked; dilate more
        odd = sum(_ray_parity(np.zeros(2), d, seg2) % 2 for d in RAY_DIRS)
        if odd < 5:
            return solid, voids, outside, len(seg2)
    return solid, voids, outside, len(seg2)


def _origin_ij():
    return tuple(np.round((np.zeros(2) - SOLID_LO) / SOLID_GRID_MM).astype(int))


def body_region(solid):
    """The vertebral body in a solid section: the bone component at (or nearest) the origin, cut at the posterior wall.

    posterior wall = the first non-bone pixel behind the origin on the mid-line (ml = 0) (the canal's front, or the outside where
    the canal is open). Returns (body mask with its enclosed holes filled, wall ap, hole area mm2) or None.
    """
    g = SOLID_GRID_MM
    labels, _ = ndimage.label(solid)
    oi, oj = _origin_ij()
    lab = labels[oi, oj]
    if lab == 0:
        ii, jj = np.nonzero(solid)
        if len(ii) == 0:
            return None
        k = int(np.argmin((AP_AXIS[ii]) ** 2 + (ML_AXIS[jj]) ** 2))
        if math.hypot(AP_AXIS[ii[k]], ML_AXIS[jj[k]]) > 10.0:
            return None
        lab = labels[ii[k], jj[k]]
        oi = ii[k]
    comp = labels == lab
    col = comp[:, oj]
    i = oi
    while i > 0 and col[i - 1]:
        i -= 1
    if not col[oi]:
        # origin in a dimple: walk back from the nearest bone pixel on the mid-line ahead of the canal
        rows = np.nonzero(col)[0]
        rows = rows[AP_AXIS[rows] > -25.0]
        if len(rows) == 0:
            return None
        i = int(rows.min())
    wall_ap = float(AP_AXIS[i] - g / 2)
    body = comp & (AP_AXIS[:, None] > wall_ap)
    body = ndimage.binary_fill_holes(body)
    holes = float((body & ~comp).sum() * g * g)
    lab2, _ = ndimage.label(body)
    sizes = np.bincount(lab2.ravel())
    sizes[0] = 0
    body = lab2 == int(np.argmax(sizes))
    return body, wall_ap, holes


def measure_body_section(v, f, origin, frame):
    """Depth, width and largest inscribed circle of the body in one section (see the docstring, body_section)."""
    sec = section_solid(v, f, origin, frame)
    if sec is None:
        return {"note": "plane misses the bone"}
    reg = body_region(sec[0])
    if reg is None:
        return {"note": "no body component at the section origin"}
    body, wall_ap, holes = reg
    g = SOLID_GRID_MM
    ii, jj = np.nonzero(body)
    depth = float(AP_AXIS[ii].max() + g / 2 - wall_ap)
    # width over the front two thirds of the depth: the pedicles and (at L4, L5) the transverse roots join the back third
    clear = body & (AP_AXIS[:, None] > wall_ap + depth / 3.0)
    ci, cj = np.nonzero(clear)
    dist = ndimage.distance_transform_edt(body) * g
    mi, mj = np.unravel_index(int(np.argmax(dist)), dist.shape)
    return {
        "posterior_wall_ap_mm": wall_ap,
        "anterior_ap_mm": float(AP_AXIS[ii].max() + g / 2),
        "depth_mm": depth,
        "width_mm": float(ML_AXIS[cj].max() - ML_AXIS[cj].min() + g) if len(cj) else None,
        "area_mm2": float(len(ii) * g * g),
        "hole_area_mm2": holes,
        "inscribed_diameter_mm": float(2.0 * dist.max()),
        "inscribed_centre_ap_mm": float(AP_AXIS[mi]),
        "inscribed_centre_ml_mm": float(ML_AXIS[mj]),
    }


def passage_clearance(v, f, origin, frame):
    """Distance (mm) from the section origin to the edge of the body's outline in this section: the body region (body_region:
    the bone component at the origin, cut at the canal's front wall on the mid-line, enclosed holes filled, so an endplate
    dimple, which the bore exits through anyway, does not count). Returns (distance, [ap, ml] of the nearest edge pixel) or
    None when the origin is not inside the outline (the station is beyond an endplate)."""
    sec = section_solid(v, f, origin, frame)
    if sec is None:
        return None
    reg = body_region(sec[0])
    if reg is None:
        return None
    body = reg[0]
    oi, oj = _origin_ij()
    if not body[oi, oj]:
        return None
    dist, idx = ndimage.distance_transform_edt(body, return_indices=True)
    wi, wj = idx[0][oi, oj], idx[1][oi, oj]
    return float(dist[oi, oj] * SOLID_GRID_MM), [float(AP_AXIS[wi]), float(ML_AXIS[wj])]


def measure_passage(v, f, start, end, extra=None, blind_mm=None):
    """Largest straight bore along the line start -> end (disc centre below -> disc centre above) through one vertebra."""
    axis = unit(end - start)
    frame = frame_from_normal(axis)
    length = float(np.linalg.norm(end - start))
    rows = []
    for s in np.arange(0.0, length + 1e-9, PASSAGE_STEP_MM):
        got = passage_clearance(v, f, start + s * axis, frame)
        if got is not None:
            rows.append((s, got[0], got[1]))
    if not rows:
        return {"note": "the line never passes through bone"}
    # the plane cuts the curved endplate face obliquely within about 2 mm of where the line enters and leaves bone: those
    # stations show a ragged partial outline, not a wall, and are left out of the minimum (kept in the profile)
    s0, s1 = rows[0][0] + PASSAGE_END_TRIM_MM, rows[-1][0] - PASSAGE_END_TRIM_MM
    inner = [r for r in rows if s0 <= r[0] <= s1] or rows
    s_min, d_min, w_min = min(inner, key=lambda t: t[1])
    raw = 2.0 * d_min
    side = "posterior (canal or back wall)" if w_min[0] < -abs(w_min[1]) else (
        "anterior" if w_min[0] > abs(w_min[1]) else "side")
    out = {
        "line_length_mm": length,
        "bone_span_mm": float(rows[-1][0] - rows[0][0]),
        "stations": len(rows),
        "clear_diameter_mm": raw,
        "max_diameter_mm": max(0.0, raw - 2.0 * PASSAGE_WALL_MM),
        "wall_mm": PASSAGE_WALL_MM,
        "end_trim_mm": PASSAGE_END_TRIM_MM,
        "limiting_station_mm": float(s_min),
        "limiting_wall_local": w_min,
        "limiting_wall": side,
        "axis": axis,
        "clearance_profile_mm": [[float(r[0]), float(r[1])] for r in rows],
    }
    if blind_mm:
        # a blind bore from the top: stations from end_trim below where the line enters bone at its upper end, blind_mm long
        top = rows[-1][0] - PASSAGE_END_TRIM_MM
        part = [r for r in rows if top - blind_mm <= r[0] <= top]
        if part:
            d_b = min(r[1] for r in part)
            out["blind_bore_depth_mm"] = blind_mm
            out["blind_bore_max_diameter_mm"] = max(0.0, 2.0 * d_b - 2.0 * PASSAGE_WALL_MM)
    if extra:
        out.update(extra)
    return out


def projected_canal(v, f, origin, frame, n_lo, n_hi):
    """The straight passage along frame[0] through a slab of the vertebra: the union of the solid sections at 1 mm steps over
    [n_lo, n_hi] (from the origin, along the axis); the canal is the enclosed empty component behind the origin near the mid-line
    (round 1's size rules). The tendon-line lamina back face is the first outside pixel behind the canal at |ml| = BACK_ML_MM."""
    union = np.zeros(SOLID_SHAPE, dtype=bool)
    for s in np.arange(n_lo, n_hi + 1e-9, 1.0):
        sec = section_solid(v, f, origin + s * frame[0], frame)
        if sec is not None:
            union |= sec[0]
    labels, count = ndimage.label(~union)
    border = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    g = SOLID_GRID_MM
    mid_j = int(np.argmin(np.abs(ML_AXIS)))
    best = None
    for lab in range(1, count + 1):
        if lab in border:
            continue
        ii, jj = np.nonzero(labels == lab)
        area = len(ii) * g * g
        c_ap, c_ml = AP_AXIS[ii].mean(), ML_AXIS[jj].mean()
        if (c_ap < -10.0 and abs(c_ml) < 4.0 and (jj == mid_j).any() and 40.0 < area < 600.0
                and np.ptp(AP_AXIS[ii]) < 30.0 and np.ptp(ML_AXIS[jj]) < 35.0):
            if best is None or area > best[0]:
                best = (area, lab)
    if best is None:
        return {"note": "no enclosed canal in the projection of the slab", "slab_mm": [n_lo, n_hi]}, None
    hole = labels == best[1]
    outside = np.isin(labels, list(border))
    ii, jj = np.nonzero(hole)
    dist = ndimage.distance_transform_edt(hole) * g
    mi, mj = np.unravel_index(int(np.argmax(dist)), dist.shape)
    out = {
        "slab_mm": [n_lo, n_hi],
        "centre_ap_mm": float(AP_AXIS[ii].mean()),
        "centre_ml_mm": float(ML_AXIS[jj].mean()),
        "ap_diameter_mm": float(np.ptp(AP_AXIS[ii]) + g),
        "ml_diameter_mm": float(np.ptp(ML_AXIS[jj]) + g),
        "area_mm2": float(len(ii) * g * g),
        "inscribed_diameter_mm": float(2.0 * dist.max()),
        "inscribed_centre_ap_mm": float(AP_AXIS[mi]),
        "inscribed_centre_ml_mm": float(ML_AXIS[mj]),
        "front_ap_mm": None, "lamina_ap_mm": None, "lamina_back_ap_at_tendon_ml_mm": None,
    }
    col = np.nonzero(hole[:, mid_j])[0]
    if len(col):
        out["front_ap_mm"] = float(AP_AXIS[int(col.max())] + g / 2)
        out["lamina_ap_mm"] = float(AP_AXIS[int(col.min())] - g / 2)
    backs = []
    for sign in (-1.0, 1.0):
        j = int(np.argmin(np.abs(ML_AXIS - sign * BACK_ML_MM)))
        rows = np.nonzero(hole[:, j])[0]
        start = int(rows.min()) if len(rows) else int(np.nonzero(hole[:, mid_j])[0].min())
        behind = np.nonzero(outside[:start, j])[0]
        if len(behind):
            backs.append(float(AP_AXIS[int(behind.max())] + g / 2))
    if len(backs) == 2:
        out["lamina_back_ap_at_tendon_ml_mm"] = float(np.mean(backs))
        out["lamina_back_ap_at_tendon_ml_each_mm"] = backs
    centre3 = origin + out["centre_ap_mm"] * frame[1] + out["centre_ml_mm"] * frame[2]
    return out, centre3


def sacral_canal(vs, fs, disc_centre, frame):
    """The sacral canal below the L5/S1 disc: round 1's section rule (canal_in_section) in planes parallel to the disc (the level
    frame), from 2 mm below the disc centre down in 1 mm steps to 35 mm; the first closed canal is reported with its depth."""
    for depth in np.arange(2.0, 35.0 + 1e-9, 1.0):
        origin = disc_centre - depth * frame[0]
        found = canal_in_section(vs, fs, origin, frame)
        if found is not None:
            out, centre3, lamina3 = found
            out["section_offset_mm"] = -float(depth)
            moved = ("sacrum: first closed canal in planes parallel to the L5/S1 disc, %.0f mm below the disc centre; ap "
                     "from that plane's point on the disc normal" % depth)
            out["note"] = moved if out["note"] is None else moved + "; " + out["note"]
            return out, centre3, lamina3
    return {"note": "sacrum: no closed canal within 35 mm below the disc", "section_offset_mm": None}, None, None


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
        path = mesh_path(mesh_dir, name)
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
    # the docstring: kept from round 1 so the sections match)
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
        spine_column_check[-1]["body_centre_offset_norm_mm"] = float(
            np.linalg.norm(spine_column_check[-1]["body_centre_offset_mm"]))
        spine_column_check[-1]["within_1mm"] = bool(spine_column_check[-1]["body_centre_offset_norm_mm"] <= 1.0)

    # round 2: body sections, centre passage and the projected canal per vertebra
    r2 = {}
    for k, label in enumerate(VERTEBRAE):
        above, below = discs[(chain[k], label)][0], discs[(label, chain[k + 2])][0]
        axis = unit(above["normal"] + below["normal"])
        frame_v = frame_from_normal(axis)
        origin = section_origin[label]
        v, f = bone(label)
        half = 0.5 * float(np.linalg.norm(above["centre_mm"] - below["centre_mm"]))
        up_o = above["centre_mm"] - (0.5 * above["thickness_mm"]["mean"] + ENDPLATE_INSET_MM) * above["normal"]
        lo_o = below["centre_mm"] + (0.5 * below["thickness_mm"]["mean"] + ENDPLATE_INSET_MM) * below["normal"]
        sections = {
            "mid": measure_body_section(v, f, origin, frame_v),
            "upper_endplate": measure_body_section(v, f, up_o, frame_from_normal(above["normal"])),
            "lower_endplate": measure_body_section(v, f, lo_o, frame_from_normal(below["normal"])),
        }
        passage = measure_passage(v, f, below["centre_mm"], above["centre_mm"])
        proj, proj_centre3 = projected_canal(v, f, origin, frame_v, -half, half)
        r2[label] = {"body_section": sections, "centre_passage": passage, "canal_projected": proj,
                     "projected_centre3": proj_centre3, "frame": frame_v, "origin": origin}
        # L5 (and any vertebra whose canal is open in every section): fall back to the projected canal
        if canals[label][1] is None and proj_centre3 is not None:
            data = dict(proj)
            data["lamina_back_ap_mm"] = proj.get("lamina_back_ap_at_tendon_ml_mm")
            data["section_offset_mm"] = None
            data["note"] = ("round 2 fallback: " + canals[label][0]["note"] + "; canal from the projection of the whole "
                            "vertebra (slab between the disc centres, canal_projected); lamina_back_ap_mm is the tendon-line "
                            "value (|ml| = %.0f mm), not the mid-line one, because the spinous process covers the mid-line "
                            "in projection" % BACK_ML_MM)
            lamina3 = origin + proj["lamina_ap_mm"] * frame_v[1] if proj["lamina_ap_mm"] is not None else None
            canals[label] = (data, proj_centre3, lamina3)

    # S1: the sacrum's top, sectioned in planes parallel to the L5/S1 disc
    d_s, frame_s, _, _ = discs[("L5", "S")]
    vs_, fs_ = bone("S")
    face_s = d_s["centre_mm"] - 0.5 * d_s["thickness_mm"]["mean"] * frame_s[0]
    s1_sections = {
        "upper_endplate": measure_body_section(vs_, fs_, face_s - ENDPLATE_INSET_MM * frame_s[0], frame_s),
        "mid": measure_body_section(vs_, fs_, face_s - 15.0 * frame_s[0], frame_s),
    }
    s1_passage = measure_passage(vs_, fs_, face_s - SACRUM_PASSAGE_DEPTH_MM * frame_s[0], d_s["centre_mm"],
                                 {"note": "S1: from the L5/S1 disc centre to %.0f mm below the endplate face, along the "
                                          "disc normal [design]; the line does not end at a second endplate"
                                          % SACRUM_PASSAGE_DEPTH_MM}, blind_mm=SACRUM_BLIND_BORE_MM)
    sacral = sacral_canal(vs_, fs_, d_s["centre_mm"], frame_s)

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
            data, centre3, lamina3 = sacral if label == "S" else canals[label]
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

        # ---- round 2 per-level blocks
        cu = canal_block["upper"].get("centre_local")
        cl = canal_block["lower"].get("centre_local")
        p_u = canals[upper][1] if upper != "S" else None
        p_l = sacral[1] if lower == "S" else canals[lower][1]
        canal_global = None
        if p_u is not None and p_l is not None:
            dvec = p_l - p_u
            den = float(dvec @ frame[0])
            t = float(((c - p_u) @ frame[0]) / den) if abs(den) > 1e-9 else 0.5
            canal_global = p_u + t * dvec
        canal_local = to_local(canal_global, c, frame) if canal_global is not None else None

        def canal_side(role, label):
            entry = canal_block[role]
            out = {"section": {k: entry.get(k) for k in ("centre_local", "inscribed_diameter_mm", "ap_diameter_mm",
                                                         "ml_diameter_mm", "front_ap_mm", "lamina_back_ap_mm",
                                                         "section_offset_mm", "note")}}
            if label != "S":
                pr = r2[label]["canal_projected"]
                p3 = r2[label]["projected_centre3"]
                out["projected"] = {k: pr.get(k) for k in ("inscribed_diameter_mm", "ap_diameter_mm", "ml_diameter_mm",
                                                           "lamina_back_ap_at_tendon_ml_mm", "note")}
                out["projected"]["centre_local"] = to_local(p3, c, frame) if p3 is not None else None
                if pr.get("front_ap_mm") is not None:
                    front3 = r2[label]["origin"] + pr["front_ap_mm"] * r2[label]["frame"][1]
                    out["projected"]["front_local_ap_mm"] = float(to_local(front3, c, frame)[0])
            if entry.get("front_ap_mm") is not None and entry.get("centre_local") is not None:
                # the section's front wall point (on its own mid-line) in the level frame
                out["section"]["front_local_ap_mm"] = float(entry["centre_local"][0] - entry["centre_ap_mm"]
                                                            + entry["front_ap_mm"])
            return out

        lv_r2 = levels[-1]
        lv_r2["canal_level"] = {
            "upper": canal_side("upper", upper),
            "lower": canal_side("lower", lower),
            "centre_global_mm": canal_global,
            "centre_local": canal_local,
            "plan_distance_disc_to_canal_mm": float(math.hypot(canal_local[0], canal_local[2]))
            if canal_local is not None else None,
            "definition": "the line through U's and L's canal centres (mid-body sections; L5 projected; sacrum first "
                          "closed section) cut by the disc plane",
        }
        lv_r2["canal_front"] = {
            "posterior_wall_endplates_ap_mm": posterior_wall,
            "upper_section_ap_mm": lv_r2["canal_level"]["upper"]["section"].get("front_local_ap_mm"),
            "lower_section_ap_mm": lv_r2["canal_level"]["lower"]["section"].get("front_local_ap_mm"),
            "distance_disc_centre_to_canal_front_mm": -posterior_wall,
        }

        # windows (round 1 candidates.py definitions, on this geometry)
        low_canal = canal_block["lower"] or {}
        lam_back = low_canal.get("lamina_back_ap_mm")
        lam_src = "lower vertebra's canal"
        if lam_back is None:
            lam_back = canal_block["upper"].get("lamina_back_ap_mm")
            lam_src = "upper vertebra's canal (lower has none)"
        tip_mesh = spinous["tip_local_mesh"]
        tip = (tip_mesh.get("lower") if tip_mesh.get("lower") is not None else tip_mesh.get("upper"))
        tip_ap = float(tip[0]) if tip is not None else None
        fac = [facets[s]["patch_centroid_local"] for s in ("left", "right") if facets.get(s)]
        tr_ml = [abs(transverse[k][s]["ml_mm"]) for k in ("upper", "lower") if transverse.get(k) for s in ("left", "right")]
        lam_t = None
        for lab in (lower, upper):
            if lab != "S" and r2[lab]["canal_projected"].get("lamina_back_ap_at_tendon_ml_mm") is not None:
                pr = r2[lab]
                pt = pr["origin"] + pr["canal_projected"]["lamina_back_ap_at_tendon_ml_mm"] * pr["frame"][1]
                lam_t = float(to_local(pt, c, frame)[0])
                break
        lo_w = (abs(lam_back) - 2.0) if lam_back is not None else LAMINA_ASSUMED_MM
        hi_w = (abs(tip_ap) if tip_ap is not None else 60.0) - TIP_COVER_MM
        lv_r2["windows"] = {
            "back_lever_window_mm": [lo_w, hi_w],
            "back_lever_window_source": "round 1 candidates.back_lever_window: |lamina back| - 2 to |spinous tip| - %.0f; "
                                        "lamina from the %s" % (TIP_COVER_MM, lam_src),
            "back_lever_window_at_tendon_ml_mm": [abs(lam_t) - 2.0, hi_w] if lam_t is not None else None,
            "lamina_back_ap_mm": lam_back,
            "lamina_back_ap_at_tendon_ml_mm": lam_t,
            "spinous_tip_ap_mm": tip_ap,
            "front_rim_ap_mm": anterior_rim,
            "front_tendon_ap_mm": anterior_rim + FRONT_BOSS_MM,
            "side_edge_ml_mm": 0.5 * disc["width_mm"],
            "side_tendon_ml_mm": 0.5 * disc["width_mm"] + SIDE_BOSS_MM,
            "facet_ap_mm": float(np.mean([p[0] for p in fac])) if len(fac) == 2 else None,
            "facet_ml_mm": float(np.mean([abs(p[2]) for p in fac])) if len(fac) == 2 else None,
            "transverse_ml_mm": min(tr_ml) if tr_ml else None,
            "spinous_signed_gap_mm": spinous["signed_gap_mm"],
        }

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
            "body_section": r2[label]["body_section"],
            "centre_passage": r2[label]["centre_passage"],
            "canal_projected": r2[label]["canal_projected"],
        })

    # chord path: disc centres and canal centres, top to bottom, with each level's frame
    chord = []
    for lv in levels:
        chord.append({"level": lv["level"], "disc_centre_mm": lv["disc"]["centre_mm"],
                      "canal_centre_mm": lv["canal_level"]["centre_global_mm"],
                      "n": lv["frame"]["n"], "ap": lv["frame"]["ap"], "ml": lv["frame"]["ml"]})

    def polyline(points, first):
        pts = [np.asarray(p) for p, lv in zip(points, levels) if p is not None and ORDER_INDEX[lv["level"]] >= first]
        return float(sum(np.linalg.norm(a - b) for a, b in zip(pts[:-1], pts[1:])))

    first = ORDER_INDEX["T9/10"]
    chord_path = {
        "levels": chord,
        "disc_path_length_t9t10_to_l5s1_mm": polyline([c_["disc_centre_mm"] for c_ in chord], first),
        "canal_path_length_t9t10_to_l5s1_mm": polyline([c_["canal_centre_mm"] for c_ in chord], first),
        "note": "global frame, mm; n, ap, ml are each level's unit axes (n up the disc normal, ap anterior, ml = ap x n). "
                "The canal point is where the line through the two neighbouring canal centres crosses the disc plane.",
    }
    sacrum["body_section"] = s1_sections
    sacrum["centre_passage"] = s1_passage
    sacrum["canal"] = sacral[0]

    result = {
        "schema": "dg-005-levels/1",
        "frame": "mm; global x anterior, y up, z right (CAD workbench, mesh posture); level-local "
                 "coordinates are [ap, n, ml] about the disc centre (see the script's docstring)",
        "generated_by": "experiments/dg-006-spine-column-r2/package/scripts/levels.py",
        "inputs": inputs,
        "levels": levels,
        "vertebrae": vertebrae,
        "column": {
            "pitch_mm": pitches,
            "path_length_mm": float(sum(pitches)),
            "sacrum": sacrum,
            "density_kg_per_m3": 1250,
            "spine_column_check": spine_column_check,
            "spine_column_check_pass": all(row["within_1mm"] for row in spine_column_check),
            "spine_column_check_max_mm": max(row["body_centre_offset_norm_mm"] for row in spine_column_check),
            "spine_column_check_pass_t9_to_l5": all(row["within_1mm"] for row in spine_column_check
                                                    if VERTEBRAE.index(row["vertebra"]) >= VERTEBRAE.index("T9")),
            "chord_path": chord_path,
        },
        "schema_r2": "dg-006-levels/2: round 1's keys unchanged, plus body_section, centre_passage, canal_projected "
                     "(per vertebra and column.sacrum), canal_level, canal_front, windows (per level), column.chord_path",
    }
    return rounded(result)


# ---------------------------------------------------------------- figure

def draw_figure(result, mesh_dir, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    meshes = {}
    for name in OBJ_FILES:
        meshes.update(read_obj(mesh_path(mesh_dir, name)))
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
        ax.plot(canal_pts[:, 0], canal_pts[:, 1], "s", color="#27ae60", ms=4, label="canal centre (upper vertebra)")
    chord = [row["canal_centre_mm"] for row in result["column"]["chord_path"]["levels"] if row["canal_centre_mm"]]
    if chord:
        chord = np.array(chord)
        ax.plot(chord[:, 0], chord[:, 1], "-", color="#27ae60", lw=1.0, label="canal path at the disc planes")
    discs = np.array([row["disc_centre_mm"] for row in result["column"]["chord_path"]["levels"]])
    ax.plot(discs[:, 0], discs[:, 1], "-", color="#1f5fbf", lw=1.0, label="disc-centre path")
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
