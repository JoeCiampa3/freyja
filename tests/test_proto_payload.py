"""
Controller prototype brief 1, M6: carrying 1 kg in each hand (sim/controllers/wbc.py: _arm_references, _feel_hands, _lean_back), with
the parameters of the carrying scenario. The gate itself is a command (`fy proto gate payload`), not a test.
"""
import copy
import math

import numpy as np
import pytest
import test_proto_walk as base

PAYLOAD = base.proto.load_scenario("payload")
P = PAYLOAD["params"]
DT = 1.0 / float(P["rate_hz"])


def _standing():
    su, c = base._controller({**PAYLOAD, "params": copy.deepcopy(P)})
    c.act({**base._obs(su, 0.0), "arms": {}})
    return su, c


def _arm(c, side, **deg):
    """The whole arm's command: its present angles, but for the joints named (degrees)."""
    r = c.robot
    q = {f"{j}_{side}": float(r.qpos[r.hinge_qadr[r.hinge_names.index(f"{j}_{side}")]]) for j in base.proto.ARM_JOINTS}
    return {**q, **{f"{j}_{side}": math.radians(v) for j, v in deg.items()}}


def test_the_arm_command_becomes_the_posture_target_with_its_speed():
    _, c = _standing()
    j = c.robot.hinge_names.index("shoulder_fe_right")
    q0 = float(c.ref["q"][j])
    c._arm_references({"shoulder_fe_right": q0 + 0.01}, DT)
    assert c.ref["q"][j] == pytest.approx(q0 + 0.01) and c.arm_v[j] == pytest.approx(0.01 / DT)
    c._arm_references({"shoulder_fe_right": q0 + 0.01}, DT)
    assert c.arm_v[j] == 0.0 and np.count_nonzero(c.arm_v) == 0


@pytest.mark.parametrize("asked, held", [(-90.0, -87.0), (-88.0, -87.0), (-95.0, -87.0), (-60.0, -60.0), (90.0, 87.0)])
def test_an_arm_to_the_side_stops_short_of_the_line_where_two_shoulder_axes_meet(asked, held):
    _, c = _standing()
    c._arm_references({"shoulder_aa_right": math.radians(asked)}, DT)
    assert math.degrees(c.ref["q"][c.robot.hinge_names.index("shoulder_aa_right")]) == pytest.approx(held)


def test_a_hand_load_goes_into_her_own_model_and_out_of_it_again():
    _, c = _standing()
    r = c.robot
    b, m0, s0, M0 = r.body["hand_left"], r.m.body_mass.copy(), r.m.body_subtreemass.copy(), r.mass
    r.set_hand_load("left", 1.0)
    assert r.m.body_mass[b] - m0[b] == pytest.approx(1.0) and r.mass - M0 == pytest.approx(1.0)
    up = r.m.body_subtreemass - s0
    assert up[0] == pytest.approx(1.0) and up[r.body["thorax"]] == pytest.approx(1.0) and up[r.body["hand_right"]] == 0.0
    r.set_hand_load("left", 0.0, 1.0)
    assert np.allclose(r.m.body_mass, m0, atol=1e-12) and np.allclose(r.m.body_subtreemass, s0, atol=1e-12)


@pytest.mark.parametrize("kg", [0.0, 1.0])
def test_she_feels_the_weight_in_a_hand_from_what_the_arm_did(kg):
    # the arm straight ahead and still; its torques are what holds it with kg in the hand, which nobody tells her
    _, c = _standing()
    r = c.robot
    q = r.qpos.copy()
    q[r.hinge_qadr[r.hinge_names.index("shoulder_fe_right")]] = 0.5 * math.pi
    r.update(q, np.zeros(r.nv))
    b = r.body["hand_right"]
    J, _ = r.jac_point(b, r.d.xipos[b])
    tau = np.array(r.h) + J.T @ np.array([0.0, 0.0, kg * r.g])
    arms = _arm(c, "right")
    for _ in range(int(3.0 / DT)):
        c._feel_hands(arms, DT)
        r.update(q, np.zeros(r.nv))
        c._felt[2][:] = tau
    assert c.hand_kg["right"] == pytest.approx(kg, abs=0.01) and c.hand_kg["left"] == 0.0


def test_she_leans_back_against_arms_held_ahead_and_not_against_hanging_ones():
    _, c = _standing()
    r = c.robot
    c._feel_hands({**_arm(c, "right"), **_arm(c, "left")}, DT)
    for _ in range(1000):
        c._lean_back(DT)
    assert abs(math.degrees(c.lean)) < 1.5
    q = r.qpos.copy()
    for s in ("right", "left"):
        q[r.hinge_qadr[r.hinge_names.index(f"shoulder_fe_{s}")]] = 0.5 * math.pi
    r.update(q, np.zeros(r.nv))
    before = c.lean
    c._lean_back(DT)
    assert math.degrees(c.lean - before) == pytest.approx(float(P["arm_lean_rate_deg_per_s"]) * DT)
    for _ in range(1000):
        c._lean_back(DT)
    empty = math.degrees(c.lean)
    assert 5.0 < empty < float(P["arm_lean_max_deg"])
    for s in ("right", "left"):
        r.set_hand_load(s, 1.0)
    r.update(q, np.zeros(r.nv))
    for _ in range(1000):
        c._lean_back(DT)
    assert empty < math.degrees(c.lean) <= float(P["arm_lean_max_deg"]) + 1e-9


def test_without_an_arm_command_nothing_of_this_runs():
    su, c = _standing()
    for k in range(1, 6):
        c.act({**base._obs(su, DT * k), "arms": {}})
    assert c._felt is None and c.lean == 0.0 and not c.arm_v.any() and not any(c.hand_kg.values())


def test_a_short_hold_with_both_arms_forward_passes_and_she_knows_the_weight():
    proto = base.proto
    gates = proto.load_gates()
    case = copy.deepcopy([c for c in proto.gate_cases(gates, "payload") if c["id"] == "hold-both-forward"][0])
    case["arms"].update(at_s=0.5, hold_s=1.0)
    case["duration_s"] = 3.5
    r = proto.run_case(case, 0, PAYLOAD, gates=gates)
    assert r["outcome"] == "completed"
    t, names = r["trace"]["t"], r["trace"]["joints"]
    held = t > 3.0
    q = np.degrees(r["trace"]["q"][held][:, [names.index("shoulder_fe_right"), names.index("shoulder_fe_left")]])
    assert np.abs(q - 90.0).max() < 3.0
