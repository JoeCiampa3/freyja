"""
The `ballscrew_lever` type (adr-0035 D2; the actuator map brief's decision 2: built ahead of the elbow's concept, on synthetic fixtures).

A rotary hinge driven by a screw on a lever. In the lever's plane, with the hinge at the origin: the lever's tip is at a u(theta + theta0), a the arm,
theta0 the lever's angle at hinge zero, u(b) = (cos b, sin b); the screw turns about a trunnion pivot fixed at P; the nut is pinned at the tip. The
screw length is s(theta) = |a u(theta + theta0) - P|, the nut's travel s - s(0), and the screw's angle phi = 2 pi (s(theta) - s(0)) / L for lead L.

    ds/dtheta = a |P| sin(theta + theta0 - gamma) / s     (gamma the angle of P; the screw line's distance from the hinge)
    J = d phi / d theta = (2 pi / L) ds/dtheta

The nut force is tau_hinge / (ds/dtheta) (ideal), reported per sample as `nut_force_N`; the ideal screw torque is that force times L / (2 pi), and the
screw efficiency applies by the direction of power flow (adr-0035 D1). h is invertible on either side of the dead centres (ds/dtheta = 0):
theta = gamma - theta0 +- acos((a^2 + |P|^2 - s^2) / (2 a |P|)), the sign that of the side theta = 0 is on.

Parameters: arm (mm), pivot ([x, y], mm), theta0 (deg), lead (mm), screw_efficiency (1). The port is the screw (a frameless motor on it, or a stage).
"""
from __future__ import annotations

import math

import numpy as np

from .elements import Element, admit


@admit
class BallscrewLever(Element):
    type = "ballscrew_lever"
    required = ("arm", "pivot", "theta0", "lead", "screw_efficiency")
    units = {"arm": "mm", "pivot": "mm", "theta0": "deg", "lead": "mm", "screw_efficiency": "1"}

    def __init__(self, spec, params, side="right"):
        super().__init__(spec, params, side)
        self.a = float(params["arm"]) / 1000.0
        self.P = np.array(params["pivot"], float) / 1000.0
        self.t0 = math.radians(float(params["theta0"]))
        self.L = float(params["lead"]) / 1000.0
        self.gamma = math.atan2(self.P[1], self.P[0])
        self.d = float(np.hypot(*self.P))
        self.s0 = self._s(np.array([0.0]))[0]
        self.branch = 1.0 if math.sin(self.t0 - self.gamma) >= 0 else -1.0

    def _s(self, theta):
        b = theta + self.t0
        return np.hypot(self.a * np.cos(b) - self.P[0], self.a * np.sin(b) - self.P[1])

    def _ds(self, theta):
        return self.a * self.d * np.sin(theta + self.t0 - self.gamma) / self._s(theta)

    def h(self, theta):
        return 2.0 * math.pi * (self._s(theta) - self.s0) / self.L

    def jacobian(self, theta):
        return (2.0 * math.pi / self.L * self._ds(theta[0]))[:, None, None]

    def inverse(self, phi):
        s = self.s0 + np.asarray(phi, float) * self.L / (2.0 * math.pi)
        c = np.clip((self.a ** 2 + self.d ** 2 - s ** 2) / (2.0 * self.a * self.d), -1.0, 1.0)
        return self.gamma - self.t0 + self.branch * np.arccos(c)

    def efficiency(self, theta, variant="nominal"):
        return float(self.p["screw_efficiency"])

    def extras(self, s_in, s_out):
        return {"nut_force_N": s_in.tau / self._ds(s_in.theta[0])[None]}
