"""
Controller prototype brief 1, M4: what walking above 0.7 m/s added to the walk (sim/controllers/wbc_walk.py, wbc_step.py,
wbc_qp.py, wbc.py). Every part is off without its own parameter. The tests here add one part at a time to the parameter set of
gate M3 (test_proto_walk.P); the scenarios hold them all.
"""
import copy
import json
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
    wk.learn(0.3, raw - 0.04 * f + 0.02 * n, "left")                         # she came 40 mm short (sideways is not its business)
    assert wk.miss == pytest.approx(-0.02, abs=1e-12)
    spot1 = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    assert np.allclose(wk.last["xi_td"], raw - 0.02 * f, atol=1e-12)
    assert float((spot1 - spot0) @ f) < -0.02 and abs(float((spot1 - spot0) @ n)) < 1e-9
    # the same shortfall again and again: the correction settles on it, it does not add up
    for _ in range(20):
        wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
        wk.learn(0.3, raw - 0.04 * f, "left")
    assert wk.miss == pytest.approx(-0.04, abs=1e-6)
    for _ in range(20):
        wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
        wk.learn(0.3, raw - 0.50 * f, "left")
    assert wk.miss == pytest.approx(-0.10, abs=1e-12)


def test_steps_slower_than_a_steady_command_lengthen_the_planned_ones_and_a_changing_command_teaches_nothing():
    wk = base._walker(walk_boost_gain=0.1, walk_boost_max=0.25)
    wk.v = 1.0
    for k in range(3):                                                       # 0.45 m every 0.5 s: 10 % slow
        wk.learn(0.5 * k, np.array([0.45 * k, 0.0]), "left")
    assert wk.boost == pytest.approx(0.02, abs=1e-12)
    a = wk._footstep((0.0, 0.0), "left", 0.5)
    assert a[0] == pytest.approx(0.5 * 1.02, abs=1e-12)
    wk.v = 0.8
    wk.learn(1.5, np.array([1.0, 0.0]), "left")
    assert wk.boost == pytest.approx(0.02, abs=1e-12)
    for k in range(200):
        wk.learn(2.0 + 0.5 * k, np.array([1.0 + 0.1 * k, 0.0]), "left")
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


# ------------------------------------------------------------------------------ the scenarios

def test_the_m3_parameter_set_of_the_tests_is_the_scenarios_without_what_m4_added():
    have = base.SHIPPED["params"]
    assert set(base.M4_ADDED) <= set(have) and set(have) - set(P) == set(base.M4_ADDED)
    assert {k for k in P if P[k] != have[k]} == set(base.M4_CHANGED)
    # what the whole controller uses while she walks replaces parameters that it has, never names a new one
    assert set(have["walk_overrides"]) <= set(have) and not any(k.startswith("walk_") for k in have["walk_overrides"])


# ------------------------------------------------------------------------------ fading in with speed

FADE = {"walk_roll_min_mps": 0.5, "walk_roll_full_mps": 1.2}


def test_a_parameter_with_a_fast_value_changes_linearly_between_the_two_speeds():
    wk = base._walker(**FADE, walk_tip_share=0.1, walk_tip_share_fast=0.3)
    for v, share in ((0.3, 0.0), (0.5, 0.0), (0.85, 0.5), (1.2, 1.0), (1.4, 1.0)):
        wk.v = v
        assert wk.roll_share() == pytest.approx(share, abs=1e-12)
        assert wk.by_speed("walk_tip_share") == pytest.approx(0.1 + 0.2 * share, abs=1e-12)
        assert wk.by_speed("walk_tip_s") == P["walk_tip_s"] and wk.by_speed("no_such", default=1.0) == 1.0
    with pytest.raises(KeyError):
        wk.by_speed("no_such")


def test_the_landing_expects_a_speed_error_to_last_at_full_speed_and_to_fade_as_before_at_the_slow_one():
    # 20 mm ahead of the plan with 0.3 s to go: with the balance law's gain (1.5 per s) 12.8 mm at the touchdown, with 0 all 20.
    # The reference: 1.4 m/s at half the timestep, seed 0, fell with 1.5 and finished with 1.0, 0.5, 0, -1 and -2.5 (memo 129j)
    for v, k in ((0.5, float(P["dcm_gain_per_s"])), (1.4, 0.0)):
        wk, st, centres, _, _, f, n = base._swing_case(0.4, **FADE, walk_carry_gain_per_s=0.0)
        wk.v = v
        segs, end, _, i_td = wk._plan(0.0, st, centres)
        dcm = base.ww().dcm_start
        xi, td = dcm(segs, end, 3.3), dcm(segs[i_td + 1:], end, 3.3)
        wk.landing(0.0, st, xi + 0.02 * f, 3.3, centres, np.eye(2))
        assert float((wk.last["xi_td"] - td) @ f) == pytest.approx(0.02 * math.exp(-0.3 * k), abs=1e-9), v


# ------------------------------------------------------------------------------ the roll onto the ball

ROLL = {**FADE, "walk_pushoff": True, "walk_roll_from": 0.6, "walk_roll_to": 0.88, "walk_roll_ramp_s": 0.03}


def test_late_in_a_fast_steps_single_support_the_plan_moves_the_pressure_to_the_ball():
    wk = base._walker(**ROLL)
    c = np.array([0.40, -0.085])
    ball = c + float(P["walk_trail_cop_share"]) * base.BALL * np.array([1.0, 0.0])
    wk.v = 1.4
    T = wk.phases()[2]
    for D in (T, 0.5 * T, 0.3 * T, 0.05 * T):
        segs = wk._hold(c, D)
        assert sum(s[2] for s in segs) == pytest.approx(D, abs=1e-12) and np.allclose(segs[-1][1], ball)
        assert all(np.allclose(a[1], b[0]) for a, b in zip(segs, segs[1:]))                    # the pressure never jumps
    segs = wk._hold(c, T)
    assert [round(s[2] / T, 9) for s in segs] == [0.6, 0.28, 0.12] and np.allclose(segs[0][0], c) and np.allclose(segs[0][1], c)
    u = (0.4 - 0.3) / 0.28                                                                     # entered part way: where it is by now
    assert np.allclose(wk._hold(c, 0.3 * T)[0][0], c + u * (ball - c))
    wk.v = 0.5                                                                                 # the slow walk stands on the centre
    (a, b, D), = [s for s in wk._hold(c, 0.4) if not np.allclose(s[0], s[1])] or [(c, c, 0.4)]
    assert np.allclose(a, c) and np.allclose(b, c)


def test_the_heel_lets_go_at_the_end_of_the_roll_after_its_back_edge_came_forward():
    wk = base._walker(**ROLL)
    wk.v = 1.4
    to = wk.roll_s()[1]
    for rem, on, u in ((to + 0.05, False, 0.0), (to + 0.03, False, 0.0), (to + 0.015, False, 0.5), (to, True, 1.0), (0.0, True, 1.0)):
        st = base._FakeStepper("left", rem)
        assert wk.rolls(0.0, st) is on and wk.heel_release(0.0, st) == pytest.approx(u, abs=1e-9), rem
    st = base._FakeStepper("left", 0.0)
    for change in ({"v": 0.8}, {"closing": True}, {"steps_taken": 0}):                          # slow; the last step; no push-off yet
        wk = base._walker(**ROLL)
        wk.v = 1.4
        for k, x in change.items():
            setattr(wk, k, x)
        assert not wk.rolls(0.0, st) and wk.heel_release(0.0, st) == 0.0, change
    assert not base._walker(walk_pushoff=True).rolls(0.0, st)                                  # without the parameters


def test_a_step_that_began_to_roll_keeps_its_heel_up_until_the_other_foot_lands_and_no_other_begins_late():
    # 1.4 m/s gate at fd2de6da, unseen walk at 1.238 m/s, seed 1: slowing down to stop she passed the speed from which her foot rolls
    # (0.85 m/s) 12 ms before a touchdown. The heel had let go 40 ms earlier and was ordered back to the floor within one control step:
    # her planned weight went from 841 to 339 N, and for 2 ms neither foot carried a fifth of it (flight)
    wk = base._walker(**ROLL)
    wk.v = 0.9
    to = wk.roll_s()[1]
    st = base._FakeStepper("left", to + 0.015)
    assert wk.heel_release(0.0, st) == pytest.approx(0.5, abs=1e-9) and not wk.rolls(0.0, st)
    st.rem = 0.5 * to
    assert wk.rolls(0.0, st)
    for v in (0.8, 0.4):                                                                        # slower than any step that rolls
        wk.v = v
        assert wk.rolls(0.0, st) and wk.heel_release(0.0, st) == 1.0, v
    st = base._FakeStepper("right", to + 0.015)                                                 # the next step, slow at its time
    st.t_phase = 1.0
    wk.v = 0.8
    assert not wk.rolls(0.0, st) and wk.heel_release(0.0, st) == 0.0
    st.rem, wk.v = 0.5 * to, 0.9                                                                # faster too late: it stays flat
    assert not wk.rolls(0.0, st) and wk.heel_release(0.0, st) == 0.0


# ------------------------------------------------------------------------------ sideways

def test_what_swings_pull_her_inward_puts_the_next_foot_that_much_further_out_shared_as_the_pendulum_shares_it():
    w = 3.3
    wk, st, centres, xi_plan, _, f, n = base._swing_case(0.4, walk_side_gain=0.5, walk_side_max_m=0.05)
    spot0 = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    first = np.array(wk.last["xi_td"])
    wk.learn(0.3, first - 0.02 * n, "left")                                   # the left foot's outward side is +n: 20 mm further in
    assert wk.miss_side == pytest.approx(-0.01, abs=1e-12) and wk.pull == pytest.approx(0.01, abs=1e-12) and wk.miss == 0.0
    st.t_lift = 1.0
    spot1 = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    want = -0.01 + 0.01 / (1.0 + math.exp(w * sum(wk.phases())))
    assert float((spot1 - spot0) @ n) == pytest.approx(want, abs=1e-9) and abs(float((spot1 - spot0) @ f)) < 1e-6
    for _ in range(40):
        wk.learn(0.3, first - 0.5 * n, "left")
    assert wk.miss_side == pytest.approx(-0.05, abs=1e-9) and wk.pull == pytest.approx(0.10, abs=1e-9)


def test_beside_the_line_the_foot_lands_a_share_further_off():
    w = 3.3
    spots = []
    for g in (0.0, 0.1):
        wk, st, centres, xi_plan, _, f, n = base._swing_case(0.4, walk_line_gain=g)
        spots.append(wk.landing(0.0, st, xi_plan + 0.01 * n, w, centres, np.eye(2)))
        off = float((wk.last["xi_td"] - wk.last["xi_td_plan"]) @ n)
    assert off > 0.01
    assert float((spots[1] - spots[0]) @ n) == pytest.approx(0.1 * off, abs=1e-9) and abs(float((spots[1] - spots[0]) @ f)) < 1e-9


# ------------------------------------------------------------------------------ slowing down

def test_while_the_command_falls_her_steps_stay_as_quick_as_they_were():
    wk = base._walker(walk_slow_lag_s=1.0)
    _ramp(wk, 0.0, 10, 1.4)
    _ramp(wk, -0.5, 500, 1.4)                                                 # 1 s: from 1.4 to 0.9 m/s
    assert wk.v == pytest.approx(0.901, abs=1e-9) and wk.brisk > 1.39 and wk.slowing()
    assert wk.phases() == pytest.approx(wk.phases(wk.brisk)) and sum(wk.phases()) < sum(base._walker().phases(0.9)) - 0.02
    _ramp(wk, 0.0, 600, 0.9)                                                  # steady again: the line's own time
    assert not wk.slowing() and sum(wk.phases()) == pytest.approx(sum(base._walker().phases(0.9)), abs=1e-12)


# ------------------------------------------------------------------------------ the legs (wbc.Controller)

def _swinging(over, command=(0.5, 0.0, 0.0)):
    scn = {**base.WALK, "params": {**P, **over}}
    su, c = base._controller(scn)
    k, obs = base._to_swing(c, su, command)
    c.act(obs(k))
    return c, k, obs


def test_the_landed_knee_straightens_over_its_share_of_the_step_and_not_at_once():
    c, k, obs = _swinging({"walk_knee_extend_share": 0.8})
    side, t = c.stepper.stance(), 1.0
    c.stepper.t_touchdown, c.walker.v = 1.0, 1.4
    T = 0.8 * _module("wbc_walk").step_timing(1.4, P)[0]
    a, b = math.radians(3.0), math.radians(25.0)
    got = [c._knee_extend(t + u * T, side, a, b, 0.0) for u in (0.0, 0.25, 0.5, 0.75, 1.0)]
    ang = [x[0] for x in got]
    assert ang[0] == pytest.approx(b) and ang[2] == pytest.approx(0.5 * (a + b)) and ang[4] == a and np.all(np.diff(ang) < 0.0)
    d = 1e-5                                                                  # its speed is that of the angle
    num = (c._knee_extend(t + 0.5 * T + d, side, a, b, 0.0)[0] - c._knee_extend(t + 0.5 * T - d, side, a, b, 0.0)[0]) / (2.0 * d)
    assert got[2][1] == pytest.approx(num, rel=1e-5) and got[0][1] == pytest.approx(0.0, abs=1e-9) and got[4][1] == 0.0
    assert c._knee_extend(t + 2.0, side, a, math.radians(1.0), 0.0) == (a, 0.0)                # a knee already straighter: at once


def test_a_swing_foots_lowest_point_is_what_the_path_lifts():
    c, k, obs = _swinging({"walk_swing_clear_m": 0.045})
    st, side = c.stepper, c.stepper.swing
    rot = lambda deg: np.array([[math.cos(math.radians(deg)), 0.0, math.sin(math.radians(deg))], [0.0, 1.0, 0.0],
                                [-math.sin(math.radians(deg)), 0.0, math.cos(math.radians(deg))]])
    hx, thx = float(c.robot.sole_half(side)[0]), float(c.robot.toe_half(side)[0])
    assert c._sole_lift(side, rot(0.0)) == 0.0                                # flat; toe down: the toe's tip; heel down: the heel
    less = 0.5 * (hx + thx) * math.sin(math.radians(float(P["walk_swing_level_deg"])))    # what rounding the corner takes off
    assert less < 0.003
    assert c._sole_lift(side, rot(20.0)) == pytest.approx((hx + 2.0 * thx) * math.sin(math.radians(20.0)) - less)
    assert c._sole_lift(side, rot(-20.0)) == pytest.approx(hx * math.sin(math.radians(20.0)) - less)
    floor = float(c.ref["floor_z"])
    tau, R = 0.05, rot(30.0)
    centre = np.array([0.0, 0.0, floor + c._sole_lift(side, R)])              # the toe's tip on the floor, the foot at rest
    c._low = c._low_path(side, tau, centre, R, np.zeros(6))
    rest = st.T_swing - tau
    for u, low in ((0.0, 0.0), (0.5, 0.045), (1.0, 0.0)):
        z, _, _ = c._low_height(side, tau + u * rest, lambda x: R)
        assert z - floor - c._sole_lift(side, R) == pytest.approx(low, abs=1e-9), u
    _, v, _ = c._low_height(side, tau + rest, lambda x: R)
    assert v == pytest.approx(-float(P["step_touchdown_speed_mps"]), abs=1e-9)
    assert _swinging({})[0]._low is None                                      # without the parameter


def test_the_planned_height_has_no_corner_where_the_lowest_point_goes_from_toe_to_heel():
    # M7 (memo 129m): the foot turned through level at 30 deg/s and the plan asked for 70 m/s2 upward in one control step
    rot = lambda deg: np.array([[math.cos(math.radians(deg)), 0.0, math.sin(math.radians(deg))], [0.0, 1.0, 0.0],  # noqa: E731
                                [-math.sin(math.radians(deg)), 0.0, math.cos(math.radians(deg))]])
    asked = {}
    for deg in (0.0, float(P["walk_swing_level_deg"])):
        c, k, obs = _swinging({"walk_swing_clear_m": 0.045, "walk_swing_level_deg": deg})
        side, tau0 = c.stepper.swing, 0.05
        c._low = c._low_path(side, tau0, np.array([0.0, 0.0, float(c.ref["floor_z"])]), rot(0.0), np.zeros(6))
        mid = tau0 + 0.5 * (c.stepper.T_swing - tau0)
        att = lambda tau: rot(-30.0 * (tau - mid))  # noqa: E731
        still = [c._low_height(side, mid + 0.002 * i, lambda tau: rot(0.0))[2] for i in range(-40, 41)]
        turning = [c._low_height(side, mid + 0.002 * i, att)[2] for i in range(-40, 41)]
        asked[deg] = max(abs(a - b) for a, b in zip(turning, still))
    assert asked.pop(0.0) > 50.0 and max(asked.values()) < 3.0


def test_the_balance_law_sees_the_stance_foot_shrink_to_the_strip_it_will_roll_onto():
    c, k, obs = _swinging({**ROLL})
    st, side = c.stepper, c.stepper.stance()
    frames = {s: c.robot.sole_frame(s) for s in ("right", "left")}
    c0, R0 = frames[side]
    c.walker.v, margin = 1.4, 0.01
    c.walker.heel_release = lambda t, s: 0.0
    full = c._balance_foot(side, frames, margin)
    front = lambda x: float(x[0] @ x[1][:, 0] + x[2][0])
    back = lambda x: float(x[0] @ x[1][:, 0] - x[2][0])
    c.walker.heel_release = lambda t, s: 0.5
    half = c._balance_foot(side, frames, margin)
    c.walker.heel_release = lambda t, s: 1.0
    last = c._balance_foot(side, frames, margin)
    assert front(half) == pytest.approx(front(full)) and front(last) == pytest.approx(front(full))
    assert back(full) < back(half) < back(last) and last[2][0] == pytest.approx(margin + 0.005)
    assert back(half) == pytest.approx(0.5 * (back(full) + back(last)))


# ------------------------------------------------------------------------------ the torque she may use while she walks

SLOW, FAST = {"hip_fe": 62, "knee": 62}, {"hip_fe": 138, "knee": 158}


def _ceiling(c, joint):
    i = [k for k, n in enumerate(c.robot.actuated) if n.startswith(joint + "_") and n[len(joint) + 1:] in ("right", "left")]
    assert len(i) == 2 and c.tau_max[i[0]] == c.tau_max[i[1]] and c.qp.tau_max is c.tau_max
    return float(c.tau_max[i[0]])


def test_the_walks_torque_ceilings_hold_only_while_she_walks_and_only_for_the_joints_they_name():
    scn = copy.deepcopy(base.WALK)
    scn["params"].update(walk_torque_max_nm=dict(SLOW), walk_torque_max_fast_nm=dict(FAST), **FADE)
    su, c = base._controller(scn)
    _, plain = base._controller()
    for k in range(5):
        o = base._obs(su, 0.002 * k)
        assert np.array_equal(c.act(o), plain.act(o)), k
    full = {j: float(P["torque_limit_nm"][j]) * float(P["torque_limit_use"]) for j in ("hip_fe", "knee", "hip_aa")}
    assert {j: _ceiling(c, j) for j in full} == pytest.approx(full)
    for k in range(5, 7):                                                     # she starts in the first step and walks from the next
        c.act(base._obs(su, 0.002 * k, (0.5, 0.0, 0.0)))
    assert c.walker.active and _ceiling(c, "hip_fe") == 62.0 and _ceiling(c, "knee") == 62.0
    assert _ceiling(c, "hip_aa") == pytest.approx(full["hip_aa"])


def test_the_walks_torque_ceilings_grow_with_speed_and_never_pass_the_full_ones():
    scn = copy.deepcopy(base.WALK)
    scn["params"].update(walk_torque_max_nm=dict(SLOW), walk_torque_max_fast_nm={"hip_fe": 138, "knee": 9999}, **FADE)
    su, c = base._controller(scn)
    for k in range(2):
        c.act(base._obs(su, 0.002 * k, (0.5, 0.0, 0.0)))
    for v, hip in ((0.3, 62.0), (0.5, 62.0), (0.85, 100.0), (1.2, 138.0), (1.4, 138.0)):
        c.walker.v = v
        c.tau_max = c.qp.tau_max = c._torque_ceiling()
        assert _ceiling(c, "hip_fe") == pytest.approx(hip), v
    assert _ceiling(c, "knee") == pytest.approx(317 * 0.98)


def test_her_torques_stay_under_the_walks_ceilings():
    scn = copy.deepcopy(base.WALK)
    scn["params"].update(walk_torque_max_nm={"hip_fe": 10, "knee": 10})    # without them: 15 and 14
    su, c = base._controller(scn)
    k, obs = base._to_swing(c, su)
    for i in range(10):
        tau = np.abs(np.asarray(c.act(obs(k + i))))
        for j in ("hip_fe", "knee"):
            assert max(tau[n] for n, a in enumerate(c.robot.actuated) if a.startswith(j + "_")) <= 10 + 1e-9


def test_under_the_walks_ceilings_a_solve_that_runs_out_of_iterations_goes_on_up_to_three_times():
    su, c = base._controller()
    c.act(base._obs(su, 0.0))
    c.toe, c.toe_state = {"right": False, "left": False}, {"right": "locked", "left": "locked"}
    seen, answers = [], []

    def solve(*args, **kw):
        ok, status = answers[len(seen)]
        seen.append(status)
        c.qp.solver_fail += int(not ok)
        return {"ok": ok, "status": status}

    c.qp.solve = solve
    late, ok = (False, "maximum iterations reached"), (True, "solved")
    # with the full ceilings (standing, the catch steps) nothing goes on: (the answers, on the walk's ceilings, solves, went on, failures)
    failures = went_on = 0
    for answers_, walks, n, on, failed in (([late, ok], False, 1, 0, 1), ([late, ok], True, 2, 1, 0), ([late, late, late, ok], True, 4, 1, 0), ([late] * 4, True, 4, 0, 1),
                                           ([(False, "primal infeasible"), ok], True, 1, 0, 1)):
        seen.clear()
        answers[:] = answers_
        c.tau_max = c.tau_full.copy() if walks else c.tau_full
        c._solve(None, [], [None, None])
        failures, went_on = failures + failed, went_on + on
        assert len(seen) == n and c.stats()["qp_failures"] == failures and c.stats()["qp_continued"] == went_on, answers_


def test_the_scenarios_torque_ceilings_are_the_largest_that_peoples_walking_needs():
    d = json.loads((base.proto.REPO / "sim/benchmarks/gait_extract.json").read_text(encoding="utf-8"))["results"]
    for key, speed in (("walk_torque_max_nm", "0.5"), ("walk_torque_max_fast_nm", "1.4")):
        joints = d[speed]["rigid"]["joints"]
        have = base.SHIPPED["params"][key]
        assert set(have) == {"hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie"}
        for j, top in have.items():
            assert top == math.floor(max(joints[f"{j}_{s}"]["A_filtered"]["peak_torque_nm"]["all"]["max"] for s in ("right", "left"))), (speed, j)


# ------------------------------------------------------------------------------ the rear foot's push and the leaving toe's hold

TRAIL = {"walk_trail_fast_bw": 0.9, "walk_trail_fast_from": 0.02, "walk_trail_fast_to": 0.06, "walk_trail_free_bw": 2.0}


def _in_double_support(**params):
    """A controller in the first double support after a walking step, asked for 1.4 m/s."""
    scn = copy.deepcopy(base.WALK)
    scn["params"].update(**FADE, **params)
    su, c = base._controller(scn)
    base._to_swing(c, su)
    c.stepper.state, c.stepper.landed, c.walker.v = "stand", c.stepper.swing, 1.4
    return c


def test_the_rear_foot_pushes_less_when_she_is_faster_than_asked():
    c = _in_double_support(**TRAIL)
    weight, f = c.robot.mass * c.robot.g, c.walker.heading()
    for over, bw in ((-0.1, None), (0.0, None), (0.019, None), (0.04, 1.45), (0.06, 0.9), (0.3, 0.9)):
        got = c._trail_cap(1.4 * (1.0 + over) * f)
        assert got is None if bw is None else got == pytest.approx(bw * weight), over
    c.walker.v = 0.5                                                          # the walk of gate M3 is not changed
    assert c._trail_cap(0.6 * f) is None
    c.walker.v = 1.4
    c.stepper.state = "swing"
    assert c._trail_cap(1.6 * f) is None
    assert _in_double_support()._trail_cap(1.6 * f) is None


def test_a_leaving_toes_tip_is_held_at_its_depth_critically_damped():
    c = _in_double_support(walk_tip_hold_kp_per_s2=2500.0, walk_tip_hold_depth_m=0.0005)
    assert c._tip_hold_acc(-0.0005, 0.0) == pytest.approx(0.0)
    assert c._tip_hold_acc(0.0, 0.0) == pytest.approx(-1.25)                  # drifted up: down again
    assert c._tip_hold_acc(-0.001, 0.0) == pytest.approx(1.25)
    # with the row's own damping (foot_kd_per_s) 100 per s in all, 2 sqrt(2500)
    assert c._tip_hold_acc(-0.0005, 0.01) == pytest.approx(-(100.0 - P["foot_kd_per_s"]) * 0.01)
    assert _in_double_support()._tip_hold_acc(0.0, 0.01) == 0.0


def test_the_posture_is_held_harder_only_in_a_fast_walk():
    P = base.SHIPPED["params"]
    slow, fast = float(P["w_posture"]), float(P["w_posture_fast"])
    assert fast > slow
    c = _in_double_support(w_posture_fast=fast)
    lo, hi = float(P["walk_roll_min_mps"]), float(P["walk_roll_full_mps"])
    for v, w in ((lo, slow), (0.5 * (lo + hi), 0.5 * (slow + fast)), (hi, fast)):
        c.walker.v = c.walker.brisk = v
        assert c.walker.by_speed("w_posture") == pytest.approx(w), v


def test_a_little_bent_toe_straightens_in_less_time():
    def straight_after(bend, **params):
        """How long after the ball's lift the toe hinge's height goal stops moving (s), and the tip roll the plan gives it."""
        c = _in_double_support(**params)
        c.walker.steps_taken, c.walker.v = 5, 0.6
        T = c.walker.tip_s()
        assert T > 0.05
        c._tip_bend = ((c.stepper.t_lift, "right"), math.radians(bend))
        moving = [k for k in range(1, 201) if abs(c._tip_roll(c.stepper.t_lift + 0.0005 * k, "right", 0.5, 0.06, 0.02)[1]) > 1e-9]
        return 0.0005 * (moving[-1] + 1), T

    low = dict(walk_tip_low_bend_deg=[8, 12], walk_tip_low_bend_s=0.035)
    got, T = straight_after(7.0)
    assert got == pytest.approx(min(T, 0.1), abs=2e-3)
    assert straight_after(7.0, **low)[0] == pytest.approx(0.035, abs=2e-3)
    assert straight_after(15.0, **low)[0] == pytest.approx(min(T, 0.1), abs=2e-3)
