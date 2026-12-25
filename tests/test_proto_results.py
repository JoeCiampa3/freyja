"""
Controller prototype brief 1, section 5: the gate result files (sim/scripts/protoresult.py, protogate.py) and the tracked
sim/benchmarks/proto_*.json. No simulation: the runs are built from protometrics findings on the synthetic traces of
protoplants, so every verdict here is known by construction.
"""
import copy
import json
import re
import subprocess
import sys
import tempfile
import warnings
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "tools"))

import protometrics as pm  # noqa: E402
import protoplants as pp  # noqa: E402
import proto  # noqa: E402
import protogate  # noqa: E402
import protoresult as pr  # noqa: E402

GATES = proto.load_gates()
SCHEMA = REPO / "docs" / "schemas" / "proto-result-1.schema.json"


def _run(case, seed, trace, outcome="completed"):
    findings, report = proto.case_findings(trace, case, GATES, outcome)
    return {"case": case["id"], "seed": seed, "outcome": outcome, "passed": all(f["ok"] for f in findings), "findings": findings, "report": report,
            "simulated_s": float(trace["t"][-1]), "wall_s": 1.0, "loads": pm.joint_loads(trace), "steps": len(trace["t"])}


def _fallen(trace):
    tr = copy.deepcopy(trace)
    tr["pelvis_z"][2000:] = 0.3
    return tr


def _cop_at_edge(trace):
    tr = copy.deepcopy(trace)
    tr["feet"]["left"]["cop_sole"][3000:3050, 0] = pp.SOLE[1] - 0.001
    return tr


def _toe_torque(trace):
    tr = copy.deepcopy(trace)
    tr["tau"][100, tr["joints"].index("toe_right")] = 0.5
    return tr


def harness_result(shove_trace=_cop_at_edge, zero_trace=_fallen, recording=True):
    """A gate M0 result built exactly as protogate.run_gate builds one, from synthetic traces."""
    stand = pp.clean_stand(10.0)
    cases = proto.gate_cases(GATES, "harness")
    seeds = protogate.seeds(GATES)
    own = [_run(c, s, stand) for c in cases for s in seeds]
    zero = [_run(c, s, zero_trace(stand), "fell") for c in cases for s in seeds]
    shove_cases = [c for c in proto.gate_cases(GATES, "stand") if c["kind"] == "push"][:2]
    long = pp.clean_stand(9.0)
    shoves = [_run(c, s, shove_trace(long) if c is shove_cases[0] else long) for c in shove_cases for s in seeds]
    shove_entries = protogate.case_entries(shove_cases, shoves)
    for e in shove_entries:
        e["balance_failures"] = pr.balance_failures(e)
        e["failed_metrics"] = sorted({f["metric"] for r in e["runs"] for f in r["findings"] if not pr.finding_ok(f)})
    result = {"schema": pr.SCHEMA, "generated_by": "fy proto gate harness --dev", "milestone": "harness", "dev": 1, "held_out_seed": None,
              "inputs": pr.input_hashes(REPO, pr.input_files("harness", ["pd_hold", "zero_torque"])),
              "numerics": proto.numerics_of(_model()), "locked_joints": {"method": "removed", "joints": ["tj_fe"]},
              "controller": {"name": "pd_hold", "version": "1", "rate_hz": 4000.0}, "cases": protogate.case_entries(cases, own),
              "joint_loads": pr.combine_loads([(r["loads"], r["steps"]) for r in own]), "joint_loads_from": "test",
              "attempts": {"count": 0, "max": 5, "log": []}, "half_step": None, "wall_s_per_simulated_s": 1.0,
              "checks": {"plants": pp.run_all(GATES),
                         "negative_controls": {"zero_torque_stand": {"controller": "zero_torque", "cases": protogate.case_entries(cases, zero)},
                                               "pd_hold_stand_pushes": {"controller": "pd_hold", "gate": "stand", "cases": shove_entries}},
                         "recording": {"files": ["docs/memos/memo129-assets/harness_stand-10s_s0_side.webp"] if recording else []}}}
    result["checks"]["parts"] = pr.harness_parts(result)
    result["passed"] = pr.rederive_passed(result)
    return json.loads(pr.dumps(result))       # as it is stored: rounded, sorted, JSON types


_MODEL = []


def _model():
    if not _MODEL:
        import mujoco as mj
        m = mj.MjModel.from_xml_path(str(REPO / "sim" / "models" / "freyja.xml"))
        proto.apply_options(m, proto.load_options())
        _MODEL.append(m)
    return _MODEL[0]


# ------------------------------------------------------------------------------ schema and verdicts

def test_a_harness_result_is_schema_valid_and_its_verdict_derives_from_the_stored_values():
    r = harness_result()
    assert pr.validate(r, SCHEMA) == []
    assert r["passed"] == 1 and pr.problems(r) == [] and r["checks"]["parts"] == {
        "pd_hold_stand": 1, "metric_self_tests": 1, "zero_torque_falls": 1, "pd_hold_fails_stand_pushes": 1, "recording_written": 1}
    assert r["checks"]["negative_controls"]["pd_hold_stand_pushes"]["cases"][0]["balance_failures"] == ["cop_margin"]


def test_a_tampered_value_or_verdict_is_caught():
    r = harness_result()
    bad = copy.deepcopy(r)
    fall = next(f for f in bad["cases"][0]["runs"][1]["findings"] if f["metric"] == "fall")
    fall["value"] = 1.0                                     # the stored value says she fell; the stored verdict still says ok
    assert any("fall" in p for p in pr.problems(bad)) and pr.rederive_passed(bad) == 0
    bad = copy.deepcopy(r)
    bad["passed"] = 0
    assert pr.problems(bad) == ["passed: stored 0, derived 1"]
    bad = copy.deepcopy(r)
    bad["cases"][0]["verdict"] = 0
    assert any("stored verdict" in p for p in pr.problems(bad))
    bad = copy.deepcopy(r)
    bad["checks"]["plants"]["plants"][3]["violation_ok"] = True     # a plant that was not caught
    assert pr.rederive_passed(bad) == 0 and any("metric_self_tests" in p for p in pr.problems(bad))


def test_a_shove_control_that_fails_only_on_the_toe_torque_has_no_teeth():
    r = harness_result(shove_trace=_toe_torque)
    entries = r["checks"]["negative_controls"]["pd_hold_stand_pushes"]["cases"]
    assert entries[0]["failed_metrics"] == ["passive_untouched"] and entries[0]["balance_failures"] == []
    assert r["checks"]["parts"]["pd_hold_fails_stand_pushes"] == 0 and r["passed"] == 0 and pr.problems(r) == []


def test_a_zero_torque_control_that_stands_and_a_missing_recording_fail_the_gate():
    r = harness_result(zero_trace=lambda tr: tr)
    assert r["checks"]["parts"]["zero_torque_falls"] == 0 and r["passed"] == 0
    r = harness_result(recording=False)
    assert r["checks"]["parts"]["recording_written"] == 0 and r["passed"] == 0


def test_finding_verdicts_follow_their_metric_directions():
    ok = pr.finding_ok
    assert ok({"metric": "cop_margin", "value": 5.0, "limit": 5}) and not ok({"metric": "cop_margin", "value": 4.99, "limit": 5})
    assert ok({"metric": "mean_speed", "value": 0.5, "limit": [0.45, 0.55]}) and not ok({"metric": "mean_speed", "value": 0.56, "limit": [0.45, 0.55]})
    assert not ok({"metric": "mean_speed", "value": None, "limit": [0.45, 0.55]}) and ok({"metric": "scuff", "value": None, "limit": 0.1})
    assert ok({"metric": "torque_sanity", "value": 1.0, "limit": 1.0}) and not ok({"metric": "fall", "value": 1, "limit": 0})
    assert ok({"metric": "arm_body_contact", "value": 400, "limit": None}) and ok({"metric": "cadence", "value": 80.0, "limit": None})


def test_every_metric_protometrics_can_return_has_a_direction_that_matches_its_own_verdict():
    tr = pp.clean_walk()
    for trace in (tr, _fallen(tr), _toe_torque(tr)):
        for f in pm.apply_rules(trace, GATES, ["fall", "joints", "torque_sanity", "leg_self_contact", "standing_rules", "walking_rules"]):
            assert pr.finding_ok(json.loads(json.dumps(f))) == f["ok"], f


# ------------------------------------------------------------------------------ files: rounding, staleness, attempts

def test_the_file_has_sorted_keys_lf_rounded_floats_no_timestamp_and_no_absolute_path():
    text = pr.dumps(harness_result())
    assert "\r" not in text and text.endswith("\n") and text == pr.dumps(json.loads(text))
    assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}:\d{2}", text)
    assert not re.search(r"/home/|/tmp/|/Users/|[A-Za-z]:\\\\|\"/", text)
    for num in re.findall(r"(?<![\w\"])-?\d+\.\d+(?:e-?\d+)?", text):       # at most SIGNIFICANT significant digits in every float
        assert len(num.split("e")[0].lstrip("-").replace(".", "").lstrip("0")) <= pr.SIGNIFICANT, num


def test_a_result_is_stale_when_an_input_changes_and_not_for_line_endings():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        groups = {"controllers": ["a.py"], "harness": ["b/c.py"], "metrics": ["m.py"], "scenarios": ["s.yaml"], "gates": ["g.yaml"], "model": ["x.xml"]}
        for paths in groups.values():
            for p in paths:
                (root / p).parent.mkdir(parents=True, exist_ok=True)
                (root / p).write_bytes(b"one\ntwo\n")
        r = {"inputs": pr.input_hashes(root, groups)}
        assert pr.stale(r, root) == []
        (root / "b/c.py").write_bytes(b"one\r\ntwo\r\n")
        assert pr.stale(r, root) == []
        (root / "m.py").write_bytes(b"one\ntwo!\n")
        (root / "x.xml").unlink()
        assert pr.stale(r, root) == ["m.py", "x.xml"]


def test_the_inputs_name_the_controller_harness_metrics_scenarios_gates_and_model():
    files = pr.input_files("harness", ["pd_hold", "zero_torque"])
    assert files["controllers"] == ["sim/controllers/pd_hold.py", "sim/controllers/zero_torque.py"]
    assert "sim/scripts/proto.py" in files["harness"] and "sim/scripts/simrun.py" in files["harness"]
    assert files["metrics"] == ["sim/scripts/protometrics.py", "sim/scripts/protoplants.py"]
    assert files["scenarios"] == ["sim/scenarios/proto/harness.yaml", "sim/scenarios/proto/options.yaml"]
    assert files["gates"] == ["sim/scenarios/proto/gates.yaml"] and "sim/models/freyja.xml" in files["model"]
    for group in files.values():
        assert all((REPO / p).is_file() for p in group)


def test_the_inputs_also_name_a_controllers_helper_modules_and_the_parameter_file_its_scenario_names():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for p in ("sim/controllers/ctl.py", "sim/controllers/ctl_qp.py", "sim/controllers/ctl_model.py", "sim/controllers/other.py",
                  "sim/controllers/ctlx.py", "sim/scenarios/proto/ctl_params.yaml"):
            (root / p).parent.mkdir(parents=True, exist_ok=True)
            (root / p).write_text("x\n", encoding="utf-8")
        scenario = {"name": "stand", "controller": {"name": "ctl"}, "params": {"param_file": "sim/scenarios/proto/ctl_params.yaml"}}
        files = pr.input_files("stand", ["ctl"], root=root, scenario=scenario)
        assert files["controllers"] == ["sim/controllers/ctl.py", "sim/controllers/ctl_model.py", "sim/controllers/ctl_qp.py"]
        # the parameter file joins the scenarios group (the schema's six groups stay as they are)
        assert files["scenarios"] == ["sim/scenarios/proto/ctl_params.yaml", "sim/scenarios/proto/options.yaml", "sim/scenarios/proto/stand.yaml"]
        h = pr.input_hashes(root, {"controllers": files["controllers"], "scenarios": ["sim/scenarios/proto/ctl_params.yaml"]})
        r = {"inputs": h}
        (root / "sim/controllers/ctl_qp.py").write_text("y\n", encoding="utf-8")
        (root / "sim/scenarios/proto/ctl_params.yaml").write_text("y\n", encoding="utf-8")
        assert pr.stale(r, root) == ["sim/controllers/ctl_qp.py", "sim/scenarios/proto/ctl_params.yaml"]
        assert pr.input_files("stand", ["ctl"], root=root, scenario={"params": {}})["scenarios"] == [
            "sim/scenarios/proto/options.yaml", "sim/scenarios/proto/stand.yaml"]
    # the real stand gate: wbc and its helpers
    wbc = pr.input_files("stand", ["wbc"], scenario=proto.load_scenario("stand"))["controllers"]
    assert "sim/controllers/wbc.py" in wbc and "sim/controllers/wbc_qp.py" in wbc


def test_five_attempts_are_allowed_and_the_sixth_is_refused():
    existing = None
    for i in range(5):
        a = pr.next_attempts(existing, 5, f"{i:040x}", f"{i:08x}")
        a["log"][-1]["passed"] = 0
        existing = {"attempts": a}
    assert existing["attempts"]["count"] == 5 and [x["attempt"] for x in existing["attempts"]["log"]] == [1, 2, 3, 4, 5]
    with pytest.raises(pr.AttemptCapError):
        pr.next_attempts(existing, 5, "f" * 40, "ffffffff")


def test_a_rerun_of_a_gate_that_has_passed_is_logged_but_not_counted():
    """Joe, 2026-12-17 (memo 129b, decision 4): once a milestone has passed, an official rerun (after a metric fix or a
    controller change) is logged with counted 0 and does not use one of the five attempts. Attempts before the first pass count."""
    existing = None
    for passed in (0, 1, 1, 0, 1):
        a = pr.next_attempts(existing, 5, "a" * 40, "aaaaaaaa")
        a["log"][-1]["passed"] = passed
        existing = {"attempts": a}
    log = existing["attempts"]["log"]
    assert [x["counted"] for x in log] == [1, 1, 0, 0, 0] and existing["attempts"]["count"] == 2
    for _ in range(10):                                   # reruns after a pass never reach the cap
        a = pr.next_attempts(existing, 5, "b" * 40, "bbbbbbbb")
        a["log"][-1]["passed"] = 1
        existing = {"attempts": a}
    assert existing["attempts"]["count"] == 2 and len(existing["attempts"]["log"]) == 15
    old = {"attempts": {"count": 2, "max": 5, "log": [{"attempt": 1, "commit": "0" * 40, "held_out_seed": "00000000", "passed": 1},
                                                       {"attempt": 2, "commit": "1" * 40, "held_out_seed": "11111111", "passed": 1}]}}
    a = pr.next_attempts(old, 5, "c" * 40, "cccccccc")    # a log written before this rule: its second entry was a rerun too
    assert [x["counted"] for x in a["log"]] == [1, 0, 0] and a["count"] == 1


def test_joint_loads_combine_peaks_and_rms_over_every_step_of_every_run():
    a = {"knee_right": {"torque_peak_nm": 4.0, "torque_rms_nm": 2.0, "torque_held_20ms_nm": 1.0, "speed_peak_rad_s": 1.0, "power_positive_peak_w": 3.0}}
    b = {"knee_right": {"torque_peak_nm": 6.0, "torque_rms_nm": 1.0, "torque_held_20ms_nm": 1.5, "speed_peak_rad_s": 0.5, "power_positive_peak_w": 1.0}}
    c = pr.combine_loads([(a, 100), (b, 300)])["knee_right"]
    assert c["torque_peak_nm"] == 6.0 and c["torque_held_20ms_nm"] == 1.5 and c["speed_peak_rad_s"] == 1.0 and c["power_positive_peak_w"] == 3.0
    assert c["torque_rms_nm"] == pytest.approx(((4.0 * 100 + 1.0 * 300) / 400) ** 0.5)


def _git_repo(tmp, dirty=False, attempts=0):
    root = Path(tmp)
    subprocess.run(["git", "init", "-q", str(root)], check=True)
    (root / "a.txt").write_text("x\n", encoding="utf-8")
    if attempts:
        path = protogate.result_path("harness", False, root)
        path.parent.mkdir(parents=True)
        log = [{"attempt": i + 1, "commit": "0" * 40, "held_out_seed": "00000000", "passed": 0} for i in range(attempts)]
        path.write_text(json.dumps({"attempts": {"count": attempts, "max": 5, "log": log}}), encoding="utf-8")
    env = ["-c", "user.name=t", "-c", "user.email=t@t", "-c", "commit.gpgsign=false"]
    subprocess.run(["git", *env, "-C", str(root), "add", "-A"], check=True)
    subprocess.run(["git", *env, "-C", str(root), "commit", "-q", "-m", "x"], check=True)
    if dirty:
        (root / "b.txt").write_text("y\n", encoding="utf-8")
    return root


def test_an_official_gate_needs_a_clean_tree_and_refuses_a_sixth_attempt_before_simulating_anything():
    with tempfile.TemporaryDirectory() as tmp:
        root = _git_repo(tmp, dirty=True)
        with pytest.raises(proto.ProtoError, match="clean git tree"):
            protogate.official_gate("harness", 1, root=root)
    with tempfile.TemporaryDirectory() as tmp:
        root = _git_repo(tmp, attempts=5)
        with pytest.raises(pr.AttemptCapError):
            protogate.official_gate("harness", 1, root=root)


def test_half_step_needs_a_passing_official_result():
    with tempfile.TemporaryDirectory() as tmp:
        with pytest.raises(proto.ProtoError, match="no official result"):
            protogate.half_step("harness", 1, root=Path(tmp))
        path = protogate.result_path("harness", False, Path(tmp))
        path.parent.mkdir(parents=True)
        pr.write({**harness_result(zero_trace=lambda tr: tr)}, path)
        with pytest.raises(proto.ProtoError, match="did not pass"):
            protogate.half_step("harness", 1, root=Path(tmp))


def test_fy_proto_status_runs_through_the_fy_command():
    from fy import cli
    assert cli.main(["proto", "status"]) == 0


# ------------------------------------------------------------------------------ the tracked result files

TRACKED = protogate.result_files(REPO)     # proto_<milestone>.json only (not the shove map)


@pytest.mark.parametrize("path", TRACKED, ids=[p.name for p in TRACKED])
def test_every_tracked_result_file_is_schema_valid_and_consistent(path):
    r = pr.read(path)
    assert pr.validate(r, SCHEMA) == []
    assert pr.problems(r) == [] and path.name == f"proto_{r['milestone']}.json" and r["dev"] == 0
    assert path.read_text(encoding="utf-8") == pr.dumps(r)
    st = pr.stale(r, REPO)
    if st:
        warnings.warn(f"{path.name} is stale: {', '.join(st)} changed since the gate ran (rerun `fy proto gate {r['milestone']}`)")
