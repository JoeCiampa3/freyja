"""Hip layout families as constant actuator-to-hinge Jacobians (rows.Layout). Hinge order: flexion-extension, ab-adduction, internal-external
rotation, as the model has them (`sim/models/freyja.xml`: three serial hinges through the hip joint centre).

Families (the parameter vector p of each is what a search varies; n are external ratios, actuator turns per hinge turn):
    serial      one actuator per hinge: J = diag(n_fe, n_aa, n_ier)
    diff        two actuators share flexion and adduction through a differential, the third drives rotation:
                rows n_f [1, +k, 0], n_f [1, -k, 0], [0, 0, n_ier] (k = 1: equal drum radii on both axes)
    rotated     two actuators on two orthogonal axes in the flexion-adduction plane turned by psi from the model's (Joe's earlier 45/45
                anteromedial concept is psi = 45 deg, hip-packing brief family A): rows n_1 [cos, sin, 0], n_2 [-sin, cos, 0], [0, 0, n_ier]
    planar      any invertible 2 x 2 coupling of flexion and adduction, rotation apart (the bound on every two-actuator coupling)
    full        any invertible 3 x 3 coupling (the bound on every three-actuator layout, rotation's actuator sharing the walking load)
`eta` is one efficiency per actuator chain: 1.0 where the actuator sits on its hinge with no external element, else the cable stage's.
"""
from __future__ import annotations

import math

import numpy as np

from .rows import Layout

PORTS = ("a1", "a2", "a3")
CABLE_ETA = 0.95  # [design] the shoulder's capstan efficiency (data/shoulder/inputs/packaging.yaml#/capstan/efficiency, "[design, this brief]"): unsourced


def serial(units, n=(1.0, 1.0, 1.0), eta=None, name="serial") -> Layout:
    eta = eta if eta is not None else [1.0 if abs(x - 1.0) < 1e-12 else CABLE_ETA for x in n]
    return Layout(name, np.diag(n), list(units), list(eta), ["fe", "aa", "ier"])


def diff(units, n_f=1.0, k=1.0, n_ier=1.0, eta=None, name="diff") -> Layout:
    J = np.array([[n_f, n_f * k, 0.0], [n_f, -n_f * k, 0.0], [0.0, 0.0, n_ier]])
    eta = eta if eta is not None else [CABLE_ETA, CABLE_ETA, 1.0 if abs(n_ier - 1.0) < 1e-12 else CABLE_ETA]
    return Layout(name, J, list(units), list(eta), ["m1", "m2", "ier"])


def rotated(units, psi_deg=45.0, n1=1.0, n2=1.0, n_ier=1.0, eta=None, name="rotated") -> Layout:
    c, s = math.cos(math.radians(psi_deg)), math.sin(math.radians(psi_deg))
    J = np.array([[n1 * c, n1 * s, 0.0], [-n2 * s, n2 * c, 0.0], [0.0, 0.0, n_ier]])
    eta = eta if eta is not None else [CABLE_ETA, CABLE_ETA, 1.0 if abs(n_ier - 1.0) < 1e-12 else CABLE_ETA]
    return Layout(name, J, list(units), list(eta), ["m1", "m2", "ier"])


def planar(units, a, b, c, d, n_ier=1.0, eta=None, name="planar") -> Layout:
    J = np.array([[a, b, 0.0], [c, d, 0.0], [0.0, 0.0, n_ier]])
    eta = eta if eta is not None else [CABLE_ETA, CABLE_ETA, 1.0 if abs(n_ier - 1.0) < 1e-12 else CABLE_ETA]
    return Layout(name, J, list(units), list(eta), ["m1", "m2", "ier"])


def full(units, J, eta=None, name="full") -> Layout:
    return Layout(name, np.asarray(J, float).reshape(3, 3), list(units), list(eta if eta is not None else [CABLE_ETA] * 3), ["m1", "m2", "m3"])


def sigma_floor(J) -> float:
    """K's conditioning number (hip-packing brief, constraint 7): the smallest singular value of the hinge-to-actuator map, normalised so a
    decoupled 1:1 drive scores 1. For a constant J it is one number over the whole range of motion. Each actuator row is first scaled to unit
    largest entry... no: ratios are removed by normalising each row to unit Euclidean length, so that a pure gear ratio does not move it."""
    Jn = np.asarray(J, float)
    Jn = Jn / np.linalg.norm(Jn, axis=1, keepdims=True)
    return float(np.linalg.svd(Jn, compute_uv=False).min())
