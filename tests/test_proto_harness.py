"""
Controller prototype brief 1, M0: the harness (sim/scripts/proto.py). The derived model, the initial state, the controller
contract, shoves, commands, cases, and the trace builder checked against numbers known independently of it: most of them on
the "statue", the derived model with every hinge locked by the same mechanism, so that it is one rigid body on two feet.

Every simulation here is a few seconds at most. The numerical options are the shared ones (sim/scenarios/proto/options.yaml).
Each tolerance says why it is that size; none was tuned until a check passed.
"""
import math
import shutil
import sys
import tempfile
import types
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))

import protometrics as pm  # noqa: E402
import protoplants as pp  # noqa: E402
import protoresult  # noqa: E402
import proto  # noqa: E402
import simrun  # noqa: E402
import viewscenario  # noqa: E402

GATES = proto.load_gates()
OPTIONS = proto.load_options()
SCN = proto.load_scenario("harness")
DT = float(OPTIONS["timestep_s"])
G = 9.81


def statue(**kw):
    return proto.setup(SCN, 0, gates=GATES, options=OPTIONS, lock_all=True, **kw)


def steps(seconds):
    return int(round(seconds / DT))


def force_at(data, body, f, point):
    """xfrc_applied for a world force f acting at a world point: the force at the body's com plus the moment that moves it."""
    data.xfrc_applied[body, :3] += f
    data.xfrc_applied[body, 3:] += np.cross(np.asarray(point) - data.xipos[body], f)


# ------------------------------------------------------------------------------ the derived model and the initial state

def test_the_derived_model_has_the_locked_joints_removed_and_the_same_kinematics_at_the_pose():
    import mujoco as mj
    q0 = proto.pose_qpos(simrun.MODEL_FILE, SCN["pose"])
    full = mj.MjModel.from_xml_path(str(simrun.MODEL_FILE))
    lock = proto.expand_kinds(full, GATES["common"]["joints"]["locked"])
    assert lock == ["tj_fe", "tj_lat", "tj_ax", "wrist_right", "wrist_left", "cj_fe", "cj_lat", "cj_ax"]
    d = proto.derive_model(simrun.MODEL_FILE, q0, lock, OPTIONS)
    assert d.model.nq == full.nq - 8 and set(lock).isdisjoint(proto.hinge_names(d.model))
    assert d.locked["tj_fe"] != 0.0 and d.locked["cj_fe"] != 0.0      # the design pose bends both: locking at zero would be wrong
    fd, dd = mj.MjData(full), mj.MjData(d.model)
    fd.qpos[:] = q0
    for a, b in d.qpos_map:
        dd.qpos[a] = q0[b]
    mj.mj_forward(full, fd)
    mj.mj_forward(d.model, dd)
    # 1e-12 m: the same rigid transforms composed in another order; only round-off may differ
    assert np.max(np.abs(fd.xpos - dd.xpos)) < 1e-12 and np.max(np.abs(fd.xmat - dd.xmat)) < 1e-12
    assert np.array_equal(d.expand(dd.qpos), q0)
    assert d.model.body_mass.sum() == pytest.approx(full.body_mass.sum(), abs=1e-12)
    assert np.array_equal(d.model.geom_friction, full.geom_friction) and np.array_equal(d.model.geom_size, full.geom_size)
    for h in simrun._hinges(d.model):     # damping, armature and springs untouched, joint by joint
        j = mj.mj_name2id(full, mj.mjtObj.mjOBJ_JOINT, h["name"])
        fdof = full.jnt_dofadr[j]
        assert d.model.dof_damping[h["dof"]] == full.dof_damping[fdof] and d.model.dof_armature[h["dof"]] == full.dof_armature[fdof]
        assert d.model.jnt_stiffness[mj.mj_name2id(d.model, mj.mjtObj.mjOBJ_JOINT, h["name"])] == full.jnt_stiffness[j]
    assert d.model.opt.timestep == DT and np.all(d.model.dof_armature == 0)


def test_expand_maps_a_derived_qpos_series_to_the_full_qpos_names():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    d = su.derived
    series = np.tile(su.data.qpos, (3, 1))
    series[1, 7] += 0.1
    full = d.expand(series)
    assert full.shape == (3, 40) and len(d.names) == 40 and d.names[:3] == ["joint0_x", "joint0_y", "joint0_z"]
    i = d.names.index("tj_fe")
    assert np.all(full[:, i] == d.locked["tj_fe"])
    name = proto.hinge_names(d.model)[0]
    assert full[1, d.names.index(name)] == pytest.approx(su.data.qpos[7] + 0.1)


def test_a_model_that_is_not_the_one_gates_yaml_names_is_refused():
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "freyja.xml"
        shutil.copy(simrun.MODEL_FILE, path)
        path.write_bytes(path.read_bytes() + b"\n<!-- -->\n")
        with pytest.raises(proto.ModelHashError):
            proto.setup(SCN, 0, gates=GATES, options=OPTIONS, model_path=path)


def test_setup_writes_nothing_to_the_models_directory():
    before = sorted((p.name, p.stat().st_mtime_ns) for p in (REPO / "sim" / "models").iterdir())
    proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    assert sorted((p.name, p.stat().st_mtime_ns) for p in (REPO / "sim" / "models").iterdir()) == before


def test_the_initial_state_is_the_pose_plus_the_seeds_noise_on_the_actuated_hinges_reseated_on_the_floor():
    q0 = proto.pose_qpos(simrun.MODEL_FILE, SCN["pose"])
    a, b, a2 = (proto.setup(SCN, s, gates=GATES, options=OPTIONS) for s in (0, 1, 0))
    hinges = {h["name"]: h for h in simrun._hinges(a.derived.model)}
    full_idx = dict((n, i) for i, n in enumerate(a.derived.names))
    nz = GATES["common"]["initial_noise"]
    for n, h in hinges.items():
        dq = a.data.qpos[h["qpos"]] - q0[full_idx[n]]
        if n in a.actuated:
            assert 0 < abs(dq) <= math.radians(nz["joint_angle_deg"]) and abs(a.data.qvel[h["dof"]]) <= math.radians(nz["joint_speed_deg_s"])
        else:
            assert dq == 0 and a.data.qvel[h["dof"]] == 0, n          # the toes are passive: no noise
    assert np.array_equal(a.data.qpos, a2.data.qpos) and not np.array_equal(a.data.qpos, b.data.qpos)
    low = min(proto.sole_corners_world(a.derived.model, a.data, s)[:, 2].min() for s in proto.SIDES)
    assert low == pytest.approx(-simrun.SETTLE_M, abs=1e-12)          # round-off of one subtraction
    assert np.allclose(a.data.qpos[:2], 0.0, atol=1e-3)                # the pelvis starts on the start line (noise moves nothing at the root)
    assert a.actuated == proto.expand_kinds(a.derived.model, GATES["common"]["joints"]["actuated"]) and len(a.actuated) == 23
    assert a.passive == ["toe_right", "toe_left"]


def test_the_sole_rectangle_is_the_foot_box_bottom_in_its_own_frame():
    su = statue()
    m = su.derived.model
    hx, hy, _ = m.geom_size[proto.sole_geom(m, "right")]
    assert list(proto.sole_rect(m, "right")) == [-hx, hx, -hy, hy] and (hx, hy) == pytest.approx((0.095, 0.05), abs=1e-3)   # the sheet's foot box, printed to 3 digits


# ------------------------------------------------------------------------------ physics checks of the trace builder

def test_zero_torque_on_the_real_derived_model_is_flagged_as_a_fall_within_a_few_seconds():
    case = {"id": "x", "milestone": "harness", "kind": "stand", "held_out": False, "duration_s": 3.0}
    r = proto.run_case(case, 0, {**SCN, "controller": {"name": "zero_torque"}, "params": {}}, gates=GATES, options=OPTIONS)
    f = next(x for x in r["findings"] if x["metric"] == "fall")
    assert r["outcome"] == "fell" and not f["ok"] and f["at_s"] < 3.0


def _stance_masks(tr, side):
    """The loaded steps of each contact episode of a foot (protometrics' definition of "planted")."""
    f = tr["feet"][side]
    loaded = f["fz"] > GATES["walking_rules"]["loaded_min_bw"] * tr["weight_n"]
    for a, b, _, _ in pm.contact_episodes(f["fz"], pm.contact_n(tr)):
        m = np.zeros(len(loaded), dtype=bool)
        m[a:b] = loaded[a:b]
        if m.any():
            yield m


def _statue_ramp(kind, start, end, ramp_s, hold_s, height=0.0):
    """The statue with a force (in body weights, horizontal +x, at `height` above the floor through the CoM's vertical) or a moment
    about the vertical (N m) that ramps from start to end over ramp_s from 0.3 s, then holds hold_s."""
    su = statue()
    m = su.derived.model
    w = float(m.body_mass.sum()) * G
    pelvis = simrun._body_id(m, "pelvis")
    on, ramp = steps(0.3), steps(ramp_s)
    off = on + ramp + steps(hold_s)

    def disturb(k, model, data):
        if on <= k < off:
            v = start + (end - start) * min(1.0, (k - on) / ramp)
            if kind == "twist":
                data.xfrc_applied[pelvis, 5] += v
            else:
                force_at(data, pelvis, np.array([v * w, 0.0, 0.0]), (data.subtree_com[0][0], data.subtree_com[0][1], height))
    return proto.simulate(su, None, duration_s=(off * DT + 0.4), disturb=disturb).trace


def test_statue_pushed_past_friction_low_at_the_feet_slips_as_far_as_its_soles_travel():
    # 0.9 to 1.1 body weights (friction 1.0) over 0.3 s, held 0.2 s, 85 mm above the floor: the height at which the CoP that keeps a
    # sliding statue from pitching sits under the CoM. Even so it hops while it slides (both feet below 0.2 W for 47 ms: stick-slip
    # of the box corners, with every cone and impratio tried), so the check compares over the loaded steps, as the metric counts them.
    tr = _statue_ramp("push", 0.9, 1.1, 0.3, 0.2, height=0.085)
    slip = pm.foot_slip(tr, 10, GATES["walking_rules"]["loaded_min_bw"])
    travel = 0.0
    for side in proto.SIDES:
        f = tr["feet"][side]
        # MuJoCo's Euler step moves the position with the new velocity, so row k's velocity x dt is the move from row k - 1 to row k;
        # for the material point under the CoP: the centre's move plus the turn about the centre
        c, yaw = f["centre_xy"], f["yaw"]
        r = np.where(np.isfinite(f["cop_sole"]), f["cop_sole"], 0.0)
        r_w = np.c_[np.cos(yaw) * r[:, 0] - np.sin(yaw) * r[:, 1], np.sin(yaw) * r[:, 0] + np.cos(yaw) * r[:, 1]]
        dyaw = np.insert(np.diff(yaw), 0, 0.0)
        step = np.vstack([np.zeros((1, 2)), np.diff(c, axis=0)]) + dyaw[:, None] * np.c_[-r_w[:, 1], r_w[:, 0]]
        for m in _stance_masks(tr, side):
            travel = max(travel, float(np.max(np.linalg.norm(np.cumsum(np.where(m[:, None], step, 0.0), axis=0), axis=1))) * 1000.0)
    total = max(np.max(np.linalg.norm(tr["feet"][s]["centre_xy"] - tr["feet"][s]["centre_xy"][0], axis=1)) for s in proto.SIDES) * 1000.0
    assert travel > 5.0 and total > 20.0, "the statue must actually slide for this check to mean anything"
    # 1 % + 0.1 mm: the slip velocity is the contact points' material velocity from MuJoCo's cvel, the travel is built from the
    # sole's positions and headings, one step later (velocity x dt against a position difference: first order in dt), and it
    # ignores the small roll and pitch of the sole about its centre while it rocks
    assert slip["value"] == pytest.approx(travel, rel=0.01, abs=0.1) and not slip["ok"]


def test_statue_twisted_past_its_grip_yaw_slips_by_its_actual_turn():
    # 50 to 80 N m about the vertical over 0.6 s, held 0.2 s: past the two soles' grip (brief section 6: one sole at body weight
    # lets go between 60 and 80 N m); a faster spin throws the statue off its feet
    tr = _statue_ramp("twist", 50.0, 80.0, 0.6, 0.2)
    f = pm.foot_yaw_slip(tr, 5, GATES["walking_rules"]["loaded_min_bw"])
    turn = 0.0
    for side in proto.SIDES:
        for m in _stance_masks(tr, side):
            idx = np.flatnonzero(m)
            turn = max(turn, float(np.max(np.abs(np.degrees(tr["pelvis_yaw"][idx] - tr["pelvis_yaw"][idx[0]])))))
    assert turn > 5.0, "the statue must actually turn for this check to mean anything"
    # 0.5 % + 0.01 deg: one rigid body, so every part turns alike; only a slight roll or pitch while it spins can split them
    assert f["value"] == pytest.approx(turn, rel=0.005, abs=0.01) and not f["ok"]


def test_statue_under_a_steady_force_below_tipping_moves_each_feet_cop_by_f_h_over_w():
    su = statue()
    m = su.derived.model
    w = float(m.body_mass.sum()) * G
    pelvis = simrun._body_id(m, "pelvis")
    F, h = 0.1 * w, 0.5                       # moment arm 50 mm, well inside the 128 mm from the ankle to the toe edge
    on = steps(0.5)

    def disturb(k, model, data):
        if k >= on:
            force_at(data, pelvis, np.array([F, 0.0, 0.0]), (data.subtree_com[0][0], data.subtree_com[0][1], h))
    tr = proto.simulate(su, None, duration_s=1.5, disturb=disturb).trace
    t = tr["t"]
    before, during = (t > 0.3) & (t < 0.5), t > 1.2
    for s in proto.SIDES:
        c = tr["feet"][s]["cop_sole"]
        shift = c[during, 0].mean() - c[before, 0].mean()
        # 2 %: the contact points sit at mid-penetration (about 1 mm below the floor, 0.2 % of h), and the soft contact's damping
        # leaves a small sway 0.7 s after the force came on; a wrong frame or sign would be off by 100 % or more
        assert shift == pytest.approx(F * h / w, rel=0.02), s
        assert abs(c[during, 1].mean() - c[before, 1].mean()) < 1e-3


def test_statue_dropped_counts_flight_until_touchdown_and_then_carries_its_weight():
    import mujoco as mj
    su = statue()
    m, d = su.derived.model, su.data
    drop = 0.03
    d.qpos[proto._root_qposadr(m) + 2] += drop + simrun.SETTLE_M      # the lowest corner 30 mm above the floor
    mj.mj_forward(m, d)
    tr = proto.simulate(su, None, duration_s=1.2).trace
    fl = pm.flight(tr, GATES["walking_rules"]["loaded_min_bw"])
    t_fall = math.sqrt(2 * drop / G)
    # the flight count ends when a foot first carries 20 % of body weight: from first touch the soft contact needs a few ms to
    # build that force; 10 ms covers it and is a seventh of the 78 ms fall
    assert t_fall - DT <= fl["value"] * DT <= t_fall + 0.010
    late = tr["t"] > 0.9
    total = tr["feet"]["right"]["fz"][late] + tr["feet"]["left"]["fz"][late]
    assert np.all(np.abs(total / tr["weight_n"] - 1.0) < 0.01)          # the brief's 1 %
    # and the two feet's combined centre of pressure is under the centre of mass (statics), within 2 mm
    cop = sum(tr["feet"][s]["force"][late][:, 2:3] * _cop_world(su, tr, s, late) for s in proto.SIDES) / total[:, None]
    assert np.max(np.linalg.norm(cop - tr["com_xy"][late], axis=1)) < 0.002


def _cop_world(su, tr, side, mask):
    """The sole-frame CoP back in the world, for a statue (its feet do not move once settled): through the final foot pose."""
    m, d = su.derived.model, su.data
    g = proto.sole_geom(m, side)
    R = d.geom_xmat[g].reshape(3, 3)
    c = tr["feet"][side]["cop_sole"][mask]
    return (d.geom_xpos[g][None, :] + np.c_[c, np.zeros(len(c))] @ R.T)[:, :2]


def test_statue_tipped_sideways_slowly_its_loaded_foot_rolls_with_the_body():
    su = statue()
    m = su.derived.model
    w = float(m.body_mass.sum()) * G
    pelvis = simrun._body_id(m, "pelvis")
    ramp = steps(2.0)

    def disturb(k, model, data):     # to the left, at the CoM, growing from 0 to 0.25 W over 2 s: tips past 0.15 W
        force_at(data, pelvis, np.array([0.0, 0.25 * w * min(1.0, k / ramp), 0.0]), data.subtree_com[0])
    rec = {"roll": []}

    def on_row(k, model, data, r):
        rec["roll"].append(math.asin(data.xmat[pelvis][7]))
    sim = proto.simulate(su, None, duration_s=2.2, disturb=disturb, on_row=on_row)
    tr = sim.trace
    body = np.degrees(np.array(rec["roll"]) - rec["roll"][0])
    left = tr["feet"]["left"]
    loaded = left["fz"] > GATES["walking_rules"]["loaded_min_bw"] * tr["weight_n"]
    assert np.max(np.abs(body[loaded])) > 3.0, "the statue must tip onto its left foot for this check to mean anything"
    foot = np.degrees(left["roll"] - left["roll"][0])
    # 0.01 deg: one rigid body, so the foot's lateral axis turns exactly as the pelvis's does (both read as asin of its z part)
    assert np.max(np.abs(foot[loaded] - body[loaded])) < 0.01
    f = pm.loaded_foot_roll(tr, 3, GATES["walking_rules"]["loaded_min_bw"])
    assert f["value"] == pytest.approx(np.max(np.abs(np.degrees(left["roll"][loaded]))), abs=1e-9) and not f["ok"]


def _weightless(model):
    import mujoco as mj
    model.opt.gravity[:] = 0.0
    model.opt.disableflags |= int(mj.mjtDisableBit.mjDSBL_CONTACT)


def _shove_error(dt):
    import mujoco as mj
    su = proto.setup(SCN, 0, gates=GATES, options={**OPTIONS, "timestep_s": dt}, model_edit=_weightless)
    su.data.qvel[:] = 0.0
    proto.simulate(su, proto.make_driver(simrun.load_controller({"name": "zero_torque"}), su, {}), duration_s=0.2,
                   shove=proto.Shove(0.01, 0.1, 30.0, 0.2))
    mj.mj_forward(su.derived.model, su.data)
    mj.mj_subtreeVel(su.derived.model, su.data)
    th = math.radians(30.0)
    return su.data.subtree_linvel[0] - [0.2 * math.cos(th), 0.2 * math.sin(th), 0.0]


def test_the_shove_changes_momentum_by_mass_times_delta_v_and_acts_at_the_pelvis_origin():
    import mujoco as mj
    zero = simrun.load_controller({"name": "zero_torque"})
    shove = proto.Shove(0.01, 0.1, 30.0, 0.2)
    runs = {}
    for how in ("harness", "applyFT", "at_com"):
        su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS, model_edit=_weightless)
        m, d = su.derived.model, su.data
        d.qvel[:] = 0.0
        mass = float(m.body_mass.sum())
        pelvis = simrun._body_id(m, "pelvis")
        k0, k1 = shove.steps(DT)
        f = shove.force(mass)

        def disturb(k, model, data, how=how):
            if how != "harness" and k0 <= k < k1:
                if how == "applyFT":    # MuJoCo's own way of applying a force at a point, into qfrc_applied after the controller wrote it
                    mj.mj_applyFT(model, data, f, np.zeros(3), data.xpos[pelvis].copy(), pelvis, data.qfrc_applied)
                else:
                    data.xfrc_applied[pelvis, :3] = f
        drv = proto.make_driver(zero, su, {})
        sim = proto.simulate(su, drv, duration_s=0.2, shove=shove if how == "harness" else None, disturb=disturb)
        mj.mj_forward(m, d)
        mj.mj_subtreeVel(m, d)
        runs[how] = (d.subtree_linvel[0].copy(), d.qvel.copy(), sim)
    v = runs["harness"][0]
    th = math.radians(30.0)
    err = v - [0.2 * math.cos(th), 0.2 * math.sin(th), 0.0]
    # Not exact: semi-implicit Euler conserves the momentum of a body that changes shape and turns only to first order in dt (measured
    # 1.1e-4 m/s at 0.25 ms, 5.6e-5 at 0.125 ms; the statue, which does not change shape, 3.5e-8). So: within 0.2 % of the 0.2 m/s,
    # and the error halves with the step (0.4 to 0.6 of it), which an error in the shove's impulse or direction would not do.
    assert np.linalg.norm(err) < 0.002 * 0.2
    assert 0.4 < np.linalg.norm(_shove_error(DT / 2)) / np.linalg.norm(err) < 0.6
    # the torque term: the same motion as MuJoCo's own force at the pelvis origin (1e-9 rad/s or m/s, round-off), and a clearly
    # different one when the force acts at the pelvis's centre of mass instead (so the check can tell them apart)
    assert np.max(np.abs(runs["harness"][1] - runs["applyFT"][1])) < 1e-9
    assert np.max(np.abs(runs["harness"][1] - runs["at_com"][1])) > 1e-3
    tr = runs["harness"][2].trace
    assert np.count_nonzero(tr["shove_n"][:, 0]) == int(round(0.1 / DT))


def test_trunk_pitch_is_the_forward_lean_in_the_pelvis_heading_whatever_the_heading():
    import mujoco as mj
    out = {}
    for yaw in (0.0, 90.0, -135.0):
        for lean in (0.0, 10.0):
            su = statue(model_edit=_weightless)
            m, d = su.derived.model, su.data
            r = proto._root_qposadr(m)
            q = np.zeros(4)      # the root turned to the heading, then pitched about its own lateral axis (+y: the z axis tips to +x)
            mj.mju_mulQuat(q, proto._quat_axis_angle([0, 0, 1], math.radians(yaw)), proto._quat_axis_angle([0, 1, 0], math.radians(lean)))
            d.qpos[r + 3:r + 7] = q
            mj.mj_forward(m, d)
            rec = proto.Recorder(m, d, 1, [])
            rec.pre(0, d, 0.0)
            out[yaw, lean] = (rec.tr["trunk_pitch"][0], rec.tr["pelvis_yaw"][0])
    for yaw in (0.0, 90.0, -135.0):
        # the thorax leans back from the pelvis in the design pose; a 10 deg forward pitch of the whole body adds exactly 10 deg
        assert math.degrees(out[yaw, 10.0][0] - out[yaw, 0.0][0]) == pytest.approx(10.0, abs=1e-9)
        assert out[yaw, 0.0][0] == pytest.approx(out[0.0, 0.0][0], abs=1e-12)
        assert math.degrees(out[yaw, 0.0][1]) == pytest.approx(yaw, abs=1e-9)


def test_every_trace_key_of_the_metrics_docstring_is_filled_with_its_shape():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    drv = proto.make_driver(simrun.load_controller(SCN["controller"]), su, SCN["params"])
    tr = proto.simulate(su, drv, duration_s=0.05, fall=GATES["common"]["fall"]).trace
    n, nj = len(tr["t"]), len(tr["joints"])
    shapes = {"t": (n,), "pelvis_z": (n,), "trunk_cos_tilt": (n,), "other_floor": (n,), "com_xy": (n, 2), "com_vel_xy": (n, 2), "pelvis_xy": (n, 2),
              "pelvis_yaw": (n,), "trunk_pitch": (n,), "leg_leg": (n,), "arm_body": (n,), "q": (n, nj), "qd": (n, nj), "tau": (n, nj)}
    for k, s in shapes.items():
        assert np.shape(tr[k]) == s, k
    assert n == steps(0.05) and np.allclose(np.diff(tr["t"]), DT)
    assert isinstance(tr["weight_n"], float) and isinstance(tr["pelvis_z0"], float) and tr["pelvis_z0"] == pytest.approx(tr["pelvis_z"][0], abs=1e-4)
    assert set(tr["joint_range"]) <= set(tr["joints"]) and "toe_right" in tr["joints"] and "tj_fe" not in tr["joints"]
    for s in proto.SIDES:
        f = tr["feet"][s]
        for k, sh in {"fz": (n,), "cop_sole": (n, 2), "corner_z": (n, 4), "low_z": (n,), "centre_xy": (n, 2), "slip_vel_xy": (n, 2), "yaw": (n,), "roll": (n,)}.items():
            assert np.shape(f[k]) == sh, (s, k)
        assert np.shape(f["sole_rect"]) == (4,)
        loaded = f["fz"] > 0
        assert np.all(f["low_z"] <= f["corner_z"].min(axis=1) + 1e-12) and np.abs(f["low_z"]).max() < 0.003     # foot and toe boxes
        assert np.all(f["low_z"][loaded] <= 0.0)                      # a foot that carries load is in the floor
        assert np.all(loaded[steps(0.02):]) and np.all(np.isfinite(f["cop_sole"][loaded])) and np.all(np.isnan(f["cop_sole"][~loaded]))
    assert tr["feet"]["right"]["centre_xy"][0, 1] < 0 < tr["feet"]["left"]["centre_xy"][0, 1]       # right foot on the right (-y)
    assert all(f["ok"] for f in pm.apply_rules(tr, GATES, ["fall", "leg_self_contact"]))


# ------------------------------------------------------------------------------ the controller contract

def _spy(rate_steps=4, out_scale=1e-6):
    calls = []
    m = types.ModuleType("spy")
    m.CONTRACT, m.VERSION = "proto/1", "test"

    def reset(model, params):
        model.opt.timestep = 1.0                     # a private copy: the harness must not see this
        m.n = len(params["actuated"])
        m.params = params
        return {"rate_hz": 1.0 / (rate_steps * params["dt"])}

    def act(obs):
        calls.append({k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in obs.items()} | {"_keys": sorted(obs)})
        obs["qpos"][:] = 1e6                         # vandalism: must not reach the simulation
        obs["foot_force"]["right"][:] = 1e6
        return np.full(m.n, out_scale * len(calls))
    m.reset, m.act, m.calls = reset, act, calls
    return m


def test_obs_has_exactly_the_allowed_keys_and_holds_copies_and_act_runs_at_the_declared_rate_with_its_output_held():
    spy = _spy()
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    drv = proto.make_driver(spy, su, {"gain": 1.0})
    sim = proto.simulate(su, drv, duration_s=steps(0.01) * DT, command=None)
    tr = sim.trace
    n = len(tr["t"])
    assert su.derived.model.opt.timestep == DT and spy.params["dt"] == DT and spy.params["gain"] == 1.0
    assert spy.params["actuated"] == su.actuated
    assert len(spy.calls) == math.ceil(n / 4) and [c["t"] for c in spy.calls] == pytest.approx([4 * i * DT for i in range(len(spy.calls))])
    c0 = spy.calls[0]
    # "arms": the wanted arm angles as they are now, an input Joe added for M6 (2026-12-23); {} when no arm is commanded
    assert c0["_keys"] == ["arms", "command", "foot_force", "qpos", "qvel", "t"] and c0["command"] == (0.0, 0.0, 0.0) and c0["arms"] == {}
    assert set(c0["foot_force"]) == {"right", "left"} and all(np.shape(v) == (3,) for v in c0["foot_force"].values())
    assert np.all(np.isfinite(tr["q"])) and np.max(np.abs(tr["q"])) < 4.0           # the 1e6 written into obs never arrived
    act_cols = [tr["joints"].index(j) for j in su.actuated]
    toe_cols = [tr["joints"].index(j) for j in su.passive]
    for k in range(n):
        assert np.all(tr["tau"][k, act_cols] == pytest.approx(1e-6 * (k // 4 + 1))), k   # held between calls
    assert np.all(tr["tau"][:, toe_cols] == 0.0) and np.all(su.data.qfrc_applied[:6] == 0.0)
    # foot_force is the latest solved step's: the initial state's at the first call, then row k - 1's
    qadr = [h["qpos"] for h in simrun._hinges(su.derived.model)]
    for i, c in enumerate(spy.calls[1:], 1):
        k = 4 * i
        assert np.allclose(c["foot_force"]["left"], tr["feet"]["left"]["force"][k - 1])
        assert np.array_equal(c["qpos"][qadr], tr["q"][k])          # the state of the step the call is made in
    assert all(np.all(np.isfinite(v)) for v in c0["foot_force"].values())


def test_the_delay_applies_each_output_that_many_steps_later():
    spy = _spy(rate_steps=2)
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    drv = proto.make_driver(spy, su, {}, delay_s=6 * DT)
    tr = proto.simulate(su, drv, duration_s=20 * DT).trace
    col = tr["joints"].index(su.actuated[0])
    for k in range(20):
        want = 0.0 if k < 6 else 1e-6 * ((k - 6) // 2 + 1)
        assert tr["tau"][k, col] == pytest.approx(want, abs=1e-15), k


def test_a_rate_that_is_not_a_whole_number_of_steps_and_a_wrong_output_length_are_refused():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    bad = _spy()
    bad.reset = lambda model, params: {"rate_hz": 1.0 / (2.5 * params["dt"])}
    with pytest.raises(proto.ProtoError):
        proto.make_driver(bad, su, {})
    short = _spy()
    short.act = lambda obs: np.zeros(3)
    drv = proto.make_driver(short, su, {})
    with pytest.raises(proto.ProtoError):
        proto.simulate(su, drv, duration_s=2 * DT)


def test_a_legacy_controller_runs_unchanged_every_step():
    su = proto.setup(SCN, 0, gates=GATES, options=OPTIONS)
    pd = simrun.load_controller(SCN["controller"])
    drv = proto.make_driver(pd, su, SCN["params"])
    assert not proto.is_contract(pd) and drv.rate_hz == pytest.approx(1.0 / DT)
    tr = proto.simulate(su, drv, duration_s=0.02).trace
    j = tr["joints"].index("knee_right")
    assert np.any(tr["tau"][:, j] != 0.0)
    with pytest.raises(proto.ProtoError):
        proto.make_driver(pd, su, SCN["params"], delay_s=DT)


def test_the_same_case_and_seed_twice_give_identical_traces_and_other_seeds_differ():
    case = {"id": "x", "milestone": "harness", "kind": "stand", "held_out": False, "duration_s": 0.1}
    a, b, c = (proto.run_case(case, s, SCN, gates=GATES, options=OPTIONS)["trace"] for s in (0, 0, 1))

    def flat(tr):
        out = {k: v for k, v in tr.items() if isinstance(v, np.ndarray)}
        out.update({f"{s}.{k}": v for s in proto.SIDES for k, v in tr["feet"][s].items()})
        return out
    fa, fb, fc = flat(a), flat(b), flat(c)
    assert all(np.array_equal(fa[k], fb[k], equal_nan=True) for k in fa)
    assert not np.array_equal(fa["q"], fc["q"])


# ------------------------------------------------------------------------------ shoves, commands and cases

def test_the_polar_ellipse_limit_at_0_45_and_90_degrees():
    a, b = 0.15, 0.20
    assert proto.ellipse_limit(0, a, b) == pytest.approx(a) and proto.ellipse_limit(90, a, b) == pytest.approx(b)
    assert proto.ellipse_limit(180, a, b) == pytest.approx(a) and proto.ellipse_limit(270, a, b) == pytest.approx(b)
    assert proto.ellipse_limit(45, a, b) == pytest.approx(a * b * math.sqrt(2) / math.sqrt(a * a + b * b))
    s = proto.Shove(5.0, 0.1, 90.0, 0.2)
    assert s.force(10.0) == pytest.approx([0.0, 20.0, 0.0], abs=1e-12)        # 90 deg is to her left (+y)


def test_the_published_cases_of_every_gate_are_built_from_gates_yaml():
    stand = proto.gate_cases(GATES, "stand")
    assert [c["id"] for c in stand][:3] == ["quiet", "push-000-0p50", "push-000-1p00"] and len(stand) == 17
    p = {c["id"]: c for c in stand}
    assert p["push-090-1p00"]["push"]["delta_v_mps"] == pytest.approx(0.20) and p["push-180-0p50"]["push"]["delta_v_mps"] == pytest.approx(0.075)
    assert p["push-045-1p00"]["duration_s"] == pytest.approx(5 + 3 + 1) and p["quiet"]["duration_s"] == 60
    step = {c["id"]: c for c in proto.gate_cases(GATES, "step")}
    assert len(step) == 16 and step["push-000-1p00"]["push"]["delta_v_mps"] == pytest.approx(0.5) and step["push-000-1p00"]["duration_s"] == pytest.approx(11.0)
    assert [c["id"] for c in proto.gate_cases(GATES, "harness")] == ["stand-10s"]
    w = proto.gate_cases(GATES, "walk-0p5")
    assert [c["id"] for c in w] == ["walk-0p5"] and w[0]["band_mps"] == [0.45, 0.55]


def test_held_out_cases_change_with_the_seed_and_lie_inside_the_stated_ranges():
    def held(seed, gate):
        return [c for c in proto.gate_cases(GATES, gate, seed) if c["held_out"]]
    a, b, a2 = held("a38f4721", "stand"), held("0badcafe", "stand"), held("a38f4721", "stand")
    assert len(a) == 8 and a == a2 and a != b
    for c in a + b:
        p = c["push"]
        assert 0 <= p["direction_deg"] <= 360 and 0.5 <= p["fraction"] <= 1.0 and 5 <= p["onset_s"] <= 8
        assert p["delta_v_mps"] == pytest.approx(p["fraction"] * proto.ellipse_limit(p["direction_deg"], 0.15, 0.20))
        assert c["duration_s"] == pytest.approx(p["onset_s"] + 3 + 1)
    for c in held("a38f4721", "step"):
        assert 0.7 <= c["push"]["fraction"] <= 1.0 and c["duration_s"] == pytest.approx(c["push"]["onset_s"] + 6)
    hw, hw2 = held("a38f4721", "walk-0p5"), held("0badcafe", "walk-0p5")
    v = hw[0]["command"]["speed_mps"]
    assert 0.25 <= v <= 0.5 and hw[0]["command"]["distance_m"] == 6 and hw[0]["band_mps"] == pytest.approx([0.9 * v, 1.1 * v]) and hw != hw2


def test_the_command_stands_ramps_holds_until_the_distance_ramps_down_and_stands():
    block = GATES["gates"]["walk-0p5"]["command"]
    cmd = proto.Command(block)
    dt, x, t, log = 0.01, 0.0, 0.0, []
    while cmd.outcome is None and t < 100:
        v = cmd(t, x)[0]
        log.append((t, v, x))
        x += v * dt                       # a perfect follower
        t += dt
    log = np.array(log)
    assert cmd.outcome == "completed"
    assert np.all(log[log[:, 0] < 2.0 - 1e-9, 1] == 0.0)
    assert log[np.argmin(np.abs(log[:, 0] - 3.0)), 1] == pytest.approx(0.25, abs=1e-6)     # 1 s into the ramp at 0.25 m/s^2
    down = log[np.argmax(log[:, 2] >= 10.0), 0]
    assert np.all(log[(log[:, 0] > 4.0) & (log[:, 0] < down - 1e-9), 1] == pytest.approx(0.5))
    assert log[-1, 0] == pytest.approx(down + 0.5 / 0.25 + 3.0, abs=0.011) and log[-1, 1] == 0.0
    assert proto.Command(block)(10.0, 0.0) == (0.5, 0.0, 0.0)


def test_the_command_times_out_when_the_pelvis_never_gets_there():
    cmd = proto.Command(GATES["gates"]["walk-0p5"]["command"])
    t = 0.0
    while cmd.outcome is None:
        cmd(t, 0.0)
        t += 0.01
    assert cmd.outcome == "timeout" and t == pytest.approx(2.0 + 3 * 10 / 0.5, abs=0.021)     # two 0.01 s ticks of float round-off


def test_the_turning_gate_is_two_circles_and_an_out_and_back_each_way():
    cases = {c["id"]: c for c in proto.gate_cases(GATES, "turn")}
    assert list(cases) == ["circle-left", "circle-right", "out-and-back-left", "out-and-back-right"]
    assert all(c["kind"] == "turn" and not c["held_out"] for c in cases.values())
    assert proto.gate_cases(GATES, "turn", "a38f4721") == list(cases.values())            # gates.yaml names no unseen case for it


@pytest.mark.parametrize("case_id, sign", [("circle-left", 1), ("circle-right", -1), ("out-and-back-left", 1), ("out-and-back-right", -1)])
def test_a_perfect_follower_of_a_turning_command_passes_every_turning_measure(case_id, sign):
    case = {c["id"]: c for c in proto.gate_cases(GATES, "turn")}[case_id]
    cmd = proto.TurnCommand(case["turn"])
    dt = 0.005
    x, y, yaw, rows = 0.0, 0.0, 0.0, []
    for k in range(int(cmd.max_duration_s() / dt)):
        v, side, w = cmd(k * dt, x)
        assert side == 0.0
        rows.append((k * dt, x, y, yaw, v, w))
        if cmd.outcome:
            break
        x, y, yaw = x + v * math.cos(yaw) * dt, y + v * math.sin(yaw) * dt, yaw + w * dt
    r = np.array(rows)
    assert cmd.outcome == "completed" and r[-1, 0] < cmd.max_duration_s()
    assert np.all(r[r[:, 0] < 2.0 - 1e-9, 4:] == 0.0) and np.abs(r[:, 4]).max() == pytest.approx(0.5)
    if case_id.startswith("circle"):
        moving = r[:, 4] > 0.0
        assert np.allclose(r[moving, 5] / r[moving, 4], sign * 1.0)                       # 0.5 rad/s at 0.5 m/s: 1 m, also in the ramps
        assert math.degrees(yaw) == pytest.approx(sign * 360.0, abs=0.5)
    else:
        assert np.all((r[:, 4] == 0.0) | (r[:, 5] == 0.0))                                # she turns on the spot
        assert math.degrees(yaw) == pytest.approx(sign * 180.0, abs=0.5) and r[:, 1].max() == pytest.approx(5.0, abs=0.01)
    trace = {"t": r[:, 0], "pelvis_xy": r[:, 1:3], "pelvis_yaw": r[:, 3]}
    gating, _ = proto.measures(trace, case, GATES)
    want = ({"circle_radius", "heading_change"} if case_id.startswith("circle") else
            {"leg_length", "turn_time", "turn_drift", "final_position", "final_heading"})
    assert {f["metric"] for f in gating} == want and all(f["ok"] for f in gating), gating
    trace["pelvis_yaw"] = -r[:, 3]                                                        # turned the wrong way round
    wrong = proto.measures(trace, case, GATES)[0]
    assert not all(f["ok"] for f in wrong)
    assert all(protoresult.finding_ok(f) == f["ok"] for f in gating + wrong)              # the result file is judged again from its values
    assert proto.walking_rules_from_s(case) == 2.0


def test_walk_measures_work_on_a_synthetic_walk():
    tr = pp.clean_walk(speed=0.5, steps=28)
    case = proto.gate_cases(GATES, "walk-0p5")[0]
    gating, report = proto.measures(tr, case, GATES)
    by = {f["metric"]: f for f in gating}
    assert by["mean_speed"]["ok"] and by["mean_speed"]["value"] == pytest.approx(0.5)
    assert by["lateral_deviation"]["ok"] and by["final_heading"]["ok"]
    assert report[0]["metric"] == "cadence" and report[0]["value"] == pytest.approx(80.0) and report[0]["ok"]
    m4 = {"id": "walk-1p4", "milestone": "walk-1p4", "kind": "walk", "held_out": False, "command": GATES["gates"]["walk-1p4"]["command"], "band_mps": [1.33, 1.47]}
    fast = pp.clean_walk(speed=1.4, step_s=60 / 127.0, steps=70)
    gating, _ = proto.measures(fast, m4, GATES, sim_section_from=1.0)
    by = {f["metric"]: f for f in gating}
    assert by["mean_speed"]["value"] == pytest.approx(1.4) and by["cadence"]["value"] == pytest.approx(127.0, abs=0.5) and by["cadence"]["ok"]
    assert by["trunk_pitch_swing"]["ok"]


def test_the_step_gate_measures_and_its_must_step_report():
    tr = pp.clean_stand(12.0)
    case = {c["id"]: c for c in proto.gate_cases(GATES, "step")}["push-000-1p00"]
    gating, report = proto.measures(tr, case, GATES)
    assert {f["metric"] for f in gating} == {"rest_speed", "rest_both_feet", "steps"}
    assert report[0]["metric"] == "must_step" and "finding" in report[0]["detail"]


def test_case_findings_add_divergence_and_keep_arm_contacts_report_only():
    tr = pp.clean_stand(2.0)
    case = {"id": "x", "milestone": "harness", "kind": "stand", "held_out": False, "duration_s": 2.0}
    f, rep = proto.case_findings(tr, case, GATES, "diverged")
    assert [x["metric"] for x in f] == ["fall", "diverged"] and not f[1]["ok"]
    assert "arm_body_contact" in {x["metric"] for x in rep} and "torque_sanity" in {x["metric"] for x in rep}


# ------------------------------------------------------------------------------ fy view --replay

def test_a_replay_file_loads_against_the_model_and_frames_step_with_time():
    import mujoco as mj
    model = mj.MjModel.from_xml_path(str(simrun.MODEL_FILE))
    t = np.arange(0, 1.0, 0.01)
    q = np.tile(model.qpos0, (len(t), 1)).astype(np.float32)
    q[:, 2] = 1.0 + t
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "r.npz"
        np.savez_compressed(path, t=t, qpos=q, qpos_names=np.array(simrun.qpos_names(model)))
        tt, qq = viewscenario.load_replay(path, model)
        assert qq.shape == (100, 40)
        np.savez_compressed(path, t=t, qpos=q[:, :39], qpos_names=np.array(simrun.qpos_names(model))[:39])
        with pytest.raises(viewscenario.ReplayError):
            viewscenario.load_replay(path, model)
    assert viewscenario.frame_at(tt, -1.0) == 0 and viewscenario.frame_at(tt, 0.5) == 50 and viewscenario.frame_at(tt, 0.505) == 50
    assert viewscenario.frame_at(tt, 9.0) == 99
    d = mj.MjData(model)
    viewscenario.show_frame(model, d, qq[50])
    assert d.qpos[2] == pytest.approx(1.5, abs=1e-6) and d.xpos[1][2] == pytest.approx(1.5, abs=1e-6)


@pytest.mark.parametrize("onset", [5.0, 5.036823, 5.37883, 5.923874, 7.99999])
def test_a_run_covers_its_whole_duration_even_when_the_onset_is_off_the_timestep_grid(onset):
    """Found at M2: a held-out onset off the 0.25 ms grid made round(duration / dt) steps end up to half a step short of the
    rest window's end, and the step gate failed every held-out case with "the run ends before the rest window does"."""
    dt = 0.00025
    gates = proto.load_gates()
    duration = proto.run_length_s(gates, "step", onset)
    n = proto.step_count(duration, dt)
    assert n * dt >= duration - 1e-9 and (n - 1) * dt < duration - 1e-9
    assert proto.step_count(12.0, dt) == 48000                  # a duration on the grid: exactly its steps


# ------------------------------------------------------------------------------ M6: carrying

def test_the_carrying_gate_is_two_held_poses_and_a_walk():
    cases = {c["id"]: c for c in proto.gate_cases(GATES, "payload")}
    assert {k: c["kind"] for k, c in cases.items()} == {"hold-both-forward": "hold", "hold-right-side": "hold", "walk-both-forward": "walk"}
    assert cases["hold-both-forward"]["arms"]["target_deg"] == {"shoulder_fe_right": 90.0, "shoulder_fe_left": 90.0}
    assert cases["hold-right-side"]["arms"]["target_deg"] == {"shoulder_aa_right": -90.0}
    assert all(c["arms"]["kg"] == 1.0 for c in cases.values()) and cases["hold-right-side"]["duration_s"] == 2 + 2 + 30 + 2 + 3
    assert cases["walk-both-forward"]["arms"]["hold_s"] is None              # carried to the end of the walk
    assert proto.gate_cases(GATES, "payload", "a38f4721") == list(cases.values())


def test_the_arm_command_names_the_whole_arm_and_rises_holds_and_returns_without_a_jump():
    arms = {c["id"]: c["arms"] for c in proto.gate_cases(GATES, "payload")}
    start = {f"{j}_{s}": 0.1 for j in proto.ARM_JOINTS for s in ("right", "left")}
    cmd = proto.ArmCommand(arms["hold-right-side"], start)
    assert set(cmd(0.0)) == {f"{j}_right" for j in proto.ARM_JOINTS}         # the empty arm gets no command
    t = np.arange(0.0, 39.0, 0.002)
    q = np.array([cmd(x)["shoulder_aa_right"] for x in t])
    assert np.all(q[t <= 2.0] == 0.1) and q[-1] == pytest.approx(0.1) and np.allclose(q[(t >= 4.0) & (t <= 34.0)], -0.5 * math.pi)
    v = np.gradient(q, t)
    assert np.abs(np.diff(v)).max() / 0.002 < 6.0                            # a quintic's acceleration: 5.77 x 1.67 rad / (2 s)^2 = 2.4
    assert cmd(20.0)["elbow_right"] == 0.1
    walk = proto.ArmCommand(arms["walk-both-forward"], start)
    assert len(walk(0.0)) == 8 and walk(500.0)["shoulder_fe_left"] == pytest.approx(0.5 * math.pi)


def test_the_weights_are_in_the_plant_and_not_in_the_controllers_model():
    spy, told = _spy(), []
    reset = spy.reset
    spy.reset = lambda model, params: (told.append(model), reset(model, params))[1]
    case = {**[c for c in proto.gate_cases(GATES, "payload") if c["id"] == "hold-right-side"][0], "duration_s": 0.01}
    r = proto.run_case(case, 0, SCN, gates=GATES, options=OPTIONS, controller=spy)
    plant, told = r["setup"].derived.model, told[0]
    hand = plant.body("hand_right").id
    more = plant.body_mass - told.body_mass
    assert more[hand] == pytest.approx(1.0) and np.count_nonzero(more) == 1
    assert plant.body_subtreemass[0] == pytest.approx(plant.body_mass.sum())
    # she is told the arm's angles and nothing else about the hand
    assert set(spy.calls[0]["arms"]) == {f"{j}_right" for j in proto.ARM_JOINTS}
    assert spy.calls[0]["_keys"] == ["arms", "command", "foot_force", "qpos", "qvel", "t"]
