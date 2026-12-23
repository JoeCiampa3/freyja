"""Tests for dg-006's ring room and real-centre pivot fit (package/scripts/ringfit.py).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_ringfit.py -q -p no:cacheprovider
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
import ringfit as RF  # noqa: E402


def test_annulus_half_second_moment_on_the_grid_matches_the_closed_form():
    lv = {"half_ant": 21.0, "half_post": 21.0, "width": 42.0}
    ri = 12.0
    x, y, dA = RF.footprint_region(lv, ri, oval=False)
    xf = RF.half_coords(x, y, "forward")
    assert float(np.sum(xf ** 2) * dA) == pytest.approx(RF.annulus_i_half(ri, 20.0), rel=0.01)


def test_moment_per_edge_strain_does_not_depend_on_ring_height():
    """R2's identity: M / eps_edge = E I_half / x_max at any h, so pocketing cannot rescue a region that fails it."""
    mat = {"e0_mpa": 35.2, "dyn_016hz": 0.25}
    d = np.linspace(13.6, 20.0, 400)
    for h in (5.0, 10.0, 20.0):
        k = mat["e0_mpa"] * float(np.sum(d ** 2) * 0.01) / h
        r = RF.direction_check(d, 0.01, k, 0.05, h, mat)
        m = k * 0.05
        eps = 0.05 * d.max() / h
        assert m / eps == pytest.approx(mat["e0_mpa"] * r["i_half_mm4"] / r["x_max_mm"], rel=1e-9)


def test_targets_are_the_carried_l2_ring_recomputed_from_its_family():
    import leadcheck as L
    fd, _, _, _ = L.family_any("B_custom_core@12")
    for i, li in enumerate(RF.level_inputs()):
        assert li["k"]["forward"] == pytest.approx(float(fd["ring"]["k_forward"][i]), rel=1e-4)
        assert li["k"]["back"] == pytest.approx(float(fd["ring"]["k_back"][i]), rel=1e-4)
        assert li["k"]["side"] == pytest.approx(float(fd["ring"]["k_side"][i]), rel=1e-4)


@pytest.fixture(scope="module")
def saved():
    p = DATA / "ringfit.json"
    if not p.exists():
        pytest.fail("ringfit.json not written")
    return json.loads(p.read_text(encoding="utf-8"))


def test_spec_writer_room_reproduces_and_the_rim_takes_half_a_millimetre(saved):
    for x in saved["ring"]["levels"]:
        assert x["r_i_mm"] == pytest.approx(saved["ring"]["r_p_mm"] + 1.5)
        assert x["circle_radial_room_mm"] == pytest.approx(x["spec_writer_ring_radial_room_mm"] - 0.5, abs=2e-4)
    lo, hi = saved["ring"]["junction_spec_writer_room_mm"]
    assert (lo, hi) == (pytest.approx(0.3, abs=0.05), pytest.approx(0.6, abs=0.05))


def test_carried_pressure_reproduces_the_gate(saved):
    lc = json.loads((DATA / "leadcheck.json").read_text(encoding="utf-8"))["carried"]["B_custom_core"]
    pp = lc["gates"]["G5"]["components"]["pivot_pressure"]
    rows = [x["r_p_12"]["pressure"] for x in saved["alternatives"]["b_smaller_r_p"]["levels"]]
    assert max(r["standing_mpa"] for r in rows) <= pp["standing_mpa"] + 1e-3
    rc = saved["reconcile"]["i_pivot_peak_pressure"]
    assert rc["gate_full_solve"]["peak_mpa"] == pytest.approx(pp["peak_mpa"], abs=1e-3)
    assert rc["gate_full_solve"]["peak_squeeze_n"] < rc["selection_estimate"]["peak_squeeze_n"]


def test_unscaled_junction_reproduces_the_carried_solve(saved):
    lc = json.loads((DATA / "leadcheck.json").read_text(encoding="utf-8"))["carried"]["B_custom_core"]
    r = next(x for x in saved["alternatives"]["d_lower_junction_stiffness"]["rows"] if x["scale"] == 1.0)
    assert r["m1_worst_level_error_loaded_deg"] == pytest.approx(lc["m1_worst_level_error_loaded_deg"], abs=1e-3)
    assert r["nod_gov_upright_deg"] == pytest.approx(lc["nod_gov_upright_deg"], abs=1e-3)
    assert r["g2_as_written"] is False


def test_pivot_bounds_bracket_the_mesh_clearance(saved):
    """levels.json bounds: D/2 - |c| - R <= margin <= D/2 - R; the mesh value sits inside them (0.3 mm for rounding and raster)."""
    if not saved["mesh_available"]:
        pytest.skip("meshes absent")
    for x in saved["pivot"]["levels"]:
        lo, hi = x["i_disc_centre"]["margin_bounds_mm"]
        ex = x["i_disc_centre"]["margin_exact_mm"]
        assert ex <= hi + 0.3
        if x["level"] != "L5/S1":
            assert ex >= lo - 0.3


def test_lever_moves_keep_the_ratio():
    li = {"back_lever": 32.0, "front_lever": 18.24, "side_lever": 21.0, "front_boss": 3.0}
    r = RF.levers_for(li, 2.0, 0.5)
    rho = 18.24 / 32.0
    assert (18.24 + r["front_tube_move_to_keep_ratio_mm"] - 2.0) / (32.0 + 2.0) == pytest.approx(rho)
    b_new = 32.0 + 2.0 - r["or_back_tube_move_to_keep_ratio_mm"]
    assert (18.24 - 2.0) / b_new == pytest.approx(rho)


def test_written_files_reproduce(tmp_path, saved):
    RF.main(["--out", str(tmp_path)])
    for name in ("ringfit.json", "ringfit_tables.md"):
        assert (tmp_path / name).read_bytes() == (DATA / name).read_bytes(), name
    text = (DATA / "ringfit.json").read_text(encoding="utf-8")
    assert "/home/" not in text and "/mnt/" not in text and "/tmp/" not in text
