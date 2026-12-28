"""
The arm's design limits in the prototype controller (sim/controllers/wbc_arms.py, sim/scenarios/proto/arm_limits.yaml) and in the
gates (gates.yaml common.arm_limits, protometrics.arm_limits). Joe, 2026-12-26 and 27.

The reference is tools/drives' own `gimbal` element (record 0025 D2 and D3), which neither the controller nor the metric calls: the
speeds and torques of the shoulder's motor axes, on both sides, from the model's hinges.
"""
import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "sim" / "scripts"), str(REPO / "tools")]

import proto  # noqa: E402
import protometrics as pm  # noqa: E402
import protoplants as pp  # noqa: E402
import simrun  # noqa: E402
from drives.gimbal import Gimbal  # noqa: E402

GATES = proto.load_gates()
SPEC = yaml.safe_load((REPO / "sim" / "scenarios" / "proto" / "arm_limits.yaml").read_text(encoding="utf-8"))["params"]["arm_limits"]
SCENARIOS = ("stand", "step", "walk-0p5", "walk-1p4", "turn", "payload")
HINGES = ("shoulder_fe", "shoulder_aa", "shoulder_ier")
SIDES = ("right", "left")
AXES = ("pitch", "roll", "yaw")


def gimbal(side):
    params = {"u1": SPEC["axis_1_right"], "hinge_axis_1": [0, -1, 0], "hinge_axis_2": [1, 0, 0], "hinge_axis_3": [0, 0, 1]}
    return Gimbal({"id": "gimbal", "type": "gimbal", "params": {}}, params, side)


def controller(params=None):
    scn = proto.load_scenario("stand")
    scn = {**scn, "params": {**scn["params"], **(params or {})}}
    su = proto.setup(scn, 0, gates=GATES, options=proto.load_options())
    mod = simrun.load_controller({"name": "wbc"})
    mod.reset(copy.deepcopy(su.derived.model), {**scn["params"], "actuated": list(su.actuated), "dt": float(su.derived.model.opt.timestep)})
    return su, mod


def arm_state(su, r, rng):
    """Random arms (away from the hinges' own lock at 90 deg to the side) on a turned, moving body. -> (qpos, qvel, angles, rates)."""
    q, v = su.data.qpos.copy(), rng.uniform(-1, 1, su.data.qvel.size)
    axis = rng.normal(size=4)
    q[3:7] = axis / np.linalg.norm(axis)
    th, rate = {}, {}
    for side in SIDES:
        while True:
            th[side] = np.radians([rng.uniform(-50, 165), rng.uniform(-175, 0), rng.uniform(-90, 60)])
            if abs(math.cos(th[side][1])) > 0.2:
                break
        rate[side] = rng.uniform(-3, 3, 3)
        for n, a, w in zip(HINGES, th[side], rate[side]):
            i = r.hinge_names.index(f"{n}_{side}")
            v[int(r.hinge_dofs[i])] = w
            q[int(r.hinge_dofs[i]) + 1] = a                 # one free joint before them: qpos is one ahead of qvel
    return q, v, th, rate


# ------------------------------------------------------------------------------ the values

def test_the_limits_are_the_records_and_the_controller_and_the_gates_name_the_same():
    drives = json.loads((REPO / "data" / "drives" / "jnt.shoulder.json").read_text(encoding="utf-8"))
    for axis in AXES:
        peak = max(abs(x) for case in drives["ports"][axis]["cases"].values() for c in case.values() for x in c["tau_Nm"])
        assert SPEC["axis_torque_nm"][axis] == pytest.approx(peak, abs=0.005), axis
    search = json.loads((REPO / "data" / "shoulder" / "axis_search.json").read_text(encoding="utf-8"))
    assert np.allclose(SPEC["axis_1_right"], search["basins"][1]["u1"], atol=1e-9)
    g = GATES["common"]["arm_limits"]
    assert g["speed_deg_per_s"] == {"empty": SPEC["speed_empty_deg_per_s"], "loaded": SPEC["speed_loaded_deg_per_s"]} == {"empty": 221.8, "loaded": 180}
    assert g["axis_speed_ratio"] == SPEC["axis_speed_ratio"] == 1.75
    assert g["axis_torque_nm"] == SPEC["axis_torque_nm"] and g["axis_1_right"] == SPEC["axis_1_right"]
    assert GATES["common"]["torque_sanity_nm"]["elbow"] == 8.5


@pytest.mark.parametrize("name", SCENARIOS)
def test_every_scenario_gives_the_controller_the_limits(name):
    p = proto.load_scenario(name)["params"]
    assert p["arm_limits"] == SPEC and p["torque_limit_nm"]["elbow"] == 8.5 and 0 < SPEC["use"] < 1
    assert "arm_limits" in GATES["gates"][name]["rules"]


# ------------------------------------------------------------------------------ the controller's rows

@pytest.mark.parametrize("side", SIDES)
def test_the_rows_are_the_motor_axes_of_the_gimbal_on_a_turned_body(side):
    su, mod = controller()
    ctrl, g = mod.controller(), gimbal(side)
    r, rng, k = ctrl.robot, np.random.default_rng(7), 8 * SIDES.index(side)
    for _ in range(8):
        q, v, th, rate = arm_state(su, r, rng)
        r.update(q, v)
        J, H = g.jacobian(th[side][:, None])[0], g.hinge_matrix(th[side][:, None])[0]
        a = ctrl.arm_limits.state(side)
        sign = np.array([1.0, -1.0, 1.0]) if side == "right" else -np.ones(3)      # which way round the element counts its axes
        assert np.allclose(sign * a["axis_speed"], J @ rate[side], atol=1e-6)
        assert np.linalg.norm(a["w"]) == pytest.approx(np.linalg.norm(H @ rate[side]), abs=1e-6)
        rows = ctrl.arm_limits.rows({"right": 0.0, "left": 0.0})
        tau = np.zeros(r.nv)
        tau[a["dofs"][:3]] = rng.uniform(-10, 10, 3)
        axis_tau = np.linalg.solve(J.T, tau[a["dofs"][:3]])
        assert np.allclose(sign * (rows["tau"] @ tau)[k + 5:k + 8], axis_tau, atol=1e-6)
        assert np.allclose(rows["hi"][k + 5:k + 8], [0.98 * SPEC["axis_torque_nm"][n] for n in AXES])


@pytest.mark.parametrize("side", SIDES)
def test_the_speed_rows_predict_the_next_speeds(side):
    """acc qdd + drift is the rate of each limited speed: against a step of 1e-6 s of the motion itself."""
    import mujoco as mj
    su, mod = controller()
    ctrl = mod.controller()
    r, lim, rng, k = ctrl.robot, ctrl.arm_limits, np.random.default_rng(11), 8 * SIDES.index(side)

    def speeds():
        a = lim.state(side)
        return np.array([np.linalg.norm(a["w"]), *a["axis_speed"], a["elbow_speed"]])
    for _ in range(6):
        q, v, _, _ = arm_state(su, r, rng)
        qdd, h = rng.uniform(-20, 20, r.nv), 1e-6
        r.update(q, v)
        now, rows = speeds(), lim.rows({})
        vmax = 0.98 * math.radians(221.8) * np.array([1, 1.75, 1.75, 1.75, 1])
        drift = np.maximum((vmax - now) / 0.02, -200.0) - rows["hi"][k:k + 5]
        q2 = q.copy()
        mj.mj_integratePos(r.m, q2, v + 0.5 * h * qdd, h)
        r.update(q2, v + h * qdd)
        assert np.allclose((speeds() - now) / h, rows["acc"][k:k + 5] @ qdd + drift, atol=2e-2)


def test_the_speed_limit_falls_with_the_weight_in_the_hand():
    lim = controller()[1].controller().arm_limits
    assert [round(math.degrees(lim.speed_limit(kg)), 1) for kg in (-0.2, 0.0, 0.5, 1.0, 3.0)] == [221.8, 221.8, 200.9, 180.0, 180.0]


def test_the_solution_keeps_the_limits_and_without_the_parameter_there_are_no_rows():
    """Fast arms (190 deg/s about the shoulder, asked to go on): the QP's answer brings no speed past its limit within the horizon and
    no motor axis past its torque. The same state without arm_limits: no rows, and a motor axis past its design torque."""
    seen = {}
    for on in (True, False):
        su, mod = controller(None if on else {"arm_limits": None})
        ctrl = mod.controller()
        o = {"t": 0.0, "qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "command": (0.0, 0.0, 0.0),
             "foot_force": {s: np.array([0.0, 0.0, 320.0]) for s in SIDES}}
        mod.act(o)
        v = o["qvel"].copy()
        r = ctrl.robot
        for side in SIDES:
            v[int(r.hinge_dofs[r.hinge_names.index(f"shoulder_fe_{side}")])] = 8.0       # 458 deg/s: far past the limit
        mod.act({**o, "qvel": v, "t": 0.002})
        res = ctrl.last["res"]
        assert res["ok"], res["status"]
        lim = ctrl.arm_limits if on else type(controller()[1].controller().arm_limits)(SPEC, r)
        rows = lim.rows({})
        got = rows["acc"] @ res["qdd"] + rows["tau"] @ res["tau"]
        # osqp's 1e-5 relative on rows of order 200: 0.02
        over = np.maximum(rows["lo"] - got, got - rows["hi"])
        seen[on] = (ctrl.qp.nc, over.max(), ctrl.stats()["qp_arms_freed"])
    assert seen[True][0] - seen[False][0] == 16
    assert seen[True][2] == 1 or seen[True][1] < 0.02          # the limits hold, or that step was solved without the speed rows
    assert seen[False][1] > 1.0 and seen[False][2] == 0


def test_a_step_no_answer_can_keep_is_solved_without_the_speed_rows_and_counted_once():
    su, mod = controller()
    ctrl = mod.controller()
    o = {"t": 0.0, "qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "command": (0.0, 0.0, 0.0),
         "foot_force": {s: np.array([0.0, 0.0, 320.0]) for s in SIDES}}
    mod.act(o)
    real, asked = ctrl.qp.solve, []

    def solve(*a, **kw):
        asked.append(np.isfinite(kw["extra"]["hi"]) & kw["extra"]["speed"])
        if len(asked) == 1:
            ctrl.qp.solver_fail += 1
            return {**ctrl.last["res"], "ok": False, "status": "primal infeasible"}
        return real(*a, **kw)
    ctrl.qp.solve = solve
    mod.act({**o, "t": 0.002})
    assert len(asked) == 2 and asked[0].any() and not asked[1].any()
    assert ctrl.stats()["qp_arms_freed"] == 1 and ctrl.stats()["qp_failures"] == 0


# ------------------------------------------------------------------------------ the squaring step (memo 129r)

def test_a_foot_moved_to_contain_the_capture_point_never_comes_closer_to_the_stance_foot():
    """push-180-1p00 with the arm limits: the squaring foot was moved back across the nearest edge of her stance, which ran askew, and
    came 1 to 2 cm inward with it; she then tipped slowly off its side. Target: at least as far out as it began."""
    ctrl = controller()[1].controller()
    st, half = ctrl.stepper, np.asarray(ctrl.robot.sole_half("right"), dtype=float)
    margin = float(ctrl.p["dcm_cop_margin_m"])
    for swing, stance, out in (("right", "left", -1.0), ("left", "right", 1.0)):
        turned = math.radians(8.0) * out
        R = np.array([[math.cos(turned), -math.sin(turned), 0.0], [math.sin(turned), math.cos(turned), 0.0], [0.0, 0.0, 1.0]])
        feet = {stance: (np.zeros(3), np.eye(3), half), swing: (np.array([-0.3, out * 0.17, 0.0]), R, half)}
        begun, moved = np.array([0.0, out * 0.17]), 0
        for x in np.linspace(-0.30, -0.10, 9):
            for y in np.linspace(-0.02, 0.18, 9):
                got, _ = st.contain_spot(stance, swing, np.array([x, out * y]), feet, margin, start=begun)
                assert out * got[1] >= out * begun[1] - 1e-9, (swing, x, y, got)
                moved += int(np.linalg.norm(got - begun) > 0.005)
        assert moved > 20, moved


# ------------------------------------------------------------------------------ the gate's rule

def trace_of(q, qd, tau, kg=None):
    """A trace of n rows with these arm columns: dict side -> (n, 3) shoulder and zero elsewhere."""
    n = len(q["right"])
    joints = [f"{h}_{s}" for s in SIDES for h in (*HINGES, "elbow")]
    pad = np.zeros((n, 1))
    cols = lambda x: np.hstack([np.hstack([x[s], pad]) for s in SIDES])  # noqa: E731
    return {"t": 0.002 * np.arange(n), "joints": joints, "q": cols(q), "qd": cols(qd), "tau": cols(tau), **({"hand_kg": kg} if kg else {})}


def test_the_metric_reads_the_motor_axes_as_the_gimbal_does():
    rng = np.random.default_rng(3)
    for side in SIDES:
        th = np.radians(np.stack([rng.uniform(-50, 165, 40), rng.uniform(-175, -100, 40), rng.uniform(-90, 60, 40)], axis=1))
        qd, tau, zero = rng.uniform(-3, 3, (40, 3)), rng.uniform(-9, 9, (40, 3)), np.zeros((40, 3))
        g = gimbal(side)
        J = g.jacobian(th.T)
        v = np.abs(np.degrees(np.einsum("nij,nj->ni", J, qd)))
        T = np.abs(np.linalg.solve(np.swapaxes(J, 1, 2), tau[..., None])[..., 0])
        other = "left" if side == "right" else "right"
        f = {x["metric"]: x for x in pm.arm_limits(trace_of({side: th, other: zero}, {side: qd, other: zero}, {side: tau, other: zero}),
                                                   GATES["common"]["arm_limits"])}
        assert f["arm_axis_speed"]["value"] == pytest.approx(v.max() / (1.75 * 221.8), rel=1e-9)
        assert f["arm_axis_torque"]["value"] == pytest.approx((T / [13.09, 16.66, 7.86]).max(), rel=1e-9)
        w = np.degrees(np.linalg.norm(np.einsum("nij,nj->ni", g.hinge_matrix(th.T), qd), axis=1))
        assert f["arm_speed"]["value"] == pytest.approx(w.max() / 221.8, rel=1e-9)
        assert side in f["arm_axis_torque"]["detail"]


def test_a_loaded_hand_is_judged_at_the_loaded_speed_and_the_elbow_counts():
    zero = {s: np.zeros((5, 3)) for s in SIDES}
    spec = GATES["common"]["arm_limits"]
    for kg, limit in ((None, 221.8), ({"right": 1.0}, 180.0), ({"right": 0.5}, 200.9)):
        for share, ok in ((0.999, True), (1.001, False)):
            tr = trace_of(zero, zero, zero, kg)
            tr["qd"][3, tr["joints"].index("elbow_right")] = -math.radians(limit) * share
            f = {x["metric"]: x for x in pm.arm_limits(tr, spec)}["arm_speed"]
            assert f["ok"] is ok and f["at_s"] == pytest.approx(0.006) and "elbow_right" in f["detail"]


def test_the_harness_tells_the_trace_what_the_hands_carry():
    case = next(c for c in proto.gate_cases(GATES, "payload") if c["id"] == "hold-right-side")
    r = proto.run_case({**case, "duration_s": 0.05}, 0, proto.load_scenario("payload"), gates=GATES)
    assert r["trace"]["hand_kg"] == {"right": 1.0}


def test_the_plants_cover_the_three_findings():
    assert {"arm_speed", "arm_axis_speed", "arm_axis_torque"} <= {p[1] for p in pp.PLANTS}
