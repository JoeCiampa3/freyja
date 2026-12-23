"""dg-014 A1, the computed half (gate G2): how far the right arm adducts before its skin meets the rest of the body's skin, per shoulder flexion angle.

    python experiments/dg-014-shoulder-adduction-map/package/scripts/contact_map.py [--cache-dir data/envelope/cache] [--step-deg 5] [--aa-step-deg 1] [--spacing-mm 4] [--out DIR]

Inputs: the envelope cache (one signed-distance field per body, positive inside, 2 mm grid) and sim/models/freyja.xml. Outputs in --out (default package/data): contact_map.json (summary),
contact_map_grid.npz (depth over (fe, aa), and per obstacle and arm segment); figures in package/figures (or --fig-dir). Deterministic; no paths or times in the outputs.

Dependencies: numpy, and Pillow for the pictures. Nothing else on purpose: the machine this was written on had no mujoco, scipy or matplotlib and no permission to install them, so the three
things the repo's own code would have supplied are written out here and cross-checked by tests/test_contact_map.py:
  * the field lookup is field.Segment.signed_distance's formula (tools/envelope/field.py): trilinear at the cell centres;
  * the forward kinematics is read from the model XML (body pos, joint axis, order) and composed as MuJoCo composes the hinges of one body, in listed order. The tests compare it with real
    MuJoCo: the wasm build vendored in tools/workbench/vendor, and tools.envelope.joint_poses when mujoco is importable;
  * the frame of each body is tools/envelope/frames.py's: oracle point = model body point + meta["model_to_segment_mm"] for the trunk, zero offset for thigh and arm.

Convention: x anterior, y left, z up; right arm. fe > 0 flexion, aa > 0 adduction (elbow toward the midline, +y), ier > 0 internal rotation, degrees.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
PACKAGE = Path(__file__).resolve().parents[1]
MODEL = REPO / "sim" / "models" / "freyja.xml"
ARM = ("upper_arm_R", "forearm_R", "hand_R")
OBSTACLES = ("thorax", "abdomen", "pelvis", "head_neck", "thigh_R", "thigh_L")           # thigh_L is thigh_R mirrored in y; the left ARM is not an obstacle
MODEL_BODY = {"upper_arm_R": "upper_arm_right", "forearm_R": "forearm_right", "hand_R": "hand_right", "thorax": "thorax", "abdomen": "abdomen", "pelvis": "pelvis",
              "head_neck": "head_and_neck", "thigh_R": "thigh_right", "thigh_L": "thigh_left"}
FE_MIN, FE_MAX = -57.3, 172.0
AA_MIN, AA_MAX = -40.0, 90.0
TOLS = {"tol_0": 0.0, "tol_minus5": -5.0, "tol_plus10": 10.0}      # mm of depth at which contact is called; 0 is the criterion, the others are sensitivities
FLOOR_MM = -12.0                 # clearances larger than this are stored as this: no tolerance used here reaches it
KEEPOUT_BIN_MM = 5.0             # station bins of the zero-pose profile the keep-out is read from
SENS_IER, SENS_ELBOW, SENS_STEP = (-99.6, -60.0, -30.0, 0.0, 30.0, 60.0, 67.1), (0.0, 45.0, 90.0, 135.0, 157.0), 10.0   # out to the model's own rotation and elbow ranges (review 2)


# ---- bodies ------------------------------------------------------------------------------------------------------------------------------

def capped_edt(mask, h, cells=8):
    """Distance (mm) from each cell centre to the nearest True cell centre, exact up to `cells` cells along each axis, inf beyond (three windowed 1-D passes)."""
    big = 1e6
    d = np.where(mask, 0.0, big).astype(np.float32)
    for ax in range(3):
        out = d.copy()
        for k in range(1, cells + 1):
            lo = [slice(None)] * 3
            hi = [slice(None)] * 3
            lo[ax], hi[ax] = slice(None, -k), slice(k, None)
            lo, hi = tuple(lo), tuple(hi)
            np.minimum(out[lo], d[hi] + k * k, out=out[lo])
            np.minimum(out[hi], d[lo] + k * k, out=out[hi])
        d = out
    return np.where(d >= big, np.inf, h * np.sqrt(d))


def load(cache_dir, name):
    with np.load(Path(cache_dir) / f"{name}.npz", allow_pickle=False) as z:
        return {"o": z["o"], "h": float(z["h"]), "sd": z["sd"], "region": z["region"], "meta": json.loads(str(z["meta"]))}


def body_only(seg):
    """The field of this body alone. The cached sd is the distance to the skin of the WHOLE mesh, so the thorax's grid also reads "inside" in the A-pose arm and the thigh's in the
    fingertips; those cells are outside `region`. Cells of the region keep the cached value. Any other cell is outside the body: minus its distance to the body (never less than the cached
    distance to the skin when that is itself outside). Floored at FLOOR_MM."""
    sd, h = seg["sd"], seg["h"]
    solid = seg["region"] & (sd > 0)
    e = capped_edt(solid, h)
    ghost = -(e - h / 2)                                        # inside the mesh but another body: measured to the face of the nearest cell of this one
    outside = -np.maximum(np.abs(sd), e - h * np.sqrt(3) / 2)   # outside the mesh: the skin found may be the A-pose arm's, then the distance to this body is the larger
    g = np.where(seg["region"], sd, np.where(sd > 0, ghost, outside))
    return np.maximum(g, FLOOR_MM).astype(np.float32)


def sample(grid, o, h, p):
    """field.Segment.signed_distance on `grid`: trilinear between cell centres; off the grid the edge value less the distance to it."""
    g = (p - o) / h - 0.5
    n = np.array(grid.shape)
    gc = np.clip(g, 0, n - 1)
    i = np.minimum(gc.astype(np.int64), n - 2)
    f = gc - i
    flat, sy, sz = grid.ravel(), n[1] * n[2], n[2]
    b = i[:, 0] * sy + i[:, 1] * sz + i[:, 2]
    fx, fy, fz = f.T
    c = lambda k: flat[b + k] * (1 - fz) + flat[b + k + 1] * fz
    v = (c(0) * (1 - fy) + c(sz) * fy) * (1 - fx) + (c(sy) * (1 - fy) + c(sy + sz) * fy) * fx
    return v - np.linalg.norm((g - gc) * h, axis=1)


def skin_points(seg, spacing):
    """Points on the body's skin: the region's cells within one voxel of the skin, moved onto it along the field's gradient, thinned to one per `spacing` cube (the nearest to its centre).
    Cut planes carry no points: sd is the distance to the skin, not to the cuts."""
    sd, h = seg["sd"], seg["h"]
    near = seg["region"] & (np.abs(sd) < h)
    near[[0, -1]] = near[:, [0, -1]] = near[:, :, [0, -1]] = False
    ijk = np.argwhere(near)
    i, j, k = ijk.T
    grad = np.column_stack([sd[i + 1, j, k] - sd[i - 1, j, k], sd[i, j + 1, k] - sd[i, j - 1, k], sd[i, j, k + 1] - sd[i, j, k - 1]]) / (2 * h)
    norm = np.linalg.norm(grad, axis=1)
    ok = norm > 0.5                                             # a crease (medial axis at the skin): no direction to move in
    p = seg["o"] + h * (ijk[ok] + 0.5) - sd[i, j, k][ok, None] * grad[ok] / norm[ok, None]
    p = p[np.abs(sample(sd, seg["o"], h, p)) < h / 2]
    q = np.floor(p / spacing).astype(np.int64)
    off = np.linalg.norm(p / spacing - q - 0.5, axis=1)
    order = np.lexsort((p[:, 2], p[:, 1], p[:, 0], off, q[:, 2], q[:, 1], q[:, 0]))
    q = q[order]
    first = np.r_[True, np.any(np.diff(q, axis=0) != 0, axis=1)]
    return p[order][first]


# ---- the model ---------------------------------------------------------------------------------------------------------------------------

def axis_rotation(axis, deg):
    """Rodrigues, (n, 3, 3)."""
    a = np.asarray(axis, float) / np.linalg.norm(axis)
    t = np.radians(np.atleast_1d(np.asarray(deg, float)))[:, None, None]
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * (K @ K)


class Model:
    """Body origins at qpos0 (mm, world) and the right arm's hinges, from the XML. Refuses a body with its own rotation or an arm hinge off its body's origin."""

    def __init__(self, path=MODEL):
        root = ET.parse(path).getroot()
        assert root.find("compiler").get("angle") == "degree"
        self.pos, self.local, self.hinge = {}, {}, {}

        def walk(b, at):
            assert not {"quat", "euler", "axisangle", "xyaxes", "zaxis"} & set(b.attrib), b.get("name")
            loc = 1000.0 * np.array([float(v) for v in b.get("pos", "0 0 0").split()])
            self.local[b.get("name")], self.pos[b.get("name")] = loc, at + loc
            self.hinge[b.get("name")] = [(j.get("name"), np.array([float(v) for v in j.get("axis", "0 0 1").split()]), [float(v) for v in j.get("pos", "0 0 0").split()], j.get("range"))
                                         for j in b.findall("joint") if j.get("type") == "hinge"]
            for c in b.findall("body"):
                walk(c, at + loc)
        for b in root.find("worldbody").findall("body"):
            walk(b, np.zeros(3))
        arm = [MODEL_BODY[a] for a in ARM]
        assert [j[0] for b in arm for j in self.hinge[b]] == ["shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right", "elbow_right", "wrist_right"]
        assert all(not any(j[2]) for b in arm for j in self.hinge[b])

    def arm(self, fe, aa, ier=0.0, elbow=0.0, wrist=0.0):
        """{segment: (R (n, 3, 3), t (n, 3))}, world mm, for arrays of clinical angles; the polarity file's signs are the model's own (tests)."""
        q = np.broadcast_arrays(*[np.atleast_1d(np.asarray(v, float)) for v in (fe, aa, ier, elbow, wrist)])
        n = len(q[0])
        R, t, k, out = np.broadcast_to(np.eye(3), (n, 3, 3)), None, 0, {}
        for seg in ARM:
            b = MODEL_BODY[seg]
            t = np.broadcast_to(self.pos[b], (n, 3)) if t is None else t + R @ self.local[b]
            for _, axis, _, _ in self.hinge[b]:
                R = R @ axis_rotation(axis, q[k])
                k += 1
            out[seg] = (R, t)
        return out

    def humerus(self, fe, aa):
        """Unit vector shoulder to elbow (thorax axes), and ISB elevation theta (from straight down) and plane phi (0 lateral, +90 forward), degrees."""
        d = self.arm(fe, aa)["upper_arm_R"][0] @ np.array([0.0, 0.0, -1.0])
        theta = np.degrees(np.arccos(np.clip(-d[:, 2], -1, 1)))
        return d, theta, np.degrees(np.arctan2(d[:, 0], -d[:, 1]))


class Scene:
    def __init__(self, cache_dir, spacing):
        self.model, self.cache_dir = Model(), cache_dir
        self.obst, self.inputs = {}, {}
        for n in OBSTACLES:
            src = "thigh_R" if n == "thigh_L" else n
            seg = load(cache_dir, src)
            off = np.array(seg["meta"].get("model_to_segment_mm", [0.0, 0.0, 0.0]))
            assert src == "thigh_R" or "model_to_segment_mm" in seg["meta"]
            grid = self.obst["thigh_R"]["grid"] if n == "thigh_L" else body_only(seg)
            self.obst[n] = {"grid": grid, "o": seg["o"], "h": seg["h"], "org": self.model.pos[MODEL_BODY[n]] - off, "mirror": n == "thigh_L", "meta": seg["meta"]}
            self.inputs[src] = seg["meta"]["inputs_sha256_12"]
        self.segs = {n: load(cache_dir, n) for n in ARM}
        self.inputs.update({n: self.segs[n]["meta"]["inputs_sha256_12"] for n in ARM})
        self.base = {n: -(self.model.pos[MODEL_BODY[n]] - self.model.pos["upper_arm_right"])[2] for n in ARM}      # station of each segment's origin
        self.keepout = -np.inf
        self.resample(spacing)

    def resample(self, spacing):
        self.spacing = spacing
        self.all_points = {n: skin_points(self.segs[n], spacing) for n in ARM}
        self.set_keepout(self.keepout)

    def set_keepout(self, s0):
        self.keepout = s0
        self.points = {n: p[self.base[n] - p[:, 2] >= s0] for n, p in self.all_points.items()}

    def depth_in(self, name, world):
        """Signed depth (mm, positive inside) of world points in one obstacle, floored."""
        ob = self.obst[name]
        p = world - ob["org"] if not ob["mirror"] else world * [1, -1, 1] - ob["org"] * [1, -1, 1]
        out = np.full(len(p), FLOOR_MM)
        lo, hi = ob["o"], ob["o"] + ob["h"] * np.array(ob["grid"].shape)
        near = np.flatnonzero(np.all((p > lo + FLOOR_MM) & (p < hi - FLOOR_MM), axis=1))
        if len(near):
            out[near] = np.maximum(sample(ob["grid"], ob["o"], ob["h"], p[near]), FLOOR_MM)
        return out

    def pairs(self, fe, aa, ier=0.0, elbow=0.0):
        """(n, obstacles, segments) deepest arm skin point of each segment in each obstacle, for n poses."""
        T = self.model.arm(fe, aa, ier, elbow)
        n = len(T["hand_R"][1])
        out = np.empty((n, len(OBSTACLES), len(ARM)), np.float32)
        for j, s in enumerate(ARM):
            R, t = T[s]
            w = (np.einsum("nij,pj->npi", R, self.points[s]) + t[:, None, :]).reshape(-1, 3)
            for i, o in enumerate(OBSTACLES):
                out[:, i, j] = self.depth_in(o, w).reshape(n, -1).max(axis=1)
        return out


    def deepest_station(self, fe, aa, obstacle, segment):
        """Station (mm below the shoulder joint centre along the straight arm) of the segment's deepest point in the obstacle at one pose."""
        R, t = self.model.arm(fe, aa)[segment]
        p = self.points[segment]
        return float(self.base[segment] - p[int(np.argmax(self.depth_in(obstacle, p @ R[0].T + t[0]))), 2])


# ---- sweeps ------------------------------------------------------------------------------------------------------------------------------

def fe_values(step):
    k = np.arange(np.ceil(FE_MIN / step), np.floor(FE_MAX / step) + 1) * step
    return np.unique(np.r_[FE_MIN, k, 90.0, FE_MAX])


def aa_values(step):
    return AA_MIN + step * np.arange(int(round((AA_MAX - AA_MIN) / step)) + 1)


_SCENE = None


def _job(a):
    fe, aa, ier, elbow = a
    return _SCENE.pairs(fe, aa, ier, elbow)


def sweep(scene, fe, aa, ier=0.0, elbow=0.0, pool=None):
    """(fe, aa, obstacle, segment) depths."""
    global _SCENE
    _SCENE = scene
    jobs = [(f, aa, ier, elbow) for f in fe]
    with mp.get_context("fork").Pool(4) as p:
        return np.array(p.map(_job, jobs, chunksize=1))


def limit(aa, d, tol):
    """(limit, state, index of the first pose in contact). Start at the most abducted clear angle, go up to the first depth > tol, interpolate the depth linearly to tol. States: contact;
    none (clear all the way up); never_clear (in contact over the whole scanned range)."""
    hit = d > tol
    if hit.all():
        return None, "never_clear", None
    a = int(np.argmin(hit))
    if not hit[a:].any():
        return None, "none", None
    k = a + int(np.argmax(hit[a:]))
    return float(aa[k - 1] + (tol - d[k - 1]) / (d[k] - d[k - 1]) * (aa[k] - aa[k - 1])), "contact", k


REFERENCE_ARM = (0, 1)            # indices into ARM: the upper arm below the keep-out and the forearm; the hand is reported apart (claims C5)


def limits(aa, pairs, tol, segs=None):
    """First contact per flexion row. `segs` (indices into ARM) restricts the arm to those segments; None is the whole arm with the hand."""
    segs = list(range(len(ARM))) if segs is None else list(segs)
    out = []
    for row in pairs:
        sub = row[:, :, segs]
        v, state, k = limit(aa, sub.max(axis=(1, 2)), tol)
        r = {"aa_deg": v, "state": state, "obstacle": None, "segment": None}
        if k is not None:
            i, j = np.unravel_index(int(np.argmax(sub[k])), sub[k].shape)
            r.update(obstacle=OBSTACLES[i], segment=ARM[segs[j]])
        out.append(r)
    return out


def zero_profile(scene):
    """Zero pose, all arm points: per station bin the deepest point in the thorax and in anything."""
    T = scene.model.arm(0.0, 0.0)
    st, dep, seg = [], [], []
    for j, s in enumerate(ARM):
        p = scene.all_points[s]
        w = p @ T[s][0][0].T + T[s][1][0]
        st.append(scene.base[s] - p[:, 2])
        dep.append(np.column_stack([scene.depth_in(o, w) for o in OBSTACLES]))
        seg.append(np.full(len(p), j))
    st, dep, seg = np.concatenate(st), np.concatenate(dep), np.concatenate(seg)
    b = np.floor(st / KEEPOUT_BIN_MM).astype(int)
    rows = []
    for k in np.unique(b):
        m = b == k
        i, o = np.unravel_index(int(np.argmax(dep[m])), dep[m].shape)
        rows.append({"station_mm": float(k * KEEPOUT_BIN_MM), "points": int(m.sum()), "thorax_mm": float(dep[m, 0].max()), "any_mm": float(dep[m].max()),
                     "deepest_obstacle": OBSTACLES[o] if dep[m].max() > FLOOR_MM else None, "deepest_segment": ARM[int(seg[m][i])]})
    return rows


def choose_keepout(profile):
    """The keep-out, from the zero pose alone and before any other pose is computed: the station where the arm's skin and the thorax's separate, i.e. the upper edge of the last station bin
    that has a point inside the thorax. The arm above it (shoulder cap to axilla) overlaps the thorax by construction (adr-0007 D5: shared joint zones) and is left out of the test."""
    return max(r["station_mm"] for r in profile if r["thorax_mm"] > 0) + KEEPOUT_BIN_MM


# ---- results -----------------------------------------------------------------------------------------------------------------------------

r4 = lambda v: None if v is None else round(float(v), 4) + 0.0


def build_rows(scene, fe, aa, grid):
    """One row per flexion angle: the limit for each tolerance, what is touched first, the direction of the humerus there, and the limit with the hand (or one obstacle) ignored."""
    by_tol = {k: limits(aa, grid, t) for k, t in TOLS.items()}
    nohand, noupper = limits(aa, grid, 0.0, (0, 1)), limits(aa, grid, 0.0, (1, 2))
    rows = []
    for i, f in enumerate(fe):
        row = {"fe_deg": r4(f)}
        for k in TOLS:
            r = dict(by_tol[k][i])
            if r["aa_deg"] is not None:
                d, th, ph = scene.model.humerus(f, r["aa_deg"])
                r.update(direction_xyz=[r4(v) for v in d[0]], isb_elevation_deg=r4(th[0]), isb_plane_deg=r4(ph[0]))
            r["aa_deg"] = r4(r["aa_deg"])
            row[k] = r
        row["tol_0_without_hand"] = {**nohand[i], "aa_deg": r4(nohand[i]["aa_deg"])}
        row["tol_0_forearm_and_hand_only"] = {**noupper[i], "aa_deg": r4(noupper[i]["aa_deg"])}
        t0 = row["tol_0"]
        t0["contact_station_mm"] = None if t0["aa_deg"] is None else r4(scene.deepest_station(f, t0["aa_deg"], t0["obstacle"], t0["segment"]))
        d = grid[i].max(axis=(1, 2))
        k0 = int(np.argmin(np.abs(aa)))
        row["depth_at_aa_0_mm"] = r4(d[k0])
        hit = d > 0
        row["contact_intervals_tol_0"] = int(hit[0]) + int(((~hit[:-1]) & hit[1:]).sum())      # more than 1: the arm would come clear again further up
        rows.append(row)
    return rows


def compare(fe_a, lim_a, fe_b, lim_b):
    """Largest |difference| of two limit lists at the flexion angles both have, and how many angles changed state."""
    b = {round(float(f), 6): r for f, r in zip(fe_b, lim_b)}
    worst, at, flips, n = 0.0, None, [], 0
    for f, r in zip(fe_a, lim_a):
        q = b.get(round(float(f), 6))
        if q is None:
            continue
        if r["state"] != q["state"]:
            flips.append(r4(f))
        elif r["aa_deg"] is not None:
            n += 1
            if abs(r["aa_deg"] - q["aa_deg"]) > worst:
                worst, at = abs(r["aa_deg"] - q["aa_deg"]), float(f)
    return {"compared_angles": n, "largest_change_deg": r4(worst), "at_fe_deg": r4(at), "state_changes_at_fe_deg": flips}


def between(fe_a, lim_a, fe_b, lim_b):
    """The fine sweep's new flexion angles against the coarse limit interpolated linearly to them (both neighbours in contact)."""
    worst, at, over = 0.0, None, []
    known = {round(float(f), 6) for f in fe_a}
    for f, r in zip(fe_b, lim_b):
        if round(float(f), 6) in known or r["aa_deg"] is None:
            continue
        k = int(np.searchsorted(fe_a, f))
        lo, hi = lim_a[k - 1]["aa_deg"], lim_a[k]["aa_deg"]
        if lo is None or hi is None:
            continue
        e = abs(r["aa_deg"] - (lo + (hi - lo) * (f - fe_a[k - 1]) / (fe_a[k] - fe_a[k - 1])))
        if e > 1.0:
            over.append(r4(f))
        if e > worst:
            worst, at = e, float(f)
    return {"largest_error_deg": r4(worst), "at_fe_deg": r4(at), "over_1_deg_at_fe_deg": over}


def sensitivity(scene, aa, base):
    """Limit over internal/external rotation and elbow flexion on the coarse flexion grid: (rows for the whole arm with the hand, rows for the reference arm)."""
    fe = fe_values(SENS_STEP)
    lim, ref = {}, {}
    for ier in SENS_IER:
        for el in SENS_ELBOW:
            g = sweep(scene, fe, aa, ier, el)
            lim[(ier, el)] = limits(aa, g, 0.0)
            ref[(ier, el)] = limits(aa, g, 0.0, REFERENCE_ARM)
    out = []
    for table in (lim, ref):
        rows = []
        for i, f in enumerate(fe):
            per = [{"ier_deg": k[0], "elbow_deg": k[1], **v[i], "aa_deg": r4(v[i]["aa_deg"])} for k, v in table.items()]
            val = lambda r: {"never_clear": -np.inf, "none": np.inf}.get(r["state"], r["aa_deg"])
            order = sorted(per, key=lambda r: (val(r), abs(r["ier_deg"]), r["elbow_deg"], r["ier_deg"]))
            straight = [val(r) for r in per if r["elbow_deg"] == 0.0]
            rows.append({"fe_deg": r4(f), "worst": order[0], "best": order[-1], "all": per,
                         "elbow_straight_spread_deg": r4(float(max(straight) - min(straight))) if np.isfinite(straight).all() else None})
        out.append(rows)
    return out[0], out[1]


# ---- pictures (Pillow) -------------------------------------------------------------------------------------------------------------------

def _font(size):
    from PIL import ImageFont
    return ImageFont.load_default(size)


def silhouettes(scene, lim0, path):
    """Front and side views of the obstacles' skin and the posed arm."""
    from PIL import Image, ImageDraw
    at = lambda f: next((r["aa_deg"] for r in lim0 if r["fe_deg"] == f), None)
    poses = [(0.0, 0.0), (0.0, at(0.0)), (90.0, 0.0), (90.0, 45.0), (170.0, 0.0)]
    poses = [p for p in poses if p[1] is not None]
    S, W, H, z1 = 0.28, 400, 470, 2060.0
    im = Image.new("RGB", (W * len(poses), 2 * H + 20), "white")
    dr = ImageDraw.Draw(im)
    body = []
    for n, ob in scene.obst.items():
        seg = {"region": load(scene.cache_dir, "thigh_R" if n == "thigh_L" else n)["region"], "h": ob["h"], "o": ob["o"], "sd": load(scene.cache_dir, "thigh_R" if n == "thigh_L" else n)["sd"]}
        p = skin_points(seg, 8.0)
        body.append(p + ob["org"] if not ob["mirror"] else (p + ob["org"] * [1, -1, 1]) * [1, -1, 1])
    body = np.vstack(body)
    colours = {"upper_arm_R": (42, 120, 214), "forearm_R": (27, 175, 122), "hand_R": (224, 90, 40)}
    for c, (fe, aa) in enumerate(poses):
        T = scene.model.arm(fe, aa)
        for view in (0, 1):                                    # 0 front (the viewer faces the body: its right is on the left), 1 its right side seen from the right (anterior to the right)
            ox, oy = c * W + W // 2, view * H + 28
            def put(p, col):
                u = (ox + S * p[:, 1] if view == 0 else ox + S * (p[:, 0] - 43.0)).astype(int)
                v = (oy + S * (z1 - p[:, 2])).astype(int)
                for x, y in zip(u.tolist(), v.tolist()):
                    if c * W <= x < (c + 1) * W and 0 <= y < im.height:
                        im.putpixel((x, y), col)
            put(body, (185, 185, 180))
            for s in ARM:
                put(scene.all_points[s] @ T[s][0][0].T + T[s][1][0], colours[s])
            dr.text((c * W + 8, view * H + 6), f"{('front', 'right side')[view]}: flexion {fe:g}, adduction {aa:.1f}", fill=(30, 30, 30), font=_font(14))
    dr.text((8, im.height - 20), "grey: body (left arm not drawn, not an obstacle)   blue: upper arm   green: forearm   orange: hand. Front view: the body's right is on the left.", fill=(30, 30, 30), font=_font(13))
    im.save(path)


def heatmap(fe, aa, grid, path):
    """Depth over (flexion, adduction) with the three limits and the range the model has today."""
    from PIL import Image, ImageDraw
    d = grid.max(axis=(2, 3))
    L, T, sx, sy = 70, 50, 4, 5
    x = lambda f: L + sx * (f - FE_MIN)
    y = lambda a: T + sy * (AA_MAX - a)
    W, H = int(x(FE_MAX)) + 250, int(y(AA_MIN)) + 60
    im = Image.new("RGB", (W, H), "white")
    dr = ImageDraw.Draw(im)
    edges = np.r_[fe[0], (fe[1:] + fe[:-1]) / 2, fe[-1]]
    ea = np.r_[aa[0], (aa[1:] + aa[:-1]) / 2, aa[-1]]
    def colour(v):
        if v <= 0:
            t = -v / -FLOOR_MM
            return tuple(int(a + (b - a) * t) for a, b in zip((205, 222, 240), (250, 250, 248)))
        t = min(v / 60.0, 1.0)
        return tuple(int(a + (b - a) * t) for a, b in zip((250, 215, 190), (150, 45, 20)))
    for i in range(len(fe)):
        for j in range(len(aa)):
            dr.rectangle([x(edges[i]), y(ea[j + 1]), x(edges[i + 1]), y(ea[j])], fill=colour(float(d[i, j])))
    for tol, col, w in ((-5.0, (40, 90, 190), 2), (10.0, (120, 60, 160), 2), (0.0, (0, 0, 0), 4)):
        prev = None
        for f, r in zip(fe, limits(aa, grid, tol)):
            cur = None if r["aa_deg"] is None else (x(f), y(r["aa_deg"]))
            if prev and cur:
                dr.line([prev, cur], fill=col, width=w)
            prev = cur
    dr.rectangle([x(FE_MIN), y(0), x(FE_MAX), y(AA_MIN)], outline=(20, 120, 60), width=2)
    for f in (-50, 0, 50, 90, 130, 172):
        dr.line([x(f), y(AA_MIN), x(f), y(AA_MIN) + 5], fill="black")
        dr.text((x(f) - 10, y(AA_MIN) + 8), str(f), fill="black", font=_font(13))
    for a in range(-40, 91, 10):
        dr.text((L - 34, y(a) - 8), str(a), fill="black", font=_font(13))
    dr.text((x(20), H - 26), "shoulder flexion, degrees", fill="black", font=_font(14))
    dr.text((8, 24), "adduction, degrees", fill="black", font=_font(14))
    dr.text((8, 4), "How deep the arm's skin is inside the body: hard skin, rotation 0, elbow straight", fill="black", font=_font(16))
    lx = int(x(FE_MAX)) + 14
    for k, (t, col) in enumerate((("first contact", (0, 0, 0)), ("5 mm clearance kept", (40, 90, 190)), ("10 mm of give", (120, 60, 160)), ("model range today (aa <= 0)", (20, 120, 60)))):
        dr.line([lx, T + 20 + 24 * k, lx + 24, T + 20 + 24 * k], fill=col, width=3)
        dr.text((lx + 30, T + 12 + 24 * k), t, fill="black", font=_font(13))
    for k, v in enumerate((-12, -6, 0.01, 15, 30, 45, 60)):
        dr.rectangle([lx, T + 130 + 22 * k, lx + 24, T + 150 + 22 * k], fill=colour(v), outline=(150, 150, 150))
        dr.text((lx + 30, T + 132 + 22 * k), {-12: "clear by 12 mm or more", 0.01: "touching", 60: "60 mm deep or more"}.get(v, f"{-v:g} mm clear" if v < 0 else f"{v:g} mm deep"), fill="black", font=_font(13))
    im.save(path)


# ---- the run -----------------------------------------------------------------------------------------------------------------------------

def dump(path, obj):
    Path(path).write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")


def run(cache_dir, step=5.0, aa_step=1.0, spacing=4.0, out=PACKAGE / "data", fig=PACKAGE / "figures", extras=True, keepout_offset=0.0):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    scene = Scene(cache_dir, 2.0)                               # the keep-out is read from the 2 mm skin sample whatever --spacing-mm is, so it is one number in every run
    prof = zero_profile(scene)
    s0 = choose_keepout(prof)
    print(f"zero pose: keep-out s0 = {s0:g} mm below the shoulder joint centre")
    for r in prof:
        if r["any_mm"] > -5 or r["station_mm"] % 50 == 0:
            print(f"  station {r['station_mm']:5.0f} mm  thorax {r['thorax_mm']:7.2f}  any {r['any_mm']:7.2f}  {r['deepest_obstacle']}")
    scene.resample(spacing)
    rule_s0 = s0
    s0 = s0 + keepout_offset                                    # a sensitivity run only (--keepout-offset-mm): the rule's own keep-out is rule_s0
    scene.set_keepout(s0)
    fe, aa = fe_values(step), aa_values(aa_step)
    grid = sweep(scene, fe, aa)
    lim0 = limits(aa, grid, 0.0)
    below = [r for r in prof if r["station_mm"] >= s0 and r["any_mm"] > 0]
    worst = max(below, key=lambda r: r["any_mm"], default=None)
    res = {"schema": "dg-014-contact-map/1", "generated_by": "experiments/dg-014-shoulder-adduction-map/package/scripts/contact_map.py",
           "inputs": {"model": "sim/models/freyja.xml", "body_inputs_sha256_12": scene.inputs},
           "settings": {"fe_step_deg": step, "aa_step_deg": aa_step, "spacing_mm": spacing, "aa_range_deg": [AA_MIN, AA_MAX], "ier_deg": 0, "elbow_deg": 0, "wrist_deg": 0, "tolerances_mm": TOLS,
                        "obstacles": list(OBSTACLES), "points": {k: len(v) for k, v in scene.points.items()}},
           "keepout": {"s0_mm": s0, "rule_s0_mm": rule_s0, "offset_mm": keepout_offset, "rule": choose_keepout.__doc__.split("\n")[0], "profile": [{k: r4(v) if isinstance(v, float) else v for k, v in r.items()} for r in prof]},
           "zero_pose_contact_outside_keepout": worst and {k: r4(v) if isinstance(v, float) else v for k, v in worst.items()},
           "map": build_rows(scene, fe, aa, grid)}
    np.savez_compressed(out / "contact_map_grid.npz", fe_deg=fe, aa_deg=aa, depth_mm=grid.max(axis=(2, 3)), depth_by_pair_mm=grid, obstacles=np.array(OBSTACLES), segments=np.array(ARM))
    if extras:
        print("reference map done; sensitivities")
        res["sensitivity_ier_elbow"], res["sensitivity_ier_elbow_reference_arm"] = sensitivity(scene, aa, lim0)
        ks = {}
        for extra in (25.0, 50.0, 100.0):
            scene.set_keepout(s0 + extra)
            q = limits(aa, sweep(scene, fe, aa), 0.0)
            ks[f"s0_plus_{extra:g}"] = {"limit": [{"fe_deg": r4(f), **r, "aa_deg": r4(r["aa_deg"])} for f, r in zip(fe, q)], "against_reference": compare(fe, lim0, fe, q)}
        scene.set_keepout(s0)
        res["sensitivity_keepout"] = ks
        print("convergence")
        fe2, aa2 = fe_values(step / 2), aa_values(aa_step / 2)
        g2 = sweep(scene, fe2, aa2)
        scene.resample(spacing / 2)
        g3 = sweep(scene, fe, aa)
        scene.resample(spacing)
        def conv(segs):
            a, b, c = limits(aa, grid, 0.0, segs), limits(aa2, g2, 0.0, segs), limits(aa, g3, 0.0, segs)
            return {"gate_deg": 1.0, "half_angle_step": {**compare(fe, a, fe2, b), "new_angles_against_linear_interpolation": between(fe, a, fe2, b)}, "half_spacing": compare(fe, a, fe, c)}
        res["convergence"] = conv(None)                                  # the whole arm with the hand
        res["convergence_reference_arm"] = conv(REFERENCE_ARM)           # the free line's arm
        res["convergence_forearm"] = conv((1,))                          # the hard line's arm
        Path(fig).mkdir(parents=True, exist_ok=True)
        silhouettes(scene, [{"fe_deg": r["fe_deg"], "aa_deg": r["tol_0"]["aa_deg"]} for r in res["map"]], Path(fig) / "poses.png")
        heatmap(fe, aa, grid, Path(fig) / "contact_map.png")
    dump(out / "contact_map.json", res)
    return res


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--cache-dir", default=str(REPO / "data" / "envelope" / "cache"))
    ap.add_argument("--step-deg", type=float, default=5.0)
    ap.add_argument("--aa-step-deg", type=float, default=1.0)
    ap.add_argument("--spacing-mm", type=float, default=4.0)
    ap.add_argument("--out", default=str(PACKAGE / "data"))
    ap.add_argument("--fig-dir", default=str(PACKAGE / "figures"))
    ap.add_argument("--map-only", action="store_true", help="the reference map alone: no sensitivities, convergence or figures")
    ap.add_argument("--keepout-offset-mm", type=float, default=0.0, help="sensitivity only: move the keep-out this far down the arm from the rule's own value")
    a = ap.parse_args(argv)
    res = run(a.cache_dir, a.step_deg, a.aa_step_deg, a.spacing_mm, a.out, a.fig_dir, extras=not a.map_only, keepout_offset=a.keepout_offset_mm)
    f = lambda r: f"{r['aa_deg']:6.1f}" if r["aa_deg"] is not None else f"{r['state']:>6s}"
    print("  fe    tol 0  tol -5  tol +10  without hand  without upper arm  first contact, station")
    for r in res["map"]:
        t = r["tol_0"]
        print(f"{r['fe_deg']:6.1f}  {f(t)}  {f(r['tol_minus5'])}  {f(r['tol_plus10'])}  {f(r['tol_0_without_hand'])}  {f(r['tol_0_forearm_and_hand_only'])}  {t['obstacle']} / {t['segment']} {t['contact_station_mm']}")
    if "convergence" in res:
        print(json.dumps(res["convergence"], indent=1))


if __name__ == "__main__":
    main()
