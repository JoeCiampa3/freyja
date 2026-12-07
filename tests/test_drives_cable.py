"""
The cable types (docs/briefs/ariadne/actuator-map-brief.md, T3; adr-0035 D2, D5, D6, D8): `bowden` and `cable_pair` on synthetic fixtures.

- G1: the power balance at eta = 1 and by adr-0035 D1's rule at eta < 1.
- G6: the preload rule of D5(a), and a mutated preload below max |tau| / 2r fails it.
- G7: the bound friction variant's actuator-side demand is never below the nominal's where the actuator drives, nor above it where it is driven.
- G9: a sign flip and a transposed Jacobian each fail G1.
- An independent computation (D8(c)): the Bowden chain against analysis/shoulder_packaging.py's own closed form and its tension-by-tension chain.

The shoulder's own G6 and G7, on every recurring sample, are in tests/test_drives_shoulder.py.

    python -m pytest tests/test_drives_cable.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"), str(REPO / "analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from drives import drivefile, elements  # noqa: E402,F401  (drivefile imports every admitted type)

G1_REL = 1e-9                 # brief G1
CLOSED_REL = 1e-12            # mine: the same arithmetic by two routes, double precision
SEED, N = 13, 301             # mine: fixture states

BOWDEN = {"r_cap": 29.0, "r_drum": 18.0, "capstan_efficiency": 0.95, "mu": {"nominal": 0.10, "bound": 0.20}, "bend": 160.0}   # [design, fixture]
PAIR = {"radius": 29.0, "preload": 300.0}                                                                                      # [design, fixture]


def states(n=N, seed=SEED):
    rng = np.random.default_rng(seed)
    th, om, ta = rng.uniform(-2, 2, (1, n)), rng.uniform(-10, 10, (1, n)), rng.uniform(-15, 15, (1, n))
    om[:, :4] = 0.0
    ta[:, 4:7] = 0.0
    return th, om, ta


def bowden(**kw):
    return elements.make({"id": "b", "type": "bowden", "params": {}}, {**BOWDEN, **kw})


def pair(**kw):
    return elements.make({"id": "p", "type": "cable_pair", "params": {}}, {**PAIR, **kw})


def residual(el, th, om, ta, variant="nominal"):
    out = el.map(th, om, ta, variant=variant)
    p_in, p_out = (ta * om)[0], (out.tau * out.omega)[0]
    eta = el.efficiency(th, variant)
    exp = np.where(p_in >= 0, p_in / eta, p_in * eta)
    return float(np.max(np.abs(p_out - exp) / np.maximum(np.abs(exp), 1e-12)))


# ---- G1 ------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("variant", ["nominal", "bound"])
def test_g1_bowden(variant):
    assert residual(bowden(), *states(), variant=variant) <= G1_REL


def test_g1_bowden_at_eta_one():
    el = bowden(capstan_efficiency=1.0, mu={"nominal": 0.0, "bound": 0.0})
    assert el.efficiency(None) == 1.0 and residual(el, *states()) <= G1_REL


def test_g1_cable_pair():
    assert residual(pair(), *states()) <= G1_REL


# ---- D8(c): against the packaging screen's chain ---------------------------------------------------------------------------------------------

def test_bowden_equals_the_packaging_screens_closed_form_and_tension_chain():
    import shoulder_packaging as sp
    th, om, ta = states()
    out = bowden().map(th, om, ta)
    bend = math.radians(BOWDEN["bend"])
    tau_pk, om_pk = sp.to_actuator(ta[0], om[0], BOWDEN["r_cap"] / BOWDEN["r_drum"], BOWDEN["capstan_efficiency"], math.exp(0.10 * bend))
    assert np.max(np.abs(out.tau[0] - tau_pk) / np.maximum(np.abs(tau_pk), 1e-300)) <= CLOSED_REL
    assert np.max(np.abs(out.omega[0] - om_pk)) <= CLOSED_REL * np.abs(om_pk).max()
    drive = ta[0] * om[0] >= 0
    cf, _ = sp.chain_closed_form(ta[0], om[0], BOWDEN["r_cap"] / 1000, BOWDEN["r_drum"] / 1000, BOWDEN["capstan_efficiency"], 0.10, bend)
    ch = sp.cable_chain(ta[0], om[0], BOWDEN["r_cap"] / 1000, BOWDEN["r_drum"] / 1000, BOWDEN["capstan_efficiency"], 0.10, bend)
    assert np.max(np.abs(out.tau[0][drive] - cf[drive]) / np.maximum(np.abs(cf[drive]), 1e-300)) <= CLOSED_REL
    assert np.max(np.abs(out.tau[0][drive] - ch["tau_act"][drive]) / np.maximum(np.abs(ch["tau_act"][drive]), 1e-300)) <= CLOSED_REL


# ---- G6 ------------------------------------------------------------------------------------------------------------------------------------------

def test_g6_tensions_and_margin_while_both_sides_are_taut():
    el = pair()
    a, b, m = el.tensions(np.array([10.0, -10.0, 0.0]))
    half = 10.0 / (2 * 0.029)
    assert np.allclose(a, [300 + half, 300 - half, 300]) and np.allclose(b, [300 - half, 300 + half, 300])
    assert np.allclose(m, [300 - half, 300 - half, 300])


def test_g6_a_slack_side_carries_nothing_and_the_taut_side_all():
    el = pair(preload=50.0)
    a, b, m = el.tensions(np.array([10.0, -10.0]))
    assert np.allclose(a, [10 / 0.029, 0.0]) and np.allclose(b, [0.0, 10 / 0.029]) and (m < 0).all()


def _cases(el, taus, recurrence="recurring"):
    """A map-shaped case holding the pair's extras, as the mapper writes them."""
    trials = []
    for t in taus:
        a, b, m = el.tensions(t)
        trials.append({"tau": {el.id: [t.tolist()]}, "extras": {el.id: {"tension_a_N": [a.tolist()], "tension_b_N": [b.tolist()], "slack_margin_N": [m.tolist()]}}})
    return {"c": {"recurrence": recurrence, "trials": trials}}


def test_g6_the_preload_check_passes_at_the_rule_and_a_mutated_preload_below_it_fails():
    rng = np.random.default_rng(SEED)
    taus = [rng.uniform(-15, 15, 50) for _ in range(4)]
    need = max(np.abs(t).max() for t in taus) / (2 * 0.029)
    ok = pair(preload=need)
    chk = ok.map_checks(_cases(ok, taus), {})["preload/p"]
    assert chk["pass"] and abs(chk["required_N"] - need) <= 1e-6 * need and chk["least_slack_margin_N"] >= -1e-6
    low = pair(preload=need * 0.999)
    assert not low.map_checks(_cases(low, taus), {})["preload/p"]["pass"]


def test_g6_a_rare_case_does_not_enter_the_preload_rule():
    el = pair(preload=10.0)
    cases = {**_cases(el, [np.array([0.5])]), "r": _cases(el, [np.array([100.0])], "rare")["c"]}   # 0.5 N m needs 8.6 N; 100 N m would need 1724 N
    assert el.map_checks(cases, {})["preload/p"]["pass"]


# ---- G7 ------------------------------------------------------------------------------------------------------------------------------------------

def test_g7_the_bound_variant_is_above_the_nominal_where_driving_and_below_where_driven():
    el = bowden()
    th, om, ta = states()
    nom, bnd = el.map(th, om, ta, "nominal").tau[0], el.map(th, om, ta, "bound").tau[0]
    drive = ta[0] * om[0] >= 0
    assert (np.abs(bnd[drive]) >= np.abs(nom[drive])).all()
    assert (np.abs(bnd[~drive]) <= np.abs(nom[~drive])).all()
    assert (np.abs(bnd) > np.abs(nom))[drive & (ta[0] != 0)].all()


# ---- G9 ------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("make", [bowden, pair])
@pytest.mark.parametrize("mutation", ["sign", "transpose"])
def test_g9_mutations_fail_g1(make, mutation):
    el = make()
    el.mutation = mutation
    if mutation in el.vacuous_mutations:
        pytest.skip("vacuous for this type")
    assert residual(el, *states()) > 1e-3


def test_g9_the_cable_pairs_transposed_identity_is_vacuous_and_said_so():
    assert elements.REGISTRY["cable_pair"].vacuous_mutations == ("transpose",)
