"""
Bumps and slippery floors (memo 129u): what she feels of the floor through her feet while she walks (sim/controllers/wbc_ground.py), how
the plan uses it (wbc.py), and the quicker step when she is ahead of herself. Standing and the catch steps never use any of it.
"""
import copy
import math

import numpy as np
import pytest
import test_proto_learn as tl
import test_proto_walk as base
import test_proto_walk_fast as fast

import proto

SIDES, W, HZ = ("right", "left"), 638.0, 500.0
PARAMS = {"walk_ground_s": 0.03, "walk_ground_bw": 0.3, "walk_slip_mps": 0.05, "walk_slip_steps": 3, "walk_slip_settle_s": 0.04,
          "walk_slip_slow_m": 0.013, "walk_slippery_mu": 0.35}
HURRY = {"walk_hurry_per_m": 3.0, "walk_hurry_from_m": 0.02, "walk_hurry_most": 0.25}
GATES = ("stand", "step", "walk-0p5", "walk-1p4", "turn", "payload")


def ground(**over):
    return fast._module("wbc_ground").Ground({**PARAMS, **over}, SIDES, W, HZ, 0.6)


def slope(roll_deg, pitch_deg, yaw_deg=0.0):
    """A sole's attitude on a floor that rises to its left (roll) and falls ahead (pitch)."""
    r, p, y = (math.radians(a) for a in (roll_deg, pitch_deg, yaw_deg))
    Rz = np.array([[math.cos(y), -math.sin(y), 0], [math.sin(y), math.cos(y), 0], [0, 0, 1]])
    Ry = np.array([[math.cos(p), 0, math.sin(p)], [0, 1, 0], [-math.sin(p), 0, math.cos(p)]])
    Rx = np.array([[1, 0, 0], [0, math.cos(r), -math.sin(r)], [0, math.sin(r), math.cos(r)]])
    return Rz @ Ry @ Rx


# ------------------------------------------------------------------------------ slope and height

def test_a_loaded_sole_tells_her_the_slope_and_the_height_of_the_floor_under_its_whole_foot():
    g, R = ground(), slope(2.0, -3.0, 30.0)
    c = np.array([1.0, 0.2, 0.107])                                       # 7 mm over the floor she started on, whose soles were at 0.1
    for _ in range(int(0.2 * HZ)):
        g.feel("left", 400.0, R, c, 0.1)
    assert np.allclose(g.normal["left"], R[:, 2], atol=1e-4)
    tip = c + R @ np.array([0.16, 0.03, 0.0])                             # a point of the same plane, where the toe's tip is
    assert g.height("left", c) == pytest.approx(0.007, abs=2e-5) and g.height("left", tip) == pytest.approx(tip[2] - 0.1, abs=5e-5)
    assert np.array_equal(g.normal["right"], [0.0, 0.0, 1.0]) and g.height("right", tip) == 0.0
    g.touched("left")                                                     # it has landed somewhere else
    assert np.array_equal(g.normal["left"], [0.0, 0.0, 1.0]) and g.height("left", tip) == 0.0


def test_a_sole_is_believed_as_far_as_it_is_loaded():
    R, c = slope(3.0, 0.0), np.array([0.0, 0.0, 0.0])
    tilt = {}
    for load in (0.0, 0.15 * W, 0.3 * W, 1.0 * W):
        g = ground()
        for _ in range(8):                                                # 16 ms
            g.feel("right", load, R, c, 0.0)
        tilt[load] = math.degrees(math.acos(min(1.0, g.normal["right"][2])))
    assert tilt[0.0] == 0.0 and 0.0 < tilt[0.15 * W] < tilt[0.3 * W] < 3.0 and tilt[1.0 * W] == pytest.approx(tilt[0.3 * W])
    g = ground(walk_ground_s=0.0)                                         # off: the floor is level
    g.feel("right", W, R, c, 0.0)
    assert np.array_equal(g.normal["right"], [0.0, 0.0, 1.0]) and g.height("right", [1.0, 0.0]) == 0.0


def test_what_she_feels_of_the_slope_never_turns_her_soles():
    """Turning the support sole towards the felt slope brought her down on a circle: 6 falls in 10 on two bodies with 9 mm bumps, none
    without it. Only the height under the toe's tip is used."""
    src = (proto.REPO / "sim" / "controllers" / "wbc.py").read_text(encoding="utf-8")
    assert "foot_level_acc(" in src and "ground.normal" not in src


# ------------------------------------------------------------------------------ slipping

def test_from_the_first_felt_slide_on_the_plan_counts_on_less_grip():
    """At 1.2 m/s and more, that is; slower, see the next test."""
    g = ground()
    f = np.array([150.0, 0.0, 400.0])                                     # 0.375 of its load
    for _ in range(2):
        g.slide("left", f, 0.08, 0.1)
    assert not g.slippery and g.grip_share() == 1.0
    g.slide("left", f, 0.08, 0.1)                                         # the third control step in a row
    assert g.slippery and g.grip_share() == pytest.approx(0.35 / 0.6)
    g.slide("left", f, 0.0, 0.3)
    assert g.slippery


def test_in_the_slow_walk_a_foot_that_slides_a_few_millimetres_is_no_news():
    """On 10 mm bumps with friction 0.35 the feet of the slow walk slide up to 12 mm at a time and she stays up; planning for a slippery
    floor from the first such slide on brought her down on 5 of 12 of these floors. In five walks that ended in a
    fall the longest slide was 30 to 177 mm."""
    f = np.array([150.0, 0.0, 400.0])
    g = ground()
    for _ in range(5):                                                    # five slides of 12 mm: 60 control steps at 0.1 m/s
        for _ in range(60):
            g.slide("left", f, 0.1, 0.1, 1.0)
        g.slide("left", f, 0.0, 0.1, 1.0)
    assert not g.slippery
    for _ in range(60):
        g.slide("left", f, 0.1, 0.1, 1.0)
    g.slides["left"] = 0                                                  # the foot rolled on its ball in between: a new slide
    for _ in range(60):
        g.slide("left", f, 0.1, 0.1, 1.0)
    assert not g.slippery
    for _ in range(10):                                                   # and on: 14 mm
        g.slide("left", f, 0.1, 0.1, 1.0)
    assert g.slippery
    g = ground()
    for _ in range(35):                                                   # half way between the slow and the fast walk: 6.5 mm are enough
        g.slide("left", f, 0.1, 0.1, 0.5)
    assert g.slippery


@pytest.mark.parametrize("force, speed, since", [((150.0, 0.0, 400.0), 0.03, 0.1),      # it creeps, as every loaded sole does
                                                 ((150.0, 0.0, 400.0), 0.08, 0.02),      # it is still landing
                                                 ((50.0, 0.0, 120.0), 0.08, 0.1),        # it carries too little to tell
                                                 ((300.0, 0.0, 400.0), 0.08, 0.1)])      # held by more than the plan counts on
def test_other_motions_of_a_foot_are_no_slide(force, speed, since):
    g = ground()
    for _ in range(20):
        g.slide("right", np.array(force), speed, since)
    assert not g.slippery


# ------------------------------------------------------------------------------ in the controller

def _walking(**over):
    scn = copy.deepcopy(proto.load_scenario("walk-1p4"))
    scn["params"].update({**PARAMS, **HURRY, **over})
    su, c = base._controller(scn)
    c.act(base._obs(su, 0.0))
    return su, c


def test_only_a_walk_feels_the_floor_and_a_new_walk_starts_with_a_good_one():
    su, c = _walking()
    r, st = c.robot, c.stepper
    frames = {s: (np.array([0.0, 0.1, c.ref["floor_z"] + 0.005]), slope(2.0, 0.0)) for s in SIDES}
    force = {s: np.array([60.0, 0.0, 320.0]) for s in SIDES}
    st.walking = lambda: False
    c._feel_floor(1.0, st, frames, force)
    assert np.array_equal(c.ground.normal["left"], [0.0, 0.0, 1.0])
    st.walking = lambda: True
    c.toe = {"left": True, "right": False}                                # a foot that rolls on its ball does not lie on the floor
    c._feel_floor(1.0, st, frames, force)
    assert np.array_equal(c.ground.normal["left"], [0.0, 0.0, 1.0]) and c.ground.normal["right"][1] < 0.0
    st.state, st.swing, before = "swing", "right", c.ground.normal["right"].copy()
    c.toe = {"left": False, "right": False}
    c._feel_floor(1.0, st, frames, force)
    assert np.array_equal(c.ground.normal["right"], before) and c.ground.normal["left"][1] < 0.0
    st.landed, st.t_touchdown, st.state = "right", 1.1, "stand"
    c._feel_floor(1.1, st, frames, {**force, "right": np.zeros(3)})
    assert np.array_equal(c.ground.normal["right"], [0.0, 0.0, 1.0])
    c.ground.slippery, c._walk_set = True, True
    assert np.allclose(c._grip_shares(None, "stand"), 0.35 / 0.6)
    push = {"side": "left"}
    k = 4 * SIDES.index("left") if c.p["friction_mu"] and base.wbc().SIDES[0] == "right" else 0
    assert np.allclose(c._grip_shares(push, "stand")[k:k + 4], 0.35 / 0.6 * float(c.p["walk_pushoff_mu_share"]))
    c._walk_set = False
    assert np.array_equal(c._grip_shares(None, "stand"), np.ones(c.n_points))          # standing and the catch steps keep theirs
    assert r.nv == su.derived.model.nv


def test_how_far_a_foot_may_slide_depends_on_how_fast_she_walks():
    _, c = _walking()
    st, seen = c.stepper, []
    st.walking, st.state, st.landed, st.t_touchdown = (lambda: True), "stand", None, None
    c.toe = {s: False for s in SIDES}
    c.ground.slide = lambda side, f, v, since, slow: seen.append(slow)
    frames = {s: (np.array([0.0, 0.1, c.ref["floor_z"]]), np.eye(3)) for s in SIDES}
    for v in (0.5, 0.85, 1.2, 1.4):
        c.walker.v = v
        c._feel_floor(1.0, st, frames, {s: np.array([60.0, 0.0, 320.0]) for s in SIDES})
    assert seen == pytest.approx([1.0, 1.0, 0.5, 0.5, 0.0, 0.0, 0.0, 0.0])


def test_a_leaving_toe_stays_in_the_plan_while_its_tip_is_near_the_floor_under_that_foot():
    _, c = _walking()
    s = "right"
    j = c.robot.hinge_names.index(f"toe_{s}")
    c.stepper.state, c.stepper.swing = "swing", s
    c.robot.qpos[c.robot.hinge_qadr[j]] = math.radians(15.0)              # still bent
    tip = c._toe_tip_points(s, c.p["toe_tip_contact_inset_m"])
    c.ref["floor_z"] = float(tip[:, 2].min()) - 0.009                     # 9 mm over the floor she started on
    c._tip[s] = True
    assert c._toe_states()[s] == "free"
    c.ground.over[s] = (0.006, tip.mean(axis=0)[:2])                      # but this foot stood on a rise of 6 mm
    c._tip[s] = True
    assert c._toe_states()[s] == "tip"


def _share(c, ahead_m, v=1.4):
    wk = c.walker
    wk.path = (0.0, 0.0, 0.0)
    xi = c._sensed[0]
    wk.v, wk.last["xi_ref"] = v, np.asarray(xi, dtype=float)[:2] - ahead_m * wk._axes(xi)[0]
    c.policy.changes = lambda state, v_: np.array([0.01, 0.0, -0.05])
    return c._step_changes("left")


def test_when_she_is_ahead_of_herself_the_next_step_comes_sooner():
    _, c = _walking(walk_learned=tl.SPEC)
    for ahead, extra in ((-0.10, 0.0), (0.02, 0.0), (0.05, -0.09), (0.30, -0.25)):
        assert np.allclose(_share(c, ahead), [0.01, 0.0, -0.05 + extra], atol=1e-9)
    assert np.allclose(_share(c, 0.05, v=1.3), [0.01, 0.0, -0.05 - 0.045], atol=1e-9)   # it grows in with speed as the learned changes do
    assert np.allclose(_share(c, 0.05, v=1.2), [0.01, 0.0, -0.05], atol=1e-9)
    _, c = _walking(walk_learned=tl.SPEC, walk_hurry_per_m=0.0)
    assert np.allclose(_share(c, 0.30), [0.01, 0.0, -0.05])


def test_every_gate_runs_with_the_same_floor_feeling():
    for m in GATES:
        p = proto.load_scenario(m)["params"]
        assert {k: p.get(k) for k in (*PARAMS, *HURRY)} == {**PARAMS, **HURRY}, m
