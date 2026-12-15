"""Tests for dg-006's preload retention (package/scripts/retention.py): closed-form checks and reproducible bytes.

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_retention.py -q -p no:cacheprovider
"""
from __future__ import annotations

import math
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import retention as R  # noqa: E402
import spinelib as sl  # noqa: E402


def test_loop_stiffness_is_tendons_in_series_with_the_column():
    assert R.loop_stiffness([3000.0, 3000.0, 1500.0, 1500.0], 200.0) == pytest.approx(1 / (1 / 9000.0 + 1 / 200.0), rel=1e-12)
    assert R.loop_stiffness([1000.0], math.inf) == pytest.approx(1000.0)


def test_group_losses_add_up_to_the_squeeze_loss():
    groups = [("back", 3476.0, 1100.0), ("front", 3476.0, 1700.0), ("left", 1738.0, 600.0), ("right", 1738.0, 600.0)]
    kl = R.loop_stiffness([k for _, k, _ in groups], 5000.0)
    gl = R.group_losses(groups, kl)
    assert sum(v["loss_per_mm_n"] for v in gl.values()) == pytest.approx(kl, rel=1e-12)
    for name, k, t0 in groups:
        assert gl[name]["shortening_to_slacken_mm"] * gl[name]["loss_per_mm_n"] == pytest.approx(t0)
        assert gl[name]["shortening_to_halve_mm"] == pytest.approx(0.5 * gl[name]["shortening_to_slacken_mm"])


def test_constant_stress_creep_is_sigma_d1_t_m_h():
    c = sl.sourced()["petg"]["creep_23c"]
    t = 1000 * 3600.0
    assert R.creep_constant([2.0, 3.0], [20.0, 30.0], t) == pytest.approx((2.0 * 20 + 3.0 * 30) * c["d1_per_mpa"] * t ** c["m"], rel=1e-12)


def test_relaxation_with_a_step_compliance_has_the_closed_form():
    """D_c(t) = c for t > 0: N = N0 / (1 + K S c) at every time after loading."""
    cc = 2e-3
    ts, ns = R.relax(4000.0, 200.0, 1.5, 3.6e7, dc=lambda t: cc if t > 0 else 0.0, k=60)
    for n in ns[1:]:
        assert n == pytest.approx(4000.0 / (1 + 200.0 * 1.5 * cc), rel=1e-9)


def test_relaxation_is_monotone_and_below_the_constant_stress_bound():
    n0, kl, s = 4000.0, 3000.0, 0.25
    ts, ns = R.relax(n0, kl, s, 3.6e7, k=200)
    assert all(b <= a + 1e-9 for a, b in zip(ns, ns[1:]))
    t = 1000 * 3600.0
    loss_const = min(kl * s * n0 * sl.petg_creep_part(t), n0)
    assert n0 - R.value_at(ts, ns, t) <= loss_const + 1e-6
    # small coupling: first order equals the constant-stress loss
    ts2, ns2 = R.relax(n0, 1.0, 1e-3, 3.6e7, k=200)
    assert n0 - R.value_at(ts2, ns2, t) == pytest.approx(1.0 * 1e-3 * n0 * sl.petg_creep_part(t), rel=1e-3)


def test_retension_restores_the_squeeze_at_100_h():
    tr = 100 * 3600.0
    ts, ns = R.relax(4000.0, 3000.0, 0.25, 3.6e7, retension_s=tr, k=200)
    i = min(range(len(ts)), key=lambda j: abs(ts[j] - tr))
    assert ts[i] == pytest.approx(tr)
    assert ns[i] == pytest.approx(4000.0)
    ts0, ns0 = R.relax(4000.0, 3000.0, 0.25, 3.6e7, k=200)
    assert R.value_at(ts, ns, 3.6e7) > R.value_at(ts0, ns0, 3.6e7)


def test_written_numbers_follow_the_closed_forms():
    col = sl.load_json(sl.DATA / "column.json")
    ret = sl.load_json(sl.DATA / "retention.json")
    allow = sl.petg_allowable_mpa()
    for name, fam in ret["families"].items():
        ri = col["design_points"][name]["detail"]["retention_inputs"]
        kg = ri["group_stiffness_n_per_mm"]
        kl = R.loop_stiffness([kg["back"], kg["front"], kg["side"], kg["side"]], ri["column_axial_stiffness_n_per_mm"])
        assert fam["b_shortening"]["squeeze_loss_per_step_n"] == pytest.approx(0.1 * kl, rel=2e-3)
        assert fam["a_stored_length_mm"]["cable_stretch"]["back"] == pytest.approx(ri["preload"]["back"] / kg["back"], rel=2e-3)
        gate = ri["gate_area_mm2"]
        assert fam["petg_verdict"]["indefinite_squeeze_on_gate_area_n"] == pytest.approx(allow * min(gate), rel=2e-3)


def test_retention_output_is_reproducible(tmp_path):
    outs = []
    for k in (1, 2):
        d = tmp_path / f"run{k}"
        subprocess.run([sys.executable, str(SCRIPTS / "retention.py"), "--out", str(d)], check=True, capture_output=True, cwd=str(SCRIPTS))
        outs.append((d / "retention.json").read_bytes())
    assert outs[0] == outs[1]
    assert outs[0] == (sl.DATA / "retention.json").read_bytes()
