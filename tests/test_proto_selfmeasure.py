"""
`fy proto selfmeasure` (sim/scripts/protoselfmeasure.py): what she measures standing is what is wrong with her, the correction undoes it and
nothing else, and the set's result is counted right. Report only: nothing here is a gate.

The simulations are a few control steps or the first two and a half seconds of the routine. Tolerances are rounding, or say why.
"""
from __future__ import annotations

import copy
import json
import math
import sys
import types
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import protobodies as pb  # noqa: E402
import protoresult as pr  # noqa: E402
import protoselfmeasure as sm  # noqa: E402

GATES, OPTIONS = proto.load_gates(), proto.load_options()
DT = float(OPTIONS["timestep_s"])
SCN = proto.load_scenario("stand")
SHORT = {"id": "short", "milestone": "stand", "kind": "stand", "held_out": False, "duration_s": 24 * DT}


@pytest.fixture(scope="module")
def robot():
    """The controller's own model of her, and her standing qpos."""
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    module = proto.simrun.load_controller(SCN["controller"], None)
    proto.make_driver(module, su, SCN["params"])
    return module.controller().robot, np.array(su.data.qpos)


def _under(robot, q, rng=None):
    """Load cells (2, 4) with her weight's centre of pressure under her centre of mass, split over both feet (unevenly with rng)."""
    robot.update(q, np.zeros(robot.nv))
    com, weight = robot.com()[:2], float(robot.h[proto._root_qposadr(robot.m) + 2])
    rows, corner = [], []
    for s in proto.SIDES:
        c, R = robot.sole_frame(s)
        hx, hy = robot.sole_half(s)[:2]
        corner += [(c + R @ np.array([x, y, 0.0]))[:2] for x, y in ((-hx, -hy), (hx, -hy), (hx, hy), (-hx, hy))]
    rows = np.vstack((np.ones(8), np.array(corner).T))
    want = weight * np.array([1.0, *com])
    start = np.full(8, weight / 8) if rng is None else weight / 8 * rng.uniform(0.6, 1.4, 8)
    return (start + np.linalg.pinv(rows) @ (want - rows @ start)).reshape(2, 4)


def test_the_routine_visits_every_place_at_both_depths_and_bows_last():
    todo, (up, deep) = sm.plan(), sm.CROUCH_DEG
    p = sm.places(todo)
    assert sorted(todo) == sorted([(d, to) for d in (up, deep) for to in sm.PLACES.values()] + [(up, to) for to in (sm.BOW, *sm.BOWS)])
    assert todo[0] == (deep, sm.PLACES["middle"]) and todo[-1 - len(sm.BOWS):] == [(up, to) for to in (sm.BOW, *sm.BOWS)]
    assert p[0] == (0.0, *sm.LOOK_S, up, sm.PLACES["middle"]) and [x[3:] for x in p[1:]] == todo
    assert all(b[0] == a[2] and a[0] < a[1] < a[2] for a, b in zip(p, p[1:])) and 30.0 < p[-1][2] < 50.0


def test_a_step_ends_a_round_and_the_next_goes_on_after_the_place_that_caused_it(monkeypatch):
    asked, whole = [], sm.plan()

    def look(number, kinds, scale, tilt, shares, todo, gates, options):
        asked.append((list(todo), dict(shares)))
        reached = len(todo) if whole[3] not in todo or len(todo) == 1 else todo.index(whole[3])
        return {"outcome": "completed", "steps": 0, "places": reached + 1}, [(i, None) for i in range(reached + 1)], None
    monkeypatch.setattr(sm, "look", look)
    monkeypatch.setattr(sm, "solve", lambda robot, rows: sm.Found(np.zeros(2), {"rows": len(rows)}, {}, {}))
    r = sm.measure(0, gates=GATES, options=OPTIONS)
    assert [a for a, _ in asked] == [whole[:1], whole, whole[4:]] and r["missed"] == 1 and len(r["rounds"]) == 3
    assert [s for _, s in asked] == [{}, {"rows": 2}, {"rows": 6}] and r["shares"] == {"rows": 6 + 1 + len(whole[4:])}


def _level(robot, q):
    """q with both soles level: the ankles take up what is left of the starting pose's noise."""
    r, q = robot, q.copy()
    for _ in range(3):
        for s in proto.SIDES:
            dofs = [r.act_dofs[r.actuated.index(f"{j}_{s}")] for j in ("ankle_pdflex", "ankle_ie")]
            at = [int(r.m.jnt_qposadr[r.m.dof_jntid[d]]) for d in dofs]
            r.update(q, np.zeros(r.nv))
            up = r.sole_frame(s)[1][:, 2]
            jr = r.jac_point(r.foot[s], np.zeros(3))[1][:, dofs]
            q[at] += np.linalg.lstsq(jr[:2], np.cross(up, [0.0, 0.0, 1.0])[:2], rcond=None)[0]
    return q


def _asked(r, q, cells, share, acc, rng=None):
    """The torques she asks for in this posture, floor and acceleration, each joint giving its share of them. With rng the feet also push
    sideways and twist, which the cells do not feel, in balance over both."""
    r.update(q, np.zeros(r.nv))
    push = r.M @ acc
    side, twist = (np.zeros(2), np.zeros(2)) if rng is None else (rng.normal(0.0, 20.0, 2), rng.normal(0.0, 2.0, 2))
    sides = {"right": (push[:2] / 2 + side, twist[0]), "left": (push[:2] / 2 - side, twist[1])}
    tau = r.h + push
    for s, (n, x) in sm._floor(r, cells).items():
        jp, jr = r.jac_point(r.foot[s], x)
        tau = tau - jp.T @ np.array([*sides[s][0], n]) - jr[2] * sides[s][1]
    return tau[r.act_dofs] / np.array([share.get(n, 1.0) for n in r.actuated])


def test_a_tilted_sensor_is_found_from_the_level_floor_and_her_weight(robot):
    r, q = robot
    q = _level(r, q)
    root, d, still = proto._root_qposadr(r.m), np.radians([0.6, -0.4]), np.zeros(r.nv)
    cells = _under(r, q)
    u = _asked(r, q, cells, {}, still)
    seen = q.copy()
    seen[root + 3:root + 7] = proto._quat_mul(q[root + 3:root + 7], sm.tilt_quat(d))
    tilt, shares, *_ = sm.solve(r, [(0, q, cells, u, still)])
    assert np.degrees(tilt) == pytest.approx([0.0, 0.0], abs=1e-3) and list(shares.values()) == pytest.approx([1.0] * 13, abs=1e-3)
    tilt = sm.solve(r, [(0, seen, cells, u, still)]).tilt
    # one pose cannot tell a tilt from every leg sensor being off the same way; by the PRIORS most of it is the tilt
    assert np.degrees(tilt) == pytest.approx(np.degrees(d), rel=0.15)
    # and her weight being elsewhere, both soles level, is shared with her masses and sensors: 10 mm would be 0.6 deg as a tilt alone
    moved = cells + 637.0 * 0.010 / 4 / (2 * r.sole_half("left")[0]) * np.array([-1, 1, 1, -1])
    assert np.hypot(*np.degrees(sm.solve(r, [(0, q, moved, _asked(r, q, moved, {}, still), still)])[0])) < 0.5


def _poses(r, q0, rng, share, count=40, bend=lambda k, q: q, moving=0.05):
    """Made-up places: level soles, both feet standing, uneven loads; `bend` changes a posture before its
    soles are levelled. -> solve's rows"""
    hinges = [int(r.m.jnt_qposadr[r.m.dof_jntid[d]]) for d in r.act_dofs]
    rows = []
    for k in range(count):
        q = q0.copy()
        q[hinges] += rng.uniform(-0.12, 0.12, len(hinges))
        q = _level(r, bend(k, q))
        cells, acc = _under(r, q, rng), rng.normal(0.0, moving, r.nv)
        assert cells.sum(axis=1).min() > 50.0                                    # both feet stand
        # _under puts her weight under her centre of mass at rest; what speeds her up acts beside it, as _known has it
        rows.append((k, q, cells, _asked(r, q, cells, share, acc, rng), acc))
    return rows


def _shares(r, rng):
    return {n: rng.uniform(0.8, 1.0) for n in r.actuated if sm.measured(n)}


def test_the_shares_come_out_of_torques_floor_and_weight(robot):
    """Made-up poses, floor forces and accelerations: the torques asked for are the real ones over the shares."""
    r, q0 = robot
    rng = np.random.default_rng(5)
    share = _shares(r, rng)
    got = sm.solve(r, _poses(r, q0, rng, share))[1]
    assert set(got) == set(share)
    # what is left is the priors' pull; standing hardly loads hip twist, its prior is all it has
    for n in got:
        assert got[n] == pytest.approx(share[n], abs=0.1 if n.startswith("hip_ier") else 0.02), n


def test_a_joint_sensor_that_is_off_does_not_pass_for_a_weak_hip(robot):
    """Memo 129o's hips were 1.6 % off in the middle body although their torques were known: her leg sensors were 0.1 deg off, and a foot's
    320 N acted 1.5 mm beside where they seemed to. The same made-up poses, seen with the leg sensors off by up to 0.2 deg."""
    r, q0 = robot
    rng = np.random.default_rng(9)
    share = _shares(r, rng)
    legs = [int(r.m.jnt_qposadr[r.m.dof_jntid[r.act_dofs[r.actuated.index(n)]]]) for n in share]
    off, rows = np.radians(rng.uniform(-0.2, 0.2, len(legs))), []
    for k, q, *rest in _poses(r, q0, rng, share):
        q = q.copy()
        q[legs] += off
        rows.append((k, q, *rest))
    got = sm.solve(r, rows)[1]
    assert max(abs(got[n] - share[n]) for n in got if n.startswith(("hip_fe", "knee"))) < 0.02


def test_a_weak_lower_back_comes_out_as_well(robot):
    """Memo 129v: with her hips' strength known and her back's not, 6 of 6 bodies folded at the back as they left a chair: the light pelvis
    sits between both torques. Her back's own sensor is off by 0.2 deg here, which must not pass for a weak back."""
    r, q0 = robot
    rng = np.random.default_rng(31)
    share = {**_shares(r, rng), sm.BACK: 0.84}
    back, rows = _adr(r, sm.BACK), []
    for k, q, *rest in _poses(r, q0, rng, share):
        q = q.copy()
        q[back] += math.radians(0.2)
        rows.append((k, q, *rest))
    found = sm.solve(r, rows)
    assert found.shares[sm.BACK] == pytest.approx(0.84, abs=0.02) and sm.BACK in found.sensors
    assert _worst(found.shares, share, "hip_fe") < 0.02


def _worst(got, share, *joints):
    return max(abs(got[n] - share[n]) for n in got if n.startswith(joints))


def _adr(r, name):
    return int(r.m.jnt_qposadr[r.m.dof_jntid[r.act_dofs[r.actuated.index(name)]]])


def test_a_straight_knee_on_its_stop_does_not_pass_for_a_weak_hip(robot):
    """Practice body 1005 bowed with her left knee straight: its end stop held 0.7 N m that the knee's motor did not, and the left hip came
    out 11 % weaker than it is. Here the stop holds 3 N m in every other place."""
    r, q0 = robot
    rng = np.random.default_rng(11)
    share, knee, col = _shares(r, rng), _adr(r, "knee_left"), r.actuated.index("knee_left")
    low = float(r.m.jnt_range[r.m.dof_jntid[r.act_dofs[col]]][0])

    def bend(k, q):
        q[knee] = low if k % 2 else max(q[knee], low + 0.05)
        return q
    rows = _poses(r, q0, rng, share, bend=bend)
    for k, _, _, u, _ in rows:
        u[col] -= 3.0 * (k % 2)
    assert _worst(sm.solve(r, rows)[1], share, "hip_fe", "knee") < 0.02


def test_a_reading_taken_in_a_jolt_is_left_out(robot):
    """A foot that settles off a bump showed 146 N more than she weighs in one reading."""
    r, q0 = robot
    rng = np.random.default_rng(17)
    share = _shares(r, rng)
    rows = _poses(r, q0, rng, share, count=20)
    want = sm.solve(r, rows)[1]
    k, q, cells, u, acc = rows[3]
    got = sm.solve(r, [*rows, (k, q, cells + 146.0 / 8, u, acc)])[1]
    assert got == want


def test_a_sole_that_sinks_in_under_its_heavier_edge_does_not_pass_for_a_tilt(robot):
    """The floor gives a little: practice bodies' soles tipped 0.0033 deg per N that their outer cells carried more than their inner ones, up
    to 0.7 deg, on a level floor. Taken as level (memo 129r) such a sole's slope went into the tilt and the hips' sensors."""
    r, q0 = robot
    rng = np.random.default_rng(23)
    share, per_n, rows = _shares(r, rng), math.radians(0.0033), []
    for k, level, _, _, acc in _poses(r, q0, rng, share, moving=0.0):
        q = level
        for _ in range(4):                                        # a tipped foot stands elsewhere, so it is loaded a little differently
            cells, q = _under(r, q, np.random.default_rng(k)), level.copy()
            for s, c in zip(proto.SIDES, cells):                  # turned about its own long axis by the ankle's sideways joint
                r.update(level, np.zeros(r.nv))
                turn = r.jac_point(r.foot[s], np.zeros(3))[1][:, r.act_dofs[r.actuated.index(f"ankle_ie_{s}")]] @ r.sole_frame(s)[1][:, 0]
                q[_adr(r, f"ankle_ie_{s}")] += per_n * (c[2] + c[3] - c[0] - c[1]) / turn
        rows.append((k, q, cells, _asked(r, q, cells, share, acc, rng), acc))
    found = sm.solve(r, rows)
    assert np.degrees(found.tilt) == pytest.approx([0.0, 0.0], abs=0.03)
    assert np.degrees(max(abs(v) for v in found.sensors.values())) < 0.05


def test_leg_sensors_and_masses_come_out_too(robot):
    """What she then believes about where her weight is: with her sensors off by up to 0.2 deg and one thigh 10 % heavier than she thinks."""
    r, q0 = robot
    rng = np.random.default_rng(29)
    share, heavier = _shares(r, rng), r.body["thigh_left"]
    legs = [_adr(r, n) for n in share]
    off, true = np.radians(rng.uniform(-0.2, 0.2, len(legs))), r.m.body_mass.copy()
    try:
        r.m.body_mass[heavier] *= 1.1
        r.m.body_subtreemass[:] = _subtree(r.m)
        rows = [(k, q + np.bincount(legs, off, len(q)), *rest) for k, q, *rest in _poses(r, q0, rng, share, moving=0.0)]
        com = _com(r, rows[0][1] - np.bincount(legs, off, len(q0)), r.m.body_mass)
    finally:
        r.m.body_mass[:] = true
        r.m.body_subtreemass[:] = _subtree(r.m)
    found = sm.solve(r, rows)
    q = sm._turned(rows[0][1], proto._root_qposadr(r.m), found.tilt)
    for n, v in found.sensors.items():
        q[_adr(r, n)] -= v
    mass = true.copy()
    for b in range(1, r.m.nbody):
        mass[b] *= 1.0 + found.masses.get(r.m.body(b).name, 0.0)
    before, after = np.linalg.norm(_com(r, rows[0][1], true) - com), np.linalg.norm(_com(r, q, mass) - com)
    assert before > 0.0009 and after < 0.2 * before                # m; the priors keep a little of it


def _subtree(m):
    out = m.body_mass.copy()
    for b in range(m.nbody - 1, 0, -1):
        out[m.body_parentid[b]] += out[b]
    return out


def _com(r, q, mass):
    """Her centre of mass (m, 2) beside the middle of her soles, for these masses."""
    r.update(q, np.zeros(r.nv))
    return ((mass[:, None] * r.d.xipos).sum(axis=0) / mass.sum() - np.mean([r.sole_frame(s)[0] for s in proto.SIDES], axis=0))[:2]


def _spy(torque=5.0):
    m = types.ModuleType("spy")
    m.CONTRACT, m.VERSION, m.seen = "proto/1", "test", []
    m.reset = lambda model, params: setattr(m, "n", len(params["actuated"])) or {"rate_hz": 500.0}
    m.act = lambda obs: m.seen.append(copy.deepcopy(obs)) or np.full(m.n, torque)
    return m


def test_the_right_correction_undoes_tilt_and_weak_legs_and_nothing_else():
    nominal, spy, applied = _spy(), _spy(), []
    keep = lambda out: lambda k, model, data, rec: out.append(data.qfrc_applied.copy())  # noqa: E731
    plain = []
    with pb.judged():
        proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=nominal, on_row=keep(plain))
        first = pb.Body(3, ("strength", "tilt"))
        proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=_spy(), experiment=first.hook())
        deg, to = math.radians(first.drawn["tilt"]["deg"]), math.radians(first.drawn["tilt"]["towards_deg"])
        legs = {n: x for n, x in first.drawn["strength"].items() if sm.measured(n)}
        body = sm.Measured(3, ("strength", "tilt"), 1.0, sm.Found(deg * np.array([-math.sin(to), math.cos(to)]), legs, {}, {}))
        proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=spy, experiment=body.hook(), on_row=keep(applied))
    # `drawn` is rounded to 0.0001 deg, 0.1 deg of direction and 0.0001 of a share
    assert spy.seen[0]["qpos"] == pytest.approx(nominal.seen[0]["qpos"], abs=2e-5)
    assert spy.seen[0]["foot_force"]["left"] == pytest.approx(nominal.seen[0]["foot_force"]["left"], abs=0.02)
    su = proto.setup(SCN, 3, gates=GATES, options=OPTIONS)
    leg = np.array([n in legs for n in su.actuated])
    assert applied[0][su.act_dofs][leg] == pytest.approx(plain[0][su.act_dofs][leg], abs=2e-3)
    rest = np.array([body.drawn["strength"][n] for n in su.actuated])[~leg]
    assert applied[0][su.act_dofs][~leg] == pytest.approx(5.0 * rest, abs=2e-3)
    assert body.name == "body003-self-measured"


def test_she_is_handed_her_leg_sensors_and_masses_as_measured():
    """The joint readings she gets are turned back by what each sensor is off, and the model she balances with weighs what was measured;
    the body that is simulated stays as it is."""
    plain, spy, weighs = _spy(), _spy(), []
    spy.controller = lambda: types.SimpleNamespace(p_stand={"actuated": list(range(spy.n)), "mine": 1})
    first = spy.reset
    spy.reset = lambda model, params: weighs.append((model.body("pelvis").mass[0], float(model.body_subtreemass[1]), params)) or first(model, params)
    found = sm.Found(np.zeros(2), {}, {"knee_left": 0.002}, {"pelvis": 0.1})
    with pb.judged():
        proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=plain)
        proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=spy, experiment=sm.Measured(3, (), 1.0, found).hook())
    su = proto.setup(SCN, 3, gates=GATES, options=OPTIONS)
    knee = int(su.derived.model.joint("knee_left").qposadr[0])
    moved = spy.seen[0]["qpos"] - plain.seen[0]["qpos"]
    assert moved[knee] == pytest.approx(-0.002, abs=1e-9) and np.abs(np.delete(moved, knee)).max() < 1e-9
    (was, all_was, _), (now, all_now, params) = weighs
    assert now == pytest.approx(1.1 * was) and all_now - all_was == pytest.approx(0.1 * was) and params["mine"] == 1


def test_the_load_cells_carry_her_weight_and_where_it_acts():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    spy = _spy(0.0)
    cells = sm.Cells(proto.make_driver(spy, su, {}), su.derived.model, {s: np.ones(4) for s in proto.SIDES})
    proto.simulate(su, cells, duration_s=24 * DT, fall=GATES["common"]["fall"])
    o = spy.seen[-1]
    for s in proto.SIDES:                                  # a sole tilted by up to a degree: cos 1 deg is 0.02 % and sideways force counts sin
        assert o["cells"][s].shape == (4,) and o["cells"][s].sum() == pytest.approx(o["foot_force"][s][2], rel=0.02)
    g = sm.cell_gain(3)
    assert all(np.all(np.abs(x - 1.0) <= sm.CELL_GAIN) for x in g.values()) and not np.array_equal(g["left"], g["right"])
    assert np.array_equal(g["left"], sm.cell_gain(3)["left"]) and np.array_equal(sm.cell_gain(3, 0.0)["left"], np.ones(4))


def test_the_first_look_finds_most_of_a_tilt_error():
    """Body 2's tilt sensor alone is wrong (0.61 deg): the real controller's first look finds it. The cells' 1 % gain
    errors move the centre of pressure by up to about 1 mm, 0.06 deg over the metre her centre of mass is up; twice that is allowed."""
    body = pb.Body(2, ("tilt",))
    did, rows, robot = sm.look(2, ("tilt",), 1.0, np.zeros(2), {}, sm.plan()[:1], GATES, OPTIONS)
    tilt, shares, *_ = sm.solve(robot, rows)
    with pb.judged():
        proto.run_case(SHORT, 2, SCN, gates=GATES, options=OPTIONS, controller=_spy(), experiment=body.hook())
    deg, to = body.drawn["tilt"]["deg"], math.radians(body.drawn["tilt"]["towards_deg"])
    assert did == {"outcome": "completed", "steps": 0, "places": 2, "simulated_s": pytest.approx(sm.places(sm.plan()[:1])[-1][2], abs=0.01)}
    assert deg > 0.5 and np.degrees(tilt) == pytest.approx(deg * np.array([-math.sin(to), math.cos(to)]), abs=0.12)
    assert len(shares) == 13 and sm.BACK in shares


def test_the_set_measures_each_body_once_and_counts(tmp_path):
    calls, store = [], tmp_path / "m.jsonl"

    def one(b, kinds, scale):
        calls.append(b)
        return {"body": b, "missed": 0, "rounds": [{"outcome": "fell" if b == 2 else "completed", "steps": 0, "places": 12, "simulated_s": 32.0}],
                "tilt": [math.radians(0.5), 0.0], "shares": {**{f"{k}_{s}": 0.9 for k in sm.LEGS for s in proto.SIDES}, sm.BACK: 0.9},
                "sensors": {"knee_left": math.radians(0.1)}, "masses": {"pelvis": 0.05}}
    sm.measure_set(pb.KINDS, 1.0, [0, 1], jobs=1, store=store, one=one)
    found = sm.measure_set(pb.KINDS, 1.0, [0, 1, 2], jobs=1, store=store, one=one)
    assert calls == [0, 1, 2] and list(found) == [0, 1, 2]
    true = {**{f"{k}_{s}": 0.9 if s == "left" else 0.8 for k in sm.LEGS for s in proto.SIDES}, sm.BACK: 0.87}

    def job(w):
        return {"task": w[1], "body": w[0], "case": w[2]["id"], "outcome": "completed", "handled": 1, "ended_at_s": None, "simulated_s": 9.0,
                "broken_rules": [], "mean_speed_mps": None, "drawn": {"strength": true}, "wall_s": 1.0, "controller": None}
    rows = pb.run_set(bodies=[0, 1, 2], jobs=1, job=job)
    res = sm.build_result(found, rows, pb.KINDS, 1.0, [0, 1, 2], list(pb.TASKS), {"harness": {}})
    assert res["set"] == "all-self-measured" and res["schema"] == pb.SCHEMA and res["handled"]["circle"] == 3
    assert res["share_errors"]["knee"] == {"mean": 0.05, "sd": 0.05, "worst": 0.1} and res["bodies_that_fell_measuring"] == 1
    assert res["share_errors"][sm.BACK] == {"mean": 0.03, "sd": 0.0, "worst": 0.03}
    assert res["bodies"][1]["measured"]["tilt_deg"] == [0.5, 0.0] and res["bodies"][1]["measured"]["sensors_deg"] == {"knee_left": 0.1}
    assert res["bodies"][1]["measured"]["masses"] == {"pelvis": 0.05}


def test_an_error_in_one_run_is_reported():
    found = {0: {"body": 0, "tilt": [0.0, 0.0], "shares": {}, "sensors": {}, "masses": {}}}
    bad = sm.Job(found)((0, "walk-0p5", {"id": "x", "milestone": "no-such", "kind": "walk"}, pb.KINDS, 1.0, GATES, OPTIONS))
    assert bad["outcome"] == "error" and bad["handled"] == 0 and bad["error"]


def test_fy_proto_selfmeasure_is_wired_and_touches_no_gate_or_part_a_input(capsys):
    assert '"selfmeasure"' in (REPO / "tools" / "fy" / "cli.py").read_text(encoding="utf-8")
    mine = "sim/scripts/protoselfmeasure.py"
    gate_inputs = {p for m in ("stand", "walk-1p4") for ps in pr.input_files(m, ["wbc"], REPO, proto.load_scenario(m)).values() for p in ps}
    assert mine not in gate_inputs and mine not in pb.inputs()["harness"] and mine in sm.inputs()["harness"]
    assert sm.main(["--bodies", "0-3"]) == 2 and "whole set" in capsys.readouterr().err


@pytest.mark.parametrize("path", sorted((REPO / "sim" / "benchmarks").glob("proto_bodies_*-self-measured.json")), ids=lambda p: p.stem)
def test_a_committed_set_names_what_every_body_measured(path):
    r = json.loads(path.read_text(encoding="utf-8"))
    assert r["count"] == pb.COUNT and all(b["measured"]["rounds"] and len(b["measured"]["tilt_deg"]) == 2 for b in r["bodies"])
    assert set(r["share_errors"]) == {*sm.LEGS, sm.BACK}


@pytest.mark.parametrize("place, trimmed", [((3.0, (0.0, 0.0, 0.0)), False), ((35.0, (0.0, 0.055, 0.0)), False), ((3.0, sm.BOWS[0]), True)])
def test_her_weight_is_trimmed_against_drift_in_the_bows_only(place, trimmed):
    """Trimmed in the deep crouch too, practice body 1005 fell in the third place."""
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    module = proto.simrun.load_controller(SCN["controller"], None)
    routine = sm.Routine(module, [place])
    proto.make_driver(routine, su, SCN["params"])
    half = np.array([0.0, 0.0, 0.5 * su.derived.model.body_mass.sum() * 9.81])
    o = {"qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "foot_force": {s: half.copy() for s in proto.SIDES}, "command": (0.0, 0.0, 0.0),
         "cells": {s: np.full(4, half[2] / 4) for s in proto.SIDES}}
    routine.act({**o, "t": 0.0})
    routine.home = routine.home + 0.05                      # she stands 5 cm beside where she wants to be
    for k in range(5):
        routine.act({**o, "t": routine.places[1][0] + 0.002 * k})
    assert (np.linalg.norm(routine.trim) > 1e-4) == trimmed


def test_once_a_foot_has_moved_she_straightens_up_and_is_left_where_she_stands():
    """She used to go on with the round after a step, her weight aimed at places around where she had stood: practice body 1001 fell of it
    in the bows. Target: knees and trunk go back to how she stands, her balance is the controller's own, nothing is measured."""
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    module = proto.simrun.load_controller(SCN["controller"], None)
    routine = sm.Routine(module, [(3.0, (0.0, 0.04, 10.0))])
    proto.make_driver(routine, su, SCN["params"])
    half = np.array([0.0, 0.0, 0.5 * su.derived.model.body_mass.sum() * 9.81])
    o = {"qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "foot_force": {s: half.copy() for s in proto.SIDES}, "command": (0.0, 0.0, 0.0),
         "cells": {s: np.full(4, half[2] / 4) for s in proto.SIDES}}
    c, (_, hold, end, *_) = module.controller(), routine.places[1]
    routine.act({**o, "t": 0.0})
    for k in range(20):
        routine.act({**o, "t": hold + 0.002 * k})
    bow, rows, sideways = routine.bow, len(routine.log), c.ref["com"][:2] - routine.home
    # she has not moved, so the place aimed at runs ahead of the 4 cm by what is missing, at TRIM_PER_S
    assert bow == pytest.approx(20 * 0.002 * sm.BOW_RATE_DEG_S) and rows == 20 and np.linalg.norm(sideways) == pytest.approx(0.04 * (1 + sm.TRIM_PER_S * 20 * 0.002), rel=0.02)
    c.stepper.steps = 1
    routine.act({**o, "t": hold + 0.05})
    assert routine.bow < bow and len(routine.log) == rows and np.linalg.norm(c.ref["com"][:2] - routine.home - sideways) > 0.02
