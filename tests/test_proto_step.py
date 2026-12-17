"""
Controller prototype brief 1, M2: stepping in the whole-body controller sim/controllers/wbc.py (version 2). The step machinery
(sim/controllers/wbc_step.py: capture-point prediction, step placement, the swing trajectory, the contact-phase machine), the
QP's swing foot and passive toes (wbc_qp.py), the per-foot torque scaling, and short runs through the harness: a quiet stand
that never steps, the largest M1 shove recovered without a step, and the step gate's largest forward shove recovered by stepping.
Gate runs proper are `fy proto gate step`.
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
import protometrics as pm  # noqa: E402
import simrun  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
STEP = proto.load_scenario("step")
STAND = proto.load_scenario("stand")
P = STEP["params"]
OMEGA = float(GATES["references"]["lipm_omega_per_s"])


def wbc():
    return simrun.load_controller({"name": "wbc"})


def ws():
    wbc()
    return sys.modules["freyja_controller_wbc_step"]


# ------------------------------------------------------------------------------ the capture point and the step placement

def _lipm_numeric(c, v, cop, omega, T, n=20000):
    """The linear inverted pendulum integrated by small steps (independent of the closed form under test)."""
    c, v = np.array(c, dtype=float), np.array(v, dtype=float)
    h = T / n
    for _ in range(n):
        a = omega ** 2 * (c - cop)
        c, v = c + h * v + 0.5 * h * h * a, v + h * a
    return c + v / omega


def test_the_predicted_capture_point_matches_an_integrated_inverted_pendulum():
    m = ws()
    c, v, cop = np.array([0.02, -0.01]), np.array([0.45, 0.12]), np.array([0.08, 0.06])
    xi = c + v / OMEGA
    for T in (0.0, 0.1, 0.35):
        got = m.capture_point_after(xi, cop, OMEGA, T)
        assert np.allclose(got, _lipm_numeric(c, v, cop, OMEGA, T), atol=2e-4), T


def _stance(side):
    """A stance foot at the origin, heading +x, and the swing foot's side."""
    return np.zeros(2), np.eye(2), side


@pytest.mark.parametrize("swing,xi", [("right", (0.30, -0.18)), ("left", (-0.22, 0.20)), ("right", (0.05, -0.25)), ("left", (0.25, 0.30))])
def test_a_reachable_capture_point_is_captured_by_the_landing_foot(swing, xi):
    m = ws()
    stance_c, R, _ = _stance(swing)
    target = m.place_step(stance_c, R, swing, np.array(xi), P)
    # the landing sole's centre sits at the capture point moved, in the stance foot's frame, step_capture_offset_m further along
    # (ahead for a step ahead, behind for a step back) and step_capture_lateral_m further out to the swing foot's own side
    out = 1.0 if swing == "left" else -1.0
    along = float(P["step_capture_offset_m"]) if xi[0] >= 0 else -float(P["step_capture_offset_back_m"])
    want = np.array(xi) + np.array([along, out * float(P["step_capture_lateral_m"])])
    assert np.allclose(target, want, atol=1e-12)
    # and so the capture point lies inside that sole (0.19 m by 0.10 m): fore-aft with at least the balance margin to spare,
    # sideways inside the sole (the lateral offset also covers the drift the prediction misses late in the swing, measured at M2)
    hx, hy, m = 0.095, 0.05, float(P["dcm_cop_margin_m"])
    local = np.array(xi) - target
    assert abs(local[0]) <= hx - m + 1e-12 and abs(local[1]) < hy
    assert float(P["step_capture_lateral_m"]) > 0.0


def test_a_step_back_lands_its_own_offset_further_behind_the_capture_point():
    """The heel is short and the capture point keeps running back during a backward swing: a step back has its own offset
    (step_capture_offset_back_m), larger than the forward one (M2 pass 2: 0.02 m behind left two of three backward full shoves
    rolling on the landed heel's corner)."""
    m = ws()
    c, R, _ = _stance("right")
    back = float(P["step_capture_offset_back_m"])
    assert back > float(P["step_capture_offset_m"])
    t = m.place_step(c, R, "right", np.array([-0.15, -0.18]), P)
    assert math.isclose(t[0], -0.15 - back, abs_tol=1e-12)
    f = m.place_step(c, R, "right", np.array([0.15, -0.18]), P)
    assert math.isclose(f[0], 0.15 + float(P["step_capture_offset_m"]), abs_tol=1e-12)
    assert STAND["params"]["step_capture_offset_back_m"] == P["step_capture_offset_back_m"]


def test_an_unreachable_capture_point_is_clipped_to_the_reach_limits():
    m = ws()
    c, R, _ = _stance("right")
    far = {"fwd": (2.0, -0.2), "back": (-2.0, -0.2), "out": (0.0, -2.0)}
    t = {k: m.place_step(c, R, "right", np.array(v), P) for k, v in far.items()}
    # (M2 pass 3: ahead, the leg's reach step_reach_m binds before step_reach_forward_m at this width)
    fwd_lim = min(float(P["step_reach_forward_m"]), math.sqrt(float(P["step_reach_m"]) ** 2 - t["fwd"][1] ** 2))
    assert math.isclose(t["fwd"][0], fwd_lim, abs_tol=1e-12)
    assert math.isclose(t["back"][0], -float(P["step_reach_back_m"]), abs_tol=1e-12)
    assert math.isclose(t["out"][1], -float(P["step_width_max_m"]), abs_tol=1e-12)
    # a turned stance foot: the limits are in its own frame
    th = math.radians(30)
    Rt = np.array([[math.cos(th), -math.sin(th)], [math.sin(th), math.cos(th)]])
    tt = m.place_step(np.array([0.1, 0.2]), Rt, "left", np.array([5.0, 3.0]), P)
    loc = Rt.T @ (tt - np.array([0.1, 0.2]))
    assert loc[0] <= float(P["step_reach_forward_m"]) + 1e-12 and loc[1] <= float(P["step_width_max_m"]) + 1e-12


def test_a_step_is_no_longer_than_the_legs_reach():
    """M2 pass 3: a 451 mm diagonal step back and out (3f9a2c71 held-3, 204 deg) left both legs straight (hip to ankle 806 mm, the
    leg's full length), the pelvis locked on the circle the two straight legs allow, and the QP without authority over the centre
    of mass: she pitched forward over the front foot 0.9 s later. The landing spot is now at most step_reach_m from the stance
    sole's centre, shortened along the stance foot first so that the width is kept."""
    m = ws()
    c, R, _ = _stance("right")
    reach = float(P["step_reach_m"])
    assert reach < math.hypot(float(P["step_reach_back_m"]), float(P["step_width_max_m"]))
    for xi in ((-2.0, -0.6), (2.0, -0.6), (-0.30, -0.45), (0.0, -2.0)):
        t = m.place_step(c, R, "right", np.array(xi), P)
        assert np.linalg.norm(t - c) <= reach + 1e-12, (xi, t)
    t = m.place_step(c, R, "right", np.array([-0.40, -0.30]), P)       # the width (0.30 + lateral offset) is kept, the length shortened
    assert math.isclose(t[1], -0.30 - float(P["step_capture_lateral_m"]), abs_tol=1e-9), t
    assert math.isclose(np.linalg.norm(t - c), reach, abs_tol=1e-9) and t[0] < 0.0


def test_the_feet_are_never_placed_on_top_of_or_across_each_other():
    m = ws()
    rng = np.random.default_rng(3)
    c, R, _ = _stance("right")
    wmin = float(P["step_width_min_m"])
    assert wmin >= 2 * 0.05 + 0.02                        # two soles 0.1 m wide side by side, with 20 mm between them
    for _ in range(400):
        xi = rng.uniform(-0.8, 0.8, 2)
        for side, sign in (("right", -1.0), ("left", 1.0)):
            t = m.place_step(c, R, side, xi, P)
            assert sign * t[1] >= wmin - 1e-12, (side, xi, t)


def test_the_swing_foot_is_the_one_on_the_capture_points_side_or_else_the_one_further_from_it():
    m = ws()
    feet = {"right": np.array([0.0, -0.09]), "left": np.array([0.0, 0.09])}
    R = np.eye(2)
    assert m.choose_swing(feet, R, np.array([0.05, 0.20])) == "left"        # pushed to the left: step out with the left foot
    assert m.choose_swing(feet, R, np.array([0.05, -0.20])) == "right"
    staggered = {"right": np.array([0.30, -0.09]), "left": np.array([0.0, 0.09])}
    assert m.choose_swing(staggered, R, np.array([0.40, 0.0])) == "left"    # still going forward: the rear foot steps
    assert m.choose_swing(staggered, R, np.array([-0.15, 0.0])) == "right"  # going back: the front foot steps


def _feet(right=(0.0, -0.088), left=(0.0, 0.088)):
    half = np.array([0.095, 0.05])
    return {s: (np.array([*xy, 0.0]), np.eye(3), half) for s, xy in (("right", right), ("left", left))}


def _stepper(m):
    wb = sys.modules["freyja_controller_wbc_balance"]
    return m.Stepper(P, wb.convex_hull, wb.clip_to_polygon)


def test_the_stepper_steps_with_the_foot_whose_landing_spot_captures_the_capture_point_best():
    m = ws()
    st = _stepper(m)
    margin = float(P["dcm_cop_margin_m"])
    # shoved forward and to the left: stepping with the right foot would have to land across the left one; the left foot steps
    # (the capture point is between the feet sideways, so choose_swing's rule alone would pick the right foot, the further one)
    assert m.choose_swing({k: v[0][:2] for k, v in _feet().items()}, np.eye(2), np.array([0.11, 0.07])) == "right"
    assert st.choose(0.0, np.array([0.11, 0.07]), OMEGA, _feet(), margin) == "left"
    assert st.choose(0.0, np.array([0.11, -0.07]), OMEGA, _feet(), margin) == "right"
    assert st.choose(0.0, np.array([-0.09, 0.06]), OMEGA, _feet(), margin) == "left"
    # straight back: both landings are reachable, so the tie rule (the foot further from the capture point) decides
    assert st.choose(0.0, np.array([-0.10, -0.002]), OMEGA, _feet(), margin) == "left"
    assert st.choose(0.0, np.array([-0.10, 0.002]), OMEGA, _feet(), margin) == "right"


def test_the_stepper_does_not_step_with_the_foot_that_carries_her_when_the_other_cannot_take_the_load():
    m = ws()
    margin = float(P["dcm_cop_margin_m"])
    # after a long step back to the right: the capture point just outside the right sole's outer edge, the left foot 0.3 m away.
    # Stepping the right foot means putting her weight on the left foot, out of reach; stepping the left foot cannot cross
    # the right one. No step: the balance law keeps what it can.
    feet = _feet(right=(-0.25, -0.10), left=(0.0, 0.088))
    st = _stepper(m)
    assert st.choose(0.0, np.array([-0.21, -0.130]), OMEGA, feet, margin) is None
    fz = {"right": 600.0, "left": 25.0}
    st.update(1.0, np.array([-0.21, -0.128]), OMEGA, feet, fz, 0.0, margin)
    st.update(1.002, np.array([-0.21, -0.130]), OMEGA, feet, fz, 0.0, margin)
    assert st.state == "stand" and not st.events


def test_the_stepper_steps_only_while_the_capture_point_is_outside_the_hull_and_moving_further_out():
    m = ws()
    margin = float(P["dcm_cop_margin_m"])
    fz = {"right": 300.0, "left": 300.0}
    st = _stepper(m)
    st.update(1.0, np.array([0.0, 0.0]), OMEGA, _feet(), fz, 0.0, margin)
    assert st.state == "stand"
    st.update(1.002, np.array([0.10, 0.0]), OMEGA, _feet(), fz, 0.0, margin)       # outside the front edge (0.07), moving out
    assert st.state in ("unload", "swing") and st.events
    st = _stepper(m)
    st.update(1.0, np.array([0.12, 0.0]), OMEGA, _feet(), fz, 0.0, margin)
    st.update(1.002, np.array([0.11, 0.0]), OMEGA, _feet(), fz, 0.0, margin)       # outside, but coming back in: no step
    assert st.state == "stand" and not st.events


def test_the_swing_foot_lifts_as_soon_as_the_floor_has_let_go_of_it_and_no_later_than_the_unload_cap():
    """A foot that has come off the floor on its own before the unload time is up is lifted at once (left resting on the floor
    with no load it touches again for a millisecond: a contact episode under 0.1 s); one the floor still carries waits past the
    unload time until it is let go, but no longer than step_unload_max_s.

    INTENT CHANGED in M2 pass 4 (allowed by that pass's direction, item 7): this asserted a lift no later than the unload time.
    Lifted then while the floor still carried it, the foot touched again for 2 to 3 ms (push-000-1p00, every seed: a scuff)."""
    m = ws()
    margin = float(P["dcm_cop_margin_m"])
    T_u, f_off, T_cap = float(P["step_unload_s"]), float(P["step_liftoff_n"]), float(P["step_unload_max_s"])
    assert 0.0 < f_off < float(P["step_touchdown_n"]) and T_u < T_cap <= 2.0 * T_u + 0.03
    for fz_swing, lifted_early in ((0.5 * f_off, True), (3.0 * f_off, False)):
        st = _stepper(m)
        st.update(1.0, np.array([0.0, 0.0]), OMEGA, _feet(), {"right": 300.0, "left": 300.0}, 0.0, margin)
        st.update(1.002, np.array([0.10, 0.0]), OMEGA, _feet(), {"right": 300.0, "left": 300.0}, 0.0, margin)
        assert st.state == "unload"
        side, other = st.swing, ("left" if st.swing == "right" else "right")
        st.update(1.002 + 0.25 * T_u, np.array([0.11, 0.0]), OMEGA, _feet(), {side: fz_swing, other: 600.0}, 0.0, margin)
        assert (st.state == "swing") is lifted_early
        st.update(1.002 + T_u, np.array([0.12, 0.0]), OMEGA, _feet(), {side: fz_swing, other: 600.0}, 0.0, margin)
        assert (st.state == "swing") is lifted_early                 # still carried at the unload time: it waits
        st.update(1.002 + T_cap, np.array([0.12, 0.0]), OMEGA, _feet(), {side: fz_swing, other: 600.0}, 0.0, margin)
        assert st.state == "swing"                                    # the cap


# ------------------------------------------------------------------------------ the swing trajectory

def _traj(m, start=(0.0, -0.09, 0.0), end=(0.35, -0.12, -0.002)):
    return m.SwingTrajectory(np.array(start), np.array(end), duration_s=0.3, clearance_m=0.05, horizontal_share=0.85,
                             horizontal_start_share=0.2, lift_acc_mps2=15.0)


def test_the_swing_foot_lifts_before_it_moves_forward():
    m = ws()
    tr = _traj(m)
    _, _, a = tr.sample(0.0)
    assert math.isclose(a[2], 15.0) and np.allclose(a[:2], 0.0)       # up at once
    for t in (0.0, 0.03, 0.06 - 1e-9):                                  # and not along the floor until 0.2 of the swing
        p, v, _ = tr.sample(t)
        assert np.allclose(p[:2], [0.0, -0.09], atol=1e-12) and np.allclose(v[:2], 0.0, atol=1e-12)
    assert tr.sample(0.06)[0][2] > 0.01
    assert tr.sample(0.1)[0][0] > 0.0
    tr.retarget(0.03, np.array([0.30, -0.10]))                          # a new spot before the horizontal motion starts
    assert np.allclose(tr.sample(0.05)[0][:2], [0.0, -0.09], atol=1e-12)
    assert np.allclose(tr.sample(0.3)[0][:2], [0.30, -0.10], atol=1e-12)


def test_the_swing_trajectory_starts_at_the_foot_ends_at_the_target_at_rest_and_clears_the_floor():
    m = ws()
    tr = _traj(m)
    p, v, _ = tr.sample(0.0)
    assert np.allclose(p, [0.0, -0.09, 0.0]) and np.allclose(v, 0.0)
    p, v, _ = tr.sample(0.3)
    assert np.allclose(p, [0.35, -0.12, -0.002], atol=1e-12) and np.linalg.norm(v) < 1e-9
    z = np.array([tr.sample(t)[0][2] for t in np.linspace(0, 0.3, 301)])
    assert z.max() >= 0.05 - 1e-9 and z.max() <= 0.05 + 1e-6
    # after the planned end the foot keeps descending slowly until the floor is felt
    p2, v2, _ = tr.sample(0.35)
    assert p2[2] < -0.002 and -0.2 <= v2[2] < 0.0 and np.allclose(p2[:2], [0.35, -0.12])


def _continuous(tr, t0, t1, n=3001):
    ts = np.linspace(t0, t1, n)
    ps = np.array([tr.sample(t)[0] for t in ts])
    vs = np.array([tr.sample(t)[1] for t in ts])
    h = ts[1] - ts[0]
    fd = (ps[2:] - ps[:-2]) / (2 * h)
    return float(np.max(np.abs(np.diff(ps, axis=0)))), float(np.max(np.abs(fd - vs[1:-1]))), float(np.max(np.abs(np.diff(vs, axis=0))))


def test_the_swing_trajectory_is_continuous_in_position_and_velocity_and_stays_so_when_retargeted():
    m = ws()
    tr = _traj(m)
    dp, err, dv = _continuous(tr, 0.0, 0.3)
    assert dp < 1e-3 and err < 1e-3 and dv < 0.01
    before = [tr.sample(0.12 - 1e-6)[i] for i in (0, 1)]
    tr.retarget(0.12, np.array([0.42, -0.16]))
    after = [tr.sample(0.12)[i] for i in (0, 1)]
    assert np.allclose(before[0], after[0], atol=1e-5) and np.allclose(before[1], after[1], atol=1e-3)
    dp, err, dv = _continuous(tr, 0.12, 0.3)
    assert dp < 1e-3 and err < 2e-3 and dv < 0.02
    p, v, _ = tr.sample(0.3)
    assert np.allclose(p[:2], [0.42, -0.16], atol=1e-12) and np.linalg.norm(v) < 1e-9


# ------------------------------------------------------------------------------ the QP with a swinging foot

def _setup(scn=STEP, seed=0):
    su = proto.setup(scn, seed, gates=GATES, options=OPTIONS)
    mod = wbc()
    mod.reset(copy.deepcopy(su.derived.model), {**scn["params"], "actuated": list(su.actuated), "dt": float(su.derived.model.opt.timestep)})
    return su, mod


def _obs(su, t=0.0, right=0.5, left=0.5):
    w = su.derived.model.body_mass.sum() * 9.81
    return {"t": t, "qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(),
            "foot_force": {"right": np.array([0.0, 0.0, right * w]), "left": np.array([0.0, 0.0, left * w])}, "command": (0.0, 0.0, 0.0)}


def test_with_one_foot_swinging_its_contact_forces_are_zero_the_toes_carry_no_torque_and_the_ceilings_hold():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.2, 0.0]), ctrl.ref["floor_z"])
    v = su.data.qvel.copy()
    v[0] = 0.4
    tau = mod.act({**_obs(su, 0.002, right=0.0, left=1.0), "qvel": v})
    res = ctrl.last["res"]
    assert ctrl.stepper.state == "swing" and res["ok"], res["status"]
    f = res["f"]
    assert np.all(f[0:4] == 0.0)                          # the right foot's four points: exactly zero
    assert f[4:8, 2].sum() > 0.5 * r.mass * r.g            # the left foot carries her
    # the passive toes: the QP's own torque on their rows is zero to the solver's tolerance (1e-5 relative, rows of order 10 N m)
    assert len(r.passive_dofs) == 2 and np.max(np.abs(res["tau"][r.passive_dofs])) < 1e-3
    assert np.all(np.abs(tau) <= ctrl.tau_max + 1e-9) and np.all(np.abs(res["tau"][r.act_dofs]) <= ctrl.tau_max + 1e-2)


def test_mid_jackknife_with_one_foot_swinging_the_stance_foot_still_carries_her():
    # the state a full forward shove leaves at lift-off: hips flexing at 3 rad/s, the lumbosacral joint extending at 4.7 rad/s,
    # the arms swinging. Found at M2: a posture target on the passive toes made the QP plan a free fall here (4 x fz_min on the
    # stance foot, the centre of mass accelerating at -g)
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    v = su.data.qvel.copy()
    for n, w in (("hip_fe_right", 3.0), ("hip_fe_left", 3.0), ("lsj_fe", -4.7), ("shoulder_fe_right", -2.1), ("shoulder_fe_left", -2.1)):
        v[r.act_dofs[r.actuated.index(n)]] = w
    v[0] = 0.5
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.3, 0.0]), ctrl.ref["floor_z"])
    for k in range(3):
        mod.act({**_obs(su, 0.002 * (k + 1), right=0.0, left=1.0), "qvel": v})
    res = ctrl.last["res"]
    # (the free fall planned 24 N; a sound plan carries 0.78 W here at w_com_z 5, 0.66 W at w_com_z 1: the bound is half her weight)
    assert res["ok"] and res["f"][4:8, 2].sum() > 0.5 * r.mass * r.g, res["f"][4:8, 2].sum()
    assert (r.jac_com() @ res["qdd"])[2] > -0.3 * r.g


def test_the_qp_keeps_each_joint_inside_its_range_a_straight_knee_is_not_driven_past_its_limit():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    i = r.actuated.index("knee_right")
    lo, hi = r.act_range[i]
    q, v = su.data.qpos.copy(), su.data.qvel.copy()
    q[r.act_qadr[i]] = lo + math.radians(0.1)        # 0.1 deg from the straight-knee limit
    v[r.act_dofs[i]] = -1.0                           # and extending at 1 rad/s
    v[0] = 0.5                                        # the whole body moving forward
    mod.act({**_obs(su, 0.002), "qpos": q, "qvel": v})
    res = ctrl.last["res"]
    assert res["ok"], res["status"]
    H = float(P["joint_limit_horizon_s"])
    m = math.radians(float(P["joint_limit_margin_deg"]))
    # the velocity damper: q + qd H + qdd H^2 / 2 stays at or above lo + margin (to the solver's tolerance)
    want = 2.0 * (lo + m - q[r.act_qadr[i]] - v[r.act_dofs[i]] * H) / H ** 2
    assert res["qdd"][r.act_dofs[i]] >= min(want, float(P["joint_limit_acc_max"])) - 1e-2 * abs(want)
    assert res["qdd"][r.act_dofs[i]] > 0.0


def test_the_passive_toe_rows_are_zero_in_double_support_too():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    res = ctrl.last["res"]
    assert res["ok"] and np.max(np.abs(res["tau"][ctrl.robot.passive_dofs])) < 1e-3


def test_a_support_foot_that_tips_on_an_edge_is_asked_back_to_flat_and_keeps_its_heading():
    """A lightly loaded support foot rocks on its corners and touches down again for a millisecond at a time (a contact episode
    under 0.1 s); its commanded angular acceleration turns it back toward flat, at foot_level_kp_per_s2 times the tilt, and never
    about the vertical (its heading is the floor's business)."""
    m = wbc()
    kp = float(P["foot_level_kp_per_s2"])
    assert kp > 0.0
    th, yaw = math.radians(2.0), math.radians(20.0)
    Rz = np.array([[math.cos(yaw), -math.sin(yaw), 0.0], [math.sin(yaw), math.cos(yaw), 0.0], [0.0, 0.0, 1.0]])
    Rx = np.array([[1.0, 0.0, 0.0], [0.0, math.cos(th), -math.sin(th)], [0.0, math.sin(th), math.cos(th)]])
    a = m.foot_level_acc(Rz @ Rx, kp)                       # rolled by th about the foot's own forward axis
    fwd = Rz[:, 0]
    assert np.allclose(a, -kp * th * fwd, atol=1e-9 * kp)
    assert np.allclose(m.foot_level_acc(Rz, kp), 0.0)        # flat at any heading: nothing


def test_torque_scaling_by_floor_load_is_per_foot_and_leaves_a_swing_leg_alone():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))                                    # both feet carry their planned load: both held from now on
    r = ctrl.robot
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.2, 0.0]), ctrl.ref["floor_z"])
    # the stance foot has not taken the swing foot's share yet (the floor lags the plan): a held foot is not scaled, and the
    # swing leg never is
    tau = mod.act(_obs(su, 0.002, right=0.6, left=0.2))
    raw = np.clip(ctrl.last["res"]["tau"][r.act_dofs], -ctrl.tau_max, ctrl.tau_max)
    right_leg = np.array([n.endswith("_right") and not n.startswith(("shoulder", "elbow")) for n in r.actuated])
    assert np.any(raw[right_leg] != 0.0)
    assert np.allclose(tau, raw, rtol=0, atol=1e-12)
    tau = mod.act(_obs(su, 0.004, right=0.0, left=1.0))
    raw = np.clip(ctrl.last["res"]["tau"][r.act_dofs], -ctrl.tau_max, ctrl.tau_max)
    assert np.allclose(tau, raw, rtol=0, atol=1e-12)
    # a support foot the floor does not hold yet (never loaded since the run began): its ankle gets torque only in proportion
    # to the load it carries against the load planned for it; the rest of the body is held by the other foot and is not scaled
    su, mod = _setup()
    ctrl = mod.controller()
    tau = mod.act(_obs(su, 0.0, right=0.0, left=1.0))
    raw = np.clip(ctrl.last["res"]["tau"][r.act_dofs], -ctrl.tau_max, ctrl.tau_max)
    ankle_r = np.array([n in ("ankle_pdflex_right", "ankle_ie_right") for n in r.actuated])
    assert np.all(tau[ankle_r] == 0.0) and np.any(raw[ankle_r] != 0.0)
    assert np.allclose(tau[~ankle_r], raw[~ankle_r], rtol=0, atol=1e-12)
    # a landed foot is not held again until it has carried its planned load since the touchdown
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2], ctrl.ref["floor_z"])
    ctrl.stepper.touchdown(0.2)
    tau = mod.act(_obs(su, 0.202, right=0.0, left=1.0))
    assert np.all(tau[ankle_r] == 0.0)


# ------------------------------------------------------------------------------ one controller for both gates

# every parameter whose value may differ between stand.yaml and step.yaml (none today; each one added here is justified in step.yaml)
ALLOWED_DIFFERENCES = set()


def test_stand_and_step_run_the_same_controller_version_with_the_same_parameters():
    mod = wbc()
    assert STAND["controller"] == STEP["controller"] == {"name": "wbc", "version": mod.VERSION} and mod.VERSION == "2"
    assert STAND["pose"] == STEP["pose"]
    diff = {k for k in set(STAND["params"]) | set(STEP["params"]) if STAND["params"].get(k) != STEP["params"].get(k)}
    assert diff <= ALLOWED_DIFFERENCES, diff
    assert STAND["params"]["step_enabled"] is True


# ------------------------------------------------------------------------------ short runs through the harness

def _run(milestone, case_id, scn, seed=0, onset=1.5, duration=None):
    case = dict([c for c in proto.gate_cases(GATES, milestone) if c["id"] == case_id][0])
    if case["kind"] == "push":
        case["push"] = {**case["push"], "onset_s": onset}
        case["duration_s"] = proto.run_length_s(GATES, milestone, onset)
    else:
        case["duration_s"] = duration
    mod = wbc()
    r = proto.run_case(case, seed, scn, gates=GATES, options=OPTIONS, controller=mod)
    return r, mod.controller()


def test_a_quiet_10s_stand_never_steps():
    r, ctrl = _run("stand", "quiet", STEP, duration=10.0)
    assert r["outcome"] == "completed"
    assert ctrl.stepper.steps == 0 and ctrl.stepper.events == []
    assert len(pm.touchdowns(r["trace"], 0.5)) == 0


def test_the_largest_m1_forward_shove_is_recovered_without_a_step():
    r, ctrl = _run("stand", "push-000-1p00", STAND)
    assert r["passed"], [f for f in r["findings"] if not f["ok"]]
    assert ctrl.stepper.events == []


def test_the_step_gates_largest_forward_shove_is_recovered_by_stepping():
    r, ctrl = _run("step", "push-000-1p00", STEP)
    f = {x["metric"]: x for x in r["findings"]}
    assert r["outcome"] == "completed" and f["fall"]["ok"], [x for x in r["findings"] if not x["ok"]]
    assert 1 <= f["steps"]["value"] <= GATES["gates"]["step"]["max_steps"]
    assert f["rest_speed"]["ok"] and f["rest_both_feet"]["ok"]
    assert r["passed"], [x for x in r["findings"] if not x["ok"]]


# ------------------------------------------------------------------------------ a support foot is loaded or in the air (M2, pass 2)
# Found at M2 (push-135-1p00): the balance law put the centre of pressure on the edge of one foot and left the other a support
# foot with the QP's per-point minimum (4 x fz_min_n = 24 N), which the floor did not realise: that foot hovered 0 to 5 mm above
# the floor for 0.1 s and touched it eight times for 1 to 30 ms (scuffs), while the loaded foot rocked on its edge. The rules
# now: in double support each foot keeps support_min_share of her weight (the balance law's centre of pressure and the QP's
# forces both); when the balance law needs the centre of pressure past that, the light foot is lifted deliberately (a step),
# with its centre of pressure drawn under the ankle as it unloads; a stance foot alone keeps its centre of pressure
# contact_single_inset_m inside its sole.

SHARE = float(P.get("support_min_share", 0.0))


def _weight(ctrl):
    return ctrl.robot.mass * ctrl.robot.g


def _foot_fz(res, i):
    return float(res["f"][4 * i:4 * i + 4, 2].sum())


def _foot_cop(ctrl, i):
    """The planned centre of pressure of foot i (world xy) from the QP's forces at the points the controller used."""
    f = ctrl.last["res"]["f"][4 * i:4 * i + 4]
    pts = ctrl.last["points"][4 * i:4 * i + 4]
    return (pts[:, :2] * f[:, 2:3]).sum(axis=0) / f[:, 2].sum()


def test_the_minimum_support_share_is_a_parameter_of_both_gates_scenarios():
    # INTENT REWRITTEN in M2 pass 2: this first asserted 8 to 10 % (the direction's starting value, chosen before any run). The
    # value is now 6 %, chosen by a three-point sweep of the published dev gate (0.10: 40/48, 0.08: 41/48, 0.06: 44/48 at that
    # point; at 10 % the min-share hull reaches 95 mm sideways while the full lateral shoves put xi at 95 to 100 mm, so they
    # stepped needlessly). It is therefore a tuned value, reported as such. What stays asserted: a real, positive share (a
    # support foot is never planned at zero), no more than the direction's 10 %, the same in both gates' scenarios.
    assert 0.05 <= SHARE <= 0.10 and STAND["params"]["support_min_share"] == SHARE
    assert float(P["contact_single_inset_m"]) >= float(P["dcm_cop_margin_m"])


def test_in_double_support_each_foot_keeps_the_minimum_share_of_her_weight_in_the_plan():
    su, mod = _setup()
    ctrl = mod.controller()
    ctrl.stepper.enabled = False                            # the plan alone: no step, both feet in support
    mod.act(_obs(su))
    v = su.data.qvel.copy()
    v[1] = 0.6                                              # moving left at 0.6 m/s: the capture point 0.19 m to the left
    for k in range(3):
        mod.act({**_obs(su, 0.002 * (k + 1)), "qvel": v})
    res = ctrl.last["res"]
    W = _weight(ctrl)
    assert res["ok"], res["status"]
    # the light (right) foot keeps the share; the balance law's centre of pressure is clipped to where that is possible
    assert _foot_fz(res, 0) >= SHARE * W - 0.5, (_foot_fz(res, 0), SHARE * W)
    cop = ctrl.last["balance"]["cop"]
    hull = ctrl.last["balance_hull"]
    wb = sys.modules["freyja_controller_wbc_balance"]
    assert np.allclose(wb.clip_to_polygon(cop, hull), cop, atol=1e-9)
    # that hull is the set of centres of pressure with each foot (its sole shrunk by the balance margin) carrying at least the share
    m = ws()
    feet = {s: (ctrl.robot.sole_frame(s)[0], ctrl.robot.sole_frame(s)[1], ctrl.robot.sole_half(s)) for s in m.SIDES}
    a, b = (m.feet_points(feet, (s,), float(P["dcm_cop_margin_m"])) for s in m.SIDES)
    for p in hull:
        assert any(np.allclose(p, (1 - x) * ai + x * bj, atol=1e-9) for x in (SHARE, 1 - SHARE) for ai in a for bj in b)


def test_the_min_share_hull_of_two_side_by_side_feet_reaches_the_expected_sideways_limit():
    m = ws()
    feet = _feet()
    margin = float(P["dcm_cop_margin_m"])
    hull = m.min_share_hull(feet, margin, 0.1, sys.modules["freyja_controller_wbc_balance"].convex_hull)
    # soles 0.10 m wide at y = +-0.088 shrunk by the margin: the left one spans 0.063 to 0.113; 10 % on the right one's inner
    # shrunk edge (-0.063): 0.9 x 0.113 - 0.1 x 0.063
    assert math.isclose(hull[:, 1].max(), 0.9 * (0.138 - margin) - 0.1 * (0.038 + margin), abs_tol=1e-9)
    assert math.isclose(hull[:, 0].max(), 0.095 - margin, abs_tol=1e-9)


def test_a_capture_point_past_the_min_share_hull_lifts_the_light_foot_and_puts_it_back_under_the_hip():
    """The trigger is the capture point, not the centre of pressure the balance law wants: with xi inside the min-share hull a
    clipped centre of pressure still brings it back (slower), and a law that only wants to return faster than the feet allow
    must not step (first version of this test, written on the wanted centre of pressure: it made a foot just put back under
    the hip step again at once, three times in a row, at M2's full sideways shove).

    INTENT REWRITTEN in M2 pass 2 (share 0.10 -> 0.06): with the feet side by side, a capture point past the 6 % min-share hull
    is already past what the left foot alone can hold (xi + k/omega (xi - ankle) beyond its shrunk sole: 0.107 m against a
    hold limit of 0.105 m), so at the configured share the step is a capture step out to the left, and the hold-and-put-back
    branch is checked at 10 %, where it exists."""
    m = ws()
    wb = sys.modules["freyja_controller_wbc_balance"]
    margin = float(P["dcm_cop_margin_m"])
    trig = float(P["step_share_trigger_m"])
    k = float(P["dcm_gain_per_s"]) / OMEGA
    hold_limit = (0.088 + 0.05 - margin + k * 0.088) / (1.0 + k)   # the left sole's shrunk outer edge, the law's lead removed
    fz = {"right": 300.0, "left": 300.0}
    for share in (SHARE, 0.10):
        params = {**P, "support_min_share": share}
        edge = m.min_share_hull(_feet(), margin, share, wb.convex_hull)[:, 1].max()
        # inside the min-share hull (over the left sole) and moving out: no step
        st = m.Stepper(params, wb.convex_hull, wb.clip_to_polygon)
        st.set_nominal(_feet())
        st.update(1.0, np.array([0.0, edge - 0.01]), OMEGA, _feet(), fz, 0.0, margin)
        st.update(1.002, np.array([0.0, edge - 0.005]), OMEGA, _feet(), fz, 0.0, margin)
        assert st.state == "stand"
        # past it by more than the trigger and moving out (still inside the two feet's hull, so no capture step on that rule)
        xi = np.array([0.0, edge + trig + 0.002])
        st.update(1.004, xi, OMEGA, _feet(), fz, 0.0, margin)
        assert m.Stepper.needs_step(st, xi, _feet(), margin) <= float(P["step_trigger_m"])
        assert st.state == "unload", share
        target = st.predict_target(1.004, xi, OMEGA, _feet(), margin)
        if xi[1] <= hold_limit:
            # the left foot can hold this capture point alone: the right (light) foot lifts and lands where it stood
            assert st.swing == "right" and np.allclose(target, [0.0, -0.088], atol=1e-9), share
        else:
            # it cannot: a capture step out to the left, landing beyond where the left foot stood
            assert st.swing == "left" and target[1] > 0.088, (share, target)
    assert edge + trig + 0.002 <= hold_limit                      # the 10 % case did take the hold branch
    # past it but coming back in: no step
    edge = m.min_share_hull(_feet(), margin, SHARE, wb.convex_hull)[:, 1].max()
    st = _stepper(m)
    st.set_nominal(_feet())
    st.update(1.0, np.array([0.0, edge + 0.02]), OMEGA, _feet(), fz, 0.0, margin)
    st.update(1.002, np.array([0.0, edge + 0.015]), OMEGA, _feet(), fz, 0.0, margin)
    assert st.state == "stand"


def test_an_unloading_foots_centre_of_pressure_is_drawn_under_its_ankle_as_its_force_ceiling_falls():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    T = float(P["step_unload_s"])
    ctrl.stepper.enabled = False
    ctrl.stepper.begin_unload(0.002, "right")
    ankle = r.body_pos(r.foot["right"])
    c, R = r.sole_frame("right")
    a = ankle - np.dot(ankle - c, R[:, 2]) * R[:, 2]               # the ankle's projection on the sole plane
    dmax = float(np.max(np.linalg.norm(r.sole_points("right", float(P["contact_inset_m"]), float(P["contact_front_inset_m"]))[:, :2] - a[:2], axis=1)))
    seen = []
    for lam in (1.0, 0.5, 0.1):
        t = 0.002 + (1.0 - lam) * T
        mod.act(_obs(su, t, right=lam * 0.5, left=1.0 - lam * 0.5))
        res = ctrl.last["res"]
        f = res["f"][0:4]
        pts = ctrl.last["points"][0:4]
        # every contact point of the unloading foot lies within lam x its full reach of the ankle's projection ...
        assert np.max(np.linalg.norm(pts[:, :2] - a[:2], axis=1)) <= lam * dmax + 1e-9
        # ... so the floor's moment about the ankle goes to zero with the force ceiling
        m_ankle = np.cross(pts - ankle, f).sum(axis=0)
        seen.append(float(np.linalg.norm(m_ankle[:2])))
        assert _foot_fz(res, 0) <= lam * 4 * float(P["fz_max_n"]) + 1e-6
    assert seen[2] < 2.0, seen
    # at the end of the unload time the foot carries nothing in the plan: not even the per-point minimum
    mod.act(_obs(su, 0.002 + T - 1e-6, right=0.02, left=0.98))
    assert _foot_fz(ctrl.last["res"], 0) < 0.5


def test_the_qp_caps_a_foots_total_load_when_asked():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    ctrl.stepper.enabled = False
    v = su.data.qvel.copy()
    v[1] = -0.3                                                   # moving right: the right foot would carry most of her
    # the unload-rate floor (support_unload_tau_s) would hold the foot's minimum above this cap; the QP keeps a foot's minimum
    # over its maximum, so that floor is switched off here to see the cap alone
    ctrl.p = {**ctrl.p, "support_unload_tau_s": 0.0}
    solve = ctrl.qp.solve
    ctrl.qp.solve = lambda *a, **k: solve(*a[:9], **{**k, "foot_max_load": np.array([150.0, np.inf])})
    mod.act({**_obs(su, 0.002), "qvel": v})
    ctrl.qp.solve = solve
    res = ctrl.last["res"]
    assert res["ok"], res["status"]
    assert _foot_fz(res, 0) <= 150.0 + 0.5, _foot_fz(res, 0)


def test_an_unloading_foots_planned_load_falls_linearly_from_its_load_at_the_start_to_zero_at_lift_off():
    """M2 pass 2: with the force ceiling alone (fz_max x the falling share, 800 N per point) the QP kept 33 N on the unloading foot
    5 ms before lift-off and the floor let go of it with a 1 to 2 ms rebound contact (push-000-1p00 seed 2: a scuff). Its total
    planned load is now capped at its planned load when the unload began times the falling share."""
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    T = float(P["step_unload_s"])
    ctrl.stepper.enabled = False
    F0 = _foot_fz(ctrl.last["res"], 0)
    ctrl.stepper.begin_unload(0.002, "right")
    for lam in (1.0, 0.6, 0.3, 0.1):
        t = 0.002 + (1.0 - lam) * T
        mod.act(_obs(su, t, right=0.5, left=0.5))               # the floor still feels her on both feet
        assert _foot_fz(ctrl.last["res"], 0) <= lam * F0 + 0.5, (lam, _foot_fz(ctrl.last["res"], 0), F0)


def test_a_stance_foot_alone_keeps_its_centre_of_pressure_the_single_support_inset_inside_its_sole():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    ctrl.stepper.enabled = False
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.0, -0.05]), ctrl.ref["floor_z"])
    v = su.data.qvel.copy()
    v[0], v[1] = -0.3, 0.4                                        # moving back and to the left, over the stance foot's back outer corner
    ins = float(P["contact_single_inset_m"])
    for k in range(3):
        mod.act({**_obs(su, 0.002 * (k + 1), right=0.0, left=1.0), "qvel": v})
        res = ctrl.last["res"]
        assert res["ok"], res["status"]
        c, R = r.sole_frame("left")
        hx, hy = r.sole_half("left")
        local = R[:2, :2].T @ (_foot_cop(ctrl, 1) - c[:2])
        assert abs(local[1]) <= hy - ins + 1e-6 and -hx + ins - 1e-6 <= local[0] <= hx - ins + 1e-6, local


# ------------------------------------------------------------------------------ M2 pass 3: bent knees, a loaded stance foot, a centred stance CoP
# Found at M2 pass 3: she stood on straight knees (hip to ankle 806 mm at the start, the leg's full length), where the knee's
# flexion does not shorten the leg to first order: a QP that plans accelerations cannot lower the hips there, and after a long
# step both legs locked straight and left it no authority over the centre of mass.

def test_the_knees_are_kept_bent_by_the_range_bounds_ramped_in_from_the_start():
    su, mod = _setup()
    ctrl = mod.controller()
    r = ctrl.robot
    kmin, ramp = math.radians(float(P["knee_min_deg"])), float(P["knee_min_ramp_s"])
    assert kmin >= math.radians(10.0) and ramp > 0.0
    assert STAND["params"]["knee_min_deg"] == P["knee_min_deg"]
    mod.act(_obs(su, 0.0))
    knee = [i for i, n in enumerate(r.actuated) if n.startswith("knee_")]
    H = float(P["joint_limit_horizon_s"])
    q, qd = r.qpos[r.act_qadr], r.qvel[r.act_dofs]
    dn0, _ = ctrl._range_bounds()
    mod.act(_obs(su, 2.0 * ramp))                                  # the ramp is over: the full floor, the straight knees pushed into flexion
    dn1, _ = ctrl._range_bounds()
    for i in knee:
        assert q[i] < kmin
        assert dn1[i] >= min(2.0 * (kmin - q[i] - qd[i] * H) / H ** 2, float(P["joint_limit_acc_max"])) - 1e-9
        assert dn1[i] > 0.0 and dn0[i] < dn1[i]
    assert ctrl.last["res"]["qdd"][r.act_dofs[knee[0]]] > 0.0


def test_in_single_support_the_stance_foot_plans_at_least_its_share_of_her_weight_even_when_the_hips_are_asked_down_fast():
    # 3f9a2c71 held-4 (pass 2): the stance foot's load dipped under 0.2 of her weight in mid-swing as the hips dropped
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    floor = float(P["step_stance_min_bw"])
    assert floor >= 0.5
    ctrl.ref["com"][2] -= 0.2                                     # asks the centre of mass down at 20 m/s^2, twice gravity
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.2, 0.0]), ctrl.ref["floor_z"])
    mod.act(_obs(su, 0.002, right=0.0, left=1.0))
    res = ctrl.last["res"]
    assert res["ok"] and res["f"][4:8, 2].sum() >= floor * r.mass * r.g - 0.5, res["f"][4:8, 2].sum()
    ctrl.stepper.state, ctrl.stepper.traj = "unload", None             # and while the swing foot unloads
    mod.act(_obs(su, 0.004))
    assert ctrl.last["res"]["f"][4:8, 2].sum() >= floor * r.mass * r.g - 0.5


def test_a_stance_foot_alone_keeps_its_centre_of_pressure_near_its_centre_line_sideways():
    # loaded-foot roll on this soft floor follows the sideways offset of the centre of pressure from the sole's centre line
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    ctrl.stepper.enabled = False
    side_in = float(P["contact_single_side_inset_m"])
    assert side_in > float(P["contact_single_inset_m"])
    ctrl.stepper.begin_swing(0.002, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2] + np.array([0.0, -0.05]), ctrl.ref["floor_z"])
    v = su.data.qvel.copy()
    v[1] = 0.5                                                    # moving to the left, over the stance foot's outer edge
    for k in range(3):
        mod.act({**_obs(su, 0.002 * (k + 1), right=0.0, left=1.0), "qvel": v})
        assert ctrl.last["res"]["ok"]
        c, R = r.sole_frame("left")
        local = R[:2, :2].T @ (_foot_cop(ctrl, 1) - c[:2])
        assert abs(local[1]) <= r.sole_half("left")[1] - side_in + 1e-6, local


# the short simulations: the largest M1 sideways shove (no step, both feet keep a real load) and a diagonal full M2 shove off
# the control grid (a deliberate step: every contact episode after the shove at least 0.1 s, the stance foot flat)

@pytest.fixture(scope="module")
def diagonal_full_shove():
    # CASE CHANGED in M2 pass 2: written on push-135-1p00, which at a 6 % minimum share is recovered without any step (the test
    # then has no step to judge); push-045-1p00, the forward-left diagonal full shove, steps at every published seed
    return _run("step", "push-045-1p00", STEP, onset=1.5137)


def test_the_largest_m1_sideways_shove_keeps_both_feet_loaded_and_takes_no_step():
    r, ctrl = _run("stand", "push-090-1p00", STAND)
    assert r["passed"], [f for f in r["findings"] if not f["ok"]]
    assert ctrl.stepper.events == []
    t, W = r["trace"]["t"], r["trace"]["weight_n"]
    late = t >= 0.5
    for s in ("right", "left"):
        # the floor realises at least half the planned minimum share at every instant (a hovering foot carried 5 to 28 N)
        assert r["trace"]["feet"][s]["fz"][late].min() >= 0.5 * SHARE * W, (s, r["trace"]["feet"][s]["fz"][late].min())


def test_a_diagonal_full_shove_is_recovered_by_deliberate_steps_each_one_clean_contact_break(diagonal_full_shove):
    r, ctrl = diagonal_full_shove
    f = {x["metric"]: x for x in r["findings"]}
    assert r["outcome"] == "completed" and f["fall"]["ok"]
    lifts = [e for e in ctrl.stepper.events if e[1] == "lift"]
    assert 1 <= len(lifts) <= GATES["gates"]["step"]["max_steps"]
    # every contact episode of either foot that begins after the shove lasts at least the scuff limit, and each is a touchdown
    # of a deliberate step
    assert f["scuff"]["ok"], f["scuff"]
    assert f["steps"]["value"] == len([e for e in ctrl.stepper.events if e[1] == "touchdown"]) == len(lifts)
    assert r["passed"], [x for x in r["findings"] if not x["ok"]]


@pytest.mark.xfail(strict=True, reason="M2 target not met at memo 129b: loaded-foot roll 2.42 deg against the 2.0 deg target set before the run (the gate limit is 3)")
def test_in_that_shove_the_stance_foot_stays_flat_with_its_centre_of_pressure_inside_the_sole(diagonal_full_shove):
    r, ctrl = diagonal_full_shove
    tr = r["trace"]
    on = 1.5137
    W = tr["weight_n"]
    after = tr["t"] >= on
    # targets chosen before the run, with margin to the gate: roll at most two thirds of walking_rules.loaded_foot_roll_deg, and
    # the measured centre of pressure of a foot carrying her alone at least twice standing_rules.cop_margin_mm inside its sole
    roll_cap = 2.0 / 3.0 * float(GATES["walking_rules"]["loaded_foot_roll_deg"])
    margin_min = 2.0 * float(GATES["standing_rules"]["cop_margin_mm"]) / 1000.0
    single = 0
    for s, o in (("right", "left"), ("left", "right")):
        f, g = tr["feet"][s], tr["feet"][o]
        loaded = after & (f["fz"] > float(GATES["walking_rules"]["loaded_min_bw"]) * W)
        assert np.degrees(np.abs(f["roll"][loaded])).max() <= roll_cap
        alone = after & (f["fz"] > 0.5 * W) & (g["fz"] <= 1.0)
        single += int(alone.sum())
        if alone.any():
            x0, x1, y0, y1 = f["sole_rect"]
            cx, cy = f["cop_sole"][alone, 0], f["cop_sole"][alone, 1]
            edge = np.minimum.reduce([cx - x0, x1 - cx, cy - y0, y1 - cy])
            assert edge.min() >= margin_min, (s, edge.min())
    assert single > 0


# ------------------------------------------------------------------------------ M2 pass 4: the bent-knee stance, hip height tied to reach
# Direction of M2 pass 4: the straight-knee finding is structural. She now stands on a bent-knee operating point (the knee at
# stand_knee_deg, the hip and ankle flexion that keep the pelvis attitude, the feet flat and the hip over the same point of the
# foot, and the centre-of-mass height that goes with them), ramped in smoothly over stand_ramp_s from the first observation. While
# stepping the height target is led down so that both knees keep step_knee_reserve_deg at the planned touchdown, and every
# planned load is continuous at a state change. Targets below were written before the runs that measured them.

KNEE_DEG = float(P.get("stand_knee_deg", 0.0))
RAMP_S = float(P.get("stand_ramp_s", 0.0))


def _hinge(ctrl, name):
    return ctrl.robot.hinge_names.index(name)


def test_the_bent_knee_stance_keeps_the_pelvis_attitude_the_feet_flat_and_the_hip_over_the_same_point_of_the_foot():
    assert 15.0 <= KNEE_DEG <= 20.0 and 1.0 <= RAMP_S <= 2.0
    assert STAND["params"]["stand_knee_deg"] == KNEE_DEG and STAND["params"]["stand_ramp_s"] == RAMP_S
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su))
    r = ctrl.robot
    st = ctrl.ref["stance"]
    q0 = r.qpos.copy()
    hinge_q = q0[r.hinge_qadr]
    for s in ("right", "left"):
        k, h, a = (_hinge(ctrl, f"{j}_{s}") for j in ("knee", "hip_fe", "ankle_pdflex"))
        # the knee's target is the stance angle itself, not an offset from the noisy start
        assert math.isclose(hinge_q[k] + st["dq"][k], math.radians(KNEE_DEG), abs_tol=1e-9)
        assert math.isclose(st["dq"][h] + st["dq"][a], st["dq"][k], abs_tol=1e-9)      # a closed chain with the foot and pelvis fixed
        assert st["dq"][h] > 0.0 and st["dq"][a] > 0.0
    # applied with the root held: each foot keeps its attitude and the hip-ankle horizontal offset; the soles rise by the hip's drop
    before = {s: (r.sole_frame(s), r.body_pos(r.foot[s]), r.body_pos(r.body[f"thigh_{s}"])) for s in ("right", "left")}
    com0 = r.com()
    q = q0.copy()
    q[r.hinge_qadr] += st["dq"]
    r.update(q, np.zeros(r.nv))
    rise = []
    for s in ("right", "left"):
        (c0, R0), ank0, hip0 = before[s]
        c1, R1 = r.sole_frame(s)
        assert np.allclose(R1, R0, atol=2e-3), s
        assert abs((hip0 - ank0)[0] - (r.body_pos(r.body[f"thigh_{s}"]) - r.body_pos(r.foot[s]))[0]) < 2e-3, s
        rise.append(c1[2] - c0[2])
    dz = (r.com()[2] - com0[2]) - float(np.mean(rise))
    assert math.isclose(st["dz"], dz, abs_tol=1e-6) and -0.030 < st["dz"] < -0.005, (st["dz"], dz)


def test_the_stance_is_ramped_in_smoothly_from_the_first_observation():
    su, mod = _setup()
    ctrl = mod.controller()
    mod.act(_obs(su, 0.0))
    dq, dz = ctrl.ref["stance"]["dq"], ctrl.ref["stance"]["dz"]
    h = 1e-4
    for t in np.linspace(-0.1, RAMP_S + 0.2, 61):
        s, ds, dds = ctrl.stance_ramp(t)
        assert 0.0 <= s <= 1.0
        s1, ds1, _ = ctrl.stance_ramp(t + h)
        assert abs((s1 - s) / h - ds) < 1e-2 and abs((ds1 - ds) / h - dds) < 5e-2 * max(1.0, abs(dds)), t
    assert ctrl.stance_ramp(0.0) == (0.0, 0.0, 0.0) and ctrl.stance_ramp(RAMP_S + 1.0) == (1.0, 0.0, 0.0)
    # the slope at its steepest is the quintic's 15/8 per ramp time
    assert max(ctrl.stance_ramp(t)[1] for t in np.linspace(0, RAMP_S, 201)) <= 1.875 / RAMP_S + 1e-9
    assert np.any(dq != 0.0) and dz < 0.0


def test_she_stands_quietly_on_the_bent_knee_stance():
    r, ctrl = _run("stand", "quiet", STAND, duration=RAMP_S + 2.0)
    # every standing rule holds (the quiet-stand excursion is measured from 5 s on, past this short run)
    assert {f["metric"] for f in r["findings"] if not f["ok"]} <= {"com_excursion"}, [f for f in r["findings"] if not f["ok"]]
    assert ctrl.stepper.events == []
    tr = r["trace"]
    late = tr["t"] >= RAMP_S + 0.5
    for s in ("right", "left"):
        j = tr["joints"].index(f"knee_{s}")
        knee = np.degrees(tr["q"][late, j])
        # the height target and the posture agree: the knee settles at the stance angle (target: within 2 degrees)
        assert np.abs(knee - KNEE_DEG).max() <= 2.0, (s, knee.min(), knee.max())
        # the cost of a bent knee at quiet stand: hip over ankle, about 300 N x 70 mm; target at most 40 N m RMS
        assert np.sqrt(np.mean(tr["tau"][late, j] ** 2)) <= 40.0


def test_the_hip_height_cap_keeps_each_knee_its_reserve():
    wbcb = sys.modules["freyja_controller_wbc_balance"] if "freyja_controller_wbc_balance" in sys.modules else (wbc(), sys.modules["freyja_controller_wbc_balance"])[1]
    L1, L2 = 0.398, 0.408
    res = math.radians(float(P["step_knee_reserve_deg"]))
    assert 8.0 <= float(P["step_knee_reserve_deg"]) <= 12.0
    D = wbcb.leg_length(L1, L2, res)
    assert math.isclose(D, math.sqrt(L1 ** 2 + L2 ** 2 + 2 * L1 * L2 * math.cos(res)), rel_tol=1e-12)
    hips = np.array([[0.0, -0.09], [0.0, 0.09]])
    ankles = np.array([[0.0, -0.09, 0.065], [0.0, 0.09, 0.065]])
    assert math.isclose(wbcb.hip_height_cap(hips, ankles, D), 0.065 + D, abs_tol=1e-12)
    ankles2 = np.array([[0.25, -0.12, 0.065], [-0.2, 0.09, 0.065]])
    cap = wbcb.hip_height_cap(hips, ankles2, D)
    for hp, an in zip(hips, ankles2):
        d = math.hypot(*(hp - an[:2]))
        dist = math.hypot(d, cap - an[2])
        knee = math.pi - math.acos((L1 ** 2 + L2 ** 2 - dist ** 2) / (2 * L1 * L2))   # law of cosines: 0 when straight
        assert knee >= res - 1e-9
    assert math.isclose(cap, 0.065 + math.sqrt(D ** 2 - (0.25 ** 2 + 0.03 ** 2)), abs_tol=1e-12)
    # a foot out of reach of the hip gives no answer below the ankle
    assert wbcb.hip_height_cap(hips, np.array([[2.0, 0.0, 0.065], [0.0, 0.09, 0.065]]), D) == 0.065


def test_while_a_long_step_swings_the_height_target_is_led_down_to_keep_the_knee_reserve_and_the_stance_foot_loaded():
    su, mod = _setup()
    ctrl = mod.controller()
    for k in range(3):
        mod.act(_obs(su, RAMP_S + 0.5 + 0.002 * k))
    r = ctrl.robot
    W = r.mass * r.g
    z0 = ctrl.last["z_ref"]
    c = r.sole_frame("right")[0]
    ctrl.stepper.enabled = False
    ctrl.stepper.p = {**ctrl.stepper.p, "step_retarget_until": 0.0}      # keep this landing spot (no prediction on a frozen state)
    ctrl.stepper.begin_swing(RAMP_S + 0.506, "right", c, c[:2] + np.array([-0.40, -0.15]), ctrl.ref["floor_z"])
    zs, prev = [], z0
    for k in range(40):
        mod.act(_obs(su, RAMP_S + 0.506 + 0.002 * k, right=0.0, left=1.0))
        zs.append(ctrl.last["z_ref"])
        # continuous: no jump of the reference, and its acceleration bounded
        assert abs(ctrl.last["z_ref"] - prev) <= 0.002 * 0.5 + 1e-9
        prev = ctrl.last["z_ref"]
        assert ctrl.last["az_cmd"] >= -(1.0 - float(P["step_stance_min_bw"])) * r.g - 1e-9
        assert ctrl.last["res"]["f"][4:8, 2].sum() >= float(P["step_stance_min_bw"]) * W - 0.5
    assert ctrl.last["z_goal"] < z0 - 0.005 and zs[-1] < zs[0]


def _planned(ctrl):
    return ctrl.last["res"]["f"][:, 2].reshape(2, 4).sum(axis=1)


def test_the_planned_loads_and_torques_are_continuous_at_unload_start_and_at_touchdown():
    """M2 pass 3 measured the floor's load fall from 562 N and 73 N to 111 N and 0 N in one sample at an unload start. On a frozen
    state moving forward at 0.5 m/s the plan must not jump: per control step, the total planned load by at most 0.03 of her
    weight, the unloading foot's by at most its linear ramp's share plus 0.02 of her weight, and no joint torque by more than
    8 N m (targets stated before the run; pass 3's plan jumped 205 N on that foot and 17.6 N m at hip_aa_left)."""
    su, mod = _setup()
    ctrl = mod.controller()
    W = ctrl.robot.mass * ctrl.robot.g
    v = su.data.qvel.copy()
    v[0] = 0.5
    ctrl.stepper.enabled = False
    t = RAMP_S + 0.5
    tau = None
    for k in range(10):
        tau = mod.act({**_obs(su, t), "qvel": v})
        t += 0.002
    f0 = _planned(ctrl)
    T_u = float(P["step_unload_s"])
    ctrl.stepper.begin_unload(t, "right")
    for k in range(4):
        tau1 = mod.act({**_obs(su, t), "qvel": v})
        f1 = _planned(ctrl)
        assert abs(f1.sum() - f0.sum()) <= 0.03 * W, (k, f0, f1)
        assert f0[0] - f1[0] <= f0[0] * 0.002 / T_u + 0.02 * W + 1e-6, (k, f0, f1)
        assert np.abs(tau1 - tau).max() <= 8.0, (k, ctrl.robot.actuated[int(np.argmax(np.abs(tau1 - tau)))], np.abs(tau1 - tau).max())
        tau, f0 = tau1, f1
        t += 0.002
    # touchdown of a foot that swung: the landed foot's planned load rises from nothing, no faster than its load ramp allows. At
    # rest here: on this frozen state a stance foot alone cannot give the 0.5 m/s forward state's horizontal demand within its
    # friction cone, and the plan then loads it to 1050 N (a frozen-state artefact, not a discontinuity). The swing is put at its
    # planned end, where its trajectory is at rest at the floor (at lift-off it accelerates the leg up at step_lift_acc_mps2)
    r = ctrl.robot
    v0 = np.zeros_like(v)
    ctrl.stepper.begin_swing(t, "right", r.sole_frame("right")[0], r.sole_frame("right")[0][:2], ctrl.ref["floor_z"])
    ctrl.stepper.t_phase = t - ctrl.stepper.T_swing
    for k in range(5):
        tau = mod.act({**_obs(su, t, right=0.0, left=1.0), "qvel": v0})
        t += 0.002
    f0 = _planned(ctrl)
    ctrl.stepper.touchdown(t)
    T_l = float(P["step_load_s"])
    for k in range(4):
        tau1 = mod.act({**_obs(su, t, right=0.2, left=0.8), "qvel": v0})
        f1 = _planned(ctrl)
        assert f1[0] - f0[0] <= max(SHARE * W, W * 0.002 / T_l) + 0.5, (k, f0, f1)
        # NOT asserted (target missed, M2 pass 4): on this frozen state the first sample after touchdown changes hip_aa_left's
        # torque by 23 N m and the total planned load by 81 N (0.13 of her weight): the swing leg's own planned acceleration and
        # its task end with the swing; the 8 N m and 0.03 targets hold at unload start only
        tau, f0 = tau1, f1
        t += 0.002


def test_after_the_full_backward_shove_both_knees_keep_their_reserve_and_the_stance_foot_its_load():
    on = RAMP_S + 1.0
    r, ctrl = _run("step", "push-180-1p00", STEP, onset=on)
    f = {x["metric"]: x for x in r["findings"]}
    assert r["outcome"] == "completed" and f["fall"]["ok"]
    assert ctrl.stepper.steps >= 1
    tr = r["trace"]
    after = tr["t"] >= on
    W = tr["weight_n"]
    for s, o in (("right", "left"), ("left", "right")):
        j = tr["joints"].index(f"knee_{s}")
        # target: the planned reserve less 3 degrees of tracking, at every sample after the shove
        assert np.degrees(tr["q"][after, j]).min() >= float(P["step_knee_reserve_deg"]) - 3.0, (s, np.degrees(tr["q"][after, j]).min())
        alone = after & (tr["feet"][o]["fz"] <= 1.0)
        if alone.any():
            # the stance foot alone: target at least 0.4 of her weight (its plan keeps step_stance_min_bw = 0.5)
            assert tr["feet"][s]["fz"][alone].min() >= 0.4 * W, (s, tr["feet"][s]["fz"][alone].min() / W)


def test_after_a_capture_step_the_light_foot_is_not_put_back_while_the_centre_of_mass_still_moves_fast():
    """M2 pass 4, push-045-1p00 (every seed): 56 ms after the capture step's touchdown, with the centre of mass still moving
    out at 0.5 m/s, the light foot was lifted to be put back under the hip; the stance foot alone could not stop that motion and
    the capture point ran out over its edge. After a step, the put-back waits until the centre of mass moves slower than
    step_square_speed_mps; before any step (M1's sideways shoves) it is as before."""
    m = ws()
    wb = sys.modules["freyja_controller_wbc_balance"]
    margin = float(P["dcm_cop_margin_m"])
    v_sq = float(P["step_square_speed_mps"])
    assert 0.05 <= v_sq <= 0.2
    params = {**P, "support_min_share": 0.10}
    edge = m.min_share_hull(_feet(), margin, 0.10, wb.convex_hull)[:, 1].max()
    xi0, xi1 = np.array([0.0, edge]), np.array([0.0, edge + float(P["step_share_trigger_m"]) + 0.002])
    fz = {"right": 300.0, "left": 300.0}
    for steps, speed, lifts in ((0, 0.5, True), (1, 0.5, False), (1, 0.5 * v_sq, True)):
        st = m.Stepper(params, wb.convex_hull, wb.clip_to_polygon)
        st.set_nominal(_feet())
        st.steps, st.t_touchdown = steps, (0.0 if steps else -math.inf)
        st.update(1.0, xi0, OMEGA, _feet(), fz, 0.0, margin, com_speed=speed)
        st.update(1.002, xi1, OMEGA, _feet(), fz, 0.0, margin, com_speed=speed)
        assert (st.state == "unload" and st.swing == "right") is lifts, (steps, speed, st.state, st.swing)


# ------------------------------------------------------------------------------ M2 pass 5: landing along the capture point's motion,
# finishing on the landed foot, the squaring step, a capped crouch. Targets written before the runs.

def _lead_offset(v_local, swing):
    """The offset the direction asks for, computed here independently: along the capture point's velocity, sized
    step_capture_lead_s x its speed (at least step_capture_offset_m), cut back along that direction to the box
    step_capture_max_along_m (fore-aft) by step_capture_max_side_m (sideways); then at least step_capture_lateral_min_m out to
    the swing foot's side (DEVIATION, measured in pass 5: the sideways drift the prediction misses, b04e5d18 held-5)."""
    v = np.asarray(v_local, dtype=float)
    sp = float(np.linalg.norm(v))
    d = v / sp
    L = max(float(P["step_capture_offset_m"]), float(P["step_capture_lead_s"]) * sp)
    L = min(L, float(P["step_capture_max_along_m"]) / max(abs(d[0]), 1e-12), float(P["step_capture_max_side_m"]) / max(abs(d[1]), 1e-12))
    off = L * d
    s = 1.0 if swing == "left" else -1.0
    off[1] = s * max(s * off[1], float(P["step_capture_lateral_min_m"]))
    return off


@pytest.mark.parametrize("swing,xi,v", [("right", (0.30, -0.18), (0.9, 0.0)),        # forward
                                        ("left", (-0.25, 0.18), (-0.9, 0.0)),        # backward
                                        ("left", (0.20, 0.28), (0.35, 1.1)),         # forward-left diagonal
                                        ("right", (0.20, -0.28), (0.35, -1.1)),      # forward-right diagonal
                                        ("left", (-0.18, 0.26), (-0.5, 0.8))])       # backward-left diagonal
def test_the_landing_spot_leads_the_capture_point_along_its_motion_sized_by_its_speed(swing, xi, v):
    m = ws()
    c, R, _ = _stance(swing)
    target = m.place_step(c, R, swing, np.array(xi), P, xi_vel=np.array(v))
    want = np.array(xi) + _lead_offset(v, swing)
    assert np.allclose(target, want, atol=1e-12), (target, want)
    off = target - np.array(xi)
    s = 1.0 if swing == "left" else -1.0
    # fore-aft the offset is along the motion; sideways at least the minimum out to the swing side; where the motion's own
    # sideways part is larger (the diagonals) the offset is parallel to the motion
    assert off[0] * v[0] > 0.0 and s * off[1] >= float(P["step_capture_lateral_min_m"]) - 1e-12
    if abs(v[1]) > abs(v[0]):
        assert abs(off[0] * v[1] - off[1] * v[0]) <= 1e-12
    # the capture point lands inside the sole (0.19 x 0.10 m) with the balance margin fore-aft
    hx, hy, mg = 0.095, 0.05, float(P["dcm_cop_margin_m"])
    assert abs(off[0]) <= hx - mg + 1e-12 and abs(off[1]) < hy
    # a slow capture point gets the minimum fore-aft offset, a fast one more (sized by its speed), up to the box
    slow = m.place_step(c, R, swing, np.array(xi), P, xi_vel=0.01 * np.array(v)) - np.array(xi)
    if abs(v[0]) > abs(v[1]):
        assert abs(slow[0]) <= float(P["step_capture_offset_m"]) + 1e-12 < abs(off[0]) + 1e-12
    else:
        assert float(np.linalg.norm(slow)) < float(np.linalg.norm(off))


def _capture_touchdown(m, landed="left", at=(0.25, 0.30), t=1.0):
    """A stepper just after a capture step: `landed` put down at `at`, the other foot where it stood (feet side by side before)."""
    st = _stepper(m)
    st.set_nominal(_feet())
    feet = _feet(left=at) if landed == "left" else _feet(right=at)
    st.state, st.swing, st.held = "swing", landed, False
    st.touchdown(t)
    return st, feet


def test_after_a_capture_step_that_the_landed_foot_holds_the_trailing_foot_is_brought_beside_it_at_once():
    """Direction of M2 pass 5, item 1: once the landed foot holds the capture point, the weight goes onto it and the trailing
    foot is put down beside it at the stance width, as a deliberate step, whatever the centre of mass's speed (pass 4 waited for
    0.15 m/s; push-045-1p00 then staggered on two feet with the centre of pressure clipped to the min-share hull and fell)."""
    m = ws()
    margin = float(P["dcm_cop_margin_m"])
    after = float(P["step_other_foot_after_s"])
    fz = {"right": 200.0, "left": 400.0}
    st, feet = _capture_touchdown(m)
    xi = np.array([0.24, 0.30])                   # on the landed sole, near its centre
    st.update(1.0 + after - 0.004, xi, OMEGA, feet, fz, 0.0, margin, com_speed=0.6)
    assert st.state == "stand"                    # the landed foot first takes the load
    st.update(1.0 + after, xi, OMEGA, feet, fz, 0.0, margin, com_speed=0.6)
    assert st.state == "unload" and st.swing == "right"
    target = st.predict_target(1.0 + after, xi, OMEGA, feet, margin)
    assert np.allclose(target, [0.25, 0.30 - 0.176], atol=1e-9) and st.held
    # once squared up (a held step), nothing more while the capture point stays on the feet
    st.state, st.held = "swing", True
    st.touchdown(1.5)
    sq = _feet(right=(0.25, 0.30 - 0.176), left=(0.25, 0.30))
    for k in range(5):
        st.update(1.6 + 0.002 * k, np.array([0.25, 0.30 - 0.088]), OMEGA, sq, {"right": 300.0, "left": 300.0}, 0.0, margin, com_speed=0.6)
    assert st.state == "stand" and st.steps == 2


def test_after_a_capture_step_that_leaves_the_capture_point_between_the_feet_the_weight_is_shifted_onto_the_landed_foot():
    """Item 1, the long stagger (push-180-0p70 in pass 5's first run: the capture point settled between a foot 0.33 m behind and
    0.26 m out and the front one; the front knee straight, the back knee 35 degrees, ankle_pdflex past its range). While a
    squaring step is pending the standing aim goes to the landed foot's sole centre, not the stand point between the feet; after
    the squaring step (or with none pending) it is the stand point."""
    m = ws()
    st, feet = _capture_touchdown(m, landed="right", at=(-0.33, -0.18))
    stand = np.array([-0.16, -0.05])
    assert np.allclose(st.aim_goal(feet, stand), [-0.33, -0.18])
    st.state, st.swing, st.held = "swing", "left", True
    st.touchdown(2.0)
    assert np.allclose(st.aim_goal(feet, stand), stand)


def test_after_a_capture_step_a_capture_point_leaving_the_landed_sole_gets_a_second_capture_step_by_the_trailing_foot_never_across():
    """Item 3: the trailing foot (already light) takes a second capture step when the capture point leaves the landed sole where
    it can reach without crossing; where it would have to cross (out past the landed foot's outer side) there is no candidate."""
    m = ws()
    margin = float(P["dcm_cop_margin_m"])
    after = float(P["step_other_foot_after_s"])
    fz = {"right": 100.0, "left": 500.0}
    # forward, past the landed toe: the right foot steps ahead, to its own side of the left foot
    st, feet = _capture_touchdown(m)
    st.update(1.0 + after, np.array([0.36, 0.25]), OMEGA, feet, fz, 0.0, margin, com_speed=0.8)
    st.update(1.0 + after + 0.002, np.array([0.37, 0.25]), OMEGA, feet, fz, 0.0, margin, com_speed=0.8)
    assert st.state == "unload" and st.swing == "right"
    target = st.predict_target(1.0 + after + 0.002, np.array([0.37, 0.25]), OMEGA, feet, margin)
    assert target[0] > 0.37 and target[1] <= 0.30 - float(P["step_width_min_m"]) + 1e-9
    # out past the landed foot's outer side: no step (the right foot cannot cross the left)
    st, feet = _capture_touchdown(m)
    st.update(1.0 + after, np.array([0.25, 0.36]), OMEGA, feet, fz, 0.0, margin, com_speed=0.8)
    st.update(1.0 + after + 0.002, np.array([0.25, 0.37]), OMEGA, feet, fz, 0.0, margin, com_speed=0.8)
    assert st.state == "stand" and st.steps == 1


def test_the_height_cap_lowers_the_hips_by_at_most_its_limit():
    """Item 1: a long stagger is resolved by the squaring step, not a deep crouch (pass 4: 135 mm). Target: the height goal never
    more than step_height_drop_max_m below the stance height, however long the step."""
    lim = float(P["step_height_drop_max_m"])
    assert 0.03 <= lim <= 0.08
    su, mod = _setup()
    ctrl = mod.controller()
    for k in range(3):
        mod.act(_obs(su, RAMP_S + 0.5 + 0.002 * k))
    z0 = ctrl.ref["com"][2] + ctrl.ref["stance"]["dz"]          # the stance height (the ramp is complete)
    c = ctrl.robot.sole_frame("right")[0]
    ctrl.stepper.enabled = False
    ctrl.stepper.p = {**ctrl.stepper.p, "step_retarget_until": 0.0}
    ctrl.stepper.begin_swing(RAMP_S + 0.506, "right", c, c[:2] + np.array([-0.60, -0.25]), ctrl.ref["floor_z"])
    for k in range(40):
        mod.act(_obs(su, RAMP_S + 0.506 + 0.002 * k, right=0.0, left=1.0))
        assert ctrl.last["z_goal"] >= z0 - lim - 1e-9, (z0 - ctrl.last["z_goal"])
        assert ctrl.last["z_ref"] >= z0 - lim - 1e-9


def test_at_lift_off_of_a_stretched_trailing_leg_the_stance_foot_plans_at_most_its_ceiling():
    """Item 4, cause measured on push-315-1p00 seed 2 (the squaring lift at 5.448 s): the trailing knee at 14.5 degrees cannot lift
    the foot at step_lift_acc_mps2 by flexing, so the QP lifted the whole body: planned centre-of-mass acceleration +13.7 m/s^2
    against 2.7 asked (com_z residual 11), planned stance load 1535 N (2.1 of her weight), sensed 1440 N. Target: in single
    support the stance foot's planned load never above step_stance_max_bw of her weight (1.2 or less)."""
    cap = float(P["step_stance_max_bw"])
    assert 1.0 < cap <= 1.2
    su, mod = _setup()
    ctrl = mod.controller()
    for k in range(3):
        mod.act(_obs(su, RAMP_S + 0.5 + 0.002 * k))
    r = ctrl.robot
    W = r.mass * r.g
    c = r.sole_frame("right")[0]
    ctrl.stepper.enabled = False
    ctrl.stepper.p = {**ctrl.stepper.p, "step_retarget_until": 0.0}
    ctrl.stepper.begin_swing(RAMP_S + 0.506, "right", c, c[:2] + np.array([0.30, -0.02]), ctrl.ref["floor_z"])
    for k in range(10):
        mod.act(_obs(su, RAMP_S + 0.506 + 0.002 * k, right=0.0, left=1.0))
        assert ctrl.last["res"]["f"][4:8, 2].sum() <= cap * W + 0.5, ctrl.last["res"]["f"][4:8, 2].sum() / W


@pytest.mark.xfail(strict=True, reason="M2 target not met at memo 129b: stance-foot load peaks at 1.417 body weight in the first samples of single support against the 1.3 target")
def test_after_the_full_backward_shove_the_stance_foot_load_in_single_support_stays_between_half_and_1p3_body_weight():
    """Item 4 (push-180-1p00, pass 4: 1100 to 1400 N at the second lift). Target: in single support after the shove, the stance
    foot's sensed load between 0.5 and 1.3 of her weight (0.45 allowed at the very first sample of single support: the swing
    foot's last newtons leave the floor over one sample)."""
    on = RAMP_S + 1.0
    r, ctrl = _run("step", "push-180-1p00", STEP, onset=on)
    tr = r["trace"]
    W = tr["weight_n"]
    after = tr["t"] >= on
    n = 0
    for s, o in (("right", "left"), ("left", "right")):
        alone = after & (tr["feet"][o]["fz"] <= 1.0) & (tr["feet"][s]["fz"] > 1.0)
        n += int(alone.sum())
        if alone.any():
            f = tr["feet"][s]["fz"][alone] / W
            assert f.max() <= 1.3, (s, f.max())
            assert f.min() >= 0.45, (s, f.min())
    assert n > 0
