"""Round-1 answer to Athena (C6): the shoulder-channel gap of every scored arrangement, recomputed without the 1 mm surface sampling.

`trunkfit.Trunk.channel_gap` measures from sampled points of the module's surface to the channel's axis. Here the channel's axis (SJC to 60 mm medially along
the member) is sampled every 0.02 mm and the module's analytic signed distance is read at those points, so the only sampling left is 0.02 mm along a straight
segment. Writes data/fine_check.json.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import trunkfit as tf

HERE = Path(__file__).resolve().parent
STEP_MM = 0.02


def channel_gap_fine(T: tf.Trunk, centre, axis) -> float:
    out = np.inf
    for s in (1.0, -1.0):
        m = np.array([1.0, s, 1.0])
        a, b = T.sjc * m, T.channel_end * m
        n = int(np.linalg.norm(b - a) / STEP_MM) + 1
        pts = a + np.linspace(0.0, 1.0, n)[:, None] * (b - a)
        out = min(out, float(T.sdf(centre, axis)(pts).min()) - T.R_B)
    return out


def main() -> int:
    T = tf.Trunk()
    rows = json.loads((HERE / "data" / "candidates.json").read_text(encoding="utf-8"))["candidates"]
    out, worst = [], 0.0
    for r in rows:
        fine = min(channel_gap_fine(T, np.array(m["centre_mm"], float), np.array(m["axis"], float)) for m in r["modules"])
        d = fine - r["channel_gap_min_mm"]
        worst = max(worst, abs(d))
        out.append({"name": r["name"], "channel_gap_sampled_mm": r["channel_gap_min_mm"], "channel_gap_fine_mm": round(fine, 3), "difference_mm": round(d, 3),
                    "gate3_fine": bool(fine >= T.clearance)})
    flips = [o["name"] for o in out if o["gate3_fine"] != (o["channel_gap_sampled_mm"] >= T.clearance)]
    doc = {"segment_step_mm": STEP_MM, "largest_abs_difference_mm": round(worst, 3), "gate3_verdicts_changed": flips, "rows": out}
    (HERE / "data" / "fine_check.json").write_text(json.dumps(doc, indent=1) + "\n", encoding="utf-8")
    print("largest |fine - sampled|", round(worst, 3), "mm; gate 3 verdicts changed:", flips)
    for o in out:
        if "pelvis mid + thorax pair, axes y/y [g3_full_tube]" in o["name"] or abs(o["difference_mm"]) == round(worst, 3):
            print(o)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
