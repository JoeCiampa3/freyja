"""catalog/reducers/ (reducer-spec/v1, Joe 2026-12-02) and the yaw concept brief's web motor entries in catalog/actuators/.

Every reducer entry validates against docs/schemas/reducer-spec-1.schema.json, carries its id as its file stem, cites a source for every value
it gives and marks every null `source_needed`; the index lists every entry. A mutation (a value without a source, a null without the flag) fails
the schema. The web motor entries carry every key of an existing actuator-spec/v1 entry, in the same order, and the index lists them."""
import copy
import json
import re
from pathlib import Path

import jsonschema
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
REDUCERS = ROOT / "catalog" / "reducers"
ACTUATORS = ROOT / "catalog" / "actuators"
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "reducer-spec-1.schema.json").read_text(encoding="utf-8"))
WEB_MOTORS = ("parker-k032050-7y", "parker-k032100-7y", "parker-k032200-7y",
              "parker-k044050-7y", "parker-k044100-7y", "parker-k044200-7y")      # the K044: the arm speed source brief, S-D45


def entries():
    return sorted(p for p in REDUCERS.glob("*.yaml"))


def load(p):
    return yaml.safe_load(p.read_text(encoding="utf-8"))


def cited(doc):
    """Every {value, ...} leaf of an entry: (path, leaf)."""
    out = []

    def walk(o, path):
        if isinstance(o, dict):
            if "value" in o:
                out.append((path, o))
                return
            for k, v in o.items():
                if k == "price_usd":                                           # optional; its source is a page URL and its null carries a note: $defs/price in the schema checks it
                    continue
                walk(v, f"{path}/{k}")
        elif isinstance(o, list):
            for i, v in enumerate(o):
                walk(v, f"{path}/{i}")
    walk({k: v for k, v in doc.items() if k not in ("sources", "notes")}, "")
    return out


def test_there_are_reducer_entries():
    assert len(entries()) >= 3


@pytest.mark.parametrize("p", entries(), ids=lambda p: p.stem)
def test_each_reducer_entry_validates_and_cites_every_value(p):
    doc = load(p)
    jsonschema.validate(doc, SCHEMA)
    assert doc["id"] == p.stem
    srcs = set(doc["sources"])
    leaves = cited(doc)
    assert leaves
    for path, leaf in leaves:
        if leaf["value"] is None:
            assert leaf.get("source_needed") is True, path
        else:
            ids = set(re.findall(r"\bS\d+\b", leaf["source"]))
            assert ids and ids <= srcs, (path, leaf["source"])


def test_a_value_without_a_source_and_a_null_without_the_flag_fail_the_schema():
    doc = load(entries()[0])
    bad = copy.deepcopy(doc)
    del bad["outer_diameter_mm"]["source"]
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)
    bad = copy.deepcopy(doc)
    bad["ratings"][0]["rated_torque_nm"] = {"value": None}
    with pytest.raises(jsonschema.ValidationError):
        jsonschema.validate(bad, SCHEMA)


def test_the_reducer_index_lists_every_entry():
    text = (REDUCERS / "_INDEX.md").read_text(encoding="utf-8")
    for p in entries():
        assert f"({p.name})" in text, p.name


def _front_keys(path):
    fm = yaml.safe_load(path.read_text(encoding="utf-8").split("---", 2)[1])

    def keys(o, prefix=""):
        out = []
        for k, v in o.items():
            out.append(prefix + k)
            if isinstance(v, dict) and k not in ("extra",):
                out += keys(v, prefix + k + ".")
        return out
    return fm, keys(fm)


@pytest.mark.parametrize("stem", WEB_MOTORS)
def test_each_web_motor_entry_has_every_key_of_the_schema_in_order(stem):
    ref, ref_keys = _front_keys(ACTUATORS / "cubemars-ri30-kv260.md")
    fm, ks = _front_keys(ACTUATORS / f"{stem}.md")
    skip = ("feedback.temperature_sensor.", "price_usd")                 # price_usd is optional (the shoulder rerun brief, T2), and its null form has other keys
    assert [k for k in ks if not k.startswith(skip)] == [k for k in ref_keys if not k.startswith(skip)]
    assert fm["id"] == stem and fm["schema"] == "actuator-spec/v1" and fm["frameless"] is True
    for r in fm["ratings"]:
        assert set(r) == set(ref["ratings"][0])
    assert f"({stem}.md)" in (ACTUATORS / "_INDEX.md").read_text(encoding="utf-8")
