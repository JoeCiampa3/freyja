"""
The Harmonia tab (body plans brief 1, Joe's addition at dispatch): the body plan board as a page. It serves the committed
bodyplan/derived/level0.json as `fy bodyplan build` wrote it, says whether it is stale (its inputs hash against the one the authored files,
records, ledgers and model file give now, computed by tools/bodyplan without mujoco), and builds nothing. The browser renders the ranked
plans, each plan's segment fills against the clear and tight lines, the tenants, what decides the ranking and the open ports
(static/harmonia.js).

Imports neither mujoco nor adsk.
"""
from __future__ import annotations

import json
from pathlib import Path

from bodyplan import level0 as bp_level0
from bodyplan import load as bp_load

BUILD_HINT = "python tools/fy bodyplan build"


def board_doc(root) -> tuple:
    """(status, document). 200 with built false when level0.json does not exist."""
    root = Path(root)
    path = root / bp_level0.OUT_JSON
    if not path.is_file():
        return 200, {"built": False, "path": bp_level0.OUT_JSON, "hint": BUILD_HINT}
    try:
        doc = bp_level0.expand(json.loads(path.read_text(encoding="utf-8")))   # the browser gets every plan whole (memo 110)
    except (ValueError, KeyError, IndexError, TypeError) as e:
        return 500, {"error": f"{bp_level0.OUT_JSON} does not parse: {e}"}
    try:
        now = bp_level0.inputs_hash(bp_load.load(root))
    except Exception as e:  # an authored file the loader cannot read: the board is still shown, its freshness unknown
        now = None
        doc.setdefault("notes", []).append(f"the inputs could not be read to check freshness ({type(e).__name__})")
    return 200, {"built": True, "path": bp_level0.OUT_JSON, "board": bp_level0.OUT_MD, "stale": now is not None and now != doc.get("inputs"),
                 "inputs_now": now, "hint": BUILD_HINT, "level0": doc}
