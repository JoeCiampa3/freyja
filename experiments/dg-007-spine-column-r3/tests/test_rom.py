"""dg-007 part D: rom.py reproduces rom.json, the schema other agents read holds, sums are consistent, and spot values match the extracts."""
import json
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
import rom  # noqa: E402

AXES = ["fe_total_deg", "flex_deg", "ext_deg", "lb_each_way_deg", "ar_each_way_deg"]
MOVING = ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]


@pytest.fixture(scope="module")
def d():
    path = G / "package" / "data" / "rom.json"
    before = path.read_text(encoding="utf-8")
    out = rom.main()
    after = path.read_text(encoding="utf-8")
    assert before == after, "rom.py output differs from the committed rom.json"
    return out


def test_schema(d):
    assert d["schema"] == "dg-007-rom/1"
    assert len(d["levels"]) == 17 and d["levels"][0] == "T1/2" and d["levels"][-1] == "L5/S1"
    for k in ("levels", "in_vivo", "v1_target", "shares", "zones", "walking", "differences_from_round2", "gaps"):
        assert k in d
    for ax in AXES:
        assert set(d["in_vivo"][ax]) == set(d["levels"])
        assert set(d["v1_target"][ax]) == set(MOVING)
        for e in list(d["in_vivo"][ax].values()) + list(d["v1_target"][ax].values()):
            assert e["tag"] in ("primary", "compilation", "fetch-summary", "unsourced") and e["source"]
    for scope in ("moving_column", "whole_t1_s1"):
        assert set(d["shares"][scope]) == {"flex", "ext", "lb", "ar"}
    assert set(d["zones"]) == {"T1-T9 (rigid block)", "T9-L1 (junction)", "L1-S1 (lumbar)", "T1-S1"}
    assert set(d["walking"]) == {"in_vivo", "model", "v1"}
    for x in d["differences_from_round2"]:
        assert set(x) >= {"level", "axis", "round2_value", "primary_value", "pct"}


def test_sums(d):
    z = d["zones"]
    for ax in AXES:
        parts = sum(z[k][ax]["in_vivo"] for k in ("T1-T9 (rigid block)", "T9-L1 (junction)", "L1-S1 (lumbar)"))
        assert parts == pytest.approx(z["T1-S1"][ax]["in_vivo"], abs=1e-3)
        assert z["T1-T9 (rigid block)"][ax]["v1"] == 0
    for L in d["levels"]:
        iv = d["in_vivo"]
        assert iv["flex_deg"][L]["value"] + iv["ext_deg"][L]["value"] == pytest.approx(iv["fe_total_deg"][L]["value"], abs=1e-3)
    for scope in d["shares"].values():
        for ax in scope.values():
            assert sum(ax.values()) == pytest.approx(1.0, abs=1e-3)
    # V1's whole-column forward and back bend reproduce round 2's spec section 2 (57.1 / 20.4 deg)
    assert z["T1-S1"]["flex_deg"]["v1"] == pytest.approx(57.1, abs=0.1)
    assert z["T1-S1"]["ext_deg"]["v1"] == pytest.approx(20.4, abs=0.1)


def test_spot_values_against_extracts(d):
    iv = d["in_vivo"]
    assert iv["ar_each_way_deg"]["T9/10"]["value"] == 2.7      # Fujimori 2012 Table 1
    assert iv["ar_each_way_deg"]["T12/L1"]["value"] == 0.5     # Fujimori 2012 Table 1
    assert iv["lb_each_way_deg"]["T11/12"]["value"] == 2.3     # Fujimori 2014 Table 1
    assert iv["lb_each_way_deg"]["T5/6"]["value"] == 0.8       # Fujimori 2014 Table 1
    assert iv["fe_total_deg"]["T11/12"]["value"] == 12         # White & Panjabi Table 2-3
    assert iv["fe_total_deg"]["L4/5"]["value"] == 14.7         # Widmer 2019 Fig. 3
    assert iv["lb_each_way_deg"]["L1/2"]["value"] == 5.0       # Pearcy & Tibrewal Table 2, 10 / 2
    assert iv["ar_each_way_deg"]["L3/4"]["value"] == 1.5       # Pearcy & Tibrewal Table 2, 3 / 2
    assert d["walking"]["in_vivo"]["regions"]["lumbar"]["lb"]["peak_to_peak_deg"] == 9.0   # Crosbie 1997 Table 2
    a = d["ar_t1_s1"]
    assert a["fujimori_t1_l1_direct_deg"] == 24.9 and a["t1_s1_each_way_deg"] == [28.9, 30.9]


def test_junction_basis_is_not_tagged_in_vivo(d):
    """Review 1 finding 1: White & Panjabi Table 2-3 is a mostly in vitro compilation; no row from it carries `primary`."""
    iv = d["in_vivo"]
    for L in d["levels"][:12]:  # T1/2..T12/L1: forward-plus-back from Table 2-3
        e = iv["fe_total_deg"][L]
        assert e["tag"] == "compilation" and e["conditions"] == "representative values, mostly in vitro, sources not given per value"
        assert iv["flex_deg"][L]["tag"] == "unsourced" and iv["ext_deg"][L]["tag"] == "unsourced"
    assert "compilation" in d["basis_label"] and "in vivo where it exists" in d["basis_label"]
    jb = d["junction_fe_basis"]
    assert jb["in_vivo_per_level_data_in_folder"] is False
    b = jb["bases"]
    assert set(b) == {"representative", "limit_low", "limit_high"}
    # the representative basis reproduces springs.json's stop floor (C3) with the same rule
    springs = json.loads((G / "package" / "data" / "springs.json").read_text(encoding="utf-8"))
    sf = springs["shares"]["stop_floor"]["invivo"]["redistribution_floor_deg"]
    for k, v in b["representative"]["stop_floor_forward_deg"].items():
        assert v == pytest.approx(sf[k], abs=2e-3), k
    lo, hi = (b[k]["stop_floor_forward_deg"]["forward 75 deg lean"] for k in ("limit_low", "limit_high"))
    assert lo < b["representative"]["stop_floor_forward_deg"]["forward 75 deg lean"] < hi
    for x in d["differences_from_round2"]:
        assert x["literature_tag"] in ("primary", "compilation")


def test_flags(d):
    big = {(x["level"], x["axis"]) for x in d["differences_from_round2"] if x["over_25pct"]}
    assert ("T11/12", "fe_total_deg") in big and ("L5/S1", "lb_each_way_deg") in big
    assert ("T9/10", "ar_each_way_deg") not in big
    assert d["walking"]["v1"]["covers_model_side_p95"] is True
    assert d["walking"]["v1"]["covers_model_twist_p95_with_free_levels_only"] is False
