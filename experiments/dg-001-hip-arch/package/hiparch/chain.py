"""The exact map from the model's hip hinges to a hip mechanism whose two main axes are turned about the vertical (adr-0035 D1, pose-dependent).

The model's hip is three serial hinges through the hip joint centre: flexion about a1 (pelvis-fixed), adduction about a2 (carried by flexion), rotation about a3 (the thigh's long
axis, carried by both). The mechanism is the same kind of chain with its first two axes turned by `phi` about the vertical at the zero pose:

    b1 = cos(phi) a1 + sin(phi) a2      pelvis-fixed
    b2 = -sin(phi) a1 + cos(phi) a2     carried by the first
    b3 = a3                             the thigh's long axis, carried by both (the rotation unit stays where the model has it)

At phi = 0 it is the model's chain. For any other phi the two chains reach the same orientations with different angles, and the relation between their rates depends on the pose:
with the angular velocity of the thigh in the pelvis written both ways, A(q) qdot = B(p) pdot, so pdot = M qdot with M = B^-1 A, and by virtual work tau_p = M^-T tau_q. A constant
Jacobian (hiparch/layouts.rotated) is this map at the zero pose only.

`to_chain` returns the case in the mechanism's coordinates (angles p, rates, accelerations, torques about b1, b2, b3), so every row of hiparch/rows applies to it with a constant map from
mechanism axes to actuator ports. The chain is singular where the thigh's axis lies along b1 (p2 = +-90 degrees); `to_chain` reports the largest |p2| it met.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from .demand import Case, spectral_derivative

A1, A2, A3 = np.array([0.0, -1.0, 0.0]), np.array([1.0, 0.0, 0.0]), np.array([0.0, 0.0, 1.0])     # the right hip's hinge axes (sim/models/freyja.xml), clinical-positive


def rot(axis, angle) -> np.ndarray:
    """Rotation matrices about a unit axis for an array of angles: (..., 3, 3) (Rodrigues)."""
    a = np.asarray(axis, float)
    K = np.array([[0.0, -a[2], a[1]], [a[2], 0.0, -a[0]], [-a[1], a[0], 0.0]])
    ang = np.asarray(angle, float)[..., None, None]
    return np.eye(3) + np.sin(ang) * K + (1.0 - np.cos(ang)) * (K @ K)


def model_rotation(q) -> np.ndarray:
    """The thigh's orientation in the pelvis for hinge angles q (..., 3): R = Rot(a1, q1) Rot(a2, q2) Rot(a3, q3)."""
    q = np.asarray(q, float)
    return rot(A1, q[..., 0]) @ rot(A2, q[..., 1]) @ rot(A3, q[..., 2])


def axes(phi_deg: float) -> tuple:
    c, s = np.cos(np.radians(phi_deg)), np.sin(np.radians(phi_deg))
    return c * A1 + s * A2, -s * A1 + c * A2, A3.copy()


def solve(q, phi_deg: float) -> tuple:
    """(p, M) for hinge angles q (..., 3): the mechanism's angles and the rate map pdot = M qdot, M (..., 3, 3)."""
    q = np.asarray(q, float)
    b1, b2, b3 = axes(phi_deg)
    R1, R2 = rot(A1, q[..., 0]), rot(A2, q[..., 1])
    R12 = R1 @ R2
    R = R12 @ rot(A3, q[..., 2])
    t = R @ b3                                                   # the thigh's long axis in the pelvis
    sgn = float(np.cross(b2, b3) @ b1)                           # b2 x b3 = +-b1
    n = np.cross(b1, b3)
    p2 = np.arcsin(np.clip(sgn * (t @ b1), -1.0, 1.0))
    p1 = np.arctan2(t @ n, t @ b3)
    Q12 = rot(b1, p1) @ rot(b2, p2)
    R3 = np.swapaxes(Q12, -1, -2) @ R                            # = Rot(b3, p3)
    x = np.array([1.0, 0.0, 0.0])
    p3 = np.arctan2((R3 @ x) @ np.cross(b3, x), (R3 @ x) @ x)
    A = np.stack([np.broadcast_to(A1, t.shape), R1 @ A2, R12 @ A3], axis=-1)
    B = np.stack([np.broadcast_to(b1, t.shape), rot(b1, p1) @ b2, t], axis=-1)
    M = np.linalg.solve(B, A)
    return np.stack([p1, p2, p3], axis=-1), M


def to_chain(case: Case, phi_deg: float) -> Case:
    """The case in the mechanism's coordinates. Rates by M, torques by M^-T (power is kept sample by sample), accelerations as the derivative of the mapped rates over the stride (a
    static case keeps zero)."""
    if abs(phi_deg) < 1e-12:
        return case
    p, M = solve(case.q, phi_deg)
    pd = np.einsum("...ij,...j->...i", M, case.qd)
    tau = np.einsum("...ji,...j->...i", np.linalg.inv(M), case.tau)
    static = bool(case.info.get("static"))
    pdd = np.zeros_like(pd) if static else spectral_derivative(pd, case.dt * case.q.shape[1])
    info = dict(case.info, phi_deg=float(phi_deg), p2_abs_max_deg=float(np.degrees(np.abs(p[..., 1]).max())))
    return replace(case, q=p, qd=pd, qdd=pdd, tau=tau, info=info)
