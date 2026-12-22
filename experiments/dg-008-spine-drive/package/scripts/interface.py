"""The axis shaft of each spine axis: sector radii, torque, stroke, speed, shaft and bearing loads, coupling, cable life on the sector,
and the rocker fallback. Writes data/interface.json.

Entry point: python package/scripts/interface.py   (needs data/loads.json, data/twist_loads.json, data/room.json, data/sources.json)

Modules (proposal.md): A1 sector radii equal to the L5/S1 levers; A2 the 25 d radii of round 2; A3 a rocker with pinned ends, scored on
tendon side shift only. Twist: a sector on the T8/9 joint's lower piece.
"""
from __future__ import annotations

import math

import drivelib as dl

OUT = dl.DATA / "interface.json"
DESIGN = {
    # [design] values of this run, each named where it is used
    "bends_per_day": {"value": 200, "source": "[design] record 0049 D2 borrows record 0019's 200 payload lifts a day as the count of bends"},
    "years": {"value": 10, "source": "[design] working life for the count; no record sets it"},
    "min_jerk_peak_factor": {"value": 1.875, "source": "minimum-jerk profile: peak speed = 1.875 x distance / duration (Flash and Hogan 1985, as record 0049 D1(c)); reproduces the record's 2.29 rad/s for 69.9 deg in 1 s"},
    "shaft": {"value": {"od_mm": 25.0, "bore_mm": 16.0, "allowable_mpa": 226.7},
              "source": "the twist joint's bought 25 x 16 hardened shaft (inputs/maker/shaft.md, Misumi SPJ25) reused for the bend axes [design]; allowable 226.7 MPa carried from dg-007 C41"},
    "bearing": {"value": {"name": "6905", "c0_n": 4550.0, "od_mm": 42.0, "w_mm": 9.0, "alt": {"name": "6805", "c0_n": 3150.0}},
                "source": "inputs/maker/bearings.md: NSK 6905 C0 4.55 kN, 6805 3.15 kN"},
    "static_factor": {"value": 1.5, "source": "[design] dg-007 C34's bar on x1.5 loads"},
    "input_sector_radius_mm": {"value": [45.0, 60.0, 75.0], "source": "[design] radii scanned for the link cable's sector on the axis shaft"},
    "twist_sector_radius_mm": {"value": [30.0, 40.0, 50.0, 60.0], "source": "room.json twist.rows: the radii measured on the lower piece, front"},
}


# Where the loads sit between the bearing centres, as room.py fitted them [design]: forward-back, bearings 69 mm apart (60 mm clear),
# tendon sectors at the middle, link sector 21 mm to one side; side, bearings 39 mm apart, tendon sector 13.5 mm from one and the link
# sector 13.5 mm from the other. tendon_share is the larger share of the tendons' pull on one bearing; link_share_same_bearing is the
# link's share on that same bearing.
LAYOUT = {"fe": {"tendon_share": 0.5, "link_share_same_bearing": (34.5 + 21.0) / 69.0},
          "side": {"tendon_share": 25.5 / 39.0, "link_share_same_bearing": 13.5 / 39.0}}


def feyrer(S, d, Dd, cset):
    """Bending cycles from Feyrer's formula with fd = fL = fC = 1 (sources.json; fetch-summary; outside its d >= 6 mm validity, so an
    order of magnitude). S N, d mm."""
    x = math.log10(S / (d * d))
    return 10 ** (cset["b0"] + (cset["b1"] + cset["b3"] * math.log10(Dd)) * x + cset["b2"] * math.log10(Dd))


def group_tension_per_cable(row, axis):
    """Loaded group's tension per cable in a loads.json solve row."""
    n = 1 if axis == "side" else 2
    return row["T_loaded_group_n"] / n


def main():
    k = dl.C()
    L = dl.load(dl.DATA / "loads.json")
    T = dl.load(dl.DATA / "twist_loads.json")
    R = dl.load(dl.DATA / "room.json")
    S = dl.load(dl.DATA / "sources.json")["entries"]
    col, lv, lead = dl.column()
    tr = L["travel_mm"]
    rho = dl.val(k["rho"])
    ten = dl.val(k["tendon"])
    sh = DESIGN["shaft"]["value"]
    brg = DESIGN["bearing"]["value"]
    sm = L["summary"]
    rows_by_name = {r["name"]: r for r in L["rows"]}
    everyday = {"fe_flexing": rows_by_name["move forward bend brisk hang from [0.0, 0.0, 0.0]"]["fe"]["x1"]["move_nominal"],
                "side": rows_by_name["move side bend brisk hang from [0.0, 0.0, 0.0]"]["side"]["x1"]["move_nominal"]}
    n_bends = DESIGN["bends_per_day"]["value"] * 365 * DESIGN["years"]["value"]
    fey = {"set_a_8x19": S["feyrer_set_a_warrington_8x19"]["value"], "set_b_8x36_discard": S["feyrer_set_b_ws_8x36_na10"]["value"]}
    pk = DESIGN["min_jerk_peak_factor"]["value"]
    spd = dl.val(k["speeds_rad_s"])

    # where the pelvis-carried motor zones lie as seen from each fitted shaft: the angle between the link's pull and the tendons' pull
    fr = R["s1_frame"]
    up = [-x for x in fr["down_normal"]]
    fwd = fr["forward"]
    g = R["pair_scan"]["A1 span 60 | hip: none"]["straight_below"]["gentlest"]
    def centre(shift, drop, along=0.0):
        return [fr["pivot_mm"][i] + (shift + along) * fwd[i] - drop * up[i] for i in range(3)]
    def angle(c, axis, pt):
        v = [pt[i] - c[i] for i in range(3)]
        d = sum(v[i] * axis[i] for i in range(3))
        v = [v[i] - d * axis[i] for i in range(3)]
        return math.degrees(math.acos(sum(v[i] * up[i] for i in range(3)) / math.sqrt(sum(x * x for x in v))))
    zpts = {"pelvis cavity": R["motor_zones"]["hip"]["none"]["pelvis cavity"]["point_mm"], "abdomen frame": R["motor_zones"]["hip"]["none"]["abdomen, in front of the column"]["point_mm"]}
    zone_angle = {"fe": {z: angle(centre(*g["fb"]), [0.0, 0.0, 1.0], pt) for z, pt in zpts.items()},
                  "side": {z: angle(centre(*g["side"], along=12.0), fwd, pt) for z, pt in zpts.items()}}

    def sector_module(name, r_b, r_s):
        r_f = rho * r_b
        fe, ex, sd = sm["fe_flexing"]["sizing"], sm["fe_extending"]["sizing"], sm["side"]["sizing"]
        out = {"name": name, "fe": {}, "side": {}}
        # ---- forward-back shaft
        tq = {f"{fac}_{m}": max(fe[fac][m]["F_n"], ex[fac][m]["F_n"]) * r_b / 1000.0 for fac in ("x1", "x1_5") for m in ("hold", "move_nominal", "move_bound")}
        tq_back = {f"{fac}_{m}": ex[fac][m]["F_n"] * r_b / 1000.0 for fac in ("x1", "x1_5") for m in ("move_nominal", "move_bound")}
        stroke = [tr["back_flex"] / r_b / dl.RAD, -tr["back_ext"] / r_b / dl.RAD]
        v_mj = pk * tr["back_flex"] / 1.0                     # mm/s: a brisk 1 s minimum-jerk forward bend over the column's whole forward travel
        v_t = max(v_mj, spd["fe"] * tr["back_flex"] / (tr["total_flex_deg"] * dl.RAD))   # record 0049 D3's peak joint speed, spread over the column's travel
        fz = fe["x1_5"]["move_bound"]     # the rating is at worst-case pivot friction, so the shaft and bearings are checked there too
        radial = fz["T_loaded_group_n"] + fz["T_other_group_n"]   # both pairs pull the shaft the same way (up)
        out["fe"] = {"sector_radius_back_mm": r_b, "sector_radius_front_mm": r_f, "D_over_d_back": 2 * r_b / ten["d_mm"], "D_over_d_front": 2 * r_f / ten["d_mm"],
                     "torque_nm": tq, "torque_back_bend_nm": tq_back, "stroke_deg": stroke, "tendon_speed_mm_s": v_t, "shaft_speed_rad_s": v_t / r_b,
                     "shaft_speed_min_jerk_rad_s": v_mj / r_b,
                     "peak_power_w": everyday["fe_flexing"]["F_n"] * v_mj / 1000.0, "power_bound_w": fe["x1"]["move_bound"]["F_n"] * v_t / 1000.0,
                     "walk_hold_torque_nm": {"p95": sm["fe_flexing"]["walk_p95"]["x1"]["hold"]["F_n"] * r_b / 1000.0, "max": sm["fe_flexing"]["walk_max"]["x1"]["hold"]["F_n"] * r_b / 1000.0},
                     "standing_torque_nm": abs(2 * dl.val(k["preload_n"])["back"] - rho * 2 * dl.val(k["preload_n"])["front"]) * r_b / 1000.0,
                     "radial_load_factored_n": radial}
        # ---- side shaft
        tqs = {f"{fac}_{m}": sd[fac][m]["F_n"] * r_s / 1000.0 for fac in ("x1", "x1_5") for m in ("hold", "move_nominal", "move_bound")}
        v_smj = pk * tr["side_each_way"] / 1.0
        v_s = max(v_smj, spd["side"] * tr["side_each_way"] / (tr["total_side_deg"] * dl.RAD))
        sz = sd["x1_5"]["move_bound"]
        out["side"] = {"sector_radius_mm": r_s, "D_over_d": 2 * r_s / ten["d_mm"], "torque_nm": tqs, "stroke_each_way_deg": tr["side_each_way"] / r_s / dl.RAD,
                       "tendon_speed_mm_s": v_s, "shaft_speed_rad_s": v_s / r_s, "shaft_speed_min_jerk_rad_s": v_smj / r_s,
                       "peak_power_w": everyday["side"]["F_n"] * v_smj / 1000.0, "power_bound_w": sd["x1"]["move_bound"]["F_n"] * v_s / 1000.0,
                       "walk_hold_torque_nm": {"p95": sm["side"]["walk_p95"]["x1"]["hold"]["F_n"] * r_s / 1000.0, "max": sm["side"]["walk_max"]["x1"]["hold"]["F_n"] * r_s / 1000.0},
                       "radial_load_factored_n": sz["T_loaded_group_n"] + sz["T_other_group_n"]}
        # ---- shaft and bearings, per axis, at the factored nominal load, for the bearing spacings room.py scanned
        zp = math.pi / 32.0 * sh["od_mm"] ** 3 * (1 - (sh["bore_mm"] / sh["od_mm"]) ** 4)
        for ax, key in (("fe", "x1_5_move_bound"), ("side", "x1_5_move_bound")):
            lay = LAYOUT[ax]
            a = out[ax]
            a["shaft"] = {}
            for span in (30.0, 60.0, 90.0):
                w = a["radial_load_factored_n"]
                m_b = w * span / 4.0                                # N mm, the load at mid-span of simple supports
                sig = m_b / zp
                tau = a["torque_nm"][key] * 1000.0 / (2 * zp)
                vm = math.sqrt(sig * sig + 3 * tau * tau)
                a["shaft"][f"span_{span:g}"] = {"bend_mpa": sig, "shear_mpa": tau, "von_mises_mpa": vm, "ratio_to_allowable": vm / sh["allowable_mpa"],
                                               "bearing_radial_n": w * lay["tendon_share"], "static_factor_6905": brg["c0_n"] / (w * lay["tendon_share"]), "static_factor_6805": brg["alt"]["c0_n"] / (w * lay["tendon_share"])}
            # the link's pull on the same shaft (routes.py's preload rule at the sector's own radius, sized on worst-case pivot friction):
            # both strands taut carry 2 P, and past that the one taut strand carries the factored force. Each bearing takes its lever
            # share of the tendons' pull and of the link's pull (LAYOUT, the positions room.py fitted), added as vectors at the angle
            # between the two pulls. The angle is the motor's choice: 180 deg cancels, 0 adds; the angles to the two pelvis-carried
            # zones room.py found are computed from its frame.
            r_in = r_b if ax == "fe" else r_s
            f_recb = a["torque_nm"]["x1_move_bound"] * 1000.0 / r_in
            f_fac = a["torque_nm"]["x1_5_move_bound"] * 1000.0 / r_in
            link = max(f_recb / 0.95, f_fac)
            w = a["radial_load_factored_n"]
            st, sl = lay["tendon_share"], lay["link_share_same_bearing"]
            def worst(phi_deg):
                c = math.cos(phi_deg * dl.RAD)
                return max(math.sqrt((x * w) ** 2 + (y * link) ** 2 + 2 * x * w * y * link * c) for x, y in ((st, sl), (1 - st, 1 - sl)))
            a["bearings_with_link"] = {"link_pull_n": link, "tendon_pull_n": w, "layout": lay}
            cases = [("link_opposes_tendons", 180.0), ("link_square_to_tendons", 90.0), ("link_adds_to_tendons", 0.0)] + [(f"to {z}", ang) for z, ang in zone_angle[ax].items()]
            for nm_, phi in cases:
                tot = worst(phi)
                a["bearings_with_link"][nm_] = {"angle_between_pulls_deg": phi, "worst_bearing_n": tot, "static_factor_6905": min(99.0, brg["c0_n"] / max(tot, 1e-9)), "c0_needed_n": DESIGN["static_factor"]["value"] * tot}
            a["tendon_break_torque_nm"] = ten["mbl_n"] * (2 * r_b if ax == "fe" else r_s) / 1000.0
            a["shaft_allowable_torque_nm"] = min(a["torque_nm"][key] / a["shaft"][sp]["ratio_to_allowable"] for sp in ("span_30", "span_60"))   # stress is linear in the load
            hubs = {"trantorque_gt_25": S["hub_torque_trantorque_gt_25"]["value"], "ruland_25_20": S["hub_torque_ruland_25_20"]["value"]}
            a["coupling"] = {n_: {"rated_nm": v, "ratio": a["torque_nm"]["x1_5_move_bound"] / v} for n_, v in hubs.items()}
        # ---- tendon factor on the breaking load, at the unfactored moving load, and the cable count that restores 4.0
        def factor(z, n):
            t = z["T_loaded_group_n"] / n
            return {"per_cable_n": t, "factor": ten["mbl_n"] / t, "cables_for_4": math.ceil(z["T_loaded_group_n"] * dl.val(k["cable_factor"]) / ten["mbl_n"])}
        out["tendon_factor_x1"] = {"back_pair_nominal": factor(fe["x1"]["move_nominal"], 2), "back_pair_bound": factor(fe["x1"]["move_bound"], 2),
                                   "front_pair_nominal": factor(ex["x1"]["move_nominal"], 2), "side_nominal": factor(sd["x1"]["move_nominal"], 1),
                                   "side_bound": factor(sd["x1"]["move_bound"], 1), "side_hold_frictionless": factor(sd["x1"]["hold"], 1)}
        # ---- life of the tendon on the sector
        life = {}
        for grp, Dd, tens in (("back_on_back_step", 2 * r_b / ten["d_mm"], {"everyday_empty": group_tension_per_cable(everyday["fe_flexing"], "fe"), "payload": group_tension_per_cable(fe["x1"]["move_nominal"], "fe")}),
                              ("front_on_front_step", 2 * r_f / ten["d_mm"], {"standing_preload": dl.val(k["preload_n"])["front"], "extension": group_tension_per_cable(ex["x1"]["move_nominal"], "fe")}),
                              ("side", 2 * r_s / ten["d_mm"], {"everyday_empty": group_tension_per_cable(everyday["side"], "side"), "payload": group_tension_per_cable(sd["x1"]["move_nominal"], "side")})):
            life[grp] = {"D_over_d": Dd, "cases": {}}
            for cn, t in tens.items():
                c = {"tension_n": t, "fraction_of_break": t / ten["mbl_n"]}
                for sn, cs in fey.items():
                    n = feyrer(t, ten["d_mm"], Dd, cs)
                    c[sn] = {"cycles": n, "years_at_bends_per_day": n / (DESIGN["bends_per_day"]["value"] * 365.0), "meets_count": n >= n_bends}
                life[grp]["cases"][cn] = c
        out["cable_life"] = life
        return out

    a1 = sector_module("A1", col[-1]["l_back"], col[-1]["l_side"])
    a2 = sector_module("A2", ten["min_bend_dia_per_d"] * ten["d_mm"] / 2 / rho, ten["min_bend_dia_per_d"] * ten["d_mm"] / 2)

    # the least sector radius whose Feyrer life meets the bend count at the everyday tension (set A), for the record
    def radius_for_life(t, cs):
        lo, hi = 5.0, 400.0
        for _ in range(60):
            mid = (lo + hi) / 2
            if feyrer(t, ten["d_mm"], 2 * mid / ten["d_mm"], cs) >= n_bends:
                hi = mid
            else:
                lo = mid
        return hi
    need = {grp: {sn: radius_for_life(a1["cable_life"][grp]["cases"]["everyday_empty"]["tension_n"], cs) for sn, cs in fey.items()} for grp in ("back_on_back_step", "side")}

    # A3 rocker: the tendon end rides an arc, so it shifts sideways by r (1 - cos) at the stroke end
    rocker = {}
    for nm, mod in (("A1 radii", a1), ("A2 radii", a2)):
        r_b = mod["fe"]["sector_radius_back_mm"]
        s = max(abs(x) for x in mod["fe"]["stroke_deg"])
        rocker[nm] = {"swing_deg": s, "side_shift_mm": r_b * (1 - math.cos(s * dl.RAD)), "kill_bar_mm": 1.0}

    # twist
    hd = T["headline"]
    f = dl.val(k["load_factor"])
    mot = T["motion"]["joint"]
    twist = {"torque_nm": {"sizing_x1": max(hd["single_axis_hold_nm"], hd["moves_nm"]), "corner_check_x1": hd["all_holds_nm"],
                           "sizing_x1_5": max(hd["single_axis_hold_nm"], hd["moves_nm"]) * f, "corner_check_x1_5": hd["all_holds_nm"] * f,
                           "round3_x1": hd["r3_twist_nm"], "as_built_axis_all_holds_x1": hd["all_holds_nm"] + T["difference_from_r3_nm"]["axis_carried_by_pelvis_side"], "walk_bound_p95": T["walking"]["worst_p95_nm"], "walk_bound_max": T["walking"]["worst_max_nm"]},
             "stroke_each_way_deg": dl.load(dl.INP / "r3" / "twist_t89.json")["range_each_way_deg"], "stop_deg": dl.load(dl.INP / "r3" / "twist_t89.json")["stop_deg"],
             "speed_rad_s": mot["peak_speed_rad_s"], "peak_power_w": mot["peak_power_w"], "torque_at_peak_speed_nm": mot["at_peak_speed"]["twist_nm"],
             "rated_nm": hd["all_holds_nm"] * f, "rated_note": "[design] the interface is rated at the corner check x 1.5 because the corner costs 19 % and the twist sector has the room",
             "sectors": {}}
    for r in DESIGN["twist_sector_radius_mm"]["value"]:
        row = R["twist"]["rows"][f"lower piece, T9 side | front | R {r:g}"]
        twist["sectors"][f"R{r:g}"] = {"force_rated_n": twist["rated_nm"] * 1000.0 / r, "travel_each_way_mm": twist["stroke_each_way_deg"] * dl.RAD * r,
                                       "clear": row["clear_of_ribs_cartilage_skin"], "ribs_mm": row["ribs_mm"], "upper_vertebrae_mm": row["upper_vertebrae_mm"],
                                       "chest_roll_units_indicative_mm": row["chest_roll_units_indicative_mm"]}
    # the side tendons leave the S1 plate and must turn to reach a fore-aft sector that is not below them: what each turn costs
    guides = {}
    for nm_, rj in (("with link sectors, 60 mm spacing", R), ("motor on the shaft", dl.load(dl.DATA / "room_nolink.json") if (dl.DATA / "room_nolink.json").exists() else None)):
        if rj is None:
            continue
        gg = rj["pair_scan"]["A1 span 60 | hip: none" if rj is R else "A1 span 30 | hip: none"]["straight_below"]["gentlest"]
        th = gg["turn_side_deg"] * dl.RAD
        t_rec, t_rat = sm["side"]["sizing"]["x1"]["move_nominal"]["T_loaded_group_n"], sm["side"]["sizing"]["x1_5"]["move_bound"]["T_loaded_group_n"]
        guides[nm_] = {"turn_deg": gg["turn_side_deg"], "turns_per_tendon": 2, "guide_reaction_recurring_n": 2 * t_rec * math.sin(th / 2), "guide_reaction_rated_n": 2 * t_rat * math.sin(th / 2),
                       "added_pull_plain_bush_mu_0p15": math.exp(0.15 * 2 * th) - 1.0, "added_pull_roller_1p28pct_per_pass": 2 * 0.0128,
                       "note": "the tendon turns at the plate and turns back into the sector's plane: two turns of this angle each. Neither guide is placed in room.py, and their friction is in no force, torque or link number of this package"}
    out = {"schema": "dg-008/interface/1", "side_tendon_guides": guides, "generated_by": "package/scripts/interface.py", "design_values": DESIGN, "bend_count": n_bends,
           "modules": {"A1": a1, "A2": a2}, "sector_radius_for_life_at_everyday_tension_mm": need, "rocker_A3": rocker, "twist": twist,
           "note": "torque keys: x1 unfactored, x1_5 load x 1.5; hold frictionless, move_nominal pivot mu 0.15, move_bound mu 0.22"}
    dl.dump(OUT, out)
    for nm, m in (("A1", a1), ("A2", a2)):
        fe_, sd_ = m["fe"], m["side"]
        print(f"{nm} fe: r {fe_['sector_radius_back_mm']:.1f}/{fe_['sector_radius_front_mm']:.1f} torque x1 {fe_['torque_nm']['x1_move_nominal']:.0f} x1.5 {fe_['torque_nm']['x1_5_move_nominal']:.0f} (bound {fe_['torque_nm']['x1_5_move_bound']:.0f}) N m, back bend x1.5 {fe_['torque_back_bend_nm']['x1_5_move_nominal']:.0f}; stroke {fe_['stroke_deg'][0]:.1f}/{fe_['stroke_deg'][1]:.1f}; {fe_['shaft_speed_rad_s']:.2f} rad/s; {fe_['peak_power_w']:.0f} W; walk hold {fe_['walk_hold_torque_nm']['p95']:.0f}; radial {fe_['radial_load_factored_n']:.0f} N")
        print(f"   side: r {sd_['sector_radius_mm']:.1f} torque x1 {sd_['torque_nm']['x1_move_nominal']:.0f} x1.5 {sd_['torque_nm']['x1_5_move_nominal']:.0f} (bound {sd_['torque_nm']['x1_5_move_bound']:.0f}); stroke +/-{sd_['stroke_each_way_deg']:.1f}; {sd_['shaft_speed_rad_s']:.2f} rad/s; {sd_['peak_power_w']:.0f} W; radial {sd_['radial_load_factored_n']:.0f}")
        for ax in ("fe", "side"):
            print("   shaft", ax, {s_: (round(v["von_mises_mpa"]), round(v["static_factor_6905"], 2)) for s_, v in m[ax]["shaft"].items()}, {n_: round(v["ratio"], 2) for n_, v in m[ax]["coupling"].items()})
        print("   tendon factor x1", {n_: (round(v["per_cable_n"]), round(v["factor"], 2), v["cables_for_4"]) for n_, v in m["tendon_factor_x1"].items()})
        for g, v in m["cable_life"].items():
            print("   life", g, f"D/d {v['D_over_d']:.1f}", {c: (round(x["tension_n"]), f"{x['set_a_8x19']['cycles']:.3g}", f"{x['set_b_8x36_discard']['cycles']:.3g}") for c, x in v["cases"].items()})
    print("bends in life", n_bends, "radius for life", need)
    print("rocker", rocker)
    print("twist", {kk: round(v, 1) for kk, v in twist["torque_nm"].items()}, twist["speed_rad_s"], {kk: (round(v["force_rated_n"]), round(v["travel_each_way_mm"], 1)) for kk, v in twist["sectors"].items()})


if __name__ == "__main__":
    main()
