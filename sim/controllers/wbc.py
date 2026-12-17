"""
wbc: a whole-body balance controller for the controller prototype (controller prototype brief 1), contract proto/1.

Every control step (params.rate_hz, torque held in between):
  1. The private model (a copy of the derived model reset() is handed) is put in the observed state (qpos, qvel); the
     mass matrix, the bias forces, the centre of mass and the Jacobians come from it (wbc_model.py).
  2. The support plan says which feet carry load. M1 has one plan: both feet, always (no sensing, no timing). M2 replaces
     SupportPlan with a footstep planner; the QP already takes a foot that is not in support (its rows become a swing task).
  3. The capture-point law (wbc_balance.py) turns the centre of mass's position and speed into a desired centre of pressure,
     clipped into the support polygon shrunk by a margin, and the horizontal centre-of-mass acceleration that goes with it.
  4. The whole-body QP (wbc_qp.py) finds joint accelerations and the floor forces at each foot's inset sole corners: the
     floating-base dynamics, still support feet, friction cones, unilateral contact, the centre of pressure inside the
     inset corners and the torque ceilings are constraints; the centre of mass, the pelvis and thorax orientation and the
     posture are weighted tasks. The torques of the actuated joints follow from inverse dynamics, M qdd + h - J_c^T f.
  5. The torques are scaled by the share of body weight the floor is sensed to carry (foot_force), saturating at
     params.torque_load_full_share: the run starts with the soles touching an unloaded soft floor, and full ankle torque on a
     foot the floor does not yet hold rocks it onto its toes (3.6 mm heel lift and 7 mm toe sink in the first 15 ms without it).
     Standing and shoved, the floor carries all of her weight and the scale is 1.

Inputs are the contract's obs only (t, qpos, qvel, foot_force, command); every gain and weight is in the scenario's params.
The references (posture, pelvis and thorax orientation, standing height, where over the feet to stand) are taken from the
first observation and the feet's position then, plus the params' offsets. The torque ceilings are params too (copied from
gates.yaml common.torque_sanity_nm, which the brief lets the controller know).

Helpers are loaded from this file's directory by path (the harness loads controllers by path, not as a package).
"""
from __future__ import annotations

import importlib.util
import math
import sys
import time
from pathlib import Path

import numpy as np

CONTRACT = "proto/1"
VERSION = "1"
HERE = Path(__file__).resolve().parent


def _helper(name):
    key = f"freyja_controller_{name}"
    if key in sys.modules:
        return sys.modules[key]
    spec = importlib.util.spec_from_file_location(key, HERE / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[key] = mod
    spec.loader.exec_module(mod)
    return mod


wbc_model = _helper("wbc_model")
wbc_balance = _helper("wbc_balance")
wbc_qp = _helper("wbc_qp")
SIDES = wbc_model.SIDES


def _base(name: str) -> str:
    for s in SIDES:
        if name.endswith("_" + s):
            return name[: -len(s) - 1]
    return name


def rotvec(R) -> np.ndarray:
    """The rotation vector of a rotation matrix (axis times angle)."""
    c = max(-1.0, min(1.0, (np.trace(R) - 1.0) / 2.0))
    a = math.acos(c)
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]])
    if a < 1e-9:
        return 0.5 * v
    return v * (a / (2.0 * math.sin(a)))


class SupportPlan:
    """Which feet carry load. M1: both, at every instant."""

    def support(self, t, obs) -> dict:
        return {s: True for s in SIDES}


class Controller:
    def __init__(self, model, params):
        p = dict(params)
        self.p = p
        self.dt = float(p["dt"])
        self.rate_hz = float(p["rate_hz"])
        self.robot = r = wbc_model.Robot(model, p["actuated"])
        limits = p["torque_limit_nm"]
        scale = float(p.get("torque_limit_use", 1.0))
        self.tau_max = np.array([float(limits[_base(n)]) * scale for n in r.actuated])
        self.inset = float(p["contact_inset_m"])
        self.front_inset = float(p.get("contact_front_inset_m", self.inset))
        self.n_points = 4 * len(SIDES)
        self.qp = wbc_qp.WholeBodyQP(r.nv, self.n_points, len(SIDES), r.act_dofs, self.tau_max, mu=p["friction_mu"], fz_min=p["fz_min_n"],
                                     fz_max=p["fz_max_n"], force_scale=r.mass * r.g / self.n_points, reg_qdd=p["reg_qdd"], reg_f=p["reg_force"],
                                     osqp_settings=dict(p.get("osqp", {})))
        self.balance = wbc_balance.DCMBalance(p, r.g)
        self.plan = SupportPlan()
        self.ref = None
        self.calls = 0
        self.solve_s = []
        self.act_s = []
        self.last = {}

    # ---------------------------------------------------------------- references, from the first observation
    def _references(self):
        r, p = self.robot, self.p
        centres = {s: r.sole_frame(s) for s in SIDES}
        mid = np.mean([centres[s][0] for s in SIDES], axis=0)
        fwd = np.mean([centres[s][1][:, 0] for s in SIDES], axis=0)
        fwd[2] = 0.0
        fwd /= np.linalg.norm(fwd)
        left = np.array([-fwd[1], fwd[0], 0.0])
        com = r.com()
        xy = mid[:2] + float(p.get("stand_com_forward_m", 0.0)) * fwd[:2] + float(p.get("stand_com_left_m", 0.0)) * left[:2]
        q0 = r.qpos[r.hinge_qadr].copy()
        for name, deg in (p.get("posture_offset_deg") or {}).items():
            for i, n in enumerate(r.hinge_names):
                if n == name or _base(n) == name:
                    q0[i] += math.radians(float(deg))
        self.ref = {"com": np.array([xy[0], xy[1], com[2] + float(p.get("stand_com_height_change_m", 0.0))]),
                    "floor_z": float(np.mean([centres[s][0][2] for s in SIDES])),
                    "R": {b: r.body_rot(r.body[b]) for b in ("pelvis", "thorax")}, "q": q0,
                    "foot": {s: (centres[s][0].copy(), centres[s][1].copy()) for s in SIDES}}

    # ---------------------------------------------------------------- one control step
    def act(self, obs) -> np.ndarray:
        t0 = time.perf_counter()
        r, p = self.robot, self.p
        r.update(obs["qpos"], obs["qvel"])
        if self.ref is None:
            self._references()
        ref = self.ref
        support = self.plan.support(obs["t"], obs)
        qd = r.qvel
        # contact points and the feet's equality rows (or swing tasks)
        Jc = np.zeros((3 * self.n_points, r.nv))
        sup_pts = np.zeros(self.n_points, dtype=bool)
        foot_eq, tasks, hull_pts = [], [], []
        for i, s in enumerate(SIDES):
            pts = r.sole_points(s, self.inset, self.front_inset)
            for k in range(4):
                Jc[3 * (4 * i + k):3 * (4 * i + k) + 3] = r.jac_point(r.foot[s], pts[k])[0]
                sup_pts[4 * i + k] = support[s]
            c, _ = r.sole_frame(s)
            jp, jr = r.jac_point(r.foot[s], c)
            jdp, jdr = r.jacdot_point(r.foot[s], c)
            J6 = np.vstack([jp, jr])
            v6 = J6 @ qd
            if support[s]:
                foot_eq.append((J6, -np.vstack([jdp, jdr]) @ qd - float(p["foot_kd_per_s"]) * v6))
                hull_pts += list(r.sole_points(s, float(p["dcm_cop_margin_m"]))[:, :2])
            else:
                foot_eq.append(None)
                tasks.append((J6, -np.vstack([jdp, jdr]) @ qd - float(p["foot_kd_per_s"]) * v6, float(p["w_swing_foot"])))
        hull = wbc_balance.convex_hull(np.array(hull_pts))
        # centre of mass: capture-point law horizontally, a PD on the height
        com = r.com()
        Jcom = r.jac_com()
        vcom = Jcom @ qd
        a_xy = self.balance(com, vcom, ref["com"], hull, ref["floor_z"])
        a_z = float(p["com_z_kp"]) * (ref["com"][2] - com[2]) - float(p["com_z_kd"]) * vcom[2]
        tasks.append((Jcom[:2], a_xy, float(p["w_com_xy"])))
        tasks.append((Jcom[2:3], np.array([a_z]), float(p["w_com_z"])))
        # pelvis and thorax orientation
        for b in ("pelvis", "thorax"):
            bid = r.body[b]
            _, jr = r.jac_point(bid, r.body_pos(bid))
            err = rotvec(ref["R"][b] @ r.body_rot(bid).T)
            a = float(p[f"{b}_kp"]) * err - float(p[f"{b}_kd"]) * (jr @ qd)
            tasks.append((jr, a, float(p[f"w_{b}"])))
        # posture of every hinge
        S = np.zeros((len(r.hinge_dofs), r.nv))
        S[np.arange(len(r.hinge_dofs)), r.hinge_dofs] = 1.0
        a_q = float(p["posture_kp"]) * (ref["q"] - r.qpos[r.hinge_qadr]) - float(p["posture_kd"]) * qd[r.hinge_dofs]
        tasks.append((S, a_q, float(p["w_posture"])))
        ts = time.perf_counter()
        res = self.qp.solve(r.M, r.h, Jc, tasks, foot_eq, sup_pts)
        self.solve_s.append(time.perf_counter() - ts)
        tau = np.clip(res["tau"][r.act_dofs], -self.tau_max, self.tau_max)
        # torque in proportion to the load the floor carries, up to load_full_share of body weight: the QP assumes supported
        # feet, and a foot the soft floor does not yet hold (the first milliseconds of a run) would be spun by the ankle torque
        full = float(p.get("torque_load_full_share", 0.0))
        if full > 0.0:
            share = sum(float(np.asarray(obs["foot_force"][s])[2]) for s in SIDES) / (r.mass * r.g)
            tau = tau * min(1.0, max(0.0, share / full))
        self.last = {"res": res, "balance": dict(self.balance.last), "com": com, "vcom": vcom}
        self.calls += 1
        self.act_s.append(time.perf_counter() - t0)
        return tau

    def stats(self) -> dict:
        s = np.array(self.solve_s) * 1e3 if self.solve_s else np.zeros(1)
        a = np.array(self.act_s) * 1e3 if self.act_s else np.zeros(1)
        return {"calls": self.calls, "qp_failures": self.qp.solver_fail, "qp_vars": self.qp.nx, "qp_constraints": self.qp.nc,
                "solve_ms_mean": float(s.mean()), "solve_ms_p99": float(np.percentile(s, 99)), "act_ms_mean": float(a.mean())}


_state = {"ctrl": None}


def reset(model, params):
    """proto/1: model is the harness's derived model (a copy, this controller's own), params the scenario's plus actuated and dt."""
    ctrl = Controller(model, params)
    _state["ctrl"] = ctrl
    period = ctrl.rate_hz * ctrl.dt
    if abs(1.0 / period - round(1.0 / period)) > 1e-6:
        raise ValueError(f"wbc: rate {ctrl.rate_hz} Hz does not divide the {ctrl.dt} s step")
    return {"rate_hz": ctrl.rate_hz}


def act(obs):
    return _state["ctrl"].act(obs)


def controller():
    """The live controller object (tests and diagnostics)."""
    return _state["ctrl"]
