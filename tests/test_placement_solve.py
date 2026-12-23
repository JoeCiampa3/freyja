"""tools/placement: the search and the verified slack on made-up cases whose answer is known (body plans brief 2, gate P1)."""
import numpy as np
import pytest

from placement_fixture import cylinder, problem, tube

from placement import bodies as bd, solve, verify

QUICK = solve.Settings(starts=8, refine=2, push=40, throws=3, rethrow=20, lps=40, more=0)


def best(p):
    X, s = p.search(0, QUICK)[0]
    rows = verify.margins(p, X)
    return s, verify.slack(rows), rows


def test_p1a_one_cylinder_centres_itself_in_a_tube():
    """Tube radius 60, shell 5, cylinder radius 40: 15 mm all round."""
    s, v, rows = best(problem(tube(60, 200), [cylinder(80, 100)]))
    assert v == pytest.approx(15.0, abs=0.5) and s == pytest.approx(v, abs=1.0)
    assert rows[0]["rule"] == "skin"


def test_p1b_three_cylinders_stack():
    """204 mm of tube less three 60 mm parts leaves two gaps of 12 mm, 7 beyond the 5 asked; the end planes ask for none."""
    s, v, rows = best(problem(tube(60, 204), [cylinder(90, 60)] * 3))
    assert v == pytest.approx(7.0, abs=1.0) and s == pytest.approx(v, abs=1.0)
    assert {r["rule"] for r in verify.binding(rows)} >= {"part to part", "end planes"}


def test_p1c_a_part_too_big_is_proved_impossible():
    assert "largest free ball" in verify.proofs(problem(tube(40, 200), [cylinder(90, 95)]))[0]
    assert verify.proofs(problem(tube(60, 200), [cylinder(80, 100)])) == []


def test_p1d_two_parts_that_cannot_share_come_out_short_without_a_proof():
    """160 mm of tube for 170 mm of parts and a 5 mm gap: 15 mm short, spread over the gap and both end planes, 5 each."""
    p = problem(tube(60, 160), [cylinder(90, 85)] * 2)
    s, v, rows = best(p)
    assert v == pytest.approx(-5.0, abs=1.0)
    assert verify.proofs(p) == []


def test_the_gradients_are_the_margins_slopes():
    p = problem(tube(60, 200), [cylinder(80, 100), {"type": "box", "half": [20.0, 15.0, 10.0]}])
    X = [(bd.rotation([0.2, 0.1, 0.0]), np.array([12.0, 3.0, -70.0]), 0), (bd.rotation([0.3, -0.5, 0.2]), np.array([4.0, 6.0, -140.0]), 0)]
    v, h, J, *_ = p.contacts(X, 12.0, 1e9)
    for i in range(2):
        for a in range(6):
            D = np.zeros((2, 6))
            D[i, a] = 1e-4
            v2 = p.contacts(p.move(X, D), 12.0, 1e9)[0]
            same = len(v2) == len(v)
            assert same
            d = np.abs((v2 - v) / 1e-4 - J[:, i, a])
            assert np.median(d) < 0.05 * (1 if a < 3 else 40)


def test_a_mirrored_part_moves_as_an_image():
    p = problem(tube(80, 200), [cylinder(40, 40)])
    p.movers[0].side = -1
    X = [(bd.rotation([0.2, 0.1, 0.3]), np.array([5.0, -30.0, -90.0]), 0)]
    (_, R, t, _, _), (_, R2, t2, _, mir) = p.bodies(X)
    assert mir and np.allclose(t2, t * [1, -1, 1]) and np.linalg.det(R2) == pytest.approx(1)
    q = np.array([3.0, 4.0, 5.0])
    assert np.allclose(R2 @ (q * [1, -1, 1]) + t2, (R @ q + t) * [1, -1, 1])


def test_a_search_repeats():
    p = lambda: problem(tube(60, 204), [cylinder(90, 60)] * 2)
    st = solve.Settings(starts=2, refine=1, push=10, throws=1, rethrow=5, lps=5)
    (Xa, a), (Xb, b) = p().search(3, st)[0], p().search(3, st)[0]
    assert a == b and all(np.array_equal(x[1], y[1]) for x, y in zip(Xa, Xb))
