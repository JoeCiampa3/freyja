"""
Memo 117: sim/scripts/spine_loads.py, the spine's articulation loads (bending holds and moves) and the reduction of its gait rows.

Checks: the poses are what the module says (the standing pose at zero, the lumbosacral flexion at its limit when the trunk is horizontal, the
pelvis turning about the hip-centre midpoint), the rates and accelerations are the derivatives of the poses, the inverse-dynamics hold torque
equals the weight of the carried subtree times its lever (an independent computation, payload included), mirrored poses give mirrored
torques, and the tracked sim/benchmarks/spine_articulation.json is what the code builds now. The gait part needs the Camargo arrays; only its
pure reduction is tested here.

Run from the repo root:
    python -m pytest tests/test_spine_loads.py
"""
import json
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import gait  # noqa: E402
import spine_loads as sl  # noqa: E402


@pytest.fixture(scope="module")
def arts():
    return sl._articulators()


@pytest.fixture(scope="module")
def built():
    return sl.articulation()


def test_minimum_jerk_starts_and_ends_at_rest():
    s, ds, dds = sl.minimum_jerk(np.array([0.0, 0.5, 1.0]))
    assert s.tolist() == [0.0, 0.5, 1.0]
    assert ds[0] == ds[2] == 0.0 and dds[0] == dds[2] == 0.0
    assert ds[1] == pytest.approx(1.875)  # Flash and Hogan's peak velocity, A/T


def test_the_zero_pose_is_the_standing_pose_at_rest(arts):
    a = arts["hang"]
    q, qd, qdd = a.frame(0.0, 0.0, 0.0, "hang")
    assert np.abs(q - a.stand).max() < 1e-12
    assert not qd.any() and not qdd.any()


def test_the_lumbosacral_flexion_reaches_its_limit_as_the_trunk_reaches_horizontal(arts):
    a = arts["hang"]
    q, _, _ = a.frame(sl.HORIZONTAL_DEG, 0.0, 0.0, "hang")
    adr = a.adr["lsj_fe"][0]
    assert np.degrees(q[adr] - a.stand[adr]) * a.sign["lsj_fe"] == pytest.approx(a.lim["F"], abs=1e-9)


def test_the_pelvis_turns_about_the_hip_centre_midpoint(arts):
    a = arts["hang"]
    m = a.model
    d = mujoco.MjData(m)
    d.qpos[:] = a.frame(60.0, 0.0, 0.0, "hang")[0]
    mujoco.mj_kinematics(m, d)
    mid = 0.5 * (d.xpos[sl._bid(m, "thigh_right")] + d.xpos[sl._bid(m, "thigh_left")])
    assert np.abs(mid - a.hip_mid).max() < 1e-12


def test_the_trunk_inclines_by_theta_in_the_world(arts):
    a = arts["hang"]
    m = a.model
    th = sl._bid(m, "thorax")

    def long_axis(q):
        d = mujoco.MjData(m)
        d.qpos[:] = q
        mujoco.mj_kinematics(m, d)
        return d.xmat[th].reshape(3, 3)[:, 2]
    z0, z1 = long_axis(a.stand), long_axis(a.frame(45.0, 0.0, 0.0, "hang")[0])
    assert np.degrees(np.arccos(np.clip(z0 @ z1, -1, 1))) == pytest.approx(45.0, abs=1e-9)


@pytest.mark.parametrize("arms", ["hang", "reach", "side"])
def test_rates_and_accelerations_are_the_derivatives_of_the_poses(arts, arms):
    a = arts[arms]
    m = a.model
    start, end = np.array([10.0, -5.0, 8.0]), np.array([80.0, 20.0, -25.0])
    T, h = 1.3, 1e-5

    def at(t):
        s, ds, dds = sl.minimum_jerk(t / T)
        dl = end - start
        return a.frame(*(start + s * dl), arms, *(dl * ds / T), *(dl * dds / T**2))
    for t in (0.2, 0.65, 1.1):
        q_m, q_0, q_p = at(t - h)[0], at(t), at(t + h)[0]
        v_m, v_p = at(t - h)[1], at(t + h)[1]
        fd = np.zeros(m.nv)
        mujoco.mj_differentiatePos(m, fd, 2 * h, q_m, q_p)
        assert np.abs(fd - q_0[1]).max() < 1e-6
        assert np.abs((v_p - v_m) / (2 * h) - q_0[2]).max() < 1e-4


@pytest.mark.parametrize("arms", ["hang", "reach", "side"])
@pytest.mark.parametrize("pose", [(0.0, 0.0, 0.0), (45.0, 20.0, -30.0), (90.0, -36.3, 38.5), (-40.0, 10.0, 0.0)])
def test_the_hold_torque_is_the_carried_weight_times_its_lever(arts, arms, pose):
    a = arts[arms]
    q, qd, qdd = a.frame(*pose, arms)
    t = sl.torques(a.model, q, qd, qdd, joints=sl.SPINE)
    for j in sl.SPINE:
        assert t[j] == pytest.approx(sl.gravity_moment(a.model, q, j), abs=1e-9)


def test_the_payload_model_carries_one_design_payload_per_hand(arts):
    assert arts["reach"].model.body_mass.sum() - arts["hang"].model.body_mass.sum() == pytest.approx(2 * sl.PAYLOAD_KG)
    assert arts["side"].model.body_mass.sum() - arts["hang"].model.body_mass.sum() == pytest.approx(sl.PAYLOAD_KG)


def test_mirrored_side_bends_give_mirrored_torques(arts):
    a = arts["hang"]
    for th in (0.0, 45.0, 90.0):
        r = sl.torques(a.model, *a.frame(th, a.lim["L"], 0.0, "hang"), joints=sl.SPINE)
        lft = sl.torques(a.model, *a.frame(th, -a.lim["L"], 0.0, "hang"), joints=sl.SPINE)
        assert r["lsj_fe"] == pytest.approx(lft["lsj_fe"], abs=0.2)
        assert r["lsj_lat"] == pytest.approx(-lft["lsj_lat"], abs=0.2)  # the model's own small lateral asymmetry (0.08 N m standing)


def test_a_bend_with_inertia_needs_more_than_the_hold(built):
    for row in built["moves"]["rows"]:
        j = {"forward bend": "lsj_fe", "side bend": "lsj_lat"}.get(row["move"])
        if j:
            assert row["peak_torque_nm"][j] > row["static_part_nm"][j]


def test_the_tracked_articulation_file_is_what_the_code_builds(built):
    tracked = json.loads(sl.ARTICULATION_FILE.read_text(encoding="utf-8"))

    def walk(a, b, path=""):
        assert type(a) is type(b) or {type(a), type(b)} <= {int, float}, path
        if isinstance(a, dict):
            assert sorted(a) == sorted(b), path
            for k in a:
                walk(a[k], b[k], f"{path}/{k}")
        elif isinstance(a, list):
            assert len(a) == len(b), path
            for i, (x, y) in enumerate(zip(a, b)):
                walk(x, y, f"{path}/{i}")
        elif isinstance(a, float):
            assert a == pytest.approx(b, abs=2e-3), path  # one unit in the third decimal: float noise across platforms, never a change
        else:
            assert a == b, path
    walk(built, tracked)


def test_gait_table_reduces_rows_per_speed_and_variant():
    rows = []
    for v in sl.GAIT_VARIANTS:
        for k in range(20):
            m = {j: {"peak_torque_nm": float(k), "peak_speed_rad_s": 0.1 * k, "peak_angle_deg": 1.0, "peak_power_pos_w": 0.0, "peak_regen_w": 0.0}
                 for j in sl.GAIT_JOINTS}
            rows.append({"speed": "1.6", "variant": v, "metrics": m})
    t = sl.gait_table(rows, ["1.6"])
    for v in sl.GAIT_VARIANTS:
        assert t["1.6"][v]["strides"] == 20
        assert t["1.6"][v]["lsj_fe"]["peak_torque_nm"] == {"median": 9.5, "p95": 18.05, "max": 19.0}


def test_hold_pitch_is_a_gait_variant_and_the_others_are_the_extracts():
    assert sl.gait_variant_kwargs("hold_pitch", "1.6") == {"trunk": "hold_pitch"}
    assert sl.gait_variant_kwargs("counter_rotate", "1.6") == {"trunk": "counter_rotate"}
    assert sl.gait_variant_kwargs("first_harmonic median", "1.6")["trunk"] == "first_harmonic"
    assert gait.load_spec(sl.GAIT_SPEC)["pelvis_frame_offset"] == "measured"


@pytest.mark.skipif(not sl.GAIT_FILE.exists(), reason="sim/benchmarks/spine_gait.json is written on Joe's PC (memo 117b)")
def test_the_gait_rows_agree_with_the_gait_extracts_lumbosacral_rows():
    """The same strides through the same code: counter_rotate's and first_harmonic's lateral and axial rows equal the extract's."""
    g = json.loads(sl.GAIT_FILE.read_text(encoding="utf-8"))["table"]
    ex = json.loads((REPO / "sim" / "benchmarks" / "gait_extract.json").read_text(encoding="utf-8"))["lumbosacral"]
    for sp in ("1.4", "1.6"):
        for v in ("counter_rotate", "first_harmonic median"):
            for j in ("lsj_lat", "lsj_ax"):
                for stat in ("median", "p95", "max"):
                    assert g[sp][v][j]["peak_torque_nm"][stat] == pytest.approx(ex[sp][j][v]["peak_torque_nm"][stat], abs=0.01), (sp, v, j, stat)
