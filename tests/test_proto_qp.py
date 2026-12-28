"""
The controller's time per answer (memo 129t). The QP's own solver sim/controllers/wbc_dual.py: its answers meet the optimality
conditions, whatever set it starts from, agree with osqp's where osqp is asked to be exact, and break limits that cannot all be met
as little as possible. The two solvers inside wbc_qp on the controller's own problem. And the planner's and the arm limits' small
helpers, which were rewritten for speed, against the plain way of working the same thing out.
"""
import copy
import itertools
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import simrun  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
WBC = simrun.load_controller({"name": "wbc"})
part = lambda name: sys.modules[f"freyja_controller_{name}"]  # noqa: E731
dual = part("wbc_dual")


def problem(seed, n=8, m=14, eq=2, spread=3.0):
    """A random strictly convex problem that has a point meeting every row, its cost's stiffnesses spread over 10^spread."""
    r = np.random.default_rng(seed)
    Q = np.linalg.qr(r.normal(size=(n, n)))[0]
    H = Q @ np.diag(10.0 ** r.uniform(-spread / 2, spread / 2, n)) @ Q.T
    H, g, A, x0 = 0.5 * (H + H.T), r.normal(size=n) * 3.0, r.normal(size=(m, n)), r.normal(size=n)
    v = A @ x0
    lo, up = v - r.uniform(0.0, 0.6, m), v + r.uniform(0.0, 0.6, m)
    lo[:eq] = up[:eq] = v[:eq]
    up[eq] = np.inf
    lo[eq + 1] = -np.inf
    return H, g, A, lo, up


def optimal(H, g, A, lo, up, ans, tol):
    """The optimality conditions: every row met, the cost's slope balanced by the active rows alone, each pushing the right way."""
    x = ans["x"]
    v = A @ x
    assert (v <= up + tol).all() and (v >= lo - tol).all()
    act = [(i, 0.0) for i in np.flatnonzero(lo == up)] + list(ans["active"])
    if act:
        rows = np.array([i for i, _ in act])
        lam = np.linalg.lstsq(A[rows].T, -(H @ x + g), rcond=None)[0]
        assert np.abs(A[rows].T @ lam + H @ x + g).max() < 1e2 * tol
        for (i, side), k in zip(act, lam):
            assert side == 0.0 or (k * side >= -1e2 * tol and abs(v[i] - (up[i] if side > 0 else lo[i])) < tol)
    else:
        assert np.abs(H @ x + g).max() < 1e2 * tol


# ------------------------------------------------------------------------------ the solver

@pytest.mark.parametrize("seed", range(40))
def test_the_answer_meets_the_optimality_conditions(seed):
    p = problem(seed, n=8 + seed % 5, m=14 + seed % 9, eq=seed % 4)
    ans = dual.solve(*p)
    assert ans["status"] == "solved"
    optimal(*p, ans, 1e-6)


def test_the_first_guess_changes_the_work_and_not_the_answer():
    """A right guess is one set tried; a wrong or impossible one costs sets, never accuracy."""
    r = np.random.default_rng(7)
    more = 0
    for seed in range(20):
        p = problem(seed)
        cold = dual.solve(*p)
        warm = dual.solve(*p, cold["active"])
        assert np.abs(warm["x"] - cold["x"]).max() < 1e-9 and warm["iter"] == 1 and sorted(warm["active"]) == sorted(cold["active"])
        for _ in range(5):
            wrong = [(int(i), float(r.choice([-1.0, 1.0]))) for i in r.permutation(len(p[3]))[:r.integers(1, 12)]]
            assert np.abs(dual.solve(*p, wrong)["x"] - cold["x"]).max() < 1e-7
        more += cold["iter"] > 1
    assert more > 10                                     # the problems do have active rows


@pytest.mark.parametrize("seed", range(6))
def test_osqp_told_to_be_exact_gives_the_same_answer(seed):
    import osqp
    from scipy import sparse
    H, g, A, lo, up = problem(100 + seed, n=12, m=25, eq=3)
    s = osqp.OSQP()
    s.setup(P=sparse.csc_matrix(np.triu(H)), q=g, A=sparse.csc_matrix(A), l=lo, u=up, verbose=False, eps_abs=1e-9, eps_rel=1e-9, max_iter=200000)
    assert np.abs(s.solve().x - dual.solve(H, g, A, lo, up)["x"]).max() < 1e-5


def test_rows_that_say_the_same_thing_twice_do_no_harm():
    """As a point's friction rows at no load: more rows meet at the answer than there are unknowns."""
    H, g, A, lo, up = problem(3)
    p = (H, g, np.vstack([A, A, 2.0 * A[4:]]), np.concatenate([lo, np.where(lo == up, -np.inf, lo), 2.0 * lo[4:]]),
         np.concatenate([up, up, 2.0 * up[4:]]))
    a, b = dual.solve(H, g, A, lo, up)["x"], dual.solve(*p)["x"]
    assert np.abs(a - b).max() < 1e-7
    # a cone's tip: |x| <= z, |y| <= z, z <= 0 and -z <= 0
    cone = np.array([[1.0, 0, -1], [-1, 0, -1], [0, 1, -1], [0, -1, -1], [0, 0, 1], [0, 0, -1]])
    x = dual.solve(np.eye(3), np.array([-1.0, 2.0, -3.0]), cone, np.full(6, -np.inf), np.zeros(6))["x"]
    assert np.abs(x).max() < 1e-7


def test_limits_that_cannot_all_be_met_are_broken_evenly_and_as_little_as_possible():
    H, g = np.eye(2), np.zeros(2)
    x = dual.solve(H, g, np.array([[1.0, 0.0], [1.0, 0.0]]), np.array([1.0, -np.inf]), np.array([np.inf, 0.0]))["x"]
    assert abs(x[0] - 0.5) < 1e-6 and abs(x[1]) < 1e-6        # at least 1 and at most 0


def test_equalities_that_contradict_or_repeat_each_other_are_no_problem_it_solves():
    ans = dual.solve(np.eye(2), np.zeros(2), np.array([[1.0, 1.0], [1.0, 1.0]]), np.array([1.0, 2.0]), np.array([1.0, 2.0]))
    assert ans["x"] is None and "depend" in ans["status"]
    assert dual.solve(-np.eye(2), np.zeros(2), np.eye(2), -np.ones(2), np.ones(2))["x"] is None


def test_the_smallest_problems_by_trying_every_active_set():
    """Three unknowns, five rows: the best of all points where some rows hold with equality."""
    for seed in range(15):
        H, g, A, lo, up = problem(300 + seed, n=3, m=5, eq=0, spread=1.0)
        best = math.inf
        for k in range(4):
            for rows in itertools.combinations(range(5), k):
                for sides in itertools.product((0, 1), repeat=k):
                    b = np.array([(lo, up)[s][i] for i, s in zip(rows, sides)])
                    if not np.isfinite(b).all():
                        continue
                    R = A[list(rows)]
                    K = np.block([[H, R.T], [R, np.zeros((k, k))]])
                    x = np.linalg.solve(K, np.concatenate([-g, b]))[:3]
                    if (A @ x <= up + 1e-9).all() and (A @ x >= lo - 1e-9).all():
                        best = min(best, 0.5 * x @ H @ x + g @ x)
        x = dual.solve(H, g, A, lo, up)["x"]
        assert abs(0.5 * x @ H @ x + g @ x - best) < 1e-6


# ------------------------------------------------------------------------------ inside the controller

def controller(solver, scenario="stand", **changes):
    scn = proto.load_scenario(scenario)
    su = proto.setup(scn, 0, gates=GATES, options=OPTIONS)
    mod = simrun.load_controller({"name": "wbc"})
    params = {**scn["params"], "qp_solver": solver, **changes}
    mod.reset(copy.deepcopy(su.derived.model), {**params, "actuated": list(su.actuated), "dt": float(su.derived.model.opt.timestep)})
    return su, mod


def seen(su, t, push=0.0):
    w = su.derived.model.body_mass.sum() * 9.81
    v = su.data.qvel.copy()
    v[0] += push
    return {"t": t, "qpos": su.data.qpos.copy(), "qvel": v, "command": (0.0, 0.0, 0.0),
            "foot_force": {s: np.array([0.0, 0.0, 0.5 * w]) for s in ("right", "left")}}


def test_every_scenario_of_the_whole_body_controller_names_the_dual_solver():
    n = 0
    for f in sorted((REPO / "sim" / "scenarios" / "proto").glob("*.yaml")):
        if f.stem in ("gates", "options"):
            continue
        try:
            scn = proto.load_scenario(f.stem)
        except Exception:                                # not a scenario (data files)
            continue
        if (scn.get("controller") or {}).get("name") == "wbc":
            assert scn["params"]["qp_solver"] == "dual", f.name
            n += 1
    assert n >= 6


def test_both_solvers_give_the_controller_the_same_torques():
    """Standing and pushed at 0.3 m/s: osqp told to be exact, and the dual solver at once."""
    exact = {**proto.load_scenario("stand")["params"]["osqp"], "eps_abs": 1e-8, "eps_rel": 1e-8, "max_iter": 200000}
    for push in (0.0, 0.3):
        u = []
        for solver in ("osqp", "dual"):
            su, mod = controller(solver, osqp=exact)
            for k in range(3):
                tau = mod.act(seen(su, 1.0 + 0.002 * k, push))
            assert mod.controller().last["res"]["ok"]
            u.append(tau)
        assert np.abs(u[0] - u[1]).max() < 0.05, push                      # N m


def test_a_quiet_stand_is_answered_from_the_first_guess():
    su, mod = controller("dual")
    its = []
    for k in range(6):
        mod.act(seen(su, 1.0 + 0.002 * k))
        its.append(mod.controller().last["res"]["iter"])
    assert its[-1] == 1 and mod.controller().qp.active


def test_a_problem_without_a_solution_is_reported_and_the_last_answer_kept():
    """Each foot has to carry half her weight on points that may carry nothing to speak of: no solution, with either solver."""
    for solver in ("osqp", "dual"):
        su, mod = controller(solver)
        mod.act(seen(su, 1.0))
        c = mod.controller()
        qp, r = c.qp, c.robot
        x, n = qp.x.copy(), qp.np_
        res = qp.solve(r.M, r.h, np.zeros((3 * n, r.nv)), [(np.eye(r.nv), np.zeros(r.nv), 1.0)], [None, None], np.ones(n, dtype=bool),
                       fz_max_scale=np.full(n, 1e-3), foot_min_load=np.full(2, 0.5 * r.mass * r.g))
        assert not res["ok"] and np.array_equal(qp.x, x), (solver, res["status"])


# ------------------------------------------------------------------------------ the rewritten helpers

def test_rotation_vectors_and_matrices_are_scipys():
    from scipy.spatial.transform import Rotation
    r = np.random.default_rng(1)
    for v in [np.zeros(3), 1e-13 * np.ones(3), *(r.normal(size=(30, 3)))]:
        assert np.abs(WBC.rotmat(v) - Rotation.from_rotvec(v).as_matrix()).max() < 1e-12
        assert np.abs(WBC.rotvec(WBC.rotmat(v)) - Rotation.from_rotvec(v).as_rotvec()).max() < 1e-7


def test_the_arms_small_matrices_are_numpys():
    arms, r = part("wbc_arms"), np.random.default_rng(2)
    for _ in range(20):
        A, a, b = r.normal(size=(3, 3)), r.normal(size=3), r.normal(size=3)
        inv, det = arms.inverse(A)
        assert np.allclose(inv, np.linalg.inv(A), rtol=1e-9) and abs(det - np.linalg.det(A)) < 1e-12
        assert np.array_equal(arms.cross(a, b), np.cross(a, b))
    assert arms.inverse(np.zeros((3, 3))) == (None, 0.0)


def test_the_paths_trace_keeps_the_last_points_and_knows_of_turns_in_them():
    tr, plain, r = part("wbc_walk").Trace(50), [], np.random.default_rng(3)
    for k in range(400):
        turning = 120 <= k < 140 or k == 300
        row = (0.0 if k < 130 and turning else 0.01, r.normal(), r.normal(), r.normal(), 0.4 if turning else 0.0)
        tr.append(row)
        plain = (plain + [row])[-50:]
        assert len(tr) == len(plain) and np.array_equal(tr.rows(), np.array(plain))
        assert tr.turned() == any(g[4] for g in plain) and tr.turned_on_the_spot() == any(g[0] == 0.0 and g[4] != 0.0 for g in plain), k
    tr.clear()
    assert len(tr) == 0 and not tr.turned() and not tr.turned_on_the_spot()


def test_the_convex_hull_and_the_clipping_to_it():
    bal, r = part("wbc_balance"), np.random.default_rng(4)
    from scipy.spatial import ConvexHull
    for _ in range(20):
        pts = r.normal(size=(12, 2))
        hull = bal.convex_hull(pts)
        want = pts[ConvexHull(pts).vertices]
        assert {tuple(p) for p in hull} == {tuple(p) for p in want}
        for p in r.normal(size=(5, 2)) * 2.0:
            q = bal.clip_to_polygon(p, hull)
            e = np.roll(hull, -1, axis=0) - hull
            inside = bool((e[:, 0] * (p[1] - hull[:, 1]) - e[:, 1] * (p[0] - hull[:, 0]) >= 0).all())
            t = np.clip(((p - hull) * e).sum(1) / (e * e).sum(1), 0.0, 1.0)[:, None]
            near = np.linalg.norm(hull + t * e - p, axis=1).min()
            assert np.array_equal(q, p) if inside else abs(np.linalg.norm(q - p) - near) < 1e-12


def test_the_walks_phases_are_kept_per_speed():
    walk = part("wbc_walk")
    p = proto.load_scenario("walk-1p4")["params"]
    w = walk.Walker({**p, **p["walk_overrides"]}, 500.0, None)
    for v in (0.5, 1.4, 0.5, 0.9):
        w.v = v
        T, ds, ss = walk.step_timing(v, w.p)
        shift, unload, swing = w.phases()
        assert w.phases() == (shift, unload, swing) and abs(shift + unload - ds) < 1e-12 and swing == ss
