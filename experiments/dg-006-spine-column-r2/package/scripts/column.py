"""dg-006 column solver: one axis of the column, tendon groups preloaded against each other, drive shaft held (position control).

Entry point: python column.py [--quick] [--out DIR]  ->  package/data/column.json and package/data/column_tables.md (deterministic:
sorted keys, rounded floats, no timestamps). --quick uses a coarse preload grid (for the reproducibility test only).

Inputs: package/data/targets.json (round 1's constants plus block r2, each with a source or a [design] tag), the level geometry through
spinelib.LEVELS (this package's levels.json when it exists, otherwise round 1's; recorded in the output as levels_file), the loads in
inputs/spine_articulation.json (record 0049's holds and moves, as round 1's fe_cases) and package/data/reversal.json (walking reversal).

MODEL (first-order statics, one axis at a time, as round 1; every assumption is listed here)
 1. Levels i = first moving level .. L5/S1. Unknowns: each level's absolute angle th_i (rad; + = forward bend, or bend to the right on the
    side axis) and the column's total axial squash change D = sum_i d_i from the reference state. The squeeze N is common to all levels
    (levels in series) and d_i = d_i(N) - d_i(N_ref). d_i may be negative: when the squeeze falls below standing the joints spring back
    (the dispatch's "d_i >= 0" is not physical and is not imposed).
 2. Tendon groups g (forward/back axis: back pair, front pair, left and right side tendons; side axis: left and right side tendons are the
    antagonists and the back and front pairs lie on the bend axis). Each group: stiffness k = 1 / (L / (n EA) + series compliance), L =
    column length (sum of the level pitches) + drive run. Tension T_g = max(0, k_g s_g), with the stretch
        s_g = T0_g / k_g + sum_i [lev_gi (th_i - th0_i) + q_i(th_i) - q_i(th0_i)] - D + xc_g x,
    lev_gi = +b_i (back), -f_i (front), 0 (on the bend axis); q_i(th) = c_i(th) th^2 / 2 is the second-order path change at the level:
    c = R - gap/4, R the crown radius met in that direction (0 for a fixed pivot) and gap the free cable between tube mouths (r2.free_cable_mm).
    Both terms are geometry: a tendon whose line passes the instantaneous centre at distance lever + R th lengthens by lever th + R th^2/2
    (round 1's lengths()), and a cable kinked between two mouths gap apart about a point midway shortens by gap th^2/8. Their derivative
    gives every taut tendon a moment T c th, so the squeeze's rolling moment N (R - gap/4) th of round 1 (C11) appears by itself. It is NOT
    added again as a joint moment (the dispatch's "joint moment N (R - gap/4) th" with rolled levers would count it twice).
    Tendons on the bend axis (side tendons in forward/back bend, the pairs in side bend) have lev = 0 but keep the q term: a crown's
    roll lifts the column by (R - gap/4) th^2 / 2 per level, so in family K they are STRETCHED by bending (the dispatch's "see only -d_i"
    holds to first order only); on a fixed pivot they shorten by gap th^2 / 8.
    Rolled levers: in a forward bend the crown's contact rolls FORWARD (rolling without slip moves the contact R th toward the tipping
    side), so the back lever grows (b + R th) and the front shrinks (f - R th), as round 1's lengths() has it. The dispatch's (b - R th,
    f + R th) has the sign reversed; round 1's sign is used.
 3. Drive: one shaft, stepped pulley. Shaft travel x pays out the back pair by x and takes in the front pair by rho_p x (xc = -1, +rho_p);
    the side axis has a plain pulley (left -1, right +1). The other axis's shaft stays at its reference.
 4. Squeeze N = sum of all tensions. The weight carried above the column (about 290 N) is ignored [design], as in P1: it adds a constant
    squeeze that the tendons do not see.
 5. Each level: M_i - sum_g T_g (lev_gi + c_i th_i) - kj_i(th_i) th_i - stop_i = 0, with hard stops at the level's ranges (forward = flexion
    range, back = extension range, side = side-bend range each way; round 1's targets). kj is the joint's own tilt stiffness: the disc's
    for D, the ring's for B (it may differ by direction), none for K (the crown's stiffness is the squeeze term above).
 6. Solution: these equations are the stationarity conditions of a potential energy
        E = sum_i [kj_i th_i^2 / 2 - M_i th_i] + U(D) + sum_g k_g max(0, s_g)^2 / 2,   dU/dD = N(D),
    minimised over th within the stops (the stop moments are the bound multipliers) and over D, by a projected Newton method with exact
    Hessian and a backtracking line search. Equilibrium residuals are checked (< 1e-6 of the level's moment scale, and of N axially).
 7. Reference state: standing upright, arms hanging (round 1's `standing`), shaft at x = 0, every tension at its preload. The back preload is
    set by the standing balance: T_b0 sum s_i b_i - T_f0 sum s_i f_i = sum s_i M_st,i (s_i = forward range share), so the preload carries the
    share-weighted standing moment; each level then sits at the small angle its own stiffness gives under the residual (solved, reported).
 8. Loads: record 0049's single-axis holds and the two governing moves exactly as round 1's fe_cases (spinelib.fe_profile, moves scaled to
    142.7 and 66.3 N m), the side-bend holds (spinelib.lat_profile, applied in the direction of the bend), and the walking reversal profiles
    of reversal.json at the upright pose, both signs.
 9. Nod = sum_i th_i(loaded) - sum_i th_i(unloaded, M = 0) at the same shaft position, signed (negative = the block tips back although
    the load bends forward: the bend moves from short-lever to long-lever levels). Gates use its magnitude. Upright: x = 0. Mid-range: x
    such that the unloaded column sits at half its forward range. The walking nod is also given from the standing reference (reported only). Split: (path) = change of the back pair's lever-weighted path / share-weighted back lever, made of
    stretch (dT_b / k_b), squash (dD) and slack; (shape) = the rest, the bend moving between levels of different lever.
10. Shape test (m1, m2): as round 1's shape_cases: the drive holds the column's total angle at the model pose's share of the range (x is
    solved so the LOADED sum matches); per-level deviation from the even share; the unloaded share error uses the same poses with M = 0.
11. Families. D: unbonded cast urethane disc with a centre hole, fixed pivot at the disc centre, linear in tilt and squeeze (round 1's
    solid_pad formulas with the hole: area, second moments, shape factor with the hole's free surface), print in series. B: a rigid
    bored spherical pivot (offset parameter) carries the squeeze through a washer into the print; a urethane ring sets the tilt stiffness
    by the design rule k = T_full x lever / range (per direction); the pivot's friction is reported, not put into the statics. K: round 1's
    crown on a plate (K2b radii rule) with the insert moved forward; print plus Hertz approach in series.
    D's disc is stress-free at the upright pose; its options keep 3 mm of urethane beside the hole [design]; closure and strain checks
    are those of the dispatch (closed over the full range at the standing and at the lowest squeeze, static strain at standing, edge strain
    at the governing case); if no share-matched set passes them all, the set is chosen without the static window and the failures are
    reported with the thickness that would pass. B's one-ring variant uses the body outline's aspect for the side stiffness [design].
    K's stepped pulley is set at full flexion on the rolled paths (round 1's rule); its print is in series under the body area.
    Preload sizing: the smallest standing squeeze on the grid meeting G2 (and D's closure), then both nod gates if any grid point can;
    otherwise the G2 preload is used and the best nod on the grid is reported beside it. The design preload for the shape, drive and
    family checks is the p95 sizing of the most demanding trunk mode.
12. Not modelled: dynamics, damping, friction in the tube mouths (round 1 C2/C22: 6.5 to 17 % of tension), combined axes (a 1.12 factor
    on peak tensions stands in, ticket D9), twist, the disc's own lift-off nonlinearity (checked, not solved), shear.
"""
from __future__ import annotations

import argparse
import json
import math
import multiprocessing
import os
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

import spinelib as sl

TG = sl.targets()
R2 = TG["r2"]
R1L = R2["round1_layout"]


# ======================================================================================================== round 1 ports (candidates.py)

def back_lever_window(lv):
    """Round 1: room for a back tendon tube, mm behind the disc centre: from just behind the lamina to tip_cover short of the spinous tip."""
    lam = abs(lv["lamina_back_ap"]) if lv["lamina_back_ap"] is not None else None
    tip = abs(lv["spinous_tip_ap"]) if lv["spinous_tip_ap"] is not None else R1L["default_tip_ap_mm"]
    lo = (lam - 2.0) if lam is not None else R1L["default_lever_lo_mm"]
    return lo, tip - R1L["tip_cover_mm"]


def fe_cases(lvls):
    """Round 1: (label, model pose deg, flexing moment per level) for every single-axis forward/back hold plus the two governing moves."""
    out, by = [], {}
    for c in sl.single_axis_fe_cases():
        prof = sl.fe_profile(c, lvls)
        by[(c["arms"], c["theta_deg"])] = prof
        out.append((f"{c['arms']} lean {c['theta_deg']:g}", c["theta_deg"], prof))
    out.append(("governing move 142.7", 90.0, sl.scale_to_move(by[("reach", 90.0)], 125.035, 142.693)))
    out.append(("extension move 66.3", -40.0, sl.scale_to_move(by[("hang", -40.0)], 54.27, 66.3)))
    return out


def pose_fraction(theta):
    return theta / 90.0 if theta >= 0 else theta / 40.0


def standing(lvls):
    return next(p for label, _, p in fe_cases(lvls) if label == "hang lean 0")


def lat_cases(lvls):
    """Side-bend holds (theta 0, twist 0): moment in the direction of the bend (round 1's lat_profile), held at full side bend."""
    out = []
    for c in sl.static_cases():
        if c["theta_deg"] == 0 and c["ax_deg"] == 0 and c["lat_deg"] != 0:
            out.append((f"{c['arms']} side {c['lat_deg']:g}", abs(c["lat_deg"]) / sl.load_json(sl.INPUTS / "spine_articulation.json")["limits_deg"]["L"],
                        sl.lat_profile(c, lvls)))
    return out


def tapered_behind_lamina(lvls, gov):
    """Round 1's chosen K2b layout: back lever matched to the forward-lean profile from the bottom window's top, clipped to each window."""
    win = [back_lever_window(lv) for lv in lvls]
    bottom = win[-1][1]
    return [min(max(bottom * m / gov[-1], w[0]), w[1]) for m, w in zip(gov, win)]


def crowns(back, front, side, lvls):
    """Round 1's K2b radii: R = c x lever / range, c = travel / (max back + max front); side cl = travel / (2 max side)."""
    c = R1L["travel_mm"] / (max(back) + max(front))
    cl = R1L["travel_mm"] / (2 * max(side))
    return [{"r_flex": c * rb / sl.rad(lv["flex_deg"]), "r_ext": c * rf / sl.rad(lv["ext_deg"]), "r_lb": cl * rs / sl.rad(lv["lb_deg"]),
             "e_flex": c * rb, "e_ext": c * rf, "e_lb": cl * rs} for lv, rb, rf, rs in zip(lvls, back, front, side)], c, cl


# ================================================================================================================ small helpers

def rnd(obj, n=3):
    if isinstance(obj, (float, np.floating)):
        v = round(float(obj), n)
        return 0.0 if v == 0 else v
    if isinstance(obj, (np.integer,)):
        return int(obj)
    if isinstance(obj, dict):
        return {str(k): rnd(v, n) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray)):
        return [rnd(v, n) for v in obj]
    return obj


def deg(x):
    return math.degrees(x)


def shares(lvls, key="flex_deg"):
    v = [lv[key] for lv in lvls]
    return [x / sum(v) for x in v]


def column_length(lvls):
    p = [lv["pitch_below"] for lv in lvls if lv["pitch_below"]]
    return sum(p)


def pitch(lvls, i):
    p = lvls[i]["pitch_below"]
    return p if p else lvls[i - 1]["pitch_below"]


def group_stiffness(spec, length):
    ea = sl.cable_ea(spec["kind"], spec["d_mm"]) * spec["count"]
    return 1.0 / (length / ea + R2["series_compliance_mm_per_n"])


def group_mbl(spec):
    return sl.cable_mbl(spec["kind"], spec["d_mm"]) * spec["count"]


# ================================================================================================================ axial laws

class Axial:
    """Column squash law: per level d_i(N) = c1 min(N, Nb) + c2 max(N - Nb, 0) + a N^(2/3) (Hertz), summed; D(N) = sum d_i(N) - sum d_i(N_ref).
    Linear when every Nb is infinite and every a is zero."""

    def __init__(self, c1, nref, nb=None, c2=None, hertz=None):
        n = len(c1)
        self.c1 = np.asarray(c1, float)
        self.nb = np.full(n, np.inf) if nb is None else np.asarray(nb, float)
        self.c2 = self.c1.copy() if c2 is None else np.asarray(c2, float)
        self.a = np.zeros(n) if hertz is None else np.asarray(hertz, float)
        self.nref = float(nref)
        self.linear = bool(np.all(np.isinf(self.nb)) and np.all(self.a == 0))
        self.C = float(self.c1.sum())
        self.d_ref = self._d_abs(self.nref)
        self.F_ref = self._int_abs(self.nref)

    def _d_abs(self, N):
        N = max(N, 0.0)
        lo = np.minimum(N, self.nb)
        hi = np.maximum(N - self.nb, 0.0)
        return float(np.sum(self.c1 * lo + self.c2 * hi + self.a * N ** (2.0 / 3.0)))

    def _int_abs(self, N):
        N = max(N, 0.0)
        m = np.minimum(N, self.nb)
        over = np.maximum(N - self.nb, 0.0)
        lo = m * m / 2 + m * over                         # integral of min(n, Nb) from 0 to N
        hi = over * over / 2
        return float(np.sum(self.c1 * lo + self.c2 * hi + self.a * 0.6 * N ** (5.0 / 3.0)))

    def D_of_N(self, N):
        return self._d_abs(N) - self.d_ref

    def dD_dN(self, N):
        if N <= 0:
            return np.inf
        return float(np.sum(np.where(N < self.nb, self.c1, self.c2) + self.a * (2.0 / 3.0) * N ** (-1.0 / 3.0)))

    def N_of_D(self, D):
        if self.linear:
            return self.nref + D / self.C
        if D <= self.D_of_N(0.0):
            return 0.0
        N = max(self.nref + D / self.C, 1e-6) if self.C > 0 else self.nref
        lo, hi = 0.0, max(2 * self.nref, 1.0)
        while self.D_of_N(hi) < D:
            hi *= 2
        for _ in range(100):
            if not (lo < N < hi):
                N = (lo + hi) / 2
            f = self.D_of_N(N) - D
            if f > 0:
                hi = N
            else:
                lo = N
            if abs(f) < 1e-13 * (1 + abs(D)) or hi - lo < 1e-12 * max(1.0, hi):
                break
            N = N - f / self.dD_dN(N)
        return N

    def dN_dD(self, D):
        if self.linear:
            return 1.0 / self.C
        N = self.N_of_D(D)
        s = self.dD_dN(N)
        return 0.0 if not np.isfinite(s) else 1.0 / s

    def U(self, D):
        """Energy: integral of N dD from the reference = N D - integral of D(n) dn from N_ref to N."""
        if self.linear:
            return self.nref * D + D * D / (2 * self.C)
        N = self.N_of_D(D)
        return N * D - ((self._int_abs(N) - self.F_ref) - self.d_ref * (N - self.nref))


# ================================================================================================================ the column model

class Column:
    """One axis. Arrays: lev (G x n) group levers, xc (G) drive coefficients, k (G), T0 (G); per level c_pos/c_neg (path curvature),
    kj_pos/kj_neg (joint tilt stiffness), lo/hi (stops, rad); axial law; standing moment for the reference."""

    def __init__(self, names, lev, xc, k, T0, c_pos, c_neg, kj_pos, kj_neg, lo, hi, axial_c1, m_standing, axial_extra=None):
        self.names = list(names)
        self.lev = np.asarray(lev, float)
        self.G, self.n = self.lev.shape
        self.xc = np.asarray(xc, float)
        self.k = np.asarray(k, float)
        self.T0 = np.asarray(T0, float)
        self.c_pos, self.c_neg = np.asarray(c_pos, float), np.asarray(c_neg, float)
        self.kj_pos, self.kj_neg = np.asarray(kj_pos, float), np.asarray(kj_neg, float)
        self.lo, self.hi = np.asarray(lo, float), np.asarray(hi, float)
        self.N_ref = float(self.T0.sum())
        extra = axial_extra or {}
        self.axial = Axial(axial_c1, self.N_ref, **extra)
        self.m_st = np.asarray(m_standing, float)
        self.th0 = self.reference()
        self.q0 = self._q(self.th0)

    def _c(self, th):
        return np.where(th >= 0, self.c_pos, self.c_neg)

    def _kj(self, th):
        return np.where(th >= 0, self.kj_pos, self.kj_neg)

    def _q(self, th):
        return 0.5 * self._c(th) * th * th

    def reference(self):
        """Standing state with every tension at its preload and D = 0: levels decouple (closed form per level, clipped by the stops)."""
        net = self.m_st - self.T0 @ self.lev
        th = np.zeros(self.n)
        scale = np.abs(self.m_st) + np.abs(self.T0) @ np.abs(self.lev) + 1.0
        for i in range(self.n):
            if abs(net[i]) <= 1e-12 * scale[i]:
                continue
            kj, c = (self.kj_pos[i], self.c_pos[i]) if net[i] > 0 else (self.kj_neg[i], self.c_neg[i])
            den = kj + self.N_ref * c
            th[i] = net[i] / den if den > 0 else (self.hi[i] if net[i] > 0 else self.lo[i])
        return np.clip(th, self.lo, self.hi)

    # ---- energy, gradient, Hessian
    def stretch(self, th, D, x):
        return self.T0 / self.k + self.lev @ (th - self.th0) + float(np.sum(self._q(th) - self.q0)) - D + self.xc * x

    def energy(self, z, M, x):
        th, D = z[:-1], z[-1]
        s = self.stretch(th, D, x)
        sp = np.maximum(s, 0.0)
        return float(np.sum(0.5 * self._kj(th) * th * th - M * th) + self.axial.U(D) + np.sum(0.5 * self.k * sp * sp))

    def grad_hess(self, z, M, x):
        th, D = z[:-1], z[-1]
        s = self.stretch(th, D, x)
        taut = s > 0
        T = self.k * np.maximum(s, 0.0)
        c = self._c(th)
        v = self.lev + c * th                              # dP_g/dth_i, G x n
        g = np.empty(self.n + 1)
        g[:-1] = self._kj(th) * th - M + T @ v
        N = self.axial.N_of_D(D)
        g[-1] = N - T.sum()
        H = np.zeros((self.n + 1, self.n + 1))
        kt = self.k * taut
        H[:-1, :-1] = np.diag(self._kj(th) + T.sum() * c) + (v.T * kt) @ v
        H[:-1, -1] = H[-1, :-1] = -(kt @ v)
        H[-1, -1] = self.axial.dN_dD(D) + kt.sum()
        return g, H, T, N

    def solve(self, M, x=0.0, z0=None, tol=1e-10, maxit=200):
        M = np.asarray(M, float)
        z = np.append(self.th0.copy(), 0.0) if z0 is None else np.array(z0, float)
        z[:-1] = np.clip(z[:-1], self.lo, self.hi)
        lo = np.append(self.lo, -np.inf)
        hi = np.append(self.hi, np.inf)
        E = self.energy(z, M, x)
        for it in range(maxit):
            g, H, T, N = self.grad_hess(z, M, x)
            eps = 1e-12
            act = ((z <= lo + eps) & (g > 0)) | ((z >= hi - eps) & (g < 0))
            free = ~act
            scale = self.moment_scale(z, M, T)
            gf = g[free]
            if np.all(np.abs(gf) <= tol * scale[free]):
                break
            Hf = H[np.ix_(free, free)]
            try:
                L = np.linalg.cholesky(Hf)
                p = np.linalg.solve(L.T, np.linalg.solve(L, -gf))
            except np.linalg.LinAlgError:
                mu = 1e-8 * max(1.0, np.max(np.abs(np.diag(Hf))))
                while True:
                    try:
                        L = np.linalg.cholesky(Hf + mu * np.eye(len(gf)))
                        break
                    except np.linalg.LinAlgError:
                        mu *= 10
                p = np.linalg.solve(L.T, np.linalg.solve(L, -gf))
            step = np.zeros_like(z)
            step[free] = p
            t = 1.0
            accepted = False
            for _ in range(60):
                zn = np.clip(z + t * step, lo, hi)
                En = self.energy(zn, M, x)
                if En <= E + 1e-4 * float(g @ (zn - z)) or En <= E - 1e-14 * abs(E):
                    accepted = True
                    break
                t *= 0.5
            if not accepted:
                zn = np.clip(z + step, lo, hi)          # at round-off level: take the Newton step and let the residual check decide
                En = self.energy(zn, M, x)
            if np.max(np.abs(zn - z)) < 1e-15:
                z = zn
                break
            z, E = zn, En
        return self.result(z, M, x)

    def moment_scale(self, z, M, T):
        th = z[:-1]
        v = np.abs(self.lev) + np.abs(self._c(th) * th)
        s = np.empty(self.n + 1)
        s[:-1] = np.abs(M) + T @ v + np.abs(self._kj(th) * th) + 1.0
        s[-1] = max(T.sum(), self.N_ref, 1.0)
        return s

    def result(self, z, M, x):
        g, H, T, N = self.grad_hess(z, M, x)
        th = z[:-1]
        stop = -g[:-1]
        on = (th <= self.lo + 1e-12) | (th >= self.hi - 1e-12)
        scale = self.moment_scale(z, M, T)
        res = np.where(on, 0.0, np.abs(g[:-1]) / scale[:-1])
        # a level on a stop must be pushed into it
        bad_stop = on & (((th >= self.hi - 1e-12) & (stop < -1e-6 * scale[:-1])) | ((th <= self.lo + 1e-12) & (stop > 1e-6 * scale[:-1])))
        res = np.where(bad_stop, np.abs(stop) / scale[:-1], res)
        stop = np.where(on, stop, 0.0)
        ax_res = abs(g[-1]) / scale[-1]
        return {"th": th.copy(), "D": float(z[-1]), "T": T.copy(), "N": float(N), "stop": stop, "x": float(x), "z": z.copy(),
                "residual": float(max(res.max(), ax_res)), "sum": float(th.sum())}

    def x_for_total(self, M, target, z0=None):
        """Shaft position at which the column's total angle equals target (rad); the sum is non-decreasing in x."""
        cache = {"z": z0}

        def f(x):
            r = self.solve(M, x, cache["z"])
            cache["z"] = r["z"]
            cache["r"] = r
            return r["sum"] - target

        a, b = -20.0, 20.0
        fa, fb = f(a), f(b)
        while fa > 0:
            a *= 2
            fa = f(a)
            if a < -1e5:
                raise RuntimeError("no lower bracket")
        while fb < 0:
            b *= 2
            fb = f(b)
            if b > 1e5:
                raise RuntimeError("no upper bracket")
        x = brentq(f, a, b, xtol=1e-10, rtol=1e-12, maxiter=200)
        return self.solve(M, x, cache["z"])


# ================================================================================================================ lumped model (P1)

def lumped(b, f, M, ka, kb, kf, ks, n_side, kj, Tb0, Tf0, Ts0):
    """p1_explore.py's frozen-share virtual-work model, with the joint's lumped tilt stiffness kj added (0 reproduces P1). Units N, mm, rad.
    Returns (nod rad, Tb, Tf, Ts, N, first slack (group, moment N m) or None)."""
    th = 0.0
    Tb, Tf, Ts = Tb0, Tf0, Ts0
    done = 0.0
    slack_at = None
    act = {"b": True, "f": True, "s": True}
    for _ in range(8):
        kb_, kf_, ks_ = (kb if act["b"] else 0), (kf if act["f"] else 0), (ks if act["s"] else 0)
        g = (kb_ * b - kf_ * f) / (ka + kb_ + kf_ + n_side * ks_)
        dTb, dTf, dTs = kb_ * (b - g), kf_ * (-f - g), -ks_ * g
        K = b * dTb - f * dTf + kj
        sgn = 1 if M >= 0 else -1
        dead = [nm for T, dT, nm in ((Tb, dTb, "b"), (Tf, dTf, "f"), (Ts, dTs, "s")) if act[nm] and T <= 1e-9 and dT * sgn < 0]
        if dead:
            for nm in dead:
                act[nm] = False
            continue
        rem = M - done
        step = rem / K
        lim = [(-T / dT, nm) for T, dT, nm in ((Tb, dTb, "b"), (Tf, dTf, "f"), (Ts, dTs, "s")) if act[nm] and dT * sgn < 0 and T > 0]
        lim = [(xx * sgn, nm) for xx, nm in lim]
        lim = [(xx, nm) for xx, nm in lim if 0 < xx < abs(step)]
        if not lim:
            th += step
            Tb += dTb * step
            Tf += dTf * step
            Ts += dTs * step
            break
        xx, nm = min(lim)
        xx *= sgn
        th += xx
        Tb += dTb * xx
        Tf += dTf * xx
        Ts += dTs * xx
        done += K * xx
        act[nm] = False
        if slack_at is None:
            slack_at = (nm, done / 1000)
    return th, Tb, Tf, Ts, Tb + Tf + n_side * Ts, slack_at


# ================================================================================================================ joint families

def holed_ellipse(a, b, r):
    """Area, second moments (fe about the ml axis, lb about the ap axis), free perimeter factor for an elliptical pad with a centre hole."""
    area = math.pi * a * b - math.pi * r * r
    i_fe = math.pi * a ** 3 * b / 4 - math.pi * r ** 4 / 4
    i_lb = math.pi * a * b ** 3 / 4 - math.pi * r ** 4 / 4
    perim = sl.ellipse_perimeter(a, b) + 2 * math.pi * r
    return area, i_fe, i_lb, perim


def disc_option(lv, hard, scale, pocket, faces, hole_d):
    """One cast urethane disc with a centre hole (round 1's solid_pad, corrected for the hole). Units N, mm, rad."""
    el = TG["elastomer"]
    mat = el["cast_pu"][hard]
    a = (min(lv["half_ant"], lv["half_post"]) - 1.0) * scale
    b = (lv["width"] / 2 - 1.0) * scale
    r = hole_d / 2
    if a - r < 3.0 or b - r < 3.0:                     # [design] at least 3 mm of urethane beside the hole
        return None
    t = lv["t_mean"] + 2 * pocket
    area, i_fe, i_lb, perim = holed_ellipse(a, b, r)
    S = area / (perim * t)
    ks, kt = (el["k_shape"], el["tilt_coeff"]) if faces == "bonded-formula" else (0.0, 0.0)
    ec = mat["e0_mpa"] * (1 + 2 * ks * S * S)
    eb = mat["e0_mpa"] * (1 + kt * S * S)
    k_fe, k_lb = eb * i_fe / t, eb * i_lb / t
    kern_fe, kern_lb = i_fe / (area * a), i_lb / (area * b)
    th_fe = sl.rad(max(lv["flex_deg"], lv["ext_deg"]))
    th_lb = sl.rad(lv["lb_deg"])
    n_closed = max(k_fe * th_fe / kern_fe, k_lb * th_lb / kern_lb)
    lim = R2["disc"]
    return {"hardness": hard, "footprint_scale": scale, "pocket_each_side_mm": pocket, "faces": faces, "a_mm": a, "b_mm": b, "t_mm": t,
            "hole_mm": hole_d, "area_mm2": area, "shape_factor": S, "ec_mpa": ec, "eb_mpa": eb, "k_axial": ec * area / t,
            "k_fe": k_fe, "k_lb": k_lb, "kern_fe_mm": kern_fe, "kern_lb_mm": kern_lb, "squeeze_to_stay_closed_n": n_closed,
            "static_limit": mat[lim["static_limit_key"]], "dynamic_limit": mat[lim["dynamic_limit_key"]],
            "squeeze_at_static_limit_n": mat[lim["static_limit_key"]] * ec * area,
            "moment_full_forward_nm": k_fe * sl.rad(lv["flex_deg"]) / 1000, "tilt_edge_strain_full": max(a * th_fe, b * th_lb) / t}


def choose_discs(lvls, back, faces, rule):
    """Share-matched disc set, strict first; if no set passes, the same search without the static-strain window, flagged."""
    sel = _choose_discs(lvls, back, faces, rule, strict=True)
    if sel is not None:
        sel["static_check_dropped"] = False
        return sel
    sel = _choose_discs(lvls, back, faces, "least-closure-squeeze", strict=False)
    if sel is not None:
        sel["static_check_dropped"] = True
        sel["rule"] = f"{rule} infeasible; least-closure-squeeze with the static window dropped"
    return sel


def static_pocket_needed(lv, q):
    """Closed at full range at a squeeze inside the static limit needs a th_full / t <= static limit (both strains at the edge, linear
    pressure): the thickness and pocket depth (each side) that would allow it for this footprint."""
    th = sl.rad(max(lv["flex_deg"], lv["ext_deg"]))
    t_need = max(q["a_mm"] * th, q["b_mm"] * sl.rad(lv["lb_deg"])) / q["static_limit"]
    return t_need, max(0.0, (t_need - lv["t_mean"]) / 2)


def _choose_discs(lvls, back, faces, rule, strict=True):
    """Share-matched disc set (round 1's k1_share_matched, with the hole): every level's moment at full forward range over its back lever
    within +/-tol of the column mean, and a common standing-squeeze window [largest closure squeeze, smallest static-limit squeeze].
    rule: 'least-squash' (round 1's choice, least total compliance) or 'least-closure-squeeze' (least standing squeeze that keeps every
    disc closed). Deterministic sweep. strict=False drops the static-limit side of the window."""
    dz = R2["disc"]
    hole = R2["sheaf_hole_mm"]
    opts = []
    for lv in lvls:
        o = [disc_option(lv, h, s, p, faces, hole) for h in dz["hardness"] for s in dz["footprint_scale"] for p in dz["pocket_each_side_mm"]]
        opts.append([q for q in o if q is not None])
    if not all(opts):
        return None
    tol = dz["share_tolerance"]
    ratios = sorted({round(q["moment_full_forward_nm"] / b_, 6) for os_, b_ in zip(opts, back) for q in os_})
    caps = sorted({round(q["squeeze_to_stay_closed_n"], 0) for os_ in opts for q in os_})
    best = None
    for ref in ratios:
        near = [[q for q in os_ if abs(q["moment_full_forward_nm"] / (ref * b_) - 1) <= tol] for os_, b_ in zip(opts, back)]
        if not all(near):
            continue
        for cap in caps:
            pick = []
            for os_ in near:
                ok = [q for q in os_ if q["squeeze_to_stay_closed_n"] <= cap and (not strict or cap <= q["squeeze_at_static_limit_n"])]
                if not ok:
                    break
                pick.append(min(ok, key=lambda q: (1 / q["k_axial"], q["squeeze_to_stay_closed_n"])))
            else:
                per = [q["moment_full_forward_nm"] / b_ for q, b_ in zip(pick, back)]
                m = sum(per) / len(per)
                if max(abs(p / m - 1) for p in per) > tol:
                    continue
                squash = sum(1 / q["k_axial"] for q in pick)
                need = max(q["squeeze_to_stay_closed_n"] for q in pick)
                key = (squash, need) if rule == "least-squash" else (need, squash)
                if best is None or key < best[0]:
                    best = (key, pick, ref)
                if rule == "least-closure-squeeze":
                    break                                    # the first cap that works is the least for this ref
    if best is None:
        return None
    _, pick, ref = best
    per = [q["moment_full_forward_nm"] / b_ for q, b_ in zip(pick, back)]
    m = sum(per) / len(per)
    return {"discs": pick, "share_error": max(abs(p / m - 1) for p in per), "closure_squeeze_n": max(q["squeeze_to_stay_closed_n"] for q in pick),
            "static_window_top_n": min(q["squeeze_at_static_limit_n"] for q in pick), "rule": rule, "faces": faces}


def print_compliance(lvls, areas):
    """Printed bone in series per level: height = pitch less disc space (L5/S1: the level above's pitch), E_z of the print material."""
    ez = TG["print"][R2["print"]["material"]]["e_z_mpa"]
    out = []
    for i, (lv, a) in enumerate(zip(lvls, areas)):
        h = pitch(lvls, i) - lv["t_mean"]
        out.append(h / (ez * a))
    return out


# ================================================================================================================ lever layouts

def matched_layout(lvls, gov):
    """Ratio-matched levers f_i = rho b_i, b_i in round 1's back window, front tube in a boss front_boss_min..max ahead of the rim.
    For each rho on the grid and a common scale c, b_i = clip(c gov_i, window_i); the rule (fixed before any column result): least largest
    relative departure from the load-matched taper c gov_i (round 1 C13's argument); ties to the larger rho (smaller front tension)."""
    lo_r, hi_r, st = R2["lever_ratio_grid"]
    best = None
    for k in range(int(round((hi_r - lo_r) / st)) + 1):
        rho = round(lo_r + k * st, 4)
        wins = []
        for lv in lvls:
            w = back_lever_window(lv)
            lo = max(w[0], (lv["rim_ap"] + R2["front_boss_min_mm"]) / rho)
            hi = min(w[1], (lv["rim_ap"] + R2["front_boss_max_mm"]) / rho)
            wins.append((lo, hi))
        if any(lo > hi + 1e-9 for lo, hi in wins):
            continue
        cs = sorted({lo / g for (lo, _), g in zip(wins, gov)} | {hi / g for (_, hi), g in zip(wins, gov)})
        cands = []
        for c0, c1 in zip(cs, cs[1:]):
            for j in range(11):
                cands.append(c0 + (c1 - c0) * j / 10)
        for c in cands:
            b = [min(max(c * g, lo), hi) for g, (lo, hi) in zip(gov, wins)]
            dev = max(abs(bb / (c * g) - 1) for bb, g in zip(b, gov))
            key = (round(dev, 9), -rho, -sum(b))
            if best is None or key < best[0]:
                best = (key, rho, b, wins, c)
    if best is None:
        return None
    _, rho, b, wins, c = best
    f = [rho * x for x in b]
    return {"name": "ratio-matched", "rho": rho, "back": b, "front": f, "boss": [fi - lv["rim_ap"] for fi, lv in zip(f, lvls)],
            "windows": wins, "taper_departure": best[0][0], "pulley_rho": rho}


def round1_layout(lvls, gov):
    b = tapered_behind_lamina(lvls, gov)
    f = [lv["rim_ap"] + R1L["front_boss_mm"] for lv in lvls]
    flex = [sl.rad(lv["flex_deg"]) for lv in lvls]
    rho_p = sum(fi * a for fi, a in zip(f, flex)) / sum(bi * a for bi, a in zip(b, flex))     # stepped pulley set at full flexion (round 1)
    return {"name": "round 1 (unmatched)", "rho": None, "back": b, "front": f, "boss": [R1L["front_boss_mm"]] * len(lvls), "pulley_rho": rho_p,
            "windows": [back_lever_window(lv) for lv in lvls]}


def side_levers(lvls):
    return [lv["width"] / 2 + R1L["side_boss_mm"] for lv in lvls]


# ================================================================================================================ family definitions

def family(fam, lvls, layout, variant=None):
    """Per-level data of one family: levers, path curvature per direction, joint tilt stiffness per direction and axis, axial law."""
    variant = variant or {}
    n = len(lvls)
    gap = R2["free_cable_mm"]
    back, front = list(layout["back"]), list(layout["front"])
    side = side_levers(lvls)
    out = {"family": fam, "layout": layout["name"], "variant": variant, "side": side}
    flex = np.array([sl.rad(lv["flex_deg"]) for lv in lvls])
    ext = np.array([sl.rad(lv["ext_deg"]) for lv in lvls])
    lb = np.array([sl.rad(lv["lb_deg"]) for lv in lvls])
    if fam == "D":
        sel = choose_discs(lvls, back, variant.get("faces", "free-slip"), variant.get("rule", "least-squash"))
        if sel is None:
            return None
        ds = sel["discs"]
        k_fe = np.array([q["k_fe"] for q in ds])
        k_lb = np.array([q["k_lb"] for q in ds])
        cp = print_compliance(lvls, [q["area_mm2"] for q in ds])
        c1 = [p + 1 / q["k_axial"] for p, q in zip(cp, ds)]
        out.update({"back": back, "front": front, "fe": {"c_pos": [-gap / 4] * n, "c_neg": [-gap / 4] * n, "kj_pos": k_fe, "kj_neg": k_fe},
                    "lat": {"c_pos": [-gap / 4] * n, "c_neg": [-gap / 4] * n, "kj_pos": k_lb, "kj_neg": k_lb},
                    "axial_c1": c1, "discs": sel, "print_compliance": cp})
        if variant.get("core_gap"):
            ex = {}
            sleeve_a = math.pi * (R2["disc"]["sleeve_od_mm"] ** 2 - R2["sheaf_hole_mm"] ** 2) / 4
            ez = TG["print"][R2["print"]["material"]]["e_z_mpa"]
            ex["sleeve_k"] = [ez * sleeve_a / q["t_mm"] for q in ds]
            out["core"] = ex
    elif fam == "B":
        pv = R2["pivot"]
        e = pv["offset_ap_mm"]
        back = [b + e for b in back]
        front = [f - e for f in front]
        tf = pv["t_full_n"]
        k_fwd = tf * np.array(back) / flex
        one_ring = variant.get("one_ring", False)
        k_back = k_fwd.copy() if one_ring else tf * np.array(front) / ext
        aspect = np.array([(lv["width"] / 2) / min(lv["half_ant"], lv["half_post"]) for lv in lvls])
        k_side = k_fwd * aspect ** 2 if one_ring else tf * np.array(side) / lb
        ez = TG["print"][R2["print"]["material"]]["e_z_mpa"]
        wa = math.pi * (pv["washer_mm"] / 2) ** 2
        c1 = [pv["bone_height_fraction_of_pitch"] * pitch(lvls, i) / (ez * wa) for i in range(n)]
        out.update({"back": back, "front": front, "fe": {"c_pos": [-gap / 4] * n, "c_neg": [-gap / 4] * n, "kj_pos": k_fwd, "kj_neg": k_back},
                    "lat": {"c_pos": [-gap / 4] * n, "c_neg": [-gap / 4] * n, "kj_pos": k_side, "kj_neg": k_side}, "axial_c1": c1,
                    "ring": {"k_forward": k_fwd, "k_back": k_back, "k_side": k_side, "one_ring": one_ring}})
    elif fam == "K":
        e = R2["crown"]["insert_forward_mm"]
        back = [b + e for b in back]
        front = [f - e for f in front]
        cr, c, cl = crowns(back, front, side, lvls)
        flange_or_body = [lv["area"] for lv in lvls]
        cp = print_compliance(lvls, flange_or_body)
        e_star = sl.E_STEEL / (2 * (1 - sl.NU_STEEL ** 2))
        r_eq = [math.sqrt(min(x["r_flex"], x["r_ext"]) * x["r_lb"]) for x in cr]
        hertz = [(9 / (16 * r * e_star ** 2)) ** (1 / 3) for r in r_eq]
        out.update({"back": back, "front": front,
                    "fe": {"c_pos": [x["r_flex"] - gap / 4 for x in cr], "c_neg": [x["r_ext"] - gap / 4 for x in cr], "kj_pos": [0.0] * n, "kj_neg": [0.0] * n},
                    "lat": {"c_pos": [x["r_lb"] - gap / 4 for x in cr], "c_neg": [x["r_lb"] - gap / 4 for x in cr], "kj_pos": [0.0] * n, "kj_neg": [0.0] * n},
                    "axial_c1": cp, "hertz": hertz, "crowns": cr, "travel_over_lever": {"bend": c, "side": cl}, "r_eq": r_eq})
    return out


def preload_set(lvls, fdat, tf0, ts0):
    """Back preload from the standing balance (share-weighted); never negative."""
    s = shares(lvls)
    m_st = standing(lvls)
    num = sum(si * m * 1000 for si, m in zip(s, m_st)) + tf0 * sum(si * f for si, f in zip(s, fdat["front"]))
    tb0 = max(0.0, num / sum(si * b for si, b in zip(s, fdat["back"])))
    return {"back": tb0, "front": tf0, "side": ts0}


def build(lvls, fdat, axis, pre, rho_p, axial_override=None):
    n = len(lvls)
    L = column_length(lvls) + R2["drive_run_mm"]
    cab = R2["cables"]
    kb, kf, ks = group_stiffness(cab["back"], L), group_stiffness(cab["front"], L), group_stiffness(cab["side"], L)
    back, front, side = np.array(fdat["back"]), np.array(fdat["front"]), np.array(fdat["side"])
    z = np.zeros(n)
    if axis == "fe":
        names = ["back", "front", "left", "right"]
        lev = [back, -front, z, z]
        xc = [-1.0, rho_p, 0.0, 0.0]
        k = [kb, kf, ks, ks]
        T0 = [pre["back"], pre["front"], pre["side"], pre["side"]]
        lo = [-sl.rad(lv["ext_deg"]) for lv in lvls]
        hi = [sl.rad(lv["flex_deg"]) for lv in lvls]
        m_st = [m * 1000 for m in standing(lvls)]
    else:
        names = ["left", "right", "back", "front"]
        lev = [side, -side, z, z]
        xc = [-1.0, 1.0, 0.0, 0.0]
        k = [ks, ks, kb, kf]
        T0 = [pre["side"], pre["side"], pre["back"], pre["front"]]
        lo = [-sl.rad(lv["lb_deg"]) for lv in lvls]
        hi = [sl.rad(lv["lb_deg"]) for lv in lvls]
        m_st = [0.0] * n
    ax = fdat[axis]
    extra = None
    if fdat.get("hertz"):
        extra = {"hertz": fdat["hertz"]}
    if fdat.get("core") and axial_override is None:
        nref = sum(T0)
        cd = [1 / q["k_axial"] for q in fdat["discs"]["discs"]]
        cp = fdat["print_compliance"]
        nb = [nref for _ in cd]                          # sleeve engages at the standing squeeze (core_gap = squash there)
        c2 = [p + 1 / (q["k_axial"] + sk) for p, q, sk in zip(cp, fdat["discs"]["discs"], fdat["core"]["sleeve_k"])]
        extra = {"nb": nb, "c2": c2}
    return Column(names, lev, xc, k, T0, ax["c_pos"], ax["c_neg"], ax["kj_pos"], ax["kj_neg"], lo, hi, fdat["axial_c1"], m_st, extra)


# ================================================================================================================ loads

def reversal_data():
    p = sl.DATA / "reversal.json"
    if not p.exists():
        import reversal
        p.write_text(json.dumps(reversal.rnd(reversal.compute()), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return sl.load_json(p)


def walk_profile(rev, mode, axis, bound, lvls):
    """Walking profile (N mm) for the solver's levels: reversal.json's profile when its level list matches, else recomputed."""
    ent = rev["modes"][mode]["reversal"][axis][bound]
    if rev["levels"] == [lv["level"] for lv in lvls]:
        return np.array(ent["profile_nm"]) * 1000
    lsj, tj = ent["lsj_range_nm"][1], ent["tj_range_nm"][1]
    return np.array([sl.moment_at(lv["height"], lsj, tj) for lv in lvls]) * 1000


# ================================================================================================================ analyses

class Analysis:
    def __init__(self, lvls, fdat, rho_p, quick=False):
        self.lvls, self.fdat, self.rho_p, self.quick = lvls, fdat, rho_p, quick
        self.n = len(lvls)
        self.cases = fe_cases(lvls)
        self.gov = np.array(next(p for lab, _, p in self.cases if lab.startswith("governing"))) * 1000
        self.lat = lat_cases(lvls)
        self.lat_gov = np.array(max(self.lat, key=lambda c: c[2][-1])[2]) * 1000
        self.rev = reversal_data()
        self.modes = R2["loads"]["walk_modes"]
        self.bounds = R2["loads"]["walk_bounds"]
        self.flex = np.array([sl.rad(lv["flex_deg"]) for lv in lvls])
        self.ext = np.array([sl.rad(lv["ext_deg"]) for lv in lvls])
        self.lb = np.array([sl.rad(lv["lb_deg"]) for lv in lvls])
        self.walk_nod_mode = max(self.modes, key=lambda m: self.rev["modes"][m]["reversal"]["fe"]["p95"]["lsj_range_nm"][1])
        self._models = {}

    def models(self, pre):
        key = (round(pre["back"], 6), round(pre["front"], 6), round(pre["side"], 6))
        if key not in self._models:
            self._models[key] = {ax: build(self.lvls, self.fdat, ax, pre, self.rho_p) for ax in ("fe", "lat")}
        return self._models[key]

    # ---- nod
    def nod(self, col, M, pose_total=None):
        if pose_total is None:
            x = 0.0
            un = col.solve(np.zeros(self.n), 0.0)
        else:
            un = col.x_for_total(np.zeros(self.n), pose_total)
            x = un["x"]
        ld = col.solve(M, x, un["z"])
        return ld, un

    def nod_split(self, col, ld, un, axis):
        s = shares(self.lvls, "flex_deg" if axis == "fe" else "lb_deg")
        lev = col.lev[0]
        bbar = float(np.dot(s, lev))
        dpath = float(lev @ (ld["th"] - un["th"]) + np.sum(col._q(ld["th"]) - col._q(un["th"])))
        stretch = (ld["T"][0] - un["T"][0]) / col.k[0] if (ld["T"][0] > 0 and un["T"][0] > 0) else None
        squash = ld["D"] - un["D"]
        total = ld["sum"] - un["sum"]
        path = dpath / bbar
        return {"nod_deg": deg(total), "path_deg": deg(path), "shape_deg": deg(total - path),
                "stretch_deg": None if stretch is None else deg(stretch / bbar), "squash_deg": deg(squash / bbar),
                "slack_deg": None if stretch is None else deg((dpath - stretch - squash) / bbar)}

    def lumped_nod(self, pre, M):
        s = shares(self.lvls)
        b = float(np.dot(s, self.fdat["back"]))
        f = float(np.dot(s, self.fdat["front"]))
        Mg = float(np.dot(s, M))
        col = self.models(pre)["fe"]
        kj = float(np.dot(np.square(s), col.kj_pos + col.N_ref * col.c_pos))
        ka = 1.0 / col.axial.C if col.axial.C > 0 else 1e12
        th, *_ = lumped(b, f, Mg, ka, col.k[0], col.k[1], col.k[2], 2, kj, pre["back"], pre["front"], pre["side"])
        return deg(th)

    # ---- one preload point
    def point(self, pre, full=True):
        m = self.models(pre)
        fe, lat = m["fe"], m["lat"]
        out = {"preload": pre, "standing_squeeze_n": fe.N_ref, "reference_angles_deg": [deg(t) for t in fe.th0]}
        ld, un = self.nod(fe, self.gov)
        out["nod_gov_upright"] = self.nod_split(fe, ld, un, "fe")
        out["max_residual"] = max(ld["residual"], un["residual"])
        if full:
            ldm, unm = self.nod(fe, self.gov, 0.5 * self.flex.sum())
            out["nod_gov_mid"] = self.nod_split(fe, ldm, unm, "fe")
            out["max_residual"] = max(out["max_residual"], ldm["residual"], unm["residual"])
        walk = {}
        for sgn in (1, -1):
            M = sgn * walk_profile(self.rev, self.walk_nod_mode, "fe", "p95", self.lvls)
            l2 = fe.solve(M, 0.0, un["z"])
            walk[sgn] = deg(l2["sum"] - un["sum"])
        out["nod_walk_p95"] = {"forward": walk[1], "back": walk[-1], "largest": max(abs(walk[1]), abs(walk[-1])), "mode": self.walk_nod_mode}
        # the same walking loads measured from the standing reference (arms hanging, x = 0) instead of from M = 0 [reported, not gated]
        fs = []
        for sgn in (1, -1):
            l2 = fe.solve(sgn * walk_profile(self.rev, self.walk_nod_mode, "fe", "p95", self.lvls), 0.0, un["z"])
            fs.append(abs(deg(l2["sum"] - fe.th0.sum())))
        out["nod_walk_p95"]["largest_from_standing"] = max(fs)
        out["lumped_nod_gov_deg"] = self.lumped_nod(pre, self.gov)
        # side
        ls, us = self.nod(lat, self.lat_gov)
        out["side_nod_gov_upright"] = self.nod_split(lat, ls, us, "lat")
        sw = []
        for sgn in (1, -1):
            l2 = lat.solve(sgn * walk_profile(self.rev, self.walk_nod_mode, "lat", "p95", self.lvls), 0.0, us["z"])
            sw.append(abs(deg(l2["sum"] - us["sum"])))
        out["side_nod_walk_p95"] = max(sw)
        # G2: every bend tendon taut in every walking reversal case of each mode and bound
        g2 = {}
        lowest = {}
        for mode in self.modes:
            for bound in self.bounds:
                ok = True
                nmin = math.inf
                for axis, col, u0 in (("fe", fe, un), ("lat", lat, us)):
                    for sgn in (1, -1):
                        r = col.solve(sgn * walk_profile(self.rev, mode, axis, bound, self.lvls), 0.0, u0["z"])
                        out["max_residual"] = max(out["max_residual"], r["residual"])
                        nmin = min(nmin, r["N"])
                        if np.any(r["T"] <= 0):
                            ok = False
                g2[f"{mode}|{bound}"] = ok
                lowest[f"{mode}|{bound}"] = nmin
        out["g2"] = g2
        out["walk_lowest_squeeze_n"] = lowest
        return out

    # ---- slack moments
    def slack_moments(self, pre):
        """Moment at the lumbosacral joint (N m) at which each group first goes slack, upright, load shape = walking p95 profile of the
        mode used for the walking nod, scaled; both signs, both axes. None = still taut at the search limit."""
        m = self.models(pre)
        out = {}
        top = R2["loads"]["slack_search_max_nm"]
        for axis in ("fe", "lat"):
            col = m[axis]
            shape = walk_profile(self.rev, self.walk_nod_mode, axis, "p95", self.lvls)
            shape = shape / (abs(self.rev["modes"][self.walk_nod_mode]["reversal"][axis]["p95"]["lsj_range_nm"][1]) * 1000)
            base = col.solve(np.zeros(self.n), 0.0)
            for sgn, sname in ((1, "positive"), (-1, "negative")):
                for gi, gname in enumerate(col.names):
                    if col.T0[gi] <= 0:
                        out[f"{axis}|{sname}|{gname}"] = 0.0
                        continue

                    warm = {"z": base["z"]}

                    def stretch(lam):                   # continuous through zero, unlike the tension
                        r = col.solve(sgn * lam * 1000 * shape, 0.0, warm["z"])
                        warm["z"] = r["z"]
                        return float(col.stretch(r["th"], r["D"], 0.0)[gi])

                    if stretch(top) > 0:
                        out[f"{axis}|{sname}|{gname}"] = None
                        continue
                    warm["z"] = base["z"]
                    if stretch(0.0) <= 0:                # already slack with no load (the standing moment removed)
                        out[f"{axis}|{sname}|{gname}"] = 0.0
                        continue
                    out[f"{axis}|{sname}|{gname}"] = brentq(stretch, 0.0, top, xtol=0.01)
        return out

    # ---- shape and full case set at one preload
    def shape(self, pre):
        m = self.models(pre)
        fe, lat = m["fe"], m["lat"]
        rows, unl = [], []
        z = None
        for label, theta, prof in self.cases:
            frac = pose_fraction(theta)
            target = frac * self.flex if frac >= 0 else -frac * -self.ext
            tot = float(target.sum())
            if abs(frac) >= 1:
                tot -= math.copysign(1e-7, frac)
            M = np.array(prof) * 1000
            r = fe.x_for_total(M, tot, z)
            z = r["z"]
            u = fe.x_for_total(np.zeros(self.n), tot)
            rows.append(self._shape_row(label, frac, r, target, fe, "fe"))
            unl.append(self._shape_row(label, frac, u, target, fe, "fe"))
        side_rows = []
        for label, frac0, prof in self.lat:
            for frac in (frac0, R2["loads"]["side_mid_pose_fraction"] * frac0):
                target = frac * self.lb
                tot = float(target.sum()) - (1e-7 if frac >= 1 else 0.0)
                r = lat.x_for_total(np.array(prof) * 1000, tot)
                side_rows.append(self._shape_row(f"{label} at {frac:g} of range", frac, r, target, lat, "lat"))
        side_unl = []
        for frac in (0.5, 1.0):
            target = frac * self.lb
            u = lat.x_for_total(np.zeros(self.n), float(target.sum()) - (1e-7 if frac >= 1 else 0.0))
            side_unl.append(self._shape_row(f"unloaded side at {frac:g}", frac, u, target, lat, "lat"))
        walk = []
        for mode in self.modes:
            for bound in self.bounds:
                for axis, col in (("fe", fe), ("lat", lat)):
                    for sgn in (1, -1):
                        r = col.solve(sgn * walk_profile(self.rev, mode, axis, bound, self.lvls), 0.0)
                        walk.append({"case": f"walk {mode} {bound} {axis} {'+' if sgn > 0 else '-'}", "T": r["T"].tolist(), "N": r["N"],
                                     "names": col.names, "residual": r["residual"], "bound": bound})
        return rows, unl, side_rows, side_unl, walk

    def _shape_row(self, label, frac, r, target, col, axis):
        th = r["th"]
        rng = np.where(th >= 0, self.flex, self.ext) if axis == "fe" else self.lb
        dev = th - target
        w = int(np.argmax(np.abs(dev)))
        jump_share = np.abs(th[:-1] / rng[:-1] - th[1:] / rng[1:])
        jump_deg = np.abs(np.diff(th))
        jump_even = np.abs(np.diff(target))
        on = np.abs(r["stop"]) > 1e-9
        lv = self.lvls
        sp = [abs(x["spinous_ap"]) for x in lv]
        tr = [x["transverse_ml"] or (x["width"] / 2 + 10.0) for x in lv]
        e = [0.0] * self.n
        if self.fdat["family"] == "K":
            cr = self.fdat["crowns"]
            e_f = [c["e_flex"] for c in cr]
            e_e = [c["e_ext"] for c in cr]
        else:
            e_f = e_e = e
        strap, spin, side_strap = [], [], []
        for i in range(self.n):
            s = r["stop"][i]
            if axis == "fe":
                strap.append(s / (sp[i] + e_f[i]) if s > 0 else 0.0)
                spin.append(-s / (sp[i] - e_e[i]) if s < 0 else 0.0)
            else:
                side_strap.append(abs(s) / tr[i])
        return {"case": label, "pose_fraction": frac, "x_mm": r["x"], "angles_deg": [deg(t) for t in th], "deviation_deg": [deg(d) for d in dev],
                "largest_deviation_deg": deg(dev[w]), "at": lv[w]["level"], "largest_jump_share": float(jump_share.max()),
                "largest_jump_deg": float(deg(jump_deg.max())), "even_jump_deg": float(deg(jump_even.max())), "levels_on_stops": int(on.sum()),
                "stop_nm": [s / 1000 for s in r["stop"]], "largest_stop_nm": float(np.max(np.abs(r["stop"])) / 1000),
                "strap_n": strap, "spinous_n": spin, "side_strap_n": side_strap, "T": r["T"].tolist(), "names": col.names, "N": r["N"],
                "residual": r["residual"]}


# ================================================================================================================ per-variant run

def grid(quick):
    pg = R2["preload_grid"]
    a, b, st = pg["front_n"]
    if quick:
        st = 1000.0
    fronts = [a + st * k for k in range(int(round((b - a) / st)) + 1)]
    sides = pg["side_n"] if not quick else [0.0, 600.0, 1200.0]
    return fronts, sides


def summarise_shape(rows):
    mid = [x for x in rows if 0.0 <= abs(x["pose_fraction"]) < 1.0]
    use = mid or rows
    worst = max(use, key=lambda x: abs(x["largest_deviation_deg"]))
    jump = max(use, key=lambda x: x["largest_jump_share"])
    return {"worst_deviation_deg": worst["largest_deviation_deg"], "case": worst["case"], "at": worst["at"],
            "largest_jump_share": jump["largest_jump_share"], "largest_jump_deg": jump["largest_jump_deg"],
            "even_jump_deg_same_case": jump["even_jump_deg"], "jump_case": jump["case"],
            "cases_with_a_level_on_a_stop": sum(1 for x in use if x["levels_on_stops"]), "cases": len(use),
            "largest_stop_nm": max(x["largest_stop_nm"] for x in rows),
            "largest_strap_n": max([max(x["strap_n"] or [0]) for x in rows] + [0]),
            "largest_spinous_n": max([max(x["spinous_n"] or [0]) for x in rows] + [0]),
            "largest_side_strap_n": max([max(x["side_strap_n"] or [0]) for x in rows] + [0])}


def cable_check(peak, factor=1.0):
    cab = R2["cables"]
    gmin = R2["gates"]["cable_factor_min"]
    out = {}
    for gname, spec_key in (("back", "back"), ("front", "front"), ("left", "side"), ("right", "side")):
        spec = cab[spec_key]
        t = peak.get(gname, 0.0) * factor
        f = group_mbl(spec) / t if t > 0 else None
        rec = {"peak_tension_n": t, "factor_on_break": f, "passes": (f is None or f >= gmin)}
        if f is not None and f < gmin:
            for cnt, d in R2["cable_options_for_factor"]:
                ff = sl.cable_mbl(spec["kind"], d) * cnt / t
                if ff >= gmin:
                    rec["passing_option"] = {"count": cnt, "d_mm": d, "factor": ff}
                    break
        out[gname] = rec
    return out


def flatten(d, prefix=""):
    out = {}
    for k, v in d.items():
        key = f"{prefix}{k}"
        if isinstance(v, dict):
            out.update(flatten(v, key + "."))
        else:
            out[key] = v
    return out


def columnar(rows):
    """A list of (nested) records as one list per flattened key ('a.b'), in row order."""
    flat = [flatten(r) for r in rows]
    keys = sorted({k for f in flat for k in f})
    return {k: [f.get(k) for f in flat] for k in keys}


def row_list(col):
    keys = list(col)
    n = len(col[keys[0]]) if keys else 0
    return [{k: col[k][i] for k in keys} for i in range(n)]


def run_variant(lvls, fdat, rho_p, quick=False):
    an = Analysis(lvls, fdat, rho_p, quick)
    fronts, sides = grid(quick)
    pts = []
    for ts0 in sides:
        for tf0 in fronts:
            pre = preload_set(lvls, fdat, tf0, ts0)
            pts.append(an.point(pre))
    # D: closure needs the standing and the lowest walking squeeze at or above the disc set's closure squeeze
    need = fdat["discs"]["closure_squeeze_n"] if fdat["family"] == "D" else None
    sizing = {}
    for mode in an.modes:
        for bound in an.bounds:
            key = f"{mode}|{bound}"
            ok = [p for p in pts if p["g2"][key] and (need is None or (p["standing_squeeze_n"] >= need and p["walk_lowest_squeeze_n"][key] >= need))]
            ok_g2 = [p for p in pts if p["g2"][key]]
            rec = {"mode": mode, "bound": bound}
            if not ok_g2:
                rec["g2"] = None
            else:
                rec["g2"] = min(ok_g2, key=lambda p: (p["standing_squeeze_n"], p["preload"]["front"]))["preload"]
            rec["g2_and_closure"] = min(ok, key=lambda p: (p["standing_squeeze_n"], p["preload"]["front"]))["preload"] if ok else None
            nod_ok = [p for p in ok if max(abs(p["nod_gov_upright"]["nod_deg"]), abs(p["nod_gov_mid"]["nod_deg"])) <= R2["gates"]["nod_governing_max_deg"]
                      and p["nod_walk_p95"]["largest"] <= R2["gates"]["nod_walk_max_deg"]]
            gates = R2["gates"]

            def exceed(p):                               # largest nod over its gate (<= 1 meets both gates)
                return max(max(abs(p["nod_gov_upright"]["nod_deg"]), abs(p["nod_gov_mid"]["nod_deg"])) / gates["nod_governing_max_deg"],
                           p["nod_walk_p95"]["largest"] / gates["nod_walk_max_deg"])
            if ok:
                bn = min(ok, key=lambda p: (round(exceed(p), 6), p["standing_squeeze_n"]))
                rec["best_nod"] = {"preload": bn["preload"], "nod_gov_upright_deg": bn["nod_gov_upright"]["nod_deg"], "nod_gov_mid_deg": bn["nod_gov_mid"]["nod_deg"],
                                   "nod_walk_p95_deg": bn["nod_walk_p95"]["largest"], "largest_nod_over_gate": exceed(bn), "standing_squeeze_n": bn["standing_squeeze_n"]}
            if nod_ok:                                   # the smallest preload meeting G2 (and closure for D) and both nod gates
                best = min(nod_ok, key=lambda p: (p["standing_squeeze_n"], p["preload"]["front"]))
                rec["sized"] = best["preload"]
                rec["nod_met"] = True
            elif ok:                                     # nod gates not achievable: the smallest preload meeting G2 (and closure)
                rec["sized"] = rec["g2_and_closure"]
                rec["nod_met"] = False
            else:
                rec["sized"] = None
                rec["nod_met"] = False
            if rec["sized"] is not None:
                p = next(q for q in pts if q["preload"] == rec["sized"])
                rec["nod_gov_upright_deg"] = p["nod_gov_upright"]["nod_deg"]
                rec["nod_gov_mid_deg"] = p["nod_gov_mid"]["nod_deg"]
                rec["nod_walk_p95_deg"] = p["nod_walk_p95"]["largest"]
                rec["standing_squeeze_n"] = p["standing_squeeze_n"]
            sizing[key] = rec
    # design preload: the p95 sizing of the most demanding mode
    p95 = [v for v in sizing.values() if v["bound"] == "p95" and v["sized"] is not None]
    design = max(p95, key=lambda v: v["standing_squeeze_n"]) if p95 else None
    # full case set at every distinct sized preload (peak squeeze, tensions, cable factors)
    full = {}
    for key, rec in sizing.items():
        if rec["sized"] is None:
            continue
        pk = json.dumps(rnd(rec["sized"], 6), sort_keys=True)
        if pk not in full:
            full[pk] = an.shape(rec["sized"])
        rows, unl, side_rows, side_unl, walk = full[pk]
        walk_b = [w for w in walk if w["bound"] == rec["bound"]]
        allrows = rows + side_rows + walk_b
        peak = {}
        for r in allrows:
            for nm, t in zip(r["names"], r["T"]):
                peak[nm] = max(peak.get(nm, 0.0), t)
        rec["peak_squeeze_n"] = max(r["N"] for r in allrows)
        rec["lowest_squeeze_n"] = min(r["N"] for r in allrows)
        rec["peak_tension_n"] = peak
        rec["cables"] = cable_check(peak)
        rec["cables_combined_axis"] = cable_check(peak, R2["gates"]["combined_axis_factor"])
        rec["max_residual"] = max(r["residual"] for r in allrows)
    out = {"grid": columnar([{"front": p["preload"]["front"], "side": p["preload"]["side"], "back": p["preload"]["back"], "standing_squeeze_n": p["standing_squeeze_n"],
                     "nod_gov_upright_deg": p["nod_gov_upright"]["nod_deg"], "nod_gov_mid_deg": p["nod_gov_mid"]["nod_deg"],
                     "nod_walk_p95_deg": p["nod_walk_p95"]["largest"], "nod_walk_p95_from_standing_deg": p["nod_walk_p95"]["largest_from_standing"],
                     "lumped_nod_gov_deg": p["lumped_nod_gov_deg"],
                     "side_nod_gov_deg": p["side_nod_gov_upright"]["nod_deg"], "side_nod_walk_p95_deg": p["side_nod_walk_p95"],
                     "split_upright": {k: v for k, v in p["nod_gov_upright"].items() if k != "nod_deg"},
                     "split_mid": {k: v for k, v in p["nod_gov_mid"].items() if k != "nod_deg"},
                     "g2": p["g2"]} for p in pts]),
           "sizing": sizing, "walk_nod_mode": an.walk_nod_mode,
           "max_residual_grid": max(p["max_residual"] for p in pts)}
    # slack moments on a coarser front step
    st = R2["preload_grid"]["slack_front_step_n"] if not quick else 2000.0
    slack = []
    for ts0 in sides:
        for tf0 in fronts:
            if abs(tf0 / st - round(tf0 / st)) > 1e-9:
                continue
            pre = preload_set(lvls, fdat, tf0, ts0)
            slack.append({"front": tf0, "side": ts0, "back": pre["back"], "slack_lsj_nm": an.slack_moments(pre)})
    out["slack"] = columnar(slack)
    if design is not None:
        pre = design["sized"]
        rows, unl, side_rows, side_unl, walk = full[json.dumps(rnd(pre, 6), sort_keys=True)]
        out["design"] = {"from": f"{design['mode']}|{design['bound']}", "preload": pre,
                         "reference_angles_deg": [deg(t) for t in an.models(pre)["fe"].th0],
                         "shape_loaded": summarise_shape(rows), "shape_unloaded": summarise_shape(unl),
                         "side_loaded": summarise_shape(side_rows), "side_unloaded": summarise_shape(side_unl),
                         "rows": rows, "unloaded_rows": unl, "side_rows": side_rows, "side_unloaded_rows": side_unl,
                         "drive": drive(an, pre, rows), "pair_mismatch": pair_mismatch(an, rows, unl)}
        out["design"]["max_residual"] = max(r["residual"] for r in rows + unl + side_rows + side_unl)
    return out, an


def drive(an, pre, rows):
    """What the drive sees: tendon travels over the full range (unloaded), pulley ratio, shaft torque at the smallest pulley allowed."""
    m = an.models(pre)
    fe, lat = m["fe"], m["lat"]
    z = np.zeros(an.n)
    full_f = fe.x_for_total(z, float(an.flex.sum()) - 1e-7)
    full_e = fe.x_for_total(z, -float(an.ext.sum()) + 1e-7)
    up = fe.solve(z, 0.0)
    cab = R2["cables"]["front"]
    rmin = TG["cable"][cab["kind"]][R2["pulley"]["min_bend_dia_per_d_key"]] * cab["d_mm"] / 2
    rho = an.rho_p
    r_f, r_b = (rmin, rmin / rho) if rho <= 1 else (rmin * rho, rmin)
    torque = [abs(r["T"][0] * r_b - r["T"][1] * r_f) / 1000 for r in rows]
    side_full = lat.x_for_total(z, float(an.lb.sum()) - 1e-7)
    side_r = TG["cable"][R2["cables"]["side"]["kind"]][R2["pulley"]["min_bend_dia_per_d_key"]] * R2["cables"]["side"]["d_mm"] / 2
    return {"shaft_travel_full_flex_mm": full_f["x"], "shaft_travel_full_ext_mm": full_e["x"],
            "back_travel_mm": full_f["x"] - full_e["x"], "front_travel_mm": rho * (full_f["x"] - full_e["x"]), "pulley_front_over_back": rho,
            "pulley_back_radius_mm": r_b, "pulley_front_radius_mm": r_f,
            "shaft_stroke_deg": [deg(full_f["x"] / r_b), deg(full_e["x"] / r_b)],
            "shaft_torque_largest_nm": max(torque), "shaft_torque_standing_nm": abs(pre["back"] * r_b - pre["front"] * r_f) / 1000,
            "unloaded_full_flex_tensions_n": dict(zip(fe.names, full_f["T"].tolist())), "upright_unloaded_tensions_n": dict(zip(fe.names, up["T"].tolist())),
            "side_shaft_travel_each_way_mm": side_full["x"], "side_pulley_radius_mm": side_r,
            "side_shaft_stroke_each_way_deg": deg(side_full["x"] / side_r),
            "side_unloaded_full_tensions_n": dict(zip(lat.names, side_full["T"].tolist()))}


def paths(angles, back, front, c_pos, c_neg):
    """Rigid-kinematics pair path changes from the zero pose: P = lever th + c th^2 / 2 (back), -f th + c th^2 / 2 (front)."""
    th = np.asarray(angles, float)
    c = np.where(th >= 0, c_pos, c_neg)
    q = 0.5 * c * th * th
    return float(np.dot(back, th) + q.sum()), float(-np.dot(front, th) + q.sum())


def pair_mismatch(an, rows, unl):
    """Front path less what a plain stepped pulley takes in (mismatch = P_f + rho_p P_b), over the loaded and unloaded holds; split into the
    lever part (first order) and the second-order part (rolling and tube mouths)."""
    fd = an.fdat
    c_pos, c_neg = np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"])
    out = {}
    for name, rs in (("loaded", rows), ("unloaded", unl)):
        tot, lev = [], []
        for r in rs:
            th = np.radians(r["angles_deg"])
            pb, pf = paths(th, fd["back"], fd["front"], c_pos, c_neg)
            lb_, lf_ = paths(th, fd["back"], fd["front"], 0 * c_pos, 0 * c_neg)
            tot.append(pf + an.rho_p * pb)
            lev.append(lf_ + an.rho_p * lb_)
        out[name] = {"total_mm": [min(tot), max(tot)], "lever_part_mm": [min(lev), max(lev)],
                     "second_order_part_mm": [min(t - l for t, l in zip(tot, lev)), max(t - l for t, l in zip(tot, lev))]}
    return out


# ================================================================================================================ K: mismatch to tension

def even_curve(lvls, back, front, c_pos, c_neg, steps=200):
    flex = np.array([sl.rad(lv["flex_deg"]) for lv in lvls])
    ext = np.array([sl.rad(lv["ext_deg"]) for lv in lvls])
    pts = []
    for k in range(-steps, steps + 1):
        lam = k / steps
        ang = lam * flex if lam >= 0 else lam * ext
        pts.append(paths(ang, back, front, c_pos, c_neg))
    return pts


def profiled_mismatch(curve, holds):
    """A pulley profiled to the even-motion curve (front length as a function of back length, round 1's front_on_cam): mismatch at the holds."""
    bs = np.array([p[0] for p in curve])
    fs = np.array([p[1] for p in curve])
    order = np.argsort(bs, kind="stable")
    bs, fs = bs[order], fs[order]
    return [pf - float(np.interp(pb, bs, fs)) for pb, pf in holds]


def least_monotone_mismatch(points):
    """Least take-up (max - min of the residual) of ANY non-increasing profile front = F(back) through the points: for points sorted by
    back length, a non-increasing F must leave at least the largest rise of front length over a later point (minimax isotonic bound)."""
    pts = sorted(points)
    worst = 0.0
    running_min_front = math.inf
    for pb, pf in pts:
        running_min_front = min(running_min_front, pf)
        worst = max(worst, pf - running_min_front)
    return worst


def k_mismatch(an, design_rows, pre):
    fd = an.fdat
    lvls = an.lvls
    c_pos, c_neg = np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"])
    back, front = np.array(fd["back"]), np.array(fd["front"])
    curve = even_curve(lvls, back, front, c_pos, c_neg)
    holds = [paths(np.radians(r["angles_deg"]), back, front, c_pos, c_neg) for r in design_rows]
    # stepped pulley set at full flexion (round 1)
    full = curve[-1]
    rho = -full[1] / full[0]
    st_even = [pf + rho * pb for pb, pf in curve]
    st_holds = [pf + rho * pb for pb, pf in holds]
    prof = profiled_mismatch(curve, holds)
    lowest = least_monotone_mismatch(curve + holds)
    col = an.models(pre)["fe"]
    kf = col.k[1]
    stepped_range = max(st_even + st_holds) - min(st_even + st_holds)
    prof_range = max(prof) - min(prof)
    fbar = float(np.dot(shares(lvls), front))
    t_pre = pre["front"]
    out = {"stepped_pulley_front_over_back": rho, "stepped_mismatch_mm": [min(st_even + st_holds), max(st_even + st_holds)],
           "stepped_range_mm": stepped_range, "profiled_mismatch_holds_mm": [min(prof), max(prof)], "profiled_range_mm": prof_range,
           "least_any_monotone_profile_mm": lowest, "front_pair_stiffness_n_per_mm": kf,
           "tension_swing_stepped_n": stepped_range * kf, "tension_swing_profiled_n": prof_range * kf,
           "tension_swing_least_profile_n": lowest * kf}
    # sprung take-up of the profiled pulley's travel, preloaded to the front preload (it never slackens)
    if prof_range > 0 and t_pre > 0:
        k_sp = t_pre / prof_range                        # [design] the spring's force changes by at most the preload over the travel
        k_in = 1 / (1 / k_sp + 1 / kf)                   # spring in series with the front pair
        out["sprung_take_up"] = {"travel_mm": prof_range, "spring_rate_n_per_mm": k_sp, "preload_n": t_pre,
                                 "dead_band_deg": deg(prof_range / fbar), "stiffness_inside_nm_per_deg": k_in * fbar ** 2 / 1000 * math.pi / 180,
                                 "rigid_loop_stiffness_nm_per_deg": kf * fbar ** 2 / 1000 * math.pi / 180, "share_weighted_front_lever_mm": fbar,
                                 "definition": "band = take-up travel / share-weighted front lever; inside it the front pair is held through the spring "
                                               "(rate preload / travel) in series with the cable; outside it the take-up is on its stop and the loop is rigid. "
                                               "It covers the forward/back pair only; the crowns' lift also stretches the side tendons (see the solved tensions)."}
    # algebra: constant lever ratio under rolling
    out["constant_ratio_algebra"] = ("(b + c th) / (f - c th) = b / f for all th requires c th (b + f) = 0, i.e. c = R - gap/4 = 0: a crown of "
                                     "radius gap/4 (3 mm here) whose rolling stiffness N (R - gap/4) is zero, so the level has no restoring "
                                     "moment and the stiffness-share rule R = c x lever / range (C12) cannot hold; with the dispatch's sign "
                                     "(b - R th, f + R th) the same algebra gives the same result. No crown layout keeps the pair ratio fixed.")
    return out


# ================================================================================================================ B: friction

def b_friction(an, pre, peak_n):
    pv = R2["pivot"]
    ring = an.fdat["ring"]
    out = []
    for i, lv in enumerate(an.lvls):
        rows = {}
        for name, N in (("standing", sum([pre["back"], pre["front"], 2 * pre["side"]])), ("peak", peak_n)):
            mf = pv["mu"] * N * pv["r_ball_mm"]
            rows[name] = {"friction_nm": mf / 1000, "stick_band_fwd_deg": deg(mf / ring["k_forward"][i]),
                          "stick_band_back_deg": deg(mf / ring["k_back"][i]), "stick_band_side_deg": deg(mf / ring["k_side"][i]),
                          "over_ring_moment_full_fwd": mf / (ring["k_forward"][i] * an.flex[i]),
                          "over_ring_moment_full_back": mf / (ring["k_back"][i] * an.ext[i]),
                          "over_ring_moment_full_side": mf / (ring["k_side"][i] * an.lb[i])}
        out.append({"level": lv["level"], "ring_k_fwd_nm_per_deg": ring["k_forward"][i] / 1000 * math.pi / 180,
                    "ring_moment_full_fwd_nm": ring["k_forward"][i] * an.flex[i] / 1000, **rows})
    return out


def b_one_ring_share(lvls, fdat_sep, fdat_one):
    """Unloaded share error per direction: the tension at which each level reaches its range, relative to the mean (0 = all together)."""
    out = {}
    for name, fd in (("separate", fdat_sep), ("one ring", fdat_one)):
        r = fd["ring"]
        res = {}
        for d, k, lever, rng in (("forward", r["k_forward"], fd["back"], [sl.rad(lv["flex_deg"]) for lv in lvls]),
                                 ("back", r["k_back"], fd["front"], [sl.rad(lv["ext_deg"]) for lv in lvls]),
                                 ("side", r["k_side"], fd["side"], [sl.rad(lv["lb_deg"]) for lv in lvls])):
            t = [kk * a / l for kk, a, l in zip(k, rng, lever)]
            m = sum(t) / len(t)
            res[d] = {"tension_to_reach_range_n": t, "largest_share_error": max(abs(x / m - 1) for x in t)}
        out[name] = res
    return out


# ================================================================================================================ D: checks

def d_checks(an, pre, sz):
    ds = an.fdat["discs"]["discs"]
    rows = []
    st = pre["back"] + pre["front"] + 2 * pre["side"]
    gov_rows = [r for r in an.design_rows if r["case"].startswith("governing")] if hasattr(an, "design_rows") else []
    for i, (lv, q) in enumerate(zip(an.lvls, ds)):
        th_full = max(an.flex[i], an.ext[i])
        rec = {"level": lv["level"], "hardness": q["hardness"], "footprint_scale": q["footprint_scale"], "t_mm": q["t_mm"],
               "pocket_each_side_mm": q["pocket_each_side_mm"], "area_mm2": q["area_mm2"], "shape_factor": q["shape_factor"],
               "k_axial_n_per_mm": q["k_axial"], "k_fe_nm_per_deg": q["k_fe"] / 1000 * math.pi / 180, "k_lb_nm_per_deg": q["k_lb"] / 1000 * math.pi / 180,
               "moment_full_forward_nm": q["moment_full_forward_nm"], "closure_squeeze_n": q["squeeze_to_stay_closed_n"],
               "closed_at_standing": st >= q["squeeze_to_stay_closed_n"], "closed_at_lowest": sz["lowest_squeeze_n"] >= q["squeeze_to_stay_closed_n"],
               "static_strain_at_standing": st / (q["ec_mpa"] * q["area_mm2"]), "static_limit": q["static_limit"]}
        rec["static_ok"] = rec["static_strain_at_standing"] <= q["static_limit"]
        g = [r for r in gov_rows]
        if g:
            r = g[0]
            edge = r["N"] / (q["ec_mpa"] * q["area_mm2"]) + q["a_mm"] * abs(math.radians(r["angles_deg"][i])) / q["t_mm"]
        else:
            edge = sz["peak_squeeze_n"] / (q["ec_mpa"] * q["area_mm2"]) + q["a_mm"] * th_full / q["t_mm"]
        rec["edge_strain_governing"] = edge
        rec["dynamic_limit"] = q["dynamic_limit"]
        rec["dynamic_ok"] = edge <= q["dynamic_limit"]
        rec["edge_strain_peak_full_range"] = sz["peak_squeeze_n"] / (q["ec_mpa"] * q["area_mm2"]) + q["tilt_edge_strain_full"]
        rec["stress_standing_mpa"] = st / q["area_mm2"]
        rec["stress_peak_mpa"] = sz["peak_squeeze_n"] / q["area_mm2"]
        t_need, pocket = static_pocket_needed(lv, q)
        rec["thickness_for_static_and_closed_mm"] = t_need
        rec["pocket_each_side_for_that_mm"] = pocket
        # lift-off in the solved holds: the disc's own moment against squeeze x kern
        opened = [r["case"] for r in getattr(an, "design_rows", []) if q["k_fe"] * abs(math.radians(r["angles_deg"][i])) > r["N"] * q["kern_fe_mm"]]
        opened += [r["case"] for r in getattr(an, "design_side_rows", []) if q["k_lb"] * abs(math.radians(r["angles_deg"][i])) > r["N"] * q["kern_lb_mm"]]
        rec["opens_in_solved_holds"] = len(opened)
        rec["opens_in_cases"] = opened[:4]
        rows.append(rec)
    return rows


# ================================================================================================================ main

def variants(lvls):
    gov = [m for m in next(p for lab, _, p in fe_cases(lvls) if lab.startswith("governing"))]
    mat = matched_layout(lvls, gov)
    r1 = round1_layout(lvls, gov)
    return mat, r1, [
        ("D matched, free-slip faces, least squash", "D", mat, {"faces": "free-slip", "rule": "least-squash"}),
        ("D matched, bonded-formula faces, least squash", "D", mat, {"faces": "bonded-formula", "rule": "least-squash"}),
        ("D round 1 layout, free-slip faces, least closure squeeze", "D", r1, {"faces": "free-slip", "rule": "least-closure-squeeze"}),
        ("B matched", "B", mat, {}),
        ("B round 1 layout", "B", r1, {}),
        ("K crown (round 1 K2b, insert 2 mm forward)", "K", r1, {}),
    ]


def run(quick=False):
    first = R2["first_moving_level"]
    lvls = sl.levels(first)
    mat, r1, vs = variants(lvls)
    out = {"schema": "dg-006-column/1", "levels_file": sl.LEVELS.relative_to(sl.PKG.parents[2]).as_posix(), "first_moving_level": first,
           "levels": [lv["level"] for lv in lvls], "quick": quick,
           "constants": {"column_length_mm": column_length(lvls), "tendon_length_mm": column_length(lvls) + R2["drive_run_mm"],
                         "group_stiffness_n_per_mm": {g: group_stiffness(R2["cables"][g], column_length(lvls) + R2["drive_run_mm"]) for g in ("back", "front", "side")},
                         "breaking_load_n": {g: group_mbl(R2["cables"][g]) for g in ("back", "front", "side")},
                         "standing_moment_nm": standing(lvls), "governing_moment_nm": next(p for lab, _, p in fe_cases(lvls) if lab.startswith("governing")),
                         "side_governing_moment_nm": max(lat_cases(lvls), key=lambda c: c[2][-1])[2]},
           "layouts": {"ratio-matched": mat, "round 1 (unmatched)": r1}, "variants": {}}
    items = [(name, fam, lay, var, quick) for name, fam, lay, var in vs]
    workers = max(1, min(len(items), os.cpu_count() or 1))
    if workers > 1:
        with multiprocessing.get_context("spawn").Pool(workers) as pool:
            done = pool.map(do_variant, items, chunksize=1)
    else:
        done = [do_variant(it) for it in items]
    for name, v in done:                               # pool.map keeps the input order: the output does not depend on the workers
        out["variants"][name] = v
    return out


def do_variant(item):
    """One variant: family data, the column runs and the family-specific checks."""
    name, fam, lay, var, quick = item
    lvls = sl.levels(R2["first_moving_level"])
    fd = family(fam, lvls, lay, var)
    if fd is None:
        return name, {"family": fam, "feasible": False}
    rho_p = lay["pulley_rho"]
    if fam == "K":                                   # stepped pulley set at full flexion on the rolled paths (round 1's step)
        pb, pf = paths([sl.rad(lv["flex_deg"]) for lv in lvls], fd["back"], fd["front"], np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"]))
        rho_p = -pf / pb
    res, an = run_variant(lvls, fd, rho_p, quick)
    v = {"family": fam, "layout": lay["name"], "feasible": True, "pulley_rho": rho_p, **res,
         "levers": {"back": fd["back"], "front": fd["front"], "side": fd["side"]}}
    if fam == "D":
        v["discs"] = {k: val for k, val in fd["discs"].items() if k != "discs"}
        if "design" in res:
            an.design_rows = res["design"]["rows"]
            an.design_side_rows = res["design"]["side_rows"]
            sz = res["sizing"][res["design"]["from"]]
            v["disc_checks"] = d_checks(an, res["design"]["preload"], sz)
            # core sleeve variant at the design preload and two others
            fdc = family(fam, lvls, lay, {**var, "core_gap": True})
            core = []
            for tf0 in sorted({1000.0, 2000.0, res["design"]["preload"]["front"]}):
                pre = preload_set(lvls, fd, tf0, res["design"]["preload"]["side"])
                plain = build(lvls, fd, "fe", pre, lay["pulley_rho"])
                sleeve = build(lvls, fdc, "fe", pre, lay["pulley_rho"])
                rec = {"front": tf0, "side": pre["side"]}
                for nm, col in (("without", plain), ("with", sleeve)):
                    un = col.solve(np.zeros(len(lvls)))
                    ld = col.solve(an.gov, 0.0, un["z"])
                    rec[f"nod_{nm}_sleeve_deg"] = deg(ld["sum"] - un["sum"])
                    rec[f"squash_change_{nm}_mm"] = ld["D"] - un["D"]
                core.append(rec)
            v["core_sleeve"] = core
    if fam == "B" and "design" in res:
        sz = res["sizing"][res["design"]["from"]]
        v["friction"] = b_friction(an, res["design"]["preload"], sz["peak_squeeze_n"])
        v["one_ring_vs_separate"] = b_one_ring_share(lvls, fd, family(fam, lvls, lay, {"one_ring": True}))
        v["ring"] = {k: (list(val) if hasattr(val, "__len__") else val) for k, val in fd["ring"].items()}
    if fam == "K":
        v["crowns"] = fd["crowns"]
        v["travel_over_lever"] = fd["travel_over_lever"]
        if "design" in res:
            v["mismatch"] = k_mismatch(an, res["design"]["rows"], res["design"]["preload"])
            t = [r["T"] for r in res["design"]["rows"]]
            v["mismatch"]["solved_front_tension_range_holds_n"] = [min(x[1] for x in t), max(x[1] for x in t)]
            v["mismatch"]["solved_back_tension_range_holds_n"] = [min(x[0] for x in t), max(x[0] for x in t)]
    return name, v


# ================================================================================================================ tables

def fmt(x, n=1):
    if x is None:
        return "-"
    if isinstance(x, bool):
        return "yes" if x else "no"
    if isinstance(x, (int, float)):
        return f"{x:.{n}f}"
    return str(x)


def table(head, rows):
    out = ["| " + " | ".join(head) + " |", "|" + "---|" * len(head)]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return out


def tables(o):
    L = [f"# dg-006 column solver tables", "",
         f"Written by `package/scripts/column.py` (no hand editing). Levels: `{o['levels_file']}`, first moving level {o['first_moving_level']}. "
         f"Tendon length {fmt(o['constants']['tendon_length_mm'], 0)} mm; group stiffness back {fmt(o['constants']['group_stiffness_n_per_mm']['back'], 0)}, "
         f"front {fmt(o['constants']['group_stiffness_n_per_mm']['front'], 0)}, each side {fmt(o['constants']['group_stiffness_n_per_mm']['side'], 0)} N/mm. "
         "Nod = block rotation with the shaft held, loaded minus unloaded (M = 0) at the same shaft position. Forces N, moments N m, angles deg.", ""]
    for nm, lay in o["layouts"].items():
        L.append(f"## Lever layout: {nm}" + (f" (front/back {lay['rho']})" if lay.get("rho") else f" (stepped pulley front/back {fmt(lay['pulley_rho'], 3)})"))
        L.append("")
        L += table(["Level", "Back lever", "Back window", "Front lever", "Front boss"],
                   [[lv, fmt(b), f"{fmt(w[0])} to {fmt(w[1])}", fmt(f), fmt(bs)] for lv, b, w, f, bs in zip(o["levels"], lay["back"], lay["windows"], lay["front"], lay["boss"])])
        L.append("")
    for name, v in o["variants"].items():
        L.append(f"## {name}")
        L.append("")
        if not v.get("feasible"):
            L.append("No feasible set (see column.json).")
            L.append("")
            continue
        L.append("### Nod at the governing load versus preload (selected rows)")
        L.append("")
        rows = []
        for g in row_list(v["grid"]):
            if g["side"] in (0.0, 600.0, 1200.0) and g["front"] in (0.0, 500.0, 1000.0, 1500.0, 2000.0, 3000.0, 4000.0):
                rows.append([fmt(g["front"], 0), fmt(g["side"], 0), fmt(g["back"], 0), fmt(g["standing_squeeze_n"], 0), fmt(g["nod_gov_upright_deg"], 2),
                             fmt(g["nod_gov_mid_deg"], 2), fmt(g["lumped_nod_gov_deg"], 2), fmt(g["split_upright.path_deg"], 2), fmt(g["split_upright.shape_deg"], 2),
                             fmt(g["nod_walk_p95_deg"], 2), fmt(g["nod_walk_p95_from_standing_deg"], 2), fmt(g["side_nod_gov_deg"], 2), fmt(g["side_nod_walk_p95_deg"], 2)])
        L += table(["Front pre", "Side pre", "Back pre", "Standing squeeze", "Nod gov upright (signed)", "Nod gov mid-range", "Frozen-share nod", "of which path",
                    "of which shape", "Nod walk p95", "Walk p95 from standing", "Side nod gov", "Side nod walk p95"], rows)
        L.append("")
        L.append("### Preload sizing (G2: every bend tendon taut through the walking reversal bound, both axes)")
        L.append("")
        rows = []
        for key, s in sorted(v["sizing"].items()):
            if s.get("sized") is None:
                rows.append([s["mode"], s["bound"], "none on grid"] + ["-"] * 11)
                continue
            p = s["sized"]
            c = s["cables"]
            cc = s["cables_combined_axis"]
            rows.append([s["mode"], s["bound"], f"{fmt(p['back'], 0)} / {fmt(p['front'], 0)} / {fmt(p['side'], 0)}", fmt(s["standing_squeeze_n"], 0),
                         fmt(s["peak_squeeze_n"], 0), fmt(s["lowest_squeeze_n"], 0), fmt(s["nod_gov_upright_deg"], 2), fmt(s["nod_gov_mid_deg"], 2), fmt(s["nod_walk_p95_deg"], 2),
                         fmt(s["nod_met"]), " / ".join(fmt(c[g]["peak_tension_n"], 0) for g in ("back", "front", "left")),
                         " / ".join(fmt(c[g]["factor_on_break"], 1) for g in ("back", "front", "left")),
                         " / ".join(fmt(cc[g]["factor_on_break"], 1) for g in ("back", "front", "left")),
                         "; ".join(f"{g}: {c[g]['passing_option']['count']} x {c[g]['passing_option']['d_mm']:g} mm" for g in ("back", "front", "left") if "passing_option" in c[g]) or "-"])
        L += table(["Mode", "Bound", "Preload back / front / side", "Standing squeeze", "Peak squeeze", "Lowest squeeze", "Nod gov upright", "Nod gov mid",
                    "Nod walk p95", "Nod gates met", "Peak T back / front / side", "Factor on break", "Factor x1.12 (D9)", "Cable that passes"], rows)
        L.append("")
        rows = []
        for key, s in sorted(v["sizing"].items()):
            g2 = s.get("g2")
            bn = s.get("best_nod")
            rows.append([s["mode"], s["bound"], f"{fmt(g2['back'], 0)} / {fmt(g2['front'], 0)} / {fmt(g2['side'], 0)}" if g2 else "none on grid",
                         f"{fmt(bn['preload']['back'], 0)} / {fmt(bn['preload']['front'], 0)} / {fmt(bn['preload']['side'], 0)}" if bn else "-",
                         fmt(bn["standing_squeeze_n"], 0) if bn else "-", fmt(bn["nod_gov_upright_deg"], 2) if bn else "-", fmt(bn["nod_gov_mid_deg"], 2) if bn else "-",
                         fmt(bn["nod_walk_p95_deg"], 2) if bn else "-", fmt(bn["largest_nod_over_gate"], 2) if bn else "-"])
        L += table(["Mode", "Bound", "G2 alone: back / front / side", "Best nod: back / front / side", "its standing squeeze", "nod gov upright", "nod gov mid",
                    "nod walk p95", "largest nod / gate"], rows)
        L.append("")
        if "design" in v:
            d = v["design"]
            L.append(f"### Shape at the design preload ({d['from']}: back {fmt(d['preload']['back'], 0)}, front {fmt(d['preload']['front'], 0)}, side {fmt(d['preload']['side'], 0)})")
            L.append("")
            rows = []
            for nm2, s in (("forward/back loaded", d["shape_loaded"]), ("forward/back unloaded", d["shape_unloaded"]), ("side loaded", d["side_loaded"]),
                           ("side unloaded", d["side_unloaded"])):
                rows.append([nm2, fmt(s["worst_deviation_deg"], 2), s["case"], s["at"], fmt(s["largest_jump_share"], 2), fmt(s["largest_jump_deg"], 2),
                             fmt(s["even_jump_deg_same_case"], 2), f"{s['cases_with_a_level_on_a_stop']} of {s['cases']}", fmt(s["largest_stop_nm"], 1),
                             fmt(s["largest_strap_n"], 0), fmt(s["largest_spinous_n"], 0), fmt(s["largest_side_strap_n"], 0)])
            L += table(["Test", "Worst level error", "Case", "At", "Largest jump (share)", "Largest jump", "Even-share jump", "Cases with a level on a stop",
                        "Largest stop moment", "Strap N", "Spinous N", "Side strap N"], rows)
            L.append("")
            dr = d["drive"]
            pm = d["pair_mismatch"]
            L.append(f"Drive: back travel {fmt(dr['back_travel_mm'])} mm, front {fmt(dr['front_travel_mm'])} mm, pulley front/back {fmt(dr['pulley_front_over_back'], 3)}, "
                     f"radii {fmt(dr['pulley_back_radius_mm'], 0)} / {fmt(dr['pulley_front_radius_mm'], 0)} mm, shaft stroke {fmt(dr['shaft_stroke_deg'][0])} / {fmt(dr['shaft_stroke_deg'][1])} deg, "
                     f"largest shaft torque {fmt(dr['shaft_torque_largest_nm'], 0)} N m (standing {fmt(dr['shaft_torque_standing_nm'], 0)}), unloaded full-bend back tension "
                     f"{fmt(dr['unloaded_full_flex_tensions_n']['back'], 0)} N; side travel {fmt(dr['side_shaft_travel_each_way_mm'])} mm each way. "
                     f"Pair mismatch with the stepped pulley over the loaded holds {fmt(pm['loaded']['total_mm'][0], 2)} to {fmt(pm['loaded']['total_mm'][1], 2)} mm "
                     f"(lever part {fmt(pm['loaded']['lever_part_mm'][0], 3)} to {fmt(pm['loaded']['lever_part_mm'][1], 3)}, second-order part "
                     f"{fmt(pm['loaded']['second_order_part_mm'][0], 2)} to {fmt(pm['loaded']['second_order_part_mm'][1], 2)}).")
            L.append("")
        if "disc_checks" in v:
            L.append(f"### Discs ({v['discs']['rule']}, {v['discs']['faces']} faces; share error {fmt(100 * v['discs']['share_error'], 0)} %, closure squeeze {fmt(v['discs']['closure_squeeze_n'], 0)} N)")
            L.append("")
            L += table(["Level", "Hardness", "Scale", "t mm", "Area mm2", "k axial N/mm", "k bend N m/deg", "Closure N", "Closed standing", "Closed lowest",
                        "Static strain", "limit", "Edge strain gov", "limit", "Stress standing MPa", "Stress peak MPa", "t for closed and static, mm", "Opens in solved holds"],
                       [[r["level"], r["hardness"], fmt(r["footprint_scale"], 1), fmt(r["t_mm"]), fmt(r["area_mm2"], 0), fmt(r["k_axial_n_per_mm"], 0), fmt(r["k_fe_nm_per_deg"], 2),
                         fmt(r["closure_squeeze_n"], 0), fmt(r["closed_at_standing"]), fmt(r["closed_at_lowest"]), fmt(r["static_strain_at_standing"], 3), fmt(r["static_limit"], 2),
                         fmt(r["edge_strain_governing"], 3), fmt(r["dynamic_limit"], 2), fmt(r["stress_standing_mpa"], 1), fmt(r["stress_peak_mpa"], 1),
                         fmt(r["thickness_for_static_and_closed_mm"], 1), str(r["opens_in_solved_holds"])] for r in v["disc_checks"]])
            L.append("")
            L += table(["Front pre", "Side pre", "Nod without sleeve", "Nod with sleeve", "Squash change without, mm", "with, mm"],
                       [[fmt(c["front"], 0), fmt(c["side"], 0), fmt(c["nod_without_sleeve_deg"], 2), fmt(c["nod_with_sleeve_deg"], 2), fmt(c["squash_change_without_mm"], 3),
                         fmt(c["squash_change_with_mm"], 3)] for c in v["core_sleeve"]])
            L.append("")
        if "friction" in v:
            L.append("### Pivot friction against the ring (B)")
            L.append("")
            L += table(["Level", "Ring k fwd N m/deg", "Ring moment full fwd", "Friction standing", "Stick band fwd deg", "back", "side", "Friction / ring, fwd", "back", "side",
                        "Friction peak", "Friction / ring at peak, fwd"],
                       [[r["level"], fmt(r["ring_k_fwd_nm_per_deg"], 2), fmt(r["ring_moment_full_fwd_nm"], 2), fmt(r["standing"]["friction_nm"], 2),
                         fmt(r["standing"]["stick_band_fwd_deg"], 2), fmt(r["standing"]["stick_band_back_deg"], 2), fmt(r["standing"]["stick_band_side_deg"], 2),
                         fmt(r["standing"]["over_ring_moment_full_fwd"], 2), fmt(r["standing"]["over_ring_moment_full_back"], 2), fmt(r["standing"]["over_ring_moment_full_side"], 2),
                         fmt(r["peak"]["friction_nm"], 2), fmt(r["peak"]["over_ring_moment_full_fwd"], 2)] for r in v["friction"]])
            L.append("")
            o1 = v["one_ring_vs_separate"]
            L.append("Unloaded share error (tension to reach each level's range, largest departure from the mean): " + "; ".join(
                f"{nm2}: forward {fmt(100 * r['forward']['largest_share_error'], 0)} %, back {fmt(100 * r['back']['largest_share_error'], 0)} %, side {fmt(100 * r['side']['largest_share_error'], 0)} %"
                for nm2, r in o1.items()) + ".")
            L.append("")
        if "mismatch" in v:
            m = v["mismatch"]
            L.append("### Crown pair mismatch and the rigid loop (K)")
            L.append("")
            L += table(["Quantity", "Value"], [
                ["Stepped pulley front/back", fmt(m["stepped_pulley_front_over_back"], 3)],
                ["Stepped pulley mismatch, even motion and holds, mm", f"{fmt(m['stepped_mismatch_mm'][0], 2)} to {fmt(m['stepped_mismatch_mm'][1], 2)}"],
                ["Profiled pulley (fitted to even motion), holds, mm", f"{fmt(m['profiled_mismatch_holds_mm'][0], 2)} to {fmt(m['profiled_mismatch_holds_mm'][1], 2)}"],
                ["Least take-up of any monotone profile, mm", fmt(m["least_any_monotone_profile_mm"], 2)],
                ["Front pair stiffness, N/mm", fmt(m["front_pair_stiffness_n_per_mm"], 0)],
                ["Tension swing, stepped / profiled / best profile, N", f"{fmt(m['tension_swing_stepped_n'], 0)} / {fmt(m['tension_swing_profiled_n'], 0)} / {fmt(m['tension_swing_least_profile_n'], 0)}"],
                ["Solved front tension over the holds (rigid loop, design preload), N", f"{fmt(m['solved_front_tension_range_holds_n'][0], 0)} to {fmt(m['solved_front_tension_range_holds_n'][1], 0)}"],
                ["Sprung take-up: dead band deg / stiffness inside N m/deg / rigid N m/deg",
                 f"{fmt(m['sprung_take_up']['dead_band_deg'], 2)} / {fmt(m['sprung_take_up']['stiffness_inside_nm_per_deg'], 2)} / {fmt(m['sprung_take_up']['rigid_loop_stiffness_nm_per_deg'], 1)}" if "sprung_take_up" in m else "-"],
            ])
            L.append("")
            L.append(m["constant_ratio_algebra"])
            L.append("")
    return "\n".join(L) + "\n"


def dumps(obj, ind=0):
    """JSON with sorted keys, one key per line, and lists of scalars kept on one line (the file stays readable and small)."""
    pad = " " * (ind + 1)
    if isinstance(obj, dict):
        if not obj:
            return "{}"
        items = [f"{pad}{json.dumps(k)}: {dumps(obj[k], ind + 1)}" for k in sorted(obj)]
        return "{\n" + ",\n".join(items) + "\n" + " " * ind + "}"
    if isinstance(obj, list):
        if all(not isinstance(v, (dict, list)) for v in obj):
            return json.dumps(obj)
        return "[\n" + ",\n".join(pad + dumps(v, ind + 1) for v in obj) + "\n" + " " * ind + "]"
    return json.dumps(obj)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true")
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    raw = run(quick=a.quick)
    worst = max([v.get("max_residual_grid", 0) for v in raw["variants"].values()] +
                [v.get("design", {}).get("max_residual", 0) for v in raw["variants"].values()], default=0)
    raw["largest_equilibrium_residual_relative"] = float(f"{worst:.1e}")
    out = rnd(raw)
    out["largest_equilibrium_residual_relative"] = raw["largest_equilibrium_residual_relative"]
    d = Path(a.out) if a.out else sl.DATA
    d.mkdir(parents=True, exist_ok=True)
    (d / "column.json").write_text(dumps(out) + "\n", encoding="utf-8")
    (d / "column_tables.md").write_text(tables(out), encoding="utf-8")
    print(f"column.json and column_tables.md written to {d} ({len(out['variants'])} variants, largest equilibrium residual {worst:.1e})")


if __name__ == "__main__":
    main()
