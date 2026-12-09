"""dg-004-ankle A7 (slider-crank): checks of a7_slider.py. Run: python -m pytest experiments/dg-004-ankle/tests/test_a7_slider.py -q

Kinematics on synthetic axes (the root satisfies the rod length, the analytic jac matches a central difference, a vertical axis with a long rod
reduces to the pin's lever arm, the sign matches a4's convention: for a pin behind the ankle ds/dpf > 0, the nut moving away from the motor
dorsiflexes, and push-off loads the rod in tension). The json checks read out/a7_slider.json if it exists: each reference that claims to pass meets
every threshold it claims."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PKG))

ROOT = PKG.parents[2]
CACHE = ROOT / "data" / "envelope" / "cache"
pytestmark = pytest.mark.skipif(not (CACHE / "shank_R.npz").exists() or not (CACHE / "foot_R.npz").exists(), reason="envelope cache not pulled")

import a4_lever as L  # noqa: E402
import a7_slider as S  # noqa: E402

OUTF = PKG / "out" / "a7_slider.json"
ANGLES = np.radians([-62.1, -30.0, 0.0, 15.0, 25.0])


def tilted_geo(pin=(-32.0, 0.0, 5.0), s_n=120.0):      # rod about 155 mm (a reference's order); a 51 mm rod passes dead centre near -62 deg
    S0 = np.array([-25.0, -10.0, -130.0])
    d = np.array([-0.11, -0.02, -1.0])
    d = d / np.linalg.norm(d)
    return {"S0": S0, "d": d, "pin": list(pin), "Lr": S.lr_for(S0, d, s_n, list(pin)), "s_n": s_n}


def test_root_satisfies_rod_length():
    geo = tilted_geo()
    kk = S.nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], ANGLES, 0.0)
    assert kk["ok"].all()
    P = geo["S0"] + kk["s"][:, None] * geo["d"]
    err = np.abs(np.linalg.norm(P - kk["A"], axis=1) - geo["Lr"])
    assert err.max() < 1e-9
    # also off ie = 0, and the nut is above the pin along d (the chosen branch)
    kk2 = S.nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], ANGLES, math.radians(12.0))
    P2 = geo["S0"] + kk2["s"][:, None] * geo["d"]
    assert np.abs(np.linalg.norm(P2 - kk2["A"], axis=1) - geo["Lr"]).max() < 1e-9
    assert (((kk["A"] - P) @ geo["d"]) > 0).all()
    # at pf = ie = 0 the root is the neutral position the rod length was built from
    assert abs(float(S.nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], 0.0, 0.0)["s"]) - geo["s_n"]) < 1e-9


def test_jac_matches_central_difference():
    geo = tilted_geo()
    lead = 5.0
    jac = S.jac_fn(geo, lead)
    h = 1e-6
    s = lambda q: S.nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], q, 0.0)["s"]  # noqa: E731
    fd = 2.0 * math.pi / lead * (s(ANGLES + h) - s(ANGLES - h)) / (2.0 * h)
    assert np.allclose(jac(ANGLES), fd, rtol=1e-6, atol=1e-6)


@pytest.mark.parametrize("pin", [(-32.0, 0.0, 0.0), (-28.0, 0.0, -20.0)])
def test_vertical_axis_long_rod_gives_lever_arm(pin):
    A0 = L.pin_shank(list(pin), 0.0, 0.0)[0]
    d = np.array([0.0, 0.0, -1.0])
    S0 = A0 + np.array([0.0, 0.0, 3000.0])          # the axis through a point directly above the pin's neutral position
    Lr = 2000.0                                      # long rod
    ds = float(S.nut_kin(S0, d, Lr, list(pin), 0.0, 0.0)["ds"])
    lever = abs(pin[0])                              # dA/dpf at pf = 0 is (-z, 0, x): the vertical component is the pin's x
    assert abs(abs(ds) - lever) / lever < 0.01


def test_sign_convention_matches_a4():
    """pf > 0 dorsiflexion: a pin behind the ankle goes down, the nut follows away from the motor (ds/dpf > 0), as a4's dl/dpf > 0;
    a push-off moment (negative) gives F = tau / (ds/dq) < 0: tension in the rod."""
    geo = tilted_geo()
    ds = S.nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], ANGLES, 0.0)["ds"]
    dl = L.length_grad(geo["S0"], geo["pin"], ANGLES, 0.0)[1]
    assert (ds > 0).all() and (dl > 0).all()
    tau_pushoff = -100.0
    assert tau_pushoff / (ds[2] / 1000.0) < 0.0


@pytest.fixture(scope="module")
def res():
    if not OUTF.exists():
        pytest.skip("out/a7_slider.json not generated")
    return json.loads(OUTF.read_text(encoding="utf-8"))


def _check_admissible(r):
    M, kn = r["margins"], r["kin"]
    assert r["admissible_full"] is True
    assert M["motor"]["motor_margin_mm"] >= 5.0 and M["motor"]["knee_clearance_mm"] >= 0.0 and M["motor"]["slab_overrun_mm"] <= 1e-9
    assert M["tube_mm"] >= 5.0 and M["guide_mm"] >= 5.0
    assert M["rod_axis"]["10"]["full"] >= 5.0
    assert M["pin_margin_minus_radius_mm"] >= 5.0
    assert M["travel_slack_mm"] >= -1e-3
    assert kn["dc_ratio"] >= 0.2 and kn["rod_angle_walk_deg"] <= 15.0


def test_json_references_meet_their_claims(res):
    seen = 0
    for bk, e in res["bodies"].items():
        if e.get("no_admissible"):
            assert e["counts"]["admissible_geometries"] == 0
            if "best_compromise_detail" in e:
                assert e["best_compromise_detail"]["admissible"] is False
            continue
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            r = e[name]
            _check_admissible(r)
            if r["passes"]:
                seen += 1
                assert r[b]["at_bus_sag"]["worst_u"] <= 1.0
                assert r[b]["worst_u"] <= 1.0
                assert abs(r["rank_value"] - r[b]["at_bus_sag"]["worst_u"]) < 2e-3
            for basis in ("A", "D"):
                lf = r[basis]["life"]
                if lf["Ca_n"] is None:
                    assert lf["u_life"] is None
                else:
                    assert abs(lf["u_life"] - lf["required_Ca_n"] / lf["Ca_n"]) < 2e-3
    c = {bk: e["counts"] for bk, e in res["bodies"].items()}
    for v in c.values():
        assert v["pass_D_sag"] <= v["pass_D"] and v["pass_A_sag"] <= v["pass_A"] and v["pass_everything_cited_lead"] <= v["pass_A_sag"]
    assert seen >= 0


REFS = ("reference_D", "reference_A", "best_compromise_detail")


def _bodies_with_ref(res):
    out = [(bk, e) for bk, e in res["bodies"].items() if any(nm in e for nm in REFS)]
    assert out
    return out


def test_referee_sections_exist(res):
    assert "referee_additions" in res
    for bk, e in _bodies_with_ref(res):
        for sec in ("ie_range", "no_knee_keepout", "threshold_sensitivity"):
            assert sec in e, (bk, sec)
        for nm in REFS:
            if nm in e:
                o = e["ie_range"]["refs"][nm]
                assert set(o["sets"]) == {"a_locked", "b_search", "c_model_limits", "d_trial_extremes"}
                assert set(o["ranges"]) >= {"symmetric_deg", "inversion_deg", "eversion_deg"}
                assert e["threshold_sensitivity"]["tilt"]["refs"][nm]["tilt_deg"] == e[nm]["body_tilt_deg"]
        assert {"c_model_limits", "d_trial_extremes"} <= set(e["ie_range"]["search"])


def test_ie_set_b_matches_reference_capsule_margin(res):
    """Set (b) is the search's pose set: its rod margin is the reference's capsule check, its tube margin the reference's tube margin."""
    n = 0
    for bk, e in _bodies_with_ref(res):
        for nm in REFS:
            if nm not in e:
                continue
            b = e["ie_range"]["refs"][nm]["sets"]["b_search"]
            assert abs(b["rod_capsule_mm"] - e[nm]["margins"]["rod_capsule_oracle"]["10"]["full"]) <= 0.05, (bk, nm)
            assert abs(b["tube_mm"] - e[nm]["margins"]["tube_mm"]) <= 0.05, (bk, nm)
            assert abs(b["guide_mm"] - e[nm]["margins"]["guide_mm"]) <= 0.05, (bk, nm)
            n += 1
    assert n > 0


def test_tightened_limits_never_add(res):
    for bk, e in res["bodies"].items():
        ts = e["threshold_sensitivity"]
        base, c = ts["base"], e["counts"]
        assert (base["admissible_geometries"], base["pass_D_sag"], base["pass_A_sag"]) == (c["admissible_geometries"], c["pass_D_sag"], c["pass_A_sag"])
        for nm, v in ts.items():
            if nm in ("base", "tilt"):
                continue
            for x in ("admissible_geometries", "pass_D_sag", "pass_A_sag"):
                assert v[x] <= base[x], (bk, nm, x)
            for x in ("best_D_sag", "best_A_sag"):
                if v[x] is not None:
                    assert base[x] is not None and v[x] >= base[x] - 1e-9, (bk, nm, x)
        s = e["ie_range"]["search"]
        assert s["admissible_b"] == c["admissible_geometries"]
        for nm in ("c_model_limits", "d_trial_extremes"):
            assert s[nm]["admissible"] <= s["admissible_b"]
        nk = e["no_knee_keepout"]
        for x in ("admissible_geometries", "pass_D_sag", "pass_A_sag"):     # removing a constraint over a superset of placements never removes
            assert nk["without_keepout"][x] >= nk["with_keepout"][x]
