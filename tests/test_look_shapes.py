"""The shape look (memo 142b, tools/look/mannequin.py): the jointed mannequin is drawing only, each solid is closed and rides one body, and the
figure is chosen by name."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(REPO / "tools"), str(REPO / "sim/scripts"), str(REPO / "tests")]

import mujoco as mj  # noqa: E402

from look import cli, mannequin, model  # noqa: E402
from test_look import physics_differences  # noqa: E402


@pytest.fixture(scope="module")
def parts():
    return mannequin.build(model.load_style(figure="shapes"))


@pytest.fixture(scope="module")
def dressed(parts):
    return model.display_model(figure_parts=parts)


@pytest.fixture(scope="module")
def plain():
    return mj.MjModel.from_xml_path(str(model.MODEL))


def test_every_physics_array_of_the_model_is_unchanged(plain, dressed):
    assert dressed.nskin > 0 and physics_differences(plain, dressed) == []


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
    assert ends[0][2] > 0 and ends[0][2] == ends[1][2]
    assert np.array_equal(ends[0][0], ends[1][0]) and np.array_equal(ends[0][1], ends[1][1])


BODIES = [n for n, _ in __import__("envelope.skin", fromlist=["skin"]).body_origins()]


def test_each_solid_rides_one_body_but_the_waist_and_every_body_has_one(parts):
    trunk = [BODIES.index(b) for b in ("pelvis", "abdomen", "thorax")]
    drawn = set()
    for p in parts:
        assert np.isfinite(p.V).all() and p.T.min() >= 0 and p.T.max() < len(p.V), p.name
        assert np.allclose(p.W.sum(1), 1) and p.W.min() >= 0, p.name
        soft = ((p.W != 0) & (p.W != 1)).any(1)
        if p.name == "shell":
            assert soft.any() and np.allclose(p.W[soft][:, trunk].sum(1), 1)
        elif not p.name.startswith(("upper_", "sole_")):                                           # a shoe bends at the toes
            assert not soft.any(), p.name
        drawn |= {BODIES[j] for j in np.flatnonzero(p.W.any(0))}
    assert drawn == set(BODIES)


def test_the_waists_ends_stay_with_the_pelvis_and_the_chest(parts):
    """A waist that turned as one rigid piece stood out as a wedge above the pelvis when she bent forward (memo 142c)."""
    shell, = [p for p in parts if p.name == "shell"]
    low, waist, high = (BODIES.index(b) for b in ("pelvis", "abdomen", "thorax"))
    assert not (shell.W[:, waist] == 1).any() or shell.V[shell.W[:, waist] == 1][:, 2].min() > 1.04
    z = shell.V[:, 2]
    near = shell.W[:, waist] > 0
    assert z[near].min() >= 0.969 and z[near].max() <= 1.13                                         # between the two joints, not past them
    both = near & (shell.W[:, low] > 0)
    order = np.argsort(z[both])
    assert np.corrcoef(z[both][order], shell.W[both, low][order])[0, 1] < -0.9


def test_a_dark_ring_stands_out_at_each_shoulder(parts):
    joint, = [p for p in parts if p.name == "joint"]
    shell, = [p for p in parts if p.name == "shell"]
    st, chest = model.load_style(figure="shapes"), BODIES.index("thorax")
    for sign in (-1, 1):
        ring = joint.V[(joint.W[:, chest] == 1) & (np.sign(joint.V[:, 1]) == sign)]
        assert len(ring) > 100
        c = ring.mean(0)
        at = shell.V[(shell.W[:, chest] == 1) & (np.abs(shell.V[:, 1] - sign * st["collar_y_m"]) < 0.004)]
        top = at[np.abs(at[:, 0] - c[0]) < 0.02][:, 2].max()
        assert ring[:, 2].max() > top + 0.002                                                      # clear of the chest above
    assert st["collar_m"] > st["shoulder_m"]                                                       # and wider than the arm that leaves it


def test_the_two_sides_mirror_each_other(parts):
    P = {p.name: p for p in parts}
    for k in ("hand", "upper", "sole"):
        a, b = P[f"{k}_right"].V, P[f"{k}_left"].V
        assert np.allclose([a[:, 0].max(), a[:, 1].min(), a[:, 2].min()], [b[:, 0].max(), -b[:, 1].max(), b[:, 2].min()], atol=2e-3), k


def test_the_soles_stand_on_the_floor(parts):
    for p in parts:
        assert p.V[:, 2].min() > -1e-3, p.name
        if p.name.startswith("sole_"):
            assert abs(p.V[:, 2].min()) < 1e-3


def test_a_loft_follows_the_outline_it_is_given_and_faces_outward():
    a = np.linspace(0, 2 * np.pi, 60, endpoint=False)
    P = np.vstack([np.c_[0.10 * np.cos(a), 0.05 * np.sin(a), np.full(60, z)] for z in np.linspace(0, 1, 200)])
    V, F = mannequin.loft(P, 0.9, 0.1, (0.05, 0.05), around=0.002)
    mid = V[np.abs(V[:, 2] - 0.5) < 0.05]
    assert np.allclose([mid[:, 0].max(), mid[:, 1].max()], [0.10, 0.05], atol=1e-3)
    assert np.allclose([V[:, 2].min(), V[:, 2].max()], [0.1, 0.9], atol=1e-9)
    T = mannequin.geom.triangles(F)
    volume = np.einsum("ij,ij->i", V[T[:, 0]], np.cross(V[T[:, 1]], V[T[:, 2]])).sum() / 6
    assert 0.95 < volume / (np.pi * 0.10 * 0.05 * 0.8) < 1.0                                       # positive: the faces turn outward


def test_the_figure_is_chosen_by_name(tmp_path, monkeypatch):
    monkeypatch.setattr(mannequin, "build", lambda style, detail: [style["schema"], detail])
    assert model.parts(1, cache=tmp_path, figure="shapes") == ["mannequin-look/1", 1]
    assert [f.name.split("-")[0] for f in tmp_path.iterdir()] == ["shapes"]
    with pytest.raises(model.LookError, match="human, shapes"):
        model.parts(1, cache=tmp_path, figure="robot")
    assert cli.build_parser().parse_args(["still", "--out", "a.png", "--figure", "shapes"]).figure == "shapes"
    assert cli.build_parser().parse_args(["sheet", "--out", "a.png"]).figure == "human"


def test_the_live_view_takes_the_shape_look(parts, monkeypatch):
    import simrun
    import viewscenario
    asked = []
    monkeypatch.setattr(model, "parts", lambda *a, figure="human", **k: asked.append(figure) or parts)
    for look in (True, "human", "shapes"):
        assert viewscenario.build(simrun.load_scenario("hold_pose"), look=look)[0].nskin == len(parts)
    assert asked == ["human", "human", "shapes"]
