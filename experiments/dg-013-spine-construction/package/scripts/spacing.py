"""dg-013, after review 2: round2.py joined only one of the back spacings it solved. This script joins every one. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/spacing.py      -> package/data/spacing.json   (about 15 min, 4 processes)

Rules, written before its first run:
Kinds       print55; bush55, bush50, liner40 (ear trimmed flat towards the canal: canal wall measured from the bush or bore);
            bush55r, bush50r, liner40r (ear left round: canal wall measured from the ear's outer face).
Allowances  10, 11, 12 mm (13 and 14 stay in round2.json).
Back spacing options: round2.floor_spacing's per-level list, and uniform 9, 11, 13 mm. Each feasible one is joined on the whole ratio
            grid (layouts.RHO_GRID, zigzag cap as before); a (spacing, ratio) is admissible when the joined layout has exact
            reach <= allowance and canal >= 1.0 mm.
Scored      per spacing, the N_LOAD admissible ratios that keep the most forward-back stiffness get the cable factor; those at or over
            4.0 get round 3's routing (flares on the approved half rule, pads).
Pick        among (spacing, ratio) with reach, canal and cable factor passing: fewest flares short, then fewest pads overlapping, then
            the most forward-back stiffness kept at the worst level. Recorded with its reach per vertebra (the smallest allowance each
            vertebra needs on that layout), the bell reach, the head-nod figures round 3's solver gives, and the boss volume beyond 10 mm.
            `passes_ticket_words` = a pick exists. Every scored candidate is kept in `candidates` so the pick can be checked.
"""
from __future__ import annotations

import json
import sys
from multiprocessing import Pool
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402
import round2 as R2  # noqa: E402

KINDS = ["print55", "bush55", "bush50", "liner40", "bush55r", "bush50r", "liner40r"]
ALLOWANCES = [10.0, 11.0, 12.0]
UNIFORM = [9.0, 11.0, 13.0]
N_LOAD = 4
CABLE = "4.0"


def one_kind(kind):
    import extras as EX
    import layouts as LY
    import mouths as M
    import search as S
    cl.check_meshes()
    mls, floor_lev, floor = R2.floor_spacing(kind)
    res = {"kind": kind, "what": cl.KINDS[kind]["what"], "floor": {"back_half_spacing_mm": mls, "back_reach_by_vertebra_mm": floor, "worst_mm": max(floor.values())},
           "by_allowance": {}}
    for A in ALLOWANCES:
        fr = {ml: S.solve_group(kind, "front", A, ml)["lever_mm"] for ml in (9.0, 6.0)}
        side = S.solve_group(kind, "side", A)["lever_mm"]
        fmax, fml = [], []
        for i in range(9):
            ml = max(fr, key=lambda m: fr[m][i])
            fmax.append(fr[ml][i])
            fml.append(ml)
        cands, n_adm, n_back = [], 0, 0
        for name, ml in [("per_level", mls)] + [(f"uniform_{u:g}", u) for u in UNIFORM]:
            rb = S.solve_group(kind, "back", A, ml)
            if not rb["feasible_all_levels"]:
                continue
            n_back += 1
            bml = list(ml) if isinstance(ml, list) else [ml] * 9
            adm = []
            for rho in LY.RHO_GRID:
                b = LY.zigzag_cap([min(bi, fi / rho) for bi, fi in zip(rb["lever_mm"], fmax)])
                L = cl.make_layout(kind, b, [rho * x for x in b], side, back_ml=bml, front_ml=fml)
                R = cl.reach(L, kind, exact=True)
                wr = max(x["reach"] for x in R.values())
                cg = min(cl.canal_gap(L).values())
                if wr <= A + 1e-9 and cg >= cl.CANAL_WALL - 1e-9:
                    fe, lat = LY.stiffness_kept(CABLE, b, rho, side)
                    adm.append((min(fe), rho, b, wr, cg, fe, lat, R))
            n_adm += len(adm)
            adm.sort(key=lambda x: -x[0])
            for kept, rho, b, wr, cg, fe, lat, R in adm[:N_LOAD]:
                ld = LY.load_score(CABLE, b, rho, side)
                c = {"spacing": name, "back_pair_half_spacing": bml, "rho": rho, "worst_reach_mm": wr, "least_canal_gap_mm": cg,
                     "least_forward_back_kept": kept, "least_side_kept": min(lat), "forward_back_kept": fe, "side_kept": lat,
                     "cable_factor_min": ld["cable_factor_min"], "nod": ld["nod"], "peak_pivot_load_n": ld["peak_pivot_load_n"],
                     "levers_mm": {"back": b, "front": [rho * x for x in b], "side": side, "front_pair_half_spacing": fml, "back_pair_half_spacing": bml},
                     "reach_by_vertebra_mm": {v: max(R[(v, t)]["reach"] for t in cl.TENDONS) for v in cl.VERTS}}
                if ld["cable_factor_min"] >= LY.cs.BAR:
                    mo = M.one({"kind": kind, "cable_data": LY.CABLES[CABLE], "loads": ld, "levers_mm": c["levers_mm"]})
                    L = cl.make_layout(kind, b, c["levers_mm"]["front"], side, back_ml=bml, front_ml=fml)
                    bell, wb = R2.bell_reach(L, kind, mo["rows"], LY.CABLES[CABLE]["bend_radius_mm"])
                    c.update({"flares_short_half_rule": mo["n_flares_not_fitting"], "pads_overlapping": mo["pads"]["n_overlapping"],
                              "pad_largest_overlap_mm": mo["pads"]["largest_overlap_mm"], "largest_kink_deg": mo["largest_kink_deg"],
                              "largest_bell_mm": wb, "worst_reach_with_bell_mm": max(bell.values()),
                              "boss_volume_beyond_10mm_l": EX.volume(L, kind)["beyond_10mm_l"]})
                cands.append(c)
        ok = [c for c in cands if "flares_short_half_rule" in c]
        ok.sort(key=lambda c: (c["flares_short_half_rule"], c["pads_overlapping"], -c["least_forward_back_kept"]))
        rec = {"allowance_mm": A, "n_back_spacings_feasible": n_back, "n_admissible": n_adm, "n_scored": len(cands), "n_passing_cable": len(ok),
               "passes_ticket_words": bool(ok), "best_cable_factor": max((c["cable_factor_min"] for c in cands), default=None),
               "pick": ok[0] if ok else None,
               "candidates": [{k: c[k] for k in ("spacing", "rho", "worst_reach_mm", "least_canal_gap_mm", "cable_factor_min", "least_forward_back_kept") if k in c}
                              | {k: c[k] for k in ("flares_short_half_rule", "pads_overlapping") if k in c} for c in cands]}
        res["by_allowance"][f"{A:g}"] = rec
        p = rec["pick"]
        print(kind, A, "back spacings", n_back, "admissible", n_adm, "best cable", rec["best_cable_factor"] and round(rec["best_cable_factor"], 3),
              "PICK" if p else "none", p and (p["spacing"], p["rho"], round(p["worst_reach_mm"], 2), round(p["least_canal_gap_mm"], 2), round(p["cable_factor_min"], 3),
                                              round(p["least_forward_back_kept"], 2), p["flares_short_half_rule"], p["pads_overlapping"]), flush=True)
    return res


def run():
    cl.check_meshes()
    cl.field()
    with Pool(4) as p:
        out = p.map(one_kind, KINDS, chunksize=1)
    doc = {"schema": "dg-013-spacing/1", "generated_by": "package/scripts/spacing.py", "allowances_mm": ALLOWANCES, "uniform_spacings_mm": UNIFORM,
           "kinds": {r["kind"]: r for r in out}, "vertebrae": cl.VERTS, "levels": cl.MOVING,
           "summary": {r["kind"]: {"smallest_allowance_mm": next((float(a) for a, x in r["by_allowance"].items() if x["passes_ticket_words"]), None),
                                   "back_floor_mm": r["floor"]["worst_mm"]} for r in out}}
    cl.dump(cl.DATA / "spacing.json", doc)
    print(json.dumps(doc["summary"], indent=1))


if __name__ == "__main__":
    run()
