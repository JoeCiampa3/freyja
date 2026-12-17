"""The V1 column's angles with no springs (spine-model brief 1, T3): round 3's solver, imported read-only.

The column is round 3's lead as detailed with nothing between the levels but the stops (build_spring_model's preset "off":
`springlib.build_analysis({"levels": {}, levers_back_mm, cable_preload_n})`, the analysis the 2D page's no-springs preset reproduces). A
commanded total per axis is reached by moving the drive shaft (`column.x_for_total`); a total the stops end first is shown at the furthest
total the column reaches, 1e-4 rad inside it (`build_spring_model.reach_solve`, the page's `xForTotalSafe`), and the result says so. The
moment profile M (N mm per level) defaults to zero: the drive alone, as the 2D page with no load case; a hold passes its own profile.
T1/2 .. T7/8 are rigid, T8/9 takes the whole twist, the pivots none.
"""
from __future__ import annotations

import math

import numpy as np

from . import spine_model as sm

_CACHE: dict = {}


def column(axis: str, root=sm.REPO):
    """Round 3's no-springs column for 'fe' or 'lb' (the solver's 'lat')."""
    key = (str(root), axis)
    if key not in _CACHE:
        S, B, _, _ = sm.r3_import(root)
        lad = B.lead_as_detailed()
        an, pre = S.build_analysis({"levels": {}, "levers_back_mm": lad["levers_back_mm"], "cable_preload_n": lad["preload"]}, S.load_shares())
        cols = an.models(pre)
        _CACHE[(str(root), "fe")], _CACHE[(str(root), "lb")] = cols["fe"], cols["lat"]
    return _CACHE[key]


def hold_cases(root=sm.REPO) -> list:
    """Round 3's holds (springlib.hold_cases): label, axis ('fe' | 'lb'), fraction of the V1 range, M (N mm, 9 levels top first)."""
    S, B, _, _ = sm.r3_import(root)
    lad = B.lead_as_detailed()
    an, _ = S.build_analysis({"levels": {}, "levers_back_mm": lad["levers_back_mm"], "cable_preload_n": lad["preload"]}, S.load_shares())
    return [{"label": h["case"], "axis": "lb" if h["axis"] == "lat" else "fe", "frac": float(h["frac"]), "M": np.asarray(h["M"], float).tolist()}
            for h in S.hold_cases(an)]


def solve(axis: str, total_deg: float, M=None, root=sm.REPO) -> dict:
    """Per-level angles (deg, T9/10 .. L5/S1) for a total on one axis."""
    S, B, _, _ = sm.r3_import(root)
    col = column(axis, root)
    M = np.zeros(len(sm.PIVOTS)) if M is None else np.asarray(M, float)
    r, ok, reach = B.reach_solve(col, M, math.radians(total_deg))
    return {"angles_deg": np.degrees(np.asarray(r["th"], float)).tolist(), "reachable": bool(ok),
            "reach_deg": None if reach is None else math.degrees(reach), "x_mm": float(r["x"])}


def machine_angles(model: dict, total: dict, loads: dict | None = None, root=sm.REPO) -> tuple:
    """({level: {fe, lb, ar}}, {axis: solve result}) for totals {fe, lb, ar} (deg); loads {axis: M}. A twist past the joint's range is
    refused (sm.RangeRefused), not clipped."""
    loads = loads or {}
    out = {L: {"fe": 0.0, "lb": 0.0, "ar": 0.0} for L in sm.LEVELS}
    info = {}
    for ax in ("fe", "lb"):
        t = float(total.get(ax, 0.0))
        r = solve(ax, t, loads.get(ax), root)
        info[ax] = r
        for L, a in zip(sm.PIVOTS, r["angles_deg"]):
            out[L][ax] = a
    t = float(total.get("ar", 0.0))
    rng = model["machine"]["twist"]["range_each_way_deg"]
    if abs(t) > rng:
        raise sm.RangeRefused(f"machine: twist {abs(t):.2f} deg is past the T8/9 joint's range ({rng:.1f} deg each way); refused, not clipped")
    out[sm.TWIST_LEVEL]["ar"] = t
    info["ar"] = {"angles_deg": [t], "reachable": True, "reach_deg": None}
    return out, info


def solver_js(root=sm.REPO) -> str:
    """Round 3's JS port of the solver (build_spring_model.SOLVER_JS, the text the 2D page inlines), read from the source without importing
    it, for the Spine pane and the node check."""
    import ast
    from pathlib import Path
    src = (Path(root) / sm.R3_SCRIPTS / "build_spring_model.py").read_text(encoding="utf-8")
    for node in ast.parse(src).body:
        if isinstance(node, ast.Assign) and any(getattr(t, "id", None) == "SOLVER_JS" for t in node.targets):
            return ast.literal_eval(node.value)
    raise ValueError(f"{sm.R3_SCRIPTS}/build_spring_model.py has no SOLVER_JS")
