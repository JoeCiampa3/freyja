"""
The cable types (adr-0035 D2, D5, D6): `cable_pair` and `bowden`.

`bowden`: a capstan of radius r_cap on the joint axis, a cable through a conduit with total bend sum theta, and a drum of radius r_drum on the actuator's
output. Rotary in, rotary out: theta_out = N theta_in with N = r_cap / r_drum (the cable's speed is omega_in r_cap = omega_out r_drum). Its efficiency is
the capstan's times the conduit's, eta = eta_cap e^(-mu sum theta) (the capstan equation; adr-0035 D6(b)), so the drum torque is
tau_in e^(mu sum theta) / (N eta_cap) where the actuator drives and tau_in eta_cap / (N e^(mu sum theta)) where it is driven: the packaging screen's own
chain (analysis/shoulder_packaging.py, to_actuator and chain_closed_form). mu is a friction coefficient with a range: the map is made at both ends.
The element models one cable's tension against the joint torque. With a preloaded pair through the conduit both strands carry friction, which this
element omits: the drive file states the omission and its bound (adr-0035 D6(a)).

`cable_pair`: a preloaded capstan pair at the joint, radius r, preload P (adr-0035 D5). Kinematically the identity on the joint axis (the pair moves with
the capstan); it keeps both side tensions as outputs, per sample: while both sides are taut, P + tau / (2 r) and P - tau / (2 r); once one is slack
(P < |tau| / (2 r)), |tau| / r and 0 (D5(c)). Its slack-side margin is P - |tau| / (2 r). Its map check is D5(a) over every sample of every recurring case.
"""
from __future__ import annotations

import math

import numpy as np

from .elements import Element, admit


def _ones(theta):
    return np.ones((theta.shape[1], 1, 1))


@admit
class Bowden(Element):
    type = "bowden"
    friction = ("mu",)
    required = ("r_cap", "r_drum", "capstan_efficiency", "mu", "bend")
    units = {"r_cap": "mm", "r_drum": "mm", "capstan_efficiency": "1", "mu": "1", "bend": "deg"}

    @property
    def N(self) -> float:
        return float(self.p["r_cap"]) / float(self.p["r_drum"])

    def h(self, theta):
        return self.N * theta

    def jacobian(self, theta):
        return self.N * _ones(theta)

    def efficiency(self, theta, variant="nominal"):
        mu = float(self.p["mu"][variant])
        return float(self.p["capstan_efficiency"]) * math.exp(-mu * math.radians(float(self.p["bend"])))

    def map_checks(self, cases: dict, doc: dict) -> dict:
        """D6 (G7's quantity): per case, the largest gap between the bound and nominal port torques, in each quadrant class."""
        out = {}
        for cid, case in cases.items():
            drive_gap, driven_gap, worst_order = 0.0, 0.0, 0.0
            for t in case["trials"]:
                tau = t["tau"].get(self.id)
                if not isinstance(tau, dict):
                    continue
                nom, bnd = np.array(tau["nominal"])[0], np.array(tau["bound"])[0]
                up = t["tau"][self._input_node(doc)]
                up = np.array(up["nominal"] if isinstance(up, dict) else up)[0]
                om = np.array(case["kinematics"][self._kin_index(case, t["kin"])]["omega"][self._input_node(doc)])[0]
                drv = up * om >= 0
                d = np.abs(bnd) - np.abs(nom)
                drive_gap = max(drive_gap, float(d[drv].max(initial=0.0)))
                driven_gap = min(driven_gap, float(d[~drv].min(initial=0.0)))
                worst_order = min(worst_order, float(d[drv].min(initial=0.0)), -float(d[~drv].max(initial=0.0)))
            out[cid] = {"bound_minus_nominal_abs_tau_Nm": {"driving_max": round(drive_gap, 9), "driven_min": round(driven_gap, 9)},
                        "order_violation_Nm": round(worst_order, 12)}
        return {f"friction_variants/{self.id}": out}

    def _input_node(self, doc):
        for a in doc["actuators"]:
            ids = [e["id"] for e in a["chain"]]
            if self.id in ids:
                k = ids.index(self.id)
                return doc["coupling"]["id"] if k == 0 else ids[k - 1]
        raise KeyError(self.id)

    @staticmethod
    def _kin_index(case, kid):
        for i, k in enumerate(case["kinematics"]):
            if k["id"] == kid:
                return i
        raise KeyError(kid)


@admit
class CablePair(Element):
    type = "cable_pair"
    vacuous_mutations = ("transpose",)       # J = 1, its own transpose and inverse
    required = ("radius", "preload")
    units = {"radius": "mm", "preload": "N"}

    def h(self, theta):
        return theta.copy()

    def jacobian(self, theta):
        return _ones(theta)

    def tensions(self, tau):
        """(side a, side b, slack-side margin), N, per sample, from the joint torque tau (N m)."""
        r = float(self.p["radius"]) / 1000.0
        P = float(self.p["preload"])
        half = tau / (2.0 * r)
        margin = P - np.abs(half)
        taut = margin >= 0.0
        a = np.where(taut, P + half, np.where(tau > 0, np.abs(tau) / r, 0.0))
        b = np.where(taut, P - half, np.where(tau < 0, np.abs(tau) / r, 0.0))
        return a, b, margin

    def extras(self, s_in, s_out):
        a, b, m = self.tensions(s_in.tau[0])
        return {"tension_a_N": a[None], "tension_b_N": b[None], "slack_margin_N": m[None]}

    def required_preload(self, taus) -> float:
        """D5(a): max |tau| / (2 r) over the given samples, N."""
        r = float(self.p["radius"]) / 1000.0
        return float(max(np.abs(np.asarray(t)).max() for t in taus)) / (2.0 * r)

    def map_checks(self, cases: dict, doc: dict) -> dict:
        """D5(a) over every sample of every recurring case: the least slack-side margin, the required preload, the largest taut-side tension."""
        rec = [c for c in cases.values() if c["recurrence"] == "recurring"]
        margins = [np.array(t["extras"][self.id]["slack_margin_N"]) for c in rec for t in c["trials"]]
        taut = [np.maximum(np.array(t["extras"][self.id]["tension_a_N"]), np.array(t["extras"][self.id]["tension_b_N"])) for c in rec for t in c["trials"]]
        taus = [np.array(t["tau"][self.id]) for c in rec for t in c["trials"]]
        least = float(min(m.min() for m in margins))
        return {f"preload/{self.id}": {
            "preload_N": float(self.p["preload"]), "required_N": round(self.required_preload(taus), 6),
            "least_slack_margin_N": round(least, 6), "taut_side_max_N": round(float(max(t.max() for t in taut)), 6),
            "recurring_cases": sorted(cid for cid, c in cases.items() if c["recurrence"] == "recurring"),
            "samples": int(sum(m.size for m in margins)), "pass": bool(least >= 0.0), "rule": "adr-0035 D5(a)"}}
