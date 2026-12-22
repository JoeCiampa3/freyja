"""How far a motor may sit from each axis shaft, by route. Writes data/routes.json.

Entry point: python package/scripts/routes.py   (needs data/interface.json, data/room.json, data/sources.json)

A link is a preloaded cable pair from a motor drum to an input sector of radius R_in on the axis shaft. Two route kinds:
  open:   over ball-bearing idlers; each idler takes a measured fraction of the tension (sources.json idler_friction_7x19_measured),
          entered as friction exponent s = n x loss.
  bowden: through a conduit; s = mu x total bend (memo 94b's map, drivelib.loop_torque).
For both, drivelib.loop_lost_motion gives the travel the motor side makes at a reversal before the shaft moves. Referred to the
tendon it is x r_sector / R_in, and the bar is constants.json lost_motion_bar_deg at the shortest lever (bend) or at the joint (twist).
The longest link that passes is L_max = bar x s x EA / (tsum x (cosh s - 1)) x R_in / r_sector.
"""
from __future__ import annotations

import math

import drivelib as dl

OUT = dl.DATA / "routes.json"
LINKS = {
    # name: strands per side, d mm, breaking load per strand N, EA per strand N, cable factor required, source
    "steel 7x19 3.18 mm x 2": {"n": 2, "d": 3.18, "mbl": 7829.0, "ea": 47.5e3 * math.pi * 3.18 ** 2 / 4, "factor": 4.0, "src": "constants.json link_cables.steel_7x19_3p18 (Loos, maker extract); factor 4 [design] as the tendons"},
    "steel 7x19 3.18 mm x 3": {"n": 3, "d": 3.18, "mbl": 7829.0, "ea": 47.5e3 * math.pi * 3.18 ** 2 / 4, "factor": 4.0, "src": "as above"},
    "steel 7x19 3.18 mm x 1": {"n": 1, "d": 3.18, "mbl": 7829.0, "ea": 47.5e3 * math.pi * 3.18 ** 2 / 4, "factor": 4.0, "src": "as above"},
    "steel 7x19 2.38 mm x 1": {"n": 1, "d": 2.38, "mbl": 4092.0, "ea": 47.5e3 * math.pi * 2.38 ** 2 / 4, "factor": 4.0, "src": "constants.json link_cables.steel_7x19_2p38"},
    "steel 7x19 1.59 mm x 1": {"n": 1, "d": 1.59, "mbl": 2135.0, "ea": 47.5e3 * math.pi * 1.59 ** 2 / 4, "factor": 4.0, "src": "constants.json link_cables.steel_7x19_1p59"},
    "Dyneema DM20 4 mm x 1": {"n": 1, "d": 4.0, "mbl": 20300.0, "ea": 317e3 * (4.0 / 3.0) ** 2, "factor": 3.0,
                              "src": "breaking load: data/shoulder/inputs/packaging.yaml cable.breaking_load (Marlow D12 DM20, spliced); factor 3 from the same file [design]; EA scaled from sources.json dyneema_ea (computed, fetch-summary)"},
    "Dyneema DM20 3 mm x 1": {"n": 1, "d": 3.0, "mbl": 12300.0, "ea": 317e3, "factor": 3.0, "src": "as above"},
}
BENDS_DEG = [0.0, 45.0, 90.0, 180.0, 270.0]
IDLERS = [0, 1, 2, 4]
ETA_CAP = 0.95      # adr-0009 D2(c) / memo 94b: the capstan efficiency used for the preload rule


def lmax(bar_mm, s, ea, tsum, ratio):
    """Longest link (mm) whose reversal travel, referred to the tendon through ratio = r_sector / R_in, stays under the bar."""
    if s <= 0:
        return math.inf
    return bar_mm * s * ea / (tsum * (math.cosh(s) - 1.0)) / ratio


def evaluate(F_rec, F_rated, R_in, r_sector, link, bar_mm, s_list, F_rec_bound=None):
    """F_rec: recurring unfactored shaft torque / R_in (N) at expected pivot friction; F_rec_bound: the same at worst-case pivot friction
    (None: no pivot friction on this axis); F_rated: factored. One preload serves both: it is sized on the worst-case recurring force, so
    no strand goes slack there either. Returns the link's preload, cable factor and per-route rows; the nominal column is at F_rec and the
    bound column at F_rec_bound, both with that one preload."""
    lk = LINKS[link]
    ea = lk["ea"] * lk["n"]
    F_b = F_rec if F_rec_bound is None else F_rec_bound
    P = F_b / (2.0 * ETA_CAP)                           # adr-0035 D5(a) after eta_cap: both strands taut over the recurring samples
    t_taut = P + F_b / 2.0
    t_rated = P + F_rated / 2.0 if F_rated / 2.0 <= P else F_rated   # past the preload the slack strand carries nothing
    out = {"link": link, "R_in_mm": R_in, "force_recurring_n": F_rec, "force_recurring_bound_n": F_b, "force_rated_n": F_rated, "preload_n": P, "taut_strand_n": t_taut,
           "cable_factor_at_rated": lk["n"] * lk["mbl"] / t_rated,
           "elastic_give_tendon_mm_per_100mm_at_recurring": F_rec * 100.0 / (2.0 * ea) * r_sector / R_in,
           "cable_factor": lk["n"] * lk["mbl"] / t_taut, "cable_factor_required": lk["factor"], "cable_passes": lk["n"] * lk["mbl"] / t_taut >= lk["factor"],
           "stiffness_n_per_mm_per_m": 2.0 * ea / 1000.0, "routes": []}
    for label, s_nom, s_bnd in s_list:
        r = {"route": label}
        for tag, s, F in (("nominal", s_nom, F_rec), ("bound", s_bnd, F_b)):
            tq = dl.loop_torque(F, P, s, 1.0)
            r[tag] = {"s": s, "efficiency_at_recurring_peak": F / tq if tq else 1.0,
                      "preload_friction_fraction_of_peak": 2 * P * math.sinh(s) / F,
                      "lost_travel_mm_per_100mm": dl.loop_lost_motion(F, P, s, 100.0, ea),
                      "lost_tendon_travel_mm_per_100mm": dl.loop_lost_motion(F, P, s, 100.0, ea) * r_sector / R_in,
                      "L_max_mm": lmax(bar_mm, s, ea, 2 * P, r_sector / R_in)}
        out["routes"].append(r)
    return out


def main():
    k = dl.C()
    I = dl.load(dl.DATA / "interface.json")
    R = dl.load(dl.DATA / "room.json")
    S = dl.load(dl.DATA / "sources.json")["entries"]
    col, lv, lead = dl.column()
    mu = dl.val(k["conduit_mu"])
    idl = S["idler_friction_7x19_measured"]["value"]
    loss_nom = min(x["loss"] for x in idl)      # D/d 37.5
    loss_bnd = max(x["loss"] for x in idl)      # D/d 12.5
    bar = dl.val(k["lost_motion_bar_deg"])
    bar_fe = bar["bend_per_level"] * dl.RAD * min(c["l_back"] for c in col)
    bar_side = bar["bend_per_level"] * dl.RAD * min(c["l_side"] for c in col)
    s_list = [(f"open, {n} idlers", n * loss_nom, n * loss_bnd) for n in IDLERS] + [(f"bowden, {b:g} deg of bend", mu["nominal"] * b * dl.RAD, mu["bound"] * b * dl.RAD) for b in BENDS_DEG]
    a1 = I["modules"]["A1"]
    axes = {}
    for ax, mod, r_sec, barmm, links in (("forward-back", a1["fe"], a1["fe"]["sector_radius_back_mm"], bar_fe, ["steel 7x19 3.18 mm x 3", "steel 7x19 3.18 mm x 2", "Dyneema DM20 4 mm x 1", "Dyneema DM20 3 mm x 1", "steel 7x19 3.18 mm x 1"]),
                                         ("side", a1["side"], a1["side"]["sector_radius_mm"], bar_side, ["steel 7x19 3.18 mm x 3", "steel 7x19 3.18 mm x 2", "Dyneema DM20 4 mm x 1", "Dyneema DM20 3 mm x 1", "steel 7x19 3.18 mm x 1"])):
        t_rec, t_recb, t_rated = mod["torque_nm"]["x1_move_nominal"], mod["torque_nm"]["x1_move_bound"], mod["torque_nm"]["x1_5_move_bound"]
        axes[ax] = {"torque_recurring_nm": t_rec, "torque_rated_nm": t_rated, "sector_radius_mm": r_sec, "bar_tendon_travel_mm": barmm,
                    "bar_as_shaft_play_arcmin": barmm / r_sec / dl.RAD * 60.0,
                    "torque_recurring_bound_nm": t_recb,
                    "links": [evaluate(t_rec * 1000.0 / rin, t_rated * 1000.0 / rin, rin, r_sec, ln, barmm, s_list, t_recb * 1000.0 / rin)
                              for rin in [r_sec] + I["design_values"]["input_sector_radius_mm"]["value"] for ln in links]}
    tw = I["twist"]
    axes["twist"] = {"torque_recurring_nm": tw["torque_nm"]["sizing_x1"], "torque_rated_nm": tw["rated_nm"], "bar_deg": bar["twist"],
                     "bar_as_shaft_play_arcmin": bar["twist"] * 60.0, "links": []}
    for rin in I["design_values"]["twist_sector_radius_mm"]["value"]:
        barmm = bar["twist"] * dl.RAD * rin
        for ln in ("steel 7x19 2.38 mm x 1", "steel 7x19 1.59 mm x 1", "Dyneema DM20 3 mm x 1"):
            # the link acts on the joint itself, so sector and input radius are the same
            axes["twist"]["links"].append(evaluate(tw["torque_nm"]["sizing_x1"] * 1000.0 / rin, tw["rated_nm"] * 1000.0 / rin, rin, rin, ln, barmm, s_list))

    # where a motor could be, from room.json, and what the route must cross
    mz = R["motor_zones"]["hip"]["none"]
    rl = R["route_length_change"]
    zones = {"pelvis cavity": {"routed_mm": mz["pelvis cavity"]["routed_mm"], "straight_mm": mz["pelvis cavity"]["straight_mm"], "crosses_moving_levels": 0, "path_change_mm": 0.0},
             "abdomen, on a frame carried by the pelvis": {"routed_mm": mz["abdomen, in front of the column"]["routed_mm"], "straight_mm": mz["abdomen, in front of the column"]["straight_mm"], "crosses_moving_levels": 0, "path_change_mm": 0.0},
             "chest (bend axes)": {"routed_mm": mz["chest, inside the ribs"]["routed_mm"], "straight_mm": mz["chest, inside the ribs"]["straight_mm"], "crosses_moving_levels": 9,
                                   "path_change_mm": {kk: [v["motor held by T9 or the chest (9 levels)"]["full forward, guided at every vertebra"], v["motor held by T9 or the chest (9 levels)"]["full back, guided at every vertebra"]] for kk, v in rl.items() if isinstance(v, dict)}}}
    creep = S["dyneema_creep"]["value"]
    out = {"schema": "dg-008/routes/1", "generated_by": "package/scripts/routes.py", "axes": axes, "motor_zones": zones,
           "idler_loss_per_pass": {"nominal": loss_nom, "bound": loss_bnd, "source": "sources.json idler_friction_7x19_measured (fetch-summary; measured at 33 N or less)"},
           "conduit_mu": mu, "eta_cap": ETA_CAP, "link_sources": {n: v["src"] for n, v in LINKS.items()},
           "dyneema_creep_pct_per_year": {"sk75": creep["sk75"] * 12, "sk78": creep["sk78"] * 12, "source": "sources.json dyneema_creep at 20 % of break (fetch-summary)"}}
    # creep against the preload stretch: years until a Dyneema link's preload is gone if not re-tensioned
    for ax in ("forward-back", "side"):
        for l in axes[ax]["links"]:
            if l["link"].startswith("Dyneema"):
                strain = l["preload_n"] / (LINKS[l["link"]]["ea"]) * 100.0
                l["preload_strain_pct"] = strain
                l["months_to_lose_preload_sk78_rate"] = strain / creep["sk78"]
                l["creep_note"] = "SK78's rate is not DM20's: sources.json dyneema_creep_dm20 reads under 0.3 % in 100 days at 70 C for DM20 (load not captured), against this preload strain. Unresolved, so the headline uses steel."
    # the link's own cable on its idlers and input sector: Feyrer's count (interface.feyrer, same caveats: order of magnitude, outside its
    # diameter range) at the everyday taut-strand tension, for the idler sizes the friction source measured (D/d 12.5 and 37.5) and 25
    import interface as itf
    fey = {"set_a_8x19": S["feyrer_set_a_warrington_8x19"]["value"], "set_b_8x36_discard": S["feyrer_set_b_ws_8x36_na10"]["value"]}
    n_bends = I["bend_count"]
    life = {}
    for ax in ("forward-back", "side"):
        l = next(x for x in axes[ax]["links"] if x["cable_passes"] and x["link"].startswith("steel"))
        n = LINKS[l["link"]]["n"]
        d = LINKS[l["link"]]["d"]
        t = l["taut_strand_n"] / n
        life[ax] = {"link": l["link"], "tension_per_cable_n": t, "bend_count": n_bends,
                    "by_D_over_d": {f"{Dd:g}": {"idler_or_sector_diameter_mm": Dd * d, **{sn: itf.feyrer(t, d, Dd, cs) for sn, cs in fey.items()}} for Dd in (12.5, 25.0, 28.55 if ax == "forward-back" else 20.97, 37.5)}}
    out["link_cable_life_on_idlers"] = life
    dl.dump(OUT, out)
    for ax, a in axes.items():
        print(f"== {ax}: recurring {a['torque_recurring_nm']:.1f} N m, rated {a['torque_rated_nm']:.1f}; play budget {a['bar_as_shaft_play_arcmin']:.1f} arcmin")
        for l in a["links"]:
            if not l["cable_passes"]:
                print(f"   R_in {l['R_in_mm']:.0f} {l['link']:26s} cable factor {l['cable_factor']:.2f} < {l['cable_factor_required']:g}: out")
                continue
            sel = {r["route"]: r for r in l["routes"]}
            def f(x):
                return "inf" if math.isinf(x) else f"{x:.0f}"
            print(f"   R_in {l['R_in_mm']:.0f} {l['link']:26s} at rated {l['cable_factor_at_rated']:.2f} F {l['force_recurring_n']:.0f} N P {l['preload_n']:.0f} factor {l['cable_factor']:.1f} | L_max mm nominal/bound: open 2 idlers {f(sel['open, 2 idlers']['nominal']['L_max_mm'])}/{f(sel['open, 2 idlers']['bound']['L_max_mm'])}, open 4 {f(sel['open, 4 idlers']['nominal']['L_max_mm'])}/{f(sel['open, 4 idlers']['bound']['L_max_mm'])}, bowden 45 {f(sel['bowden, 45 deg of bend']['nominal']['L_max_mm'])}/{f(sel['bowden, 45 deg of bend']['bound']['L_max_mm'])}, bowden 90 {f(sel['bowden, 90 deg of bend']['nominal']['L_max_mm'])}/{f(sel['bowden, 90 deg of bend']['bound']['L_max_mm'])}, bowden 180 {f(sel['bowden, 180 deg of bend']['nominal']['L_max_mm'])}/{f(sel['bowden, 180 deg of bend']['bound']['L_max_mm'])} | eff bowden 90 {sel['bowden, 90 deg of bend']['nominal']['efficiency_at_recurring_peak']:.2f}/{sel['bowden, 90 deg of bend']['bound']['efficiency_at_recurring_peak']:.2f} open4 {sel['open, 4 idlers']['bound']['efficiency_at_recurring_peak']:.3f}")
    print("zones", {z: v["routed_mm"] for z, v in zones.items()})


if __name__ == "__main__":
    main()
