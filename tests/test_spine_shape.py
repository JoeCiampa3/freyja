"""Memo 130c (Joe's question, 2026-12-18): the shape measures of the pose table, on hand-built cases with closed-form answers. Surface
distance (nearest point on triangles, exact: 1e-9 mm against the closed form and against brute force), the rigid fit of the thorax (a known
motion recovered to 1e-9) and the silhouette gap (a sphere moved by 5 mm, within the 0.5 mm the 0.25 mm raster allows; set before any
result, memo 130c Tolerances)."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import spine_shape as ss  # noqa: E402

EXACT_MM = 1e-9
SIL_MM = 0.5


def _sphere(r=100.0, n_lat=60, n_lon=120, centre=(0.0, 1000.0, 0.0)):
    """A closed UV sphere of quads (poles as degenerate quads), vertices (n, 3) and quads (m, 4)."""
    V = [[0.0, r, 0.0]]
    for i in range(1, n_lat):
        th = math.pi * i / n_lat
        for j in range(n_lon):
            ph = 2 * math.pi * j / n_lon
            V.append([r * math.sin(th) * math.cos(ph), r * math.cos(th), r * math.sin(th) * math.sin(ph)])
    V.append([0.0, -r, 0.0])
    ring = lambda i, j: 1 + (i - 1) * n_lon + (j % n_lon)   # noqa: E731
    Q = [[0, 0, ring(1, j + 1), ring(1, j)] for j in range(n_lon)]
    for i in range(1, n_lat - 1):
        Q += [[ring(i, j), ring(i, j + 1), ring(i + 1, j + 1), ring(i + 1, j)] for j in range(n_lon)]
    last = len(V) - 1
    Q += [[ring(n_lat - 1, j), ring(n_lat - 1, j + 1), last, last] for j in range(n_lon)]
    return np.array(V) + np.array(centre), np.array(Q)


# -- surface distance

def test_surface_distance_to_one_triangle_is_the_closed_form_in_every_zone():
    V = np.array([[0.0, 0.0, 0.0], [10.0, 0.0, 0.0], [0.0, 10.0, 0.0]])
    T = np.array([[0, 1, 2]])
    P = np.array([[2.0, 2.0, 5.0],        # over the face: 5
                  [-3.0, -4.0, 0.0],      # past vertex A: 5
                  [5.0, -3.0, 4.0],       # past edge AB: (5, 0, 0), sqrt(9 + 16)
                  [10.0, 10.0, 0.0],      # past edge BC (x + y = 10): 10 / sqrt 2
                  [12.0, -1.0, 0.0],      # past vertex B: sqrt(4 + 1)
                  [-2.0, 5.0, 1.0]])      # past edge AC: sqrt(4 + 1)
    want = [5.0, 5.0, 5.0, 10.0 / math.sqrt(2.0), math.sqrt(5.0), math.sqrt(5.0)]
    assert ss.surface_distance(P, V, T) == pytest.approx(want, abs=EXACT_MM)


def test_the_pruned_search_equals_brute_force_on_a_closed_mesh():
    V, Q = _sphere(n_lat=16, n_lon=24)
    T = ss.triangles(Q)
    rng = np.random.default_rng(130)
    P = V.mean(0) + rng.normal(scale=80.0, size=(400, 3))
    got = ss.surface_distance(P, V, T)
    A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
    for i in range(0, len(P), 37):
        q = np.repeat(P[i][None], len(T), 0)
        bf = np.linalg.norm(ss.closest_points(q, A, B, C) - q, axis=1).min()
        assert got[i] == pytest.approx(bf, abs=EXACT_MM)


def test_a_vertex_of_the_target_is_at_distance_zero_so_surface_never_exceeds_the_vertex_metric():
    V, Q = _sphere(n_lat=16, n_lon=24)
    T = ss.triangles(Q)
    assert np.abs(ss.surface_distance(V, V, T)).max() <= EXACT_MM


def test_triangles_split_each_quad_on_its_first_diagonal():
    assert ss.triangles(np.array([[4, 5, 6, 7]])).tolist() == [[4, 5, 6], [4, 6, 7]]


def test_region_stats_are_max_p95_and_count_per_region():
    d = np.arange(1.0, 101.0)
    masks = {"back": d > 50, "front": d <= 50}
    s = ss.stats(d, masks)
    assert s["back"] == {"max_mm": 100.0, "p95_mm": pytest.approx(float(np.percentile(d[50:], 95))), "vertices": 50}
    assert s["front"]["max_mm"] == 50.0


# -- the thorax fit

def test_the_rigid_fit_recovers_a_known_motion_and_names_it():
    rng = np.random.default_rng(1)
    A = rng.normal(scale=100.0, size=(300, 3)) + [0.0, 1200.0, 0.0]
    rv = np.array([3.0, -5.0, 10.0])
    th = np.radians(np.linalg.norm(rv))
    k = rv / np.linalg.norm(rv)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
    shift = np.array([-20.0, 7.0, 3.0])
    B = (A - A.mean(0)) @ R.T + A.mean(0) + shift
    fit = ss.rigid_fit(A, B)
    assert np.abs(ss.apply_fit(fit, A) - B).max() <= 1e-9
    n = ss.fit_numbers(fit)
    assert n["shift_mm"] == pytest.approx(shift.tolist(), abs=1e-9)
    assert n["shift_norm_mm"] == pytest.approx(float(np.linalg.norm(shift)), abs=1e-9)
    assert n["rotation_vector_deg"] == pytest.approx(rv.tolist(), abs=1e-9)
    assert n["rotation_deg"] == pytest.approx(float(np.linalg.norm(rv)), abs=1e-9)


def test_the_rigid_fit_of_a_body_to_itself_is_the_identity():
    rng = np.random.default_rng(2)
    A = rng.normal(size=(50, 3))
    n = ss.fit_numbers(ss.rigid_fit(A, A))
    assert n["shift_norm_mm"] <= 1e-12 and n["rotation_deg"] <= 1e-9


# -- the silhouette

def _outlines(Va, Vb, Q, view):
    T = ss.triangles(Q)
    keep = np.ones(len(Va), bool)
    cut = np.zeros(len(Va), bool)
    a = ss.Outline(Va, T, view, keep, cut)
    b = ss.Outline(Vb, T, view, keep, cut)
    return ss.silhouette_gap(a, b)


def test_a_sphere_moved_back_by_5_mm_shows_5_mm_from_the_side_and_nothing_from_behind():
    V, Q = _sphere()
    W = V + [-5.0, 0.0, 0.0]
    side = _outlines(W, V, Q, "side")
    behind = _outlines(W, V, Q, "behind")
    assert side["gap_mm"] == pytest.approx(5.0, abs=SIL_MM)
    assert behind["gap_mm"] == pytest.approx(0.0, abs=SIL_MM)


def test_a_sphere_moved_sideways_by_5_mm_shows_5_mm_from_behind_and_nothing_from_the_side():
    V, Q = _sphere()
    W = V + [0.0, 0.0, 5.0]
    assert _outlines(W, V, Q, "behind")["gap_mm"] == pytest.approx(5.0, abs=SIL_MM)
    assert _outlines(W, V, Q, "side")["gap_mm"] == pytest.approx(0.0, abs=SIL_MM)


def test_from_behind_only_the_outline_facing_sideways_is_measured():
    """A sphere moved up 5 mm: from the side every outline point counts, so the gap is 5; from behind only the points whose outward normal
    is within 45 deg of horizontal, and a point at angle phi from horizontal is d |sin phi| from the moved circle (d << r): 5 sin 45."""
    V, Q = _sphere()
    W = V + [0.0, 5.0, 0.0]
    assert _outlines(W, V, Q, "side")["gap_mm"] == pytest.approx(5.0, abs=SIL_MM)
    assert _outlines(W, V, Q, "behind")["gap_mm"] == pytest.approx(5.0 * math.sin(math.radians(45.0)), abs=SIL_MM)
    o = ss.Outline(V, ss.triangles(Q), "behind", np.ones(len(V), bool), np.zeros(len(V), bool))
    rel = o.query[o.measured] - [0.0, 1000.0]
    ang = np.degrees(np.arctan2(np.abs(rel[:, 1]), np.abs(rel[:, 0])))       # the radial normal's angle from horizontal
    assert ang.max() <= 45.0 + 1.0
    assert o.measured.mean() == pytest.approx(0.5, abs=0.02)


def test_the_outline_is_a_closed_curve_on_the_spheres_rim_and_resamples_at_1_mm():
    V, Q = _sphere(r=100.0)
    o = ss.Outline(V, ss.triangles(Q), "side", np.ones(len(V), bool), np.zeros(len(V), bool))
    r = np.linalg.norm(o.curve - [0.0, 1000.0], axis=1)
    assert r.max() <= 100.0 + SIL_MM and r.min() >= 100.0 * math.cos(math.pi / 120) - SIL_MM
    c = o.at(1.0)
    step = np.linalg.norm(np.diff(c, axis=0), axis=1)
    assert step.max() <= 1.0 + 1e-6 and len(c) == pytest.approx(2 * math.pi * 100.0, rel=0.01)


def test_outline_points_labelled_off_the_portion_or_on_the_cut_are_not_measured():
    """Only the measured portion's points are measured from; the other outline is the target whole. Half the sphere's vertices kept: the
    gap from the kept half alone."""
    V, Q = _sphere()
    T = ss.triangles(Q)
    W = V.copy()
    W[V[:, 0] > 0] += [8.0, 0.0, 0.0]          # the front half bulges 8 mm forward (and the seam stretches)
    keep = V[:, 0] < -20.0                     # measure from the back only
    none = np.zeros(len(V), bool)
    a = ss.Outline(W, T, "side", keep, none)
    b = ss.Outline(V, T, "side", keep, none)
    assert ss.silhouette_gap(a, b)["gap_mm"] == pytest.approx(0.0, abs=SIL_MM)
    cut = V[:, 0] < 1e9                        # every vertex on the cut: nothing measured
    a = ss.Outline(W, T, "side", keep, cut)
    b = ss.Outline(V, T, "side", keep, cut)
    g = ss.silhouette_gap(a, b)
    assert g["gap_mm"] == 0.0 and g["points"] == [0, 0]


def test_a_gap_that_is_zero_in_the_file_has_no_place_and_a_real_one_keeps_its_own():
    """Memo 135c: at a 0.0 mm gap float noise chose the marked point, so the file differed between PCs."""
    V, Q = _sphere()
    for dx in (0.0, 1e-9):
        for view in ("side", "behind"):
            g = _outlines(V + [-dx, 0.0, 0.0], V, Q, view)
            assert round(g["gap_mm"], ss.GAP_DECIMALS) == 0.0 and g["at_mm"] is None and g["on"] is None
    for dx in (0.5, 5.0, -5.0):                # moved back, and forward: outside the other outline on one side, inside it on the other
        g = _outlines(V + [-dx, 0.0, 0.0], V, Q, "side")
        assert g["gap_mm"] > 0.1 and len(g["at_mm"]) == 2 and g["on"] in ("machine", "human")


def test_the_committed_pose_table_places_every_gap_but_the_zero_ones():
    seen = []

    def walk(o):
        if isinstance(o, dict):
            if "gap_mm" in o and "at_mm" in o:
                seen.append(o)
            o = list(o.values())
        if isinstance(o, list):
            for v in o:
                walk(v)
    walk(json.loads((ROOT / "data/skeleton/spine_diff.json").read_text(encoding="utf-8")))
    assert len(seen) > 300 and any(g["gap_mm"] == 0.0 for g in seen)
    assert [g for g in seen if (g["at_mm"] is None) != (g["gap_mm"] == 0.0) or (g["on"] is None) != (g["at_mm"] is None)] == []
