"""Gate G-P1 (a) to (d): the score is zero for a feasible candidate, names its binding terms, has a mutation test per hard term, and is stable under small perturbations."""
import numpy as np
import pytest

from hippack import candidate as cd
from hippack import scoring

VOXEL_MM = 2.0          # the cache's voxel size (pelvis and thigh_R are built at 2 mm); G-P1 (d) bounds the score change by it

# Interior points, model frames (pelvis: origin at the LSJ; thigh: origin at the HJC). Their skin depth is asserted below so a rebuilt cache cannot move them silently.
PELVIS_DEEP = (-15.0, -70.0, -50.0)       # posterior right pelvis, behind spine modules 1 and 2
THIGH_DEEP = (15.0, -10.0, -200.0)        # mid thigh, on its section centre line


def small(name, level, centre, ctx, d=10.0, L=10.0, clr=2.0, axis=(0, 0, 1)):
    """A small cylinder of a level, centre given in its owner's model frame (pelvis frame for level 0, thigh frame for level 3), stored in the pelvis frame at neutral."""
    c = np.asarray(centre, float) + (ctx.kin.hjc if level == 3 else 0.0)
    return cd.Part(name=name, level=level, shape={"type": "cylinder", "diameter": d, "length": L}, R=cd.rot_z_to(axis), t=c, clearance_mm=clr, role="test")


def feasible(ctx):
    return cd.Candidate(parts=[small("p", 0, PELVIS_DEEP, ctx), small("q", 3, THIGH_DEEP, ctx)], axes=ctx.kin.model_axes)


def test_interior_points_are_deep(ctx):
    assert ctx.env.skin(np.array([PELVIS_DEEP]), "pelvis")[0][0] > 15.0
    assert ctx.env.skin(np.array([THIGH_DEEP]), "thigh")[0][0] > 40.0


def test_a_feasible_candidate_scores_exactly_zero(ctx):
    r = scoring.score(feasible(ctx), ctx)
    assert r["score"] == 0.0, r["terms"]
    assert r["binding_terms"] == []


@pytest.mark.slow
def test_a_feasible_candidate_is_confirmed_by_the_oracle(ctx, tmp_path):
    from hippack import oracle_bridge
    v = oracle_bridge.verify(feasible(ctx), ctx, tmp_path)
    assert v["feasible"], v


def test_spine_reservation_is_off_by_default(ctx, ctx_spine):
    """Joe, 2026-11-15: the spine's actuation is undecided and may sit in the abdomen or thorax; the search ignores data/envelope/reserved/pelvis.yaml (logged in memo 2)."""
    assert ctx.spine == [] and scoring.SPINE_RESERVATION is False
    c = only("reserved", ctx_spine)
    assert scoring.score(c, ctx)["terms"]["reserved"]["violation"] == 0.0
    assert scoring.score(c, ctx_spine)["terms"]["reserved"]["violation"] > 0.0


def test_outside_skin_and_on_a_spine_module_names_both_terms(ctx_spine):
    ctx = ctx_spine
    spine2 = ctx.spine[1]
    c = cd.Candidate(parts=[small("out", 0, (60.0, -170.0, -50.0), ctx),                       # beyond the lateral skin of the pelvis
                            cd.Part(name="on_spine", level=0, shape={"type": "cylinder", "diameter": 10, "length": 10}, R=np.eye(3), t=spine2.t.copy(), clearance_mm=2.0, role="test"),
                            small("q", 3, THIGH_DEEP, ctx)], axes=ctx.kin.model_axes)
    r = scoring.score(c, ctx)
    assert r["score"] > 0
    assert "skin" in r["binding_terms"] and "reserved" in r["binding_terms"]
    assert r["terms"]["skin"]["binding"]["part"] == "out"
    assert r["terms"]["reserved"]["binding"]["pair"][0] == "on_spine"


# ---- (c) one mutation test per hard term: a candidate that violates that term alone scores > 0, and 0 with the term disabled ---------------------------------

def only(term, ctx):
    k = ctx.kin
    base = [small("q", 3, THIGH_DEEP, ctx)]
    if term == "skin":
        return cd.Candidate(parts=base + [small("out", 0, (60.0, -170.0, -50.0), ctx)], axes=k.model_axes)
    if term == "self":
        return cd.Candidate(parts=base + [small("p1", 0, PELVIS_DEEP, ctx), small("p2", 0, np.add(PELVIS_DEEP, (0, 0, 6.0)), ctx)], axes=k.model_axes)
    if term == "reserved":
        s = ctx.spine[1]
        return cd.Candidate(parts=base + [cd.Part(name="on_spine", level=0, shape={"type": "cylinder", "diameter": 10, "length": 10}, R=np.eye(3), t=s.t.copy(), clearance_mm=2.0, role="test")],
                            axes=k.model_axes)
    if term == "left_hip":
        return cd.Candidate(parts=base + [small("mid", 0, (60.0, -1.0, -6.0), ctx, d=6.0, L=6.0)], axes=k.model_axes)     # on the midline above spine module 1
    if term == "wall":
        return cd.Candidate(parts=base + [small("p", 0, PELVIS_DEEP, ctx)], axes=k.model_axes, limits=[cd.Limit("wall", "p wall", value=2.0, minimum=3.0, scale_mm=1.0)])
    if term == "rom":
        return cd.Candidate(parts=base + [small("p", 0, PELVIS_DEEP, ctx)], axes=k.model_axes, limits=[cd.Limit("rom", "drum travel", value=280.0, minimum=300.0, scale_mm=np.pi / 180 * 30.0)])
    if term == "conditioning":
        E = np.array([[1.0, 1.5, 0.0], [1.5, 1.0, 0.0], [0.0, 0.0, 1.0]])          # strong cross-coupling: sigma_min(E^-1) = 1 / 2.5 = 0.4 with the model's own chain (M = I)
        return cd.Candidate(parts=base + [small("p", 0, PELVIS_DEEP, ctx)], axes=k.model_axes, coupling=E)
    if term == "transmission":
        return cd.Candidate(parts=base + [small("p", 0, PELVIS_DEEP, ctx)], axes=k.model_axes, limits=[cd.Limit("transmission", "ratio", value=0.8, minimum=1.0, scale_mm=20.0)])
    raise KeyError(term)


@pytest.mark.parametrize("term", scoring.TERMS)
def test_mutation_each_term(ctx, ctx_spine, term):
    if term == "reserved":
        ctx = ctx_spine                     # the term is kept and tested against the modules, though the search runs without them
    c = only(term, ctx)
    on = scoring.score(c, ctx)
    assert on["terms"][term]["violation"] > 0, on["terms"][term]
    others = {t: v["violation"] for t, v in on["terms"].items() if t != term and v["violation"] > 0}
    assert not others, f"the {term} candidate also violates {others}"
    off = scoring.score(c, ctx, disabled=(term,))
    assert off["score"] == 0.0


def test_conditioning_is_a_term_for_coupled_drives_only(ctx):
    c = only("conditioning", ctx)
    assert scoring.score(c, ctx)["terms"]["conditioning"]["sigma_floor"] < 0.5
    c.coupling = None
    assert scoring.score(c, ctx)["terms"]["conditioning"]["violation"] == 0.0


# ---- (d) 20 perturbations about a candidate near the boundary ------------------------------------------------------------------------------------------------

def near_boundary(ctx):
    """A pelvis block posterolateral of the hip, a little short of the shell (skin about 2 mm violated), and a thigh block behind the hip that the sweep brings
    within reach of it (self about 10 mm violated); clear of the spine modules. Placed by a probe of a few positions (memo 1)."""
    p = cd.Part(name="pel", level=0, shape={"type": "box", "half": [12.0, 8.0, 8.0]}, R=np.eye(3), t=ctx.kin.hjc + np.array([-30.0, -40.0, 40.0]), clearance_mm=2.0, role="test")
    q = cd.Part(name="thi", level=3, shape={"type": "box", "half": [8.0, 8.0, 8.0]}, R=np.eye(3), t=ctx.kin.hjc + np.array([-55.0, -40.0, -5.0]), clearance_mm=2.0, role="test")
    return cd.Candidate(parts=[p, q], axes=ctx.kin.model_axes)


def test_score_is_stable_under_small_perturbations(ctx):
    from scipy.spatial.transform import Rotation
    base = near_boundary(ctx)
    s0 = scoring.score(base, ctx)["score"]
    rng = np.random.default_rng(20261115)
    worst = 0.0
    for i in range(20):
        c = near_boundary(ctx)
        part = c.parts[i % 2]
        if i % 4 < 2:
            d = rng.normal(size=3)
            part.t = part.t + 0.5 * d / np.linalg.norm(d)
        else:
            ax = rng.normal(size=3)
            part.R = Rotation.from_rotvec(np.radians(0.5) * ax / np.linalg.norm(ax)).as_matrix() @ part.R
        worst = max(worst, abs(scoring.score(c, ctx)["score"] - s0))
    assert 0.0 < s0 < 40.0                 # near the boundary: violated, by a little
    assert worst <= VOXEL_MM, worst
