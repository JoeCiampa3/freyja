"""
Memo 128: sim/scripts/gait_spatiotemporal.py, the human walking timing reference for the controller gates (M3, M4), scaled to Freyja's leg.

Checks, offline on a synthetic fixture whose answers are worked by hand: the per-stride measures (stride time, double support from the event
phases, step width from the heel markers), the band statistic, Hof (1996) scaling (subjects that obey one dimensionless law collapse onto one
value at Freyja's leg length, though their unscaled values differ), the refusal to extrapolate past the speeds the subjects walked, the
per-subject report where Freyja's v^ leaves one subject's own range, the exclusion sets, and that the file is deterministic and carries the
manifest hash, the model hash and Freyja's leg length. On Joe's PC, with the processed Camargo arrays: double support from the events agrees
with the phase-normalised stance flags, and the tracked sim/benchmarks/walk_spatiotemporal.json reproduces a fresh build.

Run from the repo root:
    python -m pytest tests/test_gait_spatiotemporal.py
"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import gait_spatiotemporal as gs  # noqa: E402
import retarget  # noqa: E402

G = 9.81
PROCESSED = REPO / "data" / "camargo2021" / "processed" / "AB06.npz"
SPEEDS = (0.5, 1.4, 1.6)


# ------------------------------------------------------------------------------ a synthetic dataset that obeys one dimensionless law

def s_hat(v_hat):
    return 0.35 + 0.9 * v_hat


def ds_of(v_hat):
    return 0.40 - 0.35 * v_hat


W_HAT = 0.12  # step width over leg length


def _strides(leg_m, v, n=3):
    """n identical strides of a subject with hip-to-ankle length leg_m at speed v that follow s_hat, ds_of and W_HAT exactly."""
    vh = v / math.sqrt(G * leg_m)
    s = s_hat(vh) * leg_m
    T = 2 * s / v
    ds = ds_of(vh)
    hs = 0.5
    w = W_HAT * leg_m
    fm = np.zeros((n, 101, 2, 2, 3))
    fm[:, :, 0, 0, 0] = w / 2   # right heel x (lab x: the subject's right)
    ph = np.linspace(0, 1, 101)
    fm[:, :, 1, 0, 0] = -w / 2 + 0.3 * (ph - hs)  # left heel x, a ramp through -w/2 at the left heel strike (tests the interpolation)
    return {"duration_s": np.full(n, T), "toe_off_phase": np.full(n, hs + ds / 2), "contra_hs_phase": np.full(n, hs),
            "contra_to_phase": np.full(n, ds / 2), "foot_markers": fm}


def _subjects(heights=(1.52, 1.65, 1.74, 1.80)):
    out = {}
    for i, h in enumerate(heights):
        L = retarget.SUBJECT_LEG_FRACTION * h
        out[f"S{i + 1}"] = {"height_m": h, "speeds": {str(v): gs.subject_speed_means(_strides(L, v), v) for v in SPEEDS}}
    return out


def _fixture(tmp_path, heights=(1.52, 1.65, 1.74, 1.80)):
    """A processed directory, a manifest and a gait spec for the synthetic subjects."""
    proc = tmp_path / "processed"
    proc.mkdir()
    subjects = {}
    for i, h in enumerate(heights):
        name = f"S{i + 1}"
        L = retarget.SUBJECT_LEG_FRACTION * h
        arrays = {f"{v}_{k}": a for v in SPEEDS for k, a in _strides(L, v).items()}
        np.savez(proc / f"{name}.npz", **arrays)
        subjects[name] = {"height_m": h, "strides": {str(v): 3 for v in SPEEDS}}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"subjects": subjects}, sort_keys=True), encoding="utf-8")
    spec = tmp_path / "spec.yaml"
    spec.write_text(yaml.safe_dump({"speeds_mps": list(SPEEDS), "offset_subjects": ["S2"], "pitch_flag_subjects": ["S3", "S4"]}),
                    encoding="utf-8")
    return manifest, proc, spec


# ------------------------------------------------------------------------------ per stride

def test_stride_measures_from_the_event_phases():
    m = gs.stride_measures(duration_s=[1.0, 1.2], toe_off_phase=[0.62, 0.64], contra_hs_phase=[0.50, 0.50], contra_to_phase=[0.12, 0.15])
    assert m["stride_s"] == pytest.approx([1.0, 1.2])
    # double support: right heel strike to left toe-off, then left heel strike to right toe-off
    assert m["double_support_frac"] == pytest.approx([0.12 + 0.12, 0.15 + 0.14])


def test_step_width_reads_the_left_heel_at_its_own_strike():
    st = _strides(0.8, 1.4)
    w = gs.step_width_m(st["foot_markers"], st["contra_hs_phase"])
    assert w == pytest.approx(np.full(3, W_HAT * 0.8), abs=1e-12)


def test_subject_means_use_the_treadmill_speed_and_the_mean_stride():
    st = _strides(0.8, 1.4)
    st["duration_s"] = np.array([1.0, 1.1, 1.2])
    m = gs.subject_speed_means(st, 1.4)
    assert m["n"] == 3
    assert m["stride_s"] == pytest.approx(1.1)
    assert m["step_length_m"] == pytest.approx(1.4 * 1.1 / 2)  # treadmill step length: speed x mean step time
    assert m["cadence_spm"] == pytest.approx(120 / 1.1)        # = 60 v / s, so cadence and step length stay consistent


# ------------------------------------------------------------------------------ band and scaling

def test_band_is_mean_sample_sd_and_two_sd():
    b = gs.band([1.0, 2.0, 3.0, 4.0])
    sd = float(np.std([1, 2, 3, 4], ddof=1))
    assert b == pytest.approx({"n": 4, "mean": 2.5, "sd": sd, "lo": 2.5 - 2 * sd, "hi": 2.5 + 2 * sd})


def test_dimensionless_numbers_follow_hof():
    L, v, s = 0.8, 1.4, 0.7
    assert gs.v_hat(v, L) == pytest.approx(v / math.sqrt(G * L))
    f = v / s  # step frequency
    assert gs.f_hat(f, L) == pytest.approx(gs.v_hat(v, L) / (s / L))  # f^ = v^ / s^


def test_scaling_collapses_subjects_that_obey_one_law():
    subs = _subjects()
    L_F = 0.806
    ref = gs.reference(subs, L_F, exclusions={})
    for sp in ("0.5", "1.4"):
        v = float(sp)
        vh = v / math.sqrt(G * L_F)
        sc, un = ref["bands"][sp]["all"]["scaled"], ref["bands"][sp]["all"]["unscaled"]
        assert sc["step_length_m"]["mean"] == pytest.approx(s_hat(vh) * L_F)
        assert sc["step_length_m"]["sd"] == pytest.approx(0.0, abs=1e-9)
        assert sc["cadence_spm"]["mean"] == pytest.approx(60 * v / (s_hat(vh) * L_F))
        assert sc["stride_s"]["mean"] == pytest.approx(2 * s_hat(vh) * L_F / v)
        assert sc["double_support_frac"]["mean"] == pytest.approx(ds_of(vh))
        assert sc["step_width_m"]["mean"] == pytest.approx(W_HAT * L_F)
        assert un["step_length_m"]["sd"] > 0.01  # unscaled, the same law spreads with leg length
        assert ref["subjects"]["S1"]["scaled"][sp]["step_length_m"] == pytest.approx(s_hat(vh) * L_F)


def test_a_subject_with_freyjas_leg_keeps_its_own_values():
    h = 0.806 / retarget.SUBJECT_LEG_FRACTION
    subs = _subjects(heights=(1.52, h, 1.80))
    ref = gs.reference(subs, 0.806, exclusions={})
    for sp in ("0.5", "1.4"):
        own, scaled = subs["S2"]["speeds"][sp], ref["subjects"]["S2"]["scaled"][sp]
        for q in ("step_length_m", "cadence_spm", "double_support_frac", "step_width_m", "stride_s"):
            assert scaled[q] == pytest.approx(own[q])


def test_piecewise_linear_runs_through_the_points_and_extends_its_end_segments():
    x, y = [0.2, 0.5, 0.6], [1.0, 2.0, 2.2]
    assert gs.interp_linear(x, y, 0.5) == pytest.approx(2.0)
    assert gs.interp_linear(x, y, 0.55) == pytest.approx(2.1)
    assert gs.interp_linear(x, y, 0.1) == pytest.approx(1.0 - 0.1 / 0.3)  # the first segment extended
    assert gs.interp_linear(x, y, 0.7) == pytest.approx(2.4)            # the last segment extended


def test_on_curved_data_the_line_misses_a_point_and_piecewise_does_not():
    """A subject with Freyja's leg whose s^ is curved in v^: the line's value at its own 1.4 m/s differs from what it walked (the line's
    residual there), piecewise linear gives back its own value."""
    L_F = 0.806
    subs = {"S1": {"height_m": L_F / retarget.SUBJECT_LEG_FRACTION, "speeds": {}}}
    for v in SPEEDS:
        vh = v / math.sqrt(G * L_F)
        s = 1.2 * math.sqrt(vh) * L_F
        T = 2 * s / v
        subs["S1"]["speeds"][str(v)] = {"n": 1, "stride_s": T, "cadence_spm": 120 / T, "step_length_m": s, "double_support_frac": 0.3,
                                        "step_width_m": 0.1}
    line = gs.reference(subs, L_F, exclusions={})["subjects"]["S1"]["scaled"]["1.4"]["step_length_m"]
    piece = gs.reference(subs, L_F, exclusions={}, form="piecewise")["subjects"]["S1"]["scaled"]["1.4"]["step_length_m"]
    own = subs["S1"]["speeds"]["1.4"]["step_length_m"]
    assert piece == pytest.approx(own)
    assert abs(line - own) > 1e-3


def test_refuses_to_extrapolate_past_the_speeds_walked():
    with pytest.raises(gs.ExtrapolationError, match="1.4"):
        gs.reference(_subjects(), 0.30, exclusions={})  # v^ at 1.4 m/s = 0.816, above every subject's 1.6 m/s


def test_reports_where_freyja_leaves_one_subjects_own_range():
    subs = _subjects(heights=(1.52, 1.80))  # L 0.746 and 0.884 m
    L_F = 0.806
    ref = gs.reference(subs, L_F, exclusions={})
    out = ref["extrapolation"]["per_subject"]["0.5"]
    # S1's leg is shorter than Freyja's, so Freyja's v^ at 0.5 m/s is below S1's own lowest v^ by sqrt(L1 / L_F) - 1
    assert out == {"S1": pytest.approx(math.sqrt(retarget.SUBJECT_LEG_FRACTION * 1.52 / L_F) - 1)}
    assert ref["extrapolation"]["per_subject"]["1.4"] == {}
    assert ref["extrapolation"]["outside_pooled_range"] is False


def test_exclusion_sets_count_subjects():
    ref = gs.reference(_subjects(), 0.806, exclusions={"offset": ["S2"], "pitch_flagged": ["S3", "S4"]})
    b = ref["bands"]["1.4"]
    assert b["all"]["scaled"]["step_length_m"]["n"] == 4
    assert b["without_offset"]["scaled"]["step_length_m"]["n"] == 3
    assert b["without_pitch_flagged"]["scaled"]["step_length_m"]["n"] == 2


def test_freyja_legs_from_the_model():
    import mujoco
    import simrun
    model = mujoco.MjModel.from_xml_path(str(simrun.MODEL_FILE))
    hip_ankle, hip_floor = gs.freyja_legs(model)
    assert hip_ankle == pytest.approx(retarget.leg_length_ratio(model, 1.7) * retarget.SUBJECT_LEG_FRACTION * 1.7)
    assert hip_ankle < hip_floor < hip_ankle + 0.15


# ------------------------------------------------------------------------------ the file

def test_build_is_deterministic_and_stamped(tmp_path):
    manifest, proc, spec = _fixture(tmp_path)
    a = gs.dumps(gs.build(manifest_path=manifest, processed=proc, spec_path=spec))
    b = gs.dumps(gs.build(manifest_path=manifest, processed=proc, spec_path=spec))
    assert a == b
    obj = json.loads(a)
    assert list(obj) == sorted(obj)
    assert obj["schema"] == "walk-spatiotemporal/1"
    assert obj["generated_by"].startswith("sim/scripts/gait_spatiotemporal.py")
    assert obj["inputs"].startswith("sha256:")
    assert len(obj["dataset_manifest_sha256"]) == 64 and len(obj["model_sha256"]) == 64
    assert 0.6 < obj["freyja"]["leg_hip_ankle_m"] < 1.0
    assert obj["exclusions"] == {"offset": ["S2"], "pitch_flagged": ["S3", "S4"]}
    assert not {"timestamp", "date", "generated_at", "git_commit", "git_dirty"} & set(obj)
    assert obj["bands"]["1.4"]["all"]["scaled"]["step_length_m"]["sd"] == pytest.approx(0.0, abs=1e-4)
    # linear synthetic data: the sensitivities agree with the band (the power law only where the line is close to one)
    pw = obj["sensitivity"]["piecewise_linear"]["1.4"]
    assert pw["step_length_m"]["mean"] == pytest.approx(obj["bands"]["1.4"]["all"]["scaled"]["step_length_m"]["mean"], abs=2e-4)
    assert pw["double_support_frac"]["mean"] == pytest.approx(obj["bands"]["1.4"]["all"]["scaled"]["double_support_frac"]["mean"], abs=2e-4)


def test_extract_writes_only_its_own_file(tmp_path, monkeypatch):
    manifest, proc, spec = _fixture(tmp_path)
    out = tmp_path / "bench" / "walk_spatiotemporal.json"
    monkeypatch.setattr(gs, "MANIFEST_FILE", manifest)
    monkeypatch.setattr(gs, "PROCESSED_DIR", proc)
    monkeypatch.setattr(gs, "SPEC_FILE", spec)
    monkeypatch.setattr(gs, "OUT_FILE", out)
    before = {p for p in tmp_path.rglob("*")}
    assert gs.main(["extract", "--write"]) == 0
    assert {p for p in tmp_path.rglob("*")} - before == {out.parent, out}


# ------------------------------------------------------------------------------ the real data (Joe's PC)

def _without_short_runs(flags, stride_s, min_s):
    """Stance flags (101-point phase grid, the last dropped) with the interior runs shorter than min_s removed: the ingest's contact rule
    (`min_contact_s`) drops them when it finds the events, but the per-sample flags keep them (plate readings near the threshold)."""
    out = flags.copy()
    n = flags.shape[-1]
    for i in range(flags.shape[0]):
        for k in range(flags.shape[1]):
            j = 0
            while j < n:
                if flags[i, k, j]:
                    e = j
                    while e < n and flags[i, k, e]:
                        e += 1
                    if j > 0 and e < n and (e - j) / n * stride_s[i] < min_s:
                        out[i, k, j:e] = False
                    j = e
                else:
                    j += 1
    return out


@pytest.mark.skipif(not PROCESSED.exists(), reason="processed Camargo arrays not present")
def test_double_support_from_the_events_agrees_with_the_stance_flags():
    """The event phases are exact (1 kHz plates); the stance flags are the same threshold sampled at 1% of the stride. Once the short runs
    the ingest's contact rule drops are removed from the flags, four boundaries each off by at most one sample bound a stride's difference
    by 0.04. The first double support starts exactly on sample 0 (the right heel strike), so the flags count it half a sample long on average
    (+0.005); the other boundaries' quantisation is uniform (SD 1/sqrt(12) sample each). At 0.5 m/s, where AB06's plates show no short
    runs, the mean difference is that bias within 3 SD of the quantisation noise of the mean."""
    spec = yaml.safe_load((REPO / "data" / "camargo2021" / "ingest_spec.yaml").read_text(encoding="utf-8"))
    z = np.load(PROCESSED)
    for sp in ("0.5", "1.4", "1.6"):
        T = z[f"{sp}_duration_s"]
        ev = gs.stride_measures(T, z[f"{sp}_toe_off_phase"], z[f"{sp}_contra_hs_phase"], z[f"{sp}_contra_to_phase"])["double_support_frac"]
        raw = z[f"{sp}_fp"][:, :, :100, 6] > 0.5
        clean = _without_short_runs(raw, T, spec["min_contact_s"])
        flags = (clean[:, 0] & clean[:, 1]).mean(axis=1)
        assert np.abs(ev - flags).max() <= 0.04
        if sp == "0.5":
            assert (raw == clean).all()
            sigma = math.sqrt(3 / 12) / 100 / math.sqrt(len(T))
            assert abs(float(np.mean(flags - ev)) - 0.005) <= 3 * sigma


@pytest.mark.skipif(not (PROCESSED.exists() and gs.OUT_FILE.exists()), reason="needs the processed Camargo arrays and the tracked file (Joe's PC)")
def test_the_tracked_file_reproduces_a_fresh_build():
    assert gs.dumps(gs.build()) == gs.OUT_FILE.read_text(encoding="utf-8")
