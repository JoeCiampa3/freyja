"""
Controller prototype brief 1, M4: what walking above 0.7 m/s added to the walk (sim/controllers/wbc_walk.py, wbc_step.py,
wbc_qp.py, wbc.py). Every part is off without its own parameter (today no scenario sets one): the gates passed at 0.5 m/s keep
their controller to the last bit.
"""
import copy
import math

import numpy as np
import pytest
import test_proto_walk as base

P, G = base.P, base.G
RATE = float(P["rate_hz"])


def _module(name):
    base.wbc()
    import sys
    return sys.modules[f"freyja_controller_{name}"]


# ------------------------------------------------------------------------------ parameters of the walk only

def test_the_walks_overrides_hold_while_she_walks_and_the_standing_controller_never_sees_them():
    scn = copy.deepcopy(base.WALK)
    scn["params"]["walk_overrides"] = {"w_pelvis": 7.5, "joint_limit_horizon_s": 0.03}
    su, c = base._controller(scn)
    _, plain = base._controller()
    for k in range(10):
        o = base._obs(su, 0.002 * k)
        assert np.array_equal(c.act(o), plain.act(o)), k
    assert c.p["w_pelvis"] == P["w_pelvis"] and c.stepper.p["joint_limit_horizon_s"] == P["joint_limit_horizon_s"]
    for k in range(10, 13):
        c.act(base._obs(su, 0.002 * k, (0.5, 0.0, 0.0)))
    assert c.walker.active and c.p["w_pelvis"] == 7.5 and c.stepper.p["joint_limit_horizon_s"] == 0.03
    assert c.last["task_w"]["pelvis"] == 7.5
    # and everything else is the scenario's
    assert {k for k in c.p if c.p[k] != c.p_stand.get(k)} == {"w_pelvis", "joint_limit_horizon_s"}


# ------------------------------------------------------------------------------ the plan knows the speeds ahead

def _ramp(wk, a, n, v0=0.0):
    """n control steps of a command rising at a (m/s2) from v0. -> the last command."""
    st = type("S", (), {"state": "swing"})()
    sole = {s: (np.zeros(3), np.eye(3)) for s in ("right", "left")}
    v = v0
    for k in range(n):
        v = v0 + a * k / RATE
        wk.update(k / RATE, (v, 0.0, 0.0), st, sole, np.zeros(2))
    return v


def test_with_a_command_lag_she_walks_the_command_of_a_moment_ago_and_plans_with_the_speeds_since():
    wk = base._walker(walk_command_lag_s=1.0)
    v = _ramp(wk, 0.5, 1000)                                                  # 2 s: the command is at 1.0 m/s
    assert wk.v == pytest.approx(v - 0.5, abs=1.1e-3)                       # she is asked for that of 1 s ago
    for tau in (0.2, 0.6, 0.9):
        assert wk.v_in(tau) == pytest.approx(wk.v + 0.5 * tau, abs=1.1e-3)
    assert wk.v_in(5.0) == pytest.approx(v, abs=1e-12)                      # further ahead nothing is known: the newest
    # the footsteps ahead grow with it
    st = base._FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    segs, *_ = wk._plan(0.0, st, centres)
    x = [float(s[1][0]) for s in segs if np.allclose(s[0], s[1]) and s[2] > 0.0]
    steps = np.diff(x)
    assert len(steps) >= 2 and np.all(np.diff(steps) > 0.01)
    # without the lag the plan sees the present speed only
    wk = base._walker()
    _ramp(wk, 0.5, 1000)
    assert wk.v == pytest.approx(v, abs=1e-12) and wk.v_in(0.7) == wk.v


# ------------------------------------------------------------------------------ what a walk learns from step to step

def test_a_landing_prediction_that_runs_ahead_is_taken_back_step_by_step_and_never_beyond_its_limit():
    wk, st, centres, xi_plan, _, f, n = base._swing_case(0.4, walk_miss_gain=0.5, walk_miss_max_m=0.10)
    w = 3.3
    spot0 = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    raw = np.array(wk.last["xi_td"])
    wk.learn(0.3, raw - 0.04 * f + 0.02 * n)                                 # she came 40 mm short (sideways is not its business)
    assert wk.miss == pytest.approx(-0.02, abs=1e-12)
    spot1 = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    assert np.allclose(wk.last["xi_td"], raw - 0.02 * f, atol=1e-12)
    assert float((spot1 - spot0) @ f) < -0.02 and abs(float((spot1 - spot0) @ n)) < 1e-9
    # the same shortfall again and again: the correction settles on it, it does not add up
    for _ in range(20):
        wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
        wk.learn(0.3, raw - 0.04 * f)
    assert wk.miss == pytest.approx(-0.04, abs=1e-6)
    for _ in range(20):
        wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
        wk.learn(0.3, raw - 0.50 * f)
    assert wk.miss == pytest.approx(-0.10, abs=1e-12)


def test_steps_slower_than_a_steady_command_lengthen_the_planned_ones_and_a_changing_command_teaches_nothing():
    wk = base._walker(walk_boost_gain=0.1, walk_boost_max=0.25)
    wk.v = 1.0
    for k in range(3):                                                       # 0.45 m every 0.5 s: 10 % slow
        wk.learn(0.5 * k, np.array([0.45 * k, 0.0]))
    assert wk.boost == pytest.approx(0.02, abs=1e-12)
    a = wk._footstep((0.0, 0.0), "left", 0.5)
    assert a[0] == pytest.approx(0.5 * 1.02, abs=1e-12)
    wk.v = 0.8
    wk.learn(1.5, np.array([1.0, 0.0]))
    assert wk.boost == pytest.approx(0.02, abs=1e-12)
    for k in range(200):
        wk.learn(2.0 + 0.5 * k, np.array([1.0 + 0.1 * k, 0.0]))
    assert wk.boost == 0.25


def test_late_landings_shorten_the_foots_path_not_the_plans_swing():
    for g, want in ((0.0, 0.0), (0.5, 0.02)):
        wk, st, feet = base._machine(walk_late_gain=g)
        st.state, st.swing, st.T_swing, st.t_phase = "swing", "left", 0.4, 2.0
        st.touchdown(2.44)
        assert st.late == pytest.approx(want, abs=1e-12)
        st.T_swing = 0.4
        assert st._traj_time() == pytest.approx(0.4 - want, abs=1e-12) and st.T_swing == 0.4
        wk.active = False                                                    # a catch step's path is its own
        assert st._traj_time() == 0.4


# ------------------------------------------------------------------------------ the walk's own reach

def test_a_walking_step_may_reach_further_and_land_narrower_than_a_catch_step():
    ms = _module("wbc_step")
    wk = base.ww().Walker({**P, "walk_reach_m": 0.85, "walk_width_min_m": 0.11}, RATE, ms.clip_reach)
    far, narrow = np.array([0.66, 0.16]), np.array([0.30, 0.12])
    assert np.allclose(wk.clip_reach(far, "left", wk.reach_p), far)
    assert np.allclose(wk.clip_reach(narrow, "left", wk.reach_p), narrow)
    old = base.ww().Walker(P, RATE, ms.clip_reach)
    for x in (far, narrow):
        assert np.array_equal(old.clip_reach(x, "left", old.reach_p), ms.clip_reach(x, "left", P))
    assert np.linalg.norm(old.clip_reach(far, "left", old.reach_p)) < 0.60


# ------------------------------------------------------------------------------ touchdown

def test_a_toe_that_brushes_the_floor_just_after_its_tip_has_left_is_no_touchdown():
    after = float(P["step_touchdown_after"])
    for flag, state in ((False, "stand"), (True, "swing")):
        wk, st, feet = base._machine(walk_touchdown_from_swing=flag)
        shift, unload, swing = wk.phases()
        base._walk_on(wk, st, feet, 1.0 + shift + unload + 0.01)
        assert st.state == "swing"
        st.t_lift = st.t_phase - after * st.T_swing                          # the tip held the floor that long after the ball's lift
        t = st.t_phase + 0.02
        st.update(t, np.array([0.5, 0.0]), base.OMEGA, feet, {"right": 600.0, "left": 2.0 * float(P["step_touchdown_n"])}, 0.0, 0.02)
        assert st.state == state, flag


# ------------------------------------------------------------------------------ the floor's push along the legs

def test_the_floors_push_is_shared_between_the_feet_along_the_given_lines():
    su, c = base._controller()
    c.act(base._obs(su, 0.0))
    seen = {}
    solve = c.qp.solve

    def spy(*a, **k):
        seen["a"], seen["k"] = a, k
        return solve(*a, **k)
    c.qp.solve = spy
    c.act(base._obs(su, 0.002))
    c.qp.solve = solve
    a, k = seen["a"], {**seen["k"], "reg_t": None}
    f0 = np.array(c.qp.solve(*a, **{**k, "lean": None})["f"]).reshape(2, 4, 3).sum(axis=1)
    lines = [(1.0, np.array([0.2, 0.0])), (1.0, np.array([-0.2, 0.0]))]
    f1 = np.array(c.qp.solve(*a, **{**k, "lean": lines})["f"]).reshape(2, 4, 3).sum(axis=1)
    # the feet push against each other along the lines; what they do to her together stays
    assert f1[0, 0] / f1[0, 2] == pytest.approx(0.2, abs=0.02) and f1[1, 0] / f1[1, 2] == pytest.approx(-0.2, abs=0.02)
    assert np.allclose(f1.sum(axis=0), f0.sum(axis=0), atol=0.01 * f0[:, 2].sum())


def test_the_lines_run_from_each_foots_pressure_to_its_hip_and_only_while_she_walks():
    scn = copy.deepcopy(base.WALK)
    scn["params"]["walk_overrides"] = {"walk_force_lean_w": 0.3}
    su, c = base._controller(scn)
    c.act(base._obs(su, 0.0))
    pts = c.last["points"]
    assert c._leg_lines(pts) is None and c._friction_reg() is not None
    k, obs = base._to_swing(c, su)
    c.act(obs(k))
    lines = c._leg_lines(c.last["points"])
    assert c._friction_reg() is None
    r, stance = c.robot, c.stepper.stance()
    i = ("right", "left").index(stance)
    w, slope = lines[i]
    f, q = c.last["res"]["f"][4 * i:4 * i + 4, 2], c.last["points"][4 * i:4 * i + 4]
    top = r.body_pos(r.body[f"thigh_{stance}"])
    cop = f @ q / f.sum()
    assert w == 0.3 and np.allclose(cop + np.array([*slope, 1.0]) * (top[2] - cop[2]), top, atol=1e-9)
    assert math.hypot(*slope) < 0.3
