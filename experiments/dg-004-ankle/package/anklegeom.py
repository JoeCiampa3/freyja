"""dg-004-ankle: envelope geometry around the right ankle. Nothing here writes a file.

Frames (data/envelope/shank_R.yaml, foot_R.yaml; docs/schemas/envelope-oracle.md): the shank frame has its origin at the knee joint centre, x anterior,
y left, z up; a station is the distance below the knee (z = -station). The ankle joint centre (AJC) is at (0, 0, -L), L = the shank slab length
(409.11 mm, read from the cache). The foot frame has its origin at the AJC and, at the neutral pose, the shank's axes; its slab runs from z = 0 (the
AJC plane) down to the floor (z = -65.45 mm). Both caches hold the signed distance (mm, positive inside) to the one body skin at the neutral pose,
on a 2 mm voxel grid (tools/envelope/field.py); `margin_shank` / `margin_foot` are that field (`Segment.signed_distance`, the oracle's own query),
not a re-implementation. Each field measures the whole skin, so at the neutral pose the two agree where both grids reach; beyond its grid a field is
the nearest grid value less the distance to the grid (pessimistic). Grid extents: shank x -96..154, y -78..66, z -450..40; foot x -76..184,
y -66..60, z -106..40 (each in its own frame).

Ankle hinges (sim/models/freyja.xml, checks/joint_polarity.yaml): `ankle_pdflex_right` about -y, then `ankle_ie_right` about +x of the turned foot,
both through the AJC. A foot-fixed point p_f is at p_s = AJC + R_y(-pf) R_x(ie) p_f in the shank frame (R_a(q): right-handed rotation by q about the
axis a). pf > 0 is dorsiflexion (the toes go up), ie > 0 is inversion (the right sole turns to +y, the midline).

ASSUMPTION for a moved foot [est.]: the mesh has one pose. The skin at a moved ankle is taken to cover the union of two rigid bodies: the shank body
(the shank field over the shank slab, -L <= z_s <= 0) and the foot body (the foot field over the foot slab, -65.45 <= z_f <= 0, carried by the
hinges). A point in both slabs takes the larger margin; a point in neither (the wedge that opens on one side of a turned ankle, or a point below the
floor or above the knee) takes the value of the body whose slab is nearer (the oracle's `clearance_union` rule). Each field still holds the
distance to the neutral-pose skin, so near the AJC plane the shank field sees the neutral foot's skin and vice versa; no tissue deformation is
modelled. At pf = ie = 0 this is the oracle's union of shank_R and foot_R.
"""
from __future__ import annotations

import re
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage
from scipy.spatial import ConvexHull

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.path.insert(0, str(ROOT / "tools"))

SHELL_MM = 5.0
GRID_MM = 1.0                     # raster of the 2-D sections
CATALOG = ROOT / "catalog" / "actuators"
GEARLESS = ("frameless_inrunner", "frameless_outrunner")


# ---------------------------------------------------------------- fields

@lru_cache(maxsize=1)
def segments(cache_dir: str = ""):
    from envelope import field
    cache = Path(cache_dir) if cache_dir else ROOT / "data" / "envelope" / "cache"
    return field.Segment.load(cache / "shank_R.npz"), field.Segment.load(cache / "foot_R.npz")


def ajc() -> np.ndarray:
    """The ankle joint centre in the shank frame: the foot origin less the shank origin (cache meta, body coordinates)."""
    shank, foot = segments()
    return np.array(foot.meta["origin_xyz"], float) - np.array(shank.meta["origin_xyz"], float)


def margin_shank(points) -> np.ndarray:
    return segments()[0].signed_distance(np.atleast_2d(np.asarray(points, float)))


def margin_foot(points) -> np.ndarray:
    return segments()[1].signed_distance(np.atleast_2d(np.asarray(points, float)))


def rot_x(deg: float) -> np.ndarray:
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[1.0, 0.0, 0.0], [0.0, c, -s], [0.0, s, c]])


def rot_y(deg: float) -> np.ndarray:
    c, s = np.cos(np.radians(deg)), np.sin(np.radians(deg))
    return np.array([[c, 0.0, s], [0.0, 1.0, 0.0], [-s, 0.0, c]])


def foot_rotation(pf_deg: float = 0.0, ie_deg: float = 0.0) -> np.ndarray:
    """Foot frame -> shank frame rotation: R_y(-pf) R_x(ie) (pf about the -y hinge first, then ie about the turned foot's x)."""
    return rot_y(-pf_deg) @ rot_x(ie_deg)


def foot_to_shank(p_foot, pf_deg: float = 0.0, ie_deg: float = 0.0) -> np.ndarray:
    return np.atleast_2d(np.asarray(p_foot, float)) @ foot_rotation(pf_deg, ie_deg).T + ajc()


def shank_to_foot(p_shank, pf_deg: float = 0.0, ie_deg: float = 0.0) -> np.ndarray:
    return (np.atleast_2d(np.asarray(p_shank, float)) - ajc()) @ foot_rotation(pf_deg, ie_deg)


def union_margin(points_shank_frame, pf_deg: float = 0.0, ie_deg: float = 0.0) -> np.ndarray:
    """Margin (mm, positive inside) of points given in the shank frame, with the foot at (pf, ie). The rule is the module's ASSUMPTION: the skin of a
    moved ankle covers the union of the rigid shank body and the rigid foot body (each its field over its own slab); a point in both slabs takes the
    larger margin, a point in neither takes the margin of the body whose slab is nearer. Hinge order and signs: foot_rotation."""
    shank, foot = segments()
    p = np.atleast_2d(np.asarray(points_shank_frame, float))
    pf = shank_to_foot(p, pf_deg, ie_deg)
    ms, mf = shank.signed_distance(p), foot.signed_distance(pf)
    ds = np.maximum(np.maximum(p[:, 2] - shank.z_top, (shank.z_top - shank.length) - p[:, 2]), 0.0)
    df = np.maximum(np.maximum(pf[:, 2] - foot.z_top, (foot.z_top - foot.length) - pf[:, 2]), 0.0)
    ins, inf = ds <= 0.0, df <= 0.0
    both = np.maximum(ms, mf)
    return np.where(ins & inf, both, np.where(ins, ms, np.where(inf, mf, np.where(ds <= df, ms, mf))))


# ---------------------------------------------------------------- catalog bodies

def front_matter(path: Path) -> dict:
    m = re.match(r"^---\n(.*?)\n---\n", path.read_text(encoding="utf-8").replace("\r\n", "\n"), re.S)
    return yaml.safe_load(m.group(1))


def motor(entry_id: str) -> dict:
    """A catalog body: id, category, gearless (a frameless kit), outer diameter, length (mm) and mass (kg) from the entry's front matter."""
    t = front_matter(CATALOG / f"{entry_id}.md")
    ph = t["physical"]
    return {"id": entry_id, "category": t["category"], "gearless": t["category"] in GEARLESS, "od_mm": float(ph["outer_diameter_mm"]),
            "length_mm": float(ph["length_mm"]), "mass_kg": None if ph.get("mass_g") is None else ph["mass_g"] / 1000.0}


def housing(m: dict) -> tuple:
    """(outer diameter, length) in mm of a housed frameless kit or of an integrated unit as the catalog gives it. [est.] allowances for a kit (the
    knee goal's, dg-002 kneegeom.housing): 3 mm of wall on an inrunner's stator, 5 mm (gap and wall) around an outrunner's rotor, 24 mm of length
    for two bearings and end caps."""
    if not m["gearless"]:
        return m["od_mm"], m["length_mm"]
    wall = 5.0 if "outrunner" in m["category"] else 3.0
    return m["od_mm"] + 2.0 * wall, m["length_mm"] + 24.0


# ---------------------------------------------------------------- 2-D sections of the shank

class Plane:
    """The shank's section at a station on a GRID_MM raster: sd (the 3-D field in the plane), inside = sd >= t and in the segment region, and E, the
    in-plane distance (mm) from a cell centre to the nearest cell outside `inside` less half a cell (negative outside). A circle of radius r centred
    at a cell keeps margin >= t at every point when E >= r (to the raster, about +-0.5 mm). `keep` optionally removes cells (a keep-out)."""

    def __init__(self, station: float, t: float = SHELL_MM, keep=None, fields=None):
        shank, _ = segments()
        lo, hi = shank.o, shank.o + shank.h * np.array(shank.sd.shape)
        self.x = np.arange(lo[0] + GRID_MM / 2, hi[0], GRID_MM)
        self.y = np.arange(lo[1] + GRID_MM / 2, hi[1], GRID_MM)
        self.X, self.Y = np.meshgrid(self.x, self.y, indexing="ij")
        self.station, self.t = float(station), float(t)
        if fields is None:
            pts = np.column_stack([self.X.ravel(), self.Y.ravel(), np.full(self.X.size, shank.z_top - station)])
            sd = shank.signed_distance(pts).reshape(self.X.shape)
            reg = shank.in_region(pts).reshape(self.X.shape)
        else:
            sd, reg = fields
        self.sd, self.region = sd, reg
        inside = (sd >= t) & reg
        if keep is not None:
            inside &= keep
        self.inside = inside
        self.E = signed_edt(inside)


def signed_edt(inside: np.ndarray) -> np.ndarray:
    if not inside.any():
        return np.full(inside.shape, -1e3)
    din = ndimage.distance_transform_edt(inside) * GRID_MM - GRID_MM / 2
    dout = ndimage.distance_transform_edt(~inside) * GRID_MM - GRID_MM / 2
    return np.where(inside, din, -dout)


@lru_cache(maxsize=1024)
def plane(station: float, t: float = SHELL_MM) -> Plane:
    return Plane(station, t)


def _as_plane(station_or_plane, t):
    return station_or_plane if isinstance(station_or_plane, Plane) else plane(float(station_or_plane), float(t))


def largest_circle(station, t: float = SHELL_MM) -> dict:
    """Centre (x, y) and diameter of the largest circle at the station whose every point keeps margin >= t (max of E)."""
    P = _as_plane(station, t)
    i = int(np.argmax(P.E))
    return {"diameter_mm": float(2.0 * max(P.E.flat[i], 0.0)), "centre_mm": [float(P.X.flat[i]), float(P.Y.flat[i])]}


def second_room(E: np.ndarray, X: np.ndarray, Y: np.ndarray, r1: float, gap: float, chunk: int = 256, fit_min=None):
    """For every cell c1 with E >= r1 (where a circle of radius r1 fits; E >= fit_min instead when given, to rank placements that do not fit):
    h(c1) = max over cells p of min(E(p), |p - c1| - r1 - gap), the radius of the largest second circle that fits beside it with `gap` between
    them. Returns (indices of c1, h, index of the best p for each)."""
    F = np.flatnonzero(E.ravel() >= (r1 if fit_min is None else fit_min))
    Pi = np.flatnonzero(E.ravel() > 0.0)
    if len(F) == 0 or len(Pi) == 0:
        return F, np.zeros(0), np.zeros(0, int)
    px, py, pe = X.ravel()[Pi], Y.ravel()[Pi], E.ravel()[Pi]
    fx, fy = X.ravel()[F], Y.ravel()[F]
    h = np.empty(len(F))
    arg = np.empty(len(F), int)
    for a in range(0, len(F), chunk):
        d = np.hypot(fx[a:a + chunk, None] - px[None, :], fy[a:a + chunk, None] - py[None, :]) - r1 - gap
        v = np.minimum(d, pe[None, :])
        j = np.argmax(v, axis=1)
        arg[a:a + chunk] = Pi[j]
        h[a:a + chunk] = v[np.arange(len(j)), j]
    return F, h, arg


def second_circle(station, d1: float, gap: float = 2.0, t: float = SHELL_MM):
    """With a circle of diameter d1 placed wherever it fits (margin >= t), the largest second circle that also fits, `gap` mm clear of the first,
    optimised over the first one's position. Returns {d2_mm, centre1_mm, centre2_mm} or None if d1 does not fit (d2 is 0 when nothing fits beside)."""
    P = _as_plane(station, t)
    F, h, arg = second_room(P.E, P.X, P.Y, d1 / 2.0, gap)
    if len(F) == 0:
        return None
    k = int(np.argmax(h))
    return {"d2_mm": float(2.0 * max(h[k], 0.0)), "centre1_mm": [float(P.X.flat[F[k]]), float(P.Y.flat[F[k]])],
            "centre2_mm": [float(P.X.flat[arg[k]]), float(P.Y.flat[arg[k]])]}


def _farthest_pair(xs, ys):
    pts = np.column_stack([xs, ys])
    if len(pts) >= 3:
        try:
            pts = pts[ConvexHull(pts).vertices]
        except Exception:      # collinear cells
            pass
    d = np.hypot(pts[:, None, 0] - pts[None, :, 0], pts[:, None, 1] - pts[None, :, 1])
    i, j = np.unravel_index(int(np.argmax(d)), d.shape)
    return float(d[i, j]), pts[i], pts[j]


def equal_pair(station, gap: float = 2.0, t: float = SHELL_MM):
    """The largest diameter d such that two circles of diameter d, `gap` mm apart, both fit (any orientation): the largest d for which the set
    {E >= d/2} has two cells at least d + gap apart. Returns {d_mm, centres_mm} or None."""
    P = _as_plane(station, t)
    Ev = P.E.ravel()
    cand = np.unique(np.round(Ev[Ev > 0.0], 6))[::-1]
    if len(cand) == 0:
        return None
    lo, hi = 0, len(cand) - 1          # bisection over the sorted radii: feasibility is monotone in r
    best = None
    while lo <= hi:
        mid = (lo + hi) // 2
        r = cand[mid]
        sel = Ev >= r
        dist, a, b = _farthest_pair(P.X.ravel()[sel], P.Y.ravel()[sel])
        if dist >= 2 * r + gap:
            best = (float(2 * r), a, b)
            hi = mid - 1
        else:
            lo = mid + 1
    if best is None:
        return None
    return {"d_mm": best[0], "centres_mm": [[float(best[1][0]), float(best[1][1])], [float(best[2][0]), float(best[2][1])]]}


# ---------------------------------------------------------------- 3-D bodies in the shank

def cylinder_points(od: float, length: float, step: float = 3.0) -> np.ndarray:
    """A coarse surface sample (spacing about `step`) of a cylinder centred on its origin with its axis along local z: for the search only; final
    margins are the oracle's (tools/envelope/oracle.clearance, 1 mm sampling)."""
    r, half = od / 2.0, length / 2.0
    n = max(12, int(np.ceil(2 * np.pi * r / step)))
    a = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ring = np.column_stack([np.cos(a), np.sin(a)])
    zs = np.linspace(-half, half, max(2, int(np.ceil(length / step)) + 1))
    side = np.vstack([np.column_stack([r * ring, np.full(n, z)]) for z in zs])
    caps = [side]
    for rr in np.arange(step, r - 1e-9, step):
        m = max(6, int(np.ceil(2 * np.pi * rr / step)))
        b = np.linspace(0, 2 * np.pi, m, endpoint=False)
        for z in (-half, half):
            caps.append(np.column_stack([rr * np.cos(b), rr * np.sin(b), np.full(m, z)]))
    caps.append(np.array([[0.0, 0.0, -half], [0.0, 0.0, half]]))
    return np.vstack(caps)


def euler_xyz(rx: float, ry: float, rz: float = 0.0) -> np.ndarray:
    """The oracle's pose rotation R = Rz Ry Rx (extrinsic x, then y, then z, degrees)."""
    from scipy.spatial.transform import Rotation
    return Rotation.from_euler("xyz", [rx, ry, rz], degrees=True).as_matrix()


def posed(pts: np.ndarray, poses: np.ndarray) -> np.ndarray:
    """(k, n, 3): the sample under each pose [tx, ty, tz, rx, ry, rz] (oracle convention)."""
    poses = np.atleast_2d(poses)
    out = np.empty((len(poses), len(pts), 3))
    for i, p in enumerate(poses):
        out[i] = pts @ euler_xyz(*p[3:6]).T + p[:3]
    return out


def shank_margins(pts: np.ndarray, poses: np.ndarray) -> tuple:
    """(least shank margin, largest slab overrun) per pose for a sampled body."""
    shank, _ = segments()
    P = posed(pts, poses)
    k, n = P.shape[:2]
    sd = shank.signed_distance(P.reshape(-1, 3)).reshape(k, n)
    z = P[:, :, 2]
    over = np.maximum(np.maximum(z.max(axis=1) - shank.z_top, (shank.z_top - shank.length) - z.min(axis=1)), 0.0)
    return sd.min(axis=1), over


def knee_clearance(pts: np.ndarray, poses: np.ndarray, radius: float) -> np.ndarray:
    """Least distance from the knee axis (the shank frame's y axis) of a posed body, less `radius` (>= 0: clear of the keep-out cylinder)."""
    P = posed(pts, poses)
    return np.hypot(P[:, :, 0], P[:, :, 2]).min(axis=1) - radius


def oracle_margin(od: float, length: float, pose, kind: str = "cylinder") -> dict:
    """The oracle's own margin (tools/envelope/oracle.clearance on shank_R, 1 mm sampling) of one posed cylinder."""
    from envelope import oracle
    shank, _ = segments()
    out = oracle.clearance(shank, [{"type": kind, "diameter": od, "length": length, "name": "body"}], np.atleast_2d(pose))
    return {"margin_mm": float(out["margin_mm"]), "slab_overrun_mm": float(out["slab_overrun_mm"]), "station_mm": float(out["station_mm"])}


def pattern_search(f, x0, steps, lo, hi, min_frac: float = 1 / 8, max_iter: int = 200):
    """Maximise f (a batch function: (k, n) -> (k,)) by compass search (axis and pairwise-diagonal moves) from x0 with per-coordinate steps, halved when no neighbour improves,
    down to steps * min_frac; coordinates clipped to [lo, hi]."""
    x = np.asarray(x0, float).copy()
    steps = np.asarray(steps, float).copy()
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    fx = float(f(x[None, :])[0])
    stop = steps * min_frac
    it = 0
    while (steps >= stop - 1e-12).all() and it < max_iter:
        it += 1
        cand = []
        for i in range(len(x)):
            for s in (-1.0, 1.0):
                c = x.copy()
                c[i] = np.clip(c[i] + s * steps[i], lo[i], hi[i])
                cand.append(c)
        for i in range(len(x)):          # diagonal moves in every coordinate pair: a max-min objective often improves only along a ridge
            for j in range(i + 1, len(x)):
                for si in (-1.0, 1.0):
                    for sj in (-1.0, 1.0):
                        c = x.copy()
                        c[i] = np.clip(c[i] + si * steps[i], lo[i], hi[i])
                        c[j] = np.clip(c[j] + sj * steps[j], lo[j], hi[j])
                        cand.append(c)
        cand = np.array(cand)
        v = f(cand)
        j = int(np.argmax(v))
        if v[j] > fx + 1e-9:
            x, fx = cand[j], float(v[j])
        else:
            steps = steps / 2.0
    return x, fx
