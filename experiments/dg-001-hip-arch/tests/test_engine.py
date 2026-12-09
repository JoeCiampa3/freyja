"""dg-001-hip-arch: the map and the adr-0009 rows (adr-0035 D8's admission tests for the constant-Jacobian element, and the rows' arithmetic)."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

PKG = Path(__file__).resolve().parents[1] / "package"
REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(PKG))
from hiparch import catalog, demand, rows  # noqa: E402


def ideal(t_cont=10.0, t_pk=30.0, w_r=8.0, w_nl=10.0, inertia=0.0, friction=0.0):
    return catalog.Unit(id="ideal", t_cont=t_cont, t_pk=t_pk, w_rated=w_r, w_noload=w_nl, inertia=inertia, friction=friction, km=1.0, mass=1.0,
                        diameter=1.0, length=1.0, ratio=1.0, voltage=48.0, geared=True, driver=True)


def random_case(seed=0, trials=7, frames=100):
    rng = np.random.default_rng(seed)
    T = rng.uniform(0.9, 1.2, trials)
    ph = np.arange(frames) / frames
    q = np.stack([sum(rng.normal() / k * np.sin(2 * np.pi * k * ph + rng.uniform(0, 6)) for k in (1, 2, 3)) for _ in range(trials * 3)]).reshape(trials, 3, frames).transpose(0, 2, 1)
    qd = demand.spectral_derivative(q, T)
    tau = rng.normal(size=(trials, frames, 3)) * 40
    return demand.Case("random", q=q, qd=qd, qdd=demand.spectral_derivative(qd, T), tau=tau, dt=T / frames)


def test_spectral_derivative_of_a_sine_is_its_cosine():
    T = np.array([1.1, 0.8])
    ph = np.arange(100) / 100
    x = np.stack([np.sin(2 * np.pi * 2 * ph), np.sin(2 * np.pi * 3 * ph + 0.3)])[:, :, None]
    want = np.stack([2 * np.pi * 2 / T[0] * np.cos(2 * np.pi * 2 * ph), 2 * np.pi * 3 / T[1] * np.cos(2 * np.pi * 3 * ph + 0.3)])[:, :, None]
    assert np.abs(demand.spectral_derivative(x, T) - want).max() < 1e-9


def test_power_balance_closes_for_any_invertible_jacobian_and_fails_on_its_transpose():
    """adr-0035 D8(a) and (d): sum tau_in w_in = sum tau_out w_out to 1e-9 relative at eta = 1; the transposed Jacobian breaks it."""
    c = random_case()
    rng = np.random.default_rng(3)
    J = rng.normal(size=(3, 3)) + 2 * np.eye(3)
    lay = rows.Layout("j", J, [ideal()] * 3, [1.0] * 3, ["a", "b", "c"])
    tau, w = rows.port_trials(c, lay)
    p_in, p_out = (c.tau * c.qd).sum(axis=2), (tau * w).sum(axis=2)
    assert np.abs(p_in - p_out).max() <= 1e-9 * np.abs(p_in).max()
    bad_tau = c.tau @ np.linalg.inv(J.T)   # the mutation: J^-1 in place of J^-T
    assert np.abs(p_in - (bad_tau * w).sum(axis=2)).max() > 1e-3 * np.abs(p_in).max()


def test_round_trip_through_the_jacobian():
    """adr-0035 D8(b): hinge rates and torques come back through the inverse map to 1e-12."""
    c = random_case(1)
    J = np.array([[1.0, 1.0, 0.0], [1.0, -1.0, 0.0], [0.0, 0.0, 2.0]])
    lay = rows.Layout("d", J, [ideal()] * 3, [1.0] * 3, ["m1", "m2", "y"])
    tau, w = rows.port_trials(c, lay)
    assert np.abs(w @ np.linalg.inv(J).T - c.qd).max() < 1e-12
    assert np.abs(tau @ J - c.tau).max() < 1e-10


def test_differential_shares_are_the_closed_form():
    """adr-0035 D8(c): a 1:1 differential on flexion and adduction: tau_1 = (fe + aa) / 2, tau_2 = (fe - aa) / 2, rates the sum and difference."""
    c = random_case(2)
    J = np.array([[1.0, 1.0, 0.0], [1.0, -1.0, 0.0], [0.0, 0.0, 1.0]])
    tau, w = rows.port_trials(c, rows.Layout("d", J, [ideal()] * 3, [1.0] * 3, ["m1", "m2", "y"]))
    assert np.abs(tau[:, :, 0] - (c.tau[:, :, 0] + c.tau[:, :, 1]) / 2).max() < 1e-12
    assert np.abs(tau[:, :, 1] - (c.tau[:, :, 0] - c.tau[:, :, 1]) / 2).max() < 1e-12
    assert np.abs(w[:, :, 0] - (c.qd[:, :, 0] + c.qd[:, :, 1])).max() < 1e-12


def test_efficiency_follows_the_direction_of_power_flow():
    """adr-0009 D2(c): demand divided by eta where the actuator drives, multiplied where it is driven."""
    c = random_case(4)
    eta = 0.9
    ideal_tau, w = rows.port_trials(c, rows.Layout("i", np.eye(3), [ideal()] * 3, [1.0] * 3, list("abc")))
    tau, _ = rows.port_trials(c, rows.Layout("e", np.eye(3), [ideal()] * 3, [eta] * 3, list("abc")))
    drive = ideal_tau * w > 0
    assert np.allclose(tau[drive], ideal_tau[drive] / eta) and np.allclose(tau[~drive], ideal_tau[~drive] * eta)
    assert drive.any() and (~drive).any()


def test_candidate_inertia_and_friction_are_added_at_the_port():
    """adr-0009 D3: the unit's own inertia torque (output inertia x output acceleration) and its friction (opposing motion) join every sample."""
    c = random_case(5)
    base, w = rows.port_trials(c, rows.Layout("i", 2 * np.eye(3), [ideal()] * 3, [1.0] * 3, list("abc")))
    tau, _ = rows.port_trials(c, rows.Layout("i", 2 * np.eye(3), [ideal(inertia=0.05, friction=1.5)] * 3, [1.0] * 3, list("abc")))
    assert np.allclose(tau - base, 0.05 * 2 * c.qdd + 1.5 * np.sign(w))


def test_rows_on_a_constant_trial():
    u = ideal(t_cont=10, t_pk=30, w_r=8, w_nl=10)
    tau = np.full((4, 100), 6.0)
    w = np.full((4, 100), 4.0)
    r = rows.unit_rows(u, tau, w, np.full(4, 0.01))
    assert r["u_recurring_peak"] == pytest.approx(1.5 * 6 / 10)
    assert r["u_thermal"] == pytest.approx(1.25 * 6 / 10)
    assert r["u_tail_peak"] == pytest.approx(6 / 30)
    assert r["u_envelope"] == pytest.approx(0.9)       # at 4 rad/s the boundary allows 30 N m, so T_rep = 10 caps: 1.5 * 6 / 10
    assert r["cubic_mean_nm"] == pytest.approx(6.0) and r["dissipation_w"] == pytest.approx(36.0)


def test_the_boundary_passes_through_the_rated_and_no_load_points():
    u = ideal(t_cont=10, t_pk=30, w_r=8, w_nl=10)
    assert u.t_boundary(8.0) == pytest.approx(10.0) and u.t_boundary(10.0) == pytest.approx(0.0) and u.w_max(10.0) == pytest.approx(8.0)
    # a sample on the rated point with the factor already in it sits exactly on the envelope row
    r = rows.unit_rows(u, np.full((1, 10), 10 / 1.5), np.full((1, 10), 8.0), np.ones(1))
    assert r["u_envelope"] == pytest.approx(1.0)
    # between rated and no-load speed the boundary, not T_rep, limits: at 9 rad/s 5 N m are allowed
    r = rows.unit_rows(u, np.full((1, 10), 2.0), np.full((1, 10), 9.0), np.ones(1))
    assert r["u_envelope"] == pytest.approx(1.5 * 2 / 5)
    # faster than no-load: no capability, counted as a speed exceedance
    r = rows.unit_rows(u, np.full((1, 10), 2.0), np.full((1, 10), 10.5), np.ones(1))
    assert r["u_envelope"] >= rows.BIG and r["speed_exceedance_fraction"] == 1.0 and r["u_speed"] == pytest.approx(1.05)
    # braking: the torque cap holds up to the no-load speed
    r = rows.unit_rows(u, np.full((1, 10), -6.0), np.full((1, 10), 9.5), np.ones(1))
    assert r["u_envelope"] == pytest.approx(0.9)


def test_external_ratio_trades_torque_for_speed():
    u = ideal().geared_by(3.0)
    assert (u.t_cont, u.t_pk, u.w_noload, u.w_rated) == pytest.approx((30.0, 90.0, 10 / 3, 8 / 3))
    g = catalog.gang(ideal(inertia=0.1), 2)
    assert (g.t_cont, g.t_pk, g.w_noload, g.inertia, g.km) == pytest.approx((20.0, 60.0, 10.0, 0.2, math.sqrt(2)))


def test_catalog_reads_the_akh70_entries():
    a48, a16 = catalog.load("cubemars-akh70-48-v1-kv41"), catalog.load("cubemars-akh70-16-v1-kv41")
    assert (a48.t_cont, a48.t_pk, a48.ratio, a48.mass) == (74.0, 222.0, 48.0, 1.396)
    assert a48.w_noload == pytest.approx(35 * 2 * math.pi / 60) and a48.w_rated == pytest.approx(28 * 2 * math.pi / 60)
    assert (a16.t_cont, a16.t_pk) == (26.0, 78.0) and a16.w_noload == pytest.approx(105 * 2 * math.pi / 60)
    assert a48.inertia == pytest.approx(1170e-7 * 48 ** 2) and a48.friction == 2.22 and a48.t_rep == a48.t_cont and a48.t_mom == 222.0


DATA = PKG / "data" / "trials_walk_treadmill.npy"


@pytest.mark.skipif(not DATA.exists(), reason="the exported trials are not in this checkout")
def test_export_reproduces_the_tracked_gait_record():
    """The export's per-stride peak torques give the statistics the tracked gait extract holds (sim/benchmarks/gait_extract.json, same model)."""
    arr, meta = demand.load_export()
    ext = json.loads((REPO / "sim" / "benchmarks" / "gait_extract.json").read_text(encoding="utf-8"))
    assert meta["model_sha256"] == ext["model_sha256"]
    ch = meta["channels"]
    n = 0
    for sp in ("0.5", "1.4", "1.6"):
        sel = np.array([s["speed"] == sp for s in meta["strides"]])
        for j in ("hip_fe_right", "hip_fe_left", "hip_aa_right", "hip_aa_left", "hip_ier_right", "hip_ier_left"):
            want = ext["results"][sp]["rigid"]["joints"][j]["A_filtered"]["peak_torque_nm"]["all"]
            pk = np.abs(arr[sel][:, :, ch.index(f"{j}.tau_nm")]).max(axis=1)
            assert np.percentile(pk, 95) == pytest.approx(want["p95"], rel=2e-5, abs=2e-4), (sp, j)
            assert pk.max() == pytest.approx(want["max"], rel=2e-5, abs=2e-4), (sp, j)
            n += 1
    assert n == 18


@pytest.mark.skipif(not DATA.exists(), reason="the exported trials are not in this checkout")
def test_identity_layout_gives_the_hinge_statistics_and_both_limbs_share_signs():
    arr, meta = demand.load_export()
    cases = demand.walking_cases(arr, meta)
    c = cases["1.4"]
    assert c.trials == 2 * 469 and c.tau.shape == (938, 100, 3)
    side = np.array(c.info["side"])
    for k in range(3):   # the two limbs' mean torques agree in sign and within 1.5 N m: no mirror flip is hiding in the export
        r, l = c.tau[side == "right"][:, :, k].mean(), c.tau[side == "left"][:, :, k].mean()
        assert r * l > 0 and abs(r - l) < 1.5
    zero = catalog.Unit(id="z", t_cont=1, t_pk=1, w_rated=50, w_noload=100, inertia=0, friction=0, km=1, mass=0, diameter=0, length=0, ratio=1, voltage=48, geared=True, driver=True)
    res = rows.evaluate(rows.Layout("id", np.eye(3), [zero] * 3, [1.0] * 3, ["fe", "aa", "ier"]), [c])
    pk = np.abs(c.tau).max(axis=1)
    for k, p in enumerate(("fe", "aa", "ier")):
        assert res["ports"][p]["cases"]["walk_1.4"]["peak_p95_nm"] == pytest.approx(np.percentile(pk[:, k], 95))


# ---- the turned chain (hiparch/chain.py) ----------------------------------------------------------------------------------------------------

def test_chain_model_rotation_is_mujocos():
    """R(q) built from the three hinge axes against the model's own kinematics over the 590 sampled poses."""
    fit = pytest.importorskip("hiparch.fit")
    from hiparch import chain
    _, ang, R = fit.hip_rotations()
    assert np.abs(chain.model_rotation(np.radians(ang)) - R).max() < 1e-9


def test_chain_at_zero_turn_is_the_model_and_keeps_power():
    from hiparch import chain
    rng = np.random.default_rng(3)
    q = np.radians(rng.uniform([-30, -40, -44], [133, 25, 44], size=(50, 3)))
    p, M = chain.solve(q, 0.0)
    assert np.abs(p - q).max() < 1e-9 and np.abs(M - np.eye(3)).max() < 1e-9
    for phi in (25.0, -25.0, 45.0):
        p, M = chain.solve(q, phi)
        b1, b2, b3 = chain.axes(phi)
        R = chain.rot(b1, p[:, 0]) @ chain.rot(b2, p[:, 1]) @ chain.rot(b3, p[:, 2])
        assert np.abs(R - chain.model_rotation(q)).max() < 1e-9                 # the mechanism's angles reach the model's orientation
        qd, tau = rng.normal(size=(50, 3)), rng.normal(size=(50, 3))
        pd = np.einsum("nij,nj->ni", M, qd)
        tp = np.einsum("nji,nj->ni", np.linalg.inv(M), tau)
        assert np.abs((pd * tp).sum(axis=1) - (qd * tau).sum(axis=1)).max() < 1e-9   # adr-0035 D8a: power in equals power out
        h = 1e-6                                                               # the rate map is the derivative of the angle map
        num = np.stack([(chain.solve(q + h * np.eye(3)[k], phi)[0] - chain.solve(q - h * np.eye(3)[k], phi)[0]) / (2 * h) for k in range(3)], axis=-1)
        assert np.abs(num - M).max() < 1e-6


def test_chain_at_the_zero_pose_is_the_constant_rotation():
    from hiparch import chain, layouts
    from hiparch.catalog import load
    p, M = chain.solve(np.zeros((1, 3)), 30.0)
    u = load("cubemars-ake90-8-kv35", 48)
    J = layouts.rotated([u, u, u], psi_deg=30.0, eta=[1, 1, 1]).J
    assert np.abs(M[0] - J).max() < 1e-12


# ---- the vendor chart boundary (hiparch/curves.py) ------------------------------------------------------------------------------------------

def test_chart_reads_the_printed_rated_point():
    """The AK10-9 V3's chart at its rated torque gives the entry's rated speed (18 N m, 235 rpm): the calibration typed from the axis labels is right."""
    from hiparch import curves, catalog
    T, S = curves.read("cubemars-ak10-9-v3-kv60")
    u = catalog.load("cubemars-ak10-9-v3-kv60", 48)
    assert np.interp(u.t_cont, T, S) == pytest.approx(u.w_rated, rel=0.01)
    for uid in curves.CALIB:
        T, S = curves.read(uid)
        assert np.all(np.diff(T) > 0) and np.all(np.diff(S) <= 1e-12) and T[0] == 0.0
    T, S = curves.read("cubemars-ake90-8-kv35")                      # read by eye off the chart: 97 rpm at 108 N m, 54 rpm at 170 N m, 172 rpm at zero
    assert np.interp(108.0, T, S) / curves.RPM == pytest.approx(97.0, abs=2.0)
    assert np.interp(170.0, T, S) / curves.RPM == pytest.approx(54.0, abs=2.0)
    assert S[0] / curves.RPM == pytest.approx(172.0, abs=2.5)


def test_chart_boundary_in_a_unit():
    from hiparch import catalog
    a = catalog.load("cubemars-ake90-8-kv35", 48)
    c = catalog.load("cubemars-ake90-8-kv35", 48, boundary="chart")
    assert a.curve is None and c.curve is not None and a.w_free == a.w_noload and c.w_free < a.w_noload
    w = np.array([0.0, 5.0, 10.0, c.w_free, c.w_free + 1.0])
    tb = c.t_boundary(w)
    assert tb[0] == pytest.approx(c.curve[0][-1]) and tb[-1] == 0.0 and tb[-2] == pytest.approx(0.0, abs=1e-9) and np.all(np.diff(tb) <= 1e-9)
    assert float(np.interp(float(c.t_boundary(10.0)), c.curve[0], c.curve[1])) == pytest.approx(10.0, abs=1e-6)        # the trace read back
    g = c.geared_by(3.0)
    assert float(g.t_boundary(10.0 / 3.0)) == pytest.approx(3.0 * float(c.t_boundary(10.0)))
    k = catalog.gang(c, 2)
    assert float(k.t_boundary(10.0)) == pytest.approx(2.0 * float(c.t_boundary(10.0)))
    assert catalog.load("cubemars-akh70-48-v1-kv41", 48, boundary="chart").curve is None                             # no chart in the catalog: the two-point line stays


# ---- the turned study's single-axis evaluator and its continuous ratio (study_turned.py) --------------------------------------------------------

def test_axis_u_is_evaluates_port_and_refine_is_never_worse_than_the_grid():
    import study_turned as st
    from hiparch import chain, layouts
    rng = np.random.default_rng(5)
    t = np.linspace(0, 1, 100, endpoint=False)
    tau = 30 * np.sin(2 * np.pi * t)[None, :, None] * rng.uniform(0.5, 1.5, size=(4, 1, 3))
    qd = 3 * np.cos(2 * np.pi * t)[None, :, None] * rng.uniform(0.5, 1.5, size=(4, 1, 3))
    q = np.cumsum(qd, axis=1) * 0.01
    case = demand.Case("w", q, qd, np.gradient(qd, 0.01, axis=1), tau, np.full(4, 0.01), sizing=True, info={})
    u = catalog.load("cubemars-ake90-8-kv35", 48)
    tc = [chain.to_chain(case, -20.0)]
    for k in range(3):
        ev = rows.evaluate(layouts.serial([u] * 3, n=(2.0, 2.0, 2.0), eta=[layouts.CABLE_ETA] * 3), tc)
        want = max(ev["ports"][st.PORTS[k]]["cases"]["w"][r] for r in rows.CLOSING)
        assert st.axis_u(u, tc, k, 2.0)[0] == pytest.approx(min(want, rows.BIG), rel=1e-12)
        col = [st.axis_u(u, tc, k, float(n))[0] for n in st.RATIOS]
        j = int(np.argmin(col))
        fine = st.refine(u, tc, k, j, col)
        assert fine[0] <= col[j] + 1e-12 and st.RATIOS[max(j - 1, 0)] <= fine[1] <= st.RATIOS[min(j + 1, len(st.RATIOS) - 1)]
        assert st.axis_u(u, tc, k, fine[1])[0] == pytest.approx(fine[0], rel=1e-12)


# ---- frameless kits under adr-0046 (study_frameless.py) -----------------------------------------------------------------------------------------

def test_a_frameless_kit_takes_t_mom_as_its_repeated_peak_and_a_geared_unit_is_refused():
    import study_frameless as sf
    u = sf.kit("cubemars-ro100-kv55-standard")
    assert u.t_cont == 4.0 and u.t_rep == u.t_mom == 12.0 and not u.geared and u.trep_rule.startswith("adr-0046 D1")
    with pytest.raises(ValueError):
        sf.kit("cubemars-ake90-8-kv35")                                # adr-0046 D1: an integrated actuator with a gear stage keeps T_rep = T_cont


def test_a_kit_through_a_ratio_keeps_the_thermal_row_on_t_cont():
    import study_frameless as sf
    u = sf.kit("cubemars-ro100-kv55-standard").geared_by(20.0)
    tau = np.full((2, 50, 1), 100.0)
    r = rows.unit_rows(u, tau[:, :, 0], np.full((2, 50), 1.0), np.full(2, 0.01))
    assert r["u_thermal"] == pytest.approx(1.25 * 100.0 / 80.0) and r["u_recurring_peak"] == pytest.approx(1.5 * 100.0 / 240.0)   # adr-0046 D2: heat against T_cont, the peak against T_mom
