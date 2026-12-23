"""Tests for dg-006's dynamics estimates (package/scripts/dynamics.py, ticket D3 and D12).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_dynamics.py -q -p no:cacheprovider
"""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import dynamics as D  # noqa: E402


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("dyn")
    D.main(["--out", str(d)])
    return d, json.loads((d / "dynamics.json").read_text(encoding="utf-8"))


def toy(kb=3000.0, kf=2000.0, ks=1000.0, b=40.0, f=25.0, s=22.0, comp=1e-9, tilt=0.0, N=0.0, c=0.0, n=3):
    sh = np.full(n, 1.0 / n)
    z = np.zeros(n)
    return {"name": "toy", "family": "T", "preload": {"back": 1000.0, "front": 1000.0, "side": 500.0}, "N": N, "kb": kb, "kf": kf, "ks": ks, "b": b, "f": f, "s": s,
            "s_fe": sh, "s_lb": sh, "comp": {"disc_pu": np.full(n, comp), "print_petg": z.copy(), "steel_hertz": z.copy()},
            "tilt_fe": np.full(n, tilt), "tilt_lb": np.full(n, tilt), "tilt_mat": "disc_pu", "c_fe": np.full(n, c), "c_lb": np.full(n, c), "friction_nm": None, "notes": []}


def test_transmissibility_closed_form():
    assert D.T_hyst(0.01, 100.0, 0.0) == pytest.approx(1.0, abs=1e-6)
    assert D.T_hyst(math.sqrt(2) * 10.0, 10.0, 0.0) == pytest.approx(1.0, abs=1e-12)
    assert D.T_hyst(10.0, 10.0, 0.2) == pytest.approx(math.sqrt(1 + 0.04) / 0.2)
    assert D.T_hyst(100.0, 10.0, 0.0) < 0.02
    assert D.dmf(0.0, 0.05) == 1.0
    assert D.dmf(1.0, 0.05) == pytest.approx(10.0)


def test_rotational_transmissibility_reduces_to_axial_form():
    K, I, eta = 5000.0, 2.0, 0.1
    fn = math.sqrt(K / I) / (2 * math.pi)
    for f in (1.0, fn, 2 * fn):
        assert D.T_rot(f, K, K, I, eta) == pytest.approx(D.T_hyst(f, fn, eta), rel=1e-12)


def test_pulse_rigid_and_soft_limits():
    assert D.pulse_ratio(10.0, 1e9, 1e9, 0.01, 0.05) == pytest.approx(1.0, abs=0.01)     # stiff: block follows the pelvis
    assert D.pulse_ratio(10.0, 1e2, 1e2, 0.01, 0.02) < 0.1                                # soft (f_n 0.5 Hz) against a 20 ms pulse


def test_frozen_share_stiffness_closed_form_and_energy_identity():
    md = toy()
    r = D.rot(md, "fe")
    # rigid joints (ka -> infinity): K = kb b^2 + kf f^2, no squash
    assert r["K_nm_per_rad"] == pytest.approx((3000 * 40 ** 2 + 2000 * 25 ** 2) / 1000, rel=1e-5)
    assert abs(r["identity_residual"]) < 1e-6
    md = toy(comp=1e-3, tilt=5e4, N=2000.0, c=-3.0)
    r = D.rot(md, "fe")
    ka = 1 / 3e-3
    g = (3000 * 40 - 2000 * 25) / (ka + 3000 + 2000 + 2000)
    K = 3000 * (40 - g) * 40 + 2000 * (25 + g) * 25 + 3 * (1 / 9) * (5e4 + 2000 * -3.0)
    assert r["K_nm_per_rad"] == pytest.approx(K / 1000, rel=1e-9)
    assert abs(r["identity_residual"]) < 1e-6 * K


def test_roll_uses_side_tendons_only():
    md = toy()
    r = D.rot(md, "lat")
    assert r["K_nm_per_rad"] == pytest.approx(2 * 1000 * 22 ** 2 / 1000, rel=1e-5)


def test_loss_factor_mix_bounds():
    eta = D.eta_table("low")
    U = {"cable": 3.0, "disc_pu": 1.0, "print_petg": 0.5, "geometric": -0.2}
    e, diss = D.mix(U, eta)
    assert min(eta[k] for k in ("cable", "disc_pu", "print_petg")) <= e <= max(eta[k] for k in ("cable", "disc_pu", "print_petg"))
    assert diss == pytest.approx(3.0 * eta["cable"] + 1.0 * eta["disc_pu"] + 0.5 * eta["print_petg"])
    assert D.ETA_PU["low"] == pytest.approx(-math.log(0.5) / math.pi)
    assert D.ETA_PU["high"] == pytest.approx(-math.log(0.3) / math.pi)


def test_inertia_from_model():
    i = D.inertia()
    assert abs(i["mass_kg"] - 29.3) <= 0.1
    assert 0.1 < i["com_above_lsj_m"] < 0.5
    assert i["I_pitch_kgm2"] > i["mass_kg"] * i["com_above_lsj_m"] ** 2 * 0.9          # parallel-axis term dominates
    assert i["I_yaw_kgm2"] < i["I_pitch_kgm2"]


def test_pendulum_frequency(out):
    _, o = out
    for f, r in o["families"].items():
        p = r["sized"]["eta_pu_low"]["pitch"]
        fn = math.sqrt((p["K_nm_per_rad"] - p["mgh_nm_per_rad"]) / p["I_kgm2"]) / (2 * math.pi)
        assert p["f_n_hz"] == pytest.approx(fn, rel=1e-3)
        assert p["mgh_nm_per_rad"] == pytest.approx(o["inertia"]["mass_kg"] * 9.81 * o["inertia"]["com_above_lsj_m"], rel=1e-3)


def test_matches_column_table(out):
    """The derived frozen-share stiffness reproduces column.json's frozen-share nod at the design preload (taut)."""
    _, o = out
    for f, r in o["families"].items():
        tc = r["sized"]["table_check"]
        if tc.get("available"):
            assert r["sized"]["eta_pu_low"]["pitch"]["K_nm_per_rad"] == pytest.approx(tc["K_from_table_nm_per_rad"], rel=0.02)


def test_axial_taut_stiffer_than_joints(out):
    _, o = out
    for r in o["families"].values():
        a = r["sized"]["eta_pu_low"]["axial"]
        assert a["taut"]["f_n_hz"] > a["joints_alone"]["f_n_hz"]
        assert len(a["taut"]["T_sweep_1hz"]) == 50


def test_noise_rows_are_qualitative(out):
    _, o = out
    assert all(r["tag"] == "qualitative" for r in o["noise"]["rows"])


def test_reproducible_bytes(out, tmp_path):
    d, _ = out
    D.main(["--out", str(tmp_path)])
    for nm in ("dynamics.json", "dynamics_tables.md"):
        assert (tmp_path / nm).read_bytes() == (d / nm).read_bytes()
