"""dg-013: the largest tendon levers that keep every boss within the allowance of the bone, level by level. Entry point:

    python experiments/dg-013-spine-construction/package/scripts/search.py        -> package/data/search.json   (about 3 min)

For each boss kind (conlib.KINDS) and each pair spacing tried, each group (back, front, side) is solved alone:
  variables   one lever per moving level (from the pivot centre), on a 0.25 mm grid, starting at round 3's lever
  feasible    S1: reach <= allowance for the group's bosses in every vertebra (the tubes run mouth to mouth, so a vertebra's reach
              depends on the levels above and below it); back group also S3: metal >= 1.0 mm from the canal void in both endplate
              sections of the level
Written before the runs: the grid (0.25 mm), the least-move rule in solve_group, the back window (round 3's), and the allowance set
{10, 12, 14} so the Disproven output (the least allowance that works) comes from the same runs. A first version took the largest
feasible lever level by level (Gauss-Seidel); it gave ragged columns (one level long, its neighbours short, tubes slanted), so it was
replaced by the least move from round 3's levers before any result was used. Nothing here is tuned to a result.

Then the groups are joined under one front-to-back ratio rho (one stepped pulley for the whole column): back_i = min(back_max_i,
front_max_i / rho), front_i = rho x back_i, for rho in RHOS; the joined layout is re-scored whole (reach.py does that).
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import conlib as cl  # noqa: E402

GRIDSTEP = 0.25
FLIPS = 12
ALLOWANCES = [10.0, 12.0, 14.0]
RHOS = [0.45, 0.50, 0.57, 0.65, 0.75]
SPACINGS = {"back": [9.0, 12.0, 15.0], "front": [9.0, 6.0]}     # pair half-spacing tried, mm [design]; 9 is round 3's
KINDS = ["print55", "tube40", "ear40", "ear40u", "ear35", "ear30"]
MIN_LEVER = 6.0
FIELD_MARGIN = 0.5          # the search reads the 0.5 mm distance field (up to 0.55 mm under the exact measure on round 3's layout), so it holds reach to allowance - 0.5; score.py then measures exactly


def group_tendons(g):
    return [t for t in cl.TENDONS if cl.GROUP[t] == g]


def back_window():
    """Round 3's back lever window per level from the moved pivot (detail.json levers.windows[].back_window_mm: lamina back face - 2 mm
    to spinous tip - 12 mm, round 2's rule)."""
    return [tuple(w["back_window_mm"]) for w in cl.detail()["levers"]["windows"]]


def solve_group(kind, group, allowance, ml=9.0):
    """Least move from round 3's levers: while any boss of the group is over (allowance - FIELD_MARGIN), the worst one's nearer mouth
    (both mouths when the worst station is in the middle third of the tube) moves in by one grid step. Back group: a level whose metal is
    under 1.0 mm from the canal moves out by one step instead, up to the top of round 3's back window; a level asked to move both ways
    more than FLIPS times is a conflict (no lever there meets both) and is frozen where its larger violation is least."""
    base = cl.levers(cl.r3_layout())
    lev0 = {"back": [base[l]["back"] for l in cl.MOVING], "front": [base[l]["front"] for l in cl.MOVING], "side": [base[l]["side"] for l in cl.MOVING]}
    cur = {g: list(v) for g, v in lev0.items()}
    tn = group_tendons(group)
    only = {(v, t) for v in cl.VERTS for t in tn}
    win = back_window()
    hi = [max(win[i][1], lev0["back"][i]) for i in range(9)] if group == "back" else lev0[group]
    exact = group == "back"                       # the back has two opposed bars (canal, reach) a few tenths apart: measured exactly, no margin
    target = allowance - (0.0 if exact else FIELD_MARGIN)

    def lay():
        return cl.make_layout(kind, cur["back"], cur["front"], cur["side"], back_ml=ml if group == "back" else 9.0, front_ml=ml if group == "front" else 9.0)

    flips = [0] * 9
    last = [0] * 9
    frozen = [False] * 9
    best_frozen = {}
    for it in range(6000):
        L = lay()
        R = cl.reach(L, kind, only, exact=exact)
        moves = {}                                    # level -> (-1 in | +1 out, size of the violation)
        worst = (0.0, None)
        for k, v in enumerate(cl.VERTS):
            x = max((R[(v, t)] for t in tn), key=lambda q: q["reach"])
            over = x["reach"] - target
            if over > 1e-9 and over > worst[0]:
                ends = []
                if k == 0 or k == 9:
                    ends = [0 if k == 0 else 8]
                elif x["at"] < 1 / 3:
                    ends = [k - 1]
                elif x["at"] > 2 / 3:
                    ends = [k]
                else:
                    ends = [k - 1, k]
                worst = (over, [(e, -1) for e in ends])
        if group == "back":
            cg = cl.canal_gap(L)
            for i, lev in enumerate(cl.MOVING):
                g = [val for key, val in cg.items() if key[0] == lev]
                if g and cl.CANAL_WALL - min(g) > max(worst[0], 1e-9) and cur["back"][i] + GRIDSTEP <= hi[i] + 1e-9:
                    worst = (cl.CANAL_WALL - min(g), [(i, +1)])
        if worst[1] is None:
            break
        acted = False
        for i, sgn in worst[1]:
            if frozen[i]:
                continue
            if last[i] and last[i] != sgn:
                flips[i] += 1
                if flips[i] > FLIPS:
                    frozen[i] = True
                    continue
            new = cur[group][i] + sgn * GRIDSTEP
            if new < MIN_LEVER:
                frozen[i] = True
                continue
            cur[group][i] = new
            last[i] = sgn
            acted = True
        if not acted:
            break
    L = lay()
    R = cl.reach(L, kind, only, exact=True)
    per_vert = {v: max(R[(v, t)]["reach"] for t in tn) for v in cl.VERTS}
    out = {"kind": kind, "group": group, "allowance_mm": allowance, "pair_half_spacing_mm": ml if group != "side" else None,
           "lever_mm": cur[group], "lever_r3_mm": lev0[group], "steps": it + 1, "levels_in_conflict": [cl.MOVING[i] for i in range(9) if frozen[i]],
           "reach_by_vertebra_mm": per_vert, "vertebrae_over_mm": {v: x - allowance for v, x in per_vert.items() if x > allowance + 1e-9}}
    if group == "back":
        out["canal_gap_mm"] = {f"{k[0]} {k[1]} {k[2]}": v for k, v in cl.canal_gap(L).items()}
        out["least_canal_gap_by_level_mm"] = {lev: min(v for k, v in cl.canal_gap(L, None, [lev]).items()) for lev in cl.MOVING if cl.canal_gap(L, None, [lev])}
        out["least_canal_gap_mm"] = min(out["canal_gap_mm"].values())
        out["back_window_top_mm"] = hi
    out["feasible_all_levels"] = bool(not out["vertebrae_over_mm"] and (group != "back" or out["least_canal_gap_mm"] >= cl.CANAL_WALL - 1e-9))
    return out


def join(back, front, rho):
    b = [min(bi, fi / rho) for bi, fi in zip(back, front)]
    return b, [rho * x for x in b]


def run():
    cl.check_meshes()
    rows = []
    for kind in KINDS:
        for A in ALLOWANCES:
            for g in ("back", "front", "side"):
                for ml in SPACINGS.get(g, [9.0]):
                    if ml != 9.0 and A != 10.0:
                        continue
                    r = solve_group(kind, g, A, ml)
                    rows.append(r)
                    print(kind, A, g, ml, "ok" if r["feasible_all_levels"] else "FAIL", [round(x, 2) for x in r["lever_mm"]], flush=True)
    doc = {"schema": "dg-013-search/1", "generated_by": "package/scripts/search.py", "grid_mm": GRIDSTEP, "allowances_mm": ALLOWANCES,
           "kinds": {k: cl.KINDS[k] for k in KINDS}, "rows": rows, "levels": cl.MOVING, "vertebrae": cl.VERTS}
    cl.dump(cl.DATA / "search.json", doc)


if __name__ == "__main__":
    run()
