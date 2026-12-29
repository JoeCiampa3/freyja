"""analysis/shoulder_adduction_map.py (ported from dg-014): how far the right arm adducts at each flexion angle before it meets the body, the joint's own end, the three
zones, the short table and what is read off them.

The synthetic test builds its own fields (a plane for the body, a cylinder for the arm) and needs no cache. The output tests read the committed JSON; the one that rebuilds
three flexion angles needs data/envelope/cache/ (gitignored) and skips without it, saying so."""
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("shoulder_adduction_map", ROOT / "analysis" / "shoulder_adduction_map.py")
sam = importlib.util.module_from_spec(SPEC)
sys.modules["shoulder_adduction_map"] = sam
SPEC.loader.exec_module(sam)

from envelope import foreign, joint_poses  # noqa: E402

OUT, PNG, INPUTS = ROOT / sam.OUT, ROOT / sam.PNG, ROOT / sam.INPUTS
POSES = [(0, 0, 0, 0, 0), (60, 25, -40, 90, 0), (-57.3, -40, 60, 45, 10), (172, 80, 30, 120, -20)]
JOINTS = ["shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right", "elbow_right", "wrist_right"]


@pytest.fixture(scope="module")
def doc():
    return json.loads(OUT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def inputs():
    return yaml.safe_load(INPUTS.read_text(encoding="utf-8"))


def lines_at(doc, fe):
    x = [r["fe_deg"] for r in doc["map"]]
    return [float(np.interp(fe, x, [r[k] for r in doc["map"]])) for k in ("free_deg", "hard_deg")]


def inside(steps, fe):
    return any(lo < fe < hi for lo, hi in steps)


# ---- the committed files --------------------------------------------------------------------------------------------------------------------

def test_the_committed_file_is_a_generated_file(doc):
    raw = OUT.read_bytes()
    text = raw.decode("utf-8")
    assert doc["schema"] == "shoulder-adduction-map/1" and doc["generated_by"] == "analysis/shoulder_adduction_map.py" and doc["inputs"]
    assert b"\r" not in raw and text == json.dumps(doc, indent=1, sort_keys=True) + "\n"
    assert not re.search(r"[A-Za-z]:\\\\|\"/|/home/|/Users/|/mnt/", text), "an absolute path"
    assert not re.search(r"\d{4}-\d{2}-\d{2}|\d{2}:\d{2}:\d{2}", text), "a timestamp"


def test_the_recorded_inputs_are_the_files(doc):
    for rel in (sam.INPUTS, sam.AXIS, sam.AXIS_INPUTS):
        assert doc["inputs"]["files"][rel] == hashlib.sha256((ROOT / rel).read_bytes().replace(b"\r\n", b"\n")).hexdigest(), f"{rel} changed: rerun analysis/shoulder_adduction_map.py"


def test_the_model_is_tied_by_the_values_the_map_reads_not_by_its_file(doc, tmp_path):
    """A sheet edit that moves none of the values read (the adduction range itself: decision 0043 D2) leaves the map current; one that moves a body or the flexion range does not."""
    assert sam.MODEL_FILE not in doc["inputs"]["files"]
    assert doc["inputs"]["model"] == {"path": sam.MODEL_FILE, "values_read_sha256": sam.model_read_sha()}, "the model moved under the map: rerun analysis/shoulder_adduction_map.py"
    xml = (ROOT / sam.MODEL_FILE).read_text(encoding="utf-8")
    edits = {"adduction": (r'(<joint name="shoulder_aa_right"[^>]*range="-?[0-9.]+ )[-0-9.]+(")', r"\g<1>47.1\g<2>", True),
             "flexion": (r'(<joint name="shoulder_fe_right"[^>]*range="-?[0-9.]+ )[-0-9.]+(")', r"\g<1>160\g<2>", False)}
    for name, (pattern, repl, same) in edits.items():
        changed, n = re.subn(pattern, repl, xml)
        assert n == 1 and changed != xml, name
        (tmp_path / f"{name}.xml").write_text(changed, encoding="utf-8")
        assert (sam.model_read_sha(sam.Model(tmp_path / f"{name}.xml")) == doc["inputs"]["model"]["values_read_sha256"]) is same, name


def test_the_arm_hangs_from_the_bodys_own_shoulder_joint(doc):
    """Memos 154 and 172b: not from the model's offset, which in the straight zero pose sits some 34 mm behind it in the same chest."""
    rec = doc["inputs"]["shoulder_joint"]
    room = json.loads((ROOT / "data/shoulder/room.json").read_text(encoding="utf-8"))
    assert rec == {"address": "data/shoulder/room.json#/gates/G-B1/sjc_mm", "value_mm": room["gates"]["G-B1"]["sjc_mm"]}, "rerun analysis/shoulder_adduction_map.py"
    m, seated = sam.Model(), sam.Model()
    seated.seat_arm(rec["value_mm"])
    assert np.allclose(seated.pos["upper_arm_right"] - seated.pos["thorax"], rec["value_mm"])
    for b in ("forearm_right", "hand_right"):
        assert np.allclose(seated.pos[b] - seated.pos["upper_arm_right"], m.pos[b] - m.pos["upper_arm_right"])
    fe = np.array([30.0, 90.0])
    moved = seated.pos["upper_arm_right"] - m.pos["upper_arm_right"]
    for seg, (R, t) in seated.arm(fe, fe / 3).items():
        assert np.allclose(R, m.arm(fe, fe / 3)[seg][0]) and np.allclose(t - moved, m.arm(fe, fe / 3)[seg][1])


def test_the_png_is_a_png():
    assert PNG.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"


def test_the_joints_end_is_horizontal_flexion_less_its_zero(doc, inputs):
    j = inputs["joint"]
    assert j["zero"]["source_needed"] is True
    assert doc["joint"]["value_deg"] == pytest.approx(j["horizontal_flexion"]["value"] - j["zero"]["value"], abs=1e-9)
    assert doc["joint"]["value_deg"] == 47.1


# ---- the map and its zones ------------------------------------------------------------------------------------------------------------------

def test_the_lines_are_ordered(doc):
    J = doc["joint"]["value_deg"]
    for r in doc["map"]:
        assert r["hard_deg"] <= J
        if r["free_deg"] is not None and r["free_deg"] <= J:
            assert r["hard_deg"] >= r["free_deg"], r["fe_deg"]


def test_zones(doc):
    free, hard = lines_at(doc, 0.0)
    assert sam.zone(0.0, free, hard) == "free" or free == pytest.approx(0.0, abs=0.01)      # the standing arm is free or on the line (two printed decimals)
    assert sam.zone(30.0, *lines_at(doc, 90.0)) == "press"
    assert sam.zone(60.0, *lines_at(doc, 90.0)) == "blocked"
    assert len(doc["tasks"]) == 4
    for t in doc["tasks"]:
        assert t["zone"] == "press" and sam.zone(t["aa_deg"], *lines_at(doc, t["fe_deg"])) == "press", t["task"]


# ---- the table ------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("key", ["free", "hard"])
def test_the_table_reproduces_the_map(doc, key):
    t = doc["table"]
    rows, steps = t["rows"], t[f"steps_{key}"]
    assert len(rows) == 25
    fe = np.array([r["fe_deg"] for r in doc["map"]])
    y = np.array([r[f"{key}_deg"] for r in doc["map"]])
    out = np.array([not inside(steps, f) for f in fe])
    err = np.abs(sam.table_value(rows, steps, fe, f"{key}_deg") - y)[out].max()
    assert err <= t["gate_deg"]
    assert err == pytest.approx(t[f"largest_error_{key}_deg"], abs=0.006)                   # the map's rows are printed to 0.01


def test_inside_a_step_the_table_reads_the_lower_end(doc):
    t = doc["table"]
    assert t["steps_hard"]
    at = {r["fe_deg"]: r["hard_deg"] for r in t["rows"]}
    for lo, hi in t["steps_hard"]:
        got = sam.table_value(t["rows"], t["steps_hard"], [lo, lo + 0.1, (lo + hi) / 2, hi - 0.1, hi], "hard_deg")
        assert got[0] == at[lo] and got[-1] == at[hi] and (got[1:-1] == min(at[lo], at[hi])).all()


# ---- the geometry ---------------------------------------------------------------------------------------------------------------------------

def test_kinematics_against_the_repo_helper():
    model, m = foreign.load_model(ROOT / sam.MODEL_FILE), sam.Model()
    ref = joint_poses.relative_transforms(model, "thorax", "hand_right", JOINTS, POSES)
    for q, T in zip(POSES, ref):
        R, t = m.arm(*q)["hand_R"]
        np.testing.assert_allclose(t[0] - m.pos["thorax"], T[:3, 3], atol=1e-6)
        np.testing.assert_allclose(R[0], T[:3, :3], atol=1e-9)


def test_the_limit_rule():
    aa = np.arange(-2.0, 4.0)
    assert sam.limit(aa, np.array([3, -5, -1, 1, 2, -1.0]), 0.0) == (0.5, "contact", 3)
    assert sam.limit(aa, np.full(6, -1.0), 0.0)[1] == "none" and sam.limit(aa, np.full(6, 1.0), 0.0)[1] == "never_clear"


RADIUS, LENGTH, GAP, H = 20.0, 200.0, 60.0, 4.0           # the synthetic arm, its distance from the plane at the hanging pose, the voxel (mm)


def _field(o, n, sd_of, region_of=None):
    X, Y, Z = np.meshgrid(*[o[i] + H * (np.arange(n[i]) + 0.5) for i in range(3)], indexing="ij")
    sd = sd_of(X, Y, Z).astype(np.float32)
    region = np.ones(sd.shape, bool) if region_of is None else region_of(X, Y, Z)
    return {"o": np.array(o, float), "h": H, "sd": sd, "region": region, "meta": {"model_to_segment_mm": [0.0, 0.0, 0.0], "inputs_sha256_12": "synthetic"}}


def test_first_contact_of_a_cylinder_with_a_plane():
    """The upper arm is a cylinder (radius r, length L) hanging from the shoulder, the thorax everything medial of a plane GAP beyond its axis. A skin point at station s on the
    medial side moves to r cos(aa) + s sin(aa) toward the midline, so first contact is where r cos(aa) + L sin(aa) = GAP."""
    model = sam.Model()
    plane = (model.pos["upper_arm_right"] - model.pos["thorax"])[1] + GAP                     # in the thorax frame
    x0, _, z0 = model.pos["upper_arm_right"] - model.pos["thorax"]
    arm = _field([-40, -40, -LENGTH - 40], [20, 20, 70], lambda x, y, z: RADIUS - np.hypot(x, y), lambda x, y, z: (z <= 0) & (z >= -LENGTH))
    thorax = _field([x0 - 80, plane - 160, z0 - LENGTH - 80], [40, 100, 90], lambda x, y, z: y - plane)
    away = _field([0, 0, 0], [6, 6, 6], lambda x, y, z: np.full(x.shape, -50.0), lambda x, y, z: np.zeros(x.shape, bool))
    s = sam.settings()
    bodies = {n: away for n in s["obstacles"] if n != "thigh_L"} | {n: arm for n in sam.ARM} | {"thorax": thorax}
    scene = sam.Scene(bodies, s)
    aa = np.arange(-10.0, 40.5, 0.5)
    depth = scene.pairs(0.0, aa)[:, :, 0].max(axis=1)                                        # the upper arm alone
    got, state, _ = sam.limit(aa, depth, 0.0)
    want = np.degrees(np.arcsin(GAP / np.hypot(RADIUS, LENGTH)) - np.arctan2(RADIUS, LENGTH))
    lever = LENGTH * np.cos(np.radians(want))                                                 # mm of travel per radian at the end of the arm
    assert state == "contact" and got == pytest.approx(want, abs=np.degrees(H / lever))      # within one voxel of travel


# ---- the rebuild ----------------------------------------------------------------------------------------------------------------------------

def test_three_flexion_angles_rebuild_to_the_committed_rows(doc):
    missing = [n for n in sam.cache_bodies(sam.settings()) if not (ROOT / sam.CACHE / f"{n}.npz").exists()]
    if missing:
        pytest.skip(f"the envelope cache is absent ({', '.join(missing)}); run `fy envelope cache pull` or `fy envelope build`; the committed file is checked above")
    want = {r["fe_deg"]: r for r in doc["map"]}
    angles = [0.0, 90.0, 135.0]
    rows = sam.rows_at(angles)
    assert [r["fe_deg"] for r in rows] == angles
    for r in rows:
        w = want[r["fe_deg"]]
        assert set(r) == set(w)
        for k, v in r.items():
            assert v == (pytest.approx(w[k], abs=1e-6) if isinstance(w[k], float) else w[k]), (r["fe_deg"], k)
