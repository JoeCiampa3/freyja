"""Checkpoint B's analysis of ranked candidates (G-P2): the smallest single relaxation that makes a candidate feasible with everything else held, the wall slack, and the
description of each candidate (parameters, parts, per-term violations, reported quantities, registration sensitivity).

A relaxation is "single": it is offered only when the candidate's violations all belong to the one limit it relaxes, and its amount is the least that brings the score to 0
(each is checked by re-scoring in the tests). Kinds and their nominal values (for "smallest", the amount as a fraction of the nominal):
  t            the shell, nominal 5 mm (adr-0007 D4)
  wall         the minimum wall, nominal 3.0 mm
  clearance    part-to-part clearance, nominal the largest clearance among the violating pairs (2 mm in every family)
  sigma_floor  the conditioning floor, nominal 0.5
  limits       one kind of transmission or travel limit (ratio, D/d, span geometry, drum travel), nominal its minimum
  rom          one hip joint's limit on one side, reduced by `deg`; nominal the joint's full range
"""
from __future__ import annotations

import numpy as np

from . import families, scoring

ROM_TOL_DEG = 0.5            # bisection tolerance of the ROM relaxation: the sweep is sampled at 5 deg on single axes and 15 deg on the grid, so finer means nothing
WALL_TOL_MM = 0.1            # bisection tolerance of the wall slack
WALL_MAX_MM = 15.0           # the slack search stops here and says so
LIMIT_KINDS = ("ratio R/r", "capstan D/d", "drum D/d", "idler D/d", "span geometry", "drum travel")
SWEEP_TERMS = {"self", "reserved"}


def _only(r, allowed) -> bool:
    return bool(r["binding_terms"]) and set(r["binding_terms"]) <= set(allowed)


def relaxations(c, ctx, r) -> dict:
    out = {}
    T, W = scoring.T_SHELL_MM, scoring.WALL_MIN_MM
    terms = r["terms"]
    if _only(r, {"skin"}):
        items = terms["skin"]["items"]
        m = min(e["margin_mm"] for e in items)
        over = max(e["overrun_mm"] for e in items)
        ok = m > 0 and over <= 0
        out["t"] = {"feasible": ok, "value": m if ok else None, "nominal": T, "fraction": (T - m) / T if ok else None,
                    "why": None if ok else ("a part is outside the skin or the slab: no shell makes it fit")}
    if _only(r, {"wall"}):
        m = min(e["value"] for e in terms["wall"]["items"])
        out["wall"] = {"feasible": m > 0, "value": m, "nominal": W, "fraction": (W - m) / W}
    if _only(r, {"self", "left_hip"}):
        items = terms["self"]["items"] + terms["left_hip"]["items"]
        d = min(e["distance_mm"] for e in items)
        nom = max(e["clearance_mm"] for e in items)
        ok = d > 0
        out["clearance"] = {"feasible": ok, "value": d if ok else None, "nominal": nom, "fraction": (nom - d) / nom if ok else None,
                            "why": None if ok else "parts overlap: no clearance makes them fit"}
    if _only(r, {"conditioning"}):
        s = terms["conditioning"]["sigma_floor"]
        out["sigma_floor"] = {"feasible": s > 0, "value": s, "nominal": scoring.SIGMA_FLOOR, "fraction": (scoring.SIGMA_FLOOR - s) / scoring.SIGMA_FLOOR}
    if _only(r, {"transmission", "rom"}):
        items = terms["transmission"]["items"] + terms["rom"]["items"]
        kinds = {next((k for k in LIMIT_KINDS if k in e["limit"]), e["limit"]) for e in items}
        if len(kinds) == 1:
            k = kinds.pop()
            v = min(e["value"] for e in items) if k != "drum travel" else None
            if k == "drum travel":                      # value is the usable wrap, minimum the range needed: relaxing means a larger usable wrap
                need = max(e["minimum"] for e in items)
                nom = items[0]["value"]
                out["limits"] = {"feasible": True, "kind": k, "value": need, "nominal": nom, "fraction": (need - nom) / nom, "relax": None}
            else:
                nom = items[0]["minimum"]
                out["limits"] = {"feasible": v > 0, "kind": k, "value": v, "nominal": nom, "fraction": (nom - v) / nom, "relax": {"limits": {k: v}}}
    feas = {k: v for k, v in out.items() if v.get("feasible")}
    out["smallest"] = ({"kind": min(feas, key=lambda k: feas[k]["fraction"]), **feas[min(feas, key=lambda k: feas[k]["fraction"])]} if feas else None)
    return out


def rom_mask(kin, joint: int, side: str, deg: float) -> np.ndarray:
    """The sweep samples inside the model's range with joint `joint`'s `side` ("hi" or "lo") limit pulled in by `deg` degrees."""
    lo, hi = kin.limits_deg[joint]
    a = kin.angles_deg[:, joint]
    return a <= hi - deg + 1e-9 if side == "hi" else a >= lo + deg - 1e-9


def rom_relaxation(c, ctx, r) -> dict:
    """The least reduction of one hip limit (one joint, one side) that makes the candidate feasible, when only sweep-dependent terms are violated. Sides are tried where the
    binding pose sits in the outer half of that side's range; each by bisection to ROM_TOL_DEG, after checking that pulling the limit to neutral would be enough."""
    if not _only(r, SWEEP_TERMS):
        return {"feasible": False, "why": "a violated term does not depend on the sweep"}
    kin = ctx.kin
    items = r["terms"]["self"]["items"] + r["terms"]["reserved"]["items"]
    if any(e["levels"][0] == e["levels"][1] for e in items if "levels" in e):
        return {"feasible": False, "why": "a violated pair is on one link: no range of motion separates it"}
    pose = kin.angles_deg[items[0]["sweep_index"]]
    best = None
    for j, (lo, hi) in enumerate(kin.limits_deg):
        for side, lim in (("hi", hi), ("lo", lo)):
            if lim == 0 or pose[j] / lim < 0.5:
                continue
            full = abs(lim)
            if scoring.score(c, ctx, mask=rom_mask(kin, j, side, full))["score"] > 0:
                continue
            a, b = 0.0, full
            while b - a > ROM_TOL_DEG:
                mid = (a + b) / 2
                if scoring.score(c, ctx, mask=rom_mask(kin, j, side, mid))["score"] > 0:
                    a = mid
                else:
                    b = mid
            if best is None or b < best["deg"]:
                best = {"feasible": True, "joint": j, "joint_name": kin.joint_names[j], "side": side, "deg": b, "limit_deg": lim, "new_limit_deg": lim - b if side == "hi" else lim + b,
                        "fraction": b / (hi - lo)}
    return best or {"feasible": False, "why": "no single limit pulled to neutral clears it"}


def wall_slack(builder, ctx, w0: float):
    """The largest uniform wall w >= w0 at which builder(w) still scores 0 (None when builder(w0) does not); WALL_MAX_MM when it never fails below that."""
    if scoring.score(builder(w0), ctx)["score"] > 0:
        return None
    if scoring.score(builder(WALL_MAX_MM), ctx)["score"] == 0:
        return WALL_MAX_MM
    a, b = w0, WALL_MAX_MM
    while b - a > WALL_TOL_MM:
        mid = (a + b) / 2
        if scoring.score(builder(mid), ctx)["score"] == 0:
            a = mid
        else:
            b = mid
    return a


def family_wall_builder(fam, x, kin):
    """Every wall gene of a family's vector (the housings' and the members') set to one value w."""
    names = [p.name for p in families.params(fam)]
    idx = [i for i, n in enumerate(names) if n.endswith("_wall_mm")]

    def b(w):
        y = np.array(x, float).copy()
        y[idx] = w
        return families.build(fam, y, kin)
    return b


def describe(fam, x, ctx, deep=True) -> dict:
    c = families.build(fam, x, ctx.kin)
    r = scoring.score(c, ctx)
    rep = families.reported(c, ctx.kin)
    parts = [{"name": p.name, "level": p.level, "role": p.role, "shape": p.shape, "centre_mm": [round(float(v), 2) for v in p.t],
              "axis": [round(float(v), 4) for v in p.R[:, 2]], "wall_mm": p.wall_mm, "note": p.note} for p in c.parts]
    out = {"family": fam, "x": [float(v) for v in x], "params": c.params, "score": r["score"], "feasible": r["score"] == 0.0,
           "terms": {t: round(v["violation"], 4) for t, v in r["terms"].items()}, "binding_term": r["binding_term"],
           "binding": {t: _clean(r["terms"][t]["binding"]) for t in r["binding_terms"]},
           "skin_margin_mm": r["skin_margin_mm"], "skin_binding": _clean(r["skin_binding"]), "registration_sensitive": r["registration_sensitive"],
           "sigma_floor": r["terms"]["conditioning"]["sigma_floor"], "coupled": r["terms"]["conditioning"]["coupled"],
           "reported": rep, "parts": parts, "joins": sorted(sorted(j) for j in c.joins)}
    if deep:
        out["relaxations"] = relaxations(c, ctx, r)
        out["rom_relaxation"] = rom_relaxation(c, ctx, r) if r["score"] > 0 else None
        out["wall_slack_mm"] = wall_slack(family_wall_builder(fam, x, ctx.kin), ctx, min(p.wall_mm for p in c.parts if p.wall_mm is not None)) if r["score"] == 0 else None
    return out


def _clean(d):
    if d is None:
        return None
    return {k: v for k, v in d.items() if not k.startswith("_")}
