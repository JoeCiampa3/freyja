"""
`fy proto scorecard` (sim/scripts/protoscore.py, controller prototype brief 1 section 7 item 3): the step events and the
measures on a synthetic walk with known answers, the inside/outside mark, the rows with and without their reference files,
the result file's shape and the figure. No simulation here: the walk is a hand-made trace and the references are small files
written by the test.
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
import protogate  # noqa: E402
import protometrics as pm  # noqa: E402
import protoresult as pr  # noqa: E402
import protoscore as sc  # noqa: E402

GATES = proto.load_gates()
LEG = ("hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie")

# ------------------------------------------------------------------------------ a synthetic walk with known answers
DT = 0.005
STAND_S, SPEED, STEP_S, STANCE_S = 2.0, 0.5, 0.6, 0.75       # stride 1.2 s; both feet down 0.15 s of every 0.6 s step: 25 %
STANDING_KNEE = 4.0
KNEE_KNOTS = [(0.0, 10.0), (0.125, 18.0), (0.4, 6.0), (0.625, 40.0), (0.8, 60.0), (1.0, 10.0)]   # stride phase -> flexion, deg
TORQUE = {"hip_fe": 40.0, "hip_aa": 50.0, "hip_ier": 8.0, "knee": 30.0, "ankle_pdflex": 90.0, "ankle_ie": 12.0}
CASE = {"id": "walk-0p5", "milestone": "walk-0p5", "kind": "walk", "held_out": False, "band_mps": [0.45, 0.55],
        "command": {"stand_s": STAND_S, "accel_mps2": 0.25, "speed_mps": 0.5, "distance_m": 5.0, "stop_stand_s": 3.0}}


def synthetic_walk() -> dict:
    """Stand 2 s, then walk at 0.5 m/s: a step every 0.6 s (100 a minute), 0.30 m long and 0.16 m wide, each foot down for
    0.75 s of its 1.2 s stride. The right foot lands at 2.0, 3.2, ... s, the left at 2.6, 3.8, ... s. The window of CASE
    (2 m to 5 m) is 6 s to 12 s and holds ten landings, 6.2 s to 11.6 s."""
    n = int(round(14.0 / DT))
    k = np.arange(n)
    t = k * DT
    walking = t >= STAND_S - 1e-9
    x = np.where(walking, SPEED * (t - STAND_S), 0.0)
    stride, stance, half = int(round(2 * STEP_S / DT)), int(round(STANCE_S / DT)), int(round(STEP_S / DT))
    k0 = int(round(STAND_S / DT))
    joints = [f"{j}_{s}" for s in pm.SIDES for j in LEG]
    q, tau = np.zeros((n, len(joints))), np.zeros((n, len(joints)))
    weight = 600.0
    feet = {}
    for side, first, y in (("right", k0, -0.08), ("left", k0 + half, 0.08)):
        phase_steps = (k - first) % stride
        on = (phase_steps < stance) | (k < k0)
        landing = k - phase_steps                                    # the step of this stride's landing
        cx = np.where(k < k0, 0.0, SPEED * (np.maximum(landing, k0 - half) * DT - STAND_S) + 0.15)
        cx = np.where(on, cx, cx + SPEED * 2 * STEP_S * (phase_steps - stance) / (stride - stance))     # swing: on to the next landing
        feet[side] = {"fz": np.where(on, 0.5 * weight, 0.0), "centre_xy": np.column_stack([cx, np.full(n, y)])}
        knee = np.interp(phase_steps / stride, [p for p, _ in KNEE_KNOTS], [v for _, v in KNEE_KNOTS])
        q[:, joints.index(f"knee_{side}")] = np.radians(np.where(k < k0, STANDING_KNEE, knee))
        for j, peak in TORQUE.items():
            scale = 1.0 if side == "right" else 0.5                  # the right side is the larger
            tau[:, joints.index(f"{j}_{side}")] = scale * peak * np.sin(2 * math.pi * (t - STAND_S) / (2 * STEP_S))
    return {"t": t, "weight_n": weight, "pelvis_xy": np.column_stack([x, np.zeros(n)]),
            "pelvis_z": 0.9 + 0.01 * np.cos(2 * math.pi * (t - STAND_S) / STEP_S),
            "trunk_pitch": np.radians(5.0 + 1.5 * np.sin(2 * math.pi * (t - STAND_S) / (2 * STEP_S))),
            "joints": joints, "q": q, "tau": tau, "feet": feet}


def her():
    return sc.measure(synthetic_walk(), CASE, GATES)


def test_the_window_is_the_gates_own_speed_window_and_the_step_events_are_the_gates_touchdowns():
    h = her()
    assert (h["window"]["from_m"], h["window"]["to_m"]) == proto.walk_section(CASE)
    assert h["window"]["start_s"] == pytest.approx(6.0) and h["window"]["end_s"] == pytest.approx(12.0)
    ev = sc.step_events(synthetic_walk(), 6.0, 12.0)
    assert [round(e["t"], 3) for e in ev] == [6.2, 6.8, 7.4, 8.0, 8.6, 9.2, 9.8, 10.4, 11.0, 11.6]
    assert [e["side"] for e in ev] == ["left", "right"] * 5
    assert all(round(e["toe_off_t"] - e["t"], 3) == STANCE_S for e in ev)


def test_the_four_step_measures_and_the_speed_of_the_synthetic_walk():
    h = her()
    tr = synthetic_walk()
    assert h["cadence_spm"] == pytest.approx(100.0) == pm.cadence(tr, 2.0, 5.0)["value"]            # the gate's own function
    assert h["mean_speed_mps"] == pytest.approx(0.5) == pm.mean_speed(tr, 2.0, 5.0, [0, 1])["value"]
    assert h["touchdowns"] == 10 and h["steps"] == 9
    assert h["step_length_m"] == pytest.approx(0.30)                       # speed x time per step, the dataset's definition
    assert h["step_length_footprint_mean_m"] == pytest.approx(0.30) and h["step_length_footprint_median_m"] == pytest.approx(0.30)
    assert h["step_width_m"] == pytest.approx(0.16)
    assert h["double_support_frac"] == pytest.approx(0.25)
    assert h["step_time_s"] == pytest.approx(0.6)


def test_the_knee_the_pelvis_the_trunk_and_the_torques_of_the_synthetic_walk():
    h = her()
    assert h["standing_knee_deg"] == pytest.approx(STANDING_KNEE)
    k = h["knee"]
    assert k["strides"] == 8                                               # 4 right (6.8 to 11.6 s) and 4 left (6.2 to 11.0 s)
    assert (k["hs_deg"], k["loading_peak_deg"], k["stance_min_deg"], k["toe_off_deg"], k["swing_peak_deg"]) == pytest.approx((10.0, 18.0, 6.0, 40.0, 60.0))
    assert h["pelvis_ptp_stride_m"] == pytest.approx(0.02) and h["pelvis_ptp_step_m"] == pytest.approx(0.02)
    assert h["trunk"]["pitch_mean_deg"] == pytest.approx(5.0, abs=0.01) and h["trunk"]["pitch_range_deg"] == pytest.approx(3.0, abs=1e-3)
    assert h["trunk"]["pitch_swing_stride_deg"] == pytest.approx(3.0, abs=1e-3)
    for j, peak in TORQUE.items():
        assert h["torque"][j]["peak_nm"] == pytest.approx(peak, rel=1e-3) and h["torque"][j]["peak_side"] == "right"
        assert h["torque"][j]["rms_nm"] == pytest.approx(peak / math.sqrt(2.0), rel=1e-3)
        assert h["torque"][j]["stride_peak_median_nm"] == pytest.approx(peak, rel=1e-3)       # every stride peaks alike: not one spike


# ------------------------------------------------------------------------------ inside or outside

def test_a_value_on_either_edge_of_its_band_is_inside_and_one_just_past_it_is_outside():
    assert sc.mark(65.6, 65.6, 93.9) == {"mark": "inside", "outside_by": 0.0}
    assert sc.mark(93.9, 65.6, 93.9) == {"mark": "inside", "outside_by": 0.0}
    low, high = sc.mark(65.5, 65.6, 93.9), sc.mark(94.0, 65.6, 93.9)
    assert low["mark"] == "outside" and low["outside_by"] == pytest.approx(-0.1)
    assert high["mark"] == "outside" and high["outside_by"] == pytest.approx(0.1)
    assert sc.mark(None, 65.6, 93.9)["mark"] == "none" and sc.mark(80.0, None, None)["mark"] == "none"


# ------------------------------------------------------------------------------ the references

def write_references(d: Path, cadence=(100.0, 5.0), skip=()) -> Path:
    """Small reference files of the four tracked shapes, in directory d. Bands are mean +/- 2 SD."""
    d.mkdir(parents=True, exist_ok=True)
    pl = {"cadence_spm": {"mean": cadence[0], "sd": cadence[1]}, "step_length_m": {"mean": 0.31, "sd": 0.02},
          "step_width_m": {"mean": 0.10, "sd": 0.02}, "double_support_frac": {"mean": 0.30, "sd": 0.03}}
    files = {"walk_spatiotemporal.json": {"schema": "walk-spatiotemporal/1", "generated_by": "a test", "sensitivity": {"piecewise_linear": {"0.5": pl}}}}
    joints = {f"{j}_{s}": {"A_filtered": {"peak_torque_nm": {"all": {"p95": 0.5 * v * f, "max": 0.8 * v * f}}}} for j, v in TORQUE.items()
              for s, f in (("right", 1.0), ("left", 1.25))}                # the left is the larger: p95 = 0.625, max = 1.0 of her peak
    files["gait_extract.json"] = {"schema": "gait-extract/1", "generated_by": "a test", "results": {"0.5": {"rigid": {"n_strides": 7, "joints": joints}}}}
    knee = {"knee_hs_deg": 13.0, "knee_loading_peak_deg": 17.0, "knee_stance_min_deg": 11.0, "knee_toe_off_deg": 46.0, "knee_swing_peak_deg": 60.0}
    subjects = {f"S{i}": {"scaled": {"0.5": {**{k: v + i for k, v in knee.items()}, "pelvis_ptp_m": 0.02}}} for i in (-1, 0, 1)}
    kin_pl = {**{k: {"mean": v, "sd": 1.0} for k, v in knee.items()}, "pelvis_ptp_m": {"mean": 0.021, "sd": 0.003}}
    files["walk_kinematics.json"] = {"schema": "walk-kinematics/1", "generated_by": "a test", "subjects": subjects,
                                     "sensitivity": {"piecewise_linear": {"0.5": kin_pl}}}
    standing = {f"S{i}": {"standing": {"knee_flexion_r_deg": 9.0 + 2 * i}} for i in (-1, 0, 1)}
    files["walk_static_knee.json"] = {"schema": "walk-static-knee/1", "generated_by": "a test", "subjects": standing,
                                      "summary": {"standing": {"knee_flexion_r_deg": {"mean": 9.0, "sd": 2.0, "median": 9.0, "n": 3}}}}
    for name, content in files.items():
        if name not in skip:
            (d / name).write_text(json.dumps(content), encoding="utf-8")
    return d


def rows_with(tmp_path, **kw) -> dict:
    refs = sc.load_references([write_references(tmp_path / "refs", **kw)], GATES)
    return {r["id"]: r for r in sc.build_rows(her(), refs, GATES, "walk-0p5")}


def test_every_row_reads_its_band_from_its_file_and_is_marked_against_it(tmp_path):
    rows = rows_with(tmp_path)
    assert [g for g in dict.fromkeys(r["group"] for r in rows.values())] == ["Step", "Trunk", "Knee and hips", "Joint torques"]
    c = rows["cadence"]
    assert c["value"] == 100.0 and c["mark"] == "inside" and c["gate"] == 0
    assert (c["reference"]["lo"], c["reference"]["mean"], c["reference"]["hi"]) == (90.0, 100.0, 110.0)
    assert c["reference"]["source"] == "walk_spatiotemporal.json" and c["reference"]["key"] == "sensitivity.piecewise_linear.0.5.cadence_spm"
    assert rows["step_length"]["mark"] == "inside" and rows["step_width"]["mark"] == "outside"
    assert rows["step_width"]["outside_by"] == pytest.approx(0.02)                                  # 0.16 against 0.06 to 0.14
    ds = rows["double_support"]
    assert ds["unit"] == "%" and ds["value"] == pytest.approx(25.0) and ds["reference"]["lo"] == pytest.approx(24.0) and ds["mark"] == "inside"
    # the knee, raw and above the own standing knee (people: each subject's own, mean +/- 2 SD across the subjects in both files)
    assert rows["knee_stance_min"]["value"] == pytest.approx(6.0) and rows["knee_stance_min"]["mark"] == "outside"      # 9 to 13
    above = rows["knee_stance_min_above_standing"]
    assert above["value"] == pytest.approx(6.0 - STANDING_KNEE)
    assert above["reference"]["mean"] == pytest.approx(2.0) and above["reference"]["n"] == 3        # (10, 11, 12) - (7, 9, 11) = 3, 2, 1
    assert (above["reference"]["lo"], above["reference"]["hi"]) == pytest.approx((0.0, 4.0)) and above["mark"] == "inside"
    assert "above" in above["label"] and "standing" in above["label"]
    assert rows["knee_standing"]["value"] == pytest.approx(STANDING_KNEE) and rows["knee_standing"]["reference"]["mean"] == 9.0
    assert rows["pelvis_ptp"]["unit"] == "mm" and rows["pelvis_ptp"]["value"] == pytest.approx(20.0) and rows["pelvis_ptp"]["mark"] == "inside"
    # the torques: the 95th percentile and the maximum, the larger of the two sides
    k = rows["torque_knee"]
    assert k["reference"]["kind"] == "ceiling" and (k["reference"]["p95"], k["reference"]["hi"]) == pytest.approx((0.625 * 30.0, 30.0))
    assert k["mark"] == "inside" and k["above_p95"] == 1                    # her 30 N m (to 0.1 %) is at the maximum's edge or inside it
    assert rows["torque_rms_knee"]["reference"] is None and rows["torque_rms_knee"]["note"] == sc.NO_REFERENCE
    assert rows["torque_rms_knee"]["shown_with"] == "torque_knee"
    # no trunk reference is tracked: her value, and the row says so
    assert rows["trunk_pitch_mean"]["reference"] is None and rows["trunk_pitch_mean"]["note"] == sc.NO_REFERENCE
    assert rows["trunk_pitch_mean"]["value"] == pytest.approx(5.0, abs=0.01) and rows["trunk_pitch_mean"]["mark"] == "none"


@pytest.mark.parametrize("cadence, mark, by", [((90.0, 5.0), "inside", 0.0), ((110.0, 5.0), "inside", 0.0),
                                                ((110.02, 5.0), "outside", -0.02), ((89.98, 5.0), "outside", 0.02)])
def test_her_cadence_on_either_edge_of_the_band_is_inside(tmp_path, cadence, mark, by):
    c = rows_with(tmp_path, cadence=cadence)["cadence"]                     # her 100.0 a minute against mean +/- 10
    assert c["mark"] == mark and c["outside_by"] == pytest.approx(by, abs=1e-9)


def test_a_missing_reference_file_gives_the_not_on_this_branch_row_and_no_crash(tmp_path):
    rows = rows_with(tmp_path, skip=("walk_kinematics.json", "walk_static_knee.json"))
    for rid in ("knee_hs", "knee_stance_min", "knee_swing_peak", "knee_stance_min_above_standing", "knee_standing", "pelvis_ptp"):
        assert rows[rid]["reference"] is None and rows[rid]["mark"] == "none" and rows[rid]["note"] == sc.NOT_ON_BRANCH
        assert rows[rid]["value"] is not None                               # her value is still there
    assert rows["cadence"]["mark"] == "inside" and rows["torque_knee"]["reference"] is not None
    none = sc.load_references([tmp_path / "nothing-here"], GATES)
    assert all(v is None for v in none.values())
    bare = sc.build_rows(her(), none, GATES, "walk-0p5")
    assert all(r["reference"] is None and r["mark"] == "none" for r in bare)
    assert {r["note"] for r in bare} == {sc.NOT_ON_BRANCH, sc.NO_REFERENCE}


def test_the_repo_s_references_are_read_as_the_gates_read_them():
    """The tracked walk_spatiotemporal.json and gait_extract.json, at both walking gates' speeds: the cadence band is the one
    gates.yaml prints, and twice the torque maximum at 1.4 m/s is gates.yaml's torque_sanity_nm."""
    refs = sc.load_references([REPO / "sim" / "benchmarks"], GATES)
    assert sc.speed_key(GATES, "walk-0p5") == "0.5" and sc.speed_key(GATES, "walk-1p4") == "1.4"
    for milestone, band in (("walk-0p5", GATES["gates"]["walk-0p5"]["report_only"]["cadence_spm_band"]),
                            ("walk-1p4", GATES["gates"]["walk-1p4"]["cadence_spm"])):
        ref = sc.spatiotemporal_band(refs, sc.speed_key(GATES, milestone), "cadence_spm")
        assert (round(ref["lo"], 1), round(ref["hi"], 1)) == tuple(band)
        assert ref["source"] == "sim/benchmarks/walk_spatiotemporal.json"
    for joint in LEG:
        ceiling = sc.torque_ceiling(refs, "1.4", joint)
        assert round(2.0 * ceiling["hi"]) == GATES["common"]["torque_sanity_nm"][joint]
        assert 0.0 < sc.torque_ceiling(refs, "0.5", joint)["p95"] < sc.torque_ceiling(refs, "0.5", joint)["hi"] < ceiling["hi"]
    rows = {r["id"]: r for r in sc.build_rows(her(), refs, GATES, "walk-1p4")}
    assert rows["cadence"]["gate"] == 1 and rows["trunk_pitch_swing"]["reference"]["hi"] == GATES["gates"]["walk-1p4"]["trunk_pitch_peak_to_peak_deg"]


# ------------------------------------------------------------------------------ the result file and the figure

def result(tmp_path, **kw) -> dict:
    refs = sc.load_references([write_references(tmp_path / "refs", **kw)], GATES)
    h = her()
    return sc.build_result("walk-0p5", 0, h, sc.build_rows(h, refs, GATES, "walk-0p5"), refs, {"name": "wbc", "version": "2"},
                           {"controllers": {"sim/controllers/wbc.py": "0" * 16}}, outcome="completed", gate_findings=[])


def test_the_result_file_has_its_banner_no_path_or_time_and_is_the_same_bytes_twice(tmp_path):
    r = result(tmp_path)
    assert r["schema"] == "proto-scorecard/1" and r["generated_by"] == "fy proto scorecard walk-0p5" and "inputs" in r
    assert r["milestone"] == "walk-0p5" and r["seed"] == 0 and r["report_only"] == 1 and r["commanded_speed_mps"] == 0.5
    assert r["her"]["mean_speed_mps"] == pytest.approx(0.5) and r["her"]["steps"] == 9 and r["her"]["window"]["from_m"] == 2.0
    assert {x["id"] for x in r["rows"]} >= {"cadence", "step_length", "step_width", "double_support", "trunk_pitch_mean", "knee_hs", "torque_knee"}
    assert set(r["references"]) == {"walk_spatiotemporal", "walk_kinematics", "walk_static_knee", "joint_torques"}
    assert all(v["sha256"] and v["file"].endswith(".json") for v in r["references"].values())
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    pr.write(r, a)
    pr.write(result(tmp_path), b)
    text = a.read_text(encoding="utf-8")
    assert text == b.read_text(encoding="utf-8") and text == pr.dumps(json.loads(text))     # sorted keys, rounded, stable
    assert str(REPO) not in text and str(tmp_path) not in text and "/home/" not in text and "/tmp/" not in text and ":\\\\" not in text
    assert not any(k in text for k in ("timestamp", "created_at", "generated_at", "wall_s")) and "202" not in json.dumps(sorted(r))
    # a row's mark can be derived again from the stored numbers alone
    for row in json.loads(text)["rows"]:
        ref = row["reference"]
        assert row["mark"] == ("none" if ref is None else sc.mark(row["value"], ref["lo"], ref["hi"])["mark"])


@pytest.mark.parametrize("skip", [(), ("walk_kinematics.json", "walk_static_knee.json", "gait_extract.json", "walk_spatiotemporal.json")])
def test_the_figure_is_written_with_and_without_the_references(tmp_path, skip):
    p = tmp_path / "w.json"
    pr.write(result(tmp_path, skip=skip), p)
    png = sc.plot(pr.read(p), tmp_path / "scorecard.png")
    data = png.read_bytes()
    assert data[:8] == b"\x89PNG\r\n\x1a\n" and len(data) > 40_000
    assert int.from_bytes(data[16:20], "big") == 1600                       # readable at 1600 px wide: it is 1600 px wide


def test_the_command_runs_end_to_end_on_a_stub_walk_and_writes_under_the_cache_with_dev(tmp_path):
    def stub(milestone, seed, gates):
        return {"trace": synthetic_walk(), "case": CASE, "section_from_m": None, "outcome": "completed", "findings": [], "report": [],
                "controller": {"name": "wbc", "version": "2", "rate_hz": 500.0}}
    res, jp, png = sc.scorecard("walk-0p5", seed=3, dev=True, reference_dirs=[write_references(tmp_path / "refs")], root=tmp_path, run=stub)
    assert jp == tmp_path / ".fy-cache" / "proto" / "proto_scorecard_walk-0p5.json" and png == tmp_path / ".fy-cache" / "proto" / "scorecard_walk-0p5.png"
    assert pr.read(jp)["seed"] == 3 and pr.read(jp)["dev"] == 1 and png.stat().st_size > 40_000
    assert "sim/scripts/protoscore.py" in pr.read(jp)["inputs"]["harness"] and "sim/controllers/wbc.py" in pr.read(jp)["inputs"]["controllers"]
    res, jp, png = sc.scorecard("walk-0p5", seed=0, dev=False, reference_dirs=[write_references(tmp_path / "refs")], root=tmp_path, run=stub)
    assert jp == tmp_path / "sim" / "benchmarks" / "proto_scorecard_walk-0p5.json"
    assert png == tmp_path / "docs" / "memos" / "memo129-assets" / "scorecard_walk-0p5.png" and res["dev"] == 0


def test_fy_proto_scorecard_is_wired_into_the_proto_command_line():
    assert "fy proto scorecard <milestone>" in protogate.__doc__
    with pytest.raises(SystemExit) as e:
        protogate.main(["scorecard", "--help"])
    assert e.value.code == 0


def test_the_scorecard_is_not_taken_for_a_gate_result_and_writes_no_gate_result(tmp_path):
    (tmp_path / "sim" / "benchmarks").mkdir(parents=True)
    pr.write(result(tmp_path), tmp_path / "sim" / "benchmarks" / "proto_scorecard_walk-0p5.json")
    said = []
    assert protogate.status(tmp_path, say=said.append) == 0
    assert said == ["proto: no result files yet"] and protogate.result_files(tmp_path) == []
