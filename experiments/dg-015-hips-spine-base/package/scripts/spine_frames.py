"""spine_frames.py (dg-015): the lumbar levels, their pivots and stops, and the reserved lumbar column, carried from the CAD workbench frame
into the pelvis's oracle frame E (mm: x forward, y left, z up, origin at the LJC plane on the hip line), as analysis/pelvis_bone.py carries
the bones. Writes package/data/spine_base.json. Run from the repo root: python experiments/dg-015-hips-spine-base/package/scripts/spine_frames.py
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / "tools"))
OUT = Path(__file__).resolve().parents[1] / "data" / "spine_base.json"
LEVELS = ["L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]


def trunk_to_pelvis():
    """f(points in the workbench frame) -> the pelvis oracle frame, and the pelvis origin."""
    from envelope import bodies as bd, liveorigin, masses, trial
    from envelope.column import workbench_to_mesh
    inp = trial.load_inputs(ROOT, ROOT / "data/makehuman/freyja-body-v3.obj")
    reg = trial.make_registration(inp, trial.find_features(inp), "chords")
    tm = bd.trunk_map(inp, reg, masses.load_dumas_table1(ROOT))
    o = np.asarray(liveorigin.live_origins(inp, reg, tm)["pelvis"], float)
    return lambda P: tm.apply(workbench_to_mesh(np.atleast_2d(np.asarray(P, float)))) - o


def main() -> int:
    f = trunk_to_pelvis()
    sm = json.loads((ROOT / "data/skeleton/spine_model.json").read_text(encoding="utf-8"))
    sc = json.loads((ROOT / "data/skeleton/spine_column.json").read_text(encoding="utf-8"))
    r = lambda v: [round(float(x), 2) + 0.0 for x in v]
    levels = []
    for lv in sm["levels"]:
        if lv["name"] not in LEVELS:
            continue
        p = np.array(lv["machine"]["pivot_mm"])
        fr = lv["frame"]
        to_dir = lambda d: (f(p + 100.0 * np.array(d)) - f(p))[0] / 100.0
        levels.append({"name": lv["name"], "pivot_mm": r(f(p)[0]), "ap": r(to_dir(fr["ap"])), "ml": r(to_dir(fr["ml"])), "n": r(to_dir(fr["n"])),
                       "stops_deg": lv["machine"]["stops_deg"]})
    column = []
    for e in sc["levels"]:
        if e["level"] not in ("L1", "L2", "L3", "L4", "L5"):
            continue
        y0, y1 = e["y_mm"]
        cx, cz = e["centre_xz_mm"]
        lo, hi = f([cx, y0, cz])[0], f([cx, y1, cz])[0]
        column.append({"level": e["level"], "diameter_mm": e["diameter_mm"], "allowance_mm": sc["allowance_mm"], "bottom_mm": r(lo), "top_mm": r(hi),
                       "body_centre_mm": r(f(e["body_centre_mm"])[0]), "spinous_tip_mm": r(f(e["spinous_tip"]["mm"])[0])})
    hip = f([[41.6, 874.2, 87.8]])[0]
    doc = {"schema": "dg-015-spine-base/1", "generated_by": "experiments/dg-015-hips-spine-base/package/scripts/spine_frames.py",
           "frame": "pelvis oracle frame E, mm: x forward, y left, z up", "levels": levels, "column": column,
           "check_hip_centre_right_mm": r(hip), "sources": ["data/skeleton/spine_model.json", "data/skeleton/spine_column.json"]}
    OUT.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {OUT.relative_to(ROOT)}; hip centre check {r(hip)}")
    for lv in levels:
        print(lv["name"], lv["pivot_mm"], lv["n"], lv["stops_deg"])
    for c in column:
        print(c["level"], c["diameter_mm"], c["bottom_mm"], c["top_mm"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
