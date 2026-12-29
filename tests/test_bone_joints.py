"""The mesh's own shoulder joint and elbow, off the skeleton fitted in it (memo 172): `trial.bone_nodes`, `bodies.sjc_in_mesh` and the arms' registration on them."""
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "analysis")]

import skeleton_refit  # noqa: E402
from envelope import arms, bodies, masses, meshio, ruler, trial  # noqa: E402

V3, V4 = "data/makehuman/freyja-body-v3.obj", "data/makehuman/freyja-body-v4.obj"
REC = json.loads((REPO / trial.REFIT).read_text(encoding="utf-8"))


def tm(slope=1.0):
    return SimpleNamespace(sheet=(870.0, 1100.0, 1430.0, 1700.0), forward=lambda z: 5.0 + slope * z, inverse=lambda z: (z - 5.0) / slope)


def table():
    return masses.load_dumas_table1(REPO)


def inp(bones, **kw):
    return SimpleNamespace(sheet=SimpleNamespace(thorax_length_mm=329.0, sjc_mm=(-7.5, -168.6, -69.7)), bones=bones, **kw)


def test_only_the_mesh_the_skeleton_was_fitted_in_has_bone_joints():
    assert trial.bone_nodes(REPO, V3) is None
    n = trial.bone_nodes(REPO, V4)
    x, up, right = REC["shoulder_joint"]["ball_mm"]
    assert n["sjc"] == (x, -right, up)                                       # the workbench's (forward, up, right) to the mesh frame's (forward, left, up)
    assert np.linalg.norm(np.subtract(n["sjc"], n["elbow"])) == pytest.approx(REC["upper_arm"]["ball_to_elbow_mm"], abs=0.2)


def test_the_mesh_joint_does_not_follow_the_sheet():
    b = {"sjc": (24.0, -170.0, 1365.0), "elbow": (25.0, -345.0, 1147.0), "residual_rms_mm": [0.5, 0.3]}
    a = inp(b)
    s = bodies.sjc_in_mesh(table(), a, tm())
    assert (s["x_mesh_mm"], s["lateral_mm"], s["below_cjc_mm"]) == (24.0, 170.0, pytest.approx(60.0))
    a.sheet.sjc_mm = (40.0, -200.0, -10.0)
    moved = bodies.sjc_in_mesh(table(), a, tm())
    assert {k: moved[k] for k in ("x_mesh_mm", "lateral_mm", "below_cjc_mm")} == {k: s[k] for k in ("x_mesh_mm", "lateral_mm", "below_cjc_mm")}
    assert moved["sheet_mm"] == {"lateral_mm": 200.0, "below_cjc_mm": 10.0, "ahead_of_cjc_mm": 40.0}


def test_a_mesh_without_a_skeleton_keeps_the_sheets_joint():
    s = bodies.sjc_in_mesh(table(), inp(None), tm())
    assert (s["x_mesh_mm"], s["lateral_mm"], s["below_cjc_mm"], s["ahead_of_cjc_mm"]) == (None, 168.6, 69.7, -7.5)


@pytest.fixture(scope="module")
def v4():
    v, polys = meshio.read_obj(REPO / V4)[:2]
    V = meshio.to_sheet_mm(v)
    V = V - [0.0, 0.0, V[:, 2].min()]
    return V, trial.triangulate(polys)


@pytest.mark.parametrize("side,sgn", [("R", -1.0), ("L", 1.0)])
def test_the_arm_registers_on_the_bones_on_both_sides(v4, side, sgn):
    """The nodes are the skeleton's, the left ones mirrored; the wrist is D1's; the stretch is the sheet's length over the bones'."""
    V, F = v4
    bones = trial.bone_nodes(REPO, V4)
    x, y, z = bones["sjc"]
    t = tm()
    tb = SimpleNamespace(tm=t, sjc={"lateral_mm": -y}, acc={"spheres": {"centre_x_mesh_mm": x, "centre_height_mm": float(t.forward(z))}}, arm_mask=np.abs(V[:, 1]) > 200.0)
    L = {"upper_arm": {"length_mm": 270.0}, "forearm": {"length_mm": 259.5}, "hand": {"length_mm": 74.6}}
    r = arms.registration(SimpleNamespace(V=V, F=F, bones=bones), tb, ruler.load(REPO), L, side)
    n, e = r["nodes_mesh_mm"], bones["elbow"]
    assert n["sjc"] == pytest.approx([x, -sgn * y, z]) and n["elbow"] == pytest.approx([e[0], -sgn * e[1], e[2]])
    assert r["lengths_mesh_mm"]["upper_arm"] == pytest.approx(REC["upper_arm"]["ball_to_elbow_mm"], abs=0.2)
    assert r["stretch"]["upper_arm"] == pytest.approx(270.0 / r["lengths_mesh_mm"]["upper_arm"]) and not r["exceeding_gate"]
    w = REC["upper_arm"]["wrist_mm"]
    assert n["wrist"] == pytest.approx([w[0], sgn * w[2], w[1]], abs=1.0)


def test_the_refits_starting_joint_is_typed_not_read_from_its_own_result():
    """arm_bodies.json's nodes and the workbench's sjc follow the refit, so reading them back would move the arm line at every rerun."""
    p = skeleton_refit.previous_joint(REPO)
    assert skeleton_refit.to_bench(p["sjc"]) == pytest.approx(REC["shoulder_joint"]["today_mm"], abs=0.06)
    assert set(skeleton_refit.fit_values(REPO)) == {"cjc_mm", "t12_l1_height_mm", "vertex_ids"}


def test_the_typed_anchors_are_still_the_repos():
    a, live = skeleton_refit.anchors(REPO), skeleton_refit.live_anchors(REPO)
    assert abs(a["cjc_mm"][1] - live["cjc_mm"][1]) <= skeleton_refit.DRIFT_MM and abs(a["t12_l1_height_mm"] - live["t12_l1_height_mm"]) <= skeleton_refit.DRIFT_MM


def test_her_upper_arm_is_the_270_mm_joe_picked():
    assert REC["upper_arm"]["ball_to_elbow_mm"] == pytest.approx(270.0, abs=0.5)
