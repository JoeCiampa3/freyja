"""dg-006 twist mechanisms (ticket section C, scorer m3): score every twist option on one script, for joint families D_keyed, B and K.

Entry point: python twist.py [--out DIR]  ->  package/data/twist.json and package/data/twist_tables.md (deterministic: sorted keys,
rounded floats, no timestamps).

Inputs, read at run time (never written): package/data/levels.json (geometry, level frames, canal, facets, spinous tips, passages),
package/data/column.json (per family: design preload and levers; D's disc set; `torsion_nm_per_rad` if the column worker has added it),
package/data/targets.json (ranges, loads), package/data/reversal.json (walking twist peaks), data/skeleton/spine_column.json (spinous
tip skin depths). Every constant of this script is in C below with a source id (package/sources/*.md) or a [design] tag. A value read
from column.json that is absent falls back to C and the fallback is recorded in the output (`inputs_used`).

MODEL (first order; every assumption listed)
 1. Levels T9/10..L5/S1 are torsion springs in series between the pelvis and the block: every level carries the same torque. Level
    stiffness k_i = k_joint_i + k_cable_i. k_cable_i = sum_j T_j r_j^2 / g_i (a taut cable of tension T at radius r from the column axis
    crossing a free length g between tube mouths; round 1 C9). k_joint: D_keyed G J / t of the holed elliptical disc (G = E0 / 3 [design,
    incompressible]); B 0 (the spherical pivot twists freely; its ring is taken as not keyed in twist [design], a keyed ring is bracketed
    with k = 2/3 of the ring's tilt stiffness, thin-ring J = 2 I); K 0 (point contact). B's pivot friction mu N r_ball is a stick torque.
 2. Each level twists until its facet stop: twist_i = min(T / k_i, stop_i). Facet gap at the facet patch radius = r_facet x stop (round 1
    C12 convention: hypot of the facet centroid's ap and ml).
 3. Designed free cable lengths: g_i chosen so that every driven level reaches its in-vivo stop at one common torque T*, the least T* with
    every g_i inside [GAP_MIN, GAP_MAX_i]. At T* the distribution equals the in-vivo one at every partial drive (shares are proportional).
    Sensitivity: preload x0.5 and x2 changes k_cable, not k_joint; shares are recomputed at half range.
 4. Kinematics (Cardan, slider, sheaf): rigid vertebrae, each level rotates about its disc centre (fixed pivot, D and B) by a rotation
    vector flex (-ml) + right side bend (+ap) + twist (+n) in its own frame; S1 is held. Full range per level from targets.json
    (fe_total x flexion share, extension the rest, side bend each way) and the in-vivo twist (Fujimori 2012 / Fujii 2007).
 5. Cardan: shaft ends fixed in the block (axis = block canal, T8/9 to T9/10 canal points) and in the end vertebra (its canal axis);
    joint centres at the first and last driven level's canal point; middle shaft telescopes (slider). Joint angle = angle between
    neighbouring shaft axes. Transmission computed exactly (cross arms perpendicular to both yokes), middle-shaft yokes in phase, input
    yoke along the block's ml axis [design].
 6. Not modelled: dynamics, tube-mouth friction on the twist torque except where stated, coupled bend from twist (Fujii's coupled LB),
    the disc's twist-bend interaction, facet compliance.
"""
from __future__ import annotations

import argparse
import json
import math
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parents[1]
DATA = PKG / "data"
REPO = PKG.parents[2]

# ============================================================================================================== constants (one block)
C = {
    # in-vivo twist each way per level
    "vivo_twist_deg": {"T9/10": 2.7, "T10/11": 2.6, "T11/12": 1.3, "T12/L1": 0.5,          # Fujimori 2012, anatomy-dynamics.md S8
                       "L1/2": 1.3, "L2/3": 1.4, "L3/4": 1.7, "L4/5": 1.7, "L5/S1": 1.6},    # Fujii 2007, anatomy-dynamics.md S9
    "vivo_t12l1_alt_deg": 1.2,                    # Fujii 2007 T12/L1 (S9); Fujimori's 0.5 is used (ticket C)
    "human_thorax_pelvis_each_way_deg": {"S12_1p4_m_s": 7.65, "S12_1p41_self": 7.2, "S13_1p06": 3.0},  # S12 15.3 / 14.4 p-p, S13 6.0 ROM, /2 derived
    "twist_torque_nm": 16.9,                      # record 0049 (targets.json loads.twist_nm)
    # cables
    "back_ml_mm": 9.0,                            # [design] round 1 candidates.py BACK_ML
    "front_ml_mm": 9.0,                           # [design] front tendons taken at the same ml as the back pair (no round 1 value)
    "gap_default_mm": 12.0,                       # [design] round 1 GAP_TENDON (targets r2.free_cable_mm)
    "gap_min_mm": 6.0,                            # [design] round 1 GAP_MIN
    "gap_max_tube_each_side_mm": 5.0,             # [design] GAP_MAX_i = mean adjacent pitch - 2 x this (tube kept in each vertebra)
    "cable_k_per_cable_n_per_mm": 1738.214,       # fallback: column.json constants.group_stiffness side (one 4 mm 7x19 over 343 mm)
    "fallback_preload_n": {"back": 1000.0, "front": 1500.0, "side": 600.0},   # dispatch's rounded sizing; used only if column.json lacks it
    # discs and pivots
    "disc_hole_mm": 14.0,                         # targets r2.sheaf_hole_mm [design]
    "disc_g_over_e0": 1.0 / 3.0,                  # [design] incompressible elastomer
    "pivot_mu": 0.08,                             # targets r2.pivot.mu [placeholder until sourced]; hardware.md S2 PTFE 0.03-0.15
    "pivot_r_ball_mm": 9.0,                       # targets r2.pivot.r_ball_mm [placeholder]
    "ring_keyed_factor": 2.0 / 3.0,               # [design] thin ring: k_twist = (G/E0) 2 I / t = 2/3 k_tilt (free-slip E = E0)
    # facets
    "closed_facet_clearance_mm": 0.1,             # [design] fit clearance of a closed facet pair (printed)
    "round1_facet_clearance_deg": 1.0,            # round 1 C23 (lower levels' clearance, not driven)
    # Cardan joints (hardware.md section 2)
    "joints": {
        "Ruland US10": {"od_mm": 15.7, "length_mm": 57.2, "bore_mm": 8.0, "rated_nm": 15.3, "peak_nm": 76.3, "max_angle_deg": 45.0,
                        "src": "hardware.md S32/S33", "rating_basis": "angle and speed basis not stated"},
        "Ruland US14": {"od_mm": 22.1, "length_mm": 76.2, "bore_mm": 12.0, "rated_nm": 28.2, "peak_nm": 142.4, "max_angle_deg": 45.0,
                        "src": "hardware.md S34", "rating_basis": "angle and speed basis not stated"},
        "HPC JCS02/SS": {"od_mm": 16.0, "length_mm": 58.0, "bore_mm": 8.0, "rated_nm": 8.6, "peak_nm": None, "max_angle_deg": None,
                         "src": "hardware.md S35", "rating_basis": "at 10 deg, 100 rpm (lowest listed speed)"},
    },
    "hpc_angle_factor": [[5.0, 1.25], [10.0, 1.0], [20.0, 0.75], [30.0, 0.45], [40.0, 0.30]],   # hardware.md S35
    "backlash_single_arcmin": [28.0, 45.0],       # hardware.md S35, HPC column unmapped to size
    "joint_radial_clearance_mm": 1.0,             # [design] joint OD to canal wall, each side
    "middle_shaft_od_mm": 8.0,                    # [design] = the US10 / JCS02 bore
    "slider_min_mm": 10.0,                        # [design] shortest spline engagement between joint bodies
    # thrust stack (single joint, D_keyed): hardware.md section 3
    "axk2542": {"d_mm": 25.0, "D_mm": 42.0, "cage_mm": 2.0, "ca_n": 14800.0, "c0a_n": 58000.0, "src": "hardware.md S43"},
    "as_washer_mm": 1.0,                          # recalled, unsourced (hardware.md section 3: AS2542 thickness unsourced)
    "flange_plate_mm": 3.0,                       # [design] printed or steel flange between the two thrust rows
    "retaining_ring_mm": 1.2,                     # hardware.md S47 (DIN 471, 20 mm row t 1.2)
    "radial_guide_mm": 0.0,                       # [design] the thrust pair centres itself on a spigot; no separate radial bearing
    # spiral tendons
    "helix_r_mm": 25.0,                           # [design] the lead's hand estimate
    "capstan_mu": 0.1,                            # targets friction.design_liner_mu [design]
    "lead_estimate": {"quarter_n_mm_per_n": 3.7, "quarter_kn": 4.6, "full_kn": 1.3, "full_loss": 0.47, "length_mm": 265.0},
    # flexible shafts (twist-hardware.md)
    "flex_shafts": {
        "HPC FDS9": {"core_mm": 9.52, "min_bend_r_mm": 200.0, "torque_nm_range": [13.0, 28.0], "defl_deg_per_0p1nm_m": [0.30, 0.63],
                     "src": "twist-hardware.md FS1"},
        "HPC FDS13": {"core_mm": 12.70, "min_bend_r_mm": 250.0, "torque_nm_range": [23.0, 56.0], "defl_deg_per_0p1nm_m": [0.11, 0.20],
                      "src": "twist-hardware.md FS2"},
        "McMaster 5/8 in": {"core_mm": 15.9, "min_bend_r_mm": 305.0, "torque_nm_range": [17.9, 26.6], "defl_deg_per_0p1nm_m": None,
                            "src": "twist-hardware.md FS4"},
    },
    "flex_casing_extra_mm": 4.0,                  # [design] casing wall over the core, diameter
    # base yaw
    "base_yaw_bearing": "McMaster 2010N12 face-mount crossed-roller 20 x 70 x 12, 8.2 kN (hardware.md S45); moment rating unsourced",
}
ORDER = ["T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
MOVING = ORDER[2:]
JUNCTION3 = ["T9/10", "T10/11", "T11/12"]
JUNCTION4 = JUNCTION3 + ["T12/L1"]
FAMILY_VARIANT = {"D_keyed": ["D matched, free-slip faces, least squash", "D matched, bonded-formula faces, least squash"],
                  "B": ["B matched"], "K": ["K crown (round 1 K2b, insert 2 mm forward)"]}
INPUTS_USED = {}


def rad(d):
    return d * math.pi / 180.0


def deg(r_):
    return r_ * 180.0 / math.pi


def rnd(x, n=3):
    if isinstance(x, dict):
        return {str(k): rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, (float, np.floating)):
        v = round(float(x), n)
        return 0.0 if v == 0 else v
    if isinstance(x, np.integer):
        return int(x)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def load(p):
    return json.loads(Path(p).read_text(encoding="utf-8"))


# ================================================================================================================ geometry and data

class Geo:
    """Level frames and points from levels.json (global mm)."""

    def __init__(self, levels_path=DATA / "levels.json"):
        lj = load(levels_path)
        self.raw = {lv["level"]: lv for lv in lj["levels"]}
        self.vert = {v["vertebra"]: v for v in lj["vertebrae"]}
        self.sacrum = lj["column"].get("sacrum", {})
        cp = {q["level"]: q for q in lj["column"]["chord_path"]["levels"]}
        self.c, self.N, self.AP, self.ML, self.Q = {}, {}, {}, {}, {}
        for name in ORDER:
            q = cp[name]
            n = np.array(q["n"], float); n /= np.linalg.norm(n)
            ap = np.array(q["ap"], float); ap -= n * (ap @ n); ap /= np.linalg.norm(ap)
            self.c[name], self.N[name], self.AP[name], self.ML[name] = np.array(q["disc_centre_mm"], float), n, ap, np.cross(ap, n)
            self.Q[name] = np.array(q["canal_centre_mm"], float)
        self.pitch = {n_: self.raw[n_].get("pitch_below_mm") for n_ in ORDER}

    def local_to_global(self, name, loc):
        """loc = [ap, n, ml] in the level frame."""
        return self.c[name] + loc[0] * self.AP[name] + loc[1] * self.N[name] + loc[2] * self.ML[name]

    def facet_r(self, name):
        f = self.raw[name]["local"]["facets"]
        pts = [f[s]["patch_centroid_local"] for s in ("left", "right")]
        return sum(math.hypot(p[0], p[2]) for p in pts) / 2

    def tip_lever(self, name):
        t = self.raw[name]["local"]["spinous"]["tip_local"]["upper"]
        return math.hypot(t[0], t[2])

    def disc_t(self, name):
        return self.raw[name]["disc"]["thickness_mm"]["mean"]

    def mean_pitch(self, name):
        i = ORDER.index(name)
        vals = [self.pitch[ORDER[i - 1]] if i > 0 else None, self.pitch[name]]
        vals = [v for v in vals if v]
        return sum(vals) / len(vals)


def ranges(tg):
    """Full range per level, deg: flex, ext, side each way (targets.json, as column.py / spinelib.levels)."""
    out = {}
    for n_ in MOVING:
        fe = tg["ranges"]["fe_total"][n_]
        share = tg["flexion_share_of_fe"]["lumbar"].get(n_, tg["flexion_share_of_fe"]["junction"])
        out[n_] = {"flex": fe * share, "ext": fe * (1 - share), "side": tg["ranges"]["lb_each_way"][n_],
                   "twist": C["vivo_twist_deg"][n_]}
    return out


def rodrigues(v):
    th = np.linalg.norm(v)
    if th < 1e-15:
        return np.eye(3)
    k = v / th
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K


def pose(geo, angles):
    """angles: {level: (flex, right side, twist) rad}. Returns transforms V[k] (R, t) of the vertebra ABOVE MOVING[k], and V[len] = sacrum."""
    nlev = len(MOVING)
    V = [None] * (nlev + 1)
    V[nlev] = (np.eye(3), np.zeros(3))
    for k in range(nlev - 1, -1, -1):
        name = MOVING[k]
        R, t = V[k + 1]
        f, s, w = angles.get(name, (0.0, 0.0, 0.0))
        c = R @ geo.c[name] + t
        vec = R @ (-f * geo.ML[name] + s * geo.AP[name] + w * geo.N[name])
        Qr = rodrigues(vec)
        V[k] = (Qr @ R, Qr @ (t - c) + c)
    return V


def vidx(name_level, side):
    """Index into V of the vertebra above ('up') or below ('down') a moving level; T7/8, T8/9 belong to the block (index 0)."""
    if name_level not in MOVING:
        return 0
    k = MOVING.index(name_level)
    return k if side == "up" else k + 1


def apply(V, i, p):
    R, t = V[i]
    return R @ p + t


def full_pose(rg, levels, fwd=0.0, side=0.0, twist=0.0):
    """fwd: +1 full forward, -1 full back; side: +1 full right; twist: +1 full in-vivo each way. Only the listed levels move."""
    out = {}
    for n_ in levels:
        f = rad(rg[n_]["flex"]) * fwd if fwd >= 0 else rad(rg[n_]["ext"]) * fwd
        out[n_] = (f, rad(rg[n_]["side"]) * side, rad(rg[n_]["twist"]) * twist)
    return out


# ================================================================================================================== inputs per family

def family_inputs(col, geo, tg):
    fams = {}
    vars_ = col.get("variants", {}) if col else {}
    for fam, names in FAMILY_VARIANT.items():
        vname = next((n_ for n_ in names if n_ in vars_), None)
        v = vars_.get(vname, {}) if vname else {}
        pre = (v.get("design") or {}).get("preload")
        lev = v.get("levers")
        used = {"variant": vname}
        if not pre:
            pre = C["fallback_preload_n"]; used["preload"] = "fallback C.fallback_preload_n"
        if not lev:
            lev = {"back": [35.0] * 9, "front": [21.0] * 9, "side": [22.0] * 9}; used["levers"] = "fallback [design] uniform"
        kjoint, ring_keyed = [0.0] * 9, None
        if fam == "D_keyed":
            dc = v.get("disc_checks") or []
            kjoint = []
            src = []
            for i, n_ in enumerate(MOVING):
                row = next((d for d in dc if d.get("level") == n_), None)
                if row and row.get("torsion_nm_per_rad") is not None:
                    kjoint.append(1000.0 * row["torsion_nm_per_rad"]); src.append("column.json torsion_nm_per_rad")
                    continue
                d = geo.raw[n_]["disc"]
                hard = row["hardness"] if row else "95A"
                scale = row["footprint_scale"] if row else 1.0
                t = row["t_mm"] if row else d["thickness_mm"]["mean"]
                a = (min(d["half_depth_ant_mm"], d["half_depth_post_mm"]) - 1.0) * scale
                b = (d["width_mm"] / 2 - 1.0) * scale
                r_ = C["disc_hole_mm"] / 2
                J = math.pi * a ** 3 * b ** 3 / (a * a + b * b) - math.pi * r_ ** 4 / 2
                e0 = tg["elastomer"]["cast_pu"][hard]["e0_mpa"]
                kjoint.append(e0 * C["disc_g_over_e0"] * J / t)
                src.append(f"computed G J / t ({hard}, scale {scale}, t {t})" + ("" if row else " [fallback disc]"))
            used["k_joint"] = src
        if fam == "B":
            ring = v.get("ring") or {}
            if ring.get("k_forward") and ring.get("k_side"):
                ring_keyed = [C["ring_keyed_factor"] * (a + b) / 2 for a, b in zip(ring["k_forward"], ring["k_side"])]
            used["ring"] = "column.json ring k_forward, k_side" if ring_keyed else "absent"
        rows = (v.get("design") or {}).get("unloaded_rows") or []
        n_stand = sum(pre.values()) + pre.get("side", 0.0)   # back pair + front pair + two sides
        k_cable = (col.get("constants", {}).get("group_stiffness_n_per_mm", {}).get("side") if col else None) or C["cable_k_per_cable_n_per_mm"]
        fams[fam] = {"preload": pre, "levers": lev, "k_joint": kjoint, "ring_keyed": ring_keyed, "squeeze_n": n_stand,
                     "k_per_cable_n_per_mm": k_cable, "used": used}
        INPUTS_USED[fam] = used
    return fams


def cable_S(fam, i, scale=1.0):
    """sum T r^2 at level i, N mm^2 (six tendons: back pair, front pair, one each side)."""
    p, lev = fam["preload"], fam["levers"]
    b, f, s = lev["back"][i], lev["front"][i], lev["side"][i]
    S = p["back"] * (b * b + C["back_ml_mm"] ** 2) + p["front"] * (f * f + C["front_ml_mm"] ** 2) + 2 * p["side"] * s * s
    return S * scale


def friction_nm(fam_name, fam):
    if fam_name != "B":
        return 0.0
    return C["pivot_mu"] * fam["squeeze_n"] * C["pivot_r_ball_mm"] / 1000.0


# ================================================================================================================ series distribution

def series_twist(k, stops, total):
    """Series springs k (N mm/rad) with stops (rad): twist each so the sum is total (rad). Returns (twists, torque N mm)."""
    k, stops = np.asarray(k, float), np.asarray(stops, float)
    if total >= stops.sum() - 1e-15:
        return stops.copy(), float(np.max(k * stops))
    lo, hi = 0.0, float(np.max(k * stops))
    for _ in range(200):
        T = (lo + hi) / 2
        s = np.minimum(T / k, stops).sum()
        lo, hi = (T, hi) if s < total else (lo, T)
    T = (lo + hi) / 2
    return np.minimum(T / k, stops), T


def design_gaps(fam_name, fam, geo, levels, targets_deg):
    """Free cable lengths giving proportional shares at one torque T* (least T* inside the gap window). N mm, mm, rad."""
    idx = [MOVING.index(n_) for n_ in levels]
    th = np.array([rad(targets_deg[n_]) for n_ in levels])
    S = np.array([cable_S(fam, i) for i in idx])
    kj = np.array([fam["k_joint"][i] for i in idx])
    gmax = np.array([geo.mean_pitch(n_) - 2 * C["gap_max_tube_each_side_mm"] for n_ in levels])
    gmin = C["gap_min_mm"]
    t_lo = np.max(th * (kj + S / gmax))
    t_hi = np.min(th * (kj + S / gmin))
    feasible = bool(t_lo <= t_hi)
    Tstar = t_lo
    gaps = S / (Tstar / th - kj)
    gaps = np.clip(gaps, gmin, gmax)
    k = kj + S / gaps
    return {"levels": levels, "gaps_mm": gaps, "gap_max_mm": gmax, "k_nmm_per_rad": k, "torque_star_nmm": float(np.max(k * th)),
            "feasible_in_window": feasible, "torque_window_nmm": [float(t_lo), float(t_hi)], "kj": kj, "S": S, "theta": th}


def share_error(k, stops, frac=0.5):
    tw, T = series_twist(k, stops, frac * float(np.sum(stops)))
    want = np.asarray(stops) * frac
    rel = (tw - want) / np.where(want > 0, want, 1)
    return tw, float(np.max(np.abs(rel))), T


def distributed_block(fam_name, fam, geo, levels, targets_deg):
    d = design_gaps(fam_name, fam, geo, levels, targets_deg)
    th = d["theta"]
    out = {"levels": levels, "free_cable_mm": d["gaps_mm"].tolist(), "gap_max_mm": d["gap_max_mm"].tolist(),
           "gaps_inside_window": d["feasible_in_window"],
           "facet_gap_mm": [geo.facet_r(n_) * t for n_, t in zip(levels, th)],
           "facet_r_mm": [geo.facet_r(n_) for n_ in levels],
           "k_level_nm_per_deg": (d["k_nmm_per_rad"] / 1000 * math.pi / 180).tolist(),
           "k_joint_share": (d["kj"] / d["k_nmm_per_rad"]).tolist(),
           "torque_to_full_twist_nm": d["torque_star_nmm"] / 1000}
    fr = friction_nm(fam_name, fam)
    out["pivot_friction_nm_per_level"] = fr
    out["drive_torque_full_twist_plus_load_nm"] = out["torque_to_full_twist_nm"] + fr + C["twist_torque_nm"]
    # pivot friction (B): each level sticks within +/- friction / k of its elastic position, so with the drive's total held the
    # distribution is uncertain by that band; reversing the drive needs a torque change of 2 x friction before any level moves
    out["friction_band_per_level_deg"] = [deg(fr * 1000 / k) for k in d["k_nmm_per_rad"]]
    out["friction_band_over_level_range"] = [deg(fr * 1000 / k) / deg(t) for k, t in zip(d["k_nmm_per_rad"], th)]
    out["torque_dead_band_at_reversal_nm"] = 2 * fr
    sens = {}
    for sc in (0.5, 2.0):
        k = d["kj"] + d["S"] * sc / d["gaps_mm"]
        tw, err, T = share_error(k, th)
        sens[f"preload_x{sc:g}"] = {"half_range_twist_deg": [deg(x) for x in tw], "largest_share_error": err,
                                     "torque_to_full_twist_nm": float(np.max(k * th)) / 1000}
    out["sensitivity"] = sens
    # round 1's uniform 12 mm gaps, for comparison
    k12 = d["kj"] + d["S"] / C["gap_default_mm"]
    tw, err, T = share_error(k12, th)
    out["uniform_12mm"] = {"half_range_twist_deg": [deg(x) for x in tw], "largest_share_error": err,
                           "torque_to_full_twist_nm": float(np.max(k12 * th)) / 1000}
    if fam_name == "B" and fam.get("ring_keyed"):
        kk = np.array([fam["ring_keyed"][MOVING.index(n_)] for n_ in levels]) + d["S"] / d["gaps_mm"]
        tw, err, T = share_error(kk, th)
        out["ring_keyed_bracket"] = {"torque_to_full_twist_nm": float(np.max(kk * th)) / 1000, "largest_share_error_half_range": err}
    return out


# ======================================================================================================================== metrics

def likeness(geo, skin, twist_by_level, base_joint_deg=0.0):
    vivo = C["vivo_twist_deg"]
    err = [twist_by_level.get(n_, 0.0) - vivo[n_] for n_ in MOVING]
    # every joint that twists is in the error vector: the nine levels against in vivo, and an added base joint
    # (under the sacral plate; no such joint in vivo) against 0
    vec = {n_: e for n_, e in zip(MOVING, err)}
    if base_joint_deg:
        vec["base joint"] = base_joint_deg - 0.0
    largest_level = max(MOVING, key=lambda n_: twist_by_level.get(n_, 0.0))
    largest = twist_by_level.get(largest_level, 0.0)
    steps = {n_: rad(twist_by_level.get(n_, 0.0)) * geo.tip_lever(n_) for n_ in MOVING}
    vsteps = {n_: rad(vivo[n_]) * geo.tip_lever(n_) for n_ in MOVING}
    out = {"per_level_deg": {n_: twist_by_level.get(n_, 0.0) for n_ in MOVING},
           "error_vector_convention": ("one entry per joint that twists: the nine levels T9/10..L5/S1 (driven twist minus in vivo) plus, "
                                       "when the option adds one, the base joint under the sacral plate (driven twist minus 0, its in-vivo value); "
                                       "rms_error_deg and max_error_deg are over this vector (review 2 finding 1); the *_levels_only_deg keys "
                                       "are the round-2 nine-level numbers"),
           "error_vector_deg": vec,
           "rms_error_deg": math.sqrt(sum(e * e for e in vec.values()) / len(vec)), "max_error_deg": max(abs(e) for e in vec.values()),
           "rms_error_levels_only_deg": math.sqrt(sum(e * e for e in err) / len(err)), "max_error_levels_only_deg": max(abs(e) for e in err),
           "total_driven_deg": sum(twist_by_level.values()) + base_joint_deg,
           "largest_level": largest_level, "largest_level_deg": largest, "largest_ratio_to_vivo": largest / vivo[largest_level],
           "rib10_deg": twist_by_level.get("T9/10", 0.0), "rib10_vivo_deg": vivo["T9/10"],
           "step_mm": steps, "step_vivo_mm": vsteps}
    worst = max(MOVING, key=lambda n_: steps[n_])
    out["largest_step"] = {"level": worst, "mm": steps[worst], "vivo_mm": vsteps[worst], "ratio": steps[worst] / vsteps[worst],
                           "tip_skin_depth_mm": skin.get(worst.split("/")[0])}
    if base_joint_deg:
        lever = geo.tip_lever("L5/S1")
        out["base_joint_deg"] = base_joint_deg
        out["base_joint_ratio_to_l5s1_vivo"] = base_joint_deg / vivo["L5/S1"]
        out["base_step_mm"] = rad(base_joint_deg) * lever
        out["largest_step"] = {"level": "sacral plate / pelvis (base joint)", "mm": rad(base_joint_deg) * lever,
                               "vivo_mm": vsteps["L5/S1"], "ratio": base_joint_deg / vivo["L5/S1"], "tip_skin_depth_mm": skin.get("L5")}
        out["largest_ratio_to_vivo"] = base_joint_deg / vivo["L5/S1"]
        out["largest_level"], out["largest_level_deg"] = "base joint", base_joint_deg
    return out


def walking(total_each_way, rev):
    modes = rev.get("modes", {})
    p95 = [m["peak_angle_deg"]["twist_lsj"]["p95"] for m in modes.values()] or [12.68, 13.87]
    med = [m["peak_angle_deg"]["twist_lsj"]["median"] for m in modes.values()] or [7.49, 8.01]
    hum = C["human_thorax_pelvis_each_way_deg"]
    return {"driven_each_way_deg": total_each_way, "gait_p95_deg": [min(p95), max(p95)], "gait_median_deg": [min(med), max(med)],
            "gap_to_p95_deg": [min(p95) - total_each_way, max(p95) - total_each_way],
            "covers_median": total_each_way >= max(med), "covers_p95": total_each_way >= max(p95),
            "human_thorax_pelvis_each_way_deg": hum}


# ========================================================================================================================= Cardan

def cardan_angle_between(u, v):
    c = float(np.clip(np.dot(u, v) / np.linalg.norm(u) / np.linalg.norm(v), -1, 1))
    return deg(math.acos(c))


def hpc_factor(angle_deg):
    tab = C["hpc_angle_factor"]
    if angle_deg <= tab[0][0]:
        return tab[0][1]
    for (a0, f0), (a1, f1) in zip(tab, tab[1:]):
        if angle_deg <= a1:
            return f0 + (f1 - f0) * (angle_deg - a0) / (a1 - a0)
    return tab[-1][1]


def chain_transmission(axes, yoke0, phis):
    """Exact Cardan chain: axes = shaft axis unit vectors in order (input, intermediates..., output); in-phase intermediate yokes.
    Returns the output yoke direction for each input angle phi (rad) about axes[0], starting from yoke0 (perpendicular to axes[0])."""
    out = []
    a0 = axes[0]
    for ph in phis:
        u = rodrigues(a0 * ph) @ yoke0
        for b in axes[1:]:
            w = np.cross(u, b); w /= np.linalg.norm(w)
            # the cross's second arm w is perpendicular to the input arm and to the next shaft; in phase, the next joint's input fork
            # on the same shaft holds its pin along the same direction w
            u = w
        out.append(u)
    return out


def angle_in_plane(v, axis, ref):
    ref = ref - axis * (ref @ axis); ref /= np.linalg.norm(ref)
    y = np.cross(axis, ref)
    v = v - axis * (v @ axis)
    return math.atan2(v @ y, v @ ref)


def cardan_shaft(geo, rg, driven, end_vert_level_pair, joint_levels, poses):
    """Two (or more) Cardan joints along the canal. joint_levels: levels whose canal point holds a joint centre (attached to the vertebra
    below for the last, above for the first; intermediates to the vertebra below). end axis: canal axis of the end vertebra."""
    top_axis_pts = (geo.Q["T8/9"], geo.Q["T9/10"])
    bot_a, bot_b = end_vert_level_pair
    end_v = vidx(bot_a, "down")
    res = {}
    neutral = None
    for label, ang in poses:
        V = pose(geo, ang)
        a_top = apply(V, 0, top_axis_pts[1]) - apply(V, 0, top_axis_pts[0]); a_top /= np.linalg.norm(a_top)
        a_bot = apply(V, end_v, geo.Q[bot_b]) - apply(V, end_v, geo.Q[bot_a]); a_bot /= np.linalg.norm(a_bot)
        J = []
        for j, n_ in enumerate(joint_levels):
            vi = vidx(n_, "up") if j == 0 else vidx(n_, "down")
            J.append(apply(V, vi, geo.Q[n_]))
        segs = [J[i + 1] - J[i] for i in range(len(J) - 1)]
        axes = [a_top] + [s / np.linalg.norm(s) for s in segs] + [a_bot]
        angles = [cardan_angle_between(axes[i], axes[i + 1]) for i in range(len(axes) - 1)]
        lengths = [float(np.linalg.norm(s)) for s in segs]
        # clearance: intermediate vertebrae's canal guide points (mid-vertebra) to each segment line
        dev = []
        for si in range(len(segs)):
            la, lb_ = joint_levels[si], joint_levels[si + 1]
            ia, ib = MOVING.index(la), MOVING.index(lb_)
            for k in range(ia, ib):
                m = (geo.Q[MOVING[k]] + geo.Q[MOVING[k + 1]]) / 2
                p = apply(V, k + 1, m)
                d = p - J[si]
                s_ = segs[si] / np.linalg.norm(segs[si])
                dev.append(float(np.linalg.norm(d - s_ * (d @ s_))))
        # transmission: input yoke along the block's ml
        R0 = V[0][0]
        y0 = R0 @ geo.ML["T9/10"]; y0 -= a_top * (y0 @ a_top); y0 /= np.linalg.norm(y0)
        phis = np.linspace(-rad(sum(rg[n_]["twist"] for n_ in driven)), rad(sum(rg[n_]["twist"] for n_ in driven)), 41)
        outs = chain_transmission(axes, y0, phis)
        Rb = V[end_v][0]
        ref = Rb @ geo.ML[bot_a]
        psi = np.array([angle_in_plane(o, a_bot, ref) for o in outs])
        rec = {"joint_angles_deg": angles, "segment_lengths_mm": lengths, "canal_deviation_mm": dev, "psi": psi, "phis": phis}
        if neutral is None:
            neutral = rec
        res[label] = rec
    n0 = neutral
    i0 = len(n0["phis"]) // 2
    out = {}
    for label, rec in res.items():
        out[label] = {"joint_angles_deg": rec["joint_angles_deg"], "slider_change_mm": [a - b for a, b in zip(rec["segment_lengths_mm"], n0["segment_lengths_mm"])],
                      "segment_lengths_mm": rec["segment_lengths_mm"], "canal_deviation_mm": rec["canal_deviation_mm"],
                      **transmission_errors(label, rec, n0)}
    return out


def wrap(x):
    return (np.asarray(x) + math.pi) % (2 * math.pi) - math.pi


def transmission_errors(label, rec, n0):
    """Bend-induced twist (output change at zero input against neutral) and the nonlinearity over the input range. Poses that include
    the vertebral twist are skipped: there the end vertebra's own twist is the commanded output, not an error."""
    if "twist" in label:
        return {"bend_induced_twist_deg": None, "transmission_error_over_range_deg": None}
    i0 = len(n0["phis"]) // 2
    err = wrap((rec["psi"] - n0["psi"][i0]) - rec["phis"])
    return {"bend_induced_twist_deg": deg(float(err[i0])),
            "transmission_error_over_range_deg": deg(float(np.max(np.abs(wrap(err - err[i0])))))}


def cardan_poses(rg, levels, with_twist=True):
    out = [("neutral", {})]
    for fl, fv in (("forward", 1.0), ("back", -1.0)):
        out.append((f"full {fl}", full_pose(rg, levels, fwd=fv)))
    out.append(("full side", full_pose(rg, levels, side=1.0)))
    for fl, fv in (("forward", 1.0), ("back", -1.0)):
        out.append((f"full {fl} + side", full_pose(rg, levels, fwd=fv, side=1.0)))
        if with_twist:
            out.append((f"full {fl} + side + twist", full_pose(rg, levels, fwd=fv, side=1.0, twist=1.0)))
    return out


def canal_fit(geo, joint, levels_touched, verts_touched):
    need = joint["od_mm"] + 2 * C["joint_radial_clearance_mm"]
    rows = []
    for v in verts_touched:
        cp = geo.vert[v].get("canal_projected") or {}
        cs = geo.vert[v].get("canal") or {}
        insc = cp.get("inscribed_diameter_mm") or cs.get("inscribed_diameter_mm")
        open_ = max(0.0, need - insc)
        front = cp.get("front_ap_mm")
        lam = cp.get("lamina_back_ap_at_tendon_ml_mm")
        centre = cp.get("inscribed_centre_ap_mm", cp.get("centre_ap_mm"))
        back_edge = centre - insc / 2 if centre is not None else None
        lamina_wall = (back_edge - lam) if (lam is not None and back_edge is not None) else None
        body_wall_to_sheaf = (abs(front) - C["disc_hole_mm"] / 2) if front is not None else None
        rows.append({"vertebra": v, "canal_projected_inscribed_mm": insc, "needed_mm": need, "opening_mm": open_,
                     "body_wall_canal_to_14mm_centre_bore_mm": body_wall_to_sheaf,
                     "body_wall_after_opening_mm": (body_wall_to_sheaf - open_ / 2) if body_wall_to_sheaf is not None else None,
                     "lamina_mm": lamina_wall, "lamina_after_opening_mm": (lamina_wall - open_ / 2) if lamina_wall is not None else None})
    return rows


def verts_between(levels):
    """Vertebrae whose canal a shaft from the first to the last level runs through (including the block T9 and the end vertebra)."""
    names = ["T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]
    i_last = MOVING.index(levels[-1])
    return names[: i_last + 2]


def cardan_option(geo, rg, driven, end_pair, joint_levels):
    poses = cardan_poses(rg, driven)
    kin = cardan_shaft(geo, rg, driven, end_pair, joint_levels, poses)
    worst_angle = max(max(v["joint_angles_deg"]) for v in kin.values())
    worst_pose = max(kin, key=lambda k: max(kin[k]["joint_angles_deg"]))
    rng = sum(rg[n_]["twist"] for n_ in driven)
    joints = {}
    span = kin["neutral"]["segment_lengths_mm"]
    for jn, j in C["joints"].items():
        fac = hpc_factor(worst_angle)
        rated_at = j["rated_nm"] * fac
        fit = canal_fit(geo, j, driven, verts_between(driven))
        joints[jn] = {"od_mm": j["od_mm"], "length_mm": j["length_mm"], "rated_nm": j["rated_nm"], "rating_basis": j["rating_basis"],
                      "hpc_factor_at_angle": fac, "rated_at_angle_nm": rated_at, "rated_over_16p9": rated_at / C["twist_torque_nm"],
                      "peak_nm": j["peak_nm"], "src": j["src"],
                      "spacing_needed_mm": (len(joint_levels) - 1) * 0 + j["length_mm"] + C["slider_min_mm"],
                      "spacing_available_mm": span, "fits_length": all(s >= j["length_mm"] + C["slider_min_mm"] for s in span),
                      "canal": fit, "largest_opening_mm": max(r_["opening_mm"] for r_ in fit)}
    nj = len(joint_levels)
    bl = [nj * a / 60.0 for a in C["backlash_single_arcmin"]]
    slider = [min(min(v["slider_change_mm"]) for v in kin.values()), max(max(v["slider_change_mm"]) for v in kin.values())]
    return {"driven_levels": driven, "joint_levels": joint_levels, "end_vertebra_axis": end_pair, "kinematics": kin,
            "largest_joint_angle_deg": worst_angle, "largest_angle_pose": worst_pose, "joints": joints,
            "backlash_total_deg": bl, "backlash_pct_of_each_way_range": [100 * b / rng for b in bl],
            "backlash_pct_of_full_range": [100 * b / (2 * rng) for b in bl], "range_each_way_deg": rng,
            "slider_travel_mm": slider, "slider_stroke_mm": slider[1] - slider[0],
            "largest_canal_deviation_mm": max(max(v["canal_deviation_mm"] or [0.0]) for v in kin.values()),
            "largest_transmission_error_deg": max(v["transmission_error_over_range_deg"] for v in kin.values() if v["transmission_error_over_range_deg"] is not None),
            "largest_bend_induced_twist_deg": max(abs(v["bend_induced_twist_deg"]) for v in kin.values() if v["bend_induced_twist_deg"] is not None)}


def chain_joint_levels(geo, length_mm):
    """Greedy: joints at canal points from T9/10 downward, each at least joint length + slider from the last; last joint at L5/S1."""
    sel = ["T9/10"]
    for n_ in MOVING[1:]:
        if np.linalg.norm(geo.Q[n_] - geo.Q[sel[-1]]) >= length_mm + C["slider_min_mm"]:
            sel.append(n_)
    if sel[-1] != "L5/S1":
        if np.linalg.norm(geo.Q["L5/S1"] - geo.Q[sel[-1]]) >= length_mm + C["slider_min_mm"]:
            sel.append("L5/S1")
        else:
            sel[-1] = "L5/S1"
    return sel


def sacral_axis_point(geo):
    lo = geo.raw["L5/S1"]["canal_level"]["lower"]["section"]["centre_local"]
    return geo.local_to_global("L5/S1", lo)


# ====================================================================================================================== single joint

def single_joint(geo, rg, fam_name, fam, level, total_deg, col):
    i = MOVING.index(level)
    t = geo.disc_t(level)
    pitch = geo.pitch[level] or geo.pitch[MOVING[i - 1]]
    lower_v = ["T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5", "S1"][i]
    body_h = geo.vert.get(lower_v, {}).get("body_height_mm")
    sec = (geo.vert.get(lower_v, {}).get("body_section") or {}).get("upper_endplate") or {}
    depth, width = sec.get("depth_mm"), sec.get("width_mm")
    th = rad(total_deg)
    out = {"level": level, "twist_deg": total_deg, "disc_space_mm": t, "pitch_mm": pitch, "body_height_below_mm": body_h,
           "endplate_depth_mm": depth, "endplate_width_mm": width, "facet_gap_mm": geo.facet_r(level) * th,
           "facet_r_mm": geo.facet_r(level)}
    if fam_name == "D_keyed":
        ax = C["axk2542"]
        one_row = ax["cage_mm"] + 2 * C["as_washer_mm"]
        stack = 2 * one_row + C["flange_plate_mm"] + C["retaining_ring_mm"] + C["radial_guide_mm"]
        # moment across the thrust ring: no lift-off while M / N < ring kern (thin ring r / 2)
        r_mean = (ax["d_mm"] + ax["D_mm"]) / 4
        gm = (col.get("constants", {}) if col else {}).get("governing_moment_nm") or [57.69] * 9
        sm = (col.get("constants", {}) if col else {}).get("standing_moment_nm") or [1.9] * 9
        N = fam["squeeze_n"]
        out.update({"bearing": "2 x INA AXK2542 + 4 x AS2542 around a flange, DIN 471 ring (hardware.md S43, S47; AS thickness unsourced)",
                    "stack_height_mm": stack, "stack_over_body_height": stack / body_h if body_h else None,
                    "bearing_od_mm": ax["D_mm"], "plan_fit_depth_short_mm": ax["D_mm"] - depth if depth else None,
                    "plan_fit_width_short_mm": ax["D_mm"] - width if width else None,
                    "fits_plan": bool(depth and width and ax["D_mm"] <= min(depth, width)),
                    "ring_kern_mm": r_mean / 2, "eccentricity_standing_mm": sm[i] * 1000 / N,
                    "eccentricity_governing_mm": gm[i] * 1000 / N,
                    "single_row_lifts_at_governing": gm[i] * 1000 / N > r_mean / 2,
                    "moment_carried_by": "the opposed second thrust row clamped by the ring (a preloaded pair); the disc above carries the bend",
                    "c0a_over_squeeze": ax["c0a_n"] / N})
    else:
        out.update({"bearing": "the level's own spherical pivot (B) or crown (K): no added bearing; the joint is an opened facet gap plus a drive",
                    "stack_height_mm": 0.0, "fits_plan": True,
                    "pivot_friction_nm": friction_nm(fam_name, fam)})
    # tendons passing the level
    lev, p = fam["levers"], fam["preload"]
    tend = []
    kc = fam["k_per_cable_n_per_mm"]
    for nm, r_, T in (("back", math.hypot(lev["back"][i], C["back_ml_mm"]), p["back"] / 2),
                      ("front", math.hypot(lev["front"][i], C["front_ml_mm"]), p["front"] / 2),
                      ("side", lev["side"][i], p["side"])):
        for g in (C["gap_default_mm"], geo.mean_pitch(level) - 2 * C["gap_max_tube_each_side_mm"]):
            off = r_ * th
            dl = math.hypot(g, off) - g
            tend.append({"tendon": nm, "radius_mm": r_, "free_mm": g, "lateral_offset_mm": off, "kink_deg": deg(math.atan2(off, g)),
                         "length_change_mm": dl, "added_tension_n": kc * dl, "tension_n": T})
    out["tendons"] = tend
    out["sheaf_on_axis"] = {"twist_deg": total_deg, "twist_per_mm_over_disc_deg": total_deg / t, "lateral_offset_mm": 0.0}
    canal_r = abs(geo.raw[level]["canal_level"]["centre_local"][0])
    out["sheaf_in_canal"] = {"radius_mm": canal_r, "lateral_offset_mm": canal_r * th}
    k_c = cable_S(fam, i) / C["gap_default_mm"]
    out["cable_torque_at_full_twist_nm"] = k_c * th / 1000
    out["drive_torque_nm"] = k_c * th / 1000 + C["twist_torque_nm"] + friction_nm(fam_name, fam)   # the bearing frees the disc in twist
    return out


# ============================================================================================================================ spiral

def helix(r, H, turns):
    dphi = 2 * math.pi * turns
    alpha = math.atan2(r * dphi, H)
    return {"r_mm": r, "length_mm": H, "turns": turns, "helix_angle_deg": deg(alpha), "torque_per_n_nmm": r * math.sin(alpha),
            "wrap_rad": math.sin(alpha) * dphi, "wrap_rad_lead_rule": dphi,
            "loss_at_mu": 1 - math.exp(-C["capstan_mu"] * math.sin(alpha) * dphi),
            "loss_lead_rule": 1 - math.exp(-C["capstan_mu"] * dphi)}


def spiral_option(geo, rg, levels, turns, fam, extra_torque_nm, H=None):
    if H is None:
        idx = [MOVING.index(n_) for n_ in levels]
        H = sum(float(np.linalg.norm(geo.c[MOVING[k]] - geo.c[MOVING[k + 1]])) for k in idx[:-1]) \
            + (geo.pitch["T8/9"] or 27.0) / 2 + (geo.pitch[levels[-1]] or 35.0) / 2
    r = C["helix_r_mm"]
    h = helix(r, H, turns)
    need = C["twist_torque_nm"] + extra_torque_nm
    h["tension_for_load_n"] = C["twist_torque_nm"] * 1000 / h["torque_per_n_nmm"]
    h["tension_for_load_plus_elastic_n"] = need * 1000 / h["torque_per_n_nmm"]
    h["added_squeeze_n"] = h["tension_for_load_plus_elastic_n"] * math.cos(rad(h["helix_angle_deg"]))
    # crossing points and bend coupling (pair mirrored about the sagittal plane; A on the left sweeping front to back)
    n = len(levels)
    dphi = 2 * math.pi * turns
    phi0 = math.pi / 2 - dphi / 2 if turns < 1 else 0.0
    pts, dA, dB = [], {}, {}
    for j, n_ in enumerate(levels):
        ph = phi0 + dphi * (j + 0.5) / n
        ap, ml = r * math.cos(ph), r * math.sin(ph)
        vert = geo.raw[n_]
        canal = vert["canal_level"]["centre_local"]
        canal_r = (vert["canal_level"]["lower"]["section"]["inscribed_diameter_mm"]) / 2
        in_canal = math.hypot(ap - canal[0], ml - canal[2]) < canal_r + 2
        half_a = vert["disc"]["half_depth_ant_mm"] if ap > 0 else vert["disc"]["half_depth_post_mm"]
        inside_body = (ap / half_a) ** 2 + (ml / (vert["disc"]["width_mm"] / 2)) ** 2 < 1
        pts.append({"level": n_, "ap_mm": ap, "ml_mm": ml, "in_canal": in_canal, "inside_body_outline": inside_body,
                    "behind_posterior_wall": ap < vert["local"]["posterior_wall_ap_mm"]})
    for label, f, s in (("full forward", 1, 0), ("full back", -1, 0), ("full right", 0, 1)):
        a = b = 0.0
        for j, n_ in enumerate(levels):
            ph = phi0 + dphi * (j + 0.5) / n
            ap, ml = r * math.cos(ph), r * math.sin(ph)
            th_f = rad(rg[n_]["flex"]) * f if f >= 0 else rad(rg[n_]["ext"]) * f
            th_s = rad(rg[n_]["side"]) * s
            a += -ap * th_f - ml * th_s
            b += -ap * th_f + ml * th_s
        dA[label], dB[label] = a, b
    coup = {k: {"dL_A_mm": dA[k], "dL_B_mm": dB[k], "common_mm": (dA[k] + dB[k]) / 2,
                "induced_twist_deg_if_pair_held": deg(-(dA[k] - dB[k]) / 2 / h["torque_per_n_nmm"])} for k in dA}
    bend_wrap = sum(rad(max(rg[n_]["flex"], rg[n_]["side"])) for n_ in levels)
    h.update({"crossings": pts, "bend_coupling": coup, "bend_wrap_rad": bend_wrap,
              "loss_helix_plus_bend": 1 - math.exp(-C["capstan_mu"] * (h["wrap_rad"] + bend_wrap))})
    return h


# ============================================================================================================================= main

def build():
    tg = load(DATA / "targets.json")
    geo = Geo()
    col = load(DATA / "column.json") if (DATA / "column.json").exists() else {}
    rev = load(DATA / "reversal.json") if (DATA / "reversal.json").exists() else {}
    sk = load(REPO / "data" / "skeleton" / "spine_column.json")
    skin = {v["level"]: v["spinous_tip"]["skin_depth_mm"] for v in sk["levels"] if v.get("spinous_tip")}
    rg = ranges(tg)
    fams = family_inputs(col, geo, tg)
    vivo = C["vivo_twist_deg"]
    out = {"schema": "dg-006-twist/1", "generated_by": "experiments/dg-006-spine-column-r2/package/scripts/twist.py", "constants": C,
           "ranges_deg": rg, "inputs_used": INPUTS_USED}
    out["level_geometry"] = {n_: {"facet_r_mm": geo.facet_r(n_), "tip_lever_mm": geo.tip_lever(n_), "disc_t_mm": geo.disc_t(n_),
                                  "pitch_mm": geo.pitch[n_], "tip_skin_depth_mm": skin.get(n_.split("/")[0])} for n_ in MOVING}
    out["family_twist_stiffness"] = {
        f: {"k_joint_nm_per_rad": [k / 1000 for k in fm["k_joint"]],
            "k_cable_12mm_nm_per_rad": [cable_S(fm, i) / C["gap_default_mm"] / 1000 for i in range(9)],
            "preload_n": fm["preload"], "squeeze_n": fm["squeeze_n"], "pivot_friction_nm": friction_nm(f, fm),
            "ring_keyed_nm_per_rad": [k / 1000 for k in fm["ring_keyed"]] if fm["ring_keyed"] else None} for f, fm in fams.items()}
    opts = {}

    def vivo_on(levels):
        return {n_: vivo[n_] for n_ in levels}

    clear = {n_: deg(C["closed_facet_clearance_mm"] / geo.facet_r(n_)) for n_ in MOVING}

    # 1. Cardan junction (3 and 4 levels)
    for key, lv_, end_pair in (("cardan_junction", JUNCTION3, ("T11/12", "T12/L1")), ("cardan_junction_t12l1", JUNCTION4, ("T12/L1", "L1/2"))):
        o = {"driven_levels": lv_, "input_at": "block (round 1); T12/L1 variant ends in L1",
             "likeness": likeness(geo, skin, vivo_on(lv_)), "walking": walking(sum(vivo[n_] for n_ in lv_), rev)}
        o["undriven_slop_each_way_deg"] = {"closed_0p1mm": sum(clear[n_] for n_ in MOVING if n_ not in lv_),
                                           "round1_1deg": C["round1_facet_clearance_deg"] * sum(1 for n_ in MOVING if n_ not in lv_)}
        o["families"] = {f: distributed_block(f, fm, geo, lv_, vivo) for f, fm in fams.items()}
        o["cardan"] = cardan_option(geo, rg, lv_, end_pair, [lv_[0], lv_[-1]])
        for j in o["cardan"]["joints"].values():   # the shaft carries the load torque plus the levels' own twist torque at full range
            j["rated_at_angle_over_drive_torque"] = {f: j["rated_at_angle_nm"] / b["drive_torque_full_twist_plus_load_nm"]
                                                     for f, b in o["families"].items()}
        o["service"] = {"parts_off": 4, "cables_off": 0, "note": "[design] 2 joints, middle shaft with slider, 1 block clamp; spline end slides out of T12 (round 1)"}
        opts[key] = o

    # 2. single joint
    for L in JUNCTION4:
        total = sum(vivo[n_] for n_ in JUNCTION4)
        o = {"driven_levels": [L], "input_at": f"at {L} (drive link from the block or a cable pair; placement is Harmonia's)",
             "likeness": likeness(geo, skin, {L: total}), "walking": walking(total, rev),
             "undriven_slop_each_way_deg": {"closed_0p1mm": sum(clear[n_] for n_ in MOVING if n_ != L)}}
        o["families"] = {f: single_joint(geo, rg, f, fm, L, total, col) for f, fm in fams.items()}
        o["service"] = {"D_keyed": {"parts_off": 7, "cables_off": 6, "note": "[design] slacken all six tendons, open the level: 2 thrust rows, 4 washers, ring"},
                        "B": {"parts_off": 1, "cables_off": 0, "note": "[design] the drive link only; the pivot is the column's own"}}
        opts[f"single_joint@{L}"] = o

    # 3. spiral
    for key, lv_, turns_list, H in (("spiral_junction", JUNCTION3, (0.25, 0.5), None), ("spiral_full", MOVING, (0.25, 1.0), None)):
        o = {"driven_levels": lv_, "input_at": "pelvis end (tendons run down to the drive module) or the block",
             "likeness": likeness(geo, skin, vivo_on(lv_)), "walking": walking(sum(vivo[n_] for n_ in lv_), rev)}
        o["families"] = {f: distributed_block(f, fm, geo, lv_, vivo) for f, fm in fams.items()}
        elastic = o["families"]["D_keyed"]["torque_to_full_twist_nm"]
        o["helix"] = {f"{t:g} turn": spiral_option(geo, rg, lv_, t, fams["D_keyed"], elastic, H) for t in turns_list}
        if key == "spiral_full":
            le = C["lead_estimate"]
            o["lead_check"] = {"quarter": helix(C["helix_r_mm"], le["length_mm"], 0.25), "full": helix(C["helix_r_mm"], le["length_mm"], 1.0)}
            for k_ in ("quarter", "full"):
                o["lead_check"][k_]["tension_for_16p9_kn"] = C["twist_torque_nm"] / o["lead_check"][k_]["torque_per_n_nmm"]
        o["undriven_slop_each_way_deg"] = {"closed_0p1mm": sum(clear[n_] for n_ in MOVING if n_ not in lv_)}
        o["service"] = {"parts_off": 4, "cables_off": 2, "note": "[design] 2 helical tendons with 2 end anchors; restring through every tube on the way"}
        opts[key] = o

    # 4. torque shaft over the whole column
    o = {"driven_levels": MOVING, "input_at": "pelvis (with the other drives)", "likeness": likeness(geo, skin, vivo_on(MOVING)),
         "walking": walking(sum(vivo.values()), rev)}
    o["families"] = {f: distributed_block(f, fm, geo, MOVING, vivo) for f, fm in fams.items()}
    chains = {}
    for jn in ("Ruland US10", "Ruland US14"):
        jl = chain_joint_levels(geo, C["joints"][jn]["length_mm"])
        # the end axis is the sacrum's: L5/S1 canal point to the sacral canal centre
        poses = cardan_poses(rg, MOVING)
        geo.Q["_sacrum"] = sacral_axis_point(geo)
        kin = cardan_shaft_sacrum(geo, rg, MOVING, jl, poses)
        worst = max(max(v["joint_angles_deg"]) for v in kin.values())
        j = C["joints"][jn]
        fit = canal_fit(geo, j, MOVING, ["T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"])
        nj = len(jl)
        chains[jn] = {"joint_levels": jl, "joints": nj, "sliders": nj - 1, "largest_joint_angle_deg": worst,
                      "largest_angle_pose": max(kin, key=lambda k: max(kin[k]["joint_angles_deg"])),
                      "joint_angles_full_forward_side_deg": kin["full forward + side"]["joint_angles_deg"],
                      "hpc_factor_at_angle": hpc_factor(worst), "rated_at_angle_nm": j["rated_nm"] * hpc_factor(worst),
                      "load_nm": C["twist_torque_nm"] + o["families"]["D_keyed"]["torque_to_full_twist_nm"],
                      "slider_travel_per_segment_mm": [[min(v["slider_change_mm"][s] for v in kin.values()), max(v["slider_change_mm"][s] for v in kin.values())] for s in range(nj - 1)],
                      "largest_canal_deviation_mm": max(max(v["canal_deviation_mm"] or [0]) for v in kin.values()),
                      "backlash_total_deg": [nj * a / 60 for a in C["backlash_single_arcmin"]],
                      "backlash_pct_of_each_way_range": [100 * nj * a / 60 / sum(vivo.values()) for a in C["backlash_single_arcmin"]],
                      "largest_transmission_error_deg": max(v["transmission_error_over_range_deg"] for v in kin.values() if v["transmission_error_over_range_deg"] is not None),
                      "largest_bend_induced_twist_deg": max(abs(v["bend_induced_twist_deg"]) for v in kin.values() if v["bend_induced_twist_deg"] is not None),
                      "pitches_mm": [geo.pitch[n_] for n_ in MOVING if geo.pitch[n_]],
                      "levels_without_a_joint": [n_ for n_ in MOVING if n_ not in jl], "canal": fit,
                      "largest_opening_mm": max(r_["opening_mm"] for r_ in fit)}
    o["cardan_chain"] = chains
    # flexible shaft
    V0 = pose(geo, {})
    canal_len = path_length(geo, V0, "canal")
    bend = {}
    for label, ang in cardan_poses(rg, MOVING, with_twist=False)[1:]:
        V = pose(geo, ang)
        bend[label] = smallest_bend_radius(geo, V)
    load_ = C["twist_torque_nm"] + o["families"]["D_keyed"]["torque_to_full_twist_nm"]
    fs = {}
    for nm, s in C["flex_shafts"].items():
        rmin = min(v["smallest_radius_mm"] for v in bend.values())
        defl = None
        if s["defl_deg_per_0p1nm_m"]:
            defl = [d_ * load_ / 0.1 * canal_len / 1000 for d_ in s["defl_deg_per_0p1nm_m"]]
        fs[nm] = {"core_mm": s["core_mm"], "casing_od_mm": s["core_mm"] + C["flex_casing_extra_mm"], "min_bend_r_mm": s["min_bend_r_mm"],
                  "torque_nm_range": s["torque_nm_range"], "src": s["src"], "canal_smallest_bend_radius_mm": rmin,
                  "bend_radius_ok": rmin >= s["min_bend_r_mm"], "load_nm": load_,
                  "wind_up_at_load_deg": defl, "wind_up_over_range_pct": [100 * d_ / sum(vivo.values()) for d_ in defl] if defl else None,
                  "canal_opening_mm": max(0.0, s["core_mm"] + C["flex_casing_extra_mm"] + 2 * C["joint_radial_clearance_mm"]
                                          - min((geo.vert[v].get("canal_projected") or {}).get("inscribed_diameter_mm", 99) for v in ["T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]))}
    o["flexible_shaft"] = {"rows": fs, "canal_path_mm": canal_len, "bend_radius_by_pose": bend,
                           "note": "the shaft rides in the canal over its whole length; casing fixed at the pelvis, core fixed in the block"}
    o["service"] = {"cardan_chain": {"parts_off": 2 * len(chains["Ruland US10"]["joint_levels"]), "cables_off": 0,
                                     "note": "[design] joints and segments drawn out from the pelvis end"},
                    "flexible_shaft": {"parts_off": 2, "cables_off": 0, "note": "[design] core and casing pulled from the pelvis end, one block socket"}}
    opts["torque_shaft_full"] = o

    # 5. base yaw
    total = sum(vivo.values())
    o = {"driven_levels": [], "input_at": "pelvis (yaw bearing under the sacral plate)", "likeness": likeness(geo, skin, {}, base_joint_deg=total),
         "walking": walking(total, rev), "undriven_slop_each_way_deg": {"closed_0p1mm": sum(clear.values())},
         "bearing": C["base_yaw_bearing"],
         "loads_on_bearing": {"bend_nm": tg["loads"]["flexion_nm"], "side_nm": tg["loads"]["side_bend_nm"], "twist_nm": C["twist_torque_nm"],
                              "axial_n_weight": tg["loads"]["mass_above_lsj_kg"] * 9.81,
                              "note": "the tendons close inside the column and its drive module, so the bearing carries the body's moments, not the squeeze"},
         "service": {"parts_off": 8, "cables_off": 0, "note": "[design] 6 bearing bolts, 1 sheaf connector, 1 drive cable; column and drive module lift off together"}}
    opts["base_yaw"] = o
    out["options"] = opts
    out["ranking"] = ranking(opts)
    return rnd(out)


def cardan_shaft_sacrum(geo, rg, driven, joint_levels, poses):
    """As cardan_shaft, with the end axis in the sacrum (L5/S1 canal point to the sacral canal centre)."""
    res, neutral = {}, None
    for label, ang in poses:
        V = pose(geo, ang)
        a_top = apply(V, 0, geo.Q["T9/10"]) - apply(V, 0, geo.Q["T8/9"]); a_top /= np.linalg.norm(a_top)
        a_bot = geo.Q["_sacrum"] - geo.Q["L5/S1"]; a_bot = a_bot / np.linalg.norm(a_bot)
        J = [apply(V, vidx(n_, "up") if j == 0 else vidx(n_, "down"), geo.Q[n_]) for j, n_ in enumerate(joint_levels)]
        segs = [J[i + 1] - J[i] for i in range(len(J) - 1)]
        axes = [a_top] + [s / np.linalg.norm(s) for s in segs] + [a_bot]
        angles = [cardan_angle_between(axes[i], axes[i + 1]) for i in range(len(axes) - 1)]
        dev = []
        for si in range(len(segs)):
            ia, ib = MOVING.index(joint_levels[si]), MOVING.index(joint_levels[si + 1])
            s_ = segs[si] / np.linalg.norm(segs[si])
            for k in range(ia, ib):
                if k + 1 >= len(MOVING):
                    continue
                p = apply(V, k + 1, (geo.Q[MOVING[k]] + geo.Q[MOVING[k + 1]]) / 2)
                d = p - J[si]
                dev.append(float(np.linalg.norm(d - s_ * (d @ s_))))
        y0 = V[0][0] @ geo.ML["T9/10"]; y0 -= a_top * (y0 @ a_top); y0 /= np.linalg.norm(y0)
        rng = rad(sum(rg[n_]["twist"] for n_ in driven))
        phis = np.linspace(-rng, rng, 41)
        outs = chain_transmission(axes, y0, phis)
        psi = np.array([angle_in_plane(o, a_bot, geo.ML["L5/S1"]) for o in outs])
        rec = {"joint_angles_deg": angles, "segment_lengths_mm": [float(np.linalg.norm(s)) for s in segs], "canal_deviation_mm": dev,
               "psi": psi, "phis": phis}
        neutral = neutral or rec
        res[label] = rec
    out = {}
    for label, rec in res.items():
        out[label] = {"joint_angles_deg": rec["joint_angles_deg"],
                      "slider_change_mm": [a - b for a, b in zip(rec["segment_lengths_mm"], neutral["segment_lengths_mm"])],
                      "canal_deviation_mm": rec["canal_deviation_mm"], **transmission_errors(label, rec, neutral)}
    return out


def route_points(geo, kind, ap_offset=0.0):
    """Guide points of a route, each (neutral global point, vertebra index into V). kind: 'centre' (vertebra mid points and the disc
    centres, i.e. through the pivots), 'canal' (canal points; mid-vertebra guides), 'offset' (disc centre + ap_offset along each level's ap)."""
    if kind == "centre":
        q = {n_: geo.c[n_] for n_ in ORDER}
    elif kind == "canal":
        q = dict(geo.Q)
    else:   # ap_offset: one value, or a value per level
        q = {n_: geo.c[n_] + (ap_offset[n_] if isinstance(ap_offset, dict) else ap_offset) * geo.AP[n_] for n_ in ORDER}
    pts = [((q["T8/9"] + q["T9/10"]) / 2, 0)]
    for k, n_ in enumerate(MOVING):
        if kind == "centre":
            pts.append((q[n_], k + 1))                     # the pivot: fixed relative to both neighbours
        if k + 1 < len(MOVING):
            pts.append(((q[n_] + q[MOVING[k + 1]]) / 2, k + 1))
    if kind == "canal":
        pts.append((sacral_axis_point(geo), len(MOVING)))
    else:
        last = q["L5/S1"]
        prev = (q["L4/5"] + q["L5/S1"]) / 2
        pts.append((2 * last - prev, len(MOVING)))
    return pts


def path_length(geo, V, kind, ap_offset=0.0):
    pts = [apply(V, i, p) for p, i in route_points(geo, kind, ap_offset)]
    return float(sum(np.linalg.norm(b - a) for a, b in zip(pts, pts[1:])))


def smallest_bend_radius(geo, V):
    """Smallest radius of the circle through three consecutive canal guide points (a smooth shaft's bend), mm."""
    pts = [apply(V, i, p) for p, i in route_points(geo, "canal")]
    best = (math.inf, None)
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        ab, bc, ca = np.linalg.norm(b - a), np.linalg.norm(c - b), np.linalg.norm(a - c)
        area2 = np.linalg.norm(np.cross(b - a, c - a))
        R = ab * bc * ca / (2 * area2) if area2 > 1e-9 else math.inf
        if R < best[0]:
            best = (R, i)
    return {"smallest_radius_mm": best[0], "at_guide_point": best[1]}


# ======================================================================================================================= ranking

ROWS = [("m3 distribution RMS error, deg", lambda o: o["likeness"]["rms_error_deg"], "min"),
        ("m3 distribution max error, deg", lambda o: o["likeness"]["max_error_deg"], "min"),
        ("m3 largest single-level twist / in vivo", lambda o: o["likeness"]["largest_ratio_to_vivo"], "min"),
        ("m3 rib 10 rotation minus in vivo 2.7, |deg|", lambda o: abs(o["likeness"]["rib10_deg"] - C["vivo_twist_deg"]["T9/10"]), "min"),
        ("m3 visible step / in vivo", lambda o: o["likeness"]["largest_step"]["ratio"], "min"),
        ("walking: driven each way vs p95", lambda o: max(0.0, o["walking"]["gap_to_p95_deg"][1]), "min")]


def ranking(opts):
    keys = ["cardan_junction", "cardan_junction_t12l1", "single_joint@T9/10", "single_joint@T10/11", "single_joint@T11/12",
            "single_joint@T12/L1", "spiral_junction", "spiral_full", "torque_shaft_full", "base_yaw"]
    out = {"options": keys, "rows": []}
    for label, f, sense in ROWS:
        vals = {k: f(opts[k]) for k in keys}
        best = min(vals.values())
        out["rows"].append({"row": label, "values": vals, "best": sorted(k for k, v in vals.items() if abs(v - best) < 1e-6),
                            "order_best_first": sorted(keys, key=lambda k: (round(vals[k], 6), k))})
    return out


# ======================================================================================================================== tables

def f1(x, n=1):
    return "-" if x is None else (f"{x:.{n}f}" if isinstance(x, (int, float)) else str(x))


def table(head, rows):
    L = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    L += ["| " + " | ".join(str(c) for c in r_) + " |" for r_ in rows]
    return L + [""]


def tables(d):
    o = d["options"]
    L = ["# dg-006 twist mechanisms: tables", "",
         "Written by `package/scripts/twist.py` (no hand editing). Angles deg each way, lengths mm, torques N m. In vivo: Fujimori 2012 "
         "T9/10..T12/L1, Fujii 2007 L1/2..L5/S1 (anatomy-dynamics.md S8, S9). Inputs used: " + json.dumps(d["inputs_used"], sort_keys=True), ""]
    L.append("## Movement likeness and walking (m3), per option")
    L.append("")
    rows = []
    for k in d["ranking"]["options"]:
        lk, w = o[k]["likeness"], o[k]["walking"]
        rows.append([k, f1(lk["total_driven_deg"]), len(lk["error_vector_deg"]), f1(lk["rms_error_deg"], 2), f1(lk["max_error_deg"], 2),
                     f"{f1(lk['rms_error_levels_only_deg'], 2)} / {f1(lk['max_error_levels_only_deg'], 2)}", lk["largest_level"],
                     f1(lk["largest_level_deg"]), f1(lk["largest_ratio_to_vivo"], 2), f1(lk["rib10_deg"]),
                     f"{f1(lk['largest_step']['mm'], 2)} / {f1(lk['largest_step']['vivo_mm'], 2)} ({lk['largest_step']['level']})",
                     f1(lk["largest_step"]["ratio"], 2), f1(lk["largest_step"]["tip_skin_depth_mm"]),
                     f"{f1(w['gap_to_p95_deg'][0])} to {f1(w['gap_to_p95_deg'][1])}", "yes" if w["covers_median"] else "no"])
    L += table(["Option", "Driven total", "Joints in error vector", "RMS err", "Max err", "Levels only RMS / max (round 2)", "Largest at", "deg", "/ vivo", "Rib 10 (vivo 2.7)", "Step mm / vivo mm (where)",
                "Step ratio", "Tip skin depth", "Short of gait p95 by", "Covers gait median"], rows)
    L.append("Error vector: " + o["base_yaw"]["likeness"]["error_vector_convention"] + ".")
    L.append("")
    w = o["base_yaw"]["walking"]
    L.append(f"Gait model lumbosacral twist peaks: p95 {w['gait_p95_deg'][0]} to {w['gait_p95_deg'][1]}, median {w['gait_median_deg'][0]} to "
             f"{w['gait_median_deg'][1]} (reversal.json). Human thorax-pelvis each way: {json.dumps(w['human_thorax_pelvis_each_way_deg'], sort_keys=True)} "
             "(anatomy-dynamics.md S12, S13, halved).")
    L.append("")
    L.append("## Per-level twist at full drive")
    L.append("")
    head = ["Option"] + MOVING
    rows = [["in vivo"] + [f1(C["vivo_twist_deg"][n_]) for n_ in MOVING]]
    for k in d["ranking"]["options"]:
        rows.append([k] + [f1(o[k]["likeness"]["per_level_deg"][n_]) for n_ in MOVING])
    L += table(head, rows)
    L.append("## Distributed options: designed free cable lengths, facet gaps, torque, sensitivity")
    L.append("")
    for k in ("cardan_junction", "cardan_junction_t12l1", "spiral_junction", "torque_shaft_full"):
        for fam, b in o[k]["families"].items():
            L.append(f"### {k}, {fam}")
            L.append("")
            rows = [[n_, f1(g), f1(gm), f1(fg, 2), f1(fr), f1(kk, 2), f1(ks, 2), f1(h, 2), f1(dd, 2), f1(u, 2)]
                    for n_, g, gm, fg, fr, kk, ks, h, dd, u in zip(b["levels"], b["free_cable_mm"], b["gap_max_mm"], b["facet_gap_mm"], b["facet_r_mm"],
                                                                  b["k_level_nm_per_deg"], b["k_joint_share"],
                                                                  b["sensitivity"]["preload_x0.5"]["half_range_twist_deg"],
                                                                  b["sensitivity"]["preload_x2"]["half_range_twist_deg"],
                                                                  b["uniform_12mm"]["half_range_twist_deg"])]
            L += table(["Level", "Free cable", "max", "Facet gap", "Facet r", "k N m/deg", "Joint share of k", "Half range @ preload x0.5",
                        "@ x2", "@ uniform 12 mm"], rows)
            extra = f"; keyed-ring bracket: torque {f1(b['ring_keyed_bracket']['torque_to_full_twist_nm'], 2)}" if b.get("ring_keyed_bracket") else ""
            L.append(f"Torque to full twist {f1(b['torque_to_full_twist_nm'], 2)} (gaps inside window: {b['gaps_inside_window']}); "
                     f"drive torque with the 16.9 load and pivot friction {f1(b['drive_torque_full_twist_plus_load_nm'], 2)}; friction per level "
                     f"{f1(b['pivot_friction_nm_per_level'], 2)} (stick band per level up to {f1(max(b['friction_band_per_level_deg']), 2)} deg = {f1(100 * max(b['friction_band_over_level_range']), 0)} % of that level's range; torque dead band at reversal {f1(b['torque_dead_band_at_reversal_nm'], 2)}). Largest share error at half "
                     f"range: preload x0.5 {f1(100 * b['sensitivity']['preload_x0.5']['largest_share_error'], 0)} %, x2 "
                     f"{f1(100 * b['sensitivity']['preload_x2']['largest_share_error'], 0)} %, uniform 12 mm gaps {f1(100 * b['uniform_12mm']['largest_share_error'], 0)} %{extra}.")
            L.append("")
    L.append("## Cardan shafts")
    L.append("")
    for k in ("cardan_junction", "cardan_junction_t12l1"):
        c = o[k]["cardan"]
        L.append(f"### {k}: joints at {c['joint_levels']}, end axis {c['end_vertebra_axis']}")
        L.append("")
        rows = [[p, " / ".join(f1(a, 2) for a in v["joint_angles_deg"]), " / ".join(f1(s, 2) for s in v["slider_change_mm"]),
                 " / ".join(f1(s, 2) for s in v["canal_deviation_mm"]) or "-", f1(v["bend_induced_twist_deg"], 3), f1(v["transmission_error_over_range_deg"], 3)]
                for p, v in c["kinematics"].items()]
        L += table(["Pose", "Joint angles", "Slider change", "Mid-shaft off canal guide", "Bend-induced twist", "Transmission error over range"], rows)
        rows = [[jn, f1(j["od_mm"]), f1(j["length_mm"]), f1(j["rated_nm"]), j["rating_basis"], f1(j["hpc_factor_at_angle"], 2), f1(j["rated_at_angle_nm"], 1),
                 f1(j["rated_over_16p9"], 2), f1(j["peak_nm"]), " / ".join(f1(s) for s in j["spacing_available_mm"]), "yes" if j["fits_length"] else "no",
                 f1(j["largest_opening_mm"])] for jn, j in c["joints"].items()]
        L += table(["Joint", "OD", "L", "Rated", "Basis", "HPC factor", "Rated at angle", "/ 16.9", "Peak", "Joint spacing", "Fits length", "Canal opening"], rows)
        j = c["joints"]["Ruland US10"]
        rows = [[r_["vertebra"], f1(r_["canal_projected_inscribed_mm"]), f1(r_["needed_mm"]), f1(r_["opening_mm"]), f1(r_["body_wall_canal_to_14mm_centre_bore_mm"]),
                 f1(r_["body_wall_after_opening_mm"]), f1(r_["lamina_mm"]), f1(r_["lamina_after_opening_mm"])] for r_ in j["canal"]]
        L += table(["Vertebra (US10)", "Canal insc (projected)", "Needed", "Opening", "Wall canal to 14 mm bore", "after", "Lamina", "after"], rows)
        L.append(f"Largest joint angle {f1(c['largest_joint_angle_deg'], 2)} ({c['largest_angle_pose']}); backlash {f1(c['backlash_total_deg'][0], 2)} to "
                 f"{f1(c['backlash_total_deg'][1], 2)} deg = {f1(c['backlash_pct_of_each_way_range'][0], 0)} to {f1(c['backlash_pct_of_each_way_range'][1], 0)} % "
                 f"of the each-way range ({f1(c['range_each_way_deg'])}); slider {f1(c['slider_travel_mm'][0], 2)} to {f1(c['slider_travel_mm'][1], 2)} mm "
                 f"(stroke {f1(c['slider_stroke_mm'], 2)}); transmission error {f1(c['largest_transmission_error_deg'], 3)} deg, bend-induced twist "
                 f"{f1(c['largest_bend_induced_twist_deg'], 3)} deg.")
        L.append("")
    L.append("### torque_shaft_full: Cardan chain")
    L.append("")
    rows = []
    for jn, c in o["torque_shaft_full"]["cardan_chain"].items():
        rows.append([jn, ", ".join(c["joint_levels"]), c["joints"], f1(c["largest_joint_angle_deg"], 1), f1(c["rated_at_angle_nm"], 1), f1(c["load_nm"], 1),
                     " / ".join(f"{f1(a, 1)}..{f1(b_, 1)}" for a, b_ in c["slider_travel_per_segment_mm"]), f1(c["largest_canal_deviation_mm"], 1),
                     f"{f1(c['backlash_total_deg'][0], 1)} to {f1(c['backlash_total_deg'][1], 1)}", f1(c["largest_opening_mm"], 1),
                     ", ".join(c["levels_without_a_joint"])])
    L += table(["Joint", "Joints at", "n", "Largest angle", "Rated at angle", "Load", "Slider per segment", "Shaft off canal", "Backlash", "Canal opening",
                "Levels with no joint"], rows)
    fsd = o["torque_shaft_full"]["flexible_shaft"]
    rows = [[nm, f1(s["core_mm"], 2), f1(s["min_bend_r_mm"], 0), f"{f1(s['torque_nm_range'][0])} to {f1(s['torque_nm_range'][1])}", f1(s["load_nm"], 1),
             f1(s["canal_smallest_bend_radius_mm"], 0), "yes" if s["bend_radius_ok"] else "no",
             (f"{f1(s['wind_up_at_load_deg'][0], 1)} / {f1(s['wind_up_at_load_deg'][1], 1)}" if s["wind_up_at_load_deg"] else "unsourced"),
             f1(s["canal_opening_mm"], 1), s["src"]] for nm, s in fsd["rows"].items()]
    L.append("### torque_shaft_full: bought flexible shaft")
    L.append("")
    L += table(["Shaft", "Core", "Min bend r", "Torque range", "Load", "Canal smallest bend r (any full pose)", "OK", "Wind-up at load (same / opposite)",
                "Canal opening", "Source"], rows)
    L.append(f"Canal path {f1(fsd['canal_path_mm'])} mm.")
    L.append("")
    L.append("## Single twist joint")
    L.append("")
    rows = []
    for Lv in JUNCTION4:
        for fam, s in o[f"single_joint@{Lv}"]["families"].items():
            rows.append([Lv, fam, f1(s["twist_deg"]), f1(s["disc_space_mm"]), f1(s["pitch_mm"]), f1(s["body_height_below_mm"]), f1(s["stack_height_mm"]),
                         f"{f1(s.get('endplate_depth_mm'))} x {f1(s.get('endplate_width_mm'))}", "yes" if s["fits_plan"] else "no",
                         f1(s.get("eccentricity_governing_mm")), f1(s.get("ring_kern_mm")), f1(s["facet_gap_mm"], 2), f1(s["drive_torque_nm"], 1)])
    L += table(["Level", "Family", "Twist", "Disc space", "Pitch", "Body height", "Stack", "Endplate d x w", "Fits plan (42 mm OD)", "e at governing",
                "Ring kern", "Facet gap", "Drive torque"], rows)
    s = o["single_joint@T9/10"]["families"]["D_keyed"]
    rows = [[t["tendon"], f1(t["radius_mm"]), f1(t["free_mm"]), f1(t["lateral_offset_mm"], 2), f1(t["kink_deg"]), f1(t["length_change_mm"], 3),
             f1(t["added_tension_n"], 0), f1(t["tension_n"], 0)] for t in s["tendons"]]
    L.append("Tendons passing T9/10 at the full single-joint twist (D_keyed levers):")
    L.append("")
    L += table(["Tendon", "Radius", "Free length", "Lateral offset", "Kink", "Length change", "Added tension", "Preload"], rows)
    L.append(f"Sheaf on the axis: pure twist {f1(s['sheaf_on_axis']['twist_deg'])} deg over the disc space ({f1(s['sheaf_on_axis']['twist_per_mm_over_disc_deg'], 2)} deg/mm); "
             f"in the canal: {f1(s['sheaf_in_canal']['lateral_offset_mm'], 2)} mm lateral at {f1(s['sheaf_in_canal']['radius_mm'])} mm.")
    L.append("")
    L.append("## Spiral tendons")
    L.append("")
    rows = []
    for k in ("spiral_junction", "spiral_full"):
        for t, h in o[k]["helix"].items():
            bad = [p["level"] for p in h["crossings"] if p["in_canal"] or p["behind_posterior_wall"]]
            rows.append([k, t, f1(h["length_mm"]), f1(h["helix_angle_deg"]), f1(h["torque_per_n_nmm"], 2), f1(h["tension_for_load_n"], 0),
                         f1(h["tension_for_load_plus_elastic_n"], 0), f1(h["added_squeeze_n"], 0), f1(100 * h["loss_at_mu"], 1), f1(100 * h["loss_lead_rule"], 1),
                         f1(100 * h["loss_helix_plus_bend"], 1),
                         f1(h["bend_coupling"]["full forward"]["common_mm"], 2), f1(h["bend_coupling"]["full right"]["induced_twist_deg_if_pair_held"], 2),
                         ", ".join(bad) or "none"])
    L += table(["Option", "Turns", "Length", "Helix angle", "N mm per N", "T for 16.9", "T for 16.9 + elastic", "Added squeeze", "Capstan loss % (helix)",
                "% (lead's rule)", "% helix + full bend", "Common dL full fwd", "Induced twist full side, pair held", "Crossings behind the body wall"], rows)
    lc = o["spiral_full"]["lead_check"]
    L.append(f"Lead's hand check (r 25, 265 mm): quarter turn {f1(lc['quarter']['torque_per_n_nmm'], 2)} N mm/N, {f1(lc['quarter']['tension_for_16p9_kn'], 2)} kN; "
             f"full turn {f1(lc['full']['tension_for_16p9_kn'], 2)} kN, capstan loss {f1(100 * lc['full']['loss_at_mu'], 1)} % with wrap = sin(helix angle) x turn angle, "
             f"{f1(100 * lc['full']['loss_lead_rule'], 1)} % with wrap = turn angle (the lead's).")
    L.append("")
    L.append("## Ranking rows (not collapsed; best per row)")
    L.append("")
    keys = d["ranking"]["options"]
    rows = [[r_["row"]] + [f1(r_["values"][k], 2) for k in keys] + [", ".join(r_["best"])] for r_ in d["ranking"]["rows"]]
    L += table(["Row"] + keys + ["Best"], rows)
    L.append("Order per row, best first:")
    L.append("")
    for r_ in d["ranking"]["rows"]:
        L.append(f"- {r_['row']}: " + ", ".join(f"{k} {f1(r_['values'][k], 2)}" for k in r_["order_best_first"]))
    L.append("")
    L += verdicts(d)
    return "\n".join(L) + "\n"


def verdicts(d):
    o = d["options"]
    cj, c4 = o["cardan_junction"]["cardan"], o["cardan_junction_t12l1"]["cardan"]
    us10, us10b = cj["joints"]["Ruland US10"], c4["joints"]["Ruland US10"]
    sj = o["single_joint@T9/10"]["families"]["D_keyed"]
    sjt = max(t["added_tension_n"] for t in sj["tendons"] if t["free_mm"] == C["gap_default_mm"])
    sp = o["spiral_junction"]["helix"]["0.25 turn"]
    spf = o["spiral_full"]["helix"]
    ch = o["torque_shaft_full"]["cardan_chain"]["Ruland US10"]
    fs = o["torque_shaft_full"]["flexible_shaft"]
    by = o["base_yaw"]["likeness"]
    fb = o["cardan_junction"]["families"]["B"]
    out = ["## Mechanical verdict per option", ""]
    out.append(f"- **cardan_junction** (round 1's shaft, T9/10..T11/12): distribution matches in vivo on the three driven levels and leaves "
               f"T12/L1 and the lumbar at zero (RMS {f1(o['cardan_junction']['likeness']['rms_error_deg'], 2)} deg); 6.6 deg each way is "
               f"{f1(o['cardan_junction']['walking']['gap_to_p95_deg'][0])} to {f1(o['cardan_junction']['walking']['gap_to_p95_deg'][1])} short of the gait p95. "
               f"The joint spacing T9/10 to T11/12 is {f1(us10['spacing_available_mm'][0])} mm against {f1(us10['length_mm'] + C['slider_min_mm'])} needed for two "
               f"US10 joints and a slider: it does not fit. Worst operating angle {f1(cj['largest_joint_angle_deg'], 2)} deg (with twist), US10 rated "
               f"{f1(us10['rated_at_angle_nm'], 1)} N m there if HPC's angle rule applies (basis unstated) against a drive torque of "
               f"{f1(o['cardan_junction']['families']['D_keyed']['drive_torque_full_twist_plus_load_nm'], 1)} N m (D_keyed); every sourced joint needs the "
               f"canal opened by about {f1(us10['largest_opening_mm'])} mm, leaving {f1(min(r_['lamina_after_opening_mm'] for r_ in us10['canal']), 1)} mm of lamina "
               f"at the thinnest. Backlash {f1(cj['backlash_total_deg'][0], 2)} to {f1(cj['backlash_total_deg'][1], 2)} deg ({f1(cj['backlash_pct_of_each_way_range'][0], 0)} "
               f"to {f1(cj['backlash_pct_of_each_way_range'][1], 0)} % of the range). Slider stroke {f1(cj['slider_stroke_mm'], 2)} mm.")
    out.append(f"- **cardan_junction_t12l1**: adds T12/L1's 0.5 deg and makes the spacing fit ({f1(us10b['spacing_available_mm'][0])} mm), at a worst joint angle of "
               f"{f1(c4['largest_joint_angle_deg'], 2)} deg and a {f1(us10b['largest_opening_mm'])} mm opening at L1; T12/L1's 0.5 deg needs a free cable shorter than "
               f"the 6 mm minimum, so its share is set by its facet, not its stiffness.")
    out.append(f"- **single_joint**: RMS {f1(o['single_joint@T9/10']['likeness']['rms_error_deg'], 2)} (T9/10) to "
               f"{f1(o['single_joint@T12/L1']['likeness']['rms_error_deg'], 2)} (T12/L1) deg, ahead of base_yaw's "
               f"{f1(by['rms_error_deg'], 2)} once its base joint is in the error vector; 7.1 deg at one level is {f1(o['single_joint@T9/10']['likeness']['largest_ratio_to_vivo'], 2)} to "
               f"{f1(o['single_joint@T12/L1']['likeness']['largest_ratio_to_vivo'], 2)} x the in-vivo level, a {f1(o['single_joint@T9/10']['likeness']['largest_step']['mm'], 1)} mm "
               f"spinous step at T9/10, and rib 10 turns 7.1 deg (vivo 2.7) at T9/10 or 0 elsewhere. D_keyed needs a thrust pair whose 42 mm OD does not fit the "
               f"{f1(sj['endplate_depth_mm'])} x {f1(sj['endplate_width_mm'])} mm endplate; one row would lift off at the governing moment (e {f1(sj['eccentricity_governing_mm'])} "
               f"mm against a {f1(sj['ring_kern_mm'])} mm kern), so the stack is a clamped pair, {f1(sj['stack_height_mm'])} mm high. B needs no bearing: its pivot "
               f"twists, so the level is an opened facet plus a drive. Tendons crossing a 7.1 deg level at 12 mm free length kink up to "
               f"{f1(max(t['kink_deg'] for t in sj['tendons']), 1)} deg and gain up to {f1(sjt, 0)} N.")
    out.append(f"- **spiral_junction**: the junction run is only {f1(sp['length_mm'])} mm, so a quarter turn at r 25 gives {f1(sp['torque_per_n_nmm'], 2)} N mm/N "
               f"({f1(sp['tension_for_load_plus_elastic_n'], 0)} N with the elastic torque); but a full side bend with the pair held demands "
               f"{f1(sp['bend_coupling']['full right']['induced_twist_deg_if_pair_held'], 1)} deg of twist, so the pair cannot be held across side bend without its own "
               f"compensation. Distribution as cardan_junction.")
    out.append(f"- **spiral_full**: matches in vivo at every level at full drive and covers the gait p95, but a quarter turn over {f1(spf['0.25 turn']['length_mm'])} mm "
               f"needs {f1(spf['0.25 turn']['tension_for_load_plus_elastic_n'] / 1000, 2)} kN (adding about that to the squeeze) and a full turn "
               f"{f1(spf['1 turn']['tension_for_load_plus_elastic_n'] / 1000, 2)} kN with {f1(100 * spf['1 turn']['loss_helix_plus_bend'], 0)} % capstan loss at full bend, "
               f"and a full turn crosses the canal and the posterior elements at r 25. Not buildable as drawn.")
    out.append(f"- **torque_shaft_full**: best on distribution (every level by its own stiffness to its facet, in vivo at full drive) and covers the gait p95. "
               f"A Cardan chain cannot place a joint at each level (sourced joints {f1(min(j['length_mm'] for j in C['joints'].values()))} to "
               f"{f1(max(j['length_mm'] for j in C['joints'].values()))} mm long, pitches {f1(min(ch['pitches_mm']))} to {f1(max(ch['pitches_mm']))}): with {ch['joints']} joints the worst "
               f"angle is {f1(ch['largest_joint_angle_deg'], 1)} deg and the shaft leaves the canal line by {f1(ch['largest_canal_deviation_mm'], 1)} mm. The sourced "
               f"flexible shafts need a 200 to 305 mm bend radius against {f1(min(r_['canal_smallest_bend_radius_mm'] for r_ in fs['rows'].values()), 0)} mm in the canal at "
               f"full range, and wind up {f1(fs['rows']['HPC FDS13']['wind_up_at_load_deg'][0], 1)} to {f1(fs['rows']['HPC FDS9']['wind_up_at_load_deg'][1], 1)} deg at the load "
               f"(unit uncertain). No sourced part makes this option today.")
    rms_order = d["ranking"]["rows"][0]["order_best_first"]
    out.append(f"- **base_yaw**: simplest and best on walking range and service; on likeness RMS {f1(by['rms_error_deg'], 2)} deg and max error "
               f"{f1(by['max_error_deg'], 2)} deg over ten joints (the base joint counted against 0 in vivo), rank {rms_order.index('base_yaw') + 1} of "
               f"{len(rms_order)} on RMS; no vertebral level twists, rib 10 "
               f"does not move, and the whole {f1(by['base_joint_deg'])} deg appears as a {f1(by['base_step_mm'], 1)} mm step between L5 and the sacrum "
               f"({f1(by['base_joint_ratio_to_l5s1_vivo'], 1)} x in vivo). The bearing carries the trunk's bend moments; its moment rating is unsourced.")
    out.append(f"- **Family notes**: B's pivot friction ({f1(fb['pivot_friction_nm_per_level'], 2)} N m per level) against its cable-only twist stiffness leaves a stick "
               f"band up to {f1(max(fb['friction_band_per_level_deg']), 2)} deg per level ({f1(100 * max(fb['friction_band_over_level_range']), 0)} % of a level's range) in "
               f"every distributed option: the distribution is not deterministic in B. D_keyed's disc carries {f1(100 * min(o['cardan_junction']['families']['D_keyed']['k_joint_share']), 0)} "
               f"to {f1(100 * max(o['cardan_junction']['families']['D_keyed']['k_joint_share']), 0)} % of the junction levels' twist stiffness, so "
               f"its share drifts {f1(100 * o['cardan_junction']['families']['D_keyed']['sensitivity']['preload_x0.5']['largest_share_error'], 0)} % at half preload; B and K "
               f"(cables only) do not drift with preload.")
    out.append("")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(DATA))
    a = ap.parse_args()
    d = build()
    outd = Path(a.out)
    (outd / "twist.json").write_text(json.dumps(d, sort_keys=True, indent=1) + "\n", encoding="utf-8", newline="\n")
    (outd / "twist_tables.md").write_text(tables(d), encoding="utf-8", newline="\n")
    print("wrote", outd / "twist.json")


if __name__ == "__main__":
    main()
