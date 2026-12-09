"""Tests of the dg-003-trunk package. Run from the repo root:

    python -m pytest experiments/dg-003-trunk/tests -q

The placement tests need the envelope caches (`fy envelope cache pull`); they skip without them. The modes tests need only the committed model.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy.spatial.transform import Rotation

PKG = Path(__file__).resolve().parents[1] / "package"
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PKG))

import modes  # noqa: E402
import trunkfit  # noqa: E402

HAVE_CACHE = all((REPO / "data" / "envelope" / "cache" / f"{n}.npz").exists() for n in trunkfit.BODIES)
needs_cache = pytest.mark.skipif(not HAVE_CACHE, reason="envelope caches not present (fy envelope cache pull)")


@pytest.fixture(scope="module")
def T():
    return trunkfit.Trunk()


# ---- the placement harness
@needs_cache
def test_inner_volumes_match_the_committed_reservation_result(T):
    ref = json.loads((REPO / "data" / "envelope" / "reservations_result.json").read_text(encoding="utf-8"))["bodies"]
    masses, _ = trunkfit.model_masses()
    d = T.densities([], masses)
    for n in trunkfit.BODIES:
        assert d[n]["inner_volume_l"] == pytest.approx(ref[n]["without_modules"]["inner_volume_l"], rel=1e-9)


@needs_cache
def test_column_without_modules_matches_the_committed_corridor(T):
    cor = json.loads((REPO / "data" / "envelope" / "corridor_result.json").read_text(encoding="utf-8"))
    col = T.column([])
    assert col["best_d_mm"] == cor["best_d_mm"]
    assert col["best_min_diameter_mm"] == pytest.approx(cor["best_min_diameter_mm"], abs=1e-9)


@needs_cache
def test_committed_placements_reproduce_the_search_margins(T):
    """The oracle's least skin distance of a committed placement lies between the search's margin and that margin plus its 0.5 mm step and one voxel."""
    ref = json.loads((REPO / "data" / "envelope" / "reservations_result.json").read_text(encoding="utf-8"))["bodies"]
    for n in ("pelvis", "thorax"):
        mods = trunkfit.registry_modules(T, REPO / ref[n]["registry"])
        s = T.score(mods, None, heavy=False)
        want = ref[n]["search"]["max_skin_margin_mm"]
        assert want - 0.01 <= s["s1_skin_margin_mm"] <= want + 0.5 + T.U.h


@needs_cache
def test_pose_lays_the_cylinder_axis_along_the_axis(T):
    for name, ax in trunkfit.SYM_AXES.items():
        a = trunkfit.unit(ax)
        c = np.array([3.0, -7.0, -200.0])
        P = T.surface(c, a) - c
        along = P @ a
        assert along.max() == pytest.approx(T.L / 2, abs=1e-6), name
        radial = np.linalg.norm(P - np.outer(along, a), axis=1)
        assert radial.max() == pytest.approx(T.R, abs=1e-6), name


@needs_cache
def test_pair_gap_of_parallel_and_stacked_modules(T):
    z = np.array([0.0, 0.0, 1.0])
    c = np.array([0.0, 0.0, -200.0])
    assert T.pair_gap((c, z), (c + [100.0, 0, 0], z)) == pytest.approx(100.0 - 2 * T.R, abs=0.05)
    assert T.pair_gap((c, z), (c + [0, 0, 100.0], z)) == pytest.approx(100.0 - T.L, abs=1e-6)
    assert T.pair_gap((c, z), (c + [10.0, 0, 0], z)) < 0


@needs_cache
def test_channel_gap_is_negative_inside_the_channel_and_symmetric(T):
    z = np.array([0.0, 0.0, 1.0])
    assert T.channel_gap(T.sjc, z) < 0
    m = np.array([1.0, -1.0, 1.0])
    assert T.channel_gap(T.sjc * m, z) < 0
    far = np.array([0.0, 0.0, -300.0])
    assert T.channel_gap(far, z) > 100


@needs_cache
def test_stack_construction_reproduces_the_committed_sculpt_stance(T):
    st = T.stack_for(T.hjc_x)
    for k in ("ljc", "tjc", "cjc"):
        assert np.allclose(st[k], T.stack[k], atol=0.01), k
    moved = T.stack_for(43.47)
    assert moved["ljc"][0] - T.stack["ljc"][0] == pytest.approx((T.hjc_x - 43.47) * np.cos(np.radians(12.0)), abs=0.01)


@needs_cache
def test_committed_thorax_placement_fails_the_channel_gate_and_the_pelvis_one_passes(T):
    """Claim C2."""
    th = T.score(trunkfit.registry_modules(T, REPO / "data" / "envelope" / "reserved" / "thorax.yaml"), None, heavy=False)
    pe = T.score(trunkfit.registry_modules(T, REPO / "data" / "envelope" / "reserved" / "pelvis.yaml"), None, heavy=False)
    assert th["gate1_skin"] and th["gate2_pairs"] and not th["gate3_channel"]
    assert th["channel_gap_min_mm"] < 1.0
    assert pe["feasible"]


def test_candidates_file_is_consistent():
    p = PKG / "data" / "candidates.json"
    if not p.exists():
        pytest.skip("candidates.json not built")
    doc = json.loads(p.read_text(encoding="utf-8"))
    for c in doc["candidates"]:
        g = c["gates_exact"]
        assert g["g0_ticket"] == c["feasible"]
        assert not (g["g1_cap_member"] and not g["g0_ticket"])
        assert not (g["g3_full_tube"] and not g["g2_lumbar_tube"])
        if c["polish_evaluations"]:
            assert g[c["gate_searched"]], c["name"]            # a polished proposal holds the gates it was searched under


# ---- the trunk modes
def test_periodic_derivatives_of_a_sine():
    n, T_ = 100, 1.3
    t = np.arange(n) / n * T_
    w = 2 * np.pi / T_
    d1, d2 = modes.periodic_derivatives(np.sin(w * t)[:, None], T_)
    assert np.abs(d1[:, 0] - w * np.cos(w * t)).max() < 1e-3 * w
    assert np.abs(d2[:, 0] + w * w * np.sin(w * t)).max() < 2e-2 * w * w


def test_hinge_angles_cancel_a_pure_pelvis_oscillation():
    """A pelvis that only pitches, rolls or yaws about its mean is cancelled by the matching hinge with the opposite sign (small angles, first order)."""
    n = 100
    ph = 2 * np.pi * np.arange(n) / n
    amp = np.radians(3.0)
    for seq, col in (("Y", 0), ("X", 1), ("Z", 2)):
        q = Rotation.from_euler(seq, (amp * np.sin(ph))[:, None]).as_quat()[:, [3, 0, 1, 2]]
        ang = modes.hinge_angles(q, [0.0, 0.0, 0.0])
        assert np.abs(ang[:, col] + amp * np.sin(ph)).max() < 1e-6
        others = [c for c in range(3) if c != col]
        assert np.abs(ang[:, others]).max() < 1e-9


def test_rows_0009_arithmetic():
    t = np.array([[10.0, -20.0], [5.0, 30.0]])
    w = np.array([[1.0, -2.0], [0.5, 1.0]])
    r = modes.rows_0009(t, w, modes.AKH70_48)
    p95 = np.percentile([20.0, 30.0], 95)
    assert r["peak_p95_nm"] == pytest.approx(p95)
    assert r["u_recurring_peak"] == pytest.approx(1.5 * p95 / 74.0)
    assert r["u_tail"] == pytest.approx(30.0 / 222.0)
    assert r["u_thermal"] == pytest.approx(1.25 * np.sqrt((t ** 2).mean()) / 74.0)
    assert r["ticket_peak"] == pytest.approx(1.5 * p95 / 222.0)


def test_rigid_mode_reproduces_the_exported_torques_on_a_sample_of_strides():
    """Claim C6's check, on every 40th stride: this package's inverse dynamics against the pipeline's torques in the export."""
    root, q0, meta = modes.load_root()
    M = modes.Model()
    for s in range(0, len(root), 40):
        tau, _, _ = modes.stride_series(M, root[s], q0[s], meta["strides"][s]["duration_s"], None)
        assert np.abs(tau - root[s, :, 19:24]).max() < 1e-3


def test_modes_file_checks_and_ordering():
    p = PKG / "data" / "modes.json"
    if not p.exists():
        pytest.skip("modes.json not built")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert max(d["checks"]["rigid_vs_export_max_abs_nm"].values()) < 1e-3
    if "hip_cr_vs_hip_export_max_abs_nm" in d["checks"]:
        assert max(d["checks"]["hip_cr_vs_hip_export_max_abs_nm"].values()) < 0.01
    for sp in ("1.4", "1.6"):
        rigid, level = d["modes"]["rigid"][sp], d["modes"]["level"][sp]
        for h in modes.HINGES:
            assert level[h]["peak_p95_nm"] < rigid[h]["peak_p95_nm"]


def test_standing_inverse_dynamics_matches_stand_static():
    """The ticket's A2 kill criterion: this package's standing lumbosacral flexion torque within 2 % of the digest's stand_static row (16.15 N m)."""
    _, _, meta = modes.load_root()
    st = modes.static_rows(modes.Model(), meta)
    assert st["stand_static_run"].endswith("stand_static")
    assert st["stand_static_digest_nm"]["lsj_fe"] == pytest.approx(16.15, abs=0.5)
    assert st["standing_lsj_fe_relative_difference"] < 0.02
    assert st["rom_sweep_envelope_nm"]["lsj_fe"]["peak_nm"] > st["stand_static_digest_nm"]["lsj_fe"]


def test_modes_file_matches_the_committed_extract_and_orders_the_tracking_gains():
    p = PKG / "data" / "modes.json"
    if not p.exists():
        pytest.skip("modes.json not built")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["checks"]["extract"]["largest_abs_difference_nm"] < 0.01
    assert len(d["checks"]["extract"]["rows"]) >= 12
    for sp in ("1.4", "1.6"):
        for h in modes.HINGES:
            row = [d["modes"][m][sp][h]["peak_p95_nm"] for m in ("level", "level_g80", "level_g50", "rigid")]
            assert row == sorted(row), (sp, h, row)
    assert d["hjc_x_shift"]["largest_p95_change_nm"] < 2.0
    # the pipeline's human-like reference, rebuilt with the pipeline's own functions, against the extract's lumbosacral rows
    assert len(d["checks"]["extract"]["first_harmonic_rows"]) == 6
    assert d["checks"]["extract"]["first_harmonic_largest_abs_difference_nm"] < 0.01
    for sp in ("1.4", "1.6"):
        assert d["modes"]["fh_level"][sp]["lsj_fe"]["peak_p95_nm"] < 0.6 * d["modes"]["first_harmonic"][sp]["lsj_fe"]["peak_p95_nm"]


def test_fine_channel_gap_agrees_with_the_sampled_one():
    p = PKG / "data" / "fine_check.json"
    if not p.exists():
        pytest.skip("fine_check.json not built")
    d = json.loads(p.read_text(encoding="utf-8"))
    assert d["largest_abs_difference_mm"] < 0.05
    assert d["gate3_verdicts_changed"] == []


def test_isb_parameter_rows_are_the_z_up_rows_turned_about_x():
    """The hand-over's second parameter file: (x, y, z) of the z-up workbench is (x, z, -y) on ISB axes, with heights named *_y from cjc_y / hjc_y."""
    import csv
    hd = PKG / "data" / "handover"
    if not (hd / "fusion_parameters_isb.csv").exists():
        pytest.skip("hand-over not built")
    zup = {r["Name"]: r for r in csv.DictReader(open(hd / "fusion_parameters.csv", encoding="utf-8"))}
    isb = {r["Name"]: r for r in csv.DictReader(open(hd / "fusion_parameters_isb.csv", encoding="utf-8"))}
    assert len(zup) == len(isb) == 54
    for n, r in zup.items():
        if n.endswith("_x") or not n[-2:] in ("_y", "_z"):
            assert isb[n]["Value"] == r["Value"] and isb[n]["Expression"] == r["Expression"]
        elif n.endswith("_z"):                                   # a height
            m = isb[n[:-2] + "_y"]
            assert float(m["Value"]) == float(r["Value"])
            assert "cjc_y" in m["Expression"] or "hjc_y" in m["Expression"]
            assert "_z" not in m["Expression"]
        else:                                                    # a lateral position
            assert float(isb[n[:-2] + "_z"]["Value"]) == -float(r["Value"])

