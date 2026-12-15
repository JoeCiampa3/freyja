"""dg-007 lead_column: the lead column as detailed (detail.json levers, J6 preload, moved-pivot areas) with no springs, the stock set
that fits and the ring reference. Reruns one hold per case and checks the committed JSON against detail.json, spring_set.json and
its own arithmetic. No meshes needed."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
DATA = G / "package" / "data"


def _j(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def lc():
    return _j("lead_column.json")


@pytest.fixture(scope="module")
def mod():
    import lead_column as L
    return L


def test_cases_and_inputs_as_detailed(lc):
    det = _j("detail.json")
    assert set(lc["cases"]) == {"no_springs", "stock_that_fits", "ring_reference"}
    ad = lc["as_detailed"]
    # the JSON is rounded to 4 significant figures (package rule): compare at rel 6e-4
    assert ad["levers_back_mm"] == pytest.approx(det["levers"]["layout"]["back"], rel=6e-4)
    pre = det["headline"]["new_rule_j6"]["preload"]
    for c in lc["cases"].values():
        for b in ("round2_basis", "invivo_basis"):
            assert c[b]["preload_n"]["back"] == pytest.approx(pre["back"], rel=6e-4)
            assert c[b]["preload_n"]["front"] == pytest.approx(pre["front"], rel=6e-4)


def test_ring_case_reproduces_detail_headline(lc):
    r = lc["reproduces_detail_headline"]
    assert r["standing_close"]
    assert r["standing_squeeze_n"][0] == pytest.approx(r["standing_squeeze_n"][1], abs=1.0)
    assert r["nod_walk_p95_sealed_deg"][0] == pytest.approx(r["nod_walk_p95_sealed_deg"][1], abs=0.01)
    det = _j("detail.json")
    pp = lc["cases"]["ring_reference"]["round2_basis"]["pivot_pressure"]
    assert pp["largest_standing_mpa"] == pytest.approx(det["pivot_pressure_new"]["largest_standing_mpa"], abs=0.01)
    assert pp["largest_peak_mpa"] == pytest.approx(det["pivot_pressure_new"]["largest_peak_mpa"], abs=0.01)


def test_shapes_match_spring_set(lc):
    ss = _j("spring_set.json")["buildable_today"]
    off = lc["cases"]["no_springs"]["round2_basis"]["shape"]
    assert off["hang_lean_60"]["redistribution_deg"] == pytest.approx(ss["springs_off"]["round2_basis"]["hang_lean_60"]["redistribution_deg"], abs=0.01)
    assert off["levels_on_stops_at_hang_lean_60"] == 8
    st = lc["cases"]["stock_that_fits"]["round2_basis"]["shape"]
    assert st["hang_lean_60"]["redistribution_deg"] == pytest.approx(11.07, abs=0.02)
    assert st["worst_redistribution"]["value"] == pytest.approx(14.63, abs=0.02)


def test_one_hold_rerun(lc, mod):
    S = mod.S
    inp = mod.F.load_inputs()
    s3 = _j("spring_fit3.json")
    sh = S.load_shares(basis="round2")
    for name, ss in mod.cases(inp, s3).items():
        ev = S.evaluate(ss, holds=["hang lean 60"], sh=sh, full=False)
        h = ev["holds"][0]
        got = lc["cases"][name]["round2_basis"]["shape"]["hang_lean_60"]
        assert h["redistribution_deg"] == pytest.approx(got["redistribution_deg"], rel=6e-4), name
        assert h["chest_shift_mm"] == pytest.approx(got["chest_shift_mm"], rel=6e-4), name


def test_pivot_pressure_arithmetic(lc):
    det = _j("detail.json")
    pp = det["pivot_pressure_new"]
    nst, npk = pp["squeeze_n"]
    for name, c in lc["cases"].items():
        t = c["round2_basis"]["pivot_pressure"]
        for lev, row in t["per_level"].items():
            a_st = nst / pp["levels"][lev]["standing_mpa"]
            a_pk = npk / pp["levels"][lev]["peak_mpa"]
            assert row["standing_mpa"] == pytest.approx(row["standing_N_pivot_n"] / a_st, rel=2e-3), (name, lev)
            assert row["peak_mpa"] == pytest.approx(row["peak_N_pivot_n"] / a_pk, rel=2e-3), (name, lev)
        for lab, v in t["by_cup"].items():
            ok = not v["levels_over_standing"] and not v["levels_over_peak"] and not c["round2_basis"]["squeeze"]["lift_off"]
            assert v["pass"] == ok, (name, lab)
        assert set(t["by_cup"]) >= {"POM-C, ISO 604 x K_POM", "POM-C, own creep modulus", "PET-P Ertalyte TX", "bearing PEEK Ketron HPV",
                                    "old POM 10 MPa [design]"}
    # POM-C on the ISO 604 basis (11.18 MPa) fails standing in every case: the largest standing pressure is 11.53 MPa or more at L1/2
    for c in lc["cases"].values():
        assert not c["round2_basis"]["pivot_pressure"]["by_cup"]["POM-C, ISO 604 x K_POM"]["pass"]


def test_gates_computed(lc):
    for name, c in lc["cases"].items():
        g = c["gates"]
        r2 = c["round2_basis"]
        assert g["G2"]["pass"] == (r2["g2"]["dead_band_deg"] < 1e-6)
        assert g["G5"]["pass"] == all(g["G5"]["items"].values())
        assert g["G4"]["pass"] is False                     # detail.json G4 fails (tendon bosses, canal, stop pads) whatever the springs
        assert "stop_pads_vs_back_bosses" in g["G4"]["column_failing"]
        pa = g["promising_part_a"]
        assert pa["pass"] == all(pa["items"].values())
        assert pa["items"]["nod"] == g["nod"]["pass"] and pa["items"]["G5"] == g["G5"]["pass"]
    assert not lc["cases"]["stock_that_fits"]["gates"]["promising_part_a"]["pass"]
    assert lc["cases"]["ring_reference"]["gates"]["G2"]["pass"]
    assert not lc["cases"]["no_springs"]["gates"]["G2"]["pass"]
    assert not lc["cases"]["stock_that_fits"]["gates"]["G2"]["pass"]


def test_spring_squeeze_reconciliation(lc):
    s = lc["spring_squeeze"]
    base = s["no_springs"]["largest_N_pivot_n"]
    for k, v in s["with_springs"].items():
        assert v["rise_over_no_springs_largest_pct"] == pytest.approx(100 * (v["largest_N_pivot_n"] / base - 1), abs=0.05), k
    assert s["largest_standing_rise_pct"] < 36.0
    assert s["largest_rise_pct"] == max(v["rise_over_no_springs_largest_pct"] for k, v in s["with_springs"].items() if k != "ring_reference")


def test_deterministic_json(lc):
    txt = (DATA / "lead_column.json").read_text(encoding="utf-8")
    assert "\r" not in txt and "/home/" not in txt and "C:\\" not in txt
    assert json.dumps(lc, indent=1, sort_keys=True) + "\n" == txt
