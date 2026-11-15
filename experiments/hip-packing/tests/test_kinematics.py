"""The hip sweep and the physical-chain decomposition agree with the model and with `tools/envelope/foreign.py`."""
import numpy as np

from hippack import kinematics


def test_default_sweep_is_the_oracle_sampling(ctx):
    kin = ctx.kin
    assert kin.angles_deg.shape == (590, 3)                 # `fy envelope foreign`'s default sampling, never sparser
    lo, hi = kin.angles_deg.min(axis=0), kin.angles_deg.max(axis=0)
    for (a, b), l, h in zip(kin.limits_deg, lo, hi):         # the endpoints are in the sweep: range of motion term 6
        assert np.isclose(a, l) and np.isclose(b, h)


def test_limits_are_read_from_the_model(ctx):
    import mujoco
    from tools.envelope import foreign
    m = foreign.load_model()
    for name, lim in zip(ctx.kin.joint_names, ctx.kin.limits_deg):
        j = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, name)
        r = sorted(np.degrees(m.jnt_range[j]) * 1.0)
        assert np.allclose(sorted(lim), r) or np.allclose(sorted(-np.asarray(lim)), r)


def test_model_chain_decomposes_to_the_model_angles(ctx):
    kin = ctx.kin
    ch = kin.chain(kin.model_axes)
    assert np.allclose(ch.p_deg, kin.angles_deg, atol=1e-6)
    assert np.allclose(ch.sigma_M, 1.0, atol=1e-5)           # the model's own chain is decoupled 1:1


def test_level_transforms_match_foreign_poses(ctx):
    from tools.envelope import foreign
    kin = ctx.kin
    ch = kin.chain(kin.model_axes)
    x = np.array([30.0, -120.0, -60.0])                      # a pelvis point, model frame
    rows = foreign.foreign_poses(kin.model, "pelvis", "thigh_R", [*x, 0, 0, 0], kin.joint_names, kin.angles_deg)
    # the point in the thigh frame per sample, from the level rotations: inv(R3) (x - P_h)
    mine = np.einsum("sji,j->si", ch.R[3], x - kin.hjc)
    assert np.allclose(mine, rows[:, :3], atol=1e-6)
    assert np.allclose(ch.R[3], kin.R_thigh, atol=1e-9)


def test_rotated_chain_reaches_the_same_thigh_orientations(ctx):
    kin = ctx.kin
    axes = kinematics.transverse_axes(45.0, kin)
    ch = kin.chain(axes)
    assert np.allclose(ch.R[3], kin.R_thigh, atol=1e-8)
    assert ch.sigma_M.min() < 1.0                           # a rotated chain is not the model's: its Jacobian is not the identity everywhere
