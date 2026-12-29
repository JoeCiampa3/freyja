"""tools/envelope/cover.py (memo 172): the skin cover by body region (Joe, 2026-12-29: by region everywhere), which replaces the flat 5 mm shell for the bones."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from envelope import cover, meshio, trial  # noqa: E402


def cube(n=1, size=100.0):
    """A closed axis-aligned cube, 0 to size, 12 triangles."""
    v = np.array([[x, y, z] for x in (0, 1) for y in (0, 1) for z in (0, 1)], float) * size
    q = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return v, np.array([t for a, b, c, d in q for t in ((a, b, c), (a, c, d))])


def test_every_body_vertex_has_one_region_and_a_depth():
    reg = cover.regions(ROOT)
    assert len(reg) == meshio.BODY_VERTICES and all(reg)
    d = cover.table(ROOT)
    assert set(reg) == set(d)
    assert d["side_ribs"] == d["upper_chest"] == d["upper_back"] == 7.0          # Joe, 2026-12-11
    assert max(d.values()) == 10.0 and min(d.values()) == 2.5                    # the cap and the fingers


def test_joes_own_setting_stands_in_place_of_the_recommended_depth():
    """Joe, 2026-12-29 (memo 172c decision 1): the pelvis stays at 5 mm for now; the recommended depth stays in the table for a later attempt."""
    d = cover.table(ROOT)
    assert {k: d[k] for k in ("buttock", "hip_side", "lower_abdomen")} == {"buttock": 5.0, "hip_side": 5.0, "lower_abdomen": 5.0}
    r = cover.table(ROOT, recommended=True)
    assert {k: r[k] for k in ("buttock", "hip_side", "lower_abdomen")} == {"buttock": 10.0, "hip_side": 9.0, "lower_abdomen": 8.5}
    assert {k for k in r if r[k] != d[k]} == {"buttock", "hip_side", "lower_abdomen"}
    assert all(d[k] <= r[k] for k in r)                                          # skeleton_refit.py fits under the recommended depths: its bones are inside the skin in use too


def test_the_same_region_map_must_cover_every_vertex_once():
    good = {"a": [0, 1], "b": [2]}
    assert cover.region_list(good, 3) == ["a", "a", "b"]
    with pytest.raises(ValueError, match="twice"):
        cover.region_list({"a": [0, 1], "b": [1, 2]}, 3)
    with pytest.raises(ValueError, match="no region"):
        cover.region_list({"a": [0, 1]}, 3)


def test_a_uniform_depth_gives_the_plain_distance_less_that_depth():
    V, F = cube()
    c = cover.Cover(V, F, np.full(len(V), 7.0), spacing=2.0)
    P = np.array([[50.0, 50.0, 20.0], [50.0, 50.0, 3.0], [50.0, 50.0, -4.0]])
    assert c.margin(P) == pytest.approx([13.0, -4.0, -11.0], abs=0.15)


def test_the_margin_is_to_the_deepest_reaching_skin_not_only_the_nearest():
    """One face thick, the others thin: a point nearer to the thin face but within reach of the thick one is short of cover."""
    V, F = cube()
    V2 = np.vstack([V, V[V[:, 0] == 0]])                                          # the x = 0 face gets its own corners, at 30 mm
    F2 = F.copy()
    idx = {int(i): 8 + k for k, i in enumerate(np.flatnonzero(V[:, 0] == 0))}
    face = np.all(V[F][:, :, 0] == 0, axis=1)
    F2[face] = np.vectorize(idx.get)(F[face])
    d = np.r_[np.full(8, 2.0), np.full(4, 30.0)]
    c = cover.Cover(V2, F2, d, spacing=1.0, watertight=False)
    m = c.margin(np.array([[20.0, 50.0, 10.0], [60.0, 50.0, 10.0]]))
    assert m[0] == pytest.approx(-10.0, abs=0.3)                                  # 20 mm from the thick face, which asks 30
    assert m[1] == pytest.approx(8.0, abs=0.3)                                    # 10 mm from a thin face, which asks 2


def test_the_smoothed_depths_stay_between_the_tables_extremes_and_are_symmetric():
    inp = trial.load_inputs(ROOT, ROOT / "data/makehuman/freyja-body-v3.obj")
    d = cover.vertex_depths(ROOT, inp.F)
    assert 2.5 - 1e-9 <= d.min() and d.max() <= 10.0 + 1e-9
    from scipy.spatial import cKDTree
    j = cKDTree(inp.V).query(inp.V * [1.0, -1.0, 1.0])[1]
    assert np.abs(d - d[j]).max() < 1.0


def test_the_fast_inside_test_agrees_with_the_winding_number():
    inp = trial.load_inputs(ROOT, ROOT / "data/makehuman/freyja-body-v3.obj")
    c = cover.of_mesh(ROOT, inp.V, inp.F, spacing=3.0)
    rng = np.random.default_rng(0)
    P = np.vstack([inp.V[rng.choice(len(inp.V), 400)] + rng.normal(0, 4.0, (400, 3)), rng.uniform(inp.V.min(0), inp.V.max(0), (300, 3))])
    assert np.array_equal(c.inside(P), c._winding(P))
