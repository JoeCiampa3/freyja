"""The shoulder's adduction limit as a function of flexion (decision 0043 D3 to D5): the reader of data/shoulder/adduction_map.json.

The sheet holds one number for shoulder adduction, the joint's own end, and the model's `shoulder_aa` range is a box built from it. Where the body is in the way of the arm
depends on how far the arm is flexed, and that is in the map: two lines over `shoulder_fe`, both in degrees of `shoulder_aa` (positive adduction, toward the midline):

  the free line   the first contact of the straight arm's rigid skin with the body's: at or below it nothing touches;
  the hard line   the smaller of the joint's own end and the forearm's first contact with the body.

They cut the box into three zones: "free" (at or below the free line), "press" (between the lines: the upper arm is pressed into the chest, reachable only where the shells give
or are cut back) and "blocked" (past the hard line). Anything that commands or judges a combined shoulder pose reads the lines here; in v1 the free line is the limit for a
commanded pose (0043 D4).

This module reads the file's short table only (25 rows; linear between rows; inside a step interval, where the first contact jumps to another body, the lower of the interval's
two ends). It needs no envelope cache and no model. The map is for the right arm, straight, at zero rotation, with the rest of the body at the model's zero pose; the left arm is
its mirror, so the same lines hold for `shoulder_fe_left` and `shoulder_aa_left`. It does not cover a bent and rotated arm, or the hand (see the generator,
analysis/shoulder_adduction_map.py).

Outside the map's flexion range the lines are not defined and the functions raise: nothing is extrapolated.
"""
from __future__ import annotations

import bisect
import json
import math
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
MAP_FILE = REPO / "data" / "shoulder" / "adduction_map.json"

ZONES = ("free", "press", "blocked")


class AdductionMap:
    """The two lines of one adduction-map document."""

    def __init__(self, doc: dict, source: str):
        table = doc["table"]
        rows = sorted(table["rows"], key=lambda r: r["fe_deg"])
        self.source = source
        self.joint_end_deg = float(doc["joint"]["value_deg"])
        self.gate_deg = float(table["gate_deg"])
        self._fe = [float(r["fe_deg"]) for r in rows]
        self._y = {"free": [float(r["free_deg"]) for r in rows], "hard": [float(r["hard_deg"]) for r in rows]}
        self._steps = {"free": [tuple(map(float, s)) for s in table.get("steps_free", [])], "hard": [tuple(map(float, s)) for s in table.get("steps_hard", [])]}
        self.fe_min_deg, self.fe_max_deg = self._fe[0], self._fe[-1]

    def _interp(self, line: str, fe: float) -> float:
        x, y = self._fe, self._y[line]
        i = min(max(bisect.bisect_right(x, fe) - 1, 0), len(x) - 2)
        w = (fe - x[i]) / (x[i + 1] - x[i])
        return y[i] + w * (y[i + 1] - y[i]) if w not in (0.0, 1.0) else (y[i] if w == 0.0 else y[i + 1])

    def _read(self, line: str, fe_deg: float) -> float:
        fe = float(fe_deg)
        if math.isnan(fe) or not self.fe_min_deg <= fe <= self.fe_max_deg:
            raise ValueError(f"shoulder flexion {fe_deg} deg is outside the adduction map's range, {self.fe_min_deg} to {self.fe_max_deg} deg ({self.source}); the map is not "
                             f"extrapolated")
        for lo, hi in self._steps[line]:
            if lo < fe < hi:
                return min(self._interp(line, lo), self._interp(line, hi))
        return self._interp(line, fe)

    def free_limit(self, fe_deg: float) -> float:
        """Adduction (deg) at which the straight arm's rigid skin first touches the body, at this flexion."""
        return self._read("free", fe_deg)

    def hard_limit(self, fe_deg: float) -> float:
        """Adduction (deg) past which the pose is blocked at this flexion: the joint's own end, or the forearm in the body."""
        return self._read("hard", fe_deg)

    def zone(self, fe_deg: float, aa_deg: float) -> str:
        """"free", "press" or "blocked" for the pose (flexion, adduction). A pose on a line belongs to the zone below it."""
        if aa_deg <= self.free_limit(fe_deg):
            return "free"
        return "press" if aa_deg <= self.hard_limit(fe_deg) else "blocked"

    def free_margin(self, fe_a_deg: float, fe_b_deg: float, aa_deg: float) -> float:
        """The smallest free line over the flexion interval, less `aa_deg`: how far (deg) an arm that used that flexion range and reached that adduction stayed on the free side
        (negative: past the free line). The interval is clipped to the map's own range; the minimum of a piecewise linear line is at an end or at a row."""
        lo, hi = sorted((float(fe_a_deg), float(fe_b_deg)))
        lo, hi = max(lo, self.fe_min_deg), min(hi, self.fe_max_deg)
        if lo > hi:
            raise ValueError(f"shoulder flexion {fe_a_deg} to {fe_b_deg} deg does not meet the adduction map's range, {self.fe_min_deg} to {self.fe_max_deg} deg ({self.source})")
        at = [lo, hi] + [f for f in self._fe if lo < f < hi]
        return min(self.free_limit(f) for f in at) - float(aa_deg)


def load(path=None) -> AdductionMap:
    """The committed map (data/shoulder/adduction_map.json), or the document at `path`."""
    p = Path(path) if path is not None else MAP_FILE
    try:
        source = p.resolve().relative_to(REPO).as_posix()
    except ValueError:
        source = p.name
    return AdductionMap(json.loads(p.read_text(encoding="utf-8")), source)
