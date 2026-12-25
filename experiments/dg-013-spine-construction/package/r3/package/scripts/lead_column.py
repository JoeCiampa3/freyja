"""dg-007 lead column as detailed: ONE evaluation of the column with detail.json's moved pivots and every spring arrangement on the same
footing, so the package quotes one standing squeeze, one pivot pressure pair per case and one set of gates.

Entry point: python lead_column.py   -> package/data/lead_column.json (about 70 s; no meshes needed). Run after detail.py, spring_fit3.py
and bom.py (it reads detail.json, spring_fit3.json, spring_set.json, materials.json and bom.json's G1).

What "as detailed" means here (all read from package/data/detail.json, nothing re-chosen):
  - tendon levers: levers.layout.back (front = 0.57 x back, round 2's matched ratio), the moved pivots' layout;
  - cable preload: headline.new_rule_j6.preload (round 2's J6 rule as detail_fit.py applied it; NOTE: detail_fit.py searched that
    preload on round 2's family B, which carries the ring's joint stiffness, so 941 / 1400 / 300 N was chosen for a ring column);
  - pivot areas per level: pivot_pressure_new (area = squeeze / pressure, i.e. the chosen r_p per level and the moved pivots);
  - spring levers: the sets below were built by spring_fit2.py / spring_fit3.py about the moved pivots (pivot_shift_mm already in
    their unit levers).
The three cases:
  (a) no_springs      no joint stiffness element at all (stops only): spring_fit3.springs_off_set;
  (b) stock_that_fits the stock units that fit today (spring_fit2's fitting stock units + the disc side pair that fits at L4/5):
                      spring_fit3.json part2.best_buildable.set; this is the slider page's default preset;
  (c) ring_reference  round 2's ring at T_full 1200 on the same levers and preload (does NOT fit, C39): for comparison only. This is
                      the configuration of detail.json's headline.new_rule_j6, reproduced here as a check.
Every case runs springlib.evaluate on both share bases (round 2's range shares, memo 121's basis; and rom.json's in-vivo shares).
The levers and preload of (b) are taken from detail.json at full precision (spring_fit3.json stores them at 4 significant figures).

Spring squeeze reconciliation: the largest pivot axial load in any hold, the standing case and the unloaded full-range poses (forward,
back, side end, no load) with each spring arrangement, against the same without springs, as a percentage; materials.json's cup verdict
used +36 % and +58 % allowances from P1's force table; this says which is real. Extra arrangements for that comparison only: the
hypothetical balanced couple (spring_fit3.json part2.hypothetical_couple_1200.set) and A1's formula sizing at T_full 1200
(springlib.size_set, dual rate, no preload, detail levers and pivot shifts, J6 preload).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import spring_fit2 as F  # noqa: E402
import spring_fit3 as F3  # noqa: E402

S = F.S
DATA = F.DATA
OUT = DATA / "lead_column.json"

CUPS = [("pom_c (own creep modulus)", "POM-C, own creep modulus"), ("pom_c (ISO 604 x K_POM)", "POM-C, ISO 604 x K_POM"),
        ("pet_p_tx (Ertalyte TX)", "PET-P Ertalyte TX"), ("peek_bearing (Ketron HPV)", "bearing PEEK Ketron HPV")]
OLD_LIMIT = {"long_term_allow_mpa": 10.0, "short_term_allow_mpa": 100.0 / 1.5, "tag": "[design, unsourced] (round 2's POM 10 MPa and 100 / 1.5)"}
REACH = 1e-7          # rad short of the full range for the unloaded full-range poses (cables_and_drive's own margin)


def load():
    inp = F.load_inputs()
    det = json.loads((DATA / "detail.json").read_text(encoding="utf-8"))
    s3 = json.loads((DATA / "spring_fit3.json").read_text(encoding="utf-8"))
    sset = json.loads((DATA / "spring_set.json").read_text(encoding="utf-8"))
    return inp, det, s3, sset


def with_detail(ss, inp):
    out = json.loads(json.dumps(ss))
    out["levers_back_mm"] = list(inp["levers_back"])
    out["cable_preload_n"] = dict(inp["preload_j6"])
    return out


def cases(inp, s3):
    return {"no_springs": with_detail(F3.springs_off_set(inp), inp),
            "stock_that_fits": with_detail(s3["part2"]["best_buildable"]["set"], inp),
            "ring_reference": with_detail(S.reference_set(), inp)}


def extra_sets(inp, s3):
    shift = [inp["shift"][n] for n in inp["names"]]
    a1 = S.size_set(1200.0, S.load_shares(basis="round2"), "dual", 0.0, levers_back=list(inp["levers_back"]), pivot_shift_mm=shift,
                    cable_preload=dict(inp["preload_j6"]))
    return {"couple_hypothetical": with_detail(s3["part2"]["hypothetical_couple_1200"]["set"], inp), "a1_formula_1200": with_detail(a1, inp)}


# ------------------------------------------------------------------------------------------------------------ squeeze in every pose

def full_range_poses(an, pre):
    """N_pivot and spring axial force per level at the unloaded full-range poses (no external load, the shaft driven to the end)."""
    out = {}
    fe, lat = an.models(pre)["fe"], an.models(pre)["lat"]
    for lab, col, tot in (("full_flex", fe, float(an.flex.sum()) - REACH), ("full_ext", fe, -float(an.ext.sum()) + REACH),
                          ("full_side", lat, float(an.lb.sum()) - REACH)):
        try:
            r = col.x_for_total(np.zeros(an.n), tot)
            out[lab] = {"reachable": True, "N_pivot_n": [float(x) for x in r["N_pivot"]], "spring_axial_n": [float(x) for x in r["spring_axial"]],
                        "squeeze_n": float(r["N"])}
        except RuntimeError as e:
            out[lab] = {"reachable": False, "why": str(e)}
    return out


def squeeze_everywhere(ss, sh):
    """Largest and lowest N_pivot over standing, every hold and the unloaded full-range poses; largest spring axial force."""
    an, pre = S.build_analysis(ss, sh)
    fe = an.models(pre)["fe"]
    st = fe.solve(fe.m_st, 0.0)
    hl = S.eval_holds(an, pre, sh)
    fr = full_range_poses(an, pre)
    rows = [("standing", [float(x) for x in st["N_pivot"]], [float(x) for x in st["spring_axial"]])]
    rows += [(h["case"], h["N_pivot_n"], h["spring_axial_n"]) for h in hl]
    rows += [(k, v["N_pivot_n"], v["spring_axial_n"]) for k, v in fr.items() if v["reachable"]]
    big = max(rows, key=lambda r: max(r[1]))
    low = min(rows, key=lambda r: min(r[1]))
    sp = max(rows, key=lambda r: max(abs(x) for x in r[2]))
    return {"standing_largest_n": max(rows[0][1]), "largest_n": max(big[1]), "largest_at": big[0],
            "largest_level": inp_names()[int(np.argmax(big[1]))], "lowest_n": min(low[1]), "lowest_at": low[0],
            "largest_spring_axial_n": max(abs(x) for x in sp[2]), "largest_spring_axial_at": sp[0],
            "standing_spring_axial_n": rows[0][2], "full_range": {k: ({"largest_N_pivot_n": max(v["N_pivot_n"])} if v["reachable"] else v)
                                                                 for k, v in fr.items()}}


_NAMES: list = []


def inp_names():
    return _NAMES


# ------------------------------------------------------------------------------------------------------------ one case, one basis

def pivot_table(ev, inp, mats):
    sq = ev["squeeze"]
    names = inp["names"]
    a_st = np.array([inp["areas"][n][0] for n in names])
    a_pk = np.array([inp["areas"][n][1] for n in names])
    p_st = np.array(sq["standing_N_pivot_n"]) / a_st
    p_pk = np.array(sq["peak_N_pivot_n"]) / a_pk
    allow = {r["material"]: r for r in mats["pivot_cup_verdict"]}
    lim = {}
    for key, label in CUPS:
        r = allow[key]
        lim[label] = {"long_term_allow_mpa": r["long_term_allow_mpa"], "short_term_allow_mpa": r["short_term_allow_mpa"], "tag": r["tag"]}
    lim["old POM 10 MPa [design]"] = dict(OLD_LIMIT)
    per = {}
    for i, n in enumerate(names):
        per[n] = {"standing_mpa": float(p_st[i]), "peak_mpa": float(p_pk[i]), "standing_N_pivot_n": float(sq["standing_N_pivot_n"][i]),
                  "peak_N_pivot_n": float(sq["peak_N_pivot_n"][i])}
    verdict = {}
    for label, l in lim.items():
        over_st = [n for n in names if per[n]["standing_mpa"] > l["long_term_allow_mpa"]]
        over_pk = [n for n in names if l["short_term_allow_mpa"] is not None and per[n]["peak_mpa"] > l["short_term_allow_mpa"]]
        verdict[label] = {**l, "ratio_standing": float(p_st.max() / l["long_term_allow_mpa"]),
                          "ratio_peak": (float(p_pk.max() / l["short_term_allow_mpa"]) if l["short_term_allow_mpa"] else None),
                          "levels_over_standing": over_st, "levels_over_peak": over_pk,
                          "pass": bool(not over_st and not over_pk and not sq["lift_off"])}
    return {"per_level": per, "largest_standing_mpa": float(p_st.max()), "largest_standing_level": names[int(p_st.argmax())],
            "largest_peak_mpa": float(p_pk.max()), "largest_peak_level": names[int(p_pk.argmax())], "by_cup": verdict,
            "area_basis": "detail.json pivot_pressure_new: area = squeeze / pressure per level (moved pivots, r_p per level); standing on the "
                          "upright area, peak on the full-tilt area",
            "rule": "standing N_pivot / area <= long-term allowable at every level, peak N_pivot / full-tilt area <= short-term / 1.5, no lift-off"}


def g2_block(ev):
    g = ev["g2"]
    worst = max(g["cases"], key=lambda r: r["dead_band_deg"])
    hyst = max(g["cases"], key=lambda r: r["hysteresis_frictionless_deg"])
    return {"dead_band_deg": g["dead_band_deg"], "pass": bool(g["pass"]), "rule": g["rule"],
            "governing_case": {k: worst[k] for k in ("mode", "axis", "config", "dead_band_deg", "both_slack_rotation_deg", "largest_jump_deg",
                                                     "jumps_confirmed", "bound_lsj_nm", "rotation_span_deg")},
            "dead_band_is": ("block rotation with BOTH bend tendon groups slack (no tendon holds the block: it swings between the stops)"
                             if worst["both_slack_rotation_deg"] >= worst["largest_jump_deg"] else
                             "a confirmed jump: a load step over which the block rotation snaps (one level crossing from stop to stop)"),
            "hysteresis_frictionless_largest_deg": hyst["hysteresis_frictionless_deg"],
            "hysteresis_case": f"{hyst['mode']} {hyst['axis']} {hyst['config']}",
            "first_slack_fe_nm": g["first_slack_fe_nm"], "first_slack_lat_nm": g["first_slack_lat_nm"],
            "least_stiffness_while_slack_nm_per_deg": g["least_stiffness_while_slack_nm_per_deg"],
            "least_taut_stiffness_at_zero_nm_per_deg": g["least_taut_stiffness_at_zero_nm_per_deg"],
            "lowest_N_pivot_n": g["lowest_N_pivot_n"]}


def holds_block(ev):
    mid = [h for h in ev["holds"] if abs(h["pose_fraction"]) < 1.0]
    rows = [{"case": h["case"], "redistribution_deg": h["redistribution_deg"], "chest_shift_mm": h["chest_shift_mm"], "kink_deg": h["kink_deg"],
             "levels_on_stops": h["levels_on_stops"]} for h in mid]
    hl = next((r for r in rows if r["case"] == "hang lean 60"), None)
    return {"holds": rows, "hang_lean_60": hl,
            "worst_redistribution": ev["worst_redistribution"], "worst_chest_shift": ev["worst_chest_shift"], "worst_kink": ev["worst_kink"],
            "levels_on_stops_max": max(r["levels_on_stops"] for r in rows), "levels_on_stops_at_hang_lean_60": hl["levels_on_stops"] if hl else None,
            "unloaded_share_error_pct_worst": 100 * ev["unloaded_share"]["worst_relative_error"]}


def one(ss, sh, inp, mats):
    ev = S.evaluate(ss, sh=sh, full=True)
    sq = ev["squeeze"]
    cab = ev["cables"]
    fq = ev["frequencies"]
    an, pre = S.build_analysis(ss, sh)
    fe = an.models(pre)["fe"]
    st = fe.solve(fe.m_st, 0.0)
    on_stop = int(np.sum(np.abs(st["stop"]) > 1e-9))
    held = int(np.sum(st["held"]))
    hs = {k: dict(fq[k]) for k in ("unsealed", "sealed")}
    for v in hs.values():
        if v.get("pitch_couple_nm_per_deg") is None:
            v["note"] = (f"the +/-1 N m probe does not move the block at upright standing: {on_stop} of {an.n} levels sit on a stop and {held} are "
                         f"held by a spring preload; the model's stops are rigid, so the held stiffness there is unbounded in the model and "
                         f"set in the robot by the stop pads' compliance (not modelled)")
    return {"preload_n": ev["preload_n"], "shares_source": ev["shares_source"],
            "standing_levels_on_stops": on_stop, "standing_levels_held_by_preload": held,
            "squeeze": {"standing_n": sq["standing_tendon_squeeze_n"], "standing_largest_N_pivot_n": sq["standing_largest_n"],
                        "peak_largest_N_pivot_n": sq["peak_largest_n"], "lowest_N_pivot_n": sq["lowest_n"], "lift_off": sq["lift_off"],
                        "standing_added_by_springs_n": sq["standing_added_by_springs_n"],
                        "everywhere": squeeze_everywhere(ss, sh)},
            "pivot_pressure": pivot_table(ev, inp, mats),
            "cables": {"factor_min": cab["cable_factor_min"], "factor_min_holds_only": cab["cable_factor_min_holds_only"],
                       "factor_by_group": cab["cable_factor_x1_12"], "peak_tension_n": cab["peak_tension_n"], "rule": cab["rule"],
                       "pass": bool(cab["cable_pass"])},
            "drive": {"shaft_torque_standing_nm": cab["drive"]["shaft_torque_standing_nm"], "shaft_torque_largest_nm": cab["drive"]["shaft_torque_largest_nm"],
                      "shaft_stroke_deg": cab["drive"]["shaft_stroke_deg"], "side_shaft_stroke_each_way_deg": cab["drive"]["side_shaft_stroke_each_way_deg"]},
            "nod": {k: ev["nod"][k] for k in ("gov_largest_deg", "gov_upright_deg", "gov_mid_deg", "walk_p95_unsealed_deg", "walk_p95_sealed_deg", "pass")},
            "g2": g2_block(ev),
            "held_stiffness": hs,
            "shape": holds_block(ev),
            "walking_sealed_largest_level_swing_deg": ev["walking_sealed"]["largest_level_swing_deg"],
            "travel_limited": ev["travel_limited"], "max_residual": ev["max_residual"], "n_levels": an.n}


# ------------------------------------------------------------------------------------------------------------ gates

def gates(case, r2, iv, det, sset, bom):
    g4d = det["gates"]["G4"]
    g5d = det["gates"]["G5"]
    out = {}
    out["G2"] = {"pass": r2["g2"]["pass"], "value_deg": r2["g2"]["dead_band_deg"], "criterion": r2["g2"]["rule"] + "; computed here, round 2 basis"}
    g4_items = {k: v["pass"] for k, v in g4d.items() if isinstance(v, dict)}
    spr = None
    if case == "stock_that_fits":
        spr = {"pass": bool(sset["gates"]["G4"]["pass"]), "levels_not_fitting": sset["gates"]["G4"]["value"].get("levels_not_fitting"),
               "source": "spring_set.json gates.G4 (the stock units and the disc pair: every unit inside skin - 5 mm, 1 mm off bone, off tendons)"}
    elif case == "ring_reference":
        spr = {"pass": False, "source": "the ring does not fit (claims: the ring row; spring_fit3.json part1.reference_ring)"}
    out["G4"] = {"pass": bool(g4d["pass"] and (spr is None or spr["pass"])), "column_items": g4_items,
                 "column_failing": sorted(k for k, v in g4_items.items() if not v), "springs": spr,
                 "criterion": "detail.json gates.G4 (seat, tube walls, tendon bosses, spacing, canal, stop pads against back bosses) and, with springs, "
                              "spring_set.json gates.G4 (unit room)"}
    pv = r2["pivot_pressure"]["by_cup"]
    cups_ok = sorted(k for k, v in pv.items() if v["pass"])
    g5_items = {k: v["pass"] for k, v in g5d.items() if isinstance(v, dict) and k not in ("cables", "pivot_pressure")}
    g5_items["cables (this case)"] = r2["cables"]["pass"]
    g5_items["pivot pressure (any cup material listed)"] = bool(cups_ok)
    life = None
    if case == "stock_that_fits":
        life = bool(sset["gates"]["G5_spring_life"]["pass"])
        g5_items["spring life"] = life
    out["G5"] = {"pass": all(g5_items.values()), "items": g5_items, "failing": sorted(k for k, v in g5_items.items() if not v),
                 "cups_passing": cups_ok, "cable_factor_min": r2["cables"]["factor_min"],
                 "criterion": "detail.json gates.G5 items other than cables and pivot pressure (plates, tube, mouth bearing, stop pads, cable bend "
                              "radius), recomputed here: cables >= 4 x1.12 over holds, walking p95 and unloaded full range; pivot pressure per level "
                              "against each cup's allowables (materials.json); with springs, spring life (spring_set.json)"}
    out["nod"] = {"pass": r2["nod"]["pass"], "value_deg": [r2["nod"]["gov_largest_deg"], r2["nod"]["walk_p95_unsealed_deg"], r2["nod"]["walk_p95_sealed_deg"]],
                  "criterion": "governing <= 3.0 deg, walking p95 <= 1.0 deg (round 2)"}
    ref_r, ref_c = S.cval("reference_redistribution_deg"), S.cval("reference_chest_shift_mm")
    w = r2["shape"]
    out["beats_reference"] = {"pass": bool(w["worst_redistribution"]["value"] < ref_r and w["worst_chest_shift"]["value"] < ref_c),
                              "value": [w["worst_redistribution"]["value"], w["worst_chest_shift"]["value"]],
                              "criterion": f"< {ref_r} deg and < {ref_c} mm in every hold, round 2 basis (memo 121's reference)"}
    out["share_25pct_invivo"] = {"pass": bool(iv["shape"]["unloaded_share_error_pct_worst"] <= 25.0),
                                 "value_pct": iv["shape"]["unloaded_share_error_pct_worst"],
                                 "criterion": "every level's unloaded share within +/-25 % of its in-vivo share as the ticket words it, taken "
                                              "from rom.json's literature shares (in vivo where it exists; junction forward/back from a mostly "
                                              "in-vitro compilation, split by an unsourced rule), every mid-range pose"}
    g1 = bom["gates"]["G1"]["result"] == "pass"
    g3 = bool(sset["gates"]["G3"]["pass"]) if case == "stock_that_fits" else True
    items = {"G1 (bom.json)": g1, "G2": out["G2"]["pass"], "G3": g3, "G4": out["G4"]["pass"], "G5": out["G5"]["pass"],
             "share within 25 % in vivo": out["share_25pct_invivo"]["pass"], "below 5.4 deg and 16 mm in every hold": out["beats_reference"]["pass"],
             "nod": out["nod"]["pass"]}
    out["promising_part_a"] = {"pass": all(items.values()), "items": items, "failing": sorted(k for k, v in items.items() if not v),
                               "criterion": "ticket, Promising (part A): with the lead column, passes G1 to G5, every level's unloaded share within "
                                            "+/-25 % of its in-vivo share, loaded redistribution in record 0049's holds below 5.4 deg and 16 mm, nod "
                                            "<= 3.0 deg governing and <= 1.0 deg at walking p95, all as magnitudes"}
    return out


def friction(s3, case):
    key = {"no_springs": "springs_off", "stock_that_fits": "best_buildable", "ring_reference": "reference_ring"}[case]
    fr = s3["part1"]["friction"].get(key) or {}
    return {k: {kk: v[kk] for kk in ("hysteresis_deg", "dead_band_deg", "mu_pivot", "mu_tube", "M_nm")} for k, v in fr.items()} | {
        "source": f"spring_fit3.json part1.friction.{key} (round 2's friction solver, J2 path to 142.7 N m and back, fe axis)"}


def max_peak_ratio(res):
    return max(v["ratio_peak"] for c in res["cases"].values() for v in c["round2_basis"]["pivot_pressure"]["by_cup"].values()
               if v["ratio_peak"] is not None)


# ------------------------------------------------------------------------------------------------------------ main

def run():
    inp, det, s3, sset = load()
    bom = json.loads((DATA / "bom.json").read_text(encoding="utf-8"))
    _NAMES[:] = inp["names"]
    sh2 = S.load_shares(basis="round2")
    shv = S.load_shares()
    mats = inp["mat"]
    res = {"schema": "dg-007-lead-column/1", "generated_by": "experiments/dg-007-spine-column-r3/package/scripts/lead_column.py",
           "as_detailed": {"levers_back_mm": inp["levers_back"], "levers_front_mm": inp["levers_front"], "pivot_shift_mm": inp["shift"],
                           "r_p_mm": inp["r_p"], "cable_preload_n": inp["preload_j6"],
                           "preload_note": "detail.json headline.new_rule_j6.preload: round 2's J6 rule, searched by detail_fit.py on family B, which "
                                           "carries the ring's joint stiffness; the same preload is used for every case here"},
           "cases": {}}
    for name, ss in cases(inp, s3).items():
        print(f"  {name}: round 2 basis", flush=True)
        r2 = one(ss, sh2, inp, mats)
        print(f"  {name}: in-vivo basis", flush=True)
        iv = one(ss, shv, inp, mats)
        res["cases"][name] = {"round2_basis": r2, "invivo_basis": iv, "gates": gates(name, r2, iv, det, sset, bom), "friction_fe": friction(s3, name)}
    # reproduction of detail.json's headline by the ring case (same levers, preload, ring)
    hd = det["headline"]["new_rule_j6"]
    rr = res["cases"]["ring_reference"]["round2_basis"]
    res["reproduces_detail_headline"] = {
        "standing_squeeze_n": [rr["squeeze"]["standing_n"], hd["standing_squeeze_n"]],
        "cable_factor_min_holds_only": [rr["cables"]["factor_min_holds_only"], hd["cable_factor_min_x1_12"]],
        "nod_walk_p95_sealed_deg": [rr["nod"]["walk_p95_sealed_deg"], hd["nod_walk_p95_sealed_deg"]],
        "standing_close": bool(abs(rr["squeeze"]["standing_n"] - hd["standing_squeeze_n"]) <= 1.0),
        "note": "detail.json's headline (2941 N standing, nod 0.96 deg, dead band 0) is the ring column: detail_fit.py evaluates family B, "
                "whose joint stiffness is the ring's; the ring does not fit, so the headline is not the buildable column's"}
    # squeeze reconciliation
    extra = {k: squeeze_everywhere(v, sh2) for k, v in extra_sets(inp, s3).items()}
    base = res["cases"]["no_springs"]["round2_basis"]["squeeze"]["everywhere"]
    rows = {}
    for k in ("stock_that_fits", "ring_reference"):
        rows[k] = res["cases"][k]["round2_basis"]["squeeze"]["everywhere"]
    rows.update(extra)
    rec = {}
    for k, e in rows.items():
        rec[k] = {"largest_N_pivot_n": e["largest_n"], "at": e["largest_at"], "level": e["largest_level"],
                  "standing_largest_N_pivot_n": e["standing_largest_n"],
                  "rise_over_no_springs_largest_pct": 100.0 * (e["largest_n"] / base["largest_n"] - 1.0),
                  "rise_over_no_springs_standing_pct": 100.0 * (e["standing_largest_n"] / base["standing_largest_n"] - 1.0),
                  "largest_spring_axial_n": e["largest_spring_axial_n"], "spring_axial_at": e["largest_spring_axial_at"]}
    spring_rows = {k: v for k, v in rec.items() if k != "ring_reference"}
    worst = max(spring_rows.items(), key=lambda kv: kv[1]["rise_over_no_springs_largest_pct"])
    real = max(v["rise_over_no_springs_largest_pct"] for v in spring_rows.values())
    real_st = max(v["rise_over_no_springs_standing_pct"] for v in spring_rows.values())
    stock_pk = rec["stock_that_fits"]["rise_over_no_springs_largest_pct"]

    def covers(x):
        return "+36 %" if x <= 36.0 else ("+58 %" if x <= 58.0 else "neither")
    res["spring_squeeze"] = {
        "no_springs": {"largest_N_pivot_n": base["largest_n"], "at": base["largest_at"], "standing_largest_N_pivot_n": base["standing_largest_n"]},
        "with_springs": rec,
        "largest_rise_pct": real, "largest_rise_case": worst[0], "largest_standing_rise_pct": real_st, "stock_peak_rise_pct": stock_pk,
        "materials_allowances_pct": [36.0, 58.0],
        "smallest_allowance_covering": {"standing_any": covers(real_st), "peak_stock": covers(stock_pk), "peak_any": covers(real)},
        "allowance_that_is_real": (f"standing (long-term pressure): the springs add at most {real_st:.1f} % to the standing pivot load, so neither "
                                   f"allowance is real there and materials.json's +36 / +58 % long-term ratios overstate it; use the solved standing "
                                   f"pressures (cases.*.round2_basis.pivot_pressure). Peak (short-term): the largest load in any hold or full-range pose "
                                   f"rises {stock_pk:.1f} % with the stock set ({covers(stock_pk)} covers it) and {real:.1f} % with the {worst[0]} "
                                   f"({covers(real)} covers it); the largest short-term ratio over the three cases and the cups listed is "
                                   f"{max_peak_ratio(res):.2f}"),
        "largest_short_term_ratio": max_peak_ratio(res),
        "rule": "largest N_pivot at any level over standing, every hold of record 0049 and the unloaded full-range poses, round 2 basis, "
                "against the same for no springs; materials.json load_case.spring_allowance",
        "ring_note": "the ring row is round 2's joint stiffness, not springs: listed for comparison"}
    return res


def main(argv=None):
    res = run()
    OUT.write_text(json.dumps(F.r4(res), indent=1, sort_keys=True, default=str) + "\n", encoding="utf-8")
    for k, c in res["cases"].items():
        r2 = c["round2_basis"]
        print(f"{k}: hang lean 60 {r2['shape']['hang_lean_60']['redistribution_deg']:.2f} deg / {r2['shape']['hang_lean_60']['chest_shift_mm']:.1f} mm; "
              f"standing squeeze {r2['squeeze']['standing_n']:.0f} N; pivot {r2['pivot_pressure']['largest_standing_mpa']:.2f} / "
              f"{r2['pivot_pressure']['largest_peak_mpa']:.2f} MPa; cable {r2['cables']['factor_min']:.2f}; dead band {r2['g2']['dead_band_deg']:.3f}; "
              f"G2 {c['gates']['G2']['pass']} G4 {c['gates']['G4']['pass']} G5 {c['gates']['G5']['pass']}")
    print("spring squeeze:", res["spring_squeeze"]["allowance_that_is_real"])
    print("wrote", OUT.relative_to(HERE.parents[2]))


if __name__ == "__main__":
    main()
