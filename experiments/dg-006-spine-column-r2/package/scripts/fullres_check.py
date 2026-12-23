"""Body-centre check at full resolution: is the 2 mm decimation the only gap between the regenerated meshes and spine_column.json?

Usage: python fullres_check.py --source DIR --pelvis-source FILE [--out FILE]

Rebuilds the fitted bones with analysis/torso_skeleton_fit.py's fit_bones (the function analysis/spine_column.py reads the vertebrae
from; it writes nothing), then for T7 to L5 applies tools/skeleton/fit.py's body_centre and the most-posterior-vertex tip rule to
(a) the full-resolution fitted vertebra and (b) the same vertebra decimated as the exported OBJ is (tools/skeleton/geometry.py
decimate, 2 mm), and reports each against data/skeleton/spine_column.json. mm, rounded to 0.01. No timestamps, no absolute paths.
"""
import argparse
import json
import sys
from pathlib import Path

import numpy as np

REPO = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "analysis"))

from skeleton import column, fit, geometry as g, torso  # noqa: E402
import torso_skeleton_fit as tsf  # noqa: E402

PART_OF = dict(zip(column.LEVELS, fit.SPINE_ORDER[1:] + torso.LUMBAR_ORDER[1:]))
CHECK = ["T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]
DEFAULT_OUT = "experiments/dg-006-spine-column-r2/package/data/fullres_check.json"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--source", required=True)
    ap.add_argument("--pelvis-source", required=True)
    ap.add_argument("--out", default=DEFAULT_OUT)
    a = ap.parse_args(argv)
    b = tsf.fit_bones(REPO, Path(a.source), Path(a.pelvis_source))
    sc = {row["level"]: row for row in json.loads((REPO / "data/skeleton/spine_column.json").read_text())["levels"]}
    rows = []
    for lv in CHECK:
        v, f = b.fitted[PART_OF[lv]]
        vd, _ = g.decimate(v, f, tsf.DECIMATE_MM)
        ref_c, ref_t = np.array(sc[lv]["body_centre_mm"]), np.array(sc[lv]["spinous_tip"]["mm"])
        row = {"vertebra": lv, "part": PART_OF[lv]}
        for tag, vv in (("full", v), ("decimated", vd)):
            row[f"body_centre_offset_{tag}_mm"] = round(float(np.linalg.norm(fit.body_centre(vv) - ref_c)), 2)
            row[f"spinous_tip_offset_{tag}_mm"] = round(float(np.linalg.norm(vv[np.argmin(vv[:, 0])] - ref_t)), 2)
        rows.append(row)
    out = {"generated_by": "experiments/dg-006-spine-column-r2/package/scripts/fullres_check.py",
           "reference": "data/skeleton/spine_column.json", "rows": rows,
           "max_full_mm": max(r["body_centre_offset_full_mm"] for r in rows),
           "max_decimated_mm": max(r["body_centre_offset_decimated_mm"] for r in rows)}
    p = REPO / a.out
    p.write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print("wrote %s: body centre offset max %.2f mm full, %.2f mm decimated" % (a.out, out["max_full_mm"], out["max_decimated_mm"]))


if __name__ == "__main__":
    main()
