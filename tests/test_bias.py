"""
Stage 1c T4: the gain-dependent bias of the PD hold, measured against the gain-independent static solve on the same pose.
Slow (two 8 s holds). It asserts only the qualitative claims; the numbers are in the Stage 1c recap.

Run from the repo root:
    python -m pytest tests -m slow
"""
import datetime as dt
import sys
import tempfile
import unittest
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import simrun  # noqa: E402
from runrecord_help import runrecord_in_a_fixture_repo  # noqa: E402,F401  (AC5: runrecord stamps from a fixture repo)

JOINTS = ("ankle_pdflex_right", "hip_fe_right")


def rms(record):
    return {n: j["torque_rms_nm"] for n, j in record["joints"].items()}


# memo 96 finding 7 and memo 104b: on the tilted-trunk models the hold's ankle bias does not shrink as the gain rises. At k 1.052736 (abdomen 11.9 deg, design-stance
# lean +0.265 deg) the held ankle torque is 1.306 N m at kp 1000 and 1.636 at kp 2000 against the static 0.299, and the knee's bias grows with the gain too (0.23 -> 0.61
# N m above static); at memo 96 (lean +0.494 deg) it was 1.31 < 1.64. So the bias is not a gravity sag shrinking as 1/kp, and the lean's sign is not the cause (memo 104
# had attributed all three tests to it). Joe's ruling of 2026-12-09: strict xfail.
# Memo 113b/113c: the stance change to the abdomen tilt 3.4 deg (record 0048, k 1.051120) flipped the ankle's order: 2.531 N m held at kp 1000 > 2.003 at
# kp 2000 (static 0.299), so the first test passes and its marker is gone (Joe's ruling on memo 113b, decision 6). The hip's hold-minus-static now grows
# with the gain (0.015 -> 0.046 N m, where it shrank 0.453 -> 0.022 at 11.9 deg), so the second test still fails and keeps the marker.
GAIN_ORDER_XFAIL = pytest.mark.xfail(strict=True, raises=AssertionError, reason=(
    "memo 96 finding 7, memo 104b: the PD hold's bias does not shrink with the gain on the tilted-trunk model (at 3.4 deg, memo 113c: the hip's "
    "hold-minus-static 0.015 -> 0.046 N m from kp 1000 to 2000; at 11.9 deg the ankle's held torque was kp1000 1.306 < kp2000 1.636 N m, static 0.299); "
    "owner Joe; remove when the hold's gain dependence is explained; review 2027-01-09"))


@pytest.mark.slow
class HoldBias(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.static = rms(simrun.run_scenario(simrun.load_scenario("stand_static"), runs_dir=cls.tmp.name,
                                             now=dt.datetime(2026, 10, 12, 9, 0)).record)
        cls.held = {}
        for i, kp in enumerate((1000.0, 2000.0)):
            scn = simrun.apply_overrides(simrun.load_scenario("hold_pose"), [f"params.kp_nm_per_rad={kp}", "options.verify_inverse=false"])
            record = simrun.run_scenario(scn, runs_dir=cls.tmp.name, now=dt.datetime(2026, 10, 12, 9, 1 + i)).record
            assert record["outcome"] == "completed", (kp, record["outcome"])
            cls.held[kp] = rms(record)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_held_ankle_torque_falls_as_the_gain_rises(self):
        self.assertGreater(self.held[1000.0]["ankle_pdflex_right"], self.held[2000.0]["ankle_pdflex_right"])

    @GAIN_ORDER_XFAIL
    def test_the_hold_minus_static_difference_shrinks_with_the_gain_at_the_ankle_and_hip(self):     # at 3.4 deg the ankle's does (2.232 -> 1.704 N m), the hip's does not (0.015 -> 0.046)
        for joint in JOINTS:
            d1000 = abs(self.held[1000.0][joint] - self.static[joint])
            d2000 = abs(self.held[2000.0][joint] - self.static[joint])
            self.assertLess(d2000, d1000, joint)

    def test_the_hold_overstates_the_ankle_torque_by_an_order_of_magnitude(self):
        # with the CoM over the ankle the static torque is the weight of the feet only
        self.assertGreater(self.held[2000.0]["ankle_pdflex_right"], 5 * self.static["ankle_pdflex_right"])
