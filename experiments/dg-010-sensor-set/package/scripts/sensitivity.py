"""How the centre-of-mass result of kin_error.py moves with the two readings it rests on: how a maker's accuracy bound is turned into
a standard deviation, and which accuracy figure of the ring encoder holds once it is mounted.

Standing pose, the support foot flat (the `flat` mode), every sensed joint on the ring encoder (set A2c). Also the largest encoder
bound that still passes, and the tilt accuracy an IMU would need to do the job alone.
Writes data/results/sensitivity.json. Entry point: python sensitivity.py
"""
from __future__ import annotations

import math

import numpy as np

import kin_error as ke
import sensorlib as sl


def main() -> None:
    mujoco, m, d = sl.load_model()
    h = sl.hinges(mujoco, m)
    cat, S = sl.catalogue(), sl.sets()
    groups = S["joint_groups"]
    q = ke.poses(mujoco, m, d, h)["single"]
    _, Jf, rel0 = ke.jacobians(mujoco, m, d, q, h, "right")
    sensed = list(h)      # review 2: every hinge, the locked ones included, in the worst pose (single support)
    unit = np.sqrt(sum((Jf[n] * ke.DEG) ** 2 for n in sensed))          # metres of CoM error per degree of sigma on every joint
    per_deg_mm = float(np.max(unit) * 1000)
    ring = cat["encoder.rls-aksim-2-mb029"]
    bounds = {"as installed, worst-case fit": sl.fig(ring, "accuracy_deg"),
              "before installation": sl.fig(ring, "accuracy_before_install_deg"),
              "after self-calibration": sl.fig(ring, "accuracy_self_cal_deg")}
    readings = {"uniform (bound / sqrt 3), the scorer's reading": 1 / math.sqrt(3), "the bound is one sigma": 1.0, "the bound is three sigma": 1 / 3}
    table = {}
    for bname, b in bounds.items():
        table[bname] = {"bound_deg": b}
        for rname, k in readings.items():
            v = 3 * per_deg_mm * b * k
            table[bname][rname] = {"com_3sigma_mm": v, "passes_5mm": bool(v <= 5.0)}
    ankles_only = np.sqrt(sum((Jf[n] * ke.DEG) ** 2 for n in sensed if n.startswith("ankle") and n.endswith("right")))
    sl.write("sensitivity.json", {
        "pose": "single", "mode": "flat", "com_error_mm_per_deg_of_sigma_on_every_joint": per_deg_mm,
        "share_of_variance_from_the_support_ankle": float((np.max(ankles_only) * 1000 / per_deg_mm) ** 2),
        "largest_bound_that_passes_deg": {r: 5.0 / (3 * per_deg_mm * k) for r, k in readings.items()},
        "table": table,
        "sole_tilt": {
            "what": "the flat-foot reference assumes a level floor and a sole that lies flat on it; an unknown tilt of the sole moves the "
                    "centre of mass estimate by its height times the tilt. The largest one-sigma tilt the 5 mm margin still allows on "
                    "top of the as-installed ring encoders (uniform reading), and what a few tilts cost",
            "largest_one_sigma_tilt_deg": float(math.sqrt(max(0.0, (5.0 / 3) ** 2 - (per_deg_mm * bounds["as installed, worst-case fit"] / math.sqrt(3)) ** 2)) / 1000 / rel0[2] / ke.DEG),
            "com_3sigma_mm_at_tilt_deg": {str(t): float(3 * math.hypot(per_deg_mm * bounds["as installed, worst-case fit"] / math.sqrt(3), rel0[2] * 1000 * t * ke.DEG)) for t in (0.05, 0.1, 0.5)},
            "largest_one_sigma_tilt_with_self_calibrated_rings_deg": float(math.sqrt((5.0 / 3) ** 2 - (per_deg_mm * bounds["after self-calibration"] / math.sqrt(3)) ** 2) / 1000 / rel0[2] / ke.DEG)},
        "imu_alone": {"com_height_m": float(rel0[2]), "tilt_one_sigma_needed_deg": float(5.0 / 3 / 1000 / rel0[2] / ke.DEG)},
    }, "sensitivity.py")


if __name__ == "__main__":
    main()
