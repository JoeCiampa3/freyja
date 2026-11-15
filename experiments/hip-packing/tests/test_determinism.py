"""Gate G-P1 (e): two runs with the same seed produce byte-identical results.

The search machinery is exercised on a small problem with the real score (a pelvis part and a thigh part, five genes, one of them integer), so the test runs in seconds; a family's
build and score are checked for repeatability separately (a family search with a meaningful budget takes minutes and runs at Checkpoint B)."""
import numpy as np

from hippack import candidate as cd
from hippack import families, scoring, search


class Small:
    """Pelvis cylinder at (x, y) offsets from the HJC with a radius, thigh box depth, and a box-or-capsule choice: the real score, a cheap candidate."""

    def __init__(self):
        self.plist = [families.Param("px", -60.0, 60.0), families.Param("py", -60.0, 20.0), families.Param("pr", 4.0, 30.0),
                      families.Param("tz", -200.0, -20.0), families.Param("kind", 0, 1, True)]

    def __call__(self, x):
        ctx = search._ctx()
        h = ctx.kin.hjc
        k = int(round(x[4]))
        p = cd.Part(name="p", level=0, shape={"type": "cylinder", "radius": x[2], "length": 20.0}, R=np.eye(3), t=h + np.array([x[0], x[1], 40.0]), role="test")
        q = cd.Part(name="q", level=3, shape=({"type": "box", "half": [10.0, 10.0, 10.0]} if k == 0 else {"type": "capsule", "radius": 10.0, "length": 20.0}),
                    R=np.eye(3), t=h + np.array([0.0, -10.0, x[3]]), role="test")
        return scoring.score(cd.Candidate(parts=[p, q], axes=ctx.kin.model_axes), ctx)["score"]


def test_same_seed_same_bytes(ctx):
    prob = Small()
    a, _ = search.run(prob, prob.plist, seed=11, maxiter=2, popsize=3)
    b, _ = search.run(prob, prob.plist, seed=11, maxiter=2, popsize=3)
    assert search.dumps(a) == search.dumps(b)
    assert a["nfev"] > 30 and len(a["trace"]) >= 2
    c, _ = search.run(prob, prob.plist, seed=12, maxiter=2, popsize=3)
    assert search.dumps(c) != search.dumps(a)                         # the seed matters


def test_family_build_and_score_repeat(ctx):
    rng = np.random.default_rng(5)
    for fam in sorted(families.FAMILIES):
        x = np.array([rng.integers(p.lo, p.hi + 1) if p.integer else rng.uniform(p.lo, p.hi) for p in families.params(fam)], float)
        r1 = scoring.score(families.build(fam, x, ctx.kin), ctx)
        r2 = scoring.score(families.build(fam, x, ctx.kin), ctx)
        assert search.dumps(r1) == search.dumps(r2)
