"""The regional cover on a segment's grid (memo 172b): `cover.on_grid`, `Segment.under` and the ledger's cover rows. One depth everywhere must give the old flat rule."""
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
from envelope import cover, field, ledger  # noqa: E402
from envelope.synthetic import frustum  # noqa: E402

R, L = 40.0, 120.0


def solid(depth):
    v, f = frustum(R, R, -L - 30.0, 30.0, n=96)                      # the slab runs from 0 to -L, 30 mm of solid past each end
    return field.build_segment(v, f, length=L, voxel=2.0, z_top=0.0, margin=20.0, depth=None if depth is None else np.vectorize(depth)(v[:, 0]).astype(float))


@pytest.fixture(scope="module")
def flat():
    return solid(lambda x: 5.0)


def test_one_depth_everywhere_is_the_old_rule(flat):
    a, b = flat.under(5.0), solid(None).under(5.0)
    ii = np.argwhere(a.region & (b.sd > -3.0))
    p = a.o + a.h * (ii + 0.5)
    true = np.minimum(R - np.hypot(p[:, 0], p[:, 1]), np.minimum(30.0 - p[:, 2], p[:, 2] + L + 30.0)) - 5.0
    got, at = a.sd[tuple(ii.T)], np.abs(true) < 1.0
    assert np.abs(got - true)[at].max() < 0.3                       # at the inner skin: spacing^2 / (2 x 5 mm) = 0.23
    assert -2.0 < (got - true).min() and (got - true).max() < 0.6                 # deep cells are interpolated over 4 mm: short on the solid's middle line, never long
    assert a.volume() == pytest.approx(b.volume(), rel=0.005) and a.volume() == pytest.approx(np.pi * 35.0 ** 2 * L, rel=0.01)


def test_a_deeper_side_loses_room_on_that_side_only():
    s = solid(lambda x: 10.0 if x > 0 else 4.0).under(0.0).section(L / 2)
    assert s.ray((0.0, 0.0), 0) == pytest.approx(R - 10.0, abs=0.6) and s.ray((0.0, 0.0), 180) == pytest.approx(R - 4.0, abs=0.6)


def test_a_segment_without_a_cover_falls_back_to_the_flat_depth():
    s = solid(None)
    assert s.cover is None and np.array_equal(s.under(5.0).sd, s.sd - 5.0)
    assert ledger.inner_tags(s) == ["t3", "t5", "t8", "t10"] and "cheb_r_cover_mm" not in ledger.rows_for(s, "trunk")[3]


def test_the_ledger_gives_the_cover_beside_the_flat_depths(flat):
    rows = ledger.rows_for(flat, "trunk")
    assert ledger.inner_volumes(flat)["cover"] == pytest.approx(ledger.inner_volumes(flat)["t5"], rel=0.005)
    assert rows[5]["cheb_r_cover_mm"] == pytest.approx(rows[5]["cheb_r_t5_mm"], abs=0.6)


def test_the_cover_goes_through_the_cache_file(flat, tmp_path):
    flat.save(tmp_path / "s.npz")
    assert np.array_equal(field.Segment.load(tmp_path / "s.npz").cover, flat.cover)
    old = solid(None)
    old.save(tmp_path / "o.npz")
    assert field.Segment.load(tmp_path / "o.npz").cover is None


def test_only_the_sculpts_before_v4_keep_the_flat_depth():
    F = np.array([[0, 1, 2]])
    assert cover.depths_for(REPO, "data/makehuman/freyja-body-v3.obj", F) is None
