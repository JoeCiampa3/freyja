"""dg-006 preload retention: how the column's preload survives the print's creep, seating and the disc's compression set.

Entry point: python retention.py [--column FILE] [--out DIR]  ->  package/data/retention.json (deterministic: sorted keys, 4 significant
figures, no timestamps). Inputs: package/data/column.json (each family design point's `detail.retention_inputs`, `sizing_by_bound`,
`disc_checks`; written by column.py) and package/data/targets.json (r2.sourced: PETG creep law, strengths, compression set; r2.retention).

MODEL (first-order, axial only; every assumption listed)
 1. The preload loop. In the forward/back plane every tendon group g (back pair, front pair, left, right) runs the column's length and
    is taut at standing, so the groups act in parallel, K_t = sum k_g, and the column (joints plus print) is in series with them through
    the squeeze: a permanent shortening delta of the column's unstressed length lowers the squeeze by
        dN = - K_loop delta,     K_loop = 1 / (1 / K_t + C),     C = 1 / (the column's tangent axial stiffness at standing)
    (the joints spring back by C |dN| as the squeeze falls, which recovers part of delta). Each group loses dT_g = dN k_g / K_t. The
    groups' different levers make the lost tension tilt the levels as well; that is not modelled (axial only).
 2. (a) Stored elastic length: each group's stretch T0_g / k_g; the column's squash at standing = the joints' (disc, crown contact)
    plus the print's N C_print,i, summed. (b) Loss per 0.1 mm of shortening = 0.1 K_loop; shortening that loses half the standing
    squeeze = N0 / (2 K_loop); shortening that slackens each group = T0_g K_t / (k_g K_loop) (the first group to slacken ends G2).
 3. (c) Print stress on each load-spreading area per level (column.json areas: D: the disc's end ring; B: washers 24 and 30 mm and the
    largest that fits; K: the 24 mm flange) at the standing and the peak squeeze, against the PETG long-term allowable (total strain
    1 % at 10^4 h from the creep law, [design] criterion) and against the short-term compressive strength across the layers / 1.5 at peak
    (ticket G5). PA12-CF: no sourced compressive strength or creep law: `unsourced`.
 4. (d) Creep of the printed column. Per level the loaded height h_i = level pitch - disc space [design] carries sigma_i = N / A_i on
    the gate area (the largest area that fits at that level) over its whole height [design: an upper bound on stress, since the load
    spreads below the washer]. Creep strain = sigma D_c(t), D_c(t) = D1 t^m (Romeijn 2022, 23 C; the 45 C fit also; the elastic part is
    already in the column's compliance through E_z). Two estimates:
      - constant stress (upper bound on the loss): delta(t) = sum_i h_i sigma_i D_c(t), loss = K_loop delta (capped at N0);
      - relaxing (linear viscoelastic, Boltzmann superposition): delta(t) = S int D_c(t - s) dN(s), S = sum h_i / A_i, with
        N(t) = N0 - K_loop delta(t), solved on a logarithmic time grid with each increment applied at the interval midpoint.
    With a re-tension at 100 h the squeeze is jacked back to N0 at 100 h (an extra load step); loss after that is from creep since.
    The loop law holds while every group is taut; once a group slackens (listed per horizon) the loop softens and the later numbers are
    indicative only.
 5. (e) Compression set of the keyed and unbonded discs: a permanent set of cs x the disc's squash at standing, cs = Gallagher's
    compression set (ASTM D395 B: 22 h at 70 C and 25 % deflection) per hardness and over the 25 to 35 % range. An upper bound at room
    temperature, and taken whole at once [design].
 6. (f) Indefinite squeeze: N_allow,i = sigma_allow A_i per level, the column's = the least; compared with the standing squeeze of
    the G2 sizing for each reversal bound (p95 and max over every walking mode; hold_pitch = the hold_pitch mode at p95).
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import spinelib as sl

TG = sl.targets()
R2 = TG["r2"]
SRC = R2["sourced"]
RET = R2["retention"]
HOUR = 3600.0


def sig(x, n=4):
    """Round to n significant figures (deterministic output); recursive."""
    if isinstance(x, bool) or x is None or isinstance(x, str):
        return x
    if isinstance(x, int):
        return x
    if isinstance(x, float):
        if x == 0 or not math.isfinite(x):
            return 0.0 if x == 0 else x
        v = round(x, n - 1 - int(math.floor(math.log10(abs(x)))))
        return 0.0 if v == 0 else v
    if isinstance(x, dict):
        return {str(k): sig(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [sig(v, n) for v in x]
    return x


# ------------------------------------------------------------------------------------------------------------------------- the loop

def loop_stiffness(k_groups, column_stiffness):
    """K_loop = 1 / (1 / K_t + 1 / k_column), K_t = sum of the taut groups' stiffness (N/mm)."""
    kt = sum(k_groups)
    if column_stiffness is None or math.isinf(column_stiffness):
        return kt
    return 1.0 / (1.0 / kt + 1.0 / column_stiffness)


def group_losses(groups, k_loop):
    """Per group: tension lost per mm of shortening, and the shortening that halves and that slackens the group."""
    kt = sum(k for _, k, _ in groups)
    out = {}
    for name, k, t0 in groups:
        per_mm = k * k_loop / kt
        out[name] = {"preload_n": t0, "loss_per_mm_n": per_mm, "loss_per_step_n": per_mm * RET["shortening_step_mm"],
                     "shortening_to_halve_mm": 0.5 * t0 / per_mm if per_mm > 0 else None,
                     "shortening_to_slacken_mm": t0 / per_mm if per_mm > 0 else None}
    return out


# ------------------------------------------------------------------------------------------------------------------------- creep

def creep_constant(sigmas, heights, t_s, law="creep_23c"):
    """Column shortening (mm) by creep under constant per-level stresses (MPa) over loaded heights (mm) at time t (s)."""
    dc = sl.petg_creep_part(t_s, law)
    return sum(s * h * dc for s, h in zip(sigmas, heights))


def time_grid(t_end_s, t_mark_s=None, k=400):
    """Logarithmic grid from 1 s to t_end (s), with t_mark inserted exactly when given; starts at 0."""
    lo, hi = 0.0, math.log10(t_end_s)
    pts = {10 ** (lo + (hi - lo) * i / (k - 1)) for i in range(k)}
    if t_mark_s:
        pts.add(t_mark_s)
    return [0.0] + sorted(pts)


def relax(n0, k_loop, s_factor, t_end_s, dc=None, retension_s=None, k=400):
    """Linear viscoelastic preload relaxation. delta(t) = S int_0^t Dc(t - s) dN(s), N(t) = N0 - K_loop delta(t) (between re-tensions).
    Increment j (j >= 1) is applied at the midpoint s_j of [t_(j-1), t_j]; N0 is applied at 0. At retension_s the squeeze is set back to
    N0 by an extra step applied at that instant. Returns (times s, N(t) list). dc: creep compliance function of time (default PETG 23 C
    creep part)."""
    dc = dc or (lambda t: sl.petg_creep_part(t))
    ts = time_grid(t_end_s, retension_s, k)
    steps = [(0.0, n0)]                                     # (applied at, increment)
    ns = [n0]
    n_now = n0
    jacked = 0.0                                             # squeeze added by re-tensions (the loop is preloaded again by this much)
    for i in range(1, len(ts)):
        t = ts[i]
        s_mid = 0.5 * (ts[i - 1] + t)
        hist = sum(dn * dc(t - s) for s, dn in steps)
        a = k_loop * s_factor * dc(t - s_mid)
        # N_i = N0 + jacked - K_loop S [hist + dN_i dc(t - s_mid)],  N_i = n_now + dN_i
        dn = (n0 + jacked - k_loop * s_factor * hist - n_now) / (1.0 + a)
        steps.append((s_mid, dn))
        n_now += dn
        if retension_s is not None and abs(t - retension_s) < 1e-9 * retension_s:
            jack = n0 - n_now
            jacked += jack
            steps.append((t, jack))
            n_now = n0
        ns.append(n_now)
    return ts, ns


def value_at(ts, ns, t):
    for a, b, na, nb in zip(ts, ts[1:], ns, ns[1:]):
        if a <= t <= b:
            return na + (nb - na) * (t - a) / (b - a) if b > a else nb
    return ns[-1]


# ------------------------------------------------------------------------------------------------------------------------- one family

def family_retention(name, dp, allow, allow45, short):
    det = dp["detail"]
    ri = det["retention_inputs"]
    n0 = ri["standing_squeeze_n"]
    n_pk = dp["peak_squeeze_n"]
    pre = ri["preload"]
    kg = ri["group_stiffness_n_per_mm"]
    groups = [("back", kg["back"], pre["back"]), ("front", kg["front"], pre["front"]), ("left", kg["side"], pre["side"]), ("right", kg["side"], pre["side"])]
    k_col = ri["column_axial_stiffness_n_per_mm"]
    k_loop = loop_stiffness([k for _, k, _ in groups], k_col)
    n = len(ri["levels"])
    pcomp = [c / 1000 for c in ri["print_compliance_mm_per_kn"]]
    out = {"standing_squeeze_n": n0, "peak_squeeze_n": n_pk, "preload": pre, "loop_stiffness_n_per_mm": k_loop,
           "tendon_groups_stiffness_n_per_mm": sum(k for _, k, _ in groups), "column_axial_stiffness_n_per_mm": k_col}
    # (a) stored stretch
    out["a_stored_length_mm"] = {"cable_stretch": {g: t0 / k for g, k, t0 in groups},
                                 "joints_squash": sum(ri["joint_squash_standing_mm"]), "print_squash": sum(n0 * c for c in pcomp),
                                 "column_squash_total": sum(ri["joint_squash_standing_mm"]) + sum(n0 * c for c in pcomp)}
    # (b) loss per shortening
    gl = group_losses(groups, k_loop)
    first = min(gl, key=lambda g: gl[g]["shortening_to_slacken_mm"])
    out["b_shortening"] = {"squeeze_loss_per_step_n": k_loop * RET["shortening_step_mm"], "step_mm": RET["shortening_step_mm"],
                           "shortening_to_halve_squeeze_mm": 0.5 * n0 / k_loop, "groups": gl, "first_group_to_slacken": first,
                           "shortening_to_first_slack_mm": gl[first]["shortening_to_slacken_mm"]}
    # (c) print stress per area option
    areas = ri["areas_mm2"]
    opts = {}
    for opt, v in sorted(areas.items()):
        a = v["area"]
        st = [n0 / x for x in a]
        pk = [n_pk / x for x in a]
        opts[opt] = {"area_mm2": a, "fits": v["fits"], "standing_mpa": st, "peak_mpa": pk,
                     "standing_max_mpa": max(s for s, f in zip(st, v["fits"]) if f) if any(v["fits"]) else None,
                     "peak_max_mpa": max(s for s, f in zip(pk, v["fits"]) if f) if any(v["fits"]) else None,
                     "petg_long_term_ok": [s <= allow for s in st], "petg_short_term_ok": [s <= short for s in pk],
                     "pa12_cf": "unsourced (no compressive strength or creep law for printed PA12-CF)"}
    body = ri["body_section_area_mm2"]
    opts["body section (whole endplate, for reference)"] = {"area_mm2": body, "fits": [True] * n, "standing_mpa": [n0 / x for x in body],
                                                            "peak_mpa": [n_pk / x for x in body], "standing_max_mpa": max(n0 / x for x in body),
                                                            "peak_max_mpa": max(n_pk / x for x in body),
                                                            "petg_long_term_ok": [n0 / x <= allow for x in body],
                                                            "petg_short_term_ok": [n_pk / x <= short for x in body], "pa12_cf": "unsourced"}
    out["c_print_stress"] = {"options": opts, "petg_long_term_allowable_mpa": allow, "petg_long_term_allowable_45c_mpa": allow45,
                             "petg_short_term_gate_mpa": short}
    # (d) creep on the gate area
    gate = ri["gate_area_mm2"]
    h = [p - t for p, t in zip(ri["pitch_mm"], ri["disc_space_mm"])]
    sig_ = [n0 / a for a in gate]
    s_factor = sum(hh / a for hh, a in zip(h, gate))
    cr = {"loaded_height_mm": h, "stress_mpa": sig_, "s_factor_per_mm": s_factor}
    t_end = max(RET["hours"]) * HOUR
    tr = RET["retension_hours"] * HOUR
    for law, tag in (("creep_23c", "23c"), ("creep_45c", "45c")):
        dcf = (lambda t, law=law: sl.petg_creep_part(t, law))
        ts, ns = relax(n0, k_loop, s_factor, t_end, dcf)
        ts_r, ns_r = relax(n0, k_loop, s_factor, t_end, dcf, retension_s=tr)
        rec = {}
        for hrs in RET["hours"]:
            t = hrs * HOUR
            d_const = creep_constant(sig_, h, t, law)
            d_after = creep_constant(sig_, h, t, law) - creep_constant(sig_, h, tr, law)
            per_level = [s * hh * sl.petg_creep_part(t, law) for s, hh in zip(sig_, h)]
            n_rel = value_at(ts, ns, t)
            n_rel_r = value_at(ts_r, ns_r, t)
            rec[f"{hrs:g}_h"] = {"shortening_constant_stress_mm": d_const, "shortening_per_level_mm": per_level,
                                 "creep_strain_per_level": [s * sl.petg_creep_part(t, law) for s in sig_],
                                 "loss_constant_stress_n": min(k_loop * d_const, n0), "loss_fraction_constant_stress": min(k_loop * d_const / n0, 1.0),
                                 "squeeze_relaxing_n": n_rel, "loss_fraction_relaxing": 1 - n_rel / n0,
                                 "with_retension_at_100h": {"shortening_since_mm": d_after, "loss_constant_stress_n": min(k_loop * d_after, n0),
                                                            "squeeze_relaxing_n": n_rel_r, "loss_fraction_relaxing": 1 - n_rel_r / n0}}
            # first group to slacken under the relaxing loss
            rec[f"{hrs:g}_h"]["groups_slack_relaxing"] = [g for g, k, t0 in groups if t0 - (n0 - n_rel) * k / sum(x for _, x, _ in groups) <= 0]
            rec[f"{hrs:g}_h"]["groups_slack_relaxing_retensioned"] = [g for g, k, t0 in groups
                                                                      if t0 - (n0 - n_rel_r) * k / sum(x for _, x, _ in groups) <= 0]
        rec["squeeze_at_100h_relaxing_n"] = value_at(ts, ns, tr)
        cr[tag] = rec
    out["d_creep"] = cr
    # (e) compression set of the discs
    if name.startswith("D"):
        sq = ri["joint_squash_standing_mm"]
        dc_ = det.get("disc_checks")
        cs_lv = [r.get("compression_set") for r in dc_] if dc_ else [None] * n
        rng = SRC["cast_pu"]["compression_set_range"]
        per_h = [c * s for c, s in zip(cs_lv, sq) if c is not None]
        rec = {"disc_squash_standing_mm": sq, "compression_set_by_hardness": cs_lv,
               "set_by_hardness_mm": sum(per_h) if len(per_h) == n else None,
               "set_range_mm": [rng[0] * sum(sq), rng[1] * sum(sq)],
               "loss_range_n": [k_loop * rng[0] * sum(sq), k_loop * rng[1] * sum(sq)],
               "loss_range_fraction": [min(k_loop * rng[0] * sum(sq) / n0, 1.0), min(k_loop * rng[1] * sum(sq) / n0, 1.0)],
               "basis": "Gallagher ASTM D395 B, 22 h at 70 C and 25 % deflection: an upper bound for room temperature, taken whole at once"}
        if rec["set_by_hardness_mm"] is not None:
            rec["loss_by_hardness_n"] = k_loop * rec["set_by_hardness_mm"]
        out["e_compression_set"] = rec
    # (f) indefinite squeeze against the sized standing squeezes
    sizing = det.get("sizing_by_bound", {})
    fam_f = {}
    for opt, v in opts.items():
        a = v["area_mm2"]
        fits = v["fits"]
        if not all(fits):
            # where the option does not fit, the level takes its largest fitting option (the gate area)
            a = [x if f else g for x, f, g in zip(a, fits, gate)]
        n_allow = min(allow * x for x in a)
        n_allow45 = min(allow45 * x for x in a)
        comp = {}
        for b, s in sorted(sizing.items()):
            if s is None:
                comp[b] = {"standing_squeeze_n": None, "compatible": False}
            else:
                comp[b] = {"standing_squeeze_n": s["standing_squeeze_n"], "compatible_23c": s["standing_squeeze_n"] <= n_allow,
                           "compatible_45c": s["standing_squeeze_n"] <= n_allow45, "over_allowable": s["standing_squeeze_n"] / n_allow}
        fam_f[opt] = {"indefinite_squeeze_23c_n": n_allow, "indefinite_squeeze_45c_n": n_allow45,
                      "limiting_level": ri["levels"][min(range(n), key=lambda i: a[i])], "by_bound": comp}
    out["f_indefinite_squeeze"] = fam_f
    gate_f = {b: (s is not None and s["standing_squeeze_n"] <= min(allow * x for x in gate)) for b, s in sorted(sizing.items())}
    out["petg_verdict"] = {"compatible_on_gate_area_by_bound": gate_f, "any_bound_compatible": any(gate_f.values()),
                           "indefinite_squeeze_on_gate_area_n": min(allow * x for x in gate),
                           "sized_standing_squeeze_n": {b: (s or {}).get("standing_squeeze_n") for b, s in sorted(sizing.items())}}
    return out


def compute(column):
    allow = sl.petg_allowable_mpa()
    allow45 = sl.petg_allowable_mpa("creep_45c")
    short = sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]
    out = {"schema": "dg-006-retention/1", "source": "column.json design_points (column.py) and targets.json r2.sourced / r2.retention",
           "petg": {"long_term_allowable_23c_mpa": allow, "long_term_allowable_45c_mpa": allow45, "short_term_gate_mpa": short,
                    "criterion": SRC["petg"]["allowable_criterion"], "creep_law_23c": SRC["petg"]["creep_23c"], "creep_law_45c": SRC["petg"]["creep_45c"]},
           "pa12_cf": {"compressive_strength": "unsourced", "creep": "unsourced", "e_z_dry_mpa": SRC["pa12_cf"]["e_z_dry_mpa"],
                       "note": "no G5 verdict is possible for PA12-CF on the sourced data"},
           "families": {}}
    for name, dp in sorted(column["design_points"].items()):
        if not dp.get("g2_sized") or "detail" not in dp:
            out["families"][name] = {"note": "no design point with detail in column.json"}
            continue
        out["families"][name] = family_retention(name, dp, allow, allow45, short)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--column", default=str(sl.DATA / "column.json"))
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    res = sig(compute(sl.load_json(a.column)))
    d = Path(a.out) if a.out else sl.DATA
    d.mkdir(parents=True, exist_ok=True)
    tmp = d / "retention.json.tmp"
    tmp.write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    os.replace(tmp, d / "retention.json")
    print(f"retention.json written to {d} ({len(res['families'])} families)")


if __name__ == "__main__":
    main()
