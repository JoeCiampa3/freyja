"""dg-007 spring-effect column model: round 2's lead column L2 (`leadcheck.json` carried.B_custom_core) with its ring replaced by posterior
spring units (spinous and transverse), a sliding leaf strip, or both. Imported by springs.py (the study) and usable on its own:

    import springlib as S
    res = S.evaluate(spring_set)            # spring_set as documented in evaluate()

Round 2's code is imported, not copied (column.Column, column.Analysis, leadcheck.family_any / core_fd / pivot_level, spinelib). Units inside
code: N, mm, N mm, rad unless a name ends _nm, _deg, _kn, _mpa.

MODEL (every assumption here; the numbers that come with tags are in CONST below)
 S1 Column. Round 2's one-axis statics (column.py docstring 1-9) unchanged: tendon groups preloaded against each other, the drive shaft
    held, levels in series with stops at the V1 target ranges, energy minimised by projected Newton. The only change is the joint law:
    round 2's linear ring k_j th is replaced by   m_i(th) = k_j,i th + sum_u lev_u F_u(lev_u th)   (k_j = 0 for springs alone, the leaf's
    EI / L for a leaf, the ring's value for the reference). SpringColumn subclasses column.Column and overrides energy, gradient, Hessian,
    reference state and solve; nothing else.
 S2 Spring unit u at a level: a spring between two posterior elements, lever lev_u (signed, mm) about the pivot in the axis solved.
    Stretch d = lev_u th (positive = the two processes move apart). Force F (positive = tension, pulling the processes together):
        d > 0:  F =  F0 + k_pos min(d, dk_pos) + k2_pos max(d - dk_pos, 0)
        d < 0:  F = -(F0 + k_neg min(|d|, dk_neg) + k2_neg max(|d| - dk_neg, 0))
    F0 = preload of a two-way captured cartridge (one compression spring held preloaded in a cage, so either relative motion compresses
    it further): below the breakaway moment P = sum_u F0 |lev_u| the level does not move (a dead band in sharing, not lost motion: the
    level is stiff there, not free). The step at d = 0 is solved exactly as an active set: a level with P > 0 is solved on one side of
    zero at a time (a bound at 0); a level held at 0 switches side when the moment applied to it exceeds the breakaway the other way.
    k_neg differs from k_pos only in a dual-rate cartridge (two springs, one per direction) [design option]. A one-way unit (two_way
    False) acts only for d > 0. Knee dk and second rate k2: progressive spring (A3); dk = inf when absent.
    Travel: a unit that reaches its travel (solid or cage stop) stops the level there: the level's stop becomes the smaller of the V1
    range and travel / |lev| (each direction).
 S3 Placement (levels.json, level-local [ap, n, ml]): spinous unit at the spinous gap midpoint, fe lever = |gap_mid ap|; its ml offset
    (under 6 mm) is ignored in side bend [design]. Transverse units, one each side, at the mean of the upper and lower vertebra's
    transverse process points on that side (L5/S1: the L5 points only, S1 has none in levels.json): side lever = mean |ml|, fe lever =
    mean |ap|. The transverse processes sit 25 to 35 mm BEHIND the pivot, so the side units also resist forward and back bend (both
    stretch in flexion, both shorten in extension): fe stiffness 2 k_t a_t^2. P1 left this out. pivot_shift_mm (per level, default 0)
    moves the pivot forward: every posterior lever grows by it. The tendon levers are not moved by it (the join with part C re-lays them).
 S4 Squeeze on the pivot. Per level N_pivot,i = N (sum of tendon tensions, common to every level) + sum_u F_u,i (a unit in tension
    behind the pivot presses the pivot; in compression it unloads it). A level held at zero by preload carries its reaction moment m_r
    with unit forces F_u = (m_r / P) F0 sign(lev_u) (a consistent split, [design]). Lift-off = N_pivot <= 0 anywhere (gate). The upper
    body's weight (about 290 N) is left out of N as in round 2 (column.py 4): conservative for lift-off. The units' axial stiffness in
    parallel with the pivot is not fed back into the tendon stretch (the pivot path is 24870 N/mm held; a 1000 N/mm unit changes the
    column's axial compliance by under 1 %, so tendon tensions move by under 1 %): reported, not modelled.
 S5 Pivot pressure: round 2's J5 geometry (leadcheck.pivot_level, r_p 12): standing N_pivot / upright projected area, peak N_pivot /
    full-tilt projected area, per level; POM limits as round 2 (10 MPa long-term [design, unsourced], 100 / 1.5 short-term).
 S6 Shape metrics (magnitudes). error_i = th_i - share_i sum(th) (deg); redistribution = sum of positive errors = half the sum of |error|;
    m2 kink = largest |error_i - error_i+1|; chest shift = displacement of the T9/10 disc centre (the block's bottom; the block rotates by
    the same total in both shapes, so every block point moves by the same vector) between the solved shape and the same total spread by
    share, by forward kinematics: each level rotates everything above it about its own disc centre, taken from levels.json
    column.chord_path disc_centre_mm projected on the sagittal plane (x anterior, y up) for fe, on the coronal plane (z, y) for side;
    rotations applied from the top level down, each about its standing centre. Reported: magnitude (gated) and the anterior / right
    component. The linear estimate sum_k dth_k h_k (h_k = height of T9/10 above level k along the chord) is reported beside it.
 S7 Shares: package/data/rom.json (rom.shares.moving_column) when present and complete, else round 2's range shares (targets.json through
    spinelib.levels: flex_deg, ext_deg, lb_deg). Stops are the V1 target ranges (rom.v1_target when present, else round 2's). The loader
    records which was used.
"""
from __future__ import annotations

import copy
import json
import math
import sys
from pathlib import Path

import numpy as np
from scipy.optimize import brentq

HERE = Path(__file__).resolve()
PKG = HERE.parents[1]
GOAL = PKG.parent
sys.path.insert(0, str(HERE.parent))
import r2path  # noqa: E402  (round 2's pinned package, vendored under package/r2)
R2PKG = r2path.R2_PKG

import spinelib as sl  # noqa: E402
import column as C  # noqa: E402
import leadcheck as LC  # noqa: E402

RAD = math.pi / 180.0
REPO = HERE.parents[4]

CONST = {
    "r_p_mm": {"value": 12.0, "tag": "round 2 leadcheck.json carried.B_custom_core.pivot.r_p_mm"},
    "reference_redistribution_deg": {"value": 5.4, "tag": "ticket Objective hole 1 and Promising (memo 121 thread)"},
    "reference_chest_shift_mm": {"value": 16.0, "tag": "ticket Objective hole 1 and Promising (memo 121 thread)"},
    "share_gate_fraction": {"value": 0.25, "tag": "ticket Promising: within plus or minus 25 % of the in-vivo share [design]"},
    "unloaded_pose_fractions": {"value": [0.25, 0.5, 0.75], "tag": "[design] mid-range poses where the column must bend like a curve; full range is every level on its stop by construction"},
    "nod_governing_max_deg": {"value": 3.0, "tag": "ticket Promising [design]"},
    "nod_walk_max_deg": {"value": 1.0, "tag": "ticket Promising [design]"},
    "cable_factor_min": {"value": 4.0, "tag": "ticket G5 [design]"},
    "combined_axis_factor": {"value": 1.12, "tag": "record 0049 corner cases, round 2 targets r2.gates"},
    "travel_margin": {"value": 0.10, "tag": "[design] spring travel = 1.1 x the level's range travel, so the V1 stop, not the spring, ends the range"},
    "g2_steps_per_half": {"value": 40, "tag": "round 2 r2.leadcheck.sweep.steps_per_half"},
    "g2_jump_factor": {"value": 5.0, "tag": "round 2 r2.leadcheck.sweep.jump_factor"},
    "g2_jump_floor_deg": {"value": 0.05, "tag": "round 2 r2.leadcheck.sweep.jump_floor_deg"},
    "gait_speed": {"value": "1.4", "tag": "record 0050: the only sizing walk"},
    "leaf_width_mm": {"value": 20.0, "tag": "[design] P1's strip width (p1_explore.py), chosen before any result"},
    "leaf_span": {"value": "level pitch", "tag": "[design] the strip slides in slope-holding guides, one per vertebra; each span bends under pure moment EI th / L with L the level pitch"},
    "steel": {"e_mpa": 206000.0, "static_strain": 0.0060, "fatigue_strain_amplitude": 0.0025,
              "tag": "unsourced (recalled): spring steel E 206 GPa; static allowable about 1200 MPa (0.60 %), fully reversed bending endurance at 10^7 cycles about 500 MPa (0.25 %) for hardened strip"},
    "gfrp": {"e_mpa": 40000.0, "static_strain": 0.0150, "fatigue_strain_amplitude": 0.0050,
             "tag": "unsourced (recalled): unidirectional glass laminate in the fibre direction about 40 GPa; static about 1.5 %, 10^7-cycle strain amplitude about 0.5 %"},
}

_CACHE: dict = {}


def cval(k):
    return CONST[k]["value"]


# ================================================================================================================ round 2 lead column

def lead():
    """Round 2's lead column L2: (fd, layout, rho, preload). fd is round 2's family B with the ring at T_full 1200 and the metal core,
    built by leadcheck.family_any('B_custom_core@12'); the preload is read from leadcheck.json (carried.B_custom_core.preload)."""
    if "lead" not in _CACHE:
        lc = sl.load_json(sl.DATA / "leadcheck.json")["carried"]["B_custom_core"]
        rp = lc["pivot"]["r_p_mm"]
        fd, lay, rho, _ = LC.family_any(f"B_custom_core@{rp:g}")
        _CACHE["lead"] = (fd, lay, rho, dict(lc["preload"]), lc)
    return _CACHE["lead"]


def base_levels():
    return [dict(x) for x in LC.lvls_()]


# ================================================================================================================ shares and ranges (step 2)

AXES = {"flex": "flex_deg", "ext": "ext_deg", "lb": "lb_deg"}
ROM_V1 = {"flex": "flex_deg", "ext": "ext_deg", "lb": "lb_each_way_deg"}


def load_shares(rom_path=None, basis="rom"):
    """Share targets and V1 ranges. rom.json when present and complete, else round 2's range shares (basis="round2" forces round 2's,
    as the reference reproduction needs: memo 121's 5.4 deg was measured against them). Returns
    {"source", "reason", "levels", "shares": {flex, ext, lb, ar?}, "ranges_deg": {flex, ext, lb}}."""
    lv = base_levels()
    names = [x["level"] for x in lv]
    rng = {a: [x[k] for x in lv] for a, k in AXES.items()}
    fallback = {"source": "round 2 targets.json via spinelib.levels (range shares)", "levels": names,
                "shares": {a: [v / sum(rng[a]) for v in rng[a]] for a in AXES}, "ranges_deg": rng, "ranges_source": "round 2 targets.json"}
    p = Path(rom_path) if rom_path else PKG / "data" / "rom.json"
    if basis == "round2":
        fallback["reason"] = "round 2 basis requested"
        return fallback
    if not p.exists():
        fallback["reason"] = "rom.json absent"
        return fallback
    try:
        rom = json.loads(p.read_text(encoding="utf-8"))
        mc = rom["shares"]["moving_column"]
        sh = {}
        for a in ("flex", "ext", "lb"):
            v = [float(mc[a][n]) for n in names]
            s = sum(v)
            if not (0.9 <= s <= 1.1):
                raise ValueError(f"shares {a} sum to {s:.3f}")
            sh[a] = [x / s for x in v]
        if "ar" in mc and all(n in mc["ar"] for n in names):
            sh["ar"] = [float(mc["ar"][n]) for n in names]
        out = {"source": "package/data/rom.json shares.moving_column", "levels": names, "shares": sh, "reason": "rom.json present"}
        v1 = rom.get("v1_target") or {}
        try:
            out["ranges_deg"] = {a: [float(v1[ROM_V1[a]][n]["value"]) for n in names] for a in AXES}
            out["ranges_source"] = "package/data/rom.json v1_target"
        except (KeyError, TypeError, ValueError):
            out["ranges_deg"] = rng
            out["ranges_source"] = "round 2 targets.json (rom.json v1_target incomplete)"
        return out
    except (KeyError, TypeError, ValueError, json.JSONDecodeError) as e:
        fallback["reason"] = f"rom.json present but unusable: {e}"
        return fallback


def levels_with_ranges(sh):
    """Round 2 level dicts with the V1 ranges of the share loader (stops)."""
    lv = base_levels()
    for i, x in enumerate(lv):
        for a, k in AXES.items():
            x[k] = sh["ranges_deg"][a][i]
    return lv


# ================================================================================================================ posterior geometry (S3)

def posterior_geometry(pivot_shift_mm=None):
    """Per level: spinous fe lever, transverse ap and ml levers, spinous gap and transverse points used; pivot_shift_mm (list or dict per
    level, mm forward) adds to every posterior lever."""
    raw = {x["level"]: x for x in sl.load_json(sl.LEVELS)["levels"]}
    out = []
    for i, name in enumerate([x["level"] for x in LC.lvls_()]):
        loc = raw[name]["local"]
        sh = 0.0
        if isinstance(pivot_shift_mm, dict):
            sh = float(pivot_shift_mm.get(name, 0.0))
        elif pivot_shift_mm is not None:
            sh = float(pivot_shift_mm[i])
        sp = loc["spinous"]["gap_mid_local"]
        pts = []
        for k in ("upper", "lower"):
            t = loc["transverse"].get(k)
            if t:
                pts += [t["left"], t["right"]]
        a_t = sum(abs(p["ap_mm"]) for p in pts) / len(pts)
        m_t = sum(abs(p["ml_mm"]) for p in pts) / len(pts)
        out.append({"level": name, "pivot_shift_mm": sh, "spinous_lever_mm": abs(sp[0]) + sh, "spinous_ml_mm": sp[2],
                    "spinous_gap_mm": loc["spinous"]["signed_gap_mm"], "transverse_ap_mm": a_t + sh, "transverse_ml_mm": m_t,
                    "transverse_points": len(pts)})
    return out


def pivot_areas():
    """Upright and full-tilt projected contact areas (mm2) per level of round 2's pivot (leadcheck.pivot_level, r_p 12)."""
    if "areas" not in _CACHE:
        bs = sl.body_sections()
        rows = []
        for lv in LC.lvls_():
            r = LC.pivot_level(lv, cval("r_p_mm"), 1.0, 1.0, bs[lv["level"]], {}, {})
            rows.append((r["projected_area_mm2"], r["projected_area_full_tilt_mm2"]))
        _CACHE["areas"] = rows
    return _CACHE["areas"]


def pom_limits():
    pom = LC.POM
    return pom["long_term_mpa"], pom["compressive_short_mpa"] / LC.R2["print_gate"]["short_term_factor"]


# ================================================================================================================ spring units (S2)

UFIELDS = ("lev", "k_pos", "k_neg", "F0", "dk_pos", "k2_pos", "dk_neg", "k2_neg", "two_way", "tr_pos", "tr_neg")


class Units:
    """Per-level spring units for one axis: arrays (n, U)."""

    def __init__(self, n, rows):
        U = max([len(r) for r in rows] + [0])
        self.n, self.U = n, U
        z = np.zeros((n, U))
        self.lev = z.copy()
        self.k_pos = z.copy()
        self.k_neg = z.copy()
        self.F0 = z.copy()
        self.dk_pos = np.full((n, U), np.inf)
        self.dk_neg = np.full((n, U), np.inf)
        self.k2_pos = z.copy()
        self.k2_neg = z.copy()
        self.two_way = np.ones((n, U), bool)
        self.tr_pos = np.full((n, U), np.inf)
        self.tr_neg = np.full((n, U), np.inf)
        self.tag = [[None] * U for _ in range(n)]
        for i, r in enumerate(rows):
            for j, u in enumerate(r):
                self.lev[i, j] = u["lev"]
                self.k_pos[i, j] = u["k_pos"]
                self.k_neg[i, j] = u.get("k_neg", u["k_pos"])
                self.F0[i, j] = u.get("F0", 0.0)
                if u.get("dk_pos") is not None:
                    self.dk_pos[i, j] = u["dk_pos"]
                    self.k2_pos[i, j] = u["k2_pos"]
                if u.get("dk_neg") is not None:
                    self.dk_neg[i, j] = u["dk_neg"]
                    self.k2_neg[i, j] = u["k2_neg"]
                self.k2_pos[i, j] = self.k2_pos[i, j] if np.isfinite(self.dk_pos[i, j]) else self.k_pos[i, j]
                self.k2_neg[i, j] = self.k2_neg[i, j] if np.isfinite(self.dk_neg[i, j]) else self.k_neg[i, j]
                self.two_way[i, j] = u.get("two_way", True)
                self.tr_pos[i, j] = u.get("tr_pos", np.inf) if u.get("tr_pos") is not None else np.inf
                self.tr_neg[i, j] = u.get("tr_neg", np.inf) if u.get("tr_neg") is not None else np.inf
                self.tag[i][j] = u.get("tag")

    def force(self, d, dsign):
        """Force (tension +), tangent dF/dd and energy for stretches d (n, U); dsign = sign used where d == 0 (n, U)."""
        a = np.abs(d)
        sgn = np.where(d > 0, 1.0, np.where(d < 0, -1.0, dsign))
        pos = sgn > 0
        k1 = np.where(pos, self.k_pos, self.k_neg)
        k2 = np.where(pos, self.k2_pos, self.k2_neg)
        dk = np.where(pos, self.dk_pos, self.dk_neg)
        lo = np.minimum(a, dk)
        hi = np.maximum(a - dk, 0.0)
        hi = np.where(np.isfinite(hi), hi, 0.0)
        mag = self.F0 + k1 * lo + k2 * hi
        tan = np.where(a < dk, k1, k2)
        en = self.F0 * a + 0.5 * k1 * lo * lo + k1 * np.where(np.isfinite(dk), dk, 0.0) * hi + 0.5 * k2 * hi * hi
        act = self.two_way | pos
        F = np.where(act, sgn * mag, 0.0)
        return F, np.where(act, tan, 0.0), np.where(act, en, 0.0)

    def breakaway(self):
        """(P_plus, P_minus): moment needed to move each level off zero, positive and negative (N mm)."""
        al = np.abs(self.lev)
        sp = np.sign(self.lev)
        acts_p = self.two_way | (sp > 0)
        acts_m = self.two_way | (sp < 0)
        return np.sum(self.F0 * al * acts_p, axis=1), np.sum(self.F0 * al * acts_m, axis=1)

    def travel_limits(self):
        """Per level (hi, lo) angle limits (rad) from unit travel."""
        with np.errstate(divide="ignore", invalid="ignore"):
            al = np.abs(self.lev)
            up = np.where(self.lev > 0, self.tr_pos / al, np.where(self.lev < 0, self.tr_neg / al, np.inf))
            dn = np.where(self.lev > 0, self.tr_neg / al, np.where(self.lev < 0, self.tr_pos / al, np.inf))
            up = np.where(self.two_way | (self.lev > 0), up, np.inf)
        hi = np.min(np.where(np.isnan(up), np.inf, up), axis=1) if self.U else np.full(self.n, np.inf)
        lo = -np.min(np.where(np.isnan(dn), np.inf, dn), axis=1) if self.U else np.full(self.n, -np.inf)
        return hi, lo


def empty_units(n):
    return Units(n, [[] for _ in range(n)])


# ================================================================================================================ the column (S1)

class SpringColumn(C.Column):
    """column.Column with the joint law m(th) = kj th + sum_u lev_u F_u(lev_u th) and the preload breakaway solved as an active set."""

    @classmethod
    def wrap(cls, base, units):
        obj = cls.__new__(cls)
        obj.__dict__.update(base.__dict__)
        obj.u = units
        obj.P_plus, obj.P_minus = units.breakaway()
        obj.has_pre = (obj.P_plus + obj.P_minus) > 0
        thi, tlo = units.travel_limits()
        obj.range_hi, obj.range_lo = base.hi.copy(), base.lo.copy()
        obj.hi = np.minimum(base.hi, thi)
        obj.lo = np.maximum(base.lo, tlo)
        obj.travel_limited = {"hi": (thi < base.hi - 1e-12).tolist(), "lo": (tlo > base.lo + 1e-12).tolist()}
        obj.real_lo, obj.real_hi = obj.lo.copy(), obj.hi.copy()
        obj.side = np.ones(obj.n)
        # fast path: linear two-way units with no preload and no knee are folded into the direction-dependent kj (exactly the same law)
        u = units
        obj.fast = bool(u.U == 0 or (np.all(u.F0 == 0) and np.all(u.two_way) and np.all(~np.isfinite(u.dk_pos)) and np.all(~np.isfinite(u.dk_neg))))
        if obj.fast and u.U:
            l2 = u.lev ** 2
            obj.kj_pos = np.asarray(base.kj_pos, float) + np.sum(l2 * np.where(u.lev > 0, u.k_pos, u.k_neg), axis=1)
            obj.kj_neg = np.asarray(base.kj_neg, float) + np.sum(l2 * np.where(u.lev > 0, u.k_neg, u.k_pos), axis=1)
        obj.th0 = obj.reference()
        obj.q0 = obj._q(obj.th0)
        return obj

    # ---- the joint law per level
    def law(self, th, side=None):
        if self.fast:
            kj = self._kj(th)
            return kj * th, kj, 0.5 * kj * th * th, None
        side = self.side if side is None else side
        d = self.u.lev * th[:, None]
        ds = np.sign(self.u.lev) * side[:, None]
        F, tan, en = self.u.force(d, ds)
        m = np.sum(self.u.lev * F, axis=1) + self._kj(th) * th
        k = np.sum(self.u.lev ** 2 * tan, axis=1) + self._kj(th)
        e = np.sum(en, axis=1) + 0.5 * self._kj(th) * th * th
        return m, k, e, F

    def reference(self):
        """Standing state, every tension at its preload, D = 0: levels decouple; per level a 1-D monotone solve with the breakaway."""
        net = self.m_st - self.T0 @ self.lev
        # a net standing moment that is float noise (the side axis: equal side preloads on mirrored levers cancel to ~1e-13 N mm) is
        # zero: otherwise its sign alone would put a level with no stiffness on one stop or the other (found by the page check, join pass)
        net_scale = np.abs(self.m_st) + np.abs(self.T0) @ np.abs(self.lev) + 1.0
        net = np.where(np.abs(net) <= 1e-9 * net_scale, 0.0, net)
        th = np.zeros(self.n)
        side = np.ones(self.n)
        N = float(self.T0.sum())
        for i in range(self.n):
            if -self.P_minus[i] <= net[i] <= self.P_plus[i]:
                side[i] = 1.0 if net[i] >= 0 else -1.0
                continue
            s = 1.0 if net[i] > 0 else -1.0
            side[i] = s

            def f(t, i=i, s=s):
                v = np.zeros(self.n)
                v[i] = t
                sd = np.ones(self.n) * s
                m, _, _, _ = self.law(v, sd)
                c = self.c_pos[i] if t >= 0 else self.c_neg[i]
                return m[i] + N * c * t - net[i]
            end = self.hi[i] if s > 0 else self.lo[i]
            if f(end) * s <= 0:
                th[i] = end
            else:
                th[i] = brentq(f, 0.0, end, xtol=1e-14, rtol=1e-12) if s > 0 else brentq(f, end, 0.0, xtol=1e-14, rtol=1e-12)
        self.side = side
        return np.clip(th, self.lo, self.hi)

    # ---- energy, gradient, Hessian (column.Column's, with the law in place of kj th)
    def energy(self, z, M, x):
        th, D = z[:-1], z[-1]
        s = self.stretch(th, D, x)
        sp = np.maximum(s, 0.0)
        _, _, e, _ = self.law(th)
        return float(np.sum(e - M * th) + self.axial.U(D) + np.sum(0.5 * self.k * sp * sp))

    def grad_hess(self, z, M, x):
        th, D = z[:-1], z[-1]
        s = self.stretch(th, D, x)
        taut = s > 0
        T = self.k * np.maximum(s, 0.0)
        c = self._c(th)
        v = self.lev + c * th
        m, kk, _, _ = self.law(th)
        g = np.empty(self.n + 1)
        g[:-1] = m - M + T @ v
        N = self.axial.N_of_D(D)
        g[-1] = N - T.sum()
        H = np.zeros((self.n + 1, self.n + 1))
        kt = self.k * taut
        H[:-1, :-1] = np.diag(kk + T.sum() * c) + (v.T * kt) @ v
        H[:-1, -1] = H[-1, :-1] = -(kt @ v)
        H[-1, -1] = self.axial.dN_dD(D) + kt.sum()
        return g, H, T, N

    def moment_scale(self, z, M, T):
        th = z[:-1]
        v = np.abs(self.lev) + np.abs(self._c(th) * th)
        m, _, _, _ = self.law(th)
        s = np.empty(self.n + 1)
        s[:-1] = np.abs(M) + T @ v + np.abs(m) + self.P_plus + self.P_minus + 1.0
        s[-1] = max(T.sum(), self.N_ref, 1.0)
        return s

    # ---- solve with the breakaway active set
    def solve(self, M, x=0.0, z0=None, tol=1e-10, maxit=200, lock=None):
        if not np.any(self.has_pre):
            self.lo, self.hi = self.real_lo, self.real_hi
            r = C.Column.solve(self, M, x, z0, tol, maxit, lock)
            return self._annotate(r, M, x)
        M = np.asarray(M, float)
        z = np.append(self.th0.copy(), 0.0) if z0 is None else np.array(z0, float)
        th = z[:-1]
        self.side = np.where(th > 0, 1.0, np.where(th < 0, -1.0, self.side))
        r = None
        for _ in range(60):
            lo = np.where(self.has_pre & (self.side > 0), np.maximum(self.real_lo, 0.0), self.real_lo)
            hi = np.where(self.has_pre & (self.side < 0), np.minimum(self.real_hi, 0.0), self.real_hi)
            self.lo, self.hi = lo, hi
            r = C.Column.solve(self, M, x, z, tol, maxit, lock)
            z = r["z"]
            th = z[:-1]
            g, _, _, _ = self.grad_hess(z, M, x)
            m0, _, _, _ = self.law(th)
            applied = -(g[:-1] - m0)                     # moment the loads and tendons put on the level
            at0 = self.has_pre & (np.abs(th) < 1e-15) & ~r["locked"]
            flip = np.zeros(self.n, bool)
            viol = np.zeros(self.n)
            neg = at0 & (self.side > 0) & (applied < -self.P_minus * (1 + 1e-12) - 1e-9)
            pos = at0 & (self.side < 0) & (applied > self.P_plus * (1 + 1e-12) + 1e-9)
            viol[neg] = -applied[neg] - self.P_minus[neg]
            viol[pos] = applied[pos] - self.P_plus[pos]
            flip = neg | pos
            if not flip.any():
                break
            j = int(np.argmax(viol))                     # one level at a time, the largest violation first
            self.side[j] = -self.side[j]
        self.lo, self.hi = self.real_lo, self.real_hi
        lk = self.lock_vector(lock)
        r = self.result(z, M, x, lk)
        return self._annotate(r, M, x)

    def result(self, z, M, x, lk=None):
        r = C.Column.result(self, z, M, x, lk)
        if not np.any(self.has_pre):
            r["held"] = np.zeros(self.n, bool)
            return r
        th = z[:-1]
        g, _, T, _ = self.grad_hess(z, M, x)
        m0, _, _, _ = self.law(th)
        applied = -(g[:-1] - m0)
        is_lk = np.zeros(self.n, bool) if lk is None else ~np.isnan(lk)
        on = ((th <= self.lo + 1e-12) | (th >= self.hi - 1e-12)) & ~is_lk
        held = self.has_pre & (np.abs(th) < 1e-15) & ~is_lk & ~on
        scale = self.moment_scale(z, M, T)
        over = np.maximum(np.maximum(applied - self.P_plus, -self.P_minus - applied), 0.0)
        res = np.where(held, over / scale[:-1], 0.0)
        # recompute the residual for the non-held free levels from round 2's rule
        free = ~held & ~on & ~is_lk
        res = np.where(free, np.abs(g[:-1]) / scale[:-1], res)
        bad_stop = on & (((th >= self.hi - 1e-12) & (-g[:-1] < -1e-6 * scale[:-1])) | ((th <= self.lo + 1e-12) & (-g[:-1] > 1e-6 * scale[:-1])))
        res = np.where(bad_stop, np.abs(g[:-1]) / scale[:-1], res)
        r["residual"] = float(max(res.max(), abs(g[-1]) / scale[-1]))
        r["held"] = held
        r["held_moment"] = np.where(held, applied, 0.0)
        r["stop"] = np.where(held, 0.0, r["stop"])
        return r

    def unit_forces(self, th):
        d = self.u.lev * th[:, None]
        F, _, _ = self.u.force(d, np.sign(self.u.lev) * self.side[:, None])
        return F

    def _annotate(self, r, M, x):
        th = r["th"]
        F = self.unit_forces(th)
        if np.any(r.get("held", np.zeros(self.n, bool))):
            P = self.P_plus + self.P_minus
            for i in np.where(r["held"])[0]:
                frac = r["held_moment"][i] / (0.5 * P[i]) if P[i] > 0 else 0.0
                F[i] = frac * self.u.F0[i] * np.sign(self.u.lev[i])
        r["unit_force"] = F
        r["spring_axial"] = F.sum(axis=1) if self.u.U else np.zeros(self.n)
        r["N_pivot"] = r["N"] + r["spring_axial"]
        return r


# ================================================================================================================ analysis wrapper

class SpringAnalysis(C.Analysis):
    """column.Analysis whose models are SpringColumns: kj from fdat (ring, leaf or zero) plus the units per axis."""

    def __init__(self, lvls, fdat, rho_p, units):
        super().__init__(lvls, fdat, rho_p)
        self.units = units

    def models(self, pre):
        key = (round(pre["back"], 6), round(pre["front"], 6), round(pre["side"], 6), None if self.locked is None else tuple(self.locked))
        if key not in self._models:
            self._models[key] = {ax: SpringColumn.wrap(C.build(self.lvls, self.fdat, ax, pre, self.rho_p, locked=self.locked), self.units[ax])
                                 for ax in ("fe", "lat")}
        return self._models[key]


def sealed_copy(an):
    a2 = SpringAnalysis(an.lvls, an.fdat, an.rho_p, an.units)
    a2.locked = LC.sealed_mask(an.lvls)
    return a2


# ================================================================================================================ building a column from a spring set

def fd_with(levers_back=None, kj=None, lvls=None):
    """Round 2 lead's family data, optionally with a new back-lever profile (front = rho x back, the matched ratio kept) and joint
    stiffness kj = {fe: (pos, neg), lat: (pos, neg)} arrays (N mm/rad); kj None = zero (springs alone)."""
    fd, lay, rho, _, _ = lead()
    lv = lvls or base_levels()
    if levers_back is not None:
        b = [float(x) for x in levers_back]
        lay2 = dict(lay)
        lay2.update({"name": "custom", "back": b, "front": [rho * x for x in b]})
        fd0 = C.family("B", lv, lay2, {"t_full": 1200.0})
        fd = LC.core_fd(fd0, "B", LC.CORE["tubes_mm"][0], cval("r_p_mm"))
    fd = copy.deepcopy(fd)
    n = len(lv)
    z = np.zeros(n)
    for ax in ("fe", "lat"):
        kp, kn = (z, z) if kj is None else kj[ax]
        fd[ax] = dict(fd[ax])
        fd[ax]["kj_pos"] = np.asarray(kp, float)
        fd[ax]["kj_neg"] = np.asarray(kn, float)
    return fd, rho


def ring_kj():
    fd, _, _, _, _ = lead()
    r = fd["ring"]
    return {"fe": (np.asarray(r["k_forward"]), np.asarray(r["k_back"])), "lat": (np.asarray(r["k_side"]), np.asarray(r["k_side"]))}


def units_from_set(spring_set, n):
    """Units per axis from a spring set (evaluate()'s format)."""
    rows = {"fe": [[] for _ in range(n)], "lat": [[] for _ in range(n)]}
    names = [x["level"] for x in LC.lvls_()]
    for i, name in enumerate(names):
        ent = (spring_set.get("levels") or {}).get(name) or {}
        sp = ent.get("spinous")
        if sp and (sp.get("k_n_mm", 0) > 0 or sp.get("preload_n", 0) > 0 or sp.get("k_neg_n_mm", 0) > 0):
            rows["fe"][i].append(_unit(sp, sp["r_mm"], "spinous"))
            if sp.get("ml_mm"):
                rows["lat"][i].append(_unit(sp, sp["ml_mm"], "spinous"))
        tr = ent.get("transverse")
        if tr and (tr.get("k_n_mm", 0) > 0 or tr.get("preload_n", 0) > 0):
            for s, nm in ((1.0, "left"), (-1.0, "right")):
                rows["fe"][i].append(_unit(tr, tr.get("ap_mm", 0.0), f"transverse {nm}"))
                rows["lat"][i].append(_unit(tr, s * tr["r_mm"], f"transverse {nm}"))
        for gu in ent.get("units") or []:                # generic units (spring_fit2): signed fe and side levers, + = stretches in
            if gu.get("fe_lever_mm"):                    # flexion / in bend to the right; k_n_mm = stretch rate, k_neg_n_mm = squeeze rate
                rows["fe"][i].append(_unit(gu, gu["fe_lever_mm"], gu.get("tag", "unit")))
            if gu.get("lat_lever_mm"):
                rows["lat"][i].append(_unit(gu, gu["lat_lever_mm"], gu.get("tag", "unit")))
    return {ax: Units(n, rows[ax]) for ax in rows}


def _unit(p, lev, tag):
    k = float(p.get("k_n_mm", 0.0))
    u = {"lev": float(lev), "k_pos": k, "k_neg": float(p.get("k_neg_n_mm", k)), "F0": float(p.get("preload_n", 0.0)),
         "two_way": bool(p.get("two_way", True)), "tr_pos": p.get("travel_pos_mm"), "tr_neg": p.get("travel_neg_mm"), "tag": tag}
    if p.get("knee_pos_mm") is not None:
        u.update({"dk_pos": float(p["knee_pos_mm"]), "k2_pos": float(p["k2_pos_n_mm"])})
    if p.get("knee_neg_mm") is not None:
        u.update({"dk_neg": float(p["knee_neg_mm"]), "k2_neg": float(p["k2_neg_n_mm"])})
    return u


def leaf_kj(leaf, n):
    """Leaf strip joint stiffness per level from leaf = {level: {k_fe_nmm_rad, k_lat_nmm_rad}} (N mm / rad)."""
    names = [x["level"] for x in LC.lvls_()]
    kf = np.array([float((leaf.get(nm) or {}).get("k_fe_nmm_rad", 0.0)) for nm in names])
    kl = np.array([float((leaf.get(nm) or {}).get("k_lat_nmm_rad", 0.0)) for nm in names])
    return kf, kl


def build_analysis(spring_set, sh=None):
    """(SpringAnalysis, preload) for a spring set. spring_set keys: levels, cable_preload_n, levers_back_mm, leaf, ring (bool)."""
    sh = sh or load_shares()
    lvls = levels_with_ranges(sh)
    n = len(lvls)
    kj = None
    if spring_set.get("ring"):
        kj = ring_kj()
    if spring_set.get("leaf"):
        kf, kl = leaf_kj(spring_set["leaf"], n)
        base = kj or {"fe": (np.zeros(n), np.zeros(n)), "lat": (np.zeros(n), np.zeros(n))}
        kj = {"fe": (base["fe"][0] + kf, base["fe"][1] + kf), "lat": (base["lat"][0] + kl, base["lat"][1] + kl)}
    fd, rho = fd_with(spring_set.get("levers_back_mm"), kj, lvls)
    units = units_from_set(spring_set, n)
    an = SpringAnalysis(lvls, fd, rho, units)
    _, _, _, pre0, _ = lead()
    pre = dict(spring_set.get("cable_preload_n") or pre0)
    return an, pre


# ================================================================================================================ sizing (A1)

def tendon_levers(spring_set=None):
    fd, _, rho, _, _ = lead()
    if spring_set and spring_set.get("levers_back_mm"):
        b = list(spring_set["levers_back_mm"])
        return b, [rho * x for x in b], list(fd["side"])
    return list(fd["back"]), list(fd["front"]), list(fd["side"])


def target_stiffness(t_full, sh, levers=None):
    """Round 2's rule (column.py 11, ring): every level reaches its share of the axis total at the same tendon tension t_full:
    K = t_full x tendon lever / (share x sum of V1 ranges). Returns N mm / rad arrays forward, back, side."""
    b, f, s = levers or tendon_levers()
    tot = {a: sum(sh["ranges_deg"][a]) * RAD for a in AXES}
    th = {a: np.array(sh["shares"][a]) * tot[a] for a in AXES}
    return t_full * np.array(b) / th["flex"], t_full * np.array(f) / th["ext"], t_full * np.array(s) / th["lb"]


def size_set(t_full, sh=None, mode="dual", preload_n=0.0, levers_back=None, pivot_shift_mm=None, knee=None, leaf=None, leaf_levels=None,
             cable_preload=None, n_leaves=1, side_ap_mm=None):
    """A1 continuous sizing. Per level: side units from the side target, k_t = K_side / (2 m_t^2); spinous unit carries what the side
    units leave of the fe target, k_sp = (K - 2 k_t a_t^2) / r_sp^2, clipped at 0 (dual: forward and back rates separately; single: one
    rate, set by the forward target). Travel [design] = (1 + margin) x the sum of the unit's stretch at full range in both axes (a
    combined bend), so the V1 stop, not the spring, ends each range. knee = (fraction of the range travel, rate multiplier) applies a
    progressive second rate to every unit. leaf = 'steel' or 'gfrp' with leaf_levels (names) carrying the fe target on a strip
    instead of the spinous unit (A2, n_leaves stacked): see leaf_design(); the strip's edgewise stiffness is taken off the side units'
    target (fixed point, 6 passes), clipped at 0."""
    sh = sh or load_shares()
    geo = posterior_geometry(pivot_shift_mm)
    if side_ap_mm is not None:                           # placement study: the side units moved to this ap lever (0 = the pivot's frontal plane)
        for g in geo:
            g["transverse_ap_mm"] = float(side_ap_mm)
    levers = None
    if levers_back is not None:
        _, _, rho, _, _ = lead()
        fd, _, _, _, _ = lead()
        levers = (list(levers_back), [rho * x for x in levers_back], list(fd["side"]))
    Kf, Kb, Ks = target_stiffness(t_full, sh, levers)
    rng = {a: np.array(sh["ranges_deg"][a]) * RAD for a in AXES}
    m = 1.0 + cval("travel_margin")
    out = {"levels": {}, "sizing": {"t_full_n": t_full, "mode": mode, "preload_n": preload_n, "knee": knee, "leaf": leaf,
                                     "leaf_levels": leaf_levels, "shares_source": sh["source"],
                                     "side_ap_mm": side_ap_mm}}
    if levers_back is not None:
        out["levers_back_mm"] = [float(x) for x in levers_back]
    if cable_preload is not None:
        out["cable_preload_n"] = dict(cable_preload)
    names = [g["level"] for g in geo]
    k_edge = {}
    if leaf is not None:
        for _ in range(6):
            kfe = {}
            for i, g in enumerate(geo):
                if leaf_levels is None or g["level"] in leaf_levels:
                    kt = max(Ks[i] - k_edge.get(g["level"], 0.0), 0.0) / (2 * g["transverse_ml_mm"] ** 2)
                    kfe[g["level"]] = max(Kf[i] - 2 * kt * g["transverse_ap_mm"] ** 2, 0.0)
            lf, _ = leaf_design(kfe, leaf, n_leaves)
            k_edge = {nm: v["k_lat_nmm_rad"] for nm, v in lf.items()}
    leaf_rows = {}
    for i, g in enumerate(geo):
        name = g["level"]
        r, a, ml = g["spinous_lever_mm"], g["transverse_ap_mm"], g["transverse_ml_mm"]
        kt = max(Ks[i] - k_edge.get(name, 0.0), 0.0) / (2 * ml * ml)
        ct = 2 * kt * a * a                                  # fe stiffness of the side pair
        kfp = max(Kf[i] - ct, 0.0) / (r * r)
        kfn = max(Kb[i] - ct, 0.0) / (r * r)
        if mode == "single":
            kfn = kfp
        on_leaf = leaf is not None and (leaf_levels is None or name in leaf_levels)
        sp = {"r_mm": r, "k_n_mm": kfp, "k_neg_n_mm": kfn, "preload_n": preload_n,
              "travel_pos_mm": m * rng["flex"][i] * r, "travel_neg_mm": m * rng["ext"][i] * r}
        trv = {"r_mm": ml, "ap_mm": a, "k_n_mm": kt, "preload_n": preload_n,
               "travel_pos_mm": m * max(rng["lb"][i] * ml + rng["flex"][i] * a, 0.0), "travel_neg_mm": m * max(rng["lb"][i] * ml + rng["ext"][i] * a, 0.0)}
        if knee is not None:
            fr, mult = knee
            for u, dpos, dneg in ((sp, rng["flex"][i] * r, rng["ext"][i] * r), (trv, rng["lb"][i] * ml, rng["lb"][i] * ml)):
                u.update({"knee_pos_mm": fr * dpos, "k2_pos_n_mm": mult * u["k_n_mm"], "knee_neg_mm": fr * dneg,
                          "k2_neg_n_mm": mult * u.get("k_neg_n_mm", u["k_n_mm"])})
        ent = {"transverse": trv, "fe_target_nmm_rad": [float(Kf[i]), float(Kb[i])], "side_target_nmm_rad": float(Ks[i]),
               "side_pair_fe_nmm_rad": float(ct), "clipped": {"forward": bool(Kf[i] < ct), "back": bool(Kb[i] < ct)}}
        if on_leaf:
            leaf_rows[name] = max(Kf[i] - ct, 0.0)
        else:
            ent["spinous"] = sp
        out["levels"][name] = ent
    if leaf is not None:
        out["leaf"], out["leaf_design"] = leaf_design(leaf_rows, leaf, n_leaves)
        out["sizing"]["n_leaves"] = n_leaves
    return out


def leaf_design(k_fe, material, n_leaves=1):
    """A2: per level the strip's EI = K_fe x L (L = the level pitch), stacked n leaves of width w: leaf thickness t = (12 EI / (n E w))^(1/3);
    edgewise (side-bend) stiffness of the stack n E t w^3 / (12 L) added to the side axis; strain at the level's full range
    eps = t / 2 x th / L."""
    mat = CONST[material]
    w = cval("leaf_width_mm")
    lv = base_levels()
    names = [x["level"] for x in lv]
    leaf, rows = {}, {}
    for i, nm in enumerate(names):
        if nm not in k_fe:
            continue
        L = C.pitch(lv, i)
        EI = k_fe[nm] * L
        t = (12 * EI / (n_leaves * mat["e_mpa"] * w)) ** (1 / 3) if EI > 0 else 0.0
        k_edge = n_leaves * mat["e_mpa"] * t * w ** 3 / (12 * L)
        full = max(lv[i]["flex_deg"], lv[i]["ext_deg"]) * RAD
        leaf[nm] = {"k_fe_nmm_rad": k_fe[nm], "k_lat_nmm_rad": k_edge}
        rows[nm] = {"span_mm": L, "ei_nmm2": EI, "leaf_t_mm": t, "n_leaves": n_leaves, "stack_t_mm": n_leaves * t,
                    "strain_full_range": t / 2 * full / L, "k_edge_nm_per_deg": k_edge * RAD / 1000, "k_fe_nm_per_deg": k_fe[nm] * RAD / 1000}
    return leaf, rows


# ================================================================================================================ metrics (S6)

def chord_points():
    """Standing disc centres (mm) of the moving column's levels from levels.json column.chord_path: sagittal (x, y) and coronal (z, y)."""
    if "chord" not in _CACHE:
        ch = {r["level"]: r["disc_centre_mm"] for r in sl.load_json(sl.LEVELS)["column"]["chord_path"]["levels"]}
        names = [x["level"] for x in LC.lvls_()]
        P = np.array([ch[nm] for nm in names], float)
        _CACHE["chord"] = (P[:, [0, 1]], P[:, [2, 1]])
    return _CACHE["chord"]


def top_position(th, pts):
    """T9/10 disc centre after rotating each level (rad, + = flexion or bend to the right) about its standing centre, top level down."""
    p = pts[0].copy()
    for k in range(1, len(th)):
        c, s = math.cos(th[k]), math.sin(th[k])
        v = p - pts[k]
        p = pts[k] + np.array([v[0] * c + v[1] * s, -v[0] * s + v[1] * c])
    return p


def shape_metrics(th_rad, share, axis, names):
    th = np.degrees(np.asarray(th_rad, float))
    tot = th.sum()
    ideal = np.asarray(share) * tot
    err = th - ideal
    sag, cor = chord_points()
    pts = sag if axis == "fe" else cor
    d = top_position(np.radians(th), pts) - top_position(np.radians(ideal), pts)
    h = np.array([math.dist(pts[0], pts[k]) for k in range(len(th))])
    lin = float(np.sum(np.radians(err) * h))
    gain = [names[i] for i in range(len(th)) if err[i] > 1e-9]
    lose = [names[i] for i in range(len(th)) if err[i] < -1e-9]
    lower = set(names[len(names) // 2 + 1:])
    return {"total_deg": float(tot), "angles_deg": th.tolist(), "share_deg": ideal.tolist(), "error_deg": err.tolist(),
            "redistribution_deg": float(err[err > 0].sum()), "half_abs_sum_deg": float(0.5 * np.abs(err).sum()),
            "gain_levels": gain, "lose_levels": lose,
            "lower_gain_deg": float(sum(e for e, nm in zip(err, names) if nm in lower and e > 0)),
            "kink_deg": float(np.max(np.abs(np.diff(err)))) if len(err) > 1 else 0.0,
            "chest_shift_mm": float(np.hypot(*d)), "chest_shift_forward_or_right_mm": float(d[0]), "chest_shift_linear_mm": lin,
            "worst_level": names[int(np.argmax(np.abs(err)))], "worst_level_error_deg": float(err[int(np.argmax(np.abs(err)))])}


def hold_cases(an):
    """Record 0049's single-axis holds as round 2's shape test (column.py 10): fe holds (and the two governing moves) at the model pose's
    share of the range; side holds at full and half side range."""
    out = []
    for label, theta, prof in an.cases:
        frac = C.pose_fraction(theta)
        out.append({"case": label, "axis": "fe", "frac": frac, "M": np.array(prof) * 1000})
    for label, frac0, prof in an.lat:
        for frac in (frac0, C.R2["loads"]["side_mid_pose_fraction"] * frac0):
            out.append({"case": f"{label} at {frac:g} of range", "axis": "lat", "frac": frac, "M": np.array(prof) * 1000})
    return out


def share_vec(sh, axis, frac):
    if axis == "lat":
        return np.array(sh["shares"]["lb"])
    return np.array(sh["shares"]["flex"] if frac >= 0 else sh["shares"]["ext"])


def total_for(an, axis, frac):
    if axis == "lat":
        tot = frac * float(an.lb.sum())
    elif frac >= 0:
        tot = frac * float(an.flex.sum())
    else:
        tot = frac * float(an.ext.sum())
    if abs(frac) >= 1:
        tot -= math.copysign(1e-7, frac)
    return tot


def solve_hold(an, pre, h, z=None, M=None):
    col = an.models(pre)[h["axis"]]
    return col.x_for_total(h["M"] if M is None else M, total_for(an, h["axis"], h["frac"]), z)


def hold_record(an, pre, h, r, sh):
    names = [x["level"] for x in an.lvls]
    rec = {"case": h["case"], "axis": h["axis"], "pose_fraction": h["frac"]}
    rec.update(shape_metrics(r["th"], share_vec(sh, h["axis"], h["frac"]), h["axis"], names))
    col = an.models(pre)[h["axis"]]
    on = np.abs(r["stop"]) > 1e-9
    rec.update({"tension_n": dict(zip(col.names, [float(t) for t in r["T"]])), "squeeze_n": r["N"], "N_pivot_n": r["N_pivot"].tolist(),
                "spring_axial_n": r["spring_axial"].tolist(), "levels_on_stops": int(on.sum()), "levels_held_by_preload": int(np.sum(r["held"])),
                "stop_nm": (r["stop"] / 1000).tolist(), "residual": r["residual"], "x_mm": r["x"],
                "unit_force_n": [[float(f) for f in row] for row in r["unit_force"]]})
    return rec


def eval_holds(an, pre, sh, which=None):
    """Every hold (or the labelled subset): records with the shape metrics."""
    out = []
    z = {"fe": None, "lat": None}
    for h in hold_cases(an):
        if which is not None and h["case"] not in which:
            continue
        r = solve_hold(an, pre, h, z[h["axis"]])
        z[h["axis"]] = r["z"]
        out.append(hold_record(an, pre, h, r, sh))
    return out


def unloaded_share(an, pre, sh, fractions=None, axes=("flex", "ext", "lb")):
    """Unloaded (M = 0) column at the mid-range pose fractions, every axis: per level |th_i / sum - share_i| / share_i."""
    names = [x["level"] for x in an.lvls]
    rows = []
    for axis, key, sgn in (("fe", "flex", 1.0), ("fe", "ext", -1.0), ("lat", "lb", 1.0)):
        if key not in axes:
            continue
        col = an.models(pre)[axis]
        for fr in (fractions or cval("unloaded_pose_fractions")):
            frac = sgn * fr
            r = col.x_for_total(np.zeros(an.n), total_for(an, axis, frac))
            th = r["th"]
            s = np.array(sh["shares"][key])
            got = th / th.sum()
            rel = np.abs(got - s) / s
            rows.append({"axis": key, "pose_fraction": frac, "share_got": got.tolist(), "share_target": s.tolist(),
                         "relative_error": rel.tolist(), "worst_relative_error": float(rel.max()), "worst_level": names[int(np.argmax(rel))],
                         "error_deg": np.degrees(th - s * th.sum()).tolist(), "residual": r["residual"],
                         "levels_on_stops": int(np.sum(np.abs(r["stop"]) > 1e-9))})
    worst = max(rows, key=lambda x: x["worst_relative_error"])
    return {"rows": rows, "worst_relative_error": worst["worst_relative_error"], "worst_axis": worst["axis"], "worst_level": worst["worst_level"],
            "worst_pose_fraction": worst["pose_fraction"], "gate_fraction": cval("share_gate_fraction"),
            "pass": worst["worst_relative_error"] <= cval("share_gate_fraction")}


def worst_of(holds, key):
    w = max(holds, key=lambda x: x[key])
    return {"value": w[key], "case": w["case"]}


# ================================================================================================================ nod, walking, G2

def nods(an, pre):
    fe = an.models(pre)["fe"]
    ld, un = an.nod(fe, an.gov)
    ldm, unm = an.nod(fe, an.gov, 0.5 * an.flex.sum())
    w = []
    for s in (1, -1):
        r = fe.solve(s * C.walk_profile(an.rev, an.walk_nod_mode, "fe", "p95", an.lvls), 0.0, un["z"])
        w.append(math.degrees(r["sum"] - un["sum"]))
    an_s = sealed_copy(an)
    fs = an_s.models(pre)["fe"]
    us = fs.solve(np.zeros(an.n), 0.0)
    ws = [math.degrees(fs.solve(s * C.walk_profile(an.rev, an.walk_nod_mode, "fe", "p95", an.lvls), 0.0, us["z"])["sum"] - us["sum"]) for s in (1, -1)]
    gov = max(abs(math.degrees(ld["sum"] - un["sum"])), abs(math.degrees(ldm["sum"] - unm["sum"])))
    out = {"gov_upright_deg": math.degrees(ld["sum"] - un["sum"]), "gov_mid_deg": math.degrees(ldm["sum"] - unm["sum"]), "gov_largest_deg": gov,
           "walk_p95_unsealed_deg": max(abs(x) for x in w), "walk_p95_sealed_deg": max(abs(x) for x in ws), "walk_mode": an.walk_nod_mode,
           "gov_N_pivot_n": [float(min(ld["N_pivot"])), float(max(ld["N_pivot"]))]}
    out["pass"] = gov <= cval("nod_governing_max_deg") and max(out["walk_p95_unsealed_deg"], out["walk_p95_sealed_deg"]) <= cval("nod_walk_max_deg")
    out["rule"] = "governing <= 3.0 deg (upright and mid-range), walking p95 <= 1.0 deg sealed and unsealed, magnitudes"
    return out


def walking(an, pre, sealed):
    """Walking p95 and max profiles (round 2 reversal.json, every trunk mode, both signs, both axes) from the unloaded column at x = 0:
    largest level swing, levels on stops, N_pivot range, per-unit stretch range (for fatigue)."""
    a = sealed_copy(an) if sealed else an
    m = a.models(pre)
    out = {"largest_level_swing_deg": 0.0, "levels_on_stops_max": 0, "lowest_N_pivot_n": math.inf, "highest_N_pivot_n": 0.0,
           "level_swing_deg": [0.0] * an.n, "unit_stretch_range_mm": {}, "cases": 0, "free_levels_on_stops_p95": 0}
    names = [x["level"] for x in an.lvls]
    for axis in ("fe", "lat"):
        col = m[axis]
        base = col.solve(np.zeros(an.n), 0.0)
        lo_th = {b: base["th"].copy() for b in an.bounds}
        hi_th = {b: base["th"].copy() for b in an.bounds}
        for mode in an.modes:
            for bound in an.bounds:
                for sgn in (1, -1):
                    r = col.solve(sgn * C.walk_profile(an.rev, mode, axis, bound, an.lvls), 0.0, base["z"])
                    out["cases"] += 1
                    sw = np.abs(r["th"] - base["th"])
                    if bound == "p95":
                        out["largest_level_swing_deg"] = max(out["largest_level_swing_deg"], math.degrees(float(sw.max())))
                        out["level_swing_deg"] = [max(a_, math.degrees(b_)) for a_, b_ in zip(out["level_swing_deg"], sw)]
                        on = (r["th"] <= col.lo + 1e-9) | (r["th"] >= col.hi - 1e-9)
                        on &= ~col.locked_mask
                        out["levels_on_stops_max"] = max(out["levels_on_stops_max"], int(on.sum()))
                    out["lowest_N_pivot_n"] = min(out["lowest_N_pivot_n"], float(r["N_pivot"].min()))
                    out["highest_N_pivot_n"] = max(out["highest_N_pivot_n"], float(r["N_pivot"].max()))
                    lo_th[bound] = np.minimum(lo_th[bound], r["th"])
                    hi_th[bound] = np.maximum(hi_th[bound], r["th"])
        u = col.u
        for bound in an.bounds:
            span = hi_th[bound] - lo_th[bound]
            for i in range(an.n):
                for j in range(u.U):
                    if u.lev[i, j] == 0:
                        continue
                    key = f"{names[i]}|{u.tag[i][j]}|{axis}|{bound}"
                    out["unit_stretch_range_mm"][key] = float(abs(u.lev[i, j]) * span[i])
    out["config"] = "sealed T9/10..L2/3 (walking lock), L3/4..L5/S1 free" if sealed else "every level free"
    return out


def signed_bounds(speed=None):
    """Memo 123's signed bound per trunk mode (spine_gait_signed.json table[speed][mode]): column moments M = -joint moment (column.py's
    sign: + bends forward). fe: flexing side M+ = -p5(signed min), extending side M- = -p95(signed max); the profile along the column from
    spinelib.moment_at(height, lsj, tj) with the tj value of the same statistic. Side: the column is mirror-symmetric, so the two ends are
    applied as + and - in either order."""
    d = sl.load_json(REPO / "sim" / "benchmarks" / "spine_gait_signed.json")
    t = d["table"][speed or cval("gait_speed")]
    out = {}
    for mode, v in t.items():
        out[mode] = {
            "fe": {"plus_lsj_nm": -v["lsj_fe"]["signed_min_nm"]["p5"], "plus_tj_nm": -v["tj_fe"]["signed_min_nm"]["p5"],
                   "minus_lsj_nm": -v["lsj_fe"]["signed_max_nm"]["p95"], "minus_tj_nm": -v["tj_fe"]["signed_max_nm"]["p95"]},
            "lat": {"plus_lsj_nm": v["lsj_lat"]["signed_max_nm"]["p95"], "plus_tj_nm": v["tj_lat"]["signed_max_nm"]["p95"],
                    "minus_lsj_nm": v["lsj_lat"]["signed_min_nm"]["p5"], "minus_tj_nm": v["tj_lat"]["signed_min_nm"]["p5"]}}
    return out


def _profile(an, lsj, tj):
    return np.array([sl.moment_at(lv["height"], lsj, tj) for lv in an.lvls]) * 1000.0


def g2_sweep(an, pre, bnd, axis, sealed=False):
    """0 -> M+ -> M- -> M+ (leadcheck.load_path), shaft held at x = 0, quasi-static from M = 0. Dead band = the larger of (a) block
    rotation accumulated over consecutive steps with both bend groups slack and (b) the largest confirmed jump (a step over 5 x the median
    step and 0.05 deg whose rotation, split into 5 substeps, sits more than half in one substep: leadcheck.sweep_metrics' rule). First
    slack: the LSJ moment (N m) where any bend group first goes slack on each side. Stiffness (LSJ N m per deg of block rotation) at zero
    load and at each end, with the slack state there."""
    a = sealed_copy(an) if sealed else an
    col = a.models(pre)[axis]
    Mp = _profile(an, bnd["plus_lsj_nm"], bnd["plus_tj_nm"])
    Mm = _profile(an, bnd["minus_lsj_nm"], bnd["minus_tj_nm"])
    S = cval("g2_steps_per_half")
    lam, i_dn0, i_up0 = LC.load_path(S)

    def mvec(l):
        return l * Mp if l >= 0 else -l * Mm

    def msig(l):                                       # signed LSJ moment (N m) at load step l
        return l * bnd["plus_lsj_nm"] if l >= 0 else -l * bnd["minus_lsj_nm"]
    r = col.solve(np.zeros(an.n), 0.0)
    z = r["z"]
    recs = []
    for l in lam:
        r = col.solve(mvec(l), 0.0, z)
        z = r["z"]
        recs.append((l, r["sum"], r["T"][:2].copy(), r["N_pivot"].min(), z.copy(), r["residual"]))
    s = np.array([x[1] for x in recs])
    T = np.array([x[2] for x in recs])
    slack = T <= 0
    both = slack.all(axis=1)
    ds = np.abs(np.diff(s))
    med = float(np.median(ds[ds > 0])) if np.any(ds > 0) else 0.0
    lim = max(cval("g2_jump_factor") * med, math.radians(cval("g2_jump_floor_deg")))
    jumps = []
    for k in range(len(ds)):
        if ds[k] <= lim:
            continue
        zz, sp, best = recs[k][4], recs[k][1], 0.0
        kf = int(cval("g2_jump_factor"))
        for j in range(1, kf + 1):
            l = recs[k][0] + (recs[k + 1][0] - recs[k][0]) * j / kf
            rr = col.solve(mvec(l), 0.0, zz)
            zz = rr["z"]
            best = max(best, abs(rr["sum"] - sp))
            sp = rr["sum"]
        if best > 0.5 * ds[k]:
            jumps.append(best)
    run, bs_ = 0.0, 0.0
    for k in range(len(ds)):
        if both[k] and both[k + 1]:
            run += ds[k]
            bs_ = max(bs_, run)
        else:
            run = 0.0
    first_p = [abs(msig(l)) for l, sl_ in zip(lam, slack) if sl_.any() and l > 0]
    first_m = [abs(msig(l)) for l, sl_ in zip(lam, slack) if sl_.any() and l < 0]

    def tangent(l0, z0, d=0.02):
        a1 = col.solve(mvec(l0 - d), 0.0, z0)
        b1 = col.solve(mvec(l0 + d), 0.0, z0)
        dm = abs(msig(l0 + d) - msig(l0 - d))
        dth = abs(math.degrees(b1["sum"] - a1["sum"]))
        return (dm / dth if dth > 1e-12 else None), bool((a1["T"][:2] <= 0).any() or (b1["T"][:2] <= 0).any())
    h = S // 2
    k0, sl0 = tangent(0.0, recs[2 * h][4])
    kp, slp = tangent(1.0 - 0.02, recs[h][4])
    km, slm = tangent(-1.0 + 0.02, recs[h + S][4])
    return {"dead_band_deg": math.degrees(max(bs_, max(jumps) if jumps else 0.0)), "both_slack_rotation_deg": math.degrees(bs_),
            "largest_jump_deg": math.degrees(max(jumps)) if jumps else 0.0, "jumps_confirmed": len(jumps),
            "hysteresis_frictionless_deg": abs(math.degrees(s[i_dn0 + h] - s[i_up0 + h])),
            "first_slack_plus_nm": min(first_p) if first_p else None, "first_slack_minus_nm": min(first_m) if first_m else None,
            "k_at_zero_nm_per_deg": k0, "slack_at_zero": sl0, "k_plus_end_nm_per_deg": kp, "slack_at_plus_end": slp,
            "k_minus_end_nm_per_deg": km, "slack_at_minus_end": slm, "lowest_N_pivot_n": float(min(x[3] for x in recs)),
            "largest_residual": float(max(x[5] for x in recs)), "bound_lsj_nm": [bnd["minus_lsj_nm"], bnd["plus_lsj_nm"]],
            "rotation_span_deg": math.degrees(float(s.max() - s.min()))}


def g2(an, pre, modes=None, sealed_too=True):
    sb = signed_bounds()
    rows = []
    for mode in (modes or sorted(sb)):
        for axis in ("fe", "lat"):
            for sealed in ((False, True) if sealed_too else (False,)):
                r = g2_sweep(an, pre, sb[mode][axis], axis, sealed)
                r.update({"mode": mode, "axis": axis, "config": "sealed" if sealed else "unsealed"})
                rows.append(r)
    db = max(r["dead_band_deg"] for r in rows)
    out = {"cases": rows, "dead_band_deg": db, "pass": db < 1e-6,
           "rule": "G2 (Joe 2026-12-14): no dead band at a load reversal within memo 123's signed bound (spine_gait_signed.json, 1.4 m/s, "
                   "p5 signed min to p95 signed max, every trunk mode, both axes, sealed and unsealed); slack is allowed and reported",
           "lowest_N_pivot_n": min(r["lowest_N_pivot_n"] for r in rows)}
    fs = [(r["first_slack_plus_nm"], r["first_slack_minus_nm"]) for r in rows if r["axis"] == "fe"]
    out["first_slack_fe_nm"] = {"plus": min([a for a, _ in fs if a is not None], default=None), "minus": min([b for _, b in fs if b is not None], default=None)}
    ls = [(r["first_slack_plus_nm"], r["first_slack_minus_nm"]) for r in rows if r["axis"] == "lat"]
    out["first_slack_lat_nm"] = {"plus": min([a for a, _ in ls if a is not None], default=None), "minus": min([b for _, b in ls if b is not None], default=None)}
    ks = [r[k] for r in rows for k, s in (("k_plus_end_nm_per_deg", "slack_at_plus_end"), ("k_minus_end_nm_per_deg", "slack_at_minus_end")) if r[s] and r[k]]
    k0 = [r["k_at_zero_nm_per_deg"] for r in rows if r["k_at_zero_nm_per_deg"] and not r["slack_at_zero"]]
    out["least_stiffness_while_slack_nm_per_deg"] = min(ks) if ks else None
    out["least_taut_stiffness_at_zero_nm_per_deg"] = min(k0) if k0 else None
    return out


def frequencies(an, pre):
    """Lowest pitch and roll frequencies of the held column as round 2's dynamics.py 6 and 11: f = sqrt((K - m g h) / I) / 2 pi with K the
    held couple stiffness (column.held_stiffness, the smaller of forward and back) and m, h, I from dg-006 dynamics.json `inertia`."""
    inr = sl.load_json(sl.DATA / "dynamics.json")["inertia"]
    mgh = inr["mass_kg"] * sl.G * inr["com_above_lsj_m"]
    out = {"inertia_source": "dg-006 package/data/dynamics.json inertia (MuJoCo model at qpos0)"}
    for tag, a in (("unsealed", an), ("sealed", sealed_copy(an))):
        try:
            hs = C.held_stiffness(a, pre)["held_stiffness_nm_per_deg"]
        except ZeroDivisionError:                        # a +/-1 N m probe that the preload breakaway holds: no small-signal motion
            out[tag] = {"pitch_couple_nm_per_deg": None, "roll_couple_nm_per_deg": None, "pitch_hz": None, "roll_hz": None,
                        "note": "the 1 N m probe does not move the column: every level is held by the spring preload (breakaway)"}
            continue
        kp = min(hs["fe_couple"]["forward"], hs["fe_couple"]["back"]) / RAD
        kr = min(hs["side_couple_each_way"]) / RAD
        fp = math.sqrt(max(kp - mgh, 0.0) / inr["I_pitch_kgm2"]) / (2 * math.pi)
        fr = math.sqrt(max(kr - mgh, 0.0) / inr["I_roll_kgm2"]) / (2 * math.pi)
        out[tag] = {"pitch_couple_nm_per_deg": kp * RAD, "roll_couple_nm_per_deg": kr * RAD, "pitch_hz": fp, "roll_hz": fr}
    return out


# ================================================================================================================ squeeze, pivot, cables, drive

def squeeze_and_pivot(an, pre, holds, walk_rows):
    fe = an.models(pre)["fe"]
    st = fe.solve(fe.m_st, 0.0)
    a_up, a_tilt = zip(*pivot_areas())
    a_up, a_tilt = np.array(a_up), np.array(a_tilt)
    st_np = np.asarray(st["N_pivot"])
    pk = st_np.copy()
    low = st_np.copy()
    for h in holds:
        pk = np.maximum(pk, h["N_pivot_n"])
        low = np.minimum(low, h["N_pivot_n"])
    lt, sh = pom_limits()
    p_st = st_np / a_up
    p_pk = pk / a_tilt
    lowest = min(float(low.min()), walk_rows["lowest_N_pivot_n"])
    return {"standing_tendon_squeeze_n": st["N"], "standing_N_pivot_n": st_np.tolist(), "standing_added_by_springs_n": st["spring_axial"].tolist(),
            "standing_largest_n": float(st_np.max()), "peak_N_pivot_n": pk.tolist(), "peak_largest_n": float(pk.max()),
            "lowest_N_pivot_holds_n": low.tolist(), "lowest_n": lowest, "lift_off": bool(lowest <= 0.0),
            "pressure_standing_mpa": p_st.tolist(), "pressure_peak_mpa": p_pk.tolist(),
            "largest_pressure_standing_mpa": float(p_st.max()), "largest_pressure_peak_mpa": float(p_pk.max()),
            "pom_long_term_mpa": lt, "pom_short_over_1_5_mpa": sh,
            "pass": bool(p_st.max() <= lt and p_pk.max() <= sh and lowest > 0.0),
            "rule": "standing N_pivot / upright area <= POM long-term 10 MPa [design, unsourced]; peak / full-tilt area <= 100 / 1.5 MPa "
                    "[unsourced]; lowest N_pivot > 0 over every hold and walking case (no lift-off)"}


def cables_and_drive(an, pre, holds, walk_rows_t):
    """Peak tension per group over every hold, the walking p95 cases and the UNLOADED full-range poses (forward, back and side end with
    no load: the column can be driven there lying down, and the springs make these the largest tensions at high T_full; round 2's gate
    left them out). Cable factor on breaking load at x1.12 (round 2's combined-axis factor) over the lot; the holds-only factor beside it."""
    peak = {}
    for h in holds:
        for g, t in h["tension_n"].items():
            peak[g] = max(peak.get(g, 0.0), t)
    for g, t in walk_rows_t.items():
        peak[g] = max(peak.get(g, 0.0), t)
    holds_only = C.cable_check(peak, cval("combined_axis_factor"))
    fe_rows = [{"T": [h["tension_n"]["back"], h["tension_n"]["front"]]} for h in holds if h["axis"] == "fe"]
    dr = C.drive(an, pre, fe_rows)
    fe = an.models(pre)["fe"]
    full_e = fe.x_for_total(np.zeros(an.n), -float(an.ext.sum()) + 1e-7)
    full_ext = dict(zip(fe.names, [float(t) for t in full_e["T"]]))
    for src in (dr["unloaded_full_flex_tensions_n"], dr["side_unloaded_full_tensions_n"], full_ext):
        for g, t in src.items():
            peak[g] = max(peak.get(g, 0.0), float(t))
    cc = C.cable_check(peak, cval("combined_axis_factor"))
    fmin = min(v["factor_on_break"] for v in cc.values() if v["factor_on_break"] is not None)
    fmin_h = min(v["factor_on_break"] for v in holds_only.values() if v["factor_on_break"] is not None)
    return {"peak_tension_n": peak, "cable_factor_x1_12": {g: v["factor_on_break"] for g, v in cc.items()}, "cable_factor_min": fmin,
            "cable_factor_min_holds_only": fmin_h, "cable_pass": fmin >= cval("cable_factor_min"), "drive": dr,
            "full_flex_tension_n": dr["unloaded_full_flex_tensions_n"], "full_side_tension_n": dr["side_unloaded_full_tensions_n"],
            "full_ext_tension_n": full_ext,
            "rule": ">= 4 on breaking load at x1.12 over the holds, walking p95 and the unloaded full-range poses"}


def walk_peak_tensions(an, pre):
    peak = {}
    for axis in ("fe", "lat"):
        col = an.models(pre)[axis]
        for mode in an.modes:
            for sgn in (1, -1):
                r = col.solve(sgn * C.walk_profile(an.rev, mode, axis, "p95", an.lvls), 0.0)
                for g, t in zip(col.names, r["T"]):
                    peak[g] = max(peak.get(g, 0.0), float(t))
    return peak


def spring_ends(spring_set, sh=None):
    """Per level and unit: force and travel at the level's range ends (geometry and law only; the solver is not needed)."""
    sh = sh or load_shares()
    rng = {a: np.array(sh["ranges_deg"][a]) * RAD for a in AXES}
    names = [x["level"] for x in LC.lvls_()]
    n = len(names)
    U = units_from_set(spring_set, n)
    out = []
    for i, nm in enumerate(names):
        row = {"level": nm}
        for ax, cases in (("fe", (("flex", rng["flex"][i]), ("ext", -rng["ext"][i]))), ("lat", (("lb", rng["lb"][i]),))):
            u = U[ax]
            for lab, th in cases:
                thv = np.zeros(n)
                thv[i] = th
                d = u.lev * thv[:, None]
                F, _, _ = u.force(d, np.where(d == 0, 1.0, np.sign(d)))
                for j in range(u.U):
                    if u.lev[i, j] == 0:
                        continue
                    row[f"{u.tag[i][j]}|{lab}"] = {"stretch_mm": float(d[i, j]), "force_n": float(F[i, j])}
        out.append(row)
    return out


# ================================================================================================================ evaluate (step 5)

def evaluate(spring_set, holds="all", sh=None, full=True):
    """The column with a spring set, all gates in code.

    spring_set = {
      "levels": {"T9/10": {"spinous": {"r_mm", "k_n_mm", "k_neg_n_mm"?, "preload_n", "travel_pos_mm", "travel_neg_mm", "knee_pos_mm"?,
                                         "k2_pos_n_mm"?, "knee_neg_mm"?, "k2_neg_n_mm"?, "two_way"?},
                           "transverse": {"r_mm" (side lever), "ap_mm" (fe lever behind the pivot), same keys}}, ...},
      "cable_preload_n": {"back", "front", "side"}   (default: round 2's carried 882 / 1300 / 300),
      "levers_back_mm": [9]  (optional; front = 0.57 x back),  "leaf": {level: {k_fe_nmm_rad, k_lat_nmm_rad}} (optional),
      "ring": bool (round 2's ring in place, the reference)}
    holds: "all", or a list of case labels. full=False: shapes, unloaded share and nod only (fast)."""
    sh = sh or load_shares()
    an, pre = build_analysis(spring_set, sh)
    which = None if holds == "all" else set(holds)
    hl = eval_holds(an, pre, sh, which)
    mid = [h for h in hl if abs(h["pose_fraction"]) < 1.0]
    out = {"preload_n": pre, "shares_source": sh["source"], "holds": hl,
           "worst_redistribution": worst_of(mid, "redistribution_deg"), "worst_chest_shift": worst_of(mid, "chest_shift_mm"),
           "worst_kink": worst_of(mid, "kink_deg"), "max_residual": max(h["residual"] for h in hl)}
    out["unloaded_share"] = unloaded_share(an, pre, sh)
    out["nod"] = nods(an, pre)
    if not full:
        return out
    ws = walking(an, pre, sealed=True)
    wu = walking(an, pre, sealed=False)
    wpt = walk_peak_tensions(an, pre)
    out["walking_sealed"] = ws
    out["walking_unsealed"] = {k: v for k, v in wu.items() if k != "unit_stretch_range_mm"}
    out["squeeze"] = squeeze_and_pivot(an, pre, hl, {"lowest_N_pivot_n": min(ws["lowest_N_pivot_n"], wu["lowest_N_pivot_n"])})
    out["cables"] = cables_and_drive(an, pre, hl, wpt)
    out["g2"] = g2(an, pre)
    out["frequencies"] = frequencies(an, pre)
    out["spring_ends"] = spring_ends(spring_set, sh)
    out["travel_limited"] = {ax: an.models(pre)[ax].travel_limited for ax in ("fe", "lat")}
    out["gates"] = gates(out)
    return out


def gates(ev):
    ref_r, ref_c = cval("reference_redistribution_deg"), cval("reference_chest_shift_mm")
    g = {
        "share_unloaded_25pct": {"pass": ev["unloaded_share"]["pass"], "value": ev["unloaded_share"]["worst_relative_error"], "criterion": "<= 0.25 at every level, axis and mid-range pose"},
        "redistribution_below_reference": {"pass": ev["worst_redistribution"]["value"] < ref_r, "value": ev["worst_redistribution"]["value"],
                                           "case": ev["worst_redistribution"]["case"], "criterion": f"< {ref_r} deg in every hold"},
        "chest_shift_below_reference": {"pass": ev["worst_chest_shift"]["value"] < ref_c, "value": ev["worst_chest_shift"]["value"],
                                        "case": ev["worst_chest_shift"]["case"], "criterion": f"< {ref_c} mm in every hold"},
        "nod": {"pass": ev["nod"]["pass"], "value": [ev["nod"]["gov_largest_deg"], ev["nod"]["walk_p95_unsealed_deg"], ev["nod"]["walk_p95_sealed_deg"]],
                "criterion": ev["nod"]["rule"]},
        "G2_no_dead_band": {"pass": ev["g2"]["pass"], "value": ev["g2"]["dead_band_deg"], "criterion": "dead band < 1e-6 deg"},
        "G5_cables": {"pass": ev["cables"]["cable_pass"], "value": ev["cables"]["cable_factor_min"], "criterion": ev["cables"]["rule"]},
        "G5_pivot_pressure_and_lift_off": {"pass": ev["squeeze"]["pass"],
                                           "value": [ev["squeeze"]["largest_pressure_standing_mpa"], ev["squeeze"]["largest_pressure_peak_mpa"], ev["squeeze"]["lowest_n"]],
                                           "criterion": ev["squeeze"]["rule"]},
    }
    g["not_evaluated_here"] = ["G1 in house (routes: part C)", "G3 no bonded level (cartridge design)", "G4 fit (spring_room.json join)",
                               "G5 spring rating and fatigue (stock join: spring_catalogue.json)", "G5 print"]
    g["promising_here"] = all(v["pass"] for k, v in g.items() if isinstance(v, dict))
    return g


def reference_set():
    """Round 2's lead with its ring: the reference to reproduce."""
    return {"ring": True, "levels": {}}


def ring_as_springs():
    """Linear springs equal to the ring: a spinous unit with the ring's forward / back stiffness (dual rate) and a side pair with the
    side stiffness on the pivot's ml axis only (ap lever 0, so no fe coupling): must reproduce the ring case exactly (validation)."""
    geo = posterior_geometry()
    kf, kb = ring_kj()["fe"]
    ks = ring_kj()["lat"][0]
    out = {"levels": {}}
    for i, g in enumerate(geo):
        r, m = g["spinous_lever_mm"], g["transverse_ml_mm"]
        out["levels"][g["level"]] = {"spinous": {"r_mm": r, "k_n_mm": float(kf[i] / r ** 2), "k_neg_n_mm": float(kb[i] / r ** 2), "preload_n": 0.0},
                                     "transverse": {"r_mm": m, "ap_mm": 0.0, "k_n_mm": float(ks[i] / (2 * m * m)), "preload_n": 0.0}}
    return out
