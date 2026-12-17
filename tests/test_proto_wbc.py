"""
Controller prototype brief 1, M1: the whole-body controller sim/controllers/wbc.py (and its helpers wbc_*.py) as a proto/1
contract controller. The contract, its isolation from the harness, the QP's constraints on a hand-made state, and two short
runs through the harness: a 2 s stand under the stand gate's rules and one shove case. Gate runs proper are `fy proto gate`.
"""
import ast
import builtins
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import proto  # noqa: E402
import simrun  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
SCN = proto.load_scenario("stand")
CONTROLLERS = REPO / "sim" / "controllers"
HARNESS = {"proto", "protogate", "protoresult", "protometrics", "protoplants", "protorecord", "protonumerics", "simrun"}


def fresh():
    return simrun.load_controller({"name": "wbc"})


def setup_and_reset(seed=0):
    su = proto.setup(SCN, seed, gates=GATES, options=OPTIONS)
    mod = fresh()
    import copy
    info = mod.reset(copy.deepcopy(su.derived.model), {**SCN["params"], "actuated": list(su.actuated), "dt": float(su.derived.model.opt.timestep)})
    return su, mod, info


def obs_of(su, t=0.0):
    """The observation of the setup's state, each foot sensing half the body weight."""
    half = np.array([0.0, 0.0, 0.5 * su.derived.model.body_mass.sum() * 9.81])
    return {"t": t, "qpos": su.data.qpos.copy(), "qvel": su.data.qvel.copy(), "foot_force": {"right": half.copy(), "left": half.copy()},
            "command": (0.0, 0.0, 0.0)}


# ------------------------------------------------------------------------------ the contract

def test_wbc_is_a_proto1_controller_whose_rate_divides_the_step_and_whose_output_covers_the_actuated_joints_only():
    su, mod, info = setup_and_reset()
    assert proto.is_contract(mod) and mod.VERSION
    dt = float(su.derived.model.opt.timestep)
    steps = 1.0 / (info["rate_hz"] * dt)
    assert abs(steps - round(steps)) < 1e-9 and round(steps) >= 1
    u = np.asarray(mod.act(obs_of(su)))
    assert u.shape == (len(su.actuated),) and np.all(np.isfinite(u))
    assert not any(n.startswith("toe") for n in su.actuated)          # the passive toes are not the controller's
    # until the floor has carried torque_load_full_share of her weight (the first milliseconds of a run) the torque is scaled by
    # the share it carries: no load sensed, no torque; half that share sensed, half of what it applies at full load (each ankle by
    # its own foot's load against the load the QP planned for it: version 2, tests/test_proto_step.py). Fresh controllers each
    # time: once a foot has been held, it is not scaled again until it lifts and lands
    share = float(SCN["params"]["torque_load_full_share"])
    o = obs_of(su)
    full = np.asarray(setup_and_reset()[1].act(o))
    o0 = {**o, "foot_force": {s: np.zeros(3) for s in ("right", "left")}}
    assert np.all(np.asarray(setup_and_reset()[1].act(o0)) == 0.0)
    oh = {**o, "foot_force": {s: o["foot_force"][s] * share / 2 for s in ("right", "left")}}
    _, mod, _ = setup_and_reset()
    half = np.asarray(mod.act(oh))
    ctrl, r = mod.controller(), mod.controller().robot
    ankle = np.array([n.startswith("ankle") for n in r.actuated])
    # 0.02 N m: two osqp solves of the same problem differ by the solver tolerance (1e-5 of rows of order 100 N m)
    assert np.allclose(half[~ankle], 0.5 * full[~ankle], rtol=0.0, atol=0.02)
    f = ctrl.last["res"]["f"]
    for i, s in enumerate(("right", "left")):
        mine = ankle & np.array([n.endswith("_" + s) for n in r.actuated])
        k = min(1.0, oh["foot_force"][s][2] / (share * f[4 * i:4 * i + 4, 2].sum()))
        assert 0.3 < k < 0.7 and np.allclose(half[mine], k * full[mine], rtol=0.0, atol=0.02)
    # through the harness's driver, every dof it does not own gets exactly zero
    drv = proto.make_driver(fresh(), su, SCN["params"])
    su.data.qfrc_applied[:] = 1.0
    drv.before(0, su.derived.model, su.data, lambda: obs_of(su))
    own = np.zeros(su.derived.model.nv, dtype=bool)
    own[su.act_dofs] = True
    assert np.all(su.data.qfrc_applied[~own] == 0.0) and np.any(su.data.qfrc_applied[own] != 0.0)


def test_a_rate_that_does_not_divide_the_step_is_refused():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    with pytest.raises(ValueError):
        fresh().reset(su.derived.model, {**SCN["params"], "rate_hz": 3000.0, "actuated": list(su.actuated), "dt": 0.00025})


def _imports(path):
    out = set()
    for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(node, ast.Import):
            out |= {a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            out.add((node.module or "").split(".")[0])
    return out


def test_the_controller_and_its_helpers_import_nothing_from_the_harness_and_name_no_scenario_file():
    files = [CONTROLLERS / "wbc.py", *sorted(CONTROLLERS.glob("wbc_*.py"))]
    assert len(files) >= 2
    for f in files:
        imported = _imports(f)
        assert not (imported & HARNESS), f"{f.name} imports {imported & HARNESS}"
        assert imported <= {"__future__", "importlib", "math", "sys", "time", "pathlib", "numpy", "scipy", "mujoco", "osqp"}, f"{f.name}: {imported}"
        tree = ast.parse(f.read_text(encoding="utf-8"))
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef))
                and n.body and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
        assert not [x for x in strings if "scenarios" in x or ".yaml" in x or "gates" in x], f.name


def test_reset_and_act_open_no_file_but_the_controllers_own_modules(monkeypatch):
    opened = []
    real = builtins.open

    def spy(file, *a, **k):
        opened.append(str(file))
        return real(file, *a, **k)
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    monkeypatch.setattr(builtins, "open", spy)
    mod = fresh()
    mod.reset(su.derived.model, {**SCN["params"], "actuated": list(su.actuated), "dt": 0.00025})
    for k in range(3):
        mod.act(obs_of(su, k * 0.002))
    monkeypatch.undo()
    assert all(Path(p).parent == CONTROLLERS for p in opened if p.endswith(".py")) and not [p for p in opened if not p.endswith((".py", ".pyc"))]


# ------------------------------------------------------------------------------ the QP on a hand-made state

def test_the_qp_respects_torque_ceilings_friction_unilateral_contact_and_the_inset_sole_on_a_hard_state():
    su, mod, _ = setup_and_reset()
    ctrl = mod.controller()
    o = obs_of(su)
    mod.act(o)                                  # references from the rest state
    q = o["qpos"].copy()
    v = o["qvel"].copy()
    v[0], v[1] = 0.6, -0.4                      # the whole body moving 0.72 m/s sideways and forward: far past what the soles can stop
    r = ctrl.robot
    for n, dv in (("knee_right", 3.0), ("elbow_left", -4.0), ("shoulder_fe_right", 5.0)):
        v[r.act_dofs[r.actuated.index(n)]] = dv
    o2 = {**o, "qpos": q, "qvel": v, "t": 0.002}
    tau = mod.act(o2)
    res = ctrl.last["res"]
    assert res["ok"], res["status"]
    lim = ctrl.tau_max
    assert np.all(np.abs(tau) <= lim + 1e-9)
    # the solution itself (not only the clipped output) within the ceilings, to the solver's tolerance (1e-5 relative on rows of
    # order 100 N m: 1e-2 N m covers it)
    assert np.all(np.abs(res["tau"][r.act_dofs]) <= lim + 1e-2)
    f = res["f"]
    mu = float(SCN["params"]["friction_mu"])
    # 0.1 N (0.016 % of body weight): osqp's primal residual at eps 1e-5 on rows whose norm is of order body weight
    assert np.all(f[:, 2] >= float(SCN["params"]["fz_min_n"]) - 0.1)
    assert np.all(np.abs(f[:, 0]) <= mu * f[:, 2] + 0.1) and np.all(np.abs(f[:, 1]) <= mu * f[:, 2] + 0.1)
    # the floating base: the root's rows of M qdd + h = J_c^T f, to the solver's tolerance
    r.update(q, v)
    Jc = np.vstack([r.jac_point(r.foot[s], p)[0] for s in ("right", "left") for p in r.sole_points(s, ctrl.inset, ctrl.front_inset)])
    resid = (r.M @ res["qdd"] + r.h - Jc.T @ f.reshape(-1))[:6]
    assert np.max(np.abs(resid)) < 1.0                # N (N m): 0.15 % of body weight
    # each foot's centre of pressure inside its sole shrunk by the inset
    for i, s in enumerate(("right", "left")):
        fz = f[4 * i:4 * i + 4, 2]
        pts = r.sole_points(s, ctrl.inset, ctrl.front_inset)
        cop = (fz[:, None] * pts).sum(axis=0) / fz.sum()
        c, R = r.sole_frame(s)
        local = R.T @ (cop - c)
        hx, hy = r.sole_half(s)
        assert -hx + ctrl.inset - 1e-6 <= local[0] <= hx - ctrl.front_inset + 1e-6 and abs(local[1]) <= hy - ctrl.inset + 1e-6
    # the demand saturates something: the balance law asked for a centre of pressure outside the polygon
    b = ctrl.last["balance"]
    assert np.linalg.norm(b["cop_wanted"] - b["cop"]) > 0.01


# ------------------------------------------------------------------------------ short runs through the harness

def _findings(r):
    return {f["metric"]: f for f in r["findings"]}


def test_a_2s_stand_through_the_harness_passes_the_stand_gates_rules():
    case = {"id": "short", "milestone": "stand", "kind": "stand", "held_out": False, "duration_s": 2.0}
    r = proto.run_case(case, 1, SCN, gates=GATES, options=OPTIONS)
    f = _findings(r)
    assert r["outcome"] == "completed" and r["passed"], [x for x in r["findings"] if not x["ok"]]
    assert {"fall", "torque_sanity", "cop_margin", "sole_lift", "sole_move", "locked_joints", "leg_self_contact"} <= set(f)


def test_a_short_sideways_shove_is_recovered_without_a_step():
    case = [c for c in proto.gate_cases(GATES, "stand") if c["id"] == "push-090-1p00"][0]
    case = {**case, "push": {**case["push"], "onset_s": 1.5}}
    case["duration_s"] = proto.run_length_s(GATES, "stand", 1.5)
    r = proto.run_case(case, 2, SCN, gates=GATES, options=OPTIONS)
    f = _findings(r)
    assert r["outcome"] == "completed" and r["passed"], [x for x in r["findings"] if not x["ok"]]
    assert f["recover_position"]["value"] < 20.0 and f["cop_margin"]["value"] >= 5.0


# ------------------------------------------------------------------------------ the recordings' frame choice (protorecord.py)

def test_a_shove_cases_strip_takes_its_frames_around_the_shove_and_a_quiet_run_spaces_them_evenly():
    import protorecord
    times = np.arange(0, 9.0, 0.04)
    idx = protorecord.strip_indices(times, 5.0)
    assert len(idx) == 8 and idx == sorted(idx)
    got = times[idx] - 5.0
    assert np.allclose(got, protorecord.STRIP_SHOVE_S, atol=0.021)
    assert got[0] < 0 and 0 < got[1] < 0.1            # one frame before and one during the 0.1 s shove
    even = protorecord.strip_indices(times, None)
    assert even[0] == 0 and even[-1] == len(times) - 1 and len(even) == 8


def test_the_map_is_oriented_as_each_camera_sees_the_floor():
    import protorecord
    right, away = protorecord.view_axes("side")       # side: looks along +y, forward (+x) to the right
    assert np.allclose(right, [1, 0], atol=1e-12) and np.allclose(away, [0, 1], atol=1e-12)
    right, away = protorecord.view_axes("front")      # front: looks along -x, her left (+y) on the image's right
    assert np.allclose(right, [0, 1], atol=1e-12) and np.allclose(away, [-1, 0], atol=1e-12)
