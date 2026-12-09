"""dg-003-trunk approach B4: what a spine tube through the thorax costs the all-thorax reservation.

For each tube radius R along the whole sculpt-stance joint line (LJC to CJC), the best mirror-symmetric arrangement of three modules that stays in the
thorax and leaves the tube free (plus the cap and member gates), searched as in `search.py`, polished and scored exactly as in `run_candidates.py`.
R = 28 mm is the gates' value (the committed corridor's 56 mm diameter); the smaller radii show the trade. Needs `search.py fields` first.

    python experiments/dg-003-trunk/package/run_tube.py   -> package/data/tube_trade.json
"""
from __future__ import annotations

import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import run_candidates  # noqa: E402
import search  # noqa: E402
import trunkfit  # noqa: E402

RADII = (0.0, 8.0, 12.0, 16.0, 20.0, 24.0, 28.0)


def main() -> int:
    T = run_candidates.trunk()
    jobs = []
    for R in RADII:
        search.TUBE_R = R
        s1 = search.search_s1(T)
        s2 = search.search_s2(T)
        best = None
        for k, v in s1.items():
            g, b0, b1, a0, a1 = k.split("|")
            if g == "g3_full_tube" and b0 == b1 == "thorax" and (best is None or v["coarse_margin_mm"] > best[2]["coarse_margin_mm"]):
                best = (f"R {R:g}: S1 thorax mid + thorax pair, axes {a0}/{a1}", {"mid": v["mid"], "pair": v["pair"]}, v)
        if best:
            jobs.append((best[0], f"g3_full_tube@{R:g}", best[1], True))
        v = s2.get("g3_full_tube|thorax+thorax+thorax")
        if v:
            jobs.append((f"R {R:g}: S2 midline thorax x3, axes {'/'.join(m['axis'] for m in v['modules'])}", f"g3_full_tube@{R:g}", {"modules": v["modules"]}, True))
    with ProcessPoolExecutor(max_workers=4) as ex:
        res = list(ex.map(run_candidates.work, jobs))
    rows = []
    for (name, gate, _, _), s in zip(jobs, res):
        R = float(gate.split("@")[1])
        ok = bool(s["gates_exact"]["g1_cap_member"] and s["tube"]["module_radius_full_mm"] >= R)
        rows.append({"tube_radius_mm": R, "name": name, "holds_exactly": ok, "s1_skin_margin_mm": s["s1_skin_margin_mm"], "channel_gap_min_mm": s["channel_gap_min_mm"],
                     "module_radius_full_mm": s["tube"]["module_radius_full_mm"], "module_radius_full_adr0047_mm": s["tube_adr0047_predicted"]["module_radius_full_mm"],
                     "column_best_min_diameter_mm": s["s4_column"]["best_min_diameter_mm"], "s3_member_radius_mm": s["s3_member_radius_mm"],
                     "rest_density_thorax_kg_per_l": s["s2_density"]["thorax"]["density_rest_kg_per_l"], "modules": s["modules"], "axes": s["axes"],
                     "workbench_mm": s["workbench_mm"]})
        print(f"{name[:66]:66s} holds {ok} s1 {s['s1_skin_margin_mm']:6.2f} chan {s['channel_gap_min_mm']:6.1f} tubeF {s['tube']['module_radius_full_mm']:6.1f} col {s['s4_column']['best_min_diameter_mm']:5.1f}")
    trunkfit.dump(HERE / "data" / "tube_trade.json", {"generated_by": "experiments/dg-003-trunk/package/run_tube.py", "radii_mm": list(RADII), "rows": rows})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
