"""analysis/spine_pivot_predict.py (spine pivot CAD brief 1, T3): the bench level's predictions for adr-0056 D5 (b),
data/spine_bench/l45_predictions.json.

It reads only the layout and the round 3 package. The checks here recompute each prediction a second way (closed forms at neutral, the
pivot formula by hand) and hold the ones the brief names to their stated expectations, reporting a different value as a finding in the file.
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # rebuild_or_attest (test economy brief 1, T12)

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spine_pivot_predict", ROOT / "analysis" / "spine_pivot_predict.py")
pr = importlib.util.module_from_spec(SPEC)
sys.modules["spine_pivot_predict"] = pr
SPEC.loader.exec_module(pr)

OUT = ROOT / "data" / "spine_bench" / "l45_predictions.json"
LAYOUT = json.loads((ROOT / "data" / "spine_bench" / "l45_layout.json").read_text(encoding="utf-8"))
DETAIL = json.loads((ROOT / pr.DETAIL).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def doc():
    return json.loads(OUT.read_text(encoding="utf-8"))


def v(e):
    return e["value"]


def entries(o, path=""):
    if isinstance(o, dict):
        if "value" in o and "source" in o:
            yield path, o
            return
        for k, x in o.items():
            yield from entries(x, f"{path}/{k}")
    elif isinstance(o, list):
        for i, x in enumerate(o):
            yield from entries(x, f"{path}/{i}")


def test_banner_and_no_timestamps(doc):
    assert doc["schema"] == "spine-bench-predictions/1" and doc["generated_by"] == "analysis/spine_pivot_predict.py"
    assert doc["inputs"].startswith("sha256:") and len(doc["inputs"]) == 19
    text = OUT.read_text(encoding="utf-8")
    assert "C:\\" not in text and "C:/" not in text and "2026-" not in text


def test_reads_only_the_layout_and_the_round_3_package(doc):
    for f in doc["input_files"]:
        assert f in ("data/spine_bench/l45_layout.json", "analysis/spine_pivot_predict.py", "analysis/spine_pivot_layout.py") \
            or f.startswith("experiments/dg-007-spine-column-r3/package/"), f


def test_every_value_has_a_package_pointer_or_a_tag(doc):
    n = 0
    for path, e in entries(doc):
        s = e["source"]
        if s.startswith("["):
            assert s.startswith(("[design", "[derived", "[source")), (path, s)
        else:
            assert s.split("#")[0] in pr.SOURCES + (pr.LAYOUT,) and "#/" in s, (path, s)
        n += 1
    assert n > 60


def test_preloads_are_d4s_and_scale_by_the_three_factors(doc):
    p = DETAIL["headline"]["new_rule_j6"]["preload"]
    t0 = doc["tendons"]["preload_1_0"]
    assert v(t0["back_L"]) == pytest.approx(p["back"] / 2) and v(t0["front_R"]) == pytest.approx(p["front"] / 2) and v(t0["side_L"]) == p["side"]
    assert sum(v(x) for x in t0.values()) == pytest.approx(DETAIL["headline"]["new_rule_j6"]["standing_squeeze_n"], abs=0.1)
    assert [r["scale"] for r in doc["stiffness"]["rows"]] == [0.75, 1.0, 1.25]


def test_rope_modulus_is_the_packages_value_tagged_unsourced(doc):
    r = doc["tendons"]["rope"]
    assert v(r["e_gpa"]) == 47.5 and "targets.json#/cable/steel_7x19/e_rope_gpa" in r["e_gpa"]["source"]
    assert r["e_tag"] == "unsourced" and r["modulus_factors"] == [0.7, 1.0, 1.3]
    assert v(r["ea_n"]) == pytest.approx(47500 * math.pi * 4.0 ** 2 / 4, rel=1e-6)


def _closed_form_k(doc, axis):
    """Sum of k_i (arm_i)^2 at neutral, arm_i = the tendon's moment arm about the axis through the pivot: the elastic term only."""
    k = 0.0
    for t in pr.TENDONS:
        p = LAYOUT["tendons"]["paths"][t]
        a, b = np.array(v(p["l4_mouth"])), np.array(v(p["l5_mouth"]))
        u = (b - a) / np.linalg.norm(b - a)
        arm = float(np.cross(a, u) @ axis)
        k += v(doc["tendons"]["k_n_per_mm"][t]) * arm ** 2
    return k * math.pi / 180 / 1000                      # N mm^2/mm/rad -> N m/deg


def test_stiffness_matches_the_closed_form_and_scales_with_the_modulus(doc):
    row = next(r for r in doc["stiffness"]["rows"] if r["scale"] == 1.0)
    for name, axis in (("forward_back", np.array([0, 0, -1.0])), ("side", np.array([1.0, 0, 0]))):
        kk = v(row[name]["k_nm_per_deg"])
        assert kk == pytest.approx(_closed_form_k(doc, axis), rel=0.02), name
        lo, hi = v(row[name]["k_nm_per_deg_e_0_7"]), v(row[name]["k_nm_per_deg_e_1_3"])
        assert lo / kk == pytest.approx(0.7, rel=0.01) and hi / kk == pytest.approx(1.3, rel=0.01)


def test_first_slack_tendon_and_moment_each_direction(doc):
    for r in doc["first_slack"]["rows"]:
        for d, fam in (("forward", "front"), ("back", "back"), ("side_right", "side_R"), ("side_left", "side_L")):
            x = r[d]
            assert x["tendon"].startswith(fam), (r["scale"], d, x["tendon"])
            assert abs(v(x["angle_deg"])) < v(LAYOUT["stops"]["ranges_deg"]["forward" if d == "forward" else "back" if d == "back" else "side"])
    one = {r["scale"]: r for r in doc["first_slack"]["rows"]}
    for d in ("forward", "back", "side_right", "side_left"):
        m1, m125 = v(one[1.0][d]["moment_nm"]), v(one[1.25][d]["moment_nm"])
        assert m125 / m1 == pytest.approx(1.25, rel=0.03), d       # linear in the preload while the angles stay small


def test_rp_fzone_is_round_2s_formula_at_the_laid_out_geometry_and_differs_from_the_expected(doc):
    f = doc["friction"]
    rp, rb = 12.0, 7.0
    a = math.radians(math.hypot((12.7449 + 1.9551) / 2, 4.3))
    bb, bc = math.asin(rb / rp), math.pi / 2 - a
    fz = 2 * (math.cos(bb) - math.cos(bc)) / (math.sin(bc) ** 2 - math.sin(bb) ** 2)
    assert v(f["rp_f_zone_mm"]) == pytest.approx(rp * fz, abs=0.01)
    assert v(f["expected_rp_f_zone_mm"]) == 30.9 and f["matches_expected"] is False
    n = v(f["squeeze_n"])
    for mu, key in ((0.15, "a1_moment_nm_mu_0_15"), (0.22, "a1_moment_nm_mu_0_22")):
        assert v(f[key]) == pytest.approx(mu * n * rp * fz / 1000, rel=1e-4)
    assert f["moments_match_expected"] is False


def test_creep_loss_bound_follows_the_stated_model(doc):
    c = doc["preload_loss_7_day"]
    eps = v(c["creep_strain_bound"])
    assert eps == pytest.approx(0.01 * v(c["mean_pressure_mpa"]) / v(c["long_term_allow_mpa"]) - v(c["mean_pressure_mpa"]) / v(c["cup_modulus_mpa"]), rel=1e-4)
    delta = eps * v(c["cup_harmonic_thickness_mm"])
    kt, kc = v(c["tendon_axial_stiffness_n_per_mm"]), v(c["cup_stiffness_n_per_mm"])
    assert v(c["loss_bound_n"]) == pytest.approx(delta * kt * kc / (kt + kc), rel=1e-3)
    assert v(c["loss_bound_fraction"]) == pytest.approx(v(c["loss_bound_n"]) / 2941.0, rel=1e-3)
    assert c["loss_bound_fraction"]["source"].startswith("[design")
    assert c["sourced_creep_curve"] is False


def test_cup_wall_under_the_dome(doc):
    w = doc["cup_wall"]
    assert v(w["along_axis_at_bore_edge_mm"]) == pytest.approx(3.0, abs=1e-3)
    assert v(w["along_normal_at_bore_edge_mm"]) == pytest.approx(3.0 * 12.0 / math.sqrt(144 - 49), abs=1e-3)


def test_the_committed_file_is_what_the_script_writes():
    assert testkit.rebuild_or_attest(OUT, lambda: pr.render(pr.build(ROOT))) in ("attested", "built")
