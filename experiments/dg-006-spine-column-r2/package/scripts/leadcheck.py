"""dg-006 third pass: the lead's checks on the second pass (walking-sealed column, lost motion at a load reversal, squeeze against the reversal
bound, a metal centre path for the squeeze, a custom pivot for B) and the two design points to carry.

Entry point: python leadcheck.py [--out DIR]  ->  package/data/leadcheck.json and package/data/leadcheck_tables.md (deterministic: sorted
keys, rounded floats, no timestamps). Inputs: package/data/column.json (the second pass's design points: layout, disc set, preload),
package/data/reversal.json, package/data/levels.json and targets.json (r2.leadcheck: every constant here has a source or a [design] tag).
The statics are column.py's solver (imported); this script adds nothing to its model except what is listed below.

RULES (each written before the runs it governs)
 J1 Walking with the upper levels sealed. column.Column takes a per-level `locked` mask: a locked level keeps its reference angle (standing,
    arms hanging, shaft at x = 0) in both axes and the lock carries the moment it must (`lock_moment_nm`, + = the lock pushes the level
    forward or to the right). Sealed: r2.leadcheck.walking_lock (T9/10..L2/3), free: L3/4, L4/5, L5/S1. Gap blocks only push: a lock moment
    is held by push alone when the block on the closing side can supply it with the joint still in compression, |M_lock| <= N e, N the
    squeeze in that solved case and e the block's lever (front block at the anterior rim for a negative lock moment, back block at the
    spinous stop for a positive one; side blocks at the transverse process) [design, gap_block_levers]. If not, the drive's tendon tension
    would have to pull the block on the tension side, which a clip-in block cannot do: flagged. Cases: every trunk mode's walking profile
    at p95 and max, both signs, both axes, from the unloaded column (M = 0, x = 0) as column.py's walking nod. Held stiffness: column.py's
    held_stiffness() on the sealed column. G2 sizing: column.py's size_g2() on the sealed column for the p95, max and hold_pitch sets.
 J2 Lost motion at a reversal, measured. The shaft held at upright (x = 0); the load follows 0 -> +M -> -M -> +M in steps of M /
    steps_per_half along a unit profile (the mode's walking p95 profile divided by its LSJ value; the 142.7 N m reference uses the walking
    nod mode's shape; the side reference uses the first pass's governing side hold, scaled to its own LSJ value). Each step is solved from
    the previous one (quasi-static). Recorded: (i) dead band = the larger of the largest block rotation over a run of steps with both bend
    groups slack (back and front pairs; left and right on the side axis) and the largest jump (a step whose rotation change exceeds
    jump_factor x the sweep's median step change and jump_floor_deg); (ii) hysteresis = block angle at zero load on the way down less on
    the way up, frictionless and with Coulomb friction at mu low and mu high: tube mouths at every level, M_f,i = mu_t sum_g T_g |lev_g,i|
    (kappa_i + |th_i|), kappa_i = half the standing angle between the disc normals on each side of the level (the cable's standing wrap
    at that level's mouths, levels.json; 0 below L5/S1), and for B the pivot, M_f,i = mu_p N r_p f_zone (job 5's pivot); friction
    moments lagged one step; per step an active set: a stuck level is locked at its last angle while |lock moment| <= M_f, a slipping level
    takes the friction moment against its motion and sticks again if it would reverse (one level changed per iteration, the largest
    violation first); (iii) tangent stiffness (LSJ moment per degree of block rotation) at zero load with both pairs taut, and the least
    tangent with exactly one bend group slack, and their ratio; (iv) block rotation over the +M..-M half. K is solved with its stepped
    pulley and rigid loop as in the second pass; its sprung take-up band is column.json's (analytic), quoted beside it.
 J3 Squeeze against the reversal bound. For each flexion bound in r2.leadcheck.reversal_bounds_nm, every trunk mode's walking p95 flexion
    profile scaled to the bound at the LSJ, both signs; the lateral case is each mode's own p95 ('mode') or every mode's lateral profile
    scaled to hold_pitch's p95 value ('hold_pitch'). G2 as written (every bend tendon taut in every case) is sized by column.py's grid
    bisection (size_g2's rule) on the unsealed column, and the sealed column's sizing is reported beside it. At the sized preload: column.py's
    eval_point (holds, side holds, walking p95), the sealed walking nod, print gate, cable factors. D_keyed's disc set is re-chosen at
    the sized squeeze by the second pass's declared rule (choose_keyed, with walk tilts), then sized again, until the set repeats (at most
    4 rounds) with the tilt scale x1 (real discs: the second pass's chosen x4 point is not a disc that exists, so a re-chosen real set
    is evaluated at x1; the 85.8 row therefore does not reproduce the second pass's D_keyed design point). Gates other than print: G1, G3 static per family (below); G4:
    B with job 5's pivot fit, D and K pass (second pass); G5: cables (x1.12 >= 4), D disc strain (static, 0.16 Hz, 0.32 Hz), B pivot
    pressure (POM long-term [design] at standing, short-term / 1.5 at peak). break_even_bound_nm = the largest bound on the list at which
    every gate but the print gate passes; `limited_by` = what fails at the next bound.
 J4 Metal centre path (`core`). Per vertebra T10..L5 a 6061 tube (r2.leadcheck.core.tubes_mm) between two 3 mm end plates; S1 and the
    block end on metal [design, core.s1_end]. Axial compliance per level = joint + tube L / (E A), L = level pitch - disc space - 2 plates;
    the print leaves the squeeze path. Tube: stress N / A, Euler P_cr = pi^2 E I / L^2 (pinned ends, conservative), margin on yield.
    Plate: annular plate, inner edge simply supported on the tube's outside radius, outer edge free, uniform pressure over the annulus:
    the case 'outer edge free, inner edge simply supported, uniform pressure' of Roark's Table 11.2 (case number not checked: recalled,
    unsourced), solved here from the axisymmetric Kirchhoff general solution; and a conservative cantilever-ring strip (no hoop
    stiffness): root moment per unit length q [(a^3 - b^3)/3 - b (a^2 - b^2)/2] / b. D: outer radius = the disc's larger semi-axis,
    q = N / disc area; B: outer radius = the cup rim, q = N / projected cup area, plus the ring's full-range moment as a cos-distributed
    line load M / (pi r_m^2) at the ring's mean radius on the strip. Walls: print left to the canal (centre_passage clear diameter less
    the tube), to the sides (mid-section width) and to the front, flagged under wall_flag_mm. Mass: tubes and plates less the print the
    larger bore removes. Remaining print loads: tendon kinks at the tube mouths (standing wrap kappa plus the lever taper over the pitch,
    at the preload and at the peak tensions), stop and strap forces (the second pass's design rows) on stop_pad_area_mm2 [design].
 J5 Custom pivot (`B_custom`). Sphere radius r_p centred at the disc centre; bore r_b = 7 mm on both parts. Cup zone from polar angle
    beta_b = asin(r_b / r_p) (from the downward axis) to the rim beta_c; the dome's spherical face runs to beta_d = beta_c + alpha (alpha =
    the tilt need) and no further than the equator (beta_d <= 90 deg), so beta_c = 90 deg - alpha [design: the largest rim that keeps
    full contact to the level's need]. Tilt need: pre-tilted cup, hypot((flex + ext) / 2, side) (as the catalogue check); the need without
    pre-tilt is reported. Projected contact area pi (r_rim^2 - r_b^2) upright, and pi r_p^2 (sin^2 beta_c - sin^2(beta_b + alpha)) at full
    tilt (the band the dome's bore uncovers taken off all round: conservative). Pressure = squeeze / area. Friction moment upper bound
    mu r_p (integral of p dA) = mu N r_p f_zone, f_zone = 2 (cos beta_b - cos beta_c) / (sin^2 beta_c - sin^2 beta_b). Fit: 2 r_p + 2 x 4 mm
    wall inside the inscribed circle (the catalogue rule) and 2 r_p + 2 mm inside the disc footprint's smaller axis (ring room). Choice
    (declared): the smallest r_p that passes fit and both pressure checks at every level at the B design point; if none, the r_p with the
    least largest ratio over (standing / long-term, peak / short-term x 1.5, fit need / room), flagged least-bad.
 J6 Carried columns. Floor on every rule below (revised after Joe's ruling 2, joe-review-of-round-1.md section 1.2: the bend tendons are
    preloaded, so no group may idle at zero): every tendon group (back, front, each side) carries at least r2.leadcheck.min_group_preload_n
    = 300 N standing [design: the side-preload grid step]; a grid point below the floor in any group is never chosen, and a G2 sizing that
    lands below it is replaced by the least grid point at or above its squeeze that meets the floor and the same G2 set.
    L1 D_keyed_core: keyed discs (tilt scale x1: real discs), taper 1, core 16 x 13; the disc set by choose_keyed at the
    sized squeeze (fixed point as J3); preload = the least standing squeeze on column.py's grid meeting the floor, G2 at the hold_pitch p95
    bound AND both nod bars (governing <= 3.0 deg upright and mid; walking p95 <= 1.0 deg both unsealed, as the Promising bar is written, and
    with T9/10..L2/3 sealed, as the design walks); if no grid point meets the nod bars, the floor and G2 at hold_pitch p95 alone, flagged.
    L2 B_custom_core: B_custom (J5's r_p) + ring T_full 1200 + core; preload = the least standing squeeze on the grid that meets the floor,
    whose J2 dead band is zero (walking nod mode p95 and the 142.7 reference, both axes, sealed and unsealed) and which meets both nod bars;
    the pivot radius is then re-chosen by J5's declared rule at this column's own standing and estimated peak squeeze (column.py
    quick_peak), and the search repeated until r_p repeats (at most 3 rounds); also at G2 for hold_pitch p95 and for the p95 set (85.8),
    each with the floor. Both also at the p95 (85.8) sizing. Each with every number the spec needs, retention, gates G1..G5 and `fails`.
    B_custom_core also reports, for every r_p on J5's list, the pivot pressure at its own standing and peak squeeze (standing over the
    upright projected area, peak over the full-tilt area, as J5) and the fit need with the cup seated in the aluminium end plate behind a
    metal rim of pivot_custom.metal_rim_mm = 1.5 mm [design] in place of the 4 mm printed wall (need 2 r_p + 2 x 1.5 against the
    inscribed circle); neither enters J5's choice.
    G2 on a carried column (revised after Athena's review 1, C14): the gate's pass flag is G2 as written, no bend tendon slack in any
    reversal case of the p95 set (85.8 N m fe), checked at the carried preload; the hold_pitch p95 reading and, at the main point, the
    zero-dead-band reading (J2) are reported beside it and do not set the flag. J3 rows keep G2 = sized at their own bound.
 Static gates (no computation here): G1 in house: D_keyed discs cast at room temperature in printed moulds, tubes bought and cut, plates and
    B_custom's dome and cup milled on the DMC2 Mini (waits on its qualification, adr-0022); K's 17-4 crown needs the H900 heat treatment
    (round 1's route, not rechecked). G3: no bonded joint in D_keyed (keyed), B_custom (loose dome and cup) or K (glue only on the grease
    side of a loose cover).
"""
from __future__ import annotations

import argparse
import json
import math
import os
from pathlib import Path

import numpy as np

import column as C
import spinelib as sl

TG = sl.targets()
R2 = TG["r2"]
LC = R2["leadcheck"]
SW = LC["sweep"]
FR = LC["friction"]
CORE = LC["core"]
PIV = LC["pivot_custom"]
AL = CORE["al_6061_t6"]
POM = PIV["pom"]
GATES = R2["gates"]


def deg(x):
    return math.degrees(x)


# ================================================================================================================ family reconstruction

_CACHE = {}


def column_json():
    if "col" not in _CACHE:
        _CACHE["col"] = sl.load_json(sl.DATA / "column.json")
    return _CACHE["col"]


def lvls_():
    if "lvls" not in _CACHE:
        _CACHE["lvls"] = sl.levels(R2["first_moving_level"])
    return _CACHE["lvls"]


def keyed_sel(rows, lvls, share_error=None, rule=None):
    """A keyed disc set rebuilt from column.json's disc rows (hardness, footprint scale, pocket) with column.py's disc_option."""
    discs = [C.disc_option(lv, r["hardness"], r["footprint_scale"], r["pocket_each_side_mm"], "keyed", R2["sheaf_hole_mm"]) for lv, r in zip(lvls, rows)]
    return {"discs": discs, "share_error": share_error, "closure_squeeze_n": None, "faces": "keyed", "rule": rule or "rebuilt from column.json",
            "static_window_top_n": min(q["squeeze_at_static_limit_n"] for q in discs), "strict": False}


def layouts():
    lvls = lvls_()
    mat, r1, _ = C.variants(lvls)
    return mat, r1


def taper(lam):
    mat, _ = layouts()
    return C.taper_layouts(mat, [lam])[0]


def design_family(name):
    """(fd, layout, rho_p, preload) of a second-pass design point: D_keyed, B or K, from column.json's design_points."""
    key = ("design", name)
    if key in _CACHE:
        return _CACHE[key]
    col = column_json()
    lvls = lvls_()
    dp = col["design_points"][name]
    pre = dict(dp["preload"])
    if name == "K":
        _, r1 = layouts()
        fd = C.family("K", lvls, r1, {})
        pb, pf = C.paths([sl.rad(lv["flex_deg"]) for lv in lvls], fd["back"], fd["front"], np.array(fd["fe"]["c_pos"]), np.array(fd["fe"]["c_neg"]))
        out = (fd, r1, -pf / pb, pre)
    else:
        _, lname, sc = dp["design_from_sweep"].split("|")
        lay = taper(float(lname.split()[1]))
        if name == "D_keyed":
            det = dp["detail"]
            sel = keyed_sel(det["disc_checks"], lvls, det.get("discs_share_error"), det.get("discs_rule"))
            fd = C.family("D", lvls, lay, {"faces": "keyed", "kj_scale": float(sc[1:]), "sel": sel})
        else:
            fd = C.family("B", lvls, lay, {"t_full": float(sc.split()[1])})
        out = (fd, lay, lay["pulley_rho"], pre)
    _CACHE[key] = out
    return out


def sealed_mask(lvls):
    return np.array([lv["level"] in LC["walking_lock"]["sealed"] for lv in lvls], bool)


def analysis(fd, rho_p, sealed=False):
    lvls = lvls_()
    an = C.Analysis(lvls, fd, rho_p)
    if sealed:
        an.locked = sealed_mask(lvls)
    return an


# ================================================================================================================ geometry helpers

def level_normals():
    """Angle (rad) between consecutive level normals in levels.json, keyed by the upper level's name (standing curvature)."""
    if "normals" in _CACHE:
        return _CACHE["normals"]
    raw = sl.load_json(sl.LEVELS)["levels"]
    out = {}
    for a, b in zip(raw, raw[1:]):
        na, nb = np.array(a["disc"]["normal"], float), np.array(b["disc"]["normal"], float)
        na, nb = na / np.linalg.norm(na), nb / np.linalg.norm(nb)
        out[a["level"]] = (b["level"], math.acos(float(np.clip(na @ nb, -1.0, 1.0))))
    _CACHE["normals"] = out
    return out


def kappa(lvls):
    """Standing cable wrap at each level's mouths (rad): half the angle to the level above plus half the angle to the level below."""
    nm = level_normals()
    above = {v[0]: ang for v, ang in ((v, v[1]) for v in nm.values())}
    k = []
    for lv in lvls:
        up = above.get(lv["level"], 0.0)
        dn = nm[lv["level"]][1] if lv["level"] in nm else 0.0
        k.append(0.5 * (up + dn))
    return np.array(k)


def vertebra_curvature(lvls):
    """Standing angle (rad) between level i and level i + 1 (the vertebra between them), i = 0 .. n - 2."""
    nm = level_normals()
    return [nm[lv["level"]][1] for lv in lvls[:-1]]


def block_levers(lvls):
    """[design] gap-block levers (mm): front (anterior rim), back (spinous stop), side (transverse process, else width / 2 + 10)."""
    return ([lv["rim_ap"] for lv in lvls], [abs(lv["spinous_ap"]) for lv in lvls],
            [lv["transverse_ml"] or (lv["width"] / 2 + 10.0) for lv in lvls])


def unit_profile(an, mode, axis, bound="p95"):
    """Walking profile divided by its LSJ value: multiply by M (N m at the LSJ) x 1000 for N mm per level."""
    p = C.walk_profile(an.rev, mode, axis, bound, an.lvls)
    lsj = an.rev["modes"][mode]["reversal"][axis][bound]["lsj_range_nm"][1]
    return p / (1000.0 * lsj)


def lat_reference():
    """The first pass's governing side hold: (unit profile, LSJ value N m)."""
    lvls = lvls_()
    prof = np.array(max(C.lat_cases(lvls), key=lambda c: c[2][-1])[2], float)
    return prof / prof[-1], float(prof[-1])


# ================================================================================================================ J1 walking with the upper levels sealed

def lock_capacity(lvls, r, axis):
    """Per sealed level: can push-only gap blocks supply the lock moment with the joint in compression (|M| <= N e)?"""
    fr, bk, sd = block_levers(lvls)
    out = []
    for i, lv in enumerate(lvls):
        if not r["locked"][i]:
            continue
        m = float(r["lock"][i])
        if axis == "fe":
            e, side = (fr[i], "front block") if m > 0 else (bk[i], "back block")
        else:
            e, side = sd[i], ("right block" if m > 0 else "left block")
        cap = r["N"] * e
        out.append({"level": lv["level"], "lock_moment_nm": m / 1000, "block": side, "lever_mm": e, "capacity_nm": cap / 1000,
                    "held_by_push_blocks": abs(m) <= cap})
    return out


def j1_case(an, pre, axis, mode, bound, sgn):
    lvls = an.lvls
    col = an.models(pre)[axis]
    un = col.solve(np.zeros(an.n), 0.0)
    M = sgn * C.walk_profile(an.rev, mode, axis, bound, lvls)
    r = col.solve(M, 0.0, un["z"])
    lo, hi = col.lo, col.hi
    free = ~col.locked_mask
    on = [lv["level"] for i, lv in enumerate(lvls) if free[i] and (r["th"][i] <= lo[i] + 1e-9 or r["th"][i] >= hi[i] - 1e-9)]
    rec = {"case": f"{mode} {bound} {axis} {'+' if sgn > 0 else '-'}", "mode": mode, "bound": bound, "axis": axis, "sign": sgn,
           "nod_deg": deg(r["sum"] - un["sum"]), "nod_from_standing_deg": deg(r["sum"] - col.th0.sum()),
           "swing_deg": {lv["level"]: deg(r["th"][i] - un["th"][i]) for i, lv in enumerate(lvls) if free[i]},
           "levels_on_stops": on, "tensions_n": dict(zip(col.names, r["T"].tolist())), "squeeze_n": r["N"],
           "slack": [nm for nm, t in zip(col.names, r["T"]) if t <= 0], "residual": r["residual"]}
    if col.locked_mask.any():
        rec["locks"] = lock_capacity(lvls, r, axis)
    return rec


def job1_family(name):
    fd, lay, rho, pre = design_family(name)
    lvls = lvls_()
    an_u, an_s = analysis(fd, rho), analysis(fd, rho, sealed=True)
    cases = {"sealed": [], "unsealed": []}
    for cfg, an in (("sealed", an_s), ("unsealed", an_u)):
        for axis in ("fe", "lat"):
            for mode in R2["loads"]["walk_modes"]:
                for bound in ("p95", "max"):
                    for sgn in (1, -1):
                        cases[cfg].append(j1_case(an, pre, axis, mode, bound, sgn))

    def summ(rows, bound):
        rr = [r for r in rows if r["bound"] == bound]
        fe = [r for r in rr if r["axis"] == "fe"]
        la = [r for r in rr if r["axis"] == "lat"]
        out = {"largest_nod_fe_deg": max(abs(r["nod_deg"]) for r in fe), "largest_nod_side_deg": max(abs(r["nod_deg"]) for r in la),
               "largest_free_level_swing_deg": max(max(abs(v) for v in r["swing_deg"].values()) for r in rr),
               "largest_levels_on_stops": max(len(r["levels_on_stops"]) for r in rr),
               "cases_with_a_slack_tendon": [r["case"] for r in rr if r["slack"]], "least_squeeze_n": min(r["squeeze_n"] for r in rr)}
        lk = [x for r in rr for x in r.get("locks", [])]
        if lk:
            w = max(lk, key=lambda x: abs(x["lock_moment_nm"]))
            out["largest_lock_moment_nm"] = w["lock_moment_nm"]
            out["largest_lock_at"] = w["level"]
            out["locks_not_held_by_push_blocks"] = sorted({(x["level"], x["block"]) for x in lk if not x["held_by_push_blocks"]})
            out["least_block_margin"] = min(x["capacity_nm"] / abs(x["lock_moment_nm"]) for x in lk if abs(x["lock_moment_nm"]) > 1e-9)
        return out
    summary = {cfg: {b: summ(cases[cfg], b) for b in ("p95", "max")} for cfg in cases}
    hs = {"sealed": C.held_stiffness(an_s, pre), "unsealed": C.held_stiffness(an_u, pre)}
    sizing = {}
    for b, keys in C.bound_sets().items():
        rec = {}
        for cfg, an in (("sealed", an_s), ("unsealed", an_u)):
            p = C.size_g2(an, keys)
            rec[cfg] = None if p is None else {"preload": p, "standing_squeeze_n": C.squeeze_of(p)}
        su, ss = rec["unsealed"], rec["sealed"]
        rec["sealing_changes_it"] = (su is None) != (ss is None) or (su is not None and abs(su["standing_squeeze_n"] - ss["standing_squeeze_n"]) > 1e-6)
        sizing[b] = rec
    return {"preload": pre, "standing_squeeze_n": C.squeeze_of(pre), "summary": summary, "held_stiffness": hs, "g2_sizing": sizing,
            "cases": cases}


def free_ranges():
    """Round 1 C7's check: side-bend and forward ranges of the free levels against the gait's peak angles (reversal.json)."""
    lvls = lvls_()
    rev = sl.load_json(sl.DATA / "reversal.json")
    free = LC["walking_lock"]["free"]
    two = free[-2:]
    out = {"free_levels": free, "two_levels": two}
    for lab, names in (("three", free), ("two", two)):
        sel = [lv for lv in lvls if lv["level"] in names]
        out[lab] = {"side_each_way_deg": sum(lv["lb_deg"] for lv in sel), "forward_deg": sum(lv["flex_deg"] for lv in sel),
                    "back_deg": sum(lv["ext_deg"] for lv in sel)}
    gait = {}
    for m, v in sorted(rev["modes"].items()):
        pa = v["peak_angle_deg"]
        gait[m] = {"side_bend_lsj_p95_deg": pa["side_bend_lsj"]["p95"], "side_bend_lsj_max_deg": pa["side_bend_lsj"]["max"],
                   "flexion_lsj_p95_deg": pa["flexion_lsj"]["p95"], "flexion_lsj_max_deg": pa["flexion_lsj"]["max"]}
    out["gait_peaks"] = gait
    need = max(g["side_bend_lsj_p95_deg"] for g in gait.values())
    out["side_p95_need_deg"] = need
    out["three_cover_side_p95"] = out["three"]["side_each_way_deg"] >= need
    out["two_cover_side_p95"] = out["two"]["side_each_way_deg"] >= need
    out["note"] = ("flexion_lsj is the gait model's lumbosacral flexion angle peak (reversal.json peak_angle_deg); it may include a standing lean, "
                   "so the forward range comparison is indicative only")
    return out


# ================================================================================================================ J2 lost motion at a reversal

def load_path(S):
    """0 -> +1 -> -1 -> +1 in steps of 1 / (S / 2): the first quarter has S / 2 steps, each half S."""
    h = S // 2
    up0 = [i / h for i in range(h + 1)]
    down = [1 - i / h for i in range(1, S + 1)]
    up = [-1 + i / h for i in range(1, S + 1)]
    return up0 + down + up, len(up0) - 1, len(up0) - 1 + S


def friction_moments(col, r, mu_t, kap, piv):
    mf = mu_t * (r["T"] @ np.abs(col.lev)) * (kap + np.abs(r["th"]))
    if piv is not None:
        mf = mf + piv[0] * r["N"] * piv[1]
    return mf


def fric_step(col, M, th_prev, z_prev, mf, maxit):
    """One quasi-static step with Coulomb friction at every free level (active set, one change per iteration)."""
    n = col.n
    free = ~col.locked_mask
    d = np.zeros(n)
    r = None
    for it in range(maxit):
        lock = np.where((d == 0) & free, th_prev, np.nan)
        r = col.solve(M - d * mf, 0.0, z_prev, lock=lock)
        worst, idx, newd = 0.0, None, None
        for i in range(n):
            if not free[i]:
                continue
            if d[i] == 0:
                L = r["lock"][i]
                v = abs(L) - mf[i]
                if v > 1e-9 * (1 + mf[i]) and v > worst:
                    worst, idx, newd = v, i, np.sign(L)
            else:
                v = -d[i] * (r["th"][i] - th_prev[i])
                if v > 1e-12 and v * 1e6 > worst:
                    worst, idx, newd = v * 1e6, i, 0.0
        if idx is None:
            return r, it, True
        d[idx] = newd
    return r, maxit, False


def sweep(col, unit, M, S, fric=None):
    """Quasi-static sweep; unit (N mm per N m at the LSJ) x M. fric = (mu_t, kappa, pivot or None). Returns per-step records
    (lambda, block angle, [back or left, front or right] tensions, squeeze, residual, state z)."""
    lam, i_dn0, i_up0 = load_path(S)
    n = col.n
    r = col.solve(np.zeros(n), 0.0)
    z, th = r["z"], r["th"]
    mf = friction_moments(col, r, fric[0], fric[1], fric[2]) if fric else None
    out = []
    unconverged = 0
    for l in lam:
        Mv = l * M * 1000.0 * unit
        if fric is None:
            r = col.solve(Mv, 0.0, z)
        else:
            r, it, ok = fric_step(col, Mv, th, z, mf, FR["max_iterations"])
            unconverged += 0 if ok else 1
            mf = friction_moments(col, r, fric[0], fric[1], fric[2])
        z, th = r["z"], r["th"]
        out.append((l, r["sum"], r["T"][:2].copy(), r["N"], r["residual"], z.copy()))
    return out, i_dn0, i_up0, unconverged


def refine_jump(col, unit, M, rec_a, rec_b, k):
    """Largest single-substep rotation when the step from rec_a to rec_b is split into k substeps (frictionless, from rec_a's state)."""
    z = rec_a[5]
    s_prev = rec_a[1]
    best = 0.0
    for j in range(1, k + 1):
        l = rec_a[0] + (rec_b[0] - rec_a[0]) * j / k
        r = col.solve(l * M * 1000.0 * unit, 0.0, z)
        z = r["z"]
        best = max(best, abs(r["sum"] - s_prev))
        s_prev = r["sum"]
    return best


def tangent(col, unit, M, lam0, z0, d):
    """LSJ moment per degree of block rotation by a central difference of +/- d (fraction of M) about lambda0; the slack state of the two
    bend groups at both ends."""
    a = col.solve((lam0 - d) * M * 1000.0 * unit, 0.0, z0)
    b = col.solve((lam0 + d) * M * 1000.0 * unit, 0.0, z0)
    ds = abs(b["sum"] - a["sum"])
    k = (2 * d * M) / deg(ds) if ds > 1e-15 else None
    return k, (a["T"][:2] <= 0), (b["T"][:2] <= 0)


def sweep_metrics(recs, i_dn0, i_up0, M, S, col=None, unit=None):
    """Rule J2 (i) to (iv). A step is a candidate jump when its rotation change exceeds jump_factor x the median step change and
    jump_floor_deg; a candidate is a JUMP only if, split into jump_factor substeps, one substep carries more than half of it (a smooth
    softening, such as a tendon going slack, spreads evenly over the substeps); the jump size is that substep's rotation. Tangents by
    central differences (2 % of M) at zero load and at the ends of the swing (frictionless only, col given)."""
    lam = [x[0] for x in recs]
    s = np.array([x[1] for x in recs])
    T = np.array([x[2] for x in recs])
    slack = T <= 0
    both = slack.all(axis=1)
    ds = np.abs(np.diff(s))
    med = float(np.median(ds[ds > 0])) if np.any(ds > 0) else 0.0
    jump_lim = max(SW["jump_factor"] * med, math.radians(SW["jump_floor_deg"]))
    cands = [k for k in range(len(ds)) if ds[k] > jump_lim]
    jumps = []
    if col is not None:
        kf = int(SW["jump_factor"])
        for k in cands:
            sub = refine_jump(col, unit, M, recs[k], recs[k + 1], kf)
            if sub > 0.5 * ds[k]:
                jumps.append(float(sub))
    run, best = 0.0, 0.0
    for k in range(len(ds)):
        if both[k] and both[k + 1]:
            run += ds[k]
            best = max(best, run)
        else:
            run = 0.0
    h = S // 2
    i_top, i_bot = h, h + S                              # lambda = +1 at the end of the first quarter; -1 at the end of the down half
    out = {"dead_band_deg": deg(max(best, max(jumps) if jumps else 0.0)), "both_slack_rotation_deg": deg(best),
           "largest_jump_deg": deg(max(jumps)) if jumps else 0.0, "jump_candidates": len(cands), "jumps_confirmed": len(jumps),
           "steps_with_both_slack": int(both.sum()),
           "hysteresis_at_zero_deg": abs(deg(s[i_dn0 + h] - s[i_up0 + h])),
           "rotation_plus_to_minus_deg": abs(deg(s[i_top] - s[i_bot]))}
    first = [abs(l) * M for l, sl_ in zip(lam, slack) if sl_.any()]
    out["first_slack_at_nm"] = min(first) if first else None
    out["largest_residual"] = max(x[4] for x in recs)
    if col is None:
        return out
    k0, a0, b0 = tangent(col, unit, M, 0.0, recs[2 * h][5], 0.02)
    out["k_taut_nm_per_deg"] = k0 if (not a0.any() and not b0.any()) else None
    out["k_at_zero_nm_per_deg"] = k0
    out["slack_at_zero"] = bool(a0.any() or b0.any())
    ks = []
    for idx, l0 in ((i_top, 1.0), (i_bot, -1.0)):
        k1, a1, b1 = tangent(col, unit, M, l0, recs[idx][5], 0.02)
        if k1 is not None and a1.any() and b1.any() and not a1.all() and not b1.all():
            ks.append(k1)
    out["k_one_slack_nm_per_deg"] = min(ks) if ks else None
    out["stiffness_ratio_slack_over_taut"] = (out["k_one_slack_nm_per_deg"] / out["k_taut_nm_per_deg"]
                                              if ks and out["k_taut_nm_per_deg"] else None)
    return out


def pivot_friction_params(name):
    """(mu low, mu high) pivot terms for family B: (mu, r_p x f_zone) from job 5's chosen pivot; None for D and K."""
    if not name.startswith("B"):
        return None, None
    j5 = job5()
    ch = j5["chosen_r_p_mm"]
    rp = j5["options"][f"{ch:g}"]
    fz = max(r["f_zone"] for r in rp["levels"])
    return (FR["pivot_pom_mu"][0], ch * fz), (FR["pivot_pom_mu"][1], ch * fz)


def j2_worker(item):
    """One (family, front, side, axis, load, configuration): frictionless sweep and the two friction sweeps."""
    name, tf0, ts0, axis, lab, sealed, friction = item
    fd, lay, rho, _ = family_any(name)
    lvls = lvls_()
    an = analysis(fd, rho, sealed)
    pre = C.preload_set(lvls, fd, tf0, ts0)
    col = an.models(pre)[axis]
    if lab == "reference":
        if axis == "fe":
            unit, M = unit_profile(an, an.walk_nod_mode, "fe"), SW["reference_bound_nm"]
        else:
            unit, M = lat_reference()
    else:
        unit = unit_profile(an, lab, axis)
        M = an.rev["modes"][lab]["reversal"][axis]["p95"]["lsj_range_nm"][1]
    S = SW["steps_per_half"]
    recs, a, b, _ = sweep(col, unit, M, S)
    out = {"family": name, "front": tf0, "side": ts0, "back": pre["back"], "standing_squeeze_n": C.squeeze_of(pre), "axis": axis, "load": lab,
           "M_nm": M, "configuration": "sealed" if sealed else "unsealed", **sweep_metrics(recs, a, b, M, S, col, unit)}
    if friction:
        kap = kappa(lvls)
        lo, hi = pivot_friction_params(name)
        for tag, mu_t, pv in (("low", FR["tube_mouth_mu"][0], lo), ("high", FR["tube_mouth_mu"][1], hi)):
            rr, a, b, unc = sweep(col, unit, M, S, (mu_t, kap, pv))
            m = sweep_metrics(rr, a, b, M, S)
            out[f"friction_{tag}"] = {"hysteresis_at_zero_deg": m["hysteresis_at_zero_deg"], "dead_band_deg": m["dead_band_deg"],
                                      "rotation_plus_to_minus_deg": m["rotation_plus_to_minus_deg"], "mu_tube": mu_t,
                                      "mu_pivot": None if pv is None else pv[0], "unconverged_steps": unc}
    return out


def j2_items(names, fronts, sides, friction_loads=("reference",)):
    items = []
    modes = R2["loads"]["walk_modes"]
    for name in names:
        for tf0 in fronts:
            for ts0 in sides:
                for axis in ("fe", "lat"):
                    for lab in list(modes) + ["reference"]:
                        for sealed in (False, True):
                            fr = lab in friction_loads or lab == walk_nod_mode()
                            items.append((name, tf0, ts0, axis, lab, sealed, fr))
    return items


def walk_nod_mode():
    rev = sl.load_json(sl.DATA / "reversal.json")
    modes = R2["loads"]["walk_modes"]
    return max(modes, key=lambda m: rev["modes"][m]["reversal"]["fe"]["p95"]["lsj_range_nm"][1])


def j2_summary(rows):
    """Per family: dead band and hysteresis against the front preload (side 600, walking nod mode and reference, unsealed and sealed)."""
    out = {}
    for name in sorted({r["family"] for r in rows}):
        fam = [r for r in rows if r["family"] == name]
        tab = []
        for tf0 in SW["front_preloads_n"]:
            for ts0 in SW["side_preloads_n"]:
                sel = [r for r in fam if r["front"] == tf0 and r["side"] == ts0]
                fr = [r for r in sel if "friction_low" in r]
                tab.append({"front": tf0, "side": ts0, "back": sel[0]["back"], "standing_squeeze_n": sel[0]["standing_squeeze_n"],
                            "dead_band_deg_max": max(r["dead_band_deg"] for r in sel),
                            "dead_band_fe_deg": max(r["dead_band_deg"] for r in sel if r["axis"] == "fe"),
                            "dead_band_side_deg": max(r["dead_band_deg"] for r in sel if r["axis"] == "lat"),
                            "dead_band_walk_p95_deg": max(r["dead_band_deg"] for r in sel if r["load"] != "reference"),
                            "dead_band_reference_deg": max(r["dead_band_deg"] for r in sel if r["load"] == "reference"),
                            "both_slack_rotation_deg_max": max(r["both_slack_rotation_deg"] for r in sel),
                            "jumps_confirmed": sum(r["jumps_confirmed"] for r in sel), "jump_candidates": sum(r["jump_candidates"] for r in sel),
                            "rotation_walk_nod_mode_fe_deg": max(r["rotation_plus_to_minus_deg"] for r in sel if r["axis"] == "fe" and r["load"] == walk_nod_mode()),
                            "k_at_zero_fe_nm_per_deg_min": min([r["k_at_zero_nm_per_deg"] for r in sel if r["axis"] == "fe" and r.get("k_at_zero_nm_per_deg")] or [0.0]),
                            "slack_at_zero_any": any(r.get("slack_at_zero") for r in sel),
                            "hysteresis_frictionless_deg_max": max(abs(r["hysteresis_at_zero_deg"]) for r in sel),
                            "hysteresis_low_deg_max": max(abs(r["friction_low"]["hysteresis_at_zero_deg"]) for r in fr) if fr else None,
                            "hysteresis_high_deg_max": max(abs(r["friction_high"]["hysteresis_at_zero_deg"]) for r in fr) if fr else None,
                            "hysteresis_high_fe_deg": max([abs(r["friction_high"]["hysteresis_at_zero_deg"]) for r in fr if r["axis"] == "fe"] or [0.0]),
                            "hysteresis_high_side_deg": max([abs(r["friction_high"]["hysteresis_at_zero_deg"]) for r in fr if r["axis"] == "lat"] or [0.0]),
                            "k_taut_fe_nm_per_deg_min": min([r["k_taut_nm_per_deg"] for r in sel if r["axis"] == "fe" and r["k_taut_nm_per_deg"]] or [0.0]),
                            "stiffness_ratio_fe_min": min([r["stiffness_ratio_slack_over_taut"] for r in sel if r["axis"] == "fe" and r["stiffness_ratio_slack_over_taut"]] or [1.0]),
                            "stiffness_ratio_side_min": min([r["stiffness_ratio_slack_over_taut"] for r in sel if r["axis"] == "lat" and r["stiffness_ratio_slack_over_taut"]] or [1.0]),
                            "rotation_plus_to_minus_fe_deg_max": max(r["rotation_plus_to_minus_deg"] for r in sel if r["axis"] == "fe"),
                            "unconverged_friction_steps": sum(r[f"friction_{t}"]["unconverged_steps"] for r in fr for t in ("low", "high"))})
        pos = [t for t in tab if t["front"] > 0]
        out[name] = {"table": tab, "dead_band_zero_at_every_positive_front_preload": all(t["dead_band_deg_max"] < 1e-6 for t in pos),
                     "walk_p95_dead_band_zero_at_every_positive_front_preload": all(t["dead_band_walk_p95_deg"] < 1e-6 for t in pos),
                     "largest_walk_p95_dead_band_deg": max(t["dead_band_walk_p95_deg"] for t in tab),
                     "largest_dead_band_positive_front_deg": max(t["dead_band_deg_max"] for t in pos),
                     "largest_dead_band_zero_front_deg": max(t["dead_band_deg_max"] for t in tab if t["front"] == 0)}
    return out


# ================================================================================================================ J5 custom pivot (before J2, which uses it)

def tilt_need(lv):
    pre = math.hypot((lv["flex_deg"] + lv["ext_deg"]) / 2, lv["lb_deg"])
    raw = max(math.hypot(lv["flex_deg"], lv["lb_deg"]), math.hypot(lv["ext_deg"], lv["lb_deg"]))
    return pre, raw, (lv["flex_deg"] - lv["ext_deg"]) / 2


def pivot_level(lv, rp, n_st, n_pk, bs, ring_k, t_full_moment):
    rb = PIV["bore_mm"] / 2
    a_need, a_raw, pre_tilt = tilt_need(lv)
    al = math.radians(a_need)
    bb = math.asin(min(rb / rp, 1.0))
    bc = math.pi / 2 - al
    rec = {"level": lv["level"], "tilt_need_pretilted_deg": a_need, "tilt_need_without_pretilt_deg": a_raw, "pre_tilt_deg": pre_tilt,
           "beta_bore_deg": deg(bb), "beta_rim_deg": deg(bc)}
    if bc <= bb:
        rec.update({"zone": False, "fails": ["no contact zone: the rim would sit inside the bore"]})
        return rec
    r_rim = rp * math.sin(bc)
    a_up = math.pi * (r_rim ** 2 - rb ** 2)
    a_tilt = math.pi * rp ** 2 * max(math.sin(bc) ** 2 - math.sin(min(bb + al, bc)) ** 2, 0.0)
    fz = 2 * (math.cos(bb) - math.cos(bc)) / (math.sin(bc) ** 2 - math.sin(bb) ** 2)
    t = lv["t_mean"]
    z_bore = rp * math.cos(bb)
    room_fp = 2 * (min(lv["half_ant"], lv["half_post"]) - 1.0)
    need_fit = 2 * rp + 2 * R2["fit"]["pivot_wall_mm"]
    need_rim = 2 * rp + 2 * PIV["metal_rim_mm"]
    lt, st = POM["long_term_mpa"], POM["compressive_short_mpa"] / R2["print_gate"]["short_term_factor"]
    rec.update({"zone": True, "r_rim_mm": r_rim, "projected_area_mm2": a_up, "projected_area_full_tilt_mm2": a_tilt,
                "pressure_standing_mpa": n_st / a_up, "pressure_peak_mpa": n_pk / a_tilt if a_tilt > 0 else None,
                "pom_long_term_mpa": lt, "pom_short_over_1_5_mpa": st,
                "tilt_before_rim_deg": 90.0 - deg(bc), "tilt_before_bore_edge_reaches_rim_deg": deg(bc - bb),
                "f_zone": fz, "dome_height_mm": t / 2 + z_bore, "cup_recess_below_endplate_mm": max(z_bore + PIV["cup_t_mm"] - t / 2, 0.0),
                "inscribed_mm": bs["inscribed_mm"], "needs_mm": need_fit, "fits_inscribed": need_fit <= bs["inscribed_mm"],
                "needs_metal_rim_mm": need_rim, "fits_inscribed_metal_rim": need_rim <= bs["inscribed_mm"],
                "margin_metal_rim_mm": bs["inscribed_mm"] - need_rim,
                "footprint_room_mm": room_fp, "fits_footprint_with_ring": 2 * rp + 2.0 <= room_fp,
                "ring_radial_room_mm": room_fp / 2 - rp - 1.0})
    rec["standing_ok"] = rec["pressure_standing_mpa"] <= lt
    rec["peak_ok"] = rec["pressure_peak_mpa"] is not None and rec["pressure_peak_mpa"] <= st
    fric = {}
    for mu in FR["pivot_pom_mu"]:
        mf = mu * n_st * rp * fz
        per = {}
        for tf, kk in ring_k.items():
            per[tf] = {"over_ring_moment_full": {d: mf / (kk[d] * t_full_moment[d]) for d in kk},
                       "stick_band_deg": {d: deg(mf / kk[d]) for d in kk}}
        fric[f"{mu:g}"] = {"friction_nm": mf / 1000, "by_t_full": per}
    rec["friction"] = fric
    rec["fails"] = [k for k, v in (("fit inscribed", rec["fits_inscribed"]), ("ring room", rec["fits_footprint_with_ring"]),
                                    ("standing pressure", rec["standing_ok"]), ("peak pressure", rec["peak_ok"])) if not v]
    rec["worst_ratio"] = max(rec["pressure_standing_mpa"] / lt, (rec["pressure_peak_mpa"] or 1e9) / st, need_fit / bs["inscribed_mm"])
    return rec


def job5():
    if "job5" in _CACHE:
        return _CACHE["job5"]
    dp = column_json()["design_points"]["B"]
    out = pivot_options(dp["standing_squeeze_n"], dp["peak_squeeze_n"])
    _CACHE["job5"] = out
    return out


def pivot_options(n_st, n_pk):
    """Job 5 at one (standing, peak) squeeze: every r_p, and the declared choice."""
    lvls = lvls_()
    bs = sl.body_sections()
    lay = taper(1.0)
    ring_k = {}
    for tf in R2["sweep"]["b_t_full_n"]:
        fd = C.family("B", lvls, lay, {"t_full": tf})
        ring_k[f"{tf:g}"] = fd["ring"]
    opts = {}
    for rp in PIV["r_p_mm"]:
        rows = []
        for i, lv in enumerate(lvls):
            kk = {tf: {"forward": float(r["k_forward"][i]), "back": float(r["k_back"][i]), "side": float(r["k_side"][i])} for tf, r in ring_k.items()}
            fm = {"forward": sl.rad(lv["flex_deg"]), "back": sl.rad(lv["ext_deg"]), "side": sl.rad(lv["lb_deg"])}
            rows.append(pivot_level(lv, rp, n_st, n_pk, bs[lv["level"]], kk, fm))
        passes = all(r["zone"] and not r["fails"] for r in rows)
        opts[f"{rp:g}"] = {"r_p_mm": rp, "levels": rows, "passes_every_level": passes,
                           "levels_failing": {r["level"]: r["fails"] for r in rows if r["fails"]},
                           "worst_ratio": max(r.get("worst_ratio", 1e9) for r in rows),
                           "largest_standing_pressure_mpa": max(r.get("pressure_standing_mpa", 0.0) for r in rows),
                           "largest_peak_pressure_mpa": max((r.get("pressure_peak_mpa") or 0.0) for r in rows),
                           "levels_fitting_metal_rim": [r["level"] for r in rows if r.get("fits_inscribed_metal_rim")],
                           "least_margin_metal_rim_mm": min((r["margin_metal_rim_mm"] for r in rows if r["zone"]), default=None)}
    ok = [rp for rp in PIV["r_p_mm"] if opts[f"{rp:g}"]["passes_every_level"]]
    if ok:
        ch, flag = min(ok), "passes every level"
    else:
        ch = min(PIV["r_p_mm"], key=lambda rp: (round(opts[f"{rp:g}"]["worst_ratio"], 9), rp))
        flag = "least-bad: no radius passes fit and both pressure checks at every level"
    out = {"n_standing": n_st, "n_peak": n_pk, "options": opts, "chosen_r_p_mm": ch, "chosen_flag": flag,
           "rule": "smallest r_p passing fit and both pressure checks at every level; else the least largest ratio (standing / long-term, "
                   "peak / (short-term / 1.5), fit need / inscribed)",
           "untested": ("The pivot's life and rating are untested: POM's long-term limit here is [design, unsourced]; no wear rate, creep law or "
                        "fatigue figure is sourced for a POM cup under a sliding aluminium dome at tens of MPa. A rig must measure: creep of the cup "
                        "(height loss) under the standing squeeze for at least 10^3 h, friction against squeeze and sliding speed (stick-slip), wear "
                        "depth after a walking-duty cycle count, and the cup's short-term crush load.")}
    return out


# ================================================================================================================ J4 core

def lower_vertebra(level):
    """'T9/10' -> 'T10', 'T12/L1' -> 'L1', 'L4/5' -> 'L5'."""
    up, lo = level.split("/")
    return lo if not lo.isdigit() else up.rstrip("0123456789") + lo


def core_tube_lengths(lvls):
    out = []
    for i in range(len(lvls) - 1):
        out.append(C.pitch(lvls, i) - lvls[i]["t_mean"] - 2 * CORE["plate_t_mm"])
    return out


def core_fd(fd, kind, tube, rp=None):
    """Family data with the squeeze through the metal centre path: axial compliance = joint + tube; print out of the path."""
    lvls = lvls_()
    od, idd = tube
    a_t = math.pi / 4 * (od * od - idd * idd)
    lt = core_tube_lengths(lvls) + [0.0]
    tube_c = [L / (AL["e_mpa"] * a_t) for L in lt]
    if kind == "D":
        joint = [1.0 / q["k_axial"] for q in fd["discs"]["discs"]]
    else:
        rb = PIV["bore_mm"] / 2
        joint = []
        for lv in lvls:
            a_need = math.radians(tilt_need(lv)[0])
            r_rim = rp * math.cos(a_need)
            joint.append(PIV["cup_t_mm"] / (POM["e_mpa"] * math.pi * (r_rim ** 2 - rb ** 2)))
    out = dict(fd)
    out["axial_c1"] = [j + t for j, t in zip(joint, tube_c)]
    out["print_compliance"] = [0.0] * len(lvls)
    out["core"] = None
    out["core_tube"] = {"od_mm": od, "id_mm": idd, "lengths_mm": lt, "joint_compliance": joint, "tube_compliance": tube_c}
    return out


def kirchhoff_annular(q, a, b, t, E, nu):
    """Annular plate, inner edge (radius b) simply supported, outer edge (a) free, uniform pressure q over b..a: max |stress| (MPa) and the
    outer edge's deflection relative to the support (mm). Axisymmetric Kirchhoff: w = q r^4 / 64D + A + B ln r + C r^2 + E r^2 ln r."""
    D = E * t ** 3 / (12 * (1 - nu * nu))
    Ec = -q * a * a / (8 * D)                                  # Q_r(a) = -q a / 2 - 4 D E / a = 0

    def w1(r, B, Cc):
        return q * r ** 3 / (16 * D) + B / r + 2 * Cc * r + Ec * (2 * r * math.log(r) + r)

    def w2(r, B, Cc):
        return 3 * q * r * r / (16 * D) - B / (r * r) + 2 * Cc + Ec * (2 * math.log(r) + 3)

    def mr_coef(r):                                            # M_r = -D (w'' + nu w' / r), linear in (B, C)
        base = -D * (3 * q * r * r / (16 * D) + Ec * (2 * math.log(r) + 3) + nu * (q * r * r / (16 * D) + Ec * (2 * math.log(r) + 1)))
        cb = -D * (-1 / (r * r) + nu / (r * r))
        cc = -D * (2 + 2 * nu)
        return base, cb, cc
    ba, bba, bca = mr_coef(a)
    bb_, bbb, bcb = mr_coef(b)
    A = np.array([[bba, bca], [bbb, bcb]])
    B, Cc = np.linalg.solve(A, -np.array([ba, bb_]))
    smax = 0.0
    for k in range(201):
        r = b + (a - b) * k / 200
        mr = -D * (w2(r, B, Cc) + nu * w1(r, B, Cc) / r)
        mt = -D * (w1(r, B, Cc) / r + nu * w2(r, B, Cc))
        smax = max(smax, 6 * max(abs(mr), abs(mt)) / t ** 2)

    def w(r):
        return q * r ** 4 / (64 * D) + B * math.log(r) + Cc * r * r + Ec * r * r * math.log(r)
    return smax, abs(w(a) - w(b))


def strip_root_moment(q, a, b):
    return q * ((a ** 3 - b ** 3) / 3 - b * (a * a - b * b) / 2) / b


def core_checks(kind, tube, n_st, n_pk, disc_rows=None, rp=None, ring_moment_nm=None):
    """Per vertebra (tube) and per level (plates) at the standing and peak squeeze; walls; mass."""
    lvls = lvls_()
    od, idd = tube
    t = CORE["plate_t_mm"]
    a_t = math.pi / 4 * (od * od - idd * idd)
    i_t = math.pi / 64 * (od ** 4 - idd ** 4)
    lt = core_tube_lengths(lvls)
    verts = {v["vertebra"]: v for v in sl.load_json(sl.LEVELS)["vertebrae"]}
    rho_al = AL["density_g_cm3"] / 1000.0
    rho_petg = TG["print"][R2["print"]["material"]].get("density_g_cm3", 1.25) / 1000.0
    tubes = []
    for i, L in enumerate(lt):
        vname = lower_vertebra(lvls[i]["level"])
        v = verts[vname]
        cp = v["centre_passage"]
        mid = v["body_section"]["mid"]
        sig = n_pk / a_t
        pcr = math.pi ** 2 * AL["e_mpa"] * i_t / L ** 2
        walls = {"canal": (cp["clear_diameter_mm"] - od) / 2, "sides": mid["width_mm"] / 2 - od / 2, "front": mid["anterior_ap_mm"] - od / 2}
        tubes.append({"vertebra": vname, "length_mm": L, "stress_standing_mpa": n_st / a_t, "stress_peak_mpa": sig, "yield_margin": AL["yield_mpa"] / sig,
                      "euler_n": pcr, "euler_margin": pcr / n_pk, "walls_mm": walls, "least_wall_mm": min(walls.values()),
                      "wall_flag": min(walls.values()) < CORE["wall_flag_mm"], "fits_passage": walls["canal"] > 0,
                      "tube_mass_g": a_t * L * rho_al, "print_removed_g": math.pi / 4 * (od * od - R2["sheaf_hole_mm"] ** 2) * L * rho_petg,
                      "end_bearing_stress_peak_mpa": n_pk / a_t})
    plates = []
    for i, lv in enumerate(lvls):
        b_in = od / 2
        if kind == "D":
            q_ = disc_rows[i]
            a_out = max(q_["a_mm"], q_["b_mm"])
            area_load = q_["area_mm2"]
            plate_area = math.pi * q_["a_mm"] * q_["b_mm"] - math.pi * (idd / 2) ** 2
            line = 0.0
            r_m = None
        else:
            a_need = math.radians(tilt_need(lv)[0])
            a_out = rp * math.cos(a_need)
            area_load = math.pi * (a_out ** 2 - (PIV["bore_mm"] / 2) ** 2)
            fp = min(lv["half_ant"], lv["half_post"]) - 1.0
            plate_area = math.pi * fp * (lv["width"] / 2 - 1.0) - math.pi * (idd / 2) ** 2
            r_m = (rp + 1.0 + fp) / 2
            line = (ring_moment_nm[i] * 1000.0) / (math.pi * r_m ** 2) if ring_moment_nm else 0.0
        rec = {"level": lv["level"], "outer_radius_mm": a_out, "inner_support_radius_mm": b_in, "plate_mass_g": plate_area * t * rho_al}
        for lab, N in (("standing", n_st), ("peak", n_pk)):
            q = N / area_load
            if a_out <= b_in:
                s_k, w_a, s_strip = 0.0, 0.0, 0.0
            else:
                s_k, w_a = kirchhoff_annular(q, a_out, b_in, t, AL["e_mpa"], AL["nu"])
                s_strip = 6 * strip_root_moment(q, a_out, b_in) / t ** 2
            ring_s = 6 * line * (r_m - b_in) / t ** 2 if (lab == "peak" and r_m) else 0.0
            rec[lab] = {"pressure_mpa": q, "stress_kirchhoff_mpa": s_k + ring_s, "stress_strip_mpa": s_strip + ring_s, "rim_deflection_mm": w_a,
                        "ring_line_load_stress_mpa": ring_s}
        rec["yield_margin_kirchhoff_peak"] = AL["yield_mpa"] / max(rec["peak"]["stress_kirchhoff_mpa"], 1e-9)
        rec["yield_margin_strip_peak"] = AL["yield_mpa"] / max(rec["peak"]["stress_strip_mpa"], 1e-9)
        # bending stress scales as 1 / t^2 at a fixed load: the thickness at which the peak Kirchhoff stress equals yield (margin 1, no factor)
        rec["plate_t_for_yield_at_peak_mm"] = t * math.sqrt(max(rec["peak"]["stress_kirchhoff_mpa"], 0.0) / AL["yield_mpa"])
        plates.append(rec)
    mass = sum(x["tube_mass_g"] for x in tubes) + 2 * sum(x["plate_mass_g"] for x in plates)
    removed = sum(x["print_removed_g"] for x in tubes)
    return {"tube_mm": [od, idd], "tube_area_mm2": a_t, "tubes": tubes, "plates": plates,
            "least_wall_mm": min(x["least_wall_mm"] for x in tubes), "walls_under_flag": [x["vertebra"] for x in tubes if x["wall_flag"]],
            "fits_every_passage": all(x["fits_passage"] for x in tubes),
            "largest_tube_stress_mpa": max(x["stress_peak_mpa"] for x in tubes), "least_euler_margin": min(x["euler_margin"] for x in tubes),
            "largest_plate_stress_kirchhoff_mpa": max(x["peak"]["stress_kirchhoff_mpa"] for x in plates),
            "largest_plate_stress_strip_mpa": max(x["peak"]["stress_strip_mpa"] for x in plates),
            "largest_rim_deflection_mm": max(x["peak"]["rim_deflection_mm"] for x in plates),
            "plate_t_for_yield_at_peak_mm": max(x["plate_t_for_yield_at_peak_mm"] for x in plates),
            "plates_over_yield_at_peak": [x["level"] for x in plates if x["yield_margin_kirchhoff_peak"] < 1.0],
            "added_mass_g": mass - removed, "aluminium_mass_g": mass, "print_removed_g": removed,
            "plates_counted": 2 * len(plates), "al_props_tag": "recalled, unsourced"}


def remaining_print_loads(fd, pre, rows, side_rows):
    """Loads left on the print with the core: tendon kinks at the tube mouths (sustained at standing, and at peak) and stop forces."""
    lvls = lvls_()
    curv = vertebra_curvature(lvls)
    ob, ln = CORE["mouth_bearing_mm"]
    a_mouth = ob * ln
    peak = {}
    for r in rows + side_rows:
        for nm, tt in zip(r["names"], r["T"]):
            peak[nm] = max(peak.get(nm, 0.0), tt)
    kinks = []
    for i in range(len(lvls) - 1):
        h = C.pitch(lvls, i)
        tb = abs(fd["back"][i + 1] - fd["back"][i]) / h
        tf = abs(fd["front"][i + 1] - fd["front"][i]) / h
        for g, taper_k, t_st, t_pk in (("back", tb, pre["back"], peak.get("back", 0.0)), ("front", tf, pre["front"], peak.get("front", 0.0)),
                                       ("side", 0.0, pre["side"], max(peak.get("left", 0.0), peak.get("right", 0.0)))):
            defl = curv[i] + taper_k
            cnt = R2["cables"][g]["count"]
            f_st, f_pk = t_st * defl, t_pk * defl
            L_tube = h - lvls[i]["t_mean"]
            kinks.append({"vertebra": lower_vertebra(lvls[i]["level"]), "group": g, "deflection_deg": deg(defl),
                          "force_standing_n": f_st, "force_peak_n": f_pk,
                          "mouth_stress_standing_mpa": f_st / 2 / (a_mouth * cnt), "mouth_stress_peak_mpa": f_pk / 2 / (a_mouth * cnt),
                          "spread_stress_standing_mpa": f_st / (ob * L_tube * cnt), "spread_stress_peak_mpa": f_pk / (ob * L_tube * cnt)})
    pad = CORE["stop_pad_area_mm2"]
    s = C.summarise_shape(rows)
    ss = C.summarise_shape(side_rows)
    stops = {"strap_n": s["largest_strap_n"], "spinous_n": s["largest_spinous_n"], "side_strap_n": ss["largest_side_strap_n"]}
    stop_stress = {k: v / pad for k, v in stops.items()}
    allow = sl.petg_allowable_mpa()
    short = sl.petg_short_term_mpa() / R2["print_gate"]["short_term_factor"]
    w_st = max(kinks, key=lambda k: k["mouth_stress_standing_mpa"])
    w_pk = max(kinks, key=lambda k: k["mouth_stress_peak_mpa"])
    largest_transient = max(list(stop_stress.values()) + [w_pk["mouth_stress_peak_mpa"]])
    return {"kinks": kinks, "largest_mouth_stress_standing_mpa": w_st["mouth_stress_standing_mpa"], "at_standing": f"{w_st['vertebra']} {w_st['group']}",
            "largest_mouth_stress_peak_mpa": w_pk["mouth_stress_peak_mpa"], "at_peak": f"{w_pk['vertebra']} {w_pk['group']}",
            "largest_spread_stress_standing_mpa": max(k["spread_stress_standing_mpa"] for k in kinks),
            "stop_forces_n": stops, "stop_stress_mpa": stop_stress, "pad_area_mm2": pad, "mouth_area_mm2": a_mouth,
            "largest_bearing_stress_transient_mpa": largest_transient, "petg_long_term_mpa": allow, "petg_short_term_gate_mpa": short,
            "sustained_ok_at_mouths": w_st["mouth_stress_standing_mpa"] <= allow,
            "sustained_ok_spread": max(k["spread_stress_standing_mpa"] for k in kinks) <= allow,
            "transient_ok": largest_transient <= short,
            "mouth_length_for_long_term_mm": w_st["force_standing_n"] / 2 / (ob * allow * R2["cables"][w_st["group"]]["count"]),
            "facets": "facet pad loads in twist not computed here (twist.json carries no facet force); the facet pads stay printed or cast urethane"}


# ================================================================================================================ J3 squeeze against the bound

def g2_cases(an, bound, lat_setting):
    rev = an.rev
    out = []
    for mode in an.modes:
        if bound > 0:
            out.append(("fe", unit_profile(an, mode, "fe") * bound * 1000.0))
        if lat_setting == "mode":
            out.append(("lat", C.walk_profile(rev, mode, "lat", "p95", an.lvls)))
        else:
            v = rev["modes"]["hold_pitch"]["reversal"]["lat"]["p95"]["lsj_range_nm"][1]
            out.append(("lat", unit_profile(an, mode, "lat") * v * 1000.0))
    return out


def g2_ok(an, pre, cases):
    m = an.models(pre)
    base = {ax: m[ax].solve(np.zeros(an.n), 0.0) for ax in ("fe", "lat")}
    low = math.inf
    for axis, M in cases:
        for sgn in (1, -1):
            r = m[axis].solve(sgn * M, 0.0, base[axis]["z"])
            low = min(low, float(r["T"].min()))
            if np.any(r["T"] <= 0):
                return False, low
    return True, low


def size_cases(an, cases):
    """column.size_g2's rule with an explicit case list: per side preload, bisection over the front grid; least standing squeeze."""
    fronts, sides = C.grid(False)
    best = None
    for ts0 in sides:
        cache = {}

        def ok(i):
            if i not in cache:
                cache[i] = g2_ok(an, C.preload_set(an.lvls, an.fdat, fronts[i], ts0), cases)[0]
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
        pre = C.preload_set(an.lvls, an.fdat, fronts[hi], ts0)
        key = (round(C.squeeze_of(pre), 6), fronts[hi])
        if best is None or key < best[0]:
            best = (key, pre)
    return None if best is None else best[1]


def walk_nod(an, pre):
    fe = an.models(pre)["fe"]
    un = fe.solve(np.zeros(an.n), 0.0)
    w = [deg(fe.solve(s * C.walk_profile(an.rev, an.walk_nod_mode, "fe", "p95", an.lvls), 0.0, un["z"])["sum"] - un["sum"]) for s in (1, -1)]
    return max(abs(x) for x in w)


def family_any(name):
    """D_keyed / B / K design points; D_keyed_core and B_custom_core carried columns (their families, without the preload)."""
    if name in ("D_keyed", "B", "K"):
        return design_family(name)
    key = ("fam", name)
    if key in _CACHE:
        return _CACHE[key]
    if name.startswith("B_custom_core"):
        rp = float(name.split("@")[1]) if "@" in name else job5()["chosen_r_p_mm"]
        lay = taper(1.0)
        fd = C.family("B", lvls_(), lay, {"t_full": 1200.0})
        fd = core_fd(fd, "B", CORE["tubes_mm"][0], rp)
        out = (fd, lay, lay["pulley_rho"], None)
    else:
        raise KeyError(name)
    _CACHE[key] = out
    return out


def keyed_fixed_point(lay, kj_scale, keys_or_cases, core=None, start_sel=None, preload_rule=None):
    """D_keyed: choose the set (choose_keyed) at the sized squeeze, size again, until the set repeats (at most 4 rounds)."""
    lvls = lvls_()
    sel = start_sel
    hist = []
    prev = None
    an = pre = fd = None
    for it in range(4):
        fd = C.family("D", lvls, lay, {"faces": "keyed", "kj_scale": kj_scale, "sel": sel})
        if core:
            fd = core_fd(fd, "D", core)
        an = C.Analysis(lvls, fd, lay["pulley_rho"])
        pre = preload_rule(an) if preload_rule else (size_cases(an, keys_or_cases) if isinstance(keys_or_cases, list) and keys_or_cases and
                                                     isinstance(keys_or_cases[0][1], np.ndarray) else C.size_g2(an, keys_or_cases))
        if pre is None:
            return fd, an, None, sel, hist, False
        n_st = C.squeeze_of(pre)
        n_pk, _ = C.quick_peak(an, pre)
        tw = C.walk_tilts(an, pre)
        new = C.choose_keyed(lvls, lay["back"], n_st, n_pk, tw)
        sig = [[q["hardness"], q["footprint_scale"], q["pocket_each_side_mm"]] for q in new["discs"]]
        hist.append({"round": it, "standing_squeeze_n": n_st, "peak_estimate_n": n_pk, "set": sig, "strict": new["strict"]})
        old = None if sel is None else [[q["hardness"], q["footprint_scale"], q["pocket_each_side_mm"]] for q in sel["discs"]]
        if sig == old or sig == prev:
            return fd, an, pre, sel, hist, True
        prev = old
        sel = new
    return fd, an, pre, sel, hist, False


def gates_row(name, ev, pre, an, rows, side_rows, wk, fd, piv_rp=None, core=False):
    """Gate dict for one evaluated point (G1..G5 with numbers) and the failing list; the print gate kept apart for break-even."""
    lvls = lvls_()
    g = {}
    g["G1"] = {"pass": True, "note": {"D": "discs cast in printed moulds at room temperature; plates and tubes milled or cut (DMC2 qualification)",
                                      "B": "dome and cup milled on the DMC2 (waits on its qualification); ring cast",
                                      "K": "17-4 crown and plate need the H900 heat treatment (round 1's route, not rechecked here)"}[name[0]]}
    g["G2"] = {"pass": pre is not None}
    g["G3"] = {"pass": True, "note": "no bonded joint (keyed disc, loose pivot parts, or glue only on a grease cover's grease side)"}
    if name.startswith("B"):
        j5 = job5()
        rp = piv_rp or j5["chosen_r_p_mm"]
        opt = j5["options"][f"{rp:g}"]
        fit = all(r.get("fits_inscribed") for r in opt["levels"])
        g["G4"] = {"pass": fit, "pivot": f"B_custom r_p {rp:g} mm", "catalogue": "no catalogue pivot fits every level (second pass)"}
    else:
        g["G4"] = {"pass": True, "note": "second pass: levers inside the windows; disc or crown inside the disc space"}
    g5 = {"cables": {"pass": ev["cables_pass"], "min_factor_x1_12": ev["cable_factor_min_combined"]}}
    if name.startswith("D"):
        dc = C.keyed_checks(an, pre, rows, side_rows, wk)
        g5["disc_strain"] = {"pass": all(r["static_ok"] and r["governing_ok"] and r["walking_ok"] for r in dc),
                             "worst_static_over_limit": max(r["static_strain"] / r["static_limit"] for r in dc),
                             "worst_governing_over_limit": max(r["governing_strain"] / r["limit_016hz"] for r in dc),
                             "worst_walking_over_limit": max(r["walking_strain"] / r["limit_032hz"] for r in dc)}
    if name.startswith("B"):
        j5 = job5()
        rp = piv_rp or j5["chosen_r_p_mm"]
        n_st, n_pk = ev["standing_squeeze_n"], ev["peak_squeeze_n"]
        worst_st = max(n_st / r["projected_area_mm2"] for r in j5["options"][f"{rp:g}"]["levels"] if r["zone"])
        worst_pk = max(n_pk / r["projected_area_full_tilt_mm2"] for r in j5["options"][f"{rp:g}"]["levels"] if r["zone"])
        g5["pivot_pressure"] = {"pass": worst_st <= POM["long_term_mpa"] and worst_pk <= POM["compressive_short_mpa"] / 1.5,
                                "standing_mpa": worst_st, "peak_mpa": worst_pk, "limits_mpa": [POM["long_term_mpa"], POM["compressive_short_mpa"] / 1.5],
                                "tag": "POM limits recalled / [design], unsourced"}
    if name == "K" or name.startswith("K"):
        g5["crown_contact"] = {"pass": True, "note": "not recomputed (round 1's figures stand)"}
    areas = C.print_areas(name[0] if name[0] != "B" else "B", lvls, fd)
    pg = C.print_gate(ev["standing_squeeze_n"], ev["peak_squeeze_n"], areas["_gate_area"]) if not core else None
    if core:
        g5["print"] = {"pass": True, "note": "the squeeze does not pass through the print (core); remaining print loads in job 4"}
    else:
        g5["print"] = {"pass": pg["long_term_ok"] and pg["short_term_ok"], "standing_mpa": pg["standing_stress_max_mpa"], "peak_mpa": pg["peak_stress_max_mpa"],
                       "allowable_mpa": [pg["long_term_allowable_mpa"], pg["short_term_allowable_mpa"]]}
    g["G5"] = {"pass": all(v["pass"] for v in g5.values()), "components": g5}
    fails = [k for k in ("G1", "G2", "G3", "G4") if not g[k]["pass"]] + [f"G5 {k}" for k, v in g5.items() if not v["pass"]]
    return g, fails


def j3_worker(item):
    name, bound, lat_setting = item
    lvls = lvls_()
    if name == "D_keyed":
        fd0, lay, rho, _ = design_family("D_keyed")
        cases_fn = None
        an0 = C.Analysis(lvls, fd0, rho)
        cases = g2_cases(an0, bound, lat_setting)
        fd, an, pre, sel, hist, conv = keyed_fixed_point(lay, 1.0, None, start_sel=fd0["discs"],
                                                         preload_rule=lambda a: size_cases(a, g2_cases(a, bound, lat_setting)))
        rho = lay["pulley_rho"]
    else:
        fd, lay, rho, _ = design_family(name)
        an = C.Analysis(lvls, fd, rho)
        pre = size_cases(an, g2_cases(an, bound, lat_setting))
        hist, conv = None, None
    rec = {"family": name, "bound_nm": bound, "lateral": lat_setting}
    if pre is None:
        rec.update({"sized": False})
        return rec
    ev = C.eval_point(an, pre)
    rows, unl, side_rows, side_unl, wk = ev.pop("_rows")
    an_s = C.Analysis(lvls, fd, rho)
    an_s.locked = sealed_mask(lvls)
    pre_s = size_cases(an_s, g2_cases(an_s, bound, lat_setting))
    g, fails = gates_row(name, ev, pre, an, rows, side_rows, wk, fd)
    rec.update({"sized": True, "preload": pre, "standing_squeeze_n": ev["standing_squeeze_n"], "peak_squeeze_n": ev["peak_squeeze_n"],
                "lowest_squeeze_n": ev["lowest_squeeze_n"], "nod_gov_upright_deg": ev["nod_gov_upright_deg"], "nod_gov_mid_deg": ev["nod_gov_mid_deg"],
                "nod_walk_p95_unsealed_deg": ev["nod_walk_p95_deg"], "nod_walk_p95_sealed_deg": walk_nod(an_s, pre),
                "cable_factor_min_x1_12": ev["cable_factor_min_combined"], "cable_factor_combined": ev["cable_factor_combined"],
                "sealed_g2_standing_squeeze_n": None if pre_s is None else C.squeeze_of(pre_s),
                "gates": g, "fails": fails, "fails_except_print": [f for f in fails if f != "G5 print"],
                "nod_bars_met": max(abs(ev["nod_gov_upright_deg"]), abs(ev["nod_gov_mid_deg"])) <= GATES["nod_governing_max_deg"]
                and ev["nod_walk_p95_deg"] <= GATES["nod_walk_max_deg"]})
    if name == "D_keyed":
        rec["disc_set"] = [[q["hardness"], q["footprint_scale"], q["pocket_each_side_mm"]] for q in fd["discs"]["discs"]]
        rec["disc_fixed_point"] = {"history": hist, "converged": conv}
    return rec


def j3_summary(rows):
    out = {}
    bounds = LC["reversal_bounds_nm"]
    for name in sorted({r["family"] for r in rows}):
        for lat in ("mode", "hold_pitch"):
            rr = {r["bound_nm"]: r for r in rows if r["family"] == name and r["lateral"] == lat}
            best, lim = None, None
            for k, b in enumerate(bounds):
                r = rr.get(b)
                ok = r is not None and r["sized"] and not r["fails_except_print"]
                if ok:
                    best = b
                else:
                    lim = (b, (r or {}).get("fails_except_print", ["not sized on the grid"]) if r and r.get("sized") else ["no G2 preload on the grid"])
                    break
            out[f"{name}|{lat}"] = {"break_even_bound_nm": best,
                                    "limited_by": None if lim is None else {"next_bound_nm": lim[0], "fails": lim[1]},
                                    "print_passes_at": [b for b in bounds if rr.get(b) and rr[b]["sized"] and "G5 print" not in rr[b]["fails"]]}
    return out


# ================================================================================================================ J6 carried columns

def g2_readings(an, pre):
    """G2 at one carried preload, read two ways (column.py's g2_check, every case, no early stop). `as_written`: the ticket's G2, no bend
    tendon slack in any walking reversal case of the p95 set (every mode's p95, 85.8 N m fe at the LSJ); this is the gate's pass flag.
    `hold_pitch_p95`: the same check at the hold_pitch p95 bound alone (about 41 N m fe), the bound the carried columns are sized at."""
    out = {}
    for lab, keys in (("as_written", C.bound_sets()["p95"]), ("hold_pitch_p95", C.bound_sets()["hold_pitch"])):
        ok, low_t, low_n = C.g2_check(an, pre, keys, early=False)
        out[lab] = {"pass": bool(ok), "lowest_tension_n": low_t, "lowest_squeeze_n": low_n}
    return out


def g2_dead_band_reading(g, rev):
    """Adds the zero-dead-band reading of G2 (J2's frictionless dead band over the walking nod mode p95 and the reference, both axes,
    sealed and unsealed) and the first-slack moments to a carried column's G2 dict. It is reported, not the gate's pass flag."""
    fe = [c["first_slack_at_nm"] for c in rev["cases"] if c["axis"] == "fe" and c["first_slack_at_nm"] is not None]
    lat = [c["first_slack_at_nm"] for c in rev["cases"] if c["axis"] == "lat" and c["first_slack_at_nm"] is not None]
    g["G2"]["zero_dead_band_reading"] = {"pass": rev["dead_band_deg"] < 1e-6, "dead_band_deg": rev["dead_band_deg"],
                                         "first_slack_fe_nm": [min(fe), max(fe)] if fe else None,
                                         "first_slack_lat_nm": [min(lat), max(lat)] if lat else None,
                                         "note": "first-slack moments are LSJ moments on J2's step grid (M / steps_per_half resolution)"}


def carried_eval(name, fd, an, pre, lay, kind, rp=None):
    """Every number the spec needs at one preload."""
    lvls = lvls_()
    ev = C.eval_point(an, pre)
    rows, unl, side_rows, side_unl, wk = ev.pop("_rows")
    an_s = C.Analysis(lvls, fd, an.rho_p)
    an_s.locked = sealed_mask(lvls)
    peak = ev["peak_tension_n"]
    cab1 = C.cable_check(peak, 1.0, cab=fd.get("cables"))
    g, fails = gates_row(name, ev, pre, an, rows, side_rows, wk, fd, piv_rp=rp, core=True)
    rpl = remaining_print_loads(fd, pre, rows, side_rows)
    if kind == "D":
        dc = C.keyed_checks(an, pre, rows, side_rows, wk)
        ring_m = None
    else:
        dc = None
        ring_m = [float(fd["ring"]["k_forward"][i] * sl.rad(lv["flex_deg"]) / 1000) for i, lv in enumerate(lvls)]
    cc = core_checks(kind, CORE["tubes_mm"][0], ev["standing_squeeze_n"], ev["peak_squeeze_n"], disc_rows=dc, rp=rp, ring_moment_nm=ring_m)
    # gates that depend on the core
    g["G4"]["core_tube_fits"] = cc["fits_every_passage"]
    g["G4"]["walls_under_3mm"] = cc["walls_under_flag"]
    g["G4"]["pass"] = g["G4"]["pass"] and cc["fits_every_passage"]
    tube_ok = cc["largest_tube_stress_mpa"] <= AL["yield_mpa"] / 1.5 and cc["least_euler_margin"] >= 3.0
    plate_ok = cc["largest_plate_stress_kirchhoff_mpa"] <= AL["yield_mpa"] / 1.5
    g["G5"]["components"]["core_tube"] = {"pass": tube_ok, "stress_mpa": cc["largest_tube_stress_mpa"], "euler_margin": cc["least_euler_margin"],
                                          "rule": "[design] stress <= yield / 1.5 (as the print's short-term gate) and Euler margin >= 3; 6061 recalled, unsourced"}
    g["G5"]["components"]["core_plate"] = {"pass": plate_ok, "stress_kirchhoff_mpa": cc["largest_plate_stress_kirchhoff_mpa"],
                                           "stress_strip_mpa": cc["largest_plate_stress_strip_mpa"], "rule": "[design] Kirchhoff stress <= yield / 1.5"}
    g["G5"]["components"]["print_remaining"] = {"pass": rpl["sustained_ok_at_mouths"] and rpl["transient_ok"],
                                                "sustained_mouth_mpa": rpl["largest_mouth_stress_standing_mpa"],
                                                "sustained_spread_mpa": rpl["largest_spread_stress_standing_mpa"],
                                                "transient_mpa": rpl["largest_bearing_stress_transient_mpa"],
                                                "allowable_mpa": [rpl["petg_long_term_mpa"], rpl["petg_short_term_gate_mpa"]]}
    g["G5"]["pass"] = all(v["pass"] for v in g["G5"]["components"].values())
    g2r = g2_readings(an, pre)
    g["G2"] = {"pass": g2r["as_written"]["pass"], "as_written": g2r["as_written"], "hold_pitch_p95": g2r["hold_pitch_p95"],
               "rule": "pass = G2 as written: no bend tendon slack in any walking reversal case of the p95 set (85.8 N m fe); the hold_pitch p95 "
                       "reading and (main point only) the zero-dead-band reading are reported beside it"}
    fails = [k for k in ("G1", "G2", "G3", "G4") if not g[k]["pass"]] + [f"G5 {k}" for k, v in g["G5"]["components"].items() if not v["pass"]]
    hs_u = C.held_stiffness(an, pre)
    hs_s = C.held_stiffness(an_s, pre)
    s_load, s_side = C.summarise_shape(rows), C.summarise_shape(side_rows)
    sp = [abs(lv["spinous_ap"]) for lv in lvls]
    tr = [lv["transverse_ml"] or (lv["width"] / 2 + 10.0) for lv in lvls]
    out = {"preload": pre, "standing_squeeze_n": ev["standing_squeeze_n"], "peak_squeeze_n": ev["peak_squeeze_n"], "lowest_squeeze_n": ev["lowest_squeeze_n"],
           "peak_tension_n": peak, "cable_factor_x1": {k: v["factor_on_break"] for k, v in cab1.items()}, "cable_factor_x1_12": ev["cable_factor_combined"],
           "nod_gov_upright_deg": ev["nod_gov_upright_deg"], "nod_gov_mid_deg": ev["nod_gov_mid_deg"],
           "nod_walk_p95_unsealed_deg": ev["nod_walk_p95_deg"], "nod_walk_p95_sealed_deg": walk_nod(an_s, pre),
           "nod_bars_met_unsealed": max(abs(ev["nod_gov_upright_deg"]), abs(ev["nod_gov_mid_deg"])) <= GATES["nod_governing_max_deg"]
           and ev["nod_walk_p95_deg"] <= GATES["nod_walk_max_deg"],
           "held_stiffness_unsealed": hs_u, "held_stiffness_sealed": hs_s,
           "m1_worst_level_error_loaded_deg": ev["worst_level_error_deg"], "m1_case": ev["worst_level_error_case"], "m1_at": ev["worst_level_error_at"],
           "m1_worst_level_error_unloaded_deg": ev["unloaded_shape"]["worst_deviation_deg"], "m2_largest_jump_deg": ev["largest_jump_deg"],
           "m2_largest_jump_share": ev["largest_jump_share"], "m2_jump_case": ev["jump_case"], "holds_counted": s_load["cases"],
           "holds_counted_side": s_side["cases"], "holds_counted_total": s_load["cases"] + s_side["cases"],
           "side_loaded": {k: ev["side_loaded"][k] for k in ("worst_deviation_deg", "largest_jump_deg")},
           "stops": {"largest_strap_n": s_load["largest_strap_n"], "largest_spinous_n": s_load["largest_spinous_n"], "largest_side_strap_n": s_side["largest_side_strap_n"],
                     "largest_stop_moment_nm": s_load["largest_stop_nm"], "strap_and_spinous_lever_mm": sp, "side_strap_lever_mm": tr},
           "drive": C.drive(an, pre, rows), "gates": g, "fails": fails, "remaining_print_loads": {k: v for k, v in rpl.items() if k != "kinks"},
           "core": {k: v for k, v in cc.items() if k not in ("tubes", "plates")}, "core_tubes": cc["tubes"], "core_plates": cc["plates"],
           "walk_p95_levels_on_stops": ev["walk_p95_levels_on_stops_max"], "walk_p95_largest_level_swing_deg": ev["walk_p95_largest_level_swing_deg"],
           "unloaded_full_bend_tension_n": ev["unloaded_full_bend_tension_n"]}
    nw_s = out["nod_walk_p95_sealed_deg"]
    out["bars"] = {"nod_governing_max_deg": GATES["nod_governing_max_deg"], "nod_walk_max_deg": GATES["nod_walk_max_deg"],
                   "nod_governing_deg": max(abs(ev["nod_gov_upright_deg"]), abs(ev["nod_gov_mid_deg"])),
                   "nod_walk_unsealed_deg": ev["nod_walk_p95_deg"], "nod_walk_sealed_deg": nw_s}
    out["bars_missed"] = ([f"nod_governing {out['bars']['nod_governing_deg']:.2f} > {GATES['nod_governing_max_deg']:g}"]
                          if out["bars"]["nod_governing_deg"] > GATES["nod_governing_max_deg"] else []) + \
                         ([f"nod_walk_unsealed {ev['nod_walk_p95_deg']:.2f} > {GATES['nod_walk_max_deg']:g}"]
                          if ev["nod_walk_p95_deg"] > GATES["nod_walk_max_deg"] else []) + \
                         ([f"nod_walk_sealed {nw_s:.2f} > {GATES['nod_walk_max_deg']:g}"] if nw_s > GATES["nod_walk_max_deg"] else [])
    if dc is not None:
        out["disc_checks"] = dc
    # retention: no print creep in the squeeze path
    fe = an.models(pre)["fe"]
    k_col = float(fe.axial.dN_dD(0.0))
    kg = [float(x) for x in fe.k]
    kl = 1.0 / (1.0 / sum(kg) + 1.0 / k_col)
    ret = {"loop_stiffness_n_per_mm": kl, "column_axial_stiffness_n_per_mm": k_col, "print_creep": "none: the print is out of the squeeze path",
           "cable_seating": "unsourced: bedding-in of 7x19 strand and swaged ends; measured on the rig and taken up by a re-tension at 100 h",
           "loss_per_0_1_mm_n": 0.1 * kl}
    if kind == "D":
        sq = [ev["standing_squeeze_n"] / q["k_axial"] for q in fd["discs"]["discs"]]
        rng = R2["sourced"]["cast_pu"]["compression_set_range"]
        cs = [q["compression_set"] for q in fd["discs"]["discs"]]
        by_h = sum(c * s for c, s in zip(cs, sq)) if all(c is not None for c in cs) else None
        ret.update({"disc_squash_standing_mm": sum(sq), "compression_set_loss_range_n": [kl * rng[0] * sum(sq), kl * rng[1] * sum(sq)],
                    "compression_set_loss_range_fraction": [kl * rng[0] * sum(sq) / ev["standing_squeeze_n"], kl * rng[1] * sum(sq) / ev["standing_squeeze_n"]],
                    "compression_set_loss_by_hardness_n": None if by_h is None else kl * by_h,
                    "basis": "Gallagher ASTM D395 B (22 h at 70 C, 25 % deflection): an upper bound at room temperature, taken whole at once"})
    else:
        cup = sum(PIV["cup_t_mm"] for _ in lvls)
        ret.update({"cup_height_total_mm": cup, "loss_per_1pct_cup_creep_n": kl * 0.01 * cup,
                    "pom_creep": "unsourced: no creep law for POM in the package; the loss per 1 % of cup creep strain is given instead"})
    out["retention"] = ret
    return out


def carried_levels(fd, lay, kind, rp=None, dc=None):
    lvls = lvls_()
    rows = []
    lt = core_tube_lengths(lvls) + [0.0]
    for i, lv in enumerate(lvls):
        r = {"level": lv["level"], "back_lever_mm": fd["back"][i], "front_lever_mm": fd["front"][i], "side_lever_mm": fd["side"][i],
             "front_boss_mm": fd["front"][i] - lv["rim_ap"], "tube_below_mm": lt[i], "tube": CORE["tubes_mm"][0], "plate_t_mm": CORE["plate_t_mm"]}
        if kind == "D":
            q = dc[i]
            r.update({"disc": {k: q[k] for k in ("hardness", "t_mm", "a_mm", "b_mm", "area_mm2", "k_axial_n_per_mm", "k_fe_nm_per_deg", "k_lb_nm_per_deg",
                                                  "torsion_nm_per_rad", "static_strain", "static_limit", "governing_strain", "limit_016hz", "walking_strain",
                                                  "limit_032hz", "pocket_each_side_mm", "footprint_scale")}})
        else:
            ring = fd["ring"]
            r.update({"pivot_r_p_mm": rp, "ring": {"t_full_n": ring["t_full_n"], "k_forward_nm_per_deg": float(ring["k_forward"][i]) / 1000 * math.pi / 180,
                                                   "k_back_nm_per_deg": float(ring["k_back"][i]) / 1000 * math.pi / 180,
                                                   "k_side_nm_per_deg": float(ring["k_side"][i]) / 1000 * math.pi / 180,
                                                   "moment_full_forward_nm": float(ring["k_forward"][i]) * sl.rad(lv["flex_deg"]) / 1000}})
        rows.append(r)
    return rows


def reversal_check(fd, rho, pre, name):
    """J2 at one preload: walking nod mode p95 and the reference, both axes, sealed and unsealed, frictionless and with friction."""
    lvls = lvls_()
    out = []
    kap = kappa(lvls)
    lo, hi = pivot_friction_params(name)
    for sealed in (False, True):
        an = analysis(fd, rho, sealed)
        for axis in ("fe", "lat"):
            col = an.models(pre)[axis]
            for lab in (an.walk_nod_mode, "reference"):
                if lab == "reference":
                    unit, M = (unit_profile(an, an.walk_nod_mode, "fe"), SW["reference_bound_nm"]) if axis == "fe" else lat_reference()
                else:
                    unit = unit_profile(an, lab, axis)
                    M = an.rev["modes"][lab]["reversal"][axis]["p95"]["lsj_range_nm"][1]
                recs, a, b, _ = sweep(col, unit, M, SW["steps_per_half"])
                m = sweep_metrics(recs, a, b, M, SW["steps_per_half"], col, unit)
                rec = {"configuration": "sealed" if sealed else "unsealed", "axis": axis, "load": lab, "M_nm": M, **m}
                for tag, mu_t, pv in (("low", FR["tube_mouth_mu"][0], lo), ("high", FR["tube_mouth_mu"][1], hi)):
                    rr, a2, b2, unc = sweep(col, unit, M, SW["steps_per_half"], (mu_t, kap, pv))
                    mm = sweep_metrics(rr, a2, b2, M, SW["steps_per_half"])
                    rec[f"hysteresis_{tag}_deg"] = mm["hysteresis_at_zero_deg"]
                    rec[f"dead_band_{tag}_deg"] = mm["dead_band_deg"]
                    rec[f"unconverged_{tag}"] = unc
                out.append(rec)
    return {"cases": out, "dead_band_deg": max(r["dead_band_deg"] for r in out),
            "hysteresis_frictionless_deg": max(abs(r["hysteresis_at_zero_deg"]) for r in out),
            "hysteresis_low_deg": max(abs(r["hysteresis_low_deg"]) for r in out), "hysteresis_high_deg": max(abs(r["hysteresis_high_deg"]) for r in out),
            "dead_band_with_friction_deg": max(max(r["dead_band_low_deg"], r["dead_band_high_deg"]) for r in out)}


def grid_candidates(an):
    fronts, sides = C.grid(False)
    c = [C.preload_set(an.lvls, an.fdat, f, s) for s in sides for f in fronts]
    return sorted(c, key=lambda p: (round(C.squeeze_of(p), 6), p["front"]))


def meets_floor(pre):
    """J6 floor: every tendon group (back, front, each side) at or above min_group_preload_n."""
    m = LC["min_group_preload_n"]
    return all(pre[g] >= m - 1e-9 for g in ("back", "front", "side"))


def size_g2_floor(an, keys):
    """column.py's size_g2, then, if it lands below the floor, the least grid point at or above its squeeze that meets the floor and the
    same G2 set (grid order: standing squeeze, then front)."""
    g2 = C.size_g2(an, keys)
    if g2 is None or meets_floor(g2):
        return g2
    for p in grid_candidates(an):
        if C.squeeze_of(p) < C.squeeze_of(g2) - 1e-9 or not meets_floor(p):
            continue
        if C.g2_check(an, p, keys)[0]:
            return p
    return None


def nod_bars(an, pre):
    fe = an.models(pre)["fe"]
    ld, un = an.nod(fe, an.gov)
    ldm, unm = an.nod(fe, an.gov, 0.5 * an.flex.sum())
    g = max(abs(deg(ld["sum"] - un["sum"])), abs(deg(ldm["sum"] - unm["sum"])))
    if g > GATES["nod_governing_max_deg"] or walk_nod(an, pre) > GATES["nod_walk_max_deg"]:
        return False, g
    an_s = C.Analysis(an.lvls, an.fdat, an.rho_p)
    an_s.locked = sealed_mask(an.lvls)
    return walk_nod(an_s, pre) <= GATES["nod_walk_max_deg"], g


def carry_D():
    """L1 D_keyed_core (rule J6)."""
    lvls = lvls_()
    lay = taper(1.0)
    tube = CORE["tubes_mm"][0]
    keys_hp = C.bound_sets()["hold_pitch"]

    def rule(an):
        g2 = size_g2_floor(an, keys_hp)
        if g2 is None:
            return None
        for p in grid_candidates(an):
            if C.squeeze_of(p) < C.squeeze_of(g2) - 1e-9 or not meets_floor(p):
                continue
            if not C.g2_check(an, p, keys_hp)[0]:
                continue
            if nod_bars(an, p)[0]:
                _CACHE["D_rule"] = "least grid preload with every group at or above 300 N meeting G2 at hold_pitch p95 and both nod bars"
                return p
        _CACHE["D_rule"] = "no grid preload meets both nod bars: every group at or above 300 N and G2 at hold_pitch p95 alone (flagged)"
        return g2
    fd0, _, _, _ = design_family("D_keyed")
    fd, an, pre, sel, hist, conv = keyed_fixed_point(lay, 1.0, None, core=tube, start_sel=fd0["discs"], preload_rule=rule)
    main = carried_eval("D_keyed_core", fd, an, pre, lay, "D")
    main["preload_rule"] = _CACHE.get("D_rule")
    main["disc_fixed_point"] = {"history": hist, "converged": conv}
    main["levels"] = carried_levels(fd, lay, "D", dc=main["disc_checks"])
    main["levers_mm"] = {g: [float(x) for x in fd[g]] for g in ("back", "front", "side")}
    main["torsion_nm_per_rad"] = [r["torsion_nm_per_rad"] for r in main["disc_checks"]]
    main["reversal"] = reversal_check(fd, lay["pulley_rho"], pre, "D_keyed_core")
    g2_dead_band_reading(main["gates"], main["reversal"])
    p95 = size_g2_floor(an, C.bound_sets()["p95"])
    alt = {}
    if p95 is not None:
        e = carried_eval("D_keyed_core", fd, an, p95, lay, "D")
        alt["g2_p95_85_8"] = {k: e[k] for k in ("preload", "standing_squeeze_n", "peak_squeeze_n", "nod_gov_upright_deg", "nod_gov_mid_deg",
                                                "nod_walk_p95_unsealed_deg", "nod_walk_p95_sealed_deg", "cable_factor_x1_12", "fails", "gates", "retention")}
        alt["g2_p95_85_8"]["disc_worst"] = e["gates"]["G5"]["components"]["disc_strain"]
    main["also"] = alt
    return main


def carry_B():
    """L2 B_custom_core (rule J6)."""
    rp = job5()["chosen_r_p_mm"]
    rp_hist = [rp]
    for _round in range(3):
        fd, lay, rho, _ = family_any(f"B_custom_core@{rp:g}")
        an = C.Analysis(lvls_(), fd, rho)
        chosen, why = None, None
        for p in grid_candidates(an):
            if not meets_floor(p):
                continue
            ok, _ = nod_bars(an, p)
            if not ok:
                continue
            rc = reversal_check_fast(fd, rho, p)
            if rc < 1e-6:
                chosen, why = p, ("least grid preload with every group at or above 300 N, zero dead band (frictionless, walking nod mode p95 and "
                                  "reference, both axes, sealed and unsealed) and both nod bars (walking sealed and unsealed)")
                break
        if chosen is None:
            chosen = size_g2_floor(an, C.bound_sets()["hold_pitch"])
            why = "no grid preload met the floor and both nod bars with zero dead band: floor and G2 at hold_pitch p95 (flagged)"
        # the pivot re-chosen by job 5's declared rule at this column's own squeeze; repeat until r_p repeats
        n_pk_est, _ = C.quick_peak(an, chosen)
        po = pivot_options(C.squeeze_of(chosen), n_pk_est)
        if po["chosen_r_p_mm"] == rp:
            break
        rp = po["chosen_r_p_mm"]
        rp_hist.append(rp)
    main = carried_eval("B_custom_core", fd, an, chosen, lay, "B", rp=rp)
    main["preload_rule"] = why
    main["levels"] = carried_levels(fd, lay, "B", rp=rp)
    main["levers_mm"] = {g: [float(x) for x in fd[g]] for g in ("back", "front", "side")}
    main["reversal"] = reversal_check(fd, rho, chosen, "B_custom_core")
    g2_dead_band_reading(main["gates"], main["reversal"])
    main["pivot"] = {"r_p_mm": rp, "flag": po["chosen_flag"], "r_p_history": rp_hist, "rule": "job 5's choice at this column's standing and peak squeeze",
                     "at_carried_squeeze": {k: v for k, v in po["options"][f"{rp:g}"].items() if k != "levels"},
                     "squeeze_used_n": [po["n_standing"], po["n_peak"]]}
    # every r_p on job 5's list at this column's own standing and peak squeeze (areas are squeeze-independent), and the metal-rim fit
    n_st, n_pk = main["standing_squeeze_n"], main["peak_squeeze_n"]
    by_rp = {}
    for k, op in po["options"].items():
        lv_rows = []
        for r in op["levels"]:
            if not r["zone"]:
                lv_rows.append({"level": r["level"], "zone": False})
                continue
            lv_rows.append({"level": r["level"], "zone": True, "pressure_standing_mpa": n_st / r["projected_area_mm2"],
                            "pressure_peak_mpa": (n_pk / r["projected_area_full_tilt_mm2"]) if r["projected_area_full_tilt_mm2"] > 0 else None,
                            "needs_mm": r["needs_mm"], "needs_metal_rim_mm": r["needs_metal_rim_mm"], "inscribed_mm": r["inscribed_mm"],
                            "fits_inscribed": r["fits_inscribed"], "fits_inscribed_metal_rim": r["fits_inscribed_metal_rim"]})
        zs = [x for x in lv_rows if x["zone"]]
        by_rp[k] = {"levels": lv_rows, "largest_standing_pressure_mpa": max(x["pressure_standing_mpa"] for x in zs),
                    "largest_peak_pressure_mpa": max((x["pressure_peak_mpa"] or 0.0) for x in zs),
                    "standing_ok_every_level": all(x["pressure_standing_mpa"] <= POM["long_term_mpa"] for x in zs),
                    "peak_ok_every_level": all(x["pressure_peak_mpa"] is not None and
                                               x["pressure_peak_mpa"] <= POM["compressive_short_mpa"] / R2["print_gate"]["short_term_factor"] for x in zs),
                    "levels_fitting_printed_wall": [x["level"] for x in zs if x["fits_inscribed"]],
                    "levels_fitting_metal_rim": [x["level"] for x in zs if x["fits_inscribed_metal_rim"]],
                    "fits_every_level_metal_rim": len(zs) == len(lv_rows) and all(x["fits_inscribed_metal_rim"] for x in zs)}
    main["pivot"]["by_r_p_at_carried_squeeze"] = {"n_standing": n_st, "n_peak": n_pk, "options": by_rp,
                                                  "metal_rim_mm": PIV["metal_rim_mm"], "printed_wall_mm": R2["fit"]["pivot_wall_mm"]}
    also = {}
    for lab, keys in (("g2_hold_pitch_p95", C.bound_sets()["hold_pitch"]), ("g2_p95_85_8", C.bound_sets()["p95"])):
        p = size_g2_floor(an, keys)
        if p is None:
            also[lab] = None
            continue
        e = carried_eval("B_custom_core", fd, an, p, lay, "B", rp=rp)
        also[lab] = {k: e[k] for k in ("preload", "standing_squeeze_n", "peak_squeeze_n", "nod_gov_upright_deg", "nod_gov_mid_deg", "nod_walk_p95_unsealed_deg",
                                       "nod_walk_p95_sealed_deg", "cable_factor_x1_12", "fails", "gates", "retention")}
    main["also"] = also
    return main


def reversal_check_fast(fd, rho, pre):
    """Largest frictionless dead band (deg) over the walking nod mode p95 and the reference, both axes, sealed and unsealed."""
    worst = 0.0
    for sealed in (False, True):
        an = analysis(fd, rho, sealed)
        for axis in ("fe", "lat"):
            col = an.models(pre)[axis]
            for lab in (an.walk_nod_mode, "reference"):
                if lab == "reference":
                    unit, M = (unit_profile(an, an.walk_nod_mode, "fe"), SW["reference_bound_nm"]) if axis == "fe" else lat_reference()
                else:
                    unit = unit_profile(an, lab, axis)
                    M = an.rev["modes"][lab]["reversal"][axis]["p95"]["lsj_range_nm"][1]
                recs, a, b, _ = sweep(col, unit, M, SW["steps_per_half"])
                worst = max(worst, sweep_metrics(recs, a, b, M, SW["steps_per_half"], col, unit)["dead_band_deg"])
    return worst


def carry_K():
    col = column_json()
    dp = col["design_points"]["K"]
    g = col["gates"]["K"]
    var = col["variants"].get("K crown (round 1 K2b, insert 2 mm forward)", {})
    mm = var.get("mismatch", {})
    return {"preload": dp["preload"], "standing_squeeze_n": dp["standing_squeeze_n"], "peak_squeeze_n": dp["peak_squeeze_n"],
            "cable_factor_min_x1_12": dp["cable_factor_min_combined"], "nod_gov_upright_deg": dp["nod_gov_upright_deg"], "nod_gov_mid_deg": dp["nod_gov_mid_deg"],
            "nod_walk_p95_deg": dp["nod_walk_p95_deg"], "worst_level_error_deg": dp["worst_level_error_deg"],
            "print_standing_mpa": dp["print"]["standing_stress_max_mpa"], "print_peak_mpa": dp["print"]["peak_stress_max_mpa"],
            "sprung_take_up_dead_band_deg": (mm.get("sprung_take_up") or {}).get("dead_band_deg"),
            "stepped_mismatch_range_mm": mm.get("stepped_range_mm"), "profiled_mismatch_range_mm": mm.get("profiled_range_mm"),
            "gates_second_pass": g,
            "disproof": ("the crown's rolling changes the lever ratio with pose, so no pulley keeps the pairs matched (second pass algebra); a rigid loop "
                         "drives the peak squeeze to about 11 kN and the cable factor to 1.6 (2 x 4 mm) or 3.3 (3 x 4 mm); a sprung take-up that keeps "
                         "the loads down is a dead band of about 2 deg at reversal: lost motion, so the ticket's second disproof rule applies")}


# ================================================================================================================ run

def j3_items():
    items = []
    for name in ("D_keyed", "B", "K"):
        for b in LC["reversal_bounds_nm"]:
            for lat in ("mode", "hold_pitch"):
                items.append((name, b, lat))
    return items


def job4():
    """Core checks for D_keyed and B_custom at the second-pass design squeeze and at the 85.8 p95 sizing (job 3 rows fill that in)."""
    col = column_json()
    out = {}
    dpd = col["design_points"]["D_keyed"]
    dc = dpd["detail"]["disc_checks"]
    dpb = col["design_points"]["B"]
    lvls = lvls_()
    rp = job5()["chosen_r_p_mm"]
    lay = taper(1.0)
    fdb = C.family("B", lvls, lay, {"t_full": 1200.0})
    ring_m = [float(fdb["ring"]["k_forward"][i] * sl.rad(lv["flex_deg"]) / 1000) for i, lv in enumerate(lvls)]
    for tube in CORE["tubes_mm"]:
        tag = f"{tube[0]:g}x{tube[1]:g}"
        out[f"D_keyed_core|{tag}"] = core_checks("D", tube, dpd["standing_squeeze_n"], dpd["peak_squeeze_n"], disc_rows=dc)
        out[f"B_custom_core|{tag}"] = core_checks("B", tube, dpb["standing_squeeze_n"], dpb["peak_squeeze_n"], rp=rp, ring_moment_nm=ring_m)
    fdd, _, _, pre_d = design_family("D_keyed")
    rem = {}
    for name in ("D_keyed", "B"):
        fd, lay_, rho, pre = design_family(name)
        det = col["design_points"][name]["detail"]
        rem[name] = remaining_print_loads(fd, pre, det["rows"], det["side_rows"])
    return {"checks": out, "remaining_print_loads_at_design_points": rem, "squeeze_basis": "second-pass design points (standing, peak)"}


def run():
    lvls = lvls_()
    out = {"schema": "dg-006-leadcheck/1", "levels": [lv["level"] for lv in lvls], "constants": LC, "rules": __doc__.split("RULES")[1].strip()}
    j5 = job5()
    out["job5_custom_pivot"] = j5
    out["job1_walking_sealed"] = {"families": {nm: job1_family(nm) for nm in ("D_keyed", "B", "K")}, "free_level_ranges": free_ranges(),
                                  "sealed": LC["walking_lock"]["sealed"], "free": LC["walking_lock"]["free"]}
    items = j2_items(["D_keyed", "B", "K"], SW["front_preloads_n"], SW["side_preloads_n"])
    rows = C.pool_map(j2_worker, items)
    k_band = (column_json()["variants"].get("K crown (round 1 K2b, insert 2 mm forward)", {}).get("mismatch", {}).get("sprung_take_up") or {}).get("dead_band_deg")
    out["job2_lost_motion"] = {"rows": rows, "summary": j2_summary(rows), "K_sprung_take_up_band_deg_second_pass": k_band,
                               "kappa_standing_wrap_deg": [deg(x) for x in kappa(lvls)],
                               "b_pivot_friction": {"r_p_mm": j5["chosen_r_p_mm"], "mu": FR["pivot_pom_mu"]}}
    j3 = C.pool_map(j3_worker, j3_items())
    out["job3_squeeze_vs_bound"] = {"rows": j3, "summary": j3_summary(j3)}
    out["job4_core"] = job4()
    carried = C.pool_map(carry_any, ["D_keyed_core", "B_custom_core"])
    out["carried"] = {"D_keyed_core": carried[0], "B_custom_core": carried[1], "K": carry_K(),
                      "round1_k2b": {"nod_one_sided_deg": [2.0, 2.4], "lost_motion_deg": 5.2, "worst_level_error_deg": 4.7, "parts": 175, "mass_kg": 0.85,
                                     "standing_squeeze_n": 1200.0, "peak_squeeze_n": 4600.0, "src": "lead's dispatch (round 1 K2b values, dg-005 claims)"}}
    return out


def carry_any(name):
    return carry_D() if name == "D_keyed_core" else carry_B()


# ================================================================================================================ tables

def f(x, n=1):
    return C.fmt(x, n)


def tables(o):
    T = C.table
    L = ["# dg-006 lead checks (third pass)", "", "Written by `package/scripts/leadcheck.py` (no hand editing). Rules in the script's docstring; constants in "
         "targets.json r2.leadcheck with their tags.", ""]
    # J1
    j1 = o["job1_walking_sealed"]
    L += ["## 1. Walking with T9/10..L2/3 sealed (design points)", ""]
    rows = []
    for nm, x in j1["families"].items():
        for cfg in ("unsealed", "sealed"):
            for b in ("p95", "max"):
                s = x["summary"][cfg][b]
                rows.append([nm, cfg, b, f(s["largest_nod_fe_deg"], 2), f(s["largest_nod_side_deg"], 2), f(s["largest_free_level_swing_deg"], 2),
                             str(s["largest_levels_on_stops"]), f(s.get("largest_lock_moment_nm"), 1), s.get("largest_lock_at", "-"),
                             f(s.get("least_block_margin"), 2), str(len(s.get("locks_not_held_by_push_blocks", []))), str(len(s["cases_with_a_slack_tendon"]))])
    L += T(["Family", "Config", "Bound", "Nod fe deg", "Nod side deg", "Largest level swing deg", "Levels on stops", "Largest lock N m", "at",
            "Least block margin", "Locks needing a pull", "Cases with a slack tendon"], rows)
    L.append("")
    rows = []
    for nm, x in j1["families"].items():
        for cfg in ("unsealed", "sealed"):
            h = x["held_stiffness"][cfg]
            hs = h["held_stiffness_nm_per_deg"]
            sz = x["g2_sizing"]
            rows.append([nm, cfg, f(hs["fe_couple"]["forward"], 1), f(hs["side_couple"], 1), f(h["held_axial_stiffness_n_per_mm"], 0)] +
                        [f((sz[b][cfg] or {}).get("standing_squeeze_n"), 0) for b in ("p95", "max", "hold_pitch")])
    L += T(["Family", "Config", "Held fe N m/deg (couple)", "Held side N m/deg", "Held axial N/mm", "G2 standing squeeze p95", "max", "hold_pitch"], rows)
    fr = j1["free_level_ranges"]
    L += ["", f"Free-level side bend each way: three levels {f(fr['three']['side_each_way_deg'], 1)} deg, two levels {f(fr['two']['side_each_way_deg'], 1)} deg, "
          f"against the gait's p95 side-bend peak {f(fr['side_p95_need_deg'], 2)} deg (three cover it: {f(fr['three_cover_side_p95'])}; two: {f(fr['two_cover_side_p95'])}). "
          f"Forward range of the three free levels {f(fr['three']['forward_deg'], 1)} deg.", ""]
    # J2
    j2 = o["job2_lost_motion"]
    L += ["## 2. Lost motion at a load reversal (shaft held at upright)", "",
          f"K's sprung take-up band (second pass, analytic): {f(j2['K_sprung_take_up_band_deg_second_pass'], 2)} deg. Friction: tube mouths mu "
          f"{FR['tube_mouth_mu'][0]:g} to {FR['tube_mouth_mu'][1]:g}; B pivot POM mu {FR['pivot_pom_mu'][0]:g} to {FR['pivot_pom_mu'][1]:g} on r_p {j2['b_pivot_friction']['r_p_mm']:g} mm.", ""]
    rows = []
    for nm, s in j2["summary"].items():
        for t in s["table"]:
            rows.append([nm, f(t["front"], 0), f(t["side"], 0), f(t["back"], 0), f(t["standing_squeeze_n"], 0), f(t["dead_band_walk_p95_deg"], 3),
                         f(t["dead_band_reference_deg"], 3), f(t["dead_band_fe_deg"], 3), f(t["dead_band_side_deg"], 3), f"{t['jumps_confirmed']}/{t['jump_candidates']}",
                         f(t["hysteresis_frictionless_deg_max"], 4), f(t["hysteresis_low_deg_max"], 3), f(t["hysteresis_high_fe_deg"], 3), f(t["hysteresis_high_side_deg"], 3),
                         f(t["k_at_zero_fe_nm_per_deg_min"], 1), f(t["stiffness_ratio_fe_min"], 2), f(t["stiffness_ratio_side_min"], 2),
                         f(t["rotation_walk_nod_mode_fe_deg"], 2), f(t["rotation_plus_to_minus_fe_deg_max"], 2)])
    L += ["Dead band = rotation with both bend groups slack, or a confirmed jump (a step that stays concentrated when split). Columns: max over "
          "the three walking modes' p95 bounds and over the 142.7 N m reference (fe) or the first pass's side hold (side), sealed and unsealed.", ""]
    L += T(["Family", "Front N", "Side N", "Back N", "Standing N", "Dead band walk p95 deg", "Dead band reference deg", "Dead band fe", "Dead band side",
            "Jumps confirmed / candidates", "Hysteresis no friction", "Hyst. mu low", "Hyst. mu high fe", "Hyst. mu high side", "k at zero fe N m/deg (least)",
            "k one-slack / k taut fe", "side", "Rotation +M..-M fe, walk nod mode deg", "fe, largest (reference) deg"], rows)
    L.append("")
    # J3
    j3 = o["job3_squeeze_vs_bound"]
    L += ["## 3. Standing squeeze against the reversal bound (G2 as written, unsealed sizing)", ""]
    rows = []
    for r in j3["rows"]:
        if not r.get("sized"):
            rows.append([r["family"], f(r["bound_nm"], 1), r["lateral"], "not sized"] + ["-"] * 11)
            continue
        dsk = r["gates"]["G5"]["components"].get("disc_strain") or {}
        pv = r["gates"]["G5"]["components"].get("pivot_pressure") or {}
        rows.append([r["family"], f(r["bound_nm"], 1), r["lateral"], f(r["standing_squeeze_n"], 0), f(r["peak_squeeze_n"], 0), f(r["sealed_g2_standing_squeeze_n"], 0),
                     f(max(abs(r["nod_gov_upright_deg"]), abs(r["nod_gov_mid_deg"])), 2), f(r["nod_walk_p95_unsealed_deg"], 2), f(r["nod_walk_p95_sealed_deg"], 2),
                     f(r["cable_factor_min_x1_12"], 2), f(r["gates"]["G5"]["components"]["print"].get("standing_mpa"), 1),
                     f(max([dsk.get("worst_static_over_limit", 0), dsk.get("worst_governing_over_limit", 0), dsk.get("worst_walking_over_limit", 0)]) if dsk else None, 2),
                     f(pv.get("standing_mpa"), 1), ", ".join(r["fails"]) or "none"])
    L += T(["Family", "Bound N m", "Lateral", "Standing N", "Peak N", "Sealed G2 standing N", "Nod gov deg", "Nod walk unsealed", "sealed", "Cable x1.12",
            "Print standing MPa", "Disc worst ratio", "Pivot standing MPa", "Fails"], rows)
    L.append("")
    rows = [[k, f(v["break_even_bound_nm"], 1), (f"{f(v['limited_by']['next_bound_nm'], 1)}: " + ", ".join(v["limited_by"]["fails"])) if v["limited_by"] else "-",
             ", ".join(f(b, 1) for b in v["print_passes_at"]) or "none"] for k, v in j3["summary"].items()]
    L += T(["Family|lateral", "Break-even bound N m (all gates but print)", "Limited by (next bound: fails)", "Print passes at"], rows)
    L.append("")
    # J4
    j4 = o["job4_core"]
    L += ["## 4. Metal centre path (core), at the second-pass design squeezes", ""]
    rows = []
    for k, c in j4["checks"].items():
        rows.append([k, f(c["largest_tube_stress_mpa"], 1), f(c["least_euler_margin"], 0), f(c["largest_plate_stress_kirchhoff_mpa"], 1), f(c["largest_plate_stress_strip_mpa"], 1),
                     f(c["largest_rim_deflection_mm"], 3), f(c["least_wall_mm"], 2), ", ".join(c["walls_under_flag"]) or "none", f(c["added_mass_g"], 0)])
    L += T(["Variant|tube", "Tube stress peak MPa", "Least Euler margin", "Plate Kirchhoff MPa", "Plate strip MPa", "Rim deflection mm", "Least wall mm",
            "Walls under 3 mm", "Added mass g"], rows)
    rows = []
    for k, c in j4["checks"].items():
        if k.endswith("16x13"):
            for t in c["tubes"]:
                rows.append([k.split("|")[0], t["vertebra"], f(t["length_mm"], 1), f(t["walls_mm"]["canal"], 2), f(t["walls_mm"]["sides"], 1), f(t["walls_mm"]["front"], 1)])
    L += ["", "Walls left with the 16 x 13 tube (mm):", ""] + T(["Variant", "Vertebra", "Tube length", "To canal", "To sides", "To front"], rows)
    rows = []
    for nm, r in j4["remaining_print_loads_at_design_points"].items():
        rows.append([nm, f(r["largest_mouth_stress_standing_mpa"], 2), r["at_standing"], f(r["largest_spread_stress_standing_mpa"], 2), f(r["largest_mouth_stress_peak_mpa"], 1),
                     f(r["stop_stress_mpa"]["strap_n"], 1), f(r["stop_stress_mpa"]["spinous_n"], 1), f(r["stop_stress_mpa"]["side_strap_n"], 1),
                     f(r["mouth_length_for_long_term_mm"], 1)])
    L += ["", "Loads left on the print with the core (mouth bearing 6 x 4 mm, pads 50 mm2 [design]; PETG 2.56 long-term, 13.3 short-term):", ""]
    L += T(["Family", "Mouth standing MPa", "at", "Spread along tube MPa", "Mouth peak MPa", "Strap MPa", "Spinous MPa", "Side strap MPa", "Mouth length for 2.56 MPa mm"], rows)
    L.append("")
    # J5
    j5 = o["job5_custom_pivot"]
    L += [f"## 5. B_custom pivot (dome on cup, POM), at the B design squeeze (standing {f(j5['n_standing'], 0)} N, peak {f(j5['n_peak'], 0)} N)", "",
          f"Chosen r_p {j5['chosen_r_p_mm']:g} mm ({j5['chosen_flag']}). {j5['untested']}", ""]
    rows = []
    bc = o["carried"]["B_custom_core"]["pivot"]["by_r_p_at_carried_squeeze"]
    for k, op in j5["options"].items():
        for i, r in enumerate(op["levels"]):
            if not r["zone"]:
                rows.append([k, r["level"], "no zone"] + ["-"] * 12)
                continue
            fz = r["friction"]
            cr = bc["options"][k]["levels"][i]
            rows.append([k, r["level"], f(r["tilt_need_pretilted_deg"], 1), f(r["r_rim_mm"], 1), f(r["projected_area_mm2"], 0), f(r["pressure_standing_mpa"], 1),
                         f(r["pressure_peak_mpa"], 1), f(r["tilt_before_bore_edge_reaches_rim_deg"], 1),
                         f(fz["0.2"]["friction_nm"], 2), f(fz["0.2"]["by_t_full"]["1200"]["over_ring_moment_full"]["forward"], 2),
                         f(fz["0.2"]["by_t_full"]["300"]["over_ring_moment_full"]["forward"], 2), f(fz["0.2"]["by_t_full"]["1200"]["stick_band_deg"]["forward"], 2),
                         f"{f(r['needs_mm'], 0)}/{f(r['inscribed_mm'], 1)}; ring {f(r['ring_radial_room_mm'], 1)}",
                         f"{f(r['needs_metal_rim_mm'], 0)}/{f(r['inscribed_mm'], 1)} ({'fits' if r['fits_inscribed_metal_rim'] else 'no'})",
                         f"{f(cr.get('pressure_standing_mpa'), 1)} / {f(cr.get('pressure_peak_mpa'), 1)}"])
    L += [f"Last two columns: the fit need with the cup seated in the aluminium end plate behind a {bc['metal_rim_mm']:g} mm metal rim [design] (2 r_p + 2 x "
          f"{bc['metal_rim_mm']:g}) in place of the {bc['printed_wall_mm']:g} mm printed wall; and the pressure at the carried column L2's own standing "
          f"{f(bc['n_standing'], 0)} N and peak {f(bc['n_peak'], 0)} N (POM long-term {POM['long_term_mpa']:g} MPa [design, unsourced], short-term / 1.5 "
          f"{POM['compressive_short_mpa'] / R2['print_gate']['short_term_factor']:.1f} MPa).", ""]
    L += T(["r_p", "Level", "Tilt need deg", "Rim r mm", "Area mm2", "p standing MPa", "p peak MPa", "Tilt to lose contact deg", "Friction mu 0.2 N m",
            "/ ring full fwd (1200)", "(300)", "Stick band fwd deg (1200)", "Fit need/inscribed; ring room mm", "Fit need, metal rim / inscribed mm",
            "p standing / peak at L2 squeeze MPa"], rows)
    L.append("")
    rows = [[k, ", ".join(v["levels_fitting_printed_wall"]) or "none", ", ".join(v["levels_fitting_metal_rim"]) or "none",
             f(v["largest_standing_pressure_mpa"], 1), f(v["largest_peak_pressure_mpa"], 1), "yes" if v["standing_ok_every_level"] else "no",
             "yes" if v["peak_ok_every_level"] else "no"] for k, v in bc["options"].items()]
    L += T(["r_p", "Levels fitting, printed wall", "Levels fitting, metal rim", "Largest p standing at L2 MPa", "Largest p peak at L2 MPa",
            "Standing within long-term", "Peak within short-term / 1.5"], rows)
    L.append("")
    # J6
    ca = o["carried"]
    L += ["## 6. Carried columns", ""]
    d, b, r1 = ca["D_keyed_core"], ca["B_custom_core"], ca["round1_k2b"]

    def row(lab, fd_, fb_, fr_):
        return [lab, fd_, fb_, fr_]
    rd, rb = d["reversal"], b["reversal"]
    rows = [row("Preload b / f / s N", "/".join(f(d["preload"][k], 0) for k in ("back", "front", "side")), "/".join(f(b["preload"][k], 0) for k in ("back", "front", "side")), "-"),
            row("Preload rule", d["preload_rule"], b["preload_rule"], "-"),
            row("Standing / peak / lowest squeeze N", f"{f(d['standing_squeeze_n'], 0)} / {f(d['peak_squeeze_n'], 0)} / {f(d['lowest_squeeze_n'], 0)}",
                f"{f(b['standing_squeeze_n'], 0)} / {f(b['peak_squeeze_n'], 0)} / {f(b['lowest_squeeze_n'], 0)}", f"{f(r1['standing_squeeze_n'], 0)} / {f(r1['peak_squeeze_n'], 0)} / -"),
            row("Nod gov upright / mid deg", f"{f(d['nod_gov_upright_deg'], 2)} / {f(d['nod_gov_mid_deg'], 2)}", f"{f(b['nod_gov_upright_deg'], 2)} / {f(b['nod_gov_mid_deg'], 2)}",
                f"{r1['nod_one_sided_deg'][0]:g} to {r1['nod_one_sided_deg'][1]:g} (one-sided)"),
            row("Nod walk p95 unsealed / sealed deg", f"{f(d['nod_walk_p95_unsealed_deg'], 2)} / {f(d['nod_walk_p95_sealed_deg'], 2)}",
                f"{f(b['nod_walk_p95_unsealed_deg'], 2)} / {f(b['nod_walk_p95_sealed_deg'], 2)}", "-"),
            row("Dead band at reversal deg", f(rd["dead_band_deg"], 3), f(rb["dead_band_deg"], 3), f(r1["lost_motion_deg"], 1)),
            row("Hysteresis at zero, mu low / high deg", f"{f(rd['hysteresis_low_deg'], 3)} / {f(rd['hysteresis_high_deg'], 3)}",
                f"{f(rb['hysteresis_low_deg'], 3)} / {f(rb['hysteresis_high_deg'], 3)}", "-"),
            row("Held fe / side N m/deg (unsealed)", f"{f(d['held_stiffness_unsealed']['held_stiffness_nm_per_deg']['fe_couple']['forward'], 1)} / {f(d['held_stiffness_unsealed']['held_stiffness_nm_per_deg']['side_couple'], 1)}",
                f"{f(b['held_stiffness_unsealed']['held_stiffness_nm_per_deg']['fe_couple']['forward'], 1)} / {f(b['held_stiffness_unsealed']['held_stiffness_nm_per_deg']['side_couple'], 1)}", "-"),
            row("Held fe / side N m/deg (sealed)", f"{f(d['held_stiffness_sealed']['held_stiffness_nm_per_deg']['fe_couple']['forward'], 1)} / {f(d['held_stiffness_sealed']['held_stiffness_nm_per_deg']['side_couple'], 1)}",
                f"{f(b['held_stiffness_sealed']['held_stiffness_nm_per_deg']['fe_couple']['forward'], 1)} / {f(b['held_stiffness_sealed']['held_stiffness_nm_per_deg']['side_couple'], 1)}", "-"),
            row("Held axial N/mm", f(d["held_stiffness_unsealed"]["held_axial_stiffness_n_per_mm"], 0), f(b["held_stiffness_unsealed"]["held_axial_stiffness_n_per_mm"], 0), "-"),
            row("Worst level error loaded / unloaded deg", f"{f(d['m1_worst_level_error_loaded_deg'], 2)} / {f(d['m1_worst_level_error_unloaded_deg'], 2)}",
                f"{f(b['m1_worst_level_error_loaded_deg'], 2)} / {f(b['m1_worst_level_error_unloaded_deg'], 2)}", f(r1["worst_level_error_deg"], 1)),
            row("Largest neighbour jump deg", f(d["m2_largest_jump_deg"], 2), f(b["m2_largest_jump_deg"], 2), "-"),
            row("Cable factor x1.12 b / f / s", "/".join(f(d["cable_factor_x1_12"][k], 1) for k in ("back", "front", "left")),
                "/".join(f(b["cable_factor_x1_12"][k], 1) for k in ("back", "front", "left")), "-"),
            row("Stops: strap / spinous / side strap N", f"{f(d['stops']['largest_strap_n'], 0)} / {f(d['stops']['largest_spinous_n'], 0)} / {f(d['stops']['largest_side_strap_n'], 0)}",
                f"{f(b['stops']['largest_strap_n'], 0)} / {f(b['stops']['largest_spinous_n'], 0)} / {f(b['stops']['largest_side_strap_n'], 0)}", "-"),
            row("Shaft torque largest N m; pulley f/b", f"{f(d['drive']['shaft_torque_largest_nm'], 1)}; {f(d['drive']['pulley_front_over_back'], 2)}",
                f"{f(b['drive']['shaft_torque_largest_nm'], 1)}; {f(b['drive']['pulley_front_over_back'], 2)}", "-"),
            row("Core: tube peak MPa / plate MPa / least wall mm", f"{f(d['core']['largest_tube_stress_mpa'], 0)} / {f(d['core']['largest_plate_stress_kirchhoff_mpa'], 0)} / {f(d['core']['least_wall_mm'], 2)}",
                f"{f(b['core']['largest_tube_stress_mpa'], 0)} / {f(b['core']['largest_plate_stress_kirchhoff_mpa'], 0)} / {f(b['core']['least_wall_mm'], 2)}", "-"),
            row("Core added mass g", f(d["core"]["added_mass_g"], 0), f(b["core"]["added_mass_g"], 0), f"{r1['parts']} parts, {r1['mass_kg']:g} kg (whole column)"),
            row("Plate thickness for yield at peak mm (3 mm [design] used)", f(d["core"]["plate_t_for_yield_at_peak_mm"], 2), f(b["core"]["plate_t_for_yield_at_peak_mm"], 2), "-"),
            row("G2 as written (85.8 p95 set) / hold_pitch p95 / zero dead band",
                *[" / ".join("pass" if x else "FAIL" for x in (c["gates"]["G2"]["pass"], c["gates"]["G2"]["hold_pitch_p95"]["pass"],
                                                               c["gates"]["G2"]["zero_dead_band_reading"]["pass"])) for c in (d, b)], "-"),
            row("First slack, LSJ moment fe / lat N m (J2 grid)",
                *[" / ".join("-" if v is None else f"{f(v[0], 1)} to {f(v[1], 1)}" for v in (c["gates"]["G2"]["zero_dead_band_reading"]["first_slack_fe_nm"],
                                                                                         c["gates"]["G2"]["zero_dead_band_reading"]["first_slack_lat_nm"])) for c in (d, b)], "-"),
            row("Pivot", "keyed disc (no pivot)", f"dome/POM cup r_p {f(b['pivot']['r_p_mm'], 0)} mm; gate (full-solve peak {f(b['peak_squeeze_n'], 0)} N): standing / peak "
                f"{f(b['gates']['G5']['components']['pivot_pressure']['standing_mpa'], 1)} / {f(b['gates']['G5']['components']['pivot_pressure']['peak_mpa'], 1)} MPa; "
                f"selection estimate (quick_peak {f(b['pivot']['squeeze_used_n'][1], 0)} N): {f(b['pivot']['at_carried_squeeze']['largest_standing_pressure_mpa'], 1)} / "
                f"{f(b['pivot']['at_carried_squeeze']['largest_peak_pressure_mpa'], 1)} MPa; {b['pivot']['flag']}", "crown"),
            row("Retention: preload loss", (f"disc compression set {f(d['retention']['compression_set_loss_range_n'][0], 0)} to {f(d['retention']['compression_set_loss_range_n'][1], 0)} N "
                 f"({f(100 * d['retention']['compression_set_loss_range_fraction'][0], 0)} to {f(100 * d['retention']['compression_set_loss_range_fraction'][1], 0)} %); "
                 f"{f(d['retention'].get('loss_per_0_1_mm_n'), 0)} N per 0.1 mm seating") if d["retention"].get("compression_set_loss_range_n") else "-",
                f"{f(b['retention'].get('loss_per_0_1_mm_n'), 0)} N per 0.1 mm; {f(b['retention'].get('loss_per_1pct_cup_creep_n'), 0)} N per 1 % cup creep", "-"),
            row("Nod bars missed", "; ".join(d["bars_missed"]) or "none", "; ".join(b["bars_missed"]) or "none", "-"),
            row("Fails", ", ".join(d["fails"]) or "none", ", ".join(b["fails"]) or "none", "-")]
    L += T(["Row", "L1 D_keyed_core", "L2 B_custom_core", "Round 1 K2b"], rows)
    for lab, x in (("D_keyed_core", d), ("B_custom_core", b)):
        L += ["", f"{lab} also:", ""]
        rows = []
        for k, v in x["also"].items():
            if v is None:
                rows.append([k, "not sized"] + ["-"] * 6)
                continue
            rows.append([k, "/".join(f(v["preload"][g], 0) for g in ("back", "front", "side")), f(v["standing_squeeze_n"], 0), f(v["peak_squeeze_n"], 0),
                         f(max(abs(v["nod_gov_upright_deg"]), abs(v["nod_gov_mid_deg"])), 2), f(v["nod_walk_p95_unsealed_deg"], 2), f(v["nod_walk_p95_sealed_deg"], 2),
                         ", ".join(v["fails"]) or "none"])
        L += T(["Sizing", "Preload b/f/s", "Standing N", "Peak N", "Nod gov", "Nod walk unsealed", "sealed", "Fails"], rows)
    k = ca["K"]
    L += ["", f"K (for the record): standing {f(k['standing_squeeze_n'], 0)} N, peak {f(k['peak_squeeze_n'], 0)} N, cable factor x1.12 {f(k['cable_factor_min_x1_12'], 2)}, "
          f"sprung take-up band {f(k['sprung_take_up_dead_band_deg'], 2)} deg. {k['disproof']}.", ""]
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=None)
    a = ap.parse_args(argv)
    raw = run()
    out = C.rnd(raw, 4)
    d = Path(a.out) if a.out else sl.DATA
    d.mkdir(parents=True, exist_ok=True)
    for name, text in (("leadcheck.json", C.dumps(out) + "\n"), ("leadcheck_tables.md", tables(out))):
        tmp = d / (name + ".tmp")
        tmp.write_text(text, encoding="utf-8")
        os.replace(tmp, d / name)
    print(f"leadcheck.json and leadcheck_tables.md written to {d}")


if __name__ == "__main__":
    main()
