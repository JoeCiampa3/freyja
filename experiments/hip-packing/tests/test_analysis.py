"""Checkpoint B's analysis: scores on a subset of the sweep, scores under a relaxed limit, the smallest single relaxation (G-P2) and the wall slack. Every relaxation the
analysis reports is checked by re-scoring the candidate with it applied: the score must then be 0, and a little less relaxation must leave it positive."""
import numpy as np

from hippack import analysis
from hippack import candidate as cd
from hippack import scoring
from test_soundness import PELVIS_DEEP, THIGH_DEEP, near_boundary, small


def skin_only(ctx):
    """A pelvis block 2.8 mm inside the skin (the shell asks 5) and a deep thigh part: only the skin term is violated."""
    nb = near_boundary(ctx)
    return cd.Candidate(parts=[nb.parts[0], small("q", 3, THIGH_DEEP, ctx)], axes=ctx.kin.model_axes)


def test_full_mask_is_the_full_sweep(ctx):
    c = near_boundary(ctx)
    m = np.ones(len(ctx.kin.angles_deg), bool)
    assert scoring.score(c, ctx, mask=m)["score"] == scoring.score(c, ctx)["score"]
    neutral = np.all(ctx.kin.angles_deg == 0, axis=1)
    assert neutral.sum() == 1
    assert scoring.score(c, ctx, mask=neutral)["terms"]["self"]["violation"] <= scoring.score(c, ctx)["terms"]["self"]["violation"]


def test_shell_relaxation(ctx):
    c = skin_only(ctx)
    r = scoring.score(c, ctx)
    assert r["binding_terms"] == ["skin"]
    rel = analysis.relaxations(c, ctx, r)
    t_new = rel["t"]["value"]
    assert 0 < t_new < scoring.T_SHELL_MM
    assert scoring.score(c, ctx, relax={"t": t_new})["score"] == 0.0
    assert scoring.score(c, ctx, relax={"t": t_new + 0.05})["score"] > 0.0
    assert rel["smallest"]["kind"] == "t"


def test_clearance_relaxation(ctx):
    p1 = small("p1", 0, PELVIS_DEEP, ctx)
    p2 = small("p2", 0, np.add(PELVIS_DEEP, (0, 0, 11.0)), ctx)              # faces 1 mm apart; the clearance asks 2
    c = cd.Candidate(parts=[p1, p2, small("q", 3, THIGH_DEEP, ctx)], axes=ctx.kin.model_axes)
    r = scoring.score(c, ctx)
    assert r["binding_terms"] == ["self"]
    rel = analysis.relaxations(c, ctx, r)
    v = rel["clearance"]["value"]
    assert 0.5 < v < 1.5
    assert scoring.score(c, ctx, relax={"clearance": v})["score"] == 0.0
    assert "t" not in rel or not rel["t"]["feasible"]


def test_rom_relaxation(ctx):
    c = near_boundary(ctx)
    c.parts[0].t = c.parts[0].t + np.array([10.0, 0.0, 0.0])                 # move the pelvis block 10 mm forward, off the skin: only the swept pair is violated
    r = scoring.score(c, ctx)
    assert r["binding_terms"] == ["self"], r["binding_terms"]
    rom = analysis.rom_relaxation(c, ctx, r)
    assert rom["feasible"]
    m = analysis.rom_mask(ctx.kin, rom["joint"], rom["side"], rom["deg"])
    assert scoring.score(c, ctx, mask=m)["score"] == 0.0
    m2 = analysis.rom_mask(ctx.kin, rom["joint"], rom["side"], max(0.0, rom["deg"] - 2 * analysis.ROM_TOL_DEG))
    assert scoring.score(c, ctx, mask=m2)["score"] > 0.0


def test_wall_slack(ctx):
    def builder(w):
        return cd.Candidate(parts=[cd.Part(name="hous", level=0, shape={"type": "cylinder", "diameter": 10.0 + 4 * w, "length": 10.0 + w}, R=np.eye(3),
                                           t=np.asarray(PELVIS_DEEP, float), role="housing", wall_mm=w), small("q", 3, THIGH_DEEP, ctx)], axes=ctx.kin.model_axes)
    s = analysis.wall_slack(builder, ctx, w0=3.0)
    assert s is not None and 3.0 < s < analysis.WALL_MAX_MM              # the radius grows 2 mm per mm of wall: it leaves the 32.6 mm skin depth well before 15 mm
    assert scoring.score(builder(s), ctx)["score"] == 0.0
    assert scoring.score(builder(s + 2 * analysis.WALL_TOL_MM), ctx)["score"] > 0.0
