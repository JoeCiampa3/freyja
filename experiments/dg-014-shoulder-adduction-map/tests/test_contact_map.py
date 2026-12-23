"""dg-014 contact map: frames, kinematics against real MuJoCo, field lookup, determinism, and the limit re-read from the saved grid. Run directly: python -m pytest <this file> -q.
Needs the envelope cache (gitignored); skipped without it."""
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

EXP = Path(__file__).resolve().parents[1]
REPO = EXP.parents[1]
CACHE = REPO / "data" / "envelope" / "cache"
sys.path.insert(0, str(REPO))
_spec = importlib.util.spec_from_file_location("dg014_contact_map", EXP / "package" / "scripts" / "contact_map.py")
cm = importlib.util.module_from_spec(_spec)
sys.modules["dg014_contact_map"] = cm
_spec.loader.exec_module(cm)

needs_cache = pytest.mark.skipif(not (CACHE / "thorax.npz").exists(), reason="no envelope cache")
POSES = [(0, 0, 0, 0, 0), (90, 0, 0, 0, 0), (0, 20, 0, 0, 0), (60, 25, -40, 90, 0), (-57.3, -40, 60, 45, 10), (172, 80, 30, 120, -20)]


def ends(fe, aa, **k):
    T = cm.Model().arm(fe, aa, **k)
    return {s: T[s][1][0] for s in cm.ARM}


def test_zero_pose_and_signs():
    z, f, a = ends(0, 0), ends(90, 0), ends(0, 20)
    assert z["hand_R"][2] < z["forearm_R"][2] < z["upper_arm_R"][2] and z["hand_R"][1] < -100
    assert f["hand_R"][0] > z["hand_R"][0] + 400 and abs(f["hand_R"][2] - f["upper_arm_R"][2]) < 1e-6
    assert a["forearm_R"][1] > z["forearm_R"][1] + 50
    d, th, ph = cm.Model().humerus(30.0, 20.0)
    fr, ar = np.radians([30.0, 20.0])
    np.testing.assert_allclose(d[0], [np.cos(ar) * np.sin(fr), np.sin(ar), -np.cos(ar) * np.cos(fr)], atol=1e-12)
    d, th, ph = cm.Model().humerus(0.0, -90.0)
    assert th[0] == pytest.approx(90) and ph[0] == pytest.approx(0)


def test_polarity_file():
    yaml = pytest.importorskip("yaml")
    rows = yaml.safe_load((REPO / "checks" / "joint_polarity.yaml").read_text(encoding="utf-8"))["joints"]
    m = cm.Model()
    for k, (joint, seg) in enumerate((("shoulder_fe_right", 0), ("shoulder_aa_right", 0), ("shoulder_ier_right", 0), ("elbow_right", 1), ("wrist_right", 2))):
        q = [0.0] * 5
        q[k] = 5.0
        p = 1000.0 * np.array(rows[joint]["probe"], float)
        at = lambda T: T[cm.ARM[seg]][0][0] @ p + T[cm.ARM[seg]][1][0]
        assert np.sign((at(m.arm(*q)) - at(m.arm(0, 0)))["xyz".index(rows[joint]["axis"])]) == rows[joint]["sign"], joint


def test_kinematics_against_vendored_mujoco(tmp_path):
    if not shutil.which("node"):
        pytest.skip("no node")
    js = tmp_path / "fk.mjs"
    js.write_text(f"""
import load from {json.dumps((REPO / 'tools/workbench/vendor/mujoco.js').as_uri())};
import fs from "fs";
const mj = await load(), m = mj.MjModel.from_xml_string(fs.readFileSync({json.dumps(str(cm.MODEL))}, "utf8")), d = new mj.MjData(m);
const text = new TextDecoder(), tab = new Uint8Array(m.names.buffer, m.names.byteOffset, m.names.length);
const names = (adr, n) => Array.from({{length: n}}, (_, i) => {{ let z = adr[i]; while (tab[z]) z++; return text.decode(tab.slice(adr[i], z)); }});
const J = names(m.name_jntadr, m.njnt), B = names(m.name_bodyadr, m.nbody), out = [];
for (const q of {json.dumps(POSES)}) {{
  for (let i = 0; i < m.nq; i++) d.qpos[i] = m.qpos0[i];
  ["shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right", "elbow_right", "wrist_right"].forEach((n, k) => {{ d.qpos[m.jnt_qposadr[J.indexOf(n)]] = q[k] * Math.PI / 180; }});
  mj.mj_kinematics(m, d);
  out.push(Object.fromEntries(B.map((n, b) => [n, {{p: Array.from(d.xpos.slice(3 * b, 3 * b + 3)), R: Array.from(d.xmat.slice(9 * b, 9 * b + 9))}}])));
}}
console.log(JSON.stringify(out));
""", encoding="utf-8")
    r = subprocess.run(["node", str(js)], capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stderr[-2000:]
    m = cm.Model()
    for q, bodies in zip(POSES, json.loads(r.stdout.strip().splitlines()[-1])):
        T = m.arm(*q)
        for s in cm.ARM:
            b = bodies[cm.MODEL_BODY[s]]
            np.testing.assert_allclose(T[s][1][0], 1000 * np.array(b["p"]), atol=1e-6)
            np.testing.assert_allclose(T[s][0][0], np.array(b["R"]).reshape(3, 3), atol=1e-9)
        for o in cm.OBSTACLES:
            np.testing.assert_allclose(m.pos[cm.MODEL_BODY[o]], 1000 * np.array(bodies[cm.MODEL_BODY[o]]["p"]), atol=1e-6)
            np.testing.assert_allclose(np.array(bodies[cm.MODEL_BODY[o]]["R"]).reshape(3, 3), np.eye(3), atol=1e-12)


def test_kinematics_against_the_repo_helper():
    pytest.importorskip("mujoco")
    pytest.importorskip("scipy")
    from tools.envelope import foreign, joint_poses
    model, m = foreign.load_model(), cm.Model()
    J = ["shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right", "elbow_right", "wrist_right"]
    ref = joint_poses.relative_transforms(model, "thorax", "hand_right", J, POSES)
    for q, T in zip(POSES, ref):
        R, t = m.arm(*q)["hand_R"]
        np.testing.assert_allclose(t[0] - m.pos["thorax"], T[:3, 3], atol=1e-6)
        np.testing.assert_allclose(R[0], T[:3, :3], atol=1e-9)


@needs_cache
def test_obstacle_frames_agree_with_the_mesh_stack():
    """origin_xyz is each body's frame origin in one conformed mesh frame: the differences between bodies must be the model's, offsets included."""
    m = cm.Model()
    org = {n: np.array(cm.load(CACHE, n)["meta"]["origin_xyz"]) for n in ("thorax", "abdomen", "pelvis", "head_neck", "thigh_R")}
    for n in org:
        off = np.array(cm.load(CACHE, n)["meta"].get("model_to_segment_mm", [0, 0, 0]))
        np.testing.assert_allclose((m.pos[cm.MODEL_BODY[n]] - off) - (m.pos["thigh_right"]), org[n] - org["thigh_R"], atol=0.01, err_msg=n)


@needs_cache
def test_body_only_and_lookup():
    seg = cm.load(CACHE, "thorax")
    g = cm.body_only(seg)
    r = seg["region"]
    np.testing.assert_allclose(g[r], np.maximum(seg["sd"][r], cm.FLOOR_MM), atol=1e-5)
    assert (g[~r] < 0).all() and ((seg["sd"] > 0) & ~r).any()              # the A-pose arm in the thorax's grid is gone
    p = cm.skin_points(cm.load(CACHE, "forearm_R"), 4.0)
    assert len(p) > 1000
    if importlib.util.find_spec("scipy"):
        from tools.envelope.field import Segment
        s = Segment.load(CACHE / "forearm_R.npz")
        q = np.random.default_rng(0).uniform(-80, 80, (2000, 3)) - [0, 0, 130]
        np.testing.assert_allclose(cm.sample(s.sd, s.o, s.h, q), s.signed_distance(q), atol=1e-6)


def test_capped_edt():
    rng = np.random.default_rng(1)
    mask = rng.random((14, 13, 12)) > 0.99
    at = np.argwhere(mask)
    ix = np.argwhere(np.ones(mask.shape, bool))
    want = 2.0 * np.sqrt(((ix[:, None] - at[None]) ** 2).sum(-1).min(1)).reshape(mask.shape)
    got = cm.capped_edt(mask, 2.0)
    near = want <= 16.0
    np.testing.assert_allclose(got[near], want[near], atol=1e-5)
    assert (got[~near] > 16.0).all()


def test_limit_rule():
    aa = np.arange(-2.0, 4.0)
    assert cm.limit(aa, np.array([3, -5, -1, 1, 2, -1.0]), 0.0) == (0.5, "contact", 3)
    assert cm.limit(aa, np.full(6, -1.0), 0.0)[1] == "none" and cm.limit(aa, np.full(6, 1.0), 0.0)[1] == "never_clear"


@needs_cache
def test_deterministic_and_limit_from_saved_grid(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    for d in (a, b):
        cm.run(CACHE, step=30.0, aa_step=5.0, spacing=8.0, out=d, extras=False)
    for f in ("contact_map.json", "contact_map_grid.npz"):
        assert (a / f).read_bytes() == (b / f).read_bytes(), f
    check_saved(a)


def check_saved(d):
    res = json.loads((d / "contact_map.json").read_text(encoding="utf-8"))
    with np.load(d / "contact_map_grid.npz") as z:
        fe, aa, depth = z["fe_deg"], z["aa_deg"], z["depth_mm"]
    assert len(res["map"]) == len(fe)
    for f, row, dep in zip(fe, res["map"], depth):
        assert row["fe_deg"] == pytest.approx(float(f), abs=1e-4)
        for k, tol in cm.TOLS.items():
            v, state, _ = cm.limit(aa, dep, tol)
            assert state == row[k]["state"]
            assert row[k]["aa_deg"] == (None if v is None else pytest.approx(v, abs=1e-3))


@pytest.mark.skipif(not (EXP / "package/data/contact_map.json").exists(), reason="not generated")
def test_committed_map_matches_its_grid():
    check_saved(EXP / "package" / "data")
