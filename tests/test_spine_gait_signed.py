"""
Memo 123: sim/scripts/spine_loads.py gait-signed, the signed walking moments of the trunk joints (dg-006's reversal bound).

Checks: the per-stride reductions on synthetic histories whose answers are worked by hand (an offset cosine plus its second harmonic, a
one-sign history, a fixed hinge), the reduction across strides, that the command writes only its own file, and, on Joe's PC with the
processed Camargo arrays, that a real stride's signed extremes give back the unsigned peak `gait_task` reports. When the tracked
sim/benchmarks/spine_gait_signed.json exists, its per-stride peaks reproduce sim/benchmarks/spine_gait.json to that file's 2-decimal
rounding, on the same stride counts.

Run from the repo root:
    python -m pytest tests/test_spine_gait_signed.py
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import gait  # noqa: E402
import spine_loads as sl  # noqa: E402

N = gait.N_FRAMES
X = 2 * np.pi * np.arange(N) / N
PROCESSED = REPO / "data" / "camargo2021" / "processed" / "AB06.npz"


def _f(x):
    """2 + 4 cos x + cos 2x = 1 + 4c + 2c^2 with c = cos x: monotone in c on [-1, 1], so the maximum 7 is at x = 0 (sample 0), the minimum -1 at
    x = pi (sample N/2), and the zeros are at cos x = -1 + 1/sqrt(2) (x = 1.868 and 4.415 rad, between samples 29/30 and 70/71)."""
    return 2 + 4 * np.cos(x) + np.cos(2 * x)


# ------------------------------------------------------------------------------ per stride

def test_sign_changes_are_counted_around_the_cycle_and_skip_zeros():
    assert sl.sign_changes([1.0, -1.0, -1.0, 1.0]) == 2
    assert sl.sign_changes([1.0, -1.0]) == 2
    assert sl.sign_changes([1.0, 0.0, -1.0, 0.0]) == 2
    assert sl.sign_changes([1.0, 2.0, 3.0]) == 0
    assert sl.sign_changes([0.0, 0.0, 0.0]) == 0
    assert sl.sign_changes(np.cos(2 * X + 0.1)) == 4


@pytest.mark.parametrize("s", [1.0, -1.0])
def test_an_offset_cosine_and_its_second_harmonic(s):
    tau = s * _f(X)
    qvel = np.sin(X + np.pi / N)  # changes sign half a sample before sample 0 and half a sample before sample N/2
    m = sl.signed_metrics(tau, qvel)
    lo, hi = (-1.0, 7.0) if s > 0 else (-7.0, 1.0)
    assert m["signed_min_nm"] == pytest.approx(lo, abs=1e-12)
    assert m["signed_max_nm"] == pytest.approx(hi, abs=1e-12)
    assert m["abs_peak_nm"] == pytest.approx(7.0, abs=1e-12)
    assert m["mean_nm"] == pytest.approx(2.0 * s, abs=1e-12)
    up, down = (5.0, 3.0) if s > 0 else (3.0, 5.0)  # max - mean and mean - min
    assert m["swing_up_nm"] == pytest.approx(up, abs=1e-12) and m["swing_down_nm"] == pytest.approx(down, abs=1e-12)
    assert m["sign_changes"] == 2
    assert m["minority_side_nm"] == pytest.approx(1.0, abs=1e-12)
    assert m["positive_dominant"] is (s > 0)
    assert m["harmonic_nm"] == pytest.approx([4.0, 1.0, 0.0, 0.0], abs=1e-12)
    # the velocity reversals fall midway between samples N-1 and 0 and between N/2-1 and N/2; the torque there is the mean of the two samples
    assert m["velocity_reversals"] == 2
    at0 = 0.5 * (_f(X[-1]) + _f(X[0]))  # 6.9921 (the exact torque at the instant is 6.9961)
    assert m["torque_at_velocity_reversal_nm"] == pytest.approx(at0, abs=1e-9)


def test_a_one_sign_history_has_no_minority_side():
    m = sl.signed_metrics(5.0 + np.sin(X), np.cos(X))
    assert m["signed_min_nm"] == pytest.approx(4.0, abs=1e-12) and m["signed_max_nm"] == pytest.approx(6.0, abs=1e-12)
    assert m["sign_changes"] == 0
    assert m["minority_side_nm"] == 0.0
    assert m["positive_dominant"] is True
    assert m["harmonic_nm"] == pytest.approx([1.0, 0.0, 0.0, 0.0], abs=1e-12)


def test_a_fixed_hinge_has_no_velocity_reversal():
    m = sl.signed_metrics(_f(X), np.zeros(N))
    assert m["velocity_reversals"] == 0
    assert m["torque_at_velocity_reversal_nm"] is None


def test_the_simultaneous_pair_is_read_at_the_frame_of_the_signed_lumbosacral_peak():
    lsj = -_f(X)  # signed peak -7 at sample 0
    tj = 0.5 * _f(X) + np.sin(X)  # 3.5 at sample 0
    p = sl.simultaneous(lsj, tj)
    assert p["tj_at_lsj_peak_nm"] == pytest.approx(3.5, abs=1e-12)
    assert p["tj_over_lsj_at_lsj_peak"] == pytest.approx(-0.5, abs=1e-12)


# ------------------------------------------------------------------------------ across strides

def _row(sp, v, k):
    sig = {}
    for j in sl.GAIT_JOINTS:
        moving = j.startswith("lsj") and not (j == "lsj_fe" and v != "hold_pitch")
        sig[j] = {"signed_min_nm": -float(k), "signed_max_nm": 2.0 * k, "abs_peak_nm": 2.0 * k, "mean_nm": 0.5 * k, "swing_up_nm": 1.5 * k,
                  "swing_down_nm": 1.5 * k, "sign_changes": 2 if k % 2 else 0,
                  "minority_side_nm": float(k) if k % 2 else 0.0, "positive_dominant": k < 15, "velocity_reversals": 2 if moving else 0,
                  "torque_at_velocity_reversal_nm": float(k) if moving else None, "harmonic_nm": [float(k), 0.5 * k, 0.0, 0.0]}
    pair = {ax: {"tj_over_lsj_at_lsj_peak": 0.1 * k, "tj_at_lsj_peak_nm": float(k)} for ax in sl.AXES}
    return {"speed": sp, "variant": v, "stride_hz": 0.8 + 0.02 * k, "signed": sig, "simultaneous": pair}


def test_signed_table_reduces_rows_per_speed_and_variant():
    rows = [_row("1.4", v, k) for v in sl.GAIT_VARIANTS for k in range(20)]
    t = sl.signed_table(rows, ["1.4"])
    for v in sl.GAIT_VARIANTS:
        c = t["1.4"][v]
        assert c["strides"] == 20
        assert c["stride_hz"] == {"min": 0.8, "p5": 0.819, "median": 0.99, "p95": 1.161, "max": 1.18}
        fe = c["lsj_fe"]
        assert fe["swing_up_nm"] == fe["swing_down_nm"] == {"median": 14.25, "p95": 27.08, "max": 28.5}
        assert fe["signed_max_nm"] == {"min": 0.0, "p5": 1.9, "median": 19.0, "p95": 36.1, "max": 38.0}
        assert fe["signed_min_nm"] == {"min": -19.0, "p5": -18.05, "median": -9.5, "p95": -0.95, "max": 0.0}
        assert fe["abs_peak_nm"] == {"median": 19.0, "p95": 36.1, "max": 38.0}
        assert fe["reversing_strides"] == 10 and fe["reversing_fraction"] == 0.5
        assert fe["sign_changes"] == {"median": 1.0, "p95": 2.0, "max": 2.0}
        assert fe["minority_side_nm"] == {"median": 0.5, "p95": 17.1, "max": 19.0}
        assert fe["positive_dominant_strides"] == 15
        assert fe["harmonic_nm"]["2"] == {"median": 4.75, "p95": 9.03, "max": 9.5}
        assert c["simultaneous"]["fe"]["tj_over_lsj_at_lsj_peak"]["median"] == 0.95
        tj = c["tj_fe"]
        assert tj["velocity_reversal_strides"] == 0 and tj["torque_at_velocity_reversal_nm"] is None
    assert t["1.4"]["hold_pitch"]["lsj_fe"]["velocity_reversal_strides"] == 20
    assert t["1.4"]["hold_pitch"]["lsj_fe"]["torque_at_velocity_reversal_nm"] == {"median": 9.5, "p95": 18.05, "max": 19.0}
    assert t["1.4"]["counter_rotate"]["lsj_fe"]["torque_at_velocity_reversal_nm"] is None


def test_gait_signed_writes_only_its_own_file(tmp_path, monkeypatch):
    before = sl.GAIT_FILE.read_bytes() if sl.GAIT_FILE.exists() else None
    out = tmp_path / "spine_gait_signed.json"
    monkeypatch.setattr(sl, "GAIT_SIGNED_FILE", out)
    monkeypatch.setattr(sl, "gait_signed", lambda workers=1: {"schema": sl.SIGNED_SCHEMA, "table": {}})
    sl.main(["gait-signed", "--write"])
    assert out.read_bytes() == sl.dumps({"schema": sl.SIGNED_SCHEMA, "table": {}}).encode()
    assert b"\r\n" not in out.read_bytes()
    after = sl.GAIT_FILE.read_bytes() if sl.GAIT_FILE.exists() else None
    assert after == before


# ------------------------------------------------------------------------------ real strides (Joe's PC)

@pytest.mark.skipif(not PROCESSED.exists(), reason="processed Camargo arrays not present")
def test_a_real_strides_signed_extremes_give_back_its_unsigned_peak():
    spec = gait.load_spec(sl.GAIT_SPEC)
    man = json.loads((REPO / spec["dataset"]["manifest"]).read_text(encoding="utf-8"))
    tasks = [t for t in sl.gait_tasks(spec, man) if t["subject"] == "AB06" and t["speed"] == "1.4" and t["index"] == 0]
    assert sorted(t["variant"] for t in tasks) == sorted(sl.GAIT_VARIANTS)
    for t in tasks:
        un, sg = sl.gait_task(t), sl.gait_signed_task(t)
        z = gait._subject_arrays(t["processed"], "AB06")
        assert sg["stride_hz"] == pytest.approx(1.0 / float(z["1.4_duration_s"][0]), rel=1e-12)
        for j in sl.GAIT_JOINTS:
            s = sg["signed"][j]
            assert max(-s["signed_min_nm"], s["signed_max_nm"]) == un["metrics"][j]["peak_torque_nm"], (t["variant"], j)
            assert s["abs_peak_nm"] == un["metrics"][j]["peak_torque_nm"]
        assert set(sg["simultaneous"]) == set(sl.AXES)


@pytest.mark.skipif(not sl.GAIT_SIGNED_FILE.exists(), reason="sim/benchmarks/spine_gait_signed.json is written on Joe's PC (memo 123)")
def test_the_signed_file_reproduces_the_unsigned_peaks_on_the_same_strides():
    g = json.loads(sl.GAIT_FILE.read_text(encoding="utf-8"))
    s = json.loads(sl.GAIT_SIGNED_FILE.read_text(encoding="utf-8"))
    assert s["schema"] == sl.SIGNED_SCHEMA and s["spec"] == g["spec"] and s["attribution"] == g["attribution"]
    assert sorted(s["table"]) == sorted(g["table"])
    for sp in g["table"]:
        for v in sl.GAIT_VARIANTS:
            assert s["table"][sp][v]["strides"] == g["table"][sp][v]["strides"], (sp, v)
            for j in sl.GAIT_JOINTS:
                for stat in ("median", "p95", "max"):
                    assert s["table"][sp][v][j]["abs_peak_nm"][stat] == pytest.approx(g["table"][sp][v][j]["peak_torque_nm"][stat], abs=0.01), (sp, v, j, stat)
    assert all(s["table"]["1.4"][v]["strides"] == 469 for v in sl.GAIT_VARIANTS)


@pytest.mark.skipif(not sl.GAIT_SIGNED_FILE.exists(), reason="sim/benchmarks/spine_gait_signed.json is written on Joe's PC (memo 123)")
def test_no_signed_end_passes_the_unsigned_peak():
    """Per stride -min and max are each at most the peak, so each end's percentile is at most the peak's (to the 2-decimal rounding)."""
    s = json.loads(sl.GAIT_SIGNED_FILE.read_text(encoding="utf-8"))["table"]
    for sp, by_v in s.items():
        for v, c in by_v.items():
            for j in sl.GAIT_JOINTS:
                r, pk = c[j], c[j]["abs_peak_nm"]
                assert r["signed_max_nm"]["p95"] <= pk["p95"] + 0.01 and -r["signed_min_nm"]["p5"] <= pk["p95"] + 0.01, (sp, v, j)
                assert r["signed_max_nm"]["max"] <= pk["max"] + 0.01 and -r["signed_min_nm"]["min"] <= pk["max"] + 0.01, (sp, v, j)
                assert r["minority_side_nm"]["p95"] <= pk["p95"] + 0.01, (sp, v, j)
                assert 0 <= r["reversing_strides"] <= c["strides"]
