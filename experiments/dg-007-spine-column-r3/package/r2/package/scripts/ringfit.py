"""dg-006 ring room and real-centre pivot fit for the carried L2 (B_custom_core): two holes in the lead, answered.

Entry point: python ringfit.py [--out DIR]  ->  DIR/ringfit.json and DIR/ringfit_tables.md (default package/data; deterministic: sorted
keys, rounded floats, no timestamps, no absolute paths). Inputs: package/data/leadcheck.json (carried.B_custom_core: ring stiffness per
level and direction, r_p, squeezes, preload), package/data/levels.json and targets.json through spinelib, leadcheck.py and column.py
(imported: the carried family and its solver, J5's pivot areas). The mesh sections (`mesh` blocks) are computed only when the four OBJ
files resolve through levels.py's mesh_path (inputs/meshes/, else cad/workbench/mesh/...); without them those blocks read
"not computed" and every verdict falls back to the levels.json bounds.

RULES (written before the runs they govern)
 R1 Targets. The ring stiffness per level and direction is the carried L2's (leadcheck.json carried.B_custom_core.levels[].ring,
    T_full 1200 N: k = T_full x lever / range per direction, column.py family B). Forward flexion closes the anterior half of the ring,
    extension the posterior half, side bend one lateral half. The moment at full range M_full = k x range.
 R2 Ring mechanics. The ring is UNBONDED (gate G3) and cut to the unloaded gap (zero precompression): it acts one-sided, only the
    closing half carries the moment. Effective modulus E_c = E0 (1 + 2 k_s S^2) with k_s = 0 for slipping (unbonded) faces, so E_c = E0:
    this is the verdict basis. Bonded faces (not allowed, G3) are reported as a bound only: E_b = E0 (1 + c_t S^2), c_t =
    elastomer.tilt_coeff 0.667 (Gent and Meinecke as quoted, targets.json), annulus shape factor S = (r_o - r_i) / (2 h), two-sided
    (I doubles). Rotation th about the pivot: strain at distance x on the closing side = th x / h; k = E_c I_half / h, I_half = integral
    of x^2 over the closing half; peak edge strain at full range = th x_max / h, judged against the 0.16 Hz dynamic limit (the column.py
    governing-case limit for discs); static strain against the static limit. Identity used: M_full / eps_edge = E_c I_half / x_max, the
    same for every h, so a region that fails it fails at any ring height (pocketing the ring into the plates does not help). A
    precompressed unbonded ring (both halves working) has the same moment per peak strain (precompression >= th x_max doubles I and
    doubles the peak strain), so it is not a separate option.
    Feasibility at the gap height h (levels.json t_mean): clip the region to x <= x_lim = eps_016 h / th (strain limit), k_avail =
    E_c I_half(clipped) / h; a material works in a direction when k_avail >= k. A level is met when one material works in every
    direction (a shaped or segmented ring can trim the stiffer directions down: the generous reading).
 R3 Room. Pivot envelope radius r_i = r_p + metal_rim_mm (1.5 mm [design], leadcheck J6), centred on the disc centre (J5). Outline:
    (circle) radius min(half_ant, half_post) - 1.0 mm (J5's footprint margin [design]); (a, oval) the disc footprint as four ellipse
    quarters with semi-axes half_ant - 1, half_post - 1 and width / 2 - 1, less the pivot disc; on the mesh basis, the pixels where
    both endplate body sections (levels.py's 3 mm endplate sections, 0.25 mm raster) are at least 1.0 mm inside the outline, less the
    pivot disc. The spec writer's figure (J5 ring_radial_room_mm) used r_p + 1.0 and is reproduced beside it.
 R4 Squeeze share. The pivot (POM cup, E 2800 MPa recalled, unsourced, 3 mm under the zone, J5's upright projected area) and the ring
    (E_c A / h) in parallel between rigid plates: share = k_ring / (k_ring + k_cup); ring static strain = N_standing / (k_ring + k_cup) / h.
    A ring cut 0.01 mm too tall adds 0.01 / h of strain: reported as the sensitivity.
 R5 Alternatives, evaluated, none chosen. (a) the oval ring of R3; (b) a smaller r_p at T9/10..T12/L1 only: J5's pressure rule at L2's
    standing 2782 N (long-term 10 MPa [design, unsourced]) and full-solve peak 3110 N (short-term / 1.5), at r_p 10 (the listed radius
    below 12) and at the smallest r_p that meets the standing limit (bisection, reported, not adopted), with the ring room each leaves;
    (c) springs or ties: the first-cut rate at the radius available (the outline's extreme on the closing side, and mid-room on the
    circle when the room is positive): one compression spring on the closing side k_s = k / r^2, force M_full / r, travel th r; a
    preloaded tie pair k_t = k / (2 r^2) each, preload >= k_t th r to stay taut, adding 2 x that per level to the squeeze; the round 1
    spring rows in targets.json hardware are quoted for scale only; (d) lower junction stiffness: the carried solve (column.py eval_point
    at the carried preload) rerun with the ring stiffness at T9/10..T12/L1 scaled by 1, 0.5, 0.25 and 0 [design grid, declared here],
    plus the scale a fitting ring can supply if it is between 0 and 1; and one row with EVERY level's ring at the least k_avail / k
    its best material gives on the oval footprint (capped at 1), the best case for a ring that fits.
 R6 Pivot fit with real centres. Sections: the upper vertebra's lower endplate and the lower vertebra's upper endplate (S1: the
    sacrum's upper endplate), levels.json body_section (inscribed diameter D and centre c = [ap, ml] from the disc centre). Need radius
    R = r_p + 1.5 (metal rim) and, for the record, r_p + 4 (printed wall). (i) Pivot on the solve's bend axis (disc centre): from
    levels.json, D/2 - |c| - R <= margin <= D/2 - R (triangle inequality; the inscribed radius is the largest clearance in the section).
    (ii) Pivot at the limiting section's inscribed centre: exact for that section, bounded for the other. On the mesh basis: the exact
    clearance (distance transform of the body mask) at the disc centre, at each inscribed centre, and the best point (the pixel with the
    largest least clearance over both sections). Verdict: mesh exact when available; else pass when the lower bound >= 0, fail when the
    upper bound < 0, otherwise indeterminate. S1 also at 5 and 8 mm below the endplate face [design list]. Levers for a pivot moved by
    (d_ap, d_ml): back b + d_ap, front f - d_ap; keeping f / b = rho needs the front tube moved (1 + rho) d_ap with the back tube fixed,
    or the back tube moved (1 + 1 / rho) d_ap with the front tube fixed; the side tubes move d_ml to keep the side levers equal.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import os
from pathlib import Path

import numpy as np

import column as C
import leadcheck as L
import spinelib as sl

TG = sl.targets()
R2 = TG["r2"]
PIV = R2["leadcheck"]["pivot_custom"]
POM = PIV["pom"]
JUNCTION = ["T9/10", "T10/11", "T11/12", "T12/L1"]
WALL_MM = 1.0                     # [design] J5's footprint margin (room_fp = 2 (min half depth - 1))
GRID_MM = 0.05                    # integration grid for the footprint regions
STIFF_SCALES = [1.0, 0.5, 0.25, 0.0]   # [design] R5 (d)
S1_INSETS = [3.0, 5.0, 8.0]       # [design] R6
DIRS = ("forward", "back", "side")
SHORT_TERM = POM["compressive_short_mpa"] / R2["print_gate"]["short_term_factor"]


def deg(x):
    return math.degrees(x)


# ================================================================================================================ inputs

def carried():
    return sl.load_json(sl.DATA / "leadcheck.json")["carried"]["B_custom_core"]


def materials():
    """Ring materials already in targets.json: r2.sourced.cast_pu (fetch-summary) and round 1's 60A row (elastomer.cast_pu)."""
    out = {}
    src = R2["sourced"]["cast_pu"]
    for h in ("80A", "85A", "90A", "95A", "60D"):
        r = src[h]
        out[h] = {"e0_mpa": r["e0_mpa"], "static": r["static"], "dyn_016hz": r["dyn_016hz"], "dyn_032hz": r["dyn_032hz"],
                  "source": "targets.json r2.sourced.cast_pu (materials.md topic 3, Gallagher U1, fetch-summary)"}
    r = TG["elastomer"]["cast_pu"]["60A"]
    out["60A"] = {"e0_mpa": r["e0_mpa"], "static": r["static"], "dyn_016hz": r["dyn_016hz"], "dyn_032hz": r["dyn_032hz"],
                  "source": "targets.json elastomer.cast_pu (round 1 row, Gallagher guide; 5.2 MPa listed at 55A and 65A, used for 60A)"}
    return out


def level_inputs():
    """Per level: ranges (rad), gap, footprint, ring targets (N mm/rad), levers."""
    lvls = L.lvls_()
    cb = carried()
    rows = []
    for lv, cl in zip(lvls, cb["levels"]):
        assert lv["level"] == cl["level"]
        ring = cl["ring"]
        k = {d: ring[f"k_{d}_nm_per_deg"] * 1000.0 * 180.0 / math.pi for d in DIRS}
        th = {"forward": sl.rad(lv["flex_deg"]), "back": sl.rad(lv["ext_deg"]), "side": sl.rad(lv["lb_deg"])}
        rows.append({"level": lv["level"], "lv": lv, "k": k, "th": th, "h": lv["t_mean"],
                     "back_lever": cl["back_lever_mm"], "front_lever": cl["front_lever_mm"], "side_lever": cl["side_lever_mm"],
                     "front_boss": cl["front_boss_mm"]})
    return rows


# ================================================================================================================ regions and mechanics

def annulus_i_half(ri, ro):
    return math.pi / 8.0 * (ro ** 4 - ri ** 4) if ro > ri else 0.0


def footprint_region(lv, ri, oval=True):
    """Grid points (x = ap forward, y = ml) and cell area of the ring region on the footprint basis."""
    af, ab, b = lv["half_ant"] - WALL_MM, lv["half_post"] - WALL_MM, lv["width"] / 2 - WALL_MM
    if not oval:
        af = ab = b = min(lv["half_ant"], lv["half_post"]) - WALL_MM
    g = GRID_MM
    xs = np.arange(-ab + g / 2, af, g)
    ys = np.arange(-b + g / 2, b, g)
    X, Y = np.meshgrid(xs, ys, indexing="ij")
    a = np.where(X >= 0, af, ab)
    inside = (X / a) ** 2 + (Y / b) ** 2 <= 1.0
    inside &= X ** 2 + Y ** 2 >= ri * ri
    return X[inside], Y[inside], g * g


def half_coords(x, y, d):
    """Distance from the bend axis on the closing half for direction d (forward: x > 0; back: x < 0; side: y > 0)."""
    if d == "forward":
        return x[x > 0]
    if d == "back":
        return -x[x < 0]
    return y[y > 0]


def direction_check(dist, dA, k, th, h, mat):
    """R2 on one closing half (dist: distances >= 0 of the region's points): stiffness available at height h within the strain limit,
    the full-region figures and the any-height capacity."""
    E = mat["e0_mpa"]
    lim = mat["dyn_016hz"]
    m_full = k * th
    if dist.size == 0:
        return {"x_max_mm": 0.0, "i_half_mm4": 0.0, "k_avail_over_target": 0.0, "works": False, "strain_full_region": None,
                "e_needed_full_region_mpa": None, "capacity_over_moment_any_h": 0.0, "h_for_strain_full_region_mm": None}
    x_lim = lim * h / th if th > 0 else math.inf
    i_full = float(np.sum(dist ** 2) * dA)
    x_max = float(dist.max())
    i_clip = float(np.sum(np.where(dist <= x_lim, dist, 0.0) ** 2) * dA)
    k_av = E * i_clip / h
    return {"x_max_mm": x_max, "i_half_mm4": i_full, "x_strain_limit_mm": x_lim, "k_avail_nmm_per_rad": k_av,
            "k_avail_over_target": k_av / k, "works": k_av >= k,
            "strain_full_region": th * x_max / h, "e_needed_full_region_mpa": k * h / i_full if i_full > 0 else None,
            "capacity_over_moment_any_h": E * lim * i_full / x_max / m_full if m_full > 0 else None,
            "h_for_strain_full_region_mm": th * x_max / lim}


def region_verdict(x, y, dA, li, mats):
    """Every material and direction on one region; the level is met when one material works in every direction."""
    out = {}
    for name, mat in mats.items():
        per = {d: direction_check(half_coords(x, y, d), dA, li["k"][d], li["th"][d], li["h"], mat) for d in DIRS}
        out[name] = {"directions": per, "works_every_direction": all(p["works"] for p in per.values()),
                     "least_k_avail_over_target": min(p["k_avail_over_target"] for p in per.values())}
    met = [n for n, v in out.items() if v["works_every_direction"]]
    best = max(out, key=lambda n: (out[n]["least_k_avail_over_target"], n))
    e_need = {d: next(iter(out.values()))["directions"][d]["e_needed_full_region_mpa"] for d in DIRS}
    strain = {d: next(iter(out.values()))["directions"][d]["strain_full_region"] for d in DIRS}
    return {"materials": out, "materials_meeting_every_direction": met, "any_ring_works": bool(met),
            "best_material": best, "best_least_k_avail_over_target": out[best]["least_k_avail_over_target"],
            "area_mm2": float(x.size * dA), "e_needed_full_region_mpa": e_need, "edge_strain_full_region": strain,
            "materials_whose_016hz_limit_covers_full_region_strain": {
                d: [n for n, m in mats.items() if strain[d] is not None and strain[d] <= m["dyn_016hz"]] for d in DIRS}}


def circle_needs(li, ri, ro_max, mats):
    """Annulus at the gap height: outer radius needed per material and direction (closed form), its strain, and whether it fits."""
    out = {}
    for name, mat in mats.items():
        per = {}
        for d in DIRS:
            i_req = li["k"][d] * li["h"] / mat["e0_mpa"]
            ro = (8.0 * i_req / math.pi + ri ** 4) ** 0.25
            s = li["th"][d] * ro / li["h"]
            per[d] = {"r_o_needed_mm": ro, "edge_strain": s, "strain_ok": s <= mat["dyn_016hz"], "fits": ro <= ro_max}
        out[name] = {"directions": per, "r_o_needed_max_mm": max(p["r_o_needed_mm"] for p in per.values()),
                     "works": all(p["fits"] and p["strain_ok"] for p in per.values())}
    return out


def bonded_bound(li, ri, ro_max, mats):
    """Bonded annulus (not allowed, G3) at the room: k_bonded / k_target, two-sided, E_b = E0 (1 + c_t S^2)."""
    if ro_max <= ri:
        return {"room_mm": ro_max - ri, "note": "no room: no ring, bonded or not"}
    S = (ro_max - ri) / (2 * li["h"])
    ct = TG["elastomer"]["tilt_coeff"]
    i2 = 2 * annulus_i_half(ri, ro_max)
    out = {"shape_factor": S, "tilt_coeff": ct}
    for name, mat in mats.items():
        eb = mat["e0_mpa"] * (1 + ct * S * S)
        out[name] = {d: eb * i2 / li["h"] / li["k"][d] for d in DIRS}
    return out


def squeeze_share(area, E, h, n_st, cup_area):
    k_r = E * area / h
    k_c = POM["e_mpa"] * cup_area / PIV["cup_t_mm"]
    d = n_st / (k_r + k_c)
    return {"ring_share": k_r / (k_r + k_c), "ring_load_n": k_r * d, "cup_squash_mm": d, "ring_static_strain": d / h,
            "strain_per_0_01_mm_height_error": 0.01 / h, "k_ring_n_per_mm": k_r, "k_cup_n_per_mm": k_c}


# ================================================================================================================ meshes

def mesh_sections(insets_s1=(3.0,)):
    """Distance-transform rasters of the two endplate body sections per level (levels.py's rule, 3 mm inside the face), or None when
    the meshes do not resolve. Returns {level: {"upper": (dist, label), "lower": ...}, "S1@<inset>": ...}."""
    import levels as LV
    from scipy import ndimage
    mesh_dir = LV.REPO / LV.DEFAULT_MESH_DIR
    if LV.mesh_files_missing(mesh_dir):
        return None
    meshes = {}
    for name in LV.OBJ_FILES:
        meshes.update(LV.read_obj(LV.mesh_path(mesh_dir, name)))
    raw = sl.load_json(sl.LEVELS)
    by = {r["level"]: r for r in raw["levels"]}
    out = {}

    def dist_at(label, origin, frame):
        v, f = meshes[LV.VERTEBRA_OBJECTS[label]]
        sec = LV.section_solid(v, f, origin, frame)
        if sec is None:
            return None
        reg = LV.body_region(sec[0])
        if reg is None:
            return None
        return ndimage.distance_transform_edt(reg[0]) * LV.SOLID_GRID_MM

    for lev in [li["level"] for li in level_inputs()]:
        up, lo = lev.split("/")
        lo = (up.rstrip("0123456789") + lo) if lo.isdigit() else ("S" if lo == "S1" else lo)
        disc = by[lev]["disc"]
        c, n, t = np.array(disc["centre_mm"], float), np.array(disc["normal"], float), disc["thickness_mm"]["mean"]
        fr = LV.frame_from_normal(n)
        rec = {"upper": dist_at(up, c + (0.5 * t + LV.ENDPLATE_INSET_MM) * fr[0], fr),
               "lower": dist_at(lo, c - (0.5 * t + LV.ENDPLATE_INSET_MM) * fr[0], fr), "labels": (up, lo)}
        if lo == "S":
            rec["s1_insets"] = {f"{d:g}": dist_at("S", c - (0.5 * t + d) * fr[0], fr) for d in insets_s1}
        out[lev] = rec
    return {"levels": out, "ap_axis": LV.AP_AXIS, "ml_axis": LV.ML_AXIS, "lo": LV.SOLID_LO, "grid": LV.SOLID_GRID_MM,
            "note": "levels.py sections rebuilt from levels.json's rounded disc centre (0.1 mm) and normal (3 decimals): inscribed "
                    "diameters reproduce within about 0.25 mm"}


def mesh_value(ms, dist, ap, ml):
    if dist is None:
        return None
    i = int(round((ap - ms["lo"][0]) / ms["grid"]))
    j = int(round((ml - ms["lo"][1]) / ms["grid"]))
    if not (0 <= i < dist.shape[0] and 0 <= j < dist.shape[1]):
        return 0.0
    return float(dist[i, j])


def mesh_region(ms, lev, ri):
    """Ring region on the mesh basis: both sections at least WALL_MM inside, outside the pivot disc. (x, y, dA) or None."""
    rec = ms["levels"][lev]
    if rec["upper"] is None or rec["lower"] is None:
        return None
    ok = (rec["upper"] >= WALL_MM) & (rec["lower"] >= WALL_MM)
    X, Y = np.meshgrid(ms["ap_axis"], ms["ml_axis"], indexing="ij")
    ok &= X ** 2 + Y ** 2 >= ri * ri
    return X[ok], Y[ok], ms["grid"] ** 2


# ================================================================================================================ part 1: ring

def ring_part(ms):
    cb = carried()
    rp = cb["pivot"]["r_p_mm"]
    ri = rp + PIV["metal_rim_mm"]
    mats = materials()
    j5 = sl.load_json(sl.DATA / "leadcheck.json")["job5_custom_pivot"]["options"][f"{rp:g}"]["levels"]
    j5 = {r["level"]: r for r in j5}
    n_st = cb["standing_squeeze_n"]
    rows = []
    for li in level_inputs():
        lv, lev = li["lv"], li["level"]
        ro_max = min(lv["half_ant"], lv["half_post"]) - WALL_MM
        rec = {"level": lev, "gap_h_mm": li["h"], "range_deg": {d: deg(li["th"][d]) for d in DIRS},
               "target_k_nm_per_deg": {d: li["k"][d] / 1000.0 * math.pi / 180.0 for d in DIRS},
               "moment_full_range_nm": {d: li["k"][d] * li["th"][d] / 1000.0 for d in DIRS},
               "r_i_mm": ri, "circle_r_o_max_mm": ro_max, "circle_radial_room_mm": ro_max - ri,
               "spec_writer_ring_radial_room_mm": j5[lev]["ring_radial_room_mm"],
               "spec_writer_basis": "J5: min(half_ant, half_post) - 1.0 - r_p - 1.0 (1.0 mm beside the dome, not the 1.5 mm metal rim)"}
        rec["circle_needs"] = circle_needs(li, ri, ro_max, mats)
        x, y, dA = footprint_region(lv, ri, oval=False)
        rec["circle"] = region_verdict(x, y, dA, li, mats)
        x, y, dA = footprint_region(lv, ri, oval=True)
        rec["oval_footprint"] = region_verdict(x, y, dA, li, mats)
        rec["oval_footprint"]["squeeze_share"] = {
            n: squeeze_share(rec["oval_footprint"]["area_mm2"], m["e0_mpa"], li["h"], n_st, j5[lev]["projected_area_mm2"]) for n, m in mats.items()}
        rec["bonded_bound_at_circle_room"] = bonded_bound(li, ri, ro_max, mats)
        if ms is not None:
            reg = mesh_region(ms, lev, ri)
            if reg is None:
                rec["oval_mesh"] = {"note": "a section has no body at the disc centre (see pivot.mesh)"}
            else:
                rec["oval_mesh"] = region_verdict(*reg, li, mats)
            d0 = min(mesh_value(ms, ms["levels"][lev]["upper"], 0, 0) or 0.0, mesh_value(ms, ms["levels"][lev]["lower"], 0, 0) or 0.0)
            rec["circle_mesh_r_o_max_mm"] = d0 - WALL_MM
            rec["circle_mesh_radial_room_mm"] = d0 - WALL_MM - ri
        else:
            rec["oval_mesh"] = "not computed: meshes absent"
        bases = [rec["circle"]["any_ring_works"], rec["oval_footprint"]["any_ring_works"]]
        if isinstance(rec["oval_mesh"], dict) and "any_ring_works" in rec["oval_mesh"]:
            bases.append(rec["oval_mesh"]["any_ring_works"])
        rec["any_ring_fits_circle"] = rec["circle"]["any_ring_works"]
        rec["any_ring_fits_oval"] = rec["oval_footprint"]["any_ring_works"] and (
            not isinstance(rec["oval_mesh"], dict) or rec["oval_mesh"].get("any_ring_works", False))
        rows.append(rec)
    return {"r_p_mm": rp, "r_i_mm": ri, "standing_squeeze_n": n_st, "materials": mats, "levels": rows,
            "levels_with_a_circular_ring": [r["level"] for r in rows if r["any_ring_fits_circle"]],
            "levels_with_an_oval_ring": [r["level"] for r in rows if r["any_ring_fits_oval"]],
            "junction_spec_writer_room_mm": [min(r["spec_writer_ring_radial_room_mm"] for r in rows if r["level"] in JUNCTION),
                                             max(r["spec_writer_ring_radial_room_mm"] for r in rows if r["level"] in JUNCTION)],
            "junction_room_with_rim_mm": [min(r["circle_radial_room_mm"] for r in rows if r["level"] in JUNCTION),
                                          max(r["circle_radial_room_mm"] for r in rows if r["level"] in JUNCTION)],
            "junction_target_k_nm_per_deg": [min(min(r["target_k_nm_per_deg"].values()) for r in rows if r["level"] in JUNCTION),
                                             max(max(r["target_k_nm_per_deg"].values()) for r in rows if r["level"] in JUNCTION)]}


# ================================================================================================================ alternatives

def pivot_pressure(lv, rp, n_st, n_pk):
    bs = sl.body_sections()[lv["level"]]
    r = L.pivot_level(lv, rp, n_st, n_pk, bs, {}, {})
    if not r["zone"]:
        return {"zone": False}
    return {"zone": True, "standing_mpa": r["pressure_standing_mpa"], "peak_mpa": r["pressure_peak_mpa"],
            "standing_ok": r["pressure_standing_mpa"] <= POM["long_term_mpa"], "peak_ok": r["peak_ok"],
            "projected_area_mm2": r["projected_area_mm2"]}


def rp_min_for_standing(lv, n_st, lo=7.5, hi=12.0):
    """Smallest r_p (bisection, 0.001 mm) whose standing pressure meets the long-term limit; None if r_p = hi does not."""
    def ok(rp):
        p = pivot_pressure(lv, rp, n_st, n_st)
        return p["zone"] and p["standing_ok"]
    if not ok(hi):
        return None
    while hi - lo > 1e-3:
        mid = 0.5 * (lo + hi)
        if ok(mid):
            hi = mid
        else:
            lo = mid
    return hi


def alt_b(ms):
    cb = carried()
    n_st, n_pk = cb["standing_squeeze_n"], cb["peak_squeeze_n"]
    mats = materials()
    rows = []
    for li in level_inputs():
        if li["level"] not in JUNCTION:
            continue
        lv = li["lv"]
        rec = {"level": li["level"]}
        rmin = rp_min_for_standing(lv, n_st)
        for tag, rp in (("r_p_12", 12.0), ("r_p_10", 10.0), ("r_p_min_standing", rmin)):
            if rp is None:
                rec[tag] = None
                continue
            ri = rp + PIV["metal_rim_mm"]
            ro_max = min(lv["half_ant"], lv["half_post"]) - WALL_MM
            x, y, dA = footprint_region(lv, ri, oval=False)
            xo, yo, dAo = footprint_region(lv, ri, oval=True)
            rv, ov = region_verdict(x, y, dA, li, mats), region_verdict(xo, yo, dAo, li, mats)
            rec[tag] = {"r_p_mm": rp, "pressure": pivot_pressure(lv, rp, n_st, n_pk), "circle_radial_room_mm": ro_max - ri,
                        "circle_any_ring": rv["any_ring_works"], "circle_best": [rv["best_material"], rv["best_least_k_avail_over_target"]],
                        "oval_any_ring": ov["any_ring_works"], "oval_best": [ov["best_material"], ov["best_least_k_avail_over_target"]]}
        rows.append(rec)
    return {"n_standing": n_st, "n_peak": n_pk, "limits_mpa": [POM["long_term_mpa"], SHORT_TERM],
            "limits_tag": "POM long-term 10 MPa [design, unsourced]; short-term 100 MPa recalled, unsourced, / 1.5", "levels": rows}


def alt_c(ring):
    hw = TG["hardware"]
    rows = []
    for li, rr in zip(level_inputs(), ring["levels"]):
        lv = li["lv"]
        radii = {"forward": lv["half_ant"] - WALL_MM, "back": lv["half_post"] - WALL_MM, "side": lv["width"] / 2 - WALL_MM}
        rec = {"level": li["level"]}
        for d in DIRS:
            k, th = li["k"][d], li["th"][d]
            per = {}
            for tag, r in (("outline_extreme", radii[d]), ("circle_mid_room", rr["r_i_mm"] + rr["circle_radial_room_mm"] / 2)):
                if tag == "circle_mid_room" and rr["circle_radial_room_mm"] <= 0:
                    per[tag] = None
                    continue
                kt = k / (2 * r * r)
                per[tag] = {"radius_mm": r, "spring_rate_n_per_mm": k / (r * r), "spring_force_full_n": k * th / r, "travel_full_mm": th * r,
                            "tie_rate_each_n_per_mm": kt, "tie_preload_each_n": kt * th * r, "tie_added_squeeze_n": 2 * kt * th * r}
            rec[d] = per
        rows.append(rec)
    ds = hw["disc_spring_16"]
    return {"levels": rows,
            "round1_rows_for_scale": {"die_spring_16_red_25": hw["die_spring_16_red_25"], "die_spring_16_blue_38": hw["die_spring_16_blue_38"],
                                      "disc_spring_16": {**ds, "rate_n_per_mm_derived": ds["force_n"] / ds["travel_mm"]},
                                      "source": "targets.json hardware (" + hw["source"] + "), round 1; quoted for scale, not sized"},
            "note": "first-cut rates only; no catalogue sizing, no fit check of the spring bodies or tie anchors"}


def alt_d(ring):
    cb = carried()
    fd0, lay, rho, _ = L.family_any(f"B_custom_core@{cb['pivot']['r_p_mm']:g}")
    lvls = L.lvls_()
    idx = [i for i, lv in enumerate(lvls) if lv["level"] in JUNCTION]
    ach = []
    for r in ring["levels"]:
        if r["level"] in JUNCTION:
            ach.append(max(min(v["least_k_avail_over_target"], 1.0) for v in r["circle"]["materials"].values()))
    s_ach = min(ach)
    scales = list(STIFF_SCALES)
    if 0.0 < s_ach < 1.0 and all(abs(s_ach - s) > 1e-6 for s in scales):
        scales.append(s_ach)
    every = [min(1.0, r["oval_footprint"]["best_least_k_avail_over_target"]) for r in ring["levels"]]
    rows = []
    for s in scales + ["every_level_oval_footprint_best"]:
        fd = copy.deepcopy(fd0)
        fac = np.array(every) if isinstance(s, str) else np.array([s if i in idx else 1.0 for i in range(len(lvls))])
        for ax in ("fe", "lat"):
            for kk in ("kj_pos", "kj_neg"):
                fd[ax][kk] = np.array(fd[ax][kk], float) * fac
        an = C.Analysis(lvls, fd, rho)
        pre = C.preload_set(lvls, fd, cb["preload"]["front"], cb["preload"]["side"])
        try:
            ev = C.eval_point(an, pre)
            ev.pop("_rows", None)
            g2 = L.g2_readings(an, pre)
            rows.append({"scale": s, "m1_worst_level_error_loaded_deg": ev["worst_level_error_deg"], "m1_at": ev["worst_level_error_at"],
                         "m1_worst_level_error_unloaded_deg": ev["unloaded_shape"]["worst_deviation_deg"],
                         "m2_largest_jump_deg": ev["largest_jump_deg"], "nod_gov_upright_deg": ev["nod_gov_upright_deg"],
                         "nod_gov_mid_deg": ev["nod_gov_mid_deg"], "nod_walk_p95_unsealed_deg": ev["nod_walk_p95_deg"],
                         "g2_as_written": g2["as_written"]["pass"], "g2_hold_pitch_p95": g2["hold_pitch_p95"]["pass"],
                         "max_residual": ev["max_residual"]})
        except Exception as e:                                    # reported, not hidden
            rows.append({"scale": s, "error": f"{type(e).__name__}: {e}"})
    return {"junction_levels": JUNCTION, "scales": scales, "achievable_scale_in_circle_room": s_ach, "rows": rows,
            "every_level_scales_oval_footprint_best": every,
            "preload": cb["preload"], "basis": "column.py eval_point at the carried preload; only the junction ring stiffness changes"}


# ================================================================================================================ part 2: pivot fit

def sections():
    raw = sl.load_json(sl.LEVELS)
    vert = {v["vertebra"]: v for v in raw["vertebrae"]}
    sac = raw["column"]["sacrum"]["body_section"]
    out = {}
    for li in level_inputs():
        up, lo = li["level"].split("/")
        lo = (up.rstrip("0123456789") + lo) if lo.isdigit() else lo
        a = vert[up]["body_section"]["lower_endplate"]
        b = sac["upper_endplate"] if lo == "S1" else vert[lo]["body_section"]["upper_endplate"]
        out[li["level"]] = {"upper": {"from": f"{up} lower endplate", "d_mm": a["inscribed_diameter_mm"],
                                      "c": [a["inscribed_centre_ap_mm"], a["inscribed_centre_ml_mm"]]},
                            "lower": {"from": f"{lo} upper endplate", "d_mm": b["inscribed_diameter_mm"],
                                      "c": [b["inscribed_centre_ap_mm"], b["inscribed_centre_ml_mm"]]}}
    return out


def verdict(lo, hi, exact=None):
    if exact is not None:
        return "pass" if exact >= 0 else "fail"
    if lo >= 0:
        return "pass"
    if hi < 0:
        return "fail"
    return "indeterminate"


def levers_for(li, d_ap, d_ml):
    b, f, s = li["back_lever"], li["front_lever"], li["side_lever"]
    rho = f / b
    return {"d_ap_mm": d_ap, "d_ml_mm": d_ml, "back_lever_mm": b + d_ap, "front_lever_mm": f - d_ap, "ratio_if_tubes_stay": (f - d_ap) / (b + d_ap),
            "ratio_carried": rho, "front_tube_move_to_keep_ratio_mm": (1 + rho) * d_ap, "or_back_tube_move_to_keep_ratio_mm": (1 + 1 / rho) * d_ap,
            "side_levers_if_tubes_stay_mm": [s - d_ml, s + d_ml], "side_tube_move_mm": d_ml,
            "front_boss_after_front_tube_move_mm": li["front_boss"] + (1 + rho) * d_ap}


def pivot_part(ms):
    cb = carried()
    rp = cb["pivot"]["r_p_mm"]
    need = rp + PIV["metal_rim_mm"]
    need_wall = rp + R2["fit"]["pivot_wall_mm"]
    secs = sections()
    rows = []
    for li in level_inputs():
        lev = li["level"]
        s = secs[lev]
        rec = {"level": lev, "sections": s, "need_radius_metal_rim_mm": need, "need_radius_printed_wall_mm": need_wall}
        # (i) disc centre, levels.json bounds
        lo_i = min(x["d_mm"] / 2 - math.hypot(*x["c"]) - need for x in s.values())
        hi_i = min(x["d_mm"] / 2 - need for x in s.values())
        # (ii) limiting section's inscribed centre
        lim_key = min(s, key=lambda k: (s[k]["d_mm"], k))
        oth = "lower" if lim_key == "upper" else "upper"
        cst = s[lim_key]["c"]
        lo_ii = min(s[lim_key]["d_mm"] / 2 - need, s[oth]["d_mm"] / 2 - math.dist(cst, s[oth]["c"]) - need)
        hi_ii = min(s[lim_key]["d_mm"] / 2 - need, s[oth]["d_mm"] / 2 - need)
        rec["diameter_only_margin_mm"] = (min(x["d_mm"] for x in s.values()) - 2 * need)
        rec["i_disc_centre"] = {"margin_bounds_mm": [lo_i, hi_i]}
        rec["ii_inscribed_centre"] = {"limiting_section": s[lim_key]["from"], "at": cst, "margin_bounds_mm": [lo_ii, hi_ii],
                                      "levers": levers_for(li, cst[0], cst[1])}
        ex_i = ex_ii = None
        if ms is not None:
            m = ms["levels"][lev]
            du, dl = m["upper"], m["lower"]
            vals = {"disc_centre": [mesh_value(ms, du, 0, 0), mesh_value(ms, dl, 0, 0)],
                    "upper_inscribed_centre": [mesh_value(ms, du, *s["upper"]["c"]), mesh_value(ms, dl, *s["upper"]["c"])],
                    "lower_inscribed_centre": [mesh_value(ms, du, *s["lower"]["c"]), mesh_value(ms, dl, *s["lower"]["c"])]}
            mesh = {k: {"clearance_upper_lower_mm": v, "margin_mm": (min(v) - need) if None not in v else None} for k, v in vals.items()}
            if du is not None and dl is not None:
                both = np.minimum(du, dl)
                i, j = np.unravel_index(int(np.argmax(both)), both.shape)
                bp = [float(ms["ap_axis"][i]), float(ms["ml_axis"][j])]
                mesh["best_point"] = {"at": bp, "clearance_mm": float(both[i, j]), "margin_mm": float(both[i, j]) - need,
                                      "levers": levers_for(li, bp[0], bp[1]), "r_p_max_with_rim_mm": float(both[i, j]) - PIV["metal_rim_mm"]}
            mesh["r_p_max_with_rim_at_disc_centre_mm"] = (min(vals["disc_centre"]) - PIV["metal_rim_mm"]) if None not in vals["disc_centre"] else None
            if "s1_insets" in m:
                mesh["s1_insets"] = {}
                for ins, dd in m["s1_insets"].items():
                    if dd is None:
                        mesh["s1_insets"][ins] = None
                        continue
                    i, j = np.unravel_index(int(np.argmax(dd)), dd.shape)
                    mesh["s1_insets"][ins] = {"clearance_at_disc_centre_mm": mesh_value(ms, dd, 0, 0),
                                              "margin_at_disc_centre_mm": mesh_value(ms, dd, 0, 0) - need,
                                              "largest_clearance_mm": float(dd.max()), "at": [float(ms["ap_axis"][i]), float(ms["ml_axis"][j])]}
            rec["mesh"] = mesh
            ex_i = mesh["disc_centre"]["margin_mm"]
            ex_ii = mesh["lower_inscribed_centre" if lim_key == "lower" else "upper_inscribed_centre"]["margin_mm"]
        else:
            rec["mesh"] = "not computed: meshes absent"
        rec["i_disc_centre"]["margin_exact_mm"] = ex_i
        rec["i_disc_centre"]["verdict"] = verdict(lo_i, hi_i, ex_i)
        rec["ii_inscribed_centre"]["margin_exact_mm"] = ex_ii
        rec["ii_inscribed_centre"]["verdict"] = verdict(lo_ii, hi_ii, ex_ii)
        rows.append(rec)
    out = {"r_p_mm": rp, "metal_rim_mm": PIV["metal_rim_mm"], "levels": rows,
           "levels_failing_i": [r["level"] for r in rows if r["i_disc_centre"]["verdict"] != "pass"],
           "levels_failing_ii": [r["level"] for r in rows if r["ii_inscribed_centre"]["verdict"] != "pass"],
           "worst_margin_i_bounds_mm": [min(r["i_disc_centre"]["margin_bounds_mm"][0] for r in rows), min(r["i_disc_centre"]["margin_bounds_mm"][1] for r in rows)]}
    if ms is not None:
        out["worst_margin_i_exact_mm"] = min(r["i_disc_centre"]["margin_exact_mm"] for r in rows)
        out["worst_margin_i_exact_at"] = min(rows, key=lambda r: r["i_disc_centre"]["margin_exact_mm"])["level"]
        out["worst_margin_ii_exact_mm"] = min(r["ii_inscribed_centre"]["margin_exact_mm"] for r in rows)
        out["worst_margin_best_point_mm"] = min(r["mesh"]["best_point"]["margin_mm"] for r in rows if "best_point" in r["mesh"])
        out["levels_failing_best_point"] = [r["level"] for r in rows if "best_point" not in r["mesh"] or r["mesh"]["best_point"]["margin_mm"] < 0]
    return out


# ================================================================================================================ reconcile

def reconcile():
    lc = sl.load_json(sl.DATA / "leadcheck.json")
    b = lc["carried"]["B_custom_core"]
    pp = b["gates"]["G5"]["components"]["pivot_pressure"]
    sel = b["pivot"]["at_carried_squeeze"]
    j5 = lc["job5_custom_pivot"]
    tw = sl.load_json(sl.DATA / "twist.json")["options"]["base_yaw"]
    pa = sl.load_json(sl.DATA / "parts.json")
    yaw = pa["addons"]["base_yaw_bearing"]["rows"][0]
    return {
        "i_pivot_peak_pressure": {
            "gate_full_solve": {"peak_mpa": pp["peak_mpa"], "standing_mpa": pp["standing_mpa"], "peak_squeeze_n": b["peak_squeeze_n"],
                                "standing_squeeze_n": b["standing_squeeze_n"], "r_p_mm": b["pivot"]["r_p_mm"],
                                "key": "leadcheck.json carried.B_custom_core.gates.G5.components.pivot_pressure",
                                "basis": "gates_row: the full solve's peak squeeze (largest N over every hold, side hold and walking p95 case) over J5's "
                                         "full-tilt projected area, worst level"},
            "selection_estimate": {"peak_mpa": sel["largest_peak_pressure_mpa"], "standing_mpa": sel["largest_standing_pressure_mpa"],
                                   "peak_squeeze_n": b["pivot"]["squeeze_used_n"][1], "standing_squeeze_n": b["pivot"]["squeeze_used_n"][0],
                                   "r_p_mm": b["pivot"]["r_p_mm"], "key": "leadcheck.json carried.B_custom_core.pivot.at_carried_squeeze",
                                   "basis": "carry_B's r_p re-choice: column.py quick_peak's estimate of the peak squeeze, same areas"},
            "quote": "the gate figure: 13.97 MPa peak at 3110 N and 9.64 MPa standing at 2782 N, r_p 12, against 66.7 and 10 MPa; the 16.0 MPa "
                     "figure is the selection loop's estimate at quick_peak's 3562 N and is not a design value"},
        "ii_r_p_14_vs_12": {
            "job5_chosen_r_p_mm": j5["chosen_r_p_mm"], "job5_n_standing": j5["n_standing"], "job5_n_peak": j5["n_peak"], "job5_flag": j5["chosen_flag"],
            "carried_r_p_mm": b["pivot"]["r_p_mm"], "carried_r_p_history": b["pivot"]["r_p_history"], "carried_standing_n": b["standing_squeeze_n"],
            "explanation": "job5() runs J5's declared rule at column.json's B design point (standing 4010 N, peak 4126 N: G2 sized at the 85.8 N m "
                           "p95 bound without a core) and gives r_p 14 (least-bad). That r_p is used by job 2's pivot friction, job 4's core "
                           "checks and the J3 rows. carry_B starts from it, sizes L2's preload (2782 N standing), re-runs the same rule at L2's own "
                           "standing and quick_peak squeeze (pivot_options), gets r_p 12, and repeats until r_p repeats (history [14, 12]). r_p 12 "
                           "applies to L2 and to every carried.B_custom_core number; r_p 14 applies to job2/job3/job4/job5 rows only."},
        "iii_base_yaw_bearing": {
            "twist_json": {"bearing": tw["bearing"], "loads": tw["loads_on_bearing"],
                           "row": "hardware.md section 3: McMaster 2010N12 high-load face-mount crossed roller, 20 x 70 x 12 mm, 1700 / 1850 lbf "
                                  "(8.2 kN), price not shown (S45, fetch-summary); moment rating unsourced"},
            "parts_json_before": {"name": "SKF 61806 thin-section ball bearing",
                                  "row": "hardware.md section 3: SKF 61806 thin deep-groove ball bearing, 30 x 42 x 7 mm, C 4.1 kN, C0 2.9 kN radial, "
                                         "GBP 28.16 (RS UK, S42, fetch-summary); hardware.md: axial static about 0.5 C0 (recalled, unsourced)"},
            "parts_json_now": {"name": yaw["name"], "unit_mass_g": yaw["unit_mass_g"], "unit_price": yaw["unit_price"]},
            "consistent_with_twist": "McMaster 2010N12: twist.py states the base-yaw loads (288 N axial, 142.7 N m bend, 65.6 N m side, 16.9 N m "
                                     "twist) against it; a single thin deep-groove ball bearing has no stated moment rating either and hardware.md "
                                     "itself says the 61806 cannot carry the squeeze axially. parts.py changed to the 2010N12 row (price unsourced)."}}


# ================================================================================================================ run and tables

def run():
    ms = mesh_sections(S1_INSETS)
    ring = ring_part(ms)
    out = {"schema": "dg-006-ringfit/1", "rules": __doc__.split("RULES")[1].strip(), "mesh_available": ms is not None,
           "mesh_note": ms["note"] if ms else "meshes absent: mesh blocks not computed",
           "constants": {"wall_mm": WALL_MM, "grid_mm": GRID_MM, "stiffness_scales": STIFF_SCALES, "s1_insets_mm": S1_INSETS,
                         "metal_rim_mm": PIV["metal_rim_mm"], "pom_e_mpa": POM["e_mpa"], "pom_e_tag": "recalled, unsourced",
                         "junction_levels": JUNCTION},
           "ring": ring, "alternatives": {"a_oval": "see ring.levels[].oval_footprint and oval_mesh", "b_smaller_r_p": alt_b(ms), "c_springs_ties": alt_c(ring),
                                          "d_lower_junction_stiffness": alt_d(ring)},
           "pivot": pivot_part(ms), "reconcile": reconcile()}
    return out


def f(x, n=1):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return "yes" if x else "no"
    return f"{x:.{n}f}"


def T(head, rows):
    return ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]


def tables(o):
    r = o["ring"]
    Lx = ["# dg-006 ring room and real-centre pivot fit (ringfit.py)", "",
          f"Carried L2: r_p {f(r['r_p_mm'], 0)} mm, pivot envelope r_i = r_p + 1.5 mm rim = {f(r['r_i_mm'], 1)} mm, standing squeeze "
          f"{f(r['standing_squeeze_n'], 0)} N. Ring unbonded, one-sided, E_c = E0; full-range edge strain against the 0.16 Hz limit. Meshes: "
          f"{'used' if o['mesh_available'] else 'absent'}.", "", "## 1. Ring per level", ""]
    rows = []
    for x in r["levels"]:
        kk = x["target_k_nm_per_deg"]
        rows.append([x["level"], f(x["gap_h_mm"], 1), "/".join(f(kk[d], 1) for d in DIRS), "/".join(f(x["moment_full_range_nm"][d], 1) for d in DIRS),
                     f(x["spec_writer_ring_radial_room_mm"], 1), f(x["circle_radial_room_mm"], 1), f(x.get("circle_mesh_radial_room_mm"), 1),
                     f(x["circle_needs"]["95A"]["r_o_needed_max_mm"], 1), f(x["circle_needs"]["60D"]["r_o_needed_max_mm"], 1),
                     f"{x['circle']['best_material']} {f(x['circle']['best_least_k_avail_over_target'], 2)}",
                     f"{x['oval_footprint']['best_material']} {f(x['oval_footprint']['best_least_k_avail_over_target'], 2)}",
                     (f"{x['oval_mesh']['best_material']} {f(x['oval_mesh']['best_least_k_avail_over_target'], 2)}" if isinstance(x["oval_mesh"], dict) and "best_material" in x["oval_mesh"] else "-"),
                     "yes" if x["any_ring_fits_circle"] else "no", "yes" if x["any_ring_fits_oval"] else "no"])
    Lx += T(["Level", "Gap h mm", "Target k fwd/back/side N m/deg", "M full fwd/back/side N m", "Room, spec writer mm", "Room with rim mm",
             "Room with rim, mesh mm", "r_o needed 95A mm", "r_o needed 60D mm", "Circle: best k_avail/k", "Oval footprint: best", "Oval mesh: best",
             "Any circular ring", "Any oval ring"], rows)
    Lx += ["", "k_avail/k: the least over the three directions of the stiffness a ring can give inside the strain limit at the gap height, "
           "over the target (1.00 = met). r_o needed: closed-form annulus outer radius for the stiffest direction at the gap height.", ""]
    rows = []
    for x in r["levels"]:
        ov = x["oval_footprint"]
        rows.append([x["level"], "/".join(f(ov["edge_strain_full_region"][d], 3) for d in DIRS),
                     "/".join(f(ov["e_needed_full_region_mpa"][d], 0) for d in DIRS),
                     "; ".join(f"{d}: {', '.join(v) or 'none'}" for d, v in ov["materials_whose_016hz_limit_covers_full_region_strain"].items()),
                     f(ov["squeeze_share"]["90A"]["ring_share"] * 100, 2), f(ov["squeeze_share"]["90A"]["ring_static_strain"], 4),
                     f(ov["squeeze_share"]["90A"]["strain_per_0_01_mm_height_error"], 4)])
    Lx += T(["Level", "Oval: edge strain at full range fwd/back/side", "E needed over the whole oval at gap h, MPa", "Materials whose 0.16 Hz limit covers that strain",
             "Ring squeeze share % (90A)", "Ring static strain (90A)", "Strain per 0.01 mm height error"], rows)
    b = o["alternatives"]["b_smaller_r_p"]
    Lx += ["", f"## 2. Alternative (b): smaller r_p at T9/10..T12/L1 (standing {f(b['n_standing'], 0)} N, peak {f(b['n_peak'], 0)} N; limits "
           f"{f(b['limits_mpa'][0], 0)} / {f(b['limits_mpa'][1], 1)} MPa, {b['limits_tag']})", ""]
    rows = []
    for x in b["levels"]:
        for tag in ("r_p_12", "r_p_10", "r_p_min_standing"):
            v = x[tag]
            if v is None:
                rows.append([x["level"], tag, "-", "-", "-", "-", "-", "-"])
                continue
            p = v["pressure"]
            rows.append([x["level"], tag, f(v["r_p_mm"], 2), f(p.get("standing_mpa"), 2), f(p.get("peak_mpa"), 2), f(v["circle_radial_room_mm"], 2),
                         f"{v['circle_best'][0]} {f(v['circle_best'][1], 2)}", f"{v['oval_best'][0]} {f(v['oval_best'][1], 2)}"])
    Lx += T(["Level", "Case", "r_p mm", "p standing MPa", "p peak MPa", "Circle room mm", "Circle best k_avail/k", "Oval best k_avail/k"], rows)
    c = o["alternatives"]["c_springs_ties"]
    Lx += ["", "## 3. Alternative (c): springs or tie pairs, first-cut rate at the outline's extreme on the closing side", ""]
    rows = []
    for x in c["levels"]:
        rows.append([x["level"]] + [f"{f(x[d]['outline_extreme']['radius_mm'], 1)} / {f(x[d]['outline_extreme']['spring_rate_n_per_mm'], 0)} / "
                                    f"{f(x[d]['outline_extreme']['spring_force_full_n'], 0)} / {f(x[d]['outline_extreme']['travel_full_mm'], 2)} / "
                                    f"{f(x[d]['outline_extreme']['tie_added_squeeze_n'], 0)}" for d in DIRS])
    Lx += T(["Level", "fwd: r mm / spring N/mm / force N / travel mm / tie squeeze N", "back", "side"], rows)
    s = c["round1_rows_for_scale"]
    Lx += ["", f"For scale (round 1 rows, not sized): die spring 16 red 25 {s['die_spring_16_red_25']['rate_n_mm']} N/mm, long life "
           f"{s['die_spring_16_red_25']['long_life_n']} N; disc spring 16 {s['disc_spring_16']['force_n']} N at {s['disc_spring_16']['travel_mm']} mm "
           f"({f(s['disc_spring_16']['rate_n_per_mm_derived'], 0)} N/mm).", ""]
    d = o["alternatives"]["d_lower_junction_stiffness"]
    Lx += [f"## 4. Alternative (d): junction ring stiffness scaled (carried preload; achievable scale in the circular room {f(d['achievable_scale_in_circle_room'], 3)})", ""]
    rows = []
    for x in d["rows"]:
        if "error" in x:
            rows.append([(x["scale"] if isinstance(x["scale"], str) else f(x["scale"], 3)), x["error"]] + ["-"] * 6)
            continue
        rows.append([(x["scale"] if isinstance(x["scale"], str) else f(x["scale"], 3)), f(x["m1_worst_level_error_loaded_deg"], 2), x["m1_at"], f(x["m1_worst_level_error_unloaded_deg"], 2),
                     f(x["m2_largest_jump_deg"], 2), f"{f(x['nod_gov_upright_deg'], 2)} / {f(x['nod_gov_mid_deg'], 2)}", f(x["nod_walk_p95_unsealed_deg"], 2),
                     f"{'pass' if x['g2_as_written'] else 'FAIL'} / {'pass' if x['g2_hold_pitch_p95'] else 'FAIL'}"])
    Lx += T(["Scale", "m1 loaded deg", "at", "m1 unloaded deg", "m2 jump deg", "Nod gov upright / mid deg", "Nod walk p95 deg", "G2 as written / hold_pitch"], rows)
    p = o["pivot"]
    Lx += ["", f"## 5. Pivot fit with real centres (r_p {f(p['r_p_mm'], 0)} + {f(p['metal_rim_mm'], 1)} mm rim; need radius {f(p['r_p_mm'] + p['metal_rim_mm'], 1)} mm)", ""]
    rows = []
    for x in p["levels"]:
        m = x["mesh"] if isinstance(x["mesh"], dict) else {}
        bp = m.get("best_point") or {}
        lv = x["ii_inscribed_centre"]["levers"]
        rows.append([x["level"], f(x["diameter_only_margin_mm"] / 2, 2), "{} to {}".format(*(f(v, 2) for v in x["i_disc_centre"]["margin_bounds_mm"])),
                     f(x["i_disc_centre"]["margin_exact_mm"], 2), x["i_disc_centre"]["verdict"],
                     "[{}, {}]".format(*(f(v, 1) for v in x["ii_inscribed_centre"]["at"])),
                     "{} to {}".format(*(f(v, 2) for v in x["ii_inscribed_centre"]["margin_bounds_mm"])), f(x["ii_inscribed_centre"]["margin_exact_mm"], 2),
                     x["ii_inscribed_centre"]["verdict"],
                     f"{f(lv['back_lever_mm'], 1)} / {f(lv['front_lever_mm'], 1)} / {f(lv['ratio_if_tubes_stay'], 3)} / {f(lv['front_tube_move_to_keep_ratio_mm'], 1)}",
                     ("[{}, {}] {}".format(f(bp["at"][0], 1), f(bp["at"][1], 1), f(bp["margin_mm"], 2)) if bp else "-"),
                     f(m.get("r_p_max_with_rim_at_disc_centre_mm"), 2)])
    Lx += T(["Level", "Diameter-only margin mm (radial)", "(i) disc centre, levels.json bounds mm", "(i) mesh exact mm", "(i)", "(ii) at [ap, ml] mm",
             "(ii) bounds mm", "(ii) mesh exact mm", "(ii)", "(ii) back / front lever mm, ratio if tubes stay, front tube move to keep ratio mm",
             "Best point [ap, ml], margin mm", "r_p max with rim at disc centre mm"], rows)
    s1 = next((x for x in p["levels"] if x["level"] == "L5/S1"), None)
    if s1 and isinstance(s1["mesh"], dict) and s1["mesh"].get("s1_insets"):
        Lx += ["", "S1 sections below the face: " + "; ".join(
            f"{k} mm: clearance at the disc centre {f(v['clearance_at_disc_centre_mm'], 2)} mm (margin {f(v['margin_at_disc_centre_mm'], 2)}), "
            f"largest {f(v['largest_clearance_mm'], 2)} mm at [{f(v['at'][0], 1)}, {f(v['at'][1], 1)}]" for k, v in s1["mesh"]["s1_insets"].items() if v), ""]
    rc = o["reconcile"]
    Lx += ["", "## 6. Reconciliations", "",
           f"(i) Pivot pressure: gate {f(rc['i_pivot_peak_pressure']['gate_full_solve']['peak_mpa'], 2)} MPa peak at "
           f"{f(rc['i_pivot_peak_pressure']['gate_full_solve']['peak_squeeze_n'], 0)} N (full solve); selection estimate "
           f"{f(rc['i_pivot_peak_pressure']['selection_estimate']['peak_mpa'], 2)} MPa at {f(rc['i_pivot_peak_pressure']['selection_estimate']['peak_squeeze_n'], 0)} N "
           f"(quick_peak). Quote: {rc['i_pivot_peak_pressure']['quote']}.", "",
           f"(ii) r_p: {rc['ii_r_p_14_vs_12']['explanation']}", "",
           f"(iii) Base-yaw bearing: {rc['iii_base_yaw_bearing']['consistent_with_twist']}", ""]
    return "\n".join(Lx) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    out = C.rnd(run(), 4)
    d = Path(a.out) if a.out else sl.DATA
    d.mkdir(parents=True, exist_ok=True)
    for name, text in (("ringfit.json", C.dumps(out) + "\n"), ("ringfit_tables.md", tables(out))):
        tmp = d / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, d / name)
    print(f"ringfit.json and ringfit_tables.md written to {d}")


if __name__ == "__main__":
    main()
