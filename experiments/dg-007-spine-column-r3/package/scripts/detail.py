"""dg-007 part C: the lead column's detail to model-ready first cuts.

Entry point: python experiments/dg-007-spine-column-r3/package/scripts/detail.py [--quick] [--no-figures]
  -> package/data/detail.json, package/data/detail_tables.md, package/figures/detail_<level>.png
Deterministic: sorted keys, floats rounded to 4 decimals, no timestamps, no absolute paths, LF.
--quick (for the test) shrinks the sheaf search to round 2's geometry; every other number is the same as the full run.

Inputs (read only): round 2's package (levels.json, targets.json, leadcheck.json via its scripts, imported), this goal's meshes in
inputs/meshes (gitignored; the script stops with exit code 2 if they are absent) and package/data/materials.json (aluminium, pad
allowables) when present. Rules: detail_fit.py (F1..F6), detail_route.py (R1..R5), detail_parts.py (P1..P5), each written before its runs;
changes made after a first run are stated in those docstrings.

Gates computed here:
 G4 fit: pivot seat inside both endplate sections with the 1.0 mm wall at every level; centre tube print wall >= 3.0 mm (round 2's flag);
    every tendon tube with its bush and 1.5 mm print wall inside the 10 mm route allowance round the bone (memo 115, levers.md), >= 1.0
    mm of print from the seat and from each other, and >= 1.0 mm from the canal.
 G5 strength: end plates (chosen thickness, peak + 1.6 kN, yield / 1.5), tube (yield / 1.5, Euler >= 3), print bearing at the bushed
    mouths (2.56 MPa sustained, 13.3 MPa peak) and under the stop pad backings (13.3 MPa), pads within their allowables, cable factor
    >= 4 at the x1.12 corner on the new carried point, pivot pressure (POM 10 MPa [design, unsourced]) at the new carried point with the
    chosen r_p, cable bend radius >= 50 mm at every mouth (flare fits its room).
"""
from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

import numpy as np

import detail_geom as DG

PKG = DG.G / "package"
OUT_JSON = PKG / "data" / "detail.json"
OUT_MD = PKG / "data" / "detail_tables.md"
FIG_DIR = PKG / "figures"
FIG_LEVELS = ["T10/11", "L1/2", "L4/5"]
PLATE_CHOICE_MAT = "al_6061_t6"
BUSH_CHOICE = "od8"


def rnd(x, n=4):
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        if not math.isfinite(float(x)):
            return "inf" if x > 0 else "-inf"
        v = round(float(x), n)
        return 0.0 if v == 0 else v
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, np.ndarray):
        return [rnd(v, n) for v in x.tolist()]
    if isinstance(x, dict):
        return {str(k): rnd(v, n) for k, v in x.items() if not str(k).startswith("_")}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    return x


def load_materials():
    p = PKG / "data" / "materials.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def pom_long_term_from_materials(mat):
    """POM-C long-term allowable from materials.json pivot_cup_verdict (the least over its pom_c rows), for context only."""
    rows = (mat or {}).get("pivot_cup_verdict") or []
    vals = [r["long_term_allow_mpa"] for r in rows if str(r.get("material", "")).startswith("pom_c") and r.get("long_term_allow_mpa")]
    return (min(vals), "materials.json pivot_cup_verdict pom_c rows (fetch-summary + derived)") if vals else (None, None)


def run(quick=False, figures=True):
    import detail_fit as F
    import detail_parts as PT
    import detail_route as RT
    import leadcheck as L

    mat = load_materials()
    out = {"schema": "dg-007-detail/1", "inputs": {"levels": "package/r2/package/data/levels.json (vendored copy of experiments/dg-006-spine-column-r2/package/data/levels.json)",
                                                   "meshes": DG.MESH_DIR_REL, "materials": "package/data/materials.json" if mat else "absent: round 2 values, unsourced",
                                                   "round2_scripts": "package/r2/package/scripts (vendored copy of experiments/dg-006-spine-column-r2/package/scripts, imported)"},
           "quick": quick}
    # ---- job 1
    secs_r2 = F.r2_basis_sections()
    fo = F.fit(2781.9456, 3109.789, secs_r2)
    out["pivot_fit"] = fo
    # ---- job 2
    lv, lay = F.levers(fo)
    out["levers"] = lv
    cr = F.carried(lay)
    out["headline"] = {k: v for k, v in cr.items() if not k.startswith("_")}
    e_new = cr["_eval_new"]
    fd_new = cr["_fd_new"]
    # per-level pivot pressure at the new carried point with the chosen r_p
    n_st, n_pk = e_new["standing_squeeze_n"], e_new["peak_squeeze_n"]
    pr_new = {}
    for r in fo["levels"]:
        q = F.pressure_rows(r["chosen"]["r_p_mm"], n_st, n_pk)[r["level"]]
        pr_new[r["level"]] = {"r_p_mm": r["chosen"]["r_p_mm"], "standing_mpa": q["pressure_standing_mpa"], "peak_mpa": q["pressure_peak_mpa"]}
    pom_lt_m, pom_lt_src = pom_long_term_from_materials(mat)
    out["pivot_pressure_new"] = {"levels": pr_new, "squeeze_n": [n_st, n_pk], "pom_long_term_r2_mpa": F.POM["long_term_mpa"],
                                 "pom_long_term_r2_tag": "[design, unsourced] (round 2)", "pom_c_long_term_materials_mpa": pom_lt_m,
                                 "pom_c_long_term_materials_source": pom_lt_src,
                                 "largest_standing_mpa": max(x["standing_mpa"] for x in pr_new.values()),
                                 "largest_peak_mpa": max(x["peak_mpa"] for x in pr_new.values())}
    # ---- job 3 / 4: routing and bushes at the new carried tensions
    ten = {"preload": e_new["preload"], "peak": e_new["peak_tension_n"]}
    rt = RT.routing(lay, lv["shifts_mm"], fd_new["side"], fo["levels"], ten)
    rt_normal = RT.routing(lay, lv["shifts_mm"], fd_new["side"], fo["levels"], ten, placement="normal")
    bu = RT.bushes(rt, ten)
    bush = bu["design"][BUSH_CHOICE]
    cl = RT.clearances(rt, fo["levels"], bush["od_mm"], 16.0)
    sk = RT.skin(rt)
    # layout B: the 10 mm allowance applied to the boss's outer surface
    boss_b = RT.BOSS_MAX - (bush["od_mm"] / 2 + RT.TUBE_WALL)
    lay_b, wins_b, short_b = F.layout(lv["shifts_mm"], boss_max=boss_b)
    out["levers"]["allowance_on_boss_surface"] = {"front_boss_centre_max_mm": boss_b, "levels_empty_at_rho": short_b,
                                                  "ratio_holds_everywhere": not short_b and lay_b is not None,
                                                  "windows": wins_b}
    out["routing"] = {k: v for k, v in rt.items() if not k.startswith("_")}
    out["routing_normal_placement"] = {k: rt_normal[k] for k in ("largest_kink_deg", "least_gap_mm", "worst_capstan", "largest_flare_length_mm")}
    out["bushes"] = bu
    out["clearances"] = cl
    out["skin_cover"] = sk
    # ---- job 3: plates, stack, tube, pads
    mats = PT.materials(mat)
    pl = PT.plates(fo["levels"], mats)
    stack = PT.height_stack(fo["levels"])
    thin = pl["thinnest_passing_at_peak_plus_1_6kn"]
    # design on the minimum-spec yield when materials.json has one (a typical yield is not a design value); else on the typical
    plate_basis = "min_spec" if thin.get(PLATE_CHOICE_MAT + "_at_min_spec_yield") else "typical"
    plate_t = (thin.get(PLATE_CHOICE_MAT + "_at_min_spec_yield") if plate_basis == "min_spec" else thin.get(PLATE_CHOICE_MAT)) or 6.0
    tb = PT.tubes(mats, stack, plate_t)
    lever_min = {"strap": min(e_new["stops"]["strap_and_spinous_lever_mm"]), "spinous": min(e_new["stops"]["strap_and_spinous_lever_mm"]),
                 "side": min(e_new["stops"]["side_strap_lever_mm"])}
    stops_old = cr["old"]["stops"]
    stops_new = cr["new_rule_j6"]["stops"]
    pa = PT.pads(stops_old, stops_new, mat, lever_min)
    out["plates"] = pl
    spools = stack["vertebrae_under_flag"].get(f"{plate_t:g}", [])
    out["plate_choice"] = {"material": PLATE_CHOICE_MAT, "thickness_mm": plate_t, "yield_basis": plate_basis,
                           "thickness_on_typical_yield_mm": thin.get(PLATE_CHOICE_MAT),
                           "thickness_on_min_spec_yield_mm": thin.get(PLATE_CHOICE_MAT + "_at_min_spec_yield"),
                           "one_piece_spool_vertebrae": spools,
                           "rule": "[design] the thinnest of 4/5/6 mm in 6061-T6 passing yield / 1.5 at peak + 1.6 kN at every level, on the "
                                   "minimum-spec yield (materials.json yield_mpa_min_spec) when it is given; the typical yield is not a design value",
                           "recommendation": (f"{plate_t:g} mm 6061-T6 end plates; " +
                                              (f"{' and '.join(spools)} leave under {stack['spool_flag_mm']:g} mm of centre tube between their plates, "
                                               "so their plates and tube are one milled spool" if spools else "every vertebra keeps a separate tube") +
                                              (f". 4 mm passes only on the typical yield (not a design value)"
                                               if thin.get(PLATE_CHOICE_MAT) and thin.get(PLATE_CHOICE_MAT) < plate_t else "") +
                                              f"; the minimum-spec yield is tagged {pl['materials'][PLATE_CHOICE_MAT].get('yield_min_spec_tag')} in "
                                              "materials.json, so the choice rests on that value"),
                           "yield_min_spec_tag": pl["materials"][PLATE_CHOICE_MAT].get("yield_min_spec_tag")}
    out["height_stack"] = stack
    out["tubes"] = tb
    out["pads"] = pa
    out["pads"]["plan_clearance_spinous_to_back_bosses"] = pad_plan_clearance(rt, pa, bush)
    # ---- job 5: sheaf
    sh = RT.sheaf(fo["levels"], plate_t, n_st, n_pk, quick=quick)
    out["sheaf"] = sh
    # ---- job 6
    out["tolerances"] = PT.tolerances(fo["levels"], e_new, mat, lay)
    out["parts"] = PT.part_list(fo["levels"], plate_t, bush, stack)
    # ---- gates
    out["gates"] = gates(out, e_new, rt, bush, cl, pl, tb, pa, plate_t)
    # ---- figures
    if figures:
        FIG_DIR.mkdir(parents=True, exist_ok=True)
        import detail_figs as FG
        names = []
        for lev in FIG_LEVELS:
            i = DG.MOVING.index(lev)
            fr = fo["levels"][i]
            lr = lv["layout"]["rows"][i]
            stops_pos = stop_positions(lev, pa)
            p = FIG_DIR / f"detail_{lev.replace('/', '-')}.png"
            FG.figure(p, lev, fr, rt["_pos"][i], lr, plate_t, bush, RT.TUBE_WALL, stops_pos, rt["rows"][i])
            names.append(p.relative_to(PKG).as_posix())
        out["figures"] = names
    return out


def stop_positions(lev, pa):
    """Pad backing squares for the figure: spinous stop at the spinous gap (ml 0), side anchors at the transverse processes."""
    raw = {r["level"]: r for r in DG.raw_levels()["levels"]}[lev]
    loc = raw["local"]
    sp = loc["spinous"]["gap_mid_local"]
    tr = loc["transverse"].get("lower") or loc["transverse"].get("upper")
    d = {r["stop"]: max([r["backing_d_mm"]] + [p["d_mm"] for p in r["pads"] if "UHMW" in p["material"]]) for r in pa["rows"]}
    out = [("spinous pad", (sp[0], 0.0), d["spinous stop"])]
    if tr:
        out.append(("side anchor", (tr["right"]["ap_mm"], tr["right"]["ml_mm"]), d["side strap anchor"]))
        out.append(("", (tr["left"]["ap_mm"], tr["left"]["ml_mm"]), d["side strap anchor"]))
    return out


def pad_plan_clearance(rt, pa, bush):
    """Plan-view clearance (projected on each level's disc mid-plane) from the spinous pad backing square (side = the larger of the
    backing and the UHMW pad diameter) at the spinous gap to the back tube bosses (bush + 1.5 mm print). Negative = they overlap in
    plan; they may sit at different heights, so a negative value is a flag for the CAD, not a proven clash."""
    import detail_route as RT
    rb = bush["od_mm"] / 2 + RT.TUBE_WALL
    rows = []
    for i, lev in enumerate(DG.MOVING):
        sp = stop_positions(lev, pa)[0]
        (a0, _), d = sp[1], sp[2]
        least = min(math.hypot(max(abs(m) - d / 2, 0.0), max(abs(a - a0) - d / 2, 0.0)) - rb
                    for tn, (a, m) in rt["_pos"][i].items() if tn.startswith("back"))
        rows.append({"level": lev, "spinous_gap_ap_mm": a0, "backing_side_mm": d, "clearance_to_back_boss_mm": least})
    return rows


def gates(out, e_new, rt, bush, cl, pl, tb, pa, plate_t):
    import detail_route as RT
    fo = out["pivot_fit"]
    g4 = {}
    g4["seat"] = {"pass": not fo["levels_failing_chosen"], "levels_failing": fo["levels_failing_chosen"], "worst_margin_mm": fo["worst_margin_chosen_mm"],
                  "criterion": "seat inside both endplate sections with a 1.0 mm print wall [design], real outline"}
    g4["centre_tube_wall"] = {"pass": cl["least_centre_tube_wall_mm"] >= cl["centre_wall_flag_mm"], "least_mm": cl["least_centre_tube_wall_mm"],
                              "criterion": f">= {cl['centre_wall_flag_mm']:g} mm print round the 16 mm tube at mid-vertebra (round 2 flag)"}
    w = cl["worst"]
    pmax = max(w["protrusion_mm"], w.get("protrusion_mid_mm", 0.0))
    g4["tendon_bosses"] = {"pass": pmax <= cl["boss_max_mm"], "largest_protrusion_mm": pmax,
                           "largest_protrusion_endplates_mm": w["protrusion_mm"], "largest_protrusion_mid_height_mm": w.get("protrusion_mid_mm"),
                           "largest_protrusion_in_slice_mm": w.get("protrusion_in_slice_mm"),
                           "criterion": f"bush + {cl['tube_wall_mm']:g} mm wall within the {cl['boss_max_mm']:g} mm route allowance round the bone, "
                                        "3D distance from T8..sacrum (memo 115 grown bone)"}
    g4["tube_spacing"] = {"pass": w["gap_mm"] >= cl["gap_min_mm"], "least_gap_mm": w["gap_mm"],
                          "criterion": f">= {cl['gap_min_mm']:g} mm print between a bush and the seat or another bush"}
    g4["canal"] = {"pass": w["canal_gap_mm"] >= cl["gap_min_mm"], "least_gap_mm": w["canal_gap_mm"],
                   "criterion": f">= {cl['gap_min_mm']:g} mm print between a bush and the canal"}
    over = {}
    for e in cl["endplate_sections"]:
        for t in e["tubes"]:
            if t["boss_protrusion_mm"] > cl["boss_max_mm"]:
                k = (e["vertebra"], t["tendon"].split("_")[0])
                over[k] = max(over.get(k, 0.0), t["boss_protrusion_mm"])
    for m in cl["mid_sections"]:
        for tn, v in m["boss_protrusion_mid_height_mm"].items():
            if v > cl["boss_max_mm"]:
                k = (m["vertebra"], tn.split("_")[0])
                over[k] = max(over.get(k, 0.0), v)
    g4["tendon_bosses"]["over_allowance"] = [{"vertebra": a, "group": b, "largest_protrusion_mm": v} for (a, b), v in sorted(over.items())]
    pc = out["pads"]["plan_clearance_spinous_to_back_bosses"]
    ov = [r for r in pc if r["clearance_to_back_boss_mm"] < 0.0]
    g4["stop_pads_vs_back_bosses"] = {"pass": not ov, "levels_overlapping": [r["level"] for r in ov], "n_overlapping": len(ov), "n_levels": len(pc),
                                      "largest_overlap_mm": max((-r["clearance_to_back_boss_mm"] for r in ov), default=0.0),
                                      "criterion": "spinous stop pad backing square clear of the back tendon bosses (bush + print wall) in plan on the disc "
                                                   "mid-plane (pads.plan_clearance_spinous_to_back_bosses); an overlap fails until the CAD shows the two "
                                                   "at different heights"}
    g4["pass"] = all(v["pass"] for v in g4.values() if isinstance(v, dict))
    g5 = {}
    ch = [r for r in pl["rows"] if r["material"] == PLATE_CHOICE_MAT and r["plate_t_mm"] == plate_t and r["spring_add_n"] == 1600.0][0]
    basis = out["plate_choice"]["yield_basis"]
    lim = (pl["materials"][PLATE_CHOICE_MAT]["yield_min_spec_mpa"] / 1.5) if basis == "min_spec" else ch["limit_mpa"]
    g5["end_plates"] = {"pass": ch["stress_peak_mpa"] <= lim, "stress_mpa": ch["stress_peak_mpa"], "limit_mpa": lim, "thickness_mm": plate_t,
                        "limit_typical_yield_mpa": ch["limit_mpa"], "yield_basis": basis,
                        "criterion": f"Kirchhoff stress at peak + 1.6 kN <= yield / 1.5 (6061-T6 "
                                     f"{'minimum-spec' if basis == 'min_spec' else 'typical'} yield, materials.json)"}
    t0 = tb[0]
    g5["centre_tube"] = {"pass": t0["passes"], "stress_mpa": t0["stress_peak_plus_1_6kn_mpa"], "limit_mpa": t0["limit_mpa"], "euler_margin": t0["euler_margin_longest"],
                         "criterion": "16 x 13: stress <= yield / 1.5 and Euler >= 3 at peak + 1.6 kN"}
    g5["mouth_print_bearing"] = {"pass": bush["passes"], "standing_mpa": bush["print_bearing_standing_mpa"], "peak_mpa": bush["print_bearing_peak_mpa"],
                                 "limits_mpa": [out["bushes"]["criteria_mpa"]["long_term"], out["bushes"]["criteria_mpa"]["short_term_over_1_5"]],
                                 "bush": f"{bush['od_mm']:g} OD x {bush['length_mm']:g} mm", "criterion": "round 2 C17: 2.56 MPa sustained, 13.3 MPa peak"}
    pad_ok = all(p["thickness_mm"] is not None for r in pa["rows"] for p in r["pads"] if "UHMW" in p["material"])
    g5["stop_pads"] = {"pass": pad_ok, "criterion": "backing sized to 13.3 MPa on the print (passes by construction); UHMW pad within its 2 % strain "
                                                     "allowable and a thickness >= 1.5 mm that moves the stop <= 0.1 deg",
                       "backing_d_mm": {r["stop"]: r["backing_d_mm"] for r in pa["rows"]}}
    cf = min(e_new["cable_factor_x1_12"].values())
    g5["cables"] = {"pass": cf >= 4.0, "min_factor_x1_12": cf, "criterion": ">= 4 on the 8.34 kN breaking load (fetch-summary) at the x1.12 corner"}
    pp = out["pivot_pressure_new"]
    g5["pivot_pressure"] = {"pass": pp["largest_standing_mpa"] <= pp["pom_long_term_r2_mpa"] and pp["largest_peak_mpa"] <= 100.0 / 1.5,
                            "standing_mpa": pp["largest_standing_mpa"], "peak_mpa": pp["largest_peak_mpa"],
                            "criterion": "POM 10 MPa long-term [design, unsourced] and 66.7 MPa short-term / 1.5 (round 2) at the new carried squeeze"}
    g5["cable_bend_radius"] = {"pass": not rt["flares_not_fitting"], "mouths_failing": len(rt["flares_not_fitting"]),
                               "criterion": f"flare at the {RT.RC:g} mm cable radius fits half the tube at every mouth"}
    g5["pass"] = all(v["pass"] for v in g5.values() if isinstance(v, dict))
    return {"G4": g4, "G5": g5}


# ================================================================================================================ tables

def f(x, n=1):
    if x is None:
        return "-"
    if isinstance(x, str):
        return x
    if isinstance(x, bool):
        return "yes" if x else "no"
    return f"{x:.{n}f}"


def T(head, rows):
    return "\n".join(["| " + " | ".join(head) + " |", "|" + "---|" * len(head)] + ["| " + " | ".join(str(c) for c in r) + " |" for r in rows])


def tables(o):
    import detail_tables_md as TM
    return TM.render(o, f, T)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--no-figures", action="store_true")
    a = ap.parse_args(argv)
    if not DG.meshes_present() or not (DG.MESH_DIR / DG.BODY_OBJ).exists():
        print(f"meshes absent: {DG.MESH_DIR_REL} (regenerate them as levels_note.md says)", file=sys.stderr)
        return 2
    o = rnd(run(quick=a.quick, figures=not a.no_figures))
    OUT_JSON.write_text(json.dumps(o, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    OUT_MD.write_text(tables(o), encoding="utf-8")
    print(f"wrote {OUT_JSON.relative_to(DG.REPO).as_posix()} and {OUT_MD.relative_to(DG.REPO).as_posix()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
