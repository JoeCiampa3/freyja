"""The surrogate agrees with the oracle to within the voxel (G-P0's tolerance) on a small candidate: a pelvis part, a thigh part, a part straddling the hip plane, over the
full sweep, the spine modules and the mirror. The 50-candidate run is scripts/gp0.py; this pins the same comparison into the suite."""
import numpy as np
import pytest

from hippack import candidate as cd
from hippack import oracle_bridge, scoring


@pytest.mark.slow
def test_surrogate_matches_oracle(ctx_spine, tmp_path):
    ctx = ctx_spine                     # with the spine modules, so the reserved pairs are compared too
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
    import gp0
    h = ctx.kin.hjc
    parts = [cd.Part(name="pel", level=0, shape={"type": "box", "half": [12.0, 8.0, 8.0]}, R=np.eye(3), t=h + np.array([-30.0, -40.0, 40.0]), role="test"),
             cd.Part(name="thi", level=3, shape={"type": "capsule", "radius": 9.0, "length": 30.0}, R=cd.rot_z_to([1, 0, 1]), t=h + np.array([-55.0, -40.0, -5.0]), role="test"),
             cd.Part(name="straddle", level=0, shape={"type": "cylinder", "diameter": 16.0, "length": 40.0}, R=np.eye(3), t=h + np.array([-40.0, -10.0, 0.0]), role="test")]
    c = cd.Candidate(parts=parts, axes=ctx.kin.model_axes)
    v = oracle_bridge.verify(c, ctx, tmp_path)
    for k in v["skin"]:
        assert abs(k["surrogate_margin_mm"] - k["oracle_margin_mm"]) <= ctx.env.voxel_mm, k
    pairs = gp0.surrogate_pairs(c, ctx, v)
    assert len(pairs) == 3 + 3 * 3 + 3          # self: the three pairs; reserved: three parts x three spine modules; left hip: pel-pel, pel-straddle, straddle-straddle
    for p in pairs:
        assert abs(p["diff_mm"]) <= ctx.env.voxel_mm, p
