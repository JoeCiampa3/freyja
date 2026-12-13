"""
Memo 117: the `hold_pitch` trunk mode of sim/scripts/retarget.py. The three lumbosacral hinges cancel the pelvis's roll, yaw and the swing of its
pitch about the stride mean, so the trunk keeps one world orientation through the stride: the stride-mean pitch of the pelvis (what
`counter_rotate`'s trunk averages to), no roll, no yaw. It is the pitch-holding mode record 0005 (proposed, PR 100) asked for in its D4.

Synthetic strides only (no Camargo arrays), so it runs in the cloud.

Run from the repo root:
    python -m pytest tests/test_retarget_hold_pitch.py
"""
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import ingest_camargo as ic  # noqa: E402
import leanpose  # noqa: E402
import retarget  # noqa: E402

MAPPING = yaml.safe_load((REPO / "sim" / "scenarios" / "gait" / "camargo_mapping.yaml").read_text())
FEET = {"foot_right": "ankle_pdflex_right", "foot_left": "ankle_pdflex_left"}
TRUNK_BODIES = ("abdomen", "thorax", "head_and_neck")


@pytest.fixture(scope="module")
def model():
    return mujoco.MjModel.from_xml_path(str(REPO / "sim" / "models" / "freyja.xml"))


@pytest.fixture(scope="module")
def stand(model):
    return leanpose.solve_lean(model, 0.0, FEET).qpos


def swaying_ik(roll_deg=4.0, yaw_deg=5.0, pitch_deg=2.0, pitch_mean_deg=3.0):
    """A synthetic stride: the pelvis rolls, yaws and pitches (twice per stride, as in walking) about a non-zero mean pitch."""
    ph = np.linspace(0, 1, 101)
    ik = np.zeros((101, len(ic.IK_CHANNELS)))
    ik[:, ic.IK_CHANNELS.index("pelvis_ty")] = 0.97
    ik[:, ic.IK_CHANNELS.index("pelvis_tilt")] = roll_deg * np.sin(2 * np.pi * ph)
    ik[:, ic.IK_CHANNELS.index("pelvis_rotation")] = 90.0 + yaw_deg * np.cos(2 * np.pi * ph)
    ik[:, ic.IK_CHANNELS.index("pelvis_list")] = -(pitch_mean_deg + pitch_deg * np.sin(4 * np.pi * ph + 0.4))  # anterior pitch = minus list
    return ik


def world_matrix(model, q, body):
    d = mujoco.MjData(model)
    d.qpos[:] = q
    mujoco.mj_kinematics(model, d)
    return d.xmat[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, body)].reshape(3, 3).copy()


def rotvec_between(Ra, Rb):
    from scipy.spatial.transform import Rotation
    return Rotation.from_matrix(Ra.T @ Rb).as_rotvec()


def phase_points(c):
    return [c.eval(c.T * k / 100) for k in range(100)]


def integrate(model, cycle, t0, t1, substeps_per_s=4000):
    """Fourth-order Magnus integration of qvel on the manifold (as tests/test_retarget.py does)."""
    n = max(1, int(np.ceil((t1 - t0) * substeps_per_s)))
    h = (t1 - t0) / n
    g = np.sqrt(3) / 6
    q = cycle.eval(t0)[0].copy()
    for i in range(n):
        ta = t0 + i * h
        _, v1, _ = cycle.eval(ta + (0.5 - g) * h)
        _, v2, _ = cycle.eval(ta + (0.5 + g) * h)
        inc = 0.5 * h * (v1 + v2)
        inc[3:6] += np.sqrt(3) / 12 * h * h * np.cross(v1[3:6], v2[3:6])
        mujoco.mj_integratePos(model, q, inc, 1.0)
    return q


def test_hold_pitch_is_a_trunk_mode():
    assert "hold_pitch" in retarget.TRUNK_MODES


@pytest.mark.parametrize("offset_deg", [0.0, 6.5])
@pytest.mark.parametrize("body", TRUNK_BODIES)
def test_hold_pitch_keeps_every_trunk_body_at_one_world_orientation(model, stand, body, offset_deg):
    c = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="hold_pitch", pelvis_frame_offset_deg=offset_deg)
    R = [world_matrix(model, q, body) for q, _, _ in phase_points(c)]
    worst = max(np.linalg.norm(rotvec_between(R[0], r)) for r in R[1:])
    assert worst < 1e-9, worst


@pytest.mark.parametrize("offset_deg", [0.0, 6.5])
def test_hold_pitch_holds_the_stride_mean_of_the_counter_rotate_trunk(model, stand, offset_deg):
    """The held orientation is the pitch counter_rotate's trunk swings about (its stride mean), with no roll or yaw."""
    held = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="hold_pitch", pelvis_frame_offset_deg=offset_deg)
    cr = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="counter_rotate", pelvis_frame_offset_deg=offset_deg)
    ref = world_matrix(model, stand, "abdomen")
    r_cr = np.array([rotvec_between(ref, world_matrix(model, q, "abdomen")) for q, _, _ in phase_points(cr)])
    r_h = rotvec_between(ref, world_matrix(model, held.eval(0.37)[0], "abdomen"))
    assert np.ptp(r_cr[:, 1]) > np.deg2rad(3.0)  # counter_rotate's trunk pitches with the pelvis ...
    assert abs(r_h[1] - r_cr[:, 1].mean()) < np.deg2rad(0.01)  # ... about the pitch hold_pitch holds
    assert abs(r_h[0]) < 1e-9 and abs(r_h[2]) < 1e-9


def test_hold_pitch_moves_the_flexion_hinge_by_the_pelvis_pitch_swing(model, stand):
    c = retarget.Cycle(model, MAPPING, stand, swaying_ik(roll_deg=0.0, yaw_deg=0.0, pitch_deg=2.0), 1.0, 1.0, trunk="hold_pitch")
    adr = {n: model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, n)] for n in ("lsj_fe", "lsj_lat", "lsj_ax")}
    q = np.array([p[0] for p in phase_points(c)])
    assert np.degrees(np.ptp(q[:, adr["lsj_fe"]])) == pytest.approx(4.0, abs=0.05)  # 2 deg amplitude, peak to peak 4 (the low-pass keeps it)
    assert np.abs(q[:, adr["lsj_lat"]]).max() < 1e-9 and np.abs(q[:, adr["lsj_ax"]]).max() < 1e-9


def test_hold_pitch_qvel_integrates_back_to_qpos(model, stand):
    c = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="hold_pitch", pelvis_frame_offset_deg=6.5)
    for t1 in (0.3, 1.0):
        got = integrate(model, c, 0.0, t1)
        ref = c.eval(t1)[0]
        assert np.abs(got[:3] - ref[:3]).max() < 1e-9
        assert np.abs(got[7:] - ref[7:]).max() < 1e-9  # includes all three lumbosacral hinges


def test_hold_pitch_leaves_counter_rotate_and_rigid_unchanged(model, stand):
    """Adding the mode changes no other mode: rigid and counter_rotate give the same grid as before (compared against each other's definitions)."""
    rig = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="rigid")
    cr = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="counter_rotate")
    fe = model.jnt_qposadr[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, "lsj_fe")]
    for (qr, _, _), (qc, _, _) in zip(phase_points(rig), phase_points(cr)):
        assert qr[fe] == qc[fe]  # counter_rotate never moves the flexion hinge


def test_mutation_flipping_the_held_pitch_breaks_constancy(model, stand, monkeypatch):
    orig = retarget.Cycle._hold_pitch
    monkeypatch.setattr(retarget.Cycle, "_hold_pitch", lambda self, Xf: orig(self, Xf) * np.array([-1.0, 1.0, 1.0]))
    c = retarget.Cycle(model, MAPPING, stand, swaying_ik(), 1.0, 1.0, trunk="hold_pitch")
    R = [world_matrix(model, q, "thorax") for q, _, _ in phase_points(c)]
    assert max(np.linalg.norm(rotvec_between(R[0], r)) for r in R[1:]) > np.deg2rad(1.0)
