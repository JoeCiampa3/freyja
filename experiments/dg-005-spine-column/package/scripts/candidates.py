"""Part B of dg-005: first-cut values per level and the score of each whole-column candidate.

Entry point: python candidates.py  ->  package/data/candidates.json and package/data/tables.md (the per-level tables the spec quotes).

Candidates
  K1   the column as drawn: a solid unbonded disc at every level (the kindest feasible disc from the sweep in audit.py).
  K2a  a ball in a cup inside a soft ring (the proposal's first reading of K2); scored only far enough to show why it was dropped.
  K2b  a hard crowned rocker at every level (the squeeze times the crown radius is the level's stiffness), a thin soft ring around it.
  K3   the named fallback: a ball joint with a spring pair per level and axis.
Every [design] value is a first cut with its reason in the constant's comment; nothing is tuned toward a score.
"""
from __future__ import annotations

import json
import math

import audit
import spinelib as sl

N0 = audit.N0                 # N preload [design], see audit.py
TRAVEL = 14.0                 # mm, usable rolling travel on an 18 mm hardened insert (2 mm kept at each edge) [design]
INSERT = 18.0                 # mm insert diameter: fits the smallest disc depth (29.3 mm) with a 24 mm flange and a wall around it [design]
FRONT_BOSS = 6.0              # mm, front tendon tube centre ahead of the anterior rim, in a printed boss [design]
SIDE_BOSS = 6.0               # mm, side tendon tube centre outside the disc edge [design]
SPRING_BEHIND = 6.0           # mm, the two spring cables sit this far behind the centre, so the preload carries the standing moment [design]
TIP_COVER = 12.0              # mm kept between a back tendon tube and the spinous tip [design]
GAP_TENDON = 12.0             # mm free cable length between tube ends at a level [design]
BACK_CABLE = ("steel_7x19", 4.0, 2)
BACK_ML = 9.0                 # mm, each back tendon's distance to the side of the mid-line (beside the spinous process) [design]
PEDICLE_MIN = 18.0            # mm, the smallest back tendon lever if the tubes run through the pedicles beside the canal [design]
GAP_MIN = 6.0                 # mm, the shortest free cable length allowed at a level [design]
FLANGE = 24.0                 # mm, diameter of the flange that spreads an insert's load into the print [design]
DOC_LEVER = audit.DOC_LEVER
SPRING_DROOP = 0.30           # the preload may rise by this fraction over the column's full forward bend [design]
MU = sl.targets()["friction"]["design_liner_mu"]


def r(x, n=2):
    return None if x is None else round(float(x), n)


def back_lever_window(lv):
    """Room for a back tendon tube, mm behind the disc centre: from just behind the lamina to TIP_COVER short of the spinous tip."""
    lam = abs(lv["lamina_back_ap"]) if lv["lamina_back_ap"] is not None else None
    tip = abs(lv["spinous_tip_ap"]) if lv["spinous_tip_ap"] is not None else 60.0
    lo = (lam - 2.0) if lam is not None else 36.0          # through the lamina; L5 and S1 have no canal section, 36 mm assumed [design]
    return lo, tip - TIP_COVER


def lever_schemes(lvls, gov):
    """Back tendon lever per level under each scheme, mm. gov = the governing forward-bend moment per level."""
    n = len(lvls)
    win = [back_lever_window(lv) for lv in lvls]
    bottom = win[-1][1]
    ideal = [bottom * m / gov[-1] for m in gov]
    return {
        "uniform 50 (doc)": [DOC_LEVER] * n,
        "uniform, behind the lamina": [max(w[0] for w in win)] * n,
        "tapered, behind the lamina": [min(max(i, w[0]), w[1]) for i, w in zip(ideal, win)],
        "tapered, through the pedicles": [min(max(i, PEDICLE_MIN), w[1]) for i, w in zip(ideal, win)],
        "matched to the forward lean (ideal, ignores room)": ideal,
    }, win


def fe_cases(lvls):
    """(label, model pose deg, flexing moment per level) for every single-axis forward/back static case plus the two governing moves."""
    out, by = [], {}
    for c in sl.single_axis_fe_cases():
        prof = sl.fe_profile(c, lvls)
        by[(c["arms"], c["theta_deg"])] = prof
        out.append((f"{c['arms']} lean {c['theta_deg']:g}", c["theta_deg"], prof))
    out.append(("governing move 142.7", 90.0, sl.scale_to_move(by[("reach", 90.0)], 125.035, 142.693)))
    out.append(("extension move 66.3", -40.0, sl.scale_to_move(by[("hang", -40.0)], 54.27, 66.3)))
    return out


def standing(lvls):
    """Flexing moment per level standing upright with the arms hanging: the posture the preload is set to hold with slack tendons."""
    return next(p for label, _, p in fe_cases(lvls) if label == "hang lean 0")


def crowns(lvls, back, front, side):
    """K2b crown radii, mm. Rolling stiffness of a level is squeeze x radius, and a tendon turns a level by tension x lever, so the
    radius that makes every level reach its range together is R = c x lever / range: one c for bending, one for side bend, set by the
    rolling travel that fits the insert. Forward and back use different tendons, so the crown has one radius ahead of its apex and
    another behind it."""
    c = TRAVEL / (max(back) + max(front))
    cl = TRAVEL / (2 * max(side))
    out = []
    for lv, rb, rf, rs in zip(lvls, back, front, side):
        out.append({"r_flex": c * rb / sl.rad(lv["flex_deg"]), "r_ext": c * rf / sl.rad(lv["ext_deg"]), "r_lb": cl * rs / sl.rad(lv["lb_deg"]),
                    "e_flex": c * rb, "e_ext": c * rf, "e_lb": cl * rs})
    return c, cl, out


def solve_axis(moment, lever_pos, lever_neg, r_pos, r_neg, lim_pos, lim_neg, total, n0=None, gap=None, k_const=None):
    """Static shape of the column about one axis with one tendon pair and a position-controlled drive.

    moment[i]   N m at level i tending to turn it positive (flexion, or bending to one side), already less the preload's own bias
    lever_pos   mm lever of the tendon that pulls against positive turning (the back tendon); lever_neg the opposite tendon
    r_pos/neg   mm crown radius met when the level turns positive / negative; the rolling stiffness is squeeze x (R - gap/4)
    lim_pos/neg rad stops
    total       rad the drive holds the sum of the level angles at this value (it sets a cable length, not a force)
    k_const     N mm/rad per level: if given, the level is an elastic disc of that stiffness instead of a rolling crown (K1)
    One tendon works at a time (u > 0 back, u < 0 front); the other is slack. Returns the working tension and the level angles.
    """
    n0 = N0 if n0 is None else n0
    gap = GAP_TENDON if gap is None else gap

    def stiffness(i, net, n):
        if k_const is not None:
            return k_const[i]
        return n * ((r_pos[i] if net >= 0 else r_neg[i]) - gap / 4)

    def angles(u):
        tb, tf = max(u, 0.0), max(-u, 0.0)
        n = n0 + tb + tf
        out = []
        for i, m in enumerate(moment):
            net = m * 1000 - tb * lever_pos[i] + tf * lever_neg[i]
            out.append(min(max(net / stiffness(i, net, n), -lim_neg[i]), lim_pos[i]))
        return out

    lo, hi = -40000.0, 40000.0
    top, bottom = sum(lim_pos), -sum(lim_neg)
    if total >= top - 1e-9:                 # full range: every level is on its stop; report the drive holding all it can
        keep_lo = lambda s: s >= top - 1e-9
    elif total <= bottom + 1e-9:
        keep_lo = lambda s: s > bottom + 1e-9
    else:
        keep_lo = lambda s: s > total
    for _ in range(80):
        mid = (lo + hi) / 2
        if keep_lo(sum(angles(mid))):
            lo = mid
        else:
            hi = mid
    u = lo if total >= top - 1e-9 else hi
    th = angles(u)
    tb, tf = max(u, 0.0), max(-u, 0.0)
    n = n0 + tb + tf
    stop_nm = []
    for i, m in enumerate(moment):
        net = m * 1000 - tb * lever_pos[i] + tf * lever_neg[i]
        stop_nm.append((net - stiffness(i, net, n) * th[i]) / 1000)
    return {"tension_n": u, "angles": th, "stop_nm": stop_nm, "squeeze_n": n}


def shape_cases(lvls, back, front, cr, n0=None, k_const=None):
    """Every forward/back case: the column's pose is the model's pose scaled to the column's own range [design], the drive holds it."""
    m0 = standing(lvls)
    flex = [sl.rad(lv["flex_deg"]) for lv in lvls]
    ext = [sl.rad(lv["ext_deg"]) for lv in lvls]
    rows = []
    for label, theta, prof in fe_cases(lvls):
        frac = theta / 90.0 if theta >= 0 else theta / 40.0
        target = [frac * f if frac >= 0 else frac * e for f, e in zip(flex, ext)]
        res = solve_axis([m - s for m, s in zip(prof, m0)], back, front, [c["r_flex"] for c in cr], [c["r_ext"] for c in cr], flex, ext,
                         sum(target), n0=n0, k_const=k_const)
        dev = [math.degrees(a - t) for a, t in zip(res["angles"], target)]
        on_stop = [abs(s) > 1e-6 for s in res["stop_nm"]]
        worst = max(range(len(lvls)), key=lambda i: abs(dev[i]))
        rows.append({"case": label, "pose_fraction": r(frac, 3), "tension_n": r(res["tension_n"], 0), "squeeze_n": r(res["squeeze_n"], 0),
                     "largest_deviation_deg": r(dev[worst], 2), "at": lvls[worst]["level"], "levels_on_stops": sum(on_stop),
                     "largest_stop_moment_nm": r(max(abs(s) for s in res["stop_nm"]), 1),
                     "junction_sum_deg": r(sum(math.degrees(a) for a, lv in zip(res["angles"], lvls) if lv["zone"] == "junction"), 1),
                     "lumbar_sum_deg": r(sum(math.degrees(a) for a, lv in zip(res["angles"], lvls) if lv["zone"] == "lumbar"), 1),
                     "target_junction_deg": r(sum(math.degrees(t) for t, lv in zip(target, lvls) if lv["zone"] == "junction"), 1),
                     "angles_deg": [r(math.degrees(a), 2) for a in res["angles"]], "stop_nm": [r(s, 1) for s in res["stop_nm"]]})
    return rows


def shape_summary(rows):
    mid = [x for x in rows if 0.0 <= abs(x["pose_fraction"]) < 1.0]
    worst = max(mid, key=lambda x: abs(x["largest_deviation_deg"]))
    regional = max(mid, key=lambda x: abs(x["junction_sum_deg"] - x["target_junction_deg"]))
    return {"worst_level_deviation_deg": worst["largest_deviation_deg"], "in_case": worst["case"], "at": worst["at"],
            "worst_junction_deviation_deg": r(regional["junction_sum_deg"] - regional["target_junction_deg"], 1), "junction_case": regional["case"],
            "cases_with_a_level_on_a_stop": sum(1 for x in mid if x["levels_on_stops"]), "cases": len(mid),
            "largest_stop_moment_nm": max(x["largest_stop_moment_nm"] for x in rows)}


def k2b(first="T9/10", scheme=None, n0=None, travel=None):
    tg = sl.targets()
    n0 = N0 if n0 is None else n0
    lvls = sl.levels(first)
    n = len(lvls)
    gov = next(p for label, _, p in fe_cases(lvls) if label.startswith("governing"))
    m0 = standing(lvls)
    schemes, win = lever_schemes(lvls, gov)
    front = [lv["rim_ap"] + FRONT_BOSS for lv in lvls]
    side = [lv["width"] / 2 + SIDE_BOSS for lv in lvls]

    by_scheme = {}
    for name, lev in schemes.items():
        _, _, cr_s = crowns(lvls, lev, front, side)
        by_scheme[name] = shape_summary(shape_cases(lvls, lev, front, cr_s, n0=n0))
    feasible = [k for k in by_scheme if "ideal" not in k and "doc" not in k]
    if scheme is None:                                   # rule fixed before the numbers: the smallest worst level deviation among levers that fit
        scheme = min(feasible, key=lambda k: abs(by_scheme[k]["worst_level_deviation_deg"]))
    back = schemes[scheme]
    c, cl, cr = crowns(lvls, back, front, side)
    rows_fe = shape_cases(lvls, back, front, cr, n0=n0)

    # tendon sizing: the tendon alone carries the level that needs it most (stops carry nothing)
    cases = fe_cases(lvls)
    t_back = max(max((m - s) * 1000 / rb for m, s, rb in zip(p, m0, back)) for _, _, p in cases)
    t_front = max(max(-(m - s) * 1000 / rf for m, s, rf in zip(p, m0, front)) for _, _, p in cases)
    lat_cases = [c_ for c_ in sl.static_cases() if c_["theta_deg"] == 0 and c_["ax_deg"] == 0 and c_["lat_deg"] != 0]
    lat = [(f"{c_['arms']} side {c_['lat_deg']:g}", sl.lat_profile(c_, lvls)) for c_ in lat_cases]
    t_side = max(max(m * 1000 / s for m, s in zip(p, side)) for _, p in lat)
    lb = [sl.rad(lv["lb_deg"]) for lv in lvls]
    rows_lb = []
    for label, prof in lat:
        res = solve_axis(prof, side, side, [x["r_lb"] for x in cr], [x["r_lb"] for x in cr], lb, lb, sum(lb), n0=n0)
        rows_lb.append({"case": label, "tension_n": r(res["tension_n"], 0), "largest_stop_moment_nm": r(max(abs(s) for s in res["stop_nm"]), 1),
                        "moment_per_level_nm": [r(m, 1) for m in prof]})
    n_gov = n0 + t_back
    n_peak = n0 + max(t_back, t_front)

    # s8: what lets the trunk nod when the governing tension comes on: cable stretch, printed bone squash, contact approach
    kind, d, count = BACK_CABLE
    length = sum(lv["pitch_below"] or 0 for lv in lvls) + 40.0
    stretch = t_back / count * length / sl.cable_ea(kind, d)
    bone = sum(lv["pitch_below"] or 0 for lv in lvls[:-1]) - sum(lv["t_mean"] for lv in lvls[1:])
    area = sum(lv["area"] for lv in lvls) / n
    squash = {name: t_back / area / tg["print"][name]["e_z_mpa"] * bone for name in ("petg", "pa12_cf10")}
    r_eq = [math.sqrt(min(x["r_flex"], x["r_ext"]) * x["r_lb"]) for x in cr]
    approach = sum(sl.hertz_sphere_flat(n_gov, q)[1] - sl.hertz_sphere_flat(n0, q)[1] for q in r_eq)
    lever_mean = sum(back) / n
    nod = {name: math.degrees((stretch + s + approach) / lever_mean) for name, s in squash.items()}

    # per-level table
    stop_fe = [max(abs(x["stop_nm"][i]) for x in rows_fe if x["stop_nm"][i] > 0) if any(x["stop_nm"][i] > 0 for x in rows_fe) else 0.0 for i in range(n)]
    stop_ex = [max(abs(x["stop_nm"][i]) for x in rows_fe if x["stop_nm"][i] < 0) if any(x["stop_nm"][i] < 0 for x in rows_fe) else 0.0 for i in range(n)]
    twisting = [lv["level"] in ("T7/8", "T8/9", "T9/10", "T10/11", "T11/12") for lv in lvls]
    ar = [sl.rad(lv["ar_deg"]) if tw else sl.rad(min(lv["ar_deg"], 1.0)) for lv, tw in zip(lvls, twisting)]
    ar_ref = max(a for a, tw in zip(ar, twisting) if tw)
    bend_min = tg["cable"][kind]["min_bend_dia_per_d"] * d / 2
    rows, wrap = [], 0.0
    column = sl.load_json(sl.PKG.parents[2] / "data" / "skeleton" / "spine_column.json")       # committed fit: spinous tip depth under the skin
    skin = {v["level"]: v["spinous_tip"]["skin_depth_mm"] for v in column["levels"] if v.get("spinous_tip")}
    raw = {q["level"]: q for q in sl.load_json(sl.DATA / "levels.json")["levels"]}
    for i, (lv, x, rb, rf, rs, w) in enumerate(zip(lvls, cr, back, front, side, win)):
        up, low = lv["level"].replace("S1", "S").split("/")
        low = low if low[0] in "TLS" else up[0] + low
        tips = [abs(t[0]) for t in (raw[lv["level"]]["local"]["spinous"].get("tip_local") or {}).values() if t]
        depths = [skin[k] for k in (up, low) if k in skin]
        fill_front = (sum(tips) / len(tips) - abs(lv["spinous_ap"])) if tips else None
        skin_over_fill = (sum(depths) / len(depths) + fill_front) if (depths and fill_front is not None) else None
        gap = GAP_TENDON * ar[i] / ar_ref if twisting[i] else GAP_TENDON      # free cable length sets the twist share at the twisting levels
        gap = max(gap, GAP_MIN)
        k_bend = max(sl.rad(lv["flex_deg"]), sl.rad(lv["lb_deg"])) / 2
        k_twist = sl.twist_kink(math.hypot(rb, BACK_ML), ar[i], gap)
        kink = math.hypot(k_bend, k_twist)
        fl_len, fl_depth = sl.flare(bend_min, kink + sl.rad(2.0))
        wrap += 2 * kink
        rho2 = 2 * (rs ** 2 + (m0[i] * 1000 / n0) ** 2)                      # the two spring cables, each carrying n0 / 2
        k_tw = n0 / 2 * rho2 / gap / 1000                                    # N m / rad at preload
        sp = abs(lv["spinous_ap"])
        tr = lv["transverse_ml"] or (lv["width"] / 2 + 10.0)
        rows.append({
            "level": lv["level"], "zone": lv["zone"], "flex_deg": r(lv["flex_deg"], 1), "ext_deg": r(lv["ext_deg"], 1), "lb_deg": lv["lb_deg"],
            "twist_deg": r(math.degrees(ar[i]), 1), "twist_limit": "facets, range set by the gap" if twisting[i] else "facets, clearance only",
            "crown_r_flex_mm": r(x["r_flex"], 0), "crown_r_ext_mm": r(x["r_ext"], 0), "crown_r_side_mm": r(x["r_lb"], 0),
            "roll_flex_mm": r(x["e_flex"], 1), "roll_ext_mm": r(x["e_ext"], 1), "roll_side_mm": r(x["e_lb"], 1),
            "crown_height_change_flex_mm": r(x["e_flex"] ** 2 / (2 * x["r_flex"]), 3),
            "stiffness_flex_nm_per_deg_preload": r(n0 * (x["r_flex"] - GAP_TENDON / 4) / 1000 * math.pi / 180, 2),
            "stiffness_flex_nm_per_deg_governing": r(n_gov * (x["r_flex"] - GAP_TENDON / 4) / 1000 * math.pi / 180, 2),
            "rolling_capacity_flex_nm_preload": r(n0 * x["e_flex"] / 1000, 1),
            "back_lever_mm": r(rb, 1), "back_lever_room_mm": [r(w[0], 1), r(w[1], 1)], "front_lever_mm": r(rf, 1), "side_lever_mm": r(rs, 1),
            "spring_cable_behind_centre_mm": r(m0[i] * 1000 / n0, 1), "standing_moment_nm": r(m0[i], 1),
            # stops: gap = angle x (distance from the crown apex) less the crown's own lift; lever = distance from the rolled contact
            "flex_stop_rim_gap_mm": r(sl.rad(lv["flex_deg"]) * (lv["rim_ap"] - x["e_flex"] / 2), 2),
            "flex_stop_rim_lever_mm": r(lv["rim_ap"] - x["e_flex"], 1),
            "flex_stop_strap_slack_mm": r(sl.rad(lv["flex_deg"]) * (sp + x["e_flex"] / 2), 2),
            "flex_stop_strap_lever_mm": r(sp + x["e_flex"], 1),
            "flex_stop_moment_nm": r(stop_fe[i], 1),
            "flex_stop_rim_force_n": r(stop_fe[i] * 1000 / max(lv["rim_ap"] - x["e_flex"], 1e-9), 0),
            "flex_stop_strap_force_n": r(stop_fe[i] * 1000 / (sp + x["e_flex"]), 0),
            "ext_stop_spinous_gap_mm": r(sl.rad(lv["ext_deg"]) * (sp - x["e_ext"] / 2), 2), "ext_stop_spinous_lever_mm": r(sp - x["e_ext"], 1),
            "spinous_gap_in_fit_mm": lv["spinous_gap"], "ext_stop_moment_nm": r(stop_ex[i], 1),
            "spinous_gap_to_fill_mm": r(lv["spinous_gap"] - sl.rad(lv["ext_deg"]) * (sp - x["e_ext"] / 2), 1),
            "spinous_stop_ahead_of_the_tips_mm": r(fill_front, 1), "tip_skin_depth_mm": [r(q, 1) for q in depths],
            "skin_over_the_stop_mm": r(skin_over_fill, 1),
            "ext_stop_spinous_force_n": r(stop_ex[i] * 1000 / (sp - x["e_ext"]), 0),
            "side_stop_rim_gap_mm": r(sl.rad(lv["lb_deg"]) * (lv["width"] / 2 - x["e_lb"] / 2), 2),
            "side_stop_strap_slack_mm": r(sl.rad(lv["lb_deg"]) * (tr + x["e_lb"] / 2), 2), "side_stop_strap_at_mm": r(tr, 1),
            "twist_stop_facet_gap_mm": r(math.hypot(lv["facet_ap"], lv["facet_ml"]) * ar[i], 2),
            "deg_per_0p1mm_rim": r(math.degrees(0.1 / (lv["rim_ap"] - x["e_flex"] / 2)), 2),
            "deg_per_0p1mm_strap": r(math.degrees(0.1 / (sp + x["e_flex"] / 2)), 2),
            "free_cable_mm": r(gap, 1), "kink_bend_deg": r(math.degrees(k_bend), 1), "kink_twist_deg": r(math.degrees(k_twist), 1),
            "kink_deg": r(math.degrees(kink), 1), "flare_length_mm": r(fl_len, 1), "flare_depth_mm": r(fl_depth, 2),
            "cable_twist_stiffness_nm_per_deg": r(k_tw * math.pi / 180, 2), "torque_to_reach_twist_range_nm": r(k_tw * ar[i], 2),
            "contact_peak_mpa_preload": r(sl.hertz_sphere_flat(n0, r_eq[i])[0], 0), "contact_peak_mpa_peak": r(sl.hertz_sphere_flat(n_peak, r_eq[i])[0], 0),
            "disc_space_mm": lv["t_mean"],
        })

    # s1: stiffness share against range share. Bend and side bend: by construction of the crown radii. With one spherical radius instead:
    norm = lambda v: [q / sum(v) for q in v]
    share_sphere = norm([rs_ / x["r_flex"] for rs_, x in zip(side, cr)])
    err_sphere = max(abs(a / b - 1) for a, b in zip(share_sphere, norm(lb)))
    share_one_radius = norm([rf / x["r_flex"] for rf, x in zip(front, cr)])
    err_one_radius = max(abs(a / b - 1) for a, b in zip(share_one_radius, norm([sl.rad(lv["ext_deg"]) for lv in lvls])))
    tw_share = norm([1 / (q["cable_twist_stiffness_nm_per_deg"]) for q, tw in zip(rows, twisting) if tw])
    tw_err = max(abs(a / b - 1) for a, b in zip(tw_share, norm([a for a, tw in zip(ar, twisting) if tw])))

    # shear at the contact: weight above, at worst fully across the column
    w_above = (tg["loads"]["mass_above_lsj_kg"] + 2 * tg["loads"]["payload_kg_per_hand"]) * sl.G
    shear = {"weight_above_n": r(w_above, 0), "friction_needed_at_preload": r(w_above / n0, 2), "friction_needed_at_governing": r(w_above / n_gov, 2),
             "steel_on_steel_greased": tg["friction"]["steel_on_steel_greased"], "steel_on_steel_dry": tg["friction"]["steel_on_steel_dry"],
             "taut_cable_shear_stiffness_n_per_mm": r(n0 / GAP_TENDON, 0)}

    peak_contact = max(q["contact_peak_mpa_peak"] for q in rows)
    contact = {"peak_mpa": peak_contact, "yield_strength_needed_mpa": r(peak_contact / tg["contact"]["first_yield_over_yield_strength"], 0),
               "hardened_bearing_steel_static_mpa": tg["contact"]["hardened_bearing_steel_static_mpa"],
               "factor_on_the_bearing_static_limit": r(tg["contact"]["hardened_bearing_steel_static_mpa"] / peak_contact, 1),
               "yield_strength_needed_at_preload_mpa": r(max(q["contact_peak_mpa_preload"] for q in rows) / tg["contact"]["first_yield_over_yield_strength"], 0)}

    # s11: printed stress under the insert and in the body
    flange = math.pi * (FLANGE / 2) ** 2
    body = min(lv["area"] for lv in lvls)
    stress = {"under_insert_flange_peak_mpa": r(n_peak / flange, 1), "under_insert_flange_preload_mpa": r(n0 / flange, 1),
              "body_peak_mpa": r(n_peak / body, 1), "pa12_cf10_sustained_allow_mpa": r(tg["print"]["sustained_fraction"] * tg["print"]["pa12_cf10"]["uts_z_mpa"], 1),
              "petg_sustained_allow_mpa": r(tg["print"]["sustained_fraction"] * tg["print"]["petg"]["uts_z_mpa"], 1),
              "pa12_cf10_short_term_mpa": tg["print"]["pa12_cf10"]["uts_z_mpa"], "petg_short_term_mpa": tg["print"]["petg"]["uts_z_mpa"]}

    # s5 and s6
    n_tw = sum(twisting)
    parts = {"vertebrae": n - 1, "crowns": n, "plates": n, "back tendons": 2, "front tendons": 2, "side tendons": 2, "spring cables": 2,
             "springs with screws": 2, "tubes": 8 * (n - 1), "flexion straps": n, "side straps": 2 * n, "extension stop screws": n,
             "facet pads": 4 * n, "twist shaft joints": 2, "twist shaft with slider": 1}
    distinct = {"vertebrae": n - 1, "crown shapes": n, "plate": 1, "cable types": 2, "spring": 1, "tube": 2, "strap": 2, "stop screw": 1,
                "facet pad": 1, "shaft joint": 1, "shaft": 1}
    verts = {v["vertebra"]: v for v in sl.load_json(sl.DATA / "levels.json")["vertebrae"]}
    bone_g = sum(verts[lv["level"].split("/")[0]]["mass_if_solid_g"] for lv in lvls[1:])
    steel_g = n * 2 * (math.pi * (INSERT / 2) ** 2 * 6.0 * 7.85e-3)             # crown and plate, 6 mm thick steel each [design]
    cable_g = 8 * length * math.pi * d ** 2 / 4 * 0.55 * 7.85e-3                # 0.55 metallic fill [design]
    mass = {"printed_vertebrae_solid_g": r(bone_g, 0), "inserts_g": r(steel_g, 0), "cables_g": r(cable_g, 0),
            "total_kg": r((bone_g + steel_g + cable_g + 150.0) / 1000, 2), "note": "150 g allowed for springs, tubes, straps, pads and the twist shaft [design]"}

    summary = shape_summary(rows_fe)
    score = {
        "s1_share_error_pct": {"bend_forward": 0.0, "bend_back": 0.0, "side_bend": 0.0, "twist_at_the_twisting_levels": r(100 * tw_err, 0),
                               "bend_back_if_one_radius_front_and_back": r(100 * err_one_radius, 0),
                               "side_bend_if_spherical": r(100 * err_sphere, 0),
                               "note": "stiffness share per unit tendon pull; zero by construction of the radii, so the real test is s9"},
        "s2_lift_off": "no disc: one hard contact that the cables always load, it cannot open; what replaces the check is s9 (does a level run onto its stop)",
        "s3_edge_strain_pct": 0.0, "s3_note": "no elastomer in the load path; stop pads and the dust skirt carry no squeeze",
        "s4_bend_ratio": 1.0, "s4_note": f"flares are cut at the cable's minimum radius ({bend_min:g} mm); longest flare {max(q['flare_length_mm'] for q in rows)} mm",
        "s5_parts": sum(parts.values()), "s5_distinct": sum(distinct.values()),
        "s6_mass_kg": mass["total_kg"],
        "s7_fits": "every added boss is within 6 mm of the bone, inside memo 115's 10 mm allowance; nothing is added behind a spinous tip",
        "s8_nod_deg": {k: r(v, 2) for k, v in nod.items()},
        "s8_parts_mm": {"cable_stretch": r(stretch), "bone_squash": {k: r(v) for k, v in squash.items()}, "contact_approach": r(approach, 3)},
        "s9_shape_under_load": summary, "s9_by_lever_scheme": by_scheme,
        "s10_tension_lost_pct": r(100 * sl.capstan_loss(MU, wrap), 1),
        "s11_printed_stress": stress,
    }
    # tendon lengths: a level that turns by a pays out (lever + R a / 2) a on the far side and takes up (lever - R a / 2) a on the near side
    def lengths(angles_rad):
        lb_, lf_ = 0.0, 0.0
        for a, x, rb, rf in zip(angles_rad, cr, back, front):
            rr = x["r_flex"] if a >= 0 else x["r_ext"]
            lb_ += (rb + rr * a / 2) * a
            lf_ += -(rf - rr * a / 2) * a
        return lb_, lf_
    flex_r = [sl.rad(lv["flex_deg"]) for lv in lvls]
    ext_r = [sl.rad(lv["ext_deg"]) for lv in lvls]
    full_b, full_f = lengths(flex_r)
    step = -full_b / full_f                              # stepped pulley: back radius over front radius, set at full flexion
    slack = []
    for k in range(-20, 21):
        lam = k / 20
        ang = [lam * f if lam >= 0 else lam * e for f, e in zip(flex_r, ext_r)]
        lb_, lf_ = lengths(ang)
        slack.append(lb_ + step * lf_)
    slack_cases = []
    for x in rows_fe:
        lb_, lf_ = lengths([sl.rad(a) for a in x["angles_deg"]])
        slack_cases.append(lb_ + step * lf_)
    even = []                                             # even motion: (back length, front length) pairs, back increasing
    for k in range(-200, 201):
        lam = k / 200
        even.append(lengths([lam * f if lam >= 0 else lam * e for f, e in zip(flex_r, ext_r)]))

    def front_on_cam(lb_):                                # a pulley profiled to the even-motion curve gives this front length for a back length
        for (b0, f0), (b1, f1) in zip(even, even[1:]):
            if b0 <= lb_ <= b1:
                return f0 + (f1 - f0) * (lb_ - b0) / (b1 - b0) if b1 > b0 else f0
        return even[0][1] if lb_ < even[0][0] else even[-1][1]
    cam = []
    for x in rows_fe:
        lb_, lf_ = lengths([sl.rad(a) for a in x["angles_deg"]])
        cam.append(lf_ - front_on_cam(lb_))
    front_mean = sum(front) / n
    ratio_fixed = sum(rb * a for rb, a in zip(back, flex_r)) / sum(rf * a for rf, a in zip(front, flex_r))
    fixed = [sum((rb - ratio_fixed * rf) * sl.rad(a) for rb, rf, a in zip(back, front, x["angles_deg"])) / ratio_fixed for x in rows_fe]
    r_min = bend_min_cable = tg["cable"][BACK_CABLE[0]]["min_bend_dia_per_d"] * BACK_CABLE[1] / 2
    back_ext = -lengths([-e for e in ext_r])[0]
    side_travel = sum(rs * sl.rad(2 * lv["lb_deg"]) for rs, lv in zip(side, lvls))
    shafts = {"smallest_pulley_radius_mm": r(r_min, 0), "bend_front_radius_mm": r(r_min, 0), "bend_back_radius_mm": r(r_min * step, 0),
              "bend_shaft_torque_nm": r(max(t_back * r_min * step, t_front * r_min) / 1000, 0),
              "bend_shaft_stroke_deg": [r(math.degrees(full_b / (r_min * step)), 1), r(math.degrees(back_ext / (r_min * step)), 1)],
              "side_radius_mm": r(r_min, 0), "side_shaft_torque_nm": r(t_side * r_min / 1000, 0),
              "side_shaft_stroke_each_way_deg": r(math.degrees(side_travel / 2 / r_min), 1),
              "twist_shaft_torque_nm": tg["loads"]["twist_nm"],
              "note": "smallest pulleys the 4 mm 7x19 cable allows (25 d); larger pulleys trade torque for stroke in proportion; not a choice of drive"}
    pulley = {"input_shafts": shafts, "profiled_pulley_mismatch_loaded_cases_mm": [r(min(cam), 1), r(max(cam), 1)],
              "take_up_travel_needed_with_a_stepped_pulley_mm": r(max(slack + slack_cases) - min(slack + slack_cases), 1),
              "take_up_travel_needed_with_a_profiled_pulley_mm": r(max(cam) - min(cam), 1),
              "front_slack_with_a_stepped_pulley_mm": r((max(slack + slack_cases) - min(slack + slack_cases)) / step, 1),
              "lost_motion_at_reversal_stepped_deg": r(math.degrees((max(slack + slack_cases) - min(slack + slack_cases)) / step / front_mean), 1),
              "lost_motion_at_reversal_profiled_deg": r(math.degrees((max(cam) - min(cam)) / front_mean), 1),
              "same_shapes_on_fixed_pivots_stepped_mm": [r(min(fixed), 1), r(max(fixed), 1)],
              "lost_motion_fixed_pivots_stepped_deg": r(math.degrees((max(fixed) - min(fixed)) / front_mean), 1), "loaded_holds": len(rows_fe),
              "back_over_front_radius": r(step, 2), "back_travel_full_flex_mm": r(full_b, 1), "front_travel_full_flex_mm": r(-full_f, 1),
              "back_travel_full_ext_mm": r(-lengths([-e for e in ext_r])[0], 1), "front_travel_full_ext_mm": r(lengths([-e for e in ext_r])[1], 1),
              "mismatch_even_motion_mm": [r(min(slack), 1), r(max(slack), 1)], "mismatch_loaded_cases_mm": [r(min(slack_cases), 1), r(max(slack_cases), 1)],
              "note": "length the idle tendon must take up or give beyond what a fixed stepped pulley does"}

    # preload: one spring cable looped over an equalising pulley (up one side, down the other), one spring, one screw
    side_shift = sum(rs * a for rs, a in zip(side, lb))
    common = sum((m0[i] * 1000 / n0) * flex_r[i] for i in range(n)) + sum(x["e_flex"] ** 2 / (2 * x["r_flex"]) for x in cr)
    k_spring = SPRING_DROOP * n0 / common
    spring = {"cable_tension_n": r(n0 / 2, 0), "spring_force_n": r(n0, 0), "cable_shift_through_pulley_side_bend_mm": r(side_shift, 1),
              "common_travel_full_flexion_mm": r(common, 1), "spring_rate_n_per_mm_max": r(k_spring, 0), "spring_deflection_at_preload_mm": r(n0 / k_spring, 0),
              "preload_change_allowed": SPRING_DROOP, "spring_rate_for_10_pct_n_per_mm": r(0.1 * n0 / common, 0), "screw_travel_for_half_to_double_mm": r(1.5 * n0 / k_spring, 0),
              "if_two_separate_springs_side_bend_travel_mm": r(side_shift, 1),
              "cable_stretch_at_preload_mm": r(n0 / 2 * length / sl.cable_ea("steel_7x19", 3.0), 2)}

    # twist: where the 16.9 N m goes
    tq = tg["loads"]["twist_nm"]
    junction_tw = [i for i in range(n) if twisting[i]]
    lumbar_slop = sum(math.degrees(ar[i]) for i in range(n) if not twisting[i])
    pad = tg["contact"]["facet_pad_mm2"]
    facet = [{"level": lv["level"], "facet_from_midline_mm": r(lv["facet_ml"], 1), "force_per_facet_n": r(tq * 1000 / (2 * lv["facet_ml"]), 0),
              "bearing_stress_mpa": r(tq * 1000 / (2 * lv["facet_ml"]) / pad, 1),
              "force_if_moved_to_20mm_n": r(tq * 1000 / 40.0, 0), "bearing_stress_if_moved_mpa": r(tq * 1000 / 40.0 / pad, 1)}
             for i, lv in enumerate(lvls) if not twisting[i]]
    run = sum(lvls[i]["pitch_below"] for i in junction_tw)
    slide = sum(abs(lvls[i]["canal_centre_ap"] or 20.0) * sl.rad(lvls[i]["flex_deg"] + lvls[i]["ext_deg"]) for i in junction_tw)
    hw = tg["hardware"]
    twist = {"torque_nm": tq, "driven_range_each_way_deg": r(sum(math.degrees(ar[i]) for i in junction_tw), 1), "lumbar_clearance_each_way_deg": r(lumbar_slop, 1),
             "junction_run_mm": r(run, 1), "two_joint_shaft_length_mm": 2 * 34, "three_joints_length_mm": len(junction_tw) * 34,
             "shaft_slide_mm": r(slide, 1), "joint_angle_deg": r(math.degrees(sum(max(flex_r[i], lb[i]) for i in junction_tw)) / 2, 1),
             "lumbar_facets": facet, "factor_on_break_13mm": r(65.0 / tq, 1),
             "cable_torque_to_reach_range_nm": [q["torque_to_reach_twist_range_nm"] for q, tw in zip(rows, twisting) if tw]}

    return {"first": first, "scheme": scheme, "travel_over_lever": {"bend": r(c, 3), "side": r(cl, 3)}, "levels": rows, "score": score, "parts": parts,
            "distinct": distinct, "mass": mass, "shear": shear, "contact": contact, "nod_lever_mm": r(lever_mean, 1),
            "tendons_n": {"back_total": r(t_back, 0), "front_total": r(t_front, 0), "side_each": r(t_side, 0), "squeeze_governing": r(n_gov, 0),
                          "squeeze_peak": r(n_peak, 0), "full_bend_unloaded_back_n": r(n0 * c / (1 - c), 0),
                          "back_cable_safety_factor": r(sl.cable_mbl(kind, d) * count / t_back, 1),
                          "front_cable_safety_factor": r(sl.cable_mbl(kind, d) * 2 / t_front, 1),
                          "side_cable_safety_factor": r(sl.cable_mbl(kind, d) / t_side, 1)},
            "shape_rows": rows_fe, "side_rows": rows_lb, "pulley": pulley, "spring": spring, "twist": twist,
            "totals_deg": {"flexion": r(sum(lv["flex_deg"] for lv in lvls), 1), "extension": r(sum(lv["ext_deg"] for lv in lvls), 1),
                           "side_bend": r(sum(lv["lb_deg"] for lv in lvls), 1), "twist": r(sum(q["twist_deg"] for q in rows), 1)},
            "capstan_travel_mm": {"back": r(sum(rb * sl.rad(lv["flex_deg"] + lv["ext_deg"]) for rb, lv in zip(back, lvls)), 1),
                                  "front": r(sum(rf * sl.rad(lv["flex_deg"] + lv["ext_deg"]) for rf, lv in zip(front, lvls)), 1),
                                  "side": r(sum(rs * sl.rad(2 * lv["lb_deg"]) for rs, lv in zip(side, lvls)), 1)},
            "column_length_mm": r(length - 40.0, 0)}


def k1_share_matched(lvls, levers=None, n0=None):
    """Ticket B2 for the doc's concept: among the discs that stay closed at the governing load inside their strain limits, the set whose
    moments at full range match the tendon lever at each level within +/-25 % (so every level reaches its range together), with the
    least total squash. Uniform lever unless given."""
    tg = sl.targets()
    n0 = N0 if n0 is None else n0
    levers = [DOC_LEVER] * len(lvls) if levers is None else levers
    t_gov = tg["loads"]["flexion_nm"] * 1000 / DOC_LEVER
    options = [[o for o in audit.disc_options(lv, t_gov, n0=n0) if o["passes"]] for lv in lvls]
    if not all(options):
        return None
    def err(pick):
        per = [o["disc_moment_full_range_nm"] / lev for o, lev in zip(pick, levers)]
        m = sum(per) / len(per)
        return max(abs(x / m - 1) for x in per)

    cands = []
    refs = sorted({o["disc_moment_full_range_nm"] / lev for opts, lev in zip(options, levers) for o in opts})
    for ref in refs:                                       # ref = moment per mm of lever; windows around ref x lever
        for window in (0.25, 0.2, 0.15, 0.1):
            pick = []
            for opts, lev in zip(options, levers):
                near = [o for o in opts if abs(o["disc_moment_full_range_nm"] / (ref * lev) - 1) <= window]
                if not near:
                    break
                pick.append(min(near, key=lambda o: o["squash_under_tendon_mm"]))
            else:
                cands.append((sum(o["squash_under_tendon_mm"] for o in pick), ref, pick))
    if not cands:
        return None
    inside = [c_ for c_ in cands if err(c_[2]) <= 0.25]
    best = min(inside, key=lambda c_: c_[0]) if inside else min(cands, key=lambda c_: err(c_[2]))
    squash, ref, pick = best
    per_mm = [o["disc_moment_full_range_nm"] / lev for o, lev in zip(pick, levers)]
    mean = sum(per_mm) / len(per_mm)
    stay = max(o["squeeze_to_stay_closed_n"] for o in pick)
    area = min(o["area_mm2"] for o in pick)
    return {"discs": [{"level": lv["level"], "hardness": o["hardness"], "half_depth_mm": o["a"], "footprint_scale": o["footprint_scale"],
                       "thickness_mm": o["t"], "pocket_each_side_mm": o["pocket_mm"], "faces": o["faces"],
                       "moment_at_full_range_nm": o["disc_moment_full_range_nm"], "edge_strain_governing": o["edge_strain_governing"],
                       "squeeze_to_stay_closed_n": o["squeeze_to_stay_closed_n"], "squash_under_tendon_mm": o["squash_under_tendon_mm"]}
                      for lv, o in zip(lvls, pick)],
            "s1_share_error_pct_bend": r(100 * max(abs(m / mean - 1) for m in per_mm), 0),
            "squash_mm": r(squash), "nod_deg_at_50mm": r(math.degrees(squash / DOC_LEVER)),
            "largest_squeeze_to_stay_closed_n": stay, "smallest_disc_area_mm2": area,
            "stress_on_smallest_disc_at_that_squeeze_mpa": r(stay / area, 1),
            "stress_on_smallest_disc_at_preload_mpa": r(n0 / area, 1),
            "tilt_stiffness_n_mm_per_rad": [o["disc_moment_full_range_nm"] * 1000 / sl.rad(lv["fe_half_deg"]) for lv, o in zip(lvls, pick)]}


def k1(base):
    a = sl.load_json(sl.DATA / "audit.json")
    a1, a2 = a["A1"], a["A2"]
    lvls = sl.levels("T9/10")
    tg = sl.targets()["elastomer"]["cast_pu"]
    # smallest preload at which every level has a disc that is closed at preload over its full range and inside its limits at the governing load
    found = None
    for n0 in range(1200, 12001, 200):
        ok_all = True
        for lv in lvls:
            th = sl.rad(lv["fe_half_deg"])
            ok = False
            for hard, mat in tg.items():
                for scale in (1.0, 0.8, 0.6, 0.4):
                    for pocket in (0.0, 3.0, 5.0):
                        a_, b_ = (min(lv["half_ant"], lv["half_post"]) - 1) * scale, (lv["width"] / 2 - 1) * scale
                        t = lv["t_mean"] + 2 * pocket
                        pad = sl.solid_pad(a_, b_, t, mat["e0_mpa"])
                        closed = n0 >= pad["k_fe"] * th / sl.kern_solid(a_)
                        edge = (n0 + a1["governing_tendon_n"]) / pad["k_axial"] / t + a_ * th / t
                        if closed and edge <= mat["dyn_016hz"] and n0 / pad["k_axial"] / t <= mat["static"]:
                            ok = True
            ok_all &= ok
        if ok_all:
            found = n0
            break
    matched = k1_share_matched(lvls)
    k_disc = [a1["feasible_by_level"][lv["level"]]["least_squash"]["disc_moment_full_range_nm"] * 1000 / sl.rad(lv["fe_half_deg"]) for lv in lvls]
    dummy = [{"r_flex": 1.0, "r_ext": 1.0} for _ in lvls]
    front = [lv["rim_ap"] + FRONT_BOSS for lv in lvls]
    gov = next(p for label, _, p in fe_cases(lvls) if label.startswith("governing"))
    schemes, _ = lever_schemes(lvls, gov)
    shape = {name: shape_summary(shape_cases(lvls, lev, front, dummy, k_const=k_disc)) for name, lev in schemes.items()}
    shape_matched = None
    if matched:
        shape_matched = {"uniform 50 (doc)": shape_summary(shape_cases(lvls, schemes["uniform 50 (doc)"], front, dummy,
                                                                        k_const=matched.pop("tilt_stiffness_n_mm_per_rad")))}
        tapered = k1_share_matched(lvls, levers=schemes[base["scheme"]])
        if tapered:
            shape_matched[base["scheme"]] = shape_summary(shape_cases(lvls, schemes[base["scheme"]], front, dummy,
                                                                      k_const=tapered.pop("tilt_stiffness_n_mm_per_rad")))
            matched["with_the_tapered_levers"] = {k: tapered[k] for k in ("s1_share_error_pct_bend", "squash_mm", "largest_squeeze_to_stay_closed_n")}
    tgp = sl.targets()["print"]
    mean_lever = sum(schemes[base["scheme"]]) / len(lvls)
    full = [a1["feasible_by_level"][lv["level"]]["least_squash"]["disc_moment_full_range_nm"] for lv in lvls]
    mean = sum(full) / len(full)
    return {"least_squash_set": {"s1_share_error_pct_bend": r(100 * max(abs(m / mean - 1) for m in full), 0), "disc_moment_at_full_range_nm": full},
            "share_matched_set": matched, "share_matched_shape_under_load": shape_matched,
            "nod_deg_at_the_k2b_mean_lever": r(math.degrees(a1["squash_total_of_feasible_levels_mm"] / mean_lever), 2), "k2b_mean_lever_mm": r(mean_lever, 1),
            "petg_sustained_allow_mpa": r(tgp["sustained_fraction"] * tgp["petg"]["uts_z_mpa"], 1),
            "pa12_cf10_sustained_allow_mpa": r(tgp["sustained_fraction"] * tgp["pa12_cf10"]["uts_z_mpa"], 1),
            "s9_shape_under_load_by_lever_scheme": shape, "disc_tilt_stiffness_nm_per_deg": [r(k / 1000 * math.pi / 180, 2) for k in k_disc],
            "s2_closed_at_governing": f"{a1['levels_with_a_feasible_disc']} of {a1['levels']} levels have a disc that is closed at the governing load and inside the low-cycle strain limit",
            "preload_to_stay_closed_by_level_n": {k: v["least_squash"]["squeeze_to_stay_closed_n"] for k, v in a1["feasible_by_level"].items() if v["least_squash"]},
            "smallest_preload_closed_at_all_angles_n": found,
            "s8_squash_mm": a1["squash_total_of_feasible_levels_mm"], "s8_nod_deg_squash_only": a1["nod_from_that_squash_deg"],
            "s9_residual_over_capacity": a2["residual_over_capacity"], "s9_largest_residual_nm": a2["largest_residual_nm"],
            "s10_tension_lost_pct": r(100 * a2["friction"]["tension_lost_bend_and_twist"], 1),
            "twist": a["E1"], "s5_parts": base["score"]["s5_parts"] - base["parts"]["crowns"] - base["parts"]["plates"] + len(lvls),
            "s5_distinct": base["score"]["s5_distinct"] - base["distinct"]["crown shapes"] - base["distinct"]["plate"] + len(lvls),
            "s5_note": "same cables, stops and twist shaft as K2b, with one disc per level in place of a crown and a plate"}


def k2a_and_k3():
    """Ball in a cup: friction at the ball against what a ring (K2a) or a spring pair (K3) gives."""
    lv = next(x for x in sl.levels("T9/10") if x["level"] == "L4/5")
    mu = sl.targets()["friction"]["design_pivot_mu"]
    ball_r = 10.0
    th = sl.rad(lv["fe_half_deg"])
    a, b, w = 12.0, 16.0, 6.0
    x = (a + w / 2) * th
    t = 2.1 * x / 0.25
    ring = sl.ring_pad(a, b, w, t, sl.targets()["elastomer"]["cast_pu"]["60A"]["e0_mpa"])
    m_ring = ring["k_fe"] * th / 1000
    f_ring = ring["k_axial"] * 1.1 * x
    fr0, frg = mu * N0 * ball_r / 1000, mu * (N0 + 2854.0) * ball_r / 1000
    spring_rate, lever = 30.0, 30.0                              # N/mm per spring, mm lever: a small coil spring pair per level and axis [design]
    m_spring = 2 * spring_rate * lever ** 2 * th / 1000
    return {"level": "L4/5", "ring_thickness_mm": r(t, 1), "ring_moment_full_range_nm": r(m_ring), "ring_preload_force_n": r(f_ring, 0),
            "ball_friction_moment_preload_nm": r(fr0), "ball_friction_moment_governing_nm": r(frg),
            "friction_over_ring_preload": r(fr0 / m_ring), "friction_over_ring_governing": r(frg / m_ring),
            "k3_spring_pair_moment_nm": r(m_spring), "k3_friction_over_spring_governing": r(frg / m_spring),
            "k3_extra_parts": 9 * 4 * 2, "k3_note": "four springs and four seats per level (two axes, both directions)"}


def patterns(base):
    """Ticket B1: Joe's three example cable patterns and the one this package uses, on the numbers that separate them."""
    lv = base["levels"]
    t = base["tendons_n"]
    n0 = N0
    mbl = sl.cable_mbl("steel_7x19", 4.0)
    back = [x["back_lever_mm"] for x in lv]
    side = [x["side_lever_mm"] for x in lv]
    front = [x["front_lever_mm"] for x in lv]
    half_depth = min(x["front_lever_mm"] - FRONT_BOSS for x in lv)            # a cable inside the disc outline can sit this far from the centre at most
    gov_bottom = t["back_total"] * back[-1] / 1000                           # N m the back tendon holds at the bottom level
    travel = base["capstan_travel_mm"]
    sp = base["spring"]

    def twist_k(cables):                                                      # N m per rad at one level with a 12 mm free length; (tension, radius)
        return sum(tn * rad ** 2 for tn, rad in cables) / GAP_TENDON / 1000

    r_side, r_back, r_front = side[0], back[0], front[0]
    rows = [
        {"pattern": "4: front, back, one each side", "tubes_per_vertebra": 4, "cables": 4,
         "back_tendon_safety_factor": r(mbl / t["back_total"], 1), "back_cable_needed_mm_for_factor_5": r(4.0 * math.sqrt(5 * t["back_total"] / mbl), 1),
         "preload_source": "the drives pull front against back and left against right, all the time",
         "drive_holding_force_at_rest_n": r(n0 / 2, 0),
         "if_springs_in_series_spring_travel_mm": {"back": travel["back"], "front": travel["front"], "side": travel["side"]},
         "twist_stiffness_at_preload_nm_per_rad": r(twist_k([(n0 / 4, r_back), (n0 / 4, r_front), (n0 / 4, r_side), (n0 / 4, r_side)]), 0),
         "verdict": "one back cable is too weak at 4 mm, and the preload loads the drives"},
        {"pattern": "2 on each side", "tubes_per_vertebra": 4, "cables": 4,
         "largest_bend_lever_mm": r(half_depth, 1), "tension_to_hold_the_governing_bend_n": r(gov_bottom * 1000 / half_depth, 0),
         "preload_source": "springs; the four cables can only be springs",
         "twist_stiffness_at_preload_nm_per_rad": r(twist_k([(n0 / 4, r_side)] * 4), 0),
         "verdict": "cannot bend the column forward: the cables sit within the disc depth, so they are spring cables only and tendons must be added"},
        {"pattern": "6: two front, two back, one each side", "tubes_per_vertebra": 6, "cables": 6,
         "back_tendon_safety_factor": r(2 * mbl / t["back_total"], 1), "front_tendon_safety_factor": r(2 * mbl / t["front_total"], 1),
         "side_tendon_safety_factor": r(mbl / t["side_each"], 1),
         "preload_source": "the drives pull front against back and left against right, all the time",
         "drive_holding_force_at_rest_n": r(n0 / 2, 0),
         "twist_stiffness_at_preload_nm_per_rad": r(twist_k([(n0 / 6, r_back)] * 2 + [(n0 / 6, r_front)] * 2 + [(n0 / 6, r_side)] * 2), 0),
         "verdict": "strong enough, but the preload still loads the drives and is lost when they relax"},
        {"pattern": "6 tendons plus one spring cable looped up one side and down the other (this package)", "tubes_per_vertebra": 8, "cables": 7,
         "back_tendon_safety_factor": r(2 * mbl / t["back_total"], 1), "front_tendon_safety_factor": r(2 * mbl / t["front_total"], 1),
         "side_tendon_safety_factor": r(mbl / t["side_each"], 1),
         "preload_source": "one spring and one screw; the drives carry nothing at rest", "drive_holding_force_at_rest_n": 0,
         "spring_travel_full_flexion_mm": sp["common_travel_full_flexion_mm"],
         "twist_stiffness_at_preload_nm_per_rad": r(twist_k([(n0 / 2, r_side)] * 2), 0),
         "verdict": "used: two more tubes per vertebra buy a preload that does not depend on the drives"},
    ]
    series = {"spring_rate_n_per_mm": sp["spring_rate_n_per_mm_max"], "extra_pay_out_at_governing_mm": r(t["back_total"] / 2 / sp["spring_rate_n_per_mm_max"], 0),
              "trunk_sag_deg": r(math.degrees(min(1.5, t["back_total"] / 2 / sp["spring_rate_n_per_mm_max"] / (sum(back) / len(back)))), 0),
              "note": "a tendon with a preload spring in series pays out force / rate when loaded; capped at 86 deg, it is simply slack"}
    return {"rows": rows, "spring_in_series_with_a_tendon": series}


def tables(base):
    groups = [
        ("Motion and crowns (deg, mm)", [("level", "Level"), ("flex_deg", "Flex"), ("ext_deg", "Ext"), ("lb_deg", "Side"), ("twist_deg", "Twist"),
            ("crown_r_flex_mm", "Crown R, front half"), ("crown_r_ext_mm", "Crown R, back half"), ("crown_r_side_mm", "Crown R, side"),
            ("roll_flex_mm", "Roll fwd"), ("roll_ext_mm", "Roll back"), ("roll_side_mm", "Roll side"), ("crown_height_change_flex_mm", "Crown drop at full roll")]),
        ("Cables (mm)", [("level", "Level"), ("back_lever_mm", "Back tendon lever"), ("back_lever_room_mm", "Room behind the lamina"),
            ("front_lever_mm", "Front tendon lever"), ("side_lever_mm", "Side tendon lever"), ("spring_cable_behind_centre_mm", "Spring cable behind centre"),
            ("free_cable_mm", "Free cable at the level"), ("kink_deg", "Kink at full range"), ("flare_length_mm", "Flare length"), ("flare_depth_mm", "Flare depth")]),
        ("Stiffness and contact", [("level", "Level"), ("stiffness_flex_nm_per_deg_preload", "Bend stiffness at preload, N m/deg"),
            ("stiffness_flex_nm_per_deg_governing", "at the governing load"), ("rolling_capacity_flex_nm_preload", "Moment to full roll at preload, N m"),
            ("cable_twist_stiffness_nm_per_deg", "Twist stiffness from cables, N m/deg"), ("torque_to_reach_twist_range_nm", "Torque to the twist stop, N m"),
            ("contact_peak_mpa_preload", "Contact MPa at preload"), ("contact_peak_mpa_peak", "Contact MPa at peak")]),
        ("Stops: gaps and resolution (mm)", [("level", "Level"), ("flex_stop_strap_slack_mm", "Flexion strap slack"), ("flex_stop_rim_gap_mm", "(front rim gap instead)"),
            ("ext_stop_spinous_gap_mm", "Extension gap at the spinous"), ("spinous_gap_in_fit_mm", "Spinous gap in the fit"),
            ("side_stop_strap_slack_mm", "Side strap slack"), ("side_stop_rim_gap_mm", "(side rim gap instead)"), ("twist_stop_facet_gap_mm", "Twist gap at the facet"),
            ("deg_per_0p1mm_strap", "deg per 0.1 mm, strap"), ("deg_per_0p1mm_rim", "deg per 0.1 mm, rim")]),
        ("Stops: loads", [("level", "Level"), ("flex_stop_moment_nm", "Largest flexion stop moment, N m"), ("flex_stop_strap_force_n", "Strap force, N"),
            ("flex_stop_rim_force_n", "(front rim force instead, N)"), ("ext_stop_moment_nm", "Largest extension stop moment, N m"),
            ("ext_stop_spinous_force_n", "Spinous contact force, N")]),
    ]
    out = []
    for title, cs in groups:
        out.append(f"### {title}\n")
        out.append("| " + " | ".join(h for _, h in cs) + " |")
        out.append("|" + "---|" * len(cs))
        for row in base["levels"]:
            out.append("| " + " | ".join(str(row[k]) for k, _ in cs) + " |")
        out.append("")
    out.append("### Shape under load, forward and back (one row per case)\n")
    out.append("| Case | Pose, share of range | Working tendon, N | Largest level error, deg | At | Levels on a stop | Largest stop moment, N m | Junction, deg (target) | Lumbar, deg |")
    out.append("|" + "---|" * 9)
    for x in base["shape_rows"]:
        out.append(f"| {x['case']} | {x['pose_fraction']} | {x['tension_n']} | {x['largest_deviation_deg']} | {x['at']} | {x['levels_on_stops']} | "
                   f"{x['largest_stop_moment_nm']} | {x['junction_sum_deg']} ({x['target_junction_deg']}) | {x['lumbar_sum_deg']} |")
    out.append("")
    out.append("### Tendon lever layouts compared\n")
    out.append("| Layout | Worst level error, deg | In case | At | Worst junction error, deg | Mid-range cases with a level on a stop | Largest stop moment, N m |")
    out.append("|" + "---|" * 7)
    for name, s in base["score"]["s9_by_lever_scheme"].items():
        out.append(f"| {name} | {s['worst_level_deviation_deg']} | {s['in_case']} | {s['at']} | {s['worst_junction_deviation_deg']} | "
                   f"{s['cases_with_a_level_on_a_stop']} of {s['cases']} | {s['largest_stop_moment_nm']} |")
    out.append("")
    return "\n".join(out)


def main():
    base = k2b()
    keep = ("scheme", "travel_over_lever", "score", "tendons_n", "totals_deg", "column_length_mm", "capstan_travel_mm", "pulley", "twist")
    out = {"schema": "dg-005-candidates/1", "design_constants": {"preload_n": N0, "travel_mm": TRAVEL, "insert_mm": INSERT, "flange_mm": FLANGE,
           "front_boss_mm": FRONT_BOSS, "side_boss_mm": SIDE_BOSS, "tip_cover_mm": TIP_COVER, "pedicle_min_mm": PEDICLE_MIN, "back_ml_mm": BACK_ML,
           "gap_mm": GAP_TENDON, "gap_min_mm": GAP_MIN, "back_cable": list(BACK_CABLE), "liner_mu": MU},
           "K1": k1(base), "K2a_K3": k2a_and_k3(), "K2b": base, "patterns": patterns(base),
           "K2b_first_level": {f: {k: v for k, v in k2b(first=f, scheme=base["scheme"]).items() if k in keep} for f in ("T8/9", "T7/8")},
           "K2b_sensitivity": {"preload_600": {k: v for k, v in k2b(n0=600.0, scheme=base["scheme"]).items() if k in keep},
                               "preload_2400": {k: v for k, v in k2b(n0=2400.0, scheme=base["scheme"]).items() if k in keep},
                               "pedicle_levers": {k: v for k, v in k2b(scheme="tapered, through the pedicles").items() if k in keep}}}
    (sl.DATA / "candidates.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    (sl.DATA / "tables.md").write_text(tables(base) + "\n", encoding="utf-8")
    sc = base["score"]
    print("K1 matched", json.dumps(out["K1"]["share_matched_set"])); print("K1 matched shape", out["K1"]["share_matched_shape_under_load"])
    print("K1 nod at k2b lever", out["K1"]["nod_deg_at_the_k2b_mean_lever"], out["K1"]["k2b_mean_lever_mm"], "contact", base["contact"])
    print("pulley", base["pulley"]); print("spring", base["spring"]); print("twist", base["twist"])
    for p in out["patterns"]["rows"]: print(p)
    print(out["patterns"]["spring_in_series_with_a_tendon"])
    print("K2b scheme", base["scheme"], base["travel_over_lever"], "tendons", base["tendons_n"])
    print("totals", base["totals_deg"], "travel", base["capstan_travel_mm"], "shear", base["shear"])
    for k in ("s1_share_error_pct", "s5_parts", "s5_distinct", "s6_mass_kg", "s8_nod_deg", "s9_shape_under_load", "s10_tension_lost_pct", "s11_printed_stress"):
        print(k, sc[k])
    for f, v in {**out["K2b_first_level"], **out["K2b_sensitivity"]}.items():
        print(f, v["scheme"], v["totals_deg"], v["score"]["s5_parts"], v["score"]["s9_shape_under_load"], v["score"]["s8_nod_deg"])


if __name__ == "__main__":
    main()
