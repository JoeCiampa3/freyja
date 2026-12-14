"""Tests for dg-006's column solver (package/scripts/column.py) and the walking reversal bound (package/scripts/reversal.py).

Run: .venv/bin/python -m pytest experiments/dg-006-spine-column-r2/tests/test_column.py -q -p no:cacheprovider
"""
from __future__ import annotations

import filecmp
import json
import math
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent / "package" / "scripts"
sys.path.insert(0, str(SCRIPTS))

import column as C  # noqa: E402
import reversal  # noqa: E402
import spinelib as sl  # noqa: E402

REPO = HERE.parents[2]


def one_level(b, f, kj, ka, Tb0, Tf0, Ts0, kb=3979.0, kf=3979.0, ks=1990.0):
    """A one-level column with no stops in reach, no second-order path term and a linear joint: the lumped model's exact case."""
    return C.Column(["back", "front", "left", "right"], [[b], [-f], [0.0], [0.0]], [-1.0, f / b, 0.0, 0.0], [kb, kf, ks, ks],
                    [Tb0, Tf0, Ts0, Ts0], [0.0], [0.0], [kj], [kj], [-1.0], [1.0], [1.0 / ka], [0.0])


@pytest.mark.parametrize("Tf0,Ts0,M", [(1000.0, 0.0, 50e3), (2000.0, 600.0, 142.7e3), (1000.0, 600.0, 142.7e3), (1500.0, 300.0, -80e3),
                                       (300.0, 0.0, 142.7e3), (2500.0, 900.0, -142.7e3)])
@pytest.mark.parametrize("kj", [0.0, 2e5])
def test_one_level_column_reproduces_the_lumped_closed_form(Tf0, Ts0, M, kj):
    b, f, ka = 37.0, 22.1, 420.0
    Tb0 = Tf0 * f / b
    col = one_level(b, f, kj, ka, Tb0, Tf0, Ts0)
    r = col.solve(np.array([M]), 0.0)
    th, Tb, Tf, Ts, N, _ = C.lumped(b, f, M, ka, 3979.0, 3979.0, 1990.0, 2, kj, Tb0, Tf0, Ts0)
    assert r["th"][0] == pytest.approx(th, rel=1e-9, abs=1e-12)
    assert r["T"][0] == pytest.approx(Tb, rel=1e-9, abs=1e-6)
    assert r["T"][1] == pytest.approx(Tf, rel=1e-9, abs=1e-6)
    assert r["T"][2] == pytest.approx(Ts, rel=1e-9, abs=1e-6)
    assert r["N"] == pytest.approx(N, rel=1e-9)
    assert r["residual"] < 1e-6


def test_p1_lumped_model_is_reproduced_without_joint_stiffness():
    """lumped() with kj = 0 is p1_explore.py's solve(): same numbers for one of P1's rows (disc, 2000 N front, no side preload)."""
    b, f = 37.0, 22.1
    th, Tb, Tf, Ts, N, slack = C.lumped(b, f, 100e3, 420.0, 3979.0, 3979.0, 1990.0, 2, 0.0, 2000 * f / b, 2000.0, 0.0)
    # closed form while both pairs are taut and the side tendons slack: g = (k b - k f) / (ka + 2k), K = b k (b - g) + f k (f + g)
    k = 3979.0
    g = (k * b - k * f) / (420.0 + 2 * k)
    K = b * k * (b - g) + f * k * (f + g)
    if slack is None:
        assert th == pytest.approx(100e3 / K, rel=1e-12)


def lvls_and_family(fam, layout="matched", variant=None):
    lvls = sl.levels(C.R2["first_moving_level"])
    mat, r1, _ = C.variants(lvls)
    lay = mat if layout == "matched" else r1
    return lvls, C.family(fam, lvls, lay, variant or {}), lay


def test_both_groups_taut_squeeze_change_equals_tension_changes():
    lvls, fd, lay = lvls_and_family("B")
    pre = C.preload_set(lvls, fd, 2000.0, 0.0)               # side tendons unloaded: they go slack as soon as the column squashes
    col = C.build(lvls, fd, "fe", pre, lay["pulley_rho"])
    an = C.Analysis(lvls, fd, lay["pulley_rho"])
    for scale in (0.3, 0.6):
        r = col.solve(scale * an.gov, 0.0)
        assert r["T"][0] > 0 and r["T"][1] > 0
        assert r["T"][2] == 0 and r["T"][3] == 0
        dT = (r["T"][0] - pre["back"]) + (r["T"][1] - pre["front"])
        assert r["N"] - col.N_ref == pytest.approx(dT, rel=1e-8, abs=1e-6)
        assert col.axial.N_of_D(r["D"]) == pytest.approx(r["T"].sum(), rel=1e-8)


def test_a_slack_tendon_carries_zero_and_the_levels_balance_without_it():
    lvls, fd, lay = lvls_and_family("D")
    pre = C.preload_set(lvls, fd, 500.0, 300.0)
    col = C.build(lvls, fd, "fe", pre, lay["pulley_rho"])
    an = C.Analysis(lvls, fd, lay["pulley_rho"])
    r = col.solve(an.gov, 0.0)
    assert r["T"][1] == 0.0                                    # the front pair is slack under the governing forward load
    assert col.stretch(r["th"], r["D"], 0.0)[1] < 0
    th = r["th"]
    c = np.where(th >= 0, col.c_pos, col.c_neg)
    kj = np.where(th >= 0, col.kj_pos, col.kj_neg)
    tendon = r["T"][0] * (col.lev[0] + c * th) + r["T"][2] * c * th + r["T"][3] * c * th     # no front term
    bal = an.gov - tendon - kj * th - r["stop"]
    assert np.max(np.abs(bal)) < 1e-6 * np.max(np.abs(an.gov))


@pytest.mark.parametrize("fam,layout", [("D", "matched"), ("B", "matched"), ("B", "r1"), ("K", "r1")])
def test_equilibrium_residuals_are_small_in_every_family(fam, layout):
    lvls, fd, lay = lvls_and_family(fam, layout)
    an = C.Analysis(lvls, fd, lay["pulley_rho"])
    pre = C.preload_set(lvls, fd, 2000.0, 600.0)
    for axis, loads in (("fe", [an.gov, -an.gov * 0.4, C.walk_profile(an.rev, an.walk_nod_mode, "fe", "max", lvls)]),
                        ("lat", [an.lat_gov, -C.walk_profile(an.rev, an.walk_nod_mode, "lat", "max", lvls)])):
        col = C.build(lvls, fd, axis, pre, lay["pulley_rho"])
        for M in loads:
            for x in (0.0, 5.0, -5.0):
                r = col.solve(M, x)
                assert r["residual"] < 1e-6
                th = r["th"]
                c = np.where(th >= 0, col.c_pos, col.c_neg)
                kj = np.where(th >= 0, col.kj_pos, col.kj_neg)
                bal = M - r["T"] @ (col.lev + c * th) - kj * th - r["stop"]
                scale = np.abs(M) + r["T"] @ (np.abs(col.lev) + np.abs(c * th)) + 1.0
                assert np.max(np.abs(bal) / scale) < 1e-6
                assert abs(col.axial.N_of_D(r["D"]) - r["T"].sum()) < 1e-6 * max(r["N"], 1.0)
                on = np.abs(r["stop"]) > 0
                assert np.all(np.isclose(th[on], col.hi[on]) | np.isclose(th[on], col.lo[on]))


def test_ratio_matched_fixed_pivot_layout_has_no_lever_mismatch_at_any_angles():
    lvls, fd, lay = lvls_and_family("B")
    rng = np.random.default_rng(7)
    flex = np.array([sl.rad(lv["flex_deg"]) for lv in lvls])
    ext = np.array([sl.rad(lv["ext_deg"]) for lv in lvls])
    zero = np.zeros(len(lvls))
    worst, worst_mouth = 0.0, 0.0
    for _ in range(200):
        th = rng.uniform(-ext, flex)
        pb, pf = C.paths(th, lay["back"], lay["front"], zero, zero)
        worst = max(worst, abs(pf + lay["pulley_rho"] * pb))
        pb2, pf2 = C.paths(th, lay["back"], lay["front"], np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"]))
        worst_mouth = max(worst_mouth, abs(pf2 + lay["pulley_rho"] * pb2))
    assert worst < 0.01
    assert worst_mouth > worst                     # the tube-mouth term (-gap th^2 / 8 on both pairs) is second order and not cancelled


def round1_lvls():
    old = sl.LEVELS
    sl.LEVELS = sl.LEVELS_R1
    try:
        return sl.levels("T9/10")
    finally:
        sl.LEVELS = old


def test_rolling_crown_mismatch_is_nonzero_and_matches_round_1():
    """Round 1 (candidates.json K2b.pulley, claim C21): a stepped pulley leaves -3.1 to +7.1 mm over even motion and -1.7 to +7.1 over the
    26 loaded holds (10.2 mm of take-up); a pulley profiled to the even-motion curve leaves -0.2 to +1.8 mm over the holds (2.0 mm).
    Compared: column.py's path functions on round 1's own levels file, round 1's levers (tapered behind the lamina, front = rim + 6), round
    1's crown rule with no insert shift and no tube-mouth term (round 1's lengths() had none), and round 1's 26 solved hold shapes read from
    its candidates.json (angles rounded to 0.01 deg there)."""
    r1c = sl.load_json(REPO / "experiments" / "dg-005-spine-column" / "package" / "data" / "candidates.json")["K2b"]
    lvls = round1_lvls()
    gov = next(p for lab, _, p in C.fe_cases(lvls) if lab.startswith("governing"))
    back = C.tapered_behind_lamina(lvls, gov)
    assert back == pytest.approx([x["back_lever_mm"] for x in r1c["levels"]], abs=0.05)
    front = [lv["rim_ap"] + C.R1L["front_boss_mm"] for lv in lvls]
    cr, _, _ = C.crowns(back, front, C.side_levers(lvls), lvls)
    c_pos = np.array([x["r_flex"] for x in cr])
    c_neg = np.array([x["r_ext"] for x in cr])
    curve = C.even_curve(lvls, back, front, c_pos, c_neg)
    holds = [C.paths(np.radians(row["angles_deg"]), back, front, c_pos, c_neg) for row in r1c["shape_rows"]]
    assert len(holds) == 26
    full = curve[-1]
    rho = -full[1] / full[0]
    assert 1 / rho == pytest.approx(r1c["pulley"]["back_over_front_radius"], abs=0.01)
    stepped = [pf + rho * pb for pb, pf in curve + holds]
    # round 1 states the stepped mismatch in back-tendon length (10.2 mm) and in front-tendon length (4.5 mm); column.py uses front length
    assert max(stepped) - min(stepped) == pytest.approx(r1c["pulley"]["front_slack_with_a_stepped_pulley_mm"], abs=0.15)
    assert (max(stepped) - min(stepped)) / rho == pytest.approx(r1c["pulley"]["take_up_travel_needed_with_a_stepped_pulley_mm"], abs=0.3)
    prof = C.profiled_mismatch(curve, holds)
    assert min(prof) == pytest.approx(r1c["pulley"]["profiled_pulley_mismatch_loaded_cases_mm"][0], abs=0.1)
    assert max(prof) == pytest.approx(r1c["pulley"]["profiled_pulley_mismatch_loaded_cases_mm"][1], abs=0.1)
    assert max(prof) - min(prof) > 1.0                       # non-zero: rolling leaves a mismatch no stepped or profiled pulley removes
    assert C.least_monotone_mismatch(curve + holds) > 0.1


def test_least_monotone_mismatch_bound():
    assert C.least_monotone_mismatch([(0, 3.0), (1, 2.0), (2, 1.0)]) == 0.0
    assert C.least_monotone_mismatch([(0, 1.0), (1, 2.0)]) == pytest.approx(1.0)


def test_reversal_values_equal_the_gait_file():
    gait = sl.load_json(sl.INPUTS / "spine_gait.json")["table"]["1.4"]
    rev = reversal.compute()
    for mode in ("counter_rotate", "first_harmonic median", "hold_pitch"):
        m = rev["modes"][mode]
        for j in ("lsj_fe", "lsj_lat", "lsj_ax", "tj_fe", "tj_lat", "tj_ax"):
            for b in ("median", "p95", "max"):
                assert m["peak_torque_nm"][j][b] == gait[mode][j]["peak_torque_nm"][b]
        for axis, (jl, jt) in (("fe", ("lsj_fe", "tj_fe")), ("lat", ("lsj_lat", "tj_lat"))):
            for b in ("p95", "max"):
                ent = m["reversal"][axis][b]
                assert ent["lsj_range_nm"] == [-gait[mode][jl]["peak_torque_nm"][b], gait[mode][jl]["peak_torque_nm"][b]]
                assert ent["tj_range_nm"] == [-gait[mode][jt]["peak_torque_nm"][b], gait[mode][jt]["peak_torque_nm"][b]]
        assert m["peak_angle_deg"]["side_bend_lsj"] == gait[mode]["lsj_lat"]["peak_angle_deg"]
    written = sl.load_json(sl.DATA / "reversal.json")
    assert written == reversal.rnd(json.loads(json.dumps(rev)))


def test_inputs_are_byte_copies_of_the_committed_files():
    for name, src in (("spine_articulation.json", "sim/benchmarks/spine_articulation.json"), ("spine_gait.json", "sim/benchmarks/spine_gait.json"),
                      ("0049-spine-load-basis.md", "decisions/0049-spine-load-basis.md")):
        assert filecmp.cmp(sl.INPUTS / name, REPO / src, shallow=False)


def test_column_outputs_are_reproducible(tmp_path):
    outs = []
    for k in (1, 2):
        d = tmp_path / f"run{k}"
        subprocess.run([sys.executable, str(SCRIPTS / "column.py"), "--quick", "--out", str(d)], check=True, capture_output=True, cwd=str(SCRIPTS))
        outs.append(d)
    for name in ("column.json", "column_tables.md"):
        assert (outs[0] / name).read_bytes() == (outs[1] / name).read_bytes()
