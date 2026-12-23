"""sim/scripts/shoulder_limits.py: the reader of the shoulder's adduction map (data/shoulder/adduction_map.json, decision 0043 D3 and D5).

It reads the committed table alone: no envelope cache, no model. The tests hold it to the generator's own reading of the table
(analysis/shoulder_adduction_map.table_value), to the table's step rule, to the three zones, and to its refusal to extrapolate."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "sim" / "scripts"))
sys.path.insert(0, str(ROOT / "analysis"))

import shoulder_limits as sl  # noqa: E402

DOC = json.loads((ROOT / "data" / "shoulder" / "adduction_map.json").read_text(encoding="utf-8"))
ROWS = DOC["table"]["rows"]


def test_it_reads_the_committed_file_and_names_it():
    m = sl.load()
    assert m.source == "data/shoulder/adduction_map.json"
    assert m.joint_end_deg == DOC["joint"]["value_deg"]
    assert m.gate_deg == DOC["table"]["gate_deg"]
    assert (m.fe_min_deg, m.fe_max_deg) == (ROWS[0]["fe_deg"], ROWS[-1]["fe_deg"])


def test_at_a_row_it_returns_the_row():
    m = sl.load()
    inside = {tuple(s) for s in DOC["table"]["steps_hard"]}
    for row in ROWS:
        assert m.free_limit(row["fe_deg"]) == pytest.approx(row["free_deg"], abs=1e-12)
        if not any(lo < row["fe_deg"] < hi for lo, hi in inside):
            assert m.hard_limit(row["fe_deg"]) == pytest.approx(row["hard_deg"], abs=1e-12)


def test_it_reads_the_table_as_the_generator_does():
    import shoulder_adduction_map as gen
    m = sl.load()
    fe = np.arange(m.fe_min_deg, m.fe_max_deg, 0.37)
    for key, fn, steps in (("free_deg", m.free_limit, DOC["table"]["steps_free"]), ("hard_deg", m.hard_limit, DOC["table"]["steps_hard"])):
        want = gen.table_value(ROWS, steps, fe, key)
        got = np.array([fn(float(f)) for f in fe])
        assert np.max(np.abs(got - want)) < 1e-12, key


def test_inside_a_step_interval_the_hard_line_is_the_lower_end():
    m = sl.load()
    (lo, hi), = DOC["table"]["steps_hard"]
    ends = [r["hard_deg"] for r in ROWS if r["fe_deg"] in (lo, hi)]
    assert len(ends) == 2 and abs(ends[0] - ends[1]) > DOC["table"]["step_threshold_deg"]
    assert m.hard_limit((lo + hi) / 2) == min(ends)
    assert m.hard_limit(lo) == ends[0] and m.hard_limit(hi) == ends[1]


def test_the_three_zones():
    m = sl.load()
    assert m.zone(90.0, m.free_limit(90.0)) == "free"                       # on the line is free
    assert m.zone(90.0, m.free_limit(90.0) + 0.01) == "press"
    assert m.zone(90.0, m.hard_limit(90.0)) == "press"
    assert m.zone(90.0, m.hard_limit(90.0) + 0.01) == "blocked"
    assert m.zone(0.0, -10.0) == "free"
    assert m.zone(90.0, 30.0) == "press" and m.zone(90.0, 60.0) == "blocked"
    for t in DOC["tasks"]:                                                   # the daily tasks dg-014 found are past the free line
        assert m.zone(t["fe_deg"], t["aa_deg"]) == "press", t["task"]


def test_the_hard_line_never_passes_the_joint_end_and_never_falls_below_the_free_line():
    m = sl.load()
    for f in np.arange(m.fe_min_deg, m.fe_max_deg, 0.5):
        assert m.hard_limit(float(f)) <= m.joint_end_deg + 1e-12
        assert m.hard_limit(float(f)) >= m.free_limit(float(f)) - 1e-12


def test_it_does_not_extrapolate():
    m = sl.load()
    for f in (m.fe_min_deg - 0.1, m.fe_max_deg + 0.1, float("nan")):
        with pytest.raises(ValueError, match="flexion"):
            m.free_limit(f)
        with pytest.raises(ValueError, match="flexion"):
            m.hard_limit(f)


def test_free_margin_over_a_flexion_interval_is_the_smallest_one_in_it():
    m = sl.load()
    lo, hi = -20.0, 100.0
    dense = min(m.free_limit(float(f)) for f in np.arange(lo, hi + 1e-9, 0.01))
    at = m.free_margin(lo, hi, 0.0)
    assert at == pytest.approx(dense, abs=1e-3) and at <= dense + 1e-12       # exact at the table's own knots, never above a sampled minimum
    assert m.free_margin(0.0, 0.0, 0.0) == pytest.approx(m.free_limit(0.0))
    assert m.free_margin(0.0, 0.0, 5.0) == pytest.approx(m.free_limit(0.0) - 5.0)
    assert m.free_margin(100.0, -20.0, 0.0) == at                              # the interval's ends in either order
    wide = m.free_margin(m.fe_min_deg - 5.0, m.fe_max_deg + 5.0, 0.0)          # a used range wider than the map is read over the map's own range
    assert wide == pytest.approx(min(r["free_deg"] for r in ROWS))


def test_a_table_given_in_memory_is_read_the_same_way():
    doc = {"joint": {"value_deg": 40.0},
           "table": {"gate_deg": 2.0, "rows": [{"fe_deg": 0.0, "free_deg": 0.0, "hard_deg": 10.0}, {"fe_deg": 10.0, "free_deg": 10.0, "hard_deg": 40.0},
                                               {"fe_deg": 20.0, "free_deg": 10.0, "hard_deg": 40.0}],
                     "steps_free": [], "steps_hard": [[0.0, 10.0]]}}
    m = sl.AdductionMap(doc, "in memory")
    assert m.free_limit(5.0) == 5.0 and m.hard_limit(5.0) == 10.0 and m.hard_limit(15.0) == 40.0
    assert m.zone(5.0, 7.0) == "press" and m.zone(5.0, 11.0) == "blocked"
