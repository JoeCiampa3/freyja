"""dg-002-knee: checks of the package's own machinery. Run: python -m pytest experiments/dg-002-knee/tests -q"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
ROOT = PKG.parents[2]
sys.path.insert(0, str(PKG))
sys.path.insert(0, str(ROOT / "tools"))

import kneelib as k  # noqa: E402

CACHE = ROOT / "data" / "envelope" / "cache" / "thigh_R.npz"
needs_cache = pytest.mark.skipif(not CACHE.exists(), reason="envelope cache not pulled")


def test_trials_reproduce_the_tracked_envelope_rows():
    """sim/runs/ENVELOPE.md, knee_right at 1.4 m/s: 89.3 / 120.9 N m (A) and at 1.6 m/s: 111.7 / 133.8 (A), 81.8 / 94.7 (dataset-direct)."""
    t = k.load_trials("1.4")
    r = t["side"] == "right"
    assert np.allclose(k.p95_max(k.trial_peaks(t["tau_a"][r])), (89.3, 120.9), atol=0.06)
    t = k.load_trials("1.6")
    r = t["side"] == "right"
    assert np.allclose(k.p95_max(k.trial_peaks(t["tau_a"][r])), (111.7, 133.8), atol=0.06)
    assert np.allclose(k.p95_max(k.trial_peaks(t["tau_d"][r])), (81.8, 94.7), atol=0.06)


def test_trial_counts():
    assert [len(k.load_trials(s)["T"]) for s in ("0.5", "1.4", "1.6")] == [594, 938, 1038]


def test_boundary_points():
    m = {"w_noload": 400.0, "w_rated": 300.0, "T_cont": 2.0}
    av = k.torque_available(m, np.array([0.0, 300.0, 350.0, 400.0, 350.0]), 5.0, np.array([True, True, True, True, False]))
    assert np.allclose(av, [5.0, 2.0, 1.0, 0.0, 5.0])


def test_rows_on_a_synthetic_trial():
    """One trial of constant torque 10 N m at the joint, at rest, through N = 10 lossless: port torque 1 N m; rows are n x 1 / capability."""
    m = {"gearless": True, "T_cont": 2.0, "T_peak": 5.0, "w_noload": 400.0, "w_rated": 300.0, "J_output": 0.0, "km": None, "N_internal": 1.0}
    tr = {"q": np.zeros((1, 100)), "qd": np.zeros((1, 100)), "tau_d": np.full((1, 100), 10.0), "T": np.array([1.0])}
    r = k.rows(k.map_to_port(tr, "D", m, 10.0, 1.0), m)
    assert math.isclose(r["recurring_peak"], 1.5 * 1.0 / 5.0) and math.isclose(r["thermal"], 1.25 * 1.0 / 2.0)
    assert math.isclose(r["envelope"], 1.5 * 1.0 / 5.0) and math.isclose(r["tail"], 1.0 / 5.0)


def test_efficiency_follows_power_flow():
    m = {"gearless": True, "T_cont": 2.0, "T_peak": 5.0, "w_noload": 400.0, "w_rated": 300.0, "J_output": 0.0, "km": None, "N_internal": 1.0}
    tr = {"q": np.zeros((1, 100)), "qd": np.full((1, 100), 1.0), "tau_d": np.full((1, 100), 10.0), "T": np.array([1.0])}
    drive = k.map_to_port(tr, "D", m, 10.0, 0.8)["torque"][0, 0]
    tr["tau_d"] = -tr["tau_d"]
    brake = k.map_to_port(tr, "D", m, 10.0, 0.8)["torque"][0, 0]
    assert math.isclose(drive, 10.0 / 10.0 / 0.8) and math.isclose(brake, -10.0 / 10.0 * 0.8)


@needs_cache
def test_lever_formula_is_the_admitted_element():  # geometry: the RI85-PH reference_A of round 1
    import a4_lever
    from drives.ballscrew import BallscrewLever
    a, t0, px, h, lead = 34.0, 130.0, 20.0, 160.0, 4.0
    el = BallscrewLever({"id": "t"}, {"arm": a, "pivot": [px, -h], "theta0": t0, "lead": lead, "screw_efficiency": 0.9})
    th = np.radians(np.array([0.0, 30.0, 70.0, 120.0, 141.0]))
    J = el.jacobian(th[None, :])[:, 0, 0]
    assert np.allclose(J, 2.0 * math.pi / (lead / 1000.0) * a4_lever.ds_dtheta(th, a, t0, px, h))


@needs_cache
def test_knee_sd_is_the_union_at_zero_flexion_and_the_frames_agree():
    import kneegeom as g
    thigh, shank = g.segments()
    kj = g.kjc()
    assert math.isclose(-kj[2], thigh.length, abs_tol=1e-6)
    p = kj + np.array([[10.0, 0.0, 30.0], [10.0, 0.0, -30.0], [-20.0, 5.0, 0.5]])
    sd = g.knee_sd(p, 0.0)
    assert math.isclose(sd[0], thigh.signed_distance(p[:1])[0]) and math.isclose(sd[1], shank.signed_distance(p[1:2] - kj)[0])
    # a shank-fixed point 100 mm down the shank, flexed 90 degrees, lies 100 mm behind the knee axis
    assert np.allclose(g.shank_to_thigh([0.0, 0.0, -100.0], 90.0), kj + np.array([-100.0, 0.0, 0.0]), atol=1e-9)
    # a point in the front wedge of a flexed knee is measured on the KJC plane at its own radius
    r = 30.0
    w = g.polar(r, 45.0, 0.0)
    assert math.isclose(g.knee_sd(w, 90.0)[0], thigh.signed_distance(kj + np.array([[r, 0.0, 0.0]]))[0])
