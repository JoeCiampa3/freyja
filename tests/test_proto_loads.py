"""
The controller prototype's load table (sim/scripts/protoloads.py, `fy proto loads`, memo 129m).
"""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
if str(REPO / "sim" / "scripts") not in sys.path:
    sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import protogate  # noqa: E402
import protoloads  # noqa: E402

PARAMS = {t: proto.load_scenario(t)["params"] for t, _ in protoloads.TASKS}


def _load(held, peak):
    return {"torque_held_20ms_nm": held, "torque_peak_nm": peak, "torque_rms_nm": 1.0, "speed_peak_rad_s": 2.0, "power_positive_peak_w": 3.0}


def _results(**over):
    joints = {f"{j}_{s}" if not j.startswith("lsj") else j: _load(5.0, 6.0) for j in protoloads.ORDER for s in ("left", "right")}
    return {t: {"passed": 1, "inputs": {}, "joint_loads": {**joints, "neck_fe": _load(9.0, 9.0), **over.get(t.replace("-", "_"), {})},
                "cases": [{"held_out": False, "runs": [{}, {}, {}]}, {"held_out": True, "runs": [{}]}]} for t, _ in protoloads.TASKS}


def test_the_table_takes_the_larger_side_and_marks_a_peak_at_the_limit_it_had_there():
    cap = PARAMS["turn"]["walk_torque_max_nm"]["hip_fe"]
    got = protoloads.collect(_results(turn={"hip_fe_left": _load(40.0, cap), "hip_fe_right": _load(45.0, 50.0)},
                                      stand={"hip_fe_left": _load(40.0, cap)}), PARAMS)
    assert got["hip_fe"]["turn"]["held"] == 45.0 and got["hip_fe"]["turn"]["peak"] == cap and got["hip_fe"]["turn"]["capped"]
    assert not got["hip_fe"]["stand"]["capped"]                              # standing keeps the joint's full limit
    assert "neck_fe" not in got and set(got) == set(protoloads.ORDER)
    assert protoloads.limit(PARAMS["walk-1p4"], "hip_fe", "walk-1p4") == PARAMS["walk-1p4"]["walk_torque_max_fast_nm"]["hip_fe"] > cap
    assert protoloads.limit(PARAMS["turn"], "elbow", "turn") == pytest.approx(8.5 * 0.98)
    text = protoloads.render(got, {t: (1, 3) for t, _ in protoloads.TASKS})
    assert f"45.0 ({cap:.1f}*)" in text and text.count("| hip_fe |") == 4


def test_it_refuses_a_missing_a_failed_a_stale_and_an_old_result(tmp_path):
    def write(change=None):
        for t, r in _results().items():
            p = protogate.result_path(t, False, tmp_path)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({**r, **(change if change and t == "turn" else {})}), encoding="utf-8")
    with pytest.raises(proto.ProtoError, match="no result"):
        protoloads.build(tmp_path)
    write()
    assert "1 cases, 3 runs" in protoloads.build(tmp_path)
    for change, why in (({"passed": 0}, "did not pass"), ({"inputs": {"gates": {"gone.yaml": "0" * 16}}}, "stale"),
                        ({"joint_loads": {"elbow_left": {"torque_peak_nm": 1.0}}}, "before the held torque")):
        write(change)
        with pytest.raises(proto.ProtoError, match=why):
            protoloads.build(tmp_path)


def test_the_tracked_table_is_the_one_the_tracked_results_give():
    path = protogate.result_path("stand", False, REPO).with_name("PROTO_LOADS.md")
    if not path.is_file():
        pytest.skip("not written yet")
    try:
        text = protoloads.build(REPO)
    except proto.ProtoError as e:
        pytest.skip(str(e))                                                  # a stale result is test_proto_results.py's to report
    assert path.read_text(encoding="utf-8") == text
