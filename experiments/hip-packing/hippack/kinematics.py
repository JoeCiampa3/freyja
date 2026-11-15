"""The hip sweep and the physical joint chains.

The sweep is `fy envelope foreign`'s default sampling (590 poses over the model's hip limits, read from `sim/models/freyja.xml`), and each sample's thigh orientation in the
pelvis frame is taken from `tools/envelope/foreign.foreign_poses` (MuJoCo forward kinematics, clinical signs from `checks/joint_polarity.yaml`); nothing about the hip is
typed here.

A physical chain is three orthonormal axes a1, a2, a3 (pelvis frame, neutral) through the HJC, composed as R = exp(a1 p1) exp(a2 p2) exp(a3 p3) (product of exponentials
with the neutral axes, the way MuJoCo composes the hinges of one body). Every sample's thigh orientation is decomposed into the chain's own angles p, so a chain that differs
from the model's reaches exactly the same thigh orientations; the levels' rotations follow. M = d q_model / d p is the Jacobian from the chain's angles to the model's.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.spatial.transform import Rotation

from . import paths  # noqa: F401  (puts the repo on sys.path)
from tools.envelope import foreign

FD_RAD = 1e-5            # central-difference step of M (rad): truncation error ~1e-10 relative, far below any reported digit


def _exp(axis, ang_rad):
    return Rotation.from_rotvec(np.outer(np.atleast_1d(ang_rad), axis)).as_matrix()


def decompose(R, axes) -> np.ndarray:
    """(n, 3) degrees: the angles p of the chain `axes` (rows, orthonormal) with exp(a1 p1) exp(a2 p2) exp(a3 p3) = R. With Q = [a1 a2 a3] (made right-handed by flipping a3),
    Q^T R Q = Rx(p1) Ry(p2) Rz(p3): intrinsic X-Y-Z Euler angles."""
    A = np.asarray(axes, float)
    s = np.sign(np.linalg.det(A))
    Q = np.column_stack([A[0], A[1], s * A[2]])
    Rp = np.einsum("ji,njk,kl->nil", Q, np.asarray(R, float).reshape(-1, 3, 3), Q)
    p = Rotation.from_matrix(Rp).as_euler("XYZ", degrees=True)
    p[:, 2] *= s
    return p


def compose(p_deg, axes) -> np.ndarray:
    A = np.asarray(axes, float)
    p = np.radians(np.atleast_2d(p_deg))
    return _exp(A[0], p[:, 0]) @ _exp(A[1], p[:, 1]) @ _exp(A[2], p[:, 2])


def transverse_axes(psi_deg: float, kin: "Hip") -> np.ndarray:
    """Family A's chain: a1 in the transverse plane at psi degrees from anterior (+x) toward medial (+y for the right hip), a2 the transverse axis normal to it, a3 the
    model's rotation axis (vertical at neutral). psi = 90 puts a1 on the flexion axis line."""
    ps = np.radians(psi_deg)
    a1 = np.array([np.cos(ps), np.sin(ps), 0.0])
    a2 = np.array([-np.sin(ps), np.cos(ps), 0.0])
    return np.array([a1, a2, kin.model_axes[2]])


@dataclass
class Chain:
    axes: np.ndarray            # (3, 3)
    p_deg: np.ndarray           # (S, 3) chain angles per sample
    R: list                     # R[k] (S, 3, 3): rotation of level k about the HJC, pelvis frame; R[0] the identity, R[3] the thigh
    M: np.ndarray               # (S, 3, 3) d q_model / d p
    sigma_M: np.ndarray         # (S,) smallest singular value of M

    def range_deg(self, j) -> float:
        return float(np.ptp(self.p_deg[:, j]))

    def subset(self, mask) -> "Chain":
        """The chain on a subset of the sweep (a reduced range of motion, G-P2's ROM relaxation); sample indices then count within the subset."""
        m = np.asarray(mask, bool)
        return Chain(self.axes, self.p_deg[m], [r[m] for r in self.R], self.M[m], self.sigma_M[m])


class Hip:
    def __init__(self, model=None):
        self.model = model or foreign.load_model(paths.MODEL)
        self.joint_names, self.angles_deg = foreign.default_samples(self.model, "thigh_R")
        hj = foreign.joints_of(self.model, "thigh_R")
        fac = [foreign.clinical_factor(self.model, j["name"]) for j in hj]
        self.limits_deg = [tuple(sorted((f * j["range_deg"][0], f * j["range_deg"][1]))) for f, j in zip(fac, hj)]
        import mujoco
        b = mujoco.mj_name2id(self.model, mujoco.mjtObj.mjOBJ_BODY, "thigh_right")
        self.hjc = np.asarray(self.model.body_pos[b], float) * 1000.0           # the HJC in the pelvis model frame, mm
        rows = foreign.foreign_poses(self.model, "pelvis", "thigh_R", [0.0] * 6, self.joint_names, self.angles_deg)
        R_tp = Rotation.from_euler("xyz", rows[:, 3:], degrees=True).as_matrix()   # the pelvis frame's orientation in the thigh frame
        self.R_thigh = np.transpose(R_tp, (0, 2, 1))                              # the thigh's orientation in the pelvis frame
        # the model's own chain in clinical signs: the axis of each hinge such that a positive clinical angle is a positive rotation about it
        self.model_axes = np.array([f * np.asarray(j["axis"], float) / np.linalg.norm(j["axis"]) for f, j in zip(fac, hj)])
        self._chains = {}

    def q_model(self, R) -> np.ndarray:
        return decompose(R, self.model_axes)

    def chain(self, axes) -> Chain:
        A = np.asarray(axes, float)
        key = tuple(np.round(A, 12).ravel())
        if key in self._chains:
            return self._chains[key]
        if not np.allclose(A @ A.T, np.eye(3), atol=1e-9):
            raise ValueError("a chain's axes must be orthonormal")
        p = decompose(self.R_thigh, A)
        pr = np.radians(p)
        E = [_exp(A[k], pr[:, k]) for k in range(3)]
        R = [np.broadcast_to(np.eye(3), (len(p), 3, 3)).copy(), E[0], E[0] @ E[1], E[0] @ E[1] @ E[2]]
        M = np.zeros((len(p), 3, 3))
        for k in range(3):
            d = np.zeros(3)
            d[k] = np.degrees(FD_RAD)
            qp, qm = self.q_model(compose(p + d, A)), self.q_model(compose(p - d, A))
            M[:, :, k] = (qp - qm) / (2 * np.degrees(FD_RAD))
        sig = np.linalg.svd(M, compute_uv=False)[:, -1]
        ch = Chain(A, p, R, M, sig)
        self._chains[key] = ch
        return ch
