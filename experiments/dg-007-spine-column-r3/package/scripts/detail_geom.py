"""dg-007 detail: geometry helpers (mesh sections, ray casts, level frames). Imported by detail.py; no entry point.

Reuses round 2's levels.py (section_solid, body_region, frame_from_normal, read_obj) by import, pointed at this goal's meshes
(G/inputs/meshes) through levels.DEFAULT_MESH_DIR. Units mm. Level-local raster coordinates [ap, ml] from the disc centre, as round 2.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage

HERE = Path(__file__).resolve().parent
G = HERE.parents[1]
REPO = HERE.parents[3]
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2_SCRIPTS = r2path.R2_SCRIPTS

import levels as LV  # noqa: E402
import spinelib as sl  # noqa: E402

MESH_DIR_REL = "experiments/dg-007-spine-column-r3/inputs/meshes"
MESH_DIR = REPO / MESH_DIR_REL
# ringfit.mesh_sections reads LV.REPO / LV.DEFAULT_MESH_DIR; the vendored levels.py's REPO (its parents[4]) is not the repo root, so
# the directory is given absolute (an absolute right operand replaces the left one). Not written to any output.
LV.DEFAULT_MESH_DIR = str(MESH_DIR)
BODY_OBJ = "freyja-body-v3-workbench.obj"

GRID = LV.SOLID_GRID_MM
AP = LV.AP_AXIS
ML = LV.ML_AXIS
INSET = LV.ENDPLATE_INSET_MM                 # 3 mm [design, round 2]
REAL_FACE_EXCESS_MM = 1.0                    # [design] use the real face when the bone face at the disc centre lies > 1 mm beyond the mean plane

MOVING = ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
VERTS = ["T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5", "S"]

_C = {}


def meshes_present():
    return all((MESH_DIR / n).exists() for n in LV.OBJ_FILES)


def meshes():
    if "m" not in _C:
        m = {}
        for name in LV.OBJ_FILES:
            m.update(LV.read_obj(LV.mesh_path(MESH_DIR, name)))
        _C["m"] = m
    return _C["m"]


def body_mesh():
    if "body" not in _C:
        vs, fs = [], []
        with open(MESH_DIR / BODY_OBJ, "r", encoding="utf-8") as h:
            for line in h:
                if line.startswith("v "):
                    vs.append([float(x) for x in line.split()[1:4]])
                elif line.startswith("f "):
                    idx = [int(tok.split("/")[0]) for tok in line.split()[1:]]
                    idx = [i - 1 if i > 0 else len(vs) + i for i in idx]
                    for k in range(1, len(idx) - 1):
                        fs.append([idx[0], idx[k], idx[k + 1]])
        _C["body"] = (np.array(vs, float), np.array(fs, int))
    return _C["body"]


def raw_levels():
    if "raw" not in _C:
        _C["raw"] = sl.load_json(sl.LEVELS)
    return _C["raw"]


def level_geo():
    """Per level (T8/9 .. L5/S1): global disc centre, normal, frame (n, ap, ml), mean thickness."""
    if "lg" in _C:
        return _C["lg"]
    out = {}
    for lv in raw_levels()["levels"]:
        d = lv["disc"]
        c = np.array(d["centre_mm"], float)
        n = np.array(d["normal"], float)
        fr = LV.frame_from_normal(n)
        out[lv["level"]] = {"c": c, "n": fr[0], "frame": fr, "t": d["thickness_mm"]["mean"], "raw": lv}
    _C["lg"] = out
    return out


def vert_label(level, side):
    up, lo = level.split("/")
    if side == "upper":
        return up
    return "S" if lo == "S1" else (lo if not lo.isdigit() else up.rstrip("0123456789") + lo)


def to_global(level, ap, ml, n_off=0.0):
    g = level_geo()[level]
    nn, a, m = g["frame"]
    return g["c"] + ap * a + n_off * nn + ml * m


def to_frame(level, p):
    g = level_geo()[level]
    nn, a, m = g["frame"]
    d = np.asarray(p, float) - g["c"]
    return np.array([d @ a, d @ nn, d @ m])


# ------------------------------------------------------------------------------------------------ ray casts

def ray_hits(v, f, p, d):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    e1, e2 = b - a, c - a
    h = np.cross(d, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-12
    s = p - a
    inv = 1.0 / np.where(ok, det, 1.0)
    u = (s * h).sum(1) * inv
    q = np.cross(s, e1)
    w = (q @ d) * inv
    t = (e2 * q).sum(1) * inv
    hit = ok & (u >= 0) & (w >= 0) & (u + w <= 1) & (t > 1e-9)
    return np.sort(t[hit])


def face_depth(level, side, ap=0.0):
    """Distance from the disc mid-plane point (ap, 0) along the normal to the first bone of the upper (up) or lower (down) vertebra."""
    g = level_geo()[level]
    lab = vert_label(level, side)
    v, f = meshes()[LV.VERTEBRA_OBJECTS[lab]]
    p = to_global(level, ap, 0.0)
    d = g["n"] if side == "upper" else -g["n"]
    h = ray_hits(v, f, p, d)
    return float(h[0]) if len(h) else None


def skin_cover(p, d):
    """Distance from p along unit d to the body skin (first hit), mm; None if no hit."""
    v, f = body_mesh()
    h = ray_hits(v, f, np.asarray(p, float), np.asarray(d, float) / np.linalg.norm(d))
    return float(h[0]) if len(h) else None


# ------------------------------------------------------------------------------------------------ sections

def section(label, origin, frame, canal_centre=None):
    """Solid section rasters with distance maps (mm). canal_centre [ap, ml] picks the canal void."""
    v, f = meshes()[LV.VERTEBRA_OBJECTS[label]]
    sec = LV.section_solid(v, f, np.asarray(origin, float), frame)
    if sec is None:
        return None
    solid, voids, outside, nseg = sec
    reg = LV.body_region(solid)
    body = reg[0] if reg is not None else np.zeros_like(solid)
    out = {"solid": solid, "body": body, "body_wall_ap": reg[1] if reg else None,
           "d_body": ndimage.distance_transform_edt(body) * GRID,
           "d_in": ndimage.distance_transform_edt(solid) * GRID,
           "d_out": ndimage.distance_transform_edt(~solid) * GRID}
    canal = np.zeros_like(solid)
    if canal_centre is not None:
        i, j = ij(*canal_centre)
        if 0 <= i < solid.shape[0] and 0 <= j < solid.shape[1] and not solid[i, j]:
            lab, _ = ndimage.label(~solid)
            comp = lab == lab[i, j]
            X, Y = np.meshgrid(AP, ML, indexing="ij")
            canal = comp & ((X - canal_centre[0]) ** 2 + (Y - canal_centre[1]) ** 2 <= 12.0 ** 2)   # [design] 12 mm cap if the canal is open
    out["canal"] = canal
    out["d_canal"] = ndimage.distance_transform_edt(~canal) * GRID if canal.any() else None
    return out


def ij(ap, ml):
    return int(round((ap - LV.SOLID_LO[0]) / GRID)), int(round((ml - LV.SOLID_LO[1]) / GRID))


def val(arr, ap, ml, outside=0.0):
    if arr is None:
        return None
    i, j = ij(ap, ml)
    if not (0 <= i < arr.shape[0] and 0 <= j < arr.shape[1]):
        return outside
    return float(arr[i, j])


def disk_max(arr, ap, ml, r):
    """Largest value of a raster over a disk (mm)."""
    i0, j0 = ij(ap, ml)
    k = int(math.ceil(r / GRID))
    best = 0.0
    for di in range(-k, k + 1):
        for dj in range(-k, k + 1):
            if (di * GRID) ** 2 + (dj * GRID) ** 2 <= r * r:
                i, j = i0 + di, j0 + dj
                if 0 <= i < arr.shape[0] and 0 <= j < arr.shape[1]:
                    best = max(best, float(arr[i, j]))
    return best


def canal_centre(level, side):
    raw = raw_levels()
    lab = vert_label(level, side)
    if lab == "S":
        c = raw["column"]["sacrum"]["canal"]
        return [c["centre_ap_mm"], c.get("centre_ml_mm", 0.0)]
    v = {x["vertebra"]: x for x in raw["vertebrae"]}[lab]
    c = v.get("canal_projected") or v.get("canal")
    return [c["centre_ap_mm"], c.get("centre_ml_mm", 0.0)]


def level_sections(real_face=True):
    """Per level: the upper vertebra's lower-endplate section and the lower vertebra's upper-endplate section, INSET inside the face.
    The face is the mean disc plane (round 2's rule) unless the bone face at the disc centre lies more than REAL_FACE_EXCESS_MM beyond it;
    then the section is INSET inside the real face (recorded)."""
    key = "secs" if real_face else "secs_r2"
    if key in _C:
        return _C[key]
    out = {}
    for lev in MOVING:
        g = level_geo()[lev]
        rec = {"faces": {}}
        for side, sgn in (("upper", 1.0), ("lower", -1.0)):
            fd = face_depth(lev, side, 0.0)
            excess = (fd - g["t"] / 2) if fd is not None else None
            inset = INSET + (excess if (real_face and excess is not None and excess > REAL_FACE_EXCESS_MM) else 0.0)
            origin = g["c"] + sgn * (g["t"] / 2 + inset) * g["n"]
            lab = vert_label(lev, side)
            rec[side] = section(lab, origin, g["frame"], canal_centre(lev, side))
            if rec[side] is not None:
                rec[side]["origin"] = origin
            rec["faces"][side] = {"vertebra": lab, "face_depth_at_centre_mm": fd, "mean_half_disc_mm": g["t"] / 2,
                                  "excess_mm": excess, "section_inset_from_mean_face_mm": inset,
                                  "real_face_rule_used": inset != INSET}
        out[lev] = rec
    _C[key] = out
    return out


def mid_section(i, pivots):
    """Mid-height section of the vertebra below MOVING[i] (between MOVING[i] and MOVING[i + 1]); returns (section, frame-level name, origin,
    frame, tube centre [ap, ml] in that frame)."""
    a, b = level_geo()[MOVING[i]], level_geo()[MOVING[i + 1]]
    origin = (a["c"] + b["c"]) / 2
    n = a["n"] + b["n"]
    fr = LV.frame_from_normal(n / np.linalg.norm(n))
    pa, pb = pivots[i], pivots[i + 1]
    pm = (pa + pb) / 2
    nn, ap, ml = fr
    d = pm - origin
    lab = vert_label(MOVING[i], "lower")
    cc = canal_centre(MOVING[i], "lower")
    sec = section(lab, origin, fr, cc)
    return sec, origin, fr, [float(d @ ap), float(d @ ml)]


# ------------------------------------------------------------------------------------------------ grown bone (memo 115)

GROWN_SAMPLE_MM = 0.75     # [design] surface sample spacing; nearest-point error <= ~0.4 mm


def bone_tree():
    """KD tree of points sampled on the surfaces of T8..L5 and the sacrum (the bone memo 115 grows by the 10 mm route allowance)."""
    if "tree" not in _C:
        from scipy.spatial import cKDTree
        pts = []
        for lab in ["T8"] + VERTS:
            v, f = meshes()[LV.VERTEBRA_OBJECTS[lab]]
            v = np.asarray(v, float)
            f = np.asarray(f, int)
            a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
            emax = np.maximum(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1)), np.linalg.norm(a - c, axis=1))
            nsub = np.maximum(1, np.ceil(emax / GROWN_SAMPLE_MM)).astype(int)
            for k in np.unique(nsub):
                sel = nsub == k
                uu, ww = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing="ij")
                keep = uu + ww <= k
                u = (uu[keep] / k)[None, :, None]
                w = (ww[keep] / k)[None, :, None]
                p = a[sel][:, None, :] + u * (b[sel] - a[sel])[:, None, :] + w * (c[sel] - a[sel])[:, None, :]
                pts.append(p.reshape(-1, 3))
        _C["tree"] = cKDTree(np.vstack(pts))
    return _C["tree"]


def grown_protrusion(centre, frame, r, label, n=24):
    """Largest distance from the bone surface (T8..sacrum) over a circle of radius r round the 3D point centre, in the plane of frame
    (normal, ap, ml); points inside the vertebra `label` (ray parity) count 0. How far a boss of radius r stands outside the bone in 3D:
    memo 115 grows the bone by the 10 mm route allowance in 3D (exact distance transform), so this is the measure to hold to 10 mm."""
    nn, a, m = frame
    th = np.linspace(0, 2 * math.pi, n, endpoint=False)
    X = np.asarray(centre, float)[None, :] + r * (np.cos(th)[:, None] * a[None, :] + np.sin(th)[:, None] * m[None, :])
    X = np.vstack([X, np.asarray(centre, float)[None, :]])
    d, _ = bone_tree().query(X)
    v, f = meshes()[LV.VERTEBRA_OBJECTS[label]]
    v = np.asarray(v, float)
    f = np.asarray(f, int)
    ray = np.array([0.5773, 0.5774, 0.5773])
    inside = np.array([len(ray_hits(v, f, x, ray)) % 2 == 1 for x in X])
    return float(np.where(inside, 0.0, d).max())
