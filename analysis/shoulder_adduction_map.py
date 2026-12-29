"""The shoulder's adduction map: how far the right arm can move toward the midline (adduction) at each flexion angle, and what stops it. Ported from the research goal dg-014
(experiments/dg-014-shoulder-adduction-map/package: claims C1, C4 to C9, C11 to C14).

Writes data/shoulder/adduction_map.json and data/shoulder/adduction_map.png. Takes no arguments. Reads data/shoulder/inputs/adduction_map.yaml, sim/models/freyja.xml, the
envelope cache (data/envelope/cache/, gitignored) and, by address, the required set and the gimbal axis of the shoulder axis search.

Two lines over flexion, both in degrees of adduction:
  the free line   the first contact of the arm's skin (the upper arm below the keep-out, and the forearm) with the rest of the body's skin, both taken as rigid;
  the hard line   the smaller of the joint's own end (a sourced constant) and the forearm's first contact with the body.
They cut the plane of flexion and adduction into three zones:
  free            at or below the free line: nothing touches;
  pressing        between the lines ("press" in the file): the upper arm is pressed into the chest, which only soft or cut-back shells allow;
  blocked         past the hard line: past the joint's end, or the forearm is in the body.
The file also gives lines for some millimetres of give or of clearance, a short table of the two lines, where the daily tasks and the required set's cross-body edge (adr-0025 B1)
lie, and how far the gimbal's lower singular end is from each zone.

Frames. World and body axes are x anterior, y left, z up, mm. Angles are the model's right-arm hinges: shoulder_fe (positive flexion), then shoulder_aa carried by it (positive
adduction, the elbow toward the midline). The humerus points along (cos aa sin fe, sin aa, -cos aa cos fe). The arm and thigh fields are in their model body frames; the trunk
fields are in the model body frame shifted by the cache's own `model_to_segment_mm`. The left thigh is the right one mirrored in y. The arm hangs from the shoulder joint of the
body's own bones, carried into the thorax's frame (room.json's G-B1 `sjc_mm`), not from the model's offset: in the model's straight zero pose the two are about 34 mm apart, front
to back, because the fields keep the body's own posture (memos 154 and 172b).

Contact. The arm's skin is sampled as points at the inputs' spacing and looked up in the signed-distance field of every obstacle (positive inside, trilinear, as
tools/envelope/field.py). At each flexion angle adduction is scanned up from the first clear angle, and the first depth above the tolerance is interpolated.

The keep-out. Near the shoulder the arm and the thorax overlap by construction (shared joint zones, adr-0007 D5), so the arm's skin there says nothing about contact. The rule reads the
hanging arm alone, before any other pose: the keep-out ends at the upper edge of the last station bin with a point of the arm's skin inside the thorax. Stations are distances
below the shoulder joint centre. The free line depends on it (dg-014 claim C7); the hard line does not.

The table's rows are map rows chosen greedily until the table is within a fraction of its gate of a grid twice as fine in flexion, so that finer grid is computed too; the map is
every second angle of it.

Not covered: a rotated arm, or a bent and rotated one (dg-014 claim C10: for the bent and rotated arm the map gives no protection), the wrist, the left arm as an obstacle, and
the hand, which is reported apart (`with_hand_deg`, `hand_left_out`) because the mesh's hand is relaxed with a splayed thumb.
"""
from __future__ import annotations

import hashlib
import json
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))      # the sweep's worker processes import this module by name

import parallel  # noqa: E402
from thread.inputs import file_sha, resolve  # noqa: E402

OUT, PNG = "data/shoulder/adduction_map.json", "data/shoulder/adduction_map.png"
INPUTS = "data/shoulder/inputs/adduction_map.yaml"
AXIS, AXIS_INPUTS = "data/shoulder/axis_search.json", "data/shoulder/inputs/axis_search.yaml"
MODEL_FILE = "sim/models/freyja.xml"
CACHE = "data/envelope/cache"
CHECK_1P25 = "experiments/dg-014-shoulder-adduction-map/package/data/adduction_map.json#/table"

ARM = ("upper_arm_R", "forearm_R", "hand_R")     # the chain, proximal to distal
FOREARM = ("forearm_R",)
MODEL_BODY = {"upper_arm_R": "upper_arm_right", "forearm_R": "forearm_right", "hand_R": "hand_right", "thorax": "thorax", "abdomen": "abdomen", "pelvis": "pelvis",
              "head_neck": "head_and_neck", "thigh_R": "thigh_right", "thigh_L": "thigh_left"}
FLOOR_MM = -12.0                 # clearances larger than this are stored as this: no tolerance or clearance used here reaches it


# ---- inputs ------------------------------------------------------------------------------------------------------------------------------

def settings() -> dict:
    """The inputs file's values, flat."""
    d = resolve(ROOT, f"{INPUTS}#")
    v = lambda *k: _at(d, *k)["value"]  # noqa: E731
    return {"fe_step": float(v("grid", "flexion_step")), "check_step": float(v("grid", "flexion_check_step")), "aa_step": float(v("grid", "adduction_step")),
            "aa_min": float(v("grid", "adduction_min")), "aa_max": float(v("grid", "adduction_max")), "spacing": float(v("grid", "skin_spacing")),
            "pose": tuple(float(v("pose", k)) for k in ("rotation", "elbow", "wrist")),
            "tol": float(v("contact", "tolerance")), "bin": float(v("contact", "keepout_bin")), "give": [float(g) for g in v("contact", "give")],
            "clearance": float(v("contact", "clearance")), "reference_arm": tuple(v("contact", "reference_arm")), "reported_apart": tuple(v("contact", "reported_apart")),
            "obstacles": tuple(v("contact", "obstacles")),
            "gate": float(v("table", "gate")), "fraction": float(v("table", "greedy_fraction")), "step_threshold": float(v("table", "step_threshold")),
            "rounding": float(v("table", "rounding")),
            "joint": d["joint"], "tasks": d["tasks"], "by_address": {k: e["address"] for k, e in d["by_address"].items()}}


def _at(d, *keys):
    for k in keys:
        d = d[k]
    return d


def shoulder_joint(s) -> list:
    """The body's shoulder joint in the thorax's model frame, mm: by address, from the shoulder room."""
    return [float(v) for v in resolve(ROOT, s["by_address"]["shoulder_joint"])]


def cache_bodies(s) -> list:
    """The cache files the map reads."""
    return sorted({"thigh_R" if n == "thigh_L" else n for n in s["obstacles"]} | set(ARM))


def load(name) -> dict:
    with np.load(ROOT / CACHE / f"{name}.npz", allow_pickle=False) as z:
        return {"o": z["o"], "h": float(z["h"]), "sd": z["sd"], "region": z["region"], "meta": json.loads(str(z["meta"]))}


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


def body_only(seg):
    """The field of this body alone. The cached sd is the distance to the skin of the WHOLE mesh, so the thorax's grid also reads "inside" in the A-pose arm and the thigh's in the
    fingertips; those cells are outside `region`. Cells of the region keep the cached value. Any other cell is outside the body: minus its distance to the body (never less than the
    cached distance to the skin when that is itself outside). Floored at FLOOR_MM."""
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
    c = lambda k: flat[b + k] * (1 - fz) + flat[b + k + 1] * fz  # noqa: E731
    v = (c(0) * (1 - fy) + c(sz) * fy) * (1 - fx) + (c(sy) * (1 - fy) + c(sy + sz) * fy) * fx
    return v - np.linalg.norm((g - gc) * h, axis=1)


def skin_points(seg, spacing):
    """Points on the body's skin: the region's cells within one voxel of the skin, moved onto it along the field's gradient, thinned to one per `spacing` cube (the nearest to its
    centre). Cut planes carry no points: sd is the distance to the skin, not to the cuts."""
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

    def __init__(self, path=ROOT / MODEL_FILE):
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
        self.fe_range = tuple(float(v) for v in self.hinge["upper_arm_right"][0][3].split())

    def seat_arm(self, sjc_mm):
        """Hang the right arm from this point of the thorax's model frame (mm) instead of the model's own offset."""
        shift = np.asarray(sjc_mm, float) - self.local["upper_arm_right"]
        self.local["upper_arm_right"] = self.local["upper_arm_right"] + shift
        for b in (MODEL_BODY[a] for a in ARM):
            self.pos[b] = self.pos[b] + shift

    def read(self) -> dict:
        """What the map takes from the model and nothing else: the origin of each body it poses or tests (mm, world, at qpos0), the right arm's hinges in order (name, axis) and
        the flexion range. The file records the hash of this, not of the model file: a sheet edit that moves none of it (the adduction range itself, a mass) leaves the map
        current, and one that moves any of it makes the staleness test fail."""
        return {"origin_mm": {b: [round(float(v), 6) for v in self.pos[b]] for b in sorted(set(MODEL_BODY.values()))},
                "arm_hinges": [[j[0], [float(v) for v in j[1]]] for b in (MODEL_BODY[a] for a in ARM) for j in self.hinge[b]],
                "shoulder_fe_range_deg": [float(v) for v in self.fe_range]}

    def arm(self, fe, aa, ier=0.0, elbow=0.0, wrist=0.0):
        """{segment: (R (n, 3, 3), t (n, 3))}, world mm, for arrays of clinical angles; the polarity file's signs are the model's own."""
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


class Scene:
    """The obstacles' fields and the arm's skin points; `bodies` is {cache name: load(name)}. The keep-out is set from the zero pose here, before any other pose."""

    def __init__(self, bodies, s):
        self.model, self.s, self.obst = Model(), s, {}
        self.model.seat_arm(shoulder_joint(s))
        for n in s["obstacles"]:
            src = "thigh_R" if n == "thigh_L" else n
            seg = bodies[src]
            off = np.array(seg["meta"].get("model_to_segment_mm", [0.0, 0.0, 0.0]))
            assert src == "thigh_R" or "model_to_segment_mm" in seg["meta"]
            grid = self.obst["thigh_R"]["grid"] if n == "thigh_L" else body_only(seg)
            self.obst[n] = {"grid": grid, "o": seg["o"], "h": seg["h"], "org": self.model.pos[MODEL_BODY[n]] - off, "mirror": n == "thigh_L"}
        self.base = {n: -(self.model.pos[MODEL_BODY[n]] - self.model.pos["upper_arm_right"])[2] for n in ARM}      # station of each segment's origin
        self.all_points = {n: skin_points(bodies[n], s["spacing"]) for n in ARM}
        self.profile = zero_profile(self)
        self.keepout = choose_keepout(self.profile, s["bin"])
        self.points = {n: p[self.base[n] - p[:, 2] >= self.keepout] for n, p in self.all_points.items()}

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

    def pairs(self, fe, aa):
        """(n, obstacles, segments) deepest arm skin point of each segment in each obstacle, for n poses."""
        T = self.model.arm(fe, aa, *self.s["pose"])
        n = len(T["hand_R"][1])
        out = np.empty((n, len(self.obst), len(ARM)), np.float32)
        for j, seg in enumerate(ARM):
            R, t = T[seg]
            w = (np.einsum("nij,pj->npi", R, self.points[seg]) + t[:, None, :]).reshape(-1, 3)
            for i, o in enumerate(self.obst):
                out[:, i, j] = self.depth_in(o, w).reshape(n, -1).max(axis=1) if len(w) else FLOOR_MM
        return out


def zero_profile(scene):
    """Zero pose, all arm points: per station bin the deepest point in the thorax and in anything."""
    T, size = scene.model.arm(0.0, 0.0), scene.s["bin"]
    names = list(scene.obst)
    st, dep = [], []
    for seg in ARM:
        p = scene.all_points[seg]
        w = p @ T[seg][0][0].T + T[seg][1][0]
        st.append(scene.base[seg] - p[:, 2])
        dep.append(np.column_stack([scene.depth_in(o, w) for o in names]))
    st, dep = np.concatenate(st), np.concatenate(dep)
    b = np.floor(st / size).astype(int)
    return [{"station_mm": float(k * size), "points": int((b == k).sum()), "thorax_mm": round(float(dep[b == k][:, names.index("thorax")].max()), 4) + 0.0,
             "any_mm": round(float(dep[b == k].max()), 4) + 0.0} for k in np.unique(b)]


def choose_keepout(profile, size):
    """The upper edge of the last station bin that has a point inside the thorax (module docstring); -inf when no bin has one."""
    return max((r["station_mm"] + size for r in profile if r["thorax_mm"] > 0), default=-np.inf)


# ---- the sweep ---------------------------------------------------------------------------------------------------------------------------

def fe_values(step, fe_range):
    """The multiples of `step` inside the model's flexion range, its two ends, and 90 (where the joint's end is measured)."""
    lo, hi = fe_range
    k = np.arange(np.ceil(lo / step), np.floor(hi / step) + 1) * step
    return np.unique(np.r_[lo, k, 90.0, hi])


def aa_values(s):
    return s["aa_min"] + s["aa_step"] * np.arange(int(round((s["aa_max"] - s["aa_min"]) / s["aa_step"])) + 1)


def make_scene(s) -> Scene:
    return Scene({n: load(n) for n in cache_bodies(s)}, s)


_WORKER = {}


def _init():
    s = settings()
    _WORKER.update(scene=make_scene(s), aa=aa_values(s))


def _unit(fe):
    return _WORKER["scene"].pairs(fe, _WORKER["aa"])


def limit(aa, d, tol):
    """(limit, state, index of the first pose in contact). Start at the most abducted clear angle, go up to the first depth > tol, interpolate the depth linearly to tol. States:
    contact; none (clear all the way up); never_clear (in contact over the whole scanned range)."""
    hit = d > tol
    if hit.all():
        return None, "never_clear", None
    a = int(np.argmin(hit))
    if not hit[a:].any():
        return None, "none", None
    k = a + int(np.argmax(hit[a:]))
    return float(aa[k - 1] + (tol - d[k - 1]) / (d[k] - d[k - 1]) * (aa[k] - aa[k - 1])), "contact", k


def depth_of(pairs, segs):
    return pairs[:, :, :, [ARM.index(n) for n in segs]].max(axis=(2, 3))


def line(aa, depth, tol):
    """First contact per flexion row; nan where the row never clears or never touches."""
    return np.array([np.nan if v is None else v for v in (limit(aa, row, tol)[0] for row in depth)])


def who(aa, pairs, segs, tol, obstacles):
    """What touches what at the first contact, per flexion row."""
    out, idx = [], [ARM.index(n) for n in segs]
    for row in pairs:
        sub = row[:, :, idx]
        k = limit(aa, sub.max(axis=(1, 2)), tol)[2]
        if k is None:
            out.append(None)
            continue
        i, j = np.unravel_index(int(np.argmax(sub[k])), sub[k].shape)
        out.append(f"{segs[j]} on {obstacles[i]}")
    return out


def joint_value(s) -> float:
    """The joint's own end: horizontal flexion less its zero, degrees past the sagittal plane."""
    return round(float(s["joint"]["horizontal_flexion"]["value"]) - float(s["joint"]["zero"]["value"]), 1)


def lines(aa, pairs, s) -> dict:
    """Every line of the map over the flexion rows of `pairs`, unrounded."""
    J, arm = joint_value(s), depth_of(pairs, s["reference_arm"])
    fore = line(aa, depth_of(pairs, FOREARM), s["tol"])
    return {"arm": arm, "free": line(aa, arm, s["tol"]), "hand": line(aa, depth_of(pairs, s["reference_arm"] + s["reported_apart"]), s["tol"]), "forearm": fore,
            "gives": {g: line(aa, arm, g) for g in s["give"]}, "clear": line(aa, arm, -s["clearance"]), "hard": np.where(np.isnan(fore), J, np.minimum(fore, J)),
            "binds_free": who(aa, pairs, s["reference_arm"], s["tol"], s["obstacles"]), "binds_forearm": who(aa, pairs, FOREARM, s["tol"], s["obstacles"])}


def map_rows(fe, L, s) -> list:
    J = joint_value(s)
    return [{"fe_deg": float(f), "free_deg": r(L["free"][i]), "free_binds": L["binds_free"][i], "with_hand_deg": r(L["hand"][i]), f"clear_{s['clearance']:g}mm_deg": r(L["clear"][i]),
             **{f"give_{g:g}mm_deg": r(L["gives"][g][i]) for g in s["give"]},
             "forearm_deg": r(L["forearm"][i]), "forearm_binds": L["binds_forearm"][i], "hard_deg": r(L["hard"][i]),
             "hard_binds": "joint" if (np.isnan(L["forearm"][i]) or L["forearm"][i] >= J) else L["binds_forearm"][i]} for i, f in enumerate(fe)]


def rows_at(fe_values) -> list[dict]:
    """The map's rows at these flexion angles only, computed in this process from the cache."""
    s = settings()
    scene, aa = make_scene(s), aa_values(s)
    pairs = np.array([scene.pairs(float(f), aa) for f in fe_values])
    return map_rows(fe_values, lines(aa, pairs, s), s)


# ---- the table ---------------------------------------------------------------------------------------------------------------------------

def steps_of(fe, y, threshold):
    """Intervals [fe_i, fe_i+1] across which the line changes by more than `threshold`: a step of the first-contact function (a new body enters the sweep), not a slope."""
    return [(float(fe[i]), float(fe[i + 1])) for i in range(len(fe) - 1) if abs(y[i + 1] - y[i]) > threshold]


def _read(tx, ty, steps, f):
    f = np.atleast_1d(np.asarray(f, float))
    out = np.interp(f, tx, ty)
    for lo, hi in steps:
        out[(f > lo) & (f < hi)] = min(float(np.interp(lo, tx, ty)), float(np.interp(hi, tx, ty)))
    return out


def table_value(rows, steps, fe, key):
    """The table's reading of `key` ("free_deg" or "hard_deg") at flexion fe (a number or an array; an array comes back): linear between rows; inside a step interval the lower of its
    two ends (the safe side)."""
    return _read([r_["fe_deg"] for r_ in rows], [r_[key] for r_ in rows], steps, fe)


def outside_steps(fe, steps):
    out = np.ones(len(fe), bool)
    for lo, hi in steps:
        out &= ~((fe > lo) & (fe < hi))
    return out


def short_table(fe, y, fe_check, y_check, s):
    """Greedy breakpoints (a subset of the map's own rows, both ends of every step always kept) until the table is within `greedy_fraction` of the gate of every row of the check grid
    outside the step intervals (a fraction, so the table is not built on the gate's edge)."""
    steps = steps_of(fe, y, s["step_threshold"])
    keep = {0, len(fe) - 1} | {int(np.argmin(np.abs(fe - e))) for st in steps for e in st}
    outside = outside_steps(fe_check, steps)
    while True:
        k = sorted(keep)
        err = np.where(outside, np.abs(_read(fe[k], y[k], steps, fe_check) - y_check), 0.0)
        if err.max() <= s["gate"] * s["fraction"] or len(keep) == len(fe):
            return k, steps
        worst = float(fe_check[int(np.argmax(err))])
        keep.add(int(next(i for i in np.argsort(np.abs(fe - worst)) if i not in keep)))


def build_table(fe, L, fe_check, L_check, s) -> dict:
    kf, sf = short_table(fe, L["free"], fe_check, L_check["free"], s)
    kh, sh = short_table(fe, L["hard"], fe_check, L_check["hard"], s)
    keep, digits = sorted(set(kf) | set(kh)), int(round(-np.log10(s["rounding"])))
    rows = [{"fe_deg": float(fe[k]), "free_deg": float(np.round(L["free"][k], digits)), "hard_deg": float(np.round(L["hard"][k], digits))} for k in keep]
    err = lambda key, steps: round(float(np.abs(table_value(rows, steps, fe, f"{key}_deg") - L[key])[outside_steps(fe, steps)].max()), 3)  # noqa: E731
    return {"rows": rows, "rule": "linear between rows; inside a step interval the lower of the interval's two ends", "gate_deg": s["gate"], "rounded_to_deg": s["rounding"],
            "step_threshold_deg": s["step_threshold"], "steps_free": [list(x) for x in sf], "steps_hard": [list(x) for x in sh],
            "largest_error_free_deg": err("free", sf), "largest_error_hard_deg": err("hard", sh),
            "note": f"the largest errors are of the rounded table against this file's own map rows ({s['fe_step']:g} degrees apart), outside the step intervals; the check against a "
                    f"{s['check_step']:g} degree grid is in {CHECK_1P25}. The rows were chosen against that finer grid, computed here again."}


# ---- what is read off the map ------------------------------------------------------------------------------------------------------------

def direction(fe, aa):
    """Humerus direction in thorax axes (x anterior, y left, z up), right arm, for the model's chain: fe about -y, then aa about the carried x."""
    f, a = np.radians(fe), np.radians(aa)
    return np.stack([np.cos(a) * np.sin(f), np.sin(a), -np.cos(a) * np.cos(f)], axis=-1)


def from_isb(plane, elevation):
    """ISB plane of elevation (0 abduction, +90 forward) and elevation (from straight down), right arm -> (fe, aa) of the model's chain."""
    p, t = np.radians(plane), np.radians(elevation)
    d = np.array([np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p), -np.cos(t)])
    return float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1])))


def from_direction(d):
    return float(np.degrees(np.arctan2(d[0], -d[2]))), float(np.degrees(np.arcsin(d[1] / np.linalg.norm(d))))


def bilinear(fe, aa, grid, f, a):
    f = float(np.clip(f, fe[0], fe[-1]))
    a = float(np.clip(a, aa[0], aa[-1]))
    i = int(np.clip(np.searchsorted(fe, f) - 1, 0, len(fe) - 2))
    j = int(np.clip(np.searchsorted(aa, a) - 1, 0, len(aa) - 2))
    u = (f - fe[i]) / (fe[i + 1] - fe[i])
    v = (a - aa[j]) / (aa[j + 1] - aa[j])
    return float((1 - u) * (1 - v) * grid[i, j] + u * (1 - v) * grid[i + 1, j] + (1 - u) * v * grid[i, j + 1] + u * v * grid[i + 1, j + 1])


def joint_end(s) -> dict:
    j = s["joint"]
    return {"value_deg": joint_value(s), "sd_deg": j["sd"]["value"], "n": j["n"]["value"], "horizontal_flexion_deg": j["horizontal_flexion"]["value"], "zero_deg": j["zero"]["value"],
            "source": j["horizontal_flexion"]["source"][0], "verbatim": j["horizontal_flexion"]["verbatim"], "assumption": j["zero"]["note"], "cautions": j["cautions"]}


def tasks(s) -> list:
    """The daily tasks with a plane of elevation past 90 that the inputs file holds, as (fe, aa)."""
    out = []
    for t in s["tasks"]:
        plane, elev = t["plane"]["value"], t["elevation"]["value"]
        f, a = from_isb(plane, elev)
        out.append({"task": t["name"], "source": t["id"], "isb_plane_deg": plane, "isb_elevation_deg": elev, "fe_deg": round(f, 1), "aa_deg": round(a, 1)})
    return out


def b1_edge(s):
    plane, lo, hi = (float(resolve(ROOT, s["by_address"][k])) for k in ("b1_cross_body_plane", "b1_elevation_min", "b1_elevation_max"))
    return plane, [from_isb(plane, t) for t in np.arange(lo, hi + 0.5, 1.0)]


def singular_end(s):
    u1 = np.array(resolve(ROOT, s["by_address"]["gimbal_axis"]), float)
    low = -u1 if u1[2] > 0 else u1            # the lower end: down, forward, medial (adr-0025 D2b)
    return low / np.linalg.norm(low)


def angle_to_region(fe, aa, mask, d):
    """Smallest angle (deg) from direction d to any grid pose in `mask`, and that pose."""
    F, A = np.meshgrid(fe, aa, indexing="ij")
    ang = np.where(mask, np.degrees(np.arccos(np.clip(direction(F, A) @ d, -1, 1))), np.inf)
    k = np.unravel_index(int(np.argmin(ang)), ang.shape)
    return {"angle_deg": round(float(ang[k]), 1), "nearest_fe_deg": float(fe[k[0]]), "nearest_aa_deg": float(aa[k[1]])}


def zone(a, free, hard):
    return "free" if a <= free else ("press" if a <= hard else "blocked")


def r(x):
    return None if x is None or np.isnan(x) else round(float(x), 2)


# ---- the document ------------------------------------------------------------------------------------------------------------------------

def model_read_sha(model=None) -> str:
    """sha256 of the values the map reads from the model (Model.read), as sorted JSON."""
    return hashlib.sha256(json.dumps((model or Model()).read(), sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def inputs_record(s) -> dict:
    """The files read: text files by sha256 with CRLF as LF; the model by the sha256 of the values read from it (Model.read), not of its file; cache files by sha256 of their
    bytes, their size and the hash of the inputs they were built from."""
    cache = {}
    for n in cache_bodies(s):
        b = (ROOT / CACHE / f"{n}.npz").read_bytes()
        with np.load(ROOT / CACHE / f"{n}.npz", allow_pickle=False) as z:
            built_from = json.loads(str(z["meta"]))["inputs_sha256_12"]
        cache[n] = {"path": f"{CACHE}/{n}.npz", "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "inputs_sha256_12": built_from}
    return {"files": {p: file_sha(ROOT, p) for p in (INPUTS, AXIS, AXIS_INPUTS)}, "model": {"path": MODEL_FILE, "values_read_sha256": model_read_sha()},
            "shoulder_joint": {"address": s["by_address"]["shoulder_joint"], "value_mm": shoulder_joint(s)}, "cache": cache}


def _build():
    s = settings()
    scene, aa = make_scene(s), aa_values(s)
    fe, fe_check = fe_values(s["fe_step"], scene.model.fe_range), fe_values(s["check_step"], scene.model.fe_range)
    own = np.isin(fe_check, fe)
    assert own.sum() == len(fe), "the check grid must hold every flexion angle of the map"
    profile, s0 = scene.profile, scene.keepout
    del scene                                                    # each worker builds its own
    checked = np.array(parallel.ordered_map(_unit, [float(f) for f in fe_check], init=_init))
    L, L_check = lines(aa, checked[own], s), lines(aa, checked, s)
    arm, free, hand, hard = L["arm"], L["free"], L["hand"], L["hard"]
    at = lambda y, f: float(np.interp(f, fe, y))  # noqa: E731
    joint = joint_end(s)
    J = joint["value_deg"]
    joint["depth_at_fe_90_mm"], joint["free_at_fe_90_deg"] = round(bilinear(fe, aa, arm, 90.0, J), 1), r(at(free, 90.0))

    need = [{**t, "free_at_fe_deg": r(at(free, t["fe_deg"])), "hard_at_fe_deg": r(at(hard, t["fe_deg"])), "depth_mm": round(bilinear(fe, aa, arm, t["fe_deg"], t["aa_deg"]), 1),
             "zone": zone(t["aa_deg"], at(free, t["fe_deg"]), at(hard, t["fe_deg"]))} for t in tasks(s)]
    plane, edge = b1_edge(s)
    worst = max((bilinear(fe, aa, arm, f, a), f, a) for f, a in edge)
    short = max((a - at(free, f), f, a) for f, a in edge)
    b1 = {"plane_deg": plane, "largest_depth_mm": round(worst[0], 1), "at_fe_deg": round(worst[1], 1), "at_aa_deg": round(worst[2], 1),
          "largest_shortfall_of_free_deg": round(short[0], 1), "shortfall_at_fe_deg": round(short[1], 1), "shortfall_at_aa_deg": round(short[2], 1),
          "edge_points_past_free": sum(a > at(free, f) for f, a in edge), "edge_points": len(edge), "edge_points_past_hard": sum(a > at(hard, f) for f, a in edge)}

    dh = np.where(~np.isnan(hand) & ~np.isnan(free), hand - free, 0.0)
    ih = int(np.argmin(dh))
    hand_cost = {"largest_drop_of_the_free_line_with_the_hand_deg": r(-dh[ih]), "at_fe_deg": r(fe[ih]),
                 "flexion_angles_where_the_hand_lowers_it_by_over_half_a_degree": [r(f) for f, d in zip(fe, dh) if d < -0.5],
                 "with_the_hand_at_fe_0_deg": r(at(np.where(np.isnan(hand), 0.0, hand), 0.0))}

    low = singular_end(s)
    sf, sa = from_direction(low)
    under = lambda y: aa[None, :] <= np.where(np.isnan(y), aa[-1], y)[:, None]  # noqa: E731
    g0 = s["give"][0]
    sing = {"fe_deg": round(sf, 2), "aa_deg": round(sa, 2), "direction_xyz": [round(float(x), 4) for x in low], "depth_there_mm": round(bilinear(fe, aa, arm, sf, sa), 1),
            "angle_to_free_zone_deg": angle_to_region(fe, aa, under(free), low), f"angle_to_{g0:g}mm_give_deg": angle_to_region(fe, aa, under(L["gives"][g0]), low),
            "angle_to_hard_zone_deg": angle_to_region(fe, aa, under(hard), low),
            "adr_0025_worst_angle_over_required_set_deg": round(float(resolve(ROOT, s["by_address"]["gimbal_worst_angle"])), 2)}

    doc = {"schema": "shoulder-adduction-map/1", "generated_by": "analysis/shoulder_adduction_map.py", "inputs": inputs_record(s),
           "definitions": {"fe": "shoulder_fe, degrees, positive flexion", "aa": "shoulder_aa, degrees, positive adduction (toward the midline)",
                           "pose": "rotation 0, elbow straight, wrist 0, everything else at the model's zero pose; right arm, the left is its mirror",
                           "reference_arm": "upper arm below the keep-out and forearm; the hand is reported separately",
                           "free_deg": "first contact of the reference arm's rigid skin with the body's: at or below it nothing touches (zone free)",
                           "hard_deg": "the smaller of the joint's own end and the forearm's first contact; between free_deg and hard_deg the upper arm presses on the chest (zone press), "
                                       "past hard_deg the pose is blocked (zone blocked)"},
           "keepout": {"s0_mm": s0, "bin_mm": s["bin"],
                       "rule": "from the hanging arm alone, before any other pose: the upper edge of the last station bin that has a point of the arm's skin inside the thorax; the arm "
                               "above it overlaps the thorax by construction (adr-0007 D5) and is left out; stations are mm below the shoulder joint centre",
                       "deciding_bins": [p for p in profile if p["station_mm"] in (s0 - s["bin"], s0)]},
           "joint": joint, "map": map_rows(fe, L, s), "table": build_table(fe, L, fe_check, L_check, s), "tasks": need, "required_set_b1_cross_body_edge": b1, "singular_end": sing,
           "hand_left_out": hand_cost}
    return doc, (fe, free, hard, L["gives"])


def build() -> dict:
    return _build()[0]


# ---- the picture -------------------------------------------------------------------------------------------------------------------------

def figure(doc, arrays, path):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    fe, free, hard, gives = arrays
    J = doc["joint"]["value_deg"]
    ink, ink2, grid = "#191919", "#666666", "#e3e3e3"
    blue, orange, aqua = "#257de0", "#f47230", "#00b894"
    fig, ax = plt.subplots(figsize=(13, 7.4), dpi=150)
    top = 62.0
    ax.set_xlim(fe[0], fe[-1]); ax.set_ylim(-32, top)
    # zones: blocked (grey), press on the chest (one orange hue, deeper = darker), free (white)
    ax.fill_between(fe, hard, top, color="#c9c9c9", lw=0, zorder=1)
    for lo, col in ((free, "#fde3d3"), (gives[10.0], "#f9c3a3"), (gives[20.0], "#f3a074"), (gives[30.0], "#e5804d")):
        lo_c = np.minimum(np.where(np.isnan(lo), hard, lo), hard)
        ax.fill_between(fe, lo_c, hard, color=col, lw=0, zorder=2)
    ax.plot(fe, np.minimum(free, hard), color=ink, lw=2.2, zorder=5)
    ax.plot(fe, hard, color=ink, lw=1.2, ls=(0, (5, 3)), zorder=5)
    ax.axhline(J, color=blue, lw=2, zorder=4)
    ax.axhline(0, color=ink2, lw=1.0, zorder=3)
    # the model's box today: adduction ends at 0
    ax.annotate("today's limit in the sheet and model: 0", xy=(fe[0] + 3, 0), xytext=(fe[0] + 3, -4.2), color=ink2, fontsize=10, va="top")
    ax.annotate(f"proposed sheet value: {J:.1f}° (women's cross-body reach at 90°, Moromizato 2016)", xy=(fe[0] + 3, J), xytext=(fe[0] + 3, J + 1.2), color=ink, fontsize=10, va="bottom")
    ax.text(100, 56, "blocked: past the joint's end,\nor the forearm is in the body", color=ink, fontsize=10.5, ha="left", va="center")
    ax.text(97, 33, "upper arm presses on the chest\n(darker = deeper: 10, 20, 30 mm)\nneeds soft or cut-back shells", color=ink, fontsize=10.5, ha="center", va="center")
    ax.text(120, -24, "free: nothing touches (hand not counted)", color=ink, fontsize=11, ha="center")
    ax.annotate("first contact, hard skin", xy=(122, float(np.interp(122, fe, free))), xytext=(128, 12), color=ink, fontsize=10,
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.annotate("head in the way", xy=(160, float(np.interp(160, fe, hard))), xytext=(150, 40.5), color=ink, fontsize=10, ha="center",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.text(9, 23, "forearm meets the\ntrunk or thigh", color=ink, fontsize=10, ha="center", va="center")
    # markers
    ax.plot([0], [0], marker="o", ms=9, color=blue, mec="white", mew=2, zorder=8, ls="none")
    ax.annotate("standing arm", xy=(0, 0), xytext=(4, -9), color=ink, fontsize=10, arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.plot([-20, 25], [-13, -13], color=blue, lw=4, solid_capstyle="round", zorder=7)
    ax.text(2.5, -15.2, "arm swing in walking: flexion only, adduction about 0 (extent illustrative, drawn below the 0 line)", color=ink, fontsize=9.5, ha="left", va="top")
    for k, t in enumerate(doc["tasks"]):
        ax.plot([t["fe_deg"]], [t["aa_deg"]], marker="s", ms=8, color=aqua, mec="white", mew=2, zorder=8, ls="none")
    t0 = doc["tasks"][0]
    ax.annotate("daily cross-body tasks\n(touch the other shoulder, ear, …)", xy=(t0["fe_deg"], t0["aa_deg"]), xytext=(66, 22.5), color=ink, fontsize=10, ha="left",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    s = doc["singular_end"]
    ax.plot([s["fe_deg"]], [s["aa_deg"]], marker="X", ms=12, color=orange, mec="white", mew=1.5, zorder=8, ls="none")
    ax.annotate("shoulder gimbal's\nsingular direction", xy=(s["fe_deg"], s["aa_deg"]), xytext=(14, 54.5), color=ink, fontsize=10, ha="left", va="center",
                arrowprops=dict(arrowstyle="-", color=ink2, lw=0.8))
    ax.set_xlabel("shoulder flexion, degrees (0 = arm hanging, 90 = pointing forward, 172 = overhead)", color=ink, fontsize=11)
    ax.set_ylabel("adduction, degrees (toward the midline)", color=ink, fontsize=11)
    ax.set_xticks([-57.3, -30, 0, 30, 60, 90, 120, 150, 172]); ax.set_xticklabels(["-57", "-30", "0", "30", "60", "90", "120", "150", "172"])
    ax.set_yticks([-30, -20, -10, 0, 10, 20, 30, 40, 50, 60])
    ax.grid(color=grid, lw=0.6, zorder=0); ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)
    for sp in ("left", "bottom"):
        ax.spines[sp].set_color(ink2)
    ax.tick_params(colors=ink2, labelsize=10)
    ax.set_title("How far the arm can adduct at each flexion angle, and what stops it (right arm, elbow straight)", color=ink, fontsize=13, loc="left", pad=12)
    fig.tight_layout()
    fig.savefig(path, metadata={"Software": None})
    plt.close(fig)


def main() -> int:
    doc, arrays = _build()
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(doc, indent=1, sort_keys=True) + "\n")
    figure(doc, arrays, ROOT / PNG)
    t = doc["table"]
    print(f"wrote {OUT} and {PNG}: joint end {doc['joint']['value_deg']} deg, keep-out {doc['keepout']['s0_mm']:g} mm, {len(t['rows'])} table rows, "
          f"largest errors {t['largest_error_free_deg']} (free) and {t['largest_error_hard_deg']} (hard) deg")
    return 0


if __name__ == "__main__":
    if sys.argv[1:]:
        print("analysis/shoulder_adduction_map.py takes no arguments", file=sys.stderr)
        sys.exit(2)
    sys.exit(main())
