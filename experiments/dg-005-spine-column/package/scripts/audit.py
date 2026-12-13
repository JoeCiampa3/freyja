"""Part A of dg-005: the numbers behind each claim in the design doc's 'Design routes' section.

Entry point: python audit.py  ->  package/data/audit.json (every number) and a short table on stdout.
Each block is named after the ticket's item (A1 to A8) or E<n> for a claim the ticket did not list. First order only.
"""
from __future__ import annotations

import json
import math

import spinelib as sl

DOC_LEVER = 50.0          # mm, the doc's tendon lever ("a tendon 50 mm behind the column")
DOC_GAP = 10.0            # mm, the doc's free gap between tube ends
N0 = 1200.0               # N, first-cut preload [design]: about four times the 287 N carried above the column


def r(x, n=2):
    return None if x is None else round(float(x), n)


def profile_block(lvls):
    """Load profile along the column for the governing holds (record 0049) and what a uniform lever leaves on each level."""
    cases = {(c["arms"], c["theta_deg"]): c for c in sl.single_axis_fe_cases()}
    out = {}
    for key, label in ((("reach", 90.0), "lean 90, reach with payload (hold 125.0)"), (("hang", 90.0), "lean 90, arms hanging (hold 92.7)"),
                       (("reach", 0.0), "upright, reach with payload"), (("hang", 0.0), "upright, arms hanging"),
                       (("hang", -40.0), "lean back 40 (extension hold 54.3)")):
        prof = sl.fe_profile(cases[key], lvls)
        out[label] = {lv["level"]: r(m, 1) for lv, m in zip(lvls, prof)}
    gov = sl.scale_to_move(sl.fe_profile(cases[("reach", 90.0)], lvls), 125.035, 142.693)
    out["governing move, calm reach with payload (142.7)"] = {lv["level"]: r(m, 1) for lv, m in zip(lvls, gov)}
    return out, gov


def chebyshev_mismatch(moments, levers):
    """Tension that minimises the largest |m_i - T r_i| over the levels, and that residual (N m, levers in mm)."""
    best = None
    lo = min(m / (rv / 1000) for m, rv in zip(moments, levers))
    hi = max(m / (rv / 1000) for m, rv in zip(moments, levers))
    for k in range(2001):
        t = lo + (hi - lo) * k / 2000
        res = [m - t * rv / 1000 for m, rv in zip(moments, levers)]
        worst = max(abs(x) for x in res)
        if best is None or worst < best[1]:
            best = (t, worst, res)
    return best


def disc_options(lv, t_gov, n0=None):
    """Every solid unbonded disc in the sweep for one level (hardness x footprint x pocket x face model), disc neutral at mid-range."""
    n0 = N0 if n0 is None else n0
    pu = sl.targets()["elastomer"]["cast_pu"]
    a_full, b_full = min(lv["half_ant"], lv["half_post"]) - 1.0, lv["width"] / 2 - 1.0
    th = sl.rad(lv["fe_half_deg"])
    out = []
    for hard, mat in pu.items():
        for scale in (1.0, 0.8, 0.6, 0.4):
            for pocket in (0.0, 3.0, 5.0):
                a, b, t = a_full * scale, b_full * scale, lv["t_mean"] + 2 * pocket
                for faces, pad in (("bonded-formula", sl.solid_pad(a, b, t, mat["e0_mpa"])),
                                   ("free-slip", sl.solid_pad(a, b, t, mat["e0_mpa"], k_shape=0.0, tilt_coeff=0.0))):
                    m_disc = pad["k_fe"] * th                                   # N mm, the disc's own elastic moment at full range
                    n_closed = m_disc / sl.kern_solid(a)                        # squeeze that keeps the opening edge in contact
                    n_gov = n0 + t_gov
                    eps_c0 = n0 / pad["k_axial"] / t
                    eps_c = n_gov / pad["k_axial"] / t
                    eps_edge = eps_c + a * th / t
                    squash = t_gov / pad["k_axial"]
                    ok = n_gov >= n_closed and eps_edge <= mat["dyn_016hz"] and eps_c0 <= mat["static"]
                    out.append({"hardness": hard, "footprint_scale": scale, "pocket_mm": pocket, "faces": faces, "a": r(a, 1), "t": r(t, 1),
                                "disc_moment_full_range_nm": r(m_disc / 1000), "squeeze_to_stay_closed_n": r(n_closed, 0),
                                "strain_squeeze_at_preload": r(eps_c0, 3), "strain_squeeze_governing": r(eps_c, 3),
                                "edge_strain_governing": r(eps_edge, 3), "limit_low_cycle": mat["dyn_016hz"],
                                "squash_under_tendon_mm": r(squash, 2), "passes": ok, "area_mm2": r(pad["area"], 0)})
    return out


def a1_squeeze(lvls, gov):
    """A1. What pre-tension keeps a solid unbonded disc closed, and what that costs. Disc neutral at mid-range (the kindest case)."""
    tg = sl.targets()
    t_gov = tg["loads"]["flexion_nm"] * 1000 / DOC_LEVER
    rows, feasible = [], {}
    for lv in lvls:
        found = []
        for rec in disc_options(lv, t_gov):
            if rec["passes"]:
                found.append(rec)
            if rec["hardness"] == "60A" and rec["footprint_scale"] == 1.0 and rec["pocket_mm"] == 0.0 and rec["faces"] == "bonded-formula":
                rows.append({"level": lv["level"], **rec})
        feasible[lv["level"]] = {"count": len(found), "least_squash": min(found, key=lambda x: x["squash_under_tendon_mm"]) if found else None}
    squash_total = sum(f["least_squash"]["squash_under_tendon_mm"] for f in feasible.values() if f["least_squash"])
    n_ok = sum(1 for f in feasible.values() if f["count"])
    return {"preload_n": N0, "governing_tendon_n": r(t_gov, 0), "reference_rows_60A_full_footprint": rows, "feasible_by_level": feasible,
            "levels_with_a_feasible_disc": n_ok, "levels": len(lvls),
            "squash_total_of_feasible_levels_mm": r(squash_total), "nod_from_that_squash_deg": r(math.degrees(squash_total / DOC_LEVER)),
            "tie_k_tilt_over_k_axial": "a^2/4 for a solid elliptical pad with linear pressure (I/A); see claims.md C2"}


def a2_uniform_moment(lvls, gov):
    """A2. Same moment at every level: true for the cable, not for the load. Friction and the load profile."""
    tg = sl.targets()
    levers = [DOC_LEVER] * len(lvls)
    t, worst, res = chebyshev_mismatch(gov, levers)
    a_mean = sum(min(lv["half_ant"], lv["half_post"]) for lv in lvls) / len(lvls)
    cap_closed = (N0 + t) * a_mean / 4 / 1000
    mu = tg["friction"]["design_liner_mu"]
    bend_total = sum(sl.rad(lv["fe_half_deg"]) for lv in lvls)             # two exits per level, each half the level angle
    twist_total = sum(2 * sl.twist_kink(30.0, sl.rad(lv["ar_deg"]), DOC_GAP) for lv in lvls)
    return {"governing_profile_nm": {lv["level"]: r(m, 1) for lv, m in zip(lvls, gov)},
            "top_over_bottom": r(gov[0] / gov[-1], 3), "uniform_lever_mm": DOC_LEVER, "best_tension_n": r(t, 0),
            "residual_by_level_nm": {lv["level"]: r(x, 1) for lv, x in zip(lvls, res)}, "largest_residual_nm": r(worst, 1),
            "closed_disc_capacity_nm": r(cap_closed, 1), "residual_over_capacity": r(worst / cap_closed, 1),
            "friction": {"mu": mu, "bend_wrap_rad": r(bend_total, 3), "tension_lost_bend": r(sl.capstan_loss(mu, bend_total), 3),
                         "twist_wrap_rad_at_30mm": r(twist_total, 3), "tension_lost_bend_and_twist": r(sl.capstan_loss(mu, bend_total + twist_total), 3),
                         "tension_lost_bend_and_twist_dry_steel": r(sl.capstan_loss(tg["friction"]["steel_on_steel_dry"], bend_total + twist_total), 3)}}


def a3_edge_strain():
    tilt = 20.0 * sl.rad(10.0) / 10.0
    pu = sl.targets()["elastomer"]["cast_pu"]
    return {"doc_tilt_only_strain": r(tilt, 3), "with_squeeze_to_stay_closed": r(2 * tilt, 3),
            "limits_60A": pu["60A"], "limits_95A": pu["95A"],
            "thickness_for_25pct_closed_mm": r(2 * 20.0 * sl.rad(10.0) / 0.25, 1),
            "fatigue_claim": "untested: no cycle-life source found for rubber or polyurethane loaded only in compression (sources/materials-hardware.md topic 1)"}


def a4_tendon(lvls):
    tg = sl.targets()
    m = tg["loads"]["flexion_nm"]
    force = m * 1000 / DOC_LEVER
    length = sum(lv["pitch_below"] or 0 for lv in lvls) + 40.0             # column path plus 20 mm into each end [design]
    out = {"tendon_force_n": r(force, 0), "column_length_mm": r(length, 0), "cables": {}}
    for kind, d, n in (("steel_7x19", 3.0, 1), ("steel_7x19", 4.0, 1), ("steel_7x19", 4.0, 2), ("steel_7x7", 3.0, 2), ("vectran_12strand", 3.0, 2)):
        ea, mbl = sl.cable_ea(kind, d), sl.cable_mbl(kind, d)
        stretch = force / n * length / ea
        out["cables"][f"{n} x {d:g} mm {kind}"] = {"safety_factor_on_break": r(mbl * n / force), "stretch_mm": r(stretch),
                                                    "nod_deg": r(math.degrees(stretch / DOC_LEVER))}
    doc = 2400.0 * 300.0 / sl.cable_ea("steel_7x19", 3.0)
    out["doc_estimate_check"] = {"stretch_mm_3mm_7x19_300mm_2400n": r(doc), "nod_deg": r(math.degrees(doc / DOC_LEVER))}
    bone = sum(lv["pitch_below"] or 0 for lv in lvls[:-1]) - sum(lv["t_mean"] for lv in lvls[1:])
    for name in ("petg", "pa12_cf10"):
        ez = tg["print"][name]["e_z_mpa"]
        area = sum(lv["area"] for lv in lvls) / len(lvls)
        squash = force / area / ez * bone
        out[f"printed_bone_squash_{name}"] = {"bone_length_mm": r(bone, 0), "mean_area_mm2": r(area, 0), "squash_mm": r(squash),
                                              "nod_deg": r(math.degrees(squash / DOC_LEVER))}
    out["lever_room"] = {lv["level"]: {"lamina_back_ap": lv["lamina_back_ap"], "spinous_contact_ap": r(lv["spinous_ap"], 1),
                                        "spinous_tip_ap": lv["spinous_tip_ap"]} for lv in lvls}
    return out


def a5_kink(lvls):
    tg = sl.targets()
    lv = next(x for x in lvls if x["level"] == "T9/10")
    k30, k50 = sl.twist_kink(30, sl.rad(lv["ar_deg"]), DOC_GAP), sl.twist_kink(50, sl.rad(lv["ar_deg"]), DOC_GAP)
    out = {"kink_deg_30mm": r(math.degrees(k30), 1), "kink_deg_50mm": r(math.degrees(k50), 1),
           "bend_kink_deg_largest_level": r(max(x["flex_deg"] for x in lvls) / 2, 1)}
    for kind in ("steel_7x19", "steel_7x7"):
        ratio = tg["cable"][kind]["min_bend_dia_per_d"]
        for d in (2.0, 4.0):
            rad_min = ratio * d / 2
            length, depth = sl.flare(rad_min, sl.rad(15.0))
            out[f"{kind} {d:g} mm"] = {"min_bend_radius_mm": rad_min, "flare_length_mm_15deg": r(length, 1), "flare_depth_mm_15deg": r(depth)}
    out["cable_2mm_7x19_break_over_tendon_force"] = r(sl.cable_mbl("steel_7x19", 2.0) / (tg["loads"]["flexion_nm"] * 1000 / DOC_LEVER))
    return out


def a6_shaft(lvls):
    hw = sl.targets()["hardware"]
    torque = sl.targets()["loads"]["twist_nm"]
    j13, j16 = hw["ujoint_huco_t13"], hw["ujoint_huco_h16"]
    n = len(lvls)
    worst_bend = max(math.hypot(lv["flex_deg"], lv["lb_deg"]) for lv in lvls)
    pitches = [lv["pitch_below"] for lv in lvls if lv["pitch_below"]]
    return {"torque_nm": torque, "joints": n,
            "factor_on_break_13mm": r(j13["static_break_nm"] / torque, 1), "factor_on_break_16mm": r(j16["static_break_nm"] / torque, 1),
            "joint_length_mm": j13["length_mm"], "smallest_level_pitch_mm": min(pitches), "pitches_shorter_than_joint": sum(p < j13["length_mm"] for p in pitches),
            "wall_left_on_centre_line_mm": {lv["level"]: r((lv["depth"] - j13["od_mm"] - 2) / 2, 1) for lv in lvls},
            "disc_area_lost_to_a_15mm_bore_pct": {lv["level"]: r(100 * math.pi * 7.5 ** 2 / lv["area"], 0) for lv in lvls},
            "canal_inscribed_mm": {lv["level"]: lv["canal_inscribed"] for lv in lvls}, "canal_behind_centre_mm": {lv["level"]: lv["canal_centre_ap"] for lv in lvls},
            "backlash_total_deg": [r(b * n, 1) for b in hw["ujoint_backlash_deg"]], "twist_range_each_way_deg": r(sum(lv["ar_deg"] for lv in lvls), 1),
            "largest_joint_angle_deg": r(worst_bend, 1), "velocity_ripple_deg_at_that_angle": r(math.degrees(sl.rad(worst_bend) ** 2 / 4)),
            "slip_if_run_in_the_canal_mm": r(sum(abs(lv["canal_centre_ap"] or 20.0) * sl.rad(lv["flex_deg"]) for lv in lvls), 1)}


def a7_splints(lvls):
    gait = sl.load_json(sl.INPUTS / "spine_gait.json")["table"]["1.4"]
    need = {mode: {"side_bend_p95_deg": row["lsj_lat"]["peak_angle_deg"]["p95"], "twist_p95_deg": row["lsj_ax"]["peak_angle_deg"]["p95"],
                   "tl_flexion_moment_p95_nm": row["tj_fe"]["peak_torque_nm"]["p95"], "tl_flexion_moment_max_nm": row["tj_fe"]["peak_torque_nm"]["max"],
                   "lsj_flexion_moment_p95_nm": row["lsj_fe"]["peak_torque_nm"]["p95"]} for mode, row in gait.items()}
    free = {}
    for k in (1, 2, 3):
        sub = lvls[-k:]
        free[f"bottom {k}"] = {"levels": [x["level"] for x in sub], "side_bend_each_way_deg": r(sum(x["lb_deg"] for x in sub), 1),
                               "twist_each_way_deg": [r(sum(x["ar_deg"] for x in sub), 1), r(sum(x["ar_high_deg"] for x in sub), 1)],
                               "bend_total_deg": r(sum(x["fe_total_deg"] for x in sub), 1)}
    whole_twist = [r(sum(x["ar_deg"] for x in lvls), 1), r(sum(x["ar_high_deg"] for x in lvls), 1)]
    return {"crosbie_lumbar_each_way_deg": {"side_bend": 4.5, "bend": 1.75, "twist": 2.25}, "model_walking_1p4": need, "free_levels": free,
            "whole_column_twist_each_way_deg": whole_twist}


def a8_sensing(lvls):
    span = (lvls[0]["height"] - lvls[-1]["height"])
    return {"signals": 6, "unknown_level_angles": 3 * len(lvls), "column_height_mm": r(span, 0),
            "block_offset_per_10deg_moved_between_ends_mm": r(span * sl.rad(10.0), 0),
            "note": "three encoders and one orientation give the block's three angles twice; they do not give its position, which depends on where along the column the bend sits"}


def e1_cable_twist_stiffness(lvls):
    lv = next(x for x in lvls if x["level"] == "T9/10")
    a, b = lv["depth"] / 2 - 1, lv["width"] / 2 - 1
    out = {"cable_per_level_nm_per_rad_preload": r(N0 * 30.0 ** 2 / DOC_GAP / 1000, 1),
           "cable_per_level_nm_per_rad_with_tendon": r((N0 + 2854.0) * 30.0 ** 2 / DOC_GAP / 1000, 1)}
    for hard in ("60A", "95A"):
        e0 = sl.targets()["elastomer"]["cast_pu"][hard]["e0_mpa"]
        pad = sl.solid_pad(a, b, lv["t_mean"], e0)
        out[f"disc_{hard}_nm_per_rad"] = r(e0 / 3 * pad["j_torsion"] / lv["t_mean"] / 1000, 1)
    out["friction_torque_capacity_nm_mu_0p5"] = r(0.5 * N0 * (2 / 3) * math.sqrt(a * b) / 1000, 1)
    return out


def main():
    lvls = sl.levels("T9/10")
    prof, gov = profile_block(lvls)
    out = {"schema": "dg-005-audit/1", "first_moving_level": "T9/10", "load_profiles_nm": prof,
           "A1": a1_squeeze(lvls, gov), "A2": a2_uniform_moment(lvls, gov), "A3": a3_edge_strain(), "A4": a4_tendon(lvls),
           "A5": a5_kink(lvls), "A6": a6_shaft(lvls), "A7": a7_splints(lvls), "A8": a8_sensing(lvls), "E1": e1_cable_twist_stiffness(lvls)}
    (sl.DATA / "audit.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    a1, a2, a4 = out["A1"], out["A2"], out["A4"]
    print(f"A1 levels with any feasible solid disc: {a1['levels_with_a_feasible_disc']} of {a1['levels']}; squash {a1['squash_total_of_feasible_levels_mm']} mm")
    print(f"A2 profile top/bottom {a2['top_over_bottom']}; residual {a2['largest_residual_nm']} N m against {a2['closed_disc_capacity_nm']} closed")
    print(f"A3 {out['A3']['doc_tilt_only_strain']} tilt only, {out['A3']['with_squeeze_to_stay_closed']} closed")
    print(f"A4 {a4['tendon_force_n']} N; " + "; ".join(f"{k}: SF {v['safety_factor_on_break']}, nod {v['nod_deg']}" for k, v in a4['cables'].items()))
    print(f"A5 {out['A5']['kink_deg_30mm']} / {out['A5']['kink_deg_50mm']} deg")
    print(f"A6 backlash {out['A6']['backlash_total_deg']} of {out['A6']['twist_range_each_way_deg']} deg")
    print(f"A7 {json.dumps(out['A7']['free_levels'])}")
    print(f"E1 {json.dumps(out['E1'])}")


if __name__ == "__main__":
    main()
