"""
wbc_arms: what each arm may do, as rows of the whole-body QP (sim/controllers/wbc_qp.py's `extra`): how fast and how hard.

The shoulder's motors do not drive the model's three hinges. They drive the gimbal of record 0025 D2: axis 1 fixed in the thorax, axis 2
square to axis 1 and the humerus, axis 3 along the humerus. The same motion and the same moment, in other coordinates (memo 161). With H
the hinges' axes and A the gimbal's, both as columns, the humerus turns at w = H qd in the thorax and the motor axes at A^-1 w; a moment m
gives the hinges H^T m and the motor axes A^T m. Near axis 1's line A^-1 grows without bound: there the motors would have to race for a
slow arm, and record 0025's Amendment (5) lets the arm slow down instead.

Per arm eight rows:
  - speed (5): the humerus's own speed |w|, each motor axis, the elbow. A velocity damper: the acceleration may bring a speed to its limit
    within horizon_s, and asks a speed above it back, by at most acc_max;
  - torque (3): each motor axis. The elbow's ceiling is the QP's own (Controller: torque_limit_nm).
The speed limits go from the empty hand's to the loaded one's with the weight felt in the hand (0 to 1 kg).
"""
from __future__ import annotations

import math

import numpy as np

AXES = ("pitch", "roll", "yaw")                 # the motor axes 1, 2, 3
HINGES = ("shoulder_fe", "shoulder_aa", "shoulder_ier")
ROWS = 8                                        # per arm, speeds first
N_SPEED = 5
LINE = 1e-3                                     # sin of the humerus's angle to axis 1's line below which axis 2 has no direction


def cross(a, b) -> np.ndarray:
    """a x b for two vectors (3,); numpy's own takes ten times as long on so little."""
    (a0, a1, a2), (b0, b1, b2) = a.tolist(), b.tolist()
    return np.array([a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0])


def motor_axes(u1, a3) -> np.ndarray | None:
    """The gimbal's axes as columns (3, 3), for axis 1 u1 and the humerus's long axis a3 (unit, one frame); None on axis 1's line."""
    a2 = cross(u1, a3)
    n = float(np.linalg.norm(a2))
    return None if n < LINE else np.column_stack([u1, a2 / n, a3])


def inverse(A) -> tuple:
    """(the inverse of a 3 x 3 matrix, its determinant), by its cofactors."""
    (a, b, c), (d, e, f), (g, h, i) = A.tolist()
    x, y, z = e * i - f * h, f * g - d * i, d * h - e * g
    det = a * x + b * y + c * z
    if det == 0.0:
        return None, 0.0
    return np.array([[x, c * h - b * i, b * f - c * e], [y, a * i - c * g, c * d - a * f], [z, b * g - a * h, a * e - b * d]]) / det, det


def _carried(A, rates) -> np.ndarray:
    """dA/dt rates for a serial chain of axes A (columns), each carried by the ones before it."""
    w = A * rates
    return cross(w[:, 0], w[:, 1]) + cross(w[:, 0] + w[:, 1], w[:, 2])


class ArmLimits:
    def __init__(self, spec, robot):
        s = dict(spec)
        self.v = {k: math.radians(float(s[f"speed_{k}_deg_per_s"])) for k in ("empty", "loaded")}
        self.ratio = float(s["axis_speed_ratio"])
        self.torque = np.array([float(s["axis_torque_nm"][a]) for a in AXES])
        self.use, self.T, self.cap = float(s["use"]), float(s["horizon_s"]), float(s["acc_max"])
        u = np.asarray(s["axis_1_right"], dtype=float)
        u = u / np.linalg.norm(u)
        self.u1 = {"right": u, "left": u * np.array([1.0, -1.0, 1.0])}      # the mirrored line; which way along it does not matter here
        self.r = robot
        self.n_rows = ROWS * len(self.u1)
        self.dofs = {s: [int(robot.hinge_dofs[robot.hinge_names.index(f"{n}_{s}")]) for n in (*HINGES, "elbow")] for s in self.u1}
        self.jid = {s: [int(robot.m.dof_jntid[d]) for d in self.dofs[s][:3]] for s in self.u1}

    def speed_limit(self, kg) -> float:
        """The arm's design speed with kg in the hand, rad/s."""
        return self.v["empty"] + (self.v["loaded"] - self.v["empty"]) * min(1.0, max(0.0, float(kg)))

    def state(self, side) -> dict:
        """The arm's axes and speeds now (world directions, motion against the thorax)."""
        r, dofs = self.r, self.dofs[side]
        H = np.ascontiguousarray(r.d.xaxis[self.jid[side]].T)
        qd = r.qvel[dofs]
        A = motor_axes(r.body_rot(r.body["thorax"]) @ self.u1[side], r.body_rot(r.body[f"upper_arm_{side}"])[:, 2])
        w = H @ qd[:3]
        Ai = None if A is None else inverse(A)[0]
        return {"dofs": dofs, "H": H, "A": A, "Ai": Ai, "w": w, "drift": _carried(H, qd[:3]), "axis_speed": None if A is None else Ai @ w,
                "elbow_speed": float(qd[3])}

    def rows(self, hand_kg) -> dict:
        """-> {"acc" (n, nv), "tau" (n, nv), "lo" (n,), "hi" (n,), "speed" (n,) bool}: lo <= acc qdd + tau torque <= hi."""
        nv, n = self.r.nv, self.n_rows
        acc, tau = np.zeros((n, nv)), np.zeros((n, nv))
        lo, hi, speed = np.full(n, -np.inf), np.full(n, np.inf), np.zeros(n, dtype=bool)

        for i, side in enumerate(self.u1):
            k, a = ROWS * i, self.state(side)
            dofs, H, A, Ai, w = a["dofs"], a["H"], a["A"], a["Ai"], a["w"]
            speed[k:k + N_SPEED] = True
            vmax = self.use * self.speed_limit(hand_kg.get(side, 0.0))
            # each speed row: its joints' share J, the speed v, what the speed gains by itself (drift) and the most it may be. J qdd + drift
            # takes v to at most +-most within the horizon
            J, v, drift, most, held = np.zeros((N_SPEED, 4)), np.zeros(N_SPEED), np.zeros(N_SPEED), np.full(N_SPEED, vmax), np.zeros(N_SPEED, dtype=bool)
            s = math.sqrt(float(w @ w))
            if s > 1e-6:
                J[0, :3], v[0], drift[0], held[0] = w @ H / s, s, float(w @ a["drift"]) / s, True
            J[4, 3], v[4], held[4] = 1.0, a["elbow_speed"], True
            if A is not None:
                J[1:4, :3], v[1:4], drift[1:4] = Ai @ H, a["axis_speed"], Ai @ (a["drift"] - _carried(A, a["axis_speed"]))
                most[1:4], held[1:4] = self.ratio * vmax, True
            acc[k:k + N_SPEED, dofs] = J
            hi[k:k + N_SPEED][held] = (np.maximum((most - v) / self.T, -self.cap) - drift)[held]
            lo[k:k + N_SPEED][held] = (np.minimum((-most - v) / self.T, self.cap) - drift)[held]
            if A is None:
                continue
            Hi, det = inverse(H)
            if abs(det) > LINE:                                             # not with the arm straight out to the side (arm_line_deg)
                tau[k + 5:k + 8, dofs[:3]] = A.T @ Hi.T
                lo[k + 5:k + 8], hi[k + 5:k + 8] = -self.use * self.torque, self.use * self.torque
        return {"acc": acc, "tau": tau, "lo": lo, "hi": hi, "speed": speed}
