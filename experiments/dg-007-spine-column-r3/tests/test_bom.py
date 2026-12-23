"""Tests for package/scripts/bom.py: schema, totals consistent, every made part has a route or is flagged, G1 computed.

Run: .venv/bin/python -m pytest experiments/dg-007-spine-column-r3/tests/test_bom.py -q -p no:cacheprovider
Offline, no meshes needed (bom.py reads only JSON).
"""
import json
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
import bom  # noqa: E402


@pytest.fixture(scope="module")
def out():
    return bom.build()


def test_schema(out):
    assert out["schema"] == "dg-007-bom/1"
    for k in ("bom", "totals", "tolerances", "g1", "gates", "test_plan", "meta", "constants", "findings"):
        assert k in out
    for r in out["bom"]:
        for k in ("group", "item", "count", "kinds", "make_or_buy", "material", "process", "supplier", "part_no", "price",
                  "unit_mass_g", "mass_g", "mass_basis", "source"):
            assert k in r, (k, r["item"])
        assert r["make_or_buy"] in ("custom", "bought")
        assert r["mass_basis"] in ("computed", "estimated")
        assert r["count"] > 0 and r["mass_g"] >= 0
        if r["make_or_buy"] == "bought":
            # a bought part has a part number or says it is a specification, and a price or "not priced"
            assert r["part_no"] != "-"
            assert r["price"] == "not priced" or "per piece" in r["price"]
            if r["part_no"] == "specification only":
                assert r["spec"]


def test_totals_consistent(out):
    t = out["totals"]
    rows = out["bom"]
    assert t["parts"] == sum(r["count"] for r in rows)
    assert t["kinds"] == sum(r["kinds"] for r in rows)
    assert t["custom_parts"] + t["bought_parts"] == t["parts"]
    assert sum(t["custom_by_process"].values()) == t["custom_parts"]
    assert sum(t["bought_by_process"].values()) == t["bought_parts"]
    assert abs(t["mass_kg"] * 1000 - sum(r["mass_g"] for r in rows)) < 1.0
    assert sum(g["parts"] for g in t["by_group"].values()) == t["parts"]
    assert set(t["custom_by_process"]) <= {"printed", "milled on the DMC2", "bought stock cut to length", "bought finished"}
    assert t["round2_b_custom_core"]["parts"] == 208 and t["round2_b_custom_core"]["kinds"] == 54
    assert abs(t["round2_b_custom_core"]["mass_kg"] - 0.858) < 0.001
    assert t["round1_k2b"]["parts"] == 175 and t["round1_k2b"]["kinds"] == 29
    assert t["bought_rows_priced"] + t["bought_rows_not_priced"] == t["bought_rows"]


def test_every_made_part_has_route_or_flag(out):
    made = {r["item"] for r in out["bom"] if r["machined_by_joe"]}
    g1 = {p["part"]: p for p in out["g1"]}
    assert made == set(g1)
    for p in g1.values():
        assert p["route"], p["part"]
        assert p["g1"] in ("pass", "FAIL")
        if p["g1"] == "FAIL":
            assert p["failing_features"]
        # DMC2 parts name the qualification they wait on
        if p["route"].startswith("DMC2"):
            assert any("adr-0022" in w for w in p["waits_on"]), p["part"]
        if p["route"] == "printer":
            assert any("printing-qualified" in w for w in p["waits_on"])


def test_g1_computed(out):
    g = out["gates"]["G1"]
    expect = "pass" if all(p["g1"] == "pass" for p in out["g1"]) else "FAIL"
    assert g["result"] == expect
    assert g["parts_checked"] == len(out["g1"])
    assert g["parts_pass"] == sum(p["g1"] == "pass" for p in out["g1"])
    # each tolerance row's verdict follows from its numbers
    for r in out["tolerances"]:
        if r.get("bought_instead"):
            continue
        if r["part"].startswith("dome and cup"):
            continue
        now, after, need = r["shop_now_mm"], r["after_qualification_mm"], r["need_half_band_mm"]
        if r["verdict_as_drawn"] == "holds" and r["class"] != "reamed_h7_3_5":
            assert now is not None and need >= now - 1e-9, r
        if r["verdict_as_drawn"] == "holds after":
            assert (now is None or need < now) and need >= after - 1e-9, r
        if r["verdict_as_drawn"] == "cannot hold":
            assert (now is None or need < now) and (after is None or need < after), r
    # the dome/cup pair: twice one part's band
    pair = next(r for r in out["tolerances"] if r["part"].startswith("dome and cup"))
    assert abs(pair["shop_now_mm"] - 0.1) < 1e-9 and abs(pair["after_qualification_mm"] - 0.05) < 1e-9


def test_headline_numbers(out):
    t = out["totals"]
    m = out["meta"]
    assert m["cup_material"]["chosen"] == "PET-P (Ertalyte TX)"      # POM-C 11.18 < 11.53 MPa
    assert t["custom_by_process"].get("printed") == 8
    assert out["twist"]["n_bearings"] == 2
    assert 0.5 < t["mass_kg"] < 4.0


def test_reads_spring_set_and_twist_choice(monkeypatch):
    """A spring_set.json and a twist_choice.json in plausible shapes are picked up instead of the fallbacks."""
    real = bom.read_inputs

    def fake():
        I = real()
        I["spring_set"] = {"schema": "dg-007-spring-set/1", "levels": [
            {"level": "L4/5", "units": [{"axis": "fe", "site": "gutter_pair", "unit": "centring_cartridge", "part_no": "R203404",
                                         "n_units": 2, "od_mm": 23.0, "len_mm": 34.0}]}]}
        I["twist_choice"] = {"schema": "dg-007-twist-choice/1", "level": "T8/9", "option": "B1-6805x2-s45"}
        return I
    monkeypatch.setattr(bom, "read_inputs", fake)
    o = bom.build()
    assert o["inputs"]["springs"].startswith("spring_set.json")
    assert o["twist"]["level"] == "T8/9" and o["meta"]["n_pivot_levels"] == 9
    assert any("R203404" == r["part_no"] for r in o["bom"])


def test_committed_json_matches(out):
    p = G / "package" / "data" / "bom.json"
    if not p.exists():
        pytest.skip("bom.json not written yet")
    on_disk = json.loads(p.read_text(encoding="utf-8"))
    assert on_disk["totals"]["parts"] == out["totals"]["parts"]
    assert on_disk["gates"]["G1"]["result"] == out["gates"]["G1"]["result"]
