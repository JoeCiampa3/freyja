"""
Controller prototype brief 1, M3 pass 1: planned, cyclic stepping that follows the speed command (sim/controllers/wbc_walk.py,
driving wbc_step.Stepper and the balance law of wbc.py). The footstep plan's timing from the human line, the capture-point
reference by backward recursion, the landing adjusted from the measured capture point, the zero command leaving the controller
as it was, and one short walk through the harness. Gate runs proper are `fy proto gate walk-0p5`.
"""
import copy
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import simrun  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
WALK = proto.load_scenario("walk-0p5")
P = WALK["params"]
G = 9.81


def wbc():
    return simrun.load_controller({"name": "wbc"})


def ww():
    wbc()
    return sys.modules["freyja_controller_wbc_walk"]


# ------------------------------------------------------------------------------ timing from the human line

def test_the_step_timing_at_0p5_mps_is_the_human_lines():
    m = ww()
    T, T_ds, T_ss = m.step_timing(0.5, P)
    # sim/benchmarks/walk_spatiotemporal.json at 0.5 m/s, scaled: cadence 79.6 steps/min (band 65.5 to 93.6), step 0.38 m,
    # double support 34 % of the stride (per step: the same share of the step time)
    assert 60.0 / T == pytest.approx(79.6, abs=1.0)
    assert 0.5 * T == pytest.approx(0.38, abs=0.01)
    assert T_ds / T == pytest.approx(0.3385, abs=0.01)
    assert T_ss == pytest.approx(T - T_ds, abs=1e-12)


def test_below_the_lines_lowest_speed_the_step_time_is_held_and_the_step_shortens():
    m = ww()
    vmin = float(P["walk_line_min_speed_mps"])
    T0 = m.step_timing(vmin, P)
    for v in (0.0, 0.05, 0.5 * vmin):
        assert m.step_timing(v, P) == pytest.approx(T0, abs=1e-12)
    assert m.step_timing(vmin + 0.02, P)[0] < T0[0]


# ------------------------------------------------------------------------------ the capture-point reference

def _integrate(xi0, segs, w, n=4000):
    """xi' = w (xi - p) with the segments' centre of pressure, by small Runge-Kutta steps (independent of the closed form under
    test; the forward direction is unstable, so a first-order scheme's error grows by e^{w T} over the run)."""
    xi = np.array(xi0, dtype=float)
    for a, b, D in segs:
        a, b = np.asarray(a, dtype=float), np.asarray(b, dtype=float)
        h = D / n
        f = lambda x, s: w * (x - (a + (b - a) * s / D))  # noqa: E731
        for i in range(n):
            s = i * h
            k1 = f(xi, s)
            k2 = f(xi + 0.5 * h * k1, s + 0.5 * h)
            k3 = f(xi + 0.5 * h * k2, s + 0.5 * h)
            k4 = f(xi + h * k3, s + h)
            xi = xi + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6.0
    return xi


def test_the_backward_recursion_lands_on_the_end_point_of_an_integrated_pendulum():
    m = ww()
    w = 3.2
    segs = [((0.0, 0.0), (0.0, 0.0), 0.31), ((0.0, 0.0), (0.38, 0.17), 0.14), ((0.38, 0.17), (0.38, 0.17), 0.62),
            ((0.38, 0.17), (0.76, 0.0), 0.14), ((0.76, 0.0), (0.76, 0.0), 0.62)]
    end = np.array([0.76, 0.0])
    xi0 = m.dcm_start(segs, end, w)
    assert np.allclose(_integrate(xi0, segs, w), end, atol=2e-4)


def test_a_steady_plan_without_double_support_has_the_closed_form_offsets():
    m = ww()
    w, T, L, W = 3.2, 0.76, 0.38, 0.17
    feet = [np.array([k * L, (W / 2) * (-1) ** k]) for k in range(12)]
    segs = [(feet[k], feet[k], T) for k in range(11)]
    xi0 = m.dcm_start(segs, feet[11], w)
    d = xi0 - feet[0]
    # Englsberger 2015: the capture point at a step's start lies b = L / (e^{wT} - 1) ahead of the foot and W / (1 + e^{wT}) inward
    assert d[0] == pytest.approx(L / (math.exp(w * T) - 1.0), abs=1e-4)
    assert d[1] == pytest.approx(-(W / 2) * 2.0 / (1.0 + math.exp(w * T)), abs=1e-4)


# ------------------------------------------------------------------------------ M3 pass 2: the landing law and the walk's law gain

class _FakeStepper:
    """The few Stepper attributes Walker._plan and Walker.landing read, mid-swing."""

    def __init__(self, swing, rem):
        self.state, self.swing, self.rem, self.t_phase = "swing", swing, rem, 0.0

    def stance(self):
        return "left" if self.swing == "right" else "right"

    def _remaining_s(self, t):
        return self.rem

    def unload_s(self, rolling=False):
        return float(P["step_toe_unload_s"]) if rolling else float(P["step_unload_s"])


def _walker(**over):
    m = ww()
    wk = m.Walker({**P, **over}, float(P["rate_hz"]), lambda local, swing, p: local)
    wk.active, wk.path, wk.width, wk.v, wk.steps_taken = True, (0.0, 0.0, 0.0), 0.17, 0.5, 3
    return wk


def test_the_touchdown_landing_puts_the_rebuilt_plans_capture_point_on_the_predicted_one():
    w = 3.3
    wk = _walker(walk_landing="touchdown")
    st = _FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    for xi in (np.array([0.46, -0.06]), np.array([0.43, -0.07]), np.array([0.50, -0.05])):
        spot = wk.landing(0.0, st, xi, w, centres, np.eye(2))
        xi_td = wk.last["xi_td"]
        # the reference the plan gives at the touchdown on that spot is the capture point predicted for it: no jump
        assert np.allclose(wk._ref_after_touchdown(st, centres["right"], spot, w), xi_td, atol=1e-9)
    # and the spot moves forward with the predicted capture point
    a = wk.landing(0.0, st, np.array([0.43, -0.07]), w, centres, np.eye(2))
    b = wk.landing(0.0, st, np.array([0.46, -0.07]), w, centres, np.eye(2))
    assert b[0] > a[0]


def test_the_touchdown_landing_of_a_capture_point_on_plan_is_the_planned_footstep():
    w = 3.3
    wk = _walker(walk_landing="touchdown")
    st = _FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    segs, end, nxt, i_td = wk._plan(0.0, st, centres)
    xi_plan = ww().dcm_start(segs, end, w)
    spot = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
    # the plan's own capture point now gives the plan's footstep (the plan is consistent with itself), to within what the rebuilt
    # plan's one footstep more of preview changes (0.2 mm here)
    assert np.allclose(spot, nxt, atol=1e-3)


def test_the_walk_lands_by_the_consistent_law_and_the_three_scenarios_agree():
    # M3 pass 2: the touchdown law walked 0.417 to 0.422 m/s at the frozen timestep but fell at half of it (seed 1)
    assert P["walk_landing"] == "consistent"
    for scn in ("stand", "step"):
        q = proto.load_scenario(scn)["params"]
        for k in ("walk_landing", "walk_w_com_xy", "walk_swing_fold_s"):
            assert q[k] == P[k], (scn, k)


def test_the_other_landing_laws_stay_selectable():
    w = 3.3
    st = _FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    xi = np.array([0.45, -0.06])
    spots = {law: _walker(walk_landing=law).landing(0.0, st, xi, w, centres, np.eye(2)) for law in ("mixed", "consistent", "touchdown")}
    wk = _walker(walk_landing="consistent")
    wk.landing(0.0, st, xi, w, centres, np.eye(2))
    # consistent: the predicted capture point plus the plan's own offset at the touchdown, both ways
    _, _, nxt, _ = wk._plan(0.0, st, centres)
    assert np.allclose(spots["consistent"], wk.last["xi_td"] + (nxt - wk.last["xi_td_plan"]), atol=1e-12)
    assert not np.allclose(spots["mixed"], spots["consistent"]) and not np.allclose(spots["touchdown"], spots["consistent"])


# ------------------------------------------------------------------------------ the controller: zero command, and a walk

def _controller(scn=WALK, seed=0):
    su = proto.setup(scn, seed, gates=GATES, options=OPTIONS)
    mod = wbc()
    params = {**scn["params"], "actuated": list(su.actuated), "dt": float(su.derived.model.opt.timestep)}
    return su, mod.Controller(copy.deepcopy(su.derived.model), params)


def _obs(su, t, command=(0.0, 0.0, 0.0)):
    half = np.array([0.0, 0.0, 0.5 * su.derived.model.body_mass.sum() * G])
    return {"t": t, "qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "foot_force": {"right": half.copy(), "left": half.copy()},
            "command": command}


def test_with_a_zero_command_the_walker_stays_out_and_the_torques_are_todays():
    su, a = _controller()
    _, b = _controller()
    b.stepper.planner = None                      # today's controller: no walker at all
    for k in range(20):
        o = _obs(su, 0.002 * k)
        ta, tb = a.act(o), b.act(o)
        assert np.array_equal(ta, tb), k
    assert not a.walker.active


def test_a_forward_command_starts_the_walk_with_a_weight_shift_toward_the_first_stance_foot():
    su, c = _controller()
    c.act(_obs(su, 0.0))
    c.act(_obs(su, 0.002, (0.1, 0.0, 0.0)))
    assert c.walker.active and c.stepper.state == "stand"
    # the reference starts at the measured capture point (no jump) ...
    xi0 = c.last["xi"]
    assert np.allclose(c.walker.last["xi_ref"], xi0, atol=1e-9)
    stance = c.walker.first_stance()
    r = c.robot.sole_frame(stance)[0][:2]
    for k in range(2, 151):                       # 0.3 s of the 0.5 s shift (the state is held: only the reference moves)
        c.act(_obs(su, 0.002 * k, (0.1, 0.0, 0.0)))
    # ... and has moved most of the way across toward the first stance foot
    d0, d1 = np.linalg.norm(xi0 - r), np.linalg.norm(c.walker.last["xi_ref"] - r)
    assert d1 < 0.5 * d0 and c.stepper.state == "stand"


@pytest.mark.slow
def test_a_short_walk_starts_walks_stops_and_stands_without_a_fall():
    case = {"id": "walk-short", "milestone": "walk-0p5", "kind": "walk", "held_out": False, "band_mps": [0.0, 1.0],
            "command": {"stand_s": 1.0, "accel_mps2": 0.25, "speed_mps": 0.5, "distance_m": 1.5, "stop_stand_s": 1.0}}
    mod = wbc()
    r = proto.run_case(case, 0, WALK, gates=GATES, options=OPTIONS, controller=mod)
    assert r["outcome"] == "completed", r["outcome"]
    bad = {f["metric"]: f["value"] for f in r["findings"] if not f["ok"] and f["metric"] in ("fall", "lateral_deviation", "final_heading")}
    assert not bad, bad
    walker = mod.controller().walker
    assert walker.steps_taken >= 4 and not walker.active
