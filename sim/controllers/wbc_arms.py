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


def motor_axes(u1, a3) -> np.ndarray | None:
    """The gimbal's axes as columns (3, 3), for axis 1 u1 and the humerus's long axis a3 (unit, one frame); None on axis 1's line."""
    a2 = np.cross(u1, a3)
    n = float(np.linalg.norm(a2))
    return None if n < LINE else np.column_stack([u1, a2 / n, a3])


def _carried(A, rates) -> np.ndarray:
    """dA/dt rates for a serial chain of axes A (columns), each carried by the ones before it."""
    w = A * rates
    return np.cross(w[:, 0], w[:, 1]) + np.cross(w[:, 0] + w[:, 1], w[:, 2])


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

    def speed_limit(self, kg) -> float:
        """The arm's design speed with kg in the hand, rad/s."""
        return self.v["empty"] + (self.v["loaded"] - self.v["empty"]) * min(1.0, max(0.0, float(kg)))

    def _dofs(self, side):
        r = self.r
        return [int(r.hinge_dofs[r.hinge_names.index(f"{n}_{side}")]) for n in (*HINGES, "elbow")]

    def state(self, side) -> dict:
        """The arm's axes and speeds now (world directions, motion against the thorax)."""
        r, dofs = self.r, self._dofs(side)
        jid = [int(r.m.dof_jntid[d]) for d in dofs[:3]]
        H = np.column_stack([r.d.xaxis[j] for j in jid])
        qd = r.qvel[dofs]
        A = motor_axes(r.body_rot(r.body["thorax"]) @ self.u1[side], r.body_rot(r.body[f"upper_arm_{side}"])[:, 2])
        w = H @ qd[:3]
        return {"dofs": dofs, "H": H, "A": A, "w": w, "drift": _carried(H, qd[:3]), "axis_speed": None if A is None else np.linalg.solve(A, w),
                "elbow_speed": float(qd[3])}

    def rows(self, hand_kg) -> dict:
        """-> {"acc" (n, nv), "tau" (n, nv), "lo" (n,), "hi" (n,), "speed" (n,) bool}: lo <= acc qdd + tau torque <= hi."""
        nv, n = self.r.nv, self.n_rows
        acc, tau = np.zeros((n, nv)), np.zeros((n, nv))
        lo, hi, speed = np.full(n, -np.inf), np.full(n, np.inf), np.zeros(n, dtype=bool)

        def damp(k, J, v, drift, vmax):
            """J qdd + drift takes the speed v to at most +-vmax within the horizon."""
            acc[k, dofs] = J
            hi[k] = max((vmax - v) / self.T, -self.cap) - drift
            lo[k] = min((-vmax - v) / self.T, self.cap) - drift

        for i, side in enumerate(self.u1):
            k, a = ROWS * i, self.state(side)
            dofs, H, A, w = a["dofs"], a["H"], a["A"], a["w"]
            speed[k:k + N_SPEED] = True
            vmax = self.use * self.speed_limit(hand_kg.get(side, 0.0))
            s = float(np.linalg.norm(w))
            if s > 1e-6:
                damp(k, np.append(w @ H / s, 0.0), s, float(w @ a["drift"]) / s, vmax)
            damp(k + 4, np.array([0.0, 0.0, 0.0, 1.0]), a["elbow_speed"], 0.0, vmax)
            if A is None:
                continue
            Ai = np.linalg.inv(A)
            G, d = Ai @ H, Ai @ (a["drift"] - _carried(A, a["axis_speed"]))
            for j in range(3):
                damp(k + 1 + j, np.append(G[j], 0.0), float(a["axis_speed"][j]), float(d[j]), self.ratio * vmax)
            if abs(np.linalg.det(H)) > LINE:                                # not with the arm straight out to the side (arm_line_deg)
                tau[np.ix_(range(k + 5, k + 8), dofs[:3])] = A.T @ np.linalg.inv(H.T)
                lo[k + 5:k + 8], hi[k + 5:k + 8] = -self.use * self.torque, self.use * self.torque
        return {"acc": acc, "tau": tau, "lo": lo, "hi": hi, "speed": speed}
