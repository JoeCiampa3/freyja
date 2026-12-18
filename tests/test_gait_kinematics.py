"""
Memo 131: sim/scripts/gait_kinematics.py, the human knee, pelvis-height and heel-lift reference for the whole-body controller, scaled to
Freyja's leg the way memo 128 scaled cadence and step length.

Checks, offline on a synthetic fixture whose answers are known by construction: the knee's flexion sign and its five stride points (heel
strike, loading peak, the straightest point between that peak and the contralateral heel strike, toe-off, swing peak) on a knee curve with a
known minimum; the pelvis's per-stride peak-to-peak and the phases of its lows and highs on a curve with a known peak-to-peak; the heel-lift
phase on a heel marker with a known lift, interpolated between phase samples, at the chosen rise and the two sensitivities; that the vertical
lab axis is read from the dataset mapping; Hof (1996) scaling of angles, phases, lengths and whole curves (subjects that obey one
dimensionless law collapse onto one value at Freyja's leg); the exclusion sets; the refusal to extrapolate (memo 128's guard); and that the
file is deterministic and stamped. On Joe's PC, with the processed Camargo arrays: the lab's vertical axis is y by the plates, the pelvis and
the heel marker, the knee sign gives a swing peak in flexion, and the tracked sim/benchmarks/walk_kinematics.json reproduces a fresh build.

Run from the repo root:
    python -m pytest tests/test_gait_kinematics.py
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

import gait_kinematics as gk  # noqa: E402
import gait_spatiotemporal as gs  # noqa: E402
import retarget  # noqa: E402

G = 9.81
PROCESSED = REPO / "data" / "camargo2021" / "processed" / "AB06.npz"
SPEEDS = (0.5, 1.4, 1.6)
PH = np.linspace(0.0, 1.0, 101)
MAPPING = yaml.safe_load((REPO / "sim" / "scenarios" / "gait" / "camargo_mapping.yaml").read_text(encoding="utf-8"))
CH = retarget._channels()
KNEE, PTY = CH.index("knee_angle_r"), CH.index("pelvis_ty")


# ------------------------------------------------------------------------------ a synthetic dataset that obeys one dimensionless law

TO, CHS, CTO = 0.62, 0.50, 0.12  # toe-off, contralateral heel strike and toe-off phases of every synthetic stride
KNOTS = (0.0, 0.15, 0.40, 0.50, 0.62, 0.72, 1.0)


def knee_law(vh):
    """Knee flexion (deg) at KNOTS for dimensionless speed vh: heel strike, loading peak (0.15), the stance minimum (0.40), contralateral heel
    strike, toe-off (35 deg), swing peak (0.72), the next heel strike. Linear in vh, so every phase point of the curve is too."""
    return np.array([4 + 5 * vh, 10 + 20 * vh, 2 + 6 * vh, 8.0, 35.0, 50 + 15 * vh, 4 + 5 * vh])


def knee_curve(vh):
    return np.interp(PH, KNOTS, knee_law(vh))


def ptp_hat(vh):
    """Pelvis peak-to-peak over leg length."""
    return 0.02 + 0.03 * vh


def pelvis_curve(a):
    """Peak-to-peak a; lows at 0.05 and 0.55, highs at 0.30 and 0.80 (two per stride)."""
    return 0.95 + 0.5 * a * np.cos(4 * np.pi * (PH - 0.3))


HEEL_FLOOR, HEEL_FROM, HEEL_RATE = 0.02, 0.30, 0.4  # m, phase, m per unit phase: flat to 0.30, then a linear rise


def heel_curve():
    """Flat at HEEL_FLOOR to phase 0.30, rising at HEEL_RATE to 0.75, falling back to the floor at 1.0. A rise r is crossed at 0.30 + r / 0.4."""
    top = HEEL_FLOOR + HEEL_RATE * (0.75 - HEEL_FROM)
    return np.interp(PH, (0.0, HEEL_FROM, 0.75, 1.0), (HEEL_FLOOR, HEEL_FLOOR, top, HEEL_FLOOR))


def _strides(leg_m, v, n=3):
    vh = v / math.sqrt(G * leg_m)
    s = (0.35 + 0.9 * vh) * leg_m
    ik = np.zeros((n, 101, len(CH)))
    ik[:, :, KNEE] = -knee_curve(vh)                       # the dataset's knee_angle is negative in flexion
    ik[:, :, PTY] = pelvis_curve(ptp_hat(vh) * leg_m)
    fm = np.zeros((n, 101, 2, 2, 3))
    fm[:, :, 0, 0, 1] = heel_curve()                       # right heel, lab y (up)
    return {"duration_s": np.full(n, 2 * s / v), "toe_off_phase": np.full(n, TO), "contra_hs_phase": np.full(n, CHS),
            "contra_to_phase": np.full(n, CTO), "foot_markers": fm, "ik": ik}


HIP_OS = [-0.07, -0.07, 0.087]


def _fixture(tmp_path, heights=(1.52, 1.65, 1.74, 1.80)):
    proc = tmp_path / "processed"
    proc.mkdir()
    subjects = {}
    for i, h in enumerate(heights):
        name = f"S{i + 1}"
        L = retarget.SUBJECT_LEG_FRACTION * h
        arrays = {f"{v}_{k}": a for v in SPEEDS for k, a in _strides(L, v).items()}
        np.savez(proc / f"{name}.npz", hip_in_pelvis_os_m=np.array(HIP_OS), **arrays)
        subjects[name] = {"height_m": h, "strides": {str(v): 3 for v in SPEEDS}, "hip_in_pelvis_os_m": HIP_OS}
    manifest = tmp_path / "manifest.json"
    manifest.write_text(json.dumps({"subjects": subjects}, sort_keys=True), encoding="utf-8")
    spec = tmp_path / "spec.yaml"
    spec.write_text(yaml.safe_dump({"speeds_mps": list(SPEEDS), "offset_subjects": ["S2"], "pitch_flag_subjects": ["S3", "S4"]}),
                    encoding="utf-8")
    return manifest, proc, spec


def _build(tmp_path, **kw):
    manifest, proc, spec = _fixture(tmp_path, **kw)
    return gk.build(manifest_path=manifest, processed=proc, spec_path=spec)


# ------------------------------------------------------------------------------ axes and signs

def test_the_vertical_lab_axis_comes_from_the_mapping():
    assert gk.vertical_axis(MAPPING) == (1, 1.0)  # lab y: the model's z row of lab_to_model is [0, 1, 0]
    other = {"frame": {"lab_to_model": [[1, 0, 0], [0, 1, 0], [0, 0, -1]]}}
    assert gk.vertical_axis(other) == (2, -1.0)


def test_knee_flexion_takes_the_mappings_sign():
    ik = _strides(0.8, 1.4)["ik"]
    assert gk.knee_flexion(ik, MAPPING) == pytest.approx(np.broadcast_to(knee_curve(1.4 / math.sqrt(G * 0.8)), (3, 101)))


# ------------------------------------------------------------------------------ per stride

def test_knee_points_on_a_curve_with_a_known_minimum():
    vh = 0.4
    flex = np.tile(knee_curve(vh), (2, 1))
    m = gk.knee_measures(flex, toe_off_phase=[TO, TO], contra_hs_phase=[CHS, CHS])
    law = knee_law(vh)
    assert m["knee_hs_deg"] == pytest.approx([law[0]] * 2)
    assert m["knee_loading_peak_deg"] == pytest.approx([law[1]] * 2)
    assert m["knee_loading_peak_phase"] == pytest.approx([0.15] * 2)
    assert m["knee_stance_min_deg"] == pytest.approx([law[2]] * 2)
    assert m["knee_stance_min_phase"] == pytest.approx([0.40] * 2)
    assert not m["knee_stance_min_at_window_end"].any()
    assert m["knee_toe_off_deg"] == pytest.approx([35.0] * 2)
    assert m["knee_swing_peak_deg"] == pytest.approx([law[5]] * 2)
    assert m["knee_swing_peak_phase"] == pytest.approx([0.72] * 2)


def test_knee_toe_off_is_interpolated_and_the_stance_window_ends_at_the_contralateral_strike():
    flex = np.tile(knee_curve(0.4), (1, 1))
    m = gk.knee_measures(flex, toe_off_phase=[0.565], contra_hs_phase=[0.35])
    assert m["knee_toe_off_deg"] == pytest.approx([float(np.interp(0.565, PH, flex[0]))])
    # the minimum at 0.40 lies past a contralateral strike at 0.35: the window's own end is the straightest point, and it is flagged
    assert m["knee_stance_min_phase"] == pytest.approx([0.35])
    assert m["knee_stance_min_at_window_end"].all()


def test_pelvis_peak_to_peak_and_the_phases_of_each_steps_low_and_high():
    y = np.tile(pelvis_curve(0.04), (2, 1)) + np.array([[0.0], [0.1]])  # a constant offset changes nothing
    m = gk.pelvis_measures(y, contra_hs_phase=[CHS, CHS])
    assert m["pelvis_ptp_m"] == pytest.approx([0.04, 0.04], abs=1e-12)
    assert m["pelvis_right_step_low_phase"] == pytest.approx([0.05] * 2)
    assert m["pelvis_right_step_high_phase"] == pytest.approx([0.30] * 2)
    assert m["pelvis_left_step_low_phase"] == pytest.approx([0.55] * 2)
    assert m["pelvis_left_step_high_phase"] == pytest.approx([0.80] * 2)
    assert m["curve"].mean(axis=1) == pytest.approx([0.0, 0.0], abs=1e-12)  # each stride's own mean removed
    assert m["curve"][0] == pytest.approx(m["curve"][1])


def test_curve_extremes_are_the_mean_curves():
    c = np.cos(2 * np.pi * (PH - 0.2))  # one high at 0.2, one low at 0.7
    assert gk.curve_extremes(c) == {"low_phase": pytest.approx(0.70), "high_phase": pytest.approx(0.20)}


@pytest.mark.parametrize("rise", [0.005, 0.010, 0.020])
def test_heel_lift_on_a_marker_with_a_known_lift(rise):
    y = np.tile(heel_curve(), (2, 1))
    got = gk.heel_lift_phase(y, start_phase=[CTO, CTO], toe_off_phase=[TO, TO], rise_m=rise)
    assert got == pytest.approx([HEEL_FROM + rise / HEEL_RATE] * 2, abs=1e-12)  # between samples: linear interpolation


def rolling_heel():
    """As the real posterior heel marker (memo 131): lowest at heel strike, 15 mm below its flat-foot height, climbing to it by phase 0.10
    as the foot rolls flat about the heel."""
    y = heel_curve().copy()
    y[:11] -= np.linspace(0.015, 0.0, 11)
    return y


def test_heel_lift_counts_from_the_lowest_point_in_single_support():
    got = gk.heel_lift_phase(rolling_heel()[None], start_phase=[CTO], toe_off_phase=[TO], rise_m=0.010)
    assert got == pytest.approx([HEEL_FROM + 0.010 / HEEL_RATE], abs=1e-12)


def test_from_heel_strike_the_roll_to_foot_flat_is_read_as_lift():
    """The literal reference (the lowest point over all of stance), kept as a sensitivity: on the rolling heel it is the heel-strike
    instant, and the 10 mm rise is crossed during the roll, at 10 mm / (15 mm per 0.10 of phase) = 0.0667."""
    got = gk.heel_lift_phase(rolling_heel()[None], start_phase=[0.0], toe_off_phase=[TO], rise_m=0.010)
    assert got == pytest.approx([0.10 * 10 / 15], abs=1e-12)


def test_heel_lift_that_never_happens_is_an_error_not_a_dropped_stride():
    with pytest.raises(ValueError, match="stride 0"):
        gk.heel_lift_phase(np.full((1, 101), 0.02), start_phase=[CTO], toe_off_phase=[TO], rise_m=0.010)


def test_subject_speed_means():
    L = 0.8
    st = _strides(L, 1.4)
    m = gk.subject_speed(st, MAPPING, hip_in_pelvis_os=HIP_OS)
    vh = 1.4 / math.sqrt(G * L)
    assert m["n"] == 3
    assert m["scalars"]["knee_stance_min_deg"] == pytest.approx(knee_law(vh)[2])
    assert m["scalars"]["pelvis_ptp_m"] == pytest.approx(ptp_hat(vh) * L, abs=1e-12)
    assert m["scalars"]["hip_mid_ptp_m"] == pytest.approx(ptp_hat(vh) * L, abs=1e-12)  # pelvis not rotating: the hips move with it
    assert m["scalars"]["heel_lift_phase"] == pytest.approx(HEEL_FROM + gk.HEEL_RISE_M / HEEL_RATE)
    assert m["scalars"]["heel_lift_minus_contra_hs"] == pytest.approx(HEEL_FROM + gk.HEEL_RISE_M / HEEL_RATE - CHS)
    assert m["scalars"]["heel_lift_minus_toe_off"] == pytest.approx(HEEL_FROM + gk.HEEL_RISE_M / HEEL_RATE - TO)
    assert m["scalars"]["toe_off_phase"] == pytest.approx(TO)
    assert m["scalars"]["contra_hs_phase"] == pytest.approx(CHS)
    assert m["curves"]["knee_flexion_deg"] == pytest.approx(knee_curve(vh))
    assert m["curves"]["pelvis_height_m"] == pytest.approx(pelvis_curve(ptp_hat(vh) * L) - pelvis_curve(ptp_hat(vh) * L).mean())
    assert m["scalars"]["pelvis_low_phase"] in (pytest.approx(0.05), pytest.approx(0.55))
    # whichever step holds the deeper low, it is 0.05 after the heel strike before it (right at 0, left at contra_hs_phase); the high 0.30
    assert m["scalars"]["pelvis_low_after_hs_phase"] == pytest.approx(0.05)
    assert m["scalars"]["pelvis_high_after_hs_phase"] == pytest.approx(0.30)
    assert m["diagnostics"]["heel_climb_to_flat_m"] == pytest.approx(0.0, abs=1e-12)  # the synthetic heel is flat from heel strike
    rolled = dict(st, foot_markers=st["foot_markers"].copy())
    rolled["foot_markers"][:, :, 0, 0, 1] = rolling_heel()
    assert gk.subject_speed(rolled, MAPPING, hip_in_pelvis_os=HIP_OS)["diagnostics"]["heel_climb_to_flat_m"] == pytest.approx(0.015)


# ------------------------------------------------------------------------------ scaling, bands and the file

def test_hof_scaling_collapses_subjects_that_obey_one_law(tmp_path):
    obj = _build(tmp_path)
    L_F = obj["freyja"]["leg_hip_ankle_m"]
    for sp in ("0.5", "1.4"):
        vh = float(sp) / math.sqrt(G * L_F)
        sc, un = obj["bands"][sp]["all"]["scaled"], obj["bands"][sp]["all"]["unscaled"]
        assert sc["knee_stance_min_deg"]["mean"] == pytest.approx(knee_law(vh)[2], abs=2e-4)   # an angle, as it comes out
        assert sc["knee_stance_min_deg"]["sd"] == pytest.approx(0.0, abs=2e-4)
        own = [knee_law(float(sp) / math.sqrt(G * retarget.SUBJECT_LEG_FRACTION * h))[2] for h in (1.52, 1.65, 1.74, 1.80)]
        assert un["knee_stance_min_deg"]["sd"] == pytest.approx(float(np.std(own, ddof=1)), abs=2e-4)  # unscaled, it spreads with leg
        assert un["knee_stance_min_deg"]["sd"] > 0.03
        assert sc["pelvis_ptp_m"]["mean"] == pytest.approx(ptp_hat(vh) * L_F, abs=2e-4)          # a length, x / L fitted and times L_F
        assert sc["pelvis_ptp_m"]["sd"] == pytest.approx(0.0, abs=2e-4)
        assert sc["heel_lift_phase"]["mean"] == pytest.approx(HEEL_FROM + gk.HEEL_RISE_M / HEEL_RATE, abs=2e-4)
        curve = obj["curve_bands"][sp]["all"]["scaled"]
        assert curve["knee_flexion_deg"]["mean"] == pytest.approx(knee_curve(vh), abs=2e-4)
        want = pelvis_curve(ptp_hat(vh) * L_F)
        assert curve["pelvis_height_m"]["mean"] == pytest.approx(want - want.mean(), abs=2e-4)
        assert max(curve["pelvis_height_m"]["sd"]) == pytest.approx(0.0, abs=2e-4)


def test_heel_lift_sensitivity_heights_are_half_and_double(tmp_path):
    obj = _build(tmp_path)
    assert obj["heel_rise_m"] == {"chosen": gk.HEEL_RISE_M, "half": gk.HEEL_RISE_M / 2, "double": gk.HEEL_RISE_M * 2}
    assert obj["heel_reference"].startswith("single support")
    for key, r in (("half", gk.HEEL_RISE_M / 2), ("double", gk.HEEL_RISE_M * 2), ("stance_reference", gk.HEEL_RISE_M)):
        got = obj["sensitivity"]["heel_rise"][key]["1.4"]["scaled"]["heel_lift_phase"]["mean"]
        assert got == pytest.approx(HEEL_FROM + r / HEEL_RATE, abs=2e-4)


def test_exclusion_sets_count_subjects(tmp_path):
    b = _build(tmp_path)["bands"]["1.4"]
    assert b["all"]["scaled"]["knee_hs_deg"]["n"] == 4
    assert b["without_offset"]["scaled"]["knee_hs_deg"]["n"] == 3
    assert b["without_pitch_flagged"]["scaled"]["knee_hs_deg"]["n"] == 2


def test_refuses_to_extrapolate_past_the_speeds_walked(tmp_path):
    with pytest.raises(gs.ExtrapolationError):
        _build(tmp_path, heights=(3.0, 3.2))  # legs of 1.47 and 1.57 m: their v^ at 1.6 m/s is below Freyja's at 1.4


def test_build_is_deterministic_and_stamped(tmp_path):
    manifest, proc, spec = _fixture(tmp_path)
    a = gk.dumps(gk.build(manifest_path=manifest, processed=proc, spec_path=spec))
    b = gk.dumps(gk.build(manifest_path=manifest, processed=proc, spec_path=spec))
    assert a == b
    obj = json.loads(a)
    assert list(obj) == sorted(obj)
    assert obj["schema"] == "walk-kinematics/1"
    assert obj["generated_by"].startswith("sim/scripts/gait_kinematics.py")
    assert obj["inputs"].startswith("sha256:")
    assert len(obj["dataset_manifest_sha256"]) == 64 and len(obj["model_sha256"]) == 64
    assert 0.6 < obj["freyja"]["leg_hip_ankle_m"] < 1.0
    assert obj["exclusions"] == {"offset": ["S2"], "pitch_flagged": ["S3", "S4"]}
    assert not {"timestamp", "date", "generated_at", "git_commit", "git_dirty"} & set(obj)
    assert "quiet_stand_knee" in {e["quantity"] for e in obj["not_extracted"]}
    assert "\r" not in a and a.endswith("\n")


def test_extract_writes_only_its_own_file(tmp_path, monkeypatch):
    manifest, proc, spec = _fixture(tmp_path)
    out = tmp_path / "bench" / "walk_kinematics.json"
    monkeypatch.setattr(gk, "MANIFEST_FILE", manifest)
    monkeypatch.setattr(gk, "PROCESSED_DIR", proc)
    monkeypatch.setattr(gk, "SPEC_FILE", spec)
    monkeypatch.setattr(gk, "OUT_FILE", out)
    before = set(tmp_path.rglob("*"))
    assert gk.main(["extract", "--write"]) == 0
    assert set(tmp_path.rglob("*")) - before == {out.parent, out}


def test_figures_render_from_a_build(tmp_path):
    obj = json.loads(gk.dumps(_build(tmp_path)))
    for which in ("knee", "pelvis"):
        p = gk.figure(obj, tmp_path / f"{which}.png", which=which)
        assert p.stat().st_size > 10_000


# ------------------------------------------------------------------------------ the real data (Joe's PC)

@pytest.mark.skipif(not PROCESSED.exists(), reason="processed Camargo arrays not present")
def test_lab_y_is_vertical_in_the_real_data():
    """Three independent readings of AB06 at 1.4 m/s: the two plates' y forces average body weight over the stride and their x and z forces
    average near zero; the centre of pressure's y is one plane (the plate surface); the IK channel the mapping makes vertical (pelvis_ty)
    sits at about half the stature, and the heel marker's y comes within 40 mm of that plane in stance."""
    manifest = json.loads((REPO / "data" / "camargo2021" / "manifest.json").read_text(encoding="utf-8"))["subjects"]["AB06"]
    z = np.load(PROCESSED)
    fp = z["1.4_fp"][:, :, :100]
    mg = manifest["mass_kg"] * G
    assert fp[..., 1].sum(axis=1).mean() / mg == pytest.approx(1.0, abs=0.05)
    assert abs(fp[..., 0].sum(axis=1).mean()) < 0.03 * mg and abs(fp[..., 2].sum(axis=1).mean()) < 0.03 * mg
    assert np.nanstd(fp[..., 4]) < 1e-6
    up, sign = gk.vertical_axis(MAPPING)
    assert ("pelvis_tx", "pelvis_ty", "pelvis_tz")[up] == "pelvis_ty" and sign == 1.0
    assert 0.45 < z["1.4_ik"][:, :, PTY].mean() / manifest["height_m"] < 0.65
    heel = z["1.4_foot_markers"][:, :, 0, 0, up]
    assert 0.0 <= (heel.min(axis=1) - np.nanmean(fp[..., 4])).max() < 0.040


@pytest.mark.skipif(not PROCESSED.exists(), reason="processed Camargo arrays not present")
def test_the_knee_sign_puts_the_swing_peak_in_flexion():
    z = np.load(PROCESSED)
    flex = gk.knee_flexion(z["1.4_ik"], MAPPING)
    assert (flex.max(axis=1) > 45).all() and (flex[:, 60:85].mean(axis=1) > flex[:, 25:45].mean(axis=1) + 25).all()


@pytest.mark.skipif(not (PROCESSED.exists() and gk.OUT_FILE.exists()), reason="needs the processed Camargo arrays and the tracked file (Joe's PC)")
def test_the_tracked_file_reproduces_a_fresh_build():
    assert gk.dumps(gk.build()) == gk.OUT_FILE.read_text(encoding="utf-8")
