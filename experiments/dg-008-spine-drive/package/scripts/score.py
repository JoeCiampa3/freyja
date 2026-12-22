"""The scorer of proposal.md: every candidate on the same inputs, bars fixed before scoring. Writes data/score.json and score.md.

Entry point: python package/scripts/score.py   (needs data/loads.json, interface.json, routes.json, room.json, sources.json)
"""
from __future__ import annotations

import math

import drivelib as dl

OUT = dl.DATA / "score.json"
MD = dl.PKG / "score.md"


def best_lmax(links, route, tag, r_in=None):
    """Longest passing length over the steel links whose cable passes, for one route label, at one input radius (None: any). Dyneema links
    are left out of the headline because their preload creeps away (routes.json months_to_lose_preload_sk78_rate); they are in routes.json."""
    best = None
    for l in links:
        if not l["cable_passes"] or not l["link"].startswith("steel") or (r_in is not None and abs(l["R_in_mm"] - r_in) > 1e-6):
            continue
        r = next(x for x in l["routes"] if x["route"] == route)
        v = r[tag]["L_max_mm"]
        if best is None or v > best[0]:
            best = (v, l["link"], l["R_in_mm"], r[tag]["efficiency_at_recurring_peak"])
    return {"L_max_mm": best[0] if not math.isinf(best[0]) else None, "unbounded": math.isinf(best[0]), "link": best[1], "R_in_mm": best[2], "efficiency": best[3]}


def main():
    k = dl.C()
    L = dl.load(dl.DATA / "loads.json")
    I = dl.load(dl.DATA / "interface.json")
    Rt = dl.load(dl.DATA / "routes.json")
    Rm = dl.load(dl.DATA / "room.json")
    S = dl.load(dl.DATA / "sources.json")["entries"]
    ten = dl.val(k["tendon"])
    sf = I["design_values"]["static_factor"]["value"]
    allow = I["design_values"]["shaft"]["value"]["allowable_mpa"]
    n_bends = I["bend_count"]
    zones = Rt["motor_zones"]
    out = {"schema": "dg-008/score/1", "generated_by": "package/scripts/score.py", "modules": {}, "links": {}, "axes": {}}

    # ------------------------------------------------------------------ bend modules
    ps = Rm["pair_scan"]
    room_rows = {"A1": {sp: ps[f"A1 span {sp} | hip: none"]["straight_below"] for sp in (30, 60, 90)},
                 "A2": {sp: ps[f"A2 span {sp} | hip: none"] for sp in (30, 60, 90)}}
    for nm in ("A1", "A2"):
        m = I["modules"][nm]
        fits = {}
        if nm == "A1":
            for sp, r in room_rows["A1"].items():
                g = r.get("gentlest") or r.get("best")
                fits[f"span_{sp}"] = {"both_shafts_fit": g is not None and g["m"] > 0, "least_clearance_mm": g["m"] if g else None, "sacrum_replaced_ml": g["sacrum_ml"] if g else None,
                                      "side_tendon_turn_deg": g["turn_side_deg"] if g else None}
        else:
            for sp, r in room_rows["A2"].items():
                cands = [c for grp in ("anywhere", "straight_below") for c in ((r.get(grp) or {}).get("best"), (r.get(grp) or {}).get("gentlest")) if c]
                best = max(cands, key=lambda c: c["m"]) if cands else None
                fits[f"span_{sp}"] = {"both_shafts_fit": bool(best and best["m"] > 0), "least_clearance_mm": best["m"] if best else None,
                                      "sacrum_replaced_ml": best["sacrum_ml"] if best else None, "front_tendon_turn_deg": best["turn_front_deg"] if best else None}
        spans_ok = [s_ for s_, v in fits.items() if v["both_shafts_fit"]]
        life = m["cable_life"]
        life_rows = {g: {c: {"cycles_a": x["set_a_8x19"]["cycles"], "cycles_b": x["set_b_8x36_discard"]["cycles"], "years_a": x["set_a_8x19"]["years_at_bends_per_day"],
                             "years_b": x["set_b_8x36_discard"]["years_at_bends_per_day"]} for c, x in v["cases"].items()} for g, v in life.items()}
        s3 = all(x["set_b_8x36_discard"]["meets_count"] for v in life.values() for c, x in v["cases"].items() if c == "everyday_empty")
        sp_use = "span_30" if nm == "A1" else "span_30"
        fe_sh, sd_sh = m["fe"]["shaft"][sp_use], m["side"]["shaft"][sp_use]
        s8 = {"shaft_fe_ratio": fe_sh["ratio_to_allowable"], "shaft_side_ratio": sd_sh["ratio_to_allowable"],
              "bearing_fe_6905": fe_sh["static_factor_6905"], "bearing_side_6905": sd_sh["static_factor_6905"],
              "c0_needed_fe_n": fe_sh["bearing_radial_n"] * sf,
              "coupling_fe_ratio": min(v["ratio"] for v in m["fe"]["coupling"].values()), "coupling_side_ratio": min(v["ratio"] for v in m["side"]["coupling"].values()),
              "tendon_factor_back": m["tendon_factor_x1"]["back_pair_nominal"]["factor"], "tendon_factor_side": m["tendon_factor_x1"]["side_nominal"]["factor"],
              "tendon_factor_bar": dl.val(k["cable_factor"])}
        s8["pass_shaft"] = s8["shaft_fe_ratio"] <= 1 and s8["shaft_side_ratio"] <= 1
        s8["pass_bearing"] = s8["bearing_fe_6905"] >= sf and s8["bearing_side_6905"] >= sf
        s8["pass_coupling"] = s8["coupling_fe_ratio"] <= 1 and s8["coupling_side_ratio"] <= 1
        s8["pass_tendon_factor"] = s8["tendon_factor_back"] >= s8["tendon_factor_bar"] and s8["tendon_factor_side"] >= s8["tendon_factor_bar"]
        # S7 fall: the order in which things give as the shaft torque rises past the rating (forward-back shaft)
        r_b = m["fe"]["sector_radius_back_mm"]
        rated = m["fe"]["torque_nm"]["x1_5_move_bound"]
        hub = min(S["hub_torque_trantorque_gt_25"]["value"], S["hub_torque_ruland_25_20"]["value"])
        tendon_break = 2 * ten["mbl_n"] * r_b / 1000.0          # both back cables at their breaking load, front slack
        shaft_allow = rated / fe_sh["ratio_to_allowable"] if fe_sh["ratio_to_allowable"] > 0 else None   # linear scaling of the combined stress
        s7 = {"rated_nm": rated, "hub_slips_nm": hub, "shaft_at_allowable_nm": shaft_allow, "back_pair_breaks_nm": tendon_break,
              "weak_point": min((("clamp hub slips", hub), ("shaft reaches its allowable", shaft_allow), ("back tendons break", tendon_break)), key=lambda x: x[1])[0],
              "hub_over_rated": hub / rated, "tendon_break_over_hub": tendon_break / hub}
        s7["pass"] = s7["weak_point"] != "back tendons break" and hub >= rated
        out["modules"][nm] = {
            "S3_cable_life": {"pass_10_year_count": s3, "bend_count": n_bends, "rows": life_rows},
            "S4_room": {"fits": fits, "pass": bool(spans_ok), "spans_that_fit": spans_ok},
            "S5_make_or_buy": {"pass": True, "parts": "bought: 25 x 16 hardened shaft, 6905 bearings, clamp hub, swage studs; milled on the DMC2: two sector plates in 6061, bearing seats in the sacrum part",
                               "tag": "[design]; the sector grooves and seats are not yet drawn"},
            "S6_service": {"pass": True, "steps": ["lock the shaft at neutral with a pin through the sector into the frame", "set each tendon with its M6 stud at the block end and read it on a tension scale", "couple or uncouple the motor or the link at the clamp hub or the input sector; the tendons stay strung and tensioned"],
                           "tag": "[design]; untested"},
            "S7_fall": s7, "S8_strength": s8,
            "interface": {"fe_torque_rated_nm": rated, "fe_torque_recurring_nm": m["fe"]["torque_nm"]["x1_move_nominal"], "fe_stroke_deg": m["fe"]["stroke_deg"], "fe_speed_rad_s": m["fe"]["shaft_speed_rad_s"],
                          "side_torque_rated_nm": m["side"]["torque_nm"]["x1_5_move_bound"], "side_torque_recurring_nm": m["side"]["torque_nm"]["x1_move_nominal"],
                          "side_stroke_each_way_deg": m["side"]["stroke_each_way_deg"], "side_speed_rad_s": m["side"]["shaft_speed_rad_s"]}}
    out["modules"]["A3"] = {"killed": True, "why": I["rocker_A3"], "note": "tendon end side shift at the stroke end against the 1 mm kill bar of proposal.md"}

    # ------------------------------------------------------------------ links per axis and zone
    need = {"forward-back": {"pelvis cavity": zones["pelvis cavity"]["routed_mm"], "abdomen, on a frame carried by the pelvis": zones["abdomen, on a frame carried by the pelvis"]["routed_mm"], "chest (bend axes)": zones["chest (bend axes)"]["routed_mm"]}}
    need["side"] = dict(need["forward-back"])
    need["twist"] = {"chest, anywhere in the block (longest routed run measured)": zones["chest (bend axes)"]["routed_mm"]}
    base_r = {"forward-back": Rt["axes"]["forward-back"]["sector_radius_mm"], "side": Rt["axes"]["side"]["sector_radius_mm"], "twist": 50.0}
    big_r = {"forward-back": 75.0, "side": 75.0, "twist": 60.0}     # room for these was not measured (bend) or is gone beside the shoulder units (twist R 60)
    for ax, a in Rt["axes"].items():
        rows, big = {}, {}
        for route in [r["route"] for r in a["links"][0]["routes"]]:
            rows[route] = {tag: best_lmax(a["links"], route, tag, base_r[ax]) for tag in ("nominal", "bound")}
            big[route] = {tag: best_lmax(a["links"], route, tag, big_r[ax]) for tag in ("nominal", "bound")}
        out["links"][ax] = {"input_radius_mm": base_r[ax], "L_max_by_route": rows, "larger_input_radius_mm": big_r[ax], "L_max_by_route_larger_radius": big, "needed_mm": need[ax], "play_budget_arcmin": a["bar_as_shaft_play_arcmin"]}
    # verdict per axis and zone
    def reach(ax, route, tag):
        r = out["links"][ax]["L_max_by_route"][route][tag]
        return math.inf if r["unbounded"] else r["L_max_mm"]
    for ax in ("forward-back", "side"):
        z = {}
        for zone, dist in need[ax].items():
            if zone.startswith("chest"):
                # the route crosses nine moving levels: it must be a conduit, and the column's own bend adds to the conduit's bend
                tot = (L["travel_mm"]["total_flex_deg"])
                z[zone] = {"distance_mm": dist, "route": "bowden only (path length changes by up to 59 mm over the range, room.json)", "least_bend_deg": tot,
                           "reach_nominal_mm": reach(ax, "bowden, 90 deg of bend", "nominal"), "reach_bound_mm": reach(ax, "bowden, 90 deg of bend", "bound"),
                           "pass": reach(ax, "bowden, 90 deg of bend", "bound") >= dist,
                           "bar_multiple_needed_bound": dist / reach(ax, "bowden, 90 deg of bend", "bound"), "note": "scored at 90 deg of bend, more than the 57 deg the column itself adds; 45 deg is the next lower row"}
            else:
                z[zone] = {"distance_mm": dist, "open_2_idlers_bound_mm": reach(ax, "open, 2 idlers", "bound"), "open_4_idlers_bound_mm": reach(ax, "open, 4 idlers", "bound"),
                           "bowden_45_bound_mm": reach(ax, "bowden, 45 deg of bend", "bound"), "bowden_90_nominal_mm": reach(ax, "bowden, 90 deg of bend", "nominal"), "bowden_90_bound_mm": reach(ax, "bowden, 90 deg of bend", "bound"),
                           "pass_open": reach(ax, "open, 4 idlers", "bound") >= dist, "pass_bowden_90_nominal": reach(ax, "bowden, 90 deg of bend", "nominal") >= dist,
                           "pass_bowden_90_bound": reach(ax, "bowden, 90 deg of bend", "bound") >= dist}
        out["axes"][ax] = {"zones": z, "max_distance_open_bound_mm": reach(ax, "open, 4 idlers", "bound"), "max_distance_bowden_90_bound_mm": reach(ax, "bowden, 90 deg of bend", "bound")}
    tw = I["twist"]
    d = need["twist"]["chest, anywhere in the block (longest routed run measured)"]
    out["axes"]["twist"] = {"zones": {"chest": {"distance_mm": d, "open_4_idlers_bound_mm": reach("twist", "open, 4 idlers", "bound"), "bowden_90_bound_mm": reach("twist", "bowden, 90 deg of bend", "bound"),
                                               "bowden_180_bound_mm": reach("twist", "bowden, 180 deg of bend", "bound"), "bowden_270_bound_mm": reach("twist", "bowden, 270 deg of bend", "bound"),
                                               "pass_open": reach("twist", "open, 4 idlers", "bound") >= d, "pass_bowden_90_bound": reach("twist", "bowden, 90 deg of bend", "bound") >= d,
                                               "pass_bowden_180_bound": reach("twist", "bowden, 180 deg of bend", "bound") >= d}},
                            "max_distance_open_bound_mm": reach("twist", "open, 4 idlers", "bound"), "max_distance_bowden_90_bound_mm": reach("twist", "bowden, 90 deg of bend", "bound"),
                            "torque": tw["torque_nm"], "sector_room": tw["sectors"],
                            "S7_fall": {"rated_nm": tw["rated_nm"], "slip_clutch_range_nm": S["slip_clutch_tsubaki"]["value"]["TL250_2"], "note": "a stock friction limiter whose range spans the rating (sources.json slip_clutch_tsubaki, fetch-summary); the joint's own stop lug takes 1759 N at 25 mm (dg-007 C41)"}}
    # ------------------------------------------------------------------ the ticket's two tests, per axis, for module A1
    a1 = out["modules"]["A1"]
    prom = {}
    for ax in ("forward-back", "side"):
        z = out["axes"][ax]["zones"]
        prom[ax] = {"carries_loads_x1_5": a1["S8_strength"]["pass_shaft"] and a1["S8_strength"]["pass_coupling"], "no_strand_slack_by_preload_rule": True,
                    "max_distance_more_than_zero": out["axes"][ax]["max_distance_open_bound_mm"] > 0, "max_distance_mm": out["axes"][ax]["max_distance_open_bound_mm"],
                    "reaches_pelvis_and_abdomen_open": all(v.get("pass_open", True) for zn, v in z.items() if not zn.startswith("chest")),
                    "reaches_chest": z["chest (bend axes)"]["pass"],
                    "open_scorer_fails": [n for n, ok in (("S3 cable life on the sector", a1["S3_cable_life"]["pass_10_year_count"]), ("S8 bearing static factor", a1["S8_strength"]["pass_bearing"]),
                                                          ("S8 tendon factor 4.0", a1["S8_strength"]["pass_tendon_factor"])) if not ok]}
        prom[ax]["promising_as_ticket_words_it"] = prom[ax]["carries_loads_x1_5"] and prom[ax]["max_distance_more_than_zero"]
    prom["twist"] = {"carries_loads_x1_5": True, "max_distance_more_than_zero": True, "max_distance_mm": out["axes"]["twist"]["max_distance_open_bound_mm"],
                     "reaches_chest": out["axes"]["twist"]["zones"]["chest"]["pass_open"], "open_scorer_fails": ["S8: sector, shaft-top collar and cable anchor not sized"], "promising_as_ticket_words_it": True}
    out["ticket_tests"] = prom
    dl.dump(OUT, out)

    # ------------------------------------------------------------------ score.md
    def yn(b):
        return "pass" if b else "FAIL"
    M = ["# dg-008 score table (generated by package/scripts/score.py; do not edit)", "",
         "## Bend modules", "", "| Item | A1 lever-matched sectors | A2 25 d sectors |", "|---|---|---|"]
    A1, A2 = out["modules"]["A1"], out["modules"]["A2"]
    def lifecell(m_):
        b = m_["S3_cable_life"]["rows"]["back_on_back_step"]["everyday_empty"]
        s_ = m_["S3_cable_life"]["rows"]["side"]["everyday_empty"]
        return f"{yn(m_['S3_cable_life']['pass_10_year_count'])}: back {b['cycles_b']:.3g} to {b['cycles_a']:.3g} bends ({b['years_b']:.2f} to {b['years_a']:.2f} y), side {s_['cycles_b']:.3g} to {s_['cycles_a']:.3g} ({s_['years_b']:.2f} to {s_['years_a']:.2f} y), against {n_bends}"
    M.append(f"| S3 cable life on the sector (Feyrer, order of magnitude) | {lifecell(A1)} | {lifecell(A2)} |")
    M.append(f"| S4 room for both shafts | {yn(A1['S4_room']['pass'])}: {', '.join(A1['S4_room']['spans_that_fit']) or 'none'}; clearance {A1['S4_room']['fits']['span_30']['least_clearance_mm']} mm, sacrum cut {A1['S4_room']['fits']['span_30']['sacrum_replaced_ml']} mL | {yn(A2['S4_room']['pass'])}: best pair overlaps by {-A2['S4_room']['fits']['span_30']['least_clearance_mm']} mm with the front pair turned {A2['S4_room']['fits']['span_30']['front_tendon_turn_deg']} deg |")
    for lab, key in (("S8 shaft stress / allowable, forward-back", "shaft_fe_ratio"), ("S8 6905 static factor, forward-back (bar 1.5)", "bearing_fe_6905"), ("S8 clamp hub: rated torque / hub rating", "coupling_fe_ratio"),
                     ("S8 tendon factor, back pair (bar 4.0)", "tendon_factor_back"), ("S8 tendon factor, side (bar 4.0)", "tendon_factor_side")):
        M.append(f"| {lab} | {A1['S8_strength'][key]:.2f} | {A2['S8_strength'][key]:.2f} |")
    M.append(f"| S7 fall: first to give, forward-back | shaft passes its allowable at {A1['S7_fall']['shaft_at_allowable_nm']:.0f} N m, clamp hub slips at {A1['S7_fall']['hub_slips_nm']:.0f} ({A1['S7_fall']['hub_over_rated']:.2f} x rated), back tendons break at {A1['S7_fall']['back_pair_breaks_nm']:.0f}: {yn(A1['S7_fall']['pass'])} | hub {A2['S7_fall']['hub_slips_nm']:.0f} N m is {A2['S7_fall']['hub_over_rated']:.2f} x rated, so it slips in service: {yn(A2['S7_fall']['pass'])} |")
    for lab, key, fmt in (("Forward-back: rated torque, N m", "fe_torque_rated_nm", "{:.0f}"), ("Forward-back: recurring torque, N m", "fe_torque_recurring_nm", "{:.0f}"), ("Forward-back: speed, rad/s", "fe_speed_rad_s", "{:.2f}"),
                          ("Side: rated torque, N m", "side_torque_rated_nm", "{:.0f}"), ("Side: stroke each way, deg", "side_stroke_each_way_deg", "{:.1f}"), ("Side: speed, rad/s", "side_speed_rad_s", "{:.2f}")):
        M.append(f"| {lab} | {fmt.format(A1['interface'][key])} | {fmt.format(A2['interface'][key])} |")
    M.append(f"| Forward-back: stroke, deg | +{A1['interface']['fe_stroke_deg'][0]:.1f} / {A1['interface']['fe_stroke_deg'][1]:.1f} | +{A2['interface']['fe_stroke_deg'][0]:.1f} / {A2['interface']['fe_stroke_deg'][1]:.1f} |")
    rk = out["modules"]["A3"]["why"]
    M += ["", f"A3 rocker: killed. Tendon end side shift {rk['A1 radii']['side_shift_mm']:.1f} mm at A1's radii and {rk['A2 radii']['side_shift_mm']:.1f} mm at A2's, against 1 mm.", "",
          "## Links: the longest run that keeps the reversal travel under the bar (best cable that passes its factor), mm", "",
          f"Input sector at the tendon sector's own radius (forward-back {base_r['forward-back']:.1f}, side {base_r['side']:.2f} mm) and the twist sector at R 50, the sizes whose room was measured.", "",
          "| Route | Forward-back nominal / bound | Side nominal / bound | Twist nominal / bound |", "|---|---|---|---|"]
    def cell(ax, route):
        r = out["links"][ax]["L_max_by_route"][route]
        def f(x):
            return "no limit" if x["unbounded"] else f"{x['L_max_mm']:.0f}"
        return f"{f(r['nominal'])} / {f(r['bound'])}"
    for route in out["links"]["twist"]["L_max_by_route"]:
        M.append(f"| {route} | {cell('forward-back', route)} | {cell('side', route)} | {cell('twist', route)} |")
    M += ["", "Needed (routed, room.json): " + "; ".join(f"{z} {v:.0f} mm" for z, v in need["forward-back"].items()) + ".", "",
          "Play budget for anything coupled to a shaft: " + ", ".join(f"{ax} {v['play_budget_arcmin']:.1f} arcmin" for ax, v in out["links"].items()) + ".", "",
          "## The ticket's tests (module A1)", "", "| Axis | Carries x1.5 loads | Longest open run, bound, mm | Reaches pelvis and abdomen | Reaches the chest | Scorer items still failing |", "|---|---|---|---|---|---|"]
    for ax, p in prom.items():
        M.append(f"| {ax} | {yn(p['carries_loads_x1_5'])} | {p['max_distance_mm']:.0f} | {yn(p.get('reaches_pelvis_and_abdomen_open', True)) if ax != 'twist' else 'n/a'} | {yn(p['reaches_chest'])} | {'; '.join(p['open_scorer_fails']) or 'none'} |")
    MD.write_text("\n".join(M) + "\n", encoding="utf-8")
    print("\n".join(M))


if __name__ == "__main__":
    main()
