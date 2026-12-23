"""Shared functions for dg-011-cfrp-method: source loader, laminate theory, statistics, notch rules.

Every published number comes from package/data/sources/*.yaml by entry id (see SCHEMA.md there). This file types no published
value. Units inside: MPa, mm, plain fractions.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import yaml
from scipy import stats

PKG = Path(__file__).resolve().parent.parent
SRC = PKG / "data" / "sources"
RESULTS = PKG / "data" / "results"

KSI = 6.894757  # MPa per ksi (definition of the pound-force and the inch)
MSI = 6894.757  # MPa per Msi
INCH = 25.4


# ---------------------------------------------------------------- sources

def load_entries() -> dict:
    out = {}
    for f in sorted(SRC.glob("*.yaml")):
        doc = yaml.safe_load(f.read_text(encoding="utf-8"))
        for e in doc["entries"]:
            if e["id"] in out:
                raise ValueError(f"duplicate entry id {e['id']}")
            out[e["id"]] = e
    return out


_E = None


def val(entry_id: str) -> float:
    """The entry's value in MPa, mm or a plain fraction (percent becomes a fraction)."""
    global _E
    if _E is None:
        _E = load_entries()
    e = _E[entry_id]
    v = float(e["value"])
    u = str(e["unit"]).strip()
    if u == "ksi":
        return v * KSI
    if u == "Msi":
        return v * MSI
    if u == "GPa":
        return v * 1000.0
    if u == "in":
        return v * INCH
    if u.startswith("%"):
        return v / 100.0
    return v


def has(entry_id: str) -> bool:
    global _E
    if _E is None:
        _E = load_entries()
    return entry_id in _E


def load_cases() -> dict:
    return yaml.safe_load((PKG / "data" / "cases.yaml").read_text(encoding="utf-8"))


def write_result(name: str, obj) -> Path:
    RESULTS.mkdir(parents=True, exist_ok=True)
    p = RESULTS / name
    p.write_text(json.dumps(obj, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return p


# ---------------------------------------------------------------- statistics

def k_factor(n: int, coverage: float = 0.90, confidence: float = 0.95) -> float:
    """One-sided normal tolerance factor: mean - k*s lies below `coverage` of the population with `confidence`.

    Exact, from the noncentral t distribution. coverage 0.90 is the B-basis, 0.99 the A-basis.
    """
    if n < 2:
        raise ValueError("n must be at least 2")
    z = stats.norm.ppf(coverage)
    return float(stats.nct.ppf(confidence, df=n - 1, nc=z * math.sqrt(n)) / math.sqrt(n))


def design_value(mean: float, cv: float, n: int, cv_floor: float, coverage: float = 0.90) -> float:
    """The method's statistical lower value: mean * (1 - k(n) * max(cv, cv_floor))."""
    return mean * (1.0 - k_factor(n, coverage) * max(cv, cv_floor))


# ---------------------------------------------------------------- laminate theory (in-plane, symmetric, balanced)

def q_matrix(e1, e2, g12, nu12):
    nu21 = nu12 * e2 / e1
    d = 1.0 - nu12 * nu21
    return np.array([[e1 / d, nu12 * e2 / d, 0.0], [nu12 * e2 / d, e2 / d, 0.0], [0.0, 0.0, g12]])


def t_sigma(theta_deg):
    c, s = math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))
    return np.array([[c * c, s * s, 2 * c * s], [s * s, c * c, -2 * c * s], [-c * s, c * s, c * c - s * s]])


def t_eps(theta_deg):
    c, s = math.cos(math.radians(theta_deg)), math.sin(math.radians(theta_deg))
    return np.array([[c * c, s * s, c * s], [s * s, c * c, -c * s], [-2 * c * s, 2 * c * s, c * c - s * s]])


def qbar(q, theta_deg):
    return np.linalg.inv(t_sigma(theta_deg)) @ q @ t_eps(theta_deg)


def expand(layup: dict) -> list:
    """{'half': [45, 0, -45, 90], 'repeat': 2} -> the full symmetric list of ply angles."""
    half = list(layup["half"]) * int(layup.get("repeat", 1))
    return half + half[::-1]


class Laminate:
    """Equal-thickness plies, in-plane loading only. Stresses are laminate-average (force per unit width over thickness)."""

    def __init__(self, angles, e1, e2, g12, nu12):
        self.angles = list(angles)
        self.q = q_matrix(e1, e2, g12, nu12)
        n = len(self.angles)
        self.abar = sum(qbar(self.q, a) for a in self.angles) / n  # A / thickness
        self.s = np.linalg.inv(self.abar)

    @property
    def ex(self):
        return 1.0 / self.s[0, 0]

    @property
    def ey(self):
        return 1.0 / self.s[1, 1]

    @property
    def gxy(self):
        return 1.0 / self.s[2, 2]

    @property
    def nuxy(self):
        return -self.s[1, 0] / self.s[0, 0]

    def kt_inf(self):
        """Stress concentration at a circular hole in an infinite orthotropic plate loaded along x (Lekhnitskii)."""
        return 1.0 + math.sqrt(2.0 * (math.sqrt(self.ex / self.ey) - self.nuxy) + self.ex / self.gxy)

    def strain(self, sigma_x=1.0):
        return self.s @ np.array([sigma_x, 0.0, 0.0])

    def ply_states(self, sigma_x=1.0):
        """Per distinct ply angle: (angle, strain in ply axes, stress in ply axes) at laminate stress sigma_x."""
        eps = self.strain(sigma_x)
        out = []
        for a in sorted(set(self.angles)):
            e_ply = t_eps(a) @ eps
            out.append((a, e_ply, self.q @ e_ply))
        return out


def tsai_wu_load_factor(sig, xt, xc, yt, yc, s):
    """Positive multiplier on the ply stress state (s1, s2, t12) that reaches the Tsai-Wu surface. F12* = -0.5."""
    f1, f2 = 1.0 / xt - 1.0 / xc, 1.0 / yt - 1.0 / yc
    f11, f22, f66 = 1.0 / (xt * xc), 1.0 / (yt * yc), 1.0 / (s * s)
    f12 = -0.5 * math.sqrt(f11 * f22)
    a = f11 * sig[0] ** 2 + f22 * sig[1] ** 2 + f66 * sig[2] ** 2 + 2 * f12 * sig[0] * sig[1]
    b = f1 * sig[0] + f2 * sig[1]
    return (-b + math.sqrt(b * b + 4 * a)) / (2 * a)


def max_stress_load_factor(sig, xt, xc, yt, yc, s):
    lf = []
    lf.append((xt if sig[0] > 0 else xc) / abs(sig[0]) if sig[0] else math.inf)
    lf.append((yt if sig[1] > 0 else yc) / abs(sig[1]) if sig[1] else math.inf)
    lf.append(s / abs(sig[2]) if sig[2] else math.inf)
    return min(lf)


# ---------------------------------------------------------------- holes

def finite_width_factor(d, w):
    """Isotropic finite-width correction for a centred hole (Heywood form): Kt_finite / Kt_infinite."""
    r = d / w
    return (2.0 + (1.0 - r) ** 3) / (3.0 * (1.0 - r))


def point_stress_ratio(d, w, d0, kt_inf):
    """Notched over unnotched strength, Whitney-Nuismer point-stress rule with the Konish-Whitney stress field.

    The laminate fails when the stress d0 in from the hole edge reaches the unnotched strength. Finite width by the isotropic factor.
    """
    xi = (d / 2.0) / (d / 2.0 + d0)
    infinite = 2.0 / (2.0 + xi ** 2 + 3.0 * xi ** 4 - (kt_inf - 3.0) * (5.0 * xi ** 6 - 7.0 * xi ** 8))
    return infinite / finite_width_factor(d, w)


def hole_fibre_strain(d, w, x, nu, directions=(0.0, 45.0, -45.0, 90.0), steps=181):
    """Largest tensile strain along any of the fibre `directions`, x in from the edge of a hole, over the far-field strain.

    Isotropic in-plane field round a hole in a wide plate under tension along 0 deg (Kirsch), so it holds for a quasi-isotropic
    laminate only. Searched round the whole hole. Finite width by the same isotropic factor the stress rules use.
    Returns (ratio, angle round the hole in deg from the load direction, fibre direction in deg).
    """
    a = ((d / 2.0) / (d / 2.0 + x)) ** 2
    best = (0.0, 0.0, 0.0)
    for i in range(steps):
        th = math.pi * i / (steps - 1)
        c2, s2 = math.cos(2 * th), math.sin(2 * th)
        s_rr = 0.5 * (1 - a) + 0.5 * (1 - 4 * a + 3 * a * a) * c2
        s_tt = 0.5 * (1 + a) - 0.5 * (1 + 3 * a * a) * c2
        t_rt = -0.5 * (1 + 2 * a - 3 * a * a) * s2
        e_rr, e_tt, g_rt = s_rr - nu * s_tt, s_tt - nu * s_rr, 2 * (1 + nu) * t_rt      # times the far-field strain
        for phi in directions:
            b = math.radians(phi) - th
            e = e_rr * math.cos(b) ** 2 + e_tt * math.sin(b) ** 2 + g_rt * math.sin(b) * math.cos(b)
            if e > best[0]:
                best = (e, math.degrees(th), phi)
    return best[0] * finite_width_factor(d, w), best[1], best[2]


def fit_d0_strain(d, w, nu, ratio):
    """d0 at which the strain read (hole_fibre_strain) reproduces a measured notched/unnotched strength ratio."""
    lo, hi = 1e-4, 200.0
    f = lambda x: 1.0 / hole_fibre_strain(d, w, x, nu)[0]
    if not (f(lo) < ratio < f(hi)):
        return None
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if f(mid) < ratio:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def fit_d0(d, w, kt_inf, ratio):
    """d0 that reproduces a measured notched/unnotched strength ratio (bisection; ratio rises with d0)."""
    lo, hi = 1e-4, 200.0
    if not (point_stress_ratio(d, w, lo, kt_inf) < ratio < point_stress_ratio(d, w, hi, kt_inf)):
        return None
    for _ in range(200):
        mid = 0.5 * (lo + hi)
        if point_stress_ratio(d, w, mid, kt_inf) < ratio:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)
