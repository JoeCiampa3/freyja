"""analysis/yaw_room.py (yaw concept brief, Group A): the humerus's coaxial room for a long, thin yaw actuator, shared with the elbow drive.

Frame. The upper arm field's frame (data/envelope/cache/upper_arm_R.npz: origin at the SJC, x anterior, y left, z up, mm; the elbow node on -z) for
the computation; reported points are also given in the CAD frame (CONVENTIONS section 3: x anterior, y proximal, z lateral), converted only through
registry.isb_to_segment. A station s is the ledger's distance below its field top; the CAD y is the ledger's joint station less s.

Coaxial (Joe, 2026-12-02): centred on axis 3, the humerus axis from the SJC to the elbow node (the field's z axis). The free-centre (Chebyshev) radius
is reported beside it; under the ledger's own region rule it is the ledger's cheb_r_t5_mm (G-A1).

The pinhole rule (brief decision 2; memo 75 finding 6). Inside the upper arm's slab a point is held when its skin distance is at least t. The region
label is used only within the two joint zones: bodies.ZONE_H_MM above the elbow plane, and the joint ball B (R_B, data/shoulder/room.json) at the SJC.

Keep-outs, per station, on the section raster of field.Section (0.5 mm, the ledger's), each as the distance from axis 3 to its nearest pixel less half a
pixel (the ledger's Chebyshev convention):
  skin     the pixels the pinhole rule does not hold (which side binds: the hw_ quadrant of the nearest one);
  M3       memo 65's keep-out for the upper arm body: the voxels of its inner set outside the elbow zone that the forearm's posed inner set holds at
           some flexion step, recomputed with analysis/elbow_flexion_clearance.py's own functions (Clipped, poses, _apply) over the clearance file's
           swept range and step, and checked against that file's summary by address (Joe, 2026-12-02); interpolated on the voxel grid at 0.49, as
           the region label;
  harness  a 6 mm bundle (data/shoulder/inputs/packaging.yaml) at the side that leaves the most coaxial room: outside the column, at the held pixel
           (skin and M3 both kept, in the section's piece that holds the axis) farthest from the axis with room for its radius, the column's outer
           radius then at most that distance less the bundle's diameter; or inside the column's bore, taking the bundle's diameter from the box,
           whichever leaves more;
  wall     the column, a tube inside the shell carrying adr-0008 D6(f)'s 30 kN: area at least F / sigma_y, wall the larger of that area's and
           min_wall at the tube's outer radius (wall()); the box is the bore. A tube whose radius cannot hold the area at any wall is flagged.
The yaw stage is a disc of radius R_B and stage_height directly below the ball, on axis 3: the baseline's room begins at its lower face; the room
without it begins at the ball's lower face. Both end at the elbow zone's upper face. part.arm.upper_member is reported, not subtracted.

A1 is the table at the ledger's 10 mm stations; A2 the longest coaxial box of each diameter on 1 mm stations (both range faces sampled), whole and in
the three zones split at the pinch station (inputs zones/pinch_station, memo 81's row 120 mm, and zones/pinch_half_width); A3 what the ledger shows there.

Input hashes are address-level (memo 73 finding 1): every value is read through INPUTS_DECL; the model and the polarity file, which the poses read, are
declared whole. The caches are recorded by sha256 and tied to the ledgers, to data/shoulder/room.json and to the clearance file.

No arguments. Writes data/shoulder/yaw_room.json (generated, tracked, banner keys, no timestamp).
"""
from __future__ import annotations

import hashlib
import json
import math
import sys
from pathlib import Path

import numpy as np
import yaml
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))

import elbow_flexion_clearance as efc  # noqa: E402
import shoulder_room as sr  # noqa: E402
from envelope import bodies, field, foreign, joint_poses, ledger, registry  # noqa: E402
from envelope.sheet import StopAndAsk  # noqa: E402
from thread.inputs import Inputs  # noqa: E402

OUT = "data/shoulder/yaw_room.json"
INPUTS = "data/shoulder/inputs/yaw_room.yaml"
ROOM = "data/shoulder/room.json"
ARM_INPUTS = "data/characterization/inputs/upper_arm.yaml"
CHAR = "data/characterization/upper_arm.json"
CLEARANCE = "data/characterization/upper_arm_flexion_clearance.json"
PACKAGING_INPUTS = "data/shoulder/inputs/packaging.yaml"
ARM_LEDGER = "data/envelope/upper_arm_R.yaml"
FORE_LEDGER = "data/envelope/forearm_R.yaml"
THORAX_LEDGER = "data/envelope/thorax.yaml"
ARM_SECTIONS = "data/envelope/upper_arm_R_sections.csv"
ARM_CAD = "data/envelope/components/cad/upper_arm_R.yaml"
ARM, FORE = efc.HOST, efc.OWNER


def section_stations(root=ROOT) -> list:
    """The arm ledger's rows, as its section table names them: every 10 mm from the top, and the distal plane at length_mm, which moves with k
    (293.4 at k 1.051120). Read from the ledger; it was typed here until memo 135."""
    length = float(yaml.safe_load((Path(root) / ARM_LEDGER).read_text(encoding="utf-8"))["length_mm"])
    return [f"{float(s):.1f}" for s in range(0, math.ceil(length), 10)] + [f"{round(length, 1):.1f}"]


SECTION_STATIONS = section_stations()
DIP_STATIONS = [100.0, 110.0, 120.0, 130.0, 140.0]                               # G-A2
SIDES = ("ant", "med", "post", "lat")                                            # hw_ directions at 0, 90, 180, 270 deg from +x towards +y (y left: medial)
VOXEL_MM = 2.0                                     # the cache's voxel (checked against the ledger's voxel_mm): G-A2's and G-A3's tolerance, the brief's
LEDGER_PRECISION_MM = 0.005                        # G-A1: the ledger prints radii to 0.01 mm, so a reproduction rounds to it
HALF_PIXEL = field.SECTION_MM / 2.0                # the ledger's Chebyshev convention: the distance to the nearest pixel not held, less half a pixel
FALL_CASE = "lc.fall-hand-arm"

INPUT_KEYS = ["stage_height", "column/yield_strength", "column/min_wall", "box/diameter_from", "box/diameter_to", "box/diameter_step",
              "box/lead_diameters", "box/station_step", "zones/pinch_half_width", "zones/pinch_station"]   # pinch_station: memo 96c
FORCE = f"{ARM_INPUTS}#/fall_contact_points/{FALL_CASE}/rating"
WRENCH = f"{CHAR}#/load_cases/fall/0"
INPUTS_DECL = Inputs(
    [f"{INPUTS}#/{k}/value" for k in INPUT_KEYS]
    + [f"{ARM_INPUTS}#/shell/value", f"{FORCE}/value", f"{FORCE}/unit", f"{PACKAGING_INPUTS}#/harness/value",
       f"{WRENCH}/case", f"{WRENCH}/wrenches/elbow/moment_nm/2", f"{WRENCH}/wrenches/elbow/moment_band_nm/low", f"{WRENCH}/wrenches/elbow/moment_band_nm/high",
       f"{ROOM}#/ball/R_B_mm", f"{ROOM}#/cache/{ARM}/sha256",
       f"{CLEARANCE}#/keep_out/{ARM}", f"{CLEARANCE}#/keep_out/zone_h_mm", f"{CLEARANCE}#/keep_out/shell_mm", f"{CLEARANCE}#/keep_out/swept_deg",
       f"{CLEARANCE}#/keep_out/step_deg", f"{CLEARANCE}#/provenance/cache/{ARM}/sha256", f"{CLEARANCE}#/provenance/cache/{FORE}/sha256",
       f"{ARM_LEDGER}#/stations/joint_station_mm", f"{ARM_LEDGER}#/stations/top_z_mm", f"{ARM_LEDGER}#/length_mm", f"{ARM_LEDGER}#/sheet_length_mm",
       f"{ARM_LEDGER}#/inputs_sha256_12", f"{ARM_LEDGER}#/joint_zone_volumes_l/zone_h_mm", f"{ARM_LEDGER}#/voxel_mm",
       f"{FORE_LEDGER}#/inputs_sha256_12", f"{FORE_LEDGER}#/joint_zone_volumes_l/zone_h_mm", f"{THORAX_LEDGER}#/axilla_mesh_mm",
       f"{ARM_CAD}#/components/0/id", f"{ARM_CAD}#/components/0/status", f"{ARM_CAD}#/components/0/primitive"]
    + [f"{ARM_SECTIONS}#/{k}/cheb_r_{ledger.INNER}_mm" for k in SECTION_STATIONS]
    + [f"{ARM_SECTIONS}#/{s:.1f}/{c}" for s in DIP_STATIONS for c in ("cheb_cx_mm", "cheb_cy_mm")],
    [efc.MODEL_FILE, efc.POLARITY_FILE])


def get(root, address):
    return INPUTS_DECL.get(root, address)


def inp(root, key):
    return get(root, f"{INPUTS}#/{key}/value")


def inputs_hash(root: Path = ROOT) -> str:
    return INPUTS_DECL.hash(root)


def _r(x, n=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return None
    return round(float(x), n) + 0.0


# ---- geometry helpers ---------------------------------------------------------------------------------------------------------------------

def side(angle_deg: float) -> str:
    """The hw_ quadrant of a direction in the section plane (degrees from +x towards +y), each +-45 degrees."""
    return SIDES[int(((float(angle_deg) + 45.0) % 360.0) // 90.0)]


def cad_y(station: float, joint_station: float) -> float:
    """A ledger station (distance below the field top) as the CAD frame's y (proximal), through the ledger's own joint station."""
    return float(joint_station) - float(station)


def to_cad(P) -> np.ndarray:
    """Points in the segment frame (x anterior, y left, z up) in the CAD frame (x anterior, y proximal, z lateral): the inverse of
    registry.isb_to_segment, built from it (its matrix's transpose), never a second copy of the rotation."""
    return np.atleast_2d(np.asarray(P, float)) @ registry.isb_to_segment(np.eye(3)).T


def wall(R: float, area_min: float, w_min: float):
    """(wall, which rule governs) for a tube of outer radius R: the wall whose annulus holds area_min, or w_min if larger. (None, "area") when R is too
    small to hold area_min at any wall."""
    a = area_min / math.pi
    if R * R <= a:
        return None, "area"
    wa = R - math.sqrt(R * R - a)
    return (wa, "area") if wa > w_min else (float(w_min), "floor")


def samples(a: float, b: float, step: float) -> list:
    """Stations from a to b: both faces and every multiple of step between them."""
    a, b = round(float(a), 6), round(float(b), 6)
    k0, k1 = math.floor(a / step) + 1, math.ceil(b / step) - 1
    mid = [round(k * step, 6) for k in range(k0, k1 + 1) if a < k * step < b]
    return [a] + mid + ([b] if b > a else [])


def longest_run(s, ok, within=None, containing=None):
    """(s_a, s_b) of the longest run of consecutive passing samples (first on a tie); `within` restricts the samples to [lo, hi]; `containing`
    keeps only runs spanning [lo, hi]. None when no run has positive length."""
    s = list(s)
    ok = list(ok)
    idx = [i for i in range(len(s)) if within is None or within[0] - 1e-9 <= s[i] <= within[1] + 1e-9]
    best, run = None, []
    for k, i in enumerate(idx + [None]):
        contiguous = i is not None and ok[i] and (not run or i == run[-1] + 1)
        if contiguous:
            run.append(i)
            continue
        if run:
            a, b = s[run[0]], s[run[-1]]
            if b > a and (containing is None or (a <= containing[0] + 1e-9 and b >= containing[1] - 1e-9)):
                if best is None or b - a > best[1] - best[0] + 1e-12:
                    best = (a, b)
        run = [i] if (i is not None and ok[i]) else []
    return best


def _box(run):
    return {"length_mm": 0.0, "s_mm": None} if run is None else {"length_mm": _r(run[1] - run[0], 3), "s_mm": [_r(run[0], 3), _r(run[1], 3)]}


def boxes(s, r_box, diameters, pinch) -> list:
    """For each diameter D: the longest coaxial box (r_box >= D/2 at every sample) overall and in the three zones about the pinch (station, half width):
    above (wholly above the zone), through (spanning it), below (wholly below it)."""
    p, w = pinch
    out = []
    for D in diameters:
        ok = [r is not None and r >= D / 2.0 - 1e-12 for r in r_box]
        out.append({"D_mm": float(D), "overall": _box(longest_run(s, ok)), "above": _box(longest_run(s, ok, within=(s[0], p - w))),
                    "through": _box(longest_run(s, ok, containing=(p - w, p + w))), "below": _box(longest_run(s, ok, within=(p + w, s[-1])))})
    return out


class Grid:
    """A boolean voxel set on a segment's grid, interpolated trilinearly at points and held at 0.49 (as field.Segment.in_region), cast once."""

    def __init__(self, seg: field.Segment, mask):
        self.o, self.h = np.asarray(seg.o, float), float(seg.h)
        self.f = np.asarray(mask, bool).astype(np.float32)

    def __call__(self, P) -> np.ndarray:
        g = np.clip((np.atleast_2d(P) - self.o) / self.h - 0.5, 0, np.array(self.f.shape) - 1)
        return ndimage.map_coordinates(self.f, g.T, order=1, mode="nearest") >= 0.49


# ---- the room -------------------------------------------------------------------------------------------------------------------------------

class Room:
    """The upper arm's coaxial room at a station: the field `seg` (origin at the SJC on its axis), shell t, the joint ball R_B, the elbow zone, the M3
    voxel set (or None), the harness diameter and the column's area and wall floor."""

    def __init__(self, seg: field.Segment, t, R_B, zone_h, m3=None, harness_d=6.0, area_min=125.0, w_min=1.5):
        self.seg, self.t, self.R_B, self.zone_h = seg, float(t), float(R_B), float(zone_h)
        self.harness_r = float(harness_d) / 2.0
        self.area_min, self.w_min = float(area_min), float(w_min)
        self.region = Grid(seg, seg.region)
        self.m3 = None if m3 is None else Grid(seg, m3)
        self._sec = {}

    def in_slab(self, z):
        return (z <= self.seg.z_top + 1e-9) & (z >= self.seg.z_top - self.seg.length - 1e-9)

    def in_zone(self, P):
        P = np.atleast_2d(P)
        return (P[:, 2] <= self.seg.z_top - self.seg.length + self.zone_h) | (np.linalg.norm(P, axis=1) <= self.R_B)

    def held(self, P, rule: str = "pinhole") -> np.ndarray:
        """The pinhole rule at points: sd >= t inside the slab, and the region label within the joint zones only. rule "ledger": sd >= t and the region
        label everywhere (field.Section.mask)."""
        P = np.atleast_2d(np.asarray(P, float))
        ok = self.seg.signed_distance(P) >= self.t
        if rule == "ledger":
            return ok & self.region(P)
        return ok & self.in_slab(P[:, 2]) & (~self.in_zone(P) | self.region(P))

    def ends(self, stage_h) -> dict:
        """The range's faces as stations: the field's origin is the SJC (z = 0), so the ball's lower face is z_top + R_B below the top."""
        ball = self.seg.z_top + self.R_B
        return {"ball_lower_face_s_mm": round(ball, 6), "stage_lower_face_s_mm": round(ball + float(stage_h), 6),
                "elbow_zone_upper_face_s_mm": round(self.seg.length - self.zone_h, 6)}

    def _section(self, s):
        if s not in self._sec:
            sec = self.seg.section(s)
            X, Y = np.meshgrid(sec.x, sec.y, indexing="ij")
            z = self.seg.z_top - s
            P = np.column_stack([X.ravel(), Y.ravel(), np.full(X.size, z)])
            m3 = self.m3(P).reshape(X.shape) if self.m3 is not None else np.zeros(X.shape, bool)
            self._sec = {s: (sec, X, Y, z, m3)}          # one station at a time: the A1 and A2 loops visit each once
        return self._sec[s]

    def mask(self, s, rule="pinhole"):
        sec, X, Y, z, m3 = self._section(s)
        if rule == "ledger":
            return sec.mask(self.t)
        slab = bool(self.in_slab(np.array([z]))[0])
        zone = (z <= self.seg.z_top - self.seg.length + self.zone_h) | (X * X + Y * Y + z * z <= self.R_B * self.R_B)
        return (sec.sd >= self.t) & slab & (~zone | sec.region)

    def station(self, s, rule: str = "pinhole") -> dict:
        s = float(s)
        sec, X, Y, z, m3 = self._section(s)
        held = self.mask(s, rule)
        R = np.hypot(X, Y)
        out = {"s_mm": s}
        # the free-centre radius (the ledger's Chebyshev on this rule's mask)
        if held.any():
            d = ndimage.distance_transform_edt(held, sampling=field.SECTION_MM)
            i, j = np.unravel_index(np.argmax(d), d.shape)
            out["r_free_mm"], out["free_centre_mm"] = float(d[i, j] - HALF_PIXEL), [float(sec.x[i]), float(sec.y[j])]
        else:
            out["r_free_mm"], out["free_centre_mm"] = 0.0, None
        # the coaxial skin radius and what binds it
        bad = ~held
        k = int(np.argmin(np.where(bad, R, np.inf)))
        bi, bj = np.unravel_index(k, R.shape)
        r_skin = max(float(R[bi, bj]) - HALF_PIXEL, 0.0)
        px = [float(sec.x[bi]), float(sec.y[bj]), z]
        kind = "skin" if sec.sd[bi, bj] < self.t else ("region" if not sec.region[bi, bj] else "slab")
        out.update({"r_skin_mm": r_skin, "skin_side": side(math.degrees(math.atan2(px[1], px[0]))), "skin_kind": kind, "skin_point_mm": px})
        # the M3 keep-out
        r_m3 = max(float(R[m3].min()) - HALF_PIXEL, 0.0) if m3.any() else math.inf
        out["r_m3_mm"] = r_m3
        # the harness: the held piece holding the axis, less M3; the farthest centre with room for its radius
        hm = held & ~m3
        lab, _ = ndimage.label(hm)
        ai, aj = np.unravel_index(int(np.argmin(R)), R.shape)
        piece = lab == lab[ai, aj] if lab[ai, aj] else np.zeros_like(hm)
        R_h, h_side = None, None
        if piece.any():
            dh = ndimage.distance_transform_edt(piece, sampling=field.SECTION_MM) - HALF_PIXEL
            valid = piece & (dh >= self.harness_r)
            if valid.any():
                kk = int(np.argmax(np.where(valid, R, -np.inf)))
                hi, hj = np.unravel_index(kk, R.shape)
                R_h = float(R[hi, hj]) - self.harness_r
                h_side = side(math.degrees(math.atan2(sec.y[hj], sec.x[hi])))
        out["harness_limit_mm"], out["harness_side"] = R_h, h_side
        # the column and the box
        R_out = min(r_skin, r_m3)
        opts = []
        if R_h is not None:
            Rp = min(R_out, R_h)
            w, g = wall(Rp, self.area_min, self.w_min)
            if w is not None:
                opts.append((Rp - w, "outside", Rp, w, g))
        w, g = wall(R_out, self.area_min, self.w_min)
        if w is not None:
            opts.append((R_out - w - 2.0 * self.harness_r, "inside", R_out, w, g))
        if opts:
            best = max(opts, key=lambda o: (o[0], o[1] == "outside"))
            box, place, Rt, w, g = best
            limits = {"skin": r_skin, "m3": r_m3} if place == "inside" else {"skin": r_skin, "m3": r_m3, "harness": R_h}
            binds = min(limits, key=lambda n: (limits[n], list(limits).index(n)))
            out.update({"tube_outer_mm": Rt, "wall_mm": w, "wall_rule": g, "r_box_mm": max(box, 0.0), "harness": place, "binds": binds, "column_ok": True})
        else:
            out.update({"tube_outer_mm": R_out, "wall_mm": None, "wall_rule": "area", "r_box_mm": 0.0, "harness": None, "binds": "column", "column_ok": False})
        return out


def bending_MPa(M_Nm: float, R: float, w: float) -> float:
    """The column tube's bending stress M R / I at outer radius R and wall w, I = pi/4 (R^4 - (R - w)^4); reported, not sized."""
    I = math.pi / 4.0 * (R ** 4 - (R - w) ** 4)
    return 1000.0 * M_Nm * R / I


# ---- M3 -------------------------------------------------------------------------------------------------------------------------------------

def m3_set(root, A: field.Segment, F: field.Segment, t: float, zone: float, swept, step) -> tuple:
    """memo 65's M3 for the upper arm body, as analysis/elbow_flexion_clearance.py builds it (its Clipped sets, its poses over its scan, its probe
    check), returned as the voxel mask on A's grid, with the summary of that mask and the clearance script's own keep_out() summary."""
    if float(swept[0]) != 0.0 or float(step) != efc.STEP_DEG:
        raise StopAndAsk(f"the clearance file's keep-out sweep {swept} at {step} deg is not the clearance script's own scan (from 0 at {efc.STEP_DEG} deg)")
    model = foreign.load_model(Path(root) / efc.MODEL_FILE)
    pol = foreign.load_polarity(Path(root) / efc.POLARITY_FILE)[0]
    _, scan = efc.angles(float(swept[1]))
    Ts = efc.poses(model, scan, polarity=pol)
    for a, T in zip(scan, Ts):
        if a > 0:
            joint_poses.check_probe_direction(model, efc.HOST_BODY, efc.OWNER_BODY, efc.HINGE, a, T)
    host, owner = efc.Clipped(A, t, zone, "distal"), efc.Clipped(F, t, zone, "proximal")
    sel = np.flatnonzero(host.S.ravel() >= 0.0)
    P = host.points[sel]
    hit = np.zeros(len(sel), bool)
    for T in Ts:
        hit |= owner.value(efc._apply(np.linalg.inv(T), P)) >= 0.0
    mask = np.zeros(A.sd.size, bool)
    mask[sel[hit]] = True
    mask = mask.reshape(A.sd.shape)
    Q = P[hit]
    v = host.h ** 3 / 1e6
    sd = A.sd.ravel()[sel][hit] - t
    ang = np.degrees(np.arctan2(Q[:, 1], Q[:, 0])) % 360.0
    sides = np.array(efc.SIDES)[(((ang + 45.0) % 360.0) // 90.0).astype(int)]
    st = A.z_top - Q[:, 2]
    mine = {"volume_l": round(float(len(Q) * v), 4), "deepest_mm": round(float(sd.max()), 2), "stations_mm": [round(float(st.min()), 1), round(float(st.max()), 1)],
            "sides_l": {s_: round(float((sides == s_).sum() * v), 4) for s_ in efc.SIDES}}
    theirs = efc.keep_out(host, owner, Ts)["host"]
    return mask, mine, theirs


# ---- A3 -------------------------------------------------------------------------------------------------------------------------------------

def mesh_z(A: field.Segment, P) -> list:
    """Heights in the mesh frame (z up, mm) of points in the arm field's frame, through the cache's own registration (efc.arm_frame)."""
    return [float(z) for z in efc.arm_frame(A.meta).inverse(np.atleast_2d(np.asarray(P, float)))[:, 2]]


def pinch(root, A: field.Segment, room: Room, s_p: float, joint_station: float, axilla: float) -> dict:
    """What the ledger's pinch is: its Chebyshev circle (the ledger's rule) and what bounds it, against the same station under the pinhole rule, the
    binding points' heights against the thorax ledger's axilla, and the region label there."""
    t = room.t
    sec = A.section(s_p)
    z = A.z_top - s_p
    m = sec.mask(t)
    d, ind = ndimage.distance_transform_edt(m, sampling=field.SECTION_MM, return_indices=True)
    i, j = np.unravel_index(np.argmax(d), d.shape)
    bi, bj = ind[0][i, j], ind[1][i, j]
    c = [float(sec.x[i]), float(sec.y[j]), z]
    b = [float(sec.x[bi]), float(sec.y[bj]), z]
    kind = "skin" if sec.sd[bi, bj] < t else ("region" if not sec.region[bi, bj] else "slab")
    # the unlabelled voxels among the eight around the binding point, and the size of the unlabelled piece each belongs to
    g = (np.asarray(b) - A.o) / A.h - 0.5
    lo = np.floor(g).astype(int)
    unl = (~A.region.astype(bool)) & (A.sd >= t)
    lab, _ = ndimage.label(unl, structure=np.ones((3, 3, 3)))
    sizes = np.bincount(lab.ravel())
    vox = []
    for di in (0, 1):
        for dj in (0, 1):
            for dk in (0, 1):
                ii, jj, kk = lo[0] + di, lo[1] + dj, lo[2] + dk
                if not A.region[ii, jj, kk]:
                    centre = A.o + A.h * (np.array([ii, jj, kk]) + 0.5)
                    nb = A.region[ii - 1:ii + 2, jj - 1:jj + 2, kk - 1:kk + 2]
                    vox.append({"centre_mm": [_r(x) for x in centre], "sd_mm": _r(A.sd[ii, jj, kk]), "piece_voxels": int(sizes[lab[ii, jj, kk]]) if lab[ii, jj, kk] else 0,
                                "labelled_neighbours_of_26": int(nb.sum())})
    pin = room.station(s_p)
    coax_point = pin["skin_point_mm"]
    axis_point = [0.0, 0.0, z]
    free_c = pin["free_centre_mm"] + [z] if pin["free_centre_mm"] else None
    hz = mesh_z(A, [b, coax_point, axis_point])
    return {
        "station_mm": s_p, "below_sjc_mm": _r(s_p - joint_station), "cad_y_mm": _r(cad_y(s_p, joint_station)),
        "ledger": {"cheb_r_t5_mm": _r(d[i, j] - HALF_PIXEL), "centre_mm": [_r(x) for x in c[:2]], "binding_point_mm": [_r(x) for x in b],
                   "binding_point_cad_mm": [_r(x) for x in to_cad([b])[0]], "binds": kind, "sd_at_binding_mm": _r(sec.sd[bi, bj]),
                   "side_from_centre": side(math.degrees(math.atan2(b[1] - c[1], b[0] - c[0]))),
                   "unlabelled_voxels_around_binding": vox, "binding_mesh_z_mm": _r(hz[0]), "binding_above_axilla_mm": _r(hz[0] - axilla)},
        "pinhole_rule": {"r_free_mm": _r(pin["r_free_mm"]), "free_centre_mm": [_r(x) for x in free_c[:2]] if free_c else None,
                         "r_coaxial_mm": _r(pin["r_skin_mm"]), "coaxial_binds": pin["skin_kind"], "coaxial_side": pin["skin_side"],
                         "coaxial_point_mm": [_r(x) for x in coax_point], "coaxial_point_cad_mm": [_r(x) for x in to_cad([coax_point])[0]],
                         "coaxial_point_region_label": bool(room.region(np.array([coax_point]))[0]),
                         "coaxial_point_mesh_z_mm": _r(hz[1]), "coaxial_point_above_axilla_mm": _r(hz[1] - axilla)},
        "axis_point_mesh_z_mm": _r(hz[2]), "axis_point_above_axilla_mm": _r(hz[2] - axilla), "axilla_mesh_mm": axilla,
    }


# ---- G-A2 -----------------------------------------------------------------------------------------------------------------------------------

def dip(root, A: field.Segment, room: Room) -> list:
    """G-A2: at stations 100 to 140, the largest 1 mm disc about the ledger's own centre (its cheb_cx, cheb_cy), by bisection on the oracle's samples
    (memo 75's dip check), held by the pinhole rule; and held by the region label everywhere, as memo 75's oracle read it."""
    out = []
    for s in DIP_STATIONS:
        k = f"{s:.1f}"
        cx, cy = float(get(root, f"{ARM_SECTIONS}#/{k}/cheb_cx_mm")), float(get(root, f"{ARM_SECTIONS}#/{k}/cheb_cy_mm"))
        r_led = float(get(root, f"{ARM_SECTIONS}#/{k}/cheb_r_{ledger.INNER}_mm"))
        c = np.array([cx, cy, A.z_top - s])

        def pts(r, c=c):
            return sr.placed(sr.disc(r), c, [0, 0, 1])
        r_pin = sr.bisect(lambda r: bool(room.held(pts(r)).all()), sr.R_BRACKET_MM)
        r_reg = sr.bisect(lambda r: bool((room.region(pts(r)) & (A.signed_distance(pts(r)) >= room.t)).all()), sr.R_BRACKET_MM)
        out.append({"station_mm": s, "centre_mm": [cx, cy], "ledger_mm": r_led, "pinhole_disc_mm": _r(r_pin), "region_held_disc_mm": _r(r_reg),
                    "difference_mm": _r(r_pin - r_led), "pass": bool(abs(r_pin - r_led) <= VOXEL_MM)})
    return out


# ---- build ----------------------------------------------------------------------------------------------------------------------------------

LOADED = ("t", "R_B", "stage_h", "harness_d", "F_kN", "sigma", "w_min", "area_min", "M", "band", "jst", "length", "zone", "axilla", "s_p", "half_w",
          "cache", "A", "Fo", "mine", "theirs", "ref", "room", "ends")


def load(root: Path = ROOT) -> dict:
    """Every value the build reads, the caches tied to their ledgers and files, M3 recomputed and the Room: what build() and
    analysis/yaw_elbow_room.py share."""
    root = Path(root)
    t = float(get(root, f"{ARM_INPUTS}#/shell/value"))
    R_B = float(get(root, f"{ROOM}#/ball/R_B_mm"))
    stage_h = float(inp(root, "stage_height"))
    harness_d = float(get(root, f"{PACKAGING_INPUTS}#/harness/value"))
    if get(root, f"{FORCE}/unit") != "kN":
        raise StopAndAsk(f"{FORCE}/unit is not kN")
    F_kN = float(get(root, f"{FORCE}/value"))
    sigma = float(inp(root, "column/yield_strength"))
    w_min = float(inp(root, "column/min_wall"))
    area_min = 1000.0 * F_kN / sigma
    if get(root, f"{WRENCH}/case") != FALL_CASE:
        raise StopAndAsk(f"{WRENCH} is not {FALL_CASE}")
    M = abs(float(get(root, f"{WRENCH}/wrenches/elbow/moment_nm/2")))
    band = [float(get(root, f"{WRENCH}/wrenches/elbow/moment_band_nm/low")), float(get(root, f"{WRENCH}/wrenches/elbow/moment_band_nm/high"))]
    jst = float(get(root, f"{ARM_LEDGER}#/stations/joint_station_mm"))
    length = float(get(root, f"{ARM_LEDGER}#/length_mm"))
    zone = float(get(root, f"{ARM_LEDGER}#/joint_zone_volumes_l/zone_h_mm"))
    axilla = float(get(root, f"{THORAX_LEDGER}#/axilla_mesh_mm"))
    s_p = float(inp(root, "zones/pinch_station"))      # authored since memo 96c: the ledger's pinch list held memo 81's pinhole, which the rebuilt envelope lost
    if f"{s_p:.1f}" not in SECTION_STATIONS:
        raise StopAndAsk(f"the pinch station {s_p} mm is not a ledger row")
    half_w = float(inp(root, "zones/pinch_half_width"))
    if zone != bodies.ZONE_H_MM or zone != float(get(root, f"{FORE_LEDGER}#/joint_zone_volumes_l/zone_h_mm")) or zone != float(get(root, f"{CLEARANCE}#/keep_out/zone_h_mm")):
        raise StopAndAsk(f"the elbow zone differs between bodies.ZONE_H_MM ({bodies.ZONE_H_MM}), the ledgers and the clearance file")
    if float(get(root, f"{CLEARANCE}#/keep_out/shell_mm")) != t:
        raise StopAndAsk("the clearance file's M3 shell is not the upper arm's t")
    if float(get(root, f"{ARM_LEDGER}#/voxel_mm")) != VOXEL_MM:
        raise StopAndAsk("the arm ledger's voxel is not 2 mm")
    if f"{round(length, 1):.1f}" != SECTION_STATIONS[-1]:
        raise StopAndAsk(f"the ledger's distal row is {round(length, 1):.1f}, not {SECTION_STATIONS[-1]}")

    # the caches, tied to the ledgers, room.json and the clearance file
    led = {ARM: get(root, f"{ARM_LEDGER}#/inputs_sha256_12"), FORE: get(root, f"{FORE_LEDGER}#/inputs_sha256_12")}
    segs, cache = {}, {}
    for n in (ARM, FORE):
        p = root / "data" / "envelope" / "cache" / f"{n}.npz"
        cache[n] = {"path": f"data/envelope/cache/{n}.npz", "sha256": hashlib.sha256(p.read_bytes()).hexdigest()}
        if cache[n]["sha256"] != get(root, f"{CLEARANCE}#/provenance/cache/{n}/sha256"):
            raise StopAndAsk(f"the {n} cache is not the one {CLEARANCE} was built from")
        segs[n] = field.Segment.load(p).equivalent(t)
        if segs[n].meta.get("inputs_sha256_12") != led[n]:
            raise StopAndAsk(f"{n}: the cache's inputs {segs[n].meta.get('inputs_sha256_12')} are not the ledger's {led[n]}")
    if cache[ARM]["sha256"] != get(root, f"{ROOM}#/cache/{ARM}/sha256"):
        raise StopAndAsk(f"the {ARM} cache is not the one {ROOM} was built from")
    A, Fo = segs[ARM], segs[FORE]
    if abs(A.z_top - jst) > 1e-9 or abs(float(get(root, f"{ARM_LEDGER}#/stations/top_z_mm")) - jst) > 1e-9 or abs(A.length - length) > LEDGER_PRECISION_MM:
        raise StopAndAsk("the arm field's top is not at the ledger's joint station, or its length is not the ledger's: the SJC is not the field's origin")

    # M3
    swept, step = get(root, f"{CLEARANCE}#/keep_out/swept_deg"), get(root, f"{CLEARANCE}#/keep_out/step_deg")
    m3, mine, theirs = m3_set(root, A, Fo, t, zone, swept, step)
    ref = get(root, f"{CLEARANCE}#/keep_out/{ARM}")
    room = Room(A, t, R_B, zone, m3=m3, harness_d=harness_d, area_min=area_min, w_min=w_min)
    ends = room.ends(stage_h)
    loc = locals()
    return {k: loc[k] for k in LOADED}


def build(root: Path = ROOT) -> dict:
    root = Path(root)
    c = load(root)
    (t, R_B, stage_h, harness_d, F_kN, sigma, w_min, area_min, M, band, jst, length, zone, axilla, s_p, half_w,
     cache, A, Fo, mine, theirs, ref, room, ends) = (c[k] for k in LOADED)

    # G-A1: the free-centre radius under the ledger's rule at every ledger row
    g1 = []
    for k in SECTION_STATIONS:
        s = float(k) if k != SECTION_STATIONS[-1] else length
        r = room.station(s, rule="ledger")["r_free_mm"]
        r_led = float(get(root, f"{ARM_SECTIONS}#/{k}/cheb_r_{ledger.INNER}_mm"))
        g1.append({"key": k, "station_mm": _r(s, 4), "ledger_mm": r_led, "measured_mm": _r(r, 4), "pass": bool(abs(r - r_led) <= LEDGER_PRECISION_MM)})

    # A1 at the ledger's stations, and the 1 mm profile for A2
    s0, s0b, s1 = ends["ball_lower_face_s_mm"], ends["stage_lower_face_s_mm"], ends["elbow_zone_upper_face_s_mm"]
    step_mm = float(inp(root, "box/station_step"))
    s_np = samples(s0, s1, step_mm)
    s_bl = samples(s0b, s1, step_mm)
    prof = {}
    for s in sorted(set(s_np) | set(s_bl)):
        prof[s] = room.station(s)
    a1 = []
    for k in SECTION_STATIONS[:-1]:
        s = float(k)
        if not (s0 <= s <= s1):
            continue
        r_led_rule = room.station(s, rule="ledger")["r_skin_mm"]
        st = room.station(s)
        row = {"station_mm": s, "cad_y_mm": _r(cad_y(s, jst)), "below_sjc_mm": _r(s - jst), "in_baseline": bool(s >= s0b),
               "ledger_cheb_r_t5_mm": float(get(root, f"{ARM_SECTIONS}#/{k}/cheb_r_{ledger.INNER}_mm")), "r_skin_ledger_rule_mm": _r(r_led_rule),
               "r_free_mm": _r(st["r_free_mm"]), "free_centre_mm": [_r(x) for x in st["free_centre_mm"]] if st["free_centre_mm"] else None,
               "r_skin_mm": _r(st["r_skin_mm"]), "skin_side": st["skin_side"], "skin_kind": st["skin_kind"], "r_m3_mm": _r(st["r_m3_mm"]),
               "harness_limit_mm": _r(st["harness_limit_mm"]), "harness_side": st["harness_side"], "harness": st["harness"],
               "tube_outer_mm": _r(st["tube_outer_mm"]), "wall_mm": _r(st["wall_mm"], 3), "wall_rule": st["wall_rule"], "r_box_mm": _r(st["r_box_mm"]),
               "binds": st["binds"], "column_ok": st["column_ok"]}
        if st["wall_mm"] is not None:
            row["bending_MPa"] = {"at_moment": _r(bending_MPa(M, st["tube_outer_mm"], st["wall_mm"]), 1),
                                  "band": [_r(bending_MPa(x, st["tube_outer_mm"], st["wall_mm"]), 1) for x in band]}
        a1.append(row)

    # A2
    D = list(np.arange(float(inp(root, "box/diameter_from")), float(inp(root, "box/diameter_to")) + 1e-9, float(inp(root, "box/diameter_step"))))
    pz = (s_p, half_w)

    def decorate(bx):
        for b in bx:
            for zname in ("overall", "above", "through", "below"):
                z_ = b[zname]
                if z_["s_mm"]:
                    z_["cad_y_mm"] = [_r(cad_y(x, jst), 3) for x in z_["s_mm"]]
                    z_["below_sjc_mm"] = [_r(x - jst, 3) for x in z_["s_mm"]]
        return bx
    a2 = {"baseline": decorate(boxes(s_bl, [prof[s]["r_box_mm"] for s in s_bl], D, pz)),
          "without_proxy": decorate(boxes(s_np, [prof[s]["r_box_mm"] for s in s_np], D, pz))}
    lead = [float(x) for x in inp(root, "box/lead_diameters")]
    a2["lead"] = {case: [b for b in a2[case] if b["D_mm"] in lead] for case in ("baseline", "without_proxy")}

    # the column across the baseline range
    worst = max((p for s, p in prof.items() if s >= s0b and p["wall_mm"] is not None), key=lambda p: bending_MPa(M, p["tube_outer_mm"], p["wall_mm"]))
    column = {"force_kN": F_kN, "yield_strength_MPa": sigma, "area_min_mm2": _r(area_min, 3), "min_wall_mm": w_min,
              "cannot_carry_area_s_mm": [s for s, p in prof.items() if not p["column_ok"]],
              "wall_area_governs_s_mm": [s for s, p in prof.items() if p["wall_rule"] == "area" and p["column_ok"]],
              "bending_worst_baseline": {"s_mm": worst["s_mm"], "tube_outer_mm": _r(worst["tube_outer_mm"]), "wall_mm": _r(worst["wall_mm"], 3),
                                         "MPa_at_moment": _r(bending_MPa(M, worst["tube_outer_mm"], worst["wall_mm"]), 1),
                                         "MPa_band": [_r(bending_MPa(x, worst["tube_outer_mm"], worst["wall_mm"]), 1) for x in band]},
              "note": "the moment across the elbow stop (memo 74) on the tube's section at each station, reported, not sized; sigma_y is source_needed"}

    member_prim = get(root, f"{ARM_CAD}#/components/0/primitive")
    out = {
        "schema": "yaw-room/1", "generated_by": "analysis/yaw_room.py", "inputs": f"sha256:{inputs_hash(root)}", "arguments": {},
        "frame": "the upper arm field's frame (upper_arm_R: origin at the SJC, x anterior, y left, z up, mm; axis 3 is its z axis); stations are the ledger's, "
                 "distances below its top; cad_y_mm is the CAD frame's y (proximal, the SJC at 0) = joint station - station; CAD points via registry.isb_to_segment",
        "inputs_file": INPUTS,
        "rules": {
            "coaxial": "centred on axis 3, the SJC to the elbow node (Joe, 2026-12-02); the free-centre radius is reported beside it",
            "pinhole": "held: sd >= t inside the slab; the region label only within the elbow zone (zone_h above the elbow plane) and the joint ball (R_B about the SJC)",
            "raster": "field.Section's 0.5 mm raster; a radius is the distance to the nearest pixel not held, less half a pixel (the ledger's Chebyshev convention)",
            "m3": "memo 65's M3 for the upper arm body, recomputed with analysis/elbow_flexion_clearance.py's functions over the clearance file's sweep and checked against its summary (Joe, 2026-12-02)",
            "harness": "outside the column at the farthest held pixel of the axis's piece (skin and M3 kept) with room for its radius, or inside the bore; whichever leaves the larger box",
            "wall": "the column tube's outer radius is the least of the skin's, M3's and the harness's limits; its wall the larger of the area's (F / sigma_y) and min_wall; the box is its bore",
            "member": "part.arm.upper_member is reported, not subtracted"},
        "values": {"shell_t_mm": t, "R_B_mm": R_B, "stage_height_mm": stage_h, "harness_d_mm": harness_d, "column_force_kN": F_kN, "yield_strength_MPa": sigma,
                   "area_min_mm2": area_min, "min_wall_mm": w_min, "moment_at_stop_Nm": M, "moment_band_Nm": band, "joint_station_mm": jst, "length_mm": length,
                   "zone_h_mm": zone, "axilla_mesh_mm": axilla, "pinch_station_mm": s_p, "pinch_half_width_mm": half_w, "station_step_mm": step_mm},
        "ends": {**ends, **{k.replace("_s_mm", "_cad_y_mm"): _r(cad_y(v, jst), 3) for k, v in ends.items()},
                 "room_begins": {"s_mm": ends["stage_lower_face_s_mm"], "below_sjc_mm": _r(ends["stage_lower_face_s_mm"] - jst, 3),
                                 "note": "the yaw actuator's room (baseline) begins at the yaw stage proxy's lower face"}},
        "gates": {"G-A1": {"rows": g1, "pass": all(r["pass"] for r in g1), "tolerance_mm": LEDGER_PRECISION_MM,
                           "measure": "the free-centre radius on the ledger's own mask (sd >= t and the region label), as field.Section.chebyshev"},
                  "G-A2": {"rows": dip(root, A, room), "tolerance_mm": VOXEL_MM},
                  "M3": {"address": ref, "recomputed": mine, "clearance_keep_out": theirs, "pass": bool(mine == ref == theirs)}},
        "a1": {"rows": a1},
        "profile": {"s_mm": list(prof), "r_box_mm": [_r(p["r_box_mm"]) for p in prof.values()], "r_skin_mm": [_r(p["r_skin_mm"]) for p in prof.values()],
                    "r_m3_mm": [_r(p["r_m3_mm"]) for p in prof.values()], "r_free_mm": [_r(p["r_free_mm"]) for p in prof.values()],
                    "binds": [p["binds"] for p in prof.values()], "skin_side": [p["skin_side"] for p in prof.values()]},
        "a2": a2,
        "a3": pinch(root, A, room, s_p, jst, axilla),
        "column": column,
        "member": {"id": get(root, f"{ARM_CAD}#/components/0/id"), "status": get(root, f"{ARM_CAD}#/components/0/status"), "primitive": member_prim,
                   "note": "the CAD placeholder on axis 3 from the SJC to the elbow; every coaxial box overlaps it; reported, not subtracted (the brief)"},
        "cache": cache,
    }
    out["gates"]["G-A2"]["pass"] = all(r["pass"] for r in out["gates"]["G-A2"]["rows"])
    return out


def _default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return o.tolist()
    raise TypeError(type(o))


def render(result: dict) -> str:
    return json.dumps(result, indent=1, sort_keys=True, default=_default) + "\n"


def main(argv) -> int:
    if argv:
        print("analysis/yaw_room.py takes no arguments", file=sys.stderr)
        return 2
    result = build(ROOT)
    with open(ROOT / OUT, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(render(result))
    print(f"wrote {OUT}")
    return 0


if __name__ == "__main__":
    from testkit import attest  # test economy brief 1, T12: the run attests what it wrote, for the rebuild test
    sys.exit(attest.cli(main, __file__))
