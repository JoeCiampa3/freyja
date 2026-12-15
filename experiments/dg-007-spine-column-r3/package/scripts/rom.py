"""dg-007 part D: human spine range of motion per level, axis and zone, T1/2 to L5/S1, against Freyja's V1 targets.

Reads package/data/rom_sources.json (hand-transcribed from inputs/literature/*.md), round 2's targets through spinelib.levels(),
round 2's leadcheck.json (walking with the bottom three levels free) and sim/benchmarks/spine_gait.json (gait model peaks at 1.4 m/s,
record 0050). Writes package/data/rom.json (schema dg-007-rom/1) and package/rom-table.md. Standard library only.
Entry point: python rom.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
REPO = HERE.parents[4]
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2 = r2path.R2_PKG
import spinelib as sl  # noqa: E402

THOR = ["T1/2", "T2/3", "T3/4", "T4/5", "T5/6", "T6/7", "T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1"]
LUMB = ["L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
LEVELS = THOR + LUMB
RIGID = LEVELS[:8]                 # T1/2..T8/9: inside the printed block
JUNC = ["T9/10", "T10/11", "T11/12", "T12/L1"]
MOVING = JUNC + LUMB
AXES = ["fe_total_deg", "flex_deg", "ext_deg", "lb_each_way_deg", "ar_each_way_deg"]
SHARE_AXES = {"flex": "flex_deg", "ext": "ext_deg", "lb": "lb_each_way_deg", "ar": "ar_each_way_deg"}
ROUND2_TWIST_EACH_WAY_T1_S1 = 33.0  # the ticket's "about 33 deg each way T1 to S1" (part B), quoted as round 2's figure
OVER = 25.0                          # % bar for flagging round 2 differences (the dispatch's 25 %)
COMPILATION_CONDITIONS = "representative values, mostly in vitro, sources not given per value"
# The json keys keep their round 1 names (`in_vivo`, shares basis `invivo` in the scripts that read them) so nothing downstream ripples;
# what each key holds is named here and written into rom.json `basis_labels`.
BASIS_LABEL = "literature shares (in vivo where it exists; junction forward/back from a mostly in-vitro compilation)"
BASIS_LABELS = {
    "in_vivo": ("literature ranges per level: in vivo where an in vivo paper prints the level (thoracic side bend and twist: Fujimori; "
                "lumbar: Widmer, Pearcy & Tibrewal); thoracic forward-plus-back bend T1/2..T12/L1, including the junction T9/10..T12/L1, from "
                "White & Panjabi 1990 Table 2-3, a compilation of representative values, mostly in vitro (tag `compilation`); every "
                "flexion/extension split unsourced or [design] (tag `unsourced`)"),
    "shares": BASIS_LABEL,
    "invivo (share basis in springs.json, spring_fit2/3.json, lead_column.json, spring_set.json)": BASIS_LABEL,
    "primary_value (differences_from_round2)": "the literature value in `in_vivo` at that level and axis; its tag there says whether it is "
                                               "primary or a compilation",
}


def r4(x):
    if isinstance(x, float):
        return round(x, 4)
    if isinstance(x, dict):
        return {k: r4(v) for k, v in x.items()}
    if isinstance(x, list):
        return [r4(v) for v in x]
    return x


def main():
    src = sl.load_json(PKG / "data" / "rom_sources.json")
    E, COND = src["entries"], src["conditions"]
    tg = sl.targets()
    v1lv = {lv["level"]: lv for lv in sl.levels("T9/10")}
    lead = sl.load_json(R2 / "data" / "leadcheck.json")
    gait = sl.load_json(REPO / "sim" / "benchmarks" / "spine_gait.json")
    rev = sl.load_json(R2 / "data" / "reversal.json")

    def ent(key, lvl):
        e = E[key]
        v = e["values"][lvl]
        fmt = e.get("values_format", "")
        if isinstance(v, list) and fmt.startswith("[mean, sd]"):
            return v[0], {"sd": v[1]}
        if isinstance(v, list):
            return v[0], {"range": [v[1], v[2]]}
        return v, None

    def ref(key):
        e = E[key]
        return f"{e['source_file']} {e['page_or_table']}"

    # ---------------------------------------------------------------------------------------------------------- in vivo, per level
    share_lumbar = tg["flexion_share_of_fe"]["lumbar"]
    share_junction = tg["flexion_share_of_fe"]["junction"]
    vivo = {a: {} for a in AXES}
    for L in LEVELS:
        if L in THOR:
            v, sr = ent("wp1990.t23_fe_total", L)
            vivo["fe_total_deg"][L] = {
                "value": v, "sd_or_range": sr, "tag": E["wp1990.t23_fe_total"]["tag"],
                "source": "White & Panjabi 1990 " + ref("wp1990.t23_fe_total") + "; a compilation, not an in vivo measurement; "
                          "combined flexion plus extension; the only per-level thoracic flexion/extension in the folder",
                "conditions": COMPILATION_CONDITIONS, "conditions_detail": COND["WP23"], "alternatives": []}
            v, sr = ent("fujimori2014.lb_one_side", L)
            a, asr = ent("wp1990.t23_lb_one_side", L)
            vivo["lb_each_way_deg"][L] = {
                "value": v, "sd_or_range": sr, "tag": "primary", "source": "Fujimori 2014 " + ref("fujimori2014.lb_one_side"),
                "conditions": COND["F14"],
                "alternatives": [{"value": a, "sd_or_range": asr, "source": "White & Panjabi 1990 Table 2-3, representative, mostly in vitro"}]}
            v, sr = ent("fujimori2012.ar_one_side", L)
            a, asr = ent("wp1990.t23_ar_one_side", L)
            alts = [{"value": a, "sd_or_range": asr, "source": "White & Panjabi 1990 Table 2-3, representative, mostly in vitro"}]
            if L == "T12/L1":
                alts.append({"value": E["round2.fujii2007_ar_one_side"]["values"][L], "sd_or_range": None,
                             "source": "Fujii 2007 via round 2 twist.py (fetch-summary)"})
            vivo["ar_each_way_deg"][L] = {"value": v, "sd_or_range": sr, "tag": "primary", "source": "Fujimori 2012 " + ref("fujimori2012.ar_one_side"),
                                          "conditions": COND["F12"], "alternatives": alts}
            share, share_src = share_junction, "round 2 junction split 60/40, [design] (targets.json flexion_share_of_fe.junction), applied to every thoracic level"
        else:
            v = E["widmer2019.fe_total"]["values"][L]
            alts = []
            for k, lab in (("wp1990.t25_fe_total_pearcy84", "Pearcy, Portek & Shepherd 1984 via White & Panjabi Table 2-5, in vivo active"),
                           ("wp1990.t25_fe_total_hayes89", "Hayes 1989 via White & Panjabi Table 2-5, in vivo active"),
                           ("wp1990.t25_fe_total_dvorak89", "Dvorak 1989 via White & Panjabi Table 2-5, in vivo passive"),
                           ("wp1990.t24_fe_total", "White & Panjabi 1990 Table 2-4, representative, mostly in vitro")):
                a, asr = ent(k, L)
                alts.append({"value": a, "sd_or_range": asr, "source": lab})
            vivo["fe_total_deg"][L] = {"value": v, "sd_or_range": None, "tag": "primary",
                                       "source": "Widmer 2019 " + ref("widmer2019.fe_total") + "; primary (review: weighted mean of 7 in vivo studies)",
                                       "conditions": COND["W19"], "alternatives": alts}
            tot, sr = ent("pearcy1984.lb_total_per_level", L)
            side_mean = (abs(E["pearcy1984.lb_right_primary"]["values"][L]) + abs(E["pearcy1984.lb_left_primary"]["values"][L])) / 2
            w, wsr = ent("wp1990.t24_lb_one_side", L)
            vivo["lb_each_way_deg"][L] = {
                "value": tot / 2, "sd_or_range": {"range": [sr["range"][0] / 2, sr["range"][1] / 2]}, "tag": "primary",
                "source": "Pearcy & Tibrewal 1984 " + ref("pearcy1984.lb_total_per_level") + ", total / 2",
                "conditions": COND["PT"],
                "alternatives": [
                    {"value": side_mean, "sd_or_range": None, "source": "Pearcy & Tibrewal 1984 Table 4, mean of |right| and |left| primary bends (as White & Panjabi Table 2-5 reads the paper)"},
                    {"value": E["widmer2019.lb_total"]["values"][L] / 2, "sd_or_range": None, "source": "Widmer 2019 Fig. 3 / 2 (pooled in vivo)"},
                    {"value": w, "sd_or_range": wsr, "source": "White & Panjabi 1990 Table 2-4, representative, mostly in vitro"}]}
            tot, sr = ent("pearcy1984.ar_total_per_level", L)
            side_mean = (abs(E["pearcy1984.ar_right_primary"]["values"][L]) + abs(E["pearcy1984.ar_left_primary"]["values"][L])) / 2
            w, wsr = ent("wp1990.t24_ar_one_side", L)
            vivo["ar_each_way_deg"][L] = {
                "value": tot / 2, "sd_or_range": {"range": [sr["range"][0] / 2, sr["range"][1] / 2]}, "tag": "primary",
                "source": "Pearcy & Tibrewal 1984 " + ref("pearcy1984.ar_total_per_level") + ", total / 2",
                "conditions": COND["PT"],
                "alternatives": [
                    {"value": side_mean, "sd_or_range": None, "source": "Pearcy & Tibrewal 1984 Table 3, mean of |right| and |left| primary twists"},
                    {"value": E["widmer2019.ar_total"]["values"][L] / 2, "sd_or_range": None, "source": "Widmer 2019 Fig. 3 / 2 (pooled in vivo)"},
                    {"value": w, "sd_or_range": wsr, "source": "White & Panjabi 1990 Table 2-4, representative, mostly in vitro"},
                    {"value": E["round2.fujii2007_ar_one_side"]["values"][L], "sd_or_range": None, "source": "Fujii 2007 via round 2 twist.py (fetch-summary)"}]}
            share = share_lumbar[L]
            share_src = ("round 2 lumbar split (targets.json flexion_share_of_fe.lumbar): Pearcy, Portek & Shepherd 1984 as quoted through Bogduk, "
                         "unsourced; that paper is not in the folder and no extract prints the split (White & Panjabi Table 2-5 and Widmer Fig. 3 give flexion plus extension only)")
        fe = vivo["fe_total_deg"][L]["value"]
        for ax, f in (("flex_deg", share), ("ext_deg", 1 - share)):
            vivo[ax][L] = {"value": fe * f, "sd_or_range": None, "tag": "unsourced",
                           "source": f"in vivo fe_total x {'flexion' if ax == 'flex_deg' else 'extension'} share {f:.3f}; the split is {share_src}",
                           "conditions": vivo["fe_total_deg"][L]["conditions"], "share": f}

    # ---------------------------------------------------------------------------------------------------------- V1 targets (round 2)
    rs = tg["ranges"]["source"]
    v1 = {a: {} for a in AXES}
    for L in MOVING:
        g = v1lv[L]
        thor = L in JUNC
        v1["fe_total_deg"][L] = {"value": g["fe_total_deg"], "tag": "fetch-summary",
                                 "source": ("Morita 2013 via the design doc (round 2 targets.json ranges.fe_total), not in the folder" if thor
                                            else "Widmer 2019 via the design doc (round 2 targets.json ranges.fe_total), not re-read in round 2")}
        sh = "junction 60/40 [design]" if thor else "lumbar split, Pearcy, Portek & Shepherd 1984 as quoted, unsourced"
        v1["flex_deg"][L] = {"value": g["flex_deg"], "tag": "unsourced", "source": f"fe_total x flexion share ({sh}); spinelib.levels() flex_deg"}
        v1["ext_deg"][L] = {"value": g["ext_deg"], "tag": "unsourced", "source": f"fe_total x (1 - flexion share) ({sh}); spinelib.levels() ext_deg"}
        v1["lb_each_way_deg"][L] = {"value": g["lb_deg"], "tag": "fetch-summary",
                                    "source": ("Fujimori 2014 'confirmed from the abstract' (round 2 targets.json ranges.lb_each_way)" if thor
                                               else "Widmer 2019 via the design doc (round 2 targets.json ranges.lb_each_way)")}
        v1["ar_each_way_deg"][L] = {"value": g["ar_deg"], "high": g["ar_high_deg"], "tag": "fetch-summary",
                                    "source": ("Fujimori 2012, not re-read in round 2 (targets.json ranges.ar_each_way); spinelib ar_deg" if thor
                                               else "Pearcy 1984 low end, Widmer high end, via the design doc (targets.json ranges.ar_each_way [low, high]); spinelib ar_deg = low, ar_high_deg = high")}
    v1_meta = {"round2_ranges_source": rs, "levels_used": "spinelib.levels('T9/10')"}

    # ---------------------------------------------------------------------------------------------------------- shares
    def val(d, L):
        return d[L]["value"]

    shares = {"moving_column": {}, "whole_t1_s1": {}}
    for name, ax in SHARE_AXES.items():
        for scope, lv in (("moving_column", MOVING), ("whole_t1_s1", LEVELS)):
            tot = sum(val(vivo[ax], L) for L in lv)
            shares[scope][name] = {L: val(vivo[ax], L) / tot for L in lv}

    # ---------------------------------------------------------------------------------------------------------- junction fe basis
    # No in vivo per-level forward/back figure for T9/10..T12/L1 is in the folder (inputs/literature/index.md: thoracic flexion and
    # extension per level only in White & Panjabi Table 2-3). For sensitivity the same table's printed limits of range are used as two
    # more bases (only what the source prints; nothing scaled). The stop floor is springs.py's stop_floor rule (the share of a forward
    # lean that exceeds a level's V1 stop must move to other levels), recomputed here on each basis.
    v1flex = [val(v1["flex_deg"], L) for L in MOVING]
    v1fe = sum(v1flex)

    def floor_on(fe_jn):
        flex = []
        for L in MOVING:
            fe = fe_jn[L] if L in JUNC else val(vivo["fe_total_deg"], L)
            flex.append(fe * vivo["flex_deg"][L]["share"])
        s = sum(flex)
        # rounded to 4 places as rom.json publishes the shares, so the representative basis reproduces springs.py's floor exactly
        sh = [round(x / s, 4) for x in flex]
        fl = {f"forward {frac * 90:g} deg lean": sum(max(0.0, q * frac * v1fe - r) for q, r in zip(sh, v1flex))
              for frac in (45 / 90, 60 / 90, 75 / 90)}
        fr = [r / (q * v1fe) for q, r in zip(sh, v1flex)]
        k = min(range(len(fr)), key=lambda i: fr[i])
        return {"junction_fe_total_deg": {L: fe_jn[L] for L in JUNC}, "flex_shares_moving_column": dict(zip(MOVING, sh)),
                "junction_flex_share_sum": sum(sh[:len(JUNC)]),
                "stop_floor_forward_deg": fl, "first_stop": {"level": MOVING[k], "pose_fraction": fr[k]}}

    wp = E["wp1990.t23_fe_total"]["values"]
    jbasis = {"representative": floor_on({L: wp[L][0] for L in JUNC}),
              "limit_low": floor_on({L: wp[L][1] for L in JUNC}),
              "limit_high": floor_on({L: wp[L][2] for L in JUNC})}
    junction_fe = {
        "in_vivo_per_level_data_in_folder": False,
        "statement": ("No in vivo per-level forward/back range for T9/10 to T12/L1 is in the folder. The basis uses White & Panjabi 1990 "
                      "Table 2-3's representative values, a compilation (representative values, mostly in vitro, sources not given per "
                      "value). The sensitivity bases use the same table's printed limits of range; they are not in vivo either."),
        "tag": E["wp1990.t23_fe_total"]["tag"], "conditions": COMPILATION_CONDITIONS, "source": ref("wp1990.t23_fe_total"),
        "flex_ext_split": {"junction": share_junction, "tag": "unsourced", "note": "round 2's 60/40 [design] split, applied to every thoracic level"},
        "bases": jbasis,
        "rule": ("flex share per moving level = fe_total x flexion share / sum over the moving column, rounded to 4 places as published; floor at a forward lean of x deg = "
                 "sum over levels of max(0, share x (x / 90) x V1 total flexion - V1 flexion stop) (springs.py stop_floor); lumbar levels "
                 "unchanged across bases"),
    }

    # ---------------------------------------------------------------------------------------------------------- zones
    zone_def = {"T1-T9 (rigid block)": RIGID, "T9-L1 (junction)": JUNC, "L1-S1 (lumbar)": LUMB, "T1-S1": LEVELS}
    tot_vivo = {ax: sum(val(vivo[ax], L) for L in LEVELS) for ax in AXES}
    zones = {}
    for z, lv in zone_def.items():
        zz = {"levels": lv}
        for ax in AXES:
            iv = sum(val(vivo[ax], L) for L in lv)
            vv = sum(val(v1[ax], L) for L in lv if L in v1[ax])
            zz[ax] = {"in_vivo": iv, "v1": vv, "given_up": iv - vv, "given_up_pct_of_t1_s1": 100 * (iv - vv) / tot_vivo[ax],
                      "in_vivo_pct_of_t1_s1": 100 * iv / tot_vivo[ax],
                      "tags": sorted({vivo[ax][L]["tag"] for L in lv})}
        zones[z] = zz
    zones["T1-T9 (rigid block)"]["note"] = ("V1 holds T1 to T9 rigid, so v1 = 0 on every axis. Part B of the ticket puts one twist joint inside the block; "
                                            "ar_t1_s1.twist_joint_needs_each_way_deg says how much twist it must add.")
    zones["T1-S1"]["note"] = "given_up here is the whole T1-S1 in vivo sum less V1's moving column sum on that axis (negative = V1 target above the in vivo sum)."

    # ---------------------------------------------------------------------------------------------------------- axial rotation T1-S1
    ar = vivo["ar_each_way_deg"]
    sum_rigid = sum(val(ar, L) for L in RIGID)
    sum_junc = sum(val(ar, L) for L in JUNC)
    sum_lumb = sum(val(ar, L) for L in LUMB)
    sum_all = sum_rigid + sum_junc + sum_lumb
    f_t1l1 = E["fujimori2012.ar_one_side_T1_L1"]["value"]
    p_lumb_tab1 = E["pearcy1984.ar_total_lumbar"]["value"] / 2
    direct_lo = f_t1l1 + p_lumb_tab1
    direct_hi = f_t1l1 + sum_lumb
    col_v1 = sum(val(v1["ar_each_way_deg"], L) for L in MOVING)
    col_v1_hi = sum(v1["ar_each_way_deg"][L]["high"] for L in MOVING)
    ar_t1_s1 = {
        "fujimori_t1_l1_direct_deg": f_t1l1,
        "fujimori_t1_l1_per_level_sum_deg": sum_rigid + sum_junc,
        "pearcy_lumbar_whole_each_way_deg": p_lumb_tab1,
        "pearcy_lumbar_right_deg": E["pearcy1984.ar_right_lumbar"]["value"],
        "pearcy_lumbar_left_deg": E["pearcy1984.ar_left_lumbar"]["value"],
        "pearcy_lumbar_per_level_sum_deg": sum_lumb,
        "t1_s1_each_way_deg": [direct_lo, direct_hi],
        "t1_s1_each_way_note": ("low = Fujimori T1-L1 measured whole (24.9) + Pearcy whole lumbar total / 2 (8 / 2); high = 24.9 + the sum of Pearcy's "
                                "per-level totals / 2. Fujimori is supine with the pelvis belted, Pearcy standing: different subjects and postures, added."),
        "t1_s1_per_level_sum_deg": sum_all,
        "round2_figure_deg": ROUND2_TWIST_EACH_WAY_T1_S1,
        "round2_figure_pct_over_primary": [100 * (ROUND2_TWIST_EACH_WAY_T1_S1 - direct_hi) / direct_hi, 100 * (ROUND2_TWIST_EACH_WAY_T1_S1 - direct_lo) / direct_lo],
        "share_t1_t9": sum_rigid / sum_all, "share_t9_s1": (sum_junc + sum_lumb) / sum_all, "share_t9_l1": sum_junc / sum_all, "share_l1_s1": sum_lumb / sum_all,
        "share_basis": "per-level sums (Fujimori 2012 Table 1 + Pearcy 1984 Table 2 / 2); see direct_minus_per_level_t1_l1_deg for the gap to the direct T1-L1 total",
        "direct_minus_per_level_t1_l1_deg": f_t1l1 - (sum_rigid + sum_junc),
        "t9_s1_per_level_sum_deg": sum_junc + sum_lumb, "t1_t9_per_level_sum_deg": sum_rigid,
        "round2_t9_s1_deg": 14.8, "round2_t9_s1_note": "round 2 spec section 2 (Fujimori 2012 T9/10..T12/L1 + Fujii 2007 lumbar, fetch-summary)",
        "column_v1_each_way_deg": col_v1, "column_v1_each_way_high_deg": col_v1_hi,
        "twist_joint_needs_each_way_deg": [direct_lo - col_v1, direct_hi - col_v1],
        "twist_joint_needs_note": "T1-S1 each way (low, high) less the moving column's own V1 twist (spinelib ar_deg, the low targets); with T1 to T9 rigid the joint in the block carries the rest",
    }

    # ---------------------------------------------------------------------------------------------------------- walking
    cr = E["crosbie1997.peak_to_peak"]
    w_vivo = {"conditions": COND["CR"], "source": "Crosbie, Vachalathiti & Smith 1997 " + cr["page_or_table"] + " (crosbie-1997.md)", "tag": "primary",
              "regions": {}}
    for reg, d in cr["values"].items():
        w_vivo["regions"][reg] = {ax: {"peak_to_peak_deg": m, "sd_deg": s, "each_way_if_symmetric_deg": m / 2} for ax, (m, s) in d.items()}
    w_vivo["each_way_note"] = "each_way_if_symmetric = peak-to-peak / 2: an inference (the paper prints no per-direction peaks), not a measurement"
    w_vivo["thorax_pelvis_round2"] = {"peak_to_peak_deg": E["round2.s12_thorax_pelvis_walk_pp"]["values"],
                                      "each_way_deg": {k: v / 2 for k, v in E["round2.s12_thorax_pelvis_walk_pp"]["values"].items()},
                                      "tag": "fetch-summary", "source": E["round2.s12_thorax_pelvis_walk_pp"]["source_file"] + " " + E["round2.s12_thorax_pelvis_walk_pp"]["page_or_table"]}
    t14 = gait["table"]["1.4"]
    model = {"source": "sim/benchmarks/spine_gait.json table['1.4'] (record 0050: 1.4 m/s is the only sizing walk); " + gait["statistic"],
             "note": ("The model has two trunk joints: lsj (lumbosacral) and tj (thoracolumbar). tj barely moves (fe 0.4 deg, lat and ax 0), so lsj carries "
                      "the whole trunk-to-pelvis motion. Peaks are one-way magnitudes over a stride; lsj fe may include a standing lean (leadcheck note)."),
             "modes": {}}
    for mode, d in t14.items():
        model["modes"][mode] = {j: d[j]["peak_angle_deg"] for j in ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "tj_lat", "tj_ax")}
        model["modes"][mode]["strides"] = d["strides"]
        rv = rev["modes"][mode]["peak_angle_deg"]
        model["modes"][mode]["matches_reversal_json"] = (rv["flexion_lsj"] == d["lsj_fe"]["peak_angle_deg"] and rv["side_bend_lsj"] == d["lsj_lat"]["peak_angle_deg"]
                                                         and rv["twist_lsj"] == d["lsj_ax"]["peak_angle_deg"])
    flr = lead["job1_walking_sealed"]["free_level_ranges"]
    free = flr["free_levels"]
    tw_lo = sum(val(v1["ar_each_way_deg"], L) for L in free)
    tw_hi = sum(v1["ar_each_way_deg"][L]["high"] for L in free)
    ax_p95 = [model["modes"][m]["lsj_ax"]["p95"] for m in model["modes"]]
    lat_p95 = [model["modes"][m]["lsj_lat"]["p95"] for m in model["modes"]]
    wv1 = {"source": "experiments/dg-006-spine-column-r2/package/data/leadcheck.json job1_walking_sealed.free_level_ranges",
           "free_levels": free, "sealed_levels": [L for L in MOVING if L not in free],
           "forward_deg": flr["three"]["forward_deg"], "back_deg": flr["three"]["back_deg"], "side_each_way_deg": flr["three"]["side_each_way_deg"],
           "twist_each_way_free_levels_deg": tw_lo, "twist_each_way_free_levels_high_deg": tw_hi,
           "twist_note": "sum of the three free levels' V1 twist targets (spinelib ar_deg low, ar_high_deg high); the block twist joint of part B comes on top if it is left free in walking (not decided)",
           "model_side_p95_max_deg": max(lat_p95), "covers_model_side_p95": flr["three"]["side_each_way_deg"] >= max(lat_p95),
           "model_twist_p95_range_deg": [min(ax_p95), max(ax_p95)], "covers_model_twist_p95_with_free_levels_only": tw_lo >= max(ax_p95),
           "criterion": "covers = V1 range each way >= the gait model's largest p95 peak across the three modes at 1.4 m/s"}
    walking = {"in_vivo": w_vivo, "model": model, "v1": wv1}

    # ---------------------------------------------------------------------------------------------------------- differences
    diffs = []
    for L in MOVING:
        for ax in ("fe_total_deg", "lb_each_way_deg", "ar_each_way_deg"):
            p = val(vivo[ax], L)
            r = val(v1[ax], L)
            diffs.append({"level": L, "axis": ax, "round2_value": r, "primary_value": p, "pct": 100 * (r - p) / p,
                          "over_25pct": abs(100 * (r - p) / p) > OVER, "literature_tag": vivo[ax][L]["tag"]})
        p = val(vivo["ar_each_way_deg"], L)
        r = v1["ar_each_way_deg"][L]["high"]
        if r != val(v1["ar_each_way_deg"], L):
            diffs.append({"level": L, "axis": "ar_each_way_deg_high", "round2_value": r, "primary_value": p, "pct": 100 * (r - p) / p,
                          "over_25pct": abs(100 * (r - p) / p) > OVER, "literature_tag": vivo["ar_each_way_deg"][L]["tag"]})
        fj = E["round2.fujii2007_ar_one_side"]["values"].get(L)
        if fj is not None and L != "T12/L1":
            diffs.append({"level": L, "axis": "ar_each_way_deg_twist_py_fujii", "round2_value": fj, "primary_value": p, "pct": 100 * (fj - p) / p,
                          "over_25pct": abs(100 * (fj - p) / p) > OVER, "literature_tag": vivo["ar_each_way_deg"][L]["tag"]})

    gaps = [
        "Thoracic flexion and extension per level: no in vivo source in the folder. The only per-level figures are White & Panjabi 1990 Table 2-3, combined flexion plus extension, 'representative' values, mostly in vitro, sources not given per value. Round 2's Morita 2013 values (fetch-summary) are not in the folder.",
        "Flexion versus extension split, every level: unsourced. Lumbar: Pearcy, Portek & Shepherd 1984 (Spine 9:294) is not in the folder; White & Panjabi Table 2-5 and Widmer Fig. 3 print flexion plus extension only, so round 2's lumbar shares are kept, tagged unsourced. Thoracic: round 2's 60/40 [design] split is applied, unsourced.",
        "Thoracic in vivo values are supine on a CT table (Fujimori 2012 with the pelvis belted; 2014 with no fixation stated), not standing; lumbar in vivo values (Pearcy & Tibrewal) are standing, whole degrees, n = 10 males.",
        "Fujii 2007 and Morita 2013 (round 2's lumbar twist and thoracic bend sources) are not in the folder; their values stay fetch-summary.",
        "Walking per level: no source. Crosbie 1997 gives peak-to-peak per region (lower thoracic, lumbar, pelvis) at 1.3 m/s only; no per-direction peaks, nothing at 1.4 m/s, nothing per level.",
        "Walking thorax-to-pelvis twist ({} deg peak-to-peak) is round 2's fetch-summary S12 figure; no primary source in the folder.".format(
            " and ".join(f"{v:g}" for v in E["round2.s12_thorax_pelvis_walk_pp"]["values"].values())),
        "The ticket's 'about 33 deg each way T1 to S1' twist figure has no source in round 2's package (searched); the primary sources give the range in ar_t1_s1.t1_s1_each_way_deg.",
        f"Fujimori's direct T1-L1 twist ({f_t1l1:g} deg) exceeds the sum of its own per-level values ({sum_rigid + sum_junc:.1f} deg); Pearcy's whole-lumbar twist total "
        f"({2 * p_lumb_tab1:g} deg) is below the sum of its per-level totals ({2 * sum_lumb:.1f} deg). Neither paper resolves the gap; both bounds are carried.",
    ]

    pps = {L: 100 * (E["wp1990.t25_fe_total_pearcy84"]["values"][L][0] - val(vivo["fe_total_deg"], L)) / val(vivo["fe_total_deg"], L) for L in LUMB}
    out = {"lumbar_fe_pps_over_widmer_pct": pps, "basis_labels": BASIS_LABELS, "basis_label": BASIS_LABEL, "junction_fe_basis": junction_fe,
           "schema": "dg-007-rom/1", "levels": LEVELS, "in_vivo": vivo, "v1_target": v1, "v1_target_meta": v1_meta, "shares": shares,
           "zones": zones, "ar_t1_s1": ar_t1_s1, "walking": walking, "differences_from_round2": diffs,
           "differences_rule": f"pct = (round 2 - literature) / literature x 100 (the literature value is in the key primary_value; its tag, primary or compilation, in literature_tag); over_25pct when |pct| > {OVER:g}. flex/ext rows are omitted: both sides use the same unsourced split, so their pct equals fe_total's.",
           "gaps": gaps}
    out = r4(out)
    (PKG / "data" / "rom.json").write_text(json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    (PKG / "rom-table.md").write_text(render(out), encoding="utf-8", newline="\n")
    return out


# ---------------------------------------------------------------------------------------------------------------------- markdown
SHORT = {"White & Panjabi 1990": "W&P 1990", "Fujimori 2014": "Fujimori 2014", "Fujimori 2012": "Fujimori 2012", "Widmer 2019": "Widmer 2019",
         "Pearcy & Tibrewal 1984": "Pearcy & Tibrewal 1984"}
COND_SHORT = {"Fujimori 2012": "Table 1; in vivo, supine CT, pelvis belted, n 13",
              "Fujimori 2014": "Table 1; in vivo, supine CT, n 15",
              "W&P 1990": "Table 2-3; representative, mostly in vitro",
              "Widmer 2019": "Fig. 3; review, pooled in vivo means",
              "Pearcy & Tibrewal 1984": "Table 2 / 2; in vivo, standing, n 10, whole deg"}


def f(x, n=1):
    return "-" if x is None else f"{x:.{n}f}"


def short_src(s):
    for k, v in SHORT.items():
        if s.startswith(k):
            return f"{v}, {COND_SHORT[v]}"
    return s


def render(d):
    L = d["levels"]
    vivo, v1, z, ar, w = d["in_vivo"], d["v1_target"], d["zones"], d["ar_t1_s1"], d["walking"]
    rb = z["T1-T9 (rigid block)"]
    big = [x for x in d["differences_from_round2"] if x["over_25pct"]]
    jb = d["junction_fe_basis"]
    jr, jl, jh = (jb["bases"][k] for k in ("representative", "limit_low", "limit_high"))
    k75 = "forward 75 deg lean"
    lines = ["# Spine range of motion: human literature against Freyja V1 (dg-007 part D)", "",
             "Generated by `package/scripts/rom.py` from `package/data/rom_sources.json` (transcribed from `inputs/literature/`) and round 2's",
             "targets. Every number here is in `package/data/rom.json`; key names are given in brackets. Degrees. 'Each way' means to one side",
             "from neutral. Neck out of scope.", "",
             f"The basis is {d['basis_label']} (`basis_labels`). The json keeps its key names (`in_vivo`, share basis `invivo`) so the scripts "
             "that read it do not change; the Tag column says which rows are in vivo (`primary`), a compilation (`compilation`) or unsourced.", "",
             "## What the table says", ""]
    ax_lab = [("fe_total_deg", "forward plus back bend"), ("lb_each_way_deg", "side bend each way"), ("ar_each_way_deg", "twist each way")]
    gu = "; ".join(f"{lab} {f(rb[a]['given_up'])} deg ({f(rb[a]['given_up_pct_of_t1_s1'], 0)} % of T1-S1)" for a, lab in ax_lab)
    lines += [
        f"- T1 to T9 rigid gives up, against the human T1-S1 sum: {gu} (`zones.T1-T9 (rigid block).<axis>.given_up`, `given_up_pct_of_t1_s1`).",
        f"- Twist: the human T1-S1 range is {f(ar['t1_s1_each_way_deg'][0])} to {f(ar['t1_s1_each_way_deg'][1])} deg each way from the primary sources "
        f"(Fujimori T1-L1 {f(ar['fujimori_t1_l1_direct_deg'])} + Pearcy lumbar), not round 2's {f(ar['round2_figure_deg'], 0)}; {f(ar['share_t1_t9'] * 100, 0)} % of it lies in T1-T9, "
        f"{f(ar['share_t9_s1'] * 100, 0)} % in T9-S1 (`ar_t1_s1`).",
        f"- The block's twist joint must add {f(ar['twist_joint_needs_each_way_deg'][0])} to {f(ar['twist_joint_needs_each_way_deg'][1])} deg each way on top of the moving column's own "
        f"{f(ar['column_v1_each_way_deg'])} deg (`ar_t1_s1.twist_joint_needs_each_way_deg`).",
        f"- Junction forward-plus-back bend (T9/10 to T12/L1): no in vivo per-level figure is in the folder. The table uses White & Panjabi's "
        f"Table 2-3 ({jb['conditions']}; tag `{jb['tag']}`), split 60/40 into forward and back by an unsourced [design] rule. On the same "
        f"table's printed limits the junction's share of forward bend in the moving column runs {f(jl['junction_flex_share_sum'] * 100, 0)} to "
        f"{f(jh['junction_flex_share_sum'] * 100, 0)} % (representative {f(jr['junction_flex_share_sum'] * 100, 0)} %), and the stop floor at a "
        f"forward 75 deg lean {f(jl['stop_floor_forward_deg'][k75], 2)} to {f(jh['stop_floor_forward_deg'][k75], 2)} deg (representative "
        f"{f(jr['stop_floor_forward_deg'][k75], 2)}) (`junction_fe_basis`).",
        f"- Round 2's targets differ from the literature numbers by more than 25 % at {len(big)} level-axis entries. The big ones: junction forward-plus-back bend "
        f"(round 2 used Morita 2013, {', '.join(f(x['pct'], 0) + ' %' for x in big if x['axis'] == 'fe_total_deg')} against White & Panjabi's representative values, a mostly in vitro compilation), "
        f"lumbar side bend at L4/5 and L5/S1, and round 2's high twist targets and Fujii values against Pearcy (`differences_from_round2`).",
        "- Thoracic side bend and twist match round 2 exactly (round 2 used Fujimori too). Lumbar forward-plus-back bend matches Widmer 2019 exactly; "
        f"Pearcy, Portek & Shepherd's in vivo sums (via White & Panjabi Table 2-5) differ from it by {f(min(d['lumbar_fe_pps_over_widmer_pct'].values()), 0)} to "
        f"+{f(max(d['lumbar_fe_pps_over_widmer_pct'].values()), 0)} % per level (`lumbar_fe_pps_over_widmer_pct`).",
        f"- Walking: the gait model twists the trunk {f(w['v1']['model_twist_p95_range_deg'][0])} to {f(w['v1']['model_twist_p95_range_deg'][1])} deg (p95, each way) at 1.4 m/s; "
        f"V1's three free levels give {f(w['v1']['twist_each_way_free_levels_deg'])} deg; humans (Crosbie, 1.3 m/s) twist {f(w['in_vivo']['regions']['lumbar']['ar']['peak_to_peak_deg'])} deg "
        "peak-to-peak at the lumbar segment.",
        "- Not sourced: the flexion/extension split at every level, thoracic flexion/extension in vivo (only a mostly in vitro compilation), any per-level walking "
        "data, and the 33 deg twist figure (`gaps`).", ""]

    def axis_table(ax, title, note):
        out = [f"## {title}", "", note, "",
               "| Level | Literature | Range or SD | Source and conditions | Tag | V1 target | V1 - literature | % |", "|---|---|---|---|---|---|---|---|"]
        for lv in L:
            e = vivo[ax][lv]
            sr = e.get("sd_or_range")
            srs = "-" if not sr else (f"SD {f(sr['sd'])}" if "sd" in sr else f"{f(sr['range'][0])} to {f(sr['range'][1])}")
            src = short_src(e["source"]) if ax not in ("flex_deg", "ext_deg") else f"fe_total x {f(e['share'], 3)} ({'flexion' if ax == 'flex_deg' else 'extension'} share)"
            if lv in v1[ax]:
                t = v1[ax][lv]["value"]
                tv = f(t, 2) + (f" (high {f(v1[ax][lv]['high'], 1)})" if "high" in v1[ax][lv] and v1[ax][lv]["high"] != t else "")
                dif, pct = f(t - e["value"], 2), f(100 * (t - e["value"]) / e["value"], 0)
            else:
                tv, dif, pct = "0 (rigid)", f(-e["value"], 2), "-100"
            out.append(f"| {lv} | {f(e['value'], 2)} | {srs} | {src} | {e['tag']} | {tv} | {dif} | {pct} |")
        return out + [""]

    lines += axis_table("fe_total_deg", "Forward plus back bend, total per level (`in_vivo.fe_total_deg`)",
                        "Thoracic: White & Panjabi Table 2-3, the only per-level thoracic figure in the folder (combined, representative, mostly in vitro; "
                        "tag `compilation`, not in vivo). "
                        "Lumbar: Widmer 2019 pooled in vivo means; alternatives (Pearcy, Portek & Shepherd, Hayes, Dvorak, W&P Table 2-4) are in rom.json.")
    lines += axis_table("flex_deg", "Forward bend per level (`in_vivo.flex_deg`)",
                        "Total times a flexion share that has no source: round 2's lumbar shares (Pearcy, Portek & Shepherd as quoted, not in the folder) and a 60/40 [design] split elsewhere.")
    lines += axis_table("ext_deg", "Back bend per level (`in_vivo.ext_deg`)", "Total times (1 - flexion share), as above.")
    lines += axis_table("lb_each_way_deg", "Side bend each way (`in_vivo.lb_each_way_deg`)",
                        "Thoracic: Fujimori 2014 (supine). Lumbar: Pearcy & Tibrewal 1984 Table 2 total / 2 (standing). Range column: SD (Fujimori) or the subjects' range / 2 (Pearcy).")
    lines += axis_table("ar_each_way_deg", "Twist each way (`in_vivo.ar_each_way_deg`)",
                        "Thoracic: Fujimori 2012 (supine, pelvis belted). Lumbar: Pearcy & Tibrewal 1984 Table 2 total / 2 (standing). V1's lumbar target is round 2's low value; its high value is in brackets.")

    lines += ["## Zones (`zones`)", "", "Sums of the per-level values (key `in_vivo`: the literature values, tags in the last column). "
              "'Given up' = literature less V1 on that axis; % is of the T1-S1 literature sum.", "",
              "| Zone | Axis | Literature | V1 | Given up | Given up, % of T1-S1 | Literature, % of T1-S1 | Tags |", "|---|---|---|---|---|---|---|---|"]
    for zn, zd in z.items():
        for ax in AXES:
            e = zd[ax]
            lines.append(f"| {zn} | {ax} | {f(e['in_vivo'])} | {f(e['v1'])} | {f(e['given_up'])} | {f(e['given_up_pct_of_t1_s1'], 0)} | {f(e['in_vivo_pct_of_t1_s1'], 0)} | {', '.join(e['tags'])} |")
    neg = [f"{zn} {ax}" for zn, zd in z.items() for ax in AXES if zd[ax]["given_up"] < 0]
    lines += ["", "Negative 'given up' means the V1 target is above the literature sum: " + ("; ".join(neg) if neg else "none") + ".", ""]

    lines += ["## Twist, T1 to S1 (`ar_t1_s1`)", "", "| Quantity | Degrees each way | Key |", "|---|---|---|",
              f"| Fujimori 2012, T1-L1 measured whole | {f(ar['fujimori_t1_l1_direct_deg'])} | fujimori_t1_l1_direct_deg |",
              f"| Fujimori 2012, sum of its per-level values T1/2..T12/L1 | {f(ar['fujimori_t1_l1_per_level_sum_deg'])} | fujimori_t1_l1_per_level_sum_deg |",
              f"| Pearcy & Tibrewal 1984, whole lumbar total / 2 (right {f(ar['pearcy_lumbar_right_deg'], 0)}, left {f(ar['pearcy_lumbar_left_deg'], 0)}) | {f(ar['pearcy_lumbar_whole_each_way_deg'])} | pearcy_lumbar_whole_each_way_deg |",
              f"| Pearcy & Tibrewal 1984, sum of per-level totals / 2 | {f(ar['pearcy_lumbar_per_level_sum_deg'])} | pearcy_lumbar_per_level_sum_deg |",
              f"| T1-S1, primary, low to high | {f(ar['t1_s1_each_way_deg'][0])} to {f(ar['t1_s1_each_way_deg'][1])} | t1_s1_each_way_deg |",
              f"| Round 2's figure | {f(ar['round2_figure_deg'])} ({f(ar['round2_figure_pct_over_primary'][0], 0)} to {f(ar['round2_figure_pct_over_primary'][1], 0)} % above) | round2_figure_deg |",
              f"| T1-T9 per-level sum (share) | {f(ar['t1_t9_per_level_sum_deg'])} ({f(ar['share_t1_t9'] * 100, 0)} %) | t1_t9_per_level_sum_deg, share_t1_t9 |",
              f"| T9-S1 per-level sum (share) | {f(ar['t9_s1_per_level_sum_deg'])} ({f(ar['share_t9_s1'] * 100, 0)} %); round 2 said {f(ar['round2_t9_s1_deg'])} | t9_s1_per_level_sum_deg, share_t9_s1 |",
              f"| Moving column's own V1 twist (low / high targets) | {f(ar['column_v1_each_way_deg'])} / {f(ar['column_v1_each_way_high_deg'])} | column_v1_each_way_deg |",
              f"| Twist joint in the block must add | {f(ar['twist_joint_needs_each_way_deg'][0])} to {f(ar['twist_joint_needs_each_way_deg'][1])} | twist_joint_needs_each_way_deg |",
              "", "Fujimori is supine with the pelvis belted, Pearcy standing; the sum adds different subjects and postures.", ""]

    wi, wm, wv = w["in_vivo"], w["model"], w["v1"]
    lines += ["## Walking (`walking`)", "",
              "Human: Crosbie 1997 Table 2, 108 adults at 1.3 m/s, peak-to-peak over the gait cycle (each way = half, an inference). "
              "Gait model: `sim/benchmarks/spine_gait.json` at 1.4 m/s, one-way peaks over a stride, all trunk motion at the lumbosacral joint. "
              "V1: round 2 leadcheck, bottom three levels free, the rest sealed.", "",
              "| Axis | Human lower thoracic, p-p (SD) | Human lumbar, p-p (SD) | Human pelvis, p-p (SD) | Model lsj p95, by mode (median) | V1 each way |", "|---|---|---|---|---|---|"]
    R = wi["regions"]
    for ax, mj, vtxt in (("lb", "lsj_lat", f"{f(wv['side_each_way_deg'])}"),
                         ("fe", "lsj_fe", f"forward {f(wv['forward_deg'])} / back {f(wv['back_deg'])}"),
                         ("ar", "lsj_ax", f"{f(wv['twist_each_way_free_levels_deg'])} (high {f(wv['twist_each_way_free_levels_high_deg'])}) + block joint")):
        hm = "; ".join(f"{m} {f(wm['modes'][m][mj]['p95'], 2)} ({f(wm['modes'][m][mj]['median'], 2)})" for m in wm["modes"])
        hv = " | ".join(f"{f(R[r][ax]['peak_to_peak_deg'])} ({f(R[r][ax]['sd_deg'])})" for r in ("lower_thoracic", "lumbar", "pelvis"))
        lines.append(f"| {ax} | {hv} | {hm} | {vtxt} |")
    tp = wi["thorax_pelvis_round2"]
    lines += ["",
              f"- Thorax-to-pelvis twist in walking, round 2's figure (fetch-summary): {', '.join(f'{v:g}' + ' deg each way at ' + k for k, v in tp['each_way_deg'].items())}.",
              f"- V1 covers the model's side-bend p95 ({f(wv['model_side_p95_max_deg'], 2)} deg): {'yes' if wv['covers_model_side_p95'] else 'no'}. "
              f"V1's free levels alone cover the model's twist p95 ({f(wv['model_twist_p95_range_deg'][1], 2)} deg): {'yes' if wv['covers_model_twist_p95_with_free_levels_only'] else 'no'} "
              f"(criterion: `walking.v1.criterion`).",
              "- The model's lumbosacral forward peak may include a standing lean, so the forward comparison is indicative only.", ""]

    lines += ["## Junction forward-plus-back bend: basis and sensitivity (`junction_fe_basis`)", "", jb["statement"], "",
              "| Basis (White & Panjabi Table 2-3) | T9/10 | T10/11 | T11/12 | T12/L1 | Junction share of forward bend, % | First level on its stop (pose fraction) | "
              "Stop floor, forward 45 / 60 / 75 deg lean, deg |", "|---|---|---|---|---|---|---|---|"]
    for nm, b in jb["bases"].items():
        lines.append(f"| {nm.replace('_', ' ')} | " + " | ".join(f(b["junction_fe_total_deg"][x], 0) for x in ("T9/10", "T10/11", "T11/12", "T12/L1"))
                     + f" | {f(b['junction_flex_share_sum'] * 100, 1)} | {b['first_stop']['level']} ({f(b['first_stop']['pose_fraction'], 4)}) | "
                     + " / ".join(f(v, 2) for v in b["stop_floor_forward_deg"].values()) + " |")
    lines += ["", f"Rule: {jb['rule']}. Split: {jb['flex_ext_split']['note']} (tag {jb['flex_ext_split']['tag']}).", ""]
    lines += ["## Round 2 targets more than 25 % off the literature value (`differences_from_round2`, over_25pct)", "",
              "| Level | Axis | Round 2 | Literature | Tag | % |", "|---|---|---|---|---|---|"]
    for x in big:
        lines.append(f"| {x['level']} | {x['axis']} | {f(x['round2_value'], 2)} | {f(x['primary_value'], 2)} | {x['literature_tag']} | {f(x['pct'], 0)} |")
    lines += ["", d["differences_rule"], "", "## Not sourced (`gaps`)", ""] + [f"- {g}" for g in d["gaps"]] + [""]
    return "\n".join(lines)


if __name__ == "__main__":
    main()
