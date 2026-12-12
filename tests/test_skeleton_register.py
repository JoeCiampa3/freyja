"""tools/skeleton/register.py and the ASCII STL reader (memo 112c): a second-source bone (the NIH female pelvis) registered onto BodyParts3D's
by a similarity ICP from every axis-aligned start. Synthetic geometry only."""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import geometry, register  # noqa: E402
from test_skeleton import icosphere  # noqa: E402


def _rot(ax, deg):
    t = np.radians(deg)
    c, s = np.cos(t), np.sin(t)
    i, j = [(1, 2), (2, 0), (0, 1)][ax]
    R = np.eye(3)
    R[i, i], R[i, j], R[j, i], R[j, j] = c, -s, s, c
    return R


def _lumpy(n=3000, seed=3):
    """An asymmetric cloud with no symmetry an ICP could settle into: three blobs of different sizes."""
    rng = np.random.default_rng(seed)
    return np.vstack([rng.normal([0, 0, 0], [60, 25, 15], (n, 3)), rng.normal([70, 40, 0], [10, 10, 10], (n // 3, 3)),
                      rng.normal([-40, -10, 30], [8, 20, 6], (n // 4, 3))])


def test_the_stl_reader_takes_ascii_as_well_as_binary(tmp_path):
    v, f = icosphere(10.0, levels=1)
    p = tmp_path / "a.stl"
    lines = ["solid ASCII"]
    for t in f:
        lines += ["  facet normal 0 0 0", "    outer loop"] + [f"      vertex {x:.6e} {y:.6e} {z:.6e}" for x, y, z in v[t]] + ["    endloop", "  endfacet"]
    p.write_text("\n".join(lines + ["endsolid"]) + "\n")
    V, F = geometry.read_stl(p)
    assert len(V) == len(v) and len(F) == len(f)
    assert geometry.mesh_volume(V, F) == pytest.approx(geometry.mesh_volume(v, f), rel=1e-4)   # 7 significant digits in the file


def test_components_split_a_mesh_into_its_separate_bones():
    a, b = icosphere(10.0, levels=1), icosphere(5.0, levels=1, centre=(50.0, 0.0, 0.0))
    V, F = np.vstack([a[0], b[0]]), np.vstack([a[1], b[1] + len(a[0])])
    parts = geometry.components(V, F)
    assert [len(f) for _, f in parts] == [len(a[1]), len(b[1])]           # largest first
    assert parts[1][0].mean(0) == pytest.approx([50.0, 0.0, 0.0], abs=1e-6)


def test_the_similarity_of_two_matched_point_sets_is_recovered_exactly():
    A = _lumpy()
    R, s, t = _rot(0, 30) @ _rot(1, -50), 1.12, np.array([10.0, -400.0, 25.0])
    B = s * A @ R.T + t
    R2, s2, t2 = register.similarity(A, B)
    assert np.allclose(R2, R) and s2 == pytest.approx(s) and np.allclose(t2, t)


def test_the_registration_finds_any_orientation_from_its_axis_aligned_starts():
    """The second-source bone may come in any orientation (Joe: it downloaded in a default pose); every start of the 24 axis-aligned ones
    is tried and the best ICP kept, so a 150 degree turn about a skew axis is found."""
    A = _lumpy()
    R = _rot(0, 150) @ _rot(1, 70) @ _rot(2, -35)
    B = 0.93 * A @ R.T + [5.0, 900.0, -3.0]
    fit = register.align(B, A)                       # B (moving) onto A (fixed)
    assert fit.rms < 0.5
    back = fit.apply(B)
    assert np.abs(back - A).max() < 1.0
    assert fit.scale == pytest.approx(1 / 0.93, rel=1e-3)



def _shells(centres, radii, rng, noise=0.0):
    """Hollow surfaces, as a bone is: three ellipsoid shells of different sizes."""
    out = []
    for n, c, r in zip((3000, 1500, 800), centres, radii):
        u = rng.normal(size=(n, 3))
        out.append(np.asarray(c) + u / np.linalg.norm(u, axis=1)[:, None] * r)
    P = np.vstack(out)
    return P + rng.normal(0, noise, P.shape)


@pytest.mark.parametrize("turn", [40.0, 70.0])
def test_the_registration_does_not_shrink_one_bone_into_a_patch_of_the_other(turn):
    """A one-way trimmed similarity ICP can collapse the scale (the moving surface shrinks onto one patch of the fixed, every residual
    small): on the NIH pelvis it gave 0.17, on these shells 0.11 and 0.08. Matching both ways keeps the moving surface covering the fixed
    one. Two surfaces that differ (different people) must still register near the true scale."""
    rng = np.random.default_rng(7)
    A = _shells(([0, 0, 0], [70, 30, 0], [-40, -20, 30]), ([60, 40, 20], [12, 12, 12], [10, 25, 6]), rng)
    B = _shells(([0, 0, 0], [75, 35, 0], [-40, -20, 25]), ([66, 36, 20], [9, 9, 9], [10, 22, 8]), rng, noise=1.5)
    fit = register.align(B @ (_rot(1, 120) @ _rot(0, turn)).T + [0.0, 500.0, 0.0], A)
    assert fit.scale == pytest.approx(1.0, abs=0.05)


def test_a_landmark_transfers_by_a_local_match_of_the_surface_around_it():
    """BodyParts3D's hip centre or L5/S1 carried onto the NIH bone: the surface within the window around the point is matched locally and the
    point moves with it. A copy turned 6 degrees and shifted 4 mm gives the point back to well under a millimetre."""
    A = _lumpy()
    R = _rot(2, 6.0) @ _rot(0, -4.0)
    c = A.mean(0)
    B = (A - c) @ R.T + c + [4.0, -2.0, 1.0]
    p = A[123]
    q = register.transfer(p, A, B, window=45.0)
    assert np.linalg.norm(q - ((p - c) @ R.T + c + [4.0, -2.0, 1.0])) < 0.5
