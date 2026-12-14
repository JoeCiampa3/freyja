"""dg-006 ticket part A: round 1's 31 claims (experiments/dg-005-spine-column/package/claims.md) carried over, rechecked and given a verdict.

Entry point: python carryover.py [--out DIR]  ->  DIR/carryover.json and DIR/carryover.md (default package/data; deterministic: sorted keys,
rounded floats, no timestamps, no absolute paths).

RULES (written before the run)
 R1 Rerun round 1's own scripts, unchanged. Round 1's `audit.py` and `candidates.py` are imported from
    experiments/dg-005-spine-column/package/scripts in a child process (round 1's `spinelib` shares its module name with this package's, so
    the two cannot live in one interpreter). In that process `spinelib.DATA` is pointed at a scratch folder in the system temp directory
    holding round 1's committed targets.json and a levels.json; round 1's INPUTS (loads) and the committed spine_column.json are read
    where round 1 reads them. Two runs: 'r1' with round 1's committed levels.json (a reproduction check: it must give round 1's
    committed audit.json and candidates.json byte for byte) and 'r2geo' with this round's regenerated package/data/levels.json. Only the
    geometry changes between them. Round 1's `spinelib.levels()` reads the new file unchanged: every key it reads exists (checked below
    and recorded as `levels_keys_missing`).
 R2 Headline numbers. For each claim the numbers its claims.md line quotes are read from both runs by the getters in CLAIMS (ranges are
    min and max over the levels the claim names). drift_pct = 100 |new - old| / |old| per number (absolute difference when old is 0);
    geometry_drift_max_pct is the largest over the claim's numbers.
 R3 Verdict, one per claim. `holds`: geometry_drift_max_pct <= 5 and no requirement or sourced input of this round touches the claim.
    `changed`: a new number, with its cause named (fresh geometry, a sourced input, or the new preload / requirement), and the claim's
    conclusion still stands. `overturned`: the claim's conclusion no longer stands under this round's requirements or sources. The
    verdict and its one-line reason are authored here (the judgement), but every number beside them is read at run time: round 1's
    numbers from the two runs, this round's from the named dg-006 json file and key (`dg006`). A key that is missing stops the script.
 R4 Two derived numbers are computed here, each from a round 1 number and a dg-006 number, with the rule stated in its label: the crown's
    Hertz contact pressure at K's preloaded peak squeeze (point contact, p ~ N^(1/3), same radii) and the friction a rolling contact needs
    to carry the weight above at K's preloaded standing squeeze (weight / squeeze).
 R5 Athena's five weakened claims (C6, C7, C21, C23, C24) get a second table: what was unsourced or stale, what this round found (source id
    and tag, or still unsourced), resolved yes / partly / no.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parent
DATA = PKG / "data"
REPO = PKG.parents[2]
R1_PKG = REPO / "experiments" / "dg-005-spine-column" / "package"
R1_SCRIPTS = R1_PKG / "scripts"
R1_DATA = R1_PKG / "data"
TOL_PCT = 5.0                         # R3 [design, the dispatch]: 'holds' needs every quoted number within 5 % on fresh geometry


# ================================================================================================================ round 1 reruns (R1)

_CHILD = r"""
import sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import spinelib as sl
sl.DATA = Path(sys.argv[2])
import audit, candidates
audit.main()
candidates.main()
"""


def run_round1(levels_path, scratch):
    """Round 1's audit.py and candidates.py on one levels.json; returns (audit, candidates) dicts and the raw bytes of both files."""
    scratch.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(R1_DATA / "targets.json", scratch / "targets.json")
    shutil.copyfile(levels_path, scratch / "levels.json")
    proc = subprocess.run([sys.executable, "-I", "-c", _CHILD, str(R1_SCRIPTS), str(scratch)], cwd=str(scratch),
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError("round 1 scripts failed:\n" + proc.stderr[-3000:])
    a_raw = (scratch / "audit.json").read_bytes()
    c_raw = (scratch / "candidates.json").read_bytes()
    return json.loads(a_raw), json.loads(c_raw), a_raw, c_raw


def levels_keys_missing():
    """The keys round 1's spinelib.levels() and candidates.py read from levels.json, checked against this round's file."""
    new = json.loads((DATA / "levels.json").read_text(encoding="utf-8"))
    missing = []
    for k in ("levels", "vertebrae", "column"):
        if k not in new:
            missing.append(k)
    for lv in new.get("levels", []):
        for path in (("disc", "depth_mm"), ("disc", "width_mm"), ("disc", "half_depth_ant_mm"), ("disc", "half_depth_post_mm"),
                     ("disc", "thickness_mm"), ("disc", "footprint_area_mm2"), ("local", "anterior_rim_ap_mm"), ("local", "canal"),
                     ("local", "facets"), ("local", "transverse"), ("local", "spinous", "signed_gap_mm"),
                     ("local", "spinous", "gap_mid_local")):
            d = lv
            for p in path:
                if not isinstance(d, dict) or p not in d:
                    missing.append(f"{lv.get('level')}: {'.'.join(path)}")
                    break
                d = d[p]
    return missing


# ================================================================================================================ getters

def g(d, *path):
    for i, p in enumerate(path):
        try:
            d = d[p]
        except (KeyError, IndexError, TypeError) as e:
            raise KeyError(f"missing key {list(path[:i + 1])}") from e
    return d


def lv(c, field, names=None):
    rows = c["K2b"]["levels"]
    return [r[field] for r in rows if names is None or r["level"] in names]


def rng(xs):
    xs = [x for x in xs if x is not None]
    return [min(xs), max(xs)]


JUNC = ("T9/10", "T10/11", "T11/12", "T12/L1")
LUMB = ("L1/2", "L2/3", "L3/4", "L4/5", "L5/S1")


def ls_squeeze(a):
    return [v["least_squash"]["squeeze_to_stay_closed_n"] for v in a["A1"]["feasible_by_level"].values() if v.get("least_squash")]


def ls_area(a):
    return [v["least_squash"]["area_mm2"] for v in a["A1"]["feasible_by_level"].values() if v.get("least_squash")]


# Each claim: the round 1 numbers its line quotes, as (label, getter(audit, candidates)). Lists are [min, max] ranges or fixed tuples.
R1_METRICS = {
    "C1": [("levels with a closed in-limit disc", lambda a, c: a["A1"]["levels_with_a_feasible_disc"]),
           ("squeeze to stay closed, least-squash discs N", lambda a, c: rng(ls_squeeze(a))),
           ("smallest preload closed at every angle N", lambda a, c: c["K1"]["smallest_preload_closed_at_all_angles_n"]),
           ("squash under the tendon mm", lambda a, c: a["A1"]["squash_total_of_feasible_levels_mm"]),
           ("nod at 50 mm deg", lambda a, c: a["A1"]["nod_from_that_squash_deg"]),
           ("nod at the K2b mean lever deg", lambda a, c: c["K1"]["nod_deg_at_the_k2b_mean_lever"]),
           ("60A full-footprint edge strain at governing", lambda a, c: rng([r["edge_strain_governing"] for r in a["A1"]["reference_rows_60A_full_footprint"]])),
           ("2600 N on the smallest passing disc MPa", lambda a, c: round(c["K1"]["smallest_preload_closed_at_all_angles_n"] / min(ls_area(a)), 1))],
    "C2": [("governing moment T9/10 N m", lambda a, c: a["A2"]["governing_profile_nm"]["T9/10"]),
           ("governing moment L5/S1 N m", lambda a, c: a["A2"]["governing_profile_nm"]["L5/S1"]),
           ("ratio top / bottom", lambda a, c: a["A2"]["top_over_bottom"]),
           ("best single tension N", lambda a, c: a["A2"]["best_tension_n"]),
           ("largest residual N m", lambda a, c: a["A2"]["largest_residual_nm"]),
           ("residual / closed-disc capacity", lambda a, c: a["A2"]["residual_over_capacity"]),
           ("tension lost, full bend", lambda a, c: a["A2"]["friction"]["tension_lost_bend"]),
           ("tension lost, bend and twist", lambda a, c: a["A2"]["friction"]["tension_lost_bend_and_twist"])],
    "C3": [("tilt-only edge strain", lambda a, c: a["A3"]["doc_tilt_only_strain"]),
           ("with the closing squeeze", lambda a, c: a["A3"]["with_squeeze_to_stay_closed"]),
           ("thickness for 25 % mm", lambda a, c: a["A3"]["thickness_for_25pct_closed_mm"])],
    "C4": [("tendon force N", lambda a, c: a["A4"]["tendon_force_n"]),
           ("doc check stretch mm", lambda a, c: a["A4"]["doc_estimate_check"]["stretch_mm_3mm_7x19_300mm_2400n"]),
           ("doc check nod deg", lambda a, c: a["A4"]["doc_estimate_check"]["nod_deg"]),
           ("2 x 4 mm nod deg", lambda a, c: a["A4"]["cables"]["2 x 4 mm steel_7x19"]["nod_deg"]),
           ("print squash nod PA12-CF deg", lambda a, c: a["A4"]["printed_bone_squash_pa12_cf10"]["nod_deg"]),
           ("print squash nod PETG deg", lambda a, c: a["A4"]["printed_bone_squash_petg"]["nod_deg"]),
           ("spinous tip behind centre T10/11..T12/L1 mm", lambda a, c: rng([-a["A4"]["lever_room"][k]["spinous_tip_ap"] for k in ("T11/12", "T12/L1")]))],
    "C5": [("kink at 30 mm deg", lambda a, c: a["A5"]["kink_deg_30mm"]),
           ("kink at 50 mm deg", lambda a, c: a["A5"]["kink_deg_50mm"]),
           ("4 mm 7x19 flare length mm", lambda a, c: a["A5"]["steel_7x19 4 mm"]["flare_length_mm_15deg"]),
           ("2 mm break / tendon force", lambda a, c: a["A5"]["cable_2mm_7x19_break_over_tendon_force"])],
    "C6": [("joint length mm", lambda a, c: a["A6"]["joint_length_mm"]),
           ("pitches shorter than a joint", lambda a, c: a["A6"]["pitches_shorter_than_joint"]),
           ("smallest pitch mm", lambda a, c: a["A6"]["smallest_level_pitch_mm"]),
           ("backlash of nine joints deg", lambda a, c: a["A6"]["backlash_total_deg"]),
           ("canal behind the bend centre mm", lambda a, c: rng([-v for v in a["A6"]["canal_behind_centre_mm"].values() if v is not None])),
           ("slide if run in the canal mm", lambda a, c: a["A6"]["slip_if_run_in_the_canal_mm"]),
           ("wall left on the centre line mm", lambda a, c: rng(list(a["A6"]["wall_left_on_centre_line_mm"].values()))),
           ("disc area lost to a 15 mm bore %", lambda a, c: rng(list(a["A6"]["disc_area_lost_to_a_15mm_bore_pct"].values())))],
    "C7": [("side bend, bottom 1 deg", lambda a, c: a["A7"]["free_levels"]["bottom 1"]["side_bend_each_way_deg"]),
           ("side bend, bottom 2 deg", lambda a, c: a["A7"]["free_levels"]["bottom 2"]["side_bend_each_way_deg"]),
           ("side bend, bottom 3 deg", lambda a, c: a["A7"]["free_levels"]["bottom 3"]["side_bend_each_way_deg"]),
           ("twist, bottom 3 deg", lambda a, c: a["A7"]["free_levels"]["bottom 3"]["twist_each_way_deg"]),
           ("sealed-part moment p95 / max N m", lambda a, c: [a["A7"]["model_walking_1p4"]["counter_rotate"]["tl_flexion_moment_p95_nm"],
                                                             a["A7"]["model_walking_1p4"]["counter_rotate"]["tl_flexion_moment_max_nm"]])],
    "C8": [("signals", lambda a, c: a["A8"]["signals"]), ("level angles", lambda a, c: a["A8"]["unknown_level_angles"]),
           ("block shift per 10 deg moved mm", lambda a, c: a["A8"]["block_offset_per_10deg_moved_between_ends_mm"])],
    "C9": [("cable twist stiffness at 1200 N, N m/rad per level", lambda a, c: a["E1"]["cable_per_level_nm_per_rad_preload"]),
           ("with the governing tendon", lambda a, c: a["E1"]["cable_per_level_nm_per_rad_with_tendon"]),
           ("disc 60A / 95A N m/rad", lambda a, c: [a["E1"]["disc_60A_nm_per_rad"], a["E1"]["disc_95A_nm_per_rad"]]),
           ("unbonded disc friction torque N m", lambda a, c: a["E1"]["friction_torque_capacity_nm_mu_0p5"])],
    "C10": [("ball friction at preload N m", lambda a, c: c["K2a_K3"]["ball_friction_moment_preload_nm"]),
            ("at governing N m", lambda a, c: c["K2a_K3"]["ball_friction_moment_governing_nm"]),
            ("60A ring moment at full range N m", lambda a, c: c["K2a_K3"]["ring_moment_full_range_nm"]),
            ("friction / ring, preload and governing", lambda a, c: [c["K2a_K3"]["friction_over_ring_preload"], c["K2a_K3"]["friction_over_ring_governing"]])],
    "C11": [],
    "C12": [("travel / lever bend, side", lambda a, c: [c["K2b"]["travel_over_lever"]["bend"], c["K2b"]["travel_over_lever"]["side"]]),
            ("crown radius ahead mm", lambda a, c: rng(lv(c, "crown_r_flex_mm"))),
            ("crown radius behind mm", lambda a, c: rng(lv(c, "crown_r_ext_mm"))),
            ("crown radius side mm", lambda a, c: rng(lv(c, "crown_r_side_mm"))),
            ("largest forward roll mm", lambda a, c: max(lv(c, "roll_flex_mm")))],
    "C13": [("K2b tapered behind the lamina: worst level deg", lambda a, c: c["K2b"]["score"]["s9_shape_under_load"]["worst_level_deviation_deg"]),
            ("junction error deg", lambda a, c: c["K2b"]["score"]["s9_shape_under_load"]["worst_junction_deviation_deg"]),
            ("cases with a level on a stop", lambda a, c: c["K2b"]["score"]["s9_shape_under_load"]["cases_with_a_level_on_a_stop"]),
            ("through the pedicles: worst deg", lambda a, c: c["K2b"]["score"]["s9_by_lever_scheme"]["tapered, through the pedicles"]["worst_level_deviation_deg"]),
            ("uniform 50: worst deg", lambda a, c: c["K2b"]["score"]["s9_by_lever_scheme"]["uniform 50 (doc)"]["worst_level_deviation_deg"]),
            ("K2b at 2400 N / 600 N: worst deg", lambda a, c: [c["K2b_sensitivity"]["preload_2400"]["score"]["s9_shape_under_load"]["worst_level_deviation_deg"],
                                                               c["K2b_sensitivity"]["preload_600"]["score"]["s9_shape_under_load"]["worst_level_deviation_deg"]])],
    "C14": [("largest flexion-stop moment N m", lambda a, c: max(lv(c, "flex_stop_moment_nm"))),
            ("largest strap force N", lambda a, c: max(lv(c, "flex_stop_strap_force_n"))),
            ("largest front-rim force N", lambda a, c: max(lv(c, "flex_stop_rim_force_n"))),
            ("largest extension-stop moment N m", lambda a, c: max(lv(c, "ext_stop_moment_nm"))),
            ("largest spinous force N", lambda a, c: max(lv(c, "ext_stop_spinous_force_n"))),
            ("largest side-stop moment N m", lambda a, c: max(r["largest_stop_moment_nm"] for r in c["K2b"]["side_rows"])),
            ("fitted spinous gaps mm", lambda a, c: rng(lv(c, "spinous_gap_in_fit_mm"))),
            ("gaps needed mm", lambda a, c: rng(lv(c, "ext_stop_spinous_gap_mm")))],
    "C15": [("back tendon if alone N", lambda a, c: c["K2b"]["tendons_n"]["back_total"]),
            ("front N", lambda a, c: c["K2b"]["tendons_n"]["front_total"]),
            ("side each N", lambda a, c: c["K2b"]["tendons_n"]["side_each"]),
            ("factors back / front / side", lambda a, c: [c["K2b"]["tendons_n"]["back_cable_safety_factor"], c["K2b"]["tendons_n"]["front_cable_safety_factor"],
                                                          c["K2b"]["tendons_n"]["side_cable_safety_factor"]]),
            ("peak squeeze N", lambda a, c: c["K2b"]["tendons_n"]["squeeze_peak"]),
            ("unloaded full forward bend N", lambda a, c: c["K2b"]["tendons_n"]["full_bend_unloaded_back_n"])],
    "C16": [("K2b nod PA12-CF / PETG deg", lambda a, c: [c["K2b"]["score"]["s8_nod_deg"]["pa12_cf10"], c["K2b"]["score"]["s8_nod_deg"]["petg"]]),
            ("cable stretch mm", lambda a, c: c["K2b"]["score"]["s8_parts_mm"]["cable_stretch"]),
            ("K1 nod deg", lambda a, c: c["K1"]["s8_nod_deg_squash_only"])],
    "C17": [("contact pressure at 1200 N MPa", lambda a, c: rng(lv(c, "contact_peak_mpa_preload"))),
            ("at the peak squeeze MPa", lambda a, c: c["K2b"]["contact"]["peak_mpa"]),
            ("yield needed at peak / at preload MPa", lambda a, c: [c["K2b"]["contact"]["yield_strength_needed_mpa"], c["K2b"]["contact"]["yield_strength_needed_at_preload_mpa"]]),
            ("junction crown height change mm", lambda a, c: rng(lv(c, "crown_height_change_flex_mm", JUNC)))],
    "C18": [("weight above N", lambda a, c: c["K2b"]["shear"]["weight_above_n"]),
            ("friction needed at 1200 N", lambda a, c: c["K2b"]["shear"]["friction_needed_at_preload"]),
            ("friction needed at governing", lambda a, c: c["K2b"]["shear"]["friction_needed_at_governing"])],
    "C19": [("pattern 4: back factor", lambda a, c: c["patterns"]["rows"][0]["back_tendon_safety_factor"]),
            ("pattern 2-each-side: governing tension N", lambda a, c: c["patterns"]["rows"][1]["tension_to_hold_the_governing_bend_n"]),
            ("pattern 6: drives hold at rest N", lambda a, c: c["patterns"]["rows"][2]["drive_holding_force_at_rest_n"]),
            ("series spring pays out mm", lambda a, c: c["patterns"]["spring_in_series_with_a_tendon"]["extra_pay_out_at_governing_mm"])],
    "C20": [("spring force N", lambda a, c: c["K2b"]["spring"]["spring_force_n"]),
            ("full forward bend lengthens each run mm", lambda a, c: c["K2b"]["spring"]["common_travel_full_flexion_mm"]),
            ("spring cable behind the apex mm", lambda a, c: rng(lv(c, "spring_cable_behind_centre_mm"))),
            ("standing moment N m", lambda a, c: rng(lv(c, "standing_moment_nm")))],
    "C21": [("back travel full flexion / extension mm", lambda a, c: [c["K2b"]["pulley"]["back_travel_full_flex_mm"], c["K2b"]["pulley"]["back_travel_full_ext_mm"]]),
            ("front travel mm", lambda a, c: [c["K2b"]["pulley"]["front_travel_full_flex_mm"], c["K2b"]["pulley"]["front_travel_full_ext_mm"]]),
            ("stepped mismatch, even motion mm", lambda a, c: c["K2b"]["pulley"]["mismatch_even_motion_mm"]),
            ("lost motion stepped / profiled deg", lambda a, c: [c["K2b"]["pulley"]["lost_motion_at_reversal_stepped_deg"], c["K2b"]["pulley"]["lost_motion_at_reversal_profiled_deg"]]),
            ("profiled mismatch mm", lambda a, c: c["K2b"]["pulley"]["profiled_pulley_mismatch_loaded_cases_mm"]),
            ("fixed pivots, stepped mm", lambda a, c: c["K2b"]["pulley"]["same_shapes_on_fixed_pivots_stepped_mm"])],
    "C22": [("largest kink deg", lambda a, c: max(lv(c, "kink_deg"))),
            ("longest flare mm", lambda a, c: max(lv(c, "flare_length_mm"))),
            ("deepest flare mm", lambda a, c: max(lv(c, "flare_depth_mm"))),
            ("tension lost, bend + twist %", lambda a, c: c["K2b"]["score"]["s10_tension_lost_pct"])],
    "C23": [("driven twist each way deg", lambda a, c: c["K2b"]["twist"]["driven_range_each_way_deg"]),
            ("joint angle deg", lambda a, c: c["K2b"]["twist"]["joint_angle_deg"]),
            ("shaft slide mm", lambda a, c: c["K2b"]["twist"]["shaft_slide_mm"]),
            ("facet force per facet N", lambda a, c: rng([r["force_per_facet_n"] for r in c["K2b"]["twist"]["lumbar_facets"]])),
            ("facet distance from the mid-line mm", lambda a, c: rng([r["facet_from_midline_mm"] for r in c["K2b"]["twist"]["lumbar_facets"]])),
            ("facet stress MPa", lambda a, c: rng([r["bearing_stress_mpa"] for r in c["K2b"]["twist"]["lumbar_facets"]]))],
    "C24": [("under the flange at 1200 N MPa", lambda a, c: c["K2b"]["score"]["s11_printed_stress"]["under_insert_flange_preload_mpa"]),
            ("at the peak squeeze MPa", lambda a, c: c["K2b"]["score"]["s11_printed_stress"]["under_insert_flange_peak_mpa"]),
            ("PETG strength used / sustained MPa", lambda a, c: [c["K2b"]["score"]["s11_printed_stress"]["petg_short_term_mpa"],
                                                                 c["K2b"]["score"]["s11_printed_stress"]["petg_sustained_allow_mpa"]])],
    "C25": [("K2b parts / kinds", lambda a, c: [c["K2b"]["score"]["s5_parts"], c["K2b"]["score"]["s5_distinct"]]),
            ("K2b mass kg", lambda a, c: c["K2b"]["score"]["s6_mass_kg"]),
            ("K1 parts / kinds", lambda a, c: [c["K1"]["s5_parts"], c["K1"]["s5_distinct"]])],
    "C26": [("T8/9: length mm, driven deg, parts", lambda a, c: [c["K2b_first_level"]["T8/9"]["column_length_mm"], c["K2b_first_level"]["T8/9"]["twist"]["driven_range_each_way_deg"],
                                                                  c["K2b_first_level"]["T8/9"]["score"]["s5_parts"]]),
            ("T8/9: nod deg", lambda a, c: [c["K2b_first_level"]["T8/9"]["score"]["s8_nod_deg"]["pa12_cf10"], c["K2b_first_level"]["T8/9"]["score"]["s8_nod_deg"]["petg"]]),
            ("T8/9: worst level error deg", lambda a, c: c["K2b_first_level"]["T8/9"]["score"]["s9_shape_under_load"]["worst_level_deviation_deg"]),
            ("T7/8: length mm, driven deg, parts", lambda a, c: [c["K2b_first_level"]["T7/8"]["column_length_mm"], c["K2b_first_level"]["T7/8"]["twist"]["driven_range_each_way_deg"],
                                                                  c["K2b_first_level"]["T7/8"]["score"]["s5_parts"]]),
            ("T7/8: worst level error deg", lambda a, c: c["K2b_first_level"]["T7/8"]["score"]["s9_shape_under_load"]["worst_level_deviation_deg"])],
    "C27": [],                                                                                # read from the two levels.json files (r1_levels_metrics)
    "C28": [("forward / back / side / twist range deg", lambda a, c: [c["K2b"]["totals_deg"][k] for k in ("flexion", "extension", "side_bend", "twist")])],
    "C29": [("share-matched set: share error uniform / tapered %", lambda a, c: [c["K1"]["share_matched_set"]["s1_share_error_pct_bend"],
                                                                                c["K1"]["share_matched_set"]["with_the_tapered_levers"]["s1_share_error_pct_bend"]]),
            ("its squash mm", lambda a, c: c["K1"]["share_matched_set"]["squash_mm"]),
            ("its nod at 50 mm deg", lambda a, c: c["K1"]["share_matched_set"]["nod_deg_at_50mm"]),
            ("squeeze to stay closed at every angle N", lambda a, c: c["K1"]["share_matched_set"]["largest_squeeze_to_stay_closed_n"]),
            ("moments at full range N m", lambda a, c: rng([d["moment_at_full_range_nm"] for d in c["K1"]["share_matched_set"]["discs"]]))],
    "C30": [("junction fill mm", lambda a, c: rng(lv(c, "spinous_gap_to_fill_mm", JUNC))),
            ("L2/3..L4/5 fill mm", lambda a, c: rng(lv(c, "spinous_gap_to_fill_mm", ("L2/3", "L3/4", "L4/5")))),
            ("L1/2 and L5/S1 fill (negative = trim) mm", lambda a, c: lv(c, "spinous_gap_to_fill_mm", ("L1/2", "L5/S1"))),
            ("junction fill ahead of the tip line mm", lambda a, c: rng(lv(c, "spinous_stop_ahead_of_the_tips_mm", JUNC))),
            ("L4/5 and L5/S1 stop ahead of the tip line mm", lambda a, c: lv(c, "spinous_stop_ahead_of_the_tips_mm", ("L4/5", "L5/S1")))],
    "C31": [("pulley radii front / back mm", lambda a, c: [c["K2b"]["pulley"]["input_shafts"]["bend_front_radius_mm"], c["K2b"]["pulley"]["input_shafts"]["bend_back_radius_mm"]]),
            ("bend shaft torque N m", lambda a, c: c["K2b"]["pulley"]["input_shafts"]["bend_shaft_torque_nm"]),
            ("side shaft torque N m", lambda a, c: c["K2b"]["pulley"]["input_shafts"]["side_shaft_torque_nm"]),
            ("twist shaft N m", lambda a, c: c["K2b"]["pulley"]["input_shafts"]["twist_shaft_torque_nm"])],
}


def r1_levels_metrics(path):
    """C27's numbers: centre residuals against spine_column.json and the level sizes, read from a levels.json."""
    d = json.loads(Path(path).read_text(encoding="utf-8"))
    chk = {r["vertebra"]: r for r in d["column"]["spine_column_check"]}
    lvls = {r["level"]: r for r in d["levels"]}
    names = ("T9/10", "T10/11", "T11/12", "T12/L1") + LUMB

    def off(v):
        return chk[v]["body_centre_offset_mm"][0]

    def norm(v):
        return round(math.sqrt(sum(x * x for x in chk[v]["body_centre_offset_mm"])), 2)
    out = [("body-centre offset along ap, L2 / L3 / L4 / L5 mm", [off(v) for v in ("L2", "L3", "L4", "L5")]),
           ("body-centre offset, length, T9..L5 largest mm", max(norm(v) for v in ("T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"))),
           ("disc depth mm", rng([lvls[n]["disc"]["depth_mm"] for n in names])),
           ("disc width mm", rng([lvls[n]["disc"]["width_mm"] for n in names])),
           ("disc thickness mm", rng([lvls[n]["disc"]["thickness_mm"]["mean"] for n in names])),
           ("pitch mm", rng([lvls[n].get("pitch_below_mm") for n in names])),
           ("canal inscribed mm", rng([(lvls[n]["local"]["canal"].get("lower") or {}).get("inscribed_diameter_mm") for n in names]))]
    return out


# ================================================================================================================ dg-006 evidence and verdicts (R3)

LC, CO, TW, RT, LV, TG, SH, DY, PA, RV = ("leadcheck.json", "column.json", "twist.json", "retention.json", "levels.json", "targets.json",
                                          "sheaf.json", "dynamics.json", "parts.json", "reversal.json")
SCRIPT = {LC: "leadcheck.py", CO: "column.py", TW: "twist.py", RT: "retention.py", LV: "levels.py", TG: "(input, targets.json)", SH: "sheaf.py",
          DY: "dynamics.py", PA: "parts.py", RV: "reversal.py"}
KCROWN = "K crown (round 1 K2b, insert 2 mm forward)"

# claim -> (verdict, causes, reason, [(label, file, key path)])
VERDICTS = {
    "C1": ("overturned", ["new preload", "sourced input"],
           "the 7.25 deg disc nod is the one-sided case; with both tendon pairs preloaded the unbonded disc column nods about 2 deg, but at the "
           "squeeze G2 needs the unbonded disc fails its sourced static strain limit at 4 levels and the print exceeds PETG's sourced long-term "
           "allowable (2.56 MPa, not the 3.4 MPa 25 % rule); the PA12-CF escape rests on an unsourced creep figure",
           [("D_unbonded nod gov upright deg", CO, ("design_points", "D_unbonded", "nod_gov_upright_deg")),
            ("D_unbonded nod gov mid deg", CO, ("design_points", "D_unbonded", "nod_gov_mid_deg")),
            ("D_unbonded G2 standing squeeze N", CO, ("gates", "D_unbonded", "G2", "standing_squeeze_n")),
            ("D_unbonded worst disc strain miss", CO, ("gates", "D_unbonded", "G5", "components", "disc_strain", "worst_miss")),
            ("PETG long-term allowable MPa", CO, ("gates", "D_unbonded", "G5", "components", "print_long_term_petg", "allowable_mpa")),
            ("D_unbonded print standing MPa", CO, ("gates", "D_unbonded", "G5", "components", "print_long_term_petg", "standing_stress_max_mpa"))]),
    "C2": ("holds", [], "round 1's uniform-lever, single-tendon arithmetic; fresh geometry moves the residual ratio 3.4 to 3.3", []),
    "C3": ("holds", [], "disc-only arithmetic with no geometry input that changed; fatigue in compression still has no source", []),
    "C4": ("holds", [], "tendon force and one-sided stretch arithmetic; the 8.34 kN row behind the 5.84 factor is now sourced (S3i, fetch-summary)",
           [("4 mm 7x19 316 breaking load kN (sourced)", TG, ("r2", "sourced", "cable_mbl_4mm_7x19_kn", "stainless_316_s3i"))]),
    "C5": ("holds", [], "kink and flare geometry at T9/10 is unchanged by the regeneration", []),
    "C6": ("changed", ["fresh geometry", "sourced input"],
           "the conclusion (no joint at every disc) stands and is stronger: the sourced joints are 57.2 to 76.2 mm long, not 34 mm; the canal "
           "slide grows to 22.6 mm on the regenerated canal positions",
           [("Ruland US10 length mm", TW, ("constants", "joints", "Ruland US10", "length_mm")),
            ("Ruland US14 length mm", TW, ("constants", "joints", "Ruland US14", "length_mm")),
            ("backlash per joint arcmin (low, high)", TW, ("constants", "backlash_single_arcmin"))]),
    "C7": ("holds", [], "free-level ranges come from targets.json ranges, unchanged; this round's leadcheck reproduces 12.6 and 6.9 deg; "
                        "the lumbar split behind them is still unsourced",
           [("three free levels, side each way deg", LC, ("job1_walking_sealed", "free_level_ranges", "three", "side_each_way_deg")),
            ("two free levels, side each way deg", LC, ("job1_walking_sealed", "free_level_ranges", "two", "side_each_way_deg"))]),
    "C8": ("holds", [], "sensor count arithmetic; no input changed", []),
    "C9": ("changed", ["new preload"],
           "the conclusion stands and is stronger: the stiffness scales with tension, and the tendons now carry 3 to 4 kN standing, not 1.2 kN",
           [("cardan_junction D_keyed: torque to full junction twist N m", TW, ("options", "cardan_junction", "families", "D_keyed", "torque_to_full_twist_nm"))]),
    "C10": ("changed", ["new preload", "new family"],
            "the friction scales with the squeeze, now about 4 kN: a custom POM cup at r_p 12 to 14 mm gives 19 to 25 N m (mu 0.2); a stiffer "
            "ring (T_full 1200) keeps friction below the ring's full-range moment (0.32 to 0.64) but leaves a stick band of 1.1 to 4.8 deg per "
            "level, so friction still blurs the share",
            [("B_custom r_p 14, T9/10 friction mu 0.2 N m", LC, ("job5_custom_pivot", "options", "14", "levels", 0, "friction", "0.2", "friction_nm")),
             ("B_custom r_p 14, L4/5 stick band fwd deg", LC, ("job5_custom_pivot", "options", "14", "levels", 7, "friction", "0.2", "by_t_full", "1200", "stick_band_deg", "forward"))]),
    "C11": ("holds", [], "closed-form rolling statics checked by round 1's tests; no input", []),
    "C12": ("changed", ["fresh geometry"],
            "the radius rule is a design equation and stands; its lumbar radii move with the regenerated levels; the crown family itself is "
            "disproven under preload (C29 overturned)",
            []),
    "C13": ("changed", ["fresh geometry", "new preload"],
            "the conclusion (stops and lever layout set the loaded shape) stands; this round's preloaded, ratio-matched carried column has a "
            "worst loaded level error of about 3 deg",
            [("L2 B_custom_core worst level error loaded deg", LC, ("carried", "B_custom_core", "m1_worst_level_error_loaded_deg")),
             ("L1 D_keyed_core worst level error loaded deg", LC, ("carried", "D_keyed_core", "m1_worst_level_error_loaded_deg"))]),
    "C14": ("changed", ["new preload"],
            "strap and spinous stops still carry the end-of-range moments; with the new preload the loads rise",
            [("L2 largest strap N", LC, ("carried", "B_custom_core", "stops", "largest_strap_n")),
             ("L2 largest spinous N", LC, ("carried", "B_custom_core", "stops", "largest_spinous_n")),
             ("L2 largest side strap N", LC, ("carried", "B_custom_core", "stops", "largest_side_strap_n"))]),
    "C15": ("overturned", ["sourced input", "new preload"],
            "the 8.34 kN was a real 4 mm stainless row, not a scaled one (now sourced, S3i fetch-summary); and for the crown under the required "
            "preload the 2 x 4 mm set falls to a factor of 1.56 at the x1.12 corner (3 x 4 mm gives 3.3), so 'enough' no longer holds for K2b; "
            "it does hold for the fixed-pivot columns",
            [("4 mm 7x19 316 breaking load kN", TG, ("r2", "sourced", "cable_mbl_4mm_7x19_kn", "stainless_316_s3i")),
             ("K cable factor x1.12 (2 x 4 mm)", LC, ("carried", "K", "cable_factor_min_x1_12")),
             ("K_3x4 least cable factor x1.12", CO, ("design_points", "K_3x4", "cable_factor_min_combined")),
             ("L2 cable factor x1.12 back", LC, ("carried", "B_custom_core", "cable_factor_x1_12", "back"))]),
    "C16": ("overturned", ["new preload"],
            "2.0 to 2.4 deg (K2b) and 7.25 deg (K1) are one-sided nods; with both pairs taut the squash is pinned: K nods -0.37 / 2.35 deg "
            "and the carried fixed-pivot column about 0.5 deg at the governing load",
            [("K nod gov upright deg", CO, ("design_points", "K", "nod_gov_upright_deg")),
             ("K nod gov mid deg", CO, ("design_points", "K", "nod_gov_mid_deg")),
             ("L2 nod gov upright deg", LC, ("carried", "B_custom_core", "nod_gov_upright_deg")),
             ("L2 nod gov mid deg", LC, ("carried", "B_custom_core", "nod_gov_mid_deg"))]),
    "C17": ("changed", ["new preload"],
            "hardened steel is still needed; at K's preloaded peak squeeze the contact pressure rises by the cube root of the squeeze ratio "
            "(derived below); K's crown contact was not recomputed with its own solver this round",
            [("K peak squeeze N", CO, ("design_points", "K", "peak_squeeze_n"))]),
    "C18": ("overturned", ["new preload"],
            "at the preloaded standing squeeze the friction needed to carry the weight above falls below greased steel (0.16), so friction "
            "alone no longer forces a shear keeper; moot for a disproven family",
            [("K standing squeeze N", CO, ("design_points", "K", "standing_squeeze_n"))]),
    "C19": ("overturned", ["new requirement"],
            "Joe now requires the drives to hold the preload against each other (ruling 2); the spring loop that avoided it goes, and the "
            "6-tendon pattern is the one carried, with every group at 300 N or more",
            [("L2 preload back N", LC, ("carried", "B_custom_core", "preload", "back")),
             ("L2 preload front N", LC, ("carried", "B_custom_core", "preload", "front")),
             ("L2 preload side N", LC, ("carried", "B_custom_core", "preload", "side"))]),
    "C20": ("overturned", ["new requirement"],
            "the looped spring cable and its 1200 N spring are removed: the tendons supply the squeeze (standing squeeze of the carried column)",
            [("L2 standing squeeze N", LC, ("carried", "B_custom_core", "standing_squeeze_n")),
             ("L1 standing squeeze N", LC, ("carried", "D_keyed_core", "standing_squeeze_n"))]),
    "C21": ("overturned", ["new requirement", "fresh geometry"],
            "fixed pivots with ratio-matched levers have zero pair mismatch and zero dead band at any preload (no take-up, no lost motion); the "
            "crown's mismatch cannot be removed (pose-dependent lever ratio): a rigid loop gives about 14 kN of tension swing, a sprung take-up "
            "a 2.05 deg dead band",
            [("L2 dead band at reversal deg", LC, ("carried", "B_custom_core", "reversal", "dead_band_deg")),
             ("K stepped mismatch range mm", CO, ("variants", KCROWN, "mismatch", "stepped_range_mm")),
             ("K tension swing stepped N", CO, ("variants", KCROWN, "mismatch", "tension_swing_stepped_n")),
             ("K sprung take-up dead band deg", CO, ("variants", KCROWN, "mismatch", "sprung_take_up", "dead_band_deg"))]),
    "C22": ("holds", [], "kink and flare geometry within 5 % on the regenerated levels", []),
    "C23": ("overturned", ["fresh geometry", "sourced input"],
            "the joint angle is 6.1 to 6.7 deg in 3D (7.57 with twist), not 3.2; two sourced joints and a slider do not fit T9/10 to T11/12 "
            "(56.6 mm against 67.2 needed); no sourced joint both fits the canal and carries the drive torque at its angle",
            [("largest joint angle deg", TW, ("options", "cardan_junction", "cardan", "largest_joint_angle_deg")),
             ("US10 rated at angle over drive torque (D_keyed)", TW, ("options", "cardan_junction", "cardan", "joints", "Ruland US10", "rated_at_angle_over_drive_torque", "D_keyed")),
             ("US10 fits length", TW, ("options", "cardan_junction", "cardan", "joints", "Ruland US10", "fits_length")),
             ("backlash of the pair deg", TW, ("options", "cardan_junction", "cardan", "backlash_total_deg"))]),
    "C24": ("overturned", ["sourced input"],
            "a tensile across-layer strength (13.4 MPa) and an unsourced 25 % rule were used for a compressive load; the sourced compressive "
            "yield across the layers is 22.5 MPa and the creep law gives 2.56 MPa long-term; every preloaded family's print exceeds it",
            [("PETG compressive yield Z MPa", TG, ("r2", "sourced", "petg", "compressive_yield_z_mpa")),
             ("PETG long-term allowable MPa", CO, ("gates", "B", "G5", "components", "print_long_term_petg", "allowable_mpa")),
             ("B print standing MPa", CO, ("design_points", "B", "print", "standing_stress_max_mpa"))]),
    "C25": ("changed", ["new requirement"],
            "the preload, keyed discs or pivots, the metal centre path and no spring loop change the counts",
            [("L2 B_custom_core parts", PA, ("families", "B_custom_core", "totals", "parts")),
             ("L2 B_custom_core mass g", PA, ("families", "B_custom_core", "totals", "mass_g")),
             ("L1 D_keyed_core parts", PA, ("families", "D_keyed_core", "totals", "parts"))]),
    "C26": ("changed", ["new preload"],
            "length, driven twist and part count per added level stand; the nod figures are one-sided (C16 overturned) and the worst level "
            "error moves with the regenerated lumbar geometry",
            []),
    "C27": ("changed", ["fresh geometry"],
            "the copies are still stale (confirmed: 3.2 to 19.1 mm at L2 to L5); the lumbar meshes were regenerated from the committed fit, "
            "which reproduces torso_fit.json, and every level size here now comes from them",
            [("largest body-centre offset T9..L5, regenerated mm", LV, ("column", "spine_column_check_max_mm")),
             ("T9..L5 within 1 mm", LV, ("column", "spine_column_check_pass_t9_to_l5"))]),
    "C28": ("holds", [], "ranges from targets.json, unchanged", []),
    "C29": ("overturned", ["new preload", "sourced input"],
            "K1 is not promising under preload: the unbonded disc fails its static strain limit at the G2 squeeze; K2b fails cables (1.56) and "
            "lost motion (rigid loop or a 2.05 deg take-up band) under preload, so neither round 1 lead survives",
            [("D_unbonded worst disc strain miss", CO, ("gates", "D_unbonded", "G5", "components", "disc_strain", "worst_miss")),
             ("K cable factor x1.12", LC, ("carried", "K", "cable_factor_min_x1_12")),
             ("K sprung take-up dead band deg", LC, ("carried", "K", "sprung_take_up_dead_band_deg"))]),
    "C30": ("changed", ["fresh geometry"],
            "the junction fills stand; the lumbar values were from stale meshes and are replaced: L1/2 is now a +3.4 mm gap (a 0.2 mm fill, "
            "not a 5.6 mm trim), and the L4/5 and L5/S1 stops sit 12.6 to 17.2 mm ahead of the tip line, not 1.5 mm ahead and 7.3 mm behind",
            []),
    "C31": ("changed", ["new preload", "new requirement"],
            "ratio-matched levers and the preload change the drive: pulley front / back 0.57 and the largest shaft torque of the carried column",
            [("L2 largest shaft torque N m", LC, ("carried", "B_custom_core", "drive", "shaft_torque_largest_nm")),
             ("L2 pulley front / back", LC, ("carried", "B_custom_core", "drive", "pulley_front_over_back"))]),
}

WEAKENED = [
    {"claim": "C6", "was": "joint rows (Huco 13 mm, 65 N m break, 34 mm) unsourced; backlash 0.5 to 1.0 deg per joint unsourced; stale lumbar canal",
     "found": "Ruland US10 / US14 and HPC JCS02/SS rows (hardware.md, fetch-summary): 57.2 to 76.2 mm long; backlash per joint 28 to 45 arcmin "
              "from twist.py's constants (hardware.md lists per-size backlash as not sourced); canal from the regenerated meshes",
     "resolved": "partly"},
    {"claim": "C7", "was": "Pearcy 1984 per-level flexion / extension split unsourced; stale lumbar meshes",
     "found": "anatomy-dynamics.md S1 (Pearcy 1985 thesis) holds the table but its OCR is unreadable through the fetch tool: still unsourced; "
              "S2 (upright MRI, fetch-summary) supports the shape only; meshes regenerated",
     "resolved": "partly"},
    {"claim": "C21", "was": "lumbar geometry from stale meshes; poses outside the 26 holds and combined axes not covered",
     "found": "regenerated meshes; this round's full solve over the walking reversal cases, both axes, shows zero dead band for ratio-matched "
              "fixed pivots and no fix for the crown; the claim is overturned",
     "resolved": "yes"},
    {"claim": "C23", "was": "joint rows 'matched by order', backlash unsourced, lumbar facet positions from stale meshes",
     "found": "joint rows re-read (hardware.md, fetch-summary; angle and speed basis of the Ruland rating not stated); backlash per size still "
              "unsourced; facets from the regenerated meshes; the claim is overturned",
     "resolved": "partly"},
    {"claim": "C24", "was": "the 25 % sustained-load fraction unsourced; a tensile layer strength used",
     "found": "materials.md P1 (Mercado-Colmenero 2020, compressive yield Z 22.5 MPa, fetch-summary) and P6 (Romeijn 2022 creep law, flexural, "
              "22 h, fetch-summary): 2.56 MPa at 1 % in 10^4 h ([design] criterion); compressive creep of printed PETG still unsourced",
     "resolved": "partly"},
]


def num_drift(o, n):
    if isinstance(o, bool) or isinstance(n, bool) or o is None or n is None:
        return None
    if isinstance(o, (int, float)) and isinstance(n, (int, float)):
        return abs(n - o) if o == 0 else 100.0 * abs(n - o) / abs(o)
    if isinstance(o, (list, tuple)) and isinstance(n, (list, tuple)) and len(o) == len(n):
        ds = [num_drift(x, y) for x, y in zip(o, n)]
        ds = [d for d in ds if d is not None]
        return max(ds) if ds else None
    return None


def derived(c_new, ev):
    """R4: the two derived numbers (C17, C18)."""
    k = c_new["K2b"]
    out = {}
    n_pk_r1, p_pk_r1 = k["tendons_n"]["squeeze_peak"], k["contact"]["peak_mpa"]
    n_pk = ev["C17"][0]["value"]
    out["C17"] = [{"label": "K crown contact pressure at its preloaded peak squeeze MPa (derived: round 1 peak x (N_K / N_r1)^(1/3), point contact)",
                   "value": p_pk_r1 * (n_pk / n_pk_r1) ** (1 / 3)},
                  {"label": "yield strength needed at that peak MPa (derived: pressure / 1.6, round 1's rule)", "value": p_pk_r1 * (n_pk / n_pk_r1) ** (1 / 3) / 1.6}]
    w = k["shear"]["weight_above_n"]
    n_st = ev["C18"][0]["value"]
    out["C18"] = [{"label": "friction needed at K's preloaded standing squeeze (derived: weight above / squeeze)", "value": w / n_st}]
    return out


def load(fn):
    return json.loads((DATA / fn).read_text(encoding="utf-8"))


def run(scratch_root=None):
    tmp = Path(scratch_root) if scratch_root else Path(tempfile.mkdtemp(prefix="dg006_carryover_"))
    try:
        a1, c1, a1_raw, c1_raw = run_round1(R1_DATA / "levels.json", tmp / "r1")
        a2, c2, _, _ = run_round1(DATA / "levels.json", tmp / "r2geo")
    finally:
        if not scratch_root:
            shutil.rmtree(tmp, ignore_errors=True)
    repro = {"audit_json_identical": a1_raw == (R1_DATA / "audit.json").read_bytes(),
             "candidates_json_identical": c1_raw == (R1_DATA / "candidates.json").read_bytes()}
    files = {}
    rows = []
    ev_all = {}
    for i in range(1, 32):
        cid = f"C{i}"
        verdict, causes, reason, evid = VERDICTS[cid]
        mets = []
        if cid == "C27":
            for (lab, o), (_, n) in zip(r1_levels_metrics(R1_DATA / "levels.json"), r1_levels_metrics(DATA / "levels.json")):
                mets.append({"label": lab, "round1": o, "fresh_geometry": n, "drift_pct": num_drift(o, n)})
        else:
            for lab, fn in R1_METRICS[cid]:
                o, n = fn(a1, c1), fn(a2, c2)
                mets.append({"label": lab, "round1": o, "fresh_geometry": n, "drift_pct": num_drift(o, n)})
        ds = [m["drift_pct"] for m in mets if m["drift_pct"] is not None]
        ev = []
        for lab, fn, key in evid:
            if fn not in files:
                files[fn] = load(fn)
            ev.append({"label": lab, "file": f"package/data/{fn}", "script": SCRIPT[fn], "key": list(key), "value": g(files[fn], *key)})
        ev_all[cid] = ev
        rows.append({"claim": cid, "verdict": verdict, "causes": causes, "reason": reason, "round1_numbers": mets,
                     "geometry_drift_max_pct": max(ds) if ds else None, "dg006": ev})
    der = derived(c2, ev_all)
    for r in rows:
        r["derived"] = der.get(r["claim"], [])
    counts = {v: sum(1 for r in rows if r["verdict"] == v) for v in ("holds", "changed", "overturned")}
    return {"schema": "dg-006-carryover/1", "rules": __doc__.split("RULES")[1].strip(), "tolerance_pct": TOL_PCT,
            "round1_reproduction": repro, "levels_keys_missing": levels_keys_missing(),
            "round1_claims_file": "experiments/dg-005-spine-column/package/claims.md",
            "rows": rows, "counts": counts, "overturned": [r["claim"] for r in rows if r["verdict"] == "overturned"],
            "weakened": WEAKENED}


# ================================================================================================================ output

def rnd(x, n=4):
    if isinstance(x, float):
        if x == 0 or not math.isfinite(x):
            return x
        return float(f"{x:.{n}g}")
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, list):
        return [rnd(v, n) for v in x]
    return x


def fmt(v):
    if v is None:
        return "-"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, float):
        return f"{v:.3g}" if abs(v) < 1000 else f"{v:.0f}"
    if isinstance(v, list):
        return " / ".join(fmt(x) for x in v)
    return str(v)


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(str(c).replace("|", "/") for c in r) + " |" for r in rows]
    return out


def markdown(o):
    c = o["counts"]
    L = ["# dg-006 carry-over of round 1's 31 claims (ticket part A)", "",
         "Written by `package/scripts/carryover.py` (no hand editing). Rules in the script's docstring. Round 1's `audit.py` and `candidates.py` "
         "were rerun unchanged, once on round 1's levels.json (reproduction: audit.json identical "
         f"{fmt(o['round1_reproduction']['audit_json_identical'])}, candidates.json identical {fmt(o['round1_reproduction']['candidates_json_identical'])}) "
         "and once on this round's regenerated levels.json, with round 1's targets.json, so only the geometry changes. Keys round 1's "
         f"spinelib needs that the new levels.json lacks: {', '.join(o['levels_keys_missing']) or 'none'}.", "",
         f"Verdicts: {c['holds']} hold, {c['changed']} changed, {c['overturned']} overturned ({', '.join(o['overturned'])}). 'holds' needs every "
         f"quoted number within {o['tolerance_pct']:g} % on fresh geometry and no new requirement or source touching the claim.", "",
         "## Verdicts", ""]
    rows = []
    for r in o["rows"]:
        ev = "; ".join(f"{e['label']} {fmt(e['value'])} ({e['script']}, {e['file'].split('/')[-1]} {'.'.join(str(k) for k in e['key'])})" for e in r["dg006"])
        ev += "".join(f"; {d['label']} {fmt(d['value'])}" for d in r["derived"])
        rows.append([r["claim"], r["verdict"], ", ".join(r["causes"]) or "-", fmt(r["geometry_drift_max_pct"]), r["reason"], ev or "-"])
    L += table(["Claim", "Verdict", "Cause", "Largest drift on fresh geometry %", "Why", "This round's numbers (script, file key)"], rows)
    L += ["", "## Round 1's quoted numbers, rerun on the regenerated geometry", ""]
    rows = []
    for r in o["rows"]:
        for m in r["round1_numbers"]:
            rows.append([r["claim"], m["label"], fmt(m["round1"]), fmt(m["fresh_geometry"]), fmt(m["drift_pct"])])
    L += table(["Claim", "Number", "Round 1", "Fresh geometry", "Drift %"], rows)
    L += ["", "C11 quotes no number (closed-form checks in round 1's tests). C27's numbers are read from the two levels.json files.", "",
          "## The five claims Athena weakened in round 1", ""]
    L += table(["Claim", "Unsourced or stale in round 1", "This round", "Resolved"], [[w["claim"], w["was"], w["found"], w["resolved"]] for w in o["weakened"]])
    return "\n".join(L) + "\n"


def round1_missing(r1_pkg=None):
    """True when round 1's package (scripts and data) is not in this checkout."""
    p = Path(r1_pkg) if r1_pkg else R1_PKG
    return not ((p / "scripts" / "audit.py").exists() and (p / "scripts" / "candidates.py").exists() and (p / "data" / "levels.json").exists())


def main(argv=None, r1_pkg=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    if round1_missing(r1_pkg):
        sys.stderr.write("carryover.py: round 1's package experiments/dg-005-spine-column/ (package/scripts/audit.py, candidates.py and "
                         "package/data/levels.json) was not found in this checkout. Include it in the export (fy agents package --include "
                         "experiments/dg-005-spine-column) and rerun; nothing was written.\n")
        raise SystemExit(2)
    o = rnd(run())
    d = Path(a.out) if a.out else DATA
    d.mkdir(parents=True, exist_ok=True)
    for name, text in (("carryover.json", json.dumps(o, indent=1, sort_keys=True) + "\n"), ("carryover.md", markdown(o))):
        tmp = d / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8", newline="\n")
        os.replace(tmp, d / name)
    print(f"carryover.json and carryover.md written to {d}: {o['counts']}")


if __name__ == "__main__":
    main()
