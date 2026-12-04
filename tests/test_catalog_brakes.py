"""catalog/brakes/ (brake-spec/v1; the shoulder rerun brief, Amendment 1, T7).

Every brake entry validates against docs/schemas/brake-spec-1.schema.json, carries its id as its file stem, cites a source of its own for every value
it gives and marks every null `source_needed`; the index lists every entry; the schema's number and price shapes are reducer-spec/v1's. A mutation (a
value without a source, a null without the flag, a brake that needs power to hold) fails the schema."""
import copy
import json
import re
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
BRAKES = ROOT / "catalog" / "brakes"
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "brake-spec-1.schema.json").read_text(encoding="utf-8"))
REDUCER = json.loads((ROOT / "docs" / "schemas" / "reducer-spec-1.schema.json").read_text(encoding="utf-8"))
VALUES = ("holding_torque_nm", "release_voltage_v", "release_power_w", "outer_diameter_mm", "length_mm", "mass_g", "inertia_gcm2", "max_speed_rpm")


def entries():
    return sorted(BRAKES.glob("*.yaml"))


def load(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def test_there_are_one_to_three_brake_entries():
    assert 1 <= len(entries()) <= 3                                                    # the brief: one to three


@pytest.mark.parametrize("p", entries(), ids=lambda p: p.stem)
def test_each_brake_entry_validates_and_cites_every_value_from_its_own_sources(p):
    doc = load(p)
    jsonschema.validate(doc, SCHEMA)
    assert doc["id"] == p.stem
    srcs = set(doc["sources"])
    for k in VALUES + tuple(k for k in ("bore_mm", "duty") if k in doc):
        leaf = doc[k]
        if leaf["value"] is None:
            assert leaf.get("source_needed") is True, k
        else:
            named = set(re.findall(r"\bS[0-9]+\b", leaf["source"]))
            assert named and named <= srcs, (k, leaf["source"])
    for k in doc.get("suspect_fields", []):
        assert k in doc, k


def test_a_value_without_a_source_a_null_without_the_flag_or_a_power_on_brake_fails_the_schema():
    doc = load(entries()[0])
    bad = []
    a = copy.deepcopy(doc)
    del a["holding_torque_nm"]["source"]
    bad.append(a)
    b = copy.deepcopy(doc)
    b["mass_g"] = {"value": None}
    bad.append(b)
    c = copy.deepcopy(doc)
    c["type"] = "electromagnetic_power_on"
    bad.append(c)
    d = copy.deepcopy(doc)
    d["price_usd"] = {"value": 50.0, "currency": "USD", "source": "a page"}             # no read date
    bad.append(d)
    for x in bad:
        with pytest.raises(jsonschema.ValidationError):
            jsonschema.validate(x, SCHEMA)


def test_the_schemas_number_and_price_shapes_are_reducer_spec_v1s():
    assert SCHEMA["$defs"]["number"] == REDUCER["$defs"]["number"]
    strip = lambda d: {k: v for k, v in d.items() if k != "description"}  # noqa: E731
    assert strip(SCHEMA["$defs"]["price"]) == strip(REDUCER["$defs"]["price"])


def test_the_index_lists_every_entry():
    index = (BRAKES / "_INDEX.md").read_text(encoding="utf-8")
    for p in entries():
        assert f"[{p.stem}]({p.name})" in index, p.stem
    assert f"{len(entries())} entries" in index
