"""analysis/hip_joint.py (memo 153): the hip's demand on three serial axes, the loads its joint bearings carry, and the bearing, housing and
ball size that follow. Known answers on hand-built cases, then the tracked product against a fresh build."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import hip_joint as hj  # noqa: E402

AX = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]], float)


def test_at_the_zero_pose_the_moment_is_the_three_torques_on_the_three_axes():
    m = hj.moment(np.zeros(3), np.array([10.0, 20.0, 30.0]), AX)
    assert np.allclose(m, [20.0, -10.0, 30.0])


def test_the_moment_reproduces_each_hinge_torque_at_a_bent_pose():
    q = np.radians([35.0, -12.0, 20.0])
    tau = np.array([80.0, -60.0, 15.0])
    e, _ = hj.model_frame(q, AX)
    assert np.allclose(e @ hj.moment(q, tau, AX), tau)
    assert abs(float(e[1] @ e[2])) < 1e-12 and abs(float(e[0] @ e[2])) > 0.1  # a gimbal: the outer two axes are not square to each other


def test_the_model_order_gives_back_the_model_torques_and_speeds():
    q = np.radians([[25.0, 8.0, -15.0], [-10.0, -5.0, 6.0]])
    tau = np.array([[70.0, 40.0, -9.0], [-30.0, 85.0, 4.0]])
    qd = np.array([[3.0, -1.0, 2.0], [-4.0, 0.5, 0.2]])
    a = hj.mech_axes(q, AX, first="flexion", turn_deg=0.0)
    assert np.allclose(hj.on_axes(hj.moment(q, tau, AX), a), tau)
    assert np.allclose(hj.axis_speeds(hj.omega(q, qd, AX), a), qd)


@pytest.mark.parametrize("first,turn", [("flexion", -27.0), ("rotation", 0.0)])
def test_power_is_the_same_in_every_axis_order(first, turn):
    rng = np.random.default_rng(3)
    q = np.radians(rng.uniform(-30, 30, (50, 3)))
    tau = rng.uniform(-100, 100, (50, 3))
    qd = rng.uniform(-5, 5, (50, 3))
    a = hj.mech_axes(q, AX, first=first, turn_deg=turn)
    p = np.sum(hj.on_axes(hj.moment(q, tau, AX), a) * hj.axis_speeds(hj.omega(q, qd, AX), a), axis=-1)
    assert np.allclose(p, np.sum(tau * qd, axis=-1))
    assert np.allclose(np.sum(a[..., 0, :] * a[..., 1, :], axis=-1), 0, atol=1e-12)  # axis 2 is square to axis 1
    assert np.allclose(np.sum(a[..., 2, :] * a[..., 1, :], axis=-1), 0, atol=1e-12)  # and to axis 3


def test_turning_the_axes_at_the_zero_pose_mixes_flexion_and_side_torque_only():
    a = hj.mech_axes(np.zeros(3), AX, first="flexion", turn_deg=-27.0)
    t = hj.on_axes(hj.moment(np.zeros(3), np.array([100.0, 0.0, 7.0]), AX), a)
    c, s = math.cos(math.radians(27.0)), math.sin(math.radians(27.0))
    assert np.allclose(np.abs(t), [100 * c, 100 * s, 7.0])


def test_a_bearing_carries_the_moment_about_the_other_two_axes_and_none_about_its_own():
    a = hj.mech_axes(np.zeros(3), AX, first="flexion", turn_deg=0.0)
    m = hj.moment(np.zeros(3), np.array([30.0, 40.0, 0.0]), AX)
    assert np.allclose(hj.tilt(m, a), [40.0, 30.0, 50.0])


def test_pair_load_is_half_the_force_plus_the_couple_over_the_span():
    # 1000 N of joint force and 400 N of rope force, shared; 60 N m over 0.05 m; the rope's plane 5 mm off the middle
    assert hj.pair_radial(1000.0, 400.0, 60.0, span_mm=50.0, offset_mm=5.0) == pytest.approx(500 + 200 + (60 + 400 * 0.005) / 0.05)
    assert hj.pair_radial(600.0, 800.0, 6.0, span_mm=50.0, combine="rss") == pytest.approx(math.sqrt(300 ** 2 + 400 ** 2 + 120 ** 2))


def test_equivalent_loads_by_kind():
    assert hj.static_equivalent("deep_groove", 1000.0, 0.0) == 1000.0
    assert hj.static_equivalent("deep_groove", 1000.0, 2000.0) == pytest.approx(0.6 * 1000 + 0.5 * 2000)
    assert hj.static_equivalent("needle", 1000.0, 2000.0) == 1000.0  # thrust goes to a washer of its own
    assert hj.ring_equivalent(1000.0, 500.0, 100.0, dp_mm=50.0, y=0.44) == pytest.approx(1000 + 2 * 100 / 0.05 + 0.44 * 500)


def test_required_dynamic_rating_from_life():
    # 1e6 turns at 90 % needs C = P; 8e6 turns needs twice that for balls; 99 % asks four times the life
    assert hj.required_c(1000.0, 1e6, a1=1.0, kind="deep_groove") == pytest.approx(1000.0)
    assert hj.required_c(1000.0, 8e6, a1=1.0, kind="deep_groove") == pytest.approx(2000.0)
    assert hj.required_c(1000.0, 2e6, a1=0.25, kind="deep_groove") == pytest.approx(2000.0)
    assert hj.required_c(1000.0, 2 ** (10 / 3) * 1e6, a1=1.0, kind="needle") == pytest.approx(2000.0)


def test_wall_of_the_housing_eye():
    alloy = {"yield_mpa": 240.0, "fatigue_mpa": 100.0, "uts_mpa": 300.0}
    w = hj.eye_wall(p_static_n=8000.0, p_fatigue_n=0.0, width_mm=10.0, alloy=alloy, kt=3.0, static_factor=2.0, fatigue_factor=1.5, knockdown=1.0, min_wall_mm=1.5)
    assert w["static_mm"] == pytest.approx(3.0 * 8000 * 2.0 / (2 * 10 * 240))
    assert w["wall_mm"] == pytest.approx(10.0)
    w = hj.eye_wall(p_static_n=0.0, p_fatigue_n=3000.0, width_mm=10.0, alloy=alloy, kt=3.0, static_factor=2.0, fatigue_factor=1.5, knockdown=1.0, min_wall_mm=1.5)
    allow = (1 / 1.5) / (1 / (2 * 100.0) + 1 / (2 * 300.0))  # a load from zero to peak on the Goodman line: 100 MPa
    assert allow == pytest.approx(100.0)
    assert w["fatigue_mm"] == pytest.approx(3.0 * 3000 / (2 * 10 * 100.0))
    assert hj.eye_wall(0.0, 0.0, 10.0, alloy, 3.0, 2.0, 1.5, 1.0, 1.5)["wall_mm"] == 1.5


def test_pin_bending_stress():
    # 1000 N on a 10 mm arm is 10 N m; a 20 mm round pin has Z = pi d^3 / 32 = 785.4 mm^3
    assert hj.pin_stress(1000.0, 20.0, 10.0, kt=1.0) == pytest.approx(10000.0 / 785.398, rel=1e-5)
    assert hj.pin_stress(1000.0, 20.0, 10.0, kt=1.7) == pytest.approx(1.7 * 10000.0 / 785.398, rel=1e-5)


def test_ball_radius_is_the_far_corner_of_the_housing():
    assert hj.pair_ball_radius(span_mm=40.0, width_mm=10.0, od_mm=42.0, wall_mm=4.0, end_mm=3.0) == pytest.approx(math.hypot(20 + 5 + 3, 21 + 4))


def test_wheel_shapes():
    w = hj.wheel_shape(od_mm=100.5, width_mm=35.0, travel_deg=90.0)
    assert w["rim_corner_mm"] == pytest.approx(math.hypot(50.25, 17.5))
    assert w["disc_cm3"] == pytest.approx(math.pi * 50.25 ** 2 * 35 / 1000)
    assert w["ball_cm3"] == pytest.approx(4 / 3 * math.pi * math.hypot(50.25, 17.5) ** 3 / 1000)
    assert w["sector_cm3"] == pytest.approx(w["disc_cm3"] / 4)


def test_smallest_span_search_returns_the_first_span_that_passes_and_none_when_nothing_does():
    spans = np.arange(40.0, 60.5, 0.5)
    assert hj.first_passing(spans, lambda s: 100.0 / s <= 2.2) == pytest.approx(45.5)
    assert hj.first_passing(spans, lambda s: False) is None


@pytest.fixture(scope="module")
def built():
    return hj.dumps(hj.run(ROOT))


def test_two_builds_are_byte_identical_and_the_tracked_product_is_one_within_float_noise(built):
    text = built
    assert text == hj.dumps(hj.run(ROOT))
    diffs = testkit.differences_from_committed(ROOT / hj.OUT, text)  # the committed file may come from the other OS (memo 116)
    assert not diffs, diffs[:5]
    d = json.loads(text)
    assert d["schema"] == "hip-joint-loads/1" and d["generated_by"] == "analysis/hip_joint.py" and d["inputs"].startswith("sha256:")
    assert str(ROOT).replace("\\", "/") not in text.replace("\\\\", "/")


def test_the_sensitivity_table_moves_one_input_at_a_time_and_its_baseline_is_the_main_result(built):
    d = json.loads(built)
    rows = d["sensitivity"]["rows"]
    assert rows[0]["change"] == "baseline" and len(rows) == len(hj.VARIANTS)
    needle = [r for r in d["sizing"]["turned"]["rules_as_written"] if r["kind"] == "needle"]
    assert rows[0]["rules_as_written"] == hj.smallest_ball(needle) == d["smallest_ball"]["turned"]["rules_as_written"]
    by = {r["change"]: r for r in rows}
    base = rows[0]["rules_as_written"]["al6061_t6"]["radius_mm"]
    assert by["torque ceiling 2 x walking, not 4"]["rules_as_written"]["al6061_t6"]["radius_mm"] < base   # a lower ceiling never asks for a bigger ball
    assert by["end cover 5 mm, not 3"]["rules_as_written"]["al6061_t6"]["radius_mm"] > base


def test_the_script_refuses_any_argument():
    assert hj.main(["--out", "x"]) == 2


def test_the_walking_numbers_match_the_december_run_and_the_two_runs_that_read_it():
    d = json.loads((ROOT / hj.OUT).read_text(encoding="utf-8"))
    m = d["demand"]["model"]["a_filtered"]
    # memo 101 (dg-001, 938 leg-strides at 1.4 m/s): flexion 138.7 / 70.7, side 122.6 / 87.0, rotation 57.0 / 23.5 N m
    assert [m[k]["torque_max_nm"] for k in ("flexion", "side", "rotation")] == pytest.approx([138.73, 122.55, 56.95], abs=0.01)
    assert [m[k]["torque_p95_nm"] for k in ("flexion", "side", "rotation")] == pytest.approx([70.68, 86.96, 23.52], abs=0.01)
    # dg-012 leg_forces.json at 140d281936b6: turned -27 deg, axis 1 113.9 and axis 2 135.7 N m
    t = d["demand"]["turned"]["a_filtered"]
    assert [t[k]["torque_max_nm"] for k in ("flexion", "side")] == pytest.approx([113.88, 135.65], abs=0.01)
    assert d["strides"]["trials"] == 938
