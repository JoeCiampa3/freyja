"""
Controller prototype brief 1, M5: walking on a curve and turning on the spot (sim/controllers/wbc_walk.py, wbc.py), with the
parameters of the turning scenario. The gate itself is a command (`fy proto gate turn`), not a test.
"""
import copy
import math

import numpy as np
import pytest
import test_proto_walk as base

TURN = base.proto.load_scenario("turn")
P = TURN["params"]
RATE = float(P["rate_hz"])
EYE = {s: (np.array([0.0, y, 0.0]), np.eye(3)) for s, y in (("right", -0.085), ("left", 0.085))}


class _Standing:
    state, landed, t_touchdown = "stand", None, 0.0


def _asked(command, seconds, wk=None, t0=0.0):
    """A walker that has been given command(t) for that long from standing still. -> (walker, time)."""
    wk = wk or base.ww().Walker(P, RATE, lambda local, swing, p: local)
    wk.ball_m = base.BALL
    n = int(round(seconds * RATE))
    for k in range(n):
        wk.update(t0 + k / RATE, command(t0 + k / RATE), _Standing(), EYE, np.zeros(2))
    return wk, t0 + n / RATE


def _circle(t):
    r = min(1.0, t / 2.0)
    return (0.5 * r, 0.0, 0.5 * r)


def test_a_straight_command_lays_no_track_and_plans_as_before():
    wk, _ = _asked(lambda t: (0.5, 0.0, 0.0), 3.0)
    assert wk.track is None and not wk.spin and wk.bend == 0.0
    assert wk.heading_at((3.0, 1.0)) == wk.path[2] == 0.0
    assert np.allclose(wk._footstep((0.0, -0.085), "left", 0.4), [0.4, 0.5 * wk.width], atol=1e-12)


def test_the_track_is_the_commanded_circle_behind_ahead_and_beyond_the_commands_on_their_way():
    wk, _ = _asked(_circle, 6.0)
    centre = np.array([0.0, 1.0])                                            # 0.5 m/s and 0.5 rad/s, turning left from the origin
    for u in (-0.6, 0.0, 0.3, 0.9):                                          # the last lies past the 1 s of commands already given
        xy, yaw = wk._pose(u)
        assert np.linalg.norm(xy - centre) == pytest.approx(1.0, abs=2e-3), u
        assert math.atan2(xy[0], 1.0 - xy[1]) == pytest.approx(yaw, abs=3e-3), u
        assert wk._nearest(xy + 0.05 * np.array([-math.sin(yaw), math.cos(yaw)])) == pytest.approx(u, abs=2e-3)
    assert wk.bend == pytest.approx(1.0)


def test_footsteps_on_a_circle_stand_on_their_own_side_of_it_and_follow_its_heading():
    wk, _ = _asked(_circle, 6.0)
    centre, half = np.array([0.0, 1.0]), 0.5 * wk.width
    at, yaw0 = wk._pose(0.0)
    inner, outer = wk._footstep(at, "left", 0.35), wk._footstep(at, "right", 0.35)
    assert np.linalg.norm(inner - centre) == pytest.approx(1.0 - half, abs=3e-3)
    assert np.linalg.norm(outer - centre) == pytest.approx(1.0 + half, abs=3e-3)
    assert wk.heading_at(outer) == pytest.approx(yaw0 + 0.35, abs=5e-3)


@pytest.mark.parametrize("sign, first", [(1, "left"), (-1, "right")])
def test_turning_on_the_spot_starts_with_the_inner_foot_and_steps_round_one_point(sign, first):
    wk, t = _asked(lambda t: (0.0, 0.0, sign * 0.6 * min(1.0, t)), 2.5)
    assert wk.active and wk.spin and not wk.stopping() and wk.v == 0.0
    assert wk.step_due(t, _Standing()) == first
    assert not wk.pushoff()
    a, b = wk._footstep((9.0, 9.0), "left", 0.0, 0.4), wk._footstep((9.0, 9.0), "right", 0.0, 0.4)
    assert np.allclose(0.5 * (a + b), wk.path[:2], atol=1e-12)
    assert np.linalg.norm(a - b) == pytest.approx(float(P["walk_spot_width_m"]))
    yaw = math.atan2(*(-(a - b))[[0]], (a - b)[1])
    assert yaw == pytest.approx(wk.spot_yaw(0.4), abs=1e-9) and sign * yaw > sign * wk.path[2]


def test_a_turn_on_the_spot_ends_with_both_feet_at_the_last_heading_at_the_walks_own_width():
    turn = lambda t: (0.0, 0.0, 0.5 if t < 2.0 else 0.0)  # noqa: E731
    wk, t = _asked(turn, 2.5)
    assert wk.wz == 0.5 and not any(wk.buf_w[-200:])                         # the command has ended, she has not yet got there
    a, b = wk._footstep((0.0, 0.0), "left", 0.0, 0.9), wk._footstep((0.0, 0.0), "right", 0.0, 0.9)
    assert wk.spot_yaw(0.9) == pytest.approx(1.0, abs=2e-3)
    assert np.linalg.norm(a - b) == pytest.approx(wk.width)
    wk, _ = _asked(turn, 1.0, wk, t)
    assert wk.stopping() and wk.spin and wk.path[2] == pytest.approx(1.0, abs=2e-3)


def test_a_turn_taken_back_during_the_first_weight_shift_is_no_walk():
    wk, t = _asked(lambda t: (0.0, 0.0, 0.5), 0.6)
    assert wk.active                                                         # the weight shift starts before the turn does
    wk, _ = _asked(lambda t: (0.0, 0.0, 0.0), 1.2, wk, t)
    assert not wk.active


def test_her_trunk_turns_with_the_path_and_a_foot_only_once_it_is_off_the_floor():
    scn = {**TURN, "params": copy.deepcopy(P)}
    su, c = base._controller(scn)
    c.act(base._obs(su, 0.0))
    R0, F0 = c.ref["R"]["pelvis"].copy(), c.ref["foot"]["left"][1].copy()
    k = 0
    while c.stepper.state != "swing" and k < 1500:
        k += 1
        c.act(base._obs(su, 0.002 * k, (0.0, 0.0, 0.5)))
    assert c.stepper.state == "swing" and c.stepper.swing == "left"
    wk = c.walker
    turned = lambda a, b: math.atan2((a @ b.T)[1, 0], (a @ b.T)[0, 0])  # noqa: E731
    assert turned(c.ref["R"]["pelvis"], R0) == pytest.approx(wk.path[2] - c._turn0[0], abs=1e-9)
    assert turned(c.ref["foot"]["left"][1], F0) == pytest.approx(wk.last["next_yaw"] - c._turn0[0], abs=1e-9) and wk.last["next_yaw"] > 0.1
    assert np.array_equal(c._stood["left"], F0)                              # what it holds while its toe is still on the floor
    assert c.turn_rate == wk.wz


# ------------------------------------------------------------------------------ memo 129m: stopping out of a turn

def test_on_a_curve_the_landing_counts_sideways_what_the_bodys_roll_borrows():
    w, rem, centres = 3.3, 0.3, {"right": np.array([0.0, -0.085]), "left": np.array([-0.35, 0.085])}
    st, xi = base._FakeStepper("left", rem), np.array([0.05, -0.05])
    for command, curve in ((_circle, True), (lambda t: (0.5, 0.0, 0.0), False)):
        wk, _ = _asked(command, 6.0)
        wk.steps_taken, wk.p = 3, {**P, "walk_pushoff": False}
        x, y, a = wk.path
        R = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        at = lambda q: np.array([x, y]) + R @ q  # noqa: E731
        c = {s: at(q) for s, q in centres.items()}
        spin = 0.01 * R[:, 1]                                                # 10 mm to her left
        got = [(wk.landing(0.0, st, at(xi), w, c, R, spin=k * spin), wk.last["xi_td"].copy())[1] for k in (0.0, 1.0)]
        n = np.array(wk._axes(wk._plan(0.0, st, c)[2])[1])
        moved = float((got[1] - got[0]) @ n)
        want = float(P["walk_turn_spin_share"]) * math.exp(w * rem) * float(spin @ n) if curve else 0.0
        assert moved == pytest.approx(want, abs=1e-9), curve


def test_out_of_a_curve_the_last_steps_face_the_heading_she_stops_with():
    def down(t):
        r = min(1.0, t / 2.0, max(0.0, (8.0 - t) / 2.0))                     # 0.5 m/s and 0.5 rad/s, falling to nothing from 6 to 8 s
        return (0.5 * r, 0.0, 0.5 * r)
    wk, _ = _asked(down, 5.0)                                                # nothing of the stop is known yet
    at = wk._pose(0.1)[0]
    assert wk.landing_yaw(at) == wk.heading_at(at)
    wk, _ = _asked(down, 8.0)                                                # the last command on its way is zero; one second to go
    end = float(wk.track[-1, 3])
    xy = wk._pose(0.02)[0]
    assert 0.05 < end - wk.heading_at(xy) < math.radians(float(P["walk_stop_turn_deg"]))
    assert wk.landing_yaw(xy) == pytest.approx(end, abs=1e-3)
    wk.p = {**P, "walk_stop_turn_deg": 1.0}                                  # no further than allowed
    assert wk.landing_yaw(xy) == pytest.approx(wk.heading_at(xy) + math.radians(1.0), abs=1e-3)


def test_on_a_curve_the_foot_that_carries_her_alone_may_use_more_of_its_width():
    su, c = base._controller({**TURN, "params": copy.deepcopy(P)})
    c.act(base._obs(su, 0.0))
    side = "left"
    centre, R = c.robot.sole_frame(side)
    reach = lambda: float(np.abs((c._contact_points(side, True, 1.0) - centre) @ R[:, 1]).max())  # noqa: E731
    half = float(c.robot.sole_half(side)[1])
    c.walker.active, c.walker.track = True, None
    assert reach() == pytest.approx(half - float(P["contact_single_side_inset_m"]))
    c.walker.track = np.zeros((2, 4))
    assert reach() == pytest.approx(half - float(P["walk_turn_side_inset_m"])) and reach() > 0.02
