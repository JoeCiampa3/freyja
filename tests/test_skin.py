"""Body mesh brief 1, Part A: MakeHuman's rig weights (T1), the bone map (T2) and the skin file (T3). Offline."""
import hashlib
import json
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
WEIGHTS = REPO / "data/makehuman/default_weights.mhw"
MANIFEST = REPO / "data/makehuman/mhm_sources.json"
BASE_VERTICES = 19158  # base.obj's vertex count: the 13,380 body vertices and MakeHuman's helper geometry


# -- T1: the weights


def test_weights_match_their_pin():
    man = json.loads(MANIFEST.read_text(encoding="utf-8"))
    rec = man["rig_weights"]
    assert rec["repo_path"] == "makehuman/data/rigs/default_weights.mhw"
    assert rec["committed_as"] == "data/makehuman/default_weights.mhw"
    b = WEIGHTS.read_bytes()
    assert hashlib.sha256(b).hexdigest() == rec["sha256"] and len(b) == rec["bytes"]


def test_weights_parse_and_say_cc0():
    w = json.loads(WEIGHTS.read_text(encoding="utf-8"))
    assert w["license"] == "CC0"
    assert "Data Collection AB" in w["copyright"]
    assert isinstance(w["weights"], dict) and len(w["weights"]) > 20


def test_conventions_call_the_weights_imported():
    import sys
    sys.path.insert(0, str(REPO))
    from tools.ui import repo
    rows = repo.kind_table((REPO / "CONVENTIONS.md").read_text(encoding="utf-8"))
    first = next(r for r in rows if any(repo.glob_match(p, "data/makehuman/default_weights.mhw") for p in r["patterns"]))
    assert first["kind"] == "imported"


def test_every_weight_names_a_base_obj_vertex_and_a_weight_in_0_1():
    w = json.loads(WEIGHTS.read_text(encoding="utf-8"))["weights"]
    for bone, pairs in w.items():
        for v, x in pairs:
            assert isinstance(v, int) and 0 <= v < BASE_VERTICES, (bone, v)
            assert 0.0 < x <= 1.0, (bone, v, x)


# -- T2: the bone map (G-A1)

import copy  # noqa: E402
import sys  # noqa: E402

import pytest  # noqa: E402

sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO))
from envelope import skin  # noqa: E402

MODEL_BODIES = ["pelvis", "thigh_right", "shank_right", "foot_right", "toe_right", "thigh_left", "shank_left", "foot_left", "toe_left", "abdomen",
                "thorax", "upper_arm_right", "forearm_right", "hand_right", "upper_arm_left", "forearm_left", "hand_left", "head_and_neck"]


@pytest.fixture(scope="module")
def weights():
    return json.loads(WEIGHTS.read_text(encoding="utf-8"))["weights"]


@pytest.fixture(scope="module")
def skin_map():
    return skin.load_map(skin.MAP)


def test_the_model_has_the_bodies_this_file_names():
    assert skin.model_bodies(skin.MODEL) == MODEL_BODIES


def test_g_a1_every_body_weighting_bone_is_in_exactly_one_body_and_every_body_has_a_bone(skin_map, weights):
    assert skin.map_problems(skin_map, weights, MODEL_BODIES) == []
    b2b = skin.bone_bodies(skin_map)
    body_bones = {b for b, pairs in weights.items() if any(v < skin.BODY_VERTICES for v, _ in pairs)}
    assert set(b2b) == body_bones and len(body_bones) == 124
    assert set(b2b.values()) == set(MODEL_BODIES)
    assert b2b["clavicle.R"] == "thorax" and b2b["upperarm01.L"] == "upper_arm_left" and b2b["toe1-1.R"] == "toe_right"


def test_g_a1_fails_on_a_map_with_a_bone_removed(skin_map, weights):
    m = copy.deepcopy(skin_map)
    m["bilateral"]["thigh"].remove("upperleg02")
    probs = skin.map_problems(m, weights, MODEL_BODIES)
    assert any("upperleg02.L" in p for p in probs) and any("upperleg02.R" in p for p in probs)


def test_g_a1_fails_on_a_map_with_a_bone_listed_twice(skin_map, weights):
    m = copy.deepcopy(skin_map)
    m["midline"]["abdomen"].append("spine03")
    assert any("spine03" in p and "twice" in p for p in skin.map_problems(m, weights, MODEL_BODIES))


def test_g_a1_fails_on_a_bone_the_weights_do_not_have_and_on_an_unknown_body(skin_map, weights):
    m = copy.deepcopy(skin_map)
    m["midline"]["thorax"].append("spine99")
    m["bilateral"]["tail"] = ["foot"]
    del m["bilateral"]["foot"]
    probs = skin.map_problems(m, weights, MODEL_BODIES)
    assert any("spine99" in p for p in probs) and any("tail_left" in p for p in probs) and any("foot_right" in p and "no bone" in p for p in probs)


def test_the_spine_bones_sit_where_their_weighted_centroids_put_them(skin_map, weights):
    """T2's spine rule, on the live mesh-posture LJC and TJC: a joint move that carries a centroid across a plane turns this red, and the map
    is then changed by hand (memo 127 lists the margins; spine03 is 1.4 mm above TJC)."""
    placed = skin.spine_placement(weights, skin.workbench_mesh(skin.MESH), skin.joint_points(skin.PARAMS))
    b2b = skin.bone_bodies(skin_map)
    assert {b: b2b[b] for b in placed} == {b: placed[b]["body"] for b in placed}
    assert sorted(placed) == ["spine01", "spine02", "spine03", "spine04", "spine05"]
