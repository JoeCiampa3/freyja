"""Tests for dg-006's parts and mass tables (package/scripts/parts.py, ticket D7).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_parts.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import parts as P  # noqa: E402


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("parts")
    P.main(["--out", str(d)])
    return d, json.loads((d / "parts.json").read_text(encoding="utf-8"))


def test_totals_equal_sum_of_rows():
    o = P.compute()
    for blk in list(o["families"].values()) + list(o["addons"].values()):
        rows, t = blk["rows"], blk["totals"]
        assert t["mass_g"] == pytest.approx(sum(r["count"] * r["unit_mass_g"] for r in rows))
        assert t["parts"] == sum(r["count"] for r in rows)
        assert t["kinds"] == sum(r["kinds"] for r in rows)
        assert t["custom_parts"] == sum(r["count"] for r in rows if r["made_or_bought"] == "made")
        assert t["bought_rows_without_price"] == sum(1 for r in rows if r["made_or_bought"] == "bought" and not r["unit_price"])
        for cur, v in t["bought_cost_by_currency"].items():
            assert v == pytest.approx(sum(r["unit_price"]["value"] * r["count"] for r in rows if r["unit_price"] and r["unit_price"]["currency"] == cur))


def test_round1_difference():
    o = P.compute()
    r1 = o["round1_k2b"]
    assert (r1["parts"], r1["kinds"], r1["mass_kg"]) == (175, 29, 0.85)
    for x in o["families"].values():
        assert x["vs_round1_k2b"]["parts"] == x["totals"]["parts"] - 175
        assert x["vs_round1_k2b"]["mass_kg"] == pytest.approx(x["totals"]["mass_g"] / 1000 - 0.85)


def test_structure():
    o = P.compute()
    n = len(o["levels"])
    for x in o["families"].values():
        v = next(r for r in x["rows"] if r["name"].startswith("printed vertebrae"))
        assert v["count"] == n - 1
        cab = sum(r["count"] for r in x["rows"] if r["name"].startswith("tendon "))
        assert cab == sum(p["count"] * (2 if g == "side" else 1) for g, p in x["cables"].items())
        assert next(r for r in x["rows"] if r["name"] == "threaded tension adjuster (swage stud)")["count"] == cab
    if "D_keyed" in o["families"]:
        rows = o["families"]["D_keyed"]["rows"]
        assert next(r for r in rows if r["name"] == "M3 ring screw")["count"] == 2 * n * 4
        assert not any("spring" in r["name"] for r in rows)


def test_densities_and_mass_formula():
    assert P.g_of(1000.0, 7.8) == pytest.approx(7.8)
    assert P.vol_ann(2.0, 0.0, 1.0) == pytest.approx(P.vol_cyl(2.0, 1.0))


def test_base_yaw_bearing_is_the_twist_analysis_bearing():
    """twist.py's base-yaw loads (142.7 N m bend, 65.6 N m side, 288 N axial) are stated against McMaster's 2010N12 crossed-roller;
    the parts list must carry the same bearing, with its dimensions and no invented price."""
    o = P.compute()
    rows = o["addons"]["base_yaw_bearing"]["rows"]
    assert len(rows) == 1 and "2010N12" in rows[0]["name"]
    assert rows[0]["unit_price"] is None
    twist = json.loads((HERE.parent / "package" / "data" / "twist.json").read_text(encoding="utf-8"))
    assert "2010N12" in twist["options"]["base_yaw"]["bearing"]
    b = P.cv("mcmaster2010n12")
    assert (b["id_mm"], b["od_mm"], b["b_mm"]) == (20.0, 70.0, 12.0)


def test_reproducible_bytes(out, tmp_path):
    d, _ = out
    P.main(["--out", str(tmp_path)])
    for nm in ("parts.json", "parts_tables.md"):
        assert (tmp_path / nm).read_bytes() == (d / nm).read_bytes()
