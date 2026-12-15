"""Tests for experiments/dg-006-spine-column-r2/package/data/levels.json (round 2's per-level geometry on regenerated meshes).

Every test but the last reads only the committed JSON files; the last recomputes levels.json from the meshes and skips when they are
absent (they are kept out of git).
"""

import importlib.util
import json
import math
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / "package"
SCRIPT = PACKAGE / "scripts" / "levels.py"
JSON_PATH = PACKAGE / "data" / "levels.json"
FULLRES_PATH = PACKAGE / "data" / "fullres_check.json"
REPO = HERE.parents[2]
SPINE_COLUMN = REPO / "data" / "skeleton" / "spine_column.json"
ROUND1_SCRIPTS = REPO / "experiments" / "dg-005-spine-column" / "package" / "scripts"

LEVEL_NAMES = ["T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
MOVING = LEVEL_NAMES[LEVEL_NAMES.index("T9/10"):]
VERTEBRAE = ["T7", "T8", "T9", "T10", "T11", "T12", "L1", "L2", "L3", "L4", "L5"]


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def by_level(data):
    return {lv["level"]: lv for lv in data["levels"]}


def test_eleven_levels_in_order(data):
    assert [lv["level"] for lv in data["levels"]] == LEVEL_NAMES
    assert data["schema"] == "dg-005-levels/1"
    assert data["schema_r2"].startswith("dg-006-levels/2")
    assert [v["vertebra"] for v in data["vertebrae"]] == VERTEBRAE


def test_body_centres_within_1mm_of_spine_column_t9_to_l5(data):
    """The decimated meshes' body centres (fit.body_centre's rule) against the committed spine_column.json."""
    rows = {r["vertebra"]: r for r in data["column"]["spine_column_check"]}
    for label in VERTEBRAE[VERTEBRAE.index("T9"):]:
        assert rows[label]["body_centre_offset_norm_mm"] <= 1.0, label
        assert math.isclose(math.hypot(*rows[label]["body_centre_offset_mm"]), rows[label]["body_centre_offset_norm_mm"],
                            abs_tol=0.1)
    assert data["column"]["spine_column_check_pass_t9_to_l5"] is True
    # T7 is 1.05 mm on the decimated mesh (decimation, see the full-resolution check); reported, bounded here
    assert all(r["body_centre_offset_norm_mm"] <= 1.1 for r in rows.values())


def test_full_resolution_fit_reproduces_spine_column():
    """At full resolution the regenerated fit reproduces spine_column.json to 0.05 mm: decimation is the whole residual."""
    full = json.loads(FULLRES_PATH.read_text(encoding="utf-8"))
    assert [r["vertebra"] for r in full["rows"]] == VERTEBRAE
    for r in full["rows"]:
        assert r["body_centre_offset_full_mm"] <= 0.05, r["vertebra"]
        assert r["spinous_tip_offset_full_mm"] <= 0.05, r["vertebra"]
        assert r["body_centre_offset_decimated_mm"] <= 1.1, r["vertebra"]


def test_spine_column_hash_recorded(data):
    import hashlib
    assert data["inputs"]["spine_column.json"] == hashlib.sha256(SPINE_COLUMN.read_bytes()).hexdigest()[:12]


def test_canal_measured_at_every_moving_level(data):
    """Upper and lower canal at T9/10 .. L5/S1: measured, or null with a reason."""
    lv = by_level(data)
    for name in MOVING:
        for role in ("upper", "lower"):
            entry = lv[name]["local"]["canal"][role]
            d = entry.get("inscribed_diameter_mm")
            if d is None:
                assert isinstance(entry.get("note"), str) and entry["note"], (name, role)
            else:
                assert 8.0 <= d <= 25.0, (name, role, d)
                assert -35.0 <= entry["centre_local"][0] <= -10.0, (name, role)
        cl = lv[name]["canal_level"]
        assert 12.0 <= cl["plan_distance_disc_to_canal_mm"] <= 35.0, name
    # round 1 left these unmeasured; round 2 measures them
    assert lv["L4/5"]["local"]["canal"]["lower"]["inscribed_diameter_mm"] is not None
    assert lv["L5/S1"]["local"]["canal"]["lower"]["inscribed_diameter_mm"] is not None
    assert "fallback" in lv["L4/5"]["local"]["canal"]["lower"]["note"]
    assert lv["L5/S1"]["local"]["canal"]["lower"]["note"].startswith("sacrum")


def test_body_sections_sane(data):
    for v in data["vertebrae"]:
        for where in ("mid", "upper_endplate", "lower_endplate"):
            s = v["body_section"][where]
            assert 20.0 <= s["depth_mm"] <= 50.0, (v["vertebra"], where)
            assert 25.0 <= s["width_mm"] <= 60.0, (v["vertebra"], where)
            assert 18.0 <= s["inscribed_diameter_mm"] <= s["depth_mm"] + 0.5, (v["vertebra"], where)
            assert abs(s["inscribed_centre_ml_mm"]) <= 5.0, (v["vertebra"], where)
    s1 = data["column"]["sacrum"]["body_section"]
    assert 20.0 <= s1["upper_endplate"]["depth_mm"] <= 50.0


def test_centre_passage_sane(data):
    for v in data["vertebrae"]:
        p = v["centre_passage"]
        assert p["wall_mm"] == 5.0
        assert math.isclose(p["max_diameter_mm"], max(0.0, p["clear_diameter_mm"] - 10.0), abs_tol=0.11)
        if VERTEBRAE.index(v["vertebra"]) >= VERTEBRAE.index("T9"):
            assert 8.0 <= p["max_diameter_mm"] <= 35.0, v["vertebra"]
        # a bore on the disc-centre line cannot be wider than the body is deep
        assert p["clear_diameter_mm"] <= v["body_section"]["mid"]["depth_mm"] + 1.0


def test_chord_path_frames_and_planes(data):
    cp = data["column"]["chord_path"]
    assert [r["level"] for r in cp["levels"]] == LEVEL_NAMES
    for r in cp["levels"]:
        n, ap, ml = r["n"], r["ap"], r["ml"]
        for vec in (n, ap, ml):
            assert math.isclose(math.hypot(*vec), 1.0, abs_tol=3e-3)
        assert abs(sum(a * b for a, b in zip(n, ap))) < 3e-3
        assert abs(sum(a * b for a, b in zip(n, ml))) < 3e-3
        d = [a - b for a, b in zip(r["canal_centre_mm"], r["disc_centre_mm"])]
        assert abs(sum(a * b for a, b in zip(d, n))) <= 0.2, r["level"]        # the canal point lies in the disc plane
    assert 200.0 < cp["disc_path_length_t9t10_to_l5s1_mm"] < 320.0
    assert 200.0 < cp["canal_path_length_t9t10_to_l5s1_mm"] < 320.0


def test_windows_present_and_ordered(data):
    for lv in data["levels"]:
        w = lv["windows"]
        lo, hi = w["back_lever_window_mm"]
        assert 20.0 <= lo < hi <= 70.0, lv["level"]
        assert w["front_tendon_ap_mm"] > w["front_rim_ap_mm"] > 0
        assert w["side_tendon_ml_mm"] > w["side_edge_ml_mm"] > 10.0
        assert w["spinous_tip_ap_mm"] < w["lamina_back_ap_mm"] < 0
        assert w["facet_ml_mm"] > 0 and w["facet_ap_mm"] < 0


def test_round1_spinelib_reads_the_file_unchanged():
    """Round 1's spinelib.levels() runs on this levels.json, and every value it takes from it is present at T9/10 .. L5/S1."""
    sys.path.insert(0, str(ROUND1_SCRIPTS))
    try:
        import spinelib as sl
    finally:
        sys.path.remove(str(ROUND1_SCRIPTS))
    real = sl.load_json
    sl.load_json = lambda p: real(JSON_PATH) if Path(p).name == "levels.json" else real(p)
    try:
        rows = sl.levels()
    finally:
        sl.load_json = real
    assert [r["level"] for r in rows] == MOVING
    for r in rows:
        for key in ("depth", "width", "t_mean", "canal_centre_ap", "canal_inscribed", "lamina_back_ap", "spinous_gap",
                    "spinous_ap", "spinous_tip_ap", "facet_ap", "facet_ml", "transverse_ml"):
            assert r[key] is not None, (r["level"], key)


def test_no_absolute_paths_or_crlf():
    for path in (JSON_PATH, FULLRES_PATH):
        text = path.read_text(encoding="utf-8")
        assert "/home/" not in text and "/mnt/" not in text and "/tmp/" not in text and ":\\" not in text
        assert "\r" not in text


def test_committed_json_matches_script():
    spec = importlib.util.spec_from_file_location("dg006_levels", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    mesh_dir = module.REPO / module.DEFAULT_MESH_DIR
    missing = module.mesh_files_missing(mesh_dir)
    if missing:
        pytest.skip("neither %s nor %s holds %s (meshes are kept out of git)"
                    % (module.DEFAULT_MESH_DIR, " / ".join(module.FALLBACK_MESH_DIRS), ", ".join(missing)))
    fresh = module.compute(mesh_dir, module.REPO / module.SPINE_COLUMN)
    committed = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    assert json.loads(json.dumps(fresh, sort_keys=True)) == committed
