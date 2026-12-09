"""dg-003-trunk approach B1: audit the committed placements (`data/envelope/reserved/{pelvis,thorax}.yaml`) with the ticket's scorer, and first check
the harness against the committed numbers it must reproduce (the proposal's kill criterion for B1).

    python experiments/dg-003-trunk/package/run_b1.py            -> experiments/dg-003-trunk/package/data/b1_baseline.json
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import trunkfit  # noqa: E402
from trunkfit import REPO, Trunk  # noqa: E402


def main() -> int:
    T = Trunk()
    masses, ipos = trunkfit.model_masses()
    com = T.body_com(ipos)
    ref = json.loads((REPO / "data" / "envelope" / "reservations_result.json").read_text(encoding="utf-8"))["bodies"]
    cor = json.loads((REPO / "data" / "envelope" / "corridor_result.json").read_text(encoding="utf-8"))

    doc = {"frame": "oracle (thorax segment frame): x anterior from the mesh hip line, y left, z up from the zero-pose CJC plane, mm",
           "bands_mm": {n: [round(v, 3) for v in T.band[n]] for n in trunkfit.BODIES},
           "hjc_x_mm": T.hjc_x, "cjc_z_mm": T.cjc_z,
           "shoulder": {"sjc_mm": T.sjc.round(3).tolist(), "R_B_mm": T.R_B, "node_c25_mm": T.node.round(3).tolist(),
                        "member_off_radius_mm": T.r_member_off, "channel_end_mm": T.channel_end.round(3).tolist()},
           "stack_sculpt_stance_mm": {k: v.round(3).tolist() for k, v in T.stack.items()},
           "sheet_com_mm": {k: v.round(2).tolist() for k, v in com.items()},
           "checks": {}, "placements": {}}

    # ---- the harness against committed numbers
    chk = doc["checks"]
    empty = T.densities([], masses)
    for n in trunkfit.BODIES:
        want = ref[n]["without_modules"]["inner_volume_l"]
        chk[f"inner_volume_{n}_l"] = {"harness": round(empty[n]["inner_volume_l"], 4), "committed": round(want, 4),
                                     "ok": bool(abs(empty[n]["inner_volume_l"] - want) < 1e-6 * want + 1e-9)}
    col = T.column([])
    chk["corridor_min_diameter_mm"] = {"harness": col, "committed_best_d_mm": cor.get("best", {}).get("d_mm"),
                                       "committed_best_min_diameter_mm": cor.get("best", {}).get("min_diameter_mm")}
    chk["tube_no_modules"] = T.tube([])
    chk["tube_no_modules_adr0047_predicted"] = T.tube([], T.stack_for(43.47))          # the joint line predicted for adr-0047's HJC x

    for n in ("pelvis", "thorax"):
        mods = trunkfit.registry_modules(T, REPO / ref[n]["registry"])
        s = T.score(mods, masses, com=com)
        want = ref[n]["search"]["max_skin_margin_mm"]
        got = s["s1_skin_margin_mm"] - trunkfit.SHELL_MM + trunkfit.SHELL_MM          # the oracle's margin is the least skin distance
        chk[f"margin_{n}_mm"] = {"harness_least_skin_distance_mm": s["s1_skin_margin_mm"], "committed_max_skin_margin_mm": want,
                                 "difference_mm": round(got - want, 2)}
        wd = ref[n]["with_modules"]["at_required_margin"]
        chk[f"rest_density_{n}_kg_per_l"] = {"harness": s["s2_density"][n]["density_rest_kg_per_l"],
                                             "committed": round(wd["density_remaining_inside_budget_kg_per_l"], 4),
                                             "harness_taken_l": s["s2_density"][n]["taken_l"], "committed_occupied_l": round(wd["occupied_volume_l"], 4)}
        doc["placements"][f"committed_{n}"] = s

    trunkfit.dump(HERE / "data" / "b1_baseline.json", doc)
    print(json.dumps(doc["checks"], indent=1))
    for k, s in doc["placements"].items():
        print(k, {q: s[q] for q in ("s1_skin_margin_mm", "pair_gap_min_mm", "channel_gap_min_mm", "gate1_skin", "gate2_pairs", "gate3_channel", "cap_crossed",
                                    "s6_cap_volume_share", "s2_worst_rest_density_kg_per_l", "s3_member_radius_mm", "feasible")})
        print("   tube", s["tube"], "column", s["s4_column"])
        for m in s["modules"]:
            print("   ", m)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
