"""
Thread viewer brief 1, T17: body poses and the body API (tools/thread/store.Model carries each body's pos and quat as written; tools/ui/body.py
composes the world poses at q = 0 and the hinge anchors; GET /api/body).

Gates:
- G-C7: each body's world position and orientation at q = 0, composed from the XML, equals MuJoCo's xpos and xquat at qpos0 within 1e-9 m and
  1e-9; each hinge anchor equals xanchor within the same tolerance. This test imports mujoco; tools/ui and tools/thread do not.
- G-C9: interface frames are converted from the CAD frame only through registry.isb_to_segment, called by the server; tools/ui holds no
  rotation literal for it, and the frames shown equal the function's output.

Run from the repo root:
    python -m pytest tests/test_ui_body.py
"""
import json
import re

import numpy as np
import pytest
from rmhelp import REPO
from test_ui_graph import HOST, app_for

from envelope import registry
from thread import build
from thread import store as st

TOL = 1e-9


@pytest.fixture(scope="module")
def body():
    r = app_for(REPO).handle("GET", "/api/body", HOST)
    assert r.status == 200, r.body[:300]
    return json.loads(r.body)


def test_the_model_reader_carries_pos_and_quat_as_written():
    xml = (b'<mujoco><worldbody><body name="a" pos="1 2 3"><body name="b" quat="0.7071 0 0.7071 0"><body name="c" euler="0 90 0"/></body>'
           b'</body><body name="d"/></worldbody></mujoco>')
    m = st.Model.parse(xml)
    assert m.pos == {"a": (1.0, 2.0, 3.0), "b": (0.0, 0.0, 0.0), "c": (0.0, 0.0, 0.0), "d": (0.0, 0.0, 0.0)}
    assert m.quat == {"a": (1.0, 0.0, 0.0, 0.0), "b": (0.7071, 0.0, 0.7071, 0.0), "c": (1.0, 0.0, 0.0, 0.0), "d": (1.0, 0.0, 0.0, 0.0)}
    assert m.orientation_forms == {"b": "quat", "c": "euler"}  # any form other than quat is reported by the body API, never converted
    real = st.Model.parse((REPO / st.MODEL_PATH).read_bytes())
    assert real.orientation_forms == {} and len(real.pos) == len(real.bodies) == 18  # memo 77 T0: no orientation attribute in the model


def test_g_c7_world_poses_and_anchors_equal_mujocos(body):
    mujoco = pytest.importorskip("mujoco")
    m = mujoco.MjModel.from_xml_path(str(REPO / st.MODEL_PATH))
    d = mujoco.MjData(m)
    d.qpos[:] = m.qpos0
    mujoco.mj_kinematics(m, d)
    worst_p = worst_q = worst_a = 0.0
    names = {mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_BODY, i): i for i in range(1, m.nbody)}
    assert sorted(b["name"] for b in body["bodies"]) == sorted(names)
    for b in body["bodies"]:
        i = names[b["name"]]
        worst_p = max(worst_p, float(np.abs(np.array(b["world_pos"]) - d.xpos[i]).max()))
        q = np.array(b["world_quat"])
        worst_q = max(worst_q, float(min(np.abs(q - d.xquat[i]).max(), np.abs(q + d.xquat[i]).max())))
    hinges = {h["name"]: h for j in body["joints"] for h in j["hinges"]} | {h["name"]: h for h in body["other_hinges"]}
    for k in range(m.njnt):
        if m.jnt_type[k] != mujoco.mjtJoint.mjJNT_HINGE:
            continue
        name = mujoco.mj_id2name(m, mujoco.mjtObj.mjOBJ_JOINT, k)
        worst_a = max(worst_a, float(np.abs(np.array(hinges[name]["anchor_world"]) - d.xanchor[k]).max()))
        assert np.allclose(hinges[name]["axis_world"], d.xaxis[k], atol=TOL), name
    print(f"G-C7: {len(body['bodies'])} bodies, {len(hinges)} hinges; worst |xpos| {worst_p:.2e} m, |xquat| {worst_q:.2e}, |xanchor| {worst_a:.2e} m")
    assert worst_p <= TOL and worst_q <= TOL and worst_a <= TOL


def test_the_composition_with_rotations_equals_mujocos():
    """The real model has no rotated body (memo 77 T0), so G-C7 there exercises no rotation; this model nests quats and offset hinges."""
    mujoco = pytest.importorskip("mujoco")
    from ui import body as uibody
    xml = ('<mujoco><worldbody><body name="a" pos="0.1 -0.2 0.9" quat="0.9 0.1 -0.3 0.2"><joint name="ja" type="hinge" pos="0.01 0.02 0.03" axis="1 2 3"/>'
           '<geom size="0.01"/><body name="b" pos="0 0.05 -0.3" quat="0.5 0.5 -0.5 0.5"><joint name="jb" type="hinge" axis="0 -1 0" pos="0 0 -0.1"/><geom size="0.01"/>'
           '<body name="c" pos="0.02 0 -0.25"><joint name="jc" type="hinge" axis="0 0 1"/><geom size="0.01"/></body></body></body></worldbody></mujoco>')
    m = mujoco.MjModel.from_xml_string(xml)
    d = mujoco.MjData(m)
    mujoco.mj_kinematics(m, d)
    model = st.Model.parse(xml.encode())
    poses = uibody.world_poses(model)
    for name, (p, q) in poses.items():
        i = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_BODY, name)
        assert np.abs(np.array(p) - d.xpos[i]).max() <= TOL and min(np.abs(np.array(q) - d.xquat[i]).max(), np.abs(np.array(q) + d.xquat[i]).max()) <= TOL, name
    for j in ("ja", "jb", "jc"):
        k = mujoco.mj_name2id(m, mujoco.mjtObj.mjOBJ_JOINT, j)
        h = uibody.hinge_doc(model, poses, j)
        assert np.abs(np.array(h["anchor_world"]) - d.xanchor[k]).max() <= TOL and np.abs(np.array(h["axis_world"]) - d.xaxis[k]).max() <= TOL, j


def test_the_api_carries_the_thread_and_the_sidecars(body):
    b = build.build_root(REPO)
    segs = {s["id"]: s for s in body["segments"]}
    assert sorted(segs) == sorted(i for i in b.recs if b.recs[i]["kind"] == "segment")
    for sid, s in segs.items():
        doc = b.docs[sid]
        assert s["bodies"] == doc.get("bound_bodies", []) and s["fall_contacts"] == doc.get("fall_contacts", []) and s["fall_cases"] == doc.get("fall_cases", [])
        assert s["mass_budget"] == (doc.get("budgets") or {}).get("mass")
        assert s["work"] == [{"id": w["id"], "status": b.work[w["id"]]["status"]} for w in doc.get("work", [])]
    joints = {j["id"]: j for j in body["joints"]}
    assert sorted(joints) == sorted(i for i in b.recs if b.recs[i]["kind"] == "joint")
    for jid, j in joints.items():
        assert [h["name"] for h in j["hinges"]] == b.docs[jid].get("bound_hinges", [])
    sidecars = sorted(p for p in (REPO / "cad" / "sidecars").glob("*.json"))
    assert [p["id"] for p in body["parts"]] == [json.loads(p.read_text(encoding="utf-8"))["identity"]["part"] for p in sidecars]
    for p, f in zip(body["parts"], sidecars):
        sc = json.loads(f.read_text(encoding="utf-8"))
        rec = b.store.records[p["id"]]
        assert p["component"] == sc["component"] and p["mesh"] == sc["component"]["mesh"] and p["owner"] == sc["component"]["owner"]
        assert p["sides"] == (rec.get("sides") or [sc["identity"]["side"]]) and p["sidecar"] == f.relative_to(REPO).as_posix()
        assert p["body"] == b.store.records[rec["housed_in"]]["body"] + "_" + sc["identity"]["side"]  # the housing segment's body on the CAD side
    for b_ in body["bodies"]:
        assert b_["segment"] == next((s for s, x in segs.items() if b_["name"] in x["bodies"]), None)


def test_g_c9_frames_only_through_isb_to_segment(body):
    for p in sorted((REPO / "tools" / "ui").rglob("*")):
        if p.is_file() and p.suffix in (".py", ".js", ".html"):
            src = p.read_text(encoding="utf-8")
            flat = re.sub(r"\s+", "", src)
            assert "[[1.0,0.0,0.0],[0.0,0.0,-1.0],[0.0,1.0,0.0]]" not in flat and "[[1,0,0],[0,0,-1],[0,1,0]]" not in flat, p
            assert not re.search(r"\[\s*(\w+)\[0\]\s*,\s*-\s*\1\[2\]\s*,\s*\1\[1\]\s*\]", src), p  # (a, b, c) -> (a, -c, b) spelled out
            assert "ISB_TO_SEGMENT" not in src, p
    src = (REPO / "tools" / "ui" / "body.py").read_text(encoding="utf-8")
    assert "registry.isb_to_segment(" in src
    chars = body["characterization"]
    assert [c["path"] for c in chars] == ["data/characterization/upper_arm.json"]
    doc = json.loads((REPO / chars[0]["path"]).read_text(encoding="utf-8"))
    c = chars[0]
    assert c["body"] == "upper_arm_right" and c["side"] == "right"
    for a in c["anchors"]:
        mm = doc["anchors"][a["name"]]["position"]["mm"]
        assert a["isb_mm"] == mm and a["body_m"] == (registry.isb_to_segment(mm)[0] / 1000.0).tolist()
        assert a["bar_mm"] == doc["anchors"][a["name"]]["position"].get("bar", {}).get("value_mm")
    for f in c["frames"]:
        fr = doc["interfaces"][f["interface"]]["frame"]
        assert f["origin_body_m"] == (registry.isb_to_segment(fr["origin"]["mm"])[0] / 1000.0).tolist()
        assert f["axes_body"] == registry.isb_to_segment(fr["axes"]).tolist()  # a direction turns by the same rotation, unscaled
    assert len(c["frames"]) == len(doc["interfaces"]) and len(c["anchors"]) == len(doc["anchors"])


def test_the_api_reports_orientation_forms_and_a_missing_model(tmp_path):
    from thread import fixture as tfixture
    root = tmp_path / "r"
    tfixture.generate(root, 0)
    r = app_for(root).handle("GET", "/api/body", HOST)
    assert r.status == 200
    d = json.loads(r.body)
    assert d["problems"] == [] or all(isinstance(x, str) for x in d["problems"])
    (root / st.MODEL_PATH).unlink()
    d = json.loads(app_for(root).handle("GET", "/api/body", HOST).body)
    assert d["bodies"] == [] and any("freyja.xml" in x for x in d["problems"])
