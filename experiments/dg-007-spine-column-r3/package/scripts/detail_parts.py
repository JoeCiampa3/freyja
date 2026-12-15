"""dg-007 detail, job 3 (end plates, tube, stop pads) and job 6 (custom-part list and the tolerance each part needs). Imported by detail.py.

RULES (written before the runs)
 P1 End plate: round 2's J4 model (leadcheck.kirchhoff_annular: annular plate, inner edge simply supported on the tube's outside radius,
    uniform cup pressure out to the cup rim's projected radius r_p cos(tilt need)), at the level's chosen r_p from job 1, WITHOUT round 2's
    ring line load (the ring is gone in round 3; the posterior springs load the pivot only as squeeze, which is in N). Thickness 4, 5,
    6 mm; 6061-T6 and 7075-T6 (yield and E from materials.json `materials.<key>.props`, with their tags); squeeze = round 2's standing
    2782 N and peak 3110 N, each + 0, + 1.0 and + 1.6 kN (spring allowance, proposal.md). Gate [design, round 2]: stress <= yield / 1.5
    at peak + 1.6 kN at every level. Round 2's 3 mm figure with the ring term (583.7 MPa) is reproduced for traceability.
 P2 Height stack per printed vertebra: body height (levels.json) = cup recess below the mean face of the level above (job 1's r_p) +
    plate under the cup + tube + dome plate at the level below; tube length left = body - recess - 2 plates. A tube under 3 mm [design]
    is flagged: the cup plate, tube and dome plate then become one milled spool per vertebra.
 P3 Tube: 16 x 13 and 18 x 14 6061 at peak + 1.6 kN: stress <= yield / 1.5 [design, round 2], Euler (pinned) margin >= 3 [design, round 2].
 P4 Stop pads: replaceable pad on an aluminium backing in a pocket. Backing area so the print bears <= PETG short-term / 1.5 (13.3 MPa,
    round 2's stop criterion); pad area from materials.json `pads.rows` allowables (urethane at Gallagher's 0.32 Hz strain limit x E,
    UHMW at 2 % strain, both [design] in that file); thickness: the thickest of 1.5, 2, 3 mm whose compression at the stop load moves the
    stop angle by <= 0.1 deg [design: a third of spec check 7's 0.3 deg] on the shortest stop lever of round 2's list; 1.5 mm is the least
    [design: a pad that can be cut and replaced].
 P5 Tolerances: each derived from a stated mechanism with numbers; every value is a first-cut [design] or a guess, said per row.
"""
from __future__ import annotations

import math

import detail_geom as DG
import leadcheck as L
import spinelib as sl

R2 = sl.targets()["r2"]
CORE = R2["leadcheck"]["core"]
PIV = R2["leadcheck"]["pivot_custom"]
POM = PIV["pom"]
PLATES_T = [4.0, 5.0, 6.0]
SPRING_ADD = [0.0, 1000.0, 1600.0]
N_R2 = (2781.9456, 3109.789)
TUBES = [(16.0, 13.0), (18.0, 14.0)]
SPOOL_FLAG = 3.0
PAD_T = [1.5, 2.0, 3.0]
STOP_SHIFT_MAX_DEG = 0.1
NU_AL = R2["leadcheck"]["core"]["al_6061_t6"]["nu"]


def materials(mat_json):
    out = {}
    m = (mat_json or {}).get("materials", {})
    for key in ("al_6061_t6", "al_7075_t6"):
        p = (m.get(key) or {}).get("props") or {}
        y = p.get("yield_mpa_typical") or p.get("yield_mpa") or {}
        e = p.get("e_gpa") or {}
        if y.get("value") and e.get("value"):
            out[key] = {"yield_mpa": y["value"], "yield_tag": y.get("tag"), "yield_source": y.get("source"), "e_mpa": e["value"] * 1000.0,
                        "e_tag": e.get("tag"), "nu": NU_AL, "nu_tag": "recalled, unsourced (round 2's 0.33)"}
            ys = p.get("yield_mpa_min_spec") or {}
            if ys.get("value"):
                out[key]["yield_min_spec_mpa"] = ys["value"]
                out[key]["yield_min_spec_tag"] = ys.get("tag")
    if "al_6061_t6" not in out:
        a = CORE["al_6061_t6"]
        out["al_6061_t6"] = {"yield_mpa": a["yield_mpa"], "yield_tag": "unsourced (round 2 recalled)", "e_mpa": a["e_mpa"], "e_tag": "unsourced", "nu": a["nu"],
                             "nu_tag": "unsourced"}
    if "al_7075_t6" not in out:
        out["al_7075_t6"] = {"yield_mpa": 503.0, "yield_tag": "unsourced (recalled)", "e_mpa": 71700.0, "e_tag": "unsourced", "nu": 0.33, "nu_tag": "unsourced"}
    return out


def plates(fit_rows, mats):
    lvls = L.lvls_()
    rb = PIV["bore_mm"] / 2
    b = CORE["tubes_mm"][0][0] / 2
    rows = []
    for mk, mp in mats.items():
        for t in PLATES_T:
            for add in SPRING_ADD:
                worst = {"standing": (0.0, 0.0, None), "peak": (0.0, 0.0, None)}
                for lv, fr in zip(lvls, fit_rows):
                    rp = fr["chosen"]["r_p_mm"]
                    a = rp * math.cos(math.radians(L.tilt_need(lv)[0]))
                    area = math.pi * (a * a - rb * rb)
                    for lab, n0 in (("standing", N_R2[0]), ("peak", N_R2[1])):
                        s, w = L.kirchhoff_annular((n0 + add) / area, a, b, t, mp["e_mpa"], mp["nu"])
                        if s > worst[lab][0]:
                            worst[lab] = (s, w, lv["level"])
                lim = mp["yield_mpa"] / 1.5
                rows.append({"material": mk, "plate_t_mm": t, "spring_add_n": add,
                             "stress_standing_mpa": worst["standing"][0], "stress_peak_mpa": worst["peak"][0], "worst_level": worst["peak"][2],
                             "rim_deflection_peak_mm": worst["peak"][1], "limit_mpa": lim, "passes": worst["peak"][0] <= lim,
                             "margin_on_yield_peak": mp["yield_mpa"] / worst["peak"][0]})
    choice = {}
    for mk in mats:
        ok = [r["plate_t_mm"] for r in rows if r["material"] == mk and r["spring_add_n"] == SPRING_ADD[-1] and r["passes"]]
        choice[mk] = min(ok) if ok else None
    m6 = mats["al_6061_t6"]
    if m6.get("yield_min_spec_mpa"):
        lim = m6["yield_min_spec_mpa"] / 1.5
        choice["al_6061_t6_at_min_spec_yield"] = min((r["plate_t_mm"] for r in rows if r["material"] == "al_6061_t6" and r["spring_add_n"] == SPRING_ADD[-1]
                                                      and r["stress_peak_mpa"] <= lim), default=None)
    return {"rows": rows, "thinnest_passing_at_peak_plus_1_6kn": choice,
            "r2_reproduction_3mm_with_ring_mpa": r2_plate_reproduction(), "materials": mats}


def r2_plate_reproduction():
    import column as C
    fd, lay, rho, _ = L.family_any("B_custom_core@12")
    ring_m = [float(fd["ring"]["k_forward"][i] * sl.rad(lv["flex_deg"]) / 1000) for i, lv in enumerate(L.lvls_())]
    cc = L.core_checks("B", tuple(CORE["tubes_mm"][0]), N_R2[0], N_R2[1], rp=12.0, ring_moment_nm=ring_m)
    return cc["largest_plate_stress_kirchhoff_mpa"]


def height_stack(fit_rows):
    raw = DG.raw_levels()
    vert = {v["vertebra"]: v for v in raw["vertebrae"]}
    out = []
    for i in range(len(fit_rows) - 1):
        lev = fit_rows[i]["level"]
        vn = DG.vert_label(lev, "lower")
        body = vert[vn]["body_height_mm"]
        recess = fit_rows[i]["chosen"]["cup_recess_below_mean_face_mm"]
        rec = {"vertebra": vn, "body_height_mm": body, "cup_recess_mm": recess}
        for t in PLATES_T:
            rec[f"tube_left_at_{t:g}mm_plates"] = body - recess - 2 * t
        out.append(rec)
    flags = {f"{t:g}": [r["vertebra"] for r in out if r[f"tube_left_at_{t:g}mm_plates"] < SPOOL_FLAG] for t in PLATES_T}
    return {"rows": out, "spool_flag_mm": SPOOL_FLAG, "vertebrae_under_flag": flags}


def tubes(mats, stack, plate_t):
    a6 = mats["al_6061_t6"]
    n = N_R2[1] + SPRING_ADD[-1]
    out = []
    for od, idd in TUBES:
        A = math.pi / 4 * (od * od - idd * idd)
        I = math.pi / 64 * (od ** 4 - idd ** 4)
        lens = [max(r[f"tube_left_at_{plate_t:g}mm_plates"], 0.5) for r in stack["rows"]]
        Lmax = max(lens)
        pcr = math.pi ** 2 * a6["e_mpa"] * I / Lmax ** 2
        out.append({"tube_mm": [od, idd], "area_mm2": A, "stress_peak_plus_1_6kn_mpa": n / A, "limit_mpa": a6["yield_mpa"] / 1.5,
                    "euler_margin_longest": pcr / n, "longest_mm": Lmax, "passes": n / A <= a6["yield_mpa"] / 1.5 and pcr / n >= 3.0})
    return out


def pads(stops_old, stops_new, mat_json, lever_min):
    rows_m = ((mat_json or {}).get("pads") or {}).get("rows") or []
    usable = [r for r in rows_m if r.get("allow_stress_dyn_mpa")]
    uhmw = (mat_json or {}).get("materials", {}).get("uhmw_pe", {}).get("props", {})
    s2 = (uhmw.get("compressive_stress_2pct_mpa") or {}).get("value")
    petg_st = sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]
    out = []
    for lab, F_old, F_new, lev_key in (("flexion strap anchor", stops_old["largest_strap_n"], stops_new["largest_strap_n"], "strap"),
                                       ("spinous stop", stops_old["largest_spinous_n"], stops_new["largest_spinous_n"], "spinous"),
                                       ("side strap anchor", stops_old["largest_side_strap_n"], stops_new["largest_side_strap_n"], "side")):
        F = max(F_old, F_new)
        rec = {"stop": lab, "force_r2_n": F_old, "force_new_n": F_new, "force_used_n": F, "backing_area_for_print_mm2": F / petg_st,
               "backing_d_mm": math.sqrt(4 * F / petg_st / math.pi), "print_limit_mpa": petg_st, "r2_pad_area_mm2": CORE["stop_pad_area_mm2"],
               "r2_print_stress_mpa": F / CORE["stop_pad_area_mm2"], "pads": []}
        lev = lever_min[lev_key]
        for r in usable:
            allow = r["allow_stress_dyn_mpa"]
            if "urethane" in r["material"]:
                E = r["e_mpa"]
            else:
                E = (s2 / 0.02) if s2 else None
            area = F / allow
            p = {"material": r["material"], "allow_mpa": allow, "tag": r.get("tag"), "area_mm2": area, "d_mm": math.sqrt(4 * area / math.pi),
                 "e_mpa": E}
            choice = None
            for t in PAD_T:
                if E is None:
                    continue
                defl = allow / E * t
                shift = math.degrees(defl / lev)
                p[f"stop_shift_deg_t{t:g}"] = shift
                if shift <= STOP_SHIFT_MAX_DEG:
                    choice = t
            p["thickness_mm"] = choice
            rec["pads"].append(p)
        out.append(rec)
    return {"rows": out, "stop_shift_max_deg": STOP_SHIFT_MAX_DEG, "lever_min_mm": lever_min}


def tolerances(fit_rows, carried_new, mat_json, lay):
    """P5: the tolerance each custom part needs, with the mechanism and the number behind it."""
    lvls = L.lvls_()
    n_st = carried_new["standing_squeeze_n"]
    e_pom = POM["e_mpa"]
    estar = e_pom / (1 - 0.35 ** 2)
    rp = 12.0
    p_lim = POM["long_term_mpa"]
    a_req = math.sqrt(n_st / (math.pi * p_lim))
    r_eff = 4 * estar * a_req ** 3 / (3 * n_st)
    dr_max = rp * rp / r_eff
    creep_take = 0.01 * PIV["cup_t_mm"]
    rho = 0.57
    flex_sum = sum(sl.rad(lv["flex_deg"]) for lv in lvls)
    budget = 0.4
    e_worst = budget / ((1 + rho) * flex_sum)
    e_rss = budget / ((1 + rho) * math.sqrt(sum(sl.rad(lv["flex_deg"]) ** 2 for lv in lvls)))
    print_pos = 0.2
    mm_worst = print_pos * (1 + rho) * flex_sum
    mm_rss = print_pos * (1 + rho) * math.sqrt(sum(sl.rad(lv["flex_deg"]) ** 2 for lv in lvls))
    b_mean = sum(lay["back"]) / len(lay["back"])
    db_worst = math.degrees(mm_worst / (b_mean * (1 + rho)))
    k_loop = 614.0                 # round 2 C18: N per 0.1 mm of loop shortening (leadcheck.json carried.B_custom_core.retention)
    pad_lever = 31.7
    return [
        {"part": "dome (6061, milled with its plate)", "feature": "sphere radius and form", "tolerance": "r_p -0.00/-0.03 mm, form 0.02 mm",
         "mechanism": f"the cup must not be smaller than the dome (edge contact at the rim pinches the POM). A cup larger by dr concentrates the load at the pole: "
                      f"conforming Hertz with R_eff = r_p^2 / dr, POM E* {estar:.0f} MPa; the mean pressure stays at {p_lim:g} MPa at {n_st:.0f} N while the patch "
                      f"radius is >= {a_req:.1f} mm, i.e. dr <= {dr_max:.3f} mm; 1 % creep of the 3 mm cup takes up {creep_take:.3f} mm by bedding in",
         "numbers": {"dr_max_mm": dr_max, "patch_radius_needed_mm": a_req, "r_eff_mm": r_eff, "creep_take_up_mm": creep_take, "e_star_mpa": estar},
         "status": "first cut [design]; POM E 2800 MPa recalled (round 2), nu 0.35 recalled; the bore hole at the pole is ignored (conservative for the patch)"},
        {"part": "cup (POM, milled)", "feature": "sphere radius", "tolerance": "r_p +0.00/+0.05 mm (with the dome's band: 0 <= dr <= 0.08 mm)",
         "mechanism": f"same as the dome: total mismatch dr from 0 to {dr_max:.2f} mm keeps the mean pressure at the limit; tighter than {dr_max:.2f} leaves room for form error",
         "numbers": {"dr_max_mm": dr_max}, "status": "first cut [design]"},
        {"part": "cup seat in the lower plate, 1.0 to 1.5 mm rim", "feature": "pocket diameter and depth",
         "tolerance": "pocket +0.02/+0.05 mm over the cup OD; depth +/-0.02 mm",
         "mechanism": "the cup must sit without radial preload (POM creeps out of a press fit) and its sphere centre must land on the pivot within the "
                      "lever budget below; depth sets the pivot height, which moves the second-order path term only",
         "numbers": {}, "status": "guess"},
        {"part": "tendon tube positions (print bores and bushes)", "feature": "lever from the pivot", "tolerance": f"+/-{e_rss:.3f} mm (random) to +/-{e_worst:.3f} mm (all one way)",
         "mechanism": f"a lever error e at one level adds a pair mismatch e (1 + 0.57) x the level's angle; spec check 8 allows 0.4 mm over the whole forward "
                      f"range (sum of forward ranges {math.degrees(flex_sum):.1f} deg). A print holding +/-{print_pos:g} mm [guess, unsourced] gives "
                      f"{mm_worst:.2f} mm worst / {mm_rss:.2f} mm random, about {db_worst:.2f} deg of lost motion at the mean back lever {b_mean:.1f} mm in the worst case",
         "numbers": {"e_worst_mm": e_worst, "e_rss_mm": e_rss, "mismatch_at_print_0_2_worst_mm": mm_worst, "mismatch_at_print_0_2_rss_mm": mm_rss,
                     "lost_motion_worst_deg": db_worst, "budget_mm": budget},
         "status": (f"computed: the 0.57 match holds spec check 8's {budget:g} mm with tube positions to +/-{e_worst:.3f} mm if every error runs one way, "
                    f"+/-{e_rss:.3f} mm if random; a print at +/-{print_pos:g} mm [guess, unsourced] gives {mm_worst:.2f} mm worst, "
                    + ("inside" if mm_worst <= budget else "over") + f" the {budget:g} mm, so printed bores "
                    + ("are enough on that guess; the margin rests on the unsourced print accuracy (a print worse than "
                       f"+/-{e_worst:.3f} mm one way would fail). Milled bush holes in the metal plate (adr-0024 one-setup +/-0.05 mm) are the fallback"
                       if mm_worst <= budget else "are not enough: locate the bushes from the metal plate (milled holes, adr-0024 one-setup +/-0.05 mm) "
                                                   "or trim the pulley ratio on the rig")),
         "pass_print_guess": mm_worst <= budget},
        {"part": "centre tube (6061 16 x 13, bought, cut, faced)", "feature": "length and end squareness",
         "tolerance": "length +/-0.1 mm (ISO 2768-m class); ends parallel within 0.02 mm",
         "mechanism": f"length errors add up along the column and change the tendon loop: {k_loop:g} N of preload per 0.1 mm (round 2 C18), taken out by the "
                      f"block adjusters at stringing, so length only sets the height stack. An end out of square by 0.02 mm over 16 mm tilts the plate 0.07 deg, "
                      f"small against the cup's 2.3 to 8.5 deg tilt range",
         "numbers": {"preload_per_0_1_mm_n": k_loop}, "status": "first cut [design]"},
        {"part": "end plates (6061 or 7075, milled)", "feature": "thickness and flatness", "tolerance": "thickness +/-0.05 mm; flatness 0.02 mm",
         "mechanism": "stress goes as 1 / t^2: -0.05 mm on 5 mm raises it 2 %; flatness keeps the cup and the tube end in full contact",
         "numbers": {}, "status": "first cut [design]"},
        {"part": "mouth bushes (bought flanged, 6 mm bore)", "feature": "OD in the printed bore; bore on the liner",
         "tolerance": "printed bore 0.1 to 0.2 mm under the bush OD (press, no glue, G3); bush bore 6.00 to 6.05 mm on the 6 mm liner",
         "mechanism": "a press into the print holds the bush without glue; the liner must slide in without being squeezed (PTFE cold-flows)",
         "numbers": {}, "status": "guess"},
        {"part": "stop pads and backings", "feature": "pad thickness and pocket depth", "tolerance": "+/-0.05 mm",
         "mechanism": f"a thickness error dt moves the stop angle by dt / lever: 0.05 mm at the shortest lever {pad_lever:g} mm is "
                      f"{math.degrees(0.05 / pad_lever):.2f} deg, a third of spec check 7's 0.3 deg",
         "numbers": {"stop_shift_deg": math.degrees(0.05 / pad_lever)}, "status": "first cut [design]; adjusting screws (spec section 7) can take it up instead"},
    ]


def part_list(fit_rows, plate_t, bush, stack, n_tendon_tubes=6):
    lv = [r["level"] for r in fit_rows]
    nv = len(lv) - 1
    spool = [r["vertebra"] for r in stack["rows"] if r[f"tube_left_at_{plate_t:g}mm_plates"] < SPOOL_FLAG]
    rows = [
        {"part": "printed vertebra T10..L5", "count": nv, "material": "PETG", "process": "printed (FDM)", "per_level": 1},
        {"part": "dome with its plate (upper vertebra's lower end)", "count": len(lv), "material": "6061-T6 (7075 if chosen)", "process": "milled on the DMC2 (3D contour, 4 mm ball)", "per_level": 1},
        {"part": "cup", "count": len(lv), "material": "POM-C", "process": "milled on the DMC2", "per_level": 1},
        {"part": "cup plate with rim (lower vertebra's upper end; S1 anchor plate at L5/S1)", "count": len(lv), "material": "6061-T6", "process": "milled on the DMC2", "per_level": 1},
        {"part": "centre tube 16 x 13", "count": nv - len(spool), "material": "6061-T6 tube", "process": "bought stock, cut to length and faced on the DMC2", "per_level": None},
        {"part": "one-piece core spool (where the tube is under 3 mm)", "count": len(spool), "material": "6061-T6", "process": "milled on the DMC2", "per_level": None,
         "where": spool},
        {"part": "PTFE liner 6 mm OD", "count": n_tendon_tubes * nv, "material": "PTFE tube", "process": "bought, cut", "per_level": n_tendon_tubes},
        {"part": f"mouth bush {bush['od_mm']:g} OD x {bush['bore_mm']:g} bore x {bush['length_mm']:g} long, flange {bush['flange_od_mm']:g}",
         "count": 2 * n_tendon_tubes * nv, "material": "sintered bronze or iglidur (bought), or 6061 milled", "process": "bought (no lathe, adr-0021 D3(b))", "per_level": 2 * n_tendon_tubes},
        {"part": "stop pad backing (strap anchor, spinous stop, two side anchors)", "count": 4 * len(lv), "material": "6061-T6", "process": "milled on the DMC2", "per_level": 4},
        {"part": "stop pad (replaceable)", "count": 4 * len(lv), "material": "UHMW-PE sheet (or 95A urethane)", "process": "cut from bought sheet (or cast)", "per_level": 4},
    ]
    return {"rows": rows, "made_in_house_total": sum(r["count"] for r in rows if not r["process"].startswith("bought")),
            "bought_total": sum(r["count"] for r in rows if r["process"].startswith("bought")), "all_total": sum(r["count"] for r in rows)}
