"""tools/skeleton: the published-skeleton fit (memo 108). Synthetic geometry only; the BodyParts3D files stay outside the repo."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import fit, geometry  # noqa: E402


def icosphere(r=30.0, levels=3, centre=(0.0, 0.0, 0.0)):
    t = (1 + 5 ** 0.5) / 2
    v = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t), (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    f = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4), (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2),
         (3, 2, 6), (3, 6, 8), (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    v = [np.array(p, float) / np.linalg.norm(p) for p in v]
    for _ in range(levels):
        mid, nf = {}, []

        def m(a, b):
            k = (min(a, b), max(a, b))
            if k not in mid:
                p = v[a] + v[b]
                v.append(p / np.linalg.norm(p))
                mid[k] = len(v) - 1
            return mid[k]
        for a, b, c in f:
            ab, bc, ca = m(a, b), m(b, c), m(c, a)
            nf += [(a, ab, ca), (b, bc, ab), (c, ca, bc), (ab, bc, ca)]
        f = nf
    return np.array(v) * r + np.array(centre), np.array(f)


def tube(rx, rz, y0, y1, n=96, rings=40, cx=0.0, cz=0.0):
    """A closed elliptic cylinder along y (x anterior semi-axis rx, z lateral semi-axis rz), outward faces."""
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    ys = np.linspace(y0, y1, rings)
    V = [(cx + rx * np.cos(a), y, cz + rz * np.sin(a)) for y in ys for a in th]
    F = []
    for i in range(rings - 1):
        for j in range(n):
            a, b = i * n + j, i * n + (j + 1) % n
            c, d = a + n, b + n
            F += [(a, c, b), (b, c, d)]
    V += [(cx, y0, cz), (cx, y1, cz)]
    bot, top = len(V) - 2, len(V) - 1
    for j in range(n):
        F.append((bot, j, (j + 1) % n))
        F.append((top, (rings - 1) * n + (j + 1) % n, (rings - 1) * n + j))
    return np.array(V, float), np.array(F)


def merge(*meshes):
    V, F, base = [], [], 0
    for v, f in meshes:
        V.append(v)
        F.append(f + base)
        base += len(v)
    return np.vstack(V), np.vstack(F)


def test_bodyparts3d_to_isb_is_a_proper_rotation_with_right_and_anterior_positive():
    R = geometry.bp3d_to_isb(np.eye(3))
    assert np.isclose(np.linalg.det(R), 1.0)
    # BodyParts3D: x to the body's left, y posterior, z up. A point on the right (x < 0) and in front (y < 0) lands at z > 0 and x > 0.
    p = geometry.bp3d_to_isb(np.array([[-10.0, -20.0, 1000.0]]))[0]
    assert p.tolist() == [20.0, 1000.0, 10.0]


def test_the_closed_mesh_volume_and_voxel_fill_agree_on_a_sphere():
    v, f = icosphere(30.0)
    exact = 4 / 3 * np.pi * 30.0 ** 3
    assert geometry.mesh_volume(v, f) == pytest.approx(exact, rel=0.01)
    h = 1.0
    o = np.array([-40.0, -40.0, -40.0])
    inside = geometry.voxel_inside(v, f, o, h, (80, 80, 80))
    assert inside.sum() * h ** 3 == pytest.approx(exact, rel=0.02)


def test_the_torso_loop_skips_the_arm_loops_and_reads_the_radius():
    torso = tube(100.0, 140.0, 0.0, 400.0)
    arm_r = tube(30.0, 30.0, 0.0, 400.0, cz=200.0)
    arm_l = tube(30.0, 30.0, 0.0, 400.0, cz=-200.0)
    V, F = merge(torso, arm_r, arm_l)
    L = geometry.torso_loop(V, F, 200.0)
    assert np.abs(L[:, 1]).max() == pytest.approx(140.0, abs=0.5)
    front, back = geometry.midline_extent(L)
    assert front == pytest.approx(100.0, abs=0.5) and back == pytest.approx(-100.0, abs=0.5)


def test_the_sphere_fit_finds_a_femoral_head_centre():
    v, _ = icosphere(23.0, centre=(90.0, 820.0, 81.0))
    c, r = geometry.sphere_fit(v)
    assert np.allclose(c, (90.0, 820.0, 81.0), atol=1e-6) and r == pytest.approx(23.0)


def test_the_slice_warp_carries_an_inner_bone_with_its_skin():
    """Source skin 100 x 140 mm (AP x lateral half-axes), target skin 80 x 105 shifted 10 mm forward: an inner tube scales by the same ratios."""
    src_skin = tube(100.0, 140.0, 900.0, 1500.0)
    dst_skin = tube(80.0, 105.0, 900.0, 1500.0, cx=10.0)
    hmap = fit.HeightMap(bp=[1000.0, 1100.0, 1400.0], fr=[1000.0, 1100.0, 1400.0])
    st = fit.stations(dst_skin, src_skin, np.zeros((0, 3)), hmap, np.arange(1050.0, 1451.0, 10.0))
    warp = fit.SliceWarp(st, hmap, czb=0.0, lateral="measured")
    bone = np.array([[60.0, 1200.0, 0.0], [-60.0, 1200.0, 0.0], [0.0, 1200.0, 90.0]])
    out = warp(bone)
    assert out[0].tolist() == pytest.approx([58.0, 1200.0, 0.0], abs=0.6)
    assert out[1].tolist() == pytest.approx([-38.0, 1200.0, 0.0], abs=0.6)
    assert out[2].tolist() == pytest.approx([10.0, 1200.0, 67.5], abs=0.6)


def test_the_height_map_passes_through_its_landmarks_and_extends_with_the_end_slopes():
    hmap = fit.HeightMap(bp=[820.1, 1083.3, 1385.0], fr=[874.23, 1103.722, 1432.497])
    assert hmap.b2f(np.array([820.1, 1083.3, 1385.0])) == pytest.approx([874.23, 1103.722, 1432.497])
    top = (1432.497 - 1103.722) / (1385.0 - 1083.3)
    assert hmap.b2f(np.array([1395.0]))[0] == pytest.approx(1432.497 + 10 * top)
    assert hmap.f2b(hmap.b2f(np.array([700.0, 1200.0, 1500.0]))) == pytest.approx([700.0, 1200.0, 1500.0])


def test_the_section_hull_of_a_ring_of_points_fills_its_disc():
    th = np.linspace(0, 2 * np.pi, 400, endpoint=False)
    pts = np.vstack([np.c_[50 * np.cos(th), np.full(400, y), 50 * np.sin(th)] for y in np.arange(0.0, 41.0, 2.0)])
    grid = geometry.Grid(o=np.array([-60.0, 0.0, -60.0]), h=1.0, shape=(120, 40, 120))
    m = geometry.section_hull(pts, grid, half=4.0)
    area = m[:, 20, :].sum()
    assert area == pytest.approx(np.pi * 50 ** 2, rel=0.02)


def test_decimation_keeps_a_sphere_close_to_its_volume():
    v, f = icosphere(30.0, levels=4)
    v2, f2 = geometry.decimate(v, f, 6.0)
    assert len(f2) < len(f) / 3
    assert geometry.mesh_volume(v2, f2) == pytest.approx(geometry.mesh_volume(v, f), rel=0.03)


def test_the_obj_writer_names_groups_and_writes_no_path_or_time(tmp_path):
    v, f = icosphere(10.0, levels=1)
    p = tmp_path / "a.obj"
    geometry.write_obj(p, [("ribs", v, f), ("sternum", v + 50, f)], ["GENERATED by test"])
    text = p.read_text()
    assert "o ribs\n" in text and "o sternum\n" in text and str(tmp_path) not in text
    V, F = geometry.read_obj(p)
    assert len(V) == 2 * len(v) and len(F) == 2 * len(f)


def test_every_part_has_a_known_group_and_the_cage_groups_are_complete():
    groups = {g for _, g in fit.PARTS.values()}
    assert groups <= {"ribs", "cartilage", "sternum", "spine", "girdle", "arm", "pelvis_legs", "skin"}
    assert sum(1 for _, g in fit.PARTS.values() if g == "ribs") == 24
    assert sum(1 for _, g in fit.PARTS.values() if g == "spine") == 14
    assert sum(1 for _, g in fit.PARTS.values() if g == "sternum") == 3
