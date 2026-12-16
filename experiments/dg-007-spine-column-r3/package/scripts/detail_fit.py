"""dg-007 detail, jobs 1 and 2: the pivot seat moved to fit the real outline, and the lever layout rerun around the moved pivots.

Imported by detail.py. Round 2 code by import: ringfit.py (pivot_part, the before figures), column.py (matched_layout, family, eval_point),
leadcheck.py (core_fd, carried_eval, nod_bars, reversal_check_fast, pivot_level, grid_candidates, meets_floor).

RULES (written before the runs)
 F1 Sections: detail_geom.level_sections(): 3 mm inside the endplate face (round 2), the face being the bone face at the disc centre
    when it lies more than 1.0 mm [design] beyond the mean disc plane (dished or sloping endplates; recorded per face). Round 2's basis
    (mean plane + 3 mm) is reported beside it as `basis_r2`.
 F2 Needs. Lower vertebra (cup side): r_p + rim + wall. Upper vertebra (dome side): the dome's footprint where it meets the endplate face,
    sqrt(r_p^2 - (t/2)^2), + a 1.0 mm plate lip [design: a shoulder that locates the dome plate in its pocket] + wall. Wall = 1.0 mm
    [design: two FDM perimeters of a 0.4 mm nozzle at 0.45 mm line width, rounded up, so the print closes round the metal seat]. Round 2
    applied the cup need to both faces; that figure is reported too (`need_r2_both_faces`).
 F3 Position: ml 0 (brief); ap from -6 to +6 mm in 0.25 mm steps (the raster); the smallest |ap| that fits (ties forward), so the
    levers move least. (Changed after the first run: the largest-margin position moved L5/S1 4.25 mm back, cut its back lever from 46.4
    to 42.2 mm and raised the sealed walking nod to 1.34 deg against the 1.0 bar; that position is still reported, `largest_margin_same_seat`.) Clearance = distance transform of the body section (round 2's body_region), so the outline is real.
 F4 Seat change when the best ap still fails, in this order [design: cheapest first]: (a) rim 1.5 -> 1.25 -> 1.0 mm while the rim's hoop
    stress p r_p / rim at the peak pivot pressure stays <= yield / 1.5 (6061); (b) then r_p down in 0.25 mm steps until it fits; the
    pivot pressure at that r_p (round 2's J5 areas, leadcheck.pivot_level) is reported against POM 10 MPa [design, unsourced] and
    66.7 MPa short-term / 1.5 (round 2).
 F5 Levers: round 2's ratio-matched rule (column.matched_layout) with every window measured from the moved pivot (back window
    [lamina - 2, tip - 12] + d, front boss 3 to 10 mm ahead of the rim, so the front lever from the pivot = rim + boss - d), rho fixed at
    0.57 (the brief). If a level's window is empty at 0.57 the shortfall is reported; the ratio is not changed. Side levers unchanged
    (width / 2 + 6), side tubes moved forward with the pivot (on the bend axis). The free rho on round 2's grid is reported only.
 F6 Headline rerun: round 2's carried column (family B, ring T_full 1200 as the stand-in stiffness element, r_p 12, 16 x 13 core) with
    the new levers, at (i) round 2's own preload rule J6 (least grid preload meeting the 300 N floor, both nod bars and zero dead band),
    and (ii) front 1300 / side 300 N with the back preload from the standing balance (column.preload_set), the old point's rule.
"""
from __future__ import annotations

import copy
import math

import numpy as np

import detail_geom as DG
import column as C
import leadcheck as L
import ringfit as RF
import spinelib as sl

R2 = sl.targets()["r2"]
PIV = R2["leadcheck"]["pivot_custom"]
POM = PIV["pom"]
AL = R2["leadcheck"]["core"]["al_6061_t6"]

WALL_MM = 1.0
PLATE_LIP_MM = 1.0
AP_RANGE = (-6.0, 6.0, 0.25)
RIM_STEPS = [1.5, 1.25, 1.0]
RP0 = 12.0
RHO = 0.57


def need_lower(rp, rim):
    return rp + rim + WALL_MM


def need_upper(rp, t):
    return math.sqrt(max(rp * rp - (t / 2) ** 2, 0.0)) + PLATE_LIP_MM + WALL_MM


def margins_at(secs, lev, ap, rp, rim, t):
    u = DG.val(secs[lev]["upper"]["d_body"], ap, 0.0)
    lo = DG.val(secs[lev]["lower"]["d_body"], ap, 0.0)
    return {"clear_upper_mm": u, "clear_lower_mm": lo, "margin_upper_mm": u - need_upper(rp, t), "margin_lower_mm": lo - need_lower(rp, rim),
            "margin_mm": min(u - need_upper(rp, t), lo - need_lower(rp, rim)),
            "margin_r2_need_both_faces_mm": min(u, lo) - (rp + rim)}


def best_ap(secs, lev, rp, rim, t, mode="least_move"):
    """mode 'largest_margin': the ap with the largest least margin (ties to the smaller |ap|). mode 'least_move': the smallest |ap| whose
    margin is >= 0 (ties to forward), else the largest-margin ap."""
    a0, a1, st = AP_RANGE
    aps = [a0 + k * st for k in range(int(round((a1 - a0) / st)) + 1)]
    ms = {ap: margins_at(secs, lev, ap, rp, rim, t) for ap in aps}
    best = max(aps, key=lambda a: (round(ms[a]["margin_mm"], 6), -abs(a)))
    if mode == "least_move":
        ok = sorted((a for a in aps if ms[a]["margin_mm"] >= 0), key=lambda a: (abs(a), -a))
        if ok:
            return ok[0], ms[ok[0]]
    return best, ms[best]


def pressure_rows(rp, n_st, n_pk):
    lvls = L.lvls_()
    bs = sl.body_sections()
    return {lv["level"]: L.pivot_level(lv, rp, n_st, n_pk, bs[lv["level"]], {}, {}) for lv in lvls}


def seat_candidates():
    """F4 order: rim 1.25, rim 1.0 at r_p 12, then r_p down in 0.25 mm steps at rim 1.0."""
    out = [(RP0, r) for r in RIM_STEPS[1:]]
    rp = RP0
    while rp > 9.0:
        rp -= 0.25
        out.append((rp, RIM_STEPS[-1]))
    return out


def hoop(p_mpa, rp, rim):
    return p_mpa * rp / rim


def fit(n_st, n_pk, secs_r2=None):
    """Job 1. Returns per-level before / after and the chosen seat."""
    secs = DG.level_sections()
    lg = DG.level_geo()
    rows = []
    p12 = pressure_rows(RP0, n_st, n_pk)
    for lev in DG.MOVING:
        t = lg[lev]["t"]
        before = margins_at(secs, lev, 0.0, RP0, 1.5, t)
        rec = {"level": lev, "faces": secs[lev]["faces"], "before_disc_centre": before}
        if secs_r2 is not None:
            rec["before_disc_centre_basis_r2"] = margins_at(secs_r2, lev, 0.0, RP0, 1.5, t)
        ap, m = best_ap(secs, lev, RP0, 1.5, t)
        rec["moved_same_seat"] = {"ap_mm": ap, **m}
        apL, mL = best_ap(secs, lev, RP0, 1.5, t, "largest_margin")
        rec["largest_margin_same_seat"] = {"ap_mm": apL, **mL}
        chosen = {"r_p_mm": RP0, "rim_mm": 1.5, "ap_mm": ap, **m, "change": "none: the move alone fits"}
        if m["margin_mm"] < 0:
            chosen["change"] = "nothing on the list fits"
            pk = p12[lev]["pressure_peak_mpa"]
            for rp, rim in seat_candidates():
                if hoop(pk * (RP0 / rp) ** 2, rp, rim) > AL["yield_mpa"] / 1.5:
                    continue
                ap2, m2 = best_ap(secs, lev, rp, rim, t)
                if m2["margin_mm"] >= 0:
                    chosen = {"r_p_mm": rp, "rim_mm": rim, "ap_mm": ap2, **m2,
                              "change": f"rim {rim:g} mm" + (f" and r_p {rp:g} mm" if rp != RP0 else "")}
                    break
        if lev == "L5/S1":
            rec["s1_drop"] = s1_drop_options(t)
            ok = [o for o in rec["s1_drop"]["options"] if o["margin_mm"] >= 0 and abs(o["ap_mm"]) <= S1_DROP_AP_MAX]
            if ok and abs(chosen["ap_mm"]) > S1_DROP_AP_MAX:
                o = ok[0]
                chosen = {"r_p_mm": RP0, "rim_mm": 1.5, "ap_mm": o["ap_mm"], **{k: o[k] for k in o if k.startswith(("clear", "margin"))},
                          "pivot_drop_mm": o["drop_mm"],
                          "change": f"pivot {o['drop_mm']:g} mm lower on the disc normal (seat {o['drop_mm']:g} mm deeper in S1)"}
        pr = pressure_rows(chosen["r_p_mm"], n_st, n_pk)[lev]
        chosen.update({"pressure_standing_mpa": pr["pressure_standing_mpa"], "pressure_peak_mpa": pr["pressure_peak_mpa"],
                       "pom_long_term_mpa": POM["long_term_mpa"], "pom_short_over_1_5_mpa": POM["compressive_short_mpa"] / 1.5,
                       "pressure_ok": pr["pressure_standing_mpa"] <= POM["long_term_mpa"] and pr["pressure_peak_mpa"] <= POM["compressive_short_mpa"] / 1.5,
                       "rim_hoop_peak_mpa": hoop(pr["pressure_peak_mpa"], chosen["r_p_mm"], chosen["rim_mm"]),
                       "seat_od_mm": 2 * (chosen["r_p_mm"] + chosen["rim_mm"]), "tilt_before_rim_deg": pr["tilt_before_rim_deg"],
                       "tilt_need_deg": pr["tilt_need_pretilted_deg"], "cup_recess_below_mean_face_mm": pr["cup_recess_below_endplate_mm"],
                       "dome_height_mm": pr["dome_height_mm"], "r_rim_mm": pr["r_rim_mm"]})
        rec["chosen"] = chosen
        rows.append(rec)
    out = {"rules": {"wall_mm": WALL_MM, "plate_lip_mm": PLATE_LIP_MM, "ap_range_mm": list(AP_RANGE), "rim_steps_mm": RIM_STEPS,
                     "real_face_excess_mm": DG.REAL_FACE_EXCESS_MM, "inset_mm": DG.INSET,
                     "tags": "wall, lip, ap range, rim steps, real-face threshold [design]; POM 10 MPa [design, unsourced]; 6061 yield per materials"},
           "levels": rows,
           "levels_failing_before": [r["level"] for r in rows if r["before_disc_centre"]["margin_mm"] < 0],
           "levels_failing_moved_same_seat": [r["level"] for r in rows if r["moved_same_seat"]["margin_mm"] < 0],
           "levels_failing_chosen": [r["level"] for r in rows if r["chosen"]["margin_mm"] < 0],
           "levels_seat_changed": [r["level"] for r in rows if r["chosen"]["change"].startswith("rim")],
           "levels_pressure_fail_chosen": [r["level"] for r in rows if not r["chosen"]["pressure_ok"]],
           "ap_shift_mm": [r["chosen"]["ap_mm"] for r in rows],
           "worst_margin_before_mm": min(r["before_disc_centre"]["margin_mm"] for r in rows),
           "worst_margin_chosen_mm": min(r["chosen"]["margin_mm"] for r in rows)}
    return out


S1_DROPS = [0.5 * k for k in range(1, 11)]     # [design] 0.5 to 5 mm
S1_DROP_AP_MAX = 1.0                            # [design] a drop is preferred when it fits within 1 mm of the disc centre in ap


def s1_drop_options(t):
    """L5/S1 only: the pivot lowered by `drop` along the disc normal, so the cup seat sits deeper in S1. The S1 section moves down by the
    drop (F1 inset + drop); the L5 face's dome footprint shrinks (the face is t/2 + drop above the pivot). Least-move ap per drop."""
    lev = "L5/S1"
    g = DG.level_geo()[lev]
    base = DG.level_sections()[lev]
    ins0 = base["faces"]["lower"]["section_inset_from_mean_face_mm"]
    rows = []
    for dz in S1_DROPS:
        origin = g["c"] - (g["t"] / 2 + ins0 + dz) * g["n"]
        sec = DG.section("S", origin, g["frame"], DG.canal_centre(lev, "lower"))
        best = None
        a0, a1, st = AP_RANGE
        for k in range(int(round((a1 - a0) / st)) + 1):
            ap = a0 + k * st
            u = DG.val(base["upper"]["d_body"], ap, 0.0)
            lo = DG.val(sec["d_body"], ap, 0.0)
            mu = u - (math.sqrt(max(RP0 ** 2 - (g["t"] / 2 + dz) ** 2, 0.0)) + PLATE_LIP_MM + WALL_MM)
            ml_ = lo - need_lower(RP0, 1.5)
            m = min(mu, ml_)
            cand = {"drop_mm": dz, "ap_mm": ap, "clear_upper_mm": u, "clear_lower_mm": lo, "margin_upper_mm": mu, "margin_lower_mm": ml_, "margin_mm": m}
            key = (m >= 0, -abs(ap) if m >= 0 else m, ap)
            if best is None or key > best[0]:
                best = (key, cand)
        rows.append(best[1])
    return {"section_inset_from_mean_face_mm": ins0, "options": rows,
            "why": "S1's bone face at the disc centre lies below the mean disc plane (face_depth vs t/2) and slopes down to the front, so a "
                   "section parallel to the disc 3 mm inside the mean face misses the front half of S1"}


def r2_basis_sections():
    """Round 2's basis: both sections 3 mm inside the MEAN face (no real-face rule)."""
    return DG.level_sections(real_face=False)


# ------------------------------------------------------------------------------------------------ job 2: levers

def shifted_lvls(shifts):
    out = []
    for lv, d in zip(L.lvls_(), shifts):
        q = copy.deepcopy(lv)
        if q["lamina_back_ap"] is not None:
            q["lamina_back_ap"] = -(abs(q["lamina_back_ap"]) + d)
        if q["spinous_tip_ap"] is not None:
            q["spinous_tip_ap"] = -(abs(q["spinous_tip_ap"]) + d)
        q["rim_ap"] = q["rim_ap"] - d
        out.append(q)
    return out


def layout(shifts, rho=RHO, boss_max=None):
    lv_s = shifted_lvls(shifts)
    gov = [m for m in next(p for lab, _, p in C.fe_cases(L.lvls_()) if lab.startswith("governing"))]
    old = list(R2["lever_ratio_grid"])
    old_b = R2["front_boss_max_mm"]
    R2["lever_ratio_grid"] = [rho, rho, 0.01] if rho is not None else old
    if boss_max is not None:
        R2["front_boss_max_mm"] = boss_max
    try:
        lay = C.matched_layout(lv_s, gov)
        bmax = R2["front_boss_max_mm"]
    finally:
        R2["lever_ratio_grid"] = old
        R2["front_boss_max_mm"] = old_b
    wins = []
    for lv in lv_s:
        w = C.back_lever_window(lv)
        wins.append({"back_window_mm": list(w), "front_window_as_back_mm": [(lv["rim_ap"] + R2["front_boss_min_mm"]) / RHO,
                                                                           (lv["rim_ap"] + bmax) / RHO]})
    short = []
    for lv, w in zip(lv_s, wins):
        lo = max(w["back_window_mm"][0], w["front_window_as_back_mm"][0])
        hi = min(w["back_window_mm"][1], w["front_window_as_back_mm"][1])
        w["window_at_rho_mm"] = [lo, hi]
        w["empty_by_mm"] = max(lo - hi, 0.0)
        if lo > hi:
            short.append({"level": lv["level"], "empty_by_mm": lo - hi})
    return lay, wins, short


def free_rho(shifts):
    lv_s = shifted_lvls(shifts)
    gov = [m for m in next(p for lab, _, p in C.fe_cases(L.lvls_()) if lab.startswith("governing"))]
    lay = C.matched_layout(lv_s, gov)
    return None if lay is None else lay["rho"]


def family_new(lay):
    fd = C.family("B", L.lvls_(), lay, {"t_full": 1200.0})
    return L.core_fd(fd, "B", R2["leadcheck"]["core"]["tubes_mm"][0], RP0)


def search_preload(fd, rho):
    """Round 2's J6 rule (carry_B's loop, without the r_p repeat: r_p 12 kept, its pressure reported)."""
    an = C.Analysis(L.lvls_(), fd, rho)
    for p in L.grid_candidates(an):
        if not L.meets_floor(p):
            continue
        ok, _ = L.nod_bars(an, p)
        if not ok:
            continue
        if L.reversal_check_fast(fd, rho, p) < 1e-6:
            return p, an, "least grid preload: 300 N floor, both nod bars, zero dead band (round 2 J6)"
    return L.size_g2_floor(an, C.bound_sets()["hold_pitch"]), an, "no grid point met the J6 rule: floor and G2 at hold_pitch p95 (flagged)"


HEAD_KEYS = ("preload", "standing_squeeze_n", "peak_squeeze_n", "lowest_squeeze_n", "peak_tension_n", "cable_factor_x1_12", "nod_gov_upright_deg",
             "nod_gov_mid_deg", "nod_walk_p95_unsealed_deg", "nod_walk_p95_sealed_deg", "m1_worst_level_error_loaded_deg", "m2_largest_jump_deg",
             "fails")


def headline(e):
    h = {k: e[k] for k in HEAD_KEYS}
    h["cable_factor_min_x1_12"] = min(e["cable_factor_x1_12"].values())
    pp = e["gates"]["G5"]["components"]["pivot_pressure"]
    h["pivot_pressure_standing_mpa"], h["pivot_pressure_peak_mpa"] = pp["standing_mpa"], pp["peak_mpa"]
    h["stops"] = {k: e["stops"][k] for k in ("largest_strap_n", "largest_spinous_n", "largest_side_strap_n")}
    rp = e["remaining_print_loads"]
    h["mouth_stress_standing_mpa"] = rp["largest_mouth_stress_standing_mpa"]
    h["mouth_stress_peak_mpa"] = rp["largest_mouth_stress_peak_mpa"]
    h["drive_standing_shaft_torque_nm"] = e["drive"].get("standing_shaft_torque_nm") if isinstance(e["drive"], dict) else None
    return h


def levers(fit_out):
    shifts = [r["chosen"]["ap_mm"] for r in fit_out["levels"]]
    lay, wins, short = layout(shifts)
    out = {"shifts_mm": shifts, "rho": RHO, "free_rho_on_r2_grid": free_rho(shifts), "windows": wins, "levels_empty_at_rho": short,
           "ratio_held_everywhere": not short and lay is not None}
    if lay is None:
        out["layout"] = None
        return out, None
    old = L.family_any("B_custom_core@12")
    lvls = L.lvls_()
    rows = []
    for i, lv in enumerate(lvls):
        rows.append({"level": lv["level"], "pivot_ap_mm": shifts[i],
                     "back_old_mm": old[0]["back"][i], "front_old_mm": old[0]["front"][i], "side_mm": old[0]["side"][i],
                     "back_new_mm": lay["back"][i], "front_new_mm": lay["front"][i],
                     "ratio_new": lay["front"][i] / lay["back"][i],
                     "back_tube_behind_disc_centre_old_mm": old[0]["back"][i], "back_tube_behind_disc_centre_new_mm": lay["back"][i] - shifts[i],
                     "front_tube_ahead_disc_centre_old_mm": old[0]["front"][i], "front_tube_ahead_disc_centre_new_mm": lay["front"][i] + shifts[i],
                     "front_boss_old_mm": old[0]["front"][i] - lv["rim_ap"], "front_boss_new_mm": lay["front"][i] + shifts[i] - lv["rim_ap"],
                     "side_tube_ap_mm": shifts[i]})
    out["layout"] = {"back": lay["back"], "front": lay["front"], "taper_departure": lay["taper_departure"], "rows": rows,
                     "largest_front_boss_mm": max(r["front_boss_new_mm"] for r in rows), "front_boss_limit_mm": R2["front_boss_max_mm"]}
    return out, lay


def carried(lay):
    """F6: old (round 2) and new layout, two preload points each."""
    res = {}
    fd_o, lay_o, rho_o, _ = L.family_any("B_custom_core@12")
    pre_o = {"back": 881.9456, "front": 1300.0, "side": 300.0}
    an_o = C.Analysis(L.lvls_(), fd_o, rho_o)
    res["old"] = headline(L.carried_eval("B_custom_core", fd_o, an_o, pre_o, lay_o, "B", rp=RP0))
    res["old"]["note"] = "round 2's carried point reproduced (leadcheck.json carried.B_custom_core)"
    fd = family_new(lay)
    p_rule, an, why = search_preload(fd, RHO)
    e = L.carried_eval("B_custom_core", fd, an, p_rule, lay, "B", rp=RP0)
    res["new_rule_j6"] = headline(e)
    res["new_rule_j6"]["preload_rule"] = why
    res["new_rule_j6"]["dead_band_deg"] = L.reversal_check_fast(fd, RHO, p_rule)
    pre_b = C.preload_set(L.lvls_(), fd, 1300.0, 300.0)
    e2 = L.carried_eval("B_custom_core", fd, an, pre_b, lay, "B", rp=RP0)
    res["new_same_front_side"] = headline(e2)
    res["new_same_front_side"]["dead_band_deg"] = L.reversal_check_fast(fd, RHO, pre_b)
    nb = L.nod_bars(an, pre_b)
    res["new_same_front_side"]["nod_bars_met"] = bool(nb[0])
    res["_eval_new"] = e
    res["_fd_new"] = fd
    res["_pre_new"] = p_rule
    return res
