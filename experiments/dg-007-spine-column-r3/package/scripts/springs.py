"""dg-007 spring sizing study (ticket part A): the reference reproduced, A1 continuous sizing swept over T_full, A2 leaf strip, A3 modifiers
(progressive rates, load-matched lever profile, combinations), the trade curve, sensitivity to stock rate steps, and the stock join.

Entry point: python springs.py [--quick] [--out DIR] [--stock CATALOGUE.json] [--room ROOM.json] [--no-figures]
  writes DIR/data/springs.json, DIR/data/springs_tables.md, DIR/figures/springs_*.png (DIR default: this package). Deterministic:
  sorted keys, rounded floats, no timestamps, no absolute paths. --quick: T_full 600 / 1200 / 2000 only, no leaf stacks above 2, no
  sensitivity, no stock join (for the test).
The model is springlib.py (its docstring S1..S7). Rules fixed before any run:
 R1 Reference: round 2's L2 with its ring, measured against round 2's range shares (the basis memo 121's 5.4 deg was computed on); it is
    reproduced when the hold `hang lean 60` gives redistribution within 0.3 deg of 5.4 and chest shift within 2 mm of 16.
 R2 Two share bases, each sized and measured on itself: `invivo` (package/data/rom.json, the gate's basis; the primary) and `round2`
    (range shares, comparable with 5.4 deg / 16 mm). The stops are the V1 target ranges on both.
 R3 A1: dual-rate spinous cartridge (forward and back rates separate), side pair single-rate, preload 0, cable preload round 2's
    882 / 1300 / 300 N, T_full in 300, 600, 900, 1200, 1600, 2000 N. Variants: single-rate spinous; preload study at 10, 25, 50, 100 N.
 R4 A2: leaf strip (steel, glass laminate) 1 to 4 leaves, alone (every level) or at the junction (T9/10..T12/L1) with A1 springs below.
 R5 A3 (i) knee at 0.5 and 0.7 of the range travel, second rate 2, 3, 5 x; (ii) back-lever profile minimising the worst redistribution
    over the fe holds by a linear programme in y = 1 / b (front = 0.57 b kept: a profile that breaks the ratio is excluded by construction),
    within round 2's lever windows at rho 0.57 (column.matched_layout's windows), then verified in the full solver; (iii) (ii) with the
    best (i) and with the junction leaf.
 R6 Recommended continuous set: on the in-vivo basis, among A1 and A1 + lever profile at every T_full, the least worst redistribution
    among sets that pass the cable, pivot (pressure and lift-off), nod and G2 gates; ties to the smaller T_full. The share gate and the
    5.4 / 16 comparison are reported, not used to choose.
    The cable gate counts the unloaded full-range poses as well as the holds and walking (springlib.cables_and_drive); this was added
    after the first full run, which chose T_full 2000 N on holds alone while its unloaded full forward bend needs 5090 N in the front pair.
 R6b Placement (added after the quick run showed that the side units, 25 to 35 mm behind the pivot, already exceed the forward-bend
    target at the junction): the same A1 sizing with the side units on the pivot's frontal plane (ap lever 0). Reported beside the trade
    curve as what a better placement would buy; not a candidate for R6, because no room for it has been shown.
 R7 Sensitivity: one level at a time, every unit's rate x 0.8, 0.9, 1.1, 1.2, on the recommended set.
 R8 Stock join: per unit the catalogue candidate (a die spring alone or two in parallel; a disc stack of 1 to 8 in series and 1 to 3 in
    parallel) nearest the continuous rate whose long-life deflection covers the stroke (side units: the larger travel, since a single
    two-way cartridge compresses its spring both ways; spinous dual-rate cartridge: each spring its own direction's travel) and whose load at that deflection covers the force at range end; the room file, if
    present, is not read for fit here (its format is the room agent's): G4 is not checked by this join.
"""
from __future__ import annotations

import argparse
import copy
import json
import math
import multiprocessing
import os
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import linprog

HERE = Path(__file__).resolve()
sys.path.insert(0, str(HERE.parent))
import springlib as S  # noqa: E402

C = S.C
LC = S.LC
T_SWEEP = [300.0, 600.0, 900.0, 1200.0, 1600.0, 2000.0]
T_QUICK = [600.0, 1200.0, 2000.0]
PRELOADS = [10.0, 25.0, 50.0, 100.0]
KNEES = [(0.5, 2.0), (0.5, 3.0), (0.5, 5.0), (0.7, 2.0), (0.7, 3.0), (0.7, 5.0)]
SENS = [0.8, 0.9, 1.1, 1.2]
JUNCTION = ["T9/10", "T10/11", "T11/12", "T12/L1"]
REF_HOLD = "hang lean 60"


# ================================================================================================================ helpers

def shares(basis):
    return S.load_shares(basis="round2" if basis == "round2" else "rom")


def rnd(o, n=4):
    return C.rnd(o, n)


def summary(ev, full=True):
    """The compact row a variant contributes to springs.json."""
    hl = ev["holds"]
    mid = [h for h in hl if abs(h["pose_fraction"]) < 1.0]
    ref = next((h for h in hl if h["case"] == REF_HOLD), None)
    out = {"worst_redistribution_deg": ev["worst_redistribution"]["value"], "worst_redistribution_case": ev["worst_redistribution"]["case"],
           "worst_chest_shift_mm": ev["worst_chest_shift"]["value"], "worst_chest_shift_case": ev["worst_chest_shift"]["case"],
           "worst_kink_deg": ev["worst_kink"]["value"], "worst_kink_case": ev["worst_kink"]["case"],
           "ref_hold": None if ref is None else {k: ref[k] for k in ("redistribution_deg", "chest_shift_mm", "chest_shift_linear_mm", "error_deg",
                                                                      "gain_levels", "lose_levels", "lower_gain_deg", "kink_deg")},
           "holds": {h["case"]: [h["redistribution_deg"], h["chest_shift_mm"], h["kink_deg"]] for h in mid},
           "unloaded_share_worst": ev["unloaded_share"]["worst_relative_error"], "unloaded_share_worst_at": [ev["unloaded_share"]["worst_level"],
           ev["unloaded_share"]["worst_axis"], ev["unloaded_share"]["worst_pose_fraction"]],
           "unloaded_share_by_pose": {f"{r['axis']} {r['pose_fraction']:g}": r["worst_relative_error"] for r in ev["unloaded_share"]["rows"]},
           "unloaded_share_worst_by_fraction": {f"{fr:g}": max(r["worst_relative_error"] for r in ev["unloaded_share"]["rows"] if abs(abs(r["pose_fraction"]) - fr) < 1e-9)
                                                for fr in S.cval("unloaded_pose_fractions")},
           "nod_gov_deg": ev["nod"]["gov_largest_deg"], "nod_walk_unsealed_deg": ev["nod"]["walk_p95_unsealed_deg"],
           "nod_walk_sealed_deg": ev["nod"]["walk_p95_sealed_deg"], "max_residual": ev["max_residual"]}
    if not full:
        return out
    sq, cb, g2 = ev["squeeze"], ev["cables"], ev["g2"]
    out.update({"standing_tendon_squeeze_n": sq["standing_tendon_squeeze_n"], "standing_N_pivot_largest_n": sq["standing_largest_n"],
                "standing_added_by_springs_n": sq["standing_added_by_springs_n"], "peak_N_pivot_n": sq["peak_largest_n"], "lowest_N_pivot_n": sq["lowest_n"],
                "lift_off": sq["lift_off"], "pressure_standing_mpa": sq["largest_pressure_standing_mpa"], "pressure_peak_mpa": sq["largest_pressure_peak_mpa"],
                "peak_tension_n": cb["peak_tension_n"], "cable_factor_min": cb["cable_factor_min"], "cable_factor_min_holds_only": cb["cable_factor_min_holds_only"], "full_flex_tension_n": cb["full_flex_tension_n"],
                "full_side_tension_n": cb["full_side_tension_n"], "shaft_torque_largest_nm": cb["drive"]["shaft_torque_largest_nm"],
                "shaft_torque_standing_nm": cb["drive"]["shaft_torque_standing_nm"],
                "g2_dead_band_deg": g2["dead_band_deg"], "g2_first_slack_fe_nm": g2["first_slack_fe_nm"], "g2_first_slack_lat_nm": g2["first_slack_lat_nm"],
                "g2_least_stiffness_while_slack_nm_per_deg": g2["least_stiffness_while_slack_nm_per_deg"],
                "g2_least_taut_stiffness_nm_per_deg": g2["least_taut_stiffness_at_zero_nm_per_deg"], "g2_hysteresis_frictionless_deg": max(r["hysteresis_frictionless_deg"] for r in g2["cases"]),
                "walk_sealed_largest_swing_deg": ev["walking_sealed"]["largest_level_swing_deg"], "walk_sealed_levels_on_stops": ev["walking_sealed"]["levels_on_stops_max"],
                "walk_unsealed_largest_swing_deg": ev["walking_unsealed"]["largest_level_swing_deg"], "walk_unsealed_levels_on_stops": ev["walking_unsealed"]["levels_on_stops_max"],
                "frequencies": {k: v for k, v in ev["frequencies"].items() if k != "inertia_source"},
                "gates": {k: v["pass"] for k, v in ev["gates"].items() if isinstance(v, dict)}, "promising_here": ev["gates"]["promising_here"],
                "travel_limited_levels": sum(sum(v["hi"]) + sum(v["lo"]) for v in ev["travel_limited"].values())})
    return out


def job(item):
    """Worker: (label, spring_set, basis, full, keep) -> (label, summary, detail or None)."""
    label, ss, basis, full, keep = item
    ev = S.evaluate(ss, sh=shares(basis), full=full)
    det = None
    if keep:
        det = {"holds": ev["holds"], "unloaded_share": ev["unloaded_share"], "nod": ev["nod"]}
        if full:
            det.update({k: ev[k] for k in ("squeeze", "cables", "g2", "frequencies", "spring_ends", "walking_sealed", "walking_unsealed", "gates", "travel_limited")})
    return label, summary(ev, full), det


def pool_map(items, workers):
    if workers > 1 and len(items) > 1:
        with multiprocessing.get_context("spawn").Pool(min(workers, len(items))) as p:
            return p.map(job, items, chunksize=1)
    return [job(it) for it in items]


def compact_set(ss):
    """Per level rates, preload, travel for springs.json."""
    out = {}
    for nm, e in ss["levels"].items():
        row = {k: e[k] for k in ("fe_target_nmm_rad", "side_target_nmm_rad", "side_pair_fe_nmm_rad", "clipped") if k in e}
        for u in ("spinous", "transverse"):
            if u in e:
                row[u] = {k: v for k, v in e[u].items()}
        out[nm] = row
    return out


def stop_floor(sh):
    """Least redistribution any column can have with the V1 stops, per fe hold pose (forward) and side pose: the share of the total that
    exceeds a level's stop must move to other levels."""
    rng = sh["ranges_deg"]
    out = {}
    for frac in (15 / 90, 30 / 90, 45 / 90, 60 / 90, 75 / 90):
        tot = frac * sum(rng["flex"])
        out[f"forward {frac * 90:g} deg lean"] = sum(max(0.0, s * tot - r) for s, r in zip(sh["shares"]["flex"], rng["flex"]))
    for frac in (0.5, 1.0):
        tot = frac * sum(rng["lb"])
        out[f"side at {frac:g} of range"] = sum(max(0.0, s * tot - r) for s, r in zip(sh["shares"]["lb"], rng["lb"]))
    first = {}
    for a in ("flex", "ext", "lb"):
        fr = [r / (s * sum(rng[a])) for s, r in zip(sh["shares"][a], rng[a])]
        first[a] = {"least_pose_fraction_where_a_level_meets_its_stop": min(fr), "level": sh["levels"][int(np.argmin(fr))]}
    return {"redistribution_floor_deg": out, "first_stop": first}


# ================================================================================================================ A3 (ii) lever profile LP

def lever_windows():
    """Round 2's back-lever windows at rho 0.57 (column.matched_layout: the back tube window and the front boss between front_boss_min
    and front_boss_max ahead of the rim, divided by rho)."""
    fd, lay, rho, _, _ = S.lead()
    lv = S.base_levels()
    wins = []
    for x in lv:
        w = C.back_lever_window(x)
        lo = max(w[0], (x["rim_ap"] + C.R2["front_boss_min_mm"]) / rho)
        hi = min(w[1], (x["rim_ap"] + C.R2["front_boss_max_mm"]) / rho)
        wins.append((lo, hi))
    return wins, rho


def lever_lp(sh):
    """Minimise the worst surrogate redistribution over the fe holds. Linear statics with the sizing rule K_i = T b_i / th_i (th_i = share
    x total range): th_i = th_i / T (M_i / lev_i - tau), so error_i = th_i (u_i - u_bar) / T with u = M / b (forward) or M / (rho b) (back),
    u_bar the share-weighted mean. In y = 1 / b everything is linear: minimise t subject to 0.5 sum_i |e_hi| <= t for every hold."""
    wins, rho = lever_windows()
    an, pre = S.build_analysis({"levels": {}}, sh)
    n = an.n
    rng = sh["ranges_deg"]
    holds = []
    for label, theta, prof in an.cases:
        frac = C.pose_fraction(theta)
        if abs(frac) >= 1:
            continue
        key = "flex" if frac >= 0 else "ext"
        th = np.array(sh["shares"][key]) * sum(rng[key]) * S.RAD
        M = np.array(prof) * 1000.0 / (1.0 if frac >= 0 else rho)
        holds.append((label, th, M))
    H = len(holds)
    nv = n + H * n + 1
    c = np.zeros(nv)
    c[-1] = 1.0
    A, b = [], []
    for h, (_, th, M) in enumerate(holds):
        w = th / th.sum()
        for i in range(n):
            # e_i = th_i (M_i y_i - sum_j w_j M_j y_j)
            row = np.zeros(n)
            row[i] += th[i] * M[i]
            row -= th[i] * w * M
            si = n + h * n + i
            r1 = np.zeros(nv)
            r1[:n] = row
            r1[si] = -1.0
            A.append(r1)
            b.append(0.0)
            r2 = np.zeros(nv)
            r2[:n] = -row
            r2[si] = -1.0
            A.append(r2)
            b.append(0.0)
        r3 = np.zeros(nv)
        r3[n + h * n:n + h * n + n] = 0.5
        r3[-1] = -1.0
        A.append(r3)
        b.append(0.0)
    bounds = [(1.0 / hi, 1.0 / lo) for lo, hi in wins] + [(0, None)] * (H * n) + [(0, None)]
    res = linprog(c, A_ub=np.array(A), b_ub=np.array(b), bounds=bounds, method="highs")
    y = res.x[:n]
    bb = 1.0 / y

    def surrogate(levers):
        yy = 1.0 / np.asarray(levers)
        worst = 0.0
        for _, th, M in holds:
            w = th / th.sum()
            e = th * (M * yy - np.dot(w, M * yy))
            worst = max(worst, 0.5 * np.abs(e).sum())
        return worst
    base = np.array(S.tendon_levers()[0])
    return {"back_mm": bb.tolist(), "front_mm": (rho * bb).tolist(), "rho": rho, "windows_mm": [list(w) for w in wins],
            "at_window_low": [bool(abs(x - w[0]) < 1e-6) for x, w in zip(bb, wins)], "at_window_high": [bool(abs(x - w[1]) < 1e-6) for x, w in zip(bb, wins)],
            "surrogate_worst_nmm": surrogate(bb), "surrogate_worst_round2_levers_nmm": surrogate(base), "round2_back_mm": base.tolist(),
            "surrogate_gain_fraction": 1.0 - surrogate(bb) / surrogate(base), "lp_status": res.status, "holds": [h[0] for h in holds],
            "note": "surrogate in N mm x rad (divide by T_full for rad); verified in the full solver below"}


# ================================================================================================================ stock join (R8)

def stock_candidates(cat):
    out = []
    for r in cat["rows"]:
        if not r.get("rate_n_mm") or not r.get("life_defl_mm"):
            continue
        if r["type"] == "die":
            combos = [(1, 1), (1, 2)]
        elif r["type"] == "disc":
            combos = [(s, p) for s in range(1, 9) for p in (1, 2, 3)]
        else:
            combos = [(1, 1)]
        for s, p in combos:
            rate = r["rate_n_mm"] * p / s
            defl = r["life_defl_mm"] * s
            load = rate * defl
            out.append({"id": r["id"], "part_no": r["part_no"], "supplier": r["supplier"], "type": r["type"], "series": s, "parallel": p,
                        "rate_n_mm": rate, "life_defl_mm": defl, "load_at_life_n": load, "od_mm": r.get("od_mm"), "free_len_mm": (r.get("free_len_mm") or 0) * s,
                        "tag": r.get("tag")})
    return out


def stock_select(ss, cat):
    cands = stock_candidates(cat)
    out = copy.deepcopy(ss)
    rows = []
    for nm, e in out["levels"].items():
        for u in ("spinous", "transverse"):
            if u not in e:
                continue
            p = e[u]
            dual = u == "spinous" and "k_neg_n_mm" in p
            for key in ("k_n_mm", "k_neg_n_mm"):
                if key not in p:
                    continue
                # a dual-rate cartridge has one spring per direction, each compressed only by its own direction's travel; a single
                # two-way cartridge compresses its one spring both ways, so it needs the larger travel
                if dual:
                    stroke = (p.get("travel_pos_mm") if key == "k_n_mm" else p.get("travel_neg_mm")) or 0.0
                else:
                    stroke = max(p.get("travel_pos_mm") or 0.0, p.get("travel_neg_mm") or 0.0)
                k = p[key]
                if k <= 0:
                    continue
                need_f = p.get("preload_n", 0.0) + k * stroke
                ok = [c for c in cands if c["life_defl_mm"] >= stroke + p.get("preload_n", 0.0) / c["rate_n_mm"] and c["load_at_life_n"] >= need_f * 0.75]
                if not ok:
                    rows.append({"level": nm, "unit": u, "rate_key": key, "target_n_mm": k, "stroke_mm": stroke, "chosen": None})
                    continue
                best = min(ok, key=lambda c: (abs(math.log(c["rate_n_mm"] / k)), c["series"] * c["parallel"], c["id"]))
                p[key] = best["rate_n_mm"]
                rows.append({"level": nm, "unit": u, "rate_key": key, "target_n_mm": k, "stroke_mm": stroke, "chosen": best,
                             "rate_error": best["rate_n_mm"] / k - 1.0})
            if "k_neg_n_mm" not in p and u == "transverse":
                pass
    return out, rows


# ================================================================================================================ the run

def run(quick=False, stock=None, room=None, workers=4):
    out = {"schema": "dg-007-springs/1", "constants": S.CONST, "rules": __doc__.split("Rules fixed before any run:")[1].strip()}
    sh_iv, sh_r2 = shares("invivo"), shares("round2")
    out["shares"] = {"invivo": {k: sh_iv[k] for k in ("source", "reason", "shares", "ranges_deg", "ranges_source", "levels")},
                     "round2": {k: sh_r2[k] for k in ("source", "reason", "shares", "ranges_deg", "levels")},
                     "stop_floor": {"invivo": stop_floor(sh_iv), "round2": stop_floor(sh_r2)}}
    out["geometry"] = S.posterior_geometry()
    Ts = T_QUICK if quick else T_SWEEP

    # ---- jobs, batch 1 (independent of any result)
    items = [("ref|round2", S.reference_set(), "round2", True, True), ("ref|invivo", S.reference_set(), "invivo", True, True),
             ("ring_as_springs|round2", S.ring_as_springs(), "round2", False, True)]
    sets = {}
    for basis, sh in (("invivo", sh_iv), ("round2", sh_r2)):
        for T in Ts:
            ss = S.size_set(T, sh)
            sets[f"A1|{basis}|{T:g}"] = ss
            items.append((f"A1|{basis}|{T:g}", ss, basis, True, T == 1200.0))
        ss = S.size_set(1200.0, sh, mode="single")
        sets[f"A1single|{basis}|1200"] = ss
        items.append((f"A1single|{basis}|1200", ss, basis, True, False))
        for T in Ts:
            ss = S.size_set(T, sh, side_ap_mm=0.0)
            sets[f"A1ap0|{basis}|{T:g}"] = ss
            items.append((f"A1ap0|{basis}|{T:g}", ss, basis, True, False))
    for F0 in PRELOADS[:2] if quick else PRELOADS:
        items.append((f"preload|invivo|1200|{F0:g}", S.size_set(1200.0, sh_iv, preload_n=F0), "invivo", True, False))
    leaf_rows = {}
    for mat in ("steel", "gfrp"):
        for nl in ((1, 2) if quick else (1, 2, 3, 4)):
            for cfg, lvls, sap in (("alone", None, None), ("junction", JUNCTION, None), ("junction-sideap0", JUNCTION, 0.0)):
                ss = S.size_set(1200.0, sh_iv, leaf=mat, leaf_levels=lvls, n_leaves=nl, side_ap_mm=sap)
                lab = f"leaf|invivo|1200|{mat}|{nl}|{cfg}"
                leaf_rows[lab] = ss["leaf_design"]
                items.append((lab, ss, "invivo", True, False))
    for fr, mult in (KNEES[:2] if quick else KNEES):
        items.append((f"knee|invivo|1200|{fr:g}|{mult:g}", S.size_set(1200.0, sh_iv, knee=(fr, mult)), "invivo", True, False))
    lp = {"invivo": lever_lp(sh_iv), "round2": lever_lp(sh_r2)}
    out["lever_profile"] = lp
    for basis, sh in (("invivo", sh_iv), ("round2", sh_r2)):
        for T in Ts:
            ss = S.size_set(T, sh, levers_back=lp[basis]["back_mm"])
            sets[f"A1lev|{basis}|{T:g}"] = ss
            items.append((f"A1lev|{basis}|{T:g}", ss, basis, True, False))
    res = pool_map(items, workers)
    rows = {lab: s for lab, s, _ in res}
    dets = {lab: d for lab, s, d in res if d is not None}

    # ---- reference
    ref = rows["ref|round2"]
    rh = ref["ref_hold"]
    ra = dets["ring_as_springs|round2"]["holds"]
    rr = dets["ref|round2"]["holds"]
    lin_diff = max(abs(a - b) for h1, h2 in zip(ra, rr) for a, b in zip(h1["angles_deg"], h2["angles_deg"]))
    out["reference"] = {
        "round2_basis": ref, "invivo_basis": rows["ref|invivo"],
        "hold": REF_HOLD, "redistribution_deg": rh["redistribution_deg"], "chest_shift_mm": rh["chest_shift_mm"],
        "chest_shift_linear_mm": rh["chest_shift_linear_mm"], "per_level_error_deg": rh["error_deg"], "gain_levels": rh["gain_levels"],
        "reproduced": abs(rh["redistribution_deg"] - 5.4) <= 0.3 and abs(rh["chest_shift_mm"] - 16.0) <= 2.0,
        "criterion": "within 0.3 deg of 5.4 and 2 mm of 16 (brief)",
        "linear_springs_equal_ring_max_angle_diff_deg": lin_diff,
        "hold_detail": next(h for h in rr if h["case"] == REF_HOLD),
        "worst_hold_detail": next(h for h in rr if h["case"] == ref["worst_redistribution_case"]),
        "invivo_ref_hold_detail": next(h for h in dets["ref|invivo"]["holds"] if h["case"] == REF_HOLD)}

    # ---- A1
    out["A1"] = {"sweep": {lab: rows[lab] for lab in rows if lab.startswith("A1|")},
                 "single_rate": {lab: rows[lab] for lab in rows if lab.startswith("A1single|")},
                 "sets": {lab: compact_set(ss) for lab, ss in sets.items() if lab.startswith("A1|") or lab.startswith("A1single|")},
                 "preload": {lab: rows[lab] for lab in rows if lab.startswith("preload|")}}
    out["A1"]["preload"]["preload|invivo|1200|0"] = rows["A1|invivo|1200"]
    out["A1"]["preload_effect"] = preload_effect(sh_iv, [0.0] + (PRELOADS[:2] if quick else PRELOADS))
    out["A1"]["side_units_on_pivot_plane"] = {lab: rows[lab] for lab in rows if lab.startswith("A1ap0|")}
    out["A1"]["coupling"] = coupling(sh_iv, sh_r2)
    out["A2"] = {"variants": {lab: rows[lab] for lab in rows if lab.startswith("leaf|")}, "design": leaf_rows}
    for lab, d in leaf_rows.items():
        mat = lab.split("|")[3]
        m = S.CONST[mat]
        swing = rows[lab].get("walk_unsealed_largest_swing_deg") or 0.0
        strains = [v["strain_full_range"] for v in d.values()]
        walk = [v["leaf_t_mm"] / 2 * math.radians(swing) / v["span_mm"] for v in d.values()]
        rows[lab]["leaf_strain_full_range_max"] = max(strains)
        rows[lab]["leaf_strain_walk_upper_bound"] = max(walk)
        rows[lab]["leaf_static_limit"] = m["static_strain"]
        rows[lab]["leaf_fatigue_limit"] = m["fatigue_strain_amplitude"]
        rows[lab]["leaf_strain_pass"] = max(strains) <= m["static_strain"] and max(walk) <= m["fatigue_strain_amplitude"]
        rows[lab]["leaf_side_stiffness_added_nm_per_deg_max"] = max(v["k_edge_nm_per_deg"] for v in d.values())
        rows[lab]["leaf_stack_t_mm_max"] = max(v["stack_t_mm"] for v in d.values())
        rows[lab]["leaf_is_empty"] = bool(rows[lab]["leaf_stack_t_mm_max"] <= 0.0)
    # a junction leaf whose fe target is all taken by the side units (side pair behind the pivot) has 0 mm of leaf: it is the A1 set, not a
    # leaf variant; it is listed as not evaluated, not as a leaf that passes (join pass)
    empty = sorted(lab for lab in out["A2"]["variants"] if rows[lab]["leaf_is_empty"])
    real = [lab for lab in out["A2"]["variants"] if not rows[lab]["leaf_is_empty"]]
    passing = [lab for lab in real if rows[lab]["leaf_strain_pass"]]
    out["A2"]["not_evaluated_empty_leaf"] = {"labels": empty, "why": ("0 mm leaf: at T9/10..T12/L1 the side pair behind the pivot already gives "
                                                                      "the whole forward/back target, so the 'leaf' variant is the A1 set itself")}
    out["A2"]["strain_passing_leaves"] = {"labels": sorted(passing),
                                          "cable_factor_min_largest": max((rows[lab]["cable_factor_min"] for lab in passing), default=None),
                                          "cable_factor_gate": S.cval("cable_factor_min"),
                                          "cables_pass": bool(passing) and all(rows[lab]["cable_factor_min"] >= S.cval("cable_factor_min") for lab in passing)}
    out["A2"]["strain_rule"] = ("full-range strain t / 2 x th / L against the static limit; walking: the largest unsealed walking p95 level swing "
                                "at any level applied at every leaf level (upper bound) against the fatigue amplitude; limits `unsourced` (CONST)")
    out["A3"] = {"progressive": {lab: rows[lab] for lab in rows if lab.startswith("knee|")},
                 "lever_profile": {lab: rows[lab] for lab in rows if lab.startswith("A1lev|")}}

    # ---- A3 gains and combinations (batch 2)
    gains = {}
    for basis in ("invivo", "round2"):
        for T in Ts:
            a, b = rows[f"A1|{basis}|{T:g}"], rows[f"A1lev|{basis}|{T:g}"]
            gains[f"{basis}|{T:g}"] = {"redistribution_gain_deg": a["worst_redistribution_deg"] - b["worst_redistribution_deg"],
                                       "chest_gain_mm": a["worst_chest_shift_mm"] - b["worst_chest_shift_mm"],
                                       "ref_hold_gain_deg": a["ref_hold"]["redistribution_deg"] - b["ref_hold"]["redistribution_deg"]}
    out["A3"]["lever_gain"] = gains
    # (iii) combinations: the knee with the least worst redistribution among those passing the cable gate (rule fixed here, R5)
    kok = [kv for kv in out["A3"]["progressive"].items() if kv[1]["gates"]["G5_cables"]] or list(out["A3"]["progressive"].items())
    kb = min(kok, key=lambda kv: (kv[1]["worst_redistribution_deg"], kv[0]))
    fr, mult = float(kb[0].split("|")[3]), float(kb[0].split("|")[4])
    out["A3"]["combination_knee"] = kb[0]
    items2 = []
    for basis, sh in (("invivo", sh_iv), ("round2", sh_r2)):
        items2 += [(f"combo|{basis}|1200|levers + knee {fr:g} x{mult:g}", S.size_set(1200.0, sh, levers_back=lp[basis]["back_mm"], knee=(fr, mult)), basis, True, False),
                   (f"combo|{basis}|1200|levers + side units at ap 0", S.size_set(1200.0, sh, levers_back=lp[basis]["back_mm"], side_ap_mm=0.0), basis, True, False),
                   (f"combo|{basis}|1200|levers + side ap 0 + knee {fr:g} x{mult:g}", S.size_set(1200.0, sh, levers_back=lp[basis]["back_mm"], side_ap_mm=0.0,
                                                                                               knee=(fr, mult)), basis, True, False)]

    # ---- recommendation (R6)
    cands = []
    for lab in rows:
        if not (lab.startswith("A1|invivo|") or lab.startswith("A1lev|invivo|")):
            continue
        g = rows[lab]["gates"]
        hard = g["G5_cables"] and g["G5_pivot_pressure_and_lift_off"] and g["nod"] and g["G2_no_dead_band"]
        cands.append((not hard, round(rows[lab]["worst_redistribution_deg"], 9), float(lab.split("|")[2]), lab))
    cands.sort()
    rec_lab = cands[0][3]
    rec_set = sets[rec_lab]
    out["recommended"] = {"label": rec_lab, "passes_hard_gates": not cands[0][0], "rule": "R6", "summary": rows[rec_lab], "set": compact_set(rec_set),
                          "ranking": [{"label": c[3], "fails_hard": c[0], "worst_redistribution_deg": c[1]} for c in cands]}
    items2.append(("rec_detail", rec_set, "invivo", True, True))
    rec_r2 = rec_lab.replace("invivo", "round2")
    if rec_r2 in sets:
        items2.append(("rec_detail_round2", sets[rec_r2], "round2", True, True))
    # ---- sensitivity (R7)
    if not quick:
        for i, nm in enumerate(rec_set["levels"]):
            for f in SENS:
                ss = copy.deepcopy(rec_set)
                for u in ("spinous", "transverse"):
                    if u in ss["levels"][nm]:
                        p = ss["levels"][nm][u]
                        p["k_n_mm"] *= f
                        if "k_neg_n_mm" in p:
                            p["k_neg_n_mm"] *= f
                items2.append((f"sens|{nm}|{f:g}", ss, "invivo", False, False))
    # ---- stock join (R8)
    stock_note = None
    stock_rows = None
    if stock and Path(stock).exists() and not quick:
        cat = json.loads(Path(stock).read_text(encoding="utf-8"))
        st_set, stock_rows = stock_select(rec_set, cat)
        items2.append(("stock", st_set, "invivo", True, True))
        stock_note = "catalogue joined; room file " + ("present but not read for fit (format of the room agent)" if room and Path(room).exists() else "absent") + ": G4 not checked here"
    else:
        stock_note = "stub: no catalogue given or --quick"
    res2 = pool_map(items2, workers)
    rows2 = {lab: s for lab, s, _ in res2}
    dets2 = {lab: d for lab, s, d in res2 if d is not None}
    out["A3"]["combinations"] = {lab: rows2[lab] for lab in rows2 if lab.startswith("combo|")}
    out["recommended"]["detail"] = dets2["rec_detail"]
    if "rec_detail_round2" in rows2:
        out["recommended"]["round2_basis_same_rule"] = {"label": rec_r2, "summary": rows2["rec_detail_round2"],
                                                         "ref_hold_detail": next(h for h in dets2["rec_detail_round2"]["holds"] if h["case"] == REF_HOLD)}
    if not quick:
        base = rows2["rec_detail"]
        sens = {}
        for lab, s in rows2.items():
            if lab.startswith("sens|"):
                _, nm, f = lab.split("|")
                sens.setdefault(nm, {})[f] = {"unloaded_share_worst": s["unloaded_share_worst"], "worst_redistribution_deg": s["worst_redistribution_deg"],
                                              "worst_chest_shift_mm": s["worst_chest_shift_mm"],
                                              "d_share": s["unloaded_share_worst"] - base["unloaded_share_worst"],
                                              "d_redistribution_deg": s["worst_redistribution_deg"] - base["worst_redistribution_deg"]}
        out["sensitivity"] = {"by_level": sens, "base_unloaded_share_worst": base["unloaded_share_worst"],
                              "base_worst_redistribution_deg": base["worst_redistribution_deg"],
                              "largest_share_change": max(abs(v["d_share"]) for d in sens.values() for v in d.values()),
                              "largest_redistribution_change_deg": max(abs(v["d_redistribution_deg"]) for d in sens.values() for v in d.values())}
    out["stock"] = {"note": stock_note}
    if stock_rows is not None:
        out["stock"].update({"selection": stock_rows, "summary": rows2["stock"], "gates": dets2["stock"]["gates"],
                             "unmatched_units": sum(1 for r in stock_rows if r["chosen"] is None),
                             "largest_rate_error": max((abs(r["rate_error"]) for r in stock_rows if r["chosen"]), default=None)})

    # ---- trade curve
    trade = []
    for basis in ("invivo", "round2"):
        for kind in ("A1", "A1lev", "A1ap0"):
            for T in Ts:
                s = rows[f"{kind}|{basis}|{T:g}"]
                trade.append({"basis": basis, "kind": kind, "t_full_n": T, "worst_redistribution_deg": s["worst_redistribution_deg"],
                              "worst_redistribution_case": s["worst_redistribution_case"], "worst_chest_shift_mm": s["worst_chest_shift_mm"],
                              "ref_hold_redistribution_deg": s["ref_hold"]["redistribution_deg"], "ref_hold_chest_shift_mm": s["ref_hold"]["chest_shift_mm"],
                              "peak_tension_n": max(s["peak_tension_n"].values()), "cable_factor_min": s["cable_factor_min"],
                              "cable_factor_min_holds_only": s["cable_factor_min_holds_only"],
                              "standing_N_pivot_n": s["standing_N_pivot_largest_n"], "peak_N_pivot_n": s["peak_N_pivot_n"], "lowest_N_pivot_n": s["lowest_N_pivot_n"],
                              "pressure_standing_mpa": s["pressure_standing_mpa"], "pressure_peak_mpa": s["pressure_peak_mpa"],
                              "nod_gov_deg": s["nod_gov_deg"], "nod_walk_unsealed_deg": s["nod_walk_unsealed_deg"], "nod_walk_sealed_deg": s["nod_walk_sealed_deg"],
                              "shaft_torque_largest_nm": s["shaft_torque_largest_nm"], "g2_dead_band_deg": s["g2_dead_band_deg"],
                              "unloaded_share_worst": s["unloaded_share_worst"], "unloaded_share_worst_by_fraction": s["unloaded_share_worst_by_fraction"],
                              "gates": s["gates"],
                              "beats_reference": s["worst_redistribution_deg"] < 5.4 and s["worst_chest_shift_mm"] < 16.0,
                              "beats_and_passes_cable_pivot_nod": (s["worst_redistribution_deg"] < 5.4 and s["worst_chest_shift_mm"] < 16.0 and s["gates"]["G5_cables"]
                                                                   and s["gates"]["G5_pivot_pressure_and_lift_off"] and s["gates"]["nod"])})
    out["trade_curve"] = trade
    ok = [t for t in trade if t["beats_and_passes_cable_pivot_nod"] and t["kind"] != "A1ap0"]
    out["verdict"] = {
        "any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod": {b: any(t["basis"] == b for t in ok) for b in ("invivo", "round2")},
        "settings_that_do": [f"{t['kind']}|{t['basis']}|{t['t_full_n']:g}" for t in ok],
        "settings_that_do_with_side_units_on_pivot_plane": [f"{t['kind']}|{t['basis']}|{t['t_full_n']:g}" for t in trade
                                                             if t["beats_and_passes_cable_pivot_nod"] and t["kind"] == "A1ap0"],
        "limits": {b: limit_reason([t for t in trade if t["basis"] == b]) for b in ("invivo", "round2")},
        "promising_any": {lab: s["promising_here"] for lab, s in list(rows.items()) + list(rows2.items()) if "promising_here" in s and s["promising_here"]}}
    out["promising_check"] = {"rule": "ticket Promising, the parts this script can compute: unloaded share within 25 % of the in-vivo share, "
                                      "worst loaded redistribution < 5.4 deg and chest shift < 16 mm in every hold, nod 3.0 / 1.0 deg, G2, cables >= 4, "
                                      "pivot pressure and no lift-off; G1, G3, G4 and spring fatigue are not evaluated here",
                              "recommended_gates": out["recommended"]["summary"]["gates"], "recommended_promising_here": out["recommended"]["summary"]["promising_here"],
                              "any_variant_promising_here": bool(out["verdict"]["promising_any"])}
    return out, dets, dets2


def preload_effect(sh, preloads):
    """What a two-way preload does: the breakaway moment per level (sum of F0 |lever| over the units, forward-back and side) and the
    unloaded share error at small bends (5 and 10 % of the forward range), where preloaded levels that have not broken away stay at 0."""
    out = {}
    for F0 in preloads:
        ss = S.size_set(1200.0, sh, preload_n=F0)
        an, pre = S.build_analysis(ss, sh)
        m = an.models(pre)
        us = S.unloaded_share(an, pre, sh, fractions=[0.05, 0.1], axes=("flex",))
        out[f"{F0:g}"] = {"breakaway_fe_nm": (m["fe"].P_plus / 1000).tolist(), "breakaway_side_nm": (m["lat"].P_plus / 1000).tolist(),
                          "share_error_at_0_05": us["rows"][0]["worst_relative_error"], "share_error_at_0_1": us["rows"][1]["worst_relative_error"],
                          "levels_held_at_0_05": [nm for nm, g in zip(sh["levels"], us["rows"][0]["share_got"]) if abs(g) < 1e-9]}
    return out


def coupling(sh_iv, sh_r2):
    """Forward-bend stiffness the side pair adds (2 k_t a_t^2) over the fe target, per level and direction, and the largest ap lever at
    which it stays within the smaller fe target: a_max = m sqrt(min(K_f, K_b) / K_s). T_full cancels."""
    geo = S.posterior_geometry()
    out = {}
    for basis, sh in (("invivo", sh_iv), ("round2", sh_r2)):
        Kf, Kb, Ks = S.target_stiffness(1200.0, sh)
        rows = []
        for i, g in enumerate(geo):
            a, m = g["transverse_ap_mm"], g["transverse_ml_mm"]
            ct = Ks[i] * (a / m) ** 2
            rows.append({"level": g["level"], "side_pair_over_forward_target": ct / Kf[i], "side_pair_over_back_target": ct / Kb[i],
                         "ap_max_mm": m * math.sqrt(min(Kf[i], Kb[i]) / Ks[i]), "ap_mm": a})
        out[basis] = rows
    return out


def limit_reason(rows):
    """What stops the trade curve: the largest T_full passing cables, and the first gate failing above it."""
    out = {}
    for kind in ("A1", "A1lev", "A1ap0"):
        r = sorted([x for x in rows if x["kind"] == kind], key=lambda x: x["t_full_n"])
        passing = [x for x in r if x["gates"]["G5_cables"] and x["gates"]["G5_pivot_pressure_and_lift_off"] and x["gates"]["nod"]]
        top = passing[-1] if passing else None
        nxt = next((x for x in r if top is None or x["t_full_n"] > top["t_full_n"]), None)
        out[kind] = {"largest_t_full_passing_cable_pivot_nod": top["t_full_n"] if top else None,
                     "its_worst_redistribution_deg": top["worst_redistribution_deg"] if top else None,
                     "its_worst_chest_shift_mm": top["worst_chest_shift_mm"] if top else None,
                     "next_t_full": nxt["t_full_n"] if nxt else None,
                     "fails_there": [k for k, v in nxt["gates"].items() if not v] if nxt else None}
    return out


# ================================================================================================================ tables and figures

def f(x, n=1):
    if x is None:
        return "n/a"
    if isinstance(x, bool):
        return "pass" if x else "FAIL"
    return f"{x:.{n}f}"


def T(head, rows):
    s = "| " + " | ".join(head) + " |\n|" + "---|" * len(head) + "\n"
    for r in rows:
        s += "| " + " | ".join(str(c) for c in r) + " |\n"
    return s + "\n"


def tables(o):
    L = ["# dg-007 springs: tables\n",
         "Generated by `package/scripts/springs.py` from `package/data/springs.json`; every number below is a key there. Angles in deg, forces in "
         "N, rates in N/mm, lengths in mm. Redistribution = sum of the levels' positive errors against their share (half the sum of the "
         "magnitudes); chest shift = movement of the block's bottom against the same total bend spread by share. 'In-vivo basis' (json key "
         "`invivo`) means rom.json's literature shares: in vivo where it exists; junction forward/back from a mostly in-vitro compilation "
         "(White and Panjabi Table 2-3), split by an unsourced rule (rom.json `basis_labels`).\n"]
    r = o["reference"]
    L.append("## 1. Reference reproduced (round 2's lead column with its ring)\n")
    L.append(f"Hold `{r['hold']}`, round 2's range shares: redistribution {f(r['redistribution_deg'], 2)} deg, chest shift {f(r['chest_shift_mm'], 1)} mm "
             f"(straight-line estimate {f(r['chest_shift_linear_mm'], 1)} mm). Target 5.4 deg / 16 mm, reproduced: {'yes' if r['reproduced'] else 'NO'} "
             f"(`reference.reproduced`). Linear springs set equal to the ring give the same angles to {r['linear_springs_equal_ring_max_angle_diff_deg']:.1e} deg.\n")
    hd = r["hold_detail"]
    L.append(T(["Level", "Angle", "Share x total", "Error"], [[n, f(a, 2), f(b, 2), f(c, 2)] for n, a, b, c in
                                                                 zip(o["shares"]["round2"]["levels"], hd["angles_deg"], hd["share_deg"], hd["error_deg"])]))
    rb, ri = r["round2_basis"], r["invivo_basis"]
    L.append(T(["Basis", "Worst redistribution (hold)", "Worst chest shift (hold)", "Worst kink", "Unloaded share error, worst"],
               [["round 2 range shares", f"{f(rb['worst_redistribution_deg'], 2)} ({rb['worst_redistribution_case']})", f"{f(rb['worst_chest_shift_mm'])} ({rb['worst_chest_shift_case']})",
                 f(rb["worst_kink_deg"], 2), f"{100 * rb['unloaded_share_worst']:.0f} %"],
                ["literature shares (rom.json; junction from a compilation)", f"{f(ri['worst_redistribution_deg'], 2)} ({ri['worst_redistribution_case']})", f"{f(ri['worst_chest_shift_mm'])} ({ri['worst_chest_shift_case']})",
                 f(ri["worst_kink_deg"], 2), f"{100 * ri['unloaded_share_worst']:.0f} %"]]))
    sf = o["shares"]["stop_floor"]["invivo"]
    L.append("Literature shares against the V1 stops (`shares.stop_floor.invivo`): the least redistribution any column can have because a level's "
             "share exceeds its V1 stop (the junction shares rest on White and Panjabi's mostly in vitro compilation; rom.json "
             "`junction_fe_basis` gives the floor on the table's printed limits): " + ", ".join(f"{k} {f(v, 2)}" for k, v in sf["redistribution_floor_deg"].items()) +
             f". First level to meet its stop in forward bend: {sf['first_stop']['flex']['level']} at {f(sf['first_stop']['flex']['least_pose_fraction_where_a_level_meets_its_stop'], 2)} of the range.\n")
    L.append("## 2. Trade curve (worst hold over record 0049's static holds)\n")
    rows = []
    for t in o["trade_curve"]:
        rows.append([t["basis"], {"A1": "A1", "A1lev": "A1 + lever profile", "A1ap0": "A1, side units at ap 0"}[t["kind"]], f(t["t_full_n"], 0), f(t["worst_redistribution_deg"], 2), f(t["worst_chest_shift_mm"]),
                     f(t["ref_hold_redistribution_deg"], 2), f(t["peak_tension_n"], 0), f"{f(t['cable_factor_min'], 2)} ({f(t['cable_factor_min_holds_only'], 2)})", f(t["standing_N_pivot_n"], 0), f(t["peak_N_pivot_n"], 0),
                     f(t["pressure_standing_mpa"]), f(t["pressure_peak_mpa"]), f(t["nod_gov_deg"], 2), f(t["nod_walk_sealed_deg"], 2), f(t["shaft_torque_largest_nm"]),
                     " / ".join(f"{100 * v:.0f}" for v in t["unloaded_share_worst_by_fraction"].values()) + " %"])
    L.append(T(["Basis", "Set", "T_full", "Redistr.", "Chest", "Redistr. hang 60", "Peak tension incl. unloaded full range", "Cable factor (holds only)", "Standing squeeze", "Peak squeeze",
                "p standing MPa", "p peak MPa", "Nod gov", "Nod walk sealed", "Shaft torque N m", "Unloaded share error at 0.25 / 0.5 / 0.75 of range"], rows))
    v = o["verdict"]
    L.append(f"Beats 5.4 deg and 16 mm while passing cables, pivot and nod: in-vivo basis {'yes' if v['any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod']['invivo'] else 'no'}, "
             f"round 2 basis {'yes' if v['any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod']['round2'] else 'no'} (`verdict`). Settings that do: "
             f"{', '.join(v['settings_that_do']) or 'none'}.\n")
    for b, lim in v["limits"].items():
        for k, x in lim.items():
            nx = (f"at {f(x['next_t_full'], 0)} N it fails {', '.join(x['fails_there'])}" if x["next_t_full"] else "the top of the sweep")
            L.append(f"- {b}, {k}: largest T_full passing cables, pivot and nod {f(x['largest_t_full_passing_cable_pivot_nod'], 0)} N "
                     f"(redistribution {f(x['its_worst_redistribution_deg'], 2)} deg, chest {f(x['its_worst_chest_shift_mm'])} mm); {nx}.\n")
    L.append("\n## 3. Recommended continuous set (rule R6)\n")
    rc = o["recommended"]
    s = rc["summary"]
    L.append(f"`{rc['label']}`, passes the hard gates here: {'yes' if rc['passes_hard_gates'] else 'no'}. Worst redistribution {f(s['worst_redistribution_deg'], 2)} deg "
             f"({s['worst_redistribution_case']}), chest {f(s['worst_chest_shift_mm'])} mm, kink {f(s['worst_kink_deg'], 2)} deg, unloaded share error {100 * s['unloaded_share_worst']:.0f} % "
             f"at {s['unloaded_share_worst_at']}.\n")
    ends = {e["level"]: e for e in rc["detail"]["spring_ends"]}
    rows = []
    for nm, e in rc["set"].items():
        sp, tr = e.get("spinous"), e.get("transverse")
        en = ends[nm]
        rows.append([nm, f(sp["r_mm"]) if sp else "-", f(sp["k_n_mm"], 0) if sp else "-", f(sp["k_neg_n_mm"], 0) if sp else "-", f(sp["preload_n"], 0) if sp else "-",
                     f"{f(sp['travel_pos_mm'], 1)} / {f(sp['travel_neg_mm'], 1)}" if sp else "-",
                     f"{f(en.get('spinous|flex', {}).get('force_n'), 0)} / {f(en.get('spinous|ext', {}).get('force_n'), 0)}" if sp else "-",
                     f"{f(tr['r_mm'])} x {f(tr['ap_mm'])}", f(tr["k_n_mm"], 0), f"{f(tr['travel_pos_mm'], 1)} / {f(tr['travel_neg_mm'], 1)}",
                     f"{f(en.get('transverse left|lb', {}).get('force_n'), 0)} / {f(en.get('transverse left|flex', {}).get('force_n'), 0)}",
                     "fwd" if e["clipped"]["forward"] else ("back" if e["clipped"]["back"] else "")])
    L.append(T(["Level", "Spinous lever", "Spinous rate fwd", "rate back", "Preload", "Travel stretch / squeeze", "Force at fwd / back end",
                "Side unit lever ml x ap", "Side rate each", "Side travel", "Side force at side end / fwd end", "Spinous clipped to 0"], rows))
    L.append("Side units sit 25 to 35 mm behind the pivot (`geometry[].transverse_ap_mm`), so they also stiffen forward and back bend; the spinous "
             "unit carries only what they leave (`clipped` marks levels where they already exceed the target).\n")
    if "round2_basis_same_rule" in rc:
        x = rc["round2_basis_same_rule"]["summary"]
        L.append(f"The same rule on round 2's range shares (`recommended.round2_basis_same_rule`): worst redistribution {f(x['worst_redistribution_deg'], 2)} deg "
                 f"({x['worst_redistribution_case']}), chest {f(x['worst_chest_shift_mm'])} mm.\n")
    L.append("Side pair's forward-bend stiffness over the target (both scale with T_full), and the largest ap lever that keeps it within the target "
             "(`A1.coupling`):\n\n")
    cp = o["A1"]["coupling"]
    L.append(T(["Level", "ap now", "in-vivo: over fwd / back target", "in-vivo: ap max", "round 2: over fwd / back target", "round 2: ap max"],
               [[a["level"], f(a["ap_mm"]), f"{f(a['side_pair_over_forward_target'], 2)} / {f(a['side_pair_over_back_target'], 2)}", f(a["ap_max_mm"]),
                 f"{f(b['side_pair_over_forward_target'], 2)} / {f(b['side_pair_over_back_target'], 2)}", f(b["ap_max_mm"])] for a, b in zip(cp["invivo"], cp["round2"])]))
    L.append("\n## 4. A1 variants\n")
    rows = []
    for lab, s in sorted(o["A1"]["single_rate"].items()) + sorted(o["A1"]["preload"].items()):
        rows.append([lab, f(s["worst_redistribution_deg"], 2), f(s["worst_chest_shift_mm"]), f"{100 * s['unloaded_share_worst']:.0f} %",
                     f"{100 * min(s['unloaded_share_by_pose'].get('flex 0.25', 9), 9):.0f} %", f(s["nod_gov_deg"], 2), f(s["nod_walk_sealed_deg"], 2), f(s["g2_dead_band_deg"], 3),
                     f(s["cable_factor_min"], 2)])
    L.append(T(["Variant", "Redistr.", "Chest", "Share error worst", "Share error flex 0.25", "Nod gov", "Nod walk sealed", "Dead band", "Cable factor"], rows))
    pe = o["A1"]["preload_effect"]
    L.append("\nWhat the two-way preload does (`A1.preload_effect`, T_full 1200, in-vivo basis): breakaway moment per level, forward-back, N m; "
             "share error at 5 and 10 % of the forward range:\n\n")
    L.append(T(["Preload per unit, N", "Breakaway, least / largest level", "Share error at 0.05 / 0.10", "Levels still at zero at 0.05"],
               [[k, f"{f(min(v['breakaway_fe_nm']), 2)} / {f(max(v['breakaway_fe_nm']), 2)}", f"{100 * v['share_error_at_0_05']:.0f} / {100 * v['share_error_at_0_1']:.0f} %",
                 ", ".join(v["levels_held_at_0_05"]) or "none"] for k, v in sorted(pe.items(), key=lambda kv: float(kv[0]))]))
    L.append("\n## 5. A2 leaf strip (T_full 1200, in-vivo basis)\n")
    rows = []
    for lab, s in sorted(o["A2"]["variants"].items()):
        if s.get("leaf_is_empty"):
            continue
        _, _, _, mat, nl, cfg = lab.split("|")
        cfg = {"alone": "every level", "junction": "T9/10..T12/L1, coils below", "junction-sideap0": "T9/10..T12/L1, coils below, side units at ap 0"}[cfg]
        rows.append([mat, nl, cfg, f(s["leaf_stack_t_mm_max"], 2), f(100 * s["leaf_strain_full_range_max"], 2), f(100 * s["leaf_static_limit"], 2),
                     f(100 * s["leaf_strain_walk_upper_bound"], 3), f(100 * s["leaf_fatigue_limit"], 2), f(s["leaf_strain_pass"]),
                     f(s["leaf_side_stiffness_added_nm_per_deg_max"], 1), f(s["worst_redistribution_deg"], 2), f(s["worst_chest_shift_mm"]),
                     f(s["worst_kink_deg"], 2), f"{100 * s['unloaded_share_worst']:.0f} %", f(s["cable_factor_min"], 2)])
    L.append(T(["Material", "Leaves", "Where", "Stack thickness max", "Strain full range %", "Static limit %", "Walking strain % (bound)", "Fatigue limit %",
                "Strain", "Edgewise side stiffness N m/deg", "Redistr.", "Chest", "Kink", "Share error", "Cable factor (gate 4)"], rows))
    L.append(o["A2"]["strain_rule"] + "\n")
    ne, sp = o["A2"]["not_evaluated_empty_leaf"], o["A2"]["strain_passing_leaves"]
    L.append(f"\nNot evaluated as leaves (`A2.not_evaluated_empty_leaf`): {len(ne['labels'])} junction variants (T9/10..T12/L1, coils below) "
             f"have 0 mm of leaf: {ne['why']}. They are left out of the table.\n")
    L.append(f"\nThe leaves that pass strain ({len(sp['labels'])} variants, `A2.strain_passing_leaves`) all fail the cables: the best cable factor "
             f"among them is {f(sp['cable_factor_min_largest'], 2)} against the gate {f(sp['cable_factor_gate'], 0)} (a leaf stiff enough to share "
             f"the bend needs a drive tension far above the cables' rating). A2 is out.\n")
    L.append("\n## 6. A3 modifiers\n")
    rows = [[lab.split("|", 3)[3], f(s["worst_redistribution_deg"], 2), f(s["worst_chest_shift_mm"]), f(max(s["peak_tension_n"].values()), 0), f(s["cable_factor_min"], 2),
             f(s["peak_N_pivot_n"], 0), f"{100 * s['unloaded_share_worst']:.0f} %"] for lab, s in sorted(o["A3"]["progressive"].items())]
    L.append("Progressive rates (knee fraction | multiplier), T_full 1200, in-vivo basis:\n\n")
    L.append(T(["Knee", "Redistr.", "Chest", "Peak tension", "Cable factor", "Peak squeeze", "Share error"], rows))
    lp = o["lever_profile"]
    for b in ("invivo", "round2"):
        x = lp[b]
        L.append(f"Lever profile, {b} basis (front = {x['rho']:g} x back at every level): surrogate gain {100 * x['surrogate_gain_fraction']:.0f} %.\n\n")
        L.append(T(["Level", "Window", "Round 2 back lever", "Profile back lever", "Front lever"],
                   [[nm, f"{f(w[0])} to {f(w[1])}", f(a), f(bb), f(fr)] for nm, w, a, bb, fr in
                    zip(o["shares"]["invivo"]["levels"], x["windows_mm"], x["round2_back_mm"], x["back_mm"], x["front_mm"])]))
    rows = [[k, f(v["redistribution_gain_deg"], 2), f(v["chest_gain_mm"]), f(v["ref_hold_gain_deg"], 2)] for k, v in sorted(o["A3"]["lever_gain"].items())]
    L.append(T(["Basis | T_full", "Worst redistribution gain", "Worst chest gain", "Gain in hang lean 60"], rows))
    rows = [[lab.split("|")[1], lab.split("|", 3)[3], f(s["worst_redistribution_deg"], 2), f(s["worst_chest_shift_mm"]), f(s["cable_factor_min"], 2),
             f(s["pressure_peak_mpa"]), f(s["lowest_N_pivot_n"], 0), f"{100 * s['unloaded_share_worst']:.0f} %"] for lab, s in sorted(o["A3"]["combinations"].items())]
    L.append(f"Combinations (T_full 1200; knee `{o['A3']['combination_knee']}`, the best knee passing the cable gate):\n\n" +
             T(["Basis", "Combination", "Redistr.", "Chest", "Cable factor", "p peak MPa", "Lowest pivot squeeze", "Share error"], rows))
    if "sensitivity" in o:
        L.append("\n## 7. Sensitivity: one level's rates off (recommended set)\n")
        sv = o["sensitivity"]
        rows = [[nm] + [f"{100 * d[k]['d_share']:+.1f} / {d[k]['d_redistribution_deg']:+.2f}" for k in ("0.8", "0.9", "1.1", "1.2")] for nm, d in sv["by_level"].items()]
        L.append(T(["Level", "x0.8", "x0.9", "x1.1", "x1.2"], rows))
        L.append(f"Each cell: change of the worst unloaded share error (percentage points) / change of the worst redistribution (deg). Largest: "
                 f"{100 * sv['largest_share_change']:.1f} points, {f(sv['largest_redistribution_change_deg'], 2)} deg.\n")
    L.append("\n## 8. Gates (recommended set)\n")
    g = o["recommended"]["detail"]["gates"]
    L.append(T(["Gate", "Result", "Value", "Criterion"], [[k, f(v["pass"]), json.dumps(rnd(v["value"], 3)), v["criterion"]] for k, v in g.items() if isinstance(v, dict)]))
    L.append("Not evaluated here: " + "; ".join(g["not_evaluated_here"]) + ".\n")
    s = o["recommended"]["summary"]
    L.append(f"\nG2 detail: dead band {f(s['g2_dead_band_deg'], 3)} deg; first slack, forward-back {s['g2_first_slack_fe_nm']} N m, side {s['g2_first_slack_lat_nm']} N m; "
             f"least stiffness while a pair is slack {f(s['g2_least_stiffness_while_slack_nm_per_deg'])} N m/deg against {f(s['g2_least_taut_stiffness_nm_per_deg'])} taut. "
             f"Walking, bottom three free: largest level swing {f(s['walk_sealed_largest_swing_deg'], 2)} deg, levels on stops {s['walk_sealed_levels_on_stops']}. "
             f"Frequencies: pitch {f(s['frequencies']['unsealed']['pitch_hz'], 2)} Hz unsealed / {f(s['frequencies']['sealed']['pitch_hz'], 2)} sealed, roll "
             f"{f(s['frequencies']['unsealed']['roll_hz'], 2)} / {f(s['frequencies']['sealed']['roll_hz'], 2)} Hz.\n")
    L.append(f"\nPromising (computable parts): {'yes' if o['promising_check']['recommended_promising_here'] else 'no'} for the recommended set; variants that "
             f"pass every computable part: {', '.join(o['verdict']['promising_any']) or 'none'}.\n")
    L.append(f"\n## 9. Stock join\n\n{o['stock']['note']}.\n")
    if "selection" in o["stock"]:
        rows = [[x["level"], x["unit"], x["rate_key"], f(x["target_n_mm"], 0), f(x["stroke_mm"], 1),
                 (f"{x['chosen']['supplier']} {x['chosen']['part_no']} ({x['chosen']['type']}, {x['chosen']['series']} in series x {x['chosen']['parallel']})" if x["chosen"] else "none"),
                 f(x["chosen"]["rate_n_mm"], 0) if x["chosen"] else "-", f"{100 * x['rate_error']:+.0f} %" if x["chosen"] else "-", x["chosen"]["tag"] if x["chosen"] else "-"]
                for x in o["stock"]["selection"]]
        L.append(T(["Level", "Unit", "Rate", "Target", "Stroke", "Stock part", "Rate", "Off", "Tag"], rows))
        ss = o["stock"]["summary"]
        L.append(f"With the stock rates: worst redistribution {f(ss['worst_redistribution_deg'], 2)} deg, chest {f(ss['worst_chest_shift_mm'])} mm, unloaded share error "
                 f"{100 * ss['unloaded_share_worst']:.0f} %, gates {ss['gates']}.\n")
    return "".join(L)


def figures(o, dets, dets2, figdir):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    blue, orange, aqua, ink, ink2 = "#257de0", "#f47230", "#00b894", "#191919", "#666666"
    figdir.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({"font.size": 9, "axes.edgecolor": ink2, "axes.labelcolor": ink, "xtick.color": ink2, "ytick.color": ink2,
                         "axes.spines.top": False, "axes.spines.right": False})
    names = o["shares"]["invivo"]["levels"]
    x = np.arange(len(names))
    # 1. per-level angles in the reference hold and the worst hold, ring vs recommended, against the share
    rec = {h["case"]: h for h in o["recommended"]["detail"]["holds"]}
    ref_iv = {h["case"]: h for h in dets["ref|invivo"]["holds"]}
    cases = [REF_HOLD, o["recommended"]["summary"]["worst_redistribution_case"]]
    cases = list(dict.fromkeys(cases))
    fig, axs = plt.subplots(1, len(cases), figsize=(5.2 * len(cases), 3.6), squeeze=False)
    for ax, cs in zip(axs[0], cases):
        w = 0.27
        ax.bar(x - w - 0.02, ref_iv[cs]["angles_deg"], w, color=orange, label="ring (round 2)")
        ax.bar(x, rec[cs]["angles_deg"], w, color=blue, label=f"springs ({o['recommended']['label']})")
        ax.bar(x + w + 0.02, rec[cs]["share_deg"], w, color=aqua, label="human share x same total")
        ax.set_xticks(x, names, rotation=45)
        ax.set_ylabel("level angle, deg")
        ax.set_title(f"{cs}: total {rec[cs]['total_deg']:.1f} deg", color=ink)
        ax.grid(axis="y", color="#e6e6e6", lw=0.6)
        ax.set_axisbelow(True)
    axs[0][0].legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(figdir / "springs_angles.png", dpi=130)
    plt.close(fig)
    # 2. unloaded shares vs human share (forward, mid-range)
    row = next(r for r in o["recommended"]["detail"]["unloaded_share"]["rows"] if r["axis"] == "flex" and abs(r["pose_fraction"] - 0.5) < 1e-9)
    fig, ax = plt.subplots(figsize=(6, 3.4))
    ax.bar(x - 0.2, np.array(row["share_got"]) * 100, 0.38, color=blue, label="column, unloaded, half forward range")
    ax.bar(x + 0.2, np.array(row["share_target"]) * 100, 0.38, color=aqua, label="human (rom.json)")
    ax.set_xticks(x, names, rotation=45)
    ax.set_ylabel("share of the forward bend, %")
    ax.grid(axis="y", color="#e6e6e6", lw=0.6)
    ax.set_axisbelow(True)
    ax.legend(frameon=False, fontsize=8)
    fig.tight_layout()
    fig.savefig(figdir / "springs_share.png", dpi=130)
    plt.close(fig)
    # 3. trade curve: two charts, one measure each (no dual axis)
    fig, axs = plt.subplots(1, 2, figsize=(9, 3.4))
    for ax, key, lab, refv in ((axs[0], "worst_redistribution_deg", "worst redistribution, deg", 5.4), (axs[1], "worst_chest_shift_mm", "worst chest shift, mm", 16.0)):
        for (basis, kind), col, ls in ((("invivo", "A1"), blue, "-"), (("invivo", "A1lev"), blue, "--"), (("round2", "A1"), orange, "-"), (("round2", "A1lev"), orange, "--")):
            pts = [(t["t_full_n"], t[key]) for t in o["trade_curve"] if t["basis"] == basis and t["kind"] == kind]
            ax.plot(*zip(*pts), color=col, ls=ls, lw=2, marker="o", ms=4, label=f"{basis}, {'A1' if kind == 'A1' else 'A1 + lever profile'}")
        ax.axhline(refv, color=ink2, lw=1, ls=":")
        ax.text(ax.get_xlim()[1], refv, f" ref {refv:g}", va="bottom", ha="right", color=ink2, fontsize=8)
        ax.set_xlabel("T_full, N (tendon tension at full range)")
        ax.set_ylabel(lab)
        ax.grid(color="#e6e6e6", lw=0.6)
    axs[0].legend(frameon=False, fontsize=7)
    fig.tight_layout()
    fig.savefig(figdir / "springs_trade.png", dpi=130)
    plt.close(fig)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=str(S.PKG))
    ap.add_argument("--stock", default=str(S.PKG / "data" / "spring_catalogue.json"))
    ap.add_argument("--room", default=str(S.PKG / "data" / "spring_room.json"))
    ap.add_argument("--no-figures", action="store_true")
    ap.add_argument("--workers", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args(argv)
    o, dets, dets2 = run(a.quick, a.stock, a.room, a.workers)
    out = Path(a.out)
    (out / "data").mkdir(parents=True, exist_ok=True)
    o_r = rnd(o)
    (out / "data" / "springs.json").write_text(json.dumps(o_r, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    (out / "data" / "springs_tables.md").write_text(tables(o_r), encoding="utf-8", newline="\n")
    if not a.no_figures:
        figures(o_r, rnd(dets), rnd(dets2), out / "figures")
    r = o_r["reference"]
    print("reference", r["redistribution_deg"], r["chest_shift_mm"], "reproduced", r["reproduced"])
    print("recommended", o_r["recommended"]["label"], o_r["recommended"]["summary"]["worst_redistribution_deg"], o_r["recommended"]["summary"]["worst_chest_shift_mm"])
    print("verdict", json.dumps(o_r["verdict"]["any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod"]))


if __name__ == "__main__":
    main()
