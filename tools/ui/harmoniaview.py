"""
The Harmonia tab (body plans brief 1, Joe's addition at dispatch): the body plan board as a page. It serves the committed
bodyplan/derived/level0.json as `fy bodyplan build` wrote it, says whether it is stale (its inputs hash against the one the authored files,
records, ledgers and model file give now, computed by tools/bodyplan without mujoco), and builds nothing. The browser renders the ranked
plans, each plan's segment fills against the clear and tight lines, the tenants, what decides the ranking and the open ports
(static/harmonia.js), with the working picks of bodyplan/picks.yaml and the committed slot map (memo 158).

Imports neither mujoco nor adsk.
"""
from __future__ import annotations

import json
from pathlib import Path

from bodyplan import level0 as bp_level0
from bodyplan import load as bp_load
from bodyplan import picks as bp_picks

SLOTS = "bodyplan/derived/slots.json"
BUILD_HINT = "python tools/fy bodyplan build"


def _configs(stored: dict, doc: dict) -> None:
    """Memo 122: each scoped segment's distinct contents as the stored file lists them (local[seg], in order of first use by rank), without
    their tenant rows, with the number of plans that use each, as doc["configs"][seg]; and each plan's index into them as plan["pick"][seg]."""
    scope = stored.get("scope") or []
    local = stored.get("local") or {}
    used = {seg: [0] * len(local.get(seg, [])) for seg in scope}
    for p, row in zip(doc["plans"], stored.get("plans", [])):
        p["pick"] = dict(zip(scope, row["pick"]))
        for seg, i in p["pick"].items():
            used[seg][i] += 1
    doc["configs"] = {seg: [{**{k: v for k, v in e.items() if k != "tenants"}, "blocked": len(e.get("blocked") or []), "plans": used[seg][i]}
                            for i, e in enumerate(local.get(seg, []))] for seg in scope}


def _picks(root, doc: dict) -> dict:
    """Memo 158: the working picks as bodyplan/picks.yaml has them now, so undoing one shows at the next reload, and the plans that carry them."""
    v = bp_picks.view(root, doc)
    return {"file": bp_picks.FILE, "page": bp_picks.OUT_MD, "picks": [{k: p[k] for k in ("id", "status", "title", "why", "agreed", "reopen", "plans", "ids")} for p in v["picks"]],
            **{k: v[k] for k in ("on", "match", "total", "assumptions", "studying", "problems")}}


def _slots(root) -> dict | None:
    """Memo 158: the committed slot map, one line per motor and room: its spare room and the ways its shaft can point there."""
    path = Path(root) / SLOTS
    if not path.is_file():
        return None
    d = json.loads(path.read_text(encoding="utf-8"))
    out = {}
    for r in d["rows"]:
        fit = [n for n, v in r["directions"].items() if v["places"] or (v["best_mm"] is not None and v["best_mm"] >= 0)]
        out.setdefault(r["segment"], []).append({"motor": r["motor"], "region": r["region"], "best_mm": r["best_mm"], "ways": fit})
    return {"directions": list(d["directions"]), "motors": {m["name"]: {k: m[k] for k in ("diameter", "length", "use")} for m in d["motors"]}, "segments": out}


def board_doc(root) -> tuple:
    """(status, document). 200 with built false when level0.json does not exist."""
    root = Path(root)
    path = root / bp_level0.OUT_JSON
    if not path.is_file():
        return 200, {"built": False, "path": bp_level0.OUT_JSON, "hint": BUILD_HINT}
    try:
        stored = json.loads(path.read_text(encoding="utf-8"))
        doc = bp_level0.expand(stored)   # the browser gets every plan whole (memo 110)
        _configs(stored, doc)
        picks, slots = _picks(root, doc), _slots(root)
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return 500, {"error": f"{bp_level0.OUT_JSON} does not parse: {e}"}
    try:
        now = bp_level0.inputs_hash(bp_load.load(root))
    except Exception as e:  # an authored file the loader cannot read: the board is still shown, its freshness unknown
        now = None
        doc.setdefault("notes", []).append(f"the inputs could not be read to check freshness ({type(e).__name__})")
    return 200, {"built": True, "path": bp_level0.OUT_JSON, "board": bp_level0.OUT_MD, "stale": now is not None and now != doc.get("inputs"),
                 "inputs_now": now, "hint": BUILD_HINT, "level0": doc, "picks": picks, "slots": slots}
