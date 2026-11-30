"""
Hinge axes as addresses (docs/briefs/ariadne/upper-arm-characterization-brief.md, Amendment 4, T10a; gates G-T1 to G-T3). `fy thread build` writes into
each joint's derived document a `hinge_axes` mapping: for every bound hinge, its axis as sim/models/freyja.xml gives it in its body's frame (normalised;
a residual above 1e-12 is reported) and its clinical factor from checks/joint_polarity.yaml, measured by that file's probe as tools/envelope/foreign
measures it. The address is `thread/derived/<joint>.json#/hinge_axes/<hinge>` (Joe's ruling, 2026-11-29: the brief's `jnt.elbow#/...` names the
authored record, which holds no axes).

    python -m pytest tests/test_thread_hinge_axes.py
"""
import math
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
import yaml

from thread_help import REPO, codes, make_root  # noqa: F401  (thread_help puts tools/ on sys.path)

from thread import addr, build  # noqa: E402
from thread import store as st  # noqa: E402

ELBOW = "thread/derived/jnt.elbow.json#/hinge_axes/elbow_right"
UNIT_TOL = 1e-12                  # the brief's: an axis not unit to 1e-12 has its residual reported


@pytest.fixture(scope="module")
def real():
    return build.build_root(REPO)


def _xml_axes(data: bytes) -> dict:
    """An independent read of every hinge's axis attribute (MuJoCo's default 0 0 1 when absent)."""
    out = {}
    for j in ET.fromstring(data).iter("joint"):
        if j.get("name") and j.get("type", "hinge") == "hinge":
            out[j.get("name")] = [float(x) for x in j.get("axis", "0 0 1").split()]
    return out


# ---- G-T1 ----------------------------------------------------------------------------------------------------------------------------------

def test_gt1_every_joint_lists_hinge_axes_for_exactly_its_bound_hinges(real):
    joints = [id for id, d in real.core.items() if d["kind"] == "joint"]
    assert joints and sorted(joints) == sorted(p.stem for p in (REPO / st.RECORDS_DIR).glob("jnt.*.yaml"))
    for id in joints:
        d = real.core[id]
        assert sorted(d["hinge_axes"]) == d["bound_hinges"], id
    assert not any("hinge_axes" in d for d in real.core.values() if d["kind"] != "joint")


def test_gt1_each_axis_is_the_models_attribute_normalised(real):
    xml = _xml_axes((REPO / st.MODEL_PATH).read_bytes())
    n = 0
    for id, d in real.core.items():
        for h, e in d.get("hinge_axes", {}).items():
            a = xml[h]
            norm = math.sqrt(sum(x * x for x in a))
            assert e["axis"] == pytest.approx([x / norm for x in a], abs=1e-15), h
            assert abs(math.sqrt(sum(x * x for x in e["axis"])) - 1.0) <= UNIT_TOL
            n += 1
    assert n == len(xml)                    # every hinge of the model is bound by one joint (the build warns otherwise)


def test_gt1_the_elbow_address_resolves_to_memo_74s_axis_with_factor_plus_one(real):
    ok, v = real.resolve(ELBOW)
    assert ok and v == {"axis": [0.0, -1.0, 0.0], "clinical_factor": 1}


def test_gt1_every_clinical_factor_equals_foreigns_mujoco_probe(real):
    pytest.importorskip("mujoco")
    from envelope import foreign
    model = foreign.load_model(REPO / st.MODEL_PATH)
    got = {h: e["clinical_factor"] for d in real.core.values() for h, e in d.get("hinge_axes", {}).items()}
    assert len(got) == len(_xml_axes((REPO / st.MODEL_PATH).read_bytes()))
    for h, f in sorted(got.items()):
        assert f == foreign.clinical_factor(model, h), h


def test_the_joint_documents_depend_on_their_polarity_rows(real):
    srcs = real.sources["thread/derived/jnt.elbow.json"]
    assert "checks/joint_polarity.yaml#/joints/elbow_right" in srcs and "checks/joint_polarity.yaml#/angle_rad" in srcs
    assert f"{st.MODEL_PATH}#" in srcs


def test_the_real_build_has_no_errors_and_no_warnings(real):
    assert real.errors == [] and real.warnings == []


# ---- the reported cases --------------------------------------------------------------------------------------------------------------------

def _root_with(tmp_path, model_edit=None, polarity=None):
    root = make_root(tmp_path / "root")
    m = root / st.MODEL_PATH
    if model_edit:
        m.write_text(model_edit(m.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    if polarity is not None:
        p = root / "checks" / "joint_polarity.yaml"
        p.write_text(yaml.safe_dump(polarity(yaml.safe_load(p.read_text(encoding="utf-8")))), encoding="utf-8", newline="\n")
    return root


def test_the_base_fixture_builds_hinge_axes_with_no_warnings(tmp_path):
    b = build.build_root(_root_with(tmp_path))
    assert b.errors == [] and b.warnings == []
    assert b.core["jnt.knee"]["hinge_axes"] == {"knee_left": {"axis": [0.0, 1.0, 0.0], "clinical_factor": 1},
                                                "knee_right": {"axis": [0.0, 1.0, 0.0], "clinical_factor": 1}}


def test_a_non_unit_axis_is_normalised_and_its_residual_reported(tmp_path):
    root = _root_with(tmp_path, lambda t: t.replace('name="knee_right" type="hinge" axis="0 1 0"', 'name="knee_right" type="hinge" axis="0 2 0"'))
    b = build.build_root(root)
    assert b.core["jnt.knee"]["hinge_axes"]["knee_right"]["axis"] == [0.0, 1.0, 0.0]
    w = [i for i in b.warnings if i.code == "hinge-axis-norm"]
    assert len(w) == 1 and "knee_right" in w[0].message and "residual 1" in w[0].message


def test_a_hinge_without_a_polarity_row_has_no_factor_and_is_warned(tmp_path):
    root = _root_with(tmp_path, polarity=lambda d: {**d, "joints": {k: v for k, v in d["joints"].items() if k != "knee_left"}})
    b = build.build_root(root)
    assert b.core["jnt.knee"]["hinge_axes"]["knee_left"]["clinical_factor"] is None
    assert [i.code for i in b.warnings] == ["hinge-polarity"] and "knee_left" in b.warnings[0].message


def test_a_probe_that_moves_under_a_millimetre_has_no_factor_and_is_warned(tmp_path):
    root = _root_with(tmp_path, polarity=lambda d: {**d, "joints": {**d["joints"], "knee_left": {**d["joints"]["knee_left"], "probe": [0, 0, -0.005]}}})
    b = build.build_root(root)
    assert b.core["jnt.knee"]["hinge_axes"]["knee_left"]["clinical_factor"] is None
    assert [i.code for i in b.warnings] == ["hinge-polarity"] and "1 mm" in b.warnings[0].message


def test_a_rotated_body_leaves_the_factor_unmeasured_and_is_warned(tmp_path):
    root = _root_with(tmp_path, lambda t: t.replace('<body name="shank_left">', '<body name="shank_left" quat="0.7071068 0 0 0.7071068">'))
    b = build.build_root(root)
    assert b.core["jnt.knee"]["hinge_axes"]["knee_left"]["clinical_factor"] is None
    assert [i.code for i in b.warnings] == ["hinge-polarity"] and "rotated" in b.warnings[0].message


def test_a_flipped_polarity_sign_flips_the_factor(tmp_path):
    root = _root_with(tmp_path, polarity=lambda d: {**d, "joints": {**d["joints"], "knee_left": {**d["joints"]["knee_left"], "sign": -d["joints"]["knee_left"]["sign"]}}})
    assert build.build_root(root).core["jnt.knee"]["hinge_axes"]["knee_left"]["clinical_factor"] == -1


def test_the_anchor_of_an_offset_hinge_enters_the_probe(tmp_path):
    """lsj_fe's probe in the real file is the body origin, and its anchor sits 0.127 m below it: without the anchor the probe would not move."""
    real = build.build_root(REPO)
    assert real.core["jnt.lumbosacral"]["hinge_axes"]["lsj_fe"]["clinical_factor"] == 1


# ---- G-T3 ----------------------------------------------------------------------------------------------------------------------------------

def test_gt3_a_flipped_elbow_axis_moves_the_address_hash():
    s = st.load(REPO)
    before = build.Build(s).address_hash(ELBOW)
    e = s.edited()
    data = (REPO / st.MODEL_PATH).read_text(encoding="utf-8")
    flipped = data.replace('name="elbow_right" type="hinge" axis="0 -1 0"', 'name="elbow_right" type="hinge" axis="0 1 0"')
    assert flipped != data
    e.model = st.Model.parse(flipped.encode("utf-8"))
    b = build.Build(e)
    assert b.resolve(ELBOW) == (True, {"axis": [0.0, 1.0, 0.0], "clinical_factor": -1})
    assert b.address_hash(ELBOW) != before
    # the left elbow and every other hinge keep their hashes
    assert b.address_hash("thread/derived/jnt.elbow.json#/hinge_axes/elbow_left") == build.Build(s).address_hash("thread/derived/jnt.elbow.json#/hinge_axes/elbow_left")
    assert addr.hash_value(b.core["jnt.hip"]["hinge_axes"]) == addr.hash_value(build.Build(s).core["jnt.hip"]["hinge_axes"])


def test_the_dossier_shows_the_hinge_axes_as_derived_not_authored(real):
    text = real.outputs["thread/dossiers/jnt.elbow.md"].decode("utf-8")
    assert "Hinge axes (the model's" in text and "`elbow_right` (0, -1, 0), clinical factor +1" in text
    assert "- hinge_axes:" not in text
