"""Tests for dg-006's lead checks (package/scripts/leadcheck.py): locked levels, the reversal sweep, the core's closed forms, and
reproducible output.

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_leadcheck.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
DATA = HERE.parent / "package" / "data"
sys.path.insert(0, str(SCRIPTS))

import column as C  # noqa: E402
import leadcheck as L  # noqa: E402


def _b_column(sealed, axis="fe", front=1700.0, side=600.0):
    fd, lay, rho, _ = L.design_family("B")
    an = L.analysis(fd, rho, sealed)
    pre = C.preload_set(an.lvls, fd, front, side)
    return an, an.models(pre)[axis]


def test_locked_levels_keep_their_reference_angle():
    an, col = _b_column(True)
    mask = L.sealed_mask(an.lvls)
    assert mask.sum() == len(L.LC["walking_lock"]["sealed"])
    M = C.walk_profile(an.rev, an.walk_nod_mode, "fe", "p95", an.lvls)
    for sgn in (1, -1):
        r = col.solve(sgn * M, 0.0)
        assert np.all(r["th"][mask] == col.th0[mask])
        assert np.all(r["locked"] == mask)
        assert np.all(r["lock"][~mask] == 0.0)
        assert r["residual"] < 1e-6


def test_lock_moment_sign_and_size_for_a_moment_on_a_sealed_level():
    """A forward (+) moment applied at a sealed level only is reacted in full by that level's lock (+ = driven forward), and nothing moves."""
    an, col = _b_column(True)
    un = col.solve(np.zeros(an.n), 0.0)
    e = np.zeros(an.n)
    e[0] = 10000.0
    r = col.solve(e, 0.0, un["z"])
    assert r["lock"][0] - un["lock"][0] == pytest.approx(10000.0, rel=1e-6)
    assert np.allclose(r["th"], un["th"], atol=1e-12)


def test_frictionless_fixed_pivot_matched_column_has_no_dead_band_and_no_hysteresis():
    """What the solver finds for B (fixed pivot, ratio-matched levers) at a positive preload: no rotation with both bend groups slack,
    no confirmed jump, and a closed loop without friction."""
    an, col = _b_column(False, front=300.0, side=600.0)
    unit = L.unit_profile(an, an.walk_nod_mode, "fe")
    M = an.rev["modes"][an.walk_nod_mode]["reversal"]["fe"]["p95"]["lsj_range_nm"][1]
    recs, a, b, _ = L.sweep(col, unit, M, L.SW["steps_per_half"])
    m = L.sweep_metrics(recs, a, b, M, L.SW["steps_per_half"], col, unit)
    assert m["dead_band_deg"] == 0.0
    assert m["hysteresis_at_zero_deg"] < 1e-6
    assert m["rotation_plus_to_minus_deg"] > 0


def test_friction_opens_a_loop_and_converges():
    an, col = _b_column(False, front=300.0, side=600.0)
    unit = L.unit_profile(an, an.walk_nod_mode, "fe")
    M = an.rev["modes"][an.walk_nod_mode]["reversal"]["fe"]["p95"]["lsj_range_nm"][1]
    lo, _ = L.pivot_friction_params("B")
    recs, a, b, unc = L.sweep(col, unit, M, L.SW["steps_per_half"], (L.FR["tube_mouth_mu"][0], L.kappa(an.lvls), lo))
    m = L.sweep_metrics(recs, a, b, M, L.SW["steps_per_half"])
    assert unc == 0
    assert m["hysteresis_at_zero_deg"] > 0.0


def test_load_path_crosses_zero_where_the_metrics_read_it():
    S = L.SW["steps_per_half"]
    lam, i_dn0, i_up0 = L.load_path(S)
    h = S // 2
    assert lam[h] == 1.0 and lam[h + S] == -1.0
    assert lam[i_dn0 + h] == pytest.approx(0.0, abs=1e-12) and lam[i_up0 + h] == pytest.approx(0.0, abs=1e-12)


def test_tube_stress_and_euler_closed_forms():
    od, idd = 16.0, 13.0
    n_st, n_pk = 2000.0, 4000.0
    dc = L.column_json()["design_points"]["D_keyed"]["detail"]["disc_checks"]
    rows = [{**q, "a_mm": q["a_mm"], "b_mm": q["b_mm"]} for q in dc]
    out = L.core_checks("D", (od, idd), n_st, n_pk, disc_rows=rows)
    area = math.pi / 4 * (od ** 2 - idd ** 2)
    inertia = math.pi / 64 * (od ** 4 - idd ** 4)
    for t in out["tubes"]:
        assert t["stress_peak_mpa"] == pytest.approx(n_pk / area, rel=1e-12)
        assert t["stress_standing_mpa"] == pytest.approx(n_st / area, rel=1e-12)
        assert t["euler_n"] == pytest.approx(math.pi ** 2 * L.AL["e_mpa"] * inertia / t["length_mm"] ** 2, rel=1e-12)


def test_annular_plate_scales_with_pressure_and_thickness():
    s1, w1 = L.kirchhoff_annular(5.0, 15.0, 8.0, 3.0, 68900.0, 0.33)
    s2, w2 = L.kirchhoff_annular(10.0, 15.0, 8.0, 3.0, 68900.0, 0.33)
    s3, _ = L.kirchhoff_annular(5.0, 15.0, 8.0, 6.0, 68900.0, 0.33)
    assert s2 == pytest.approx(2 * s1, rel=1e-9) and w2 == pytest.approx(2 * w1, rel=1e-9)
    assert s3 == pytest.approx(s1 / 4, rel=1e-9)
    # the free-hoop strip ignores the hoop stiffness, a different (not always larger) bound; both positive
    assert s1 > 0 and L.strip_root_moment(5.0, 15.0, 8.0) > 0


def test_lower_vertebra_names():
    assert L.lower_vertebra("T9/10") == "T10"
    assert L.lower_vertebra("T12/L1") == "L1"
    assert L.lower_vertebra("L4/5") == "L5"
    assert L.lower_vertebra("L5/S1") == "S1"


def test_fast_sections_reproduce_and_match_the_written_file():
    a = C.dumps(C.rnd({"job4_core": L.job4(), "job5_custom_pivot": L.job5()}, 4))
    L._CACHE.clear()
    b = C.dumps(C.rnd({"job4_core": L.job4(), "job5_custom_pivot": L.job5()}, 4))
    assert a == b
    path = DATA / "leadcheck.json"
    if path.exists():
        saved = json.loads(path.read_text(encoding="utf-8"))
        now = json.loads(a)
        assert now["job4_core"] == saved["job4_core"]
        assert now["job5_custom_pivot"] == saved["job5_custom_pivot"]


def _carried_b_at_written_preload():
    saved = json.loads((DATA / "leadcheck.json").read_text(encoding="utf-8"))["carried"]["B_custom_core"]
    fd, lay, rho, _ = L.family_any(f"B_custom_core@{saved['pivot']['r_p_mm']:g}")
    an = C.Analysis(L.lvls_(), fd, rho)
    pre = C.preload_set(an.lvls, fd, saved["preload"]["front"], saved["preload"]["side"])
    assert pre["back"] == pytest.approx(saved["preload"]["back"], abs=1e-3)
    return an, pre


def test_g2_reading_as_written_fails_and_hold_pitch_passes_for_the_carried_l2():
    """G2 as written: no bend tendon slack anywhere inside the p95 bound set (85.8 N m fe). L2's carried preload is sized at the
    hold_pitch p95 bound, so the as-written reading fails and the hold_pitch reading passes."""
    an, pre = _carried_b_at_written_preload()
    r = L.g2_readings(an, pre)
    assert r["as_written"]["pass"] is False
    assert r["as_written"]["lowest_tension_n"] <= 0.0
    assert r["hold_pitch_p95"]["pass"] is True
    assert r["hold_pitch_p95"]["lowest_tension_n"] > 0.0


def test_written_gate_dict_reports_g2_as_written_for_the_carried_columns():
    saved = json.loads((DATA / "leadcheck.json").read_text(encoding="utf-8"))["carried"]
    b = saved["B_custom_core"]
    assert b["gates"]["G2"]["pass"] is False
    assert b["gates"]["G2"]["as_written"]["pass"] is False
    assert b["gates"]["G2"]["hold_pitch_p95"]["pass"] is True
    assert b["gates"]["G2"]["zero_dead_band_reading"]["pass"] is True
    assert "G2" in b["fails"]
    assert b["also"]["g2_p95_85_8"]["gates"]["G2"]["pass"] is True
    d = saved["D_keyed_core"]
    assert d["gates"]["G2"]["pass"] is False and "G2" in d["fails"]
