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
SHIPPED = proto.load_scenario("walk-0p5")

# M4 (memo 129j) added parts to the walk and changed six of its values. The tests of one part at a time keep the parameter set of
# gate M3, on which they were written: every M4 part off (absent) and those six as they were. test_proto_walk_fast.py tests M4's parts
# and holds this list to the scenario file; the short walk at the end of this file runs the parameters as they are shipped
M4_CHANGED = {"walk_pushoff_from": 3, "walk_swing_knee_release_from": 0.35, "walk_swing_knee_release_share": 0.45, "walk_unload_s": 0.03,
              "walk_shift_min_s": 0.05, "walk_swing_fold_s": 0.4}
M4_ADDED = ("walk_ground_s", "walk_ground_bw", "walk_slip_mps", "walk_slip_steps", "walk_slip_settle_s", "walk_slip_slow_m", "walk_slippery_mu", "walk_hurry_per_m",
            "walk_hurry_from_m", "walk_hurry_most", "param_file", "arm_limits", "walk_learned", "walk_miss_gain_fast", "walk_command_lag_s", "walk_slow_lag_s", "walk_reach_m", "walk_width_min_m", "walk_touchdown_from_swing", "walk_force_lean_w",
            "walk_miss_gain", "walk_miss_max_m", "walk_miss_start_m", "walk_side_gain", "walk_side_max_m", "walk_line_gain", "walk_late_gain",
            "walk_boost_gain", "walk_boost_aim", "walk_boost_aim_fast", "walk_boost_max", "walk_boost_max_fast", "walk_carry_gain_per_s",
            "walk_roll_from", "walk_roll_to", "walk_roll_min_mps", "walk_roll_full_mps", "walk_roll_ramp_s", "walk_tip_share_fast",
            "walk_tip_holds_roll", "walk_swing_clear_m", "walk_knee_extend_share", "walk_knee_horizon_s", "walk_overrides",
            "walk_torque_max_nm", "walk_torque_max_fast_nm", "walk_trail_fast_bw", "walk_trail_fast_from", "walk_trail_fast_to",
            "walk_trail_free_bw", "walk_tip_hold_kp_per_s2", "walk_tip_hold_depth_m", "walk_tip_low_bend_deg", "walk_tip_low_bend_s", "w_posture_fast")
P = {**{k: v for k, v in SHIPPED["params"].items() if k not in M4_ADDED}, **M4_CHANGED}
WALK = {**SHIPPED, "params": P}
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
        self.state, self.swing, self.rem, self.t_phase, self.t_lift = "swing", swing, rem, 0.0, 0.0
        self.change = np.zeros(3)                   # the learned changes (tests/test_proto_learn.py)

    def stance(self):
        return "left" if self.swing == "right" else "right"

    def _remaining_s(self, t):
        return self.rem


def _walker(**over):
    """A walker after its third step, without a push-off (walk_pushoff, M3 session 2, has its own tests) unless asked."""
    m = ww()
    wk = m.Walker({**P, "walk_pushoff": False, **over}, float(P["rate_hz"]), lambda local, swing, p: local)
    wk.active, wk.path, wk.width, wk.v, wk.steps_taken = True, (0.0, 0.0, 0.0), 0.17, 0.5, 3
    wk.ball_m = BALL
    return wk


BALL = 0.095                                    # the sole's half length: its front edge ahead of its centre


def test_the_touchdown_landing_puts_the_rebuilt_plans_capture_point_on_the_predicted_one():
    w = 3.3
    wk = _walker(walk_landing="touchdown")
    st = _FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    # (capture points that give steps longer than the sole's half length: below it the rebuilt plan's start is no longer affine
    # in the spot, M3 pass 3's _trail, and this law's two probes are not exact; the along law iterates)
    for xi in (np.array([0.46, -0.06]), np.array([0.45, -0.07]), np.array([0.50, -0.05])):
        spot = wk.landing(0.0, st, xi, w, centres, np.eye(2))
        xi_td = wk.last["xi_td"]
        assert spot[0] - centres["right"][0] > BALL
        # the reference the plan gives at the touchdown on that spot is the capture point predicted for it: no jump
        assert np.allclose(wk.start_after_touchdown("left", spot, centres["right"], w), xi_td, atol=1e-9)
    # and the spot moves forward with the predicted capture point
    a = wk.landing(0.0, st, np.array([0.45, -0.07]), w, centres, np.eye(2))
    b = wk.landing(0.0, st, np.array([0.46, -0.07]), w, centres, np.eye(2))
    assert b[0] > a[0]


def test_the_touchdown_landing_of_a_capture_point_on_plan_is_the_planned_footstep():
    w = 3.3
    for law in ("touchdown", "along"):
        wk = _walker(walk_landing=law)
        st = _FakeStepper("left", 0.3)
        centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
        segs, end, nxt, i_td = wk._plan(0.0, st, centres)
        xi_plan = ww().dcm_start(segs, end, w)
        spot = wk.landing(0.0, st, xi_plan, w, centres, np.eye(2))
        # the plan's own capture point now gives the plan's footstep (the plan is consistent with itself), to within what the
        # rebuilt plan's one footstep more of preview changes (0.2 mm here)
        assert np.allclose(spot, nxt, atol=1e-3), law


def test_the_walk_lands_by_the_along_law_and_every_scenario_agrees():
    # M3 pass 2: the touchdown law walked 0.417 to 0.422 m/s at the frozen timestep but fell at half of it (seed 1).
    # M3 pass 3: it fell sideways (its sideways solve moves the foot 1 / 0.3 of the capture point's error); "along" solves along
    # the heading only
    assert P["walk_landing"] == "along"
    for scn in ("stand", "step", "walk-1p4"):
        q = proto.load_scenario(scn)["params"]
        for k in ("walk_landing", "walk_w_com_xy", "walk_swing_fold_s", "walk_unload_s", "walk_trail_cop_share"):
            assert q[k] == SHIPPED["params"][k], (scn, k)


def test_the_other_landing_laws_stay_selectable():
    w = 3.3
    st = _FakeStepper("left", 0.3)
    centres = {"right": np.array([0.40, -0.085]), "left": np.array([0.05, 0.085])}
    xi = np.array([0.45, -0.06])
    laws = ("mixed", "consistent", "touchdown", "along")
    spots = {law: _walker(walk_landing=law).landing(0.0, st, xi, w, centres, np.eye(2)) for law in laws}
    wk = _walker(walk_landing="consistent")
    wk.landing(0.0, st, xi, w, centres, np.eye(2))
    # consistent: the predicted capture point plus the plan's own offset at the touchdown, both ways
    _, _, nxt, _ = wk._plan(0.0, st, centres)
    assert np.allclose(spots["consistent"], wk.last["xi_td"] + (nxt - wk.last["xi_td_plan"]), atol=1e-12)
    assert not np.allclose(spots["mixed"], spots["consistent"]) and not np.allclose(spots["touchdown"], spots["consistent"])
    # along (M3 pass 3): the touchdown law's spot along the heading, the consistent law's sideways
    assert spots["along"][0] == pytest.approx(spots["touchdown"][0], abs=1e-9)
    assert spots["along"][1] == pytest.approx(spots["consistent"][1], abs=1e-9)


# ------------------------------------------------------------------------------ M3 pass 3: one timing, and a reference without jumps

OMEGA = 3.25
FZ_HEAVY = {"right": 300.0, "left": 300.0}      # both feet well above step_liftoff_n: the catch step's rule would wait


def _machine(v=0.5, **over):
    """A real Stepper driven by a real Walker, as the controller wires them, walking at v after its third step: the right foot
    landed at t = 1.0 one planned step ahead of the left; without a push-off unless asked. -> (walker, stepper, feet)."""
    wbc()
    ms, wb = sys.modules["freyja_controller_wbc_step"], sys.modules["freyja_controller_wbc_balance"]
    p = {**P, "walk_pushoff": False, **over}
    wk = ww().Walker(p, float(P["rate_hz"]), ms.clip_reach)
    st = ms.Stepper(p, wb.convex_hull, wb.clip_to_polygon)
    st.planner = wk
    half = np.array([BALL, 0.05])
    L = v * ww().step_timing(v, p)[0]
    feet = {"right": (np.array([L, -0.085, 0.0]), np.eye(3), half), "left": (np.array([0.0, 0.085, 0.0]), np.eye(3), half)}
    st.set_nominal({"right": (np.array([0.0, -0.085, 0.0]), np.eye(3), half), "left": feet["left"]})
    wk.active, wk.path, wk.width, wk.v, wk.steps_taken, wk.ball_m = True, (0.0, 0.0, 0.0), 0.17, v, 3, BALL
    st.landed, st.t_touchdown, st.steps = "right", 1.0, 3
    return wk, st, feet


def _centres(feet):
    return {s: np.asarray(feet[s][0], dtype=float)[:2] for s in ("right", "left")}


def _walk_on(wk, st, feet, until, fz=FZ_HEAVY, t0=1.0, xi=None):
    """Run the machine's control steps from t0 until `until` (s) with the feet where they are; the capture point follows the
    reference (or stays at xi). -> [(t, state, reference (2,), its rate (2,))]."""
    dt = 1.0 / float(P["rate_hz"])
    out = []
    ref = wk.reference(t0, st, _centres(feet), OMEGA)[0]
    for k in range(1, int(round((until - t0) / dt)) + 1):
        t = t0 + k * dt
        st.update(t, ref if xi is None else xi, OMEGA, feet, fz, 0.0, float(P["dcm_cop_margin_m"]))
        ref, vel = wk.reference(t, st, _centres(feet), OMEGA)
        out.append((t, st.state, ref.copy(), vel.copy()))
    return out


def test_the_walks_phases_add_up_to_the_human_step_time_and_the_stepper_is_given_the_same_ones():
    wk, st, feet = _machine()
    T, T_ds, T_ss = ww().step_timing(0.5, P)
    shift, unload, swing = wk.phases()
    assert shift + unload == pytest.approx(T_ds, abs=1e-12) and swing == pytest.approx(T_ss, abs=1e-12)
    assert unload == pytest.approx(float(P["walk_unload_s"]), abs=1e-12)
    assert st.unload_s() == pytest.approx(unload, abs=1e-12) and st.unload_s(True) == pytest.approx(unload, abs=1e-12)
    assert st._swing_time(0.4) == pytest.approx(swing, abs=1e-12)
    # with a zero command (no walk) the catch step's own durations are untouched
    wk.active = False
    assert st.unload_s() == float(P["step_unload_s"]) and st.unload_s(True) == float(P["step_toe_unload_s"])


@pytest.mark.parametrize("fz", [300.0, 0.0])
def test_a_walking_step_lifts_when_the_plans_double_support_ends_whatever_the_floor_carries(fz):
    # the catch step's rule (lift once the floor carries less than step_liftoff_n, at the latest at step_unload_max_s) released a
    # walking step after 2 ms of a planned 120 ms unload (cf844e9, seed 0, 28 of 28 steps) and held one for 70 and 122 ms when the
    # foot stayed loaded (the touchdown law at half the timestep, seed 1)
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    _walk_on(wk, st, feet, 1.0 + shift + unload + 0.05, fz={"right": 600.0, "left": fz})
    ev = {what: t for t, what, side in st.events if side == "left"}
    dt = 1.0 / float(P["rate_hz"])
    assert ev["unload"] == pytest.approx(1.0 + shift, abs=dt + 1e-9)
    assert ev["lift"] == pytest.approx(1.0 + shift + unload, abs=dt + 1e-9)
    assert st.state == "swing" and st.T_swing == pytest.approx(swing, abs=1e-12)


def test_a_toe_tip_that_still_holds_the_floor_takes_its_time_out_of_the_swing_not_out_of_the_plan():
    # the first build of pass 3 (seed 0, 24 steps): the swing's clock waited 60 to 110 ms for the bent toe's tip (wbc.py's tip
    # state, Stepper.hold_swing) and then ran the whole single support: touchdowns 0.48 to 0.61 s after lift-off, median 0.59,
    # against the plan's 0.503, cadence 71 /min against 79
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    t_lift = 1.0 + shift + unload
    _walk_on(wk, st, feet, t_lift + 0.004)
    assert st.state == "swing" and st.t_lift == pytest.approx(t_lift, abs=2.1e-3)
    t_lift = st.t_lift
    for held in (0.02, 0.06):
        st.hold_swing(t_lift + held, feet["left"][0])
        # the swing's trajectory starts again from where the sole is, and ends when the plan's single support ends
        assert st.t_phase == pytest.approx(t_lift + held, abs=1e-12)
        assert st.t_phase + st.T_swing == pytest.approx(t_lift + swing, abs=1e-9)
        assert st.traj.T == pytest.approx(swing - held, abs=1e-9)
        assert st._remaining_s(t_lift + held + 0.01) == pytest.approx(swing - held - 0.01, abs=1e-9)
    # never shorter than a catch step's swing
    st.hold_swing(t_lift + swing - 0.1, feet["left"][0])
    assert st.T_swing == pytest.approx(float(P["step_swing_s"]), abs=1e-12)
    # a catch step (no walk) keeps its whole swing after the tip lets go, as before
    wk.active = False
    st.hold_swing(t_lift + 0.06, feet["left"][0])
    assert st.T_swing == pytest.approx(float(P["step_swing_s"]), abs=1e-12) and st.t_phase == pytest.approx(t_lift + 0.06, abs=1e-12)


def test_the_plan_knows_the_time_left_in_each_phase_from_the_steppers_state():
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    for t_end, state, left in ((1.0 + 0.4 * shift, "stand", 0.6 * shift), (1.0 + shift + 0.5 * unload, "unload", 0.5 * unload + swing),
                               (1.0 + shift + unload + 0.3 * swing, "swing", 0.7 * swing)):
        wk, st, feet = _machine()
        _walk_on(wk, st, feet, t_end)
        segs, end, nxt, i_td = wk._plan(t_end, st, _centres(feet))
        assert st.state == state
        # the first piece ends with the present phase (the unload and the swing are one piece: the stance foot holds)
        assert segs[0][2] == pytest.approx(left, abs=2.5e-3), state
        # and the time to the next touchdown is what is left of the step
        assert sum(s[2] for s in segs[:i_td + 1]) == pytest.approx(1.0 + shift + unload + swing - t_end, abs=2.5e-3), state


def test_the_reference_does_not_jump_at_the_unload_or_at_lift_off():
    # cf844e9, seed 0: 20.8 mm ahead at every lift-off (the plan kept 0.12 s of unload that the Stepper ended after 2 ms)
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    rows = _walk_on(wk, st, feet, 1.0 + shift + unload + 0.5 * swing)
    assert [s for _, s, _, _ in rows].count("unload") >= 1 and rows[-1][1] == "swing"
    dt = 1.0 / float(P["rate_hz"])
    for (t0, s0, r0, v0), (t1, s1, r1, v1) in zip(rows[:-1], rows[1:]):
        # the reference moves at its own rate: no step change at any control step (the rate's own change over 2 ms is below this)
        assert np.linalg.norm(r1 - r0 - 0.5 * (v0 + v1) * dt) < 2e-4, (t1, s0, s1)


@pytest.mark.parametrize("ahead, lo, hi", [(-0.14, 0.03, 0.095), (-0.09, 0.15, 0.25), (0.0, 0.378, 0.382), (0.02, 0.385, 0.405)])
def test_the_reference_does_not_jump_at_a_touchdown_on_the_landing_spot_for_a_step_of_any_length(ahead, lo, hi):
    # cf844e9, seed 0: the plan rebuilt at the touchdown started 66 to 123 mm behind where the old one ended (steps of 0.23 to
    # 0.30 m against the planned 0.38); the landing spot and the rebuilt plan are now one computation along the heading.
    # M3 pass 5 changed this test's capture-point offsets, not its step lengths: they were -0.10, -0.05, 0 and 0.005 m when the
    # prediction grew an error by e^{w T} (2.3 here); with the law's own correction in the prediction (law_carried_error) the
    # same four step lengths need -0.14, -0.09, 0 and 0.02 m
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    t = 1.0 + shift + unload + 0.5 * swing
    rows = _walk_on(wk, st, feet, t)
    c = _centres(feet)
    xi = rows[-1][2] + np.array([ahead, 0.01])                 # the capture point off the plan, mostly along the heading
    spot = wk.landing(t, st, xi, OMEGA, c, np.eye(2))
    xi_td = np.array(wk.last["xi_td"])
    side_spot = (xi_td + wk.last["next"] - wk.last["xi_td_plan"])[1]
    length = spot[0] - c["right"][0]
    # steps from shorter than the sole's half length (0.095 m) to near the reach circle (0.45 m from the stance foot: 0.41 m
    # along at this width; a clipped spot is not the solved one); the plan's is 0.38 m
    assert lo < length < hi, length
    # the touchdown, on the spot, at the planned time, the capture point where it was predicted
    t_td = t + st._remaining_s(t)
    landed = {**feet, "left": (np.array([*spot, 0.0]), np.eye(3), feet["left"][2])}
    st.touchdown(t_td)
    ref, _ = wk.reference(t_td, st, _centres(landed), OMEGA)
    assert ref[0] == pytest.approx(xi_td[0], abs=1e-9)
    # sideways the foot lands by the plan's own offset (a solve there moves the foot 1 / 0.3 of the error: the fall of pass 2's
    # touchdown law at half the timestep), so sideways the reference steps by part of the capture point's sideways error
    assert spot[1] == pytest.approx(side_spot, abs=1e-9)
    assert abs(ref[1] - xi_td[1]) < 0.01


def test_the_double_supports_weight_shift_starts_at_the_trailing_foots_ball():
    # cf844e9, seed 0: the trailing foot's own centre of pressure 86 to 101 mm ahead of its sole centre from 40 ms after the
    # touchdown on (it rolls on its ball); the plan started the shift at the sole centre and jumped 13 mm when the foot began to roll
    wk, st, feet = _machine()
    c = _centres(feet)
    segs, end, nxt, i_td = wk._plan(1.0, st, c)
    assert np.allclose(segs[0][0], c["left"] + np.array([BALL, 0.0]), atol=1e-12) and np.allclose(segs[0][1], c["right"], atol=1e-12)
    # every planned double support does the same from its own trailing foot, and the single supports hold the foot's centre
    ramps = [s for s in segs[1:] if not np.allclose(s[0], s[1])]
    holds = [s for s in segs[1:] if np.allclose(s[0], s[1])]
    assert len(ramps) >= 2 and all(np.allclose(r[0], h[0] + np.array([BALL, 0.0]), atol=1e-12) for h, r in zip(holds, ramps))
    # feet closer along the heading than the ball is long: the shift starts level with the leading foot's centre, never ahead of it
    near = {"right": c["left"] + np.array([0.03, -0.17]), "left": c["left"]}
    segs, _, _, _ = wk._plan(1.0, st, near)
    assert np.allclose(segs[0][0], c["left"] + np.array([0.03, 0.0]), atol=1e-12)
    # and with walk_trail_cop_share 0 it is the sole centre
    wk0, st0, feet0 = _machine(walk_trail_cop_share=0.0)
    assert np.allclose(wk0._plan(1.0, st0, _centres(feet0))[0][0][0], _centres(feet0)["left"], atol=1e-12)


# ------------------------------------------------------------------------------ M3 pass 5: a walking step's landing prediction

def _law_integrated(e0, w, T, k, lim, n=20000):
    """The balance law's closed loop on the capture point's error e against a reference that moves by the plan
    (xi_ref' = w (xi_ref - p_ref)): the law asks the centre of pressure p_ref + (1 + k / w) e and the sole gives it within lim of
    p_ref, so e' = w (e - clip((1 + k / w) e, -lim, lim)); by small midpoint steps (independent of the closed form under test)."""
    f = lambda x: w * (x - min(lim, max(-lim, (1.0 + k / w) * x)))  # noqa: E731
    e, h = float(e0), T / n
    for _ in range(n):
        e += h * f(e + 0.5 * h * f(e))
    return e


@pytest.mark.parametrize("T", [0.0, 0.05, 0.16, 0.5])
@pytest.mark.parametrize("e0", [0.0, 0.01, -0.03, 0.047, 0.055, -0.065, 0.0699, 0.07, 0.08, -0.12])
def test_the_error_carried_to_the_touchdown_is_the_balance_laws_own_closed_loop(e0, T):
    m = ww()
    w, k, lim = 3.3, 1.5, 0.07
    got = m.law_carried_error(e0, w, T, k, lim)
    assert got == pytest.approx(_law_integrated(e0, w, T, k, lim), abs=5e-6)
    sign = math.copysign(1.0, e0)
    if abs(e0) <= lim / (1.0 + k / w):
        # the law's centre of pressure is inside the sole: the error decays at the law's gain
        assert got == pytest.approx(e0 * math.exp(-k * T), abs=1e-12)
    if abs(e0) >= lim:
        # the capture point is beyond what the sole can hold: it runs away from the sole's limit as a pendulum
        assert got == pytest.approx(sign * lim + (e0 - sign * lim) * math.exp(w * T), abs=1e-12)
    # (0.055, 0.5 s: on the limit for 0.21 s, the error falls to 0.048 = lim / (1 + k / w), then decays at k)
    assert abs(got) <= abs(e0) + 1e-12 or abs(e0) >= lim


def _swing_case(yaw=0.0, **over):
    """A walker mid-swing (the left foot swings, 0.3 s left) on a path turned by yaw, the feet turned with it. -> (walker,
    stepper, centres, the plan's capture point now, the plan's at the touchdown, heading, its left normal)."""
    w = 3.3
    wk = _walker(**over)
    wk.path = (0.0, 0.0, yaw)
    f, n = np.array([math.cos(yaw), math.sin(yaw)]), np.array([-math.sin(yaw), math.cos(yaw)])
    st = _FakeStepper("left", 0.3)
    centres = {"right": 0.40 * f - 0.085 * n, "left": 0.05 * f + 0.085 * n}
    segs, end, nxt, i_td = wk._plan(0.0, st, centres)
    return wk, st, centres, ww().dcm_start(segs, end, w), ww().dcm_start(segs[i_td + 1:], end, w), f, n


@pytest.mark.parametrize("yaw", [0.0, 0.4])
def test_a_walking_steps_capture_point_at_touchdown_is_the_plans_plus_the_present_error_as_the_law_will_leave_it(yaw):
    # M3 pass 5. Before: the pendulum on the stance foot's centre from the measured capture point, which grows an error by
    # e^{w T} (2.7 here) as if the balance law did nothing for the rest of the swing. At 0.3 m/s the measured centre of pressure
    # stood behind the foot's centre through the rest of the swing (the law's own correction): worth 43.6 mm at the touchdown
    w, T = 3.3, 0.3
    k, lim = float(P["dcm_gain_per_s"]), BALL - float(P["dcm_cop_margin_m"])
    wk, st, centres, xi_plan, xi_td_plan, f, n = _swing_case(yaw)
    r0 = centres["right"]
    for along, side in ((0.0, 0.0), (0.02, 0.0), (-0.04, 0.01), (0.06, -0.01), (0.09, 0.0)):
        xi = xi_plan + along * f + side * n
        wk.landing(0.0, st, xi, w, centres, np.eye(2))
        xi_td = np.array(wk.last["xi_td"])
        # along the heading: the plan's capture point at the touchdown plus the error as the law's closed loop carries it there
        assert float((xi_td - xi_td_plan) @ f) == pytest.approx(ww().law_carried_error(along, w, T, k, lim), abs=1e-12)
        # sideways: the pendulum on the stance foot's centre, as before (measured error at the freeze: -1.0 mm)
        assert float((xi_td - r0) @ n) == pytest.approx(float((xi - r0) @ n) * math.exp(w * T), abs=1e-12)
    # 20 mm ahead of the plan mid-swing is 13 mm at the touchdown, not 54
    wk.landing(0.0, st, xi_plan + 0.02 * f, w, centres, np.eye(2))
    assert float((wk.last["xi_td"] - xi_td_plan) @ f) == pytest.approx(0.02 * math.exp(-k * T), abs=1e-12)


@pytest.mark.parametrize("yaw", [0.0, 0.4])
def test_the_bodys_angular_momentum_enters_a_walking_steps_prediction_along_the_heading_by_its_share(yaw):
    # M3 pass 5, measured at a1ebee7 (seed 0, 18 steps): the swing leg's angular momentum about the centre of mass is handed
    # back through the floor when the leg brakes, -82 mm of capture point between the freeze and the touchdown at 0.5 m/s; the
    # whole-body prediction was 59 mm long at the freeze. `spin` is what that angular momentum adds to the capture point
    # (wbc_balance.angular_momentum_shift); walk_spin_share of it is taken along the heading, none sideways
    w, T = 3.3, 0.3
    k, lim = float(P["dcm_gain_per_s"]), BALL - float(P["dcm_cop_margin_m"])
    share = float(P["walk_spin_share"])
    assert 0.0 < share <= 1.0
    for scn in ("stand", "step"):
        assert proto.load_scenario(scn)["params"]["walk_spin_share"] == P["walk_spin_share"]
    wk, st, centres, xi_plan, xi_td_plan, f, n = _swing_case(yaw)
    xi = xi_plan + 0.03 * f - 0.005 * n
    wk.landing(0.0, st, xi, w, centres, np.eye(2))
    plain = np.array(wk.last["xi_td"])
    wk.landing(0.0, st, xi, w, centres, np.eye(2), spin=np.zeros(2))
    assert np.allclose(wk.last["xi_td"], plain, atol=1e-15)
    for s_along, s_side in ((-0.046, 0.0), (-0.02, 0.03), (0.012, -0.02)):
        spin = s_along * f + s_side * n
        spot = wk.landing(0.0, st, xi, w, centres, np.eye(2), spin=spin)
        xi_td = np.array(wk.last["xi_td"])
        assert float((xi_td - xi_td_plan) @ f) == pytest.approx(ww().law_carried_error(0.03 + share * s_along, w, T, k, lim), abs=1e-12)
        assert float((xi_td - plain) @ n) == pytest.approx(0.0, abs=1e-12)
        # and the foot follows the prediction along the heading (the along law), not sideways
        wk.landing(0.0, st, xi, w, centres, np.eye(2))
        assert float((spot - wk.last["landing"]) @ f) * s_along > 0.0
        assert float((spot - wk.last["landing"]) @ n) == pytest.approx(0.0, abs=1e-9)
    # with the share at zero the angular momentum is not used
    wk0, st0, c0, xi_plan0, _, f0, _ = _swing_case(yaw, walk_spin_share=0.0)
    a = wk0.landing(0.0, st0, xi_plan0 + 0.03 * f0, w, c0, np.eye(2))
    b = wk0.landing(0.0, st0, xi_plan0 + 0.03 * f0, w, c0, np.eye(2), spin=-0.046 * f0)
    assert np.allclose(a, b, atol=1e-15)


def test_the_stepper_hands_a_walking_steps_landing_the_angular_momentum_term_and_a_catch_step_never_sees_it():
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    t = 1.0 + shift + unload + 0.5 * swing
    rows = _walk_on(wk, st, feet, t)
    assert st.state == "swing" and st.spin is None
    margin = float(P["dcm_cop_margin_m"])
    xi = rows[-1][2] + np.array([0.01, 0.0])
    plain = st.predict_target(t, xi, OMEGA, feet, margin)
    assert np.allclose(plain, wk.landing(t, st, xi, OMEGA, _centres(feet), np.eye(2)), atol=1e-15)
    st.spin = np.array([-0.04, 0.0])
    short = st.predict_target(t, xi, OMEGA, feet, margin)
    assert np.allclose(short, wk.landing(t, st, xi, OMEGA, _centres(feet), np.eye(2), spin=st.spin), atol=1e-15)
    assert short[0] < plain[0] - 0.01 and short[1] == pytest.approx(plain[1], abs=1e-9)
    # a catch step (the walk over, the same foot in the air): its own prediction, whatever the term holds
    wk.active = False
    with_term = st.predict_target(t, xi, OMEGA, feet, margin)
    st.spin = None
    assert np.array_equal(with_term, st.predict_target(t, xi, OMEGA, feet, margin))


def test_the_angular_momentums_shift_of_the_capture_point_is_what_the_floor_gives_back_when_it_stops_the_spin():
    wbc()
    wb = sys.modules["freyja_controller_wbc_balance"]
    M, z, w = 50.0, 0.8, 3.5
    # a body pitching forward (about +y, its top toward +x) with L_y = 2: the floor stops the spin with a horizontal impulse J at
    # the height z below the centre of mass, J z = L_y, forward; the centre of mass gains J / M and the capture point J / (M w)
    assert np.allclose(wb.angular_momentum_shift([0.0, 2.0, 0.0], M, z, w), [2.0 / (M * z * w), 0.0], atol=1e-15)
    # rolling toward its left (about -x, its top toward +y): the same toward +y; a spin about the vertical does nothing
    assert np.allclose(wb.angular_momentum_shift([-1.0, 0.0, 5.0], M, z, w), [0.0, 1.0 / (M * z * w)], atol=1e-15)


def test_the_controller_gives_the_stepper_the_angular_momentum_term_only_while_she_walks():
    su, c = _controller()
    wb = sys.modules["freyja_controller_wbc_balance"]
    c.act(_obs(su, 0.0))
    assert c.stepper.spin is None                                  # a zero command: nothing is computed, nothing changes
    c.act(_obs(su, 0.002, (0.1, 0.0, 0.0)))
    assert c.walker.active
    z = float(c.last["com"][2] - c.ref["floor_z"])
    want = wb.angular_momentum_shift(c.robot.angular_momentum(), c.robot.mass, z, c.balance.omega(z))
    assert np.allclose(c.stepper.spin, want, atol=1e-15) and float(np.linalg.norm(want)) > 0.0
    # the command back at zero during the opening weight shift: the walk is off again, and so is the term
    c.act(_obs(su, 0.004))
    assert not c.walker.active and c.stepper.spin is None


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


def test_a_told_delay_carries_the_observed_state_forward_by_the_accelerations_still_on_their_way():
    # M3 session 2: with 4 ms between the observation and its torque the walk fell on 2 of 3 seeds; the state she plans on is the
    # observed one carried over those 4 ms by the two planned accelerations whose torques have not arrived yet
    import mujoco
    scn = {**WALK, "params": {**WALK["params"], "torque_delay_s": 0.004}}
    su, c = _controller(scn)
    r, q0 = c.robot, su.data.qpos.copy()
    v0 = np.zeros(r.nv)
    assert c.n_ahead == 2 and len(c.planned) == 0
    q, v = c._state_ahead(q0, v0)
    assert np.array_equal(q, q0) and np.array_equal(v, v0)           # nothing is on its way yet
    a, b = np.zeros(r.nv), np.zeros(r.nv)
    a[0], b[0], b[r.act_dofs[0]] = 2.0, -1.0, 30.0
    c.planned.extend([a, b])
    v0[0] = 0.5
    q, v = c._state_ahead(q0, v0)
    h = 0.002
    assert v == pytest.approx(v0 + h * (a + b), abs=1e-15)
    v1 = v0 + h * a
    want = q0.copy()
    mujoco.mj_integratePos(r.m, want, 0.5 * (v0 + v1), h)
    mujoco.mj_integratePos(r.m, want, 0.5 * (v1 + v), h)
    assert q == pytest.approx(want, abs=1e-15) and q[0] - q0[0] == pytest.approx(0.5 * 0.004 + 0.5 * 2.0 * h ** 2 + 2.0 * h * h - 0.5 * h ** 2, abs=1e-12)
    # each control period adds its plan and drops the one whose torque has arrived
    c.planned.clear()
    for k in range(3):
        c.act(_obs(su, 0.002 * k))
    assert len(c.planned) == 2 and np.array_equal(c.planned[-1], c.last["res"]["qdd"])


def test_without_a_delay_the_observation_is_planned_on_untouched_and_a_part_period_is_refused():
    su, c = _controller()
    q, v = su.data.qpos.copy(), su.data.qvel.copy()
    c.act(_obs(su, 0.0))
    q1, v1 = c._state_ahead(q, v)
    assert q1 is q and v1 is v and len(c.planned) == 0
    with pytest.raises(ValueError, match="torque_delay_s"):
        _controller({**WALK, "params": {**WALK["params"], "torque_delay_s": 0.003}})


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


# ------------------------------------------------------------------------------ M3 pass 4: the walking step vaults

def wbal():
    wbc()
    return sys.modules["freyja_controller_wbc_balance"]


def test_the_vaults_height_is_the_stance_legs_arc_less_a_drop_that_fades_over_the_walks_first_seconds():
    # pass 4, measured (seed 0): the full vault from the first step fell sideways on the fourth step (4 builds of 4); the same
    # vault brought in from 20 mm under the arc over 8 s walked the 10 m
    f = wbal().vault_height
    arc = 0.868
    assert f(arc, 0.0, 0.02, 8.0) == pytest.approx(arc - 0.02, abs=1e-15)
    assert f(arc, 2.0, 0.02, 8.0) == pytest.approx(arc - 0.015, abs=1e-15)
    assert f(arc, 8.0, 0.02, 8.0) == pytest.approx(arc, abs=1e-15)
    assert f(arc, 30.0, 0.02, 8.0) == pytest.approx(arc, abs=1e-15)
    assert f(arc, -1.0, 0.02, 8.0) == pytest.approx(arc - 0.02, abs=1e-15)
    # no ramp: the arc at once
    assert f(arc, 0.0, 0.02, 0.0) == pytest.approx(arc, abs=1e-15)


def _to_swing(c, su, command=(0.5, 0.0, 0.0)):
    """Feed the controller the standing pose with a forward command until its first walking step has lifted (the swing foot's
    floor force zero from then on, so no touchdown is sensed). -> (the next control step's index, the observation function)."""
    def obs(k):
        o = _obs(su, 0.002 * k, command)
        if c.stepper.state == "swing":
            o["foot_force"][c.stepper.swing] = np.zeros(3)
        return o
    c.act(_obs(su, 0.0))
    k = 1
    while c.stepper.state != "swing":
        c.act(obs(k))
        k += 1
        assert k < 400
    return k, obs


def _stance_arc(c):
    r, st = c.robot, c.stepper.stance()
    return wbal().hip_height_cap([r.body_pos(r.body[f"thigh_{st}"])[:2]], [r.body_pos(r.foot[st])], c.reach[st])


def test_in_a_walking_steps_single_support_the_hips_height_goal_is_the_stance_legs_arc_and_may_rise():
    # pass 3 (e6eb180, seed 0, 21 steps): from lift-off the goal was the landing leg's cap at the predicted touchdown (34 mm
    # below the standing height at mid-swing, 42 mm at 60 %) and was only ever led down: the hips never came within 17 mm of
    # the standing height and the stance knee stood at 22 deg at mid-stance
    su, c = _controller()
    k, obs = _to_swing(c, su)
    assert c.stepper.walking() and c.stepper.state == "swing"
    T = c.stepper.T_swing
    while 0.002 * k - c.stepper.t_lift < 0.2 * T:
        c.act(obs(k))
        k += 1
    z0 = c.ref["hip_z"]
    # the walk is 0.7 s old here: the arc less what is left of the start's drop (walk_vault_start_drop_m over walk_vault_ramp_s)
    drop = float(P["walk_vault_start_drop_m"]) * (1.0 - (c.t - c.walker.t_start) / float(P["walk_vault_ramp_s"]))
    assert 0.0 < drop < float(P["walk_vault_start_drop_m"])
    assert c.last["hip_goal"] == pytest.approx(min(z0, _stance_arc(c) - drop), abs=1e-9)
    # the stance knee's target is the knee that puts the hips at that height at once (not the smooth follower's height,
    # which took 0.3 s from lift-off to get there: stance knee 13.3 deg at mid-stance, seed 0, the build before this one)
    r, stance = c.robot, c.stepper.stance()
    legs = c.ref["legs"][stance]
    hip = r.body_pos(r.body[f"thigh_{stance}"])
    want = float(wbal().knee_targets([hip[:2]], [r.body_pos(r.foot[stance])], c.last["hip_goal"], legs["thigh"], legs["shank"],
                                     c.knee_pref)[0])
    s = c.stance_ramp(c.t)[0]
    k0 = float(c.ref["q"][r.hinge_names.index(f"knee_{stance}")])
    assert c.last["knee_target"][stance] == pytest.approx(k0 + s * (want - k0), abs=1e-9)
    assert want > c.knee_pref + math.radians(5.0)              # the start's drop is still a bent knee
    # the goal may rise again: hips that are low (after the double support) are led back up over the stance leg
    c.height.z, c.height.v = -0.03, 0.0
    c.act(obs(k))
    k += 1
    assert c.height.v > 0.0 and c.height.z > -0.03 and c.last["hip_ref"] > z0 - 0.03
    # once the ramp is over: the arc itself, and the privileged knee angle
    c.walker.t_start = c.t - float(P["walk_vault_ramp_s"]) - 1.0
    c.act(obs(k))
    assert c.stepper.state == "swing"
    assert c.last["hip_goal"] == pytest.approx(min(z0, _stance_arc(c)), abs=1e-9)
    s = c.stance_ramp(c.t)[0]
    # (to 1e-4 rad: the arc is the reach at the privileged angle, the knee's geometry gives that angle back to 3e-5 rad)
    assert c.last["knee_target"][stance] == pytest.approx(k0 + s * (c.knee_pref - k0), abs=1e-4)


def test_a_walking_swings_horizontal_motion_ends_later_than_a_catch_steps():
    # pass 4 (seed 0, the vault brought in over 8 s): with the catch step's 0.15 to 0.85 the bent toe's hold (110 to 126 ms of
    # the 0.503 s swing) left 0.26 s for 0.81 m (peak 6 m/s); the swing leg's reaction drove the capture point 76 mm ahead
    # in 0.1 s, the walk ran 0.555 m/s and away at the stop. To 0.95 of the swing: 0.535 m/s, and it stops
    wk, st, feet = _machine()
    shift, unload, swing = wk.phases()
    _walk_on(wk, st, feet, 1.0 + shift + unload + 0.004)
    assert st.state == "swing" and st.walking()
    assert st.traj.Th == pytest.approx(float(P["walk_swing_horizontal_share"]) * st.traj.T, abs=1e-12)
    # M3 session 2: a walking swing's horizontal motion starts at the lift (the catch step's waits for 0.15 of the swing)
    assert st.traj.Ts == pytest.approx(float(P["walk_swing_horizontal_start_share"]) * st.traj.T, abs=1e-12)
    st.hold_swing(st.t_lift + 0.06, feet["left"][0])
    assert st.traj.Th == pytest.approx(float(P["walk_swing_horizontal_share"]) * st.traj.T, abs=1e-12)
    assert float(P["walk_swing_horizontal_share"]) > float(P["step_horizontal_share"])
    # a catch step keeps its own
    wk.active = False
    st.begin_swing(3.0, "left", feet["left"][0], np.array([0.3, 0.085]), 0.0)
    assert st.traj.Th == pytest.approx(float(P["step_horizontal_share"]) * st.traj.T, abs=1e-12)
    assert st.traj.Ts == pytest.approx(float(P["step_horizontal_start_share"]) * st.traj.T, abs=1e-12)
    st.hold_swing(3.02, feet["left"][0])
    assert st.traj.Th == pytest.approx(float(P["step_horizontal_share"]) * st.traj.T, abs=1e-12)


def test_a_catch_steps_height_goal_is_still_only_led_down():
    # zero command: nothing of the vault applies (the stepper is put into a catch step's swing by hand). A guard of what is
    # there: it passes before and after pass 4
    su, c = _controller()
    c.act(_obs(su, 0.0))
    st = c.stepper
    feet = {s: (*c.robot.sole_frame(s), c.robot.sole_half(s)) for s in ("right", "left")}
    st.begin_unload(0.002, "left")
    st.begin_swing(0.002, "left", feet["left"][0], feet["right"][0][:2] + np.array([0.3, 0.17]), c.ref["floor_z"])
    o = _obs(su, 0.004)
    o["foot_force"]["left"] = np.zeros(3)
    c.act(o)
    assert not st.walking() and st.state == "swing"
    z0 = c.ref["hip_z"]
    assert c.last["hip_goal"] <= z0
    c.height.z, c.height.v = -0.05, 0.0
    o = _obs(su, 0.006)
    o["foot_force"]["left"] = np.zeros(3)
    c.act(o)
    assert c.height.z <= -0.05 and c.height.v <= 0.0            # never led back up while stepping


def test_a_walking_steps_foot_lifts_off_its_ball_its_heel_is_not_brought_down_in_the_unload():
    # the first build of pass 4 (seed 0): with the hips on the stance leg's arc the trailing leg is at full stretch on its ball
    # (heel up 16 to 29 deg) when the 30 ms unload begins; the heel-down row (an equality of the QP) can then only be met by
    # dropping the hips: planned vertical acceleration -4.2 and -5.1 m/s^2, the floor's force 0.6 of her weight with 0.18 of
    # it still on the leaving foot against 0.01 planned, and the capture point jumped 9 and 13 mm sideways at each lift-off
    # (one foot's sideways authority is about 10 mm): she fell sideways on the fourth step
    su, c = _controller()
    c.act(_obs(su, 0.0))
    st = c.stepper
    st.begin_unload(0.002, "left")
    c.toe = {"right": False, "left": True}
    assert not st.walking() and c._heel_down("left")            # a catch step: as before
    c.walker.active, c.walker.v = True, 0.5
    assert st.walking() and not c._heel_down("left")
    assert not c._heel_down("right")


def test_a_walking_steps_knee_folds_toward_peoples_swing_peak_on_her_standing_knee_and_a_catch_steps_fold_is_as_it_was():
    # pass 6 (seed 0, 0.5 m/s over 10 m, the build before this one): a walking step folded toward the catch step's 35 deg over
    # walk_swing_fold_s; the knee peaked at 30.5 deg in the swing (people 45 to 63 deg on her 3.4 deg standing knee) and the
    # hips paid for the straight swing leg (stance hip_fe 121 N m). The fold's angle for a walking step is people's swing peak
    # at this speed (memo 131's curve, swing_knee_curve_deg: 46.0) on her standing knee (stand_knee_deg): 49 deg; the
    # hand-over to the foot task (swing_fold_handover_deg) and the fold's time are as they were
    su, c = _controller()
    ms = sys.modules["freyja_controller_wbc_step"]
    k, obs = _to_swing(c, su)
    st = c.stepper
    assert st.walking() and st.state == "swing"
    side = st.swing
    Tf = float(P["walk_swing_fold_s"])
    while 0.002 * k - st.t_lift < 0.5 * Tf:
        c.act(obs(k))
        k += 1
    assert st.state == "swing" and c.last["swing_fold"] == 1.0
    kf = max(float(v) for v in P["swing_knee_curve_deg"]) + float(P["stand_knee_deg"])
    assert kf == pytest.approx(49.0, abs=1e-9) and kf > float(P["swing_fold_knee_deg"])
    k0, tau = c._fold["k0"], c.t - st.t_lift
    want = ms.swing_fold_knee(tau, k0, {**P, "swing_fold_s": Tf, "swing_fold_knee_deg": kf})[0]
    assert c.last["knee_target"][side] == pytest.approx(want, abs=1e-9)
    assert want - k0 > 0.4 * (math.radians(kf) - k0)           # half-way through the fold's time: about half of the way to 49 deg
    # the angle is the lift-off's: a command that changes during the fold (the stop) does not move the target under the knee
    c.act({**obs(k), "command": (0.0, 0.0, 0.0)})
    assert st.walking() and st.state == "swing" and c.walker.v == 0.0
    want = ms.swing_fold_knee(c.t - st.t_lift, k0, {**P, "swing_fold_s": Tf, "swing_fold_knee_deg": kf})[0]
    assert c.last["knee_target"][side] == pytest.approx(want, abs=1e-9)
    # a slower walk's shorter step folds less: people's peak times the curve's own amplitude rule (wbc_step.swing_knee_scale of
    # the commanded step, speed x step time, over the human step at 0.5 m/s), never less than the catch step's fold. With 49 deg
    # at every speed the walks at 0.3 and 0.25 m/s ran 0.2770 and 0.2315 m/s (7.7 and 7.4 % slow; 0.283 and 0.239 with 35 deg)
    peak, stand, catch = max(float(v) for v in P["swing_knee_curve_deg"]), float(P["stand_knee_deg"]), float(P["swing_fold_knee_deg"])
    for v, lo, hi in ((0.5, 49.0, 49.0), (0.4, 40.6, 41.6), (0.3, catch, catch), (0.25, catch, catch)):
        su, c = _controller()
        _to_swing(c, su, command=(v, 0.0, 0.0))
        T = ww().step_timing(v, P)[0]
        assert c._fold["deg"] == pytest.approx(max(catch, peak * ms.swing_knee_scale(v * T, P) + stand), abs=1e-9), v
        assert lo - 1e-9 <= c._fold["deg"] <= hi + 1e-9, v
    # a catch step's fold (zero command, the stepper put into the swing by hand): swing_fold_knee_deg over swing_fold_s
    su, c = _controller()
    c.act(_obs(su, 0.0))
    st = c.stepper
    feet = {s: (*c.robot.sole_frame(s), c.robot.sole_half(s)) for s in ("right", "left")}
    st.begin_unload(0.002, "left")
    st.begin_swing(0.002, "left", feet["left"][0], feet["right"][0][:2] + np.array([0.3, 0.17]), c.ref["floor_z"])
    for n in (2, 3, 4):
        o = _obs(su, 0.002 * n)
        o["foot_force"]["left"] = np.zeros(3)
        c.act(o)
    assert not st.walking() and st.state == "swing" and c.last["swing_fold"] == 1.0
    want = ms.swing_fold_knee(c.t - st.t_lift, c._fold["k0"], P)[0]
    assert c.last["knee_target"]["left"] == pytest.approx(want, abs=1e-12)


def test_the_vaults_parameters_are_the_same_in_the_three_scenarios():
    for scn in ("stand", "step"):
        q = proto.load_scenario(scn)["params"]
        for k in ("walk_vault_start_drop_m", "walk_vault_ramp_s", "walk_swing_horizontal_share"):
            assert q[k] == P[k], (scn, k)


# ------------------------------------------------------------------------------ M3 session 2: the push-off

def test_a_push_off_lifts_the_ball_earlier_and_lands_when_the_plan_says():
    wk, st, feet = _machine(walk_pushoff=True)
    shift, unload, swing = wk.phases()
    tip = wk.tip_s()
    assert tip == pytest.approx(float(P["walk_tip_s"]), abs=1e-12) and wk.swing_s() == pytest.approx(swing + tip, abs=1e-12)
    # the plan's own timing is the human line's, with or without a push-off
    assert wk.phases() == _machine()[0].phases()
    _walk_on(wk, st, feet, 1.0 + shift + unload + 0.05)
    ev = {what: t for t, what, side in st.events if side == "left"}
    dt = 1.0 / float(P["rate_hz"])
    assert ev["unload"] == pytest.approx(1.0 + shift - tip, abs=dt + 1e-9)
    assert ev["lift"] == pytest.approx(1.0 + shift + unload - tip, abs=dt + 1e-9)
    # while the tip holds the swing's clock waits; the foot still lands when the plan's single support ends
    t_off = st.t_lift + tip
    st.hold_swing(t_off, feet["left"][0])
    assert st.t_phase + st.T_swing == pytest.approx(1.0 + shift + unload + swing, abs=dt + 1e-9)


def test_the_first_steps_have_no_push_off_and_a_standing_walker_none():
    wk, st, _ = _machine(walk_pushoff=True)
    first = int(P["walk_pushoff_from"])
    assert first >= 1
    for n in range(first + 2):
        wk.steps_taken = n
        assert wk.pushoff() == (n >= first) and (wk.tip_s() > 0.0) == (n >= first), n
    wk, _, _ = _machine(walk_pushoff=True, walk_pushoff_from=0)
    wk.steps_taken = 0
    assert not wk.pushoff()                                        # the first step lifts a flat foot
    # the weight shift before the tip roll keeps walk_shift_min_s
    wk, _, _ = _machine(walk_pushoff=True, walk_tip_s=1.0)
    assert wk.phases()[0] - wk.tip_s() == pytest.approx(float(P["walk_shift_min_s"]), abs=1e-12)


def test_with_a_push_off_the_weight_shift_leaves_the_tips_share_for_after_the_balls_lift():
    wk, st, feet = _machine(walk_pushoff=True)
    shift, unload, swing = wk.phases()
    c, tip, lam = _centres(feet), wk.tip_s(), float(P["walk_tip_share"])
    a, b = c["left"] + np.array([BALL, 0.0]), c["right"]
    segs, end, nxt, i_td = wk._plan(1.0, st, c)
    mid = b + lam * (a - b)
    assert np.allclose(segs[0][0], a, atol=1e-12) and np.allclose(segs[0][1], mid, atol=1e-12)
    assert np.allclose(segs[1][0], mid, atol=1e-12) and np.allclose(segs[1][1], b, atol=1e-12)
    assert segs[0][2] == pytest.approx(shift - tip + unload, abs=1e-12) and segs[0][2] + segs[1][2] == pytest.approx(shift, abs=1e-12)
    assert sum(s[2] for s in segs[:i_td + 1]) == pytest.approx(shift + unload + swing, abs=1e-12)
    # inside the second piece the first is over, and the centre of pressure is where the plan had it
    rem = 0.4 * segs[1][2]
    late = wk._shift(a, b, rem)
    assert len(late) == 1 and late[0][2] == rem and np.allclose(late[0][0], b + 0.4 * (mid - b), atol=1e-12)


def test_the_reference_does_not_jump_through_a_push_off():
    wk, st, feet = _machine(walk_pushoff=True)
    shift, unload, swing = wk.phases()
    # (the foot in the air carries nothing: past half its swing, which began a tip roll earlier, a loaded one is a touchdown)
    rows = _walk_on(wk, st, feet, 1.0 + shift + unload + 0.5 * swing, fz={"right": 600.0, "left": 0.0})
    assert {s for _, s, _, _ in rows} == {"stand", "unload", "swing"}
    dt = 1.0 / float(P["rate_hz"])
    for (t0, s0, r0, v0), (t1, s1, r1, v1) in zip(rows[:-1], rows[1:]):
        assert np.linalg.norm(r1 - r0 - 0.5 * (v0 + v1) * dt) < 2e-4, (t1, s0, s1)


def test_the_push_offs_knee_starts_from_where_it_is_and_reaches_the_human_curve_at_the_toe_off():
    su, c = _controller()
    ms = sys.modules["freyja_controller_wbc_step"]
    c.act(_obs(su, 0.0))
    st, wk = c.stepper, c.walker
    assert c._pushoff(0.0) is None                                  # standing: no walk, no push-off
    wk.active, wk.path, wk.width, wk.v, wk.steps_taken = True, (0.0, 0.0, 0.0), 0.17, 0.5, 3
    st.landed, st.t_touchdown, st.state = "right", 1.0, "stand"
    push = c._pushoff(1.0)
    T_r, T_u, T_ss = wk.phases()
    assert push["side"] == "left" and push["t_off"] == pytest.approx(1.0 + T_r + T_u, abs=1e-12)
    r = c.robot
    q0 = float(r.qpos[r.hinge_qadr[r.hinge_names.index("knee_left")]])
    a = c._push_knee(1.0, push)
    assert a["side"] == "left" and a["k"] == pytest.approx(q0, abs=1e-9) and a["w"] == 1.0
    base, scale = math.radians(float(P["walk_swing_knee_base_deg"])), ms.swing_knee_scale(0.5 * sum(wk.phases()), P)
    want = ms.swing_knee_profile(0.0, push["T_ds"], T_ss, base, scale, P)
    at = c._push_knee(push["t_off"], push)
    assert (at["k"], at["dk"], at["ddk"]) == pytest.approx(want, abs=1e-9)
    # the rate is the angle's own
    k = [c._push_knee(1.1 + d, push)["k"] for d in (-1e-4, 1e-4)]
    assert c._push_knee(1.1, push)["dk"] == pytest.approx((k[1] - k[0]) / 2e-4, abs=1e-4)
    # released by the share of the single support at which the foot's own trajectory lands the leg
    assert c._push_knee(push["t_off"] + float(P["walk_swing_knee_release_from"]) * T_ss, push)["w"] == 1.0
    assert c._push_knee(push["t_off"] + float(P["walk_swing_knee_release_share"]) * T_ss, push)["w"] == pytest.approx(0.0, abs=1e-12)
    # the steps before walk_pushoff_from have none
    wk.steps_taken = int(P["walk_pushoff_from"]) - 1
    assert c._pushoff(1.0) is None


def test_the_hand_over_starts_from_the_foots_own_motion_and_is_gone_after_its_time():
    su, c = _controller()
    c.act(_obs(su, 0.0))
    push, H = {"key": (4, "left")}, float(P["walk_handover_s"])
    dpos, dvel, om = np.array([0.01, -0.02, 0.03]), np.array([0.5, 0.1, -0.2]), np.array([0.3, -2.0, 0.1])
    c._hand = {"key": push["key"], "t": 2.0, "pos": None, "rot": None}
    (x, v, _), (th, w, _) = c._handover(2.0, push, dpos, dvel, om)
    assert np.allclose(x, dpos, atol=1e-15) and np.allclose(v, dvel, atol=1e-15)
    assert np.allclose(th, 0.0, atol=1e-15) and np.allclose(w, om, atol=1e-15)
    # later differences change nothing: the quintics are the first control step's
    (x, v, a), (th, w, al) = c._handover(2.0 + H - 1e-6, push, 9 * dpos, 9 * dvel, 9 * om)
    assert all(np.allclose(q, 0.0, atol=2e-2) for q in (x, v, th, w))
    for other in ((2.0 + H, push), (2.01, {"key": (5, "right")}), (2.01, None)):
        assert all(np.all(q == 0.0) for part in c._handover(*other, dpos, dvel, om) for q in part)


def test_the_swing_foots_task_comes_in_over_its_weight_time_after_the_tips_lift():
    """M3 session 2 (2026-12-22): the six rows came in at full weight in the control step the toe's tip left the floor, and the lower
    back's sideways torque went to its limit (128 N m) for up to 10 ms where the plan had less grip to give (friction 0.6, seed 0)."""
    su, c = _controller()
    c.act(_obs(su, 0.0))
    push, H = {"key": (4, "left")}, float(P["walk_handover_weight_s"])
    assert 0.0 < H < float(P["walk_handover_s"])
    c._hand = None
    assert c._handover_share(2.0, push) == 1.0                          # no push-off's swing under way
    c._hand = {"key": push["key"], "t": 2.0, "pos": None, "rot": None}
    w = [c._handover_share(2.0 + x * H, push) for x in np.linspace(0.0, 1.0, 11)]
    assert 0.0 < w[0] <= 0.05 and w[-1] == pytest.approx(1.0, abs=1e-12) and np.all(np.diff(w) > 0.0)
    assert c._handover_share(2.0 + 5 * H, push) == 1.0
    for other in (None, {"key": (5, "right")}):                         # a catch step, another step: at once, as they were
        assert c._handover_share(2.0, other) == 1.0


def test_the_pushing_foot_plans_for_less_grip_than_the_others():
    """M3 session 2 (2026-12-22, experiment e3-friction-0p6): the QP's friction is a pyramid, so a push along its diagonal may ask for
    0.85 of the load, and the push-off did: on a floor of friction 0.6 two of three walks fell."""
    su, c = _controller()
    c.act(_obs(su, 0.0))
    push, share = {"key": (4, "left"), "side": "left"}, float(P["walk_pushoff_mu_share"])
    assert float(P["friction_mu"]) * share * math.sqrt(2.0) < 0.6       # its diagonal too is inside a floor of friction 0.6
    for state in ("stand", "unload"):
        assert np.array_equal(c._grip_shares(push, state), [1.0] * 4 + [share] * 4)
    for args in ((push, "swing"), (None, "stand"), (None, "swing")):    # the stance foot alone, standing, a catch step: as they were
        assert np.array_equal(c._grip_shares(*args), np.ones(8))


def test_a_pushing_off_legs_knee_may_not_straighten_past_the_landing_knee_before_it_lands():
    """M3 session 2 (2026-12-22): she landed every push-off step with the knee on its stop (-1.6 deg; Joe asked for 5 to 15). From the
    knee curve's hand-over to the touchdown the knee's lower end in the QP is swing_knee_land_deg."""
    su, c = _controller()
    c.act(_obs(su, 0.0))
    r, st = c.robot, c.stepper
    push = {"key": (4, "left"), "side": "left", "t_off": 2.0, "T_ss": 0.5, "T_ds": 0.2}
    t_rel = 2.0 + float(P["walk_swing_knee_release_from"]) * 0.5
    st.state = "swing"
    assert c._landing_knee(t_rel - 1e-6, push) is None and c._landing_knee(t_rel + 1e-6, push) == "left"
    assert c._landing_knee(t_rel + 1e-6, None) is None                  # a catch step and the walk's first steps: as they were
    st.state = "unload"
    assert c._landing_knee(t_rel + 1e-6, push) is None                  # landed
    k = r.act_qadr == r.hinge_qadr[r.hinge_names.index("knee_left")]
    H, land = float(P["joint_limit_horizon_s"]), math.radians(float(P["swing_knee_land_deg"]))
    assert k.sum() == 1 and 5.0 <= math.degrees(land) <= 15.0
    (dn0, up0), (dn, up) = c._range_bounds(), c._range_bounds("left")
    assert np.array_equal(dn[~k], dn0[~k]) and np.array_equal(up, up0)  # that knee's lower bound alone
    # at the bound's own acceleration the knee is on the landing knee a horizon later, whatever it does now
    q, v = float(r.qpos[r.act_qadr][k][0]), float(r.qvel[r.act_dofs][k][0])
    want = 2.0 * (land - q - v * H) / (H * H)
    assert dn[k][0] == pytest.approx(min(want, float(P["joint_limit_acc_max"])), abs=1e-9) and dn[k][0] > dn0[k][0]


def test_the_push_offs_parameters_are_the_same_in_every_scenario():
    P = SHIPPED["params"]
    keys = [k for k in P if k.startswith(("walk_pushoff", "walk_tip", "walk_handover", "walk_swing_knee", "walk_swing_horizontal"))]
    assert len(keys) == 18 and "walk_preswing" not in P
    for scn in ("stand", "step", "walk-1p4"):
        q = proto.load_scenario(scn)["params"]
        assert {k: q[k] for k in keys} == {k: P[k] for k in keys}, scn


@pytest.mark.slow
def test_a_short_walk_starts_walks_stops_and_stands_without_a_fall():
    # M3 pass 3: the stop window was 1.0 s. A stop is the step under way and one closing step, at most two of the plan's steps
    # (2 x 0.76 s); with the plan's timing executed (steps 0.79 s, before 0.67 s) this walk hands back 1.006 s after the command
    # reaches zero, 6 ms past the old window. The window is two planned steps and a margin; the gate's own is 3 s. M4: she walks
    # walk_command_lag_s (1 s) behind the command, so the window is the gate's own.
    case = {"id": "walk-short", "milestone": "walk-0p5", "kind": "walk", "held_out": False, "band_mps": [0.0, 1.0],
            "command": {"stand_s": 1.0, "accel_mps2": 0.25, "speed_mps": 0.5, "distance_m": 1.5, "stop_stand_s": 3.0}}
    mod = wbc()
    act, landed, was = mod.act, [], [None]

    def watch(obs):
        tau = act(obs)
        c = mod.controller()
        st, r = c.stepper, c.robot
        if was[0] is not None and st.state != "swing" and was[0][1] is not None:        # the first control step after a push-off's landing
            landed.append(math.degrees(float(r.qpos[r.hinge_qadr[r.hinge_names.index(f"knee_{was[0][0]}")]])))
        push = c._pushoff(float(obs["t"])) if st.state == "swing" else None
        was[0] = (st.swing, push) if st.state == "swing" else None
        return tau

    mod.act = watch
    try:
        r = proto.run_case(case, 0, SHIPPED, gates=GATES, options=OPTIONS, controller=mod)
    finally:
        mod.act = act
    assert r["outcome"] == "completed", r["outcome"]
    bad = {f["metric"]: f["value"] for f in r["findings"] if not f["ok"] and f["metric"] in ("fall", "lateral_deviation", "final_heading")}
    assert not bad, bad
    walker = mod.controller().walker
    assert walker.steps_taken >= 4 and not walker.active
    # M3 session 2 (2026-12-22): the QP has a solution at every control step. Until then it had none for the last 20 to 30 ms of
    # every walking step's double support (398 of 14,285 solves of the published walk, seed 0): the unloading foot's planned load
    # was led to zero while its bent toe's spring still pressed the floor, and the controller held the last solution
    # (M4: but for the one step in which a leaving toe's tip is let go, wbc.Controller._solve, at most once in a walking step)
    stats = mod.controller().stats()
    assert stats["qp_failures"] == 0 and stats["qp_tip_held"] <= walker.steps_taken, stats
    # and a push-off step lands on a bent knee, in the 5 to 15 deg Joe asked for (the first three landed at -0.1, -1.2 and -1.6 deg,
    # the knee's stop); the stop's short steps land on more bend, 12 to 17 deg before and after
    assert len(landed) >= 3 and all(5.0 <= k <= 15.0 for k in landed[:3]) and min(landed) >= 5.0, landed


def test_a_step_without_a_solution_is_solved_again_with_a_rolling_foots_toe_set_free():
    # a toe near its limit has no spring force left to follow a rising heel with, and the row that keeps it flat has no solution
    su, c = _controller()
    c.act(_obs(su, 0.0))
    seen = []

    def solve(M, h, Jc, tasks, foot_eq, *args, **kw):
        seen.append([None if fe is None else fe[0].copy() for fe in foot_eq])
        c.qp.solver_fail += int(len(seen) == 1)
        return {"ok": len(seen) > 1}

    c.qp.solve = solve
    rows = [(np.ones((6, c.robot.nv)), np.ones(6)) for _ in range(2)]
    c.toe = {"right": True, "left": False}
    assert c._solve(None, [], rows)["ok"] and len(seen) == 2
    assert np.all(seen[1][0][:5] == 1.0) and np.all(seen[1][0][5] == 0.0) and np.all(seen[1][1] == 1.0)
    assert np.all(rows[0][0] == 1.0)                                 # the caller's rows are not changed
    assert c.stats()["qp_toe_freed"] == 1 and c.stats()["qp_failures"] == 0
    # both feet flat: nothing to set free, the failure stands
    seen.clear()
    c.toe = {"right": False, "left": False}
    assert not c._solve(None, [], rows)["ok"] and len(seen) == 1 and c.stats()["qp_failures"] == 1
    # M4: the step before a leaving toe's tip is let go keeps the last solution; a second one in a row is a failure
    c.toe_state = {"right": "tip", "left": "locked"}
    for held, failed in ((1, 1), (1, 2), (2, 2)):
        seen.clear()
        assert not c._solve(None, [], rows)["ok"] and len(seen) == 1
        assert c.stats()["qp_tip_held"] == held and c.stats()["qp_failures"] == failed


def test_the_unloading_foots_falling_load_leaves_its_bent_toe_what_the_spring_presses():
    # the toe's row of the QP (zero torque: spring against floor) needs the floor's force at the toe's contact points, whose arm
    # is half the toe's length: a cap below that force has no solution. A toe on its limit (straight) adds nothing
    su, c = _controller()
    c.act(_obs(su, 0.0))
    r = c.robot
    j = r.hinge_names.index("toe_left")
    q = np.array(r.qpos)
    for deg in (0.0, 10.0, 20.0):
        q[r.hinge_qadr[j]] = math.radians(deg)
        r.update(q, np.zeros(r.nv))
        k = float(r.m.jnt_stiffness[r.m.dof_jntid[int(r.hinge_dofs[j])]])
        need = k * math.radians(deg) / float(r.toe_half("left")[0])
        assert need == pytest.approx(0.0 if deg == 0.0 else c._toe_spring_load_n("left") / 1.05, abs=1e-9)
        assert c._toe_spring_load_n("left") >= need
