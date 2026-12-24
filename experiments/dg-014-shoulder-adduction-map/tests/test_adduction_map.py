"""dg-014: the combined map (package/scripts/adduction_map.py) and the treatment trials (treatments.py). Run directly: python -m pytest <this file> -q."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

PACKAGE = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PACKAGE / "scripts"))
import adduction_map as am  # noqa: E402

DATA = PACKAGE / "data"


@pytest.fixture(scope="module")
def built():
    return am.build(DATA / "fine", DATA / "finer")


def test_the_committed_map_is_what_the_script_builds_from_the_committed_grids(built):
    doc, _ = built
    assert json.dumps(doc, indent=1, sort_keys=True) + "\n" == (DATA / "adduction_map.json").read_text(encoding="utf-8")


def test_the_joint_end_is_the_female_horizontal_flexion_less_90(built):
    doc, _ = built
    j = doc["joint"]
    assert j["horizontal_flexion_deg"] == 137.1 and j["sd_deg"] == 9.2 and j["n"] == 36
    assert j["value_deg"] == 47.1
    assert "137.1" in j["verbatim"]


def test_direction_and_isb_conversions_agree():
    for plane, elev in ((0, 90), (90, 90), (105, 39), (130, 90), (-65, 30)):
        f, a = am.from_isb(plane, elev)
        d = am.direction(f, a)
        t, p = np.radians(elev), np.radians(plane)
        assert np.allclose(d, [np.sin(t) * np.sin(p), -np.sin(t) * np.cos(p), -np.cos(t)], atol=1e-12)
    assert am.from_isb(90, 90) == pytest.approx((90.0, 0.0), abs=1e-9)          # pointing forward
    assert am.from_isb(130, 90)[1] == pytest.approx(40.0, abs=1e-9)             # 40 degrees past forward at 90 of elevation is aa = 40


def test_the_short_table_passes_g3_and_reproduces_the_finer_grid(built):
    doc, _ = built
    t = doc["table"]
    assert t["passes"] and t["largest_error_free_deg"] <= 2.0 and t["largest_error_hard_deg"] <= 2.0
    fe_c, aa_c, pairs_c = am.load_grid(DATA / "finer")
    free_c, _ = am.line(aa_c, am.depth_of(pairs_c, am.ARM_NO_HAND), 0.0)
    tx = np.array([r["fe_deg"] for r in t["rows"]]); ty = np.array([r["free_deg"] for r in t["rows"]])
    assert np.abs(am.table_value(tx, ty, [], fe_c) - free_c).max() == pytest.approx(t["largest_error_free_deg"], abs=1e-3)


def test_inside_a_step_the_table_reads_the_lower_end():
    tx, ty = np.array([0.0, 10.0, 12.5, 20.0]), np.array([30.0, 30.0, 10.0, 10.0])
    assert am.table_value(tx, ty, [(10.0, 12.5)], 11.0)[0] == 10.0
    assert am.table_value(tx, ty, [(10.0, 12.5)], 5.0)[0] == 30.0


def test_the_hard_line_is_never_past_the_joint_end_and_never_below_the_free_line_by_more_than_the_grid(built):
    doc, _ = built
    J = doc["joint"]["value_deg"]
    for r in doc["map"]:
        assert r["hard_deg"] <= J + 1e-9
        assert r["hard_deg"] >= r["free_deg"] - 1e-6        # the forearm is part of the reference arm, so it cannot touch before the arm does


def test_zone_names():
    assert am.zone(-5, 0.0, 10.0) == "free" and am.zone(5, 0.0, 10.0) == "press" and am.zone(15, 0.0, 10.0) == "blocked"


def test_a_stop_set_from_the_table_holds_the_arm_on_the_free_line_and_the_bare_box_does_not():
    pytest.importorskip("mujoco")
    import treatments as tr
    doc = json.loads((DATA / "adduction_map.json").read_text(encoding="utf-8"))
    free_at = tr.table_fn(doc)
    J = doc["joint"]["value_deg"]
    out, _ = tr.run(tr.build(J, contacts=False), lambda t: 60.0, free_at)
    assert out[-200:, 2].mean() - free_at(60.0) == pytest.approx(0.0, abs=0.2)
    out, _ = tr.run(tr.build(J, contacts=False), lambda t: 60.0, None)
    assert out[-200:, 2].mean() == pytest.approx(J, abs=0.2)
