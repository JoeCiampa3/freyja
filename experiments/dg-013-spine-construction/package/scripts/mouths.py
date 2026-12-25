"""dg-013: mouths, flares, mouth forces and stop-pad clearance on a layout (problem 5; A10). Entry point:

    python experiments/dg-013-spine-construction/package/scripts/mouths.py        -> package/data/mouths.json  (about 20 s; run after layouts.py)

Round 3's own routing (vendored detail_route.routing: bisected mouths, the six range poses per level, set-back rule) is rerun on each
candidate's tube positions; only the positions, the cable's bend radius and the tensions change. Nothing else is re-chosen.
  flare    the curved guide a mouth needs so the cable never bends tighter than the cable's bend radius: length Rc sin(kink); room =
           half the cable's run inside that vertebra (round 3's rule)
  sum rule a second reading of the room [design, this goal]: the two flares inside one vertebra (from its top mouth and its bottom
           mouth) may share that vertebra's whole cable run in any split, so the test is flare_top + flare_bottom <= run. Round 3's
           half-and-half rule is reported first; the sum rule beside it. With ears the guide between the two ears is one part, so the
           split is free.
  force    mouth side force per cable = T 2 sin(kink / 2): standing (preload, rest kink) and peak (largest group tension, worst kink)
  pads     plan clearance from the spinous stop pad backing to the back bosses (round 3's pad_plan_clearance with this boss radius)
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import layouts as LY  # noqa: E402
import detail_route as RT  # noqa: E402
import detail as DT  # noqa: E402

NAMES = ["r3", "ears4", "ears3", "ears2x2"]


def one(c):
    det = cl.detail()
    fit_rows = det["pivot_fit"]["levels"]
    shifts = [r["chosen"]["ap_mm"] for r in fit_rows]
    lev = c["levers_mm"]
    L = cl.make_layout(c["kind"], lev["back"], lev["front"], lev["side"], front_ml=lev["front_pair_half_spacing"], back_ml=lev.get("back_pair_half_spacing", 9.0))
    pos = [{tn: [L[lv][tn]["ap"], L[lv][tn]["ml"]] for tn in cl.TENDONS} for lv in cl.MOVING]
    old_tp, old_rc = RT.tendon_positions, RT.RC
    RT.tendon_positions = lambda lay, sh, side: pos
    RT.RC = c["cable_data"]["bend_radius_mm"]
    try:
        ten = {"preload": c["loads"]["preload_n"], "peak": c["loads"]["peak_tension_n"]}
        rt = RT.routing({"back": lev["back"], "front": lev["front"]}, shifts, lev["side"], fit_rows, ten)
        bu = RT.bushes(rt, ten)
    finally:
        RT.tendon_positions, RT.RC = old_tp, old_rc
    per = c["cable_data"]["per_position"]
    K = cl.KINDS[c["kind"]]
    pa = det["pads"]
    pads = DT.pad_plan_clearance(rt, pa, {"od_mm": 2 * K["r_end"] - 2 * RT.TUBE_WALL})     # pad_plan_clearance adds TUBE_WALL to od / 2: pass r_end
    rows = []
    for r in rt["rows"]:
        for tn, t in r["tendons"].items():
            rows.append({"level": r["level"], "tendon": tn, "largest_kink_deg": t["largest_kink_deg"], "rest_kink_deg": max(t["poses"]["rest"]["kink_upper_deg"], t["poses"]["rest"]["kink_lower_deg"]),
                         "flare_upper_mm": t["flare_upper_mm"], "room_upper_mm": t["flare_room_upper_mm"], "flare_lower_mm": t["flare_lower_mm"],
                         "room_lower_mm": t["flare_room_lower_mm"], "fits": t["flare_fits"], "least_free_cable_mm": t["least_gap_mm"]})
    # sum rule per vertebra (below level i - 1, above level i) and tendon
    by = {(r["level"], r["tendon"]): r for r in rows}
    sums = []
    for k in range(1, len(cl.MOVING)):
        for tn in cl.TENDONS:
            up, lo = by[(cl.MOVING[k - 1], tn)], by[(cl.MOVING[k], tn)]
            run_ = 2 * lo["room_upper_mm"]
            need = up["flare_lower_mm"] + lo["flare_upper_mm"]
            sums.append({"vertebra": cl.VERTS[k], "tendon": tn, "need_mm": need, "run_mm": run_, "fits": need <= run_})
    forces = [{"level": x["level"], "tendon": x["tendon"], "standing_n": x["force_standing_n"] / per, "peak_n": x["force_peak_n"] / per} for x in bu["rows"]]
    return {"bend_radius_mm": c["cable_data"]["bend_radius_mm"], "largest_kink_deg": rt["largest_kink_deg"], "largest_flare_length_mm": rt["largest_flare_length_mm"],
            "flares_not_fitting": rt["flares_not_fitting"], "n_flares_not_fitting": len(rt["flares_not_fitting"]),
            "sum_rule": {"rows": sums, "not_fitting": [x for x in sums if not x["fits"]], "n_not_fitting": sum(1 for x in sums if not x["fits"])},
            "worst_capstan": rt["worst_capstan"], "least_free_cable_mm": rt["least_gap_mm"], "setback_mm": rt.get("setback_mm"),
            "mouth_force_standing_largest_n": max(f["standing_n"] for f in forces), "mouth_force_peak_largest_n": max(f["peak_n"] for f in forces),
            "mouth_force_peak_at": max(forces, key=lambda f: f["peak_n"]), "mouth_force_standing_at": max(forces, key=lambda f: f["standing_n"]),
            "rows": rows, "forces": forces,
            "pads": {"rows": pads, "n_overlapping": sum(1 for p in pads if p["clearance_to_back_boss_mm"] < 0),
                     "largest_overlap_mm": max(0.0, -min(p["clearance_to_back_boss_mm"] for p in pads))}}


def run():
    cl.check_meshes()
    lay = json.loads((cl.DATA / "layouts.json").read_text(encoding="utf-8"))
    out = {"schema": "dg-013-mouths/1", "generated_by": "package/scripts/mouths.py", "candidates": {}}
    for n in NAMES:
        out["candidates"][n] = o = one(lay["candidates"][n])
        print(n, "kink", round(o["largest_kink_deg"], 1), "flares failing", o["n_flares_not_fitting"], [(f["level"], f["tendon"], round(f["kink_deg"], 1)) for f in o["flares_not_fitting"]],
              "sum-rule failing", o["sum_rule"]["n_not_fitting"], [(x["vertebra"], x["tendon"], round(x["need_mm"] - x["run_mm"], 1)) for x in o["sum_rule"]["not_fitting"]], "mouth N", round(o["mouth_force_standing_largest_n"]), round(o["mouth_force_peak_largest_n"]), "pads overlapping", o["pads"]["n_overlapping"],
              round(o["pads"]["largest_overlap_mm"], 2), "capstan", round(o["worst_capstan"]["loss_high_mu"], 3), "free", round(o["least_free_cable_mm"], 2))
    out["zigzag_caps"] = {}
    for name, caps in lay.get("zigzag_caps", {}).items():
        base = lay["candidates"][name]
        out["zigzag_caps"][name] = {}
        for cap, j in caps.items():
            c = json.loads(json.dumps(base))
            c["levers_mm"] = {"back": j["back"], "front": j["front"], "side": j["side"], "front_pair_half_spacing": j["front_ml"]}
            o = one(c)
            out["zigzag_caps"][name][cap] = {"largest_kink_deg": o["largest_kink_deg"], "n_flares_not_fitting": o["n_flares_not_fitting"],
                                             "n_sum_rule_not_fitting": o["sum_rule"]["n_not_fitting"], "least_forward_back_kept": j["least_forward_back_kept"]}
            print("  cap", name, cap, out["zigzag_caps"][name][cap])
    cl.dump(cl.DATA / "mouths.json", out)


if __name__ == "__main__":
    run()
