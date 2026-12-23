"""dg-007 spring room: where a two-way spring cartridge fits at each of the 9 moving levels, measured on the real meshes, and which stock
springs from package/data/spring_catalogue.json fit there at each common tendon tension T_full.

Entry point: python spring_room.py  (writes package/data/spring_room.json, spring_room_tables.md, figures/spring_room_*.png)
Optional: --no-figures, --levels T10/11,L4/5 (subset, used by the test).

Method (all geometry on the meshes, never on diameters):
- Each level's frame is round 2's levels.json frame (origin at the disc centre, [ap, n, ml], ap anterior, n up the column, ml right).
- Bone near the level (vertebrae T7..L5, sacrum, hip bones, ribs 9..12) is sampled on its surface (0.5 mm) and voxelised by ray parity along
  n, per object, on a grid of 0.5 mm (ap, ml) x 1 mm (n). The signed distance to bone (negative inside) and to the skin (positive inside
  the body) is stored on that grid.
- A candidate cylinder has its axis along the level's n axis, centre (ap, n, ml) on the grid, length L. Its largest radius is the least of:
  bone clearance (min signed distance along the axis - 1 mm [design]), skin (min signed skin distance - 5 mm, the frozen inner envelope),
  and the spinous envelope (its back face no prouder than the line through the two spinous tips, side view). d_max is twice the best
  radius over the site's region. The bone-only optimum is also reported, with the two envelope booleans computed on it.
- Travel: the cylinder's end points (centre +- L/2 along n) ride on the upper and lower vertebra; the upper one is rotated about the pivot
  (disc centre, or shifted forward by 2.5 mm) through the level's range from spinelib.levels(); travel = change in end-point distance,
  axis swing = change in axis direction.
- Join: required rate = P1 rate x T_full/1200 x (P1 lever / site lever)^2 (pairs split the rate); stroke = site travel; a spring fits when its
  rate is within +-25 % [design: the ticket's share band], preload + stroke stays within the maker's long-life deflection, and the cartridge
  (spring + tube) fits the site's d_max at its length.
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
G = PKG.parent
REPO = G.parents[1]
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2 = r2path.R2_PKG
import spinelib as sl  # noqa: E402

MESH = G / "inputs" / "meshes"
DATA = PKG / "data"
FIG = PKG / "figures"

# ---------------------------------------------------------------------------------------------------------------- design constants
BONE_CLEAR_MM = 1.0          # [design] brief: clear bone by 1 mm
SKIN_SHELL_MM = 5.0          # [design] frozen inner envelope = skin minus 5 mm shell (brief)
HOLLOW_SHELL_MM = 2.0        # [design] printed shell kept behind a cartridge buried in a slotted spinous row
HOLLOW_WALL_MM = 2.0         # [design] printed wall each side of that slot
LENGTHS = [10, 15, 20, 30, 40, 50, 60, 70, 80]      # mm; brief asks for 20..50, the rest so stock cartridges can be judged
REPORT_LEN = 30              # mm; the length at which the top-level site numbers are reported [design]
PIVOT_SHIFTS = [0.0, 2.5]    # mm forward of the disc centre (brief)
GRID_D = 0.5                 # mm, ap and ml grid step [design]
GRID_N = 1.0                 # mm, n grid step [design]
AP_RANGE = (-95.0, -8.0)
ML_RANGE = (-72.0, 72.0)
N_RANGE = (-60.0, 50.0)
NC_RANGE = (-28.0, 10.0)     # cylinder centre must sit between the two vertebrae [design]
T_FULL = [300, 600, 900, 1200, 1600, 2000]
RATE_BAND = 0.25             # [design] +-25 %, the ticket's per-level share band (rate sets share)
CROSS_MAX = 1.0              # [design] a pair may add to the other axis at most that axis's whole target (its own springs then go)
TUBE_WALL_MM = 1.5           # [design] aluminium tube wall of a cartridge
DISC_TUBE_GAP_MM = 0.5       # [design] radial clearance disc OD to tube (discs grow in OD when flattened)
WASHER_MM = 3.0              # [design] each sliding washer
CAP_MM = 2.0                 # [design] each end cap / retaining ring land
DIE_PRELOAD_MM = 1.0         # [design] keeps the spring captive against +-0.3 mm length tolerance (ISO 2768-m, adr-0024)
DISC_PRELOAD_FRAC = 0.20     # [design] of the per-disc max deflection; SPIROL asks 15 to 20 % of max load (fetch-summary)
DISC_NS_MAX = 40             # [design] longest series stack considered
DISC_NS_LIFE = 10            # SPIROL: fatigue charts valid for series stacks of 10 or fewer (fetch-summary)
DISC_NP = [1, 2, 3]          # parallel discs per set considered
T_REF = 1200.0               # N, P1's common tendon tension
TENDON_ML_MM = 9.0           # round 2 levels.py: back tendons at |ml| = 9 mm, behind the lamina at the back lever (leadcheck.json)
TENDON_KEEP_R_MM = 3.0       # [design] radius kept clear for a back tendon and its guide tube (bone clearance is added on top)

LEVEL_BONES = {  # vertebra -> (file, object)
    "T7": ("freyja-ribcage-spine.obj", "seventh_thoracic_vertebra"), "T8": ("freyja-ribcage-spine.obj", "eighth_thoracic_vertebra"),
    "T9": ("freyja-ribcage-spine.obj", "ninth_thoracic_vertebra"), "T10": ("freyja-ribcage-spine.obj", "tenth_thoracic_vertebra"),
    "T11": ("freyja-ribcage-spine.obj", "eleventh_thoracic_vertebra"), "T12": ("freyja-ribcage-spine.obj", "twelfth_thoracic_vertebra"),
    "L1": ("freyja-ribcage-spine.obj", "first_lumbar_vertebra"), "L2": ("freyja-skeleton-lumbar.obj", "second_lumbar_vertebra"),
    "L3": ("freyja-skeleton-lumbar.obj", "third_lumbar_vertebra"), "L4": ("freyja-skeleton-lumbar.obj", "fourth_lumbar_vertebra"),
    "L5": ("freyja-skeleton-lumbar.obj", "fifth_lumbar_vertebra"), "S1": ("freyja-skeleton-pelvis.obj", "sacrum_(NIH_3D_female)"),
}
OTHER_BONES = [("freyja-skeleton-pelvis.obj", "left_hip_bone_(NIH_3D_female)"), ("freyja-skeleton-pelvis.obj", "right_hip_bone_(NIH_3D_female)")] + [
    ("freyja-ribcage-ribs.obj", f"{s}_{r}_rib") for s in ("left", "right") for r in ("ninth", "tenth", "eleventh", "twelfth")]
SKIN = "freyja-body-v3-workbench.obj"
SITES = ["midline", "gutter_left", "gutter_right", "transverse_left", "transverse_right", "midline_hollowed"]
REP_LEVELS = ["T10/11", "L1/2", "L4/5"]


# ---------------------------------------------------------------------------------------------------------------- mesh input
def read_obj(path):
    """{object name or 'mesh': (vertices (n,3), triangles (m,3))}; polygons fanned; works with or without 'o' lines."""
    verts, faces, order, cur = [], {}, [], "mesh"
    with open(path, "r", encoding="utf-8") as fh:
        for line in fh:
            if line.startswith("v "):
                verts.append(line.split()[1:4])
            elif line.startswith("o "):
                cur = line[2:].strip()
            elif line.startswith("f "):
                if cur not in faces:
                    faces[cur] = []
                    order.append(cur)
                idx = [int(t.split("/")[0]) for t in line.split()[1:]]
                idx = [i - 1 if i > 0 else len(verts) + i for i in idx]
                for k in range(1, len(idx) - 1):
                    faces[cur].append((idx[0], idx[k], idx[k + 1]))
    v = np.array(verts, dtype=float)
    out = {}
    for name in order:
        f = np.array(faces[name], dtype=np.int64)
        used, inv = np.unique(f, return_inverse=True)
        out[name] = (v[used], inv.reshape(f.shape))
    return out


def sample_surface(v, f, spacing=0.5):
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    longest = np.max(np.stack([np.linalg.norm(b - a, axis=1), np.linalg.norm(c - b, axis=1), np.linalg.norm(a - c, axis=1)]), axis=0)
    steps = np.clip(np.ceil(longest / spacing), 1, 40).astype(int)
    chunks = []
    for k in np.unique(steps):
        w = np.array([(i / k, j / k, 1 - (i + j) / k) for i in range(k + 1) for j in range(k + 1 - i)])
        s = steps == k
        pts = w[:, 0][None, :, None] * a[s][:, None] + w[:, 1][None, :, None] * b[s][:, None] + w[:, 2][None, :, None] * c[s][:, None]
        chunks.append(pts.reshape(-1, 3))
    return np.concatenate(chunks)


class Grid:
    def __init__(self):
        self.ap = np.arange(AP_RANGE[0], AP_RANGE[1] + 1e-9, GRID_D)
        self.n = np.arange(N_RANGE[0], N_RANGE[1] + 1e-9, GRID_N)
        self.ml = np.arange(ML_RANGE[0], ML_RANGE[1] + 1e-9, GRID_D)
        self.shape = (len(self.ap), len(self.n), len(self.ml))

    def points(self):
        A, N, M = np.meshgrid(self.ap, self.n, self.ml, indexing="ij")
        return np.stack([A.ravel(), N.ravel(), M.ravel()], axis=1)


JIT = (0.0123, 0.0071)  # column jitter (mm) so a parity ray never hits a shared edge exactly


def parity_inside(grid, v, f):
    """Inside mask of one closed-ish triangle mesh (local coords [ap, n, ml]) by crossings along +n in every (ap, ml) column.
    Returns (mask, n_bad_columns) where a bad column has an odd total crossing count (open mesh) and is treated as outside."""
    na, nn, nm = grid.shape
    a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    P = np.stack([a, b, c], axis=1)                       # (m, 3 verts, 3)
    x, y, z = P[..., 0], P[..., 2], P[..., 1]             # x = ap, y = ml, z = n
    i0 = np.floor((x.min(1) - JIT[0] - grid.ap[0]) / GRID_D).astype(int)
    i1 = np.ceil((x.max(1) - JIT[0] - grid.ap[0]) / GRID_D).astype(int)
    j0 = np.floor((y.min(1) - JIT[1] - grid.ml[0]) / GRID_D).astype(int)
    j1 = np.ceil((y.max(1) - JIT[1] - grid.ml[0]) / GRID_D).astype(int)
    keep = (i1 >= 0) & (i0 < na) & (j1 >= 0) & (j0 < nm)
    x, y, z, i0, i1, j0, j1 = x[keep], y[keep], z[keep], i0[keep], i1[keep], j0[keep], j1[keep]
    det = (y[:, 1] - y[:, 2]) * (x[:, 0] - x[:, 2]) + (x[:, 2] - x[:, 1]) * (y[:, 0] - y[:, 2])
    ok = np.abs(det) > 1e-12
    x, y, z, i0, j0, i1, j1, det = x[ok], y[ok], z[ok], i0[ok], j0[ok], i1[ok], j1[ok], det[ok]
    spans = np.maximum(i1 - i0, j1 - j0)
    hits_i, hits_j, hits_n = [], [], []
    for sp in np.unique(spans):               # group triangles by footprint so big ones do not slow the small ones
        g = spans == sp
        gx, gy, gz, gi0, gj0, gi1, gj1, gd = x[g], y[g], z[g], i0[g], j0[g], i1[g], j1[g], det[g]
        for di in range(sp + 1):
            for dj in range(sp + 1):
                ii, jj = gi0 + di, gj0 + dj
                sel = (ii <= gi1) & (jj <= gj1) & (ii >= 0) & (ii < na) & (jj >= 0) & (jj < nm)
                if not sel.any():
                    continue
                px = grid.ap[ii[sel]] + JIT[0]
                py = grid.ml[jj[sel]] + JIT[1]
                xs, ys, zs, d = gx[sel], gy[sel], gz[sel], gd[sel]
                l1 = ((ys[:, 1] - ys[:, 2]) * (px - xs[:, 2]) + (xs[:, 2] - xs[:, 1]) * (py - ys[:, 2])) / d
                l2 = ((ys[:, 2] - ys[:, 0]) * (px - xs[:, 2]) + (xs[:, 0] - xs[:, 2]) * (py - ys[:, 2])) / d
                l3 = 1 - l1 - l2
                inn = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
                if inn.any():
                    hits_i.append(ii[sel][inn]); hits_j.append(jj[sel][inn])
                    hits_n.append(l1[inn] * zs[inn, 0] + l2[inn] * zs[inn, 1] + l3[inn] * zs[inn, 2])
    mask = np.zeros(grid.shape, dtype=bool)
    if not hits_i:
        return mask, 0
    hi, hj, hn = np.concatenate(hits_i), np.concatenate(hits_j), np.concatenate(hits_n)
    total = np.zeros((na, nm), dtype=np.int64)
    np.add.at(total, (hi, hj), 1)
    k = np.ceil((hn - grid.n[0]) / GRID_N).astype(int)
    k = np.clip(k, 0, nn)
    cnt = np.zeros((na, nn + 1, nm), dtype=np.int64)
    np.add.at(cnt, (hi, k, hj), 1)
    mask = (np.cumsum(cnt, axis=1)[:, :nn, :] % 2) == 1
    bad = (total % 2) == 1
    mask[bad[:, None, :].repeat(nn, axis=1)] = False
    return mask, int(bad.sum())


# ---------------------------------------------------------------------------------------------------------------- level geometry
def frame_of(lv):
    n = np.array(lv["frame"]["n"], float); n /= np.linalg.norm(n)
    ap = np.array(lv["frame"]["ap"], float); ap -= ap.dot(n) * n; ap /= np.linalg.norm(ap)
    ml = np.cross(ap, n)
    return np.array(lv["disc"]["centre_mm"], float), np.stack([ap, n, ml])


def to_local(p, origin, R):
    return (np.asarray(p, float) - origin) @ R.T


def surface_distance(grid, pts):
    """Distance (mm) from every grid node to the nearest surface sample, by a Euclidean distance transform of the voxels that hold
    samples (resolution about half a grid step)."""
    occ = np.zeros(grid.shape, dtype=bool)
    i = np.rint((pts[:, 0] - grid.ap[0]) / GRID_D).astype(int)
    k = np.rint((pts[:, 1] - grid.n[0]) / GRID_N).astype(int)
    j = np.rint((pts[:, 2] - grid.ml[0]) / GRID_D).astype(int)
    ok = (i >= 0) & (i < grid.shape[0]) & (k >= 0) & (k < grid.shape[1]) & (j >= 0) & (j < grid.shape[2])
    occ[i[ok], k[ok], j[ok]] = True
    if not occ.any():
        return np.full(grid.shape, 99.0)
    return ndimage.distance_transform_edt(~occ, sampling=(GRID_D, GRID_N, GRID_D))


def window_min(field, length_mm):
    """Min of field over a centred window of length_mm along n (axis 1)."""
    m = int(round(length_mm / GRID_N)) + 1
    return ndimage.minimum_filter1d(field, size=m, axis=1, mode="nearest")


def rot_fe(p, ang, pivot):
    q = p - pivot; c, s = math.cos(ang), math.sin(ang)
    return pivot + np.array([q[0] * c + q[1] * s, -q[0] * s + q[1] * c, q[2]])


def rot_lb(p, ang, pivot):
    q = p - pivot; c, s = math.cos(ang), math.sin(ang)
    return pivot + np.array([q[0], -q[2] * s + q[1] * c, q[2] * c + q[1] * s])


def site_regions(info, grid):
    """Boolean masks over (ap, ml) for each site, and their bounds (for the record)."""
    A, M = np.meshgrid(grid.ap, grid.ml, indexing="ij")
    tip_min = info["tip_line_ap_min"]
    lam = info["lamina_back_ap"]
    tr_ap, tr_ml, tr_max = info["tr_ap_mean"], info["tr_ml_mean"], info["tr_ml_max"]
    g_out = 0.75 * tr_ml
    reg = {
        "midline": (np.abs(M) <= 2.0) & (A >= tip_min - 10) & (A <= lam),
        "gutter_left": (M <= -4.0) & (M >= -g_out) & (A >= tip_min - 10) & (A <= tr_ap),
        "gutter_right": (M >= 4.0) & (M <= g_out) & (A >= tip_min - 10) & (A <= tr_ap),
        "transverse_left": (M <= -g_out) & (M >= -(tr_max + 8)) & (A >= tr_ap - 15) & (A <= tr_ap + 10),
        "transverse_right": (M >= g_out) & (M <= tr_max + 8) & (A >= tr_ap - 15) & (A <= tr_ap + 10),
    }
    reg["midline_hollowed"] = reg["midline"]
    bounds = {"midline": {"ml": [-2.0, 2.0], "ap": [tip_min - 10, lam]},
              "gutter": {"abs_ml": [4.0, g_out], "ap": [tip_min - 10, tr_ap]},
              "transverse": {"abs_ml": [g_out, tr_max + 8], "ap": [tr_ap - 15, tr_ap + 10]}}
    return reg, bounds


def load_meshes():
    files = {}
    for fn in sorted({f for f, _ in LEVEL_BONES.values()} | {f for f, _ in OTHER_BONES} | {SKIN}):
        files[fn] = read_obj(MESH / fn)
    return files


def measure_level(lv_raw, lv_sl, files, bone_samples, grid, gpts):
    name = lv_raw["level"]
    origin, R = frame_of(lv_raw)
    up, lo = lv_raw["upper"], lv_raw["lower"]
    lo = "S1" if name == "L5/S1" else lo
    loc = lv_raw["local"]
    # bone, cropped to the grid box + 20 mm
    box_lo = np.array([AP_RANGE[0], N_RANGE[0], ML_RANGE[0]]) - 20
    box_hi = np.array([AP_RANGE[1], N_RANGE[1], ML_RANGE[1]]) + 20
    pts_all, owner, inside = [], [], np.zeros(grid.shape, dtype=bool)
    bad_cols = 0
    for key, (v, f, s) in bone_samples.items():
        sl_ = to_local(s, origin, R)
        k = np.all((sl_ >= box_lo) & (sl_ <= box_hi), axis=1)
        if not k.any():
            continue
        pts_all.append(sl_[k]); owner.extend([key] * int(k.sum()))
        vl = to_local(v, origin, R)
        m, bad = parity_inside(grid, vl, f)  # whole mesh: cropping would break the parity count
        inside |= m; bad_cols += bad
    bone = np.concatenate(pts_all); owner = np.array(owner)
    d = surface_distance(grid, bone)
    # round 2's back tendon pair: straight lines along n at (ap = -back lever, ml = +-9); kept clear like bone
    A3 = gpts[:, 0].reshape(grid.shape); M3 = gpts[:, 2].reshape(grid.shape)
    blev = lv_sl["back_lever_mm"]
    dt = np.minimum(np.hypot(A3 + blev, M3 - TENDON_ML_MM), np.hypot(A3 + blev, M3 + TENDON_ML_MM)) - TENDON_KEEP_R_MM
    D = np.minimum(np.where(inside, -d, d), dt)
    # hollowed variant: the spinous row (|ml| <= 12, behind the lamina) is slotted
    lam = lv_sl["lamina_back_ap"]
    spin = (np.abs(bone[:, 2]) <= 12.0) & (bone[:, 0] < lam - 1.0) & np.isin(owner, [k for k in LEVEL_BONES if k != "S1"])
    dh = surface_distance(grid, bone[~spin])
    slot = (np.abs(M3) <= 12.0) & (A3 < lam - 1.0)
    Dh = np.minimum(np.where(inside & ~slot, -dh, dh), dt)
    # native spinous width (seen from behind), from the level's two vertebrae, outer half of the processes
    tips = loc["spinous"].get("tip_local_mesh") or {}
    tip_up = tips.get("upper")
    tip_lo = tips.get("lower")
    if tip_lo is None:  # sacrum: median crest, the most posterior sacral point near the midline below the disc
        sac = bone[(owner == "S1") & (np.abs(bone[:, 2]) <= 5) & (bone[:, 1] < -5) & (bone[:, 1] > -45)]
        tip_lo = sac[np.argmin(sac[:, 0])].tolist()
    tip_line_ap_min = min(tip_up[0], tip_lo[0])
    mid_ap = 0.5 * (lam + tip_line_ap_min)
    sp_own = spin & np.isin(owner, [up, lo]) & (bone[:, 0] < mid_ap) & (bone[:, 1] > tip_lo[1] - 5) & (bone[:, 1] < tip_up[1] + 15)
    native_w = float(2 * np.percentile(np.abs(bone[sp_own, 2]), 95)) if sp_own.sum() > 20 else None
    # skin: signed distance, positive inside the body
    sv, sf = files[SKIN]["mesh"]
    svl = to_local(sv, origin, R)
    k = np.all((svl[sf] >= box_lo - 30) & (svl[sf] <= box_hi + 30), axis=2).any(axis=1)
    skin_in, skin_bad = parity_inside(grid, svl, sf)  # whole skin, for the same reason
    ss = to_local(sample_surface(sv, sf[k], 0.5), origin, R)
    ds = surface_distance(grid, ss)
    S = np.where(skin_in, ds, -ds)
    # transverse processes
    tr = loc["transverse"]
    tr_rows = [tr[k_][s_] for k_ in ("upper", "lower") if tr.get(k_) for s_ in ("left", "right")]
    info = {"tip_up": tip_up, "tip_lo": tip_lo, "tip_line_ap_min": tip_line_ap_min, "lamina_back_ap": lam,
            "tr_ap_mean": float(np.mean([r["ap_mm"] for r in tr_rows])), "tr_ml_mean": float(np.mean([abs(r["ml_mm"]) for r in tr_rows])),
            "tr_ml_max": float(max(abs(r["ml_mm"]) for r in tr_rows)), "native_spinous_width_mm": native_w,
            "parity_bad_columns_bone": bad_cols, "parity_columns_total": int(grid.shape[0] * grid.shape[2]),
            "back_tendon_ap_ml": [-blev, TENDON_ML_MM], "parity_bad_columns_skin": skin_bad}
    return {"origin": origin, "R": R, "D": D, "Dh": Dh, "S": S, "info": info, "bone": bone, "owner": owner, "up": up, "lo": lo,
            "skin_local": ss}


def tip_line(info, n):
    (a1, n1), (a2, n2) = (info["tip_up"][0], info["tip_up"][1]), (info["tip_lo"][0], info["tip_lo"][1])
    return a1 + (a2 - a1) * (np.asarray(n) - n1) / (n2 - n1)


def best_cylinders(geo, grid, site, reg, L):
    """Constrained and bone-only best cylinders for one site and length."""
    info = geo["info"]
    D = geo["Dh"] if site == "midline_hollowed" else geo["D"]
    rb = window_min(D, L) - BONE_CLEAR_MM
    rs = window_min(geo["S"], L) - SKIN_SHELL_MM
    A = grid.ap[:, None, None]; Nc = grid.n[None, :, None]
    env_ap = np.maximum(tip_line(info, Nc - L / 2), tip_line(info, Nc + L / 2))
    re = np.broadcast_to(A - env_ap - (HOLLOW_SHELL_MM if site == "midline_hollowed" else 0.0), D.shape)
    ok_n = (grid.n >= NC_RANGE[0]) & (grid.n <= NC_RANGE[1])
    region = reg[site][:, None, :] & ok_n[None, :, None]
    r_all = np.minimum(np.minimum(rb, rs), re)
    out = {}
    for key, r in (("constrained", r_all), ("bone_only", rb)):
        rr = np.where(region, r, -np.inf)
        idx = np.unravel_index(np.argmax(rr), rr.shape)
        c = np.array([grid.ap[idx[0]], grid.n[idx[1]], grid.ml[idx[2]]])
        out[key] = {"r": float(rr[idx]), "centre": c, "rb": float(rb[idx]), "rs": float(rs[idx]), "re": float(re[idx])}
    return out


def travel(geo, lv_sl, centre, L, shift):
    pivot = np.array([shift, 0.0, 0.0])
    pu = centre + np.array([0, L / 2, 0]); pl = centre - np.array([0, L / 2, 0])
    L0 = np.linalg.norm(pu - pl); ax0 = (pu - pl) / L0
    res = {}
    for key, fn, ang in (("flex", rot_fe, math.radians(lv_sl["flex_deg"])), ("ext", rot_fe, -math.radians(lv_sl["ext_deg"])),
                         ("side_pos", rot_lb, math.radians(lv_sl["lb_deg"])), ("side_neg", rot_lb, -math.radians(lv_sl["lb_deg"]))):
        q = fn(pu, ang, pivot); Lq = np.linalg.norm(q - pl)
        sw = math.degrees(math.acos(min(1.0, float(np.dot((q - pl) / Lq, ax0)))))
        res[key] = (Lq - L0, sw)
    return {"travel_flex_mm": abs(res["flex"][0]), "travel_ext_mm": abs(res["ext"][0]),
            "travel_side_mm": max(abs(res["side_pos"][0]), abs(res["side_neg"][0])),
            "axis_swing_deg": max(v[1] for v in res.values()),
            "signs": {"flex": float(np.sign(res["flex"][0])), "ext": float(np.sign(res["ext"][0]))}}


# ---------------------------------------------------------------------------------------------------------------- catalogue join
def cartridge_die(row):
    od = row["od_mm"] + 2 * TUBE_WALL_MM
    return od, row["free_len_mm"] - DIE_PRELOAD_MM + 2 * WASHER_MM + 2 * CAP_MM


def d_at_len(site_rec, length):
    for L in LENGTHS:
        if L >= length - 1e-9:
            return site_rec["d_max_for_len"][str(L)]
    return None


def candidates(cat, k_req, stroke):
    """Stock options (die singles in a centring cartridge, die pairs opposed, disc stacks in a centring cartridge) meeting rate and life."""
    out = []
    for row in cat:
        if row["type"] == "die":
            k = row["rate_n_mm"]
            if abs(k / k_req - 1) <= RATE_BAND and DIE_PRELOAD_MM + stroke <= row["life_defl_mm"]:
                od, ln = cartridge_die(row)
                out.append({"unit": "centring_cartridge", "id": row["id"], "part_no": row["part_no"], "n": 1, "rate": k,
                            "preload_n": k * DIE_PRELOAD_MM, "force_n": k * (DIE_PRELOAD_MM + stroke), "od": od, "len": ln,
                            "life_use": (DIE_PRELOAD_MM + stroke) / row["life_defl_mm"]})
            # opposed pair: each spring k/2 of the unit; preload = stroke so both stay in contact; max compression 2 x stroke
            if abs(2 * k / k_req - 1) <= RATE_BAND and 2 * stroke + 0.5 <= row["life_defl_mm"]:
                od = row["od_mm"] + 2 * TUBE_WALL_MM
                ln = 2 * (row["free_len_mm"] - stroke - 0.5) + WASHER_MM + 2 * CAP_MM
                out.append({"unit": "opposed_pair", "id": row["id"], "part_no": row["part_no"], "n": 2, "rate": 2 * k,
                            "preload_n": k * (stroke + 0.5), "force_n": k * (2 * stroke + 0.5), "od": od, "len": ln,
                            "life_use": (2 * stroke + 0.5) / row["life_defl_mm"]})
        else:
            k1, s = row["rate_n_mm"], row["max_defl_mm"]
            for npar in DISC_NP:
                ns = max(1, int(round(npar * k1 / k_req)))
                if ns > DISC_NS_MAX:
                    continue
                k = npar * k1 / ns
                usable = ns * s * (1 - DISC_PRELOAD_FRAC)
                if abs(k / k_req - 1) <= RATE_BAND and usable >= stroke:
                    stack = ns * (row["free_len_mm"] + (npar - 1) * row["t_mm"])
                    od = row["od_mm"] + 2 * (DISC_TUBE_GAP_MM + TUBE_WALL_MM)
                    out.append({"unit": "disc_stack_cartridge", "id": row["id"], "part_no": row["part_no"], "n": ns * npar,
                                "stack": f"{ns}s x {npar}p", "rate": k, "preload_n": npar * row["max_load_n"] * DISC_PRELOAD_FRAC,
                                "force_n": npar * row["max_load_n"] * DISC_PRELOAD_FRAC + k * stroke, "od": od,
                                "len": stack + 2 * WASHER_MM + 2 * CAP_MM, "life_use": (DISC_PRELOAD_FRAC * ns * s + stroke) / (ns * s),
                                "life_chart_valid": ns <= DISC_NS_LIFE and npar <= 2})
                # opposed disc stacks: two stacks each of rate k_req/2 against a centre plate, each preloaded by at least the stroke
                ns2 = max(1, int(round(2 * npar * k1 / k_req)))
                if ns2 > DISC_NS_MAX:
                    continue
                k2 = npar * k1 / ns2
                pre = max(stroke, DISC_PRELOAD_FRAC * ns2 * s)
                if abs(2 * k2 / k_req - 1) <= RATE_BAND and pre + stroke <= ns2 * s:
                    stack = ns2 * (row["free_len_mm"] + (npar - 1) * row["t_mm"])
                    od = row["od_mm"] + 2 * (DISC_TUBE_GAP_MM + TUBE_WALL_MM)
                    out.append({"unit": "opposed_disc_stacks", "id": row["id"], "part_no": row["part_no"], "n": 2 * ns2 * npar,
                                "stack": f"2 x {ns2}s x {npar}p", "rate": 2 * k2, "preload_n": k2 * pre, "force_n": k2 * (pre + stroke),
                                "od": od, "len": 2 * (stack - pre) + WASHER_MM + 2 * CAP_MM, "life_use": (pre + stroke) / (ns2 * s),
                                "life_chart_valid": ns2 <= DISC_NS_LIFE and npar <= 2})
    for c in out:  # share of the full-range force that is a step at zero (breakaway); 0 for opposed units
        c["breakaway_frac"] = 0.0 if c["unit"].startswith("opposed") else c["preload_n"] / (c["preload_n"] + c["rate"] * stroke)
    return out


def r4(x):
    if isinstance(x, float):
        return float(f"{x:.4g}") if math.isfinite(x) else None
    if isinstance(x, dict):
        return {k: r4(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [r4(v) for v in x]
    if isinstance(x, (np.floating,)):
        return r4(float(x))
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def units_table():
    """Two-way unit types, parametric: overall diameter and length as functions of the spring (mm)."""
    return {
        "centring_cartridge": {
            "parts": "bought: one die spring (or disc stack); custom: 6061 tube, two sliding washers, through rod with a head, two end caps "
                     "held by bought internal retaining rings, two rod-end eyes; bought: two shoulder bolts as pins into printed bosses",
            "od_mm": f"spring hole/OD + 2 x {TUBE_WALL_MM} tube wall (+ 2 x {DISC_TUBE_GAP_MM} for discs)",
            "len_mm": f"spring free length - preload + 2 x {WASHER_MM} washers + 2 x {CAP_MM} caps (eyes outside the cylinder, on the bone)",
            "behaviour": "pull and push both compress the same spring; force steps by the preload at zero (breakaway), then rate k",
            "process": "tube, washers, caps and rod milled on the DMC2 (bores interpolated or 5 mm reamed, adr-0024 D2); no lathe needed for "
                       "a square or hex body variant; rod may be a bought shoulder bolt",
            "attach": "eye on each end over a shoulder bolt into a printed boss with a metal insert (heat-set or pressed); no glue (G3)",
            "service": "remove two shoulder bolts, unit comes out whole; spring swapped by removing one retaining ring"},
        "opposed_pair": {
            "parts": "bought: two die springs; custom: tube with a central fixed flange or a sliding centre plate on the rod, caps, eyes",
            "od_mm": "spring hole + 2 x tube wall",
            "len_mm": "2 x (free length - preload) + centre plate + 2 caps",
            "behaviour": "both springs preloaded against each other by at least the stroke: no breakaway, rate 2k through zero",
            "process": "as the centring cartridge", "attach": "as the centring cartridge", "service": "as the centring cartridge"},
        "disc_stack_on_shoulder_bolt": {
            "parts": "bought: disc springs, shoulder bolt (guide through Di), two hardened washers; custom: milled cup each side in a "
                     "printed process with a metal insert",
            "od_mm": "disc De + 2 x (0.5 gap + 1.5 wall) if housed; De + 1 bare",
            "len_mm": "n_s x (l0 + (n_p - 1) t) + washers",
            "behaviour": "one-way on its own: as a two-way unit it goes inside a centring cartridge (stack between the two sliding washers)",
            "process": "cups milled; discs and bolts bought", "attach": "bolt through both processes' bosses",
            "service": "unbolt; stack replaced as a set"},
        "tension_link_plus_bumper": {
            "parts": "bought: one die spring or disc stack, a cable or rod; custom: spring cup; the extension side is the spinous bumper "
                     "stop (urethane or UHMW pad on the process)",
            "od_mm": "spring OD + cup wall; the link itself is a 1.5 to 3 mm cable",
            "len_mm": "spring free length + cup; can sit off the level, e.g. inside the printed process",
            "behaviour": "flexion only through the spring; extension by contact on the bumper (stiff, a step at contact)",
            "process": "cup milled; pad cast in a printed mould (room-temperature urethane) or cut from UHMW sheet",
            "attach": "cable swaged to an anchor pin; pad held by a screw or a dovetail", "service": "pad and cable are wear parts"},
    }


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--levels", default=None)
    ap.add_argument("--out", default=str(DATA / "spring_room.json"))
    args = ap.parse_args(argv)
    raw = {l["level"]: l for l in sl.load_json(R2 / "data" / "levels.json")["levels"]}
    lvs = {l["level"]: l for l in sl.levels()}
    for r_ in sl.load_json(R2 / "data" / "leadcheck.json")["carried"]["B_custom_core"]["levels"]:
        lvs[r_["level"]]["back_lever_mm"] = r_["back_lever_mm"]
    p1 = {r["level"]: r for r in sl.load_json(PKG / "data" / "p1_explore.json")["springs"]}
    cat = sl.load_json(DATA / "spring_catalogue.json")["rows"]
    names = [l for l in lvs if (args.levels is None or l in args.levels.split(","))]
    files = load_meshes()
    bone_samples = {}
    for key, (fn, obj) in LEVEL_BONES.items():
        v, f = files[fn][obj]; bone_samples[key] = (v, f, sample_surface(v, f))
    for fn, obj in OTHER_BONES:
        v, f = files[fn][obj]; bone_samples[obj] = (v, f, sample_surface(v, f))
    grid = Grid(); gpts = grid.points()
    out_levels, geos = [], {}
    for name in names:
        lv_sl = lvs[name]
        geo = measure_level(raw[name], lv_sl, files, bone_samples, grid, gpts)
        reg, bounds = site_regions(geo["info"], grid)
        sites = {}
        for site in SITES:
            per_len, bone_only = {}, {}
            for L in LENGTHS:
                bc = best_cylinders(geo, grid, site, reg, L)
                per_len[str(L)] = bc["constrained"]; bone_only[str(L)] = bc["bone_only"]
            rep = per_len[str(REPORT_LEN)]
            c = rep["centre"]
            tr0 = [travel(geo, lv_sl, c, REPORT_LEN, s) for s in PIVOT_SHIFTS]
            bo = bone_only[str(REPORT_LEN)]
            re_bo = bo["re"]; rs_bo = bo["rs"]; r_bo = bo["r"]
            nat = geo["info"]["native_spinous_width_mm"]
            d_rep = max(0.0, 2 * rep["r"])
            fe_site = site.startswith("midline") or site.startswith("gutter")
            rec = {
                "lever_mm": (-c[0]) if fe_site else abs(c[2]),
                "lever_fe_mm": {str(s): s - c[0] for s in PIVOT_SHIFTS}, "lever_lb_mm": abs(c[2]),
                "centre_local_at_report_len": c.tolist(),
                "d_max_for_len": {str(L): max(0.0, 2 * per_len[str(L)]["r"]) for L in LENGTHS},
                "d_max_bone_only_for_len": {str(L): max(0.0, 2 * bone_only[str(L)]["r"]) for L in LENGTHS},
                "limit_at_report_len": min((("bone", rep["rb"]), ("skin", rep["rs"]), ("spinous_envelope", rep["re"])), key=lambda t: t[1])[0],
                "skin_clearance_mm": rep["rs"] + SKIN_SHELL_MM - max(rep["r"], 0.0),
                "inside_skin_minus_5": bool(rs_bo >= r_bo and r_bo > 0),
                "inside_spinous_envelope": bool(re_bo >= r_bo and r_bo > 0),
                "bone_only_at_report_len": {"d": max(0.0, 2 * r_bo), "centre_local": bo["centre"].tolist(),
                                            "skin_clearance_mm": rs_bo + SKIN_SHELL_MM - r_bo, "proud_of_tip_line_mm": max(0.0, r_bo - re_bo)},
                "travel_flex_mm": max(t["travel_flex_mm"] for t in tr0), "travel_ext_mm": max(t["travel_ext_mm"] for t in tr0),
                "travel_side_mm": max(t["travel_side_mm"] for t in tr0), "axis_swing_deg": max(t["axis_swing_deg"] for t in tr0),
                "travel_by_shift": {str(s): {k: v for k, v in t.items() if k != "signs"} for s, t in zip(PIVOT_SHIFTS, tr0)},
                "departure_mm": (max(0.0, d_rep + 2 * HOLLOW_WALL_MM - nat) if (site == "midline_hollowed" and nat and d_rep > 0) else 0.0),
            }
            t_up = cKDTree(geo["bone"][geo["owner"] == geo["up"]]); t_lo = cKDTree(geo["bone"][geo["owner"] == geo["lo"]])
            rec["attach_reach_mm"] = {"upper": float(t_up.query(c + np.array([0, REPORT_LEN / 2, 0]))[0]),
                                      "lower": float(t_lo.query(c - np.array([0, REPORT_LEN / 2, 0]))[0])}
            rec["needs_ball_ends"] = bool(rec["axis_swing_deg"] > 3.0)  # [design] a plain eye on a pin takes about +-3 deg of misalignment
            sites[site] = rec
        out_levels.append({"level": name, "zone": lv_sl["zone"], "info": geo["info"], "site_bounds": bounds,
                           "range_deg": {"flex": lv_sl["flex_deg"], "ext": lv_sl["ext_deg"], "side": lv_sl["lb_deg"]}, "sites": sites})
        geos[name] = geo
        print(name, {s: (round(sites[s]["d_max_for_len"]["30"], 1), round(sites[s]["lever_mm"], 1)) for s in SITES}, flush=True)

    # ---------------------------------------------------------------- join
    join, summary = [], {}
    for L_ in out_levels:
        name = L_["level"]; p = p1[name]
        for T in T_FULL:
            f = T / T_REF
            for axis in ("fe", "lb"):
                rows = []
                for site, rec in L_["sites"].items():
                    if axis == "lb" and site.startswith("midline"):
                        continue  # a midline spring has no side lever
                    if site in ("gutter_right", "transverse_right"):
                        continue  # mirror of the left; the pair is judged on the tighter side below
                    pair = site.startswith("gutter") or site.startswith("transverse")
                    if site.startswith("gutter") or site.startswith("transverse"):
                        mate = L_["sites"][site.replace("left", "right")]
                        recs = [rec, mate]
                    else:
                        recs = [rec]
                    if axis == "fe":
                        lever = min(r["lever_fe_mm"]["0.0"] for r in recs)
                        k_req = p["spinous_rate_n_mm"] * f * (p["r_spinous_mm"] / lever) ** 2 / (2 if pair else 1)
                        stroke = max(max(r["travel_flex_mm"], r["travel_ext_mm"]) for r in recs)
                    else:
                        lever = min(r["lever_lb_mm"] for r in recs)
                        k_req = p["transverse_rate_each_n_mm"] * f * (p["r_transverse_mm"] / lever) ** 2
                        stroke = max(r["travel_side_mm"] for r in recs)
                    # the same pair also stiffens the other axis: added stiffness over that axis's P1 target (rotational, N mm/rad)
                    k_fe_target = p["spinous_rate_n_mm"] * f * p["r_spinous_mm"] ** 2
                    k_lb_target = 2 * p["transverse_rate_each_n_mm"] * f * p["r_transverse_mm"] ** 2
                    nunits = 2 if pair else 1
                    if axis == "fe":
                        cross = nunits * k_req * min(r["lever_lb_mm"] for r in recs) ** 2 / k_lb_target
                    else:
                        cross = nunits * k_req * min(r["lever_fe_mm"]["0.0"] for r in recs) ** 2 / k_fe_target
                    cands = candidates(cat, k_req, stroke)
                    fits, short = [], None
                    for cnd in cands:
                        dmins = [d_at_len(r, cnd["len"]) for r in recs]
                        if any(dm is None for dm in dmins):
                            gap = None
                        else:
                            gap = min(dmins) - cnd["od"]
                        if gap is not None and gap >= 0:
                            fits.append({**cnd, "room_mm": gap})
                        else:
                            sh = (cnd["od"] - min(dmins)) if gap is not None else math.inf
                            if short is None or sh < short["_key"]:
                                short = {"_key": sh, "od_short_mm": None if not math.isfinite(sh) else sh, "id": cnd["id"],
                                         "unit": cnd["unit"], "len": cnd["len"], "od": cnd["od"],
                                         "note": None if math.isfinite(sh) else f"cartridge longer than {LENGTHS[-1]} mm"}
                    if short is not None:
                        short.pop("_key")
                    fits.sort(key=lambda c: (not c.get("life_chart_valid", True), abs(c["rate"] / k_req - 1), c["len"]))
                    rows.append({"site": site.replace("_left", "_pair") if pair else site, "lever_mm": lever, "k_req_n_mm": k_req,
                                 "stroke_mm": stroke, "force_req_n": k_req * stroke, "n_rate_life_ok": len(cands), "n_fit": len(fits),
                                 "best": fits[:3], "closest_misfit": None if fits else short,
                                 "departure_mm": max(r["departure_mm"] for r in recs), "cross_axis_frac": cross})
                for r in rows:
                    r["usable"] = bool(r["n_fit"] > 0 and r["cross_axis_frac"] <= CROSS_MAX)
                miss = [(r["closest_misfit"]["od_short_mm"], r["site"]) for r in rows
                        if r["n_fit"] == 0 and r["closest_misfit"] and r["closest_misfit"]["od_short_mm"] is not None]
                use = [r for r in rows if r["usable"]]
                blocked = [r["site"] for r in rows if r["n_fit"] > 0 and r["cross_axis_frac"] > CROSS_MAX]
                join.append({"level": name, "t_full_n": T, "axis": axis, "sites": rows,
                             "fits_blocked_by_cross_axis": [] if use else blocked,
                             "shortfall_mm": None if use or not miss else min(miss)[0], "shortfall_site": None if use or not miss else min(miss)[1],
                             "chosen": None if not use else {"site": min(use, key=lambda r: (r["departure_mm"] > 0, r["cross_axis_frac"]))["site"],
                                                             **{k: v for k, v in min(use, key=lambda r: (r["departure_mm"] > 0, r["cross_axis_frac"]))["best"][0].items()
                                                                if k in ("unit", "part_no", "stack", "rate", "od", "len", "breakaway_frac", "room_mm", "life_chart_valid", "force_n")}},
                             "fit": any(r["usable"] for r in rows),
                             "fit_without_departure": any(r["usable"] and r["departure_mm"] == 0 for r in rows)})
    for T in T_FULL:
        sub = [j for j in join if j["t_full_n"] == T]
        summary[str(T)] = {"levels_fe_fit": sorted({j["level"] for j in sub if j["axis"] == "fe" and j["fit"]}, key=list(lvs).index),
                           "levels_lb_fit": sorted({j["level"] for j in sub if j["axis"] == "lb" and j["fit"]}, key=list(lvs).index),
                           "levels_fe_fit_no_departure": sorted({j["level"] for j in sub if j["axis"] == "fe" and j["fit_without_departure"]}, key=list(lvs).index),
                           "all_levels_both_axes": all(j["fit"] for j in sub),
                           "all_levels_both_axes_no_departure": all(j["fit_without_departure"] for j in sub)}
    units_by_zone = {}
    for j in join:
        if j["t_full_n"] == 1200 and j["chosen"]:
            z = "junction" if j["level"] in sl.JUNCTION else "lumbar"
            key = f"{z}_{j['axis']}"
            units_by_zone.setdefault(key, {}).setdefault(j["chosen"]["unit"], 0)
            units_by_zone[key][j["chosen"]["unit"]] += 1
    ok_T = [T for T in T_FULL if summary[str(T)]["all_levels_both_axes"]]
    ok_T_nd = [T for T in T_FULL if summary[str(T)]["all_levels_both_axes_no_departure"]]
    gates = {
        "G4_fit_criterion": "a stock cartridge fits inside bone clearance 1 mm, skin minus 5 mm and the spinous tip line, at every level and axis",
        "G4_fit_at_1200": summary["1200"]["all_levels_both_axes"],
        "G4_fit_at_1200_no_departure": summary["1200"]["all_levels_both_axes_no_departure"],
        "G5_spring_life_criterion": "preload + stroke within the maker's long-life deflection (die) or 0.75 h0 with 20 % preload (disc); "
                                    "no maker rating at 1e7 cycles was read, so G5 at walking life is not shown by this check",
        "G5_life_at_1e7_shown": False,
    }
    result = {"schema": "per level, per site: room for a cartridge cylinder on the real meshes, travel over the level's range, and the stock "
                        "springs that fit; units mm, N, N/mm, deg",
              "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/spring_room.py",
              "inputs": {"levels": "experiments/dg-006-spine-column-r2/package/data/levels.json", "p1": "package/data/p1_explore.json",
                         "catalogue": "package/data/spring_catalogue.json", "meshes": sorted({f for f, _ in LEVEL_BONES.values()} | {SKIN, "freyja-ribcage-ribs.obj"})},
              "design_constants": {"bone_clear_mm": BONE_CLEAR_MM, "skin_shell_mm": SKIN_SHELL_MM, "hollow_shell_mm": HOLLOW_SHELL_MM,
                                   "hollow_wall_mm": HOLLOW_WALL_MM, "lengths_mm": LENGTHS, "report_len_mm": REPORT_LEN, "pivot_shifts_mm": PIVOT_SHIFTS,
                                   "grid_ap_ml_mm": GRID_D, "grid_n_mm": GRID_N, "rate_band": RATE_BAND, "tube_wall_mm": TUBE_WALL_MM,
                                   "disc_tube_gap_mm": DISC_TUBE_GAP_MM, "washer_mm": WASHER_MM, "cap_mm": CAP_MM, "die_preload_mm": DIE_PRELOAD_MM,
                                   "disc_preload_frac": DISC_PRELOAD_FRAC, "disc_ns_max": DISC_NS_MAX, "disc_ns_life": DISC_NS_LIFE,
                                   "t_full_n": T_FULL, "ball_end_swing_deg": 3.0, "cross_max": CROSS_MAX,
                                   "tendon_ml_mm": TENDON_ML_MM, "tendon_keep_r_mm": TENDON_KEEP_R_MM},
              "levels": out_levels, "join": join, "summary_by_t_full": summary,
              "largest_t_full_all_levels_fit": max(ok_T) if ok_T else None,
              "largest_t_full_all_levels_fit_no_departure": max(ok_T_nd) if ok_T_nd else None,
              "units": units_table(), "gates": gates, "chosen_units_at_1200_by_zone_axis": units_by_zone}
    Path(args.out).write_text(json.dumps(r4(result), indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    if args.levels is None:
        write_tables(r4(result))
    if not args.no_figures:
        figures(geos, r4(result))
    return result


# ---------------------------------------------------------------------------------------------------------------- tables and figures
def write_tables(res):
    L = []
    L.append("# Spring room per level and site (generated by package/scripts/spring_room.py; do not edit)\n")
    L.append("Every number below is a key in `package/data/spring_room.json`. Lengths in mm, rates in N/mm, forces in N.\n")
    L.append("## Room: largest cartridge diameter d_max (constrained by bone + 1 mm, skin - 5 mm and the spinous tip line), lever and travel\n")
    L.append("| Level | Site | lever (shift 0) | d at L=20 | 30 | 40 | 50 | 60 | 70 | limit at 30 | skin clear | bone-only d at 30 | inside skin-5 | inside tip line | travel flex / ext / side | swing deg | reach to bone up / down | departure |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|")
    for lv in res["levels"]:
        for s, r in lv["sites"].items():
            d = r["d_max_for_len"]
            L.append(f"| {lv['level']} | {s} | {r['lever_mm']} | {d['20']} | {d['30']} | {d['40']} | {d['50']} | {d['60']} | {d['70']} | "
                     f"{r['limit_at_report_len']} | {r['skin_clearance_mm']} | {r['bone_only_at_report_len']['d']} | {r['inside_skin_minus_5']} | "
                     f"{r['inside_spinous_envelope']} | {r['travel_flex_mm']} / {r['travel_ext_mm']} / {r['travel_side_mm']} | {r['axis_swing_deg']} | {r['attach_reach_mm']['upper']} / {r['attach_reach_mm']['lower']} | {r['departure_mm']} |")
    L.append("\n## Join with the catalogue: fitting stock options per level, axis and T_full\n")
    L.append("| Level | T_full | axis | site | k req | stroke | options meeting rate+life | fitting | cross-axis share | usable | best fit (unit, part, rate, od x len, breakaway share) | closest misfit (od short by) |")
    L.append("|---|---|---|---|---|---|---|---|---|---|---|---|")
    for j in res["join"]:
        for s in j["sites"]:
            b = s["best"][0] if s["best"] else None
            bt = f"{b['unit']}, {b['part_no']}{' ' + b.get('stack', '') if b.get('stack') else ''}, {b['rate']}, {b['od']} x {b['len']}, {b['breakaway_frac']}" if b else "none"
            m = s["closest_misfit"]
            mt = (f"{m['id']} {m['unit']} {m['od_short_mm']} mm" if m and m.get("od_short_mm") is not None else (m.get("note") if m else "")) if not b else ""
            L.append(f"| {j['level']} | {j['t_full_n']} | {j['axis']} | {s['site']} | {s['k_req_n_mm']} | {s['stroke_mm']} | {s['n_rate_life_ok']} | {s['n_fit']} | {s['cross_axis_frac']} | {s['usable']} | {bt} | {mt} |")
    L.append("\n## Summary by T_full\n")
    L.append("| T_full | FE fits at | LB fits at | FE fits without departure | every level both axes | without departure |")
    L.append("|---|---|---|---|---|---|")
    for T, s in res["summary_by_t_full"].items():
        L.append(f"| {T} | {', '.join(s['levels_fe_fit'])} | {', '.join(s['levels_lb_fit'])} | {', '.join(s['levels_fe_fit_no_departure'])} | "
                 f"{s['all_levels_both_axes']} | {s['all_levels_both_axes_no_departure']} |")
    L.append(f"\nLargest T_full with a fit at every level and axis: {res['largest_t_full_all_levels_fit']} "
             f"(`largest_t_full_all_levels_fit`); without departing from the fitted shape: {res['largest_t_full_all_levels_fit_no_departure']}.\n")
    (DATA / "spring_room_tables.md").write_text("\n".join(L) + "\n", encoding="utf-8", newline="\n")


def figures(geos, res):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    FIG.mkdir(exist_ok=True)
    colours = {"midline": "#c0392b", "gutter_left": "#2471a3", "gutter_right": "#2471a3", "transverse_left": "#1e8449",
               "transverse_right": "#1e8449", "midline_hollowed": "#b9770e"}
    for name in REP_LEVELS:
        if name not in geos:
            continue
        geo = geos[name]; lv = next(l for l in res["levels"] if l["level"] == name)
        b, own = geo["bone"], geo["owner"]
        keep = np.isin(own, [geo["up"], geo["lo"]]) & (b[:, 1] > -60) & (b[:, 1] < 45)
        bb = b[keep][::3]
        sk = geo["skin_local"]
        fig, axs = plt.subplots(1, 2, figsize=(12, 6.5))
        ax = axs[0]
        ax.scatter(bb[:, 0], bb[:, 1], s=0.2, c="#888888", alpha=0.25, linewidths=0)
        sm = sk[(np.abs(sk[:, 2]) < 2.0) & (sk[:, 0] < 0) & (np.abs(sk[:, 1]) < 70)]
        ax.scatter(sm[:, 0], sm[:, 1], s=2, c="k", label="skin, midline section")
        ax.scatter(sm[:, 0] + SKIN_SHELL_MM, sm[:, 1], s=0.5, c="#999999", label="skin - 5 mm (approx., shifted in ap)")
        info = lv["info"]
        ax.plot([info["tip_up"][0], info["tip_lo"][0]], [info["tip_up"][1], info["tip_lo"][1]], "k--", lw=1, label="spinous tip line")
        for s, r in lv["sites"].items():
            d = r["d_max_for_len"]["30"]
            if d <= 0 or s.endswith("right"):
                continue
            c = r["centre_local_at_report_len"]
            ax.add_patch(plt.Rectangle((c[0] - d / 2, c[1] - 15), d, 30, fill=False, ec=colours[s], lw=1.5, label=f"{s} d {d} x 30"))
        ax.plot(0, 0, "k+", ms=10)
        ax.set_xlabel("ap, mm (anterior +)"); ax.set_ylabel("n, mm (up the column)"); ax.set_aspect("equal")
        ax.set_xlim(-110, 30); ax.set_ylim(-65, 50); ax.set_title(f"{name}: side view (vertebrae {geo['up']} and {geo['lo']})")
        ax.legend(fontsize=6, loc="lower left")
        ax = axs[1]
        back = bb[bb[:, 0] < -15]
        ax.scatter(back[:, 2], back[:, 1], s=0.2, c="#888888", alpha=0.25, linewidths=0)
        for s, r in lv["sites"].items():
            d = r["d_max_for_len"]["30"]
            if d <= 0:
                continue
            c = r["centre_local_at_report_len"]
            ax.add_patch(plt.Rectangle((c[2] - d / 2, c[1] - 15), d, 30, fill=False, ec=colours[s], lw=1.5))
        ax.set_xlabel("ml, mm (right +), seen from behind"); ax.set_ylabel("n, mm"); ax.set_aspect("equal")
        ax.set_xlim(-75, 75); ax.set_ylim(-65, 50); ax.set_title("back view (bone behind ap -15 mm)")
        fig.tight_layout()
        fig.savefig(FIG / f"spring_room_{name.replace('/', '-')}.png", dpi=110)
        plt.close(fig)


if __name__ == "__main__":
    main()
