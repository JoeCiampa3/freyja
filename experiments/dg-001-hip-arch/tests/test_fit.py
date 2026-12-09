"""dg-001-hip-arch: the fit engine (verdict F) against the repo's own oracle and model, and against closed forms."""
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PKG))
from hiparch import fit  # noqa: E402
from envelope import foreign, oracle  # noqa: E402

pytestmark = pytest.mark.skipif(not (fit.CACHE / "pelvis.npz").exists(), reason="the envelope cache is not pulled (fy envelope cache pull)")


@pytest.fixture(scope="module")
def world():
    return fit.World().with_rotations()


def test_frame_planes(world):
    assert world.y_mid == pytest.approx(87.8, abs=1e-9)
    assert world.z_top == pytest.approx(98.0587, abs=1e-3)
    assert world.thigh_length == pytest.approx(399.6156, abs=1e-3)
    assert len(world.R) == 590


def test_surface_points_lie_on_the_part():
    c = fit.can("c", "pelvis", 107.5, 43.5, (10, -20, 30), fit.axis_from_angles(0.7, 2.1))
    P = fit.surface(c, 5.0)
    assert np.abs(fit.sdf(c, P)).max() < 1e-9
    s = fit.sphere("j", 45.0)
    assert np.abs(fit.sdf(s, fit.surface(s, 5.0))).max() < 1e-9
    assert np.linalg.norm(np.diff(P[:60], axis=0), axis=1).max() <= 5.0 + 1e-9          # neighbours on the first ring


def test_gap_closed_forms():
    a = fit.can("a", "pelvis", 90, 80, (0, 0, 0), (0, 0, 1))
    assert fit.gap(a, fit.can("b", "pelvis", 90, 80, (100, 0, 0), (0, 0, 1)), 2.0) == pytest.approx(10.0, abs=0.05)       # parallel, side by side
    assert fit.gap(a, fit.can("b", "pelvis", 90, 80, (0, 0, 95), (0, 0, 1)), 2.0) == pytest.approx(15.0, abs=1e-9)         # coaxial, end to end
    assert fit.gap(a, fit.can("b", "pelvis", 90, 60, (0, 0, 90), (1, 0, 0)), 2.0) == pytest.approx(5.0, abs=0.05)          # crossed: a flat end against a round side
    assert fit.gap(a, fit.can("b", "pelvis", 90, 80, (80, 0, 0), (0, 0, 1)), 2.0) == pytest.approx(-10.0, abs=0.05)        # overlapping by 10 mm
    assert fit.gap(a, fit.sphere("s", 30, (0, 0, 100)), 2.0) == pytest.approx(30.0, abs=0.05)


def test_skin_is_the_oracles_union_rule_at_the_neutral_pose(world):
    """The same sample points through `oracle.clearance_union` (thigh first, the pelvis and the abdomen offset) and through `World.skin`."""
    parts = [(world.segs["thigh_R"], (0, 0, 0)), (world.segs["pelvis"], world.off["pelvis"]), (world.segs["abdomen"], world.off["abdomen"])]
    for pose in ([20, 40, 40, 0, 0, 0], [0, 10, 5, 90, 0, 0], [10, 0, -60, 0, 30, 0]):         # in the pelvis, straddling the hip plane, in the thigh
        shape = {"name": "can", "type": "cylinder", "diameter": 90, "length": 60}
        ref = oracle.clearance_union(parts, [shape], [pose], required_mm=5.0)
        P = oracle.pose_points(oracle.sample_shape(shape), np.array(pose, float))
        assert float(world.skin(P).min()) == pytest.approx(ref["margin_mm"], abs=1e-9)
        assert float(world.skin(P, np.eye(3)).min()) == pytest.approx(ref["margin_mm"], abs=1e-9)


def test_rotations_are_the_models(world):
    """A point fixed in the pelvis, seen from the thigh: `foreign.foreign_poses` against R^T (x - HJC)."""
    model = foreign.load_model()
    names, ang = foreign.default_samples(model, "thigh_R")
    import mujoco
    hjc = model.body_pos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, foreign.body_name("thigh_R"))] * 1000.0
    c = np.array([30.0, -40.0, -20.0])                                   # pelvis model frame, mm
    idx = [0, 7, 40, 61, 100, 333, 589]
    ref = foreign.foreign_poses(model, "pelvis", "thigh_R", [*c, 0, 0, 0], names, ang[idx])
    mine = np.array([world.R[i].T @ (c - hjc) for i in idx])
    assert np.abs(mine - ref[:, :3]).max() < 1e-6
    assert np.allclose(world.R[0], np.eye(3), atol=1e-12)
    k = int(np.argmax(ang[:, 0]))                                         # full flexion: the thigh's -z points forward and up
    assert (world.R[k] @ [0, 0, -1])[0] > 0.5


def test_reserved_modules_in_h(world):
    m2 = world.reserved[1][0]
    assert np.allclose(m2.centre, (86.026 - world.hjc_x_base, -84.356 + 87.8, -57.0 + world.z_top), atol=1e-6)
    assert world.reserved[1][1] == 5.0
    w47 = fit.World(hjc_x_mm=fit.HJC_X_0047_MM)
    assert w47.reserved[1][0].centre[0] - m2.centre[0] == pytest.approx(world.hjc_x_base - 43.47, abs=1e-9)
    assert w47.reserved[1][0].centre[0] - m2.centre[0] == pytest.approx(13.47, abs=0.01)


def test_check_terms(world):
    a = fit.can("a", "pelvis", 60, 40, (0, 60, 50), (0, 1, 0))
    r = fit.check([a], world, use_reserved=False)
    assert r["m_F"] > 5.0 and r["terms"]["pair"] is None
    assert r["terms"]["slab"] == pytest.approx(world.z_top - 80.0, abs=1e-6)
    b = fit.can("b", "pelvis", 60, 40, (0, 30, 50), (0, 1, 0))
    r2 = fit.check([a, b], world, use_reserved=False)
    assert r2["terms"]["pair"] == pytest.approx(-10.0, abs=0.05) and r2["binding"] == "pair" and r2["slack_mm"] < 0
    r3 = fit.check([fit.can("m", "pelvis", 60, 40, (0, 80, 50), (0, 1, 0))], world, use_reserved=False)      # crosses the midline by 12.2 mm: meets its own mirror
    assert r3["terms"]["mirror"] == pytest.approx(-15.6, abs=0.05)        # the two overlap by 24.4 mm; the sampled value is the depth of the deepest surface point, 15.6 mm from the mirror's far end
    r4 = fit.check([a], world, use_reserved=True)                                                           # sits in reserved module 1
    assert r4["terms"]["reserved"] < 0 and r4["binding"] == "reserved"


def test_a_thigh_part_turns_with_the_hip(world):
    """A can low in the thigh keeps its neutral skin margin when the thigh turns (the thigh's field turns with it), and reaches a pelvis part only where the range brings it there."""
    t = fit.can("t", "thigh", 60, 40, (0, 0, -150), (0, 0, 1))
    r = fit.check([t], world, use_reserved=False)
    assert r["terms"]["rom_skin"] == pytest.approx(r["terms"]["skin"], abs=1e-6)
    front = fit.can("f", "pelvis", 40, 40, (150, 0, 0), (0, 1, 0))        # outside the skin, 150 mm ahead of the HJC: the can at 150 mm swings through it in flexion
    r2 = fit.check([t, front], world, use_reserved=False)
    assert r2["terms"]["rom_pair"] < 0
    assert fit.gap(t, front, 3.0) > 100


def test_a_carrier_part_does_not_follow_rotation(world):
    """On the thigh's axis a carrier part and a thigh part are the same thing; off the axis the thigh's skin turns over the carrier part and its range margin can only be lower."""
    on_t = fit.can("t", "thigh", 60, 40, (0, 0, -150), (0, 0, 1))
    on_c = fit.can("c", "carrier", 60, 40, (0, 0, -150), (0, 0, 1))
    a, b = fit.check([on_t], world, use_reserved=False), fit.check([on_c], world, use_reserved=False)
    assert b["terms"]["rom_skin"] == pytest.approx(a["terms"]["rom_skin"], abs=0.3)          # a round can on the axis: equal but for the sampling of the ring
    off_t = fit.can("t", "thigh", 60, 40, (35, 0, -150), (0, 0, 1))
    off_c = fit.can("c", "carrier", 60, 40, (35, 0, -150), (0, 0, 1))
    a, b = fit.check([off_t], world, use_reserved=False), fit.check([off_c], world, use_reserved=False)
    assert a["terms"]["rom_skin"] == pytest.approx(a["terms"]["skin"], abs=1e-6)
    assert b["terms"]["rom_skin"] < a["terms"]["rom_skin"] - 1.0
    # a thigh part beside the carrier part: clear at the neutral pose, met when the thigh turns 44 degrees about its axis
    side = fit.can("s", "thigh", 30, 40, (0, 52, -150), (0, 0, 1))
    r = fit.check([off_c, side], world, use_reserved=False)
    assert fit.gap(off_c, side, 3.0) > 5.0 and r["terms"]["rom_pair"] < 0.0


# ---- the pack study's helpers (study_fit.py) ------------------------------------------------------------------------------------------------

def test_x_of_is_the_inverse_of_build():
    import study_fit
    spec = {"id": "t", "cans": [["pelvis", "ake90-8"], ["carrier", "ake90-8"], ["thigh", "ak80-64"]], "res": "none", "joint_radius": 45.0}
    rng = np.random.default_rng(2)
    x = np.concatenate([np.r_[rng.uniform(-80, 80, 3), rng.uniform(0.05, np.pi / 2), rng.uniform(0, 2 * np.pi)] for _ in range(3)])
    parts = study_fit.build(x, spec)
    stored = [{"owner": p.owner, "centre": list(p.centre), "axis": list(p.axis)} for p in parts]
    assert np.abs(np.array(study_fit.x_of(stored)) - x).max() < 1e-9


def test_trunk_shortlist_maps_onto_the_reserved_modules():
    """The trunk goal's frame reaches H by one shift (checked inside trunk_modules against the committed placement); an arrangement's midline module lands on the midline."""
    import study_fit
    w = fit.World()
    mods = study_fit.trunk_modules("tp", w)
    assert len(mods) == 1 and mods[0][0].centre[1] == pytest.approx(w.y_mid, abs=0.01) and abs(mods[0][0].axis[1]) == pytest.approx(1.0)
    assert 0.0 < mods[0][0].centre[2] < w.z_top
    assert len(study_fit.trunk_modules("p3", w)) == 3 and len(study_fit.trunk_modules("t3", w)) == 0
