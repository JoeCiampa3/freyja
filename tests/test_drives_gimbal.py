"""
The shoulder's coupling and its demand adapter (docs/briefs/ariadne/actuator-map-brief.md, T2; adr-0035 D2, D4, D8; adr-0025 D3).

- G2: the `gimbal` element round-trips over adr-0025 D3's grid (the required set times the axial box, as analysis/shoulder_demand.py builds it for
  its own G4), through shoulder_demand.py's IK and FK, called, not copied.
- G3: at five random arm orientations set through the model's own shoulder joints, elbow at 0 and 90 deg, MuJoCo's inverse-dynamics hinge torques
  mapped through `gimbal` equal shoulder_demand.py's a_j . M to 1e-6 N m, and a random humerus angular velocity's hinge rates map to A^-1 omega to
  1e-9. This is what admits demand.json's trials at the gimbal's output (adr-0035 D4).
- G8: the left element equals the right one under adr-0025 D3's y-mirror with clinical senses preserved, to 1e-12, and the mirrored hinge axes are
  the model's own left axes.
- G1 and G9 for `gimbal`.
- The `shoulder-demand/1` adapter: the speed rows, the trials, the sample spacing, and the joint angles it recomputes from demand.json's own
  stroke definitions against the rates demand.json stores.

    python -m pytest tests/test_drives_gimbal.py
"""
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"), str(REPO / "analysis")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from drives import adapters, drivefile, elements  # noqa: E402

import shoulder_demand as sd  # noqa: E402

G2_TOL = 1e-12          # brief G2
G3_TORQUE_TOL = 1e-6    # brief G3, N m
G3_RATE_TOL = 1e-9      # brief G3, rad/s
G3_CASES, G3_SEED = 5, 11   # brief G3: five orientations; the seed is mine
G8_TOL = 1e-12          # brief G8
G1_REL = 1e-9           # brief G1
FIX_SEED, FIX_N = 5, 400    # mine: random hinge states for G1, G8 and G9
SINGULAR = 1e-6         # brief: a sample whose J is singular to this is a finding
QDOT_ROUND = 0.5e-4     # demand.json stores q_dot rounded to 1e-4 rad/s (its KEEP_EVERY / SAMPLE_ROUND): the recomputation may differ by half
                        # of that; 1e-9 on top for the float arithmetic of the two computations
AX = {"right": [f"thread/derived/jnt.shoulder.json#/hinge_axes/{h}_right/axis" for h in ("shoulder_fe", "shoulder_aa", "shoulder_ier")],
      "left": [f"thread/derived/jnt.shoulder.json#/hinge_axes/{h}_left/axis" for h in ("shoulder_fe", "shoulder_aa", "shoulder_ier")]}
U1 = "data/shoulder/axis_search.json#/basins/1/u1"


@pytest.fixture(scope="module")
def build():
    from thread import build as tb
    return tb.build_root(REPO)


def resolve(build, a):
    ok, v = build.resolve(a)
    assert ok, a
    return v


def gimbal(build, side="right"):
    spec = {"id": "gimbal", "type": "gimbal", "params": {}}
    params = {"u1": resolve(build, U1), **{f"hinge_axis_{k + 1}": resolve(build, a) for k, a in enumerate(AX["right"])}}
    return elements.make(spec, params, side)


def random_hinges(n=FIX_N, seed=FIX_SEED):
    """Hinge angles inside the model's ranges (fe -57.3..172, aa -182.7..0, ier -99.6..67.1 deg), away from the model chain's own singularity at
    aa = -90 deg (|cos aa| > 0.05), where the hinge rates of a finite humerus motion are unbounded."""
    rng = np.random.default_rng(seed)
    out = []
    while len(out) < n:
        th = np.radians([rng.uniform(-57.3, 172.0), rng.uniform(-182.7, 0.0), rng.uniform(-99.6, 67.1)])
        if abs(math.cos(th[1])) > 0.05:
            out.append(th)
    return np.array(out).T


# ---- G2 ------------------------------------------------------------------------------------------------------------------------------------------

def d3_grid():
    """The orientations of shoulder_demand.py's own G4 grid: every direction of R times the axial box at its step (swing-twist zero)."""
    ctx = sd.Context.load(REPO)
    rs = sd.required_set(ctx)
    speeds = [float(v) for v in ctx.inp["speed"]["family"]["value"]]
    _, (phi, th, _, _, _) = sd.d1(ctx, rs, speeds, [])
    axial = sd.grid(*ctx.axial_deg, float(ctx.inp["axial"]["step"]["value"]))
    PH, AXL = np.meshgrid(phi, axial, indexing="ij")
    TH = np.broadcast_to(th[:, None], PH.shape)
    return sd.anatomical(PH.ravel(), TH.ravel(), AXL.ravel())


def test_g2_the_gimbal_round_trips_over_the_d3_grid(build):
    g = gimbal(build)
    R = d3_grid()
    theta = g.hinge_ik(R)                                   # the model chain's angles of each orientation
    assert np.abs(g.hinge_fk(theta) - R).max() <= G2_TOL
    q = g.h(theta)                                          # through shoulder_demand.py's IK
    back = g.inverse(q)                                     # through shoulder_demand.py's FK, then the model chain's IK
    assert np.abs(g.hinge_fk(back) - R).max() <= G2_TOL     # as orientations: every grid point
    ok = g.hinge_sigma_min(theta) > SINGULAR                # as angles: wherever the model chain is not singular
    d = np.angle(np.exp(1j * (back - theta)))[:, ok]
    assert ok.sum() > 0.9 * len(ok) and np.abs(d).max() <= G2_TOL


# ---- G3 ------------------------------------------------------------------------------------------------------------------------------------------

def test_g3_mapped_inverse_dynamics_equal_the_demand_scripts_moments_and_rates(build):
    import mujoco
    ctx = sd.Context.load(REPO)
    g = gimbal(build)
    m = mujoco.MjModel.from_xml_path(str(REPO / sd.MODEL))
    m.opt.disableflags |= int(mujoco.mjtDisableBit.mjDSBL_CONTACT) | int(mujoco.mjtDisableBit.mjDSBL_CONSTRAINT)
    d = mujoco.MjData(m)
    names = ("shoulder_fe_right", "shoulder_aa_right", "shoulder_ier_right")
    jid = [m.joint(n).id for n in names]
    eid = m.joint("elbow_right").id
    ua, th_b = m.body("upper_arm_right").id, m.body("thorax").id
    rng = np.random.default_rng(G3_SEED)
    worst_t, worst_w, worst_R = 0.0, 0.0, 0.0
    for _ in range(G3_CASES):
        q = np.array([rng.uniform(*m.jnt_range[j]) for j in jid])
        for e in (0.0, 90.0):
            d.qpos[:] = m.qpos0
            d.qvel[:] = 0.0
            d.qacc[:] = 0.0
            for j, v in zip(jid, q):
                d.qpos[m.jnt_qposadr[j]] = v
            d.qpos[m.jnt_qposadr[eid]] = math.radians(e)
            mujoco.mj_inverse(m, d)
            Xth = d.xmat[th_b].reshape(3, 3)
            Rh = Xth.T @ d.xmat[ua].reshape(3, 3)
            worst_R = max(worst_R, float(np.abs(g.hinge_fk(q[:, None])[0] - Rh).max()))
            tau_hinge = np.array([d.qfrc_inverse[m.jnt_dofadr[j]] for j in jid])
            out = g.map(q[:, None], np.zeros((3, 1)), tau_hinge[:, None])
            # shoulder_demand.py's moment at rest, and its torques a_j . M through its own gimbal
            g_th = Xth.T @ m.opt.gravity
            M = -sum(np.cross(Rh @ c, mm * g_th) for mm, c, _ in ctx.arm.points(e, 0.0))
            qg = ctx.gimbal.ik(Rh)
            A = ctx.gimbal.axes(qg)[0]
            worst_t = max(worst_t, float(np.abs(out.tau[:, 0] - A.T @ M).max()))
            w = rng.normal(size=3)
            qdot_h = np.linalg.solve(g.hinge_matrix(q[:, None])[0], w)
            om = g.map(q[:, None], qdot_h[:, None], np.zeros((3, 1))).omega[:, 0]
            worst_w = max(worst_w, float(np.abs(om - np.linalg.solve(A, w)).max()))
    print(f"G3: orientation {worst_R:.3g}, torque {worst_t:.3g} N m, rate {worst_w:.3g} rad/s")
    assert worst_R <= G2_TOL
    assert worst_t <= G3_TORQUE_TOL
    assert worst_w <= G3_RATE_TOL


# ---- G8 ------------------------------------------------------------------------------------------------------------------------------------------

def test_g8_the_mirrored_hinge_axes_are_the_models_left_axes(build):
    left = gimbal(build, "left")
    model_left = np.array([resolve(build, a) for a in AX["left"]], float)
    assert np.abs(left.axes() - model_left).max() == 0.0


def test_g8_the_left_map_equals_the_right_mirrored(build):
    r, l = gimbal(build, "right"), gimbal(build, "left")
    th = random_hinges()
    rng = np.random.default_rng(FIX_SEED + 1)
    om, ta = rng.normal(size=th.shape), rng.normal(size=th.shape) * 10
    a, b = r.map(th, om, ta), l.map(th, om, ta)
    for x, y in ((a.theta, b.theta), (a.omega, b.omega), (a.tau, b.tau)):
        assert np.abs(x - y).max() <= G8_TOL
    assert np.abs(r.jacobian(th) - l.jacobian(th)).max() <= G8_TOL
    # and the left orientation is the right one's y-mirror
    Mr = np.diag([1.0, -1.0, 1.0])
    assert np.abs(l.hinge_fk(th) - Mr @ r.hinge_fk(th) @ Mr).max() <= G8_TOL


# ---- G1 and G9 -----------------------------------------------------------------------------------------------------------------------------------

def residual(el, th, om, ta):
    out = el.map(th, om, ta)
    p_in, p_out = np.einsum("is,is->s", ta, om), np.einsum("is,is->s", out.tau, out.omega)
    return float(np.max(np.abs(p_out - p_in) / np.maximum(np.abs(p_in), 1e-12)))


def test_g1_the_gimbal_closes_the_power_balance(build):
    th = random_hinges()
    rng = np.random.default_rng(FIX_SEED + 2)
    assert residual(gimbal(build), th, rng.normal(size=th.shape), rng.normal(size=th.shape) * 10) <= G1_REL


@pytest.mark.parametrize("mutation", ["sign", "transpose"])
def test_g9_a_mutated_gimbal_fails_g1(build, mutation):
    th = random_hinges()
    rng = np.random.default_rng(FIX_SEED + 2)
    g = gimbal(build)
    g.mutation = mutation
    assert residual(g, th, rng.normal(size=th.shape), rng.normal(size=th.shape) * 10) > 1e-3


# ---- the adapter ---------------------------------------------------------------------------------------------------------------------------------

CASE = {"id": "loaded", "recurrence": "recurring", "entry": "coupling", "admitted_by": "tests/test_drives_gimbal.py G3",
        "trials": {"adapter": "shoulder-demand/1", "demand": "data/shoulder/demand.json",
                   "speed": "data/shoulder/inputs/packaging.yaml#/speed_rows/loaded/value/0",
                   "payload": "data/shoulder/inputs/packaging.yaml#/speed_rows/loaded/value/1",
                   "u1": U1}}


@pytest.fixture(scope="module")
def loaded(build):
    doc = {"cases": [CASE]}
    d = drivefile.Drive.__new__(drivefile.Drive)
    d.doc, d.rel, d.root, d._build, d.read, d.errors = doc, "x", REPO, build, {}, []
    return d, adapters.load(d, CASE, 3)


def test_the_adapter_selects_the_speed_rows_trials(loaded):
    d, tr = loaded
    assert len(tr.trials) == 94 and len(tr.kinematics) == 47        # 47 strokes at 180 deg/s, each at elbow 0 and 90, payload design
    assert {k["meta"]["omega_pk_deg_s"] for k in tr.kinematics} == {180.0} and {t["meta"]["payload"] for t in tr.trials} == {"design"}
    assert all(t["tau"].shape == (3, 101) for t in tr.trials)


def test_the_adapter_recomputes_the_joint_angles_and_matches_the_stored_rates(loaded):
    _, tr = loaded
    c = tr.checks
    assert c["qdot_max_abs_difference_rad_s"] <= QDOT_ROUND + 1e-9
    assert c["T_max_relative_difference"] <= 1e-9
    assert all(k["theta"].shape == (3, 101) for k in tr.kinematics)


def test_the_sample_spacing_is_uniform_and_shared(loaded):
    _, tr = loaded
    assert np.allclose(np.diff(tr.s), 0.01, rtol=0, atol=1e-12) and tr.s[0] == 0.0 and tr.s[-1] == 1.0
