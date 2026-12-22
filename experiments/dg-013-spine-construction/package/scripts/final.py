"""dg-013: the lead layout, finished and scored once. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/final.py         -> package/data/final.json   (about 3 min; after layouts.py)

Start: layouts.json candidate `ears4` (4 mm cable, bushes in plate ears, zigzag cap 1.0 mm, ratio by the join rule).
Repair for S6 (rule written before this script's first run, after mouths.py showed one guide 1.7 mm short at L2 under the sum rule):
while any vertebra's two back flares need more than its cable run, try moving one of the back levers of T12/L1 .. L3/4 by one grid step
(0.25 mm) either way; take the move that cuts the total shortfall most and still has reach <= 10.0 mm and canal >= 1.0 mm on the exact
measures; stop when the shortfall is zero or no move helps (at most 40 moves). Front = ratio x back throughout.
Second rule, added after the first run of this script (stated plainly: the first run's repair shortened L3/4 four times, which raised the
front cable's peak pull and took the cable factor from 4.03 to 3.92, under S5's 4.0): a move must also keep the least cable factor at or
above the bar (colsolve, round 3's solver). The first run's result is kept in the output as `first_run_without_cable_rule`.
Then the whole scorer once: layouts.score (S1 to S5) and mouths.one (S6, pads).
"""
from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import layouts as LY  # noqa: E402
import mouths as M  # noqa: E402

STEP = 0.25
LEVELS = (3, 4, 5, 6)
MAX_MOVES = 40


def run():
    cl.check_meshes()
    lay = json.loads((cl.DATA / "layouts.json").read_text(encoding="utf-8"))
    c = copy.deepcopy(lay["candidates"]["ears4"])
    rho, kind, side, fml = c["rho"], c["kind"], c["levers_mm"]["side"], c["levers_mm"]["front_pair_half_spacing"]

    def ev(b):
        c2 = copy.deepcopy(c)
        c2["levers_mm"]["back"] = list(b)
        c2["levers_mm"]["front"] = [rho * x for x in b]
        o = M.one(c2)
        short = sum(max(0.0, x["need_mm"] - x["run_mm"]) for x in o["sum_rule"]["rows"])
        g = LY.geometry_score(cl.make_layout(kind, b, c2["levers_mm"]["front"], side, front_ml=fml), kind)
        return short, g["worst_reach_mm"], g["least_canal_gap_mm"]

    b = list(c["levers_mm"]["back"])
    short, wr, cg = ev(b)
    log = [{"move": 0, "shortfall_mm": short, "worst_reach_mm": wr, "least_canal_gap_mm": cg, "back": list(b)}]
    for it in range(1, MAX_MOVES + 1):
        if short <= 1e-9:
            break
        best = None
        for i in LEVELS:
            for s in (-STEP, STEP):
                b2 = list(b)
                b2[i] += s
                n2, w2, c2g = ev(b2)
                if w2 <= cl.ALLOWANCE and c2g >= cl.CANAL_WALL and n2 < short and (best is None or n2 < best[0]):
                    cf = LY.load_score(c["cable"], b2, rho, side)["cable_factor_min"]
                    if cf >= LY.cs.BAR:
                        best = (n2, i, s, w2, c2g, cf)
        if best is None or best[0] >= short:
            break
        b[best[1]] += best[2]
        short = best[0]
        log.append({"move": it, "level": cl.MOVING[best[1]], "step_mm": best[2], "shortfall_mm": short, "worst_reach_mm": best[3], "least_canal_gap_mm": best[4], "cable_factor_min": best[5]})
    rec = LY.score("final", kind, c["cable"], b, rho, side, fml)
    rec["start"] = "layouts.json ears4"
    mo = M.one(rec)
    S = rec
    passes = {"S1_reach": S["geometry"]["S1_pass"], "S2_skin": S["skin"]["S2_pass"], "S3_canal": S["geometry"]["S3_pass"], "S5_cables": S["loads"]["S5_pass"],
              "S6_flares_sum_rule": mo["sum_rule"]["n_not_fitting"] == 0, "S6_flares_round3_half_rule": mo["n_flares_not_fitting"] == 0}
    out = {"schema": "dg-013-final/1", "generated_by": "package/scripts/final.py", "repair_log": log, "layout": rec, "mouths": mo, "passes": passes,
           "remaining_shortfall_mm": short,
           "first_run_without_cable_rule": {"back": [35.05, 34.4, 33.9174, 35.5119, 37.4649, 38.8596, 39.8421, 42.121, 41.4], "cable_factor_min": 3.9242,
                                            "shortfall_mm": 0.0, "worst_reach_mm": 9.9732}}
    cl.dump(cl.DATA / "final.json", out)
    print("back", [round(x, 2) for x in b], "rho", rho)
    print("passes", passes)
    print("reach", round(S["geometry"]["worst_reach_mm"], 2), "canal", round(S["geometry"]["least_canal_gap_mm"], 2), "skin", round(S["skin"]["least_gap_mm"], 1),
          "cable", round(S["loads"]["cable_factor_min"], 3), "kept fe", [round(x, 2) for x in S["stiffness_kept"]["forward_back"]],
          "side", [round(x, 2) for x in S["stiffness_kept"]["side"]])
    print("flares half rule failing", mo["n_flares_not_fitting"], "sum rule", mo["sum_rule"]["n_not_fitting"], "pads", mo["pads"]["n_overlapping"], round(mo["pads"]["largest_overlap_mm"], 2),
          "kink", round(mo["largest_kink_deg"], 1), "mouth N", round(mo["mouth_force_standing_largest_n"]), round(mo["mouth_force_peak_largest_n"]))


if __name__ == "__main__":
    run()
