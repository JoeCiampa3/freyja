"""Hand-checked tests of the first-order mechanics in package/scripts (spinelib.py, audit.py, candidates.py)."""

import json
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / "package"
sys.path.insert(0, str(PACKAGE / "scripts"))

import audit  # noqa: E402
import candidates as cand  # noqa: E402
import spinelib as sl  # noqa: E402


def rolled_moment(n, radius, theta, x_c, h_u, h_l):
    """Forward-tipping moment about the contact, from the exact geometry of a crown of the given radius rolled forward by theta on a
    flat plate, squeezed by one cable of tension n between a tube mouth on each part (x_c ahead of the apex, h_u above and h_l below)."""
    cx, cz = radius * theta, radius
    ux, uz = x_c, h_u - radius
    px = cx + ux * math.cos(theta) + uz * math.sin(theta)
    pz = cz - ux * math.sin(theta) + uz * math.cos(theta)
    dx, dz = x_c - px, -h_l - pz
    length = math.hypot(dx, dz)
    fx, fz = n * dx / length, n * dz / length
    rx, rz = px - cx, pz
    return -(rx * fz - rz * fx)


def test_rolling_stiffness_matches_exact_geometry():
    n, radius, gap = 1200.0, 60.0, 12.0
    d = 1e-5
    slope = (rolled_moment(n, radius, d, 0.0, gap / 2, gap / 2) - rolled_moment(n, radius, -d, 0.0, gap / 2, gap / 2)) / (2 * d)
    assert slope == pytest.approx(-n * (radius - gap / 4), rel=1e-4)        # restoring: squeeze x (R - gap / 4)
    assert rolled_moment(n, radius, 0.0, -6.0, gap / 2, gap / 2) == pytest.approx(-n * 6.0, rel=1e-9)   # a cable behind the apex pulls back


def test_pivot_between_the_tube_mouths_is_unstable():
    n, gap = 1200.0, 12.0
    d = 1e-5
    slope = (rolled_moment(n, 0.0, d, 0.0, gap / 2, gap / 2) - rolled_moment(n, 0.0, -d, 0.0, gap / 2, gap / 2)) / (2 * d)
    assert slope == pytest.approx(n * gap / 4, rel=1e-4)                    # a plain pivot: the cables tip it further


def test_solver_uniform_load_needs_no_motion():
    out = cand.solve_axis([20.0, 20.0], [40.0, 40.0], [20.0, 20.0], [100.0, 50.0], [100.0, 50.0], [0.1, 0.2], [0.1, 0.2], 0.0, n0=1000.0)
    assert out["tension_n"] == pytest.approx(500.0, abs=1e-3)               # 20 N m / 40 mm
    assert out["angles"] == pytest.approx([0.0, 0.0], abs=1e-9)
    assert out["stop_nm"] == pytest.approx([0.0, 0.0], abs=1e-6)


def test_solver_equilibrium_of_each_free_level():
    moment, lever, radius = [10.0, 30.0], [40.0, 40.0], [100.0, 50.0]
    out = cand.solve_axis(moment, lever, [20.0, 20.0], radius, radius, [0.5, 0.5], [0.5, 0.5], 0.05, n0=1000.0, gap=12.0)
    t = out["tension_n"]
    assert sum(out["angles"]) == pytest.approx(0.05, abs=1e-9)
    for m, lv, rr, a in zip(moment, lever, radius, out["angles"]):
        assert m * 1000 - t * lv == pytest.approx((1000.0 + t) * (rr - 3.0) * a, rel=1e-6)


def test_solver_full_range_holds_all_it_can():
    # two levels on their forward stops; the drive holds until the first level would lift off its stop: T = (M - N0 e) / (r + e), e = (R - gap/4) x limit
    moment, lever, radius, lim = [20.0, 60.0], [40.0, 40.0], [103.0, 53.0], [0.05, 0.1]
    out = cand.solve_axis(moment, lever, [20.0, 20.0], radius, radius, lim, lim, sum(lim), n0=1000.0, gap=12.0)
    e = [(rr - 3.0) * a for rr, a in zip(radius, lim)]
    expect = min((m * 1000 - 1000.0 * x) / (lv + x) for m, lv, x in zip(moment, lever, e))
    assert out["tension_n"] == pytest.approx(expect, rel=1e-6)
    assert out["angles"] == pytest.approx(lim, abs=1e-9)
    assert min(out["stop_nm"]) == pytest.approx(0.0, abs=1e-4) and max(out["stop_nm"]) > 10.0


def test_crown_radii_follow_lever_over_range():
    lvls = sl.levels("T9/10")
    back = [40.0] * len(lvls)
    front = [20.0] * len(lvls)
    side = [25.0] * len(lvls)
    c, cl, cr = cand.crowns(lvls, back, front, side)
    assert c == pytest.approx(cand.TRAVEL / 60.0)
    assert cl == pytest.approx(cand.TRAVEL / 50.0)
    for lv, x in zip(lvls, cr):
        assert x["r_flex"] * sl.rad(lv["flex_deg"]) == pytest.approx(c * 40.0)
        assert x["r_ext"] * sl.rad(lv["ext_deg"]) == pytest.approx(c * 20.0)
        assert x["e_flex"] + x["e_ext"] <= cand.TRAVEL + 1e-9
        assert 2 * x["e_lb"] <= cand.TRAVEL + 1e-9


def test_moment_along_the_column_meets_the_model_joints():
    h = sl.targets()["heights_mm"]
    ld = sl.targets()["loads"]
    assert sl.moment_at(h["ljc"], -120.0, -80.0) == pytest.approx(-120.0)
    assert sl.moment_at(h["ljc"] + 1000 * ld["tj_above_lsj_m"], -120.0, -80.0) == pytest.approx(-80.0, abs=1e-6)
    mid = sl.moment_at(h["ljc"] + 500 * ld["tj_above_lsj_m"], -120.0, -80.0)
    assert -120.0 < mid < -80.0


def test_doc_kink_numbers():
    assert math.degrees(sl.twist_kink(30.0, sl.rad(2.7), 10.0)) == pytest.approx(8.0, abs=0.1)
    assert math.degrees(sl.twist_kink(50.0, sl.rad(2.7), 10.0)) == pytest.approx(13.3, abs=0.1)


def test_pad_tilt_is_tied_to_squeeze():
    pad = sl.solid_pad(14.0, 16.0, 6.0, 5.2)
    assert pad["k_fe_winkler"] == pytest.approx(pad["k_axial"] * 14.0 ** 2 / 4, rel=1e-9)


def test_hertz_and_capstan_hand_values():
    p0, approach = sl.hertz_sphere_flat(100.0, 10.0)
    assert p0 == pytest.approx(1371.0, rel=0.01)            # (6 F E*^2 / (pi^3 R^2))^(1/3), E* = 115.4 GPa
    assert approach == pytest.approx((9 * 100.0 ** 2 / (16 * 10.0 * 115384.6 ** 2)) ** (1 / 3), rel=1e-6)
    assert sl.capstan_loss(0.1, 1.0) == pytest.approx(1 - math.exp(-0.1))


def test_cable_strength_and_stretch():
    assert sl.cable_mbl("steel_7x19", 3.0) == pytest.approx(4690.0)
    assert sl.cable_mbl("steel_7x19", 4.0) == pytest.approx(8340.0)
    assert sl.cable_ea("steel_7x19", 4.0) == pytest.approx(47500.0 * math.pi * 4.0, rel=1e-9)


def test_chebyshev_mismatch_two_levels():
    t, worst, _ = audit.chebyshev_mismatch([50.0, 150.0], [50.0, 50.0])
    assert t == pytest.approx(2000.0, rel=1e-6)             # the best one tension splits the difference
    assert worst == pytest.approx(50.0, rel=1e-6)


def test_committed_outputs_match_the_scripts():
    stored = json.loads((PACKAGE / "data" / "candidates.json").read_text(encoding="utf-8"))
    fresh = json.loads(json.dumps(cand.k2b(), sort_keys=True))
    assert fresh == stored["K2b"]
    lvls = sl.levels("T9/10")
    stored_a = json.loads((PACKAGE / "data" / "audit.json").read_text(encoding="utf-8"))
    assert stored_a["A5"] == json.loads(json.dumps(audit.a5_kink(lvls)))


def test_stated_k2b_numbers():
    k = json.loads((PACKAGE / "data" / "candidates.json").read_text(encoding="utf-8"))["K2b"]
    assert k["scheme"] == "tapered, behind the lamina"
    assert k["totals_deg"] == {"flexion": 57.1, "extension": 20.4, "side_bend": 31.4, "twist": 12.1}
    assert k["tendons_n"]["back_cable_safety_factor"] >= 5.0
    assert max(x["contact_peak_mpa_peak"] for x in k["levels"]) < 2000.0
    assert abs(k["score"]["s9_shape_under_load"]["worst_level_deviation_deg"]) > 0.25 * 12.7   # the under-load share test fails, as claimed


def test_share_matched_disc_set_and_pulley():
    c = json.loads((PACKAGE / "data" / "candidates.json").read_text(encoding="utf-8"))
    m = c["K1"]["share_matched_set"]
    assert len(m["discs"]) == 9 and m["s1_share_error_pct_bend"] <= 25.0
    moments = [d["moment_at_full_range_nm"] for d in m["discs"]]
    mean = sum(moments) / len(moments)
    assert max(abs(x / mean - 1) for x in moments) == pytest.approx(m["s1_share_error_pct_bend"] / 100, abs=0.006)
    p = c["K2b"]["pulley"]
    assert p["take_up_travel_needed_with_a_profiled_pulley_mm"] < p["take_up_travel_needed_with_a_stepped_pulley_mm"]
