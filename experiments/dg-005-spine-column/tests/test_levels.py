"""Tests for experiments/dg-005-spine-column/package/scripts/levels.py and its committed output."""

import importlib.util
import json
import math
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
PACKAGE = HERE.parent / "package"
SCRIPT = PACKAGE / "scripts" / "levels.py"
JSON_PATH = PACKAGE / "data" / "levels.json"

LEVEL_NAMES = ["T7/8", "T8/9", "T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4",
               "L4/5", "L5/S1"]


def load_script():
    spec = importlib.util.spec_from_file_location("dg005_levels", SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def data():
    return json.loads(JSON_PATH.read_text(encoding="utf-8"))


def walk_lengths(obj, key=""):
    """Every number under a key ending in _mm (not ap/n/ml coordinates or signed values)."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from walk_lengths(v, k)
    elif isinstance(obj, list):
        for v in obj:
            yield from walk_lengths(v, key)
    elif isinstance(obj, (int, float)) and key in LENGTH_KEYS:
        yield key, obj


LENGTH_KEYS = {"depth_mm", "width_mm", "half_depth_ant_mm", "half_depth_post_mm", "mean", "median",
               "anterior", "posterior", "footprint_area_mm2", "endplate_depth_mm",
               "endplate_width_mm", "ap_diameter_mm", "ml_diameter_mm", "inscribed_diameter_mm",
               "pitch_below_mm", "pitch_mm", "body_height_mm", "bone_volume_mm3",
               "mass_if_solid_g", "path_length_mm"}


def test_eleven_levels_in_order(data):
    assert [lv["level"] for lv in data["levels"]] == LEVEL_NAMES
    assert data["schema"] == "dg-005-levels/1"


def test_every_length_positive(data):
    found = list(walk_lengths(data))
    assert len(found) > 200
    bad = [(k, v) for k, v in found if not v > 0]
    assert bad == []


def test_disc_dimensions_in_human_ranges(data):
    for lv in data["levels"]:
        disc = lv["disc"]
        assert 18.0 <= disc["depth_mm"] <= 45.0, lv["level"]
        assert 20.0 <= disc["width_mm"] <= 60.0, lv["level"]
        for part in ("mean", "anterior", "posterior"):
            assert 2.0 <= disc["thickness_mm"][part] <= 16.0, (lv["level"], part)


def test_disc_frame_is_orthonormal_and_points_up(data):
    for lv in data["levels"]:
        n, ap, ml = (lv["frame"][k] for k in ("n", "ap", "ml"))
        for vec in (n, ap, ml):
            assert math.isclose(math.hypot(*vec), 1.0, abs_tol=2e-3)
        assert abs(sum(a * b for a, b in zip(n, ap))) < 3e-3
        assert n[1] > 0 and ap[0] > 0 and ml[2] > 0
        assert lv["frame"]["n"] == lv["disc"]["normal"]


def test_pitch_sums_to_path_length(data):
    pitches = [lv["pitch_below_mm"] for lv in data["levels"][:-1]]
    assert pitches == data["column"]["pitch_mm"]
    assert data["levels"][-1]["pitch_below_mm"] is None
    assert math.isclose(sum(pitches), data["column"]["path_length_mm"], abs_tol=0.1 * len(pitches))
    assert math.isclose(data["levels"][0]["arc_from_l5s1_mm"], data["column"]["path_length_mm"],
                        abs_tol=0.1 * len(pitches))
    assert data["levels"][-1]["arc_from_l5s1_mm"] == 0.0


def test_facets_left_right_symmetric(data):
    """Contact-patch centroids of the two facets mirror each other within 6 mm."""
    for lv in data["levels"]:
        left = lv["local"]["facets"]["left"]["patch_centroid_local"]
        right = lv["local"]["facets"]["right"]["patch_centroid_local"]
        assert left[2] < 0 < right[2], lv["level"]
        assert abs(left[0] - right[0]) <= 6.0, lv["level"]
        assert abs(left[1] - right[1]) <= 6.0, lv["level"]
        assert abs(abs(left[2]) - abs(right[2])) <= 6.0, lv["level"]


def test_facets_and_spinous_behind_the_body(data):
    for lv in data["levels"]:
        local = lv["local"]
        wall = local["posterior_wall_ap_mm"]
        assert wall < 0 < local["anterior_rim_ap_mm"]
        for side in ("left", "right"):
            assert local["facets"][side]["patch_centroid_local"][0] < wall
        assert local["spinous"]["gap_mid_local"][0] < wall - 10.0


def test_inputs_hashed_and_no_absolute_paths():
    text = JSON_PATH.read_text(encoding="utf-8")
    data = json.loads(text)
    assert set(data["inputs"]) >= {"freyja-skeleton-discs.obj", "freyja-skeleton-lumbar.obj",
                                   "freyja-ribcage-spine.obj", "freyja-skeleton-pelvis.obj"}
    assert all(len(h) == 12 for h in data["inputs"].values())
    assert "/home/" not in text and "/mnt/" not in text and ":\\" not in text
    assert "\r" not in text


def test_committed_json_matches_script():
    module = load_script()
    mesh_dir = module.REPO / module.DEFAULT_MESH_DIR
    missing = [name for name in module.OBJ_FILES if not (mesh_dir / name).exists()]
    if missing:
        pytest.skip("mesh directory %s lacks %s (meshes are kept out of git; copy them in to "
                    "run this check)" % (module.DEFAULT_MESH_DIR, ", ".join(missing)))
    fresh = module.compute(mesh_dir, module.REPO / module.SPINE_COLUMN)
    committed = json.loads(JSON_PATH.read_text(encoding="utf-8"))
    assert json.loads(json.dumps(fresh, sort_keys=True)) == committed
