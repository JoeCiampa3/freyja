"""dg-004-ankle A4: checks of a4_lever.py's kinematics and of its written references. Run: python -m pytest experiments/dg-004-ankle/tests/test_a4_lever.py -q

The kinematic tests need the envelope cache only for the ankle centre (anklegeom.ajc); the json test reads out/a4_lever.json if it exists."""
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
import anklegeom as g  # noqa: E402

POSES = [(0.0, 0.0), (-30.0, 12.0), (20.0, -20.0)]


def test_pin_matches_anklegeom():
    pin = [-37.0, 6.0, -25.0]
    for pf, ie in POSES:
        A = L.pin_shank(pin, math.radians(pf), math.radians(ie))[0]
        assert np.allclose(A, g.foot_to_shank(pin, pf, ie)[0], atol=1e-9)


def test_sign_lengthening_dorsiflexes():
    """Model sign: pf > 0 is dorsiflexion. A pin behind the ankle goes down when the toes go up, so the actuator to a trunnion above LENGTHENS in
    dorsiflexion: pushing the heel pin down dorsiflexes and push-off (plantarflexion) is a pull. (The brief said the opposite; this is the model.)"""
    pin, P = [-40.0, 0.0, -30.0], [-25.0, -10.0, -100.0]
    l0 = L.length_grad(P, pin, 0.0, 0.0)[0]
    l_df = L.length_grad(P, pin, math.radians(5.0), 0.0)[0]
    l_pf = L.length_grad(P, pin, math.radians(-5.0), 0.0)[0]
    assert l_df > l0 > l_pf
    assert L.length_grad(P, pin, 0.0, 0.0)[1] > 0.0
    # the heel itself: z of the pin falls in dorsiflexion
    assert L.pin_shank(pin, math.radians(5.0), 0.0)[0][2] < L.pin_shank(pin, 0.0, 0.0)[0][2]


@pytest.mark.parametrize("pf,ie", POSES)
def test_jacobian_against_central_difference(pf, ie):
    pin, P, h = [-35.0, 8.0, -20.0], [-20.0, -12.0, -110.0], 1e-6
    q, e = math.radians(pf), math.radians(ie)
    _, dpf, die = L.length_grad(P, pin, q, e)
    fd_pf = (L.length_grad(P, pin, q + h, e)[0] - L.length_grad(P, pin, q - h, e)[0]) / (2 * h)
    fd_ie = (L.length_grad(P, pin, q, e + h)[0] - L.length_grad(P, pin, q, e - h)[0]) / (2 * h)
    assert dpf == pytest.approx(fd_pf, rel=1e-6, abs=1e-6)
    assert die == pytest.approx(fd_ie, rel=1e-6, abs=1e-6)
    J = L.jac_2dof([(P, pin, 4.0), (P, [pin[0], -pin[1], pin[2]], 2.0)])(np.array(q), np.array(e))
    assert J[0, 0] == pytest.approx(2 * math.pi / 4.0 * fd_pf, rel=1e-6)
    assert L.jac_1dof(P, pin, 4.0)(np.array([q]))[0] == pytest.approx(2 * math.pi / 4.0 * L.length_grad(P, pin, q, 0.0)[1], rel=1e-12)


def test_lever_equals_radius_for_vertical_line():
    r = 40.0
    ajc = g.ajc()
    pin = [-r, 0.0, 0.0]
    P = [ajc[0] - r, 0.0, ajc[2] + 5000.0]          # far above on the same vertical line
    dl = L.length_grad(P, pin, 0.0, 0.0)[1]
    assert abs(dl) == pytest.approx(r, rel=0.01)


def test_symmetric_pair_mirrors_ie_column():
    pin_p, pin_n = [-20.0, 10.0, -5.0], [-20.0, -10.0, -5.0]
    P_p, P_n = [-25.0, 15.0, -120.0], [-25.0, -15.0, -120.0]
    J = L.jac_2dof([(P_p, pin_p, 4.0), (P_n, pin_n, 4.0)])(np.array(0.0), np.array(0.0))
    assert J[0, 0] == pytest.approx(J[1, 0], rel=1e-9)
    assert J[0, 1] == pytest.approx(-J[1, 1], rel=1e-9)
    assert abs(J[0, 1]) > 1.0


def test_seg_seg_against_sampling():
    rng = np.random.default_rng(3)
    for _ in range(20):
        p1, q1, p2, q2 = (rng.normal(size=3) * 30 for _ in range(4))
        t = np.linspace(0, 1, 801)
        a = p1 + t[:, None] * (q1 - p1)
        b = p2 + t[:, None] * (q2 - p2)
        brute = np.linalg.norm(a[:, None] - b[None], axis=-1).min()
        assert L.seg_seg(p1, q1, p2, q2) == pytest.approx(brute, abs=0.2)
        assert L.seg_seg(p1, q1, p2, q2) <= brute + 1e-9


def test_euler_maps_axis():
    for u in ([0.1, -0.2, 0.97], [-0.3, 0.1, -0.9]):
        u = np.asarray(u) / np.linalg.norm(u)
        rx, ry = L.euler_for(u)
        v = g.euler_xyz(rx, ry) @ [0.0, 0.0, 1.0]
        assert abs(abs(float(v @ u)) - 1.0) < 1e-9


OUTF = PKG / "out" / "a4_lever.json"


@pytest.mark.skipif(not OUTF.exists(), reason="run a4_lever.py first")
def test_references_meet_claimed_thresholds():
    res = json.loads(OUTF.read_text(encoding="utf-8"))
    c = res["constants"]
    n = 0
    for eid, e in res["c1"]["motors"].items():
        for key, r in e.items():
            if not key.startswith("reference_"):
                continue
            n += 1
            B = r["B"]
            claim_full, claim_ie0 = r["admissible_full"], r["admissible_ie0"]
            if key.endswith("_full"):
                assert claim_full
            if key.endswith("_ie0"):
                assert claim_ie0
            fit = B["B3_motor_bare"] if r["fit_basis"] == "bare" else B["B3_motor_housed"]
            assert B["B1_pin_margin_minus_radius_mm"] >= 5.0 - 1e-6
            assert fit["margin_mm"] >= 5.0 - 1e-3 and fit["knee_clearance_mm"] >= -1e-3
            assert B["B4_tube_mm"] >= 5.0 - 1e-3 and B["B4_rod_end_room_mm"] >= -1e-3
            assert B["B5_dc_ratio"] >= c["b5_ratio"] - 1e-6
            assert B["B2_rod_axis"]["10"]["ie0"] >= 5.0 - 1e-3
            if claim_full:
                assert B["B2_rod_axis"]["10"]["full"] >= 5.0 - 1e-3
            if r["passes"]:
                b = "D" if key.startswith("reference_D") else "A"
                assert r[b]["at_bus_sag"]["worst_u"] <= 1.0 + 1e-6
    assert n > 0
