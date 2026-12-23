"""
Memo 134: sim/scripts/gait_static.py, the quiet-standing knee, hip, ankle and pelvis angles of the Camargo et al. 2021 static trials, read
from the raw archives, beside each subject's straightest stance knee and heel-strike knee at 1.4 m/s from memo 131's walk_kinematics.json.

Offline, on synthetic static tables with known answers: the sign rule (the mapping's sign on the dataset's channel: the knee negative in
flexion, so a dataset -12 deg is 12 deg of flexion), each trial's mean, SD, peak-to-peak and duration, the 2 deg peak-to-peak drift flag,
the per-subject differences from the walking values, the across-subject median, quartiles, minimum and maximum, the prompt's out-of-range
finding (below -2 or above 15 deg), a subject with no static trial reported rather than dropped, the ik_offset check, and a deterministic,
stamped file. On Joe's PC, with the raw archives: the static trials are those the ingest hashed into the manifest, the sign puts every
subject's walking swing peak in flexion, and the tracked sim/benchmarks/walk_static_knee.json reproduces a fresh build.

Run from the repo root:
    python -m pytest tests/test_gait_static.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import gait_static as gst  # noqa: E402

MAPPING = yaml.safe_load((REPO / "sim" / "scenarios" / "gait" / "camargo_mapping.yaml").read_text(encoding="utf-8"))
RATE = 200.0  # Hz, the dataset's IK rate
N = 400       # samples: a 2 s trial, as the dataset's


def table(knee_r=-12.0, knee_l=-6.0, hip_r=3.0, hip_l=2.0, ankle_r=4.0, ankle_l=5.0, pelvis_list=-1.5, wobble=0.0, n=N):
    """A static IK table in the dataset's own signs: every channel constant, plus a sine of peak-to-peak `wobble` on knee_angle_r."""
    t = np.arange(n) / RATE
    w = 0.5 * wobble * np.sin(2 * np.pi * t / t[-1] * 3)
    return {"Header": t, "knee_angle_r": knee_r + w, "knee_angle_l": np.full(n, knee_l), "hip_flexion_r": np.full(n, hip_r),
            "hip_flexion_l": np.full(n, hip_l), "ankle_angle_r": np.full(n, ankle_r), "ankle_angle_l": np.full(n, ankle_l),
            "pelvis_list": np.full(n, pelvis_list), "pelvis_tilt": np.zeros(n)}


# ------------------------------------------------------------------------------ one trial

def test_the_sign_rule_is_the_mappings():
    s = gst.trial_stats(table(), MAPPING)
    assert s["knee_flexion_r_deg"]["mean"] == pytest.approx(12.0)    # knee_angle: sign -1, negative in flexion
    assert s["knee_flexion_l_deg"]["mean"] == pytest.approx(6.0)
    assert s["hip_flexion_r_deg"]["mean"] == pytest.approx(3.0)      # hip_flexion: sign +1
    assert s["hip_flexion_l_deg"]["mean"] == pytest.approx(2.0)
    assert s["ankle_dorsiflexion_r_deg"]["mean"] == pytest.approx(4.0)  # ankle_angle: sign +1; the mapping's -3.4 deg model offset not applied
    assert s["ankle_dorsiflexion_l_deg"]["mean"] == pytest.approx(5.0)
    assert s["pelvis_pitch_anterior_deg"]["mean"] == pytest.approx(1.5)  # minus pelvis_list (the mapping's pelvis_pitch)
    assert gst.sign_rule(MAPPING)["knee_flexion_r_deg"] == {"dataset": "knee_angle_r", "sign": -1}


def test_trial_mean_sd_ptp_and_duration():
    s = gst.trial_stats(table(wobble=1.0), MAPPING)
    k = s["knee_flexion_r_deg"]
    t = np.arange(N) / RATE
    want = 12.0 - 0.5 * np.sin(2 * np.pi * t / t[-1] * 3)
    assert k["mean"] == pytest.approx(float(want.mean()), abs=1e-12)
    assert k["sd"] == pytest.approx(float(want.std()), abs=1e-12)    # over the trial's frames, ddof 0
    assert k["ptp"] == pytest.approx(float(np.ptp(want)), abs=1e-12)
    assert k["min"] == pytest.approx(float(want.min())) and k["max"] == pytest.approx(float(want.max()))
    assert s["n_samples"] == N
    assert s["duration_s"] == pytest.approx((N - 1) / RATE)
    assert s["rate_hz"] == pytest.approx(RATE)


def test_a_trial_whose_knee_drifts_more_than_2_deg_peak_to_peak_is_flagged_not_dropped():
    assert gst.KNEE_DRIFT_PTP_DEG == 2.0
    quiet = gst.subject_static([("static_01", "a" * 64, table(wobble=1.5))], MAPPING)
    drifting = gst.subject_static([("static_01", "a" * 64, table(wobble=2.5))], MAPPING)
    assert quiet["drift"] == []
    assert drifting["drift"] == [{"trial": "static_01", "channel": "knee_flexion_r_deg", "ptp_deg": pytest.approx(2.5, abs=0.01)}]
    assert drifting["mean"]["knee_flexion_r_deg"] == pytest.approx(12.0, abs=0.01)  # still counted


def test_subject_mean_over_several_trials_and_a_subject_with_none():
    two = gst.subject_static([("static_01", "a" * 64, table(knee_r=-10.0)), ("static_02", "b" * 64, table(knee_r=-14.0))], MAPPING)
    assert two["n_trials"] == 2
    assert two["mean"]["knee_flexion_r_deg"] == pytest.approx(12.0)
    assert set(two["trials"]) == {"static_01", "static_02"} and two["trials"]["static_02"]["sha256"] == "b" * 64
    none = gst.subject_static([], MAPPING)
    assert none["n_trials"] == 0 and none["mean"] is None


# ------------------------------------------------------------------------------ against walking, across subjects

def test_per_subject_difference_from_the_walking_knee():
    walk = {"unscaled": {"knee_stance_min_deg": 9.0, "knee_hs_deg": 15.0, "knee_swing_peak_deg": 66.0},
            "scaled": {"knee_stance_min_deg": 8.5, "knee_hs_deg": 15.5, "knee_swing_peak_deg": 67.0}}
    d = gst.compare(standing_r=4.0, walk=walk)
    assert d["unscaled"]["stance_min_minus_standing_deg"] == pytest.approx(5.0)
    assert d["unscaled"]["hs_minus_standing_deg"] == pytest.approx(11.0)
    assert d["scaled"]["stance_min_minus_standing_deg"] == pytest.approx(4.5)
    assert d["scaled"]["hs_minus_standing_deg"] == pytest.approx(11.5)
    assert d["unscaled"]["knee_swing_peak_deg"] == 66.0


def test_across_subject_summary():
    s = gst.summary([1.0, 2.0, 3.0, 4.0, 10.0])
    assert s == {"n": 5, "median": 3.0, "q25": 2.0, "q75": 4.0, "iqr": 2.0, "min": 1.0, "max": 10.0,
                 "mean": pytest.approx(4.0), "sd": pytest.approx(float(np.std([1, 2, 3, 4, 10], ddof=1)))}
    assert gst.summary([])["n"] == 0


def test_a_standing_knee_below_minus_2_or_above_15_is_a_finding():
    assert (gst.STOP_LOW_DEG, gst.STOP_HIGH_DEG) == (-2.0, 15.0)
    means = {"S1": {"knee_flexion_r_deg": 5.0, "knee_flexion_l_deg": 4.0},
             "S2": {"knee_flexion_r_deg": -2.5, "knee_flexion_l_deg": 3.0},
             "S3": {"knee_flexion_r_deg": 6.0, "knee_flexion_l_deg": 15.2}}
    got = gst.out_of_range(means)
    assert got == [{"subject": "S2", "channel": "knee_flexion_r_deg", "deg": -2.5},
                   {"subject": "S3", "channel": "knee_flexion_l_deg", "deg": 15.2}]


def test_the_ik_offset_check_is_ik_minus_the_static_mean():
    ik = table(knee_r=-30.0, hip_r=20.0)
    static_mean = {"knee_angle_r": -12.0, "hip_flexion_r": 3.0}
    off = dict(ik, knee_angle_r=ik["knee_angle_r"] + 12.0, hip_flexion_r=ik["hip_flexion_r"] - 3.0)
    assert gst.offset_residual(ik, off, static_mean) == pytest.approx(0.0, abs=1e-12)
    off["hip_flexion_r"] = off["hip_flexion_r"] + 0.5
    assert gst.offset_residual(ik, off, static_mean) == pytest.approx(0.5)


# ------------------------------------------------------------------------------ the file

WALK = {"subjects": {s: {"unscaled": {"1.4": {"knee_stance_min_deg": m, "knee_hs_deg": h, "knee_swing_peak_deg": 66.0}},
                         "scaled": {"1.4": {"knee_stance_min_deg": m - 0.3, "knee_hs_deg": h + 0.2, "knee_swing_peak_deg": 67.0}}}
                     for s, m, h in (("S1", 9.0, 14.0), ("S2", 11.0, 16.0), ("S3", 7.0, 12.0))}}


def _fake_reader(subject):
    knee = {"S1": -4.0, "S2": -8.0, "S3": None}[subject]
    if knee is None:
        return {"static_ik": [], "static_ik_offset": [], "treadmill": None}
    ik = table(knee_r=knee)
    off = {k: (v - np.mean(v) if k != "Header" else v) for k, v in ik.items()}
    walk_ik = table(knee_r=-40.0)
    walk_off = {k: (v - np.mean(ik[k]) if k != "Header" else v) for k, v in walk_ik.items()}
    return {"static_ik": [("static_01", "c" * 64, ik)], "static_ik_offset": [("static_01", "d" * 64, off)],
            "treadmill": ("treadmill_01_01", walk_ik, walk_off)}


def _fixture(tmp_path):
    spec = tmp_path / "ingest_spec.yaml"
    spec.write_text(yaml.safe_dump({"subjects": ["S1", "S2", "S3"]}), encoding="utf-8")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"files_sha256": {"S1/static_01/ik": "c" * 64, "S2/static_01/ik": "c" * 64}}), encoding="utf-8")
    walk = tmp_path / "walk_kinematics.json"
    walk.write_text(json.dumps(WALK), encoding="utf-8")
    return dict(spec_path=spec, manifest_path=manifest, walk_path=walk, reader=_fake_reader)


def test_build_per_subject_and_summary(tmp_path):
    obj = gst.build(**_fixture(tmp_path))
    s1 = obj["subjects"]["S1"]
    assert s1["standing"]["knee_flexion_r_deg"] == pytest.approx(4.0)
    assert s1["walking_1p4"]["unscaled"]["stance_min_minus_standing_deg"] == pytest.approx(5.0)
    assert s1["static_ik_in_manifest"] is True
    assert s1["ik_offset"]["static_mean_abs_max_deg"] == pytest.approx(0.0, abs=1e-12)
    assert s1["ik_offset"]["treadmill_residual_max_deg"] == pytest.approx(0.0, abs=1e-12)
    assert obj["no_static_trial"] == ["S3"]
    assert obj["subjects"]["S3"]["standing"] is None
    sm = obj["summary"]
    assert sm["standing"]["knee_flexion_r_deg"]["n"] == 2
    assert sm["standing"]["knee_flexion_r_deg"]["median"] == pytest.approx(6.0)
    assert sm["unscaled"]["stance_min_minus_standing_deg"]["median"] == pytest.approx(4.0)  # (9 - 4, 11 - 8)
    assert obj["out_of_range"] == []


def test_build_is_deterministic_and_stamped(tmp_path):
    kw = _fixture(tmp_path)
    a, b = gst.dumps(gst.build(**kw)), gst.dumps(gst.build(**kw))
    assert a == b
    obj = json.loads(a)
    assert list(obj) == sorted(obj)
    assert obj["schema"] == "walk-static-knee/1"
    assert obj["generated_by"].startswith("sim/scripts/gait_static.py")
    assert obj["inputs"].startswith("sha256:")
    assert len(obj["dataset_manifest_sha256"]) == 64
    assert not {"timestamp", "date", "generated_at", "git_commit", "git_dirty"} & set(obj)
    assert str(tmp_path) not in a and str(tmp_path).replace("\\", "/") not in a
    assert "\r" not in a and a.endswith("\n")


def test_extract_writes_only_its_own_file(tmp_path, monkeypatch):
    kw = _fixture(tmp_path)
    out = tmp_path / "bench" / "walk_static_knee.json"
    for k, v in (("SPEC_FILE", kw["spec_path"]), ("MANIFEST_FILE", kw["manifest_path"]), ("WALK_FILE", kw["walk_path"]), ("OUT_FILE", out)):
        monkeypatch.setattr(gst, k, v)
    monkeypatch.setattr(gst, "raw_reader", lambda: _fake_reader)
    before = set(tmp_path.rglob("*"))
    assert gst.main(["extract", "--write"]) == 0
    assert set(tmp_path.rglob("*")) - before == {out.parent, out}


def test_figure_renders_from_a_build(tmp_path):
    obj = json.loads(gst.dumps(gst.build(**_fixture(tmp_path))))
    assert gst.figure(obj, tmp_path / "f.png").stat().st_size > 10_000


# ------------------------------------------------------------------------------ the real data (Joe's PC)

def _raw_present():
    try:
        return (gst.ic.raw_dir() / "AB06.zip").exists()
    except Exception:
        return False


RAW = pytest.mark.skipif(not _raw_present(), reason="raw Camargo archives not present (CAMARGO_RAW_DIR or sim/local_config.json)")


@RAW
def test_the_static_trials_are_those_the_ingest_hashed():
    reader = gst.raw_reader()
    manifest = json.loads(gst.MANIFEST_FILE.read_text(encoding="utf-8"))["files_sha256"]
    got = reader("AB06")["static_ik"]
    assert got and all(manifest[f"AB06/{stem}/ik"] == sha for stem, sha, _ in got)


@pytest.mark.skipif(not gst.WALK_FILE.exists(), reason="walk_kinematics.json not present")
def test_the_sign_puts_every_subjects_walking_swing_peak_in_flexion():
    """The sign check the prompt asks for: the same mapping sign gives each subject's 1.4 m/s swing peak (memo 131) as flexion, between 45
    and 85 deg (a sign check, several times looser than the 60 to 70 deg expected, as memo 131's bounds)."""
    walk = json.loads(gst.WALK_FILE.read_text(encoding="utf-8"))["subjects"]
    assert gst.sign_rule(MAPPING)["knee_flexion_r_deg"]["sign"] == MAPPING["joints"]["knee_right"]["sign"] == -1
    assert all(45 < s["unscaled"]["1.4"]["knee_swing_peak_deg"] < 85 for s in walk.values())


@RAW
@pytest.mark.skipif(not gst.OUT_FILE.exists(), reason="the tracked file is not written yet")
def test_the_tracked_file_reproduces_a_fresh_build():
    assert gst.dumps(gst.build()) == gst.OUT_FILE.read_text(encoding="utf-8")
