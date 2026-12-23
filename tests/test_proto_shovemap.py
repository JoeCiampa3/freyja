"""
`fy proto shovemap` (sim/scripts/protoshovemap.py, controller prototype brief 1 section 7 item 4): the bisection, the result
file's shape and the plot, with stubs in place of the simulation (no run here takes more than a second).
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import protogate  # noqa: E402
import protoresult as pr  # noqa: E402
import protoshovemap as sm  # noqa: E402

GATES = proto.load_gates()


# ------------------------------------------------------------------------------ the bisection

@pytest.mark.parametrize("edge", [0.0137, 0.31, 0.4999, 0.5, 0.97])
def test_the_bisection_finds_the_largest_survived_shove_to_the_resolution(edge):
    calls = []

    def survives(dv):
        calls.append(dv)
        return dv <= edge
    r = sm.bisect(survives, upper=1.0, resolution=0.025)
    assert r["capped"] == 0 and r["survived_mps"] <= edge < r["failed_mps"]
    assert r["failed_mps"] - r["survived_mps"] <= 0.025 + 1e-12
    assert [e[0] for e in r["evaluations"]] == calls and all(e[1] == int(e[0] <= edge) for e in r["evaluations"])
    assert len(calls) <= 1 + math.ceil(math.log2(1.0 / 0.025))        # the upper bound, then halvings


def test_a_direction_that_survives_the_upper_bound_is_reported_capped():
    r = sm.bisect(lambda dv: True, upper=1.0, resolution=0.025)
    assert r == {"survived_mps": 1.0, "failed_mps": None, "capped": 1, "evaluations": [[1.0, 1]]}


def test_a_direction_that_survives_nothing_reports_zero():
    r = sm.bisect(lambda dv: False, upper=1.0, resolution=0.025)
    assert r["survived_mps"] == 0.0 and r["failed_mps"] <= 0.025 and r["capped"] == 0


def test_the_directions_are_every_22_5_degrees_from_forward():
    d = sm.directions()
    assert len(d) == 16 and d[0] == 0.0 and d[4] == 90.0 and d[-1] == 337.5


# ------------------------------------------------------------------------------ one shove as the gates define it

@pytest.mark.parametrize("milestone", ["stand", "step"])
def test_a_shove_case_is_a_gate_push_of_the_given_size_and_direction_at_the_published_onset(milestone):
    c = sm.shove_case(milestone, 112.5, 0.4, GATES)
    p = GATES["gates"][milestone]["push"]
    assert c["kind"] == "push" and c["milestone"] == milestone
    assert c["push"]["delta_v_mps"] == 0.4 and c["push"]["direction_deg"] == 112.5
    assert c["push"]["duration_s"] == float(p["duration_s"]) == 0.1 and c["push"]["onset_s"] == proto.PUBLISHED_ONSET_S
    assert math.isclose(c["push"]["fraction"] * c["push"]["limit_mps"], 0.4)
    assert c["duration_s"] == proto.run_length_s(GATES, milestone, proto.PUBLISHED_ONSET_S)
    published = [x for x in proto.gate_cases(GATES, milestone) if x["kind"] == "push"][0]
    assert set(c) == set(published) and set(c["push"]) == set(published["push"])


# ------------------------------------------------------------------------------ the map and its file, with stubs

def _stub_direction(args):
    mode, d = args
    radius = {"on_the_spot": 0.2, "with_stepping": 0.45}[mode] * (1.0 + 0.3 * math.cos(math.radians(d)) ** 2)
    return mode, d, sm.bisect(lambda dv: dv <= radius)


def _stub_side(args):
    mode, side = args
    return mode, side, int(mode == "with_stepping" and side == "left")


def _result():
    mapped = sm.shove_map(_stub_direction, _stub_side, jobs=1)
    return sm.build_result(mapped, GATES, {"name": "wbc", "version": "2"}, {"controllers": {"sim/controllers/wbc.py": "0" * 16}})


def test_the_result_file_has_its_banner_both_curves_and_the_sideways_verdicts_and_is_deterministic(tmp_path):
    r = _result()
    assert r["generated_by"] == "fy proto shovemap" and "inputs" in r
    assert r["resolution_mps"] == 0.025 and r["upper_bound_mps"] == sm.UPPER_MPS and r["seed"] == 0
    for m in ("on_the_spot", "with_stepping"):
        assert sorted(r[m], key=float) == [f"{d:g}" for d in sm.directions()]
        assert all({"survived_mps", "failed_mps", "capped", "evaluations"} == set(v) for v in r[m].values())
    assert r["sideways"] == {"delta_v_mps": 0.5, "passed": {"on_the_spot": {"left": 0, "right": 0},
                                                            "with_stepping": {"left": 1, "right": 0}}}
    assert r["gate_limits"]["step"] == {"fore_aft_mps": 0.5, "lateral_mps": 0.3}
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    pr.write(r, a)
    pr.write(_result(), b)
    text = a.read_text(encoding="utf-8")
    assert text == b.read_text(encoding="utf-8") and text == pr.dumps(json.loads(text))     # sorted keys, rounded, stable
    assert str(REPO) not in text and "/home/" not in text and ":\\\\" not in text


def test_the_plot_is_written(tmp_path):
    p = tmp_path / "w.json"
    pr.write(_result(), p)
    png = sm.plot(pr.read(p), tmp_path / "map.png")
    assert png.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and png.stat().st_size > 20_000


def test_fy_proto_shovemap_is_wired_into_the_proto_command_line():
    assert "fy proto shovemap" in protogate.__doc__ and "--help" not in protogate.__doc__
    with pytest.raises(SystemExit) as e:
        protogate.main(["shovemap", "--help"])
    assert e.value.code == 0


def test_the_shove_map_is_not_taken_for_a_gate_result(tmp_path):
    """sim/benchmarks/proto_shove_map.json matches proto_*.json but is no gate's result: `fy proto status` skips it."""
    (tmp_path / "sim" / "benchmarks").mkdir(parents=True)
    pr.write(_result(), tmp_path / "sim" / "benchmarks" / "proto_shove_map.json")
    said = []
    assert protogate.status(tmp_path, say=said.append) == 0
    assert said == ["proto: no result files yet"]
    assert [p.name for p in protogate.result_files(tmp_path)] == []
