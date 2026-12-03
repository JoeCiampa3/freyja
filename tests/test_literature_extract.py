"""data/shoulder/sources/valevicius2019.yaml, literature-extract/1 (arm speed source brief, Group A, T1).

G-A2: the extraction loads, every row carries every key, and every page is within the PDF's page count. The test reads the YAML only, never the
PDF (gitignored). Also: the text's values restate the rows they name, and the validator fails on a broken copy (a missing key, a page past the
end, a figure value without its resolution)."""
import copy
import re
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
EXTRACT = ROOT / "data" / "shoulder" / "sources" / "valevicius2019.yaml"

SCHEMA = "literature-extract/1"
ROW_KEYS = ("joint", "dof", "task", "phase", "statistic", "value", "unit", "page", "table_or_figure")
CITATION_KEYS = ("authors", "title", "journal", "year", "doi", "version")


def errors(doc):
    """Every way the document breaks literature-extract/1, as messages; empty when it is valid."""
    out = []
    if doc.get("schema") != SCHEMA:
        out.append(f"schema is {doc.get('schema')!r}, not {SCHEMA}")
    cit = doc.get("citation") or {}
    out += [f"citation lacks {k}" for k in CITATION_KEYS if k not in cit]
    if "version of record" not in str(cit.get("version", "")):
        out.append("citation.version does not say whether this is the version of record")
    f = doc.get("file") or {}
    if not re.fullmatch(r"[0-9a-f]{64}", str(f.get("sha256", ""))):
        out.append("file.sha256 is not 64 hex")
    if not str(f.get("path", "")).startswith("data/literature/"):
        out.append("file.path is not under data/literature/ (gitignored)")
    pages = f.get("pages")
    if not isinstance(pages, int) or pages < 1:
        out.append("file.pages is not a positive integer")
        pages = 0

    def page_ok(where, p):
        if not isinstance(p, int) or not 1 <= p <= pages:
            out.append(f"{where}: page {p!r} is outside 1..{pages}")

    def cited(where, entry):
        if "page" in entry:
            page_ok(where, entry["page"])
        elif entry and all(isinstance(v, dict) for v in entry.values()):
            for k, v in entry.items():
                cited(f"{where}.{k}", v)
        else:
            out.append(f"{where} has no page")

    for name in ("study", "conventions"):
        for key, entry in (doc.get(name) or {}).items():
            cited(f"{name}.{key}", entry)
    rows = doc.get("rows") or []
    if not rows:
        out.append("no rows")
    for section in ("rows", "context", "text_values"):
        for n, r in enumerate(doc.get(section) or []):
            where = f"{section}/{n}"
            for k in ROW_KEYS:
                if r.get(k) in (None, ""):
                    out.append(f"{where} lacks {k}")
            if "value" in r and not isinstance(r["value"], (int, float)):
                out.append(f"{where}: value {r['value']!r} is not a number")
            if "page" in r:
                page_ok(where, r["page"])
            if section == "rows" and r.get("unit") != "deg/s":
                out.append(f"{where}: unit {r.get('unit')!r} is not deg/s")
            if str(r.get("table_or_figure", "")).lower().startswith("fig") or r.get("read_from") == "figure":
                if r.get("read_from") != "figure" or "resolution" not in r:
                    out.append(f"{where}: a figure value without read_from: figure and its resolution")
            if section == "text_values":
                for i in r.get("restates") or [None]:
                    if not isinstance(i, int) or not 0 <= i < len(rows):
                        out.append(f"{where}: restates {i!r}, no such row")
    for key in ("not_reported", "not_extracted"):
        if not doc.get(key):
            out.append(f"{key} is empty")
    return out


@pytest.fixture(scope="module")
def doc():
    return yaml.safe_load(EXTRACT.read_text(encoding="utf-8"))


def test_ga2_the_extraction_is_valid_literature_extract_1(doc):
    assert errors(doc) == []


def test_ga2_every_row_carries_every_key_and_a_page_within_the_pdf(doc):
    pages = doc["file"]["pages"]
    assert pages == 36
    for n, r in enumerate(doc["rows"]):
        assert set(ROW_KEYS) <= set(r), n
        assert 1 <= r["page"] <= pages, n
    # Tables 1 and 2, every joint's DOFs, 3 and 4 movements, three statistics each: (10 x 3 + 10 x 4) x 3.
    assert len(doc["rows"]) == 210
    assert {r["table_or_figure"] for r in doc["rows"]} == {"Table 1", "Table 2"}
    assert {r["page"] for r in doc["rows"]} == {29, 30, 31, 32}
    assert {r["statistic"] for r in doc["rows"]} == {"mean of peaks", "SD", "WPV"}


def test_each_row_cell_is_typed_once(doc):
    keys = [(r["task"], r["joint"], r["dof"], r["phase"], r["statistic"]) for r in doc["rows"]]
    assert len(keys) == len(set(keys))


def test_the_text_values_restate_the_rows_they_name(doc):
    rows = doc["rows"]
    for t in doc["text_values"]:
        for i in t["restates"]:
            r = rows[i]
            assert (r["joint"], r["dof"], r["task"]) == (t["joint"], t["dof"], t["task"]), i
            if str(t["statistic"]).startswith("lower bound"):
                assert r["statistic"] == "mean of peaks" and r["value"] > t["value"], i
            else:
                assert (r["phase"], r["statistic"]) == (t["phase"], t["statistic"]), i
                assert round(r["value"]) == t["value"], (i, r["value"], t["value"])


@pytest.mark.parametrize("mutate, expect", [
    (lambda d: d["rows"][0].pop("page"), "rows/0 lacks page"),
    (lambda d: d["rows"][5].pop("statistic"), "rows/5 lacks statistic"),
    (lambda d: d["rows"][7].update(page=37), "rows/7: page 37 is outside 1..36"),
    (lambda d: d["context"][0].update(page=0), "context/0: page 0 is outside 1..36"),
    (lambda d: d["rows"][3].update(table_or_figure="Figure 1"), "rows/3: a figure value without read_from"),
    (lambda d: d["text_values"][0].update(restates=[999]), "text_values/0: restates 999"),
    (lambda d: d["file"].update(sha256="abc"), "file.sha256 is not 64 hex"),
    (lambda d: d["conventions"]["zero"].pop("page"), "conventions.zero has no page"),
    (lambda d: d.update(not_reported=[]), "not_reported is empty"),
])
def test_ga2_the_validator_fails_on_a_broken_copy(doc, mutate, expect):
    broken = copy.deepcopy(doc)
    mutate(broken)
    assert any(e.startswith(expect) for e in errors(broken)), errors(broken)
