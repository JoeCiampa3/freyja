"""
The cable types (docs/briefs/ariadne/actuator-map-brief.md, T3; adr-0035 D2, D5, D6, D8): `bowden` and `cable_pair` on synthetic fixtures.

- G1: the power balance at eta = 1 and by adr-0035 D1's rule at eta < 1.
- G6: the preload rule of D5(a), and a mutated preload below max |tau| / 2r fails it.
- G7: the bound friction variant's actuator-side demand is never below the nominal's where the actuator drives, nor above it where it is driven.
- G9: a sign flip and a transposed Jacobian each fail G1.
- An independent computation (D8(c)): the Bowden chain against analysis/shoulder_packaging.py's own closed form and its tension-by-tension chain.
- The preloaded Bowden pair (memo 94 decision 2): the closed form against an RK4 integration of each strand along the conduit, P = 0 against the
  single-strand map, the preload's friction against its bound, G1 by the strand chain, G7 signed, G9, and `preload` as an optional parameter.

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


# ---- the preloaded Bowden pair (memo 94 decision 2, approved by Joe 2026-12-07) ------------------------------------------------------------------
# A Bowden with an optional `preload` P carries both strands of a closed loop through the conduit, each strand's tension growing or falling by the
# capstan equation in the sense of its own motion. Closed form while both strands are taut: tau_drum = r_drum (F cosh s + sigma 2 P sinh s), s = mu
# sum theta, F = tau_in / (r_cap eta_cap^+-1), sigma the sense of motion (adr-0009 D2(c)'s quadrant: where the input drives, sigma = sign tau_in).

PRELOAD = 150.0               # [design, fixture]: below max |F| / 2 = 15 / 0.029 / 2 = 259 N, so the fixture states hold taut and slack samples
RK4_STEPS = 4000              # mine: RK4 on dT/dphi = +-mu T over the bend; local error ~ (mu h)^5, far below CLOSED_REL's use here
SRC = ["[design, fixture]"]
RK4_REL = 1e-11               # mine: the integration's own error budget at RK4_STEPS, about 100x the double-precision floor


def pre(**kw):
    return bowden(preload=PRELOAD, **kw)


def _rk4_capstan(T0, mu, bend, sense):
    """A strand's tension carried along the conduit from the joint to the drum: dT/dphi = sense mu T (sense +1 where the strand moves toward the drum)."""
    h = bend / RK4_STEPS
    T = np.asarray(T0, float).copy()
    k = sense * mu
    for _ in range(RK4_STEPS):
        k1 = k * T
        k2 = k * (T + h * k1 / 2)
        k3 = k * (T + h * k2 / 2)
        k4 = k * (T + h * k3)
        T = T + h * (k1 + 2 * k2 + 2 * k3 + k4) / 6
    return T


def strand_by_strand(ta, om, P, variant="nominal"):
    """The drum torque from the two strands' tensions, each integrated along the conduit on its own: independent of the closed form."""
    p = BOWDEN
    mu, bend = p["mu"][variant], math.radians(p["bend"])
    rc, rd, ec = p["r_cap"] / 1000, p["r_drum"] / 1000, p["capstan_efficiency"]
    tau, w = ta[0], om[0]
    drive = tau * w >= 0
    F = np.where(drive, tau / ec, tau * ec) / rc
    sense = np.where(drive, np.sign(tau), -np.sign(tau))
    sense = np.where(sense == 0, np.where(w == 0, 1.0, np.sign(w)), sense)
    taut = np.abs(F) / 2 <= P
    Ta = np.where(taut, P + F / 2, np.where(F > 0, F, 0.0))           # strand a pulls in the +tau sense
    Tb = np.where(taut, P - F / 2, np.where(F < 0, -F, 0.0))
    up = sense > 0                                                     # strand a moves toward the drum
    Ta_d = np.where(up, _rk4_capstan(Ta, mu, bend, +1), _rk4_capstan(Ta, mu, bend, -1))
    Tb_d = np.where(up, _rk4_capstan(Tb, mu, bend, -1), _rk4_capstan(Tb, mu, bend, +1))
    return rd * (Ta_d - Tb_d), taut


@pytest.mark.parametrize("variant", ["nominal", "bound"])
def test_preloaded_bowden_equals_a_strand_by_strand_capstan_integration(variant):
    th, om, ta = states()
    out = pre().map(th, om, ta, variant).tau[0]
    ref, taut = strand_by_strand(ta, om, PRELOAD, variant)
    assert taut.any() and (~taut).any()                                # both regimes are exercised
    assert np.max(np.abs(out - ref) / np.maximum(np.abs(ref), 1e-9)) <= RK4_REL


def test_preloaded_bowden_at_zero_preload_is_the_single_strand_map():
    th, om, ta = states()
    for v in ("nominal", "bound"):
        assert np.array_equal(bowden(preload=0.0).map(th, om, ta, v).tau, bowden().map(th, om, ta, v).tau)


def test_preload_friction_is_the_difference_and_reaches_its_bound_at_zero_load():
    th, om, ta = states()
    el = pre()
    s = 0.10 * math.radians(BOWDEN["bend"])
    bound = 2 * PRELOAD * BOWDEN["r_drum"] / 1000 * math.sinh(s)
    out = el.map(th, om, ta)
    extra = out.extras["preload_friction_Nm"][0]
    assert np.allclose(extra, out.tau[0] - bowden().map(th, om, ta).tau[0], rtol=0, atol=1e-12)
    assert np.abs(extra).max() <= bound * (1 + 1e-12)
    zero = ta[0] == 0
    assert np.allclose(np.abs(extra[zero]), bound, rtol=1e-12, atol=0)


@pytest.mark.parametrize("variant", ["nominal", "bound"])
def test_g1_preloaded_bowden_by_the_mappers_rule(variant):
    from drives import mapper
    el = pre()
    th, om, ta = states()
    out = el.map(th, om, ta, variant)
    assert mapper.residual(el, elements.State(th, om, ta), out, variant) <= G1_REL


@pytest.mark.parametrize("mutation", ["sign", "transpose"])
def test_g9_mutations_of_the_preloaded_bowden_fail_g1(mutation):
    from drives import mapper
    el = pre()
    el.mutation = mutation
    th, om, ta = states()
    assert mapper.residual(el, elements.State(th, om, ta), el.map(th, om, ta), "nominal") > 1e-3


def test_g7_preloaded_the_actuators_torque_along_the_motion_is_never_lower_at_the_bound():
    el = pre()
    th, om, ta = states()
    nom, bnd = el.map(th, om, ta, "nominal").tau[0], el.map(th, om, ta, "bound").tau[0]
    sense = el.sense(ta[0], om[0])
    assert (sense * (bnd - nom) >= 0).all()
    cases = {"c": {"recurrence": "recurring", "kinematics": [{"id": "k", "omega": {"in": om.tolist()}}],
                   "trials": [{"kin": "k", "tau": {"in": ta.tolist(), "b": {"nominal": [nom.tolist()], "bound": [bnd.tolist()]}}}]}}
    doc = {"coupling": {"id": "in"}, "actuators": [{"chain": [{"id": "b"}]}]}
    assert el.map_checks(cases, doc)["friction_variants/b"]["c"]["order_violation_Nm"] == 0.0


def test_the_drive_file_admits_preload_as_an_optional_bowden_parameter():
    assert "preload" in elements.REGISTRY["bowden"].optional and elements.REGISTRY["bowden"].units["preload"] == "N"
    spec = {"id": "b", "type": "bowden", "params": {k: {"value": v, "unit": elements.REGISTRY["bowden"].units[k], "source": SRC}
                                                    for k, v in BOWDEN.items() if k != "mu"}}
    spec["params"]["mu"] = {b: {"value": BOWDEN["mu"][b], "unit": "1", "source": SRC} for b in ("nominal", "bound")}
    d = drivefile.Drive.__new__(drivefile.Drive)
    assert d._spec_errors(spec) == []
    spec["params"]["preload"] = {"value": PRELOAD, "unit": "N", "source": SRC}
    assert d._spec_errors(spec) == []
    spec["params"]["preload"] = {"value": PRELOAD, "unit": "kN", "source": SRC}
    assert d._spec_errors(spec) == ["b/preload: unit 'kN', bowden reads 'N'"]


def test_the_preloaded_bowden_reports_where_its_loop_goes_slack_over_the_recurring_cases():
    el = pre()
    th, om, ta = states()
    F = np.where(ta[0] * om[0] >= 0, ta[0] / BOWDEN["capstan_efficiency"], ta[0] * BOWDEN["capstan_efficiency"]) / (BOWDEN["r_cap"] / 1000)
    out = {v: el.map(th, om, ta, v).tau[0].tolist() for v in ("nominal", "bound")}
    trial = {"kin": "k", "tau": {"in": ta.tolist(), "b": {v: [x] for v, x in out.items()}}}
    kin = [{"id": "k", "omega": {"in": om.tolist()}}]
    cases = {"c": {"recurrence": "recurring", "kinematics": kin, "trials": [trial]},
             "r": {"recurrence": "rare", "kinematics": kin, "trials": [trial]}}
    doc = {"coupling": {"id": "in"}, "actuators": [{"chain": [{"id": "b"}]}]}
    loop = el.map_checks(cases, doc)["preload_loop/b"]
    assert loop["slack_samples"] == int((np.abs(F) / 2 > PRELOAD).sum()) > 0 and loop["samples"] == N
    assert loop["required_N"] == round(float(np.abs(F).max() / 2), 6) and loop["recurring_cases"] == ["c"]
    assert loop["pass"] is False
    assert "preload_loop/b" not in bowden().map_checks(cases, doc)
