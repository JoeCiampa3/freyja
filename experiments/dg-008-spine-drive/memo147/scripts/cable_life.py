"""Memo 147: cable life and shaft bearings for the current cable positions (round 3) and the moved-in ones (memo 144's 12 mm pick).

Entry point: python experiments/dg-008-spine-drive/memo147/scripts/cable_life.py     (writes memo147/data/cable_life.json)

Three options are scored with the package's own solver (drivelib.differential through loads.compute) and its Feyrer function:
  current              round 3 levers, front lever 0.57 of the back, sectors at the L5/S1 levers (memo 137's module A1)
  moved_in_follow      memo 144 levers, ratio 0.49, sectors at the new L5/S1 levers (memo 137's rule kept)
  moved_in_large_pair  memo 144 levers, sectors kept at the current back radius with the front step at 0.49 of it
Every bending life here is an estimate: Feyrer's formula with two published constant sets, used below its 6 mm validity limit and for
bends shorter than its 10 d limit. The published test points sit beside them as "published_points" and are not our cable.
"""
from __future__ import annotations

import copy
import math
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
PKG = HERE.parents[1] / "package"
sys.path.insert(0, str(PKG / "scripts"))
import drivelib as dl  # noqa: E402
import interface as itf  # noqa: E402
import loads  # noqa: E402

OUT = HERE.parent / "data" / "cable_life.json"
INP = HERE.parent / "inputs" / "memo144.json"

SETS = ("set_a_8x19", "set_b_8x36_discard")
EVERYDAY = {"fe": "move forward bend brisk hang from [0.0, 0.0, 0.0]", "side": "move side bend brisk hang from [0.0, 0.0, 0.0]"}
# [design] choices of this study, each used once below
CHOICES = {
    "moved_in_preload_rule": "memo 144 states no preloads for its pick, so round 3's per-cable preloads are kept (940.9 / 1400 / 300 N); "
                             "the sensitivity row lowers the front preload by 0.49/0.57 instead",
    "mouth_bend": "each cable mouth is one bend site of radius 50 mm (25 d) that the cable is pulled round on every bend of its level; "
                  "the arc that bends and straightens is the kink change x 50 mm, 2 to 13 mm, shorter than one lay, so Feyrer there is a floor",
    "sweep_back_radius_mm": [39.65, 45.4, 50.0, 55.0, 60.0, 70.0],
    "battelle_break_kn": "102.3 (23,000 lb, the usual catalogue figure for 1/2 in 6x19 IWRC improved plow; recalled, not fetched)",
}


def fey_sets():
    s = dl.load(PKG / "data" / "sources.json")["entries"]
    return {"set_a_8x19": s["feyrer_set_a_warrington_8x19"]["value"], "set_b_8x36_discard": s["feyrer_set_b_ws_8x36_na10"]["value"]}


def life_case(t, d, Dd, fey, n_bends, per_day):
    c = {"tension_n": t}
    for sn in SETS:
        n = itf.feyrer(t, d, Dd, fey[sn])
        c[sn] = {"cycles": n, "years": n / (per_day * 365.0), "meets_count": n >= n_bends}
    return c


def solve_layout(col, pre, k):
    L = loads.compute(col, pre, k)
    rows = {r["name"]: r for r in L["rows"]}
    return L, {"fe": rows[EVERYDAY["fe"]]["fe"]["x1"]["move_nominal"], "side": rows[EVERYDAY["side"]]["side"]["x1"]["move_nominal"]}


def cable_tensions(L, everyday, pre):
    """Per-cable tension (N) of each group in the cases its bends happen at."""
    sm = L["summary"]
    fe, ex, sd = sm["fe_flexing"]["sizing"], sm["fe_extending"]["sizing"], sm["side"]["sizing"]
    return {"back": {"everyday": everyday["fe"]["T_loaded_group_n"] / 2, "payload": fe["x1"]["move_nominal"]["T_loaded_group_n"] / 2},
            "front": {"forward_bend_everyday": everyday["fe"]["T_other_group_n"] / 2, "standing_preload": pre["front"],
                      "extension": ex["x1"]["move_nominal"]["T_loaded_group_n"] / 2},
            "side": {"everyday": everyday["side"]["T_loaded_group_n"], "payload": sd["x1"]["move_nominal"]["T_loaded_group_n"]}}


def bearings(L, zone_angle):
    """Static factor of the worst 6905 on each bend shaft, the same sums as interface.py (the link pulls at the tendon sector's radius, so
    neither the tendons' pull nor the link's depends on the sector radius)."""
    sm = L["summary"]
    brg, sf = itf.DESIGN["bearing"]["value"], itf.DESIGN["static_factor"]["value"]
    out = {}
    for ax in ("fe", "side"):
        if ax == "fe":
            z = sm["fe_flexing"]["sizing"]["x1_5"]["move_bound"]
            f_rec = max(sm[a]["sizing"]["x1"]["move_bound"]["F_n"] for a in ("fe_flexing", "fe_extending"))
            f_fac = max(sm[a]["sizing"]["x1_5"]["move_bound"]["F_n"] for a in ("fe_flexing", "fe_extending"))
        else:
            z = sm["side"]["sizing"]["x1_5"]["move_bound"]
            f_rec, f_fac = sm["side"]["sizing"]["x1"]["move_bound"]["F_n"], sm["side"]["sizing"]["x1_5"]["move_bound"]["F_n"]
        w = z["T_loaded_group_n"] + z["T_other_group_n"]
        link = max(f_rec / 0.95, f_fac)
        lay = itf.LAYOUT[ax]
        st, sl = lay["tendon_share"], lay["link_share_same_bearing"]

        def worst(phi):
            c = math.cos(phi * dl.RAD)
            return max(math.sqrt((x * w) ** 2 + (y * link) ** 2 + 2 * x * w * y * link * c) for x, y in ((st, sl), (1 - st, 1 - sl)))

        o = {"tendon_pull_n": w, "link_pull_n": link,
             "tendons_alone": {"worst_bearing_n": w * st, "static_factor_6905": brg["c0_n"] / (w * st), "c0_needed_n": sf * w * st}}
        for nm, phi in [("link_adds", 0.0)] + [(f"link to {zn}", a) for zn, a in zone_angle[ax].items()]:
            t = worst(phi)
            o[nm] = {"angle_deg": phi, "worst_bearing_n": t, "static_factor_6905": brg["c0_n"] / t, "c0_needed_n": sf * t}
        out[ax] = o
    return out


def option(name, layout, L, everyday, pre, rho, r_b, r_s, k, fey, mouths, zone_angle):
    ten = dl.val(k["tendon"])
    d = ten["d_mm"]
    per_day = itf.DESIGN["bends_per_day"]["value"]
    n_bends = per_day * 365 * itf.DESIGN["years"]["value"]
    sm, tr = L["summary"], L["travel_mm"]
    r_f = rho * r_b
    F = {"fe": max(sm[a]["sizing"]["x1_5"]["move_bound"]["F_n"] for a in ("fe_flexing", "fe_extending")), "side": sm["side"]["sizing"]["x1_5"]["move_bound"]["F_n"]}
    Fe = {"fe": everyday["fe"]["F_n"], "side": everyday["side"]["F_n"]}
    T = cable_tensions(L, everyday, pre)
    radius = {"back": r_b, "front": r_f, "side": r_s}
    travel = {"back": tr["back_flex"], "front": tr["front_flex"], "side": tr["side_each_way"]}
    life = {}
    for g in ("back", "front", "side"):
        Dd = 2 * radius[g] / d
        sec = {"D_over_d": Dd, "bent_length_full_range_d": travel[g] / d, "basis": "estimate",
               "cases": {cn: life_case(t, d, Dd, fey, n_bends, per_day) for cn, t in T[g].items()}}
        kinks = [r for r in mouths["rows"] if r["tendon"].startswith(g)]
        wk = max(kinks, key=lambda r: r["largest_kink_deg"] - r["rest_kink_deg"])
        Dm = 2 * mouths["bend_radius_mm"] / d
        mo = {"D_over_d": Dm, "basis": "estimate", "floor": True,
              "largest_kink_change_deg": wk["largest_kink_deg"] - wk["rest_kink_deg"], "at": f"{wk['level']} {wk['tendon']}",
              "bent_length_d": (wk["largest_kink_deg"] - wk["rest_kink_deg"]) * dl.RAD * mouths["bend_radius_mm"] / d,
              "cases": {cn: life_case(t, d, Dm, fey, n_bends, per_day) for cn, t in T[g].items()}}
        gov = "everyday" if g != "front" else "forward_bend_everyday"
        life[g] = {"sector": sec, "mouth": mo, "everyday_case": gov,
                   "limiting_site": "sector" if sec["cases"][gov]["set_a_8x19"]["cycles"] <= mo["cases"][gov]["set_a_8x19"]["cycles"] else "mouth"}
    fac = {"back": ten["mbl_n"] / T["back"]["payload"], "front": ten["mbl_n"] / T["front"]["extension"], "side": ten["mbl_n"] / T["side"]["payload"],
           "back_bound": ten["mbl_n"] / (sm["fe_flexing"]["sizing"]["x1"]["move_bound"]["T_loaded_group_n"] / 2),
           "front_bound": ten["mbl_n"] / (sm["fe_extending"]["sizing"]["x1"]["move_bound"]["T_loaded_group_n"] / 2),
           "side_bound": ten["mbl_n"] / sm["side"]["sizing"]["x1"]["move_bound"]["T_loaded_group_n"]}
    return {"name": name, "layout": layout, "sector_mm": radius,
            "rated_torque_nm": {"fe": F["fe"] * r_b / 1000.0, "side": F["side"] * r_s / 1000.0},
            "everyday_torque_nm": {"fe": Fe["fe"] * r_b / 1000.0, "side": Fe["side"] * r_s / 1000.0},
            "stroke_deg": {"fe_forward": tr["back_flex"] / r_b / dl.RAD, "fe_back": tr["back_ext"] / r_b / dl.RAD, "side_each_way": tr["side_each_way"] / r_s / dl.RAD},
            "drive_pull_rated_n": F, "tension_per_cable_n": T, "tendon_factor_moving": fac, "life": life, "bearings": bearings(L, zone_angle)}


def main():
    k = dl.C()
    fey = fey_sets()
    m144 = dl.load(INP)
    I = dl.load(PKG / "data" / "interface.json")
    zone_angle = {ax: {n[3:]: v["angle_between_pulls_deg"] for n, v in I["modules"]["A1"][ax]["bearings_with_link"].items() if n.startswith("to ")} for ax in ("fe", "side")}
    col3, lv, lead = dl.column()
    pre = dl.val(k["preload_n"])
    ten = dl.val(k["tendon"])

    p = m144["sturdy_12"]
    colm = copy.deepcopy(col3)
    for c, lb, lf, ls in zip(colm, p["levers_mm"]["back"], p["levers_mm"]["front"], p["levers_mm"]["side"]):
        c["l_back"], c["l_front"], c["l_side"] = lb, lf, ls
    km = copy.deepcopy(k)
    km["rho"] = {"value": p["rho"], "source": "memo 144 sturdy_12"}

    L3, ev3 = solve_layout(col3, pre, k)
    Lm, evm = solve_layout(colm, pre, km)
    pre_b = dict(pre, front=pre["front"] * p["rho"] / dl.val(k["rho"]))
    Lb, evb = solve_layout(colm, pre_b, km)

    mo3, mom = m144["mouths_r3"], m144["mouths_ears4"]
    opts = [option("current", "round3", L3, ev3, pre, dl.val(k["rho"]), col3[-1]["l_back"], col3[-1]["l_side"], k, fey, mo3, zone_angle),
            option("moved_in_follow", "moved_in", Lm, evm, pre, p["rho"], colm[-1]["l_back"], colm[-1]["l_side"], km, fey, mom, zone_angle),
            option("moved_in_large_pair", "moved_in", Lm, evm, pre, p["rho"], col3[-1]["l_back"], col3[-1]["l_side"], km, fey, mom, zone_angle)]
    sens = option("moved_in_large_pair_front_preload_lowered", "moved_in", Lb, evb, pre_b, p["rho"], col3[-1]["l_back"], col3[-1]["l_side"], km, fey, mom, zone_angle)

    sweep = []
    for r in CHOICES["sweep_back_radius_mm"]:
        o = option(f"r{r:g}", "moved_in", Lm, evm, pre, p["rho"], r, col3[-1]["l_side"], km, fey, mom, zone_angle)
        sweep.append({"back_radius_mm": r, "front_radius_mm": p["rho"] * r, "rated_torque_fe_nm": o["rated_torque_nm"]["fe"], "stroke_forward_deg": o["stroke_deg"]["fe_forward"],
                      "lead_in_shift_front_mm": p["rho"] * r - colm[-1]["l_front"], "lead_in_shift_back_mm": r - colm[-1]["l_back"],
                      "front_forward_bend_everyday": {s: o["life"]["front"]["sector"]["cases"]["forward_bend_everyday"][s]["cycles"] for s in SETS},
                      "front_extension": {s: o["life"]["front"]["sector"]["cases"]["extension"][s]["cycles"] for s in SETS},
                      "back_everyday": {s: o["life"]["back"]["sector"]["cases"]["everyday"][s]["cycles"] for s in SETS}})

    # ---- published test points, beside what the same formula gives at each (the Battelle rope's break load is recalled, so the comparison is indicative)
    mbl_b = 102300.0
    pub = []
    for name, cyc in (("Battelle 1974, 12.7 mm 6x19 W-S IWRC", (19564, 38788, 24213)), ("Battelle 1974, 12.7 mm 6x37 W-S IWRC", (37266, 67627, 34621))):
        for (Dd, frac), n in zip(((10, 0.20), (20, 0.40), (30, 0.60)), cyc):
            fe_ = {s: itf.feyrer(frac * mbl_b, 12.7, Dd, fey[s]) for s in SETS}
            pub.append({"source": name, "D_over_d": Dd, "fraction_of_break": frac, "cycles_to_failure": n, "basis": "published", "tag": "fetch-summary",
                        "ref": "package/sources/cable-life.md L14, L15", "feyrer_at_this_point": fe_, "published_over_feyrer": {s: n / v for s, v in fe_.items()}})
    pub.append({"source": "MIL-DTL-83420 endurance test, bare 7x19 5/32 in", "D_over_d": 9.5, "fraction_of_break": 0.01, "reversals_required": 130000, "basis": "published",
                "tag": "fetch-summary", "ref": "package/sources/cable-life.md L6, L8", "note": "a pass test at about 1 % of break with 50 to 60 % strength kept, not a life at our load"})
    pub.append({"source": "MIL-DTL-83420 endurance test, nylon-jacketed 7x19 5/32 in", "D_over_d": 9.5, "fraction_of_break": 0.01, "reversals_required": 500000, "basis": "published",
                "tag": "fetch-summary", "ref": "package/sources/cable-life.md L7"})

    # ---- ways to extend life, each as a factor on the estimate for the moved-in layout with the large pair
    base = opts[2]
    d = ten["d_mm"]
    per_day = itf.DESIGN["bends_per_day"]["value"]
    lc = dl.val(k["link_cables"])["steel_7x19_3p18"] if "value" in k["link_cables"] else k["link_cables"]["steel_7x19_3p18"]
    sites = (("front", "forward_bend_everyday"), ("front", "extension"), ("back", "everyday"), ("side", "everyday"))

    def factor(fn):
        out = {}
        for g, cn in sites:
            t, r = base["tension_per_cable_n"][g][cn], base["sector_mm"][g]
            out[f"{g} {cn}"] = {s: fn(t, r, s) / itf.feyrer(t, d, 2 * r / d, fey[s]) for s in SETS}
        return out

    hold = {"back": Lm["rows"], "side": Lm["rows"]}
    rows_m = {r["name"]: r for r in Lm["rows"]}
    t_free = {"back": rows_m[EVERYDAY["fe"]]["fe"]["x1"]["hold"]["T_loaded_group_n"] / 2, "side": rows_m[EVERYDAY["side"]]["side"]["x1"]["hold"]["T_loaded_group_n"]}
    del hold
    no_friction = {}
    for g in ("back", "side"):
        t, r = base["tension_per_cable_n"][g]["everyday"], base["sector_mm"][g]
        no_friction[f"{g} everyday"] = {"tension_n": t, "tension_without_pivot_friction_n": t_free[g],
                                        **{s: itf.feyrer(t_free[g], d, 2 * r / d, fey[s]) / itf.feyrer(t, d, 2 * r / d, fey[s]) for s in SETS}}

    def tension_for_count(Dd, s):
        lo, hi = 1.0, ten["mbl_n"]
        for _ in range(80):
            m = 0.5 * (lo + hi)
            lo, hi = (m, hi) if itf.feyrer(m, d, Dd, fey[s]) > out_count else (lo, m)
        return lo

    out_count = per_day * 365 * itf.DESIGN["years"]["value"]
    t_count = {f"D_over_d_{Dd:g}": {s: tension_for_count(Dd, s) for s in SETS} for Dd in (2 * base["sector_mm"]["front"] / d, 2 * base["sector_mm"]["side"] / d, 2 * base["sector_mm"]["back"] / d, 25.0)}

    ext = [
        {"name": "no pivot friction (the ceiling of a lower-friction pivot)", "basis": "estimate", "life_factor_on_sector": no_friction,
         "cost": "the pivot is adr-0056's PET-P cup on a steel dome at mu 0.15; this row is the limit, not a design. Bench phase A measures mu"},
        {"name": "two 3.18 mm cables in place of each 4 mm cable", "basis": "estimate",
         "life_factor_on_sector": factor(lambda t, r, s: itf.feyrer(t / 2, lc["d_mm"], 2 * r / lc["d_mm"], fey[s])),
         "cost": f"twelve cables and mouths in place of six; pair break {2 * lc['mbl_n']:.0f} N against {ten['mbl_n']:.0f} N; boss and ear room not checked (memo 144's subject)"},
        {"name": "cable tension 25 % lower", "basis": "estimate", "life_factor_on_sector": factor(lambda t, r, s: itf.feyrer(0.75 * t, d, 2 * r / d, fey[s])),
         "cost": "lower preload gives up stiffness and slack margin; the moving part of the tension is set by the loads and pivot friction"},
        {"name": "back sector 60 mm, front step 29.4 mm", "basis": "estimate",
         "life_factor_on_sector": {f"{g} {cn}": {s: itf.feyrer(base["tension_per_cable_n"][g][cn], d, 2 * (60.0 * (p["rho"] if g == "front" else 1.0)) / d, fey[s])
                                                    / itf.feyrer(base["tension_per_cable_n"][g][cn], d, 2 * base["sector_mm"][g] / d, fey[s]) for s in SETS}
                                   for g, cn in sites if g != "side"},
         "cost": "rated torque x 60/45.4 = 1.32; module A1 fitted under S1 with 3.0 mm to spare at 45.4 mm, so 60 mm is not shown to fit"},
        {"name": "nylon-jacketed cable (MIL-DTL-83420 Type II)", "basis": "published ratio applied outside its test load",
         "life_factor_published_test": {"1/8 in and smaller": 200000 / 70000, "5/32 in": 500000 / 130000},
         "cost": "the ratio is from the 1 % of break pass test; at 20 to 35 % of break no source was found; jacket adds about 0.8 mm to the diameter the bosses carry"},
        {"name": "roller chain or steel band leader over the sector", "basis": "not scored",
         "note": "takes the sector bend off the cable entirely; the cable mouths then set the life. ISO 606 simplex chain: 06B-1 breaks at 9.0 kN, 08B-1 at 18 kN "
                 "(maker tables, fetch-summary; chain fatigue ratings not read). A band needs its own sizing: 0.1 mm steel bends at 473 MPa on the 22 mm step.",
         "cost": "a cable-to-leader joint per tendon inside the pelvis; chain polygon effect on the 0.49 ratio not checked"},
        {"name": "replace the cables on a schedule", "basis": "estimate",
         "interval_months_at_200_bends_per_day": {o["name"]: {g: {s: o["life"][g]["sector"]["cases"][o["life"][g]["everyday_case"]][s]["cycles"] / per_day / 30.44 for s in SETS}
                                                                  for g in ("back", "front", "side")} for o in opts},
         "cost": "six cables and a retension; the interval is only as good as the estimate until the bench counts bends to the first broken wire"},
    ]

    out = {"schema": "dg-008/memo147-cable-life/1", "generated_by": "memo147/scripts/cable_life.py", "choices": CHOICES,
           "bend_count": per_day * 365 * itf.DESIGN["years"]["value"], "bends_per_day": per_day, "cable": ten,
           "layouts": {"round3": {"rho": dl.val(k["rho"]), "preload_n": pre, "levers": L3["levers"], "travel_mm": L3["travel_mm"]},
                       "moved_in": {"rho": p["rho"], "preload_n": pre, "levers": Lm["levers"], "travel_mm": Lm["travel_mm"]}},
           "options": opts, "sensitivity_front_preload_lowered": sens, "sector_sweep_moved_in": sweep, "published_points": pub, "ways_to_extend": ext,
           "tension_per_cable_that_meets_the_count_n": t_count,
           "note": "every 'cycles' under options is a Feyrer estimate (basis: estimate); published_points are other ropes at other sizes"}
    dl.dump(OUT, out)
    for o in opts:
        lf = o["life"]
        print(f"{o['name']:22s} sectors {o['sector_mm']['back']:.1f}/{o['sector_mm']['front']:.1f}/{o['sector_mm']['side']:.1f}  torque {o['rated_torque_nm']['fe']:.0f}/{o['rated_torque_nm']['side']:.0f} N m")
        for g in ("back", "front", "side"):
            for cn, c in lf[g]["sector"]["cases"].items():
                m = lf[g]["mouth"]["cases"][cn]
                print(f"   {g:5s} {cn:22s} {c['tension_n']:6.0f} N  D/d {lf[g]['sector']['D_over_d']:5.1f}  sector {c['set_a_8x19']['cycles']:9.0f} to {c['set_b_8x36_discard']['cycles']:9.0f}"
                      f"   mouth {m['set_a_8x19']['cycles']:9.0f} to {m['set_b_8x36_discard']['cycles']:9.0f}")
        b = o["bearings"]
        print("   bearings " + "; ".join(f"{ax} " + ", ".join(f"{n} {v['static_factor_6905']:.2f}" for n, v in b[ax].items() if isinstance(v, dict)) for ax in ("fe", "side")))
        print("   tendon factor " + ", ".join(f"{n} {v:.2f}" for n, v in o["tendon_factor_moving"].items()))


if __name__ == "__main__":
    main()
