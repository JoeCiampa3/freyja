"""
wbc: a whole-body balance controller for the controller prototype (controller prototype brief 1), contract proto/1.

Every control step (params.rate_hz, torque held in between):
  1. The private model (a copy of the derived model reset() is handed) is put in the observed state (qpos, qvel); the
     mass matrix, the bias forces, the centre of mass and the Jacobians come from it (wbc_model.py).
  2. The stepper (wbc_step.py, version 2) says which feet carry load. It steps only when the capture point leaves the feet's
     hull shrunk by the balance margin by more than params.step_trigger_m and is moving further out: it unloads the swing foot,
     lifts it (at the unload time, or as soon as the floor carries less than params.step_liftoff_n of it), swings it along a
     smooth path to the capture point predicted at touchdown (predicted again every update until params.step_retarget_until
     of the swing), senses the
     touchdown from foot_force and stands again on the new stance, up to params.step_max steps. Every other instant both feet
     are in support (M1's plan); the stand gate and the step gate run this same machine with the same parameters.
  3. The capture-point law (wbc_balance.py) turns the centre of mass's position and speed into a desired centre of pressure,
     clipped into the support polygon (the feet in support for balance) shrunk by a margin, and the horizontal centre-of-mass
     acceleration that goes with it. It aims at the stand point between the feet, or at the stance foot while stepping.
  4. The whole-body QP (wbc_qp.py) finds joint accelerations and the floor forces at each foot's inset sole corners: the
     floating-base dynamics, still support feet (each also turned back toward flat at params.foot_level_kp_per_s2 per radian:
     a lightly loaded foot otherwise rocks on its corners), friction cones, unilateral contact, the centre of pressure inside the
     inset corners, the torque ceilings and zero torque on the passive toes are constraints; the centre of mass, the pelvis and
     thorax orientation, the swing foot (position and flat orientation) and the posture are weighted tasks. A swing foot's
     contact forces are zero. Each actuated joint's acceleration is bounded so that it stays inside its range (a velocity
     damper): the model's straight knee is only 1.4 degrees from its limit, and a QP that does not know the limit asks the
     knee to hyperextend, which the simulator refuses by lifting the stance foot. The torques of the actuated joints follow from inverse dynamics, M qdd + h - J_c^T f.
  5. The torques are scaled by the floor load sensed (foot_force), saturating at params.torque_load_full_share, per foot,
     until the floor holds what it should: the ankle of a foot in support gets torque in proportion to the load it carries
     against the load the QP planned for it, until it first carries that (at the start of the run, and again after each
     touchdown: full ankle torque on a foot the floor does not yet hold rocks it onto its toes, 3.6 mm heel lift and 7 mm toe
     sink in the first 15 ms of a run without it); every other joint by the share of body weight the floor carries, until it
     first carries it all; a swing leg is never scaled (it carries nothing, by design). Each scale latches at 1: scaling a
     stance foot that the floor lags behind the plan at lift-off starves it of the ankle torque it needs to take the load
     (found at M2: the body then falls back onto the lifting foot).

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
VERSION = "2"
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
wbc_dual = _helper("wbc_dual")
wbc_qp = _helper("wbc_qp")
wbc_step = _helper("wbc_step")
wbc_walk = _helper("wbc_walk")
wbc_learn = _helper("wbc_learn")
wbc_ground = _helper("wbc_ground")
wbc_arms = _helper("wbc_arms")
wbc_rise = _helper("wbc_rise")
wbc_stairs = _helper("wbc_stairs")
SIDES = wbc_model.SIDES
LEG = ("hip_fe", "hip_aa", "hip_ier", "knee", "ankle_pdflex", "ankle_ie")
ANKLE = ("ankle_pdflex", "ankle_ie")
ARM = ("shoulder_fe", "shoulder_aa", "shoulder_ier", "elbow")


def _base(name: str) -> str:
    for s in SIDES:
        if name.endswith("_" + s):
            return name[: -len(s) - 1]
    return name


def rotvec(R) -> np.ndarray:
    """The rotation vector of a rotation matrix (axis times angle)."""
    (r00, r01, r02), (r10, r11, r12), (r20, r21, r22) = np.asarray(R).tolist()
    a = math.acos(max(-1.0, min(1.0, (r00 + r11 + r22 - 1.0) / 2.0)))
    k = 0.5 if a < 1e-9 else a / (2.0 * math.sin(a))
    return np.array([(r21 - r12) * k, (r02 - r20) * k, (r10 - r01) * k])


def rotmat(v) -> np.ndarray:
    """The rotation matrix of a rotation vector (Rodrigues)."""
    x, y, z = np.asarray(v, dtype=float).tolist()
    a = math.sqrt(x * x + y * y + z * z)
    if a < 1e-12:
        return np.eye(3)
    x, y, z = x / a, y / a, z / a
    s, c = math.sin(a), 1.0 - math.cos(a)
    return np.array([[1.0 - c * (y * y + z * z), c * x * y - s * z, c * x * z + s * y],
                     [c * x * y + s * z, 1.0 - c * (x * x + z * z), c * y * z - s * x],
                     [c * x * z - s * y, c * y * z + s * x, 1.0 - c * (x * x + y * y)]])


def foot_level_acc(R, kp) -> np.ndarray:
    """The angular acceleration (world, rad/s^2) that turns a foot with rotation R back to flat on a level floor at its own
    heading: kp times the tilt, about a horizontal axis only."""
    R = np.asarray(R, dtype=float)
    yaw = math.atan2(R[1, 0], R[0, 0])
    c, s = math.cos(yaw), math.sin(yaw)
    flat = np.array([[c, -s, 0.0], [s, c, 0.0], [0.0, 0.0, 1.0]])
    return float(kp) * rotvec(flat @ R.T)


class Controller:
    def __init__(self, model, params):
        p = dict(params)
        self.p = p
        # M4: what a walk changes (walk_overrides); standing and the catch steps keep the scenario's own values
        self.p_stand, self.p_walk = p, {**p, **dict(p.get("walk_overrides") or {})}
        # which of the two is in use, changed only when she starts or stops walking
        self._walk_set = False
        self._extend = None
        self._walk_torque = None                                  # _torque_ceiling's last answer, and what it was for
        self._low = None                                          # the swing foot's lowest point's path (_low_path)
        self.dt = float(p["dt"])
        self.rate_hz = float(p["rate_hz"])
        self.robot = r = wbc_model.Robot(model, p["actuated"])
        limits = p["torque_limit_nm"]
        scale = float(p.get("torque_limit_use", 1.0))
        self.tau_full = self.tau_max = np.array([float(limits[_base(n)]) * scale for n in r.actuated])
        # how fast and how hard each arm may move (wbc_arms), only with arm_limits
        self.arm_limits = wbc_arms.ArmLimits(p["arm_limits"], r) if p.get("arm_limits") else None
        self.arm_freed = 0                                       # control steps solved without the arms' speed rows (_solve)
        self.inset = float(p["contact_inset_m"])
        self.front_inset = float(p.get("contact_front_inset_m", self.inset))
        self.single_inset = float(p.get("contact_single_inset_m", self.inset))
        self.n_points = 4 * len(SIDES)
        self.qp = wbc_qp.WholeBodyQP(r.nv, self.n_points, len(SIDES), r.act_dofs, self.tau_max, mu=p["friction_mu"], fz_min=p["fz_min_n"],
                                     fz_max=p["fz_max_n"], force_scale=r.mass * r.g / self.n_points, reg_qdd=p["reg_qdd"], reg_f=p["reg_force"],
                                     osqp_settings=dict(p.get("osqp", {})), passive_dofs=r.passive_dofs,
                                     n_extra=self.arm_limits.n_rows if self.arm_limits is not None else 0,
                                     dual={"osqp": None, "dual": wbc_dual}[p.get("qp_solver", "osqp")])
        self.balance = wbc_balance.DCMBalance(p, r.g)
        self.stepper = wbc_step.Stepper(p, wbc_balance.convex_hull, wbc_balance.clip_to_polygon)
        # M3 pass 1: the walk's planner (wbc_walk.py); it starts only on a forward speed command
        self.walker = wbc_walk.Walker(self.p_walk, self.rate_hz, wbc_step.clip_reach)
        self.stepper.planner = self.walker
        # the learned changes to a walking step (wbc_learn), only with walk_learned
        self.policy = wbc_learn.StepPolicy(self.p_walk["walk_learned"]) if self.p_walk.get("walk_learned") else None
        self.stepper.tune = self._step_changes if self.policy is not None else None
        # memo 129u: what she feels of the floor under each foot while she walks, and the touchdown it was last cleared for
        self.ground, self._landing_felt = wbc_ground.Ground(self.p_walk, SIDES, r.mass * r.g, self.rate_hz, p["friction_mu"]), None
        self._sagittal_leg = np.array([_base(n) in ("hip_fe", "knee", "ankle_pdflex") for n in r.hinge_names])
        self.leg = {s: np.array([_base(n) in LEG and n.endswith("_" + s) for n in r.actuated]) for s in SIDES}
        self.ankle = {s: np.array([_base(n) in ANKLE and n.endswith("_" + s) for n in r.actuated]) for s in SIDES}
        self.held = {"body": False, "right": False, "left": False, "touchdown": -math.inf}   # _load_scale's latches
        self.ref = None
        self._turn0, self.turn_rate, self._turning, self._stood = None, 0.0, None, {}
        # M6: the arm command's speed (_arm_references); the weight felt in each hand, kg, and the last step it was felt from (_feel_hands)
        self.arm_v = np.zeros(len(r.hinge_names))
        self.hand_kg, self._felt = {s: 0.0 for s in SIDES}, None
        self.lean = 0.0                                                   # how far the thorax leans back for the arms (_lean_back), rad
        self.calls = 0
        # M3 session 2: the accelerations planned with the torques still on their way, when the torque takes effect torque_delay_s
        # after the observation (a whole number of control periods; 0: none) (_state_ahead)
        n_ahead = float(p.get("torque_delay_s", 0.0)) * self.rate_hz
        if n_ahead < 0.0 or abs(n_ahead - round(n_ahead)) > 1e-6:
            raise ValueError(f"wbc: torque_delay_s {p['torque_delay_s']} is not a whole number of control periods of {1.0 / self.rate_hz:g} s")
        self.planned, self.n_ahead = [], int(round(n_ahead))
        self.toe_freed = 0                                        # control steps solved with a rolling foot's toe set free (_solve)
        self.qp_continued = 0                                     # control steps whose solve went on past its most iterations (_solve)
        self.tip_held, self._tip_held_last = 0, False            # steps that kept the last solution as a leaving toe's tip let go (_solve)
        self.solve_s = []
        self.act_s = []
        self.last = {}
        # memo 129v: standing up from a chair and sitting down on it, only where the task names one
        self.rise = wbc_rise.Rise(self, wbc_qp.WholeBodyQP, rotvec, foot_level_acc) if p.get("chair") else None
        self.stairs = wbc_stairs.Stairs(self, wbc_qp.WholeBodyQP, rotvec) if p.get("stairs") else None
        self._unload_from = None                                  # ((unload start, side), that foot's planned load then)
        self.t0 = None                                            # the first observation's time (the stance ramp counts from it)
        self.t = 0.0
        # M2 session 2: no centre-of-mass height task. The hips' height goal (the leg reach a stagger or a step allows with the most
        # stretched leg at the privileged knee angle) is followed smoothly (wbc_balance.HeightOffset) and turned into each support
        # knee's target; the height itself is left to the QP
        self.height = wbc_balance.HeightOffset(float(p["hip_height_omega_per_s"]), float(p["hip_height_acc_mps2"]))
        self.knee_pref = math.radians(float(p["stand_knee_deg"]))   # the privileged knee angle (rad)
        self.toe = {s: False for s in SIDES}                      # which support foot rolls on its ball (heel lifted)
        self.toe_force = None                                     # tests: {side: bool} in place of the rule
        self._swing_R0 = None                                     # ((lift time, side), the sole's attitude at lift-off)
        # M2 session 3 pass 5: ((unload or lift time, side), the swing knee's base angle, the profile's amplitude scale)
        self._swing_k0 = None
        # M3 session 2, the push-off, per step (key: _pushoff's): the knee curve's start, the hand-over onto the swing, the steps
        # whose swing proper and whose landing have begun, and (lift time, side, the toe's bend then)
        self._push_k0 = self._hand = self._push_began = self._push_landing = self._tip_bend = None
        # M2 session 3 pass 8: the catch step's fold, per swing: {key (lift time, side), k0 (knee at lift-off), t_hand}
        self._fold = None
        self._row_scale = np.ones(6)                              # the swing foot task's row scales (last["swing_row_scale"])
        self.toe_state = {s: "locked" for s in SIDES}            # each toe in the plan: locked, roll, tip or free (_toe_states)
        self._tip = {s: False for s in SIDES}                     # a swing foot whose bent toe still presses its tip on the floor
        self._tip_pitch = None                                    # pass 7: ((lift time, side), the sole's pitch at lift-off, rad)
        self.anchor = {}                                          # {side: a rolling foot's front edge when it began to roll}
        self._stance_foot = None                                  # the last stance foot (the balance blend after a touchdown)
        self.centre_i = np.zeros(2)                               # the centring term added to the standing aim after a step (m)
        self.aim_vel = np.zeros(2)                                # the standing aim's rate fed forward to the balance law (pass 11)

    # ---------------------------------------------------------------- references, from the first observation
    def _stand_xy(self, centres) -> np.ndarray:
        """The stand point: the midpoint of the two sole centres plus the params' forward and left offsets, in the feet's heading."""
        p = self.p
        mid = np.mean([centres[s][0] for s in SIDES], axis=0)
        fwd = np.mean([centres[s][1][:, 0] for s in SIDES], axis=0)
        fwd[2] = 0.0
        fwd /= np.linalg.norm(fwd)
        left = np.array([-fwd[1], fwd[0], 0.0])
        return mid[:2] + float(p.get("stand_com_forward_m", 0.0)) * fwd[:2] + float(p.get("stand_com_left_m", 0.0)) * left[:2]

    def _references(self):
        r, p = self.robot, self.p
        centres = {s: r.sole_frame(s) for s in SIDES}
        com = r.com()
        xy = self._stand_xy(centres)
        q0 = r.qpos[r.hinge_qadr].copy()
        for name, deg in (p.get("posture_offset_deg") or {}).items():
            for i, n in enumerate(r.hinge_names):
                if n == name or _base(n) == name:
                    q0[i] += math.radians(float(deg))
        legs = {}
        for s in SIDES:
            hip, knee, ankle = (r.body_pos(r.body[f"{b}_{s}"]) for b in ("thigh", "shank", "foot"))
            c, R = centres[s]
            legs[s] = {"thigh": float(np.linalg.norm(hip - knee)), "shank": float(np.linalg.norm(knee - ankle)),
                       "ankle_local": R.T @ (ankle - c)}
        self.ref = {"com": np.array([xy[0], xy[1], com[2]]),
                    "floor_z": float(np.mean([centres[s][0][2] for s in SIDES])),
                    "R": {b: r.body_rot(r.body[b]) for b in ("pelvis", "thorax")}, "q": q0,
                    "foot": {s: (centres[s][0].copy(), centres[s][1].copy()) for s in SIDES}, "steps": 0, "aim": xy.copy(),
                    "legs": legs}
        # each leg's hip-ankle length at the privileged knee angle, and its hip-to-ball reach when the foot rolls on its ball:
        # the ankle-to-ball vector (to the sole's front edge) turned toward the leg's line by toe_off_pitch_deg from where it is
        # with the foot flat under a vertical leg
        self.reach, self.toe_reach, self.land_reach = {}, {}, {}
        for s in SIDES:
            L = wbc_balance.leg_length(legs[s]["thigh"], legs[s]["shank"], self.knee_pref)
            # M2 session 3 pass 5: a swing leg lands on swing_knee_land_deg (the hips' cap at the planned touchdown uses this reach)
            self.land_reach[s] = wbc_balance.leg_length(legs[s]["thigh"], legs[s]["shank"],
                                                        math.radians(float(p.get("swing_knee_land_deg", math.degrees(self.knee_pref)))))
            v = np.array([float(r.sole_half(s)[0]), 0.0, 0.0]) - legs[s]["ankle_local"]   # ankle to the ball, sole frame
            ang = math.acos(max(-1.0, min(1.0, -float(v[2]) / float(np.linalg.norm(v)))))   # from straight down
            ang = max(0.0, ang - math.radians(float(p["toe_off_pitch_deg"])))
            rb = float(np.linalg.norm(v))
            self.reach[s] = L
            self.toe_reach[s] = math.sqrt(L * L + rb * rb + 2.0 * L * rb * math.cos(ang))
        self.ref["stance"] = self._stance_offsets(q0)
        hips = {s: r.body_pos(r.body[f"thigh_{s}"]) for s in SIDES}
        ankles = {s: r.body_pos(r.foot[s]) for s in SIDES}
        self.ref["hip_z"] = min(wbc_balance.hip_height_cap([hips[s][:2]], [ankles[s]], self.reach[s]) for s in SIDES)
        self.stepper.set_nominal({s: (centres[s][0], centres[s][1], r.sole_half(s)) for s in SIDES})
        # M3 pass 3: the walk's plan starts a double support's weight shift on the trailing foot's ball (the sole's front edge)
        self.walker.ball_m = float(np.mean([r.sole_half(s)[0] for s in SIDES]))

    def _stance_offsets(self, q0) -> dict:
        """The bent-knee stance (stand_knee_deg): per hinge the offset from the posture target q0 (dq, hinge order) and the change
        of the centre of mass's height above the soles (dz, m) that goes with it. Each leg's knee goes to stand_knee_deg; its hip
        and ankle flexion share the bend so that the pelvis keeps its attitude, the foot stays flat and the hip stays over the same
        point of the foot (hip-ankle offset along the foot unchanged); dz from the model with the offsets applied and the root held."""
        r, p = self.robot, self.p
        dq = np.zeros(len(r.hinge_names))
        kdeg = float(p.get("stand_knee_deg", 0.0))
        if kdeg <= 0.0:
            return {"dq": dq, "dz": 0.0}
        for s in SIDES:
            hip, knee, ankle = (r.body_pos(r.body[f"{b}_{s}"]) for b in ("thigh", "shank", "foot"))
            fwd = r.sole_frame(s)[1][:, 0].copy()
            fwd[2] = 0.0
            fwd /= np.linalg.norm(fwd)
            x = lambda v: float(np.dot(v, fwd))  # noqa: E731
            L1, L2 = np.hypot(x(hip - knee), (hip - knee)[2]), np.hypot(x(knee - ankle), (knee - ankle)[2])
            b1 = math.atan2(x(hip - knee), (hip - knee)[2])           # thigh lean, knee to hip, forward positive
            b2 = math.atan2(x(knee - ankle), (knee - ankle)[2])       # shank lean, ankle to knee
            X0 = x(hip - ankle)
            ik, ih, ia = (r.hinge_names.index(f"{j}_{s}") for j in ("knee", "hip_fe", "ankle_pdflex"))
            dk = math.radians(kdeg) - float(q0[ik])
            bend = (b2 - b1) + dk
            u = b1
            for _ in range(50):                                      # L1 sin u + L2 sin(u + bend) = X0, Newton from the start
                f = L1 * math.sin(u) + L2 * math.sin(u + bend) - X0
                u -= f / (L1 * math.cos(u) + L2 * math.cos(u + bend))
                if abs(f) < 1e-12:
                    break
            dq[ik], dq[ih], dq[ia] = dk, b1 - u, (u + bend) - b2
        q = r.qpos.copy()
        v = r.qvel.copy()
        com0 = r.com()
        sole0 = np.mean([r.sole_frame(s)[0][2] for s in SIDES])
        qb = q.copy()
        qb[r.hinge_qadr] += dq
        r.update(qb, np.zeros(r.nv))
        dz = (r.com()[2] - com0[2]) - (float(np.mean([r.sole_frame(s)[0][2] for s in SIDES])) - sole0)
        r.update(q, v)
        return {"dq": dq, "dz": float(dz)}

    def stance_ramp(self, t) -> tuple:
        """(s, ds/dt, d2s/dt2): the share of the stance offsets applied at time t, a quintic ramp over stand_ramp_s from the first
        observation."""
        T = float(self.p.get("stand_ramp_s", 0.0))
        if T <= 0.0:
            return 1.0, 0.0, 0.0
        s, ds, dds = wbc_balance.smoothstep5((float(t) - (self.t0 or 0.0)) / T)
        return s, ds / T, dds / (T * T)

    def _pivot(self, side) -> np.ndarray:
        """The middle of a foot's sole front edge (world): what a foot rolling on its ball pivots about."""
        c, R = self.robot.sole_frame(side)
        return c + R[:, 0] * float(self.robot.sole_half(side)[0])

    def _heel_down(self, side) -> bool:
        """A foot on its ball that is unloading: its heel is being brought down (it counts as flat for its leg's reach). Not a
        walking step's (M3 pass 4): its unload is the plan's 30 ms and its leg is at full stretch over the vaulting hips, so the
        heel comes down only as far as the hips drop; it lifts off its ball."""
        st = self.stepper
        return bool(self.toe[side]) and st.state == "unload" and side == st.swing and not st.preswing and not st.walking()

    def _preswing_side(self):
        """The foot in its pre-swing (an unload with step_preswing: the heel rises, the foot rolls over its ball), or None."""
        st = self.stepper
        return st.swing if (st.state == "unload" and st.preswing) else None

    def _leg_cap(self, side, hip_xy) -> float:
        """The highest the hip can be over hip_xy with this support leg at the privileged knee angle: to its ankle, or to its
        ball (toe_reach) when the foot rolls on it (and is not bringing its heel down)."""
        if self.toe[side] and not self._heel_down(side):
            return wbc_balance.hip_height_cap([hip_xy], [self._pivot(side)], self.toe_reach[side])
        return wbc_balance.hip_height_cap([hip_xy], [self.robot.body_pos(self.robot.foot[side])], self.reach[side])

    def _hip_cap(self, t, com, vcom, w, frames, margin) -> float:
        """The highest the hips (world z) can be with every support leg at most at the privileged knee angle's length (a rolling
        foot: its ball's reach): in double support at the hips' and feet's present positions; while stepping also at the planned
        touchdown, the hips moved by the centre of mass's predicted travel (inverted pendulum on the stance foot) and the swing
        foot at its landing spot."""
        r, st = self.robot, self.stepper
        legs = self.ref["legs"]
        hips = {s: r.body_pos(r.body[f"thigh_{s}"]) for s in SIDES}
        ankles = {s: r.body_pos(r.foot[s]) for s in SIDES}
        cap = math.inf
        if st.state == "stand":
            for s in SIDES:
                cap = min(cap, self._leg_cap(s, hips[s][:2]))
        else:
            stance, swing = st.stance(), st.swing
            feet = {s: (frames[s][0], frames[s][1], r.sole_half(s)) for s in SIDES}
            xi = com[:2] + vcom[:2] / w
            hull = st.hull_of(wbc_step.feet_points(feet, (stance,), margin))
            cp = st.clip_to(xi, hull)
            T = st._remaining_s(t)
            cT = cp + (com[:2] - cp) * math.cosh(w * T) + vcom[:2] / w * math.sinh(w * T)
            shift = cT - com[:2]
            if st.traj is not None:
                land = st.traj.target[:2]
            else:
                land = st.predict_target(t, xi, w, feet, margin)
            R2 = wbc_step._heading2(frames[swing][1])
            al = legs[swing]["ankle_local"]
            ank_land = np.array([*(land + R2 @ al[:2]), self.ref["floor_z"] + al[2]])
            if st.state == "unload":                     # the swing foot is still on the floor
                cap = self._leg_cap(swing, hips[swing][:2])
            cap = min(cap, wbc_balance.hip_height_cap([hips[stance][:2], hips[stance][:2] + shift], [ankles[stance], ankles[stance]],
                                                      self.reach[stance]),
                      wbc_balance.hip_height_cap([hips[swing][:2] + shift], [ank_land], self.land_reach[swing]))
        return cap

    def _vault_goal(self, t) -> float:
        """M3 pass 4: the hips' height (world z) while a walking step unloads and swings: the stance leg's arc (the height that
        leg gives over its ankle at the privileged knee angle, the hips where they are), less the start's drop while the walk is
        young (wbc_balance.vault_height: walk_vault_start_drop_m, fading over walk_vault_ramp_s). Toward the touchdown the hips
        come down along that arc and by nothing else. Tried and dropped: a further drop late in the swing by what the landing
        leg lacks at the predicted touchdown (the prediction asked 21 mm where 3 were missing in one step, seed 0)."""
        r, p, stance = self.robot, self.p, self.stepper.stance()
        arc = self._leg_cap(stance, r.body_pos(r.body[f"thigh_{stance}"])[:2])
        return wbc_balance.vault_height(arc, t - float(self.walker.t_start), float(p["walk_vault_start_drop_m"]),
                                        float(p["walk_vault_ramp_s"]))

    def _knee_extend(self, t, side, k_geo, k, dk) -> tuple:
        """(angle, speed) of a walking step's stance knee on its way to k_geo. M4: led there at once, the knee the landing bent
        (27 to 30 deg at 1.4 m/s) straightened with its full gain, threw the hips up to a top 54 mm above their low, and the
        stance foot unloaded to its floor of half her weight just when the capture point needed its push. The knee now goes from
        the angle it had when the other foot began to unload to k_geo over walk_knee_extend_share of the step (at least at
        walk_roll_min_mps; the share grows in with roll_share, so that slow steps keep the direct way)."""
        st, w = self.stepper, self.walker
        fast = w.roll_share(max(w.v, w.brisk))
        share = float(self.p["walk_knee_extend_share"]) * fast
        if self._extend is None or self._extend[0] != (side, st.t_touchdown):
            self._extend = ((side, st.t_touchdown), t, max(k, k_geo), dk)
        _, t0, k0, _ = self._extend
        T = share * wbc_walk.step_timing(max(w.v, w.brisk), self.p)[0]
        if T <= 1e-6 or t >= t0 + T or k0 <= k_geo:
            return k_geo, 0.0
        g, dg, _ = wbc_balance.smoothstep5((t - t0) / T)
        return k0 + g * (k_geo - k0), dg / T * (k_geo - k0)

    def _balance_foot(self, side, frames, margin) -> tuple:
        """(centre, rotation, half sizes) of a foot's sole as the balance law and the stepper see it: the sole, or for a foot
        rolling on its ball a strip around its front contact points (2 mm either way once shrunk by the balance margin)."""
        c, R = frames[side]
        half = self.robot.sole_half(side)
        if not self.toe[side]:
            u = self.walker.heel_release(self.t, self.stepper) if self.stepper.state == "swing" and side == self.stepper.stance() else 0.0
            if u <= 0.0:
                return (c, R, half)
            # M4: just before its heel lets go the stance foot's back edge comes forward to the strip it will stand on
            back = -float(half[0]) + u * 2.0 * (float(half[0]) - float(margin) - 0.005)
            return (c + 0.5 * (float(half[0]) + back) * R[:, 0], R, np.array([0.5 * (float(half[0]) - back), float(half[1])]))
        tc, TR = self.robot.toe_frame(side)
        th = self.robot.toe_half(side)
        if self.stepper.state == "swing" and side == self.stepper.stance():
            # M4: a foot that carries her alone on its ball stands on its front edge; the toe gives only its spring's force
            return (self._pivot(side), R, np.array([float(margin) + 0.005, float(half[1])]))
        # the toe box, its length shrunk to the middle 30 mm once the balance margin is taken off (the toe hinge's spring, which
        # carries no actuator torque, decides where on the toe the load sits)
        return (tc, TR, np.array([float(margin) + 0.015, float(th[1])]))

    def _toe_rule(self, support, xi) -> dict:
        """Which support foot rolls on its ball (wbc_step.toe_off, at most one, never a foot that carries her alone)."""
        r, p, st = self.robot, self.p, self.stepper
        if self.toe_force is not None:
            return dict(self.toe_force)
        out = {s: False for s in SIDES}
        if st.state == "swing":
            s = st.stance()
            if st.walking() and self.walker.rolls(self.t, st):
                # M4 (wbc_walk item h): late in a fast step's single support the stance foot rolls onto its ball, once the capture
                # point is ahead of it; it stays there until the other foot lands
                fwd = r.sole_frame(s)[1][:, 0]
                out[s] = bool(self.toe[s]) or float(np.dot(np.asarray(xi)[:2] - self._pivot(s)[:2], fwd[:2])) > 0.0
            return out
        if st.state == "unload":
            # an unloading foot keeps what it had at the unload start (on its ball: its heel is brought down meanwhile); in a
            # pre-swing it rolls on its ball (M2 session 3 pass 5)
            return {s: (bool(self.toe[s]) or st.preswing) and s == st.swing for s in SIDES}
        cand = {}
        for s in SIDES:
            hip, ank = r.body_pos(r.body[f"thigh_{s}"]), r.body_pos(r.foot[s])
            fwd = r.sole_frame(s)[1][:, 0]
            ahead = float(np.dot(np.asarray(xi)[:2] - self._pivot(s)[:2], fwd[:2] / max(float(np.linalg.norm(fwd[:2])), 1e-12)))
            xi_min = float(p["toe_off_xi_ahead_m"])
            if bool(p.get("toe_off_trailing_after_step", False)) and st.steps > 0 and st.landed is not None and s != st.landed:
                # M2 session 3 pass 14: after a step the foot that did not land (the trailing foot of the stance she recovers in)
                # rolls while the capture point is ahead of its front edge at all. After a forward catch step landing 0.33 to 0.37 m
                # ahead the capture point is 165 to 185 mm ahead of that edge, under toe_off_xi_ahead_m: the rear foot stayed flat,
                # the knee and pelvis tasks on the stretched rear leg fought the balance law for about 200 ms (the plan's centre of
                # pressure 130 to 180 mm ahead of the law's), the capture point ran about 100 mm back and out of the narrow diagonal
                # stance and she stepped again (6a0b0a10 held-1 seed 0, the grid shove at 0 deg and 0.85 of the limit). The gate
                # still keeps a held stagger before any step flat
                xi_min = 0.0
            if wbc_step.toe_off(hip[:2], ank[:2], fwd[:2], self.toe[s], float(p["toe_off_behind_m"]), float(p["toe_off_release_m"]),
                                xi_ahead=ahead, xi_min=xi_min):
                cand[s] = float(np.dot((hip - ank)[:2], fwd[:2]))
        if cand:
            out[max(cand, key=cand.get)] = True
        return out

    def _toe_tip_points(self, side, inset=None) -> np.ndarray:
        """(2, 3) two points on the toe box's tip edge (its bottom front edge), `inset` (default toe_contact_inset_m) in from the tip
        and from its sides: where a bent toe's spring presses it on the floor (the moment of the spring about the hinge over the
        longest lever). M2 session 3 pass 6: a swing toe's tip (the tip state) is planned on the box's corners, toe_tip_contact_inset_m,
        where the floor's contacts are."""
        r = self.robot
        tc, TR = r.toe_frame(side)
        ins = float(self.p["toe_contact_inset_m"]) if inset is None else float(inset)
        hx, hy = float(r.toe_half(side)[0]) - ins, float(r.toe_half(side)[1]) - ins
        return np.vstack([tc + TR[:, 0] * hx - TR[:, 1] * hy, tc + TR[:, 0] * hx + TR[:, 1] * hy])

    def _tip_spring_n(self, side) -> float:
        """The floor's force on a bent toe's tip that its spring alone asks for (N): the spring's torque (the model's stiffness at
        the toe's angle) over the toe box's length."""
        r = self.robot
        j = r.hinge_names.index(f"toe_{side}")
        dof = int(r.hinge_dofs[j])
        tq = float(r.m.jnt_stiffness[r.m.dof_jntid[dof]]) * max(0.0, float(r.qpos[r.hinge_qadr[j]]))
        return tq / (2.0 * float(r.toe_half(side)[0]))

    def _swing_knee(self, t, xi, w, feet, margin, frames):
        """The stepping knee's target (M2 session 3 pass 5): from the pre-swing's start (or lift-off, when there was none) along
        wbc_step.swing_knee_profile, from the knee's angle then, its amplitude scaled by the step's length (the landing spot
        predicted when the pre-swing began, or the swing's own). -> {side, j (hinge index), k, dk, ddk (rad, rad/s, rad/s^2), w (the
        share of w_swing_knee)} or None when no foot is stepping."""
        st, r, p = self.stepper, self.robot, self.p
        push = self._pushoff(t)
        if push is not None:
            return self._push_knee(t, push)
        side = st.swing
        if side is None or st.state not in ("unload", "swing") or (st.state == "unload" and not st.preswing):
            return None
        j = r.hinge_names.index(f"knee_{side}")
        qk = float(r.qpos[r.hinge_qadr[j]])
        if not st.preswing:
            return self._swing_fold(t, side, j, qk, frames)
        rec = self._swing_k0
        # the amplitude follows the step's length as the landing spot is predicted again (never down: a shove still acting when the
        # unload begins makes the first prediction short, push-000-1p00 seed 0: 0.5 of the curve for a 0.3 m step)
        if st.state == "unload":
            land = st.predict_target(t, xi, w, feet, margin)
            dist = float(np.linalg.norm(np.asarray(land)[:2] - frames[side][0][:2]))
            if rec is None or rec[0] != ("pre", st.t_phase, side):
                rec = (("pre", st.t_phase, side), qk, 0.0)
            tau = t - (st.t_phase + st.T_unload)
        else:
            dist = float(np.linalg.norm(st.traj.target[:2] - st.traj.p0[:2]))
            # pass 7: the pre-swing's record is this step's when it was made at this step's unload start (t_phase, the swing's
            # clock, is held while the toe's tip holds; lift-off less the pre-swing's length missed by 1 ms at a 65 ms pre-swing)
            fresh = rec is not None and rec[0][2] == side and (
                (rec[0][0] == "pre" and abs(rec[0][1] - st.t_unload) < 1e-9) or rec[0] == ("lift", st.t_lift, side))
            if not fresh:
                rec = (("lift", st.t_lift, side), qk, 0.0)
            tau = t - st.t_phase
        self._swing_k0 = rec = (rec[0], rec[1], max(rec[2], wbc_step.swing_knee_scale(dist, p)))
        Tsw = max(float(st.T_swing if st.state == "swing" else p["step_swing_s"]), 1e-6)
        k, dk, ddk = wbc_step.swing_knee_profile(tau, st.T_unload, Tsw, rec[1], rec[2], p)
        share = 1.0 if tau < 0.0 else wbc_step.swing_knee_weight_share(tau / Tsw, p)
        return {"side": side, "j": j, "k": k, "dk": dk, "ddk": ddk, "w": share}

    def _pushoff(self, t):
        """The walk's push-off under way (M3 session 2, wbc_walk item 5d): from a touchdown to the trailing foot's own next
        touchdown. -> {side: the pushing-off foot, t_off: when the plan's double support ends and its toe's tip leaves the floor (the
        human toe-off), T_ds, T_ss: the plan's double and single support (s), key: this step's} or None."""
        st, wk = self.stepper, self.walker
        if not st.walking() or not wk.pushoff():
            return None
        T_r, T_u, T_ss = wk.phases()
        if st.state == "stand":
            if st.landed is None:
                return None
            side, t_off = "left" if st.landed == "right" else "right", st.t_touchdown + T_r + T_u
        elif st.state == "unload":
            side, t_off = st.swing, st.t_phase + st.T_unload + wk.tip_s()
        else:
            side, t_off = st.swing, st.t_lift + wk.tip_s()
        return {"side": side, "t_off": t_off, "T_ds": T_r + T_u, "T_ss": T_ss, "key": (wk.steps_taken, side)}

    def _push_knee(self, t, push) -> dict:
        """The pushing-off leg's knee target, through the double support and the swing (M3 session 2): the human curve
        (wbc_step.swing_knee_profile, memo 131) over walk_swing_knee_base_deg, its heel lift at the touchdown and its toe-off at the
        plan's (_pushoff), its amplitude scaled by the plan's step length. The knee's offset from the curve at the touchdown fades
        out by the toe-off. In the swing the task fades out between the shares walk_swing_knee_release_from and _share: the foot's
        task lands the leg. -> the _swing_knee dict."""
        r, p, wk = self.robot, self.p, self.walker
        side = push["side"]
        j = r.hinge_names.index(f"knee_{side}")
        tau = t - push["t_off"]
        base = math.radians(float(p["walk_swing_knee_base_deg"]))
        rec = self._push_k0
        if rec is None or rec["key"] != push["key"]:
            scale = wbc_step.swing_knee_scale(wk.v * sum(wk.phases()), p)
            k0 = wbc_step.swing_knee_profile(tau, push["T_ds"], push["T_ss"], base, scale, p)[0]
            rec = self._push_k0 = {"key": push["key"], "off": float(r.qpos[r.hinge_qadr[j]]) - k0, "scale": scale, "tau": tau}
        k, dk, ddk = wbc_step.swing_knee_profile(tau, push["T_ds"], push["T_ss"], base, rec["scale"], p)
        if tau < 0.0 and rec["tau"] < 0.0:
            T = -rec["tau"]
            s, ds, dds = wbc_step._smooth5((tau + T) / T)
            k, dk, ddk = k + rec["off"] * (1.0 - s), dk - rec["off"] * ds / T, ddk - rec["off"] * dds / (T * T)
        release = {"swing_knee_release_from": p["walk_swing_knee_release_from"], "swing_knee_release_share": p["walk_swing_knee_release_share"]}
        share = 1.0 if tau < 0.0 else wbc_step.swing_knee_weight_share(tau / push["T_ss"], release)
        return {"side": side, "j": j, "k": k, "dk": dk, "ddk": ddk, "w": share}

    def _push_swing(self, t, push, frames, floor_z):
        """The pushing-off foot's trajectory at the control step its toe's tip has left the floor (M3 session 2): it starts from the
        sole's present place and speed along the floor and lands where and when the held one did (Stepper.hold_swing); its height is
        the knee's curve's (_swing_height) until the foot's task takes over. _handover is told to take the foot from its present
        motion onto it."""
        st = self.stepper
        c, R = frames[st.swing]
        st.hold_swing(t, np.array([c[0], c[1], floor_z]))
        jp, _ = self.robot.jac_point(self.robot.foot[st.swing], c)
        tj, qd = st.traj, self.robot.qvel
        tj.h = (0.0, tj.Th, wbc_step._quintic(c[:2], (jp @ qd)[:2], np.zeros(2), tj.p1[:2], tj.Th))
        self._hand = {"key": push["key"], "t": float(t), "pos": None, "rot": None}

    def _sole_lift(self, side, R) -> float:
        """How high the sole's centre is over its lowest point (the toe's tip with the toe straight, or the heel) at the attitude R.
        The corner between the two, at a level foot, is a parabola over walk_swing_level_deg to each side: with the corner the planned
        height's speed jumped 0.15 m/s in one control step (70 m/s2). Zero at a level foot, so up to that parabola's sagitta less
        than the true height elsewhere."""
        hx, thx = float(self.robot.sole_half(side)[0]), float(self.robot.toe_half(side)[0])
        up, toe, heel = float(R[2, 0]), hx + 2.0 * thx, hx
        e = math.sin(math.radians(float(self.p.get("walk_swing_level_deg", 0.0))))
        if e <= 0.0:
            return max(-up * toe, up * heel, 0.0)
        if abs(up) >= e:
            return max(-up * toe, up * heel) - 0.25 * (toe + heel) * e
        return 0.25 * (toe + heel) / e * up * up + 0.5 * (heel - toe) * up

    def _low_path(self, side, tau, c, R, v6):
        """M4 (wbc_walk item i): the height of the swing foot's lowest point over the floor from tau into the swing to its end: up
        to walk_swing_clear_m half way, then down to the floor, arriving at the touchdown's speed. -> (tau, half, up, down) or None
        without the parameter."""
        clear, st = float(self.p.get("walk_swing_clear_m", 0.0)), self.stepper
        rest = st.T_swing - tau
        if clear <= 0.0 or rest <= 0.02:
            return None
        hx, thx = float(self.robot.sole_half(side)[0]), float(self.robot.toe_half(side)[0])
        tip = c + R[:, 0] * (hx + 2.0 * thx)
        z0 = float(c[2]) - self._sole_lift(side, R) - float(self.ref["floor_z"])
        v0 = float((v6[:3] + np.cross(v6[3:], tip - c))[2])
        up = wbc_step._quintic([z0], [v0], [0.0], [clear], 0.5 * rest)
        down = wbc_step._quintic([clear], [0.0], [0.0], [0.0], 0.5 * rest, [-float(self.p["step_touchdown_speed_mps"])])
        return tau, 0.5 * rest, up, down

    def _low_height(self, side, tau, att) -> tuple:
        """The sole centre's height, speed and acceleration that keep the foot's lowest point on _low_path while the foot turns
        along att(tau) (its attitude, by three-point differences)."""
        t0, H, up, down = self._low
        end = t0 + 2.0 * H
        if tau <= t0 + H:
            z, v, a = wbc_step._eval(up, t0, t0 + H, tau)
        elif tau <= end:
            z, v, a = wbc_step._eval(down, t0 + H, end + 1e-9, tau)
        else:
            v_td = float(self.p["step_touchdown_speed_mps"])
            z, v, a = np.array([-v_td * (tau - end)]), np.array([-v_td]), np.zeros(1)
        d = 0.002
        l0, l1, l2 = (self._sole_lift(side, att(tau + k * d)) for k in (-1, 0, 1))
        return (float(self.ref["floor_z"]) + float(z[0]) + l1, float(v[0]) + (l2 - l0) / (2.0 * d), float(a[0]) + (l2 - 2.0 * l1 + l0) / (d * d))

    def _handover(self, t, push, dpos, dvel, omega):
        """What is added to the pushing-off foot's target over the first walk_handover_s of its swing, so that the task starts from
        the foot's motion when the tip left the floor instead of jumping to the trajectory: quintics from the differences then
        (dpos (3,), dvel (3,) of place and speed, omega (3,) of turning) to none. -> (place, speed, acceleration), (turn, rate,
        acceleration)."""
        H, zero = float(self.p["walk_handover_s"]), np.zeros(3)
        none = (zero, zero, zero)
        hd = self._hand
        if hd is None or push is None or hd["key"] != push["key"] or t - hd["t"] >= H:
            return none, none
        if hd["pos"] is None:
            hd["pos"] = wbc_step._quintic(dpos, dvel, zero, zero, H)
            hd["rot"] = wbc_step._quintic(zero, omega, zero, zero, H)
        return wbc_step._eval(hd["pos"], 0.0, H, t - hd["t"]), wbc_step._eval(hd["rot"], 0.0, H, t - hd["t"])

    def _handover_share(self, t, push) -> float:
        """The share of w_swing_foot the pushing-off foot's six rows have t into its swing (M3 session 2): from 0.02 at the tip's lift
        to 1 over walk_handover_weight_s (smoothstep); 1 for every other swing."""
        H, hd = float(self.p["walk_handover_weight_s"]), self._hand
        if H <= 0.0 or hd is None or push is None or hd["key"] != push["key"]:
            return 1.0
        x = min(max((t - hd["t"]) / H, 0.0), 1.0)
        return 0.02 + 0.98 * x * x * (3.0 - 2.0 * x)

    def _grip_shares(self, push, state) -> np.ndarray:
        """Each contact point's share of friction_mu, (n_points,): walk_pushoff_mu_share under the foot that pushes off, from the
        other's touchdown to its own lift (M3 session 2), 1 under every other; all of it less on a floor she slid on while walking
        (wbc_ground)."""
        out = np.full(self.n_points, self.ground.grip_share() if self._walk_set else 1.0)
        if push is not None and state != "swing":
            k = SIDES.index(push["side"])
            out[4 * k:4 * k + 4] *= float(self.p["walk_pushoff_mu_share"])
        return out

    def _tip_roll(self, t, side, pitch, toe_m, hinge_m) -> tuple:
        """(height, vertical speed) of the pushing-off foot's toe hinge t - t_lift into the tip roll: the toe, its tip on the floor,
        unbends from its bend at the ball's lift to straight over walk_tip_s (quintic), the foot at its present pitch; and the hinge
        gains toe_tip_clear_m over the same time. toe_m, hinge_m: the toe box's length and the hinge's height over its bottom.
        A little-bent toe (walk_tip_low_bend_deg) has walk_tip_low_bend_s: in the slowing steps of a stop the tip roll is longer
        (0.07 s) and the toe bent 7 deg, and the heel then rose faster than the hinge: the toe hung on the floor at 30 to 34 N,
        around the 31.9 N contact line."""
        r, p, T = self.robot, self.p, max(self.walker.tip_s(), 1e-6)
        key = (self.stepper.t_lift, side)
        if self._tip_bend is None or self._tip_bend[0] != key:
            self._tip_bend = (key, float(r.qpos[r.hinge_qadr[r.hinge_names.index(f"toe_{side}")]]))
        bend, clear = self._tip_bend[1], float(p["toe_tip_clear_m"])
        if "walk_tip_low_bend_s" in p:
            lo, hi = (math.radians(float(x)) for x in p["walk_tip_low_bend_deg"])
            T = min(T, float(p["walk_tip_low_bend_s"]) + min(max((bend - lo) / (hi - lo), 0.0), 1.0) * T)
        s, ds, _ = wbc_step._smooth5((t - self.stepper.t_lift) / T)
        up = max(pitch - bend * (1.0 - s), 0.0)            # the toe box's pitch on its tip
        return (self._floor_at_toe(side) + toe_m * math.sin(up) + hinge_m * math.cos(up) + clear * s,
                toe_m * math.cos(up) * bend * ds / T + clear * ds / T)

    def _push_hull(self, st, frames, feet, margin, ceiling) -> np.ndarray:
        """The balance hull while the pushing-off foot unloads or presses with its toe's tip (M3 session 2): the stance foot's sole
        and what the pair gives with at most the share of her weight on the leaving foot that it may still carry (its unload's
        ceiling and its toe spring), at its ball, or at its toe's tip once the ball is up. The stance foot's sole alone put the
        centre of pressure where it already was (hip_aa 167 N m at the stop, seed 0)."""
        r, s = self.robot, st.swing
        unloading = st.state == "unload"
        n = self._tip_spring_n(s)
        if unloading and self._unload_from is not None:
            n += self._unload_from[1] * float(ceiling[s])
        lam = min(max(n / (r.mass * r.g), 0.0), 0.94)
        at = self._pivot(s)[:2] if unloading else self._toe_tip_points(s, self.p["toe_tip_contact_inset_m"]).mean(axis=0)[:2]
        sole = wbc_step.feet_points(feet, (st.stance(),), margin)
        return st.hull_of(np.vstack([sole, (1.0 - lam) * sole + lam * at]))

    def _swing_fold(self, t, side, j, qk, frames) -> dict:
        """The catch step's swing knee (M2 session 3 pass 8, pre-swing off). From lift-off the knee follows the fold
        (wbc_step.swing_fold_knee) from its angle then; the foot task meanwhile gives up its vertical row (_swing_rows), which a
        straight leg cannot serve except by lifting the whole body. Once the knee passes swing_fold_handover_deg (or the fold's
        time is over) the trajectory restarts from the foot's measured state (SwingTrajectory.restart) and over
        swing_fold_blend_s the knee task fades out and the foot task takes the whole swing back. -> the _swing_knee dict, its w
        the fold's share (1 during the fold, 0 after the blend), plus fold (the same share) and tau (time from lift-off)."""
        st, r, p = self.stepper, self.robot, self.p
        key = (st.t_lift, side)
        if self._fold is None or self._fold["key"] != key:
            self._fold = {"key": key, "k0": qk, "t_hand": None,
                          "deg": self._walk_fold_deg() if st.walking() else float(p["swing_fold_knee_deg"])}
        F = self._fold
        tau = t - st.t_lift
        if st.walking():
            # M3 pass 1: a walking step folds over walk_swing_fold_s (its swing is about twice a catch step's). Pass 6: toward
            # the angle of _walk_fold_deg as it was at lift-off (49 deg at 0.5 m/s), not the catch step's 35 (seed 0, 10 m: swing
            # peak 30.5 deg and stance hip_fe 121 N m with 35; 38.8 deg and 102 N m with 49)
            p = {**p, "swing_fold_s": float(p["walk_swing_fold_s"]), "swing_fold_knee_deg": F["deg"]}
        k, dk, ddk = wbc_step.swing_fold_knee(tau, F["k0"], p)
        if F["t_hand"] is None and (qk >= math.radians(float(p["swing_fold_handover_deg"])) or tau >= float(p["swing_fold_s"])):
            F["t_hand"] = t
            c = frames[side][0]
            jp, _ = r.jac_point(r.foot[side], c)
            st.traj.restart(t - st.t_phase, c, jp @ r.qvel)
        fold = 1.0 if F["t_hand"] is None else 1.0 - wbc_step._smooth5((t - F["t_hand"]) / float(p["swing_fold_blend_s"]))[0]
        return {"side": side, "j": j, "k": k, "dk": dk, "ddk": ddk, "w": fold, "fold": fold, "tau": tau}

    def _walk_fold_deg(self) -> float:
        """The angle (deg) a walking step's knee folds toward (M3 pass 6): people's swing peak at 0.5 m/s (the largest of memo
        131's curve, swing_knee_curve_deg) times the curve's amplitude for the commanded step (wbc_step.swing_knee_scale of
        speed x step time: a slower walk's shorter step folds less), on her standing knee (stand_knee_deg); never less than the
        catch step's swing_fold_knee_deg. 49 deg at 0.5 m/s, 41 at 0.4, the catch step's 35 at 0.3 and below (with 49 at every
        speed the walks at 0.3 and 0.25 m/s ran 7.7 and 7.4 % slow, 5.7 and 4.4 % with 35)."""
        p, wk = self.p, self.walker
        peak = max(float(v) for v in p["swing_knee_curve_deg"]) * wbc_step.swing_knee_scale(wk.v * sum(wk.phases()), p)
        return max(float(p["swing_fold_knee_deg"]), peak + float(p["stand_knee_deg"]))

    def _swing_rows(self, knee_sw) -> np.ndarray:
        """The scales of the swing foot task's rows (fore-aft along the foot, sideways, vertical, then the three attitude rows)
        during the catch step's fold (pass 8): the vertical row at 1 at lift-off, falling linearly to 0 by swing_fold_z_hold_s (the
        foot is held off the floor while the knee gathers speed: without it the floor's force recrossed the gate's 31.9 N contact
        line 4 ms after lift-off, push-000-1p00 seed 0), then 0 until the hand-over, coming back as the fold's share falls."""
        g = np.ones(6)
        if knee_sw is None or "fold" not in knee_sw:
            return g
        zh = float(self.p["swing_fold_z_hold_s"])
        hold = max(0.0, 1.0 - knee_sw["tau"] / zh) if zh > 0.0 else 0.0
        g[2] = 1.0 - knee_sw["fold"] * (1.0 - hold)
        return g

    def _swing_height(self, side, pr, vr, ar, Rd, knee_sw) -> tuple:
        """The swing sole centre's height target (M2 session 3 pass 5) while the knee task leads: the highest of the trajectory's,
        the one at which the leg at the knee's target reaches the ankle from the hip (the foot's horizontal target and attitude Rd
        given), and the one that keeps the toe tip (toe on its limit) and the heel toe_tip_clear_m above the floor; blended back to
        the trajectory's as the knee task is released. -> (z, vz, az)."""
        r, p, ref = self.robot, self.p, self.ref
        legs = ref["legs"][side]
        off = Rd @ legs["ankle_local"]
        hip = r.body_pos(r.body[f"thigh_{side}"])
        d = float(np.linalg.norm(hip[:2] - (pr[:2] + off[:2])))
        a_, b_ = legs["thigh"], legs["shank"]
        k, dk = knee_sw["k"], knee_sw["dk"]
        L = wbc_balance.leg_length(a_, b_, k)
        cands = [(float(pr[2]), float(vr[2]), float(ar[2]))]
        if L > d + 1e-6:
            sq = math.sqrt(L * L - d * d)
            Ld = -a_ * b_ * math.sin(k) / L * dk
            zdd, hip_z = 0.0, float(hip[2])
            if self.stepper.walking():
                # M3 session 2: a walking step's curve is followed with its acceleration, and hangs from the stance hip's height, so
                # that a pelvis that drops on the swing side is not answered by a longer leg
                Lk = -a_ * b_ * math.sin(k) / L
                Lkk = -a_ * b_ * math.cos(k) / L - (a_ * b_ * math.sin(k)) ** 2 / L ** 3
                Ldd = Lkk * dk * dk + Lk * float(knee_sw["ddk"])
                zdd = -(Ld * Ld + L * Ldd) / sq - (L * Ld) ** 2 / sq ** 3
                hip_z = float(r.body_pos(r.body[f"thigh_{self.stepper.stance()}"])[2])
            cands.append((float(hip_z - sq - off[2]), -L * Ld / sq, zdd))
        hx, thx = float(r.sole_half(side)[0]), float(r.toe_half(side)[0])
        zmin = float(ref["floor_z"]) + float(p["toe_tip_clear_m"]) + max(-Rd[2, 0] * (hx + 2.0 * thx), Rd[2, 0] * hx, 0.0)
        cands.append((zmin, 0.0, 0.0))
        z, v, a = max(cands, key=lambda x: x[0])
        b = float(knee_sw["w"])
        return b * z + (1.0 - b) * float(pr[2]), b * v + (1.0 - b) * float(vr[2]), b * a + (1.0 - b) * float(ar[2])

    def _passive_acc(self):
        """Per passive dof (the toes, robot.passive_dofs order): nan (zero torque) or, for a locked toe, the acceleration that holds
        it where it is on its limit (its speed damped at foot_kd_per_s). None when toe_lock_deg is not set."""
        r = self.robot
        if "toe_lock_deg" not in self.p:
            return None
        out = np.full(len(r.passive_dofs), np.nan)
        for s in SIDES:
            if self.toe_state.get(s) == "locked":
                dof = int(r.hinge_dofs[r.hinge_names.index(f"toe_{s}")])
                out[list(r.passive_dofs).index(dof)] = -float(self.p["foot_kd_per_s"]) * float(r.qvel[dof])
        return out

    def _feel_floor(self, t, st, frames, force):
        """Memo 129u: while she walks, each sole that lies on the floor tells its slope and height, and whether it slides (wbc_ground)."""
        if self._landing_felt != st.t_touchdown:
            self._landing_felt = st.t_touchdown
            if st.landed is not None:
                self.ground.touched(st.landed)
        if not st.walking():
            return
        for s in SIDES:
            if self.toe[s] or (st.state == "swing" and s == st.swing):
                self.ground.slides[s] = 0
                continue
            c, R = frames[s]
            f = np.asarray(force[s], dtype=float)
            v = (self.robot.jac_point(self.robot.foot[s], c)[0] @ self.robot.qvel)[:2]
            self.ground.feel(s, f[2], R, c, self.ref["floor_z"])
            self.ground.slide(s, f, float(np.linalg.norm(v)), t - st.t_touchdown if s == st.landed else math.inf,
                              1.0 - self.walker.roll_share())

    def _floor_at_toe(self, side) -> float:
        """The floor's height (world z) under the tip of a foot's toe, as far as she has felt it."""
        z = float(self.ref["floor_z"])
        if self.ground.over[side][1] is None:
            return z
        return z + self.ground.height(side, self._toe_tip_points(side, self.p["toe_tip_contact_inset_m"]).mean(axis=0))

    def _toe_states(self) -> dict:
        """Each toe in the plan (M2 session 3 pass 5): 'roll' on a foot rolling on its ball (its box a contact, zero torque); 'tip' on
        a swing foot whose toe, bent at lift-off, still presses its tip on the floor (the tip a contact, zero torque) until the toe
        is within toe_lock_deg of its flexion limit or the tip is 5 mm off the floor; 'locked' within toe_lock_deg of the limit
        (the limit holds it: a given acceleration, torque free); else 'free' (zero torque, no contact)."""
        r, st = self.robot, self.stepper
        lock = math.radians(float(self.p.get("toe_lock_deg", -1.0)))
        out = {}
        for s in SIDES:
            j = r.hinge_names.index(f"toe_{s}")
            q = float(r.qpos[r.hinge_qadr[j]])
            if self.toe[s]:
                out[s] = "roll"
                continue
            if st.state == "swing" and s == st.swing and self._tip[s]:
                tip_z = float(self._toe_tip_points(s, self.p["toe_tip_contact_inset_m"])[:, 2].min()) - self._floor_at_toe(s)
                self._tip[s] = q > lock and tip_z <= 0.005
            elif not (st.state == "swing" and s == st.swing):
                self._tip[s] = False
            out[s] = "tip" if self._tip[s] else ("locked" if q <= lock else "free")
        return out

    def _lifts_off_ball(self, side) -> bool:
        """Whether `side` is a rolling foot that is unloading and will lift off its ball (a walking step's; a catch step's heel is
        brought down first, _heel_down, and the reactive pre-swing has its own rule)."""
        st = self.stepper
        return bool(self.toe[side]) and st.state == "unload" and side == st.swing and not st.preswing and not self._heel_down(side)

    def _toe_spring_load_n(self, side) -> float:
        """The floor force (N) a rolling foot's bent toe needs at its contact points to balance its spring, and 5 % over (the foot's
        tilt and the solver's tolerance): the spring's torque over half the toe box's length, where those points are
        (_contact_points); twice the tip's (_tip_spring_n)."""
        return 1.05 * 2.0 * self._tip_spring_n(side)

    def _contact_points(self, side, single, shrink) -> np.ndarray:
        """(4, 3) the QP's contact points of a foot: its sole corners inset by contact_inset_m (contact_front_inset_m at the front),
        by at least contact_single_inset_m on every side when it carries her alone (single), then drawn toward the ankle's
        projection on the sole by the factor shrink (an unloading foot)."""
        r = self.robot
        inset, front = self.inset, self.front_inset
        if single:
            inset, front = max(inset, self.single_inset), max(front, self.single_inset)
        pts = r.sole_points(side, inset, front)
        if self.toe[side]:
            # M2 session 2: a foot rolling on its ball: points 0 and 1 at its sole's front corners (the foot's; an unloading foot
            # draws them toward the front edge's middle), points 2 and 3 on the toe box's middle line, toe_contact_inset_m in
            # from its sides (the toe's, no minimum force: they carry what the toe's spring puts on them)
            # on the front edge itself, where the floor touches a foot whose heel is up (the inset corners stand 5 to 9 mm off the
            # floor once it has pitched, and put the plan's centre of pressure 14 mm behind the floor's: push-000-0p70 seed 0)
            _, R = r.sole_frame(side)
            hy_s = float(r.sole_half(side)[1]) - float(inset)
            front_pts = np.vstack([self._pivot(side) - R[:, 1] * hy_s, self._pivot(side) + R[:, 1] * hy_s])
            if shrink < 1.0:
                a = self._pivot(side)
                front_pts = a + max(0.0, float(shrink)) * (front_pts - a)
            if side == self._preswing_side():
                return np.vstack([front_pts, self._toe_tip_points(side)])
            tc, TR = r.toe_frame(side)
            hy = float(r.toe_half(side)[1]) - float(self.p["toe_contact_inset_m"])
            return np.vstack([front_pts, tc - TR[:, 1] * hy, tc + TR[:, 1] * hy])
        if self._tip[side]:
            # a swing foot whose bent toe still presses its tip on the floor: points 2 and 3 there (the toe's), 0 and 1 unused
            return np.vstack([pts[:2], self._toe_tip_points(side, self.p["toe_tip_contact_inset_m"])])
        side_in = float(self.p.get("contact_single_side_inset_m", 0.0))
        if self.walker is not None and self.walker.active and self.walker.track is not None:
            side_in = float(self.p.get("walk_turn_side_inset_m", side_in))
        heavy = False
        hs = float(self.p.get("support_heavy_share", 0.0))
        st = self.stepper
        if hs > 0.0 and not single and "res" in self.last and st.state == "stand" and st.steps > 0 and st.landed == side:
            # M2 session 3 pass 9 (kept in pass 10): so does the foot that landed last, standing after a step, while its last
            # planned load is at least support_heavy_share of her weight (on 0.92 to 0.94 of it at its outer heel corner it rolled
            # 2.5 to 2.9 deg: push-045-1p00). Not any heavy foot: the sideways full shoves recovered without a step then fell
            # (push-090-1p00). Not graded by load either: push-000-1p00's front foot, at about 0.68 of her weight in the split
            # stance, then lost the sideways reach it balances with and fell on all three seeds
            i = SIDES.index(side)
            heavy = float(self.last["res"]["f"][4 * i:4 * i + 4, 2].sum()) >= hs * r.mass * r.g
        if (single or heavy) and side_in > inset:
            # a foot carrying her alone keeps its centre of pressure within this of its centre line sideways: on this soft floor
            # its roll follows that offset (M2 pass 3)
            c, R = r.sole_frame(side)
            loc = (pts - c) @ R
            hy = float(r.sole_half(side)[1]) - side_in
            loc[:, 1] = np.clip(loc[:, 1], -hy, hy)
            pts = c + loc @ R.T
        if shrink < 1.0:
            c, R = r.sole_frame(side)
            ankle = r.body_pos(r.foot[side])
            a = ankle - float(np.dot(ankle - c, R[:, 2])) * R[:, 2]
            pts = a + max(0.0, float(shrink)) * (pts - a)
        return pts

    def _torque_ceiling(self):
        """The torque each joint may give now, N m: torque_limit_nm x torque_limit_use, and while she walks no more than
        walk_torque_max_nm, which grows to walk_torque_max_fast_nm as the walk's other parameters do (Walker.roll_share). A joint that
        neither names keeps its full ceiling; so do standing and the catch steps."""
        slow = self.p.get("walk_torque_max_nm") if self._walk_set else None
        if not slow:
            return self.tau_full
        fast, share = self.p.get("walk_torque_max_fast_nm") or slow, self.walker.roll_share()
        if self._walk_torque is None or self._walk_torque[0] is not slow or self._walk_torque[1] is not fast or self._walk_torque[2] != share:
            walk = np.array([float(slow.get(_base(n), np.inf)) for n in self.robot.actuated])
            top = np.array([float(fast.get(_base(n), slow.get(_base(n), np.inf))) for n in self.robot.actuated])
            named = np.isfinite(walk)
            walk[named] += (top[named] - walk[named]) * share
            self._walk_torque = (slow, fast, share, np.minimum(self.tau_full, walk))
        return self._walk_torque[3]

    def _arms_out_moment(self):
        """M6: the moment about her shoulders of the arms whose pose is commanded, with what she feels in the hands, N m, positive
        with the arms ahead of her (0 for hanging arms)."""
        r, d, total = self.robot, self.robot.d, 0.0
        ahead = self.ref["R"]["pelvis"][:, 0]
        for s in self._felt[1]:
            for part in ("upper_arm", "forearm", "hand"):
                b = r.body[f"{part}_{s}"]
                total += float(r.m.body_mass[b]) * float(ahead @ (d.xipos[b] - d.xpos[r.body[f"upper_arm_{s}"]]))
        return total * r.g

    def _lean_back(self, dt):
        """M6: how far she leans her thorax back about the lower back's joint, rad, to keep her centre of mass over her hips with the
        arms (and what they carry) out in front. With the lower back held rigid (experiment E4) she cannot, and lean stays 0."""
        r = self.robot
        if "lsj_fe" not in r.hinge_names:
            return
        j = r.hinge_names.index("lsj_fe")
        b, at = r.body["thorax"], r.d.xanchor[r.m.dof_jntid[r.hinge_dofs[j]]]
        want = float(self.p["arm_lean_share"]) * self._arms_out_moment() / (float(r.m.body_subtreemass[b]) * r.g * float(r.d.subtree_com[b][2] - at[2]))
        top, step = math.radians(float(self.p["arm_lean_max_deg"])), math.radians(float(self.p["arm_lean_rate_deg_per_s"])) * dt
        self.lean += min(max(min(max(want, -top), top) - self.lean, -step), step)

    def _step_changes(self, side):
        """What the learned policy changes on the step whose foot (side) lifts now."""
        r, wk = self.robot, self.walker
        xi, vcom, floor_z = self._sensed
        f, n = wk._axes(xi)
        b = r.body["pelvis"]
        state = wbc_learn.step_state(xi=xi, xi_ref=wk.last["xi_ref"], vcom=vcom, speed=wk.v, forward=f, outward=wbc_walk.LEFT_SIGN[side] * n,
                                     late_s=self.stepper.last_late, miss_m=wk.miss, hip_height_m=float(r.body_pos(b)[2]) - floor_z,
                                     pelvis_R=r.body_rot(b), pelvis_rate=r.qvel[3:6])
        change = self.policy.changes(state, wk.v)
        # memo 129u: a hole or a slope tips her forward, and longer steps alone came down too late to stop it (1.4 to 1.8 m/s in three
        # steps): the further her capture point is ahead of the plan's, the sooner this step lands
        hurry = float(self.p.get("walk_hurry_per_m", 0.0))
        if hurry > 0.0:
            ahead = max(0.0, state["ahead_error_m"] - float(self.p["walk_hurry_from_m"]))
            change = change - np.array([0.0, 0.0, min(hurry * ahead, float(self.p["walk_hurry_most"]))]) * self.policy.share(wk.v)
        return change

    def _trail_cap(self, vcom):
        """The most load of the rear foot in a walking double support, N, or None: she pushes off less when she is too fast. The cap
        falls from walk_trail_free_bw of her weight (more than the plan ever asks) at walk_trail_fast_from over the speed asked for
        to walk_trail_fast_bw at walk_trail_fast_to, and grows in with roll_share. With the hip held to what people's walking needs,
        a walk that started 5 % fast grew faster from step to step and fell (seeds 1 and 3 of 12 at 1.4 m/s); a foot set further
        ahead made it worse (longer steps, lower hips), a push-off held back ends it."""
        p, st = self.p, self.stepper
        least = float(p.get("walk_trail_fast_bw", 0.0))
        if least <= 0.0 or not st.walking() or st.state != "stand" or st.landed is None or self.walker.v <= 0.0:
            return None
        a, b, free = float(p["walk_trail_fast_from"]), float(p["walk_trail_fast_to"]), float(p["walk_trail_free_bw"])
        over = float(np.asarray(vcom, dtype=float)[:2] @ self.walker._axes(self.robot.com())[0]) / self.walker.v - 1.0
        share = min(max((over - a) / (b - a), 0.0), 1.0) * self.walker.roll_share()
        return (free + (least - free) * share) * self.robot.mass * self.robot.g if share > 0.0 else None

    def _go_round(self, st, side, frames, tau, pr, vr, ar):
        """M5: on a curve the swinging foot goes round the other one: its path gets a sideways bulge away from the stance foot (none at
        its ends), as large as the straight way from lift-off to landing passes closer than walk_turn_clear_m plus what the two feet's
        different headings take (half a sole's length times the sine). Changes pr, vr, ar in place."""
        T, stance = st.T_swing, st.stance()
        c, R = frames[stance]
        n = np.array([-R[1, 0], R[0, 0]]) / math.hypot(R[1, 0], R[0, 0]) * (1.0 if side == "left" else -1.0)
        a, b = st.traj.p0[:2] - np.asarray(c)[:2], st.traj.p1[:2] - np.asarray(c)[:2]
        f = np.array([R[0, 0], R[1, 0]]) / math.hypot(R[1, 0], R[0, 0])
        da, db = float(a @ f), float(b @ f)
        u = min(max(-da / (db - da), 0.0), 1.0) if db - da > 1e-6 else 0.5         # where it passes the stance foot
        turn = rotvec(self.ref["foot"][side][1] @ R.T)[2]
        want = float(self.p["walk_turn_clear_m"]) + float(self.robot.sole_half(side)[0]) * abs(math.sin(turn))
        A = max(0.0, want - float((a + u * (b - a)) @ n))
        x = min(max(tau / T, 0.0), 1.0)
        pr[:2] += A * 64.0 * (x * (1.0 - x)) ** 3 * n
        vr[:2] += A * 64.0 * 3.0 * (x * (1.0 - x)) ** 2 * (1.0 - 2.0 * x) / T * n
        ar[:2] += A * 64.0 * (6.0 * x * (1.0 - x) * (1.0 - 2.0 * x) ** 2 - 6.0 * (x * (1.0 - x)) ** 2) / T ** 2 * n

    def _turn_references(self, st, com_xy):
        """M5: the pelvis and thorax follow the path's heading, and the swinging foot the heading at its landing spot: the ones she
        stood with at the walk's start, turned about the vertical."""
        wk = st.planner
        if not wk.active:
            self._turn0, self.turn_rate, self._stood = None, 0.0, {}
            return
        if self._turn0 is None:
            self._turn0 = (wk.path[2], {b: R.copy() for b, R in self.ref["R"].items()}, {s: self.ref["foot"][s][1].copy() for s in SIDES})
        yaw0, R0, F0 = self._turn0
        self.turn_rate = wk.wz
        if wk.track is None and wk.path[2] == yaw0:
            return
        yaw = wk.heading_at(com_xy)
        up = np.array([0.0, 0.0, 1.0])
        for b in R0:
            self.ref["R"][b] = rotmat((yaw - yaw0) * up) @ R0[b]
        if st.state in ("unload", "swing") and wk.last.get("next") is not None:
            s = st.swing
            if self._turning != (wk.steps_taken, s):
                self._turning = (wk.steps_taken, s)
                self._stood = {s: self.ref["foot"][s][1].copy()}            # the heading it stands at until then
            self.ref["foot"][s] = (self.ref["foot"][s][0], rotmat((wk.last["next_yaw"] - yaw0) * up) @ F0[s])

    def _arm_references(self, arms, dt):
        """M6: the operator's arm command, {joint: the angle wanted now, rad}, becomes those hinges' posture target, with its speed."""
        r = self.robot
        for n, q in arms.items():
            j = r.hinge_names.index(n)
            if _base(n) == "shoulder_aa":
                # straight out to the side her shoulder's first and third axes lie on one line: turned against each other they move
                # no mass (the model has no motor inertia), and no torque can hold them still. She stops arm_line_deg short of it;
                # an arm raised past it to the side is beyond this controller
                most = 0.5 * math.pi - math.radians(float(self.p["arm_line_deg"]))
                q = min(max(float(q), -most), most)
            self.arm_v[j] = (float(q) - self.ref["q"][j]) / dt
            self.ref["q"][j] = float(q)

    def _feel_hands(self, arms, dt):
        """M6: she is not told what her hands carry; in a hand whose arm is commanded she feels it. What the arm's four joints did over
        the last control step, against the torques they were given, is explained by a point mass at the hand (least squares over
        the four; hand_load_floor_nm keeps a hanging arm, which feels almost nothing, from guessing), and her own model's hand
        takes it on at hand_load_rate_per_s. With 1 kg in each hand the arms hung 17 deg low without this."""
        r, p = self.robot, self.p
        now = {}
        for s in SIDES:
            if f"elbow_{s}" not in arms:
                continue
            b = r.body[f"hand_{s}"]
            J, _ = r.jac_point(b, r.d.xipos[b])
            now[s] = J @ r.qvel
            if self._felt is None or s not in self._felt[1]:
                continue
            v0, hand0, tau0 = self._felt
            dofs = np.array([d for d, n in zip(r.hinge_dofs, r.hinge_names) if n.endswith(f"_{s}") and _base(n) in ARM])
            miss = r.M[dofs] @ ((r.qvel - v0) / dt) + r.h[dofs] - tau0[dofs]
            per_kg = J[:, dofs].T @ ((now[s] - hand0[s]) / dt + np.array([0.0, 0.0, r.g]))
            kg = -float(per_kg @ miss) / (float(per_kg @ per_kg) + float(p["hand_load_floor_nm"]) ** 2)
            new = min(max(self.hand_kg[s] + float(p["hand_load_rate_per_s"]) * dt * kg, 0.0), float(p["hand_load_max_kg"]))
            r.set_hand_load(s, new, self.hand_kg[s])
            self.hand_kg[s] = new
        self._felt = (r.qvel.copy(), now, np.zeros(r.nv))                  # act() fills in the torques it returns

    def _tip_hold_acc(self, low, v) -> float:
        """What is added to the upward acceleration asked of a leaving toe's tip, m/s2: a critically damped spring to
        walk_tip_hold_depth_m under the floor (low: its lowest corner over the floor, m; v: its speed up). Held still only, the tip
        drifted up while it carried 35 N and let go for 0.25 ms, and the floor's force then crossed the contact line once more."""
        kp = float(self.p.get("walk_tip_hold_kp_per_s2", 0.0))
        if kp <= 0.0:
            return 0.0
        return -kp * (low + float(self.p["walk_tip_hold_depth_m"])) - max(2.0 * math.sqrt(kp) - float(self.p["foot_kd_per_s"]), 0.0) * v

    # ---------------------------------------------------------------- one control step
    def act(self, obs) -> np.ndarray:
        t0 = time.perf_counter()
        seated = self.rise.turn(obs) if self.rise is not None else None
        if seated is not None:
            return seated
        climbing = self.stairs.turn(obs) if self.stairs is not None else None
        if climbing is not None:
            return climbing
        if self.stepper.walking() != self._walk_set:
            self._walk_set = not self._walk_set
            self.p = self.stepper.p = self.p_walk if self._walk_set else self.p_stand
            self.ground.slippery = False                           # a new walk starts on a good floor until a foot slides
        self.tau_max = self.qp.tau_max = self._torque_ceiling()
        r, p = self.robot, self.p
        t = float(obs["t"])
        self.t = t
        if self.t0 is None:
            self.t0 = t
        r.update(*self._state_ahead(obs["qpos"], obs["qvel"]))
        if self.ref is None:
            self._references()
        if obs.get("arms"):
            self._feel_hands(obs["arms"], 1.0 / float(p["rate_hz"]))
            self._arm_references(obs["arms"], 1.0 / float(p["rate_hz"]))
            self._lean_back(1.0 / float(p["rate_hz"]))
        ref = self.ref
        qd = r.qvel
        fz = {s: float(np.asarray(obs["foot_force"][s])[2]) for s in SIDES}
        frames = {s: r.sole_frame(s) for s in SIDES}
        com = r.com()
        Jcom = r.jac_com()
        vcom = Jcom @ qd
        w = self.balance.omega(com[2] - ref["floor_z"])
        xi = com[:2] + vcom[:2] / w
        st = self.stepper
        margin = float(p["dcm_cop_margin_m"])
        # a trailing support foot rolls on its ball (heel lifted): the balance law and the stepper see its sole as the strip of
        # its front contact points (M2 session 2)
        self.toe = self._toe_rule(st.support(), xi)
        # where each rolling foot's front edge began to roll: its rows pull it back there (foot_anchor_kp_per_s2)
        self.anchor = {s: (self.anchor.get(s) if self.anchor.get(s) is not None else self._pivot(s)) if self.toe[s] else None
                       for s in SIDES}
        feet = {s: self._balance_foot(s, frames, margin) for s in SIDES}
        st.sole_centre = {s: frames[s][0] for s in SIDES}
        st.rolling = dict(self.toe)
        # the contact phases: when to step, with which foot, where to. M2 session 3 pass 6: a swing foot whose bent toe still presses
        # its tip on the floor (the tip state) is sensed less the force its spring puts there (torque over the toe's length): that
        # force is no touchdown (push-000-1p00 seed 0, pre-swing on: 60 to 132 N sensed, 11 of 27 published lifts ended so)
        fz_st = dict(fz)
        if st.state == "swing" and self._tip.get(st.swing):
            fz_st[st.swing] = max(0.0, float(fz[st.swing]) - self._tip_spring_n(st.swing))
        if st.planner is not None:
            # M3 pass 1: the walk's reference path and start/stop (nothing happens while the command is zero)
            st.planner.update(t, obs.get("command"), st, frames, ref["com"][:2])
            self._turn_references(st, com[:2])
        # M3 pass 5: while she walks, what the body's angular momentum adds to the capture point, once per control step, for the
        # walking step's landing (wbc_walk.Walker.landing); with a zero command nothing is computed
        st.spin = (wbc_balance.angular_momentum_shift(r.angular_momentum(), r.mass, com[2] - ref["floor_z"], w)
                   if st.walking() else None)
        self._sensed = (xi, vcom, float(ref["floor_z"]))
        st.update(t, xi, w, feet, fz_st, ref["floor_z"], margin, com_speed=float(np.linalg.norm(vcom[:2])), com_xy=com[:2])
        if st.state == "swing":
            if self.toe[st.swing]:
                # M2 session 3 pass 5: it lifts off its ball; its bent toe may still press its tip on the floor (_toe_states)
                self._tip[st.swing] = True
            self.toe[st.swing] = False
        elif self._preswing_side() is not None:
            # the pre-swing: the unloading foot rolls on its ball from the unload's start (its heel rises as its knee bends)
            self.toe = {s: s == st.swing for s in SIDES}
            if self.anchor.get(st.swing) is None:
                self.anchor[st.swing] = self._pivot(st.swing)
        push = self._pushoff(t)
        if push is not None and st.state != "swing":
            # M3 session 2: the pushing-off foot rolls on its ball from the other foot's touchdown on, whatever its knee's limits say
            self.toe = {s: s == push["side"] for s in SIDES}
            self.anchor = {s: None if not self.toe[s] else self.anchor.get(s) if self.anchor.get(s) is not None else self._pivot(s)
                           for s in SIDES}
        self._feel_floor(t, st, frames, obs["foot_force"])
        self.toe_state = self._toe_states()
        if st.state == "swing" and self.toe_state.get(st.swing) == "tip":
            # M2 session 2 pass 7: the swing proper begins when the toe leaves the floor: its trajectory's clock is held at the
            # sole's present place until then (push-000-1p00 seed 0, pre-swing on: the tip held 138 ms of a 200 ms swing while the
            # clock ran, and the foot landed 204 mm short of its target)
            c0 = frames[st.swing][0]
            st.hold_swing(t, c0 if push is None else np.array([c0[0], c0[1], ref["floor_z"]]))
        elif st.state == "swing" and push is not None and self._push_began != push["key"]:
            self._push_began = push["key"]
            self._push_swing(t, push, frames, ref["floor_z"])
        feet ={s: self._balance_foot(s, frames, margin) for s in SIDES}
        if st.steps > 0 and any(self.toe.values()):
            # M2 session 2: once she has stepped, the stand point is between the feet as the balance law sees them (a rolling
            # foot by its toe strip), so it stays inside what a split stance on a ball gives (push-000-0p70 seed 0)
            ref["com"][:2] = self._stand_xy({s: (feet[s][0], feet[s][1]) for s in SIDES})
            if bool(p.get("stand_split_deepest", False)):
                # M2 session 3 pass 11: not their midpoint but the point between them deepest inside the step-trigger hull. After
                # the long forward catch step (push-000-1p00 seed 1) the midpoint lay 44.6 mm inside that hull, 110 mm behind and
                # left of where the shove's motion ended (the deepest point, 55 mm, is 20 mm from the capture point at touchdown):
                # the aim's walk there at stand_return_speed_mps was the drift back of memo 129d finding 1 (0.1 m/s, until 7.2 s)
                ref["com"][:2] = self._deepest_between(feet, margin)
        elif st.steps > 0:
            # both feet flat: where the hips' midpoint is over the ankles' midpoint, so both legs are equally long and both knees
            # can be near straight (at the sole centres' midpoint a split stance kept its front knee at 22 degrees)
            ank = np.mean([r.body_pos(r.foot[s])[:2] for s in SIDES], axis=0)
            hip = np.mean([r.body_pos(r.body[f"thigh_{s}"])[:2] for s in SIDES], axis=0)
            ref["com"][:2] = ank + (r.com()[:2] - hip)
        if st.steps != ref["steps"]:                     # a touchdown: stand between the new feet ...
            ref["steps"] = st.steps
            # ... starting from where the capture point is (inside what both loaded feet give), not with a jump to the middle: the
            # straight-line return the law asks for leaves the narrow min-share hull of a wide or staggered stance
            ref["aim"] = st.clip_to(xi, st.balance_hull(feet, margin)) if st.state == "stand" else ref["aim"]
        v_aim = float(p.get("stand_return_speed_mps", 0.0))
        aim_before = np.array(ref["aim"], dtype=float)[:2].copy()
        if st.state == "stand" and st.square_pending is not None:
            # M2 pass 5: while a squaring step is pending the aim is the landed foot's centre at once (aim_goal): the law's centre
            # of pressure xi + (k / w)(xi - centre) then lies on the trailing side of xi, inside what both feet give
            ref["aim"] = st.aim_goal(feet, ref["com"][:2])
        elif v_aim > 0.0 and st.state == "stand":
            d = st.aim_goal(feet, ref["com"][:2]) - ref["aim"]
            n = float(np.linalg.norm(d))
            ref["aim"] = ref["aim"] + (d if n <= v_aim / self.rate_hz else d * (v_aim / self.rate_hz / n))
        else:
            ref["aim"] = ref["com"][:2].copy()
        # M2 session 3 pass 11: the aim's walk home at stand_return_speed_mps is fed forward to the balance law (only that walk: a
        # jump of the aim is no rate). Without it the capture point trailed the walking aim by stand_return_speed_mps / dcm_gain_per_s
        # (67 mm), and in the split stance after the long forward catch step that lag lay across the narrow band between the
        # feet: the law asked for a centre of pressure outside the front foot's sole sideways (push-000-1p00 seed 1)
        self.aim_vel = np.zeros(2)
        if bool(p.get("stand_aim_feedforward", False)) and v_aim > 0.0 and st.state == "stand" and st.square_pending is None:
            d = (np.asarray(ref["aim"], dtype=float)[:2] - aim_before) * self.rate_hz
            if float(np.linalg.norm(d)) <= v_aim * (1.0 + 1e-6):
                self.aim_vel = d
        self._centre_update(xi)
        support = st.support()
        ceiling = st.force_ceiling(t)
        shrink = st.contact_shrink(t)
        share = st.min_load_share()
        single = {s: st.state != "stand" and s == st.stance() for s in SIDES}
        # contact points and the feet's equality rows (or swing tasks)
        Jc = np.zeros((3 * self.n_points, r.nv))
        sup_pts = np.zeros(self.n_points, dtype=bool)
        fz_scale = np.ones(self.n_points)
        fz_min_scale = np.ones(self.n_points)
        min_load = np.array([share[s] * r.mass * r.g if support[s] else 0.0 for s in SIDES])
        if st.state in ("unload", "swing"):
            # the stance foot plans at least step_stance_min_bw of her weight: the hips never fall faster than (1 - that) g
            # (found at M2 pass 2, 3f9a2c71 held-4: its load dipped under 0.2 of her weight in mid-swing as the hips dropped);
            # during the unload that floor rises from the double-support share as the swing foot's ceiling falls (M2 pass 4: no
            # step change of the plan at unload start)
            lam = ceiling[st.swing] if st.state == "unload" else 0.0
            lo = st.share * r.mass * r.g
            min_load[SIDES.index(st.stance())] = max(lo, lam * lo + (1.0 - lam) * float(p.get("step_stance_min_bw", 0.0)) * r.mass * r.g)
            if self._preswing_side() is not None:
                # M2 session 3 pass 5: a pre-swing foot keeps step_preswing_min_bw of her weight until it lifts (planned 40 to 50 N
                # late in the pre-swing, the floor's ripple took it under the gate's 31.9 N contact line for single steps: scuffs)
                min_load[SIDES.index(st.swing)] = float(p["step_preswing_min_bw"]) * r.mass * r.g
        tau_u = float(p.get("support_unload_tau_s", 0.0))
        if tau_u > 0.0 and st.state == "stand" and "res" in self.last:
            # a support foot's planned load falls no faster than exponentially with time constant support_unload_tau_s (found at
            # M2: a foot taken from 250 N to the minimum share in 20 ms springs off the soft floor and touches it again 15 ms
            # later); capped so that the two feet's floors never ask for more than 0.9 of her weight together
            prev = self.last["res"]["f"][:, 2].reshape(len(SIDES), 4).sum(axis=1)
            min_load = np.maximum(min_load, np.minimum(prev * math.exp(-1.0 / (self.rate_hz * tau_u)), 0.45 * r.mass * r.g))
        # an unloading foot's total planned load falls linearly from what it carried when the unload began to zero at lift-off
        # (step_unload_linear; found at M2: under the per-point ceiling alone it kept 33 N to 5 ms before lift-off and the floor
        # let go of it with a 1 to 2 ms rebound contact)
        max_load = None
        if st.state == "unload" and bool(p.get("step_unload_linear", False)):
            key = (st.t_phase, st.swing)
            if self._unload_from is None or self._unload_from[0] != key:
                i = SIDES.index(st.swing)
                f0 = float(self.last["res"]["f"][4 * i:4 * i + 4, 2].sum()) if "res" in self.last else r.mass * r.g
                self._unload_from = (key, f0)
            max_load = np.full(len(SIDES), np.inf)
            max_load[SIDES.index(st.swing)] = self._unload_from[1] * ceiling[st.swing]
            if self._lifts_off_ball(st.swing):
                # M3 session 2: a walking step's foot lifts off its ball, and its bent toe presses the floor with its spring's
                # force whatever the plan asks: the falling load is the sole's. Without this the QP had no solution from the
                # moment the cap fell under that force (about 100 N) to the lift-off, in every walking step
                max_load[SIDES.index(st.swing)] += self._toe_spring_load_n(st.swing) + float(p["fz_min_n"])
            if st.preswing:
                # M2 session 3 pass 5: in the pre-swing the falling share is the front edge's (its two points' ceilings, below);
                # the toe carries what its spring presses on the floor on top, which its row (zero torque) decides
                max_load[SIDES.index(st.swing)] = np.inf
        else:
            self._unload_from = None
        T_load = float(p.get("step_load_s", 0.0))
        if st.state == "stand" and st.landed is not None and T_load > 0.0 and 0.0 <= t - st.t_touchdown < T_load:
            # a landed foot's total planned load rises no faster than her weight over step_load_s (M2 pass 4: no step change of
            # the plan at touchdown); its minimum share wins where they cross
            if max_load is None:
                max_load = np.full(len(SIDES), np.inf)
            max_load[SIDES.index(st.landed)] = r.mass * r.g * (t - st.t_touchdown) / T_load
        trail = self._trail_cap(vcom)
        if trail is not None:
            if max_load is None:
                max_load = np.full(len(SIDES), np.inf)
            i = 1 - SIDES.index(st.landed)
            max_load[i] = min(max_load[i], trail)
        cap_bw = float(p.get("step_stance_max_bw", 0.0))
        if cap_bw > 0.0 and st.state in ("unload", "swing"):
            # M2 pass 5: the stance foot plans at most step_stance_max_bw of her weight: a stretched trailing leg cannot lift its
            # foot at step_lift_acc_mps2 by flexing, and the QP lifted the whole body instead (push-315-1p00: 2.1 of her weight
            # planned at lift-off, 1440 N sensed); the swing foot's task gives way instead
            if max_load is None:
                max_load = np.full(len(SIDES), np.inf)
            i = SIDES.index(st.stance())
            max_load[i] = min(max_load[i], cap_bw * r.mass * r.g)
            if T_load > 0.0 and "res" in self.last:
                # M2 session 2 pass 2: and it rises no faster than her weight over step_load_s per control step (the landed foot's
                # rule). At lift-off the QP took it from 570 N to the 764 N cap in one sample to lift a straight leg by lifting her
                # whole body, its centre of pressure jumped from the front corner to the heel corners, and the foot's slap flexed
                # the passive toe 1.03 deg past its limit (push-045-1p00 seeds 0 and 2)
                prev = float(self.last["res"]["f"][4 * i:4 * i + 4, 2].sum())
                max_load[i] = max(min(max_load[i], prev + r.mass * r.g / (self.rate_hz * T_load)), float(min_load[i]))
        foot_eq, tasks = [], []
        mu_scale = self._grip_shares(push, st.state)          # each point's share of friction_mu (pass 6: a swing toe's tip, below)
        swing_rows = 0
        knee_sw = self._swing_knee(t, xi, w, feet, margin, frames)
        self._row_scale = np.ones(6)
        all_pts = np.zeros((self.n_points, 3))
        for i, s in enumerate(SIDES):
            pts = self._contact_points(s, single[s], shrink[s])
            all_pts[4 * i:4 * i + 4] = pts
            tip = self.toe_state[s] == "tip"
            for k in range(4):
                on_toe = (bool(self.toe[s]) or tip) and k >= 2
                Jc[3 * (4 * i + k):3 * (4 * i + k) + 3] = r.jac_point(r.toe[s] if on_toe else r.foot[s], pts[k])[0]
                fz_min_scale[4 * i + k] = 0.0 if on_toe else 1.0
                if tip and on_toe:
                    # M2 session 3 pass 6: the swing toe's tip is not a support: the plan pulled 40 to 75 N sideways and back on
                    # it (0.85 of its normal force, the cone's edge) to help the balance (push-000-1p00 seed 0, pre-swing on)
                    mu_scale[4 * i + k] = float(p["toe_tip_mu_share"])
                sup_pts[4 * i + k] = support[s] or (tip and on_toe)
                # a pre-swing toe (and a toe tip after lift-off, and the toe of a walking step's foot lifting off its ball) carries
                # what its spring presses: not cut by the unload's ceiling; the pre-swing foot's two front-edge points share the
                # linear unload (its load at the start times the ceiling)
                if on_toe and (tip or s == self._preswing_side() or self._lifts_off_ball(s)):
                    fz_scale[4 * i + k] = 1.0
                elif s == self._preswing_side() and self._unload_from is not None:
                    keep = float(p["step_preswing_min_bw"]) * r.mass * r.g
                    fz_scale[4 * i + k] = 0.5 * max(self._unload_from[1] * ceiling[s], keep) / float(p["fz_max_n"])
                else:
                    fz_scale[4 * i + k] = ceiling[s]
            c, R = frames[s]
            jp, jr = r.jac_point(r.foot[s], c)
            jdp, jdr = r.jacdot_point(r.foot[s], c)
            J6 = np.vstack([jp, jr])
            v6 = J6 @ qd
            drift = np.vstack([jdp, jdr]) @ qd
            if support[s] and self.toe[s]:
                # M2 session 2: a foot rolling on its ball: its sole's front edge held still with its roll and yaw (roll turned
                # back toward flat), its pitch about that edge free (5 rows); the sixth keeps the toe flat (its pitch turned back
                # toward the floor). While the foot unloads, the sixth turns the foot's own pitch back toward flat about that edge
                # at step_heel_down_kp_per_s2 (its heel comes down before it lifts: lifting off the ball, the passive toe's spring
                # held the toe box on the floor)
                kp_, kd = float(p["foot_level_kp_per_s2"]), float(p["foot_kd_per_s"])
                a = self._pivot(s)
                jpp, _ = r.jac_point(r.foot[s], a)
                jdpp, _ = r.jacdot_point(r.foot[s], a)
                ax, az = R[:, 0], np.array([0.0, 0.0, 1.0])
                lev = foot_level_acc(R, kp_)
                om, dr = jr @ qd, jdr @ qd
                if self._heel_down(s):
                    ay = R[:, 1]
                    kh = float(p["step_heel_down_kp_per_s2"])
                    row6 = ay @ jr
                    b6 = float(ay @ (foot_level_acc(R, kh) - dr - 2.0 * math.sqrt(kh) * om))
                else:
                    _, TR = r.toe_frame(s)
                    _, jrt = r.jac_point(r.toe[s], r.body_pos(r.toe[s]))
                    _, jdrt = r.jacdot_point(r.toe[s], r.body_pos(r.toe[s]))
                    ay = TR[:, 1]
                    row6 = ay @ jrt
                    b6 = float(ay @ (foot_level_acc(TR, kp_) - jdrt @ qd - kd * (jrt @ qd)))
                Jt = np.vstack([jpp, ax @ jr, az @ jr, row6])
                pull = float(p["foot_anchor_kp_per_s2"]) * (self.anchor[s] - a)
                bt = np.concatenate([-(jdpp @ qd) - kd * (jpp @ qd) + pull, [ax @ (lev - dr - kd * om), az @ (lev - dr - kd * om)], [b6]])
                foot_eq.append((Jt, bt))
            elif support[s]:
                level = np.concatenate([np.zeros(3), foot_level_acc(R, float(p["foot_level_kp_per_s2"]))])
                foot_eq.append((J6, -drift - float(p["foot_kd_per_s"]) * v6 + level))
            else:
                if self.toe_state[s] == "tip":
                    # M2 session 3 pass 5: the bent toe still presses its tip on the floor: the tip held still (its middle, 3 rows)
                    # with the toe's roll and yaw, its pitch free about the tip (the toe straightens as the foot rises)
                    tpm = self._toe_tip_points(s, p["toe_tip_contact_inset_m"]).mean(axis=0)
                    jpt, _ = r.jac_point(r.toe[s], tpm)
                    jdpt, _ = r.jacdot_point(r.toe[s], tpm)
                    _, TR = r.toe_frame(s)
                    _, jrt = r.jac_point(r.toe[s], r.body_pos(r.toe[s]))
                    _, jdrt = r.jacdot_point(r.toe[s], r.body_pos(r.toe[s]))
                    kd = float(p["foot_kd_per_s"])
                    omt, drt = jrt @ qd, jdrt @ qd
                    az = np.array([0.0, 0.0, 1.0])
                    free = push is not None and bool(p.get("walk_tip_holds_roll", False))
                    Jt = np.vstack([jpt, TR[:, 0] @ jrt, az @ jrt, np.zeros(r.nv)])
                    bt = np.concatenate([-(jdpt @ qd) - kd * (jpt @ qd), [TR[:, 0] @ (-drt - kd * omt), az @ (-drt - kd * omt)], [0.0]])
                    if free:
                        low = float(self._toe_tip_points(s, p["toe_tip_contact_inset_m"])[:, 2].min()) - self._floor_at_toe(s)
                        bt[2] += self._tip_hold_acc(low, float(jpt[2] @ qd))
                        # M4: a toe tip pressed with 50 to 150 N does not hold the foot's roll and yaw, as those two rows have it: the
                        # ankle, given no torque, spun at 18 rad/s and 7 deg past its stop. The ankle holds them instead (below)
                        Jt[3:5], bt[3:5] = 0.0, 0.0
                    foot_eq.append((Jt, bt))
                else:
                    foot_eq.append(None)
                if (push is not None and self.toe_state[s] != "tip" and self._push_landing != push["key"]
                        and t - push["t_off"] >= float(p["walk_swing_knee_release_from"]) * push["T_ss"]):
                    # M3 session 2: as the knee's curve hands over, the foot's own trajectory starts from where the foot is
                    self._push_landing = push["key"]
                    st.traj.restart(t - st.t_phase, c, v6[:3])
                    self._low = self._low_path(s, t - st.t_phase, c, R, v6)
                pr, vr, ar = st.traj.sample(t - st.t_phase)
                pr, vr, ar = pr.copy(), vr.copy(), ar.copy()
                if st.walking() and self.walker.track is not None:
                    self._go_round(st, s, frames, t - st.t_phase, pr, vr, ar)
                # the sole's attitude: from the one at lift-off (heel up after rolling on the ball, M2 session 2) to flat at the
                # foot's heading, along the shortest rotation, from a fifth of the swing to its 70 % (quintic; the toe first clears
                # the floor); a foot that lifted flat stays flat
                key = (st.t_phase, s)
                if self._swing_R0 is None or self._swing_R0[0] != key:
                    self._swing_R0 = (key, R.copy())
                R0 = self._swing_R0[1]
                e = rotvec(ref["foot"][s][1] @ R0.T)
                at, to = 0.2, 0.7
                hs = (to - at) * st.T_swing
                turn = lambda tau: wbc_balance.smoothstep5((tau - at * st.T_swing) / max(hs, 1e-6))
                sg, dsg, ddsg = turn(t - st.t_phase)
                Rd = rotmat(sg * e) @ R0
                if push is not None and self._low is not None and self._push_landing == push["key"]:
                    pr[2], vr[2], ar[2] = self._low_height(s, t - st.t_phase, lambda tau: rotmat(turn(tau)[0] * e) @ R0)
                if knee_sw is not None and "fold" not in knee_sw:
                    pr[2], vr[2], ar[2] = self._swing_height(s, pr, vr, ar, Rd, knee_sw)
                al, om = (ddsg / (hs * hs)) * e, (dsg / hs) * e
                if push is not None and self.toe_state[s] != "tip":
                    (x1, v1, a1), (th1, om1, al1) = self._handover(t, push, c - pr, v6[:3] - vr, v6[3:] - om)
                    pr, vr, ar = pr + x1, vr + v1, ar + a1
                    Rd, om, al = rotmat(th1) @ Rd, om + om1, al + al1
                a_lin = ar + float(p["swing_kp"]) * (pr - c) + float(p["swing_kd"]) * (vr - v6[:3])
                a_ang = al + float(p["swing_rot_kp"]) * rotvec(Rd @ R.T) + float(p["swing_rot_kd"]) * (om - v6[3:])
                b6 = np.concatenate([a_lin, a_ang]) - drift
                if self.toe_state[s] == "tip":
                    # M2 session 3 pass 5: while the bent toe's tip holds, only the foot's height, roll and yaw are tracked; its
                    # place along the floor and its pitch are the toe's and the knee's (the full task held the foot where it lifted
                    # as the hips ran forward and straightened the knee against the knee task: push-000-1p00 seed 0)
                    # The height row is the toe hinge's (the sole's front edge): it rises to where the toe, its tip on the floor,
                    # is straight at the foot's present pitch (0.067 sin(pitch) + 0.0125 cos(pitch) over the tip's bottom edge) and
                    # toe_tip_clear_m above that; tracking the sole centre instead let the knee roll the foot further over its toe
                    # (pitch 12 to 29 deg, toe force 68 to 146 N, the tip never left: push-000-1p00 seed 0)
                    # Pass 6: the height row alone. The roll and yaw rows asked 23 to 94 rad/s^2 that the toe's held roll and yaw
                    # forbid, and took the height's share: planned hinge acceleration -0.8 m/s^2 against 14.5 asked (push-000-1p00
                    # seed 0, pre-swing on, re-solved without them: the plan met the height row)
                    hp = self._pivot(s)
                    jph, _ = r.jac_point(r.foot[s], hp)
                    jdph, _ = r.jacdot_point(r.foot[s], hp)
                    lt = 2.0 * float(r.toe_half(s)[0])
                    pitch = math.asin(max(-1.0, min(1.0, -float(R[2, 0]))))
                    th_z = float(r.m.geom_size[r.toe_sole[s]][2])               # the hinge's height over the toe's bottom face
                    if push is not None:
                        # M3 session 2: a push-off unbends the toe over the tip roll (walk_tip_s) on a quintic from its bend at the
                        # ball's lift, so the hinge rises on a clock; the foot's pitch is left to the knee's curve
                        hz, vz = self._tip_roll(t, s, pitch, lt, th_z)
                        az = float(p["swing_kp"]) * (hz - float(hp[2])) + float(p["swing_kd"]) * (vz - float(jph[2] @ qd)) - float(jdph[2] @ qd)
                        rows, want = [jph[2]], [az]
                        if bool(p.get("walk_tip_holds_roll", False)):
                            # M4: the foot's roll about its own long axis and its turn about its own normal, toward the heading's
                            flat, om = self._stood.get(s, ref["foot"][s][1]), v6[3:]     # M5: it turns once it is off the floor
                            tilt = rotvec(flat @ rotmat(pitch * np.array([0.0, 1.0, 0.0])) @ R.T)
                            for ax_ in (R[:, 0], R[:, 2]):
                                rows.append(ax_ @ jr)
                                want.append(float(ax_ @ (float(p["swing_rot_kp"]) * tilt - float(p["swing_rot_kd"]) * om - drift[3:])))
                        tasks.append(("swing", np.vstack(rows), np.array(want), float(p["w_swing_foot"])))
                        swing_rows = len(rows)
                        continue
                    hz = self._floor_at_toe(s) + lt * math.sin(max(pitch, 0.0)) + th_z * math.cos(pitch) + float(p["toe_tip_clear_m"])
                    az = float(p["swing_kp"]) * (hz - float(hp[2])) - float(p["swing_kd"]) * float(jph[2] @ qd) - float(jdph[2] @ qd)
                    # Pass 7: and the foot's pitch held at its pitch at lift-off (swing_rot_kp, swing_rot_kd), so that the hinge rises
                    # by straightening the toe; with the height row alone the knee turned the whole foot about the toe's tip (pitch 14
                    # to 25 deg, knee 29 to 56 deg against 35, the toe kept bent for 118 ms: push-000-1p00 seed 0, pre-swing on)
                    key = (st.t_lift, s)
                    if self._tip_pitch is None or self._tip_pitch[0] != key:
                        self._tip_pitch = (key, pitch)
                    ay = R[:, 1]
                    apit = (float(p["swing_rot_kp"]) * (self._tip_pitch[1] - pitch) - float(p["swing_rot_kd"]) * float(ay @ v6[3:])
                            - float(ay @ drift[3:]))
                    tasks.append(("swing", np.vstack([jph[2:3], ay @ jr]), np.array([az, apit]), float(p["w_swing_foot"])))
                    swing_rows = 2
                else:
                    g = self._swing_rows(knee_sw)
                    self._row_scale = g
                    if np.any(g < 1.0):
                        # pass 8, the fold: the position rows in the foot's heading (fore-aft, sideways, vertical), scaled
                        fw = np.array([R[0, 0], R[1, 0], 0.0])
                        fw /= max(float(np.linalg.norm(fw)), 1e-12)
                        T3 = np.vstack([fw, [-fw[1], fw[0], 0.0], [0.0, 0.0, 1.0]])
                        J6 = np.vstack([T3 @ J6[:3], J6[3:]]) * g[:, None]
                        b6 = np.concatenate([T3 @ b6[:3], b6[3:]]) * g
                    tasks.append(("swing", J6, b6, float(p["w_swing_foot"]) * self._handover_share(t, push)))
                    swing_rows = 6
        hull = st.balance_hull(feet, margin)
        # centre of mass: the capture-point law horizontally (at the stand point, or the stance foot while stepping). No height
        # task (M2 session 2): the hips go where the legs at their knee targets put them
        a_xy = self._balance_acc(t, com, vcom, feet, frames, margin, ceiling)
        # M3 pass 1: while walking the law's weight is walk_w_com_xy: at w_com_xy the QP left the law's centre of pressure 60 mm
        # behind in double support (com_xy residual 0.67 m/s^2 against the knee, pelvis and posture tasks) and the capture point
        # fell behind the plan's until she stepped backwards
        w_cxy = float(p["walk_w_com_xy"]) if st.walking() else float(p["w_com_xy"])
        tasks.append(("com_xy", Jcom[:2], a_xy, w_cxy))
        # the hips' height goal: the most the support legs reach at the privileged knee angle (and, while stepping, at the planned
        # touchdown), at most step_height_drop_max_m below the stance's, followed smoothly; while stepping only ever led down
        z_hip = ref["hip_z"]
        lim = float(p.get("step_height_drop_max_m", math.inf))
        vault = st.walking() and st.state != "stand"
        if vault:
            # M3 pass 4: a walking step vaults. Its single support's goal is the stance leg's arc (_vault_goal) and may rise:
            # under the catch step's rule below the hips were led to the landing leg's cap at the predicted touchdown from
            # lift-off on and never back up (e6eb180, seed 0: goal 34 mm under the standing height at mid-swing, 42 mm at 60 %
            # of the swing; stance knee 22 deg at mid-stance; the hips fell 20 mm in the swing's last 40 %, the stance foot
            # down to its planned floor of 0.5 of her weight, and the capture point went from 10 to 38 mm behind its reference)
            z_goal = max(min(z_hip, self._vault_goal(t)), z_hip - lim)
            goal = z_goal - z_hip
        else:
            z_goal = max(min(z_hip, self._hip_cap(t, com, vcom, w, frames, margin)), z_hip - lim)
            goal = z_goal - z_hip
            if st.state != "stand":
                goal = min(goal, self.height.z)
        oz, _, _ = self.height.update(goal, 1.0 / self.rate_hz)
        hip_ref = z_hip + oz
        # the privileged knee task (joint space): each support knee toward the bend that reaches its ankle from its hip at the
        # height goal, never straighter than stand_knee_deg; a foot rolling on its ball: stand_knee_deg (the ball takes up the
        # length). Ramped in from the first observed angle over stand_ramp_s
        s, ds, dds = self.stance_ramp(t)
        legs = ref["legs"]
        knee_t, kdofs, kq = {}, [], []
        for side in SIDES:
            # a pre-swing knee, and a pushing-off one, follows the swing profile
            if not support[side] or side == self._preswing_side() or (push is not None and side == push["side"]):
                continue
            j = r.hinge_names.index(f"knee_{side}")
            if self.toe[side] and not self._heel_down(side):
                k_geo = self.knee_pref
            else:
                # M3 pass 4: a walking step's stance knee is led to the vault's height at once, from the unload's start (the
                # knee task's own gains are its smoothing): through the follower the target took 0.3 s from lift-off to reach
                # the privileged angle and the knee stood at 13.3 deg at mid-stance (seed 0, 12 steps)
                hip = r.body_pos(r.body[f"thigh_{side}"])
                k_geo = float(wbc_balance.knee_targets([hip[:2]], [r.body_pos(r.foot[side])],
                                                       z_goal if (vault and side == st.stance()) else hip_ref,
                                                       legs[side]["thigh"], legs[side]["shank"], self.knee_pref)[0])
            vk_t = 0.0
            if vault and side == st.stance() and float(p.get("walk_knee_extend_share", 0.0)) > 0.0:
                k_geo, vk_t = self._knee_extend(t, side, k_geo, float(r.qpos[r.hinge_qadr[j]]), float(qd[r.hinge_dofs[j]]))
            k0 = float(ref["q"][j])
            knee_t[side] = k0 + s * (k_geo - k0)
            kdofs.append(r.hinge_dofs[j])
            kq.append(float(float(p["knee_kp"]) * (knee_t[side] - r.qpos[r.hinge_qadr[j]])
                            + float(p["knee_kd"]) * (vk_t - qd[r.hinge_dofs[j]])))
        if kdofs:
            Sk = np.zeros((len(kdofs), r.nv))
            Sk[np.arange(len(kdofs)), kdofs] = 1.0
            tasks.append(("knee", Sk, np.array(kq), float(p["w_knee"])))
        # M2 session 3: the swing knee bends first, a joint-space task of its own. A straight swing leg cannot raise its foot by
        # flexing, and the QP lifted her whole body instead (push-000-1p00: stance load to the 1.2 body-weight cap, its planned
        # centre of pressure from the front corner to the heel, swing knee peak 5 deg). Pass 5: from the pre-swing's start along
        # the human profile (_swing_knee), released late in the swing (swing_knee_weight_share) so that the foot task lands it
        sw_dofs = []
        if knee_sw is not None and knee_sw["w"] > 0.0:
            side, j = knee_sw["side"], knee_sw["j"]
            qk, vk = float(r.qpos[r.hinge_qadr[j]]), float(qd[r.hinge_dofs[j]])
            k, dk, ddk = knee_sw["k"], knee_sw["dk"], knee_sw["ddk"]
            acc = ddk + float(p["swing_knee_kp"]) * (k - qk) + float(p["swing_knee_kd"]) * (dk - vk)
            row = np.zeros((1, r.nv))
            row[0, r.hinge_dofs[j]] = 1.0
            tasks.append(("swing_knee", row, np.array([acc]), float(p["w_swing_knee"]) * knee_sw["w"]))
            knee_t[side] = k
            sw_dofs.append(r.hinge_dofs[j])
        # pelvis and thorax orientation
        for b in ("pelvis", "thorax"):
            bid = r.body[b]
            _, jr = r.jac_point(bid, r.body_pos(bid))
            want = ref["R"][b]
            if b == "thorax" and self.lean:
                want = rotmat(-self.lean * want[:, 1]) @ want
            err = rotvec(want @ r.body_rot(bid).T)
            a = float(p[f"{b}_kp"]) * err - float(p[f"{b}_kd"]) * (jr @ qd - self.turn_rate * np.array([0.0, 0.0, 1.0]))
            wt = float(p[f"w_{b}"])
            Ts = float(p.get("swing_pelvis_soft_s", 0.0))
            if b == "pelvis" and Ts > 0.0 and st.state == "swing" and 0.0 <= t - st.t_lift < Ts:
                # M2 session 3 pass 10: from lift-off the pelvis gives way (weight down to swing_pelvis_soft_w of its own, back over
                # swing_pelvis_soft_s): the trunk takes part of the swing hip's reaction to the fold, which held still went through
                # the stance hip and ankle and swept the stance centre of pressure heel to toe in 16 ms (1.39 of her weight sensed
                # for a sample, push-180-1p00 seed 0; 1.24 with this)
                lo = float(p["swing_pelvis_soft_w"])
                wt *= lo + (1.0 - lo) * (t - st.t_lift) / Ts
            tasks.append((b, jr, a, wt))
        # posture of every hinge but the passive toes (their acceleration is the dynamics', zero torque, a hard row: a posture
        # target on it is met cheapest by letting the whole body fall) and the support knees (the knee task's). M2 session 2 tried
        # leaving the support legs out of it (it held the centre of mass back in a stagger): the backward diagonal shoves then fell
        own = np.ones(r.nv, dtype=bool)
        own[r.passive_dofs] = False
        own[kdofs + sw_dofs] = False
        own = own[r.hinge_dofs]
        S = np.zeros((int(own.sum()), r.nv))
        S[np.arange(int(own.sum())), r.hinge_dofs[own]] = 1.0
        dq = ref["stance"]["dq"]
        a_q = (dds * dq + float(p["posture_kp"]) * (ref["q"] + s * dq - r.qpos[r.hinge_qadr])
               + float(p["posture_kd"]) * (ds * dq + self.arm_v - qd[r.hinge_dofs]))
        if "lsj_fe" in r.hinge_names:
            a_q[r.hinge_names.index("lsj_fe")] -= float(p["posture_kp"]) * self.lean
        if st.walking():
            # M3 pass 1: while walking the legs' sagittal joints (hip and ankle flexion, knee) are only damped by the posture task:
            # pulled to the standing angles (posture_kp) they asked 17 rad/s^2 in double support and 50 to 100 after lift-off, and
            # the QP gave up the balance law for them (its centre of pressure 70 mm ahead of the law's, com_xy residual 0.65 m/s^2)
            sag = self._sagittal_leg
            a_q[sag] = -float(p["posture_kd"]) * qd[r.hinge_dofs[sag]]
        # M6: an arm that was told its pose is a task of its own while she walks: at the posture's weight (0.05) the balance swung
        # it as a damper, up to 13 deg off the pose with 1 kg in each hand
        told = np.array([self.walker.active and n in (obs.get("arms") or {}) for n in r.hinge_names])
        if told.any():
            tasks.append(("arms", S[told[own]], a_q[told], float(p["w_arms"])))
            S, own = S[~told[own]], own & ~told
        tasks.append(("posture", S, a_q[own], self.walker.by_speed("w_posture") if self.walker.active else float(p["w_posture"])))
        ts = time.perf_counter()
        res = self._solve(Jc, [(J, b, wt) for _, J, b, wt in tasks], foot_eq, sup_pts, fz_scale, self._range_bounds(self._landing_knee(t, push)),
                          min_load, max_load, fz_min_scale=fz_min_scale, passive_acc=self._passive_acc(),
                          mu_scale=mu_scale, reg_t=self._friction_reg(), lean=self._leg_lines(all_pts),
                          extra=self.arm_limits.rows(self.hand_kg) if self.arm_limits is not None else None)
        self.solve_s.append(time.perf_counter() - ts)
        self.planned = [*self.planned, np.array(res["qdd"], dtype=float)][-self.n_ahead:] if self.n_ahead else []    # as long as the delay
        tau = np.clip(res["tau"][r.act_dofs], -self.tau_max, self.tau_max)
        tau = tau * self._load_scale(fz, support, res["f"])
        self.last = {"res": res, "balance": dict(self.balance.last), "com": com, "vcom": vcom, "xi": xi, "state": st.state, "tasks": tasks,
                     "support": support, "points": all_pts, "balance_hull": hull, "hip_ref": hip_ref, "hip_goal": z_goal,
                     "knee_target": knee_t, "toe_off": dict(self.toe), "foot_eq": list(foot_eq), "posture_dofs": r.hinge_dofs[own].tolist(),
                     "toe_state": dict(self.toe_state), "swing_rows": swing_rows,
                     "swing_fold": None if knee_sw is None else knee_sw.get("fold"), "swing_row_scale": self._row_scale.copy(),
                     "task_w": {n: wt for n, _, _, wt in tasks}}
        self.calls += 1
        self.act_s.append(time.perf_counter() - t0)
        if self._felt is not None:
            self._felt[2][r.act_dofs] = tau
        return tau

    def _state_ahead(self, qpos, qvel) -> tuple:
        """The state she will be in when the torque computed now takes effect (M3 session 2), torque_delay_s ahead of the observed
        one: the observed state carried forward by the joint accelerations the QP planned with the torques still on their way
        (self.planned, oldest first, one per control period; none before the first act() calls). With torque_delay_s 0 the
        observation itself, untouched. The floor's forces and the clock stay the observed ones."""
        if not self.n_ahead:
            return qpos, qvel
        r = self.robot
        q, v = np.array(qpos, dtype=float), np.array(qvel, dtype=float)
        for acc in self.planned:
            v1 = v + acc * (1.0 / self.rate_hz)
            r.mj.mj_integratePos(r.m, q, 0.5 * (v + v1), 1.0 / self.rate_hz)
            v = v1
        return q, v

    def _solve(self, Jc, tasks, foot_eq, *args, **kw) -> dict:
        """The QP's solution. Where it has none while a foot rolls on its ball, solved again with that foot's toe free to pitch (the
        sixth of its rows): a toe near its limit has no spring force left to follow a rising heel with, and the row then asks what
        the passive joint cannot give. Found with the torque delayed by 4 ms (M3 session 2, seed 0, 3.16 s): 45 control steps in a
        row without a solution, the trunk pitched at 10 rad/s on the last one. Counted in stats (qp_toe_freed).
        M4: a leaving toe that has straightened to 2 deg has no force left to keep its tip down with, as the plan still asks in the one
        control step before the tip is let go (about every second step at 1.4 m/s). That step keeps the last solution (2 ms), counted
        as qp_tip_held; two in a row are failures. Solved again with the tip free, the QP bent the knee with 32 N m for that step and
        pressed the toe back onto the floor over the contact line, on 4 of 6 seeds.
        With the walk's torque ceilings (_torque_ceiling) the solver now and then stops at its most iterations with an answer near
        (up to 5 of some 10,000 control steps of a walk): it goes on from where it stopped, up to three times. Counted in stats (qp_continued)."""
        r = self.robot
        res = self.qp.solve(r.M, r.h, Jc, tasks, foot_eq, *args, **kw)
        held, self._tip_held_last = self._tip_held_last, False
        if not res["ok"] and not held and "tip" in self.toe_state.values():
            self.qp.solver_fail -= 1
            self.tip_held += 1
            self._tip_held_last = True
            return res
        more = 0
        while more < 3 and not res["ok"] and self.tau_max is not self.tau_full and "maximum iterations" in res["status"]:
            more += 1
            self.qp.solver_fail -= 1                      # one control step, one failure at most
            res = self.qp.solve(r.M, r.h, Jc, tasks, foot_eq, *args, **kw)
        self.qp_continued += int(more > 0 and res["ok"])
        if not res["ok"] and kw.get("extra") is not None:
            # an arm that is already too fast may not be brought back as hard as its speed rows ask within its torque: that step without them
            e = kw["extra"]
            kw["extra"] = {**e, "lo": np.where(e["speed"], -np.inf, e["lo"]), "hi": np.where(e["speed"], np.inf, e["hi"])}
            self.qp.solver_fail -= 1                      # one control step, one failure at most
            res = self.qp.solve(r.M, r.h, Jc, tasks, foot_eq, *args, **kw)
            self.arm_freed += int(res["ok"])
        if res["ok"] or not any(self.toe.values()):
            return res
        freed = []
        for s, fe in zip(SIDES, foot_eq):
            if fe is not None and self.toe[s]:
                J, b = fe[0].copy(), fe[1].copy()
                J[5], b[5] = 0.0, 0.0
                fe = (J, b)
            freed.append(fe)
        res = self.qp.solve(r.M, r.h, Jc, tasks, freed, *args, **kw)
        if res["ok"]:
            self.qp.solver_fail -= 1                  # the control step has a solution
            self.toe_freed += 1
        return res

    def _deepest_between(self, feet, margin) -> np.ndarray:
        """The point of the segment between the two feet's centres as the balance law sees them (a rolling foot by its toe strip)
        that lies deepest inside the step-trigger hull (both feet, each shrunk by margin). Exact: along the segment each edge's
        depth is linear, so the least of them peaks at an end or where two edges' depths cross; of equally deep points the one
        nearest the segment's middle (the same for a left and a right step). The reviewer's change to pass 11's 101 samples, which
        stood 0.26 mm short of the deepest and moved in 4 mm steps."""
        hull = np.asarray(self.stepper.hull_of(wbc_step.feet_points(feet, SIDES, margin)), dtype=float)
        a, b = (np.asarray(feet[s][0], dtype=float)[:2] for s in SIDES)
        c, m = [], []
        for i in range(len(hull)):
            p0, e = hull[i], hull[(i + 1) % len(hull)] - hull[i]
            L = float(np.linalg.norm(e))
            if L < 1e-12:
                continue
            c.append(float(e[0] * (a[1] - p0[1]) - e[1] * (a[0] - p0[0])) / L)
            m.append(float(e[0] * (b[1] - a[1]) - e[1] * (b[0] - a[0])) / L)
        c, m = np.array(c), np.array(m)
        us = [0.0, 1.0]
        for i in range(len(c)):
            for j in range(i + 1, len(c)):
                if abs(m[i] - m[j]) > 1e-12:
                    u = (c[j] - c[i]) / (m[i] - m[j])
                    if 0.0 < u < 1.0:
                        us.append(float(u))
        depth = [float((c + m * u).min()) for u in us]
        best = max(depth)
        u = min((u for u, d in zip(us, depth) if d >= best - 1e-9), key=lambda u: abs(u - 0.5))
        return a + u * (b - a)

    def _leg_lines(self, pts):
        """M4: while she walks with walk_force_lean_w > 0, per foot (that weight, the slope (fore-aft, sideways) per metre of height
        of the line from the foot's planned centre of pressure to its hip): the QP then shares the floor's push between the two
        feet along the legs. With the tangential forces only kept small (friction_use_reg, reg_force) the two hips worked against
        each other after every touchdown, 200 to 260 N m each way at 0.9 m/s. pts: (n_points, 3). -> [(w, (2,)), ...] or None."""
        w = float(self.p.get("walk_force_lean_w", 0.0))
        if w <= 0.0 or not self.stepper.walking() or "res" not in self.last:
            return None
        r, out = self.robot, []
        for i, side in enumerate(SIDES):
            f, q = self.last["res"]["f"][4 * i:4 * i + 4, 2], pts[4 * i:4 * i + 4]
            cop = (f @ q) / f.sum() if f.sum() > float(self.p["step_touchdown_n"]) else q.mean(axis=0)
            d = r.body_pos(r.body[f"thigh_{side}"]) - cop
            out.append((w, d[:2] / d[2]))
        return out

    def _friction_reg(self):
        """M2 session 3 pass 9 (kept in pass 10): per contact point, the QP's extra weight on its tangential force: friction_use_reg
        over its foot's last planned share of her weight (at least 0.05), so that a light foot is asked for little friction (not where
        _leg_lines gives the forces their direction). The plan
        squeezed the feet against each other in a split stance (0.15 of her weight forward on the light rear foot rolling on its
        ball, the opposite on the front one) at 0.5 to 0.8 of the floor's friction there, and the foot crept 10 to 15 mm over 6 s
        (push-000-1p00 seeds 1 and 2). -> (n_points,) or None."""
        c = float(self.p.get("friction_use_reg", 0.0))
        if c <= 0.0 or "res" not in self.last or (self.stepper.walking() and float(self.p.get("walk_force_lean_w", 0.0)) > 0.0):
            return None
        r = self.robot
        out = np.zeros(self.n_points)
        for i, _ in enumerate(SIDES):
            share = float(self.last["res"]["f"][4 * i:4 * i + 4, 2].sum()) / (r.mass * r.g)
            out[4 * i:4 * i + 4] = c / max(share, 0.05)
        return out

    def _centre_update(self, xi):
        """M2 session 2 pass 2: after a step, standing with no squaring step pending, the integral of (aim - capture point) at
        stand_centre_ki_per_s, held to stand_centre_max_m, is added to the law's aim (both feet): the QP trades the law's small
        centre-of-mass acceleration near the stand point against its other tasks, and a split stance stopped 15 mm short of it
        with the front knee at 11.6 degrees (push-180-1p00 seed 0). Zero before any step and whenever she is stepping."""
        st, p = self.stepper, self.p
        ki, cap = float(p.get("stand_centre_ki_per_s", 0.0)), float(p.get("stand_centre_max_m", 0.0))
        if ki <= 0.0 or st.steps == 0 or st.state != "stand" or st.square_pending is not None or st.walking():
            self.centre_i = np.zeros(2)
            return
        self.centre_i = self.centre_i + ki * (np.asarray(self.ref["aim"], dtype=float)[:2] - np.asarray(xi, dtype=float)[:2]) / self.rate_hz
        n = float(np.linalg.norm(self.centre_i))
        if n > cap:
            self.centre_i = self.centre_i * (cap / n)

    def _balance_acc(self, t, com, vcom, feet, frames, margin, ceiling) -> np.ndarray:
        """The capture-point law's horizontal centre-of-mass acceleration: aimed at the stand point over both feet (the min-share
        hull) in double support and at the stance foot's centre over its sole alone while stepping, blended between the two by
        the unloading foot's force ceiling during the unload and by the landed foot's load ramp (step_load_s) after a touchdown,
        so the centre of pressure asked for, and the planned loads, move continuously at a state change (M2 pass 4)."""
        st, ref, bal = self.stepper, self.ref, self.balance
        floor = ref["floor_z"]

        def both():
            hull = (st.shared_hull(feet, margin) if st.share > 0.0
                    else st.hull_of(wbc_step.feet_points(feet, SIDES, margin)))
            a = bal(com, vcom, np.array([*(ref["aim"] + self.centre_i), 0.0]), hull, floor, xi_ref_vel=self.aim_vel)
            return a, dict(bal.last)

        def on(side):
            hull = st.hull_of(wbc_step.feet_points(feet, (side,), margin))
            a = bal(com, vcom, np.array([*frames[side][0][:2], 0.0]), hull, floor)
            return a, dict(bal.last)

        if st.walking():
            # M3 pass 1: the walk's capture-point reference and its rate (wbc_walk.Walker.reference) over the feet in support
            if st.state != "stand":
                self._stance_foot = st.stance()
            # M3 pass 3: the plan is given the true sole centres (it puts a trailing foot's centre of pressure on its ball itself,
            # wbc_walk.Walker._trail; with the balance law's toe strip the reference jumped 13 mm when a foot began to roll)
            centres = {s: np.asarray(frames[s][0], dtype=float)[:2] for s in SIDES}
            w_ = bal.omega(com[2] - floor)
            xr, xv = self.walker.reference(t, st, centres, w_, com[:2] + vcom[:2] / w_)
            leaving = self._pushoff(t) is not None and (st.state == "unload" or self.toe_state.get(st.swing) == "tip")
            hull = self._push_hull(st, frames, feet, margin, ceiling) if leaving else st.balance_hull(feet, margin)
            return bal(com, vcom, np.array([*xr, 0.0]), hull, floor, xi_ref_vel=xv)
        if st.state == "swing":
            self._stance_foot = st.stance()
            return on(st.stance())[0]
        if st.state == "unload":
            self._stance_foot = st.stance()
            mu = float(ceiling[st.swing])
        else:
            T = float(self.p.get("step_load_s", 0.0))
            since = t - st.t_touchdown
            if self._stance_foot is None or st.landed is None or T <= 0.0 or since >= T:
                return both()[0]
            mu = min(1.0, max(0.0, since / T))
        (a1, l1), (a0, l0) = both(), on(self._stance_foot)
        bal.last = {**l1, "cop_wanted": mu * l1["cop_wanted"] + (1.0 - mu) * l0["cop_wanted"], "cop": mu * l1["cop"] + (1.0 - mu) * l0["cop"]}
        return mu * a1 + (1.0 - mu) * a0

    def _landing_knee(self, t, push):
        """The pushing-off leg whose knee may not straighten past swing_knee_land_deg (M3 session 2), or None: from where the knee's
        curve hands the leg to the foot's trajectory (walk_swing_knee_release_from) to its touchdown. The foot is ahead of the hip a
        tenth of a second before it lands and waits there: without this the leg waited fully stretched and she landed with the knee
        on its stop (-1.6 deg, every step). 10 deg of knee cost the leg 3 mm of its 806."""
        if push is None or self.stepper.state != "swing" or t - push["t_off"] < float(self.p["walk_swing_knee_release_from"]) * push["T_ss"]:
            return None
        return push["side"]

    def _range_bounds(self, land=None) -> tuple:
        """Bounds on the actuated joints' accelerations that keep each inside its range shrunk by joint_limit_margin_deg: the
        velocity damper q + qd H + qdd H^2 / 2 within the shrunk range (H = joint_limit_horizon_s), never asking for more than
        joint_limit_acc_max back toward the range (so a joint already outside stays a feasible problem). land: the side of a leg
        about to land, whose knee's lower end is swing_knee_land_deg (_landing_knee)."""
        r, p = self.robot, self.p
        H, cap = np.full(len(r.act_dofs), float(p["joint_limit_horizon_s"])), float(p["joint_limit_acc_max"])
        m = math.radians(float(p["joint_limit_margin_deg"]))
        q, qd = r.qpos[r.act_qadr], r.qvel[r.act_dofs]
        lo, hi = r.act_range[:, 0] + m, r.act_range[:, 1] - m
        if land is not None:
            knee = r.act_qadr == r.hinge_qadr[r.hinge_names.index(f"knee_{land}")]
            lo[knee] = math.radians(float(p["swing_knee_land_deg"]))
            # M4: a fast swing's knee comes at 8 to 11 rad/s and needs more room to stop than a stance ankle may be given
            H[knee] = float(p.get("walk_knee_horizon_s", H[0]))
        with np.errstate(invalid="ignore"):
            up = 2.0 * (hi - q - qd * H) / (H * H)
            dn = 2.0 * (lo - q - qd * H) / (H * H)
        up = np.where(np.isfinite(up), np.maximum(up, -cap), np.inf)
        dn = np.where(np.isfinite(dn), np.minimum(dn, cap), -np.inf)
        return dn, up

    def _load_scale(self, fz, support, f) -> np.ndarray:
        """Per actuated joint, the share of its torque applied (module docstring, step 5). fz: sensed normal force per foot; f: the
        QP's planned point forces. Latched: the body is held once the floor has carried torque_load_full_share of her weight, and a
        foot once it has carried that share of its planned load since it last touched down; a held body or foot is not scaled
        again (a stance foot that the floor lags behind the plan at lift-off must keep its full ankle torque to take the load)."""
        r = self.robot
        full = float(self.p.get("torque_load_full_share", 0.0))
        if full <= 0.0:
            return np.ones(len(r.actuated))
        held = self.held
        landed = self.stepper.t_touchdown
        if landed != held["touchdown"]:                     # a new touchdown: the landed foot is not held yet
            held["touchdown"] = landed
            held[self.stepper.landed] = False
        body = 1.0 if held["body"] else min(1.0, max(0.0, sum(fz.values()) / (r.mass * r.g) / full))
        held["body"] = held["body"] or body >= 1.0
        out = np.full(len(r.actuated), body)
        for i, s in enumerate(SIDES):
            if not support[s]:
                out[self.leg[s]] = 1.0
                continue
            planned = float(f[4 * i:4 * i + 4, 2].sum())
            k = 1.0 if held[s] else (min(1.0, max(0.0, fz[s] / (full * planned))) if planned > 1e-9 else body)
            held[s] = held[s] or k >= 1.0
            out[self.ankle[s]] = k
        return out

    def stats(self) -> dict:
        s = np.array(self.solve_s) * 1e3 if self.solve_s else np.zeros(1)
        a = np.array(self.act_s) * 1e3 if self.act_s else np.zeros(1)
        return {"calls": self.calls, "qp_failures": self.qp.solver_fail, "qp_toe_freed": self.toe_freed, "qp_tip_held": self.tip_held,
                "qp_continued": self.qp_continued, "qp_arms_freed": self.arm_freed, "qp_vars": self.qp.nx, "qp_constraints": self.qp.nc,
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
