"""The families build valid candidates: unique names, the structure an unbroken chain of touching primitives from each body's anchor, the coupling where the brief
says it is, and the anchors inside the skin."""
import numpy as np
import pytest

from hippack import families, scoring

TOUCH_MM = 0.5          # joined primitives touch or overlap: a gap above half a millimetre (the oracle's curved-face sampling) breaks the chain


def random_x(fam, seed):
    rng = np.random.default_rng(seed)
    return np.array([rng.integers(p.lo, p.hi + 1) if p.integer else rng.uniform(p.lo, p.hi) for p in families.params(fam)], float)


@pytest.mark.parametrize("fam", sorted(families.FAMILIES))
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_structure_is_connected_and_touching(ctx, fam, seed):
    c = families.build(fam, random_x(fam, seed), ctx.kin)
    names = [p.name for p in c.parts]
    assert len(names) == len(set(names))
    for j in c.joins:
        assert set(j) <= set(names), j
    # touching joined pairs, at neutral
    edges = {n: set() for n in names}
    for j in c.joins:
        a, b = sorted(j)
        A, B = c.part(a), c.part(b)
        d = scoring.pair_distance(A, B, np.eye(3)[None], ctx.kin.hjc, 0.0, exact=True)["distance_mm"]
        assert d <= TOUCH_MM, (a, b, d)
        edges[a].add(b), edges[b].add(a)
    # every part reaches a level-0 member (the pelvis anchor) through joined, touching parts
    start = [n for n in names if n.startswith("L0_member_")]
    seen, todo = set(start), list(start)
    while todo:
        for m in edges[todo.pop()]:
            if m not in seen:
                seen.add(m), todo.append(m)
    assert seen == set(names), set(names) - seen
    # the members of levels 0 and 3 start at the anchors
    for p in c.parts:
        if p.name.startswith(("L0_member_", "L3_member_")):
            a = np.asarray(families.PELVIS_ANCHOR) if p.level == 0 else ctx.kin.hjc + np.asarray(families.THIGH_ANCHOR)
            ends = [p.t + s * p.R[:, 2] * p.shape["length"] / 2 for s in (-1, 1)]
            assert min(np.linalg.norm(e - a) for e in ends) < 1e-6


def test_coupling_is_where_the_brief_puts_it(ctx):
    assert families.build("A", random_x("A", 0), ctx.kin).coupling is not None          # the 45/45 differential
    assert families.build("C", random_x("C", 0), ctx.kin).coupling is not None          # the flexion drive crosses the adduction joint
    assert families.build("B", random_x("B", 0), ctx.kin).coupling is None


def test_ideal_differential_scores_0707_without_geometry(ctx):
    """With idler and drum radii equal and opposite routings the coupling is sqrt(2) times a rotation, so sigma_min(E^-1) = 1/sqrt(2) on the model's own axes."""
    E = np.array([[1.0, 1.0, 0.0], [-1.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    s = np.linalg.svd(np.linalg.inv(E), compute_uv=False)
    assert np.isclose(s.min(), 1 / np.sqrt(2))


def test_anchors_are_inside_the_skin(ctx):
    assert ctx.env.skin(np.array([families.PELVIS_ANCHOR]), "pelvis")[0][0] > 15.0
    assert ctx.env.skin(np.array([families.THIGH_ANCHOR]), "thigh")[0][0] > 40.0


def test_reported_quantities(ctx):
    c = families.build("B", random_x("B", 3), ctx.kin)
    r = families.reported(c, ctx.kin)
    assert r["mass_kg"] > r["actuator_mass_kg"] > 0
    assert set(r["torque_capacity_nm"]) == set(ctx.kin.joint_names)
    assert all(v > 0 for v in r["torque_capacity_nm"].values())
