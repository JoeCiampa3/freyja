"""dg-013: round 3's column solver (vendored springlib, round 2's column.py) rerun on a layout's levers. No entry point.

solve(back, rho, side, mbl_n, counts) -> cable peak tensions and factors, squeeze, stop forces, hold rows, for the column with NO springs
(Joe, 2026-12-16: no springs in the first prototype). The levers are given per level from the pivot centre; front = rho x back (one
stepped pulley serves the whole column, so one ratio). The side levers replace round 2's width / 2 + 6 rule through column.side_levers.
Preload: front and side carried from round 3 (1400 / 300 N, detail.json headline.new_rule_j6.preload); back from round 2's standing
balance on the new levers (column.preload_set), the same rule round 3's `new_same_front_side` case used.
"""
from __future__ import annotations

import copy

import numpy as np

import conlib as cl  # noqa: F401  (sets sys.path)
import column as C
import leadcheck as LC
import springlib as S

FACTOR = S.cval("combined_axis_factor")     # 1.12, round 2
BAR = S.cval("cable_factor_min")            # 4.0


def fd_custom(back, rho, side, lvls=None):
    fd, lay, _, _, _ = S.lead()
    lv = lvls or S.base_levels()
    b = [float(x) for x in back]
    lay2 = dict(lay)
    lay2.update({"name": "custom", "back": b, "front": [rho * x for x in b]})
    old = C.side_levers
    C.side_levers = lambda lvls_: [float(x) for x in side]
    try:
        fd0 = C.family("B", lv, lay2, {"t_full": 1200.0})
    finally:
        C.side_levers = old
    fd = copy.deepcopy(LC.core_fd(fd0, "B", LC.CORE["tubes_mm"][0], S.cval("r_p_mm")))
    n = len(lv)
    z = np.zeros(n)
    for ax in ("fe", "lat"):
        fd[ax] = dict(fd[ax])
        fd[ax]["kj_pos"] = z.copy()
        fd[ax]["kj_neg"] = z.copy()
    return fd


def solve(back, rho, side, mbl_n=None, counts=None, preload=None, full=True):
    """One evaluation. mbl_n: breaking load of one cable (default round 3's 4 mm 316, 8.34 kN); counts {back, front, side(each side)}."""
    sh = S.load_shares()
    lvls = S.levels_with_ranges(sh)
    fd = fd_custom(back, rho, side, lvls)
    units = S.units_from_set({"levels": {}}, len(lvls))
    an = S.SpringAnalysis(lvls, fd, rho, units)
    det = cl.detail()["headline"]["new_rule_j6"]["preload"]
    pre = preload or C.preload_set(lvls, fd, det["front"], det["side"])
    hl = S.eval_holds(an, pre, sh, None)
    out = {"preload_n": dict(pre), "levers": {"back": list(map(float, back)), "front": [rho * float(x) for x in back], "side": list(map(float, side)), "rho": rho}}
    wpt = S.walk_peak_tensions(an, pre)
    cab = S.cables_and_drive(an, pre, hl, wpt)
    out["peak_tension_n"] = cab["peak_tension_n"]
    out["cable_factor_r3_cable"] = cab["cable_factor_x1_12"]
    cnt = counts or {"back": 2, "front": 2, "left": 1, "right": 1}
    if mbl_n is not None:
        out["cable_factor"] = {g: cnt.get(g, 1) * mbl_n / (FACTOR * t) for g, t in cab["peak_tension_n"].items() if t > 0}
    else:
        out["cable_factor"] = dict(cab["cable_factor_x1_12"])
    out["cable_factor_min"] = min(v for v in out["cable_factor"].values() if v is not None)
    if full:
        ws = S.walking(an, pre, sealed=True)
        wu = S.walking(an, pre, sealed=False)
        sq = S.squeeze_and_pivot(an, pre, hl, {"lowest_N_pivot_n": min(ws["lowest_N_pivot_n"], wu["lowest_N_pivot_n"])})
        out["squeeze"] = {k: sq[k] for k in ("standing_largest_n", "peak_largest_n", "lowest_n", "standing_N_pivot_n", "peak_N_pivot_n")}
        out["nod"] = S.nods(an, pre)
    out["holds"] = hl
    return out, an, pre
