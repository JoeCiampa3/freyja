"""
wbc_learn: small learned changes to a walking step, for the whole-body controller (sim/controllers/wbc.py). Pure numpy; no MuJoCo,
no files: the numbers come with the scenario (walk_learned), fitted offline on practice walks by sim/scripts/protolearn.py.

Once per step, as the foot lifts, the controller describes how she is doing (step_state) and the policy answers with three small
changes to that step: how much further ahead and further out the foot lands (m), and by what share its swing is longer. The answer
is linear, change = gains x (state less its usual value), held to `most`, and grows in with the speed from from_mps to full_mps.
Without walk_learned nothing here is used and every step is the plan's.
"""
from __future__ import annotations

import math

import numpy as np

CHANGES = ("ahead_m", "outward_m", "swing_share")
STATES = ("ahead_error_m", "outward_error_m", "ahead_speed_error_mps", "outward_speed_mps", "late_s", "miss_m", "hip_height_m",
          "roll_outward_rad", "roll_rate_outward_radps")


def step_state(*, xi, xi_ref, vcom, speed, forward, outward, late_s, miss_m, hip_height_m, pelvis_R, pelvis_rate) -> dict:
    """What the policy is told as a foot lifts. forward, outward: unit vectors (2,) along the walk and to the lifting foot's side;
    pelvis_rate: the pelvis's angular velocity in its own axes. Everything sideways counts towards the lifting foot, so that one
    set of numbers serves both feet."""
    e = np.asarray(xi, dtype=float)[:2] - np.asarray(xi_ref, dtype=float)[:2]
    v = np.asarray(vcom, dtype=float)[:2]
    left = np.array([-forward[1], forward[0]])
    sign = 1.0 if float(left @ np.asarray(outward)) > 0.0 else -1.0
    return {"ahead_error_m": float(e @ forward), "outward_error_m": float(e @ outward),
            "ahead_speed_error_mps": float(v @ forward) - float(speed), "outward_speed_mps": float(v @ outward),
            "late_s": float(late_s), "miss_m": float(miss_m), "hip_height_m": float(hip_height_m),
            "roll_outward_rad": sign * math.asin(min(max(float(pelvis_R[2, 1]), -1.0), 1.0)),
            "roll_rate_outward_radps": sign * float(pelvis_rate[0])}


class StepPolicy:
    """spec (walk_learned): usual {state: value}; gains {change: {state: change per unit of the state's error}}; most {change: its
    largest size}; from_mps, full_mps."""

    def __init__(self, spec: dict):
        if set(spec["usual"]) != set(STATES) or set(spec["most"]) != set(CHANGES) or set(spec["gains"]) != set(CHANGES):
            raise ValueError("wbc_learn: walk_learned must name every state and every change, and nothing else")
        self.usual = np.array([float(spec["usual"][s]) for s in STATES])
        self.gains = np.array([[float(spec["gains"][c][s]) for s in STATES] for c in CHANGES])
        self.most = np.array([float(spec["most"][c]) for c in CHANGES])
        self.v0, self.v1 = float(spec["from_mps"]), float(spec["full_mps"])
        if not self.v1 > self.v0 or np.any(self.most < 0.0) or not np.all(np.isfinite(self.gains)) or not np.all(np.isfinite(self.usual)):
            raise ValueError("wbc_learn: walk_learned needs full_mps above from_mps, sizes of at least 0 and finite numbers")

    def share(self, speed) -> float:
        return min(max((float(speed) - self.v0) / (self.v1 - self.v0), 0.0), 1.0)

    def changes(self, state: dict, speed) -> np.ndarray:
        """-> (ahead m, outward m, swing share). A state that is not finite changes nothing."""
        x = np.array([float(state[s]) for s in STATES]) - self.usual
        k = self.share(speed)
        if k == 0.0 or not np.all(np.isfinite(x)):
            return np.zeros(len(CHANGES))
        return k * np.clip(self.gains @ x, -self.most, self.most)
