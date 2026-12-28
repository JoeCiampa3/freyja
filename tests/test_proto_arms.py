"""
`fy proto arms` (sim/scripts/protoarms.py): a movement has the peak speed it is named by, ends where it says and comes back, the lead gives
the controller's own spring and damper the movement's acceleration, and what is measured is what the trace holds. Report only: nothing
here is a gate. One short simulation (the slowest check, a few seconds); tolerances are the grid's, or say why.
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import protoarms as pa  # noqa: E402
import protoresult as pr  # noqa: E402

HANGING = {f"{j}_right": 0.0 for j in pa.JOINTS}


@pytest.mark.parametrize("speed", pa.SPEEDS)
@pytest.mark.parametrize("move", pa.MOVES)
def test_the_fastest_joint_has_the_named_speed(move, speed):
    w = pa.Wanted(move, speed, HANGING)
    assert math.degrees(np.abs(w.qd).max()) == pytest.approx(speed, rel=0.02)      # the wave's growing envelope adds up to 2 %


@pytest.mark.parametrize("move", pa.MOVES)
def test_a_movement_reaches_its_pose_holds_it_and_comes_back(move):
    w = pa.Wanted(move, 222.0, HANGING)
    pose = [math.radians(pa.MOVES[move]["pose"].get(j, 0.0)) for j in pa.JOINTS]
    for at in (w.at_s + w.stroke_s, w.back_s):
        assert w._at(w.q, at) == pytest.approx(pose, abs=1e-3)
    for at in (0.0, w.at_s, w.end_s, w.stop_s):
        assert w._at(w.q, at) == pytest.approx([0.0] * 4, abs=1e-3)
    assert set(w(w.at_s)) == set(w.names) == {f"{j}_right" for j in proto.ARM_JOINTS}


@pytest.mark.parametrize("move", pa.MOVES)
def test_every_pose_is_inside_the_joints_ranges_and_short_of_the_shoulders_line(move):
    import mujoco as mj
    m = mj.MjModel.from_xml_path(str(proto.simrun.MODEL_FILE))
    w = pa.Wanted(move, 332.0, HANGING)
    for i, n in enumerate(w.names):
        lo, hi = np.degrees(m.jnt_range[mj.mj_name2id(m, mj.mjtObj.mjOBJ_JOINT, n)])
        q = np.degrees(w.q[:, i])
        assert lo <= q.min() and q.max() <= hi, n
    line = 90.0 - float(pa.scenario(False)["params"]["arm_line_deg"])
    assert np.degrees(np.abs(w.q[:, pa.JOINTS.index("shoulder_aa")])).max() < line


def test_the_lead_gives_the_spring_and_damper_the_movements_acceleration():
    """A joint that obeys q'' = kp (told - q) + kd (told' - q') (the controller's law for a commanded arm) follows the movement itself
    when it is told the lead, and trails by several degrees when it is not."""
    kp, kd = 60.0, 15.0
    off = {}
    for lead in (True, False):
        w = pa.Wanted("reach", 332.0, HANGING, kp=kp, kd=kd, lead=lead)
        told, rate = w.told, pa._diff(w.told, pa.GRID_S)
        q, qd, worst = w.q[0].copy(), np.zeros(4), 0.0
        for i in range(len(w.t)):
            worst = max(worst, np.abs(q - w.q[i]).max())
            qd = qd + pa.GRID_S * (kp * (told[i] - q) + kd * (rate[i] - qd))
            q = q + pa.GRID_S * qd
        off[lead] = math.degrees(worst)
    assert off[True] < 0.2 and off[False] > 8.0             # 0.2: the half millisecond grid at 332 deg/s


def test_measure_reads_the_trace():
    w = pa.Wanted("reach", 222.0, HANGING)
    t = np.arange(0.0, w.stop_s + 1.0, 0.00025)
    q = np.array([np.interp(t, w.t, w.q[:, j]) for j in range(4)]).T
    qd = np.array([np.interp(t, w.t, w.qd[:, j]) for j in range(4)]).T
    trace = {"t": t, "joints": list(w.names), "q": q, "qd": qd, "tau": np.full_like(q, -3.0), "com_xy": np.c_[0.001 * t, 0.0 * t], "trunk_pitch": 0.0 * t}
    trace["tau"][t > w.stop_s] = 99.0                       # the walk's own stop, after the movement, is not the movement's
    got = pa.measure(trace, w)
    fe = got["joints"]["shoulder_fe"]
    assert fe["torque_peak_nm"] == fe["torque_held_20ms_nm"] == fe["torque_holding_nm"] == pytest.approx(3.0)
    assert fe["speed_peak_deg_s"] == pytest.approx(math.degrees(np.abs(w.qd[:, 0]).max()), rel=1e-6)
    assert fe["acceleration_peak_deg_s2"] == pytest.approx(math.degrees(np.abs(w.qdd[:, 0]).max()), rel=0.01)      # over 10 ms
    assert fe["power_braking_peak_w"] == pytest.approx(3.0 * qd[:, 0].max()) and fe["power_peak_w"] == pytest.approx(3.0 * -qd[:, 0].min())
    assert fe["off_the_movement_deg"] < 1e-6
    assert got["com_travel_mm"] == pytest.approx([w.stop_s - w.at_s, 0.0], abs=0.01)


def test_worst_takes_the_largest_over_the_seeds_and_counts_the_clean_runs():
    joints = lambda x: {j: {"torque_peak_nm": x, "torque_holding_nm": None} for j in pa.JOINTS}  # noqa: E731
    row = {"move": "side", "speed_deg_s": 110.0, "kg": 0.0, "stroke_s": 1.4, "wave_hz": 0.0, "outcome": "completed"}
    rows = [{**row, "seed": 0, "broken_rules": [], "joints": joints(2.0), "com_travel_mm": [1.0, 5.0], "hand_speed_peak_m_s": 1.0},
            {**row, "seed": 1, "broken_rules": ["fall"], "outcome": "fell", "joints": joints(3.0), "com_travel_mm": [2.0, 4.0], "hand_speed_peak_m_s": 0.9}]
    w, = pa.worst(rows)
    assert (w["runs"], w["kept_every_rule"], w["stayed_up"]) == (2, 1, 1)
    assert w["joints"]["elbow"] == {"torque_peak_nm": 3.0, "torque_holding_nm": None} and w["com_travel_mm"] == [2.0, 5.0]


def test_she_brings_her_hand_to_her_face_and_stays_standing(tmp_path):
    """The shortest movement, simulated: every standing rule holds, the arm is on the movement and the replay fits the full model."""
    r = pa.run_one("face", 332.0, 0.0, replay=tmp_path / "x.npz")
    assert r["outcome"] == "completed" and r["broken_rules"] == []
    assert max(v["off_the_movement_deg"] for v in r["joints"].values()) < 4.0       # 2 measured: a hanging arm rests 1.5 deg inside its stop
    assert r["joints"]["elbow"]["speed_peak_deg_s"] == pytest.approx(332.0, rel=0.03)
    with np.load(tmp_path / "x.npz") as z:
        import mujoco as mj
        assert z["qpos"].shape == (len(z["t"]), mj.MjModel.from_xml_path(str(proto.simrun.MODEL_FILE)).nq)
    json.dumps(r)


def test_less_than_the_whole_set_is_not_written_as_the_result(capsys):
    assert pa.main(["--moves", "reach"]) == 2 and pa.main(["--moves", "juggle", "--dev"]) == 2


def test_fy_proto_arms_is_wired_and_touches_no_gate_input():
    assert '"arms"' in (REPO / "tools" / "fy" / "cli.py").read_text(encoding="utf-8")
    mine = "sim/scripts/protoarms.py"
    gate_inputs = {p for m in ("stand", "walk-0p5") for ps in pr.input_files(m, ["wbc"], REPO, proto.load_scenario(m)).values() for p in ps}
    assert mine not in gate_inputs and all(mine in pa.inputs(w)["harness"] for w in (False, True))


@pytest.mark.parametrize("path", sorted((REPO / "sim" / "benchmarks").glob("proto_arms*.json")), ids=lambda p: p.stem)
def test_a_committed_result_is_the_whole_set_and_its_worst_is_its_runs(path):
    r = json.loads(path.read_text(encoding="utf-8"))
    assert (r["schema"], r["complete"], r["dev"], r["lead"]) == (pa.SCHEMA, 1, 0, 1)
    assert len(r["runs"]) == 3 * len(pa.MOVES) * len(pa.SPEEDS) * len(pa.LOADS)
    assert json.loads(json.dumps(pa.worst(r["runs"]))) == r["worst"]
