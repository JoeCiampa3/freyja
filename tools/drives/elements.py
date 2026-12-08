"""
The element formulation and the type registry (adr-0035 D1, D2, D8).

An element maps a state on its input coordinates (theta, omega, tau; arrays of shape (n_in, samples)) to a state on its output coordinates, the
actuator side. Its kinematics are theta_out = h(theta_in; p) with Jacobian J = d h / d theta_in at each sample:

    omega_out = J omega_in,      ideal tau_in = J^T tau_out, so tau_out = J^-T tau_in (J square and invertible).

Efficiency applies per element by the sign of the power at its input at each sample (adr-0009 D2(c)): where the output drives (tau_in . omega_in
>= 0, the static hold included) the output torque is divided by eta, where it is driven it is multiplied by eta. Every element here has one eta for all
its coordinates at a sample, so the rule scales the power by 1/eta or eta exactly.

Friction (adr-0035 D6(b)) enters as eta from a coefficient with a range: an element with friction parameters is mapped per `variant`, "nominal" or
"bound" (the upper end of each coefficient's range). Elements without friction ignore the variant.

`mutation` (G9 only, never set by the mapper): "sign" negates the output torque; "transpose" uses J^-1 for J^-T (for a scalar J, multiplies by J
instead of dividing).
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np


class DriveError(Exception):
    """A drive file, an element or a map cannot be built as adr-0035 states it. The message names the element and why."""


@dataclass
class State:
    theta: np.ndarray
    omega: np.ndarray
    tau: np.ndarray
    extras: dict = field(default_factory=dict)     # named per-sample channels an element reports beside its state (a cable pair's tensions)


class Element:
    type = ""
    n_in = 1
    n_out = 1
    friction: tuple = ()                 # names of parameters that are friction coefficients with a {nominal, bound} range
    vacuous_mutations: tuple = ()        # G9 mutations that cannot change this type's map (stated, not hidden)
    required: tuple = ()                 # parameter names the type needs
    optional: tuple = ()                 # parameter names the type reads when given
    units: dict = {}                     # parameter name -> the unit the type reads it in

    def __init__(self, spec: dict, params: dict, side: str = "right"):
        self.id = spec["id"]
        self.spec = spec
        self.p = params
        self.side = side
        self.mutation = None
        missing = [k for k in self.required if k not in params]
        if missing:
            raise DriveError(f"{self.id} ({self.type}): missing parameters {missing}")

    # -- kinematics ---------------------------------------------------------------------------------------------------------------------------
    def h(self, theta: np.ndarray) -> np.ndarray:
        raise NotImplementedError

    def jacobian(self, theta: np.ndarray) -> np.ndarray:
        """(samples, n_out, n_in)."""
        raise NotImplementedError

    def efficiency(self, theta: np.ndarray, variant: str = "nominal"):
        return 1.0

    def ratio(self, J: np.ndarray) -> np.ndarray:
        """The speed ratio per sample for the summary: J itself for a single coordinate; 1-D types only."""
        return J[:, 0, 0]

    def extras(self, s_in: State, s_out: State) -> dict:
        return {}

    # -- the map ------------------------------------------------------------------------------------------------------------------------------
    def map(self, theta, omega, tau, variant: str = "nominal") -> State:
        theta, omega, tau = (np.atleast_2d(np.asarray(a, float)) for a in (theta, omega, tau))
        if theta.shape[0] != self.n_in:
            raise DriveError(f"{self.id} ({self.type}): {theta.shape[0]} input coordinates, the type takes {self.n_in}")
        J = self.jacobian(theta)
        th_out = self.h(theta)
        om_out = np.einsum("soi,is->os", J, omega)
        if self.n_in == 1 and self.n_out == 1:
            j = J[:, 0, 0]
            ideal = (tau[0] * j if self.mutation == "transpose" else tau[0] / j)[None]
        else:
            Jt = J if self.mutation == "transpose" else np.swapaxes(J, 1, 2)
            ideal = np.linalg.solve(Jt, tau.T[:, :, None])[:, :, 0].T
        eta = self.efficiency(theta, variant)
        drive = np.einsum("is,is->s", tau, omega) >= 0.0
        tau_out = np.where(drive, ideal / eta, ideal * eta)
        if self.mutation == "sign":
            tau_out = -tau_out
        out = State(th_out, om_out, tau_out)
        out.extras = self.extras(State(theta, omega, tau), out)
        return out


REGISTRY: dict = {}


def admit(cls):
    """Enter a type in the registry. A type is admitted with its tests (adr-0035 D8); the tests name the gates each type passes."""
    REGISTRY[cls.type] = cls
    return cls


def make(spec: dict, params: dict, side: str = "right") -> Element:
    t = spec.get("type")
    if t not in REGISTRY:
        raise DriveError(f"{spec.get('id')}: type {t!r} is not admitted (admitted: {', '.join(sorted(REGISTRY))})")
    return REGISTRY[t](spec, params, side)


def _ones(theta, n_out=1, n_in=1):
    return np.ones((theta.shape[1], n_out, n_in))


@admit
class Direct(Element):
    """The identity (adr-0035 D2): an actuator on the hinge axis."""
    type = "direct"
    vacuous_mutations = ("transpose",)

    def h(self, theta):
        return theta.copy()

    def jacobian(self, theta):
        return _ones(theta)


@admit
class FixedRatio(Element):
    """A constant ratio N = omega_out / omega_in and efficiency eta (a belt, a gear stage outside the catalog unit). theta_out = N theta_in."""
    type = "fixed_ratio"
    required = ("ratio", "efficiency")
    units = {"ratio": "1", "efficiency": "1"}

    def h(self, theta):
        return self.p["ratio"] * theta

    def jacobian(self, theta):
        return self.p["ratio"] * _ones(theta)

    def efficiency(self, theta, variant="nominal"):
        return float(self.p["efficiency"])
