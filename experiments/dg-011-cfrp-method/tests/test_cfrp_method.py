"""Tests of the dg-011-cfrp-method package: the theory against closed forms, and the results against a rerun."""
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

PKG = Path(__file__).resolve().parent.parent / "package"
sys.path.insert(0, str(PKG / "scripts"))

import cfrplib as c  # noqa: E402


def test_a_quasi_isotropic_laminate_is_isotropic_in_plane():
    lam = c.Laminate(c.expand({"half": [45, 0, -45, 90], "repeat": 2}), 150000.0, 9000.0, 5000.0, 0.3)
    assert math.isclose(lam.ex, lam.ey, rel_tol=1e-12)
    assert math.isclose(lam.gxy, lam.ex / (2 * (1 + lam.nuxy)), rel_tol=1e-12)
    assert math.isclose(lam.kt_inf(), 3.0, rel_tol=1e-12)


def test_a_single_ply_fails_at_its_own_strengths():
    lam = c.Laminate([0, 0], 150000.0, 9000.0, 5000.0, 0.3)
    _, _, sig = lam.ply_states(1.0)[0]
    assert math.isclose(c.tsai_wu_load_factor(sig, 2000.0, 1200.0, 50.0, 200.0, 80.0), 2000.0, rel_tol=1e-9)
    _, _, sig = lam.ply_states(-1.0)[0]
    assert math.isclose(c.tsai_wu_load_factor(sig, 2000.0, 1200.0, 50.0, 200.0, 80.0), 1200.0, rel_tol=1e-9)
    assert math.isclose(c.max_stress_load_factor(sig, 2000.0, 1200.0, 50.0, 200.0, 80.0), 1200.0, rel_tol=1e-9)


def test_the_tolerance_factor_covers_the_stated_share_with_the_stated_confidence():
    assert math.isclose(c.k_factor(10 ** 7, 0.90), 1.2816, abs_tol=2e-3)       # large-sample limit: the normal quantile
    rng = np.random.default_rng(140)
    for n, cov in ((6, 0.90), (10, 0.90), (10, 0.99)):
        x = rng.normal(0.0, 1.0, size=(40000, n))
        lower = x.mean(axis=1) - c.k_factor(n, cov) * x.std(axis=1, ddof=1)
        true_quantile = -float(__import__("scipy.stats").stats.norm.ppf(cov))
        assert abs(float((lower <= true_quantile).mean()) - 0.95) < 0.006
    assert c.k_factor(6) > c.k_factor(10) > c.k_factor(18)


def test_the_point_stress_rule_has_the_right_limits():
    d, w = 6.35, 38.1
    fw = c.finite_width_factor(d, w)
    assert math.isclose(c.point_stress_ratio(d, w, 1e-9, 3.0), 1.0 / (3.0 * fw), rel_tol=1e-6)   # no distance: the full Kt
    assert math.isclose(c.point_stress_ratio(d, w, 1e6, 3.0), 1.0 / fw, rel_tol=1e-6)            # far away: only the lost width
    d0 = c.fit_d0(d, w, 3.0, 0.55)
    assert math.isclose(c.point_stress_ratio(d, w, d0, 3.0), 0.55, rel_tol=1e-9)
    assert math.isclose(c.finite_width_factor(1e-9, 1.0), 1.0, rel_tol=1e-6)


def test_every_source_entry_has_its_fields_and_a_known_source():
    import yaml
    for f in sorted((PKG / "data" / "sources").glob("*.yaml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        keys = {s["key"] for s in doc["sources"]}
        assert all(s["access"] == "fetch-summary" for s in doc["sources"])
        for e in doc["entries"]:
            assert e["source"] in keys, e["id"]
            for field in ("id", "quantity", "statistic", "value", "unit", "where", "confirmed_twice"):
                assert field in e, (e["id"], field)


def test_the_committed_results_are_what_the_scripts_write():
    results = PKG / "data" / "results"
    before = {p.name: p.read_text(encoding="utf-8") for p in sorted(results.glob("*.json"))}
    assert before, "no results committed"
    for script in ("score_laminates", "score_forged", "score_fatigue", "score_coverage", "score_hole_size", "basis_table", "claims_numbers"):
        subprocess.run([sys.executable, str(PKG / "scripts" / f"{script}.py")], check=True, capture_output=True, cwd=PKG / "scripts")
    after = {p.name: p.read_text(encoding="utf-8") for p in sorted(results.glob("*.json"))}
    assert before == after


def test_the_headline_numbers_the_claims_quote():
    lam = json.loads((PKG / "data" / "results" / "laminates.json").read_text(encoding="utf-8"))["summary"]
    assert not lam["L2 fibre strain, 0 deg coupon|mean|unnotched"]["S1"]
    assert not lam["L1 tsai-wu first ply|design|unnotched"]["S2"]
    assert lam["L3 tested strain, ref hard|design|unnotched"]["S1"] and lam["L3 tested strain, ref hard|design|unnotched"]["S2"]
    forged = json.loads((PKG / "data" / "results" / "forged.json").read_text(encoding="utf-8"))["summary"]
    for key, s in forged.items():
        if key.startswith("F1n net section, notched coupon|design"):
            assert s["S1"] and s["S2"], key
        if key.startswith("F0 full Kt"):
            assert not s["S2"], key


def test_the_hole_rules_on_a_hole_the_coupon_did_not_have():
    hs = json.loads((PKG / "data" / "results" / "hole_size.json").read_text(encoding="utf-8"))
    mean = hs["mean"]
    bigger = [r for r in mean["cases"] if r["hole_mm"] > mean["coupon_hole_mm"]]
    assert len(bigger) == 3
    assert all(r["r"]["nominal"] < 1.0 for r in bigger)                 # the coupon's value is unsafe for a bigger hole
    assert all(1.0 <= r["r"]["stand-off"] <= 1.05 for r in bigger)      # the stand-off read (strain, as D6c words it) follows the tests
    for modes in hs["design"].values():
        for s in modes.values():
            assert s["below_1"]["combined"] == 0 and s["above_2"]["combined"] == 0


def test_no_recommended_rule_turns_unsafe_at_the_coverage_the_draft_prescribes():
    cov = json.loads((PKG / "data" / "results" / "coverage.json").read_text(encoding="utf-8"))["scores"]
    assert sorted(cov) == ["0.90", "0.95", "0.99"]
    for modes in cov.values():
        for rows in modes.values():
            for key in ("own coupons, 24", "hardest laminate stands in, 16", "forged, plain and notched coupon, 21"):
                assert rows[key]["below_1"] == 0, key
            assert rows["own coupons, 24"]["above_2"] == 0


def test_the_strain_read_beside_a_hole_has_the_right_limits_and_reproduces_its_coupon():
    edge, at, fibre = c.hole_fibre_strain(6.0, 6000.0, 0.0, 0.3)
    assert abs(edge - 3.0) < 2e-3 and abs(at - 90.0) < 1.5 and fibre == 0.0          # peak factor 3 at the side of the hole
    assert abs(c.hole_fibre_strain(6.0, 6000.0, 600.0, 0.3)[0] - 1.0) < 2e-3   # far away: the far-field strain
    d0 = c.fit_d0_strain(6.35, 31.75, 0.315, 0.466)
    assert abs(1.0 / c.hole_fibre_strain(6.35, 31.75, d0, 0.315)[0] - 0.466) < 1e-6


def test_the_draft_rule_scored_with_the_one_modulus_it_measures_is_safe():
    cov = json.loads((PKG / "data" / "results" / "coverage.json").read_text(encoding="utf-8"))["tension_modulus_for_every_check"]
    for rows in cov.values():
        assert rows["own coupons, 24"]["below_1"] == 0 and rows["own coupons, 24"]["above_2"] == 0
        assert rows["hardest laminate stands in, 16"]["below_1"] == 0
