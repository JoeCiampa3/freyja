"""The shoulder rerun brief (docs/briefs/ariadne/shoulder-rerun-brief.md), Group A: T0, the price field (T2) and the yaw screen's gates G-A1 to G-A6."""
import json
import sys
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))


# ---- T0 -----------------------------------------------------------------------------------------------------------------------------------------

def _packaging_yaw():
    return yaml.safe_load((ROOT / "data/shoulder/inputs/packaging.yaml").read_text(encoding="utf-8"))["yaw"]


def test_t0_the_yaw_entries_cite_memo_81_and_adr_0025s_amendments_of_2026_12_02_and_keep_their_values():
    yaw = _packaging_yaw()
    assert yaw["section"]["value"] == [45, 75] and yaw["dip"]["value"] == [85, 95]     # no value moves: shoulder_packaging.py reads section[0] (at_section_top)
    for k in ("section", "dip"):
        text = " ".join(str(s) for s in yaw[k]["source"]) + " " + str(yaw[k].get("note", ""))
        assert "memo 81" in text and "Amendments of 2026-12-02" in text, k
    sec = " ".join(str(s) for s in yaw["section"]["source"])
    assert "24.0 to 25.5" in sec and "free-centre" in sec                              # the 32 to 35 mm is the radius about the section's own centre
    dip = " ".join(str(s) for s in yaw["dip"]["source"])
    assert "unlabelled hole" in dip and "neither" in dip                               # the dip is closed: neither fold nor cut artefact
    assert "adr-0025 D4(f)" in sec and "adr-0025 D4(f)" in dip                         # the original citation stays beside the correction


# ---- price_usd (T2; G-A5's schema half) -------------------------------------------------------------------------------------------------------------

SCHEMA = json.loads((ROOT / "docs" / "schemas" / "reducer-spec-1.schema.json").read_text(encoding="utf-8"))
PRICE_SCHEMA = {"$defs": SCHEMA["$defs"], "$ref": "#/$defs/price"}                     # the one definition serves reducer rows and actuator front matter


def _fm(p):
    return yaml.safe_load(p.read_text(encoding="utf-8").split("---", 2)[1])


def test_ga5_every_price_usd_validates_against_its_schema():
    n = 0
    for p in sorted((ROOT / "catalog" / "reducers").glob("*.yaml")):
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        jsonschema.validate(doc, SCHEMA)                                               # the whole entry, price_usd per row included
        for row in doc["ratings"]:
            if "price_usd" in row:
                jsonschema.validate(row["price_usd"], PRICE_SCHEMA)
                n += 1
    for p in sorted((ROOT / "catalog" / "actuators").glob("*.md")):
        if p.name.startswith("_"):
            continue
        fm = _fm(p)
        if "price_usd" in fm:
            jsonschema.validate(fm["price_usd"], PRICE_SCHEMA)
            n += 1
    assert n >= 30, "the entries the yaw screen uses carry a price_usd, or a null with source_needed"


def test_ga5_the_priced_entries_carry_their_page_and_the_date_read():
    ri30, ri20 = _fm(ROOT / "catalog/actuators/cubemars-ri30-kv260.md")["price_usd"], _fm(ROOT / "catalog/actuators/cubemars-ri20-kv600.md")["price_usd"]
    assert (ri30["value"], ri30["currency"], ri30["read"]) == (51.9, "USD", "2026-12-03") and ri30["source"].startswith("https://www.cubemars.com/product/ri30")
    assert (ri20["value"], ri20["currency"], ri20["read"]) == (42.9, "USD", "2026-12-03")
    gp32 = yaml.safe_load((ROOT / "catalog/reducers/maxon-gp-32-hp.yaml").read_text(encoding="utf-8"))["ratings"]
    by = {r["ratio"]["value"]: r["price_usd"] for r in gp32}
    assert by[79]["value"] == 357.21 and by[51]["value"] == 357.35 and by[79]["source"].endswith("/326666") and by[14]["value"] is None and by[14]["source_needed"]


def test_ga5_a_price_without_its_page_and_date_or_a_null_without_the_flag_fails_the_schema():
    good = {"value": 51.9, "currency": "USD", "source": "https://www.cubemars.com/product/ri30-kv260-frameless-torque-motor.html", "read": "2026-12-03"}
    jsonschema.validate(good, PRICE_SCHEMA)
    jsonschema.validate({"value": None, "source_needed": True}, PRICE_SCHEMA)
    for bad in ({k: v for k, v in good.items() if k != "read"}, {k: v for k, v in good.items() if k != "source"}, {**good, "currency": "EUR"},
                {"value": None}, {**good, "value": -1}, {**good, "read": "yesterday"}):
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(bad, PRICE_SCHEMA)
