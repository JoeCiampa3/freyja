"""
The cable types (adr-0035 D2, D5, D6): `cable_pair` and `bowden`.

`bowden`: a capstan of radius r_cap on the joint axis, a cable through a conduit with total bend sum theta, and a drum of radius r_drum on the actuator's
output. Rotary in, rotary out: theta_out = N theta_in with N = r_cap / r_drum (the cable's speed is omega_in r_cap = omega_out r_drum). Its efficiency is
the capstan's times the conduit's, eta = eta_cap e^(-mu sum theta) (the capstan equation; adr-0035 D6(b)), so the drum torque is
tau_in e^(mu sum theta) / (N eta_cap) where the actuator drives and tau_in eta_cap / (N e^(mu sum theta)) where it is driven: the packaging screen's own
chain (analysis/shoulder_packaging.py, to_actuator and chain_closed_form). mu is a friction coefficient with a range: the map is made at both ends.
Without `preload` the element models one cable's tension against the joint torque. With the optional `preload` P (N; memo 94 decision 2, approved
by Joe 2026-12-07) it maps a closed loop: both strands run through the conduit, at the joint P + F / 2 and P - F / 2 with F = tau_in / (r_cap
eta_cap^+-1) (eta_cap by adr-0009 D2(c)'s quadrant), and each strand's tension grows by e^(s) where it moves toward the drum and falls by e^(-s) where
it moves away, s = mu sum theta. While both strands are taut (|F| / 2 <= P) the drum torque is

    tau_out = r_drum (F cosh s + sigma 2 P sinh s),

sigma the sense of motion: sign tau_in where the input drives (tau_in omega_in >= 0, the static hold included, so a hold carries the friction against
the load, the larger case), -sign tau_in where it is driven, sign omega_in (else +1) at tau_in = 0. Once one strand is slack the loop is the single
strand and the map is the unpreloaded one. The preload's share, tau_out less the single-strand map, is reported per sample as `preload_friction_Nm`;
its magnitude is at most 2 P r_drum sinh s, reached at zero load. P is the joint-side mean tension, the `cable_pair`'s preload. G1 for this element
compares the map with the strand-by-strand chain (`expected_power`), since its losses are not one eta.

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
    optional = ("preload",)
    units = {"r_cap": "mm", "r_drum": "mm", "capstan_efficiency": "1", "mu": "1", "bend": "deg", "preload": "N"}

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

    @property
    def preloaded(self) -> bool:
        return "preload" in self.p

    @property
    def summary_extra(self):
        if not self.preloaded:
            return None
        return {"preload_N": float(self.p["preload"]),
                "eta_note": "eta_range is the single strand's eta_cap e^(-mu sum theta); the preload's friction is additive (extras preload_friction_Nm)"}

    @staticmethod
    def sense(tau, omega):
        """sigma per sample: the sense of motion that the conduit friction opposes (the module docstring)."""
        tau, omega = np.asarray(tau, float), np.asarray(omega, float)
        drive = tau * omega >= 0.0
        s = np.where(drive, np.sign(tau), -np.sign(tau))
        return np.where(s == 0.0, np.where(omega == 0.0, 1.0, np.sign(omega)), s)

    def _s(self, variant):
        return float(self.p["mu"][variant]) * math.radians(float(self.p["bend"]))

    def map(self, theta, omega, tau, variant="nominal"):
        out = super().map(theta, omega, tau, variant)
        if not self.preloaded:
            return out
        tau_in, om_in = np.atleast_2d(np.asarray(tau, float))[0], np.atleast_2d(np.asarray(omega, float))[0]
        single = -out.tau[0] if self.mutation == "sign" else out.tau[0]
        ideal = tau_in * self.N if self.mutation == "transpose" else tau_in / self.N
        ec = float(self.p["capstan_efficiency"])
        ideal_c = np.where(tau_in * om_in >= 0.0, ideal / ec, ideal * ec)
        r_d, P, s = float(self.p["r_drum"]) / 1000.0, float(self.p["preload"]), self._s(variant)
        taut = np.abs(ideal_c / r_d) / 2.0 <= P
        full = np.where(taut, ideal_c * math.cosh(s) + self.sense(tau_in, om_in) * 2.0 * P * r_d * math.sinh(s), single)
        friction = full - single
        out.tau = (-full if self.mutation == "sign" else full)[None]
        out.extras = {**out.extras, "preload_friction_Nm": friction[None]}
        return out

    def strand_tensions(self, tau, omega, variant="nominal"):
        """(strand a at the joint, strand b at the joint, a at the drum, b at the drum), N: each strand carried along the conduit on its own."""
        tau, omega = np.asarray(tau, float), np.asarray(omega, float)
        ec, r_c, P, s = float(self.p["capstan_efficiency"]), float(self.p["r_cap"]) / 1000.0, float(self.p.get("preload", 0.0)), self._s(variant)
        F = np.where(tau * omega >= 0.0, tau / ec, tau * ec) / r_c
        taut = np.abs(F) / 2.0 <= P
        a = np.where(taut, P + F / 2.0, np.maximum(F, 0.0))
        b = np.where(taut, P - F / 2.0, np.maximum(-F, 0.0))
        up = self.sense(tau, omega) > 0.0                      # strand a moves toward the drum
        return a, b, a * np.exp(np.where(up, s, -s)), b * np.exp(np.where(up, -s, s))

    def expected_power(self, s_in, variant="nominal"):
        """G1 for a preloaded element: the drum's power from the strand-by-strand chain, at the true ratio (None without a preload: eta's rule)."""
        if not self.preloaded:
            return None
        _, _, a_d, b_d = self.strand_tensions(s_in.tau[0], s_in.omega[0], variant)
        return float(self.p["r_drum"]) / 1000.0 * (a_d - b_d) * self.N * s_in.omega[0]

    def map_checks(self, cases: dict, doc: dict) -> dict:
        """D6 (G7's quantity): per case, the largest gap between the bound and nominal port torques, in each quadrant class."""
        out, loop = {}, {"slack": 0, "samples": 0, "req": 0.0}
        ec, r_c = float(self.p["capstan_efficiency"]), float(self.p["r_cap"]) / 1000.0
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
                # G7 signed: the actuator's torque along the motion is never lower at the bound. Without a preload this is |bnd| - |nom| where
                # driving and |nom| - |bnd| where driven; with one, a driven sample's torque can change sign as friction overtakes the load.
                worst_order = min(worst_order, float((self.sense(up, om) * (bnd - nom)).min(initial=0.0)))
                if self.preloaded and case["recurrence"] == "recurring":
                    half = np.abs(np.where(up * om >= 0.0, up / ec, up * ec)) / r_c / 2.0
                    loop["slack"] += int((half > float(self.p["preload"])).sum())
                    loop["samples"] += int(half.size)
                    loop["req"] = max(loop["req"], float(half.max(initial=0.0)))
            out[cid] = {"bound_minus_nominal_abs_tau_Nm": {"driving_max": round(drive_gap, 9), "driven_min": round(driven_gap, 9)},
                        "order_violation_Nm": round(worst_order, 12)}
        res = {f"friction_variants/{self.id}": out}
        if self.preloaded:
            # The loop's own D5(a): both strands taut where |F| / 2 <= P, F the joint-side strand difference after the capstan's eta (the module
            # docstring). The cable_pair's check reads |tau| / (2 r) without eta_cap; this one is what decides the Bowden's taut or slack regime.
            res[f"preload_loop/{self.id}"] = {
                "preload_N": float(self.p["preload"]), "required_N": round(loop["req"], 6), "slack_samples": loop["slack"], "samples": loop["samples"],
                "recurring_cases": sorted(cid for cid, c in cases.items() if c["recurrence"] == "recurring"), "pass": loop["slack"] == 0,
                "rule": "adr-0035 D5(a) on the strand difference after eta_cap (adr-0009 D2(c))"}
        return res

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
