"""dg-007 part C (detail.py): gate results and headline numbers.

Offline. Skips when this goal's meshes (inputs/meshes, gitignored) are absent. Recomputes jobs 1 and 2 (pivot fit, levers, the carried
point, about 15 s) and checks them against package/data/detail.json, then asserts the committed gate results and headline numbers.
The full run (python package/scripts/detail.py, about 90 s) writes detail.json; this test does not rewrite it.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
REPO = G.parents[1]
SCRIPTS = G / "package" / "scripts"
R2_SCRIPTS = G / "package" / "r2" / "package" / "scripts"   # round 2's pinned modules, vendored (package/r2/MANIFEST.json)
MESHES = G / "inputs" / "meshes"
DETAIL = G / "package" / "data" / "detail.json"

pytestmark = pytest.mark.skipif(not (MESHES / "freyja-skeleton-lumbar.obj").exists(), reason="inputs/meshes absent (gitignored)")


@pytest.fixture(scope="module")
def o():
    return json.loads(DETAIL.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def recomputed():
    for p in (str(SCRIPTS), str(R2_SCRIPTS)):
        if p not in sys.path:
            sys.path.insert(0, p)
    import detail_fit as F
    fo = F.fit(2781.9456, 3109.789, F.r2_basis_sections())
    lv, lay = F.levers(fo)
    cr = F.carried(lay)
    return fo, lv, cr


def test_pivot_fit_recomputes(o, recomputed):
    fo, _, _ = recomputed
    assert fo["ap_shift_mm"] == pytest.approx(o["pivot_fit"]["ap_shift_mm"], abs=1e-6)
    assert o["pivot_fit"]["ap_shift_mm"] == pytest.approx([1.25, 1.25, 1.5, 1.75, 1.75, 1.5, 0.0, 0.0, -1.0])
    assert fo["levels_failing_chosen"] == [] == o["pivot_fit"]["levels_failing_chosen"]
    assert len(o["pivot_fit"]["levels_failing_before"]) == 7
    assert o["pivot_fit"]["worst_margin_before_mm"] == pytest.approx(-3.47, abs=0.01)
    assert o["pivot_fit"]["levels"][8]["chosen"]["pivot_drop_mm"] == pytest.approx(1.0)
    assert o["pivot_fit"]["levels_pressure_fail_chosen"] == ["L1/2"]


def test_levers_hold_ratio(o, recomputed):
    _, lv, _ = recomputed
    assert lv["ratio_held_everywhere"] and o["levers"]["ratio_held_everywhere"]
    assert all(abs(r["ratio_new"] - 0.57) < 1e-9 for r in o["levers"]["layout"]["rows"])
    assert lv["layout"]["back"] == pytest.approx(o["levers"]["layout"]["back"], abs=1e-4)
    ab = o["levers"]["allowance_on_boss_surface"]
    assert not ab["ratio_holds_everywhere"] and len(ab["levels_empty_at_rho"]) == 6


def test_headline_old_and_new(o, recomputed):
    _, _, cr = recomputed
    h = o["headline"]
    assert h["old"]["standing_squeeze_n"] == pytest.approx(2781.9, abs=0.1)
    assert h["old"]["peak_squeeze_n"] == pytest.approx(3109.8, abs=0.1)
    assert h["old"]["cable_factor_min_x1_12"] == pytest.approx(6.05, abs=0.01)
    assert h["old"]["pivot_pressure_standing_mpa"] == pytest.approx(9.64, abs=0.01)
    assert h["old"]["pivot_pressure_peak_mpa"] == pytest.approx(13.97, abs=0.01)
    j6 = h["new_rule_j6"]
    assert cr["new_rule_j6"]["standing_squeeze_n"] == pytest.approx(j6["standing_squeeze_n"], abs=0.01)
    assert j6["standing_squeeze_n"] == pytest.approx(2940.9, abs=0.1)
    assert j6["peak_squeeze_n"] == pytest.approx(3269.3, abs=0.1)
    assert j6["cable_factor_min_x1_12"] == pytest.approx(6.03, abs=0.01)
    assert j6["dead_band_deg"] == 0.0
    assert h["new_same_front_side"]["nod_walk_p95_sealed_deg"] > 1.0


def test_gates(o):
    g4, g5 = o["gates"]["G4"], o["gates"]["G5"]
    assert g4["seat"]["pass"] and g4["centre_tube_wall"]["pass"] and g4["tube_spacing"]["pass"]
    assert not g4["tendon_bosses"]["pass"] and g4["tendon_bosses"]["largest_protrusion_mm"] == pytest.approx(17.9, abs=0.1)
    assert not g4["canal"]["pass"] and g4["canal"]["least_gap_mm"] == pytest.approx(-1.17, abs=0.01)
    assert not g4["pass"]
    # join pass: plates are now sized on the minimum-spec yield (5 mm); 4 mm passed only on the typical yield (was asserted == 4.0)
    assert g5["end_plates"]["pass"] and g5["end_plates"]["thickness_mm"] == 5.0 and g5["end_plates"]["yield_basis"] == "min_spec"
    assert o["plate_choice"]["thickness_on_typical_yield_mm"] == 4.0 and o["plate_choice"]["one_piece_spool_vertebrae"] == ["T10", "T11"]
    sp = g4["stop_pads_vs_back_bosses"]
    assert not sp["pass"] and sp["n_overlapping"] == 8 and sp["largest_overlap_mm"] == pytest.approx(2.09, abs=0.01)
    tt = [t for t in o["tolerances"] if t["part"].startswith("tendon tube")][0]
    assert "+/-0.05 mm, tighter" not in tt["status"] and tt["pass_print_guess"]
    assert g5["centre_tube"]["pass"] and g5["mouth_print_bearing"]["pass"] and g5["stop_pads"]["pass"]
    assert g5["cables"]["pass"] and g5["cables"]["min_factor_x1_12"] >= 4.0
    assert not g5["pivot_pressure"]["pass"] and g5["pivot_pressure"]["standing_mpa"] == pytest.approx(11.53, abs=0.01)
    assert not g5["cable_bend_radius"]["pass"] and g5["cable_bend_radius"]["mouths_failing"] == 5
    assert not g5["pass"]


def test_parts_of_job3_and_sheaf(o):
    assert o["plates"]["thinnest_passing_at_peak_plus_1_6kn"]["al_6061_t6_at_min_spec_yield"] == 5.0
    assert o["plates"]["r2_reproduction_3mm_with_ring_mpa"] == pytest.approx(583.7, abs=0.1)
    b = o["bushes"]["design"]["od8"]
    assert b["length_mm"] == 5.0 and b["print_bearing_standing_mpa"] <= o["bushes"]["criteria_mpa"]["long_term"]
    assert o["bushes"]["unbushed_24mm2_standing_mpa"] > o["bushes"]["criteria_mpa"]["long_term"]
    sh = o["sheaf"]
    assert sh["chosen"]["8"]["passes_bend"] and sh["chosen"]["10"]["passes_bend"] and sh["chosen"]["12"]["passes_bend"]
    assert sh["chosen"]["12"]["tube_mm"] == [18.0, 14.0]
    assert sh["full"]["12"]["r2_geometry"]["levels_failing"] == ["L1/2", "L2/3", "L4/5", "L5/S1"]
    assert o["routing"]["largest_kink_deg"] == pytest.approx(26.05, abs=0.01)
    assert o["routing"]["least_gap_mm"] >= 3.0


def test_json_is_clean():
    t = DETAIL.read_text(encoding="utf-8")
    assert "\r" not in t and "/home/" not in t and "C:\\" not in t
    assert json.loads(t)["schema"] == "dg-007-detail/1"
