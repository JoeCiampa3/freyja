"""The look (memo 142, tools/look): the human-looking figure is drawing only, it covers what it must, and its film tools do what they say."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "analysis"), str(REPO / "sim/scripts")]

import mujoco as mj  # noqa: E402

from look import body, clothes, figure, film, geom, model  # noqa: E402

CUBE = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float)
CUBE_F = np.array([[0, 1, 3, 2], [4, 6, 7, 5], [0, 4, 5, 1], [2, 3, 7, 6], [0, 2, 6, 4], [1, 5, 7, 3]])


@pytest.fixture(scope="module")
def parts():
    return figure.build(model.load_style(), detail=1)


@pytest.fixture(scope="module")
def dressed(parts):
    return model.display_model(figure_parts=parts)


@pytest.fixture(scope="module")
def plain():
    return mj.MjModel.from_xml_path(str(model.MODEL))


# ---- drawing only --------------------------------------------------------------------------------------------------------------------------

DRAWN = ("geom_group", "site_group", "geom_rgba", "geom_matid", "light_", "mat_", "tex_", "skin_", "names", "name_", "nbuffer", "vis", "cam_")


def physics_differences(a, b) -> list:
    out = []
    for k in dir(a):
        if k.startswith(("_",) + DRAWN):
            continue
        x, y = getattr(a, k), getattr(b, k)
        if isinstance(x, np.ndarray) and not (x.shape == y.shape and np.array_equal(x, y)):
            out.append(k)
    out += [f"opt.{k}" for k in dir(a.opt) if not k.startswith("_") and not callable(getattr(a.opt, k)) and not np.array_equal(getattr(a.opt, k), getattr(b.opt, k))]
    out += [f"stat.{k}" for k in ("meaninertia", "meanmass") if getattr(a.stat, k) != getattr(b.stat, k)]
    return out


def test_every_physics_array_of_the_model_is_unchanged(plain, dressed):
    assert (plain.nq, plain.nv, plain.nbody, plain.ngeom, plain.njnt) == (dressed.nq, dressed.nv, dressed.nbody, dressed.ngeom, dressed.njnt)
    assert physics_differences(plain, dressed) == []


def test_the_physics_comparison_can_fail(parts):
    s = model.display_spec(figure_parts=parts[:1])
    s.body("hand_left").mass *= 1.0001
    s.geom(model.FLOOR).friction = [0.9, 0.005, 0.0001]
    d = physics_differences(mj.MjModel.from_xml_path(str(model.MODEL)), s.compile())
    assert "body_mass" in d and "geom_friction" in d


def test_a_fall_with_contacts_steps_bit_for_bit_the_same(plain, dressed):
    ends = []
    for m in (plain, dressed):
        d = mj.MjData(m)
        d.qvel[:] = 0.3 * np.sin(np.arange(m.nv))
        contacts = 0
        for _ in range(600):
            mj.mj_step(m, d)
            contacts += d.ncon
        ends.append((d.qpos.copy(), d.qvel.copy(), contacts))
    assert ends[0][2] > 0
    assert np.array_equal(ends[0][0], ends[1][0]) and np.array_equal(ends[0][1], ends[1][1]) and ends[0][2] == ends[1][2]


def test_the_primitives_are_hidden_and_the_floor_is_not(plain, dressed):
    floor = mj.mj_name2id(dressed, mj.mjtObj.mjOBJ_GEOM, model.FLOOR)
    want = np.full(plain.ngeom, model.HIDDEN_GROUP)
    want[floor] = plain.geom_group[floor]
    assert dressed.geom_group.tolist() == want.tolist()


# ---- the figure ----------------------------------------------------------------------------------------------------------------------------

def test_without_its_reshaping_the_body_is_the_sim_panes_skin():
    B = body.load(shoulders=False)
    doc = json.loads((REPO / "sim/models/freyja_skin.json").read_text(encoding="utf-8"))
    d = np.linalg.norm(B.V - np.reshape(doc["rest_m"], (-1, 3)), axis=1) * 1000
    assert np.sum(d > 0.01) <= doc["report"]["vertices_capped"]         # the pane keeps four influences a vertex, the look all of them
    assert d.max() < 1.0


def test_the_reshaping_leaves_the_legs_alone():
    st = model.load_style()
    a, b = body.load(shoulders=False), body.load(st["finger_curl_deg"], st["finger_spread"], st["upper_lid_deg"])
    legs = a.weight("thigh", "shank", "foot", "toe") > 0.99
    assert legs.sum() > 1000 and np.array_equal(a.V[legs], b.V[legs])


def test_every_part_rides_the_models_bodies(parts, dressed):
    names = [p.name for p in parts]
    assert len(set(names)) == len(names) and {"skin", "top", "leggings", "hair", "eye_l", "eye_r", "shoe_left", "sole_right"} <= set(names)
    for p in parts:
        assert np.isfinite(p.V).all() and p.T.min() >= 0 and p.T.max() < len(p.V), p.name
        assert np.abs(p.W.sum(1) - 1).max() < 1e-6 and p.W.min() > -1e-9, p.name
        assert p.uv is None or (p.uv.shape == (len(p.V), 2) and p.uv.min() >= -0.01 and p.uv.max() <= 1.01), p.name
    assert dressed.nskin == len(parts)


def test_only_the_head_the_hands_and_a_little_under_the_hems_are_bare(parts):
    st = model.load_style()
    skin, = [p for p in parts if p.name == "skin"]
    bodies = [n for n, _ in __import__("envelope.skin", fromlist=["skin"]).body_origins()]
    hand = skin.W[:, [i for i, b in enumerate(bodies) if b.startswith(("hand", "forearm"))]].sum(1) > 0.5
    x, z = skin.V[:, 0], skin.V[:, 2]
    wrist = 0.834
    assert hand.sum() > 1000 and z[hand].max() < wrist + 0.05
    assert (z[~hand] > st["collar_m"] - 0.22 * x[~hand] - 0.03).all()


def test_the_garments_overlap_and_the_soles_stand_on_the_floor(parts):
    P = {p.name: p for p in parts}
    assert P["leggings"].V[:, 2].max() > model.load_style()["hem_m"] + 0.03
    for s in ("left", "right"):
        assert abs(P[f"sole_{s}"].V[:, 2].min()) < 1e-3
        assert P["leggings"].V[:, 2].min() < P[f"shoe_{s}"].V[:, 2].max() - 0.01


def test_a_build_repeats_exactly(parts):
    again = figure.build(model.load_style(), detail=1)
    for a, b in zip(parts, again, strict=True):
        assert a.name == b.name and np.array_equal(a.V, b.V) and np.array_equal(a.T, b.T) and np.array_equal(a.W, b.W)
        assert (a.image is None and b.image is None) or np.array_equal(a.image, b.image)


def test_the_cache_is_used_until_an_input_changes(tmp_path, monkeypatch):
    calls = []
    monkeypatch.setattr(figure, "build", lambda style, detail: calls.append(style["hem_m"]) or [detail])
    style = tmp_path / "look.yaml"
    text = model.STYLE.read_text(encoding="utf-8")
    style.write_text(text, encoding="utf-8")
    for _ in range(2):
        assert model.parts(1, style, tmp_path / "c") == [1]
    style.write_text(text.replace("hem_m: 0.945", "hem_m: 0.940"), encoding="utf-8")
    model.parts(1, style, tmp_path / "c")
    assert calls == [0.945, 0.940] and len(list((tmp_path / "c").glob("*.pkl"))) == 1


def test_a_style_of_another_schema_is_refused(tmp_path):
    (tmp_path / "s.yaml").write_text("schema: other/1\n", encoding="utf-8")
    with pytest.raises(model.LookError, match="schema"):
        model.load_style(tmp_path / "s.yaml")


def test_the_helper_vertices_are_the_rebuild():
    import makehuman_helpers as mh
    if not (REPO / "data/makehuman/cache/targets").is_dir():
        pytest.skip("the MakeHuman targets are not downloaded (python analysis/makehuman_fetch.py)")
    from envelope import meshio
    H, res = mh.helpers(mh.rebuild(), meshio.read_obj(body.BODY_OBJ)[0])
    assert res <= mh.TOL_MM
    assert np.abs(H - meshio.read_obj(body.HELPERS)[0]).max() <= 0.51e-4


# ---- the mesh tools ------------------------------------------------------------------------------------------------------------------------

def test_catmull_clark_on_a_cube():
    F, S = geom.catmull_clark(CUBE_F, 8)
    V = S @ CUBE
    assert F.shape == (24, 4) and V.shape == (26, 3)
    assert np.allclose(np.asarray(S.sum(1)).ravel(), 1.0)
    assert np.allclose(V[0], [2 / 9] * 3)                               # the known corner of a unit cube after one step
    assert np.allclose(V.mean(0), 0.5)


def test_an_open_edge_stays_a_curve_when_subdivided():
    g = np.array([[x, y, 0.0] for x in range(4) for y in range(4)])
    F = np.array([[4 * x + y, 4 * x + 4 + y, 4 * x + 5 + y, 4 * x + 1 + y] for x in range(3) for y in range(3)])
    F2, S = geom.catmull_clark(F, 16)
    V = S @ g
    edge = V[geom.boundary_vertices(F2, len(V))]
    assert np.allclose(V[:, 2], 0) and V[:, 0].min() >= 0 and np.isclose(edge[:, 0].min(), 0) and np.isclose(edge[:, 0].max(), 3)


def test_clip_cuts_exactly_on_the_field():
    T = geom.triangles(CUBE_F)
    f = CUBE[:, 2] - 0.3
    T2, S, cut = clothes.clip(T, f)
    V = S @ CUBE
    assert np.isclose(V[:, 2].min(), 0.3) and np.allclose(V[cut][:, 2], 0.3)
    area = lambda V, T: np.linalg.norm(np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]), axis=1).sum() / 2    # noqa: E731
    assert np.isclose(area(V, T2), 1 + 4 * 0.7)
    V3, T3, src = clothes.hem(V, T2, cut, depth=0.1)
    assert len(V3) == len(V) + cut.sum() and len(T3) == len(T2) + 2 * cut.sum() and (src < len(V)).all()


# ---- film ----------------------------------------------------------------------------------------------------------------------------------

def test_frame_times_run_at_speed():
    t = np.linspace(0, 2, 201)
    assert len(film.frame_times(t, 30)) == 61 and len(film.frame_times(t, 30, speed=0.5)) == 121
    assert np.allclose(np.diff(film.frame_times(t, 30, speed=0.5)), 1 / 60)
    assert film.frame_times(t, 10, start=0.5, stop=1.0)[[0, -1]].tolist() == [0.5, 1.0]


def test_the_camera_follows_the_walk_and_not_the_bob():
    t = np.linspace(0, 10, 1001)
    xy = np.c_[0.5 * t, 0.02 * np.sin(2 * np.pi * t)]
    p = film.follow(t, xy, np.array([5.0, 5.25]))
    assert np.allclose(p[:, 0], [2.5, 2.625], atol=1e-6) and np.abs(p[:, 1]).max() < 0.004


def test_a_motion_file_that_does_not_fit_is_refused(tmp_path, plain):
    np.savez(tmp_path / "a.npz", t=[0.0, 1.0], qpos=np.zeros((2, plain.nq)))
    assert film.load_motion(tmp_path / "a.npz", plain)[1].shape == (2, plain.nq)
    np.savez(tmp_path / "b.npz", t=[0.0, 1.0], qpos=np.zeros((2, 3)))
    np.savez(tmp_path / "c.npz", t=[0.0, 1.0])
    for n, says in (("b", "does not fit"), ("c", "no t and qpos")):
        with pytest.raises(model.LookError, match=says):
            film.load_motion(tmp_path / f"{n}.npz", plain)


def test_the_live_view_steps_the_same_scenario_with_the_look(parts, monkeypatch):
    import simrun
    import viewscenario
    monkeypatch.setattr(model, "parts", lambda *a, **k: parts)
    scn = simrun.load_scenario("hold_pose")
    q = []
    for look in (False, True):
        m, d, ctrl = viewscenario.build(scn, look=look)
        for _ in range(50):
            viewscenario.advance(m, d, ctrl, scn)
        q.append(d.qpos.copy())
        assert (m.nskin > 0) == look
    assert np.array_equal(*q)


def test_a_still_shows_her(parts):
    try:
        S = film.Studio(120, 180, samples=2, spec=model.display_spec(figure_parts=parts))
    except Exception as e:  # noqa: BLE001  (each GL backend raises its own)
        pytest.skip(f"no OpenGL here: {type(e).__name__}")
    try:
        assert S.model.geom_size[S.model.geom(model.FLOOR).id][:2].tolist() == [0, 0]               # a film can walk past the model's 10 m floor
        S.pose()
        with_her = S.shot(film.still_camera("body", 180.0)).astype(int)
        q = S.model.qpos0.copy()
        q[0] = 50.0
        S.pose(q)
        without = S.shot(film.still_camera("body", 180.0)).astype(int)
    finally:
        S.close()
    changed = (np.abs(with_her - without).max(2) > 40).mean()
    assert 0.05 < changed < 0.5
