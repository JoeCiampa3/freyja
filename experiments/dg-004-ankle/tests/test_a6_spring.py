"""dg-004-ankle A6 (parallel ankle spring): checks of a6_spring.py's bookkeeping. Run: python -m pytest experiments/dg-004-ankle/tests/test_a6_spring.py -q

k = 0 must reproduce a1's no-spring numbers and anklelib's own rows; the spring must reduce the drive's push-off torque; S1 equals S2 where q > q0;
the drive's work plus the spring's work is the joint's work, and the spring's net work over a closed stride is zero up to the recorded speed
channel's departure from d(q)/dt (see test_spring_net_work)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
sys.path.insert(0, str(PKG))

import anklelib as al  # noqa: E402
import a6_spring as a6  # noqa: E402

SPEEDS = ("0.5", "1.4", "1.6")
A1 = json.loads((PKG / "out" / "a1_demand.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def trs():
    return {sp: al.load_trials(sp) for sp in SPEEDS}


@pytest.mark.parametrize("sp", SPEEDS)
@pytest.mark.parametrize("basis", ("A", "D"))
def test_k0_reproduces_a1(trs, sp, basis):
    a1 = A1["speeds"][sp]["pooled"][basis]
    for model in a6.MODELS:
        for q0 in (-10.0, 0.0, 10.0):
            s = a6.joint_stats(trs[sp], basis, model, 0.0, q0)
            assert s["peak_p95_max"] == pytest.approx(a1["abs_peak_p95_max"], rel=1e-12)
            assert s["rms"] == pytest.approx(a1["rms"], rel=1e-12)
            assert s["pos_power_p95"] == pytest.approx(a1["positive_power_w_p95_max"][0], rel=1e-12)
            assert s["work_pos_mean"] == pytest.approx(a1["work_pos_j_mean"], rel=1e-12)
            assert s["df_peak_p95_max"] == pytest.approx(a1["dorsiflexion_peak_p95_max"], rel=1e-12)
            assert s["spring_peak_p95_max"] == (0.0, 0.0)


def test_k0_reproduces_anklelib_rows():
    m = al.motor("cubemars-ri75-ph-kv70-welded")
    ref = al.worst_over_speeds_1dof(m, "D", 30.0, a6.ETA)
    got = a6.evaluate({sp: a6.with_spring(al._trials(sp), "S2", 0.0, 5.0) for sp in al.SIZING_SPEEDS}, "D", m, 30.0)
    for r in al.ROWS:
        assert got[r] == ref[r]


def test_with_spring_copies(trs):
    tr = trs["1.4"]
    before = tr["tau_pf_d"].copy()
    out = a6.with_spring(tr, "S2", 500.0, 0.0, share=0.5)
    assert out is not tr and np.array_equal(tr["tau_pf_d"], before)
    assert out["q_pf"] is tr["q_pf"]
    np.testing.assert_allclose(out["tau_pf_d"], 0.5 * (before - a6.spring_torque("S2", 500.0, 0.0, tr["q_pf"])), rtol=0, atol=1e-12)


def test_sign_push_off(trs):
    """At push-off the joint moment is plantarflexion (negative) with the ankle dorsiflexed past q0: the spring must reduce |tau_drive|."""
    assert a6.spring_torque("S1", 300.0, 0.0, math.radians(15.0)) < 0.0                       # pushes toward plantarflexion
    tau_joint = -100.0
    drive = tau_joint - float(a6.spring_torque("S1", 300.0, 0.0, math.radians(15.0)))
    assert abs(drive) < abs(tau_joint)
    tr = trs["1.6"]
    tau = tr["tau_pf_d"]
    r = np.arange(len(tau))
    i = (-tau).argmax(axis=1)                                                                  # each stride's plantarflexion peak
    q, t = tr["q_pf"][r, i], tau[r, i]
    sel = q > 0.0
    assert sel.mean() > 0.9                                                                    # push-off peak is dorsiflexed (a1: about +15 deg)
    ts = a6.spring_torque("S1", 300.0, 0.0, q[sel])
    assert np.all(np.abs(t[sel] - ts) < np.abs(t[sel]))
    k0 = a6.joint_stats(tr, "D", "S1", 0.0, 0.0)["peak_p95_max"][0]
    assert a6.joint_stats(tr, "D", "S1", 300.0, 0.0)["peak_p95_max"][0] < k0


@pytest.mark.parametrize("q0", (-10.0, 0.0, 5.0))
def test_s1_equals_s2_where_engaged(trs, q0):
    q = trs["1.4"]["q_pf"]
    s1, s2 = a6.spring_torque("S1", 400.0, q0, q), a6.spring_torque("S2", 400.0, q0, q)
    on = q > math.radians(q0)
    assert on.any() and (~on).any()
    assert np.array_equal(s1[on], s2[on])
    assert np.all(s1[~on] == 0.0) and np.all(s2[~on] >= 0.0)


def _work(p, T):
    return (p * (np.asarray(T, float) / p.shape[1])[:, None]).sum(axis=1)


@pytest.mark.parametrize("sp", SPEEDS)
def test_power_bookkeeping(trs, sp):
    """Per stride: drive work + spring work = joint work (P = tau qd, exact by construction; checked to rounding)."""
    tr = trs[sp]
    for basis in ("A", "D"):
        tau, qd, T = al.tau_pf(tr, basis), tr["qd_pf"], tr["T"]
        ts = a6.spring_torque("S2", 900.0, -5.0, tr["q_pf"])
        drive = al.tau_pf(a6.with_spring(tr, "S2", 900.0, -5.0), basis)
        np.testing.assert_allclose(_work(drive * qd, T) + _work(ts * qd, T), _work(tau * qd, T), rtol=0, atol=1e-9)


@pytest.mark.parametrize("sp", SPEEDS)
def test_spring_net_work(trs, sp):
    """Over a closed stride an S2 spring does no net work. The strides are stored periodic (100 frames, the derivative taken across the wrap), so
    with the speed replaced by anklelib.ddt(q) the spring's net work vanishes identically (central differences telescope); checked to 1e-9 J.
    With the recorded speed channel the residual is exactly -k sum((q - q0)(qd - ddt(q))) dt, i.e. wholly the channel's departure from the
    angle's derivative (pooled rms about 0.013 rad/s at 1.6 m/s against a speed rms of about 1.9 rad/s); this is checked as an identity, and its
    size is bounded against the joint's positive work: it must stay below 1 % per stride at k = 900 N m/rad, q0 = -5 deg (the grid's stiffest
    spring). The 1 % was set before the residual was computed, from the order the channel mismatch implies (0.013 rad/s x 0.3 rad x 900 N m/rad
    x ~1 s ~ 3.5 J if fully coherent, ~0.35 J for an incoherent sum over 100 frames, against 7 to 30 J of positive joint work). Measured
    afterwards: |residual| p95 0.019 to 0.022 J, max 0.037 J; largest ratio to the stride's positive joint work 0.54 % (0.5 m/s), 0.23 % at
    1.4 and 1.6 m/s."""
    tr = trs[sp]
    q, qd, T = tr["q_pf"], tr["qd_pf"], tr["T"]
    k, q0 = 900.0, -5.0
    ts = a6.spring_torque("S2", k, q0, q)
    assert np.max(np.abs(_work(ts * al.ddt(q, T), T))) < 1e-9
    res = _work(ts * qd, T)
    np.testing.assert_allclose(res, -k * _work((q - math.radians(q0)) * (qd - al.ddt(q, T)), T), rtol=0, atol=1e-9)
    wpos = _work(np.maximum(al.tau_pf(tr, "D") * qd, 0.0), T)
    assert np.max(np.abs(res) / wpos) < 0.01


def test_best_N_not_worse_than_coarse():
    m = al.motor("cubemars-ri70-kv95")
    trs2 = {sp: a6.with_spring(al._trials(sp), "S1", 400.0, 0.0, share=0.5) for sp in al.SIZING_SPEEDS}
    b = a6.best_N(trs2, "D", m)
    assert 10.0 <= b["N"] <= 120.0
    for N in a6.N_COARSE[::4]:
        assert b["u"] <= a6.evaluate(trs2, "D", m, N)["worst_u"] + 1e-12


def test_halves_alternate():
    h0, h1 = a6.halves({sp: al._trials(sp) for sp in al.SIZING_SPEEDS})
    ids = sorted(h0 + h1)
    assert list(h0) == ids[0::2] and list(h1) == ids[1::2] and not set(h0) & set(h1)
