"""
`fy proto bodies` (sim/scripts/protobodies.py, Part A of the first learning stage): each error changes what it says and nothing else, the
controller is never told, a body is the same body everywhere, and the set's result is counted right. Report only: nothing here is a gate.

The simulations here are a few control steps of a stub, or half a second of the real controller. Tolerances are rounding, or say why.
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
import protoexperiment as ex  # noqa: E402
import protoresult as pr  # noqa: E402

GATES, OPTIONS = proto.load_gates(), proto.load_options()
DT = float(OPTIONS["timestep_s"])
SCN = proto.load_scenario("stand")
SHORT = {"id": "short", "milestone": "stand", "kind": "stand", "held_out": False, "duration_s": 24 * DT}


def _spy(torque=0.5):
    m = types.ModuleType("spy")
    m.CONTRACT, m.VERSION, m.seen = "proto/1", "test", []

    def reset(model, params):
        m.model, m.params, m.n = model, dict(params), len(params["actuated"])
        return {"rate_hz": 500.0}

    def act(obs):
        m.seen.append(copy.deepcopy(obs))
        return np.full(m.n, torque)
    m.reset, m.act = reset, act
    return m


def _run(kinds, body=3, scale=1.0, case=SHORT, spy=None, on_row=None):
    b, spy = pb.Body(body, tuple(kinds), scale), spy or _spy()
    with pb.floor():
        r = proto.run_case(case, body, b.scenario(SCN), gates=GATES, options=OPTIONS, controller=spy, experiment=b.hook(), on_row=on_row)
    return r, spy, b


def _nominal(body=3):
    return proto.setup(SCN, body, gates=GATES, options=OPTIONS)


def test_a_draw_depends_on_the_body_the_kind_and_the_name_alone():
    assert pb.unit(17, "mass", "thorax") == pb.unit(17, "mass", "thorax")
    draws = {pb.unit(b, k, n) for b in range(100) for k in ("mass", "strength") for n in ("thorax", "pelvis")}
    assert len(draws) == 400 and min(draws) >= 0.0 and max(draws) < 1.0
    # 400 uniform draws average 0.5 within 0.0144 (one standard error); five of those is far past chance
    assert abs(np.mean(list(draws)) - 0.5) < 5 * 0.0145


def test_with_every_error_off_it_is_the_gates_own_run():
    r, _, b = _run(())
    base = proto.run_case(SHORT, 3, SCN, gates=GATES, options=OPTIONS, controller=_spy())
    assert np.array_equal(r["trace"]["q"], base["trace"]["q"]) and np.array_equal(r["trace"]["tau"], base["trace"]["tau"])
    assert b.drawn == {} and b.scenario(SCN) == SCN
    assert _run(pb.KINDS, scale=0.0)[2].drawn == {}


def test_masses_change_in_the_plant_only_and_stay_in_range():
    r, spy, b = _run(("mass",))
    plant, told, nominal = r["setup"].derived.model, spy.model, _nominal().derived.model
    assert np.array_equal(told.body_mass, nominal.body_mass)
    f = plant.body_mass[1:] / nominal.body_mass[1:]
    assert 0.8 <= f.min() < 1.0 < f.max() <= 1.2 and len(set(np.round(f, 9))) == len(f)
    assert np.allclose(plant.body_inertia[1:] / nominal.body_inertia[1:], f[:, None], rtol=1e-12)
    assert len(b.drawn["mass"]) == len(f) and np.array_equal(plant.body_ipos, nominal.body_ipos)
    # twice as wrong is twice as far from 1, for the same body
    f2 = _run(("mass",), scale=2.0)[0]["setup"].derived.model.body_mass[1:] / nominal.body_mass[1:]
    assert np.allclose(f2 - 1, 2 * (f - 1), atol=1e-12)


def test_a_weak_joint_gives_a_share_of_what_is_asked():
    r, spy, b = _run(("strength",))
    share = np.array(list(b.drawn["strength"].values()))
    j = [r["trace"]["joints"].index(n) for n in b.drawn["strength"]]
    assert np.allclose(r["trace"]["tau"][-1][j], 0.5 * share, atol=1e-4) and 0.8 <= share.min() < share.max() <= 1.0


def test_the_delay_is_two_to_four_ms_and_she_is_told_four():
    real = [pb.Body(b).real_delay_s(DT) for b in range(100)]
    assert min(real) >= 0.002 - 1e-12 and max(real) <= 0.004 + 1e-12 and len(set(real)) == 9          # 2 to 4 ms in steps of 0.25
    r, spy, b = _run(("delay",))
    assert spy.params["torque_delay_s"] == 0.004 and "torque_delay_s" not in (SCN["params"] or {}) or SCN["params"].get("torque_delay_s", 0.0) == 0.0
    tau = np.abs(r["trace"]["tau"]).max(axis=1)
    assert int(np.argmax(tau > 0)) == round(b.real_delay_s(DT) / DT)


def test_friction_is_lowered_on_both_sides_of_the_contact():
    r, _, b = _run(("friction",))
    got = set(ex.foot_floor_friction(r["setup"].derived.model))
    assert len(got) == 1 and abs(got.pop() - b.drawn["friction"]) < 1e-4 and 0.5 <= b.drawn["friction"] <= 1.0
    assert set(ex.foot_floor_friction(_run(("friction", "bumps"))[0]["setup"].derived.model)) == set(ex.foot_floor_friction(r["setup"].derived.model))


def test_the_angle_sensors_are_off_and_the_loaded_foot_is_where_it_is():
    r, spy, b = _run(("joint_angle",))
    su = _nominal()
    seen = spy.seen[0]
    hinges = proto.simrun._hinges(su.derived.model)
    off = {h["name"]: math.degrees(seen["qpos"][h["qpos"]] - su.data.qpos[h["qpos"]]) for h in hinges}
    assert all(abs(off[n] - v) < 1e-4 for n, v in b.drawn["joint_angle_deg"].items()) and 0.05 < max(map(abs, off.values())) <= 0.25
    # the soles, by the controller's own reckoning, sit on average where they are
    true, says = _soles(su.derived.model, su.data.qpos), _soles(su.derived.model, seen["qpos"])
    load = np.array([seen["foot_force"][s][2] for s in proto.SIDES])
    assert np.allclose((load / load.sum()) @ true, (load / load.sum()) @ says, atol=1e-9)
    assert not np.allclose(seen["qpos"][:3], su.data.qpos[:3], atol=1e-5)
    assert np.allclose(r["trace"]["q"][0], [su.data.qpos[h["qpos"]] for h in hinges])                 # the plant is not touched


def _soles(model, qpos):
    import mujoco as mj
    d = mj.MjData(model)
    d.qpos[:] = qpos
    mj.mj_kinematics(model, d)
    return np.array([d.geom_xpos[proto.sole_geom(model, s)] for s in proto.SIDES])


def test_the_tilt_sensor_leans_the_way_it_says():
    _, spy, b = _run(("tilt",))
    su, r = _nominal(), proto._root_qposadr(_nominal().derived.model)
    up_true, up_says = (proto._quat_rot(q[r + 3:r + 7], np.array([0.0, 0.0, 1.0])) for q in (su.data.qpos, spy.seen[0]["qpos"]))
    lean = up_says - up_true
    assert abs(math.degrees(math.acos(min(1.0, float(up_true @ up_says)))) - b.drawn["tilt"]["deg"]) < 1e-3 and 0.0 < b.drawn["tilt"]["deg"] <= 0.8
    assert abs((math.degrees(math.atan2(lean[1], lean[0])) - b.drawn["tilt"]["towards_deg"] + 180) % 360 - 180) < 1.0      # she stands upright to a degree
    f = spy.seen[0]["foot_force"]["left"]
    assert abs(np.linalg.norm(f) - np.linalg.norm(_run(())[1].seen[0]["foot_force"]["left"])) < 1e-9


def test_the_bumpy_floor_has_its_range_everywhere_but_under_the_start():
    h = pb.heights(5, 0.010)
    assert abs(h.max() - 0.005) < 1e-4 and abs(h.min() + 0.005) < 1e-4
    x, y = np.linspace(*pb.FLOOR_X, h.shape[1]), np.linspace(*pb.FLOOR_Y, h.shape[0])
    far = np.hypot(*np.meshgrid(x, y))
    assert np.abs(h[far <= pb.FLAT_START_M]).max() == 0.0
    # any 2 m x 2 m patch spans most of the range, and no slope between neighbours is a step (10 mm on 0.1 m would be one)
    assert min(np.ptp(h[10:30, i:i + 20]) for i in range(60, 340, 20)) > 0.0080
    assert np.abs(np.diff(h, axis=1)).max() / pb.FLOOR_CELL_M < 0.08
    assert not np.array_equal(h, pb.heights(6, 0.010))


def test_the_bumpy_floor_counts_as_floor_and_carries_her():
    r, spy, b = _run(("bumps",))
    model, nominal = r["setup"].derived.model, _nominal().derived.model
    assert model.nhfield == 1 and spy.model.nhfield == 0 and 0.0 < b.drawn["bumps_mm"] <= 10.0
    assert np.array_equal(model.body_mass, nominal.body_mass) and model.opt.timestep == nominal.opt.timestep and model.nv == nominal.nv
    fz = sum(r["trace"]["feet"][s]["fz"] for s in proto.SIDES)
    assert not r["trace"]["other_floor"].any() and r["outcome"] == "completed"
    flat = _run(())[0]
    # the same weight on the same flat patch of floor: the height field's contacts are solved with other points, so only to 5 %
    assert np.allclose(fz[4:], sum(flat["trace"]["feet"][s]["fz"] for s in proto.SIDES)[4:], rtol=0.05)
    assert proto.Recorder is not pb.BumpyRecorder


def test_kinds_and_set_names():
    assert pb.parse_kinds() == pb.KINDS and pb.parse_kinds(only="tilt,mass") == ("mass", "tilt")
    assert pb.set_name(pb.KINDS, 1.0) == "all" and pb.set_name(("mass",), 1.5) == "only-mass-x1p5"
    assert pb.set_name(pb.parse_kinds(without="joint_angle"), 1.0) == "without-joint-angle" and pb.set_name((), 1.0) == "none"
    with pytest.raises(proto.ProtoError):
        pb.parse_kinds(only="masses")


def _stub(args):
    number, task, case, *_ = args
    fell = number == 1 and case["id"] == "push-090-1p00" or number == 0 and task == "circle"
    return {"task": task, "body": number, "case": case["id"], "outcome": "fell" if fell else "completed", "handled": int(not fell),
            "ended_at_s": 6.5 if fell else None, "simulated_s": 9.0, "broken_rules": [], "mean_speed_mps": None, "drawn": {"friction": 0.7},
            "wall_s": 1.0, "controller": {"name": "wbc", "version": "x", "rate_hz": 500.0}}


def test_the_set_counts_bodies_and_goes_on_where_it_stopped(tmp_path):
    store, calls = tmp_path / "s.jsonl", []

    def job(w):
        calls.append(w[0])
        return _stub(w)
    pb.run_set(bodies=[0], jobs=1, job=job, store=store)
    assert len(calls) == 7                                              # two walks, one circle, four shoves
    rows = pb.run_set(bodies=[0, 1, 2], jobs=1, job=job, store=store)
    assert len(calls) == 21 and calls[7:] == [1] * 7 + [2] * 7
    res = pb.build_result(rows, pb.KINDS, 1.0, [0, 1, 2], list(pb.TASKS), {"harness": {}})
    assert res["handled"] == {"walk-0p5": 3, "walk-1p4": 3, "circle": 2, "shoves": 2} and res["handled_all_tasks"] == 1
    assert res["complete"] == 0 and res["schema"] == "proto-bodies/1" and res["bodies"][1]["tasks"]["shoves"]["runs"][1]["ended_at_s"] == 6.5
    assert [c["case"] for c in rows[:7]] == ["walk-0p5", "walk-1p4", "circle-left", *pb.SHOVE_CASES] and rows[9]["case"] == "circle-right"


def test_an_error_in_one_run_is_reported_and_not_kept(tmp_path):
    bad = pb._job((0, "walk-0p5", {"id": "x", "milestone": "no-such", "kind": "walk"}, pb.KINDS, 1.0, GATES, OPTIONS))
    assert bad["outcome"] == "error" and bad["handled"] == 0 and bad["error"]


def test_part_of_the_set_is_refused_the_tracked_file(capsys):
    assert pb.main(["--bodies", "0-3"]) == 2 and "whole set" in capsys.readouterr().err


def test_fy_proto_bodies_is_wired_and_touches_no_gate_input():
    assert '"bodies"' in (REPO / "tools" / "fy" / "cli.py").read_text(encoding="utf-8")
    gate_inputs = {p for m in ("stand", "walk-1p4") for ps in pr.input_files(m, ["wbc"], REPO, proto.load_scenario(m)).values() for p in ps}
    assert "sim/scripts/protobodies.py" not in gate_inputs and "sim/scripts/protobodies.py" in pb.inputs()["harness"]


def _committed():
    return sorted((REPO / "sim" / "benchmarks").glob("proto_bodies_*.json"))


@pytest.mark.parametrize("path", _committed(), ids=lambda p: p.stem)
def test_a_committed_set_is_whole_and_its_counts_add_up(path):
    r = json.loads(path.read_text(encoding="utf-8"))
    assert r["schema"] == pb.SCHEMA and r["complete"] == 1 and r["dev"] == 0 and r["count"] == len(r["bodies"]) == pb.COUNT
    for t, n in r["handled"].items():
        assert n == sum(b["tasks"][t]["handled"] for b in r["bodies"])
        assert all(b["tasks"][t]["handled"] == int(all(x["outcome"] == "completed" for x in b["tasks"][t]["runs"])) for b in r["bodies"])
    assert not any(x["outcome"] == "error" for b in r["bodies"] for t in b["tasks"].values() for x in t["runs"])


def test_a_ray_from_above_meets_the_floor_at_the_height_drawn():
    import mujoco as mj
    su = _nominal()
    h = pb.heights(5, 0.010)
    m = pb.bumpy_model(su, h)
    d = mj.MjData(m)
    mj.mj_forward(m, d)
    for i, j in ((12, 80), (60, 200), (33, 341)):                       # grid points well away from her: y is the row, x the column
        p = np.array([pb.FLOOR_X[0] + j * pb.FLOOR_CELL_M, pb.FLOOR_Y[0] + i * pb.FLOOR_CELL_M, 1.0])
        hit = 1.0 - mj.mj_ray(m, d, p, np.array([0.0, 0.0, -1.0]), None, 1, -1, np.zeros(1, dtype=np.int32))
        assert abs(hit - h[i, j]) < 1e-6
