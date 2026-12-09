"""dg-004-ankle A5 (tandem): checks of a5_tandem.py. Run: python -m pytest experiments/dg-004-ankle/tests/test_a5_tandem.py -q

The tandem identities run on the trials alone; the json checks read out/a5_tandem.json if it exists. What is guaranteed (a5_tandem's docstring):
n = 1 reproduces the kit; at a fixed ratio, n kits on the full torque equal one kit on 1/n of it; at N' = N sqrt(n/n') every row of n' is at most
sqrt(n/n') times n's at N (exactly that factor on the thermal and recurring-peak rows), so the best u over N is non-increasing in n. At a FIXED
ratio no row is guaranteed monotone in n (the rotor inertia torque grows with n); with zero rotor inertia every row scales as 1/n exactly."""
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

import a5_tandem as T  # noqa: E402
import anklelib as k  # noqa: E402

KIT = "cubemars-ri75-ph-kv70-welded"
OUTF = PKG / "out" / "a5_tandem.json"
ROWS = k.ROWS


@pytest.fixture(scope="module")
def trs():
    return {sp: k._trials(sp) for sp in k.SIZING_SPEEDS}


def half(trs, f):
    out = {}
    for sp, t in trs.items():
        t = dict(t)
        t["tau_pf_a"], t["tau_pf_d"] = f * t["tau_pf_a"], f * t["tau_pf_d"]
        out[sp] = t
    return out


def test_n1_is_the_kit():
    m = k.motor(KIT)
    t = T.tandem(m, 1)
    for key in m:
        assert t[key] == m[key] or key == "id", key


def test_scaled_keys():
    m = k.motor(KIT)
    t = T.tandem(m, 3)
    for key in ("T_cont", "T_peak", "J_rotor", "J_output", "mass_kg"):
        assert t[key] == pytest.approx(3 * m[key])
    assert t["km"] == pytest.approx(m["km"] * math.sqrt(3))
    for key in ("w_rated", "w_noload", "N_internal", "gearless"):
        assert t[key] == m[key]
    assert k.rep_torque(t) == pytest.approx(3 * k.rep_torque(m))


@pytest.mark.parametrize("basis", ("A", "D"))
@pytest.mark.parametrize("N", (12.0, 30.0))
def test_two_on_full_equals_one_on_half(trs, basis, N):
    m = k.motor(KIT)
    r2 = T.evaluate(T.tandem(m, 2), trs, basis, N)
    r1 = T.evaluate(T.tandem(m, 1), half(trs, 0.5), basis, N)
    for row in ROWS:
        assert r2[row] == pytest.approx(r1[row], rel=1e-9), row
    for sp in k.SIZING_SPEEDS:   # dissipation of the tandem = 2 x one kit's on half the torque
        assert r2["detail"][sp]["dissipation_w"] == pytest.approx(2 * r1["detail"][sp]["dissipation_w"], rel=1e-9)


@pytest.mark.parametrize("n", (1, 2, 4))
def test_scaled_ratio_rows(trs, n):
    """N' = N sqrt(n/n'): thermal and recurring peak scale by exactly sqrt(n/n'), the envelope row by at most that."""
    m = k.motor(KIT)
    N, n2 = 25.0, n + 1
    s = math.sqrt(n / n2)
    a = T.evaluate(T.tandem(m, n), trs, "D", N)
    b = T.evaluate(T.tandem(m, n2), trs, "D", N * s)
    assert b["thermal"] == pytest.approx(s * a["thermal"], rel=1e-9)
    assert b["recurring_peak"] == pytest.approx(s * a["recurring_peak"], rel=1e-9)
    assert b["envelope"] <= s * a["envelope"] * (1 + 1e-9)
    assert b["tail"] <= s * a["tail"] * (1 + 1e-9)


def test_zero_inertia_fixed_ratio_scales_as_one_over_n(trs):
    m = dict(k.motor(KIT), J_rotor=0.0, J_output=0.0)
    a = T.evaluate(T.tandem(m, 1), trs, "D", 30.0)
    for n in (2, 3):
        b = T.evaluate(T.tandem(m, n), trs, "D", 30.0)
        for row in ROWS:
            assert b[row] == pytest.approx(a[row] / n, rel=1e-9), row


def test_housed_body():
    od, lm = T.body("ri75-ph-kv70-welded", 3)
    assert (od, lm) == (76.0, 3 * 34.0 + 24.0 + 8.0)
    assert T.body("ri75-ph-kv70-welded", 1) == (76.0, 58.0)


# ---------------------------------------------------------------------------------------------------------------- the written json

@pytest.fixture(scope="module")
def res():
    if not OUTF.exists():
        pytest.skip("out/a5_tandem.json not written")
    return json.loads(OUTF.read_text(encoding="utf-8"))


def test_best_u_monotone_in_n(res):
    """Guaranteed by construction (the scaled N' is a candidate): best u(n+1) <= sqrt(n/(n+1)) best u(n), every variant, every row that the
    construction bounds is not separately ranked, so only worst u is tested (json rounding 1e-3)."""
    for e, vs in res["screen"]["by_kit"].items():
        for v, per in vs.items():
            for n in res["n"][:-1]:
                a, b = per[str(n)]["u"], per[str(n + 1)]["u"]
                assert b <= math.sqrt(n / (n + 1)) * a + 2e-3, (e, v, n, a, b)


def test_smallest_passing_n(res):
    for e, sm in res["screen"]["smallest_passing_n"].items():
        for name, key in (("D", "D_nom"), ("A", "A_nom"), ("D_sag", "D_sag"), ("A_sag", "A_sag")):
            per = res["screen"]["by_kit"][e][key]
            n = sm[name]
            if n is None:
                assert all(per[str(x)]["u"] > 1.0 for x in res["n"])
            else:
                assert per[str(n)]["u"] <= 1.0 and all(per[str(x)]["u"] > 1.0 for x in res["n"] if x < n)


def test_references_meet_their_claims(res):
    T5 = res["shell_mm"]
    for bk, ent in res["lever"]["bodies"].items():
        c = ent["counts"]
        assert c["pass_D_sag"] <= c["pass_D"] and c["pass_A_sag"] <= c["pass_A"]
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            if name not in ent:
                continue
            r = ent[name]
            assert r["admissible_full"], (bk, name)
            B = r["B"]
            assert B["B3_motor_housed"]["margin_mm"] >= T5 and B["B3_motor_housed"]["knee_clearance_mm"] >= 0.0
            assert B["B4_tube_mm"] >= T5 and B["B4_rod_end_room_mm"] >= 0.0 and B["B2_rod_axis"]["10"]["full"] >= T5
            assert B["B5_dc_ratio"] >= 0.2 and B["B1_pin_margin_minus_radius_mm"] >= T5
            if r["passes"]:
                assert r[b]["at_bus_sag"]["worst_u"] <= 1.0 and r[b]["worst_u"] <= 1.0
                assert r["rank_value"] == pytest.approx(r[b]["at_bus_sag"]["worst_u"], abs=2e-3)
            else:
                assert c[f"pass_{b}_sag"] == 0
            lf = r[b]["life"]
            if r["lead_mm"] in (8.0, 10.0):
                assert lf["u_life"] is None and "source needed" in lf["Ca_source"]
            assert r["housed_mm"] == ent["housed_mm"]
            assert r["mass"]["total_kg"] == pytest.approx(sum(x["kg"] for x in r["mass"]["lines"]), abs=1e-2)


def test_lever_bodies_pass_the_gate(res):
    for bk in res["lever"]["bodies"]:
        e, n = bk.split("|")
        assert res["screen"]["by_kit"][e]["D_sag"][n]["u"] <= 1.0
        assert res["inline_fit"]["by_kit"][e][n]["housed"]["span_5mm"] is not None
