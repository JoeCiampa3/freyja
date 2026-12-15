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

SECOND PASS (every rule below was written before the runs it governs; the functions named carry the detail)
13. Sourced constants: targets.json r2.sourced (all read through a summarising fetch tool: fetch-summary). Gallagher's rows replace round
    1's elastomer rows for every disc (the 90A 0.16 Hz limit becomes 0.25); the 4 mm 7x19 breaking load is S3i's 8.34 kN (unchanged);
    PETG long-term allowable = the stress whose total creep strain reaches 1 % at 10^4 h on Romeijn 2022's 23 C law [design criterion]
    (2.56 MPa), short-term gate = the lower sourced Z compressive yield (20.0 MPa) / 1.5. The first pass's keys and numbers are kept
    (its B friction table still uses the placeholder mu 0.08 and 9 mm radius and says so).
14. G2 sizing for the second pass (size_g2): least standing squeeze on the preload grid meeting G2 for every walking mode at the bound,
    by bisection over the front preload at each side preload (assumes G2 is monotone in the front preload).
15. D_unbonded (unbonded_search): the whole option space (hardness 80A to 60D, footprint 0.4 to 1.0, pocket 0 to 6 mm, both face models)
    at its own G2-sized squeezes; per level the option with the least max(closure, static, edge) ratio, no share match imposed.
16. D_keyed (choose_keyed, keyed_select, keyed_checks): faces keyed to end rings, bonded-face formulas with the hole, no closure
    requirement, pivot at the disc centre, torsion G J / t (G = E0 / 3, J = solid-ellipse constant less the hole's polar moment).
    Checks: static strain at standing (static limit); peak squeeze + full-range tilt (0.16 Hz limit, rare bends; holds and moves);
    peak squeeze + walking tilt (0.32 Hz limit, walking p95); tensile edge strain flagged above 0.10. Rule: the share-matched set whose
    smallest area is largest; fallback when no set passes: the least largest strain ratio. The squeezes and walking tilts the checks
    need come from a fixed point (choose, size G2, solve, choose again until the set repeats); the solved design point is re-checked.
17. B (pivot_catalogue): every catalogue pivot at every level: fit (od + 2 x 4 mm wall inside the facing endplate's inscribed circle),
    height, sheaf bore, tilt (combined need, pre-tilted mount), rating (axial bearings min(C0a, 1.2 Ca); radial: wrong type; DIN 6319:
    seat pressure vs SKF K0 500 MPa; igus: maker's static axial), friction moment mu N r over the sourced mu range, stick band, ratio to
    the ring moment at full range. Friction is reported, not put into the statics.
18. Sweep (taper_layouts, do_point, select_design): taper from the uniform lever (the windows share no value: the least-violation value,
    flagged) to the matched layout in 5 steps, times tilt stiffness x1/x2/x4 (D_keyed, tilt only) or T_full 300/600/1200 N (B); each point
    sized for G2 at p95. Selection rule in select_design's docstring.
19. Held stiffness (held_stiffness): small-signal around upright standing with both shafts held: +/-1 N m as a pure couple and as the
    walking p95 profile; axial by static condensation of the exact Hessian (levels free to tilt), and the joints alone.
20. Gates (gates_for): G2 and G5 (cables x1.12, PETG long-term and short-term print, family parts) at each family design point: D_keyed
    and B from the sweep, D_unbonded (matched layout), K and K with 3 x 4 mm cables per group (round 1 layout).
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
    if isinstance(obj, np.bool_):
        return bool(obj)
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

    def __init__(self, names, lev, xc, k, T0, c_pos, c_neg, kj_pos, kj_neg, lo, hi, axial_c1, m_standing, axial_extra=None, locked=None):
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
        # third pass: sealed levels (walking lock). A locked level keeps its reference angle; the lock carries whatever moment it must.
        self.locked_mask = np.zeros(self.n, bool) if locked is None else np.asarray(locked, bool)

    def lock_vector(self, lock=None):
        """Per-level lock angle (rad), NaN = free: the constructor's sealed levels at their reference angle, overridden where lock is given."""
        out = np.where(self.locked_mask, self.th0, np.nan)
        if lock is not None:
            lk = np.asarray(lock, float)
            out = np.where(np.isnan(lk), out, lk)
        return out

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

    def solve(self, M, x=0.0, z0=None, tol=1e-10, maxit=200, lock=None):
        """lock: per-level angles (rad, NaN = free) held fixed in addition to the constructor's sealed levels (column.lock_vector)."""
        M = np.asarray(M, float)
        lk = self.lock_vector(lock)
        is_lk = ~np.isnan(lk)
        z = np.append(self.th0.copy(), 0.0) if z0 is None else np.array(z0, float)
        z[:-1] = np.clip(z[:-1], self.lo, self.hi)
        z[:-1] = np.where(is_lk, lk, z[:-1])
        lo = np.append(np.where(is_lk, lk, self.lo), -np.inf)
        hi = np.append(np.where(is_lk, lk, self.hi), np.inf)
        lk_full = np.append(is_lk, False)
        E = self.energy(z, M, x)
        for it in range(maxit):
            g, H, T, N = self.grad_hess(z, M, x)
            eps = 1e-12
            act = ((z <= lo + eps) & (g > 0)) | ((z >= hi - eps) & (g < 0)) | lk_full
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
        return self.result(z, M, x, lk)

    def moment_scale(self, z, M, T):
        th = z[:-1]
        v = np.abs(self.lev) + np.abs(self._c(th) * th)
        s = np.empty(self.n + 1)
        s[:-1] = np.abs(M) + T @ v + np.abs(self._kj(th) * th) + 1.0
        s[-1] = max(T.sum(), self.N_ref, 1.0)
        return s

    def result(self, z, M, x, lk=None):
        g, H, T, N = self.grad_hess(z, M, x)
        th = z[:-1]
        stop = -g[:-1]
        is_lk = np.zeros(self.n, bool) if lk is None else ~np.isnan(lk)
        on = ((th <= self.lo + 1e-12) | (th >= self.hi - 1e-12)) & ~is_lk
        scale = self.moment_scale(z, M, T)
        res = np.where(on | is_lk, 0.0, np.abs(g[:-1]) / scale[:-1])
        # a level on a stop must be pushed into it
        bad_stop = on & (((th >= self.hi - 1e-12) & (stop < -1e-6 * scale[:-1])) | ((th <= self.lo + 1e-12) & (stop > 1e-6 * scale[:-1])))
        res = np.where(bad_stop, np.abs(stop) / scale[:-1], res)
        lock_m = np.where(is_lk, stop, 0.0)              # moment the lock must react (N mm; + = the level is driven forward / to the right, so the lock pushes back)
        stop = np.where(on, stop, 0.0)
        ax_res = abs(g[-1]) / scale[-1]
        return {"th": th.copy(), "D": float(z[-1]), "T": T.copy(), "N": float(N), "stop": stop, "x": float(x), "z": z.copy(),
                "residual": float(max(res.max(), ax_res)), "sum": float(th.sum()), "lock": lock_m, "locked": is_lk}

    def x_for_total(self, M, target, z0=None, lock=None):
        """Shaft position at which the column's total angle equals target (rad); the sum is non-decreasing in x."""
        cache = {"z": z0}

        def f(x):
            r = self.solve(M, x, cache["z"], lock=lock)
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
        return self.solve(M, x, cache["z"], lock=lock)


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
    mat = sl.cast_pu(hard)                             # second pass: Gallagher's rows as sourced (r2.sourced.cast_pu)
    a = (min(lv["half_ant"], lv["half_post"]) - 1.0) * scale
    b = (lv["width"] / 2 - 1.0) * scale
    r = hole_d / 2
    if a - r < 3.0 or b - r < 3.0:                     # [design] at least 3 mm of urethane beside the hole
        return None
    t = lv["t_mean"] + 2 * pocket
    area, i_fe, i_lb, perim = holed_ellipse(a, b, r)
    S = area / (perim * t)
    ks, kt = (el["k_shape"], el["tilt_coeff"]) if faces in ("bonded-formula", "keyed") else (0.0, 0.0)
    ec = mat["e0_mpa"] * (1 + 2 * ks * S * S)
    eb = mat["e0_mpa"] * (1 + kt * S * S)
    j_tors = math.pi * a ** 3 * b ** 3 / (a * a + b * b) - math.pi * r ** 4 / 2   # solid-ellipse St Venant constant less the hole's polar
    g_mod = mat["e0_mpa"] / 3.0                                                       # incompressible: G = E0 / 3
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
            "moment_full_forward_nm": k_fe * sl.rad(lv["flex_deg"]) / 1000, "tilt_edge_strain_full": max(a * th_fe, b * th_lb) / t,
            "e0_mpa": mat["e0_mpa"], "dyn_032_limit": mat["dyn_032hz"], "dyn_016_limit": mat["dyn_016hz"], "compression_set": mat.get("compression_set"),
            "j_torsion_mm4": j_tors, "torsion_nmm_per_rad": g_mod * j_tors / t}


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
    if variant.get("cables"):
        out["cables"] = variant["cables"]
    if fam == "D":
        sel = variant.get("sel") or choose_discs(lvls, back, variant.get("faces", "free-slip"), variant.get("rule", "least-squash"))
        if sel is None:
            return None
        ds = sel["discs"]
        ksc = variant.get("kj_scale", 1.0)                 # sweep: tilt stiffness scaled, axial and torsion unchanged
        k_fe = np.array([q["k_fe"] for q in ds]) * ksc
        k_lb = np.array([q["k_lb"] for q in ds]) * ksc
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
        tf = variant.get("t_full", pv["t_full_n"])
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
                    "ring": {"k_forward": k_fwd, "k_back": k_back, "k_side": k_side, "one_ring": one_ring, "t_full_n": tf}, "print_compliance": c1})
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


def build(lvls, fdat, axis, pre, rho_p, axial_override=None, locked=None):
    n = len(lvls)
    L = column_length(lvls) + R2["drive_run_mm"]
    cab = fdat.get("cables") or R2["cables"]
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
    return Column(names, lev, xc, k, T0, ax["c_pos"], ax["c_neg"], ax["kj_pos"], ax["kj_neg"], lo, hi, fdat["axial_c1"], m_st, extra, locked)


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
        self.locked = None                               # third pass: per-level sealed mask (both axes); None = every level free

    def models(self, pre):
        key = (round(pre["back"], 6), round(pre["front"], 6), round(pre["side"], 6))
        if key not in self._models:
            self._models[key] = {ax: build(self.lvls, self.fdat, ax, pre, self.rho_p, locked=self.locked) for ax in ("fe", "lat")}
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
                                     "names": col.names, "residual": r["residual"], "bound": bound, "mode": mode, "axis": axis,
                                     "angles_deg": [deg(t) for t in r["th"]]})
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


def cable_check(peak, factor=1.0, cab=None):
    cab = cab or R2["cables"]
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
    need = fdat["discs"].get("closure_squeeze_n") if fdat["family"] == "D" else None      # keyed discs: None (no closure requirement)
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
        rec["cables"] = cable_check(peak, cab=fdat.get("cables"))
        rec["cables_combined_axis"] = cable_check(peak, R2["gates"]["combined_axis_factor"], cab=fdat.get("cables"))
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
    if fam == "D" and var.get("faces") == "keyed" and "design" in res:
        pre = res["design"]["preload"]
        rows, unl, side_rows, side_unl, walk = an.shape(pre)
        v["keyed_checks"] = keyed_checks(an, pre, rows, side_rows, walk)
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


# ================================================================================================================ second pass

SRC = R2["sourced"]
KEY = R2["keyed"]
SWP = R2["sweep"]


def bound_sets():
    """Reversal bounds used for preload sizing: p95 and max over every walking mode, and the hold_pitch mode alone at p95."""
    modes = R2["loads"]["walk_modes"]
    return {"p95": [(m, "p95") for m in modes], "max": [(m, "max") for m in modes], "hold_pitch": [("hold_pitch", "p95")]}


def g2_check(an, pre, keys, early=True):
    """G2 at one preload: every bend tendon taut in every walking reversal case of the (mode, bound) pairs, both axes and signs, upright,
    shaft at x = 0. Returns (ok, lowest tension N, lowest squeeze N); with early=True it stops at the first slack tendon."""
    m = an.models(pre)
    low_t, low_n, ok = math.inf, math.inf, True
    for axis in ("fe", "lat"):
        col = m[axis]
        base = col.solve(np.zeros(an.n), 0.0)
        for mode, bound in keys:
            for sgn in (1, -1):
                r = col.solve(sgn * walk_profile(an.rev, mode, axis, bound, an.lvls), 0.0, base["z"])
                low_t = min(low_t, float(r["T"].min()))
                low_n = min(low_n, r["N"])
                if np.any(r["T"] <= 0):
                    ok = False
                    if early:
                        return ok, low_t, low_n
    return ok, low_t, low_n


def size_g2(an, keys, quick=False):
    """Least standing squeeze on the preload grid that meets G2 for every (mode, bound) in keys: for each side preload, bisection over the
    front grid for the smallest front that passes (assumes G2 is monotone in the front preload at a fixed side preload; the point found
    passes and the grid point below it fails), then the side preload with the least standing squeeze (ties: smaller front)."""
    fronts, sides = grid(quick)
    best = None
    for ts0 in sides:
        cache = {}

        def ok(i):
            if i not in cache:
                cache[i] = g2_check(an, preload_set(an.lvls, an.fdat, fronts[i], ts0), keys)[0]
            return cache[i]
        hi = len(fronts) - 1
        if not ok(hi):
            continue
        lo = -1
        while hi - lo > 1:
            mid = (lo + hi) // 2
            if ok(mid):
                hi = mid
            else:
                lo = mid
        pre = preload_set(an.lvls, an.fdat, fronts[hi], ts0)
        key = (round(pre["back"] + pre["front"] + 2 * pre["side"], 6), fronts[hi])
        if best is None or key < best[0]:
            best = (key, pre)
    return None if best is None else best[1]


def squeeze_of(pre):
    return pre["back"] + pre["front"] + 2 * pre["side"]


def quick_peak(an, pre):
    """Largest and least squeeze over a reduced case set (governing load upright and at mid-range, every walking mode at the max bound,
    the side governing load): the estimate used to choose keyed discs before the full case set is solved."""
    m = an.models(pre)
    fe, lat = m["fe"], m["lat"]
    ns = []
    ld, un = an.nod(fe, an.gov)
    ns += [ld["N"], un["N"]]
    ldm, _ = an.nod(fe, an.gov, 0.5 * an.flex.sum())
    ns.append(ldm["N"])
    for mode in an.modes:
        for axis, col in (("fe", fe), ("lat", lat)):
            for sgn in (1, -1):
                ns.append(col.solve(sgn * walk_profile(an.rev, mode, axis, "max", an.lvls), 0.0)["N"])
    ls, _ = an.nod(lat, an.lat_gov)
    ns.append(ls["N"])
    return max(ns), min(ns)


# ---------------------------------------------------------------------------------------------------------------- D_unbonded: failure

def unbonded_search(lvls, n_st, n_low, n_pk):
    """Whole option space of the unbonded disc at the G2-sized squeezes, per level and per face model (free-slip = E0, the lower bound;
    bonded-formula = the upper bound, the favourable one for an unbonded disc). Per option:
        closure ratio = squeeze to stay closed over the full range / lowest squeeze      (<= 1 keeps the disc closed)
        static ratio  = standing squeeze / (Ec A) / static limit
        edge ratio    = (peak squeeze / (Ec A) + full-range tilt edge strain) / 0.16 Hz limit
        miss          = max of the three (<= 1 passes all three).
    Rule (declared before running): per level the option with the least miss (ties: larger area, then thicker, then hardness name).
    Share matching is NOT imposed: it can only remove options, so a level that misses here misses in every share-matched set.
    Thickness needed for closed-and-static at that option's footprint: t >= (Eb/Ec) x max(a th_fe, b th_lb) x (N_st / N_low) / static."""
    hole = R2["sheaf_hole_mm"]
    out = []
    for lv in lvls:
        rec = {"level": lv["level"], "t_available_mm": lv["t_mean"] + 2 * KEY["pocket_max_mm"]}
        best_all = None
        for faces in ("free-slip", "bonded-formula"):
            best = None
            for h in KEY["hardness"]:
                for s in KEY["footprint_scale"]:
                    for p in KEY["pocket_each_side_mm"]:
                        q = disc_option(lv, h, s, p, faces, hole)
                        if q is None:
                            continue
                        ea = q["ec_mpa"] * q["area_mm2"]
                        cl = q["squeeze_to_stay_closed_n"] / n_low
                        st = n_st / ea / q["static_limit"]
                        ed = (n_pk / ea + q["tilt_edge_strain_full"]) / q["dynamic_limit"]
                        miss = max(cl, st, ed)
                        key = (round(miss, 9), -q["area_mm2"], -q["t_mm"], q["hardness"])
                        if best is None or key < best[0]:
                            t_need = (q["eb_mpa"] / q["ec_mpa"]) * q["tilt_edge_strain_full"] * q["t_mm"] * (n_st / n_low) / q["static_limit"]
                            best = (key, {"faces": faces, "hardness": h, "footprint_scale": s, "pocket_each_side_mm": p, "t_mm": q["t_mm"],
                                          "area_mm2": q["area_mm2"], "closure_ratio": cl, "static_ratio": st, "edge_ratio": ed, "miss": miss,
                                          "static_strain": n_st / ea, "static_limit": q["static_limit"], "edge_strain": n_pk / ea + q["tilt_edge_strain_full"],
                                          "dynamic_limit": q["dynamic_limit"], "closure_squeeze_n": q["squeeze_to_stay_closed_n"],
                                          "t_needed_closed_and_static_mm": t_need})
            rec[faces] = best[1]
            if best_all is None or best[0] < best_all[0]:
                best_all = best
        rec["best"] = best_all[1]
        rec["passes"] = best_all[1]["miss"] <= 1.0
        out.append(rec)
    return {"n_standing": n_st, "n_lowest": n_low, "n_peak": n_pk, "levels": out, "every_level_passes": all(r["passes"] for r in out),
            "rule": "per level the least max(closure, static, edge) ratio over hardness x footprint scale x pocket x face model; share match not imposed"}


# ---------------------------------------------------------------------------------------------------------------- D_keyed: discs

def keyed_options(lv, n_st, n_pk, th_walk=(0.0, 0.0)):
    """Keyed options at one level with the pre-solve strain estimates; th_walk = (forward/back, side) walking tilt in rad (largest |angle|
    over the walking p95 cases of the previous fixed-point round; 0 in the first round)."""
    out = []
    for h in KEY["hardness"]:
        for s in KEY["footprint_scale"]:
            for p in KEY["pocket_each_side_mm"]:
                q = disc_option(lv, h, s, p, "keyed", R2["sheaf_hole_mm"])
                if q is None:
                    continue
                ea = q["ec_mpa"] * q["area_mm2"]
                q["static_strain_est"] = n_st / ea
                q["gov_strain_est"] = n_pk / ea + q["tilt_edge_strain_full"]
                q["walk_strain_est"] = n_pk / ea + max(q["a_mm"] * th_walk[0], q["b_mm"] * th_walk[1]) / q["t_mm"]
                q["passes_est"] = (q["static_strain_est"] <= q["static_limit"] and q["gov_strain_est"] <= q["dyn_016_limit"]
                                   and q["walk_strain_est"] <= q["dyn_032_limit"])
                out.append(q)
    return out


def keyed_ratio(q):
    """Largest strain over its limit of one keyed option at the estimated squeezes (static at standing; peak + full-range tilt at 0.16 Hz;
    peak + estimated walking tilt at 0.32 Hz)."""
    return max(q["static_strain_est"] / q["static_limit"], q["gov_strain_est"] / q["dyn_016_limit"], q["walk_strain_est"] / q["dyn_032_limit"])


def choose_keyed(lvls, back, n_st, n_pk, th_walk=None):
    """Keyed disc set. Every option is checked before the column is solved: static strain at the standing squeeze within the static limit;
    peak squeeze plus full-range tilt strain within the 0.16 Hz limit (the stops cap every level at its range, so this bounds every
    hold and move); peak squeeze plus the estimated walking tilt within the 0.32 Hz limit (th_walk from the previous round). Share match: moment at full forward range over the back lever within +/-tol of the set's mean.
    Rule (declared before running): the set whose SMALLEST disc area is largest (lowest worst print stress under the end rings); ties by
    the larger total area, then the smaller share error. Per level the largest-area option within tol of the reference ratio is taken
    (ties: closer to the reference, then thicker, then hardness name).
    Fallback (declared before running): if some level has no option that passes, the share-matched set with the least largest strain
    ratio (max over levels of max(static / limit, governing / limit)) is taken instead, ties by the larger smallest area; it is flagged
    strict = False with the levels that fail and by how much."""
    tol = KEY["share_tolerance"]
    th_walk = th_walk or [(0.0, 0.0)] * len(lvls)
    allopts = [keyed_options(lv, n_st, n_pk, tw) for lv, tw in zip(lvls, th_walk)]
    opts = [[q for q in o if q["passes_est"]] for o in allopts]
    counts = [len(o) for o in opts]
    strict = all(opts)
    if not strict:
        opts = allopts
    ratios = sorted({round(q["moment_full_forward_nm"] / b_, 6) for os_, b_ in zip(opts, back) for q in os_})
    best = None
    for ref in ratios:
        pick = []
        for os_, b_ in zip(opts, back):
            near = [q for q in os_ if abs(q["moment_full_forward_nm"] / (ref * b_) - 1) <= tol]
            if not near:
                break
            if strict:
                pick.append(max(near, key=lambda q, b_=b_: (round(q["area_mm2"], 6), -round(abs(q["moment_full_forward_nm"] / (ref * b_) - 1), 9),
                                                             q["t_mm"], q["hardness"])))
            else:
                pick.append(min(near, key=lambda q: (round(keyed_ratio(q), 9), -round(q["area_mm2"], 6), -q["t_mm"], q["hardness"])))
        else:
            per = [q["moment_full_forward_nm"] / b_ for q, b_ in zip(pick, back)]
            m = sum(per) / len(per)
            err = max(abs(p / m - 1) for p in per)
            if err > tol:
                continue
            key = (-round(min(q["area_mm2"] for q in pick), 6), -round(sum(q["area_mm2"] for q in pick), 6), round(err, 9))
            if not strict:
                key = (round(max(keyed_ratio(q) for q in pick), 9),) + key
            if best is None or key < best[0]:
                best = (key, pick, ref, err)
    if best is None:
        return None
    _, pick, ref, err = best
    fails = [{"level": lv["level"], "ratio": keyed_ratio(q)} for lv, q in zip(lvls, pick) if keyed_ratio(q) > 1.0]
    best_free = []
    for lv, o in zip(lvls, allopts):
        b = min(o, key=lambda q: (round(keyed_ratio(q), 9), -q["area_mm2"], q["hardness"]))
        best_free.append({"level": lv["level"], "ratio": keyed_ratio(b), "hardness": b["hardness"], "footprint_scale": b["footprint_scale"],
                          "pocket_each_side_mm": b["pocket_each_side_mm"], "static": b["static_strain_est"] / b["static_limit"],
                          "governing": b["gov_strain_est"] / b["dyn_016_limit"], "walking": b["walk_strain_est"] / b["dyn_032_limit"]})
    return {"discs": pick, "share_error": err, "closure_squeeze_n": None, "static_window_top_n": min(q["squeeze_at_static_limit_n"] for q in pick),
            "rule": ("keyed: largest smallest area passing static and 0.16 Hz checks, share +/-25 %" if strict else
                     "keyed FALLBACK: no option passes at some level; least largest strain ratio, share +/-25 %"), "faces": "keyed", "strict": strict,
            "failing_levels": fails, "options_passing_per_level": counts, "estimates_n": {"standing": n_st, "peak": n_pk},
            "walk_tilt_estimate_deg": [[deg(a), deg(b)] for a, b in th_walk], "best_option_per_level_without_share_match": best_free}


def walk_tilts(an, pre):
    """Largest |level angle| (rad) per level over the walking p95 cases of every mode, both signs, forward/back and side, shaft at x = 0."""
    m = an.models(pre)
    out = np.zeros((an.n, 2))
    for j, axis in enumerate(("fe", "lat")):
        col = m[axis]
        base = col.solve(np.zeros(an.n), 0.0)
        for mode in an.modes:
            for sgn in (1, -1):
                r = col.solve(sgn * walk_profile(an.rev, mode, axis, "p95", an.lvls), 0.0, base["z"])
                out[:, j] = np.maximum(out[:, j], np.abs(r["th"]))
    return [(float(a), float(b)) for a, b in out]


def keyed_select(lvls, layout, quick=False):
    """Fixed point between the disc set and what it sees: start with no squeeze and no walking tilt, choose a set, size G2 (p95 bound) on
    it, take the standing and quick-peak squeezes and the solved walking tilts per level, choose again; stop when the set repeats (at most
    8 rounds; otherwise the last set is used and flagged converged = False)."""
    n_st = n_pk = 0.0
    tw = None
    prev, hist = None, []
    sel = None
    for it in range(8):
        sel = choose_keyed(lvls, layout["back"], n_st, n_pk, tw)
        if sel is None:
            return None, {"history": hist, "converged": False}
        sig = [[q["hardness"], q["footprint_scale"], q["pocket_each_side_mm"]] for q in sel["discs"]]
        if sig == prev:
            return sel, {"history": hist, "converged": True}
        prev = sig
        fd = family("D", lvls, layout, {"faces": "keyed", "sel": sel})
        an = Analysis(lvls, fd, layout["pulley_rho"], quick)
        pre = size_g2(an, bound_sets()["p95"], quick)
        if pre is None:
            return sel, {"history": hist, "converged": False, "note": "no G2 preload on the grid"}
        n_st = squeeze_of(pre)
        n_pk, _ = quick_peak(an, pre)
        tw = walk_tilts(an, pre)
        hist.append({"round": it, "set": sig, "standing_squeeze_n": n_st, "peak_squeeze_n": n_pk, "strict": sel["strict"],
                     "walk_tilt_deg": [[deg(a), deg(b)] for a, b in tw]})
    return sel, {"history": hist, "converged": False}


def keyed_checks(an, pre, rows, side_rows, walk, bound="p95"):
    """Solved-case checks of the keyed discs: static strain at the standing squeeze (static limit); squeeze plus tilt strain at every
    hold and governing move, forward/back and side (0.16 Hz limit: rare bends); at every walking case of the bound (0.32 Hz limit:
    walking-range tilts); the tensile edge strain on the opening side, tilt strain less squeeze strain, largest over every case (flagged
    above r2.keyed.tensile_edge_flag)."""
    ds = an.fdat["discs"]["discs"]
    st = squeeze_of(pre)
    wk = [w for w in walk if w["bound"] == bound]
    peak = max(r["N"] for r in rows + side_rows + wk)
    out = []
    for i, (lv, q) in enumerate(zip(an.lvls, ds)):
        ea = q["ec_mpa"] * q["area_mm2"]

        def tilt(r, side):
            return (q["b_mm"] if side else q["a_mm"]) * abs(math.radians(r["angles_deg"][i])) / q["t_mm"]
        gov = [(r["N"] / ea + tilt(r, False), r["case"]) for r in rows] + [(r["N"] / ea + tilt(r, True), r["case"]) for r in side_rows]
        wlk = [(r["N"] / ea + tilt(r, r["axis"] == "lat"), r["case"]) for r in wk]
        ten = [(tilt(r, False) - r["N"] / ea, r["case"]) for r in rows] + [(tilt(r, True) - r["N"] / ea, r["case"]) for r in side_rows] + \
              [(tilt(r, r["axis"] == "lat") - r["N"] / ea, r["case"]) for r in wk]
        g, w, tn = max(gov), max(wlk), max(ten)
        rec = {"level": lv["level"], "hardness": q["hardness"], "footprint_scale": q["footprint_scale"], "pocket_each_side_mm": q["pocket_each_side_mm"],
               "t_mm": q["t_mm"], "a_mm": q["a_mm"], "b_mm": q["b_mm"], "area_mm2": q["area_mm2"], "shape_factor": q["shape_factor"],
               "k_axial_n_per_mm": q["k_axial"], "k_fe_nm_per_deg": q["k_fe"] / 1000 * math.pi / 180, "k_lb_nm_per_deg": q["k_lb"] / 1000 * math.pi / 180,
               "torsion_nm_per_rad": q["torsion_nmm_per_rad"] / 1000, "torsion_nm_per_deg": q["torsion_nmm_per_rad"] / 1000 * math.pi / 180,
               "static_strain": st / ea, "static_limit": q["static_limit"], "governing_strain": g[0], "governing_case": g[1], "limit_016hz": q["dyn_016_limit"],
               "walking_strain": w[0], "walking_case": w[1], "limit_032hz": q["dyn_032_limit"], "tensile_edge_strain": tn[0], "tensile_case": tn[1],
               "stress_standing_mpa": st / q["area_mm2"], "stress_peak_mpa": peak / q["area_mm2"], "compression_set": q["compression_set"],
               "squash_standing_mm": st / q["k_axial"]}
        rec["static_ok"] = rec["static_strain"] <= rec["static_limit"]
        rec["governing_ok"] = g[0] <= q["dyn_016_limit"]
        rec["walking_ok"] = w[0] <= q["dyn_032_limit"]
        rec["tensile_flag"] = tn[0] > KEY["tensile_edge_flag"]
        out.append(rec)
    return out


# ---------------------------------------------------------------------------------------------------------------- B: catalogue pivots

def pivot_names():
    pv = SRC["pivots"]
    return sorted(k for k, v in pv.items() if isinstance(v, dict) and "kind" in v)


def pivot_catalogue(lvls, n_st, n_pk, ring):
    """Every catalogue pivot at every level. Fit: od + 2 x wall inside the inscribed circle of the smaller facing endplate section (also
    reported centred on the pivot axis: inscribed less twice the circle's offset from the disc-centre line); height within the disc space
    + 2 x the largest pocket (unsourced height: not passed); bore >= the sheaf hole; tilt: the maker's tilt against the combined need
    sqrt(((flex + ext) / 2)^2 + side^2), i.e. a mount pre-tilted to the middle of the forward/back range ((flex - ext) / 2) with a full
    side bend at the same time (the forward/back half-span alone is also reported). Rating at the peak squeeze: axial bearing <= min(C0a,
    1.2 Ca) (Schaeffler's limit without a closed housing); radial bearing: fails (makers: Fa/Fr <= 0.3, a pure axial load is the wrong
    type, no axial rating published); DIN 6319 pair: pressure on the projected seat annulus pi/4 (seat_od^2 - d_seat^2) <= SKF K0 for
    steel/steel; polymer: <= the maker's static axial load. Friction moment = mu x N_standing x r_slide over the sourced mu range;
    stick band = friction moment / ring stiffness; ratio = friction moment / ring moment at full range."""
    pv = SRC["pivots"]
    fr = SRC["friction"]
    wall = R2["fit"]["pivot_wall_mm"]
    bs = sl.body_sections()
    hole = R2["sheaf_hole_mm"]
    hmax = 2 * KEY["pocket_max_mm"]
    flex = [sl.rad(lv["flex_deg"]) for lv in lvls]
    ext = [sl.rad(lv["ext_deg"]) for lv in lvls]
    lb = [sl.rad(lv["lb_deg"]) for lv in lvls]
    out = {}
    for name in pivot_names():
        c = pv[name]
        mu = fr[c["mu"]]
        rows = []
        for i, lv in enumerate(lvls):
            b = bs[lv["level"]]
            need = c["od"] + 2 * wall
            sag = (deg(flex[i]) + deg(ext[i])) / 2
            side = deg(lb[i])
            comb = math.hypot(sag, side)
            tilt, tilt_src = c["tilt_deg"], "maker"
            if tilt is None and c["kind"] == "washer":
                tilt, tilt_src = max(pv["washer_pair_tilt_deg_recalled"]), "recalled, unsourced"
            if tilt is None:
                tilt_src = "unsourced"
            if c["kind"] == "axial":
                cap = min(c["axial_static_n"], pv["axial_bearing_housing_factor"] * c["axial_dynamic_n"])
                rating_ok, rating = n_pk <= cap, {"capacity_n": cap, "peak_n": n_pk, "margin": cap / n_pk}
            elif c["kind"] == "radial":
                rating_ok, rating = False, {"note": "radial bearing under an axial load: Fa/Fr >> 0.3 (Schaeffler S1), no axial rating published"}
            elif c["kind"] == "washer":
                ann = math.pi / 4 * (c["seat_od"] ** 2 - c["d_seat"] ** 2)
                p = n_pk / ann
                lim = SRC["steel_steel_specific_static_load_mpa"]
                rating_ok, rating = p <= lim, {"seat_annulus_mm2": ann, "pressure_peak_mpa": p, "limit_mpa": lim, "margin": lim / p}
            else:
                cap = c["axial_static_n"]
                rating_ok, rating = n_pk <= cap, {"capacity_n": cap, "peak_n": n_pk, "margin": cap / n_pk, "standing_n": n_st, "standing_margin": cap / n_st}
            fric = {}
            for tag, m in (("low", mu[0]), ("high", mu[1])):
                mf = m * n_st * c["r_slide"]
                fric[tag] = {"mu": m, "friction_nm": mf / 1000,
                             "stick_band_deg": {"forward": deg(mf / ring["k_forward"][i]), "back": deg(mf / ring["k_back"][i]), "side": deg(mf / ring["k_side"][i])},
                             "over_ring_moment_full": {"forward": mf / (ring["k_forward"][i] * flex[i]), "back": mf / (ring["k_back"][i] * ext[i]),
                                                       "side": mf / (ring["k_side"][i] * lb[i])}}
            rec = {"level": lv["level"], "inscribed_mm": b["inscribed_mm"], "needs_mm": need, "fits": need <= b["inscribed_mm"],
                   "fits_centred": need <= b["inscribed_mm"] - 2 * b["centre_offset_mm"], "height_mm": c["height"],
                   "height_available_mm": lv["t_mean"] + hmax, "height_ok": None if c["height"] is None else c["height"] <= lv["t_mean"] + hmax,
                   "bore_mm": c["d"], "bore_ok": c["d"] >= hole, "tilt_deg": tilt, "tilt_source": tilt_src, "tilt_need_fe_half_span_deg": sag,
                   "tilt_need_side_deg": side, "tilt_need_combined_deg": comb, "pre_tilt_deg": (deg(flex[i]) - deg(ext[i])) / 2,
                   "tilt_ok": None if tilt is None else tilt >= comb, "rating_ok": rating_ok, "rating": rating, "friction": fric}
            rec["fails"] = [k for k, v in (("fit", rec["fits"]), ("height", rec["height_ok"]), ("bore", rec["bore_ok"]), ("tilt", rec["tilt_ok"]),
                                           ("rating", rec["rating_ok"])) if v is not True]
            rec["passes"] = not rec["fails"]
            rows.append(rec)
        out[name] = {"kind": c["kind"], "src": c["src"], "mu_pair": c["mu"], "mu_range": mu, "levels": rows,
                     "levels_passing": [r["level"] for r in rows if r["passes"]],
                     "levels_passing_but_bore": [r["level"] for r in rows if r["fails"] == ["bore"]]}
    per_level = {lv["level"]: [nm for nm in out if out[nm]["levels"][i]["passes"]] for i, lv in enumerate(lvls)}
    every = [nm for nm in out if len(out[nm]["levels_passing"]) == len(lvls)]
    # rule (declared): most levels passing everything; ties: fewest failed checks summed over levels; then lower high-mu friction ratio
    ranked = sorted(out, key=lambda nm: (-len(out[nm]["levels_passing"]), sum(len(r["fails"]) for r in out[nm]["levels"]),
                                         max(r["friction"]["high"]["over_ring_moment_full"]["forward"] for r in out[nm]["levels"]), nm))
    return {"candidates": out, "passing_per_level": per_level, "passing_every_level": every, "chosen": ranked[0],
            "chosen_rule": "most levels passing every check; ties: fewest failed checks over the levels, then the lower high-mu friction ratio",
            "chosen_flag": "passes every level" if ranked[0] in every else "least-bad: no catalogue pivot passes every check at every level",
            "n_standing": n_st, "n_peak": n_pk}


# ---------------------------------------------------------------------------------------------------------------- lever taper family

def taper_layouts(mat, steps):
    """Uniform to the matched (most tapered) layout: b_i(lam) = (1 - lam) b_u + lam b_i, front = rho b. b_u = the largest lever inside
    every level's window (the matched layout's windows, which include the front-boss limits at its rho); if the windows share no value,
    b_u is the value with the least largest violation (the middle of the gap) and every layout reports its violation."""
    wins = mat["windows"]
    lo_max = max(w[0] for w in wins)
    hi_min = min(w[1] for w in wins)
    if lo_max <= hi_min:
        bu, viol0 = hi_min, 0.0
    else:
        bu, viol0 = (lo_max + hi_min) / 2, (lo_max - hi_min) / 2
    out = []
    for lam in steps:
        b = [(1 - lam) * bu + lam * bm for bm in mat["back"]]
        f = [mat["rho"] * x for x in b]
        viol = max(max(w[0] - x, x - w[1], 0.0) for x, w in zip(b, wins))
        out.append({"name": f"taper {lam:g}", "lam": lam, "rho": mat["rho"], "back": b, "front": f,
                    "boss": [fi - (mat["front"][i] - mat["boss"][i]) for i, fi in enumerate(f)], "windows": wins, "pulley_rho": mat["rho"],
                    "window_violation_mm": viol, "uniform_lever_mm": bu, "uniform_violation_mm": viol0, "fits_windows": viol <= 1e-9})
    return out


# ---------------------------------------------------------------------------------------------------------------- areas and gates

def print_areas(fam, lvls, fdat):
    """Load-spreading areas on the print per level (mm2), by option, and which fit the body section. D: the disc's end ring (= the disc's
    holed area); B: washers of 24 and 30 mm and the largest that fits (the inscribed circle), each less the sheaf hole; K: round 1's
    24 mm flange (solid). The gate uses the largest option that fits at each level."""
    bs = sl.body_sections()
    hole = R2["sheaf_hole_mm"]
    pg = R2["print_gate"]
    out = {}
    if fam == "D":
        out["end ring (disc area)"] = {"area": [q["area_mm2"] for q in fdat["discs"]["discs"]], "fits": [True] * len(lvls)}
    elif fam == "B":
        for d in pg["areas_b_washer_mm"]:
            out[f"washer {d:g} mm"] = {"area": [math.pi / 4 * (d * d - hole * hole)] * len(lvls),
                                       "fits": [d <= bs[lv["level"]]["inscribed_mm"] for lv in lvls]}
        out["washer, largest that fits"] = {"area": [math.pi / 4 * (bs[lv["level"]]["inscribed_mm"] ** 2 - hole * hole) for lv in lvls],
                                            "diameter_mm": [bs[lv["level"]]["inscribed_mm"] for lv in lvls], "fits": [True] * len(lvls)}
    else:
        d = pg["k_flange_mm"]
        out[f"flange {d:g} mm"] = {"area": [math.pi / 4 * d * d] * len(lvls), "fits": [d <= bs[lv["level"]]["inscribed_mm"] for lv in lvls]}
    out["_body_section_area"] = [bs[lv["level"]]["area_mm2"] for lv in lvls]
    best = []
    for i in range(len(lvls)):
        best.append(max(v["area"][i] for k, v in out.items() if not k.startswith("_") and v["fits"][i]))
    out["_gate_area"] = best
    return out


def print_gate(n_st, n_pk, areas):
    allow = sl.petg_allowable_mpa()
    short = sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]
    st = [n_st / a for a in areas]
    pk = [n_pk / a for a in areas]
    return {"standing_stress_max_mpa": max(st), "peak_stress_max_mpa": max(pk), "long_term_allowable_mpa": allow,
            "short_term_allowable_mpa": short, "long_term_ok": max(st) <= allow, "short_term_ok": max(pk) <= short,
            "standing_stress_mpa": st, "peak_stress_mpa": pk}


# ---------------------------------------------------------------------------------------------------------------- held stiffness

def held_stiffness(an, pre):
    """Small-signal stiffness the gait controller feels with both shafts held, around upright standing (reference: M = standing moment,
    x = 0). Rotation: block rotation = sum of the level angles under +/-1 N m added as (a) a pure couple between block and pelvis (the same
    moment at every level) and (b) the walking p95 profile scaled to 1 N m at the lumbosacral joint; N m/deg = 1 / rotation. Axial: a
    force on the block along the column, F = k D, with the levels free to tilt (static condensation of the solver's exact Hessian at the
    reference: k = 1 / (e_D' H^-1 e_D) over the free coordinates), with every tendon taut there; and the joints alone (dN/dD)."""
    m = an.models(pre)
    out = {}
    for axis in ("fe", "lat"):
        col = m[axis]
        m0 = col.m_st if axis == "fe" else np.zeros(an.n)
        base = col.solve(m0, 0.0)
        shape = walk_profile(an.rev, an.walk_nod_mode, axis, "p95", an.lvls)
        shape = shape / abs(shape[-1])
        rec = {"taut_at_reference": bool(np.all(base["T"] > 0))}
        for lab, prof in (("couple", np.ones(an.n)), ("walking_profile", shape)):
            for sgn, nm in ((1, "positive"), (-1, "negative")):
                r = col.solve(m0 + sgn * 1000.0 * prof, 0.0, base["z"])
                rec[f"{lab}_{nm}"] = 1.0 / abs(deg(r["sum"] - base["sum"]))
        out[axis] = rec
        if axis == "fe":
            g, H, T, N = col.grad_hess(base["z"], m0, 0.0)
            th = base["z"][:-1]
            free = np.append(~((th <= col.lo + 1e-12) | (th >= col.hi - 1e-12) | col.locked_mask), True)
            Hf = H[np.ix_(free, free)]
            e = np.zeros(int(free.sum()))
            e[-1] = 1.0
            out["axial_all_taut_n_per_mm"] = float(1.0 / (e @ np.linalg.solve(Hf, e)))
            out["axial_joints_alone_n_per_mm"] = float(col.axial.dN_dD(base["D"]))
            out["axial_tendons_n_per_mm"] = float(np.sum(col.k * (T > 0)))
    return {"held_stiffness_nm_per_deg": {"fe_couple": {"forward": out["fe"]["couple_positive"], "back": out["fe"]["couple_negative"]},
                                          "fe_walking_profile": {"forward": out["fe"]["walking_profile_positive"], "back": out["fe"]["walking_profile_negative"]},
                                          "side_couple": max(out["lat"]["couple_positive"], out["lat"]["couple_negative"]),
                                          "side_couple_each_way": [out["lat"]["couple_positive"], out["lat"]["couple_negative"]],
                                          "side_walking_profile": [out["lat"]["walking_profile_positive"], out["lat"]["walking_profile_negative"]],
                                          "taut_at_reference": {"fe": out["fe"]["taut_at_reference"], "lat": out["lat"]["taut_at_reference"]}},
            "held_axial_stiffness_n_per_mm": out["axial_all_taut_n_per_mm"], "axial_stiffness_joints_alone_n_per_mm": out["axial_joints_alone_n_per_mm"],
            "axial_stiffness_tendons_sum_n_per_mm": out["axial_tendons_n_per_mm"]}


# ---------------------------------------------------------------------------------------------------------------- one evaluated point

def eval_point(an, pre, cab=None):
    """Everything the sweep and the design points report at one preload: nods, shape, tensions, factors, squeezes."""
    m = an.models(pre)
    fe = m["fe"]
    ld, un = an.nod(fe, an.gov)
    ldm, unm = an.nod(fe, an.gov, 0.5 * an.flex.sum())
    walk = []
    for sgn in (1, -1):
        r = fe.solve(sgn * walk_profile(an.rev, an.walk_nod_mode, "fe", "p95", an.lvls), 0.0, un["z"])
        walk.append(deg(r["sum"] - un["sum"]))
    rows, unl, side_rows, side_unl, wk = an.shape(pre)
    wkb = [w for w in wk if w["bound"] == "p95"]
    allrows = rows + side_rows + wkb
    peak = {}
    for r in allrows:
        for nm, t in zip(r["names"], r["T"]):
            peak[nm] = max(peak.get(nm, 0.0), t)
    cab = cab or an.fdat.get("cables") or R2["cables"]
    cc = cable_check(peak, R2["gates"]["combined_axis_factor"], cab=cab)
    full_f = fe.x_for_total(np.zeros(an.n), float(an.flex.sum()) - 1e-7)
    sl_ = summarise_shape(rows)
    # walking p95 at the upright shaft position: levels driven onto a stop and the largest single-level swing from the unloaded column
    on_stop, swing = 0, 0.0
    base = {"fe": un["th"], "lat": np.zeros(an.n)}
    for w in wkb:
        th = np.radians(w["angles_deg"])
        lo, hi = (-an.ext, an.flex) if w["axis"] == "fe" else (-an.lb, an.lb)
        on_stop = max(on_stop, int(np.sum((th <= lo + 1e-7) | (th >= hi - 1e-7))))
        swing = max(swing, float(np.max(np.abs(th - base[w["axis"]]))))
    return {"preload": pre, "standing_squeeze_n": squeeze_of(pre), "peak_squeeze_n": max(r["N"] for r in allrows),
            "lowest_squeeze_n": min(r["N"] for r in allrows),
            "nod_gov_upright_deg": deg(ld["sum"] - un["sum"]), "nod_gov_mid_deg": deg(ldm["sum"] - unm["sum"]),
            "nod_gov_largest_deg": max(abs(deg(ld["sum"] - un["sum"])), abs(deg(ldm["sum"] - unm["sum"]))),
            "nod_walk_p95_deg": max(abs(w) for w in walk), "nod_walk_p95_signed_deg": walk,
            "worst_level_error_deg": sl_["worst_deviation_deg"], "worst_level_error_case": sl_["case"], "worst_level_error_at": sl_["at"],
            "largest_jump_deg": sl_["largest_jump_deg"], "largest_jump_share": sl_["largest_jump_share"], "jump_case": sl_["jump_case"],
            "walk_p95_levels_on_stops_max": on_stop, "walk_p95_largest_level_swing_deg": deg(swing),
            "unloaded_shape": summarise_shape(unl), "side_loaded": summarise_shape(side_rows), "side_unloaded": summarise_shape(side_unl),
            "unloaded_full_bend_tension_n": dict(zip(fe.names, full_f["T"].tolist())),
            "peak_tension_n": peak, "cable_factor_combined": {g: cc[g]["factor_on_break"] for g in cc}, "cables_pass": all(cc[g]["passes"] for g in cc),
            "cable_factor_min_combined": min(v["factor_on_break"] for v in cc.values() if v["factor_on_break"] is not None),
            "max_residual": max(r["residual"] for r in rows + unl + side_rows + side_unl + wkb + [ld, un, ldm, unm]),
            "_rows": (rows, unl, side_rows, side_unl, wk)}


def do_point(item):
    """One sweep or design point: (tag, fam, layout, variant, quick, keyed estimates, what). Sizes G2 at p95 and evaluates the point."""
    tag, fam, lay, var, quick, n_est = item
    lvls = sl.levels(R2["first_moving_level"])
    var = dict(var)
    if fam == "D" and var.get("faces") == "keyed" and "sel" not in var:
        var["sel"] = choose_keyed(lvls, lay["back"], *n_est)
        if var["sel"] is None:
            return tag, {"feasible": False, "note": "no keyed disc set passes on this layout"}
    rho_p = lay["pulley_rho"]
    fd = family(fam, lvls, lay, var)
    if fam == "K":
        pb, pf = paths([sl.rad(lv["flex_deg"]) for lv in lvls], fd["back"], fd["front"], np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"]))
        rho_p = -pf / pb
    an = Analysis(lvls, fd, rho_p, quick)
    pre = size_g2(an, bound_sets()["p95"], quick)
    if pre is None:
        return tag, {"feasible": True, "g2_sized": False}
    ev = eval_point(an, pre)
    ok, low_t, low_n = g2_check(an, pre, bound_sets()["p95"], early=False)
    areas = print_areas(fam, lvls, fd)
    pg = print_gate(ev["standing_squeeze_n"], ev["peak_squeeze_n"], areas["_gate_area"])
    rows = ev.pop("_rows")
    res = {"feasible": True, "g2_sized": True, **ev, "g2_lowest_tension_n": low_t, "print": {k: v for k, v in pg.items() if not isinstance(v, list)},
           "fits_windows": lay.get("fits_windows", True), "window_violation_mm": lay.get("window_violation_mm", 0.0)}
    if var.get("full"):
        res["detail"] = design_detail(fam, lvls, lay, fd, an, pre, rows, areas, var)
    return tag, res


def design_detail(fam, lvls, lay, fd, an, pre, rows, areas, var):
    """Extra outputs at a family's design point: shape rows, drive, held stiffness, sizing per reversal bound, data for retention.py and
    the family checks (keyed discs, catalogue pivots)."""
    rws, unl, side_rows, side_unl, wk = rows
    out = {"layout": {k: lay[k] for k in ("name", "back", "front", "rho", "pulley_rho") if k in lay}, "levers": {"back": fd["back"], "front": fd["front"], "side": fd["side"]},
           "drive": drive(an, pre, rws), "rows": rws, "side_rows": side_rows}
    out.update(held_stiffness(an, pre))
    sizing = {}
    for b, keys in bound_sets().items():
        p = size_g2(an, keys, an.quick)
        sizing[b] = None if p is None else {"preload": p, "standing_squeeze_n": squeeze_of(p)}
    out["sizing_by_bound"] = sizing
    fe = an.models(pre)["fe"]
    n_st = squeeze_of(pre)
    if fam == "K":
        a = np.asarray(fd["hertz"])
        joint_sq = (a * n_st ** (2 / 3)).tolist()
        joint_c = (a * (2 / 3) * n_st ** (-1 / 3)).tolist()
    elif fam == "D":
        joint_c = [1 / q["k_axial"] for q in fd["discs"]["discs"]]
        joint_sq = [n_st * c for c in joint_c]
    else:
        joint_c = [0.0] * an.n
        joint_sq = [0.0] * an.n
    cab = {g: v for g, v in (fd.get("cables") or R2["cables"]).items() if not g.startswith("_")}
    pc = fd.get("print_compliance", fd["axial_c1"])
    out["retention_inputs"] = {"levels": [lv["level"] for lv in lvls], "pitch_mm": [pitch(lvls, i) for i in range(an.n)],
                               "disc_space_mm": [lv["t_mean"] for lv in lvls], "joint_compliance_mm_per_kn": [1000 * c for c in joint_c],
                               "print_compliance_mm_per_kn": [1000 * c for c in pc], "joint_squash_standing_mm": joint_sq,
                               "column_axial_stiffness_n_per_mm": float(fe.axial.dN_dD(0.0)),
                               "group_stiffness_n_per_mm": {"back": float(fe.k[0]), "front": float(fe.k[1]), "side": float(fe.k[2])},
                               "group_cables": cab, "preload": pre, "standing_squeeze_n": n_st,
                               "areas_mm2": {k: v for k, v in areas.items() if not k.startswith("_")}, "body_section_area_mm2": areas["_body_section_area"],
                               "gate_area_mm2": areas["_gate_area"]}
    if fam == "D" and fd["discs"].get("faces") == "keyed":
        out["disc_checks"] = keyed_checks(an, pre, rws, side_rows, wk)
        out["torsion_nm_per_rad"] = [r["torsion_nm_per_rad"] for r in out["disc_checks"]]
        out["discs_rule"] = fd["discs"]["rule"]
        out["discs_share_error"] = fd["discs"]["share_error"]
    if fam == "B":
        peak = max(r["N"] for r in rws + side_rows + [w for w in wk if w["bound"] == "p95"])
        out["pivot_catalogue"] = pivot_catalogue(lvls, n_st, peak, fd["ring"])
        out["ring"] = {k: (list(map(float, v)) if hasattr(v, "__len__") else v) for k, v in fd["ring"].items()}
    return out


# ---------------------------------------------------------------------------------------------------------------- selection and gates

def select_design(points):
    """Sweep selection rule, declared before running ([design], the dispatch's rule plus the window fit):
      1. candidates: G2 sized on the grid (p95, every mode), every cable factor >= 4 with the 1.12 combined-axis factor (G5 cables), the
         peak print stress within the short-term strength / 1.5 (G5 short-term), levers inside every window (G4: a layout that violates
         a window cannot be built);
      2. if any candidate also meets the long-term print allowable at standing, only those; otherwise that check is dropped from the
         selection and reported as a failed gate;
      3. among them the least max(|nod gov| / 3.0, nod walk p95 / 1.0) (nod gov = the larger of upright and mid-range); ties: the smaller
         |worst loaded level error|, then the tag;
      4. if no point passes 1, the same score over every G2-sized point, flagged least-bad."""
    g = R2["gates"]

    def score(p):
        return max(p["nod_gov_largest_deg"] / g["nod_governing_max_deg"], p["nod_walk_p95_deg"] / g["nod_walk_max_deg"])
    sized = {t: p for t, p in points.items() if p.get("g2_sized")}
    base = {t: p for t, p in sized.items() if p["cables_pass"] and p["print"]["short_term_ok"] and p["fits_windows"]}
    lt = {t: p for t, p in base.items() if p["print"]["long_term_ok"]}
    if lt:
        use, note = lt, "G2, G5 (cables, short-term and long-term print) and fit"
    elif base:
        use, note = base, "G2, G5 cables and short-term print, fit; no point meets the long-term print allowable (dropped, gate failed)"
    else:
        use, note = sized, "least-bad: no point passes G2 + G5 cables + short-term print + fit"
    if not use:
        return None
    tag = min(use, key=lambda t: (round(score(use[t]), 9), round(abs(use[t]["worst_level_error_deg"]), 9), t))
    both = sorted(t for t, p in use.items() if score(p) <= 1.0)
    return {"chosen": tag, "score": score(use[tag]), "candidate_set": note, "candidates": sorted(use),
            "points_meeting_both_nod_bars": both, "any_point_meets_both_nod_bars": bool([t for t, p in sized.items() if score(p) <= 1.0])}


def gates_for(name, dp, extra):
    """G2 and G5 at one family design point, each with the numbers behind it."""
    gmin = R2["gates"]["cable_factor_min"]
    g2 = {"pass": bool(dp.get("g2_sized")), "bound": "p95, every walking mode, both axes and signs"}
    if not dp.get("g2_sized"):
        return {"G2": g2, "G5": {"pass": False, "note": "no G2 preload on the grid"}}
    g2.update({"preload": dp["preload"], "standing_squeeze_n": dp["standing_squeeze_n"], "lowest_tension_in_walking_n": dp["g2_lowest_tension_n"]})
    pr = dp["print"]
    comp = {"cables": {"pass": dp["cables_pass"], "min_factor_x1_12": dp["cable_factor_min_combined"], "required": gmin},
            "print_long_term_petg": {"pass": pr["long_term_ok"], "standing_stress_max_mpa": pr["standing_stress_max_mpa"], "allowable_mpa": pr["long_term_allowable_mpa"]},
            "print_short_term_petg": {"pass": pr["short_term_ok"], "peak_stress_max_mpa": pr["peak_stress_max_mpa"], "allowable_mpa": pr["short_term_allowable_mpa"]}}
    comp.update(extra)
    return {"G2": g2, "G5": {"pass": all(v["pass"] for v in comp.values()), "components": comp}}


def do_any(item):
    kind = item[0]
    if kind == "variant":
        return kind, do_variant(item[1])
    return kind, do_point(item[1])


def run(quick=False):
    first = R2["first_moving_level"]
    lvls = sl.levels(first)
    mat, r1, vs = variants(lvls)
    out = {"schema": "dg-006-column/2", "levels_file": sl.LEVELS.relative_to(sl.PKG.parents[2]).as_posix(), "first_moving_level": first,
           "levels": [lv["level"] for lv in lvls], "quick": quick,
           "constants": {"column_length_mm": column_length(lvls), "tendon_length_mm": column_length(lvls) + R2["drive_run_mm"],
                         "group_stiffness_n_per_mm": {g: group_stiffness(R2["cables"][g], column_length(lvls) + R2["drive_run_mm"]) for g in ("back", "front", "side")},
                         "breaking_load_n": {g: group_mbl(R2["cables"][g]) for g in ("back", "front", "side")},
                         "standing_moment_nm": standing(lvls), "governing_moment_nm": next(p for lab, _, p in fe_cases(lvls) if lab.startswith("governing")),
                         "side_governing_moment_nm": max(lat_cases(lvls), key=lambda c: c[2][-1])[2],
                         "petg_long_term_allowable_mpa": {"23c": sl.petg_allowable_mpa(), "45c": sl.petg_allowable_mpa("creep_45c"),
                                                          "23c_table12": sl.petg_allowable_mpa("creep_23c_table12")},
                         "petg_short_term_gate_mpa": sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]},
           "layouts": {"ratio-matched": mat, "round 1 (unmatched)": r1}, "variants": {}}
    # D_keyed: the disc set on the matched layout (fixed point between discs and squeeze)
    sel, hist = keyed_select(lvls, mat, quick)
    out["D_keyed_selection"] = {**hist, "options_passing_per_level": sel["options_passing_per_level"] if sel else None,
                                "estimates_n": sel["estimates_n"] if sel else None, "strict": sel["strict"] if sel else None,
                                "failing_levels": sel["failing_levels"] if sel else None, "walk_tilt_estimate_deg": sel["walk_tilt_estimate_deg"] if sel else None,
                                "best_option_per_level_without_share_match": sel["best_option_per_level_without_share_match"] if sel else None}
    n_est = (sel["estimates_n"]["standing"], sel["estimates_n"]["peak"], [tuple(map(math.radians, x)) for x in sel["walk_tilt_estimate_deg"]])
    keyed_name = "D_keyed matched, keyed faces, largest area"
    vs = vs + [(keyed_name, "D", mat, {"faces": "keyed", "sel": sel})]
    # the sweep: taper x joint stiffness, D_keyed and B
    steps = SWP["taper_steps"] if not quick else [0.0, 1.0]
    lays = taper_layouts(mat, steps)
    out["taper_layouts"] = lays
    scales = SWP["stiffness_scale"] if not quick else [1.0]
    tfull = SWP["b_t_full_n"] if not quick else [SWP["b_t_full_n"][0]]
    pts = []
    for lay in lays:
        for s in scales:
            pts.append((f"D_keyed|{lay['name']}|x{s:g}", "D", lay, {"faces": "keyed", "kj_scale": s}, quick, n_est))
        for t in tfull:
            pts.append((f"B|{lay['name']}|T_full {t:g}", "B", lay, {"t_full": t}, quick, None))
    k34 = {g: {**R2["cables"][g], "count": 3} for g in ("back", "front", "side")}
    fixed = [("design|D_unbonded", "D", mat, {"faces": "free-slip", "rule": "least-squash", "full": True}, quick, None),
             ("design|K", "K", r1, {"full": True}, quick, None),
             ("design|K_3x4", "K", r1, {"full": True, "cables": k34}, quick, None)]
    items = [("variant", (name, fam, lay, var, quick)) for name, fam, lay, var in vs] + [("point", p) for p in pts + fixed]
    done = pool_map(do_any, items)
    sweep, designs = {}, {}
    for kind, (name, v) in done:
        if kind == "variant":
            out["variants"][name] = v
        elif name.startswith("design|"):
            designs[name[7:]] = v
        else:
            sweep[name] = v
    out["sweep"] = {"points": sweep, "rule": select_design.__doc__.strip()}
    chosen = {}
    for fam in ("D_keyed", "B"):
        sel_ = select_design({t: p for t, p in sweep.items() if t.startswith(fam + "|")})
        out["sweep"][f"selection_{fam}"] = sel_
        chosen[fam] = sel_["chosen"] if sel_ else None
    items = []
    for fam, tag in chosen.items():
        if tag is None:
            continue
        _, lname, sc = tag.split("|")
        lay = next(x for x in lays if x["name"] == lname)
        if fam == "D_keyed":
            items.append(("point", ("design|D_keyed", "D", lay, {"faces": "keyed", "kj_scale": float(sc[1:]), "full": True}, quick, n_est)))
        else:
            items.append(("point", ("design|B", "B", lay, {"t_full": float(sc.split()[1]), "full": True}, quick, None)))
    for kind, (name, v) in pool_map(do_any, items):
        designs[name[7:]] = v
    # D_unbonded failure search at its own G2-sized squeezes
    du = designs["D_unbonded"]
    out["D_unbonded"] = unbonded_search(lvls, du["standing_squeeze_n"], du["lowest_squeeze_n"], du["peak_squeeze_n"])
    for nm, dp in designs.items():
        if dp.get("detail"):
            dp["design_from_sweep"] = chosen.get(nm)
    out["design_points"] = designs
    # gates
    gates = {}
    for nm, dp in sorted(designs.items()):
        extra = {}
        det = dp.get("detail", {})
        if nm == "D_keyed" and det.get("disc_checks"):
            dc = det["disc_checks"]
            extra["disc_strain"] = {"pass": all(r["static_ok"] and r["governing_ok"] and r["walking_ok"] for r in dc),
                                    "worst_static_over_limit": max(r["static_strain"] / r["static_limit"] for r in dc),
                                    "worst_governing_over_limit": max(r["governing_strain"] / r["limit_016hz"] for r in dc),
                                    "worst_walking_over_limit": max(r["walking_strain"] / r["limit_032hz"] for r in dc),
                                    "largest_tensile_edge_strain": max(r["tensile_edge_strain"] for r in dc)}
        if nm == "D_unbonded":
            lv_ = out["D_unbonded"]["levels"]
            extra["disc_strain"] = {"pass": out["D_unbonded"]["every_level_passes"], "worst_miss": max(r["best"]["miss"] for r in lv_),
                                    "at": max(lv_, key=lambda r: r["best"]["miss"])["level"]}
        if nm == "B" and det.get("pivot_catalogue"):
            pc = det["pivot_catalogue"]
            ch = pc["candidates"][pc["chosen"]]
            extra["pivot_rating"] = {"pass": all(r["rating_ok"] for r in ch["levels"]), "pivot": pc["chosen"],
                                     "rating": ch["levels"][0]["rating"]}
        gates[nm] = gates_for(nm, dp, extra)
        if nm == "B" and det.get("pivot_catalogue"):
            pc = det["pivot_catalogue"]
            gates[nm]["G4_pivot_fit"] = {"pass": bool(pc["passing_every_level"]), "passing_every_level": pc["passing_every_level"],
                                         "passing_per_level": pc["passing_per_level"], "least_bad": pc["chosen"]}
        if nm == "D_keyed" and dp.get("design_from_sweep", "").endswith(("x2", "x4")):
            gates[nm]["note"] = ("design point uses a tilt-stiffness scale above x1: no disc in the option space was chosen for it; the disc strains "
                                 "are those of the x1 disc set under the solved angles")
        if nm.startswith("K"):
            gates[nm]["G5"]["not_checked"] = "crown contact stress not recomputed in this pass (round 1's figures stand)"
    out["gates"] = gates
    return out


def pool_map(fn, items):
    workers = max(1, min(len(items), os.cpu_count() or 1))
    if workers > 1:
        with multiprocessing.get_context("spawn").Pool(workers) as pool:
            return pool.map(fn, items, chunksize=1)          # map keeps the input order: the output does not depend on the workers
    return [fn(it) for it in items]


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
        if "keyed_checks" in v:
            L += keyed_table(v["keyed_checks"], f"Keyed discs at this variant's design preload ({v['discs']['rule']}; share error {fmt(100 * v['discs']['share_error'], 0)} %)")
        elif "disc_checks" in v:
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
            L.append("### Pivot friction against the ring (B; FIRST-PASS PLACEHOLDER mu 0.08, ball radius 9 mm: superseded by the catalogue section)")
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
    L += tables_second_pass(o)
    return "\n".join(L) + "\n"


def tag_order(tag):
    """Sweep tags 'family|taper lam|scale' in numeric order."""
    fam, lay, sc = tag.split("|")
    return (fam, float(lay.split()[1]), float(sc.replace("x", "").replace("T_full", "")))


def keyed_table(dc, title):
    L = [f"### {title}", ""]
    L += table(["Level", "Hardness", "Scale", "Pocket", "t mm", "Area mm2", "k axial N/mm", "k fe N m/deg", "k side N m/deg", "Torsion N m/rad",
                "Static strain", "limit", "Gov strain (0.16 Hz)", "limit", "Walk strain (0.32 Hz)", "limit", "Tensile edge", "flag",
                "Print MPa standing", "peak"],
               [[r["level"], r["hardness"], fmt(r["footprint_scale"], 1), fmt(r["pocket_each_side_mm"], 0), fmt(r["t_mm"]), fmt(r["area_mm2"], 0),
                 fmt(r["k_axial_n_per_mm"], 0), fmt(r["k_fe_nm_per_deg"], 2), fmt(r["k_lb_nm_per_deg"], 2), fmt(r["torsion_nm_per_rad"], 1),
                 fmt(r["static_strain"], 3), fmt(r["static_limit"], 2), fmt(r["governing_strain"], 3), fmt(r["limit_016hz"], 2),
                 fmt(r["walking_strain"], 3), fmt(r["limit_032hz"], 2), fmt(r["tensile_edge_strain"], 3), "FLAG" if r["tensile_flag"] else "-",
                 fmt(r["stress_standing_mpa"], 1), fmt(r["stress_peak_mpa"], 1)] for r in dc])
    L.append("")
    return L


def tables_second_pass(o):
    L = ["# Second pass", ""]
    c = o["constants"]
    pa = c["petg_long_term_allowable_mpa"]
    L.append(f"Sourced constants (r2.sourced, all fetch-summary): 4 mm 7x19 316 breaking load {fmt(c['breaking_load_n']['side'] / 1000, 2)} kN per cable "
             f"(S3i; Hobson 9.10, galvanized 10.25); PETG long-term allowable (total strain 1 % at 10^4 h, Romeijn 2022 creep law) {fmt(pa['23c'], 2)} MPa at 23 C "
             f"({fmt(pa['23c_table12'], 2)} with the paper's Table 12 row), {fmt(pa['45c'], 2)} MPa at 45 C; short-term gate across the layers "
             f"{fmt(c['petg_short_term_gate_mpa'], 1)} MPa (20.0 / 1.5).")
    L.append("")
    # D_unbonded
    du = o.get("D_unbonded")
    if du:
        L.append(f"## D_unbonded: whole option space at the G2-sized squeezes (standing {fmt(du['n_standing'], 0)} N, lowest {fmt(du['n_lowest'], 0)} N, "
                 f"peak {fmt(du['n_peak'], 0)} N)")
        L.append("")
        L.append("Best option per level (least max of closure, static and edge ratios; <= 1 passes all three; share match not imposed). "
                 f"Every level passes: {fmt(du['every_level_passes'])}.")
        L.append("")
        rows = []
        for r in du["levels"]:
            b = r["best"]
            rows.append([r["level"], b["faces"], b["hardness"], fmt(b["footprint_scale"], 1), fmt(b["t_mm"]), fmt(b["area_mm2"], 0), fmt(b["closure_ratio"], 2),
                         fmt(b["static_strain"], 3), fmt(b["static_limit"], 2), fmt(b["edge_strain"], 3), fmt(b["dynamic_limit"], 2), fmt(b["miss"], 2),
                         fmt(b["t_needed_closed_and_static_mm"], 1), fmt(r["t_available_mm"], 1), fmt(r["free-slip"]["miss"], 2), fmt(r["bonded-formula"]["miss"], 2)])
        L += table(["Level", "Faces", "Hardness", "Scale", "t mm", "Area mm2", "Closure ratio", "Static strain", "limit", "Edge strain", "limit", "Miss",
                    "t needed mm", "t available mm", "Miss free-slip", "Miss bonded-formula"], rows)
        L.append("")
    ks = o.get("D_keyed_selection")
    if ks:
        L.append(f"## D_keyed: disc selection on the matched layout (converged {fmt(ks['converged'])}; options passing the pre-solve checks per level "
                 f"{ks['options_passing_per_level']})")
        L.append("")
        L += table(["Round", "Standing squeeze", "Peak squeeze", "Set (hardness, scale, pocket)"],
                   [[str(h["round"]), fmt(h["standing_squeeze_n"], 0), fmt(h["peak_squeeze_n"], 0), "; ".join(f"{x[0]} {x[1]:g} {x[2]:g}" for x in h["set"])]
                    for h in ks["history"]])
        L.append("")
        if ks.get("best_option_per_level_without_share_match"):
            L.append("Best keyed option per level with no share match (largest of static, governing and walking strain over its limit; walking tilt "
                     "estimates from the last round):")
            L.append("")
            L += table(["Level", "Hardness", "Scale", "Pocket", "Largest ratio", "Static", "Governing (0.16 Hz)", "Walking (0.32 Hz)", "Walk tilt fe / side deg"],
                       [[r["level"], r["hardness"], fmt(r["footprint_scale"], 1), fmt(r["pocket_each_side_mm"], 0), fmt(r["ratio"], 2), fmt(r["static"], 2),
                         fmt(r["governing"], 2), fmt(r["walking"], 2), f"{fmt(w[0], 2)} / {fmt(w[1], 2)}"]
                        for r, w in zip(ks["best_option_per_level_without_share_match"], ks["walk_tilt_estimate_deg"])])
            L.append("")
    # taper layouts
    L.append("## Lever taper family (sweep)")
    L.append("")
    lays = o.get("taper_layouts", [])
    if lays:
        L.append(f"Uniform lever {fmt(lays[0]['uniform_lever_mm'])} mm; the windows share no value: largest violation {fmt(lays[0]['uniform_violation_mm'], 2)} mm "
                 "at the uniform end." if lays[0]["uniform_violation_mm"] > 0 else f"Uniform lever {fmt(lays[0]['uniform_lever_mm'])} mm fits every window.")
        L.append("")
        L += table(["Layout"] + o["levels"] + ["Window violation mm"],
                   [[x["name"]] + [fmt(b) for b in x["back"]] + [fmt(x["window_violation_mm"], 2)] for x in lays])
        L.append("")
    sw = o.get("sweep", {})
    pts = sw.get("points", {})
    if pts:
        L.append("### Sweep points (each at its own G2 sizing, p95 every mode)")
        L.append("")
        rows = []
        for tag in sorted(pts, key=tag_order):
            p = pts[tag]
            if not p.get("g2_sized"):
                rows.append([tag] + ["no G2 preload"] + ["-"] * 16)
                continue
            pr = p["preload"]
            cf = p["cable_factor_combined"]
            rows.append([tag, f"{fmt(pr['back'], 0)} / {fmt(pr['front'], 0)} / {fmt(pr['side'], 0)}", fmt(p["standing_squeeze_n"], 0), fmt(p["peak_squeeze_n"], 0),
                         fmt(p["nod_gov_upright_deg"], 2), fmt(p["nod_gov_mid_deg"], 2), fmt(p["nod_walk_p95_deg"], 2), fmt(p["worst_level_error_deg"], 2),
                         f"{p['worst_level_error_case']} {p['worst_level_error_at']}", fmt(p["largest_jump_deg"], 2), f"{fmt(p['unloaded_full_bend_tension_n']['back'], 0)} / {fmt(p['unloaded_full_bend_tension_n']['front'], 0)}",
                         " / ".join(fmt(p["peak_tension_n"].get(g), 0) for g in ("back", "front", "left")),
                         " / ".join(fmt(cf.get(g), 1) for g in ("back", "front", "left")), fmt(p["print"]["standing_stress_max_mpa"], 1),
                         fmt(p["print"]["peak_stress_max_mpa"], 1), fmt(p["window_violation_mm"], 1), str(p["walk_p95_levels_on_stops_max"]),
                         fmt(p["walk_p95_largest_level_swing_deg"], 2)])
        L += table(["Point", "Preload b / f / s", "Standing squeeze", "Peak squeeze", "Nod gov upright", "Nod gov mid", "Nod walk p95", "Worst level error",
                    "Case", "Largest jump", "Unloaded full-bend T back / front", "Peak T b / f / s", "Factor x1.12 b / f / s", "Print standing MPa", "Print peak MPa",
                    "Window violation mm", "Walk p95: levels on a stop", "Walk p95: largest level swing"], rows)
        L.append("")
        L.append("D_keyed x2 and x4 scale the chosen discs' tilt stiffness only (axial and torsion unchanged); no disc in the option space was "
                 "chosen to realise them. B's T_full sets the ring stiffness by k = T_full x lever / range; the ring's own strain is not checked.")
        L.append("")
        for fam in ("D_keyed", "B"):
            s_ = sw.get(f"selection_{fam}")
            if s_:
                L.append(f"Selection {fam}: **{s_['chosen']}** (score max(|nod gov|/3, nod walk/1) = {fmt(s_['score'], 2)}); candidate set: {s_['candidate_set']}. "
                         f"Points meeting both nod bars among the candidates: {', '.join(s_['points_meeting_both_nod_bars']) or 'none'}; "
                         f"any G2-sized point meeting both: {fmt(s_['any_point_meets_both_nod_bars'])}.")
                L.append("")
    # design points
    dps = o.get("design_points", {})
    if dps:
        L.append("## Family design points")
        L.append("")
        rows = []
        for nm in sorted(dps):
            p = dps[nm]
            if not p.get("g2_sized"):
                rows.append([nm, "no G2 preload"] + ["-"] * 14)
                continue
            d = p.get("detail", {})
            hs = d.get("held_stiffness_nm_per_deg", {})
            pr = p["preload"]
            rows.append([nm, d.get("layout", {}).get("name", "-"), f"{fmt(pr['back'], 0)} / {fmt(pr['front'], 0)} / {fmt(pr['side'], 0)}",
                         fmt(p["standing_squeeze_n"], 0), fmt(p["peak_squeeze_n"], 0), fmt(p["nod_gov_upright_deg"], 2), fmt(p["nod_gov_mid_deg"], 2),
                         fmt(p["nod_walk_p95_deg"], 2), fmt(p["worst_level_error_deg"], 2), fmt(p["largest_jump_deg"], 2),
                         " / ".join(fmt(p["cable_factor_combined"].get(g), 1) for g in ("back", "front", "left")),
                         f"{fmt(hs.get('fe_couple', {}).get('forward'), 1)} / {fmt(hs.get('side_couple'), 1)}",
                         f"{fmt(d.get('held_axial_stiffness_n_per_mm'), 0)} / {fmt(d.get('axial_stiffness_joints_alone_n_per_mm'), 0)}",
                         " / ".join(fmt((d.get("sizing_by_bound", {}).get(b) or {}).get("standing_squeeze_n"), 0) for b in ("p95", "max", "hold_pitch")),
                         fmt(p["print"]["standing_stress_max_mpa"], 1), fmt(p["print"]["peak_stress_max_mpa"], 1)])
        L += table(["Family", "Layout", "Preload b / f / s", "Standing squeeze", "Peak squeeze", "Nod gov upright", "Nod gov mid", "Nod walk p95",
                    "Worst level error", "Largest jump", "Factor x1.12 b / f / s", "Held N m/deg fe / side (couple)", "Axial N/mm all taut / joints",
                    "Standing squeeze sized p95 / max / hold_pitch", "Print standing MPa", "Print peak MPa"], rows)
        L.append("")
        kd = dps.get("D_keyed", {}).get("detail", {})
        if kd.get("disc_checks"):
            L += keyed_table(kd["disc_checks"], f"D_keyed design point discs ({kd['discs_rule']}; share error {fmt(100 * kd['discs_share_error'], 0)} %)")
        bd = dps.get("B", {}).get("detail", {})
        if bd.get("pivot_catalogue"):
            pc = bd["pivot_catalogue"]
            L.append(f"### B: catalogue pivots at the B design point (standing {fmt(pc['n_standing'], 0)} N, peak {fmt(pc['n_peak'], 0)} N, ring T_full "
                     f"{fmt(bd['ring']['t_full_n'], 0)} N)")
            L.append("")
            L.append(f"Passing every check at every level: {', '.join(pc['passing_every_level']) or 'none'}. Chosen for the record: {pc['chosen']} ({pc['chosen_flag']}).")
            L.append("")
            rows = []
            for nm, cnd in pc["candidates"].items():
                lv_ = cnd["levels"]
                fails = {}
                for r in lv_:
                    for f in r["fails"]:
                        fails[f] = fails.get(f, 0) + 1
                fr_lo = [r["friction"]["low"]["over_ring_moment_full"]["forward"] for r in lv_]
                fr_hi = [r["friction"]["high"]["over_ring_moment_full"]["forward"] for r in lv_]
                sb_lo = [r["friction"]["low"]["stick_band_deg"]["forward"] for r in lv_]
                sb_hi = [r["friction"]["high"]["stick_band_deg"]["forward"] for r in lv_]
                rows.append([nm, cnd["kind"], f"{cnd['mu_range'][0]:g} to {cnd['mu_range'][1]:g}", ", ".join(cnd["levels_passing"]) or "none",
                             "; ".join(f"{k} {v}" for k, v in sorted(fails.items())) or "-", fmt(lv_[0]["bore_mm"], 0),
                             f"{fmt(lv_[0]['tilt_deg'], 1)} ({lv_[0]['tilt_source']})", fmt(lv_[0]["needs_mm"], 0),
                             f"{fmt(min(fr_lo), 2)} to {fmt(max(fr_hi), 2)}", f"{fmt(min(sb_lo), 1)} to {fmt(max(sb_hi), 1)}",
                             fmt(lv_[0]["rating"].get("margin"), 1) if lv_[0]["rating"].get("margin") is not None else "wrong type"])
            L += table(["Pivot", "Kind", "mu (sourced)", "Levels passing all", "Failed checks (levels)", "Bore mm", "Tilt deg", "Needs dia mm",
                        "Friction / ring moment, fwd, low mu to high mu", "Stick band fwd deg", "Rating margin at peak"], rows)
            L.append("")
            L += table(["Level", "Inscribed mm", "Tilt need fe half-span / side / combined deg", "Pre-tilt deg", "Height available mm"],
                       [[r["level"], fmt(r["inscribed_mm"]), f"{fmt(r['tilt_need_fe_half_span_deg'], 2)} / {fmt(r['tilt_need_side_deg'], 2)} / "
                         f"{fmt(r['tilt_need_combined_deg'], 2)}", fmt(r["pre_tilt_deg"], 2), fmt(r["height_available_mm"])]
                        for r in pc["candidates"][pc["chosen"]]["levels"]])
            L.append("")
    g = o.get("gates")
    if g:
        L.append("## Gates at the family design points")
        L.append("")
        rows = []
        for nm in sorted(g):
            x = g[nm]
            g5 = x["G5"]
            comp = g5.get("components", {})
            rows.append([nm, fmt(x["G2"]["pass"]), fmt(x["G2"].get("lowest_tension_in_walking_n"), 0), fmt(g5["pass"]),
                         fmt(comp.get("cables", {}).get("min_factor_x1_12"), 2),
                         f"{fmt(comp.get('print_long_term_petg', {}).get('standing_stress_max_mpa'), 1)} vs {fmt(comp.get('print_long_term_petg', {}).get('allowable_mpa'), 2)}",
                         f"{fmt(comp.get('print_short_term_petg', {}).get('peak_stress_max_mpa'), 1)} vs {fmt(comp.get('print_short_term_petg', {}).get('allowable_mpa'), 1)}",
                         "; ".join(f"{k}: {fmt(v['pass'])}" for k, v in comp.items() if k not in ("cables", "print_long_term_petg", "print_short_term_petg")) or "-",
                         g5.get("not_checked", "-")])
        L += table(["Family", "G2", "Lowest walking tension N", "G5", "Least cable factor x1.12", "Print standing MPa vs allowable", "Print peak MPa vs yield/1.5",
                    "Other G5 parts", "Not checked"], rows)
        L.append("")
    return L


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
                [v.get("design", {}).get("max_residual", 0) for v in raw["variants"].values()] +
                [p.get("max_residual", 0) for p in raw["sweep"]["points"].values()] +
                [p.get("max_residual", 0) for p in raw["design_points"].values()], default=0)
    raw["largest_equilibrium_residual_relative"] = float(f"{worst:.1e}")
    out = rnd(raw)
    out["largest_equilibrium_residual_relative"] = raw["largest_equilibrium_residual_relative"]
    d = Path(a.out) if a.out else sl.DATA
    d.mkdir(parents=True, exist_ok=True)
    for name, text in (("column.json", dumps(out) + "\n"), ("column_tables.md", tables(out))):
        tmp = d / (name + ".tmp")                          # other scripts read these files: write a temp file and rename
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, d / name)
    print(f"column.json and column_tables.md written to {d} ({len(out['variants'])} variants, largest equilibrium residual {worst:.1e})")


if __name__ == "__main__":
    main()
