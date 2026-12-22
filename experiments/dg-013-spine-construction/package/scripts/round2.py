"""dg-013, after review 1: the same search with every boss carrying a real wall, the back pair's spacing free per level, and the
allowance swept, so the answer is either a layout that passes or the smallest allowance that does. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/round2.py       -> package/data/round2.json   (about 15 min, 4 processes)

Review 1 found that the plate ear of kinds ear40 / ear40u had no wall round its 8 mm bush, that the search only tried one uniform
back spacing when joining, and that the flare "sum rule" was not the approved rule. This script, rules written before its first run:

Kinds   print55  round 3's printed boss (radius 5.5 the full height)
        bush55   8 mm plain bush in a plate ear, 1.5 mm aluminium wall (radius 5.5 at the mouths, 6 mm liner between)
        bush50   the same with a 1.0 mm wall (radius 5.0)
        liner40  no bush, the 6 mm liner in a bored ear with a 1.0 mm wall (radius 4.0); canal measured from the 6 mm bore
Allowances 10, 11, 12, 13, 14 mm.
Back spacing per level: for each level and each half-spacing in ML_GRID the smallest back lever that keeps CANAL_WALL to the canal
  (a level's canal gap depends only on its own position); then the spacing list that minimises the worst back reach at those levers is
  found exactly by dynamic programming down the column (a vertebra's reach depends on the levels above and below it). That list gives
  the floor: the smallest allowance the back group can meet, per vertebra. The levers are then set by search.solve_group (least move
  from round 3) with that list, and also with uniform 9 and 12 mm; the feasible one with the largest least lever is kept.
Front and side: search.solve_group as before (front at 9 and 6 mm half-spacing).
Join: layouts.zigzag_cap and the ratio grid as before; among ratios whose joined layout meets reach <= allowance and canal >= 1.0
  (exact), the one keeping the most forward-back stiffness whose cable factor is >= 4.0 (up to N_LOAD tried, best first).
Scored once: reach, canal, cable factor, stiffness kept, flares on round 3's half rule (the approved S6) and, for information, the
  sum rule; `bell`: each mouth needs a bell of depth Rc (1 - cos kink) for the cable's bend radius, so the reach is measured again
  with each tube's mouth radius grown by its larger bell (S1 with the flared guide's solid, review 1 check 2); pads; boss volume
  beyond 10 mm (extras.volume).
passes_all = reach with bell <= allowance, canal, cable factor, flares on the half rule.
"""
from __future__ import annotations

import json
import math
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402

KINDS = ["print55", "bush55", "bush50", "liner40"]
ALLOWANCES = [10.0, 11.0, 12.0, 13.0, 14.0]
ML_GRID = [8.0, 9.0, 10.0, 11.0, 12.0, 13.0, 14.0, 15.0]
N_LOAD = 6
CABLE = "4.0"


def canal_min_lever(kind, i, ml, hi):
    """Smallest back lever (0.25 mm grid) at level i and half-spacing ml with CANAL_WALL to the canal; None if none up to hi."""
    base = cl.levers(cl.r3_layout())
    b = [base[l]["back"] for l in cl.MOVING]
    f = [base[l]["front"] for l in cl.MOVING]
    s = [base[l]["side"] for l in cl.MOVING]
    lev = cl.MOVING[i]
    x = 20.0
    while x <= hi + 1e-9:
        b2 = list(b)
        b2[i] = x
        L = cl.make_layout(kind, b2, f, s, back_ml=[ml] * 9)
        g = cl.canal_gap(L, None, [lev])
        if not g or min(g.values()) >= cl.CANAL_WALL - 1e-9:
            return x
        x += 0.25
    return None


def floor_spacing(kind):
    """(spacing list, levers, reach per vertebra) minimising the worst back reach at the canal-minimum levers."""
    import search as S
    win = S.back_window()
    base = cl.levers(cl.r3_layout())
    hi = [max(win[i][1], base[cl.MOVING[i]]["back"]) for i in range(9)]
    lm = [[canal_min_lever(kind, i, ml, hi[i]) for ml in ML_GRID] for i in range(9)]
    b0 = [base[l]["back"] for l in cl.MOVING]
    f0 = [base[l]["front"] for l in cl.MOVING]
    s0 = [base[l]["side"] for l in cl.MOVING]

    def vreach(k, ja, jb):
        """Back reach of vertebra k with level k-1 at choice ja and level k at choice jb (None where the level does not exist)."""
        b, mls = list(b0), [9.0] * 9
        for idx, j in ((k - 1, ja), (k, jb)):
            if j is not None and 0 <= idx < 9:
                if lm[idx][j] is None:
                    return 1e9
                b[idx], mls[idx] = lm[idx][j], ML_GRID[j]
        L = cl.make_layout(kind, b, f0, s0, back_ml=mls)
        v = cl.VERTS[k]
        R = cl.reach(L, kind, {(v, "back_L"), (v, "back_R")}, exact=True)
        return max(x["reach"] for x in R.values())

    n = len(ML_GRID)
    # dp over levels 0..8: state = choice at level i; cost = max reach of vertebrae 0..i
    cost = [vreach(0, None, j) for j in range(n)]
    back_ptr = []
    for i in range(1, 9):
        new, ptr = [], []
        for j in range(n):
            best = min(range(n), key=lambda a: max(cost[a], vreach(i, a, j)))
            new.append(max(cost[best], vreach(i, best, j)))
            ptr.append(best)
        cost, back_ptr = new, back_ptr + [ptr]
    final = [max(cost[j], vreach(9, j, None)) for j in range(n)]
    j = int(np.argmin(final))
    choice = [j]
    for ptr in reversed(back_ptr):
        j = ptr[j]
        choice.append(j)
    choice.reverse()
    mls = [ML_GRID[j] for j in choice]
    lev = [lm[i][choice[i]] for i in range(9)]
    L = cl.make_layout(kind, lev, f0, s0, back_ml=mls)
    R = cl.reach(L, kind, {(v, t) for v in cl.VERTS for t in ("back_L", "back_R")}, exact=True)
    per = {v: max(R[(v, t)]["reach"] for t in ("back_L", "back_R")) for v in cl.VERTS}
    return mls, lev, per


def bell_reach(layout, kind, mouth_rows, rc):
    """Worst reach per vertebra with each tube's mouth radius grown by the bell its larger kink needs."""
    K = dict(cl.KINDS[kind])
    kink = {(r["level"], r["tendon"]): r["largest_kink_deg"] for r in mouth_rows}
    out = {}
    worst_bell = 0.0
    for (v, tn), (top, bot) in cl.segments(layout).items():
        k = cl.VERTS.index(v)
        levs = [cl.MOVING[i] for i in (k - 1, k) if 0 <= i < 9]
        bell = max(rc * (1 - math.cos(math.radians(kink[(lv, tn)]))) for lv in levs)
        worst_bell = max(worst_bell, bell)
        K2 = dict(K)
        K2["r_end"] = K["r_end"] + bell
        if K["ear"] > 1e6:
            K2["r_mid"] = K["r_mid"]          # printed boss: the bell is inside the print only if 5.5 - 3.0 covers it; else it grows the boss end
            K2["r_end"] = max(K["r_end"], 3.0 + bell + 1.5)
            K2["ear"] = 6.0
        P, _ = cl.boss_points(top, bot, K2)
        out[v] = max(out.get(v, 0.0), float(cl.outside_distance_exact(P).max()))
    return out, worst_bell


def one_kind(kind):
    import extras as EX
    import layouts as LY
    import mouths as M
    import search as S
    cl.check_meshes()
    mls, floor_lev, floor = floor_spacing(kind)
    res = {"kind": kind, "what": cl.KINDS[kind]["what"], "floor": {"back_half_spacing_mm": mls, "back_lever_mm": floor_lev, "back_reach_by_vertebra_mm": floor,
                                                                  "worst_mm": max(floor.values())}, "by_allowance": {}}
    for A in ALLOWANCES:
        backs = []
        for ml in (mls, 9.0, 12.0):
            r = S.solve_group(kind, "back", A, ml)
            if r["feasible_all_levels"]:
                backs.append((min(r["lever_mm"]), sum(r["lever_mm"]), r, ml))
        rec = {"allowance_mm": A, "back_feasible": bool(backs)}
        if not backs:
            res["by_allowance"][f"{A:g}"] = rec
            continue
        backs.sort(key=lambda x: (x[0], x[1]))
        _, _, rb, bml = backs[-1]
        bml_list = list(bml) if isinstance(bml, list) else [bml] * 9
        fr = {ml: S.solve_group(kind, "front", A, ml)["lever_mm"] for ml in (9.0, 6.0)}
        side = S.solve_group(kind, "side", A)["lever_mm"]
        fmax, fml = [], []
        for i in range(9):
            ml = max(fr, key=lambda m: fr[m][i])
            fmax.append(fr[ml][i])
            fml.append(ml)
        adm = []
        for rho in LY.RHO_GRID:
            b = LY.zigzag_cap([min(bi, fi / rho) for bi, fi in zip(rb["lever_mm"], fmax)])
            L = cl.make_layout(kind, b, [rho * x for x in b], side, back_ml=bml_list, front_ml=fml)
            R = cl.reach(L, kind, exact=True)
            wr = max(x["reach"] for x in R.values())
            cg = min(cl.canal_gap(L).values())
            if wr <= A + 1e-9 and cg >= cl.CANAL_WALL - 1e-9:
                fe, _ = LY.stiffness_kept(CABLE, b, rho, side)
                adm.append((min(fe), rho, b, wr, cg))
        rec["n_admissible_ratios"] = len(adm)
        if not adm:
            res["by_allowance"][f"{A:g}"] = rec
            continue
        adm.sort(key=lambda x: -x[0])
        pick, loads = None, None
        for c in adm[:N_LOAD]:
            ld = LY.load_score(CABLE, c[2], c[1], side)
            if pick is None or (ld["cable_factor_min"] >= LY.cs.BAR and loads["cable_factor_min"] < LY.cs.BAR):
                pick, loads = c, ld
            if loads["cable_factor_min"] >= LY.cs.BAR:
                break
        kept, rho, b, wr, cg = pick
        front = [rho * x for x in b]
        L = cl.make_layout(kind, b, front, side, back_ml=bml_list, front_ml=fml)
        fe, lat = LY.stiffness_kept(CABLE, b, rho, side)
        cdict = {"kind": kind, "cable_data": LY.CABLES[CABLE], "loads": loads,
                 "levers_mm": {"back": b, "front": front, "side": side, "front_pair_half_spacing": fml, "back_pair_half_spacing": bml_list}}
        mo = M.one(cdict)
        R = cl.reach(L, kind, exact=True)
        per = {v: max(R[(v, t)]["reach"] for t in cl.TENDONS) for v in cl.VERTS}
        bell, worst_bell = bell_reach(L, kind, mo["rows"], LY.CABLES[CABLE]["bend_radius_mm"])
        vol = EX.volume(L, kind)
        rec.update({"rho": rho, "levers_mm": cdict["levers_mm"], "worst_reach_mm": wr, "reach_by_vertebra_mm": per, "least_canal_gap_mm": cg,
                    "cable_factor_min": loads["cable_factor_min"], "cable_factor": loads["cable_factor"], "peak_pivot_load_n": loads["peak_pivot_load_n"],
                    "forward_back_kept": fe, "side_kept": lat, "least_forward_back_kept": min(fe), "least_side_kept": min(lat),
                    "flares_short_half_rule": mo["n_flares_not_fitting"], "flares_short_sum_rule": mo["sum_rule"]["n_not_fitting"],
                    "largest_kink_deg": mo["largest_kink_deg"], "pads_overlapping": mo["pads"]["n_overlapping"], "pad_largest_overlap_mm": mo["pads"]["largest_overlap_mm"],
                    "largest_bell_mm": worst_bell, "reach_with_bell_by_vertebra_mm": bell, "worst_reach_with_bell_mm": max(bell.values()),
                    "boss_volume_beyond_10mm_l": vol["beyond_10mm_l"]})
        rec["passes"] = {"reach": bool(wr <= A + 1e-9), "reach_with_bell": bool(rec["worst_reach_with_bell_mm"] <= A + 1e-9), "canal": bool(cg >= cl.CANAL_WALL - 1e-9),
                         "cable_factor": bool(loads["cable_factor_min"] >= LY.cs.BAR), "flares_half_rule": mo["n_flares_not_fitting"] == 0}
        rec["passes_all"] = all(rec["passes"].values())
        rec["passes_ticket_words"] = bool(rec["passes"]["reach"] and rec["passes"]["canal"] and rec["passes"]["cable_factor"])
        res["by_allowance"][f"{A:g}"] = rec
        print(kind, A, "rho", rho, "reach", round(wr, 2), "bell", round(rec["worst_reach_with_bell_mm"], 2), "canal", round(cg, 2), "cable", round(loads["cable_factor_min"], 2),
              "kept", round(min(fe), 2), "flares", mo["n_flares_not_fitting"], mo["sum_rule"]["n_not_fitting"], "pads", mo["pads"]["n_overlapping"],
              "ml", bml_list, flush=True)
    return res


def run():
    cl.check_meshes()
    cl.field()          # build the cache once before forking
    with Pool(4) as p:
        out = p.map(one_kind, KINDS)
    doc = {"schema": "dg-013-round2/1", "generated_by": "package/scripts/round2.py", "allowances_mm": ALLOWANCES, "ml_grid_mm": ML_GRID,
           "kinds": {r["kind"]: r for r in out}, "vertebrae": cl.VERTS, "levels": cl.MOVING}
    summ = {}
    for r in out:
        a_t = [a for a, x in r["by_allowance"].items() if x.get("passes_ticket_words")]
        a_b = [a for a, x in r["by_allowance"].items() if x.get("passes_ticket_words") and x["passes"]["reach_with_bell"]]
        a_all = [a for a, x in r["by_allowance"].items() if x.get("passes_all")]
        summ[r["kind"]] = {"smallest_allowance_reach_canal_cable_mm": float(a_t[0]) if a_t else None,
                           "smallest_allowance_with_bell_mm": float(a_b[0]) if a_b else None,
                           "smallest_allowance_all_bars_mm": float(a_all[0]) if a_all else None,
                           "back_floor_mm": r["floor"]["worst_mm"]}
    doc["summary"] = summ
    cl.dump(cl.DATA / "round2.json", doc)
    print(json.dumps(summ, indent=1))


if __name__ == "__main__":
    run()
