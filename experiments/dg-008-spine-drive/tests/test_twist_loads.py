"""twist_loads.py: the cut model reproduces the record's torques, the projection is right, and the result file is current."""
import json
import sys
from pathlib import Path

import mujoco
import numpy as np
import pytest

SCRIPTS = Path(__file__).resolve().parents[1] / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))
import twist_loads as tl  # noqa: E402

RESULT = json.loads(tl.OUT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def arts():
    return tl.sl._articulators()


@pytest.fixture(scope="module")
def cuts(arts):
    return {a: tl.Cut(arts[a].model, "box", tl.HANDS[a]) for a in tl.sl.ARMS}


@pytest.fixture(scope="module")
def rows(arts, cuts):
    dof = tl.sl._adr(arts["hang"].model, "lsj_ax")[1]
    return tl.run(cuts, tl.hold_cases(arts), "thorax", dof), tl.run(cuts, tl.move_cases(arts), "thorax", dof)


def test_cut_model_reproduces_the_records_torques(rows):
    r = tl.reproduction(*rows)
    assert r["holds"] == 216 and r["moves"] == 24
    assert r["max_abs_diff_nm"] < 0.01 and r["moves_peak_max_abs_diff_nm"] < 0.01


def test_joint_axis_is_unit_and_points_up_and_back(cuts):
    _, n = tl.joint_in_thorax()
    assert abs(np.linalg.norm(n) - 1) < 1e-12
    assert n[2] > 0.9 and n[0] < 0
    m = cuts["hang"].m
    ax = np.array([m.jnt_axis[tl.sl._jid(m, "t89_" + k)] for k in ("bend_a", "bend_b", "twist")])
    assert np.allclose(ax @ ax.T, np.eye(3), atol=1e-12) and np.allclose(ax[2], n, atol=1e-12)


@pytest.mark.parametrize("kind", tl.SPLITS)
def test_the_two_pieces_recombine_to_the_thorax(kind):
    P, n = tl.joint_in_thorax()
    M, c, C = tl.thorax_mass_props()
    parts = tl.split_thorax(kind, P, n)
    if kind == "tilted":  # 60^3 cells: the second moments are short by 1/3600
        tol = 1e-3
    else:
        tol = 1e-9
    assert sum(p[0] for p in parts) == pytest.approx(M)
    assert np.allclose(sum(p[0] * p[1] for p in parts) / M, c, atol=1e-9)
    assert np.allclose(sum(p[2] + p[0] * np.outer(p[1] - c, p[1] - c) for p in parts), C, atol=tol)


def test_static_twist_equals_a_direct_sum_of_weights(arts, cuts):
    """No joint row here: sum m g x r over the bodies above the joint, on the record's own uncut model."""
    P, n = tl.joint_in_thorax()
    (mu, cu, _), _ = tl.split_thorax("box", P, n)
    art, m = arts["reach"], arts["reach"].model
    for pose in ((30.0, art.lim["L"], art.lim["A"]), (0.0, art.lim["L"], 0.0), (90.0, 0.0, -art.lim["A"])):
        q, qd, qdd = art.frame(*pose, "reach")
        d = mujoco.MjData(m)
        d.qpos[:] = q
        mujoco.mj_forward(m, d)
        b = tl.sl._bid(m, "thorax")
        R, x = d.xmat[b].reshape(3, 3), d.xpos[b]
        items = [(mu, x + R @ cu)] + [(m.body_mass[k], d.xipos[k]) for k in range(m.nbody) if k != b and tl.sl._is_desc(m, k, b)]
        M = -sum(np.cross(p - (x + R @ P), mk * m.opt.gravity) for mk, p in items)
        w = cuts["reach"].wrench(q, qd, qdd)
        assert w["twist_nm"] == pytest.approx(M @ R @ n, abs=1e-6)
        assert w["bend_nm"] == pytest.approx(np.linalg.norm(M - (M @ R @ n) * R @ n), abs=1e-6)


def test_result_file_headline_is_current(rows):
    holds, moves = rows
    h = RESULT["headline"]
    top = lambda r: abs(tl.peak(r)["twist_nm"])
    assert h["all_holds_nm"] == pytest.approx(top(holds), abs=1e-3)
    assert h["single_axis_hold_nm"] == pytest.approx(top([r for r in holds if tl.single_axis(r["case"])]), abs=1e-3)
    assert h["moves_nm"] == pytest.approx(top(moves), abs=1e-3)
    assert h["twist_nm"] == max(h["all_holds_nm"], h["moves_nm"])
    assert RESULT["motion"]["thorax"]["peak_speed_rad_s"] == pytest.approx(max(abs(r["speed_rad_s"]) for r in moves), abs=1e-3)


def test_walking_bound_formula_covers_the_projection(rows):
    """On the holds, where the rows are signed and simultaneous, the bound's formula is never below the projection it bounds."""
    _, n = tl.joint_in_thorax()
    s = n[[1, 0, 2]]
    assert all(np.abs(s) @ np.abs(r["tj_nm"]) >= abs(s @ np.array(r["tj_nm"])) - 1e-12 for r in rows[0])
    assert RESULT["walking"]["worst_p95_nm"] == pytest.approx(0.02 * 54.4 + 0.2687 * 18.09 + 0.963 * 2.26, abs=0.02)
