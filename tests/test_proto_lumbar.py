"""
Experiment E4, the lumbosacral joint rigid against free (sim/scripts/protolumbar.py, controller prototype brief 1 section 8).
No walk is simulated here: the arms are checked on the derived model, the numbers on small hand-made traces, the result file on
stub runs.
"""
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for p in ("sim/scripts", "tools"):
    if str(REPO / p) not in sys.path:
        sys.path.insert(0, str(REPO / p))

import proto                # noqa: E402
import protogate            # noqa: E402
import protolumbar as pl    # noqa: E402
import protometrics as pm   # noqa: E402
import protoresult as pr    # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()


def _setup(arm):
    return proto.setup(proto.load_scenario("walk-1p4"), 0, gates=pl.arm_gates(GATES, arm), options=OPTIONS)


def test_the_rigid_arm_locks_the_three_lumbosacral_joints_and_nothing_else():
    free, rigid = _setup("free"), _setup("rigid")
    assert set(rigid.derived.locked) - set(free.derived.locked) == set(pl.LUMBAR) and set(free.derived.locked) < set(rigid.derived.locked)
    assert [j for j in free.actuated if j not in rigid.actuated] == list(pl.LUMBAR)
    assert free.derived.model.nv - rigid.derived.model.nv == 3
    assert float(free.derived.model.body_mass.sum()) == pytest.approx(float(rigid.derived.model.body_mass.sum()), rel=1e-12)
    # held at the angle of the start pose, which the noise on the driven joints does not touch
    assert all(np.isfinite(rigid.derived.locked[j]) for j in pl.LUMBAR)


@pytest.mark.parametrize("arms", [{}, {"shoulder_fe_left": 1.5, "elbow_left": 0.1}])
def test_the_controller_runs_with_the_lower_back_held_rigid(arms):
    # the carrying code of M6 leaned her back about a joint that is not there: the experiment stopped on its first control step
    import simrun
    scn = proto.load_scenario("walk-1p4")
    su, ctrl = _setup("rigid"), simrun.load_controller({"name": "wbc"}, None)
    drv = proto.make_driver(ctrl, su, scn["params"])
    sim = proto.simulate(su, drv, duration_s=0.02, arms=(lambda t: dict(arms)) if arms else None)
    assert sim.outcome == "completed" and ctrl.controller().lean == 0.0


def test_the_free_arm_is_the_gates_and_the_gates_are_never_edited():
    before = json.dumps(GATES, sort_keys=True, default=str)
    assert pl.arm_gates(GATES, "free") == GATES and pl.arm_gates(GATES, "free") is not GATES
    pl.arm_gates(GATES, "rigid")
    assert json.dumps(GATES, sort_keys=True, default=str) == before
    with pytest.raises(proto.ProtoError):
        pl.arm_gates(GATES, "loose")


def test_torques_take_the_larger_side_and_leave_out_a_joint_without_torque():
    tr = {"joints": ["knee_right", "knee_left", "lsj_ax", "toe_right"], "t": np.arange(4.0),
          "tau": np.array([[1.0, -5.0, 2.0, 0.0], [3.0, 4.0, -2.0, 0.0], [9.0, 9.0, 9.0, 0.0], [0.0, 0.0, 0.0, 0.0]]),
          "q": np.radians([[0, 0, -3.0, 0], [0, 0, 4.0, 0], [0, 0, 50.0, 0], [0, 0, 0, 0]])}
    rows = np.array([True, True, False, False])
    got = pl.torques(tr, rows)
    assert set(got) == {"knee", "lsj_ax"} and got["knee"]["peak_nm"] == 5.0
    assert got["knee"]["rms_nm"] == pytest.approx(np.sqrt((25 + 16) / 2)) and got["lsj_ax"] == {"peak_nm": 2.0, "rms_nm": 2.0}
    assert pl.motion(tr, rows) == {"lsj_ax": pytest.approx(7.0)}
    assert pl.torques(tr, np.zeros(4, dtype=bool)) == {} and pl.motion(tr, np.zeros(4, dtype=bool)) == {}


def _stub(args):
    arm, seed, scenario, gates, options = args
    rigid = arm == "rigid"
    ok = not (rigid and seed == 2)
    tau = {"knee": {"peak_nm": 60.0 + seed, "rms_nm": 20.0}} if not rigid else {"knee": {"peak_nm": 66.0 + 1.1 * seed, "rms_nm": 25.0}}
    if not rigid:
        tau["lsj_ax"] = {"peak_nm": 33.0, "rms_nm": 10.0}
    return {"arm": arm, "seed": seed, "outcome": "completed" if ok else "fell", "passed": int(ok),
            "findings": [pm.finding("mean_speed", ok, 1.34 if ok else None, [1.33, 1.47], "m/s"), pm.finding("fall", ok, int(not ok), 0, "fell")],
            "torque": tau, "lumbar_range_deg": {} if rigid else {j: 5.0 + seed for j in pl.LUMBAR},
            "locked": sorted(pl.arm_gates(gates, arm)["common"]["joints"]["locked"]), "numerics": {"timestep_s": 0.00025}, "controller": {"name": "wbc", "version": "4", "rate_hz": 500.0}}


def test_the_result_holds_both_arms_and_the_medians_beside_each_other(tmp_path):
    r = pl.compare([0, 1, 2], jobs=1, gates=GATES, options=OPTIONS, job=_stub)
    assert (r["schema"], r["experiment"], r["complete"], r["dev"], r["milestone"]) == ("proto-lumbar/1", "E4", 1, 0, "walk-1p4")
    assert [(x["arm"], x["seed"]) for x in r["runs"]] == [("free", 0), ("free", 1), ("free", 2), ("rigid", 0), ("rigid", 1), ("rigid", 2)]
    s = r["summary"]
    assert (s["free"]["passed"], s["rigid"]["passed"]) == (3, 2) and s["free"]["torque"]["knee"]["peak_nm"] == 61.0
    assert s["rigid_over_free"]["knee"] == {"peak_nm": pytest.approx(1.1), "rms_nm": pytest.approx(1.25)} and "lsj_ax" not in s["rigid_over_free"]
    assert s["free"]["lumbar_range_deg"]["lsj_ax"] == 6.0 and s["rigid"]["lumbar_range_deg"] == {} and s["rigid"]["cadence"] is None
    assert set(pl.LUMBAR) <= set(r["locked_joints"]["rigid"]) and not set(pl.LUMBAR) & set(r["locked_joints"]["free"])
    assert "sim/scripts/protolumbar.py" in r["inputs"]["harness"] and "sim/scenarios/proto/walk-1p4.yaml" in r["inputs"]["scenarios"]
    pl.print_result(r, say=lambda _: None)
    d = tmp_path / "sim" / "benchmarks"
    d.mkdir(parents=True)
    pr.write(r, d / "proto_lumbar.json")
    text = (d / "proto_lumbar.json").read_text(encoding="utf-8")
    assert str(REPO) not in text and not re.search(r"20\d\d-\d\d-\d\d|\d\d:\d\d:\d\d|wall_s", text)
    assert protogate.result_files(tmp_path) == []                 # `fy proto status` does not take it for a gate's result
    assert pl.compare([1], jobs=1, gates=GATES, options=OPTIONS, job=_stub, dev=True)["complete"] == 0


def test_the_command_line(capsys):
    from fy import cli
    with pytest.raises(SystemExit) as e:
        cli.run_proto(REPO, ["lumbar", "--help"])
    assert e.value.code == 0 and "E4" in capsys.readouterr().out
    assert pl.main(["--seeds", "0"]) == 2 and "--dev" in capsys.readouterr().err
