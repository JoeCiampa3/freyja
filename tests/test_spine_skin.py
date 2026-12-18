"""Spine model brief 1, T2: the body skin's spine split (tools/envelope/skin.py, `spine-skin/1`, data/skeleton/spine_skin.json): one weight
set over the fitted vertebrae T1 .. L5 and the pelvis, bound in the sculpt posture. Gates G4 (shared weights) and G5 (the weights). The rule
tests use synthetic inputs; the file tests read the committed file, and the rebuild skips where the gitignored meshes are absent."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import skin as sk  # noqa: E402
from skeleton import spine_model as sm  # noqa: E402

MESHES = all((ROOT / sk._rel(p)).exists() for p in sk.BONE_MESHES)
needs_meshes = pytest.mark.skipif(not MESHES, reason="the fitted skeleton meshes (gitignored) are absent")


@pytest.fixture(scope="module")
def doc():
    return json.loads((ROOT / "data/skeleton/spine_skin.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def model():
    return sm.load(ROOT)


def _iw(doc):
    k = doc["influences"]
    return np.array(doc["skin_index"]).reshape(-1, k), np.array(doc["skin_weight"]).reshape(-1, k)


# -- the rules on synthetic inputs


def test_the_height_split_puts_a_vertex_between_its_two_knots_linearly_and_clamps_the_ends():
    knots = np.array([100.0, 80.0, 50.0, 40.0])
    i0, i1, w1 = sk.curve_split(np.array([120.0, 100.0, 90.0, 80.0, 65.0, 41.0, 40.0, 10.0]), knots)
    assert i0.tolist() == [0, 0, 0, 1, 1, 2, 2, 2] and (i1 - i0 == 1).all()
    assert w1.tolist() == pytest.approx([0.0, 0.0, 0.5, 0.0, 0.5, 0.9, 1.0, 1.0])


def test_bone_names_sort_into_ribs_cartilages_sternum_and_other():
    assert sk.bone_class("right_ninth_rib") == ("rib", 9) and sk.bone_class("left_first_rib") == ("rib", 1)
    assert sk.bone_class("left_seventh_costal_cartilage") == ("cartilage", 7)
    assert sk.bone_class("body_of_sternum") == ("sternum", None) and sk.bone_class("xiphoid_process") == ("sternum", None)
    assert sk.bone_class("ninth_thoracic_vertebra") == ("other", None) and sk.bone_class("right_scapula") == ("other", None)


def _toy_model():
    return {"vertebrae": [{"name": "T1", "body_centre_mm": [0, 300, 0]}, {"name": "T2", "body_centre_mm": [0, 200, 0]}], "base": "pelvis",
            "levels": [{"name": "T1/2", "centre_mm": [0, 250, 0]}, {"name": "L5/S1", "centre_mm": [0, 100, 0]}]}


def test_the_split_rules_on_a_toy_body():
    """Vertex 0 at 250 (between T1 300 and T2 200) on spine02; vertex 1 on the cage over rib 2 with spine01; vertex 2 on a leg bone; vertex 3
    on the head and an arm; vertex 4 below the pelvis knot (100) on spine05."""
    V = np.array([[0, 250, 0], [0, 260, 0], [0, 50, 0], [0, 400, 0], [0, 90, 0]], float)
    weights = {"spine02": [[0, 1.0]], "spine01": [[1, 0.6]], "clavicle.L": [[1, 0.4]], "upperleg01.L": [[2, 1.0]],
               "head": [[3, 0.5]], "upperarm01.R": [[3, 0.5]], "spine05": [[4, 1.0]]}
    b2b = {"spine02": "thorax", "spine01": "thorax", "clavicle.L": "thorax", "upperleg01.L": "thigh_left", "head": "head_and_neck",
           "upperarm01.R": "upper_arm_right", "spine05": "pelvis"}
    cage = np.array([0, 2, 0, 0, 0])
    W, names = sk.spine_bone_weights(weights, b2b, V, _toy_model(), cage)
    assert names == ["T1", "T2", "pelvis"]
    assert np.allclose(W, [[0.5, 0.5, 0], [0, 1.0, 0], [0, 0, 1.0], [1.0, 0, 0], [0, 0, 1.0]], atol=1e-12)


def test_a_bone_with_no_rule_is_an_error_not_a_silent_drop():
    with pytest.raises(sk.SkinError, match="no rule"):
        sk.spine_bone_weights({"tail": [[0, 1.0]]}, {"tail": "tail_body"}, np.zeros((1, 3)), _toy_model(), np.zeros(1, int))


# -- G5: the committed weights


def test_g5_every_vertex_has_one_to_four_influences_summing_to_1_within_1e_6(doc):
    idx, w = _iw(doc)
    assert doc["schema"] == "spine-skin/1" and doc["vertices"] == sk.BODY_VERTICES == len(w) and doc["influences"] == 4
    n = (w > 0).sum(1)
    assert n.min() >= 1 and n.max() <= 4
    assert np.abs(w.sum(1) - 1.0).max() <= 1e-6
    assert (w >= 0).all() and ((w > 0) | (idx == 0)).all()
    assert doc["bones"] == sm.VERTEBRAE + ["pelvis"] and idx.max() < len(doc["bones"])


def test_g5_the_rules_hold_on_the_real_body(doc):
    """Legs ride the pelvis; the head rides T1; on-cage vertices put their thorax weights on their rib's level."""
    idx, w = _iw(doc)
    weights = json.loads((ROOT / sk._rel(sk.WEIGHTS)).read_text(encoding="utf-8"))["weights"]
    b2b = sk.bone_bodies(sk.load_map(sk.MAP))
    only = {}
    for bone, pairs in weights.items():
        for v, x in pairs:
            if v < sk.BODY_VERTICES:
                only.setdefault(int(v), set()).add(b2b.get(bone, "?"))
    leg = [v for v, b in only.items() if b and all(x.startswith(("thigh", "shank", "foot", "toe")) for x in b)]
    head = [v for v, b in only.items() if b == {"head_and_neck"}]
    pel, t1 = doc["bones"].index("pelvis"), doc["bones"].index("T1")
    assert len(leg) > 1000 and all(idx[v, 0] == pel and w[v, 0] == 1.0 for v in leg)
    assert len(head) > 500 and all(idx[v, 0] == t1 and w[v, 0] == 1.0 for v in head)
    rep = doc["report"]
    assert rep["vertices_on_ribcage"] > 500 and set(rep["vertices_per_bone_dominant"]) == set(doc["bones"])
    assert all(rep["vertices_per_bone_dominant"][b] > 0 for b in sm.VERTEBRAE)


# -- G4: one weight set for both variants


def test_g4_identical_per_level_angles_give_equal_skins_within_0_001_mm(doc, model):
    """The machine's chain with its pivots put back on the disc centres, at machine-possible angles (pivots bend, T8/9 twists), against the
    human's chain at the same per-level angles: one weight set, so the skins agree."""
    idx, w = _iw(doc)
    rest = sk.workbench_mesh(ROOT / sk._rel(sk.MESH))
    same = json.loads(json.dumps(model))
    for L in same["levels"]:
        if L["machine"]["kind"] == "pivot":
            L["machine"]["pivot_mm"] = L["centre_mm"]
    rng = np.random.default_rng(130)
    ang = {L: {"fe": 0.0, "lb": 0.0, "ar": 0.0} for L in sm.LEVELS}
    for L in sm.PIVOTS:
        ang[L]["fe"], ang[L]["lb"] = rng.uniform(-6, 9), rng.uniform(-4, 4)
    tw = same["machine"]["twist"]
    # the human turns T8/9 about its disc normal, the machine about the twist axis: give the human level that axis so the two match
    lv8 = next(L for L in same["levels"] if L["name"] == sm.TWIST_LEVEL)
    tw["axis_point_mm"], tw["axis_dir"] = lv8["centre_mm"], lv8["frame"]["n"]
    ang[sm.TWIST_LEVEL]["ar"] = 20.0
    Xm = sm.pose_machine(same, ang)
    js = {L["name"]: sm.about(L["centre_mm"], sm.level_turn(L["frame"], **ang[L["name"]])) for L in same["levels"]}
    Xh = sm.chain(same, js)
    order = doc["bones"]
    Vm = sk.spine_lbs(rest, idx, w, [Xm[b] for b in order])
    Vh = sk.spine_lbs(rest, idx, w, [Xh[b] for b in order])
    d = np.linalg.norm(Vm - Vh, axis=1).max()
    print(f"G4: largest skin difference at identical per-level angles {d:.2e} mm")
    assert d <= 0.001


def test_g4_the_bind_pose_is_the_rest_mesh(doc):
    idx, w = _iw(doc)
    rest = sk.workbench_mesh(ROOT / sk._rel(sk.MESH))
    V = sk.spine_lbs(rest, idx, w, [np.eye(4)] * len(doc["bones"]))
    assert np.abs(V - rest).max() <= 1e-9


# -- the file


@needs_meshes
def test_the_committed_spine_skin_is_what_the_build_writes_and_two_builds_agree():
    a, b = sk.dumps(sk.build_spine(ROOT)), sk.dumps(sk.build_spine(ROOT))
    assert a == b
    assert a == (ROOT / "data/skeleton/spine_skin.json").read_text(encoding="utf-8"), "spine_skin.json is stale: run `fy skeleton spine-model`"


def test_the_spine_skin_names_its_inputs_and_carries_no_vertices(doc):
    assert set(doc["input_files"]) >= {"data/skeleton/spine_model.json", "data/makehuman/default_weights.mhw", "data/makehuman/skin_map.yaml",
                                       "cad/workbench/mesh/freyja-body-v3-workbench.obj"}
    assert "rest_m" not in doc and "vertices_mm" not in doc and "triangles" not in doc
    moved = [k for k in sm.stale_inputs(doc, ROOT) if (ROOT / k).exists()]
    assert moved == [], moved


def test_fy_skeleton_spine_model_also_writes_and_checks_the_spine_skin():
    from skeleton import cli as sk_cli
    said = []
    code = sk_cli.main(["spine-model", "--check", "--root", str(ROOT)], out=said.append)
    assert any(s.startswith("fy skeleton spine-model: data/skeleton/spine_skin.json is") for s in said), said
    assert code == (0 if MESHES else 1)
