"""Tests for dg-006's twist mechanisms (package/scripts/twist.py).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_twist.py -q -p no:cacheprovider
"""
from __future__ import annotations

import filecmp
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import twist as tw  # noqa: E402


def test_series_springs_share_inversely_to_stiffness():
    k = np.array([1000.0, 2000.0, 4000.0])
    tws, T = tw.series_twist(k, [1.0, 1.0, 1.0], 0.7)
    assert np.allclose(tws * k, T, rtol=1e-9)                 # one torque through every level
    assert np.allclose(tws / tws.sum(), (1 / k) / (1 / k).sum(), rtol=1e-9)
    assert math.isclose(tws.sum(), 0.7, rel_tol=1e-9)


def test_series_springs_stop_then_redistribute():
    tws, T = tw.series_twist([1000.0, 1000.0], [0.1, 1.0], 0.6)
    assert math.isclose(tws[0], 0.1, rel_tol=1e-9) and math.isclose(tws[1], 0.5, rel_tol=1e-6)


def test_designed_gaps_give_proportional_shares():
    geo = tw.Geo()
    fam = {"preload": {"back": 1000.0, "front": 1500.0, "side": 600.0},
           "levers": {"back": [33.0] * 9, "front": [19.0] * 9, "side": [22.0] * 9}, "k_joint": [0.0] * 9}
    d = tw.design_gaps("B", fam, geo, tw.JUNCTION3, tw.C["vivo_twist_deg"])
    assert d["feasible_in_window"]
    tws, err, T = tw.share_error(d["k_nmm_per_rad"], d["theta"], 0.5)
    assert err < 1e-6


def test_cardan_combined_angle_known_pose():
    a, b = math.radians(4.0), math.radians(3.0)
    z = np.array([0.0, 0.0, 1.0])
    rot = tw.rodrigues(np.array([a, b, 0.0]))
    assert math.isclose(tw.cardan_angle_between(z, rot @ z), math.degrees(math.hypot(a, b)), rel_tol=1e-9)


def test_single_cardan_matches_closed_form():
    beta = math.radians(30.0)
    a = np.array([0.0, 0.0, 1.0])
    b = np.array([math.sin(beta), 0.0, math.cos(beta)])
    y0 = np.array([1.0, 0.0, 0.0])                            # input yoke in the plane of the bend
    phis = np.linspace(-1.2, 1.2, 25)
    outs = tw.chain_transmission([a, b], y0, phis)
    ref = np.cross(y0, b); ref /= np.linalg.norm(ref)        # output arm at phi = 0
    psi = np.array([tw.angle_in_plane(o, b, ref) for o in outs])
    # yoke in the bend plane: tan(psi) = tan(phi) / cos(beta)
    assert np.allclose(np.tan(psi), np.tan(phis) / math.cos(beta), atol=1e-9)


def test_two_cardans_in_phase_z_arrangement_is_constant_velocity():
    beta = math.radians(20.0)
    a = np.array([0.0, 0.0, 1.0])
    m = np.array([math.sin(beta), 0.0, math.cos(beta)])
    phis = np.linspace(-1.0, 1.0, 21)
    outs = tw.chain_transmission([a, m, a], np.array([1.0, 0.0, 0.0]), phis)
    psi = np.array([tw.angle_in_plane(o, a, np.array([1.0, 0.0, 0.0])) for o in outs])
    assert np.allclose(tw.wrap(psi - phis - (psi[10] - phis[10])), 0.0, atol=1e-9)


def test_helix_torque_per_newton_and_capstan():
    h = tw.helix(25.0, 265.0, 0.25)
    alpha = math.atan2(25.0 * math.pi / 2, 265.0)
    assert math.isclose(h["torque_per_n_nmm"], 25.0 * math.sin(alpha), rel_tol=1e-12)
    assert abs(h["torque_per_n_nmm"] - 3.7) < 0.05             # the lead's hand estimate
    assert math.isclose(h["loss_at_mu"], 1 - math.exp(-0.1 * math.sin(alpha) * math.pi / 2), rel_tol=1e-12)
    assert math.isclose(tw.helix(25.0, 265.0, 1.0)["loss_lead_rule"], 1 - math.exp(-0.1 * 2 * math.pi), rel_tol=1e-12)


def test_hpc_angle_factor():
    assert tw.hpc_factor(3.0) == 1.25 and tw.hpc_factor(10.0) == 1.0 and math.isclose(tw.hpc_factor(7.5), 1.125)


def test_pose_rotates_about_disc_centre():
    geo = tw.Geo()
    V = tw.pose(geo, {"L3/4": (0.1, 0.0, 0.0)})
    k = tw.MOVING.index("L3/4")
    c = geo.c["L3/4"]
    assert np.allclose(tw.apply(V, k, c), c, atol=1e-9)        # the vertebra above keeps the pivot
    assert np.allclose(tw.apply(V, k + 1, c), c, atol=1e-12)


def test_likeness_error_vector_includes_added_base_joint():
    geo = tw.Geo()
    vivo = tw.C["vivo_twist_deg"]
    total = sum(vivo.values())
    lk = tw.likeness(geo, {}, {}, base_joint_deg=total)
    # ten entries: nine levels at 0 against in vivo, plus the base joint against its in-vivo value 0
    assert len(lk["error_vector_deg"]) == 10 and lk["error_vector_deg"]["base joint"] == total
    ref = math.sqrt((sum(v * v for v in vivo.values()) + total * total) / 10)
    assert math.isclose(lk["rms_error_deg"], ref, rel_tol=1e-12)
    assert math.isclose(lk["max_error_deg"], total, rel_tol=1e-12)
    # the round-2 nine-level number is kept under its own key
    assert math.isclose(lk["rms_error_levels_only_deg"], math.sqrt(sum(v * v for v in vivo.values()) / 9), rel_tol=1e-12)
    assert math.isclose(lk["max_error_levels_only_deg"], max(vivo.values()), rel_tol=1e-12)
    assert "base joint" in lk["error_vector_convention"]


def test_likeness_without_base_joint_has_nine_entries():
    geo = tw.Geo()
    lk = tw.likeness(geo, {}, {"T9/10": 7.0})
    assert len(lk["error_vector_deg"]) == 9
    assert math.isclose(lk["rms_error_deg"], lk["rms_error_levels_only_deg"], rel_tol=1e-12)


def test_ranking_has_max_error_row_and_orders():
    rows = {r_["row"]: r_ for r_ in json.loads((SCRIPTS.parent / "data" / "twist.json").read_text())["ranking"]["rows"]}
    assert "m3 distribution max error, deg" in rows
    for r_ in rows.values():
        order = r_["order_best_first"]
        assert len(order) == 10 and [r_["values"][k] for k in order] == sorted(r_["values"][k] for k in order)


def test_reproducible_bytes(tmp_path):
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    for d in (a, b):
        subprocess.run([sys.executable, str(SCRIPTS / "twist.py"), "--out", str(d)], check=True, capture_output=True)
    for name in ("twist.json", "twist_tables.md"):
        assert filecmp.cmp(a / name, b / name, shallow=False)
    text = (a / "twist.json").read_text()
    assert "\r" not in text and json.loads(text)["schema"] == "dg-006-twist/1"
