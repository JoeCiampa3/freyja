"""Tests for dg-006's carry-over of round 1's claims (package/scripts/carryover.py): one row per claim, verdicts consistent with their numbers,
round 1 reproduced, and the written files reproducible.

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_carryover.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
DATA = HERE.parent / "package" / "data"
sys.path.insert(0, str(SCRIPTS))

import carryover as CO  # noqa: E402


@pytest.fixture(scope="module")
def saved():
    path = DATA / "carryover.json"
    if not path.exists():
        pytest.skip("carryover.json not written yet")
    return json.loads(path.read_text(encoding="utf-8"))


def test_one_row_per_round1_claim_in_order(saved):
    assert [r["claim"] for r in saved["rows"]] == [f"C{i}" for i in range(1, 32)]
    assert len(CO.VERDICTS) == 31 and len(CO.R1_METRICS) == 31


def test_verdicts_are_from_the_three_and_counted(saved):
    rows = saved["rows"]
    assert {r["verdict"] for r in rows} <= {"holds", "changed", "overturned"}
    for v in ("holds", "changed", "overturned"):
        assert saved["counts"][v] == sum(1 for r in rows if r["verdict"] == v)
    assert saved["overturned"] == [r["claim"] for r in rows if r["verdict"] == "overturned"]


def test_holds_means_within_tolerance_and_no_new_cause(saved):
    for r in saved["rows"]:
        if r["verdict"] == "holds":
            assert r["causes"] == []
            assert r["geometry_drift_max_pct"] is None or r["geometry_drift_max_pct"] <= saved["tolerance_pct"], r["claim"]


def test_changed_and_overturned_rows_carry_both_numbers_or_a_reason(saved):
    for r in saved["rows"]:
        if r["verdict"] == "holds":
            continue
        assert r["causes"], r["claim"]
        old = [m["round1"] for m in r["round1_numbers"]]
        new = [m["fresh_geometry"] for m in r["round1_numbers"]] + [e["value"] for e in r["dg006"]] + [d["value"] for d in r["derived"]]
        both = bool(old) and bool(new)
        assert both or len(r["reason"]) > 40, r["claim"]
        for e in r["dg006"]:
            assert e["value"] is not None and e["script"] and e["file"].startswith("package/data/") and e["key"], (r["claim"], e["label"])


def test_round1_scripts_reproduce_their_committed_outputs(saved):
    assert saved["round1_reproduction"] == {"audit_json_identical": True, "candidates_json_identical": True}
    assert saved["levels_keys_missing"] == []


def test_weakened_table_covers_athenas_five(saved):
    assert [w["claim"] for w in saved["weakened"]] == ["C6", "C7", "C21", "C23", "C24"]
    assert all(w["resolved"] in ("yes", "partly", "no") for w in saved["weakened"])


def test_drift_rule():
    assert CO.num_drift(10.0, 10.5) == pytest.approx(5.0)
    assert CO.num_drift([1.0, 2.0], [1.0, 2.2]) == pytest.approx(10.0)
    assert CO.num_drift(0, 0.3) == pytest.approx(0.3)
    assert CO.num_drift(True, False) is None


def test_missing_round1_package_stops_with_a_message_naming_the_path(tmp_path, capsys):
    absent = tmp_path / "experiments" / "dg-005-spine-column" / "package"
    with pytest.raises(SystemExit) as e:
        CO.main(["--out", str(tmp_path / "out")], r1_pkg=absent)
    assert e.value.code == 2
    err = capsys.readouterr().err
    assert "experiments/dg-005-spine-column/" in err and "not found" in err
    assert not (tmp_path / "out" / "carryover.json").exists()


def test_written_files_reproduce(tmp_path, saved):
    if CO.round1_missing():
        pytest.skip("round 1's package experiments/dg-005-spine-column/ is not in this checkout")
    CO.main(["--out", str(tmp_path)])
    for name in ("carryover.json", "carryover.md"):
        assert (tmp_path / name).read_bytes() == (DATA / name).read_bytes(), name
