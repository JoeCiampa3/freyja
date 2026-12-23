"""adr-0035 D1's map and adr-0009 D3/D4's statistics and rows for one hip layout.

A layout is a constant actuator-to-hinge Jacobian J (actuator rates = J @ hinge rates, rows are actuators, columns the hinges fe, aa, ier), one
efficiency per actuator chain and one catalog unit per port. Torques map by virtual work: tau_act = J^-T tau_hinge (adr-0035 D1), so load sharing
between coupled actuators is fixed by J. Efficiency is applied per actuator in the direction of its own power flow (adr-0009 D2c): the demand at
the port is divided by eta where the actuator drives and multiplied by eta where it is driven. Then the candidate's own inertia torque and its
cited friction are added (adr-0009 D3), and every statistic is taken on the result (D2b: after the map).

Rows (adr-0009 D4, balance class: the hip is on the chain between a foot and the thorax):
    envelope        every sample of the recurring cases, 1.5 x torque inside the boundary with torque no higher than T_rep
    recurring peak  the 95th percentile across trials of each trial's largest |torque|, x 1.5, against T_rep
    tail            the largest |torque| of any trial, x 1.0, against T_mom, and every sample inside the boundary with torque up to T_mom
    thermal         the pooled time-weighted RMS of each continuous case, x 1.25, against T_cont; the largest case governs
    life            unrated (no catalog entry here cites a life rating): the cubic mean is reported, the row does not close
Utilization u = factor x demand / capability; a row passes at u <= 1. For the two boundary rows the utilization of a sample is taken along
the torque axis at the sample's own speed (speed takes no factor, D4), and a sample faster than the no-load speed has no torque capability at
all: its utilization is infinite and it is counted as a speed exceedance.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from .catalog import Unit
from .demand import Case

FACTORS = {"envelope": 1.5, "recurring_peak": 1.5, "tail": 1.0, "thermal": 1.25}  # adr-0009 D4, balance class
PCTL = 95.0   # adr-0009 D3(b)
BIG = 1.0e6   # stands for an infinite utilization in a number an optimiser can rank


@dataclass
class Layout:
    name: str
    J: np.ndarray            # (n_act, 3): actuator rate per hinge rate
    units: list              # one Unit per actuator port
    eta: list                # one efficiency per actuator chain (1.0: on-axis, no external element)
    ports: list              # port names
    note: str = ""

    def __post_init__(self):
        self.J = np.asarray(self.J, float)
        if self.J.shape != (len(self.units), 3) or len(self.eta) != len(self.units) or len(self.ports) != len(self.units):
            raise ValueError(f"{self.name}: J {self.J.shape}, {len(self.units)} units, {len(self.eta)} eta, {len(self.ports)} ports")
        if self.J.shape[0] != 3:
            raise ValueError(f"{self.name}: adr-0035 D2 admits a non-square element only with a recorded load-sharing rule; gang units on a port instead")


def port_trials(case: Case, layout: Layout) -> tuple:
    """(torque, speed) at every actuator port for every sample of the case: arrays (trials, frames, n_act)."""
    J = layout.J
    Jinv = np.linalg.inv(J)
    w = case.qd @ J.T
    a = case.qdd @ J.T
    tau = case.tau @ Jinv           # row-vector form of J^-T tau
    eta = np.asarray(layout.eta, float)
    driving = tau * w > 0.0
    tau = np.where(driving, tau / eta, tau * eta)
    inertia = np.array([u.inertia for u in layout.units])
    friction = np.array([u.friction for u in layout.units])
    tau = tau + inertia * a + friction * np.sign(w)
    return tau, w


def _allow(unit: Unit, tau, w, cap):
    """Torque allowed at each sample's own speed, with the torque cap `cap` (T_rep or T_mom)."""
    aw = np.abs(w)
    motoring = tau * w > 0.0
    bound = np.clip(unit.t_boundary(aw), 0.0, None)
    return np.where(motoring, np.minimum(cap, bound), np.where(aw <= unit.w_noload, cap, 0.0))


def _ray(demand, allow):
    with np.errstate(divide="ignore", invalid="ignore"):
        u = np.where(allow > 0.0, demand / np.where(allow > 0.0, allow, 1.0), np.where(demand > 1e-9, BIG, 0.0))
    return u


def unit_rows(unit: Unit, tau, w, dt, static: bool = False) -> dict:
    """Rows of one port for one case. tau, w: (trials, frames); dt: (trials,)."""
    at = np.abs(tau)
    peak = at.max(axis=1)
    weights = np.broadcast_to(np.asarray(dt, float)[:, None], tau.shape)
    rms = float(np.sqrt((tau ** 2 * weights).sum() / weights.sum()))
    aw = np.abs(w)
    rev = (aw * weights).sum()
    cubic = float(((at ** 3 * aw * weights).sum() / rev) ** (1.0 / 3.0)) if rev > 0 else None
    u_env = _ray(FACTORS["envelope"] * at, _allow(unit, tau, w, unit.t_rep))
    u_tail_b = _ray(FACTORS["tail"] * at, _allow(unit, tau, w, unit.t_mom))
    p95 = float(np.percentile(peak, PCTL))
    over = aw > unit.w_noload
    out = {
        "peak_p95_nm": p95, "peak_max_nm": float(peak.max()), "rms_nm": rms, "cubic_mean_nm": cubic,
        "speed_max_rad_s": float(aw.max()), "speed_p95_of_trial_max_rad_s": float(np.percentile(aw.max(axis=1), PCTL)),
        "u_envelope": float(u_env.max()), "envelope_outside_fraction": float((u_env > 1.0).mean()),
        "envelope_trials_outside_fraction": float((u_env.max(axis=1) > 1.0).mean()),
        "u_envelope_p95_of_trial_max": float(np.percentile(np.minimum(u_env.max(axis=1), BIG), PCTL)),
        "u_speed": float(aw.max() / unit.w_free), "speed_exceedance_fraction": float(over.mean()),
        "u_recurring_peak": FACTORS["recurring_peak"] * p95 / unit.t_rep,
        "u_tail_peak": FACTORS["tail"] * float(peak.max()) / unit.t_mom,
        "u_tail_boundary": float(u_tail_b.max()),
        "u_thermal": FACTORS["thermal"] * rms / unit.t_cont,
        "dissipation_w": rms ** 2 / unit.km ** 2,
    }
    return out


def envelope_per_trial(unit: Unit, tau, w) -> np.ndarray:
    """The envelope row's utilization of each trial (its worst sample): what unit_rows takes the maximum of."""
    return np.minimum(_ray(FACTORS["envelope"] * np.abs(tau), _allow(unit, tau, w, unit.t_rep)).max(axis=1), BIG)


CLOSING = ("u_envelope", "u_recurring_peak", "u_tail_peak", "u_tail_boundary", "u_thermal")


def evaluate(layout: Layout, cases: list) -> dict:
    """Every row of every port for every case, and u_L: the largest utilization over the rows that close, over the sizing cases."""
    res = {"layout": layout.name, "ports": {}, "u_L": 0.0, "binding": None}
    for case in cases:
        tau, w = port_trials(case, layout)
        for k, (port, unit) in enumerate(zip(layout.ports, layout.units)):
            r = unit_rows(unit, tau[:, :, k], w[:, :, k], case.dt)
            res["ports"].setdefault(port, {"unit": unit.id, "t_rep_rule": unit.trep_rule, "cases": {}})["cases"][case.name] = r
            if case.sizing:
                for row in CLOSING:
                    if r[row] > res["u_L"]:
                        res["u_L"], res["binding"] = r[row], {"port": port, "case": case.name, "row": row}
    return res


def u_L(layout: Layout, cases: list, rows=CLOSING) -> float:
    """The scalar an optimiser ranks: as evaluate()'s u_L, optionally over a subset of rows."""
    worst = 0.0
    for case in cases:
        if not case.sizing:
            continue
        tau, w = port_trials(case, layout)
        for k, unit in enumerate(layout.units):
            r = unit_rows(unit, tau[:, :, k], w[:, :, k], case.dt)
            worst = max(worst, max(r[row] for row in rows))
    return worst
