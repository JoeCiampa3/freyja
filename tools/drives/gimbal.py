"""
The `gimbal` type (adr-0035 D2; adr-0025 D2, D3): the model's three shoulder hinges to the gimbal axes q1, q2, q3.

Input: the model's hinge angles theta = (shoulder_fe, shoulder_aa, shoulder_ier), composed as MuJoCo composes the joints of one body, each about its
axis in the frame left by the joints before it: R(theta) = R(e1, theta1) R(e2, theta2) R(e3, theta3), the e_k the model's hinge axes (parameters, by
address into the thread's joint record). R is the humerus orientation in the thorax frame relative to the neutral humerus frame (the model's upper-arm
frame at zero; G3 checks it against MuJoCo's own xmat).

Output: q = shoulder_demand.Gimbal(u1).ik(R) (adr-0025 D3's conventions; analysis/shoulder_demand.py's IK, called, not copied).

Jacobian: the humerus angular velocity is omega = H(theta) theta_dot, H's columns e1, R1 e2, R1 R2 e3; and omega = A(q) q_dot with A = [a1 a2 a3]
(shoulder_demand.Gimbal.axes). So J = A^-1 H. Torques: tau_hinge = H^T M and tau_q = A^T M for a moment M, so tau_q = J^-T tau_hinge (adr-0035 D1).

Left side (adr-0025 D3, adr-0035 D7(b)): the y-mirror M_y = diag(1, -1, 1) with clinical senses preserved. A rotation's axis is a pseudo-vector, so
each left axis is -M_y times the right one, and R_left(theta) = M_y R_right(theta) M_y. The left element maps M_y R_left M_y through the right gimbal,
so its q, J and torques equal the right element's at the same clinical angles (G8). Its hinge axes are derived from the right ones by that rule; the
test checks them against the model's left axes.

The gimbal's own bearings carry no friction here: eta = 1 [design, this brief's element list: no friction parameter is given for the gimbal].
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np

from .elements import Element, admit

ROOT = Path(__file__).resolve().parents[2]
MIRROR = np.diag([1.0, -1.0, 1.0])
SINGULAR = 1e-6          # the brief's "J singular to 1e-6": reported in the map's checks, never clipped
LOCK = 1e-12             # cos of the model chain's middle angle below which the chain is locked (an exact 90 deg pose of the grid)


def demand_module():
    for p in (str(ROOT / "tools"), str(ROOT / "analysis")):
        if p not in sys.path:
            sys.path.insert(0, p)
    import shoulder_demand
    return shoulder_demand


def rodrigues(axis, angle):
    return demand_module().rodrigues(axis, angle)


@admit
class Gimbal(Element):
    type = "gimbal"
    n_in = 3
    n_out = 3
    required = ("u1", "hinge_axis_1", "hinge_axis_2", "hinge_axis_3")
    units = {"u1": "1", "hinge_axis_1": "1", "hinge_axis_2": "1", "hinge_axis_3": "1"}

    def __init__(self, spec, params, side="right"):
        super().__init__(spec, params, side)
        sd = demand_module()
        self.g = sd.Gimbal(params["u1"])
        self.e_right = np.array([params[f"hinge_axis_{k}"] for k in (1, 2, 3)], float)
        self.e = self.e_right if side == "right" else -(self.e_right @ MIRROR)

    def axes(self):
        """The hinge axes this side uses, rows e1, e2, e3."""
        return self.e

    # -- the model's chain -----------------------------------------------------------------------------------------------------------------------
    def _parts(self, theta):
        th = np.atleast_2d(theta)
        return [rodrigues(self.e[k], th[k]) for k in range(3)]

    def hinge_fk(self, theta):
        R1, R2, R3 = self._parts(theta)
        return R1 @ R2 @ R3

    def hinge_matrix(self, theta):
        """H (samples, 3, 3): columns e1, R1 e2, R1 R2 e3."""
        R1, R2, _ = self._parts(theta)
        n = R1.shape[0]
        H = np.empty((n, 3, 3))
        H[:, :, 0] = self.e[0]
        H[:, :, 1] = R1 @ self.e[1]
        H[:, :, 2] = (R1 @ R2) @ self.e[2]
        return H

    def hinge_sigma_min(self, theta):
        return np.linalg.svd(self.hinge_matrix(theta), compute_uv=False)[:, -1]

    def hinge_ik(self, R):
        """The model chain's angles of orientations R (samples, 3, 3), principal branch (|theta2| <= 90 deg in the chain's own XYZ frame).
        With B = [e1 e2 e3] (orthonormal, det +1), B^T R B = Rx(a) Ry(b) Rz(c) and theta = (a, b, c); det -1 flips the third angle."""
        R = np.asarray(R, float)
        R = R[None] if R.ndim == 2 else R
        B = self.e.T.copy()
        flip = np.linalg.det(B) < 0
        if flip:
            B[:, 2] = -B[:, 2]
        X = np.swapaxes(B, 0, 1)[None] @ R @ B[None]
        cb = np.hypot(X[:, 0, 0], X[:, 0, 1])
        b = np.arctan2(X[:, 0, 2], cb)
        lock = cb < LOCK          # the chain's own singularity (b = +-90 deg): only a +- c is defined; take a = 0
        a = np.where(lock, 0.0, np.arctan2(-X[:, 1, 2], X[:, 2, 2]))
        c = np.where(lock, np.arctan2(X[:, 1, 0], X[:, 1, 1]), np.arctan2(-X[:, 0, 1], X[:, 0, 0]))
        return np.stack([a, b, -c if flip else c])

    # -- the element -----------------------------------------------------------------------------------------------------------------------------
    def _right_R(self, theta):
        R = self.hinge_fk(theta)
        return R if self.side == "right" else MIRROR @ R @ MIRROR

    def h(self, theta):
        return self.g.ik(self._right_R(theta)).T

    def gimbal_axes(self, q):
        """A (samples, 3, 3) on this side: the right gimbal's axes, or their mirror -M_y A."""
        A = self.g.axes(np.atleast_2d(np.asarray(q, float).T))
        return A if self.side == "right" else -(MIRROR @ A)

    def jacobian(self, theta):
        q = self.h(theta)
        return np.linalg.solve(self.gimbal_axes(q), self.hinge_matrix(theta))

    def inverse(self, q):
        """theta from q: shoulder_demand's FK, then the model chain's IK (on this side)."""
        R = self.g.fk(np.atleast_2d(np.asarray(q, float).T))
        R = R if self.side == "right" else MIRROR @ R @ MIRROR
        return self.hinge_ik(R)

    # -- what the map reports for samples that enter at the gimbal's output (adr-0035 D4) ------------------------------------------------------
    def map_checks(self, cases: dict) -> dict:
        """Over every kinematics sample of every case: sigma_min of A (the gimbal's own singularity, memo 72), the per-axis rate gains
        |row_j(A^-1)|, and sigma_min of the model chain's H at the same orientation (the hinge-side singularity the entry avoids)."""
        out = {}
        for cid, case in cases.items():
            q = np.concatenate([np.array(k["theta"][self.id], float) for k in case["kinematics"]], axis=1)
            A = self.gimbal_axes(q)
            sA = np.linalg.svd(A, compute_uv=False)[:, -1]
            gains = np.linalg.norm(np.linalg.inv(A), axis=2)
            theta = self.inverse(q)
            sH = self.hinge_sigma_min(theta)
            out[cid] = {"samples": int(q.shape[1]), "gimbal_sigma_min": float(np.round(sA.min(), 9)),
                        "gimbal_singular_samples": int((sA < SINGULAR).sum()),
                        "rate_gain_range": [[float(np.round(gains[:, j].min(), 9)), float(np.round(gains[:, j].max(), 9))] for j in range(3)],
                        "hinge_chain_sigma_min": float(np.round(sH.min(), 9)), "hinge_chain_singular_samples": int((sH < SINGULAR).sum()),
                        "singular_tolerance": SINGULAR}
        return {"gimbal": out}
