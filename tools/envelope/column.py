"""The spine column as reserved components (memo 115, Joe's choice of 2026-12-12): `fy envelope column` turns data/skeleton/spine_column.json (one
vertical cylinder per vertebra, T1 to L5, from the fitted skeleton, in the CAD workbench frame) into a components/1 registry per trunk body,
data/envelope/reserved/<body>.yaml, in that body's model frame. It replaces `fy envelope reserve` (the pinned AKH70 modules of reservations.yaml,
memo 106) and the corridor column as the spine volume the fall room, shoulder room, fall arc and packaging read.

Frames. The workbench is the envelope's mesh with its axes turned (x anterior, y up, z right against x anterior, y left, z up; the same vertices).
The live registration's trunk map (bodies.TrunkMap: the legs' shear in x and y, the sheet's height map in z) carries a point into the conformed
frame the trunk bodies are built in; a body's oracle frame has its origin at (the hip line, the shear's y, the body's upper sheet plane), as
liveorigin.live_origins gives it; the model frame is the oracle's less frames.model_to_segment_mm (x + hjc_x). A level is cut at the bodies'
planes, so a vertebra that straddles a joint plane is two components with one id, one in each body.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from . import registry

SPINE = "data/skeleton/spine_column.json"
BODIES = ("thorax", "abdomen", "pelvis")
CLEARANCE_MM = 5.0           # the gap kept to any neighbour, as every reserved part carries (memo 106's modules, Harmonia's policy clearance)
MIN_PIECE_MM = 0.5           # a cut piece shorter than this is dropped (a level that only touches a plane)


def workbench_to_mesh(P) -> np.ndarray:
    P = np.atleast_2d(np.asarray(P, float))
    return np.c_[P[:, 0], -P[:, 2], P[:, 1]]


def pieces(level: dict, tm, bodies: dict, hjc_x_mm: float) -> dict:
    """{body: component} for one level: its cylinder carried into the conformed frame and cut at each body's planes. `bodies` maps a body to
    {"upper", "lower" (conformed heights), "origin" (its oracle origin in the conformed frame)}."""
    cx, cz = level["centre_xz_mm"]
    lo, hi = level["y_mm"]
    a, b = tm.apply(workbench_to_mesh([[cx, lo, cz], [cx, hi, cz]]))
    out = {}
    for name, bd in bodies.items():
        z0, z1 = max(a[2], bd["lower"]), min(b[2], bd["upper"])
        if z1 - z0 < MIN_PIECE_MM:
            continue
        o = bd["origin"]
        out[name] = {"id": f"part.spine.{level['level'].lower()}", "name": f"spine_{level['level'].lower()}", "status": "reserved", "owner": name,
                     "primitive": {"type": "cylinder", "diameter": round(float(level["diameter_mm"]), 3), "length": round(float(z1 - z0), 3)},
                     "pose": {"tx": round(float(a[0] - o[0] + hjc_x_mm), 3), "ty": round(float(a[1] - o[1]), 3), "tz": round(float((z0 + z1) / 2 - o[2]), 3),
                              "rx": 0, "ry": 0, "rz": 0},
                     "clearance_mm": CLEARANCE_MM, "source": f"{SPINE} {level['level']} ({level['zone']})"}
    return out


def build(root: Path) -> tuple:
    """(registry documents by body, the result summary) from the live registration and the committed spine column."""
    from . import bodies as bd, frames, liveorigin, masses, trial, trunk
    root = Path(root)
    spine = json.loads((root / SPINE).read_text(encoding="utf-8"))
    inp = trial.load_inputs(root, root / "data/makehuman/freyja-body-v3.obj")
    feats = trial.find_features(inp)
    reg = trial.make_registration(inp, feats, "chords")
    tm = bd.trunk_map(inp, reg, masses.load_dumas_table1(root))
    sheet = trunk.sheet_nodes(inp.sheet)
    origins = liveorigin.live_origins(inp, reg, tm)
    hjc_x = frames.hjc_x_in_pelvis_mm(root / "params/snapshot.csv")
    planes = {n: {"upper": float(sheet[bd.PLANES[n][0]]), "lower": float(sheet[bd.PLANES[n][1]]), "origin": tuple(origins[n])} for n in BODIES}
    docs = {n: [] for n in BODIES}
    for lv in spine["levels"]:
        for n, comp in pieces(lv, tm, planes, hjc_x).items():
            docs[n].append(comp)
    regs = {n: {"schema": registry.SCHEMA, "segment": n, "components": c} for n, c in docs.items() if c}
    summary = {"generated_by": "fy envelope column; do not edit, rerun", "spine_column": spine["inputs"], "allowance_mm": spine["allowance_mm"],
               "clearance_mm": CLEARANCE_MM, "model_hjc_x_mm": round(hjc_x, 6),
               "bodies": {n: {"registry": f"data/envelope/reserved/{n}.yaml", "levels": [c["id"].rsplit(".", 1)[1].upper() for c in c_],
                              "volume_l": round(sum(np.pi * (c["primitive"]["diameter"] / 2) ** 2 * c["primitive"]["length"] for c in c_) / 1e6, 4)}
                          for n, c_ in docs.items() if c_}}
    return regs, summary
