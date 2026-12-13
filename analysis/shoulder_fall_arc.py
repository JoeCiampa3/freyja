"""analysis/shoulder_fall_arc.py (shoulder fall arc brief): how far the shoulder's fall stroke can travel about, or along, a clavicle member with a spherical
sternal joint, before the moving hardware proxy meets the fixed set, for the lateral shoulder zone (540 J) and the hand-and-arm zone (430 J). Geometry
evidence for adr-0025 under adr-0044 D2; it sets no cap.

Frame: the thorax model body frame (x anterior, y left, z up, mm, origin at the CJC). The SJC is the envelope's (shoulder-room Amendment 1, R1), computed
by `analysis/shoulder_room.envelope_sjc`, imported, never retyped. The pivot P(c, i) is memo 70's M4 node at sternoclavicular offset c
(`shoulder_room.sup_node`, the same chain) moved posteriorly by the inset i. u_c = (SJC - P) / |SJC - P| points laterally.

The moving set (a proxy, decision 2): the joint ball B (centre SJC, radius R_B from data/shoulder/room.json, already less t) and the clavicle capsule
from P to the SJC, radius r_c: memo 70's M4 capsule radius at that c with reservations on, read by address at i = 0 and recomputed by M4's rule
(`shoulder_room.m4_corridor`) at i > 0, in both reservation states (Joe's ruling on memo 71 Q1 (a)); the off-state radius is still reported in the
P-A table. The fixed set: reservations on, every component of data/envelope/reserved/thorax.yaml with its clearance;
off, nothing from that file; for the axial paths always the left side's rest set, the right one mirrored in y = 0, clearance 0. Every s_avail is an
upper bound with respect to unplaced thorax hardware.

Margins are the oracle's component margin (`occupancy.component_margins`'s definition, docs/schemas/envelope-oracle.md): the smaller of the fixed
item's signed distance at the moving shape's surface samples and the moving shape's signed distance at the item's samples, less the item's clearance.
`margins` evaluates it with the samples placed once and moved rigidly; a test pins it to `occupancy.component_margins`. An item whose capsule lower
bound (core-segment distance less both bounding radii and the clearance) is non-negative cannot have a negative sampled margin and is not evaluated.

Paths, for every case direction f: R, a rigid rotation of the moving set about n = unit((SJC - P) x f) through P; A-A, the ball translated along
g = -u_c with the capsule from the fixed P to the moved SJC; A-B, the whole right set translated along g = +y. The stroke is s = f . (SJC(path) - SJC).
Each path runs from rest at the inputs' step until s reaches the zone's 10 kN s_res or first contact, which is bisected to the inputs' 0.1 mm of s.
s_avail is s at the last step whose least margin is at least 0. Skin is not in the fixed set: the thorax-skin margin of the capsule's samples medial of
the shoulder plane is reported as the shell seam, never a limit.

Rotation closed form (G2): with r0 = SJC - P, a = f . (-u_c), the lever l = |r0 x f| and n x r0 = (|r0|^2 f - (r0 . f) r0) / l, the rotated centre is
P + r0 cos(theta) + (n x r0) sin(theta), so s(theta) = l sin(theta) + |r0| a (1 - cos(theta)). It rises to |r0| (1 + a) at theta = asin(a) + 90 deg.

No arguments. Reads the envelope cache (gitignored) for the thorax field and writes data/shoulder/fall_arc.json (generated, tracked, banner keys, no
timestamp), and, when matplotlib is installed, one plot per zone in data/shoulder/map/ (gitignored).
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import shoulder_room as sr  # noqa: E402
from envelope import field, frames, occupancy, oracle, registry  # noqa: E402
from envelope.sheet import StopAndAsk  # noqa: E402
import parallel  # noqa: E402  (memo 114: the path units run in worker processes)
from thread.inputs import Inputs  # noqa: E402

OUT = "data/shoulder/fall_arc.json"
PLOT = "data/shoulder/map/fall_arc_{zone}.png"
INPUTS = "data/shoulder/inputs/fall_arc.yaml"
ROOM = "data/shoulder/room.json"
R_B_ADDR = (ROOM, "/ball/R_B_mm")
SJC_ADDR = (ROOM, "/gates/G-B1/sjc_mm")
M4_ADDR = (ROOM, "/m4/rows")
PLANE_ADDR = ("data/envelope/trunk_bodies.json", "/shoulder/plane/lateral_mm")    # the shoulder plane's distance from the midline
ENERGY = {"shoulder_lateral": ("thread/records/lc.fall-shoulder-lateral.yaml", "/source/energy_j"),
          "hand_arm": ("thread/records/lc.fall-hand-arm.yaml", "/source/energy_j"),
          "hand_arm_backward": ("thread/records/lc.fall-hand-arm-backward.yaml", "/source/energy_j")}
ENERGY_KEY = {"forward": "hand_arm", "sideways": "hand_arm", "backward": "hand_arm_backward", "lateral": "shoulder_lateral"}   # memo 73 finding 2, Amendment 3 G-H3
EXTENSION_KEY = "shoulder_extension"                                              # snapshot#/shoulder_extension, degrees
ZONE_FAMILIES = {"hand_arm": ("forward", "sideways", "backward"), "shoulder_lateral": ("lateral",)}
STATES = ("off", "on")
MEMBER_STATE = "on"                # Joe's ruling on memo 71 Q1 (a), shoulder demand brief T0a: the member capsule takes the on-state radius in both states
PATHS =("R", "A-A", "A-B")

SJC_TOL_MM = 0.01                  # G1: the SJC and P(c, 0) against data/shoulder/room.json
LENGTH_TOL_MM = 0.1                # G1: |SJC - P| against memo 70's M4 lengths
MEMO70_LENGTHS_MM = {15.0: 185.9, 25.0: 176.4, 35.0: 166.9}   # G1: memo 70's M4 lengths on the k of the abdomen tilt 3.4 (memo 70 printed 185.8 / 176.3 / 166.8 at the old k;
#                                                                186.5 / 177.0 / 167.5 on the k of adr-0040 D6, memo 96; 186.2 / 176.7 / 167.2 at the tilt 11.9, memo 104b;
#                                                                memo 113b, record 0048 D3: measured 185.924 / 176.404 / 166.940)
UNIT_TOL = 1e-12                   # G1: each f unit after normalisation
KINEMATIC_TOL_MM = 1e-9            # G2
SEAM_TIE_MM = 1e-9                 # the seam's at_s_mm is the smallest s within this of the least seam distance (pipeline guards brief 1, T5). Fixed, not tuned: memo 91
                                   # finding 7 measured the plateau flat to 5.3e-15 mm, and any value from 1e-14 to 1e-3 mm names the same stroke
THETA_FLAG_DEG = 45.0              # the brief's report item: the small-arc assumption fails beyond this
LEFT_CLEARANCE_MM = 0.0            # the mirrored left rest set is the proxy itself; it carries no clearance of its own

AXES = {"x": np.array([1.0, 0.0, 0.0]), "y": np.array([0.0, 1.0, 0.0])}

FAMILY_PARAM = {"forward": "phi", "sideways": "alpha", "backward": "epsilon", "lateral": "gamma"}
SCALARS = ("eta", "stroke_factor", "caps", "c_rows", "i_rows", "steps/rotation", "steps/translation", "steps/bisection", "axial_not_loaded_below")
ROOM_CACHE_ADDR = (ROOM, f"/cache/{sr.THORAX}/sha256")

# The inputs hash (upper-arm brief Amendment 3, T7g): shoulder_room's declaration (this script calls its chain: the SJC, SUP, the reserved
# modules), plus the inputs file's entries this script reads, room.json's values, the shoulder plane, the three cases' energies. The
# thorax cache is recorded by sha256 and must be room.json's; room.json's own banner must equal shoulder_room's hash of this tree.
INPUTS_DECL = sr.INPUTS_DECL | Inputs(
    [f"{INPUTS}#/{k}/value" for k in SCALARS]
    + [f"{INPUTS}#/directions/{f}/zone" for f in FAMILY_PARAM] + [f"{INPUTS}#/directions/{f}/{q}/value" for f, q in FAMILY_PARAM.items()]
    + [f"{a}#{p}" for a, p in (R_B_ADDR, SJC_ADDR, M4_ADDR, ROOM_CACHE_ADDR, PLANE_ADDR, *ENERGY.values())])
FAMILY_ENERGY = {f: f"{ENERGY[k][0]}#{ENERGY[k][1]}" for f, k in ENERGY_KEY.items()}


# ---- reading ----------------------------------------------------------------------------------------------------------------------------

def _yaml(root, rel):
    return yaml.safe_load((Path(root) / rel).read_text(encoding="utf-8"))


def _json(root, rel):
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))


def read_address(root, addr):
    return sr.read_address(root, addr, INPUTS_DECL)


def read_inputs(root) -> dict:
    """The inputs file's entries this script reads, by address, in the file's own shape (so `directions` takes it as it took the file)."""
    out = {}
    for k in SCALARS:
        node = out
        for part in k.split("/")[:-1]:
            node = node.setdefault(part, {})
        node[k.split("/")[-1]] = {"value": INPUTS_DECL.get(root, f"{INPUTS}#/{k}/value")}
    out["directions"] = {f: {"zone": INPUTS_DECL.get(root, f"{INPUTS}#/directions/{f}/zone"), q: {"value": INPUTS_DECL.get(root, f"{INPUTS}#/directions/{f}/{q}/value")}}
                         for f, q in FAMILY_PARAM.items()}
    return out


def banner_inputs(root, rel) -> str:
    """A generated file's `inputs` banner key: what it says it was built from (compared, never hashed: CONVENTIONS section 3)."""
    return json.loads((Path(root) / rel).read_text(encoding="utf-8"))["inputs"]


def address(addr) -> str:
    return f"{addr[0]}#{addr[1]}"


def inputs_hash(root: Path) -> str:
    return INPUTS_DECL.hash(root)


def _mm(x):
    return round(float(x), 2) + 0.0


def _r4(x):
    return round(float(x), 4) + 0.0


# ---- strokes and directions --------------------------------------------------------------------------------------------------------------

def s_res_mm(energy_j: float, cap_kn: float, eta: float, factor: float) -> float:
    """adr-0037 D2(a), D2(d): s_res = factor E / (eta F_cap), in mm for E in J and F in kN."""
    return factor * float(energy_j) / (eta * float(cap_kn))


def lowest_cap(s_avail: float, s_res: dict):
    """The lowest cap in the series whose s_res fits within s_avail; None when none does."""
    for kn in sorted(s_res):
        if s_res[kn] <= s_avail:
            return kn
    return None


def unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def directions(inp: dict, extension_deg: float) -> list:
    """Every case direction f of the inputs' families, each normalised, with the residual of the unit check (G1)."""
    out = []
    D = inp["directions"]

    def add(family, param, deg, raw, source):
        f = unit(raw)
        out.append({"family": family, "zone": D[family]["zone"], "param": param, "deg": float(deg), "source": source, "f": f,
                    "unit_residual": float(abs(np.linalg.norm(f) - 1.0))})
    for p in D["forward"]["phi"]["value"]:
        a = math.radians(p)
        add("forward", "phi", p, -np.array([math.sin(a), 0.0, -math.cos(a)]), "inputs")
    for p in D["sideways"]["alpha"]["value"]:
        a = math.radians(p)
        add("sideways", "alpha", p, -np.array([0.0, -math.sin(a), -math.cos(a)]), "inputs")
    for p, src in [(e, "inputs") for e in D["backward"]["epsilon"]["value"]] + [(extension_deg, "snapshot#/shoulder_extension")]:
        a = math.radians(p)
        add("backward", "epsilon", p, -np.array([-math.sin(a), 0.0, -math.cos(a)]), src)
    for p in D["lateral"]["gamma"]["value"]:
        a = math.radians(p)
        add("lateral", "gamma", p, np.array([0.0, math.cos(a), math.sin(a)]), "inputs")
    return out


# ---- the closed forms ---------------------------------------------------------------------------------------------------------------------

def rotation_axis(r0, f):
    """n = unit(r0 x f) and the lever l = |r0 x f|; None for n when l is zero (f along the clavicle: no rotation is loaded)."""
    c = np.cross(r0, f)
    lev = float(np.linalg.norm(c))
    return (c / lev if lev > 0.0 else None), lev


def s_closed(theta, r0, f):
    """G2: s(theta) = l sin(theta) + |r0| a (1 - cos(theta)), a = f . (-u_c)."""
    L = float(np.linalg.norm(r0))
    a = -float(np.dot(f, r0)) / L
    lev = float(np.linalg.norm(np.cross(r0, f)))
    return lev * np.sin(theta) - (-L * a) * (1.0 - np.cos(theta))


def theta_for_s(s, r0, f):
    """The least theta >= 0 with s(theta) = s, or None when s exceeds the rotation's greatest stroke |r0| (1 + a). With K = |r0| a and phi0 = asin(a),
    l sin(theta) - K cos(theta) = |r0| sin(theta - phi0), so theta = phi0 + asin((s - K) / |r0|)."""
    L = float(np.linalg.norm(r0))
    a = -float(np.dot(f, r0)) / L
    a = max(-1.0, min(1.0, a))
    K = L * a
    q = (s - K) / L
    if q > 1.0 + 1e-15:
        return None
    return math.asin(a) + math.asin(min(1.0, q))


def theta_s_max(r0, f) -> float:
    L = float(np.linalg.norm(r0))
    a = max(-1.0, min(1.0, -float(np.dot(f, r0)) / L))
    return math.asin(a) + math.pi / 2


# ---- geometry: parts, items, margins ------------------------------------------------------------------------------------------------------

def seg_seg_distance(p1, q1, p2, q2) -> float:
    """The least distance between segments p1q1 and p2q2 (either may be a point): clamped closest points, then the four endpoint-to-segment checks."""
    p1, q1, p2, q2 = (np.asarray(x, float) for x in (p1, q1, p2, q2))

    def pt_seg(p, a, b):
        ab = b - a
        L2 = float(ab @ ab)
        t = 0.0 if L2 == 0.0 else min(1.0, max(0.0, float((p - a) @ ab) / L2))
        return float(np.linalg.norm(p - (a + t * ab)))
    best = min(pt_seg(p1, p2, q2), pt_seg(q1, p2, q2), pt_seg(p2, p1, q1), pt_seg(q2, p1, q1))
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, b, c, f = float(d1 @ d1), float(d2 @ d2), float(d1 @ d2), float(d1 @ r), float(d2 @ r)
    den = a * e - b * b
    if a > 0.0 and e > 0.0 and den > 1e-12 * a * e:
        s = (b * f - c * e) / den
        t = (a * f - b * c) / den
        if 0.0 <= s <= 1.0 and 0.0 <= t <= 1.0:
            best = min(best, float(np.linalg.norm((p1 + s * d1) - (p2 + t * d2))))
    return best


def _seg_dist_points(P, a, b):
    ab = b - a
    L2 = float(ab @ ab)
    if L2 == 0.0:
        return np.linalg.norm(P - a, axis=1)
    t = np.clip(((P - a) @ ab) / L2, 0.0, 1.0)
    return np.linalg.norm(P - (a + t[:, None] * ab), axis=1)


class Part:
    """One shape of a set in the model frame: a capsule about the core segment a-b (a ball when a = b), radius r; surface samples from
    `oracle.sample_shape` placed along a-b; signed distance positive outside (`occupancy.shape_sdf`'s capsule)."""

    def __init__(self, name, a, b, r, samples=None):
        self.name, self.a, self.b, self.r = name, np.asarray(a, float), np.asarray(b, float), float(r)
        self.samples = samples if samples is not None else self._sample()

    def _sample(self):
        v = self.b - self.a
        L = float(np.linalg.norm(v))
        u = v / L if L > 0.0 else np.array([0.0, 0.0, 1.0])
        return sr.placed({"type": "capsule", "radius": self.r, "length": L}, 0.5 * (self.a + self.b), u)

    def shape(self) -> dict:
        """The oracle shape dict of this part (offset and rpy_deg), for `occupancy.component_margins`."""
        v = self.b - self.a
        L = float(np.linalg.norm(v))
        u = v / L if L > 0.0 else np.array([0.0, 0.0, 1.0])
        rpy = Rotation.from_matrix(sr.frame_about(u)).as_euler("xyz", degrees=True)
        return {"name": self.name, "type": "capsule", "radius": self.r, "length": L, "offset": [float(x) for x in 0.5 * (self.a + self.b)], "rpy_deg": [float(x) for x in rpy]}

    def sdf(self, P):
        return _seg_dist_points(np.atleast_2d(P), self.a, self.b) - self.r

    def moved(self, Rm, t):
        """The part under x -> Rm x + t, its samples moved rigidly."""
        return Part(self.name, Rm @ self.a + t, Rm @ self.b + t, self.r, self.samples @ Rm.T + t)


class Item:
    """One fixed item: samples, signed distance (positive outside), clearance, and a bounding capsule (core a-b, radius) for the exact cull."""

    def __init__(self, id_, samples, sdf, clearance, a, b, r):
        self.id, self.samples, self.sdf, self.clearance = id_, samples, sdf, float(clearance)
        self.a, self.b, self.r = np.asarray(a, float), np.asarray(b, float), float(r)


def module_items(path) -> list:
    """The reserved components of a registry file (data/envelope/reserved/thorax.yaml in the build) as fixed items: `occupancy.Body`'s samples and signed distance at each pose;
    the bounding capsule is the cylinder's axis with its radius (a capsule over the whole axis contains the cylinder)."""
    reg = registry.load(Path(path))
    out = []
    for comp in reg.placed():
        if comp.primitive.get("type") != "cylinder":
            raise StopAndAsk(f"{comp.id}: the cull's bounding capsule is written for cylinders, not {comp.primitive.get('type')}")
        body = occupancy.Body(comp, reg)
        r = float(comp.primitive["radius"]) if "radius" in comp.primitive else float(comp.primitive["diameter"]) / 2
        half = float(comp.primitive["length"]) / 2
        for pose in reg.poses(comp):
            Q, f = body.placed(pose)
            Rm = occupancy._R(np.asarray(pose, float)[3:])
            a, b = Rm @ np.array([0.0, 0.0, -half]) + pose[:3], Rm @ np.array([0.0, 0.0, half]) + pose[:3]
            out.append(Item(comp.id, Q, f, comp.clearance_mm, a, b, r))
    return out


def mirror_y(p):
    p = np.array(p, float)
    p[..., 1] *= -1.0
    return p


def left_items(parts) -> list:
    """The left side's rest set: each right part mirrored in y = 0, resampled by the oracle's sampler, clearance 0."""
    out = []
    for p in parts:
        m = Part(f"left {p.name}", mirror_y(p.a), mirror_y(p.b), p.r)
        out.append(Item(m.name, m.samples, m.sdf, LEFT_CLEARANCE_MM, m.a, m.b, m.r))
    return out


def margins(parts, items, cull: bool = True) -> list:
    """Per fixed item, the least oracle component margin over the moving parts: min(item sd at the part's samples, part sd at the item's samples) less
    the clearance, with the part and the point. With `cull`, an item whose capsule lower bound is non-negative is reported with that bound only."""
    out = []
    for it in items:
        lb = min(seg_seg_distance(p.a, p.b, it.a, it.b) - p.r - it.r for p in parts) - it.clearance
        if cull and lb >= 0.0:
            out.append({"id": it.id, "margin_mm": None, "lower_bound_mm": lb})
            continue
        best = None
        for p in parts:
            d1 = it.sdf(p.samples)
            d2 = p.sdf(it.samples)
            j1, j2 = int(np.argmin(d1)), int(np.argmin(d2))
            d, pt = (float(d1[j1]), p.samples[j1]) if d1[j1] <= d2[j2] else (float(d2[j2]), it.samples[j2])
            if best is None or d < best[0]:
                best = (d, p.name, pt)
        out.append({"id": it.id, "margin_mm": best[0] - it.clearance, "part": best[1], "point_mm": best[2], "lower_bound_mm": lb})
    return out


def least(ms):
    """The binding entry of a margins list: the least evaluated margin, or None when every item was culled (all clear)."""
    ev = [m for m in ms if m["margin_mm"] is not None]
    return min(ev, key=lambda m: m["margin_mm"]) if ev else None


def clear(ms) -> bool:
    b = least(ms)
    return b is None or b["margin_mm"] >= 0.0


# ---- the paths ------------------------------------------------------------------------------------------------------------------------------

class Path_:
    """One stroke path: `parts(p)` the moving set at parameter p (theta in rad, or delta in mm), `s(p)` the stroke, p_end the run limit."""

    def __init__(self, kind, parts, s, p_end, step, unit_, reached_label, s_end=None):
        self.kind, self.parts, self.s, self.p_end, self.step, self.unit, self.reached_label = kind, parts, s, p_end, step, unit_, reached_label
        self.s_end = s_end          # the stroke the run limit is defined by (the 10 kN s_res), when it is one: a path that reaches it has exactly that s


def rotation_path(P, sjc, f, rest, s_limit, step_deg) -> Path_ | None:
    r0 = sjc - P
    n, lev = rotation_axis(r0, f)
    if n is None:
        return None
    th = theta_for_s(s_limit, r0, f)
    label = "the zone's 10 kN s_res"
    if th is None:
        th, label = theta_s_max(r0, f), "the rotation's greatest stroke |r0| (1 + a), short of the 10 kN s_res"

    def parts(theta):
        Rm = Rotation.from_rotvec(n * theta).as_matrix()
        t = P - Rm @ P
        return [q.moved(Rm, t) for q in rest]

    def s(theta):
        Rm = Rotation.from_rotvec(n * theta).as_matrix()
        return float(f @ (Rm @ r0 + P - sjc))
    return Path_("R", parts, s, th, math.radians(step_deg), "deg", label, s_limit if label == "the zone's 10 kN s_res" else None)


def axial_member_path(P, sjc, f, rest, s_limit, step_mm, r_c) -> Path_:
    """A-A: the ball along g = -u_c by delta; the capsule from the fixed P to the moved SJC (the member telescopes). delta cannot pass the member's
    length |SJC - P|: there the member has telescoped to nothing and the ball's centre is at the pivot. That is the path's end where it comes before
    the 10 kN s_res (a definition of the path, not a tolerance)."""
    g = unit(P - sjc)
    gf = float(g @ f)
    ball0 = rest[0]
    L = float(np.linalg.norm(sjc - P))
    end, label = s_limit / gf, "the zone's 10 kN s_res"
    if end > L:
        end, label = L, "the member's length: the ball's centre at the pivot, short of the 10 kN s_res"

    def parts(delta):
        c = sjc + delta * g
        ball = ball0.moved(np.eye(3), delta * g)
        return [ball, Part("capsule", P, c, r_c)]

    return Path_("A-A", parts, lambda d: d * gf, end, step_mm, "mm", label, s_limit if end < L or s_limit / gf == L else None)


def axial_shared_path(P, sjc, f, rest, s_limit, step_mm) -> Path_:
    """A-B: the whole right set (pivot, capsule, ball) along g = +y by delta."""
    g = AXES["y"]
    gf = float(g @ f)

    def parts(delta):
        return [q.moved(np.eye(3), delta * g) for q in rest]

    return Path_("A-B", parts, lambda d: d * gf, s_limit / gf, step_mm, "mm", "the zone's 10 kN s_res", s_limit)


class Seam:
    """The shell seam (reported, never a limit): the least thorax-skin margin, sd less t, of the capsule's samples medial of the shoulder plane and held
    by the thorax region."""

    def __init__(self, thorax: sr.Body, t: float, plane_y: float):
        self.T, self.t, self.plane_y = thorax, t, plane_y
        self._regf = thorax.seg.region.astype(np.float32)        # `field.Segment.in_region` recasts the whole grid on every call; cast once

    def held(self, P):
        """`shoulder_room.Body.held` with the region cast once: `field.Segment.in_region`'s interpolation (a test pins the two equal) and the slab."""
        seg = self.T.seg
        q = self.T.local(P)
        g = np.clip((q - seg.o) / seg.h - 0.5, 0, np.array(seg.sd.shape) - 1)
        return (ndimage.map_coordinates(self._regf, g.T, order=1, mode="nearest") >= 0.49) & self.T.in_slab(P)

    def __call__(self, parts):
        cap = next(p for p in parts if p.name == "capsule")
        P = cap.samples[cap.samples[:, 1] > self.plane_y]
        if not len(P):
            return None
        P = P[self.held(P)]
        if not len(P):
            return None
        return float((self.T.sd(P) - self.t).min())


def seam_least(samples):
    """(least seam distance, the smallest s within SEAM_TIE_MM of it) over `samples`, (s, distance) pairs; (None, 0.0) when there are none. The strict
    argmin this replaces named whichever sample the envelope's rounding put lowest on a plateau (memo 91 finding 7)."""
    if not samples:
        return None, 0.0
    least = min(v for _, v in samples)
    return least, min(s for s, v in samples if v - least <= SEAM_TIE_MM)


def run(path: Path_, items, bisect_s: float, seam=None) -> dict:
    """March p from 0 by the step to the run limit; at the first step with a negative margin, bisect p until the stroke interval is at most bisect_s.
    s_avail is the stroke at the last clear p. The seam is tracked over the clear steps."""
    ps = list(np.arange(0.0, path.p_end, path.step))
    if not ps or ps[-1] < path.p_end:
        ps.append(path.p_end)
    rest = margins(path.parts(0.0), items, cull=False)
    rest_b = least(rest)
    out = {"run_limit": path.reached_label, "rest_least_margin": None if rest_b is None else {"id": rest_b["id"], "part": rest_b["part"], "margin_mm": _r4(rest_b["margin_mm"])}}
    seam_rest = seam(path.parts(0.0)) if seam else None
    seam_samples = [(0.0, seam_rest)] if seam_rest is not None else []      # (s, seam distance) over the rest pose and the clear steps, s increasing
    if not clear(rest):
        out.update({"_s_raw": 0.0, "s_avail_mm": 0.0, "p_at_s_avail": 0.0, "reached_run_limit": False, "binds_at_rest": True,
                    "binding": _binding(rest_b), "steps": 1})
        out["seam"] = {"rest_mm": _mm_or_none(seam_rest), "path_min_mm": _mm_or_none(seam_rest), "at_s_mm": 0.0}
        return out
    lo, hi, hi_ms = 0.0, None, None
    nsteps = 1
    for p in ps[1:]:
        nsteps += 1
        parts = path.parts(p)
        ms = margins(parts, items)
        if not clear(ms):
            hi, hi_ms = p, ms
            break
        lo = p
        if seam:
            v = seam(parts)
            if v is not None:
                seam_samples.append((path.s(p), v))
    if hi is not None:
        while path.s(hi) - path.s(lo) > bisect_s:
            mid = 0.5 * (lo + hi)
            parts = path.parts(mid)
            ms = margins(parts, items)
            nsteps += 1
            if clear(ms):
                lo = mid
                if seam:
                    v = seam(parts)
                    if v is not None:
                        seam_samples.append((path.s(mid), v))
            else:
                hi, hi_ms = mid, ms
    p_out = math.degrees(lo) if path.unit == "deg" else lo
    s_lo = path.s_end if (hi is None and path.s_end is not None) else path.s(lo)
    out.update({"_s_raw": s_lo, "s_avail_mm": _r4(s_lo), "p_at_s_avail": _r4(p_out), "reached_run_limit": hi is None, "binds_at_rest": False, "steps": nsteps,
                "binding": _binding(least(hi_ms)) if hi is not None else None,
                "first_contact_s_mm": _r4(path.s(hi)) if hi is not None else None})
    seam_min, seam_at = seam_least(seam_samples)
    out["seam"] = {"rest_mm": _mm_or_none(seam_rest), "path_min_mm": _mm_or_none(seam_min), "at_s_mm": _mm(seam_at)}
    return out


def _ball_only(path: Path_) -> Path_:
    """The path with its moving set reduced to the ball (the left set is reduced alike by the caller): a diagnostic of the member's radius."""
    return Path_(path.kind, lambda p: [q for q in path.parts(p) if q.name == "ball"], path.s, path.p_end, path.step, path.unit, path.reached_label, path.s_end)


def _mm_or_none(v):
    return None if v is None else _mm(v)


def _binding(b):
    if b is None:
        return None
    return {"id": b["id"], "part": b["part"], "margin_mm": _r4(b["margin_mm"]), "point_mm": [_mm(v) for v in b["point_mm"]]}


def kinematics_check(path: Path_, P, r0, f) -> dict:
    """G2 on one R path: over its steps, the greatest deviation of |SJC(theta) - P| from |r0| and of s(theta) from the closed form."""
    th = np.append(np.arange(0.0, path.p_end, path.step), path.p_end)
    L = float(np.linalg.norm(r0))
    n, _ = rotation_axis(r0, f)
    dev_r, dev_s = 0.0, 0.0
    for t in th:
        Rm = Rotation.from_rotvec(n * t).as_matrix()
        c = P + Rm @ r0
        dev_r = max(dev_r, abs(float(np.linalg.norm(c - P)) - L))
        dev_s = max(dev_s, abs(path.s(t) - float(s_closed(t, r0, f))))
    return {"radius_mm": dev_r, "s_mm": dev_s}


# ---- the path units (memo 114): what one worker process needs, built once per worker, and one row --------------------------------------------

_UNIT = {}


def _path_init(root: str, shared: dict):
    """A worker's context: the scalars and frames the build computed, and what does not pickle (the thorax field, the reserved items' signed
    distances), rebuilt here from the same files the build read."""
    root = Path(root)
    T = field.Segment.load(root / "data" / "envelope" / "cache" / f"{sr.THORAX}.npz")
    thorax = sr.Body(sr.THORAX, T, shared["off_T"])
    _UNIT.clear()
    _UNIT.update(shared, seam=Seam(thorax, shared["t"], shared["plane_y"]), module_set=module_items(root / sr.RESERVED))


def _path_unit(unit):
    """One (direction, pivot, state): its row, its G2 deviations [(key, value)] and its flags [(key, entry)], as the serial loop made them."""
    d, cc, ii, g, st = unit
    c = _UNIT
    sjc, R_B, s_res, s_res_d3, caps, seam = c["sjc"], c["R_B"], c["s_res"], c["s_res_d3"], c["caps"], c["seam"]
    rot_step, tr_step, bis, gf_min = c["rot_step"], c["tr_step"], c["bis"], c["gf_min"]
    kcs, fl = [], []
    zone = d["zone"]
    ek = ENERGY_KEY[d["family"]]
    lim = s_res[ek][min(caps)]
    f = d["f"]
    P = g["P"]
    r0 = sjc - P
    uc = r0 / np.linalg.norm(r0)
    a = float(f @ -uc)
    lev = float(np.linalg.norm(np.cross(r0, f)))
    r_c = g["r_c"][MEMBER_STATE]
    rest = [Part("ball", sjc, sjc, R_B), Part("capsule", P, sjc, r_c)]
    fixed = c["module_set"] if st == "on" else []
    left = left_items(rest)
    res, paths_built = {}, {}
    rp = rotation_path(P, sjc, f, rest, lim, rot_step)
    if rp is None:
        res["R"] = {"not_loaded": "f lies along the clavicle (lever 0)"}
    else:
        res["R"] = run(rp, fixed, bis, seam)
        paths_built["R"] = rp
        res["R"]["n"] = [_r4(v) for v in rotation_axis(r0, f)[0]]
        kc = kinematics_check(rp, P, r0, f)
        kcs += [("radius_dev_max_mm", kc["radius_mm"]), ("s_dev_max_mm", kc["s_mm"])]
    for name, gvec in (("A-A", -uc), ("A-B", AXES["y"])):
        gfv = float(gvec @ f)
        if gfv < gf_min:
            res[name] = {"not_loaded": True, "g_dot_f": _r4(gfv)}
            continue
        path = axial_member_path(P, sjc, f, rest, lim, tr_step, r_c) if name == "A-A" else axial_shared_path(P, sjc, f, rest, lim, tr_step)
        res[name] = run(path, fixed + left, bis, seam)
        paths_built[name] = path
        res[name]["g_dot_f"] = _r4(gfv)
    for name, r in res.items():
        if "s_avail_mm" not in r:
            continue
        raw_s = r.pop("_s_raw")
        r["candidate_cap_kN"] = lowest_cap(raw_s, s_res[ek])
        # adr-0037 D3 rounds s_res up to the next mm; judged only where contact ended the path (the run limit is the unrounded s_res)
        r["candidate_cap_kN_d3_rounded"] = None if r["reached_run_limit"] else lowest_cap(raw_s, s_res_d3[ek])
        if (r.get("binding") or {}).get("part") == "capsule":
            # diagnostic, not gated: the same path with the ball alone, to show what the member's radius costs
            bo = run(_ball_only(paths_built[name]), fixed + (left[:1] if name != "R" else []), bis)
            r["diagnostic_ball_only"] = {"s_avail_mm": bo["s_avail_mm"], "p_at_s_avail": bo["p_at_s_avail"], "reached_run_limit": bo["reached_run_limit"],
                                         "binding": bo["binding"], "candidate_cap_kN": lowest_cap(bo.pop("_s_raw"), s_res[ek])}
        tag = {"family": d["family"], d["param"]: d["deg"], "c_mm": cc, "i_mm": ii, "state": st, "path": name}
        if name == "R" and r["p_at_s_avail"] > THETA_FLAG_DEG:
            fl.append(("theta_over_45", {**tag, "theta_deg": r["p_at_s_avail"]}))
        if zone == "shoulder_lateral" and name != "R" and st == "off" and r["s_avail_mm"] < s_res[ek][max(caps)]:
            fl.append(("lateral_axial_off_below_40kN", {**tag, "s_avail_mm": r["s_avail_mm"]}))
    row = {"zone": zone, "family": d["family"], "param": d["param"], "deg": d["deg"], "f": [_r4(v) for v in f], "c_mm": cc, "i_mm": ii, "state": st,
           "r_c_mm": r_c, "a": _r4(a), "lever_mm": _mm(lev), "paths": res}
    return row, kcs, fl


# ---- build ------------------------------------------------------------------------------------------------------------------------------------

def build(root: Path = ROOT, only=None) -> dict:
    """The whole output. `only` (tests) restricts the rows: a dict of {"c": [...], "i": [...], "families": [...]}."""
    root = Path(root)
    inp = read_inputs(root)
    t = float(read_address(root, sr.SHELL))
    eta, factor = float(inp["eta"]["value"]), float(inp["stroke_factor"]["value"])
    caps = [float(v) for v in inp["caps"]["value"]]
    c_rows = [float(v) for v in inp["c_rows"]["value"]]
    i_rows = [float(v) for v in inp["i_rows"]["value"]]
    rot_step, tr_step, bis = (float(inp["steps"][k]["value"]) for k in ("rotation", "translation", "bisection"))
    gf_min = float(inp["axial_not_loaded_below"]["value"])
    snap = sr.snapshot(root)

    # data/shoulder/room.json must be current: its inputs hash and its thorax cache file are those of this tree
    room_inputs = banner_inputs(root, ROOM)
    if room_inputs != f"sha256:{sr.inputs_hash(root)}":
        raise StopAndAsk(f"{ROOM} is stale (inputs {room_inputs}, tree sha256:{sr.inputs_hash(root)}): rerun analysis/shoulder_room.py")
    led = {n: INPUTS_DECL.whole(root, f"data/envelope/{n}.yaml") for n in (sr.THORAX, sr.ARM)}
    p = root / "data" / "envelope" / "cache" / f"{sr.THORAX}.npz"
    raw = p.read_bytes()
    cache = {"path": f"data/envelope/cache/{sr.THORAX}.npz", "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw)}
    if cache["sha256"] != read_address(root, ROOM_CACHE_ADDR):
        raise StopAndAsk(f"the thorax cache is not the one {ROOM} was built from")
    T = field.Segment.load(p)
    if T.meta.get("inputs_sha256_12") != led[sr.THORAX]["inputs_sha256_12"]:
        raise StopAndAsk(f"thorax: the cache was built from inputs {T.meta.get('inputs_sha256_12')}, the ledger from {led[sr.THORAX]['inputs_sha256_12']}")

    # frames (G1)
    sjc, _, to_model = sr.envelope_sjc(root, T.meta, led[sr.ARM])
    sjc_room = np.asarray(read_address(root, SJC_ADDR), float)
    R_B = float(read_address(root, R_B_ADDR))
    m4_rows = read_address(root, M4_ADDR)
    sup_model, _ = sr.sup_node(root, snap, to_model)
    off_T = np.asarray(frames.segment_offset_mm(sr.THORAX, T.meta), float)
    thorax = sr.Body(sr.THORAX, T, off_T)
    _, modules_sr = sr.reserved_modules(root)
    room = sr.Room(thorax, None, None, t, sjc, R_B, modules_sr)
    plane_y = -float(read_address(root, PLANE_ADDR))
    g1_nodes = []
    for k, cc in enumerate(c_rows):
        row = next(r for r in m4_rows if abs(float(r["c_mm"]) - cc) < 1e-9)
        node = sup_model + np.array([0.0, -cc, 0.0])
        g1_nodes.append({"c_mm": cc, "node_mm": [_r4(v) for v in node], "room_json_node_mm": row["node_mm"], "node_difference_mm": _r4(np.abs(node - np.asarray(row["node_mm"])).max()),
                         "length_mm": _r4(np.linalg.norm(sjc - node)), "memo70_length_mm": MEMO70_LENGTHS_MM.get(cc), "room_json_length_mm": row["length_mm"],
                         "pass": bool(np.abs(node - np.asarray(row["node_mm"])).max() <= SJC_TOL_MM
                                      and abs(np.linalg.norm(sjc - node) - MEMO70_LENGTHS_MM.get(cc, np.nan)) <= LENGTH_TOL_MM)})

    energies = {z: float(read_address(root, a)) for z, a in ENERGY.items()}
    s_res = {z: {kn: s_res_mm(energies[z], kn, eta, factor) for kn in caps} for z in energies}
    s_res_d3 = {z: {kn: float(math.ceil(round(v, 9))) for kn, v in s_res[z].items()} for z in s_res}
    dirs = directions(inp, float(snap[EXTENSION_KEY]))
    g1 = {"sjc_mm": [_r4(v) for v in sjc], "room_json_sjc_mm": [float(v) for v in sjc_room], "sjc_difference_mm": _r4(np.abs(sjc - sjc_room).max()), "tolerance_mm": SJC_TOL_MM,
          "sjc_pass": bool(np.abs(sjc - sjc_room).max() <= SJC_TOL_MM), "nodes": g1_nodes, "length_tolerance_mm": LENGTH_TOL_MM,
          "f_unit_residual_max": max(d["unit_residual"] for d in dirs), "unit_tolerance": UNIT_TOL}
    g1["pass"] = bool(g1["sjc_pass"] and all(n["pass"] for n in g1_nodes) and g1["f_unit_residual_max"] <= UNIT_TOL)

    module_set = module_items(root / sr.RESERVED)
    fams = None if only is None else set(only.get("families", []))
    c_sel = c_rows if only is None else [c for c in c_rows if c in only.get("c", c_rows)]
    i_sel = i_rows if only is None else [i for i in i_rows if i in only.get("i", i_rows)]

    # the pivots, the capsule radii, the room for the axial element
    geom, element = {}, {"P-A": [], "P-B": []}
    for cc in c_sel:
        row = next(r for r in m4_rows if abs(float(r["c_mm"]) - cc) < 1e-9)
        k = m4_rows.index(row)
        for ii in i_sel:
            P = sup_model + np.array([-ii, -cc, 0.0])
            g = {"P": P, "r_c": {}}
            if ii == 0.0:
                for st in STATES:
                    g["r_c"][st] = float(row[st]["capsule_radius_mm"])
                element["P-A"].append({"c_mm": cc, "i_mm": ii, "source": "memo 70, by address",
                                       **{st: {"capsule_radius_mm": float(row[st]["capsule_radius_mm"]), "address": f"{ROOM}#/m4/rows/{k}/{st}/capsule_radius_mm",
                                               "binding": row[st]["capsule_binding"]["surface"], "node_ball_radius_mm": float(row[st]["node_ball_radius_mm"])} for st in STATES}})
            else:
                m4 = sr.m4_corridor(room, thorax, sjc, P)
                for st in STATES:
                    g["r_c"][st] = float(m4[st]["capsule_radius_mm"])
                element["P-A"].append({"c_mm": cc, "i_mm": ii, "source": "recomputed by M4's rule at the inset node (shoulder_room.m4_corridor)",
                                       "node_mm": m4["node_mm"], "length_mm": m4["length_mm"], "node_thorax_sd_mm": m4["node_thorax_sd_mm"],
                                       **{st: {"capsule_radius_mm": float(m4[st]["capsule_radius_mm"]), "binding": m4[st]["capsule_binding"]["surface"],
                                               "binding_at_mm_from_node": m4[st]["capsule_binding"]["at_mm_from_node"], "node_ball_radius_mm": float(m4[st]["node_ball_radius_mm"])} for st in STATES}})
            PL = mirror_y(P)
            pb = {"c_mm": cc, "i_mm": ii, "P_R_mm": [_mm(v) for v in P], "P_L_mm": [_mm(v) for v in PL], "length_mm": _mm(2 * cc)}
            for st in STATES:
                r, b = shared_element(room, P, PL, st == "on")
                pb[st] = {"capsule_radius_mm": _mm(r), "binding": b}
            element["P-B"].append(pb)
            geom[(cc, ii)] = g
    lat = s_res["shoulder_lateral"]
    for e in element["P-A"] + element["P-B"]:
        e["lateral_s_res_mm"] = {"20": _r4(lat[20.0]), "40": _r4(lat[40.0])}

    # the paths: one unit per (direction, pivot, state), independent of every other, run by tools/parallel in worker processes and merged in
    # this loop order (memo 114), so the rows, the G2 maxima and the flags are those of the serial loop
    rows, g2 = [], {"radius_dev_max_mm": 0.0, "s_dev_max_mm": 0.0, "tolerance_mm": KINEMATIC_TOL_MM}
    flags = {"theta_over_45": [], "lateral_axial_off_below_40kN": []}
    units = [(d, cc, ii, g, st) for d in dirs if fams is None or d["family"] in fams for (cc, ii), g in geom.items() for st in STATES]
    shared = {"sjc": sjc, "R_B": R_B, "s_res": s_res, "s_res_d3": s_res_d3, "caps": caps, "rot_step": rot_step, "tr_step": tr_step, "bis": bis,
              "gf_min": gf_min, "t": t, "plane_y": plane_y, "off_T": off_T}
    for row, kc, fl in parallel.ordered_map(_path_unit, units, init=_path_init, initargs=(str(root), shared)):
        rows.append(row)
        for k, v in kc:
            g2[k] = max(g2[k], v)
        for k, v in fl:
            flags[k].append(v)

    # G4: reservations on never above off, row by row
    g4 = {"violations": [], "pass": True}
    index = {(r["family"], r["deg"], r["c_mm"], r["i_mm"], r["state"]): r for r in rows}
    for (fam, deg, cc, ii, st), r in index.items():
        if st != "on":
            continue
        off = index[(fam, deg, cc, ii, "off")]
        for name in PATHS:
            a_on, a_off = r["paths"][name].get("s_avail_mm"), off["paths"][name].get("s_avail_mm")
            if a_on is not None and a_off is not None and a_on > a_off:
                g4["violations"].append({"family": fam, "deg": deg, "c_mm": cc, "i_mm": ii, "path": name, "on_mm": a_on, "off_mm": a_off,
                                         "binding_off": (off["paths"][name].get("binding") or {}).get("id"), "r_c_on_mm": r["r_c_mm"], "r_c_off_mm": off["r_c_mm"]})
    g4["pass"] = not g4["violations"]
    g2["pass"] = bool(g2["radius_dev_max_mm"] <= KINEMATIC_TOL_MM and g2["s_dev_max_mm"] <= KINEMATIC_TOL_MM)

    return {
        "schema": "shoulder-fall-arc/1", "generated_by": "analysis/shoulder_fall_arc.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
        "frame": "thorax model body frame: x anterior, y left, z up, mm, origin at the model's CJC",
        "shell_t_mm": t, "cache": cache, "room_json_inputs": room_inputs,
        "inputs_file": INPUTS,
        "constants": {"rotation_step_deg": rot_step, "translation_step_mm": tr_step, "bisection_s_mm": bis, "axial_not_loaded_below": gf_min, "sample_mm": oracle.SAMPLE_MM,
                      "left_clearance_mm": LEFT_CLEARANCE_MM, "theta_flag_deg": THETA_FLAG_DEG},
        "addresses": {"R_B": address(R_B_ADDR), "sjc": address(SJC_ADDR), "m4_rows": address(M4_ADDR), "shoulder_plane": address(PLANE_ADDR),
                      "energy": {z: address(a) for z, a in ENERGY.items()}, "energy_by_family": dict(ENERGY_KEY), "shoulder_extension": f"snapshot#/{EXTENSION_KEY}"},
        "R_B_mm": R_B, "sjc_mm": [_r4(v) for v in sjc], "shoulder_plane_y_mm": plane_y,
        "energy_j": energies, "s_res_mm": {z: {str(int(k)): _r4(v) for k, v in s.items()} for z, s in s_res.items()},
        "s_res_d3_rounded_mm": {z: {str(int(k)): v for k, v in s.items()} for z, s in s_res_d3.items()},
        "directions": [{k: (([_r4(x) for x in v]) if k == "f" else v) for k, v in d.items() if k != "unit_residual"} for d in dirs],
        "reserved_items": sorted({it.id for it in module_set}),
        "gates": {"G1": g1, "G2": g2, "G4": g4, "G3": "synthetic: tests/test_shoulder_fall_arc.py (no cache)",
                  "G6": "tests/test_shoulder_fall_arc.py rebuilds and compares with this file"},
        "flags": flags,
        "element": element,
        "rows": rows,
    }


def shared_element(room: sr.Room, PR, PL, on: bool):
    """P-B's element: the largest capsule on the segment P_R to P_L inside the thorax with margin t (thorax alone, held by region), with what binds."""
    PR, PL = np.asarray(PR, float), np.asarray(PL, float)
    v = PL - PR
    L = float(np.linalg.norm(v))
    u, mid = v / L, 0.5 * (PR + PL)

    def cap(r):
        return sr.placed({"type": "capsule", "radius": r, "length": L}, mid, u)
    r = sr.bisect(lambda r: room.ok(cap(r), "T", on), sr.R_BRACKET_MM)
    return r, room.binding(cap(r + sr.BISECT_TOL_MM), "T", on)


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.str_):
        return str(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=_default) + "\n"


def plot(result: dict, root: Path) -> list:
    """One plot per zone (T3): s_avail against c, a panel per direction, a line per path and state at i = 0 (insets dotted), the s_res lines. [] without matplotlib."""
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    style = {("R", "off"): ("#257de0", "-"), ("R", "on"): ("#257de0", "--"), ("A-A", "off"): ("#f47230", "-"), ("A-A", "on"): ("#f47230", "--"),
             ("A-B", "off"): ("#2a9d55", "-"), ("A-B", "on"): ("#2a9d55", "--")}
    written = []
    for zone, fams in ZONE_FAMILIES.items():
        dirs = [d for d in result["directions"] if d["family"] in fams]
        if not dirs:
            continue
        n = len(dirs)
        cols = min(4, n)
        nr = math.ceil(n / cols)
        fig, axs = plt.subplots(nr, cols, figsize=(4.2 * cols, 3.6 * nr), squeeze=False, sharey=True)
        for ax, d in zip(axs.ravel(), dirs):
            for (path, st), (col, ls) in style.items():
                for ii, alpha in ((0.0, 1.0), (15.0, 0.55), (30.0, 0.3)):
                    pts = sorted((r["c_mm"], r["paths"][path]["s_avail_mm"]) for r in result["rows"] if r["family"] == d["family"] and r["deg"] == d["deg"]
                                 and r["state"] == st and r["i_mm"] == ii and "s_avail_mm" in r["paths"][path])
                    if pts:
                        ax.plot(*zip(*pts), color=col, ls=ls, alpha=alpha, marker="o", ms=3, label=f"{path} {st}" if ii == 0.0 else None)
            for kn, v in result["s_res_mm"][zone].items():
                ax.axhline(v, color="#999999", lw=0.8, ls=":")
                ax.text(15, v, f" {kn} kN", va="bottom", fontsize=7, color="#666666")
            ax.set_title(f"{d['family']} {d['param']} = {d['deg']:g}", fontsize=9)
            ax.set_xlabel("c (mm)")
            ax.grid(color="#eeeeee")
        for ax in axs.ravel()[n:]:
            ax.axis("off")
        axs[0][0].set_ylabel("s_avail (mm)")
        axs[0][0].legend(fontsize=7, frameon=False)
        fig.suptitle(f"{zone}: s_avail by path and state (i = 0 solid, i = 15 and 30 fainter)", fontsize=10)
        plt.tight_layout()
        out = Path(root) / PLOT.format(zone=zone)
        out.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(out, dpi=100)
        plt.close(fig)
        written.append(PLOT.format(zone=zone))
    return written


def main(argv) -> int:
    if argv:
        print("analysis/shoulder_fall_arc.py takes no arguments", file=sys.stderr)
        return 2
    result = build(ROOT)
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(result))
    print(f"wrote {OUT}")
    for p in plot(result, ROOT):
        print(f"wrote {p} (gitignored)")
    return 0


if __name__ == "__main__":
    from testkit import attest  # test economy brief 1, T12: the run attests what it wrote, for the rebuild test
    sys.exit(attest.cli(main, __file__))
