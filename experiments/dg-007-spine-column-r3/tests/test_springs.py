"""dg-007 springs: the spring-effect model reproduces round 2's reference, equals the ring with linear springs, is energy-consistent, keeps
tendons non-negative and holds preloaded levels honestly; springs.json's headline numbers and verdicts follow from its own rows.
Offline, no meshes needed. Run: .venv/bin/python -m pytest experiments/dg-007-spine-column-r3/tests/test_springs.py -q -p no:cacheprovider"""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
import springlib as S  # noqa: E402

DATA = G / "package" / "data" / "springs.json"


@pytest.fixture(scope="module")
def sh2():
    return S.load_shares(basis="round2")


@pytest.fixture(scope="module")
def ref(sh2):
    return S.evaluate(S.reference_set(), sh=sh2, full=False)


def hold(ev, case):
    return next(h for h in ev["holds"] if h["case"] == case)


def test_reference_reproduced(ref):
    h = hold(ref, "hang lean 60")
    assert abs(h["redistribution_deg"] - 5.4) <= 0.3
    assert abs(h["chest_shift_mm"] - 16.0) <= 2.0
    assert set(h["gain_levels"]) == {"L3/4", "L4/5", "L5/S1"}
    assert abs(h["redistribution_deg"] - h["half_abs_sum_deg"]) < 1e-9        # positive errors = half the magnitudes (sum of errors is 0)
    assert abs(ref["nod"]["gov_largest_deg"] - 0.5266) < 0.01                 # round 2 C14: -0.53 deg
    assert abs(ref["nod"]["walk_p95_unsealed_deg"] - 0.8536) < 0.01


def test_linear_springs_equal_ring(ref, sh2):
    ev = S.evaluate(S.ring_as_springs(), sh=sh2, full=False)
    d = max(abs(a - b) for h1, h2 in zip(ref["holds"], ev["holds"]) for a, b in zip(h1["angles_deg"], h2["angles_deg"]))
    assert d < 1e-6


def test_energy_consistent_nonlinear_law(sh2):
    ss = S.size_set(1200.0, sh2, preload_n=0.0, knee=(0.5, 3.0))
    an, pre = S.build_analysis(ss, sh2)
    col = an.models(pre)["fe"]
    assert not col.fast
    rng = np.random.default_rng(1)
    for _ in range(5):
        u = rng.uniform(0.1, 0.95, col.n)
        th = np.where(rng.random(col.n) < 0.6, u * col.hi, u * col.lo)    # inside the stops, both directions, past the knee too
        z = np.append(th, 0.01)
        M = rng.normal(0, 20000, col.n)
        g, H, _, _ = col.grad_hess(z, M, 1.0)
        for i in range(col.n):
            e = np.zeros(col.n + 1)
            e[i] = 1e-7
            fd = (col.energy(z + e, M, 1.0) - col.energy(z - e, M, 1.0)) / 2e-7
            assert abs(fd - g[i]) <= 1e-4 * (abs(g[i]) + 1e3)


def test_tendons_never_negative_and_squeeze(sh2):
    ev = S.evaluate(S.size_set(1200.0, sh2), sh=sh2, full=False)
    for h in ev["holds"]:
        assert min(h["tension_n"].values()) >= 0.0
        assert h["residual"] < 1e-6
        # pivot squeeze = tendon sum + spring axial forces
        assert np.allclose(np.array(h["N_pivot_n"]), h["squeeze_n"] + np.array(h["spring_axial_n"]))


def test_preload_breakaway_held_honestly(sh2):
    ss = S.size_set(1200.0, sh2, preload_n=50.0)
    an, pre = S.build_analysis(ss, sh2)
    col = an.models(pre)["fe"]
    tot = 0.05 * float(an.flex.sum())
    r = col.x_for_total(np.zeros(an.n), tot)
    assert r["residual"] < 1e-6
    held = r["held"]
    assert np.all(np.abs(r["th"][held]) < 1e-12)
    assert np.all(r["held_moment"][held] <= col.P_plus[held] + 1e-6)
    assert np.all(r["held_moment"][held] >= -col.P_minus[held] - 1e-6)
    assert min(r["T"]) >= 0.0


def test_json_headlines_follow_from_rows():
    if not DATA.exists():
        pytest.skip("springs.json not generated")
    o = json.loads(DATA.read_text(encoding="utf-8"))
    r = o["reference"]
    assert r["reproduced"] is (abs(r["redistribution_deg"] - 5.4) <= 0.3 and abs(r["chest_shift_mm"] - 16.0) <= 2.0)
    assert r["linear_springs_equal_ring_max_angle_diff_deg"] < 1e-6
    for b in ("invivo", "round2"):
        want = any(t["basis"] == b and t["kind"] != "A1ap0" and t["worst_redistribution_deg"] < 5.4 and t["worst_chest_shift_mm"] < 16.0
                   and t["gates"]["G5_cables"] and t["gates"]["G5_pivot_pressure_and_lift_off"] and t["gates"]["nod"] for t in o["trade_curve"])
        assert o["verdict"]["any_setting_beats_5_4_deg_16_mm_passing_cable_pivot_nod"][b] is want
    for t in o["trade_curve"]:
        assert t["gates"]["G5_cables"] is (t["cable_factor_min"] >= 4.0)
    rec = o["recommended"]["summary"]
    assert rec["gates"]["G5_cables"] and rec["gates"]["nod"] and rec["gates"]["G2_no_dead_band"]
    # reproduce the recommended row's worst redistribution from the model (one evaluation, shapes only)
    lab = o["recommended"]["label"]
    kind, basis, T = lab.split("|")
    sh = S.load_shares(basis="round2" if basis == "round2" else "rom")
    lev = o["lever_profile"][basis]["back_mm"] if kind == "A1lev" else None
    ev = S.evaluate(S.size_set(float(T), sh, levers_back=lev), sh=sh, full=False)
    assert math.isclose(ev["worst_redistribution"]["value"], rec["worst_redistribution_deg"], abs_tol=2e-3)
