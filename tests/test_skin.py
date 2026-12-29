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


# -- T3: the rest bake and the skin file (G-A2 to G-A5, G-A7)

import numpy as np  # noqa: E402

OUT = REPO / "sim/models/freyja_skin.json"
DISPLAY_TOL_M = 1e-5   # 0.01 mm: chosen for display, three orders below what is visible (the workbench brief's G-B4); both sides are float64
QUAT_TOL = 1e-9
WEIGHT_SUM_TOL = 1e-6  # the file rounds weights to 1e-6 and puts the remainder on the largest, so a vertex's sum is 1 to that rounding
# point -> (the body whose proximal joint it is, the body on its other side, the model joint at that centre, right side)
JOINTS = {"ljc": ("abdomen", "pelvis", "lsj_fe"), "tjc": ("thorax", "abdomen", "tj_fe"), "cjc": ("head_and_neck", "thorax", "cj_fe"),
          "hjc": ("thigh", "pelvis", "hip_fe"), "kjc": ("shank", "thigh", "knee"), "ajc": ("foot", "shank", "ankle_pdflex"),
          "sjc": ("upper_arm", "thorax", "shoulder_fe"), "ejc": ("forearm", "upper_arm", "elbow"), "wjc": ("hand", "forearm", "wrist")}
MIDLINE = {"pelvis", "abdomen", "thorax", "head_and_neck"}


@pytest.fixture(scope="module")
def built():
    return skin.build()


@pytest.fixture(scope="module")
def mj():
    import mujoco
    m = mujoco.MjModel.from_xml_path(str(skin.MODEL))
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    return mujoco, m, d


def _name(body, side):
    return body if body in MIDLINE else f"{body}_{side}"


def _joint(joint, side, midline):
    return joint if midline else f"{joint}_{side}"


def test_g_a2_v3_has_the_base_topology_and_the_file_counts_the_helper_weights_it_dropped(built, weights):
    assert meshio_difference() is None
    helper = sum(1 for pairs in weights.values() for v, _ in pairs if v >= skin.BODY_VERTICES)
    assert built["report"]["helper_weight_entries_dropped"] == helper > 0
    assert built["vertices"] == skin.BODY_VERTICES and len(built["rest_m"]) == 3 * skin.BODY_VERTICES


def meshio_difference():
    from envelope import meshio
    return meshio.topology_difference(REPO / "data/makehuman/freyja-body-v4.obj", REPO / "data/makehuman/base.obj")


def test_g_a3_every_vertex_has_one_to_four_influences_summing_to_one(built):
    idx = np.array(built["skin_index"]).reshape(-1, 4)
    w = np.array(built["skin_weight"]).reshape(-1, 4)
    n_inf = (w > 0).sum(1)
    assert n_inf.min() >= 1 and n_inf.max() <= 4
    assert np.abs(w.sum(1) - 1).max() <= WEIGHT_SUM_TOL
    assert idx.min() >= 0 and idx.max() < len(built["bodies"])
    rep = built["report"]
    assert {"vertices_capped", "largest_weight_dropped", "raw_sum_min", "raw_sum_max", "raw_sum_outside_1e-3"} <= set(rep)
    # The file's own sums, with a 1e-9 margin over the band: 216 vertices. The T1 commit's 1697 counted the sums that land exactly on
    # 1 +- 1e-3 (3-decimal weights), which the order of addition decides (memo 127, my mistakes).
    assert rep["raw_sum_outside_1e-3"] == 216
    assert rep["raw_sum_min"] == pytest.approx(0.954) and rep["raw_sum_max"] == pytest.approx(1.063)


def test_g_a4_each_joint_point_maps_onto_its_model_joint_from_both_bodies_that_share_it(mj):
    mujoco, m, d = mj
    maps = skin.rest_maps(skin.joint_points(skin.PARAMS))
    pts = skin.joint_points(skin.PARAMS)
    checked = 0
    for p, (distal, proximal, joint) in JOINTS.items():
        sides = [("right", "mesh")] + ([("left", "mesh_l")] if "mesh_l" in pts[p] else [])
        for side, key in sides:
            mid = distal in MIDLINE
            anchor = d.xanchor[mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, _joint(joint, side, mid))]
            x = skin.to_model_m(pts[p][key])
            for body in (distal, proximal):
                got = maps[_name(body, side)].apply(x)[0]
                assert np.linalg.norm(got - anchor) <= DISPLAY_TOL_M, (p, side, body, np.linalg.norm(got - anchor))
            checked += 1
    assert checked == 15


def test_g_a5_the_binds_are_the_model_body_poses_at_qpos0(built, mj):
    mujoco, m, d = mj
    assert [b["name"] for b in built["bodies"]] == [mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i) for i in range(1, m.nbody)]
    for i, b in enumerate(built["bodies"], start=1):
        assert np.linalg.norm(np.array(b["bind_m"]) - d.xpos[i]) <= DISPLAY_TOL_M, b["name"]
        assert np.abs(d.xquat[i] - [1, 0, 0, 0]).max() <= QUAT_TOL, b["name"]          # the binds carry no rotation: the model has none at q = 0


def test_the_rest_mesh_is_the_weighted_rest_maps_of_the_workbench_mesh(built):
    V = skin.to_model_m(skin.workbench_mesh(skin.MESH))
    maps = skin.rest_maps(skin.joint_points(skin.PARAMS))
    names = [b["name"] for b in built["bodies"]]
    idx = np.array(built["skin_index"]).reshape(-1, 4)
    w = np.array(built["skin_weight"]).reshape(-1, 4)
    rest = np.array(built["rest_m"]).reshape(-1, 3)
    for v in (0, 4000, 9000, 13379):
        want = sum(w[v, j] * maps[names[idx[v, j]]].apply(V[v])[0] for j in range(4) if w[v, j] > 0)
        assert np.linalg.norm(rest[v] - want) <= 2e-6                                     # rest_m is rounded to 1e-6 m per component


def test_g_a7_two_builds_are_byte_identical_and_the_committed_file_is_a_fresh_build(built):
    text = skin.dumps(built)
    assert skin.dumps(skin.build()) == text
    assert OUT.exists(), "run `fy envelope skin`"
    committed = OUT.read_text(encoding="utf-8")
    if committed != text:
        from testkit import differences_from_committed
        assert differences_from_committed(OUT, text) == []
    assert len(text.encode()) < 5 * 1024 * 1024
    assert text.endswith("\n") and "\r" not in text


def test_g_a7_a_changed_input_is_named_stale(built):
    assert skin.stale_inputs(built) == []
    doc = dict(built, input_files=dict(built["input_files"]))
    doc["input_files"]["cad/workbench/params.json"] = "0" * 12
    assert skin.stale_inputs(doc) == ["cad/workbench/params.json"]
    assert set(built["input_files"]) == {"cad/workbench/mesh/freyja-body-v4-workbench.obj", "cad/workbench/params.json",
                                         "data/makehuman/default_weights.mhw", "data/makehuman/skin_map.yaml", "sim/models/freyja.xml"}
    import hashlib
    assert built["model_sha256"] == hashlib.sha256(skin.MODEL.read_bytes()).hexdigest()


def test_the_shoulder_ramp_is_zero_on_the_midline_full_at_each_sjc_and_its_size_is_reported(built):
    """Joe, 2026-12-16 (memo 127): the thorax's map carries a lateral ramp so that it sends each sculpt SJC onto the model's; the size is the
    sculpt-against-model shoulder mismatch, reported for Joe's audit of the sheet and the model."""
    pts = skin.joint_points(skin.PARAMS)
    maps = skin.rest_maps(pts)
    plain = skin.rest_maps(pts, shoulder_ramp=False)["thorax"]
    mid = skin.to_model_m(np.array([pts["tjc"]["mesh"], pts["cjc"]["mesh"], (pts["tjc"]["mesh"] + pts["cjc"]["mesh"]) / 2]))
    assert np.abs(maps["thorax"].apply(mid) - plain.apply(mid)).max() == 0.0
    ramp = built["report"]["shoulder_ramp_mm"]
    for side in ("right", "left"):                                              # 41.8 forward and 9.2 up until memo 172b took the joint from the bones
        assert max(abs(c) for c in ramp[side]) < 0.1
    half = skin.to_model_m(pts["sjc"]["mesh"] * np.array([1.0, 1.0, 0.5]))      # halfway out to the right shoulder: half the shift
    assert (maps["thorax"].apply(half) - plain.apply(half))[0] * 1000 == pytest.approx(np.array(ramp["right"]) / 2, abs=1e-3)  # the report rounds to 1e-3 mm


def test_fy_envelope_skin_check_says_current_and_exits_0():
    lines = []
    assert skin.run(REPO, check=True, out=lines.append) == 0
    assert lines == ["fy envelope skin: sim/models/freyja_skin.json is current"]


def test_the_pre_commit_hook_rebuilds_the_skin_after_the_workbench_params():
    hook = (REPO / ".githooks/pre-commit").read_text(encoding="utf-8")
    assert hook.index("tools/fy cad workbench") < hook.index("tools/fy envelope skin") < hook.index("git add -- sim/models/freyja_skin.json")


def test_the_pelvis_fit_is_rigid_and_exact_on_its_three_points(built):
    assert built["report"]["pelvis_fit_residual_mm"] <= 0.01
