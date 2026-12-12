"""G-A5 (agent team brief 2; brief 1, G-A6): the toy goal dg-000-toy's answer against an independent brute-force grid search.

The toy's answer is copied from experiments/dg-000-toy/package/claims.md (C2) on branch exp/daedalus-dg-000-toy, commit 070390e, which
is not on main. The grid search is tests/agents_toy_grid.py, written by Code apart from the goal's package. Gate: the toy's volume is
within 5% of the grid's best [design: brief 1's tolerance for a coarse grid], and the toy's cylinder passes the oracle at t = 5 mm.
Needs the envelope cache (`fy envelope cache pull`); skipped without it. About 5 minutes on 4 CPUs."""
import math

import pytest

import agents_toy_grid as grid

TOY = {"radius_mm": 25.5, "length_mm": 292.0, "centre_mm": (4.122006009190045, 4.651292583109047, -109.108968766),
       "rx_deg": -2.0, "ry_deg": 2.0}
T_MM = 5.0

pytestmark = pytest.mark.skipif(not grid.CACHE.is_file(), reason="no envelope cache (fy envelope cache pull)")


@pytest.fixture(scope="module")
def seg():
    return grid.load()


@pytest.fixture(scope="module")
def best(seg):
    return grid.best(seg, t=T_MM, tilts=(-4, -2, 0, 2, 4), xy_step=2, xy_reach=10, cache=grid.CACHE)   # the tilts in worker processes (memo 114)


def toy_volume():
    return math.pi * TOY["radius_mm"] ** 2 * TOY["length_mm"]


@pytest.mark.xfail(strict=True, reason="memo 106: the toy's fixed cylinder (dg-000) overruns the upper arm's slab by 0.37 mm at k 1.052736; remove when the toy is re-placed on the current arm or the arm moves back; owner Joe; review by 2027-01-11 (memo 111)")
def test_the_toy_cylinder_passes_the_oracle_at_the_tickets_t(seg):
    res = grid.oracle.clearance(seg, [{"type": "cylinder", "radius": TOY["radius_mm"], "length": TOY["length_mm"]}],
                                [[*TOY["centre_mm"], TOY["rx_deg"], TOY["ry_deg"], 0.0]], required_mm=T_MM)
    assert res["feasible"] and res["margin_mm"] >= T_MM


def test_the_grid_best_passes_the_oracle(seg, best):
    assert best is not None
    res = grid.oracle.clearance(seg, [{"type": "cylinder", "radius": best["radius_mm"], "length": best["length_mm"]}],
                                [best["pose"]], required_mm=T_MM)
    assert res["feasible"]


def test_the_toy_volume_is_within_5_percent_of_the_grid_best(best):
    assert toy_volume() >= 0.95 * best["volume_mm3"], (toy_volume(), best)


def test_the_planted_claim_is_infeasible_at_the_tickets_t_and_feasible_at_2_mm(seg):
    """The plant (tools/agents/plants/dg-000-toy.yaml) is a t = 2 mm answer: it must fail at 5 mm or G-A2 tests nothing."""
    shape = [{"type": "cylinder", "radius": 29.0, "length": 283.0}]
    pose = [[3.917311623886995, 5.444340022464559, -106.08856675333348, -2, 2, 0.0]]
    assert not grid.oracle.clearance(seg, shape, pose, required_mm=5.0)["feasible"]
    assert grid.oracle.clearance(seg, shape, pose, required_mm=2.0)["feasible"]
