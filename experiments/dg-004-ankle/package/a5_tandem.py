"""dg-004-ankle A5 (tandem): n identical frameless kits on one shaft, in line with one ball screw, one rod to the heel (pf only; inversion not driven).
Writes out/a5_tandem.json and prints a summary. Extends a4_lever.py (imports its kinematics, admissibility pieces, rows and life).

Run: python experiments/dg-004-ankle/package/a5_tandem.py      (needs data/envelope/cache/shank_R.npz, foot_R.npz; A5_WORKERS processes, default 4)

MODEL OF A TANDEM [design assumption]: n identical kits whose rotors are rigidly coupled on one shaft and whose identical stators take one current
command form one built-up actuator with T_cont, T_peak (so T_rep = T_mom, adr-0046 D1) and rotor inertia n times the kit's; rated and no-load speeds
unchanged (the same winding at the same bus); K_m x sqrt(n) (n kits each at 1/n of the torque dissipate n (T/(n K_m))^2 = T^2/(n K_m^2)); mass n times.
Equal sharing follows from the rigid coupling and identical stators. NOT modelled: thermal interaction between neighbouring stators (each kit's T_cont
is the vendor's for one kit at its stated mounting; stacked stators in one housing conduct heat away worse, so the thermal row is provisional,
adr-0046 D3), shaft torsion between the kits, and any mismatch between kits. tandem() builds it as a copy of anklelib.motor()'s dict with exactly the
keys rows() / map_1dof() / torque_available() / rep_torque() read scaled: T_cont, T_peak, J_rotor, J_output, km (and mass_kg, length_mm, price_usd for
the bookkeeping); w_rated, w_noload, N_internal, gearless unchanged.

Housed tandem body [est.]: diameter = anklegeom.housing(kit)'s; length = n L + 24 (the housing's bearing/end-cap allowance, once) + 4 (n - 1) (spacing
between kits [est.]). Bare: the kit diameter, n L + 4 (n - 1) (an upper bound on the fit: no housing).

1. screen: fixed ratio N, one 0.90 stage [est.] (map_1dof with a constant jac, no screw inertia), bases A and D, worse of 1.4 / 1.6 m/s row by row
   (anklelib). N on a log grid 1..200 (61 points), refined as a2_screen (11 points over +-1 step until the step < 0.3 %), plus the candidate
   N*(n-1) sqrt((n-1)/n) (see GUARANTEE). Variants: nominal (48 V cited speeds), bus sag (both cited speeds x 0.90, a4's rule), `sens_60v` (both
   cited speeds x 1.25: a labelled sensitivity, NOT the rule: the catalog cites 48 V), and a6_spring's standing-neutral one-way spring (S1, q0 = 0,
   k 200 and 300 N m/rad, a6_spring.with_spring) nominal and at the sag.
   GUARANTEE (derived, tested): at ratio N' = N sqrt(n/n'), n' > n, the tandem's torque is (n'/n) sqrt(n/n') times n's at N on every sample and its
   speed sqrt(n/n') times, so the thermal, recurring-peak and tail-peak rows scale by exactly sqrt(n/n') and the envelope row by at most that (the
   boundary falls with speed). Because that N' is in the candidate set, best u(n+1) <= sqrt(n/(n+1)) best u(n) holds by construction. At a FIXED N
   no row is guaranteed monotone in n: the rotor's own inertia torque n J N qdd grows with n, and the thermal row rms(L/n + J N a) / T_cont can rise
   if the load L and the inertia torque are anti-correlated. `fixed_ratio_check` reports, per kit and variant, whether the thermal and recurring-peak
   rows at the n = 1 best N fall with n on these trials (an observation, not a guarantee).
2. inline_fit: the housed (and bare) tandem cylinder, axis along the shank, free centre x, y, tilt up to 10 deg (a3_fit_survey.place, oracle
   margin), centre stations every 10 mm from max(40, L/2) to 409 - L/2, then every 1 mm over +-9 mm around the 10 mm grid's best where that keeps
   >= 2 mm (several near-misses sit at the knee keep-out's edge, where 10 mm steps are coarse); with the knee keep-out (radius 42 mm) applied as
   a3 does (free placement first, re-placed with the keep-out where it intrudes). Best margin (and the 10 mm grid's), the centre-station spans
   keeping 5 and 3 mm over every station evaluated (`contiguous` false if an evaluated station inside the span fails).
3. lever: for each kit, the smallest n that passes the screen on D at the sag and has a housed inline 5 mm fit, and n + 1 if it also fits (PRUNED: no
   other n is searched). a4's C1 search: heel pins (a4's grid, B1 r 8 + 5 mm), trunnions at the largest-circle centre of the station + (dx, dy),
   stations 60..300 step 10 (a4's 75..160 step 15 widened for long bodies), dx -10..10 step 5, dy -5/0/5 (a4: dx -10/0/10, dy 0; refined after
   the first run found the only gated body 0.5 mm short on B3 on the coarser grid). Two trunnion positions on the body: `centre` (a4's) and `lower_end` (the
   pivot at the body's lower face, the body above it: a long motor pivoting about its centre sweeps its ends further). B1-B5 as a4 (B3 with the
   tandem's housed body centred at P - t u, t = 0 or L/2 on the actuator line; B4's tube starts at the body's lower face). Leads 4, 5, 8, 10 mm.
   Ca is cited only at leads 4 and 5 (Steinmeyer 1416, dg-002 sources.md): at 8 and 10 the required Ca is reported and u_life is null with
   `source needed`. reference_D / reference_A and the subject-split holdout as a4 (admissibility on the full pose set). Where nothing is
   admissible, the best compromise per trunnion option (largest least mm slack over the fully evaluated geometries, B5 required) with its
   binding constraint, and at it (flagged NOT admissible) the full rows and mass at the lead with the lowest D at the sag. Speed-up (exact, not a
   tolerance): a body-option whose B4 rod-end room is negative, or whose B3 margin on the 3 mm sample at the neutral pose is below 4 mm (that
   sample can only read high; a4's screen argument), is not evaluated further; the counts are stored.
4. mass: per reference (or per best compromise, flagged), the knee's roll-up (dg-002-knee a5_a6_checks.py) reused: motor n x kit (catalog); screw 16 mm solid steel over stroke +
   54 mm nut + 40 mm journals (derived, [est.] journals); ball nut 0.15 kg [est.]; housing, bearings, trunnion 0.35 kg [est.] for the RI85-PH's 55.5 mm
   housed length, scaled with housed length [est.]; nut tube, rod end, pin and lug 0.20 kg [est.]; plus a rod line the knee does not have: 10 mm
   solid steel from the nut to the pin at the neutral pose [est.: material and diameter]. Centre of mass on the actuator line at pf = ie = 0,
   station = its depth below the knee; added swing inertia as a point mass: about the knee m s^2, about the hip m (0.3996 + s)^2 (straight leg,
   thigh 0.3996 m). Comparison: a single ro100-lite (housed 118.3 x 52 mm; does not fit) with its housing at station 120 and the reference_D's
   drive train (screw, nut, tube, rod) at their stations.
"""
from __future__ import annotations

import itertools
import json
import math
import os
import sys
import time
from multiprocessing import Pool

import numpy as np

import a3_fit_survey as a3
import a4_lever as L
import a6_spring as a6
import anklegeom as g
import anklelib as k

OUT = k.HERE / "out"
T5 = g.SHELL_MM
PRE = "cubemars-"
KITS = ["ri50-kv100", "ri60-kv120", "ri70-kv95", "ri75-ph-kv70-welded", "ri80-v2-kv75", "ri85-ph-kv85-welded", "ro60-kv115-lite", "ro80-kv105-lite"]
NS = (1, 2, 3, 4, 5)
ETA = 0.90                                              # [est.] one external stage (a2 / a4 / a6)
HOUSING_LEN_MM, SPACING_MM = 24.0, 4.0                  # [est.] housing allowance once; spacing per extra kit
V60 = 1.25                                              # sens_60v: both cited speeds x 60/48 (a sensitivity, not the rule)
SPRINGS = (200.0, 300.0)                                # a6 S1, q0 = 0
GRID = np.geomspace(1.0, 200.0, 61)
REFINE, FINAL_STEP = 11, 0.003
VARIANTS = [(b, v, s) for b in ("D", "A") for v in ("nom", "sag", "v60") for s in (0.0,)] + \
           [(b, v, s) for b in ("D", "A") for v in ("nom", "sag") for s in SPRINGS]
LEADS = (4.0, 5.0, 8.0, 10.0)
STATIONS = tuple(float(s) for s in range(60, 301, 10))
DXS = (-10.0, -5.0, 0.0, 5.0, 10.0)
DYS = (-5.0, 0.0, 5.0)
OPTIONS = ("centre", "lower_end")
FIT_STEP = 10.0
REFINE_FROM = 2.0                                       # refine the fit to 1 mm around the 10 mm grid's best when it keeps >= 2 mm
SLAB_MM = 409.0
THIGH_M = 0.3996
STEEL = 7850.0
NUT_LEN_MM, JOURNAL_MM = 54.0, 40.0                     # knee: cited nut length, [est.] journals
NUT_KG, HOUSING_KG, TUBE_KG = 0.15, 0.35, 0.20          # knee's [est.] lines
HOUSING_REF_LEN = 55.5                                  # RI85-PH housed length (31.5 + 24), the knee's housing line
ROD_D_MM = 10.0
RO100 = "ro100-kv55-lite"
_TR: dict = {}


# ---------------------------------------------------------------------------------------------------------------- the tandem

def tandem(m: dict, n: int) -> dict:
    """n identical kits on one shaft (see the module docstring): exactly the keys the rows read are scaled."""
    out = dict(m)
    out.update(T_cont=n * m["T_cont"], T_peak=None if m["T_peak"] is None else n * m["T_peak"],
               J_rotor=None if m["J_rotor"] is None else n * m["J_rotor"], J_output=None if m["J_output"] is None else n * m["J_output"],
               km=None if not m["km"] else m["km"] * math.sqrt(n), mass_kg=None if m["mass_kg"] is None else n * m["mass_kg"],
               length_mm=None if m["length_mm"] is None else n * m["length_mm"] + SPACING_MM * (n - 1),
               price_usd=None if m["price_usd"] is None else n * m["price_usd"], n=n, kit=m["id"], id=f"{m['id']} x{n}")
    return out


def speeds(m: dict, f: float) -> dict:
    return dict(m, w_noload=m["w_noload"] * f, w_rated=m["w_rated"] * f)


def variant_motor(m: dict, v: str) -> dict:
    return {"nom": m, "sag": speeds(m, L.BUS_SAG), "v60": speeds(m, V60)}[v]


def body(eid: str, n: int, bare=False) -> tuple:
    gm = g.motor(PRE + eid)
    if bare:
        return gm["od_mm"], n * gm["length_mm"] + SPACING_MM * (n - 1)
    od, _ = g.housing(gm)
    return od, n * gm["length_mm"] + HOUSING_LEN_MM + SPACING_MM * (n - 1)


# ---------------------------------------------------------------------------------------------------------------- 1. screen

def screen_trials(spring_k: float) -> dict:
    key = ("spring", spring_k)
    if key not in _TR:
        base = {sp: k._trials(sp) for sp in k.SIZING_SPEEDS}
        _TR[key] = base if spring_k == 0 else {sp: a6.with_spring(t, "S1", spring_k, 0.0) for sp, t in base.items()}
    return _TR[key]


def evaluate(m: dict, trs: dict, basis: str, N: float, eta: float = ETA, j_extra: float = 0.0) -> dict:
    with np.errstate(invalid="ignore", divide="ignore"):
        return k._combine({sp: k.rows(k.map_1dof(t, basis, m, float(N), eta, j_extra), m) for sp, t in trs.items()})


def best_ratio(f, extra=()) -> tuple:
    """Minimise f(N)['worst_u'] on GRID, refine (a2_screen's rule), then also try the `extra` candidates. Returns (N, result)."""
    us = [f(N)["worst_u"] for N in GRID]
    i = int(np.argmin(us))
    bN, bu = float(GRID[i]), float(us[i])
    step = math.log(GRID[1] / GRID[0])
    while step > FINAL_STEP:
        lo, hi = max(math.log(GRID[0]), math.log(bN) - step), min(math.log(GRID[-1]), math.log(bN) + step)
        for N in np.exp(np.linspace(lo, hi, REFINE)):
            u = f(N)["worst_u"]
            if u < bu:
                bN, bu = float(N), float(u)
        step = 2.0 * step / (REFINE - 1)
    for N in extra:
        u = f(N)["worst_u"]
        if u < bu:
            bN, bu = float(N), float(u)
    return bN, f(bN)


def screen_task(args):
    """One kit and one variant, n = 1..5 in order (each n's search includes the previous best N scaled by sqrt((n-1)/n))."""
    eid, (basis, v, sk) = args
    kit = k.motor(PRE + eid)
    trs = screen_trials(sk)
    out, prev = {}, None
    fixed = {}
    for n in NS:
        m = variant_motor(tandem(kit, n), v)
        extra = () if prev is None else (prev * math.sqrt((n - 1) / n),)
        N, r = best_ratio(lambda N, m=m: evaluate(m, trs, basis, N), extra)
        prev = N
        out[n] = {"N": N, "u": r["worst_u"], "row": r["worst_row"], **{x: r[x] for x in k.ROWS}, "at_speed": r["at_speed"][r["worst_row"]],
                  "N_at_grid_edge": bool(N <= GRID[0] * 1.0001 or N >= GRID[-1] / 1.0001)}
    N1 = out[1]["N"]
    for n in NS:
        r = evaluate(variant_motor(tandem(kit, n), v), trs, basis, N1)
        fixed[n] = {"thermal": r["thermal"], "recurring_peak": r["recurring_peak"], "envelope": r["envelope"]}
    return eid, (basis, v, sk), out, {"N": N1, "by_n": fixed}


def vkey(basis, v, sk) -> str:
    return f"{basis}_{v}" + ("" if sk == 0 else f"_spring{sk:g}")


# ---------------------------------------------------------------------------------------------------------------- 2. inline fit

def fit_task(args):
    eid, n, variant = args
    od, length = body(eid, n, bare=variant == "bare")
    lo = max(40.0, math.ceil(length / 2.0 / FIT_STEP) * FIT_STEP)
    hi = math.floor((SLAB_MM - length / 2.0) / FIT_STEP) * FIT_STEP
    per = {}

    def at(s):
        r = a3.place(od, length, s, "inline")
        if r["knee_clearance_mm"] < 0.0:
            r = a3.place(od, length, s, "inline", keep=True, start=r["centre_mm"] + (r["tilt_deg"] or [0.0, 0.0]))
        ok = r["margin_mm"] is not None and r["knee_clearance_mm"] >= 0.0
        per[s] = {"margin_mm": r["margin_mm"] if ok else None, "raw_margin_mm": r["raw_margin_mm"], "knee_clearance_mm": r["knee_clearance_mm"],
                  "slab_overrun_mm": r["slab_overrun_mm"], "centre_mm": r["centre_mm"], "tilt_deg": r["tilt_deg"]}

    for s in np.arange(lo, hi + 1e-9, FIT_STEP):
        at(float(s))
    good = [s for s in per if per[s]["margin_mm"] is not None]
    coarse_best = max(good, key=lambda s: per[s]["margin_mm"]) if good else None
    if coarse_best is not None and per[coarse_best]["margin_mm"] >= REFINE_FROM:      # 1 mm refinement around the coarse best
        lo_r, hi_r = max(40.0, length / 2.0), SLAB_MM - length / 2.0
        for d in range(-9, 10):
            s = coarse_best + d
            if d != 0 and lo_r <= s <= hi_r and s not in per:
                at(float(s))
    good = [s for s in per if per[s]["margin_mm"] is not None]
    best = max(good, key=lambda s: per[s]["margin_mm"]) if good else None

    def span(req):
        s = sorted(x for x in per if per[x]["margin_mm"] is not None and per[x]["margin_mm"] >= req)
        if not s:
            return None
        inside = [x for x in per if s[0] <= x <= s[-1]]
        return {"from_mm": s[0], "to_mm": s[-1], "contiguous": len(inside) == len(s), "body_extent_mm": [s[0] - length / 2.0, s[-1] + length / 2.0]}
    return eid, n, variant, {"od_mm": od, "length_mm": length, "centre_stations_mm": [lo, hi] if hi >= lo else None,
                             "best": None if best is None else {"station_mm": best, **per[best]},
                             "best_on_10mm_grid_mm": None if coarse_best is None else per[coarse_best]["margin_mm"],
                             "span_5mm": span(T5), "span_3mm": span(3.0),
                             "by_station": {f"{s:g}": [per[s]["margin_mm"], per[s]["knee_clearance_mm"]] for s in sorted(per)}}


# ---------------------------------------------------------------------------------------------------------------- 3. lever geometry

def axis_unit(P, pin, pf=0.0, ie=0.0):
    return L.direction(P, pin, pf, ie)


def motor_fit_off(P, a_foot, od, length, t_off, exact=True) -> dict:
    """a4_lever.motor_fit with the body's centre at P - t_off u (u: P -> pin, at each motor pose)."""
    P = np.asarray(P, float)
    poses = []
    for pf, ie in L.MOTOR_POSES:
        u = axis_unit(P, a_foot, pf, ie)
        c = P - t_off * u
        rx, ry = L.euler_for(u)
        poses.append([float(c[0]), float(c[1]), float(c[2]), rx, ry, 0.0])
    poses = np.array(poses)
    if exact:
        m, ov = g.shank_margins(L.cyl_points(od, length, 3.0), poses)
        if min(float(m.min()), -float(ov.max()) if ov.max() > 1e-9 else np.inf) < T5 - 1.0:
            exact = False
    if exact:
        from envelope import oracle
        o = oracle.clearance(g.segments()[0], [{"type": "cylinder", "diameter": od, "length": length, "name": "motor"}], poses)
        mg, over, st = o["margin_mm"], o["slab_overrun_mm"], o["station_mm"]
    else:
        m, ov = g.shank_margins(L.cyl_points(od, length, 3.0), poses)
        mg, over, st = float(m.min()), float(ov.max()), None
    kc = float(g.knee_clearance(L.cyl_points(od, length, 2.0 if exact else 3.0), poses, L.KNEE_R).min())
    eff = mg if over <= 1e-9 else min(mg, -over)
    return {"margin_mm": float(eff), "raw_margin_mm": float(mg), "slab_overrun_mm": float(over), "binding_station_mm": st,
            "knee_clearance_mm": kc, "exact": exact}


def slacks(kin, fit, seg) -> dict:
    return {"motor": fit["margin_mm"] - T5, "knee": fit["knee_clearance_mm"], "tube": seg["tube_mm"] - T5, "rod_end": seg["rod_end_room_mm"],
            "rod10_full": seg["rod10"]["full"] - T5, "dc": kin["dc_ratio"] - L.B5_RATIO}


def geom_task(args):
    """One (pin, trunnion): kinematics, then for every lever body and trunnion option the B2-B4 numbers (B1 applied to the pin list)."""
    gi, pin, P, station, dx, bodies = args
    kin = L.kin_summary(P, pin)
    rec = {"gi": gi, "pin": pin, "P": P, "station": station, "dx": dx, "kin": kin, "b": {}}
    if kin["dc_ratio"] < L.B5_RATIO:
        return rec
    tube_len = kin["stroke_mm"] + L.NUT_MM
    lp = L.length_grad(P, pin, np.radians([p for p, _ in L.POSES]), np.radians([i for _, i in L.POSES]))[0]
    prof = None
    u0 = axis_unit(P, pin)
    rx0, ry0 = L.euler_for(u0)
    for bkey, od, lm in bodies:
        for opt in OPTIONS:
            t_off = 0.0 if opt == "centre" else lm / 2.0
            s0 = lm / 2.0 - t_off
            room = float(lp.min() - (s0 + tube_len) - L.ROD_END_MM)
            if room < 0.0:                     # B4 rod-end room fails (exact: the same POSES lengths segment_margins uses)
                rec["b"][(bkey, opt)] = {"pruned": "rod_end", "value": room}
                continue
            c = np.asarray(P, float) - t_off * u0
            m0, ov0 = g.shank_margins(L.cyl_points(od, lm, 3.0), np.array([[c[0], c[1], c[2], rx0, ry0, 0.0]]))
            v0 = float(m0[0]) if ov0[0] <= 1e-9 else min(float(m0[0]), -float(ov0[0]))
            if v0 < T5 - 1.0:                  # B3 fails at the neutral pose already (the 3 mm sample reads high: a4's screen argument)
                rec["b"][(bkey, opt)] = {"pruned": "motor", "value": v0}
                continue
            if prof is None:
                prof = L.line_profile(P, pin)
            seg = L.segment_margins(prof, 2.0 * s0, tube_len)
            fit = motor_fit_off(P, pin, od, lm, t_off)
            rec["b"][(bkey, opt)] = {"fit": fit, "seg": seg}
    return rec


def adm(rec, bkey, opt, pose_set="full") -> bool:
    if rec["kin"]["dc_ratio"] < L.B5_RATIO:
        return False
    e = rec["b"].get((bkey, opt))
    if e is None or "fit" not in e:
        return False
    f, s = e["fit"], e["seg"]
    return bool(f["margin_mm"] >= T5 and f["knee_clearance_mm"] >= 0.0 and s["tube_mm"] >= T5 and s["rod_end_room_mm"] >= 0.0
                and s["rod10"][pose_set] >= T5)


def compromise_score(rec, bkey, opt):
    """(least mm slack, binding) with B5 required; None if B5 fails."""
    if rec["kin"]["dc_ratio"] < L.B5_RATIO:
        return None
    e = rec["b"].get((bkey, opt))
    if e is None or "fit" not in e:          # pruned entries carry one constraint only; the compromise ranks fully evaluated geometries
        return None
    s = slacks(rec["kin"], e["fit"], e["seg"])
    s.pop("dc")
    b = min(s, key=lambda x: s[x])
    return s[b], b


# ---------------------------------------------------------------------------------------------------------------- 3. lever rows

def rows_task(args):
    """Every lead of one geometry for one tandem: worst u on A and D, and at the sag where the nominal passes (a4.rows_task)."""
    gi, P, pin, m, group = args
    trs = L.trials(group)
    cache, out = {}, []
    ms = L.sag(m)
    for lead in LEADS:
        rec = {"gi": gi, "lead": lead}
        for basis in ("A", "D"):
            r = L.rows_1dof(m, basis, P, pin, lead, trs, cache=cache)
            rec[basis], rec[basis + "_row"] = r["worst_u"], r["worst_row"]
            rec[basis + "_sag"] = L.rows_1dof(ms, basis, P, pin, lead, trs, cache=cache)["worst_u"] if r["worst_u"] <= 1.0 else None
        out.append(rec)
    return out


def capsule_off(P, pin, s0, tube_len, dia) -> dict:
    return L.capsule_check(P, pin, 2.0 * s0, tube_len, dia)


def ref_detail(m, P, pin, lead) -> dict:
    """a4_lever.ref_detail for a tandem dict m."""
    trs = L.trials()
    out = {}
    for basis in ("A", "D"):
        r = L.rows_1dof(m, basis, P, pin, lead, trs)
        rs = L.rows_1dof(L.sag(m), basis, P, pin, lead, trs)
        sens = L.rows_1dof(m, basis, P, pin, lead, trs, eta=L.ETA_SENS)
        lf = L.life(trs["1.4"], basis, P, pin, lead)
        if lf["Ca_n"] is None:
            lf["u_life"], lf["Ca_source"] = None, "source needed (no cited Ca at this lead)"
        # adr-0046 D2: the largest single-trial RMS of each case, as information
        trial_rms = {}
        for sp, tr in trs.items():
            arr = 2.0 * math.pi / lead * L.length_grad(P, pin, tr["q_pf"], 0.0)[1]
            port = k.map_1dof(tr, basis, m, lambda q, arr=arr: arr, L.ETA_SCREW, L.J_SCREW)
            trial_rms[sp] = float(np.sqrt((port["torque"] ** 2).mean(axis=1)).max())
        out[basis] = {**{x: r[x] for x in k.ROWS}, "worst_row": r["worst_row"], "worst_u": r["worst_u"], "at_speed": r["at_speed"],
                      "at_bus_sag": {**{x: rs[x] for x in k.ROWS}, "worst_row": rs["worst_row"], "worst_u": rs["worst_u"]},
                      "eta_0.85_worst_u": sens["worst_u"], "life": lf,
                      "dissipation_w": {sp: d["dissipation_w"] for sp, d in r["detail"].items()},
                      "omega_max_over_noload": max(d["omega_max"] / d["omega_noload"] for d in r["detail"].values()),
                      "inertia_share_of_peak_p95": {sp: d["inertia_share_of_peak_p95"] for sp, d in r["detail"].items()},
                      "largest_single_trial_rms_nm": trial_rms, "pooled_rms_nm": {sp: d["rms"] for sp, d in r["detail"].items()}}
    N = {f"{a:g}": abs(2.0 * math.pi / lead * float(L.length_grad(P, pin, math.radians(a), 0.0)[1])) for a in L.N_ANGLES}
    out["N"] = N
    out["torque_at_T_rep_nm"] = {a: k.rep_torque(m) * n * L.ETA_SCREW for a, n in N.items()}
    out["torque_at_T_cont_nm"] = {a: m["T_cont"] * n * L.ETA_SCREW for a, n in N.items()}
    return out


# ---------------------------------------------------------------------------------------------------------------- 4. mass

def mass_rollup(kit_eid, n, P, pin, kin, lm_housed, t_off, motor_mass=None, label=None) -> dict:
    """The knee's roll-up lines (see the docstring), each with its position s along the actuator line from P (neutral pose)."""
    P = np.asarray(P, float)
    u = axis_unit(P, pin)
    s0 = lm_housed / 2.0 - t_off
    tube_len = kin["stroke_mm"] + L.NUT_MM
    screw_len = kin["stroke_mm"] + NUT_LEN_MM + JOURNAL_MM
    s_nut = s0 + L.NUT_MM / 2.0 + (kin["l0_mm"] - kin["l_min_mm"])
    rod_len = max(kin["l0_mm"] - s_nut, 0.0)
    km_ = k.motor(PRE + kit_eid)["mass_kg"] * n if motor_mass is None else motor_mass
    lines = [(label or f"motor, {n} x {kit_eid}", km_, "catalog", -t_off),
             (f"screw, 16 mm steel, {screw_len:.0f} mm", math.pi / 4 * 0.016 ** 2 * screw_len / 1000 * STEEL, "derived (solid), [est.] journals",
              s0 + screw_len / 2.0),
             ("ball nut", NUT_KG, "[est.] (knee)", s_nut),
             (f"housing, bearings, trunnion ({lm_housed:.0f} mm)", HOUSING_KG * lm_housed / HOUSING_REF_LEN, "[est.] knee 0.35 kg x length / 55.5 mm", -t_off),
             ("nut tube, rod end, pin and lug", TUBE_KG, "[est.] (knee)", s0 + tube_len / 2.0),
             (f"rod, 10 mm steel, {rod_len:.0f} mm", math.pi / 4 * (ROD_D_MM / 1000) ** 2 * rod_len / 1000 * STEEL, "[est.] material, diameter",
              (s_nut + kin["l0_mm"]) / 2.0)]
    return finish_rollup([{"item": a, "kg": b, "basis": c, "station_mm": float(-(P + s * u)[2])} for a, b, c, s in lines])


def finish_rollup(lines) -> dict:
    m = sum(x["kg"] for x in lines)
    st = sum(x["kg"] * x["station_mm"] for x in lines) / m
    mot = [x for x in lines if x["item"].startswith("motor") or x["item"].startswith("housing")]
    mm = sum(x["kg"] for x in mot)
    sm = sum(x["kg"] * x["station_mm"] for x in mot) / mm
    return {"lines": lines, "total_kg": m, "com_station_mm": st, "I_knee_kgm2": m * (st / 1000) ** 2, "I_hip_kgm2": m * (THIGH_M + st / 1000) ** 2,
            "motor_and_housing": {"kg": mm, "station_mm": sm, "I_knee_kgm2": mm * (sm / 1000) ** 2, "I_hip_kgm2": mm * (THIGH_M + sm / 1000) ** 2}}


def ro100_rollup(ref_roll) -> dict:
    """A single ro100-lite, housed, at station 120 with ref_roll's drive train (screw, nut, tube, rod) at their stations. Does not fit."""
    gm = g.motor(PRE + RO100)
    od, lh = g.housing(gm)
    lines = [{"item": "motor, 1 x ro100-kv55-lite (does not fit; reference only)", "kg": gm["mass_kg"], "basis": "catalog", "station_mm": 120.0},
             {"item": f"housing ({lh:.0f} mm)", "kg": HOUSING_KG * lh / HOUSING_REF_LEN, "basis": "[est.] knee 0.35 kg x length / 55.5 mm", "station_mm": 120.0}]
    lines += [x for x in ref_roll["lines"] if not (x["item"].startswith("motor") or x["item"].startswith("housing"))]
    return dict(finish_rollup(lines), housed_mm=[od, lh], drive_train_from="the reference's screw, nut, tube and rod at their stations")


# ---------------------------------------------------------------------------------------------------------------- main

def main() -> None:
    t0 = time.time()
    workers = int(os.environ.get("A5_WORKERS", "4"))
    g.segments()
    L.trials()
    for sk in SPRINGS:
        screen_trials(sk)
    screen_trials(0.0)
    res = {"schema": "dg-004-ankle-a5-tandem/1", "kits": KITS, "n": list(NS), "shell_mm": T5,
           "constants": {"eta_stage_screen": ETA, "housing_len_allowance_mm": HOUSING_LEN_MM, "spacing_mm": SPACING_MM, "bus_sag": L.BUS_SAG,
                         "sens_60v_speed_factor": V60, "springs_S1_q0_0_k": SPRINGS, "ratio_grid": [float(GRID[0]), float(GRID[-1]), len(GRID)],
                         "leads_mm": LEADS, "stations_mm": STATIONS, "dx_mm": DXS, "options": OPTIONS, "eta_screw": L.ETA_SCREW,
                         "screw_inertia_kgm2": L.J_SCREW, "thigh_m": THIGH_M,
                         "est_tags": ["tandem model (equal sharing, no thermal interaction)", "housing 24 mm once + 4 mm per extra kit", "eta 0.90",
                                      "bus sag scaling", "screw inertia", "tube, nut, rod-end allowances", "mass lines (knee) and rod line",
                                      "housing mass scaled with length"]}}
    pool = Pool(workers)

    # ---------------- 1. screen
    out = pool.map(screen_task, [(e, v) for e in KITS for v in VARIANTS], chunksize=1)
    scr = {e: {} for e in KITS}
    fixed = {e: {} for e in KITS}
    for eid, v, o, fx in out:
        scr[eid][vkey(*v)] = {str(n): o[n] for n in NS}
        th = [fx["by_n"][n]["thermal"] for n in NS]
        rp = [fx["by_n"][n]["recurring_peak"] for n in NS]
        fixed[eid][vkey(*v)] = {"N": fx["N"], "thermal": th, "recurring_peak": rp, "envelope": [fx["by_n"][n]["envelope"] for n in NS],
                                "thermal_monotone": all(b <= a + 1e-12 for a, b in zip(th, th[1:])),
                                "recurring_peak_monotone": all(b <= a + 1e-12 for a, b in zip(rp, rp[1:]))}
    smallest = {}
    for e in KITS:
        sm = {}
        for name, key in (("D", "D_nom"), ("A", "A_nom"), ("D_sag", "D_sag"), ("A_sag", "A_sag"), ("D_60v", "D_v60"), ("A_60v", "A_v60")):
            sm[name] = next((n for n in NS if scr[e][key][str(n)]["u"] <= 1.0), None)
        smallest[e] = sm
    a2 = json.loads((OUT / "a2_screen.json").read_text(encoding="utf-8"))["entries"]
    res["screen"] = {"by_kit": scr, "smallest_passing_n": smallest, "fixed_ratio_check": fixed,
                     "a2_n1_real_u": {e: {b: a2[PRE + e]["single"][b]["real"]["u"] for b in ("A", "D")} for e in KITS},
                     "note": "variants: <basis>_<nom|sag|v60>[_spring<k>]; v60 = sens_60v (both cited speeds x 1.25), not the rule"}
    t_screen = time.time() - t0

    # ---------------- 2. inline fit
    fout = pool.map(fit_task, [(e, n, var) for e in KITS for n in NS for var in ("housed", "bare")], chunksize=1)
    fits = {e: {} for e in KITS}
    for eid, n, var, r in fout:
        fits[eid].setdefault(str(n), {})[var] = r
    for e in KITS:
        for n in NS:
            fits[e][str(n)]["bare"]["flag"] = "upper bound: bare kits, no housing"
    res["inline_fit"] = {"method": "a3_fit_survey.place (inline, tilt <= 10 deg, free centre, oracle margin) at centre stations every 10 mm; knee keep-out "
                                   "r 42 mm as a3 (free first, re-placed with the keep-out where it intrudes); margin null = slab overrun or keep-out",
                         "by_kit": fits}
    t_fit = time.time() - t0

    # ---------------- 3. lever: bodies
    lever_bodies, pruned = [], {}
    for e in KITS:
        fit5 = lambda n: fits[e][str(n)]["housed"]["span_5mm"] is not None  # noqa: E731  (any centre station, 10 mm grid or 1 mm refinement)
        cands = [n for n in NS if scr[e]["D_sag"][str(n)]["u"] <= 1.0 and fit5(n)]
        if not cands:
            pruned[e] = "no n passes D at the sag with a housed 5 mm inline fit"
            continue
        n0 = cands[0]
        sel = [n0] + ([n0 + 1] if n0 + 1 in NS and fit5(n0 + 1) else [])
        pruned[e] = f"searched n = {sel}; " + ("" if len(sel) == 2 or n0 == NS[-1] else f"n = {n0 + 1} has no housed 5 mm inline fit; ") + \
            "other n not searched"
        for n in sel:
            lever_bodies.append((f"{e}|{n}", e, n))
    bodies = [(bk, *body(e, n)) for bk, e, n in lever_bodies]
    pins = []
    for x, z in itertools.product(L.PIN_X, L.PIN_Z):
        if float(g.margin_foot([[x, 0.0, z]])[0]) >= L.PIN_R1 + T5:
            pins.append([x, 0.0, z])
    trunnions = []
    for st in STATIONS:
        cx, cy = L.lc_centre(st)
        for dx, dy in itertools.product(DXS, DYS):
            trunnions.append((st, (dx, dy), [cx + dx, cy + dy, -st]))
    tasks = [(gi, pin, P, st, dx, bodies) for gi, (pin, (st, dx, P)) in enumerate(itertools.product(pins, trunnions))]
    geoms = pool.map(geom_task, tasks, chunksize=4) if bodies else []
    t_geom = time.time() - t0

    tand = {bk: tandem(k.motor(PRE + e), n) for bk, e, n in lever_bodies}
    adm_list = {bk: [(r["gi"], opt) for r in geoms for opt in OPTIONS if adm(r, bk, opt)] for bk, _, _ in lever_bodies}
    jobs, job_keys = [], []
    for bk, _, _ in lever_bodies:
        for gi in sorted({gi for gi, _ in adm_list[bk]}):
            jobs.append((gi, geoms[gi]["P"], geoms[gi]["pin"], tand[bk], None))
            job_keys.append(bk)
    rows_out = pool.map(rows_task, jobs, chunksize=2)
    rows_by = {bk: [] for bk, _, _ in lever_bodies}
    for bk, chunk in zip(job_keys, rows_out):
        rows_by[bk].extend(chunk)
    t_rows = time.time() - t0

    lever = {"grid": {"pins_admissible": len(pins), "stations_mm": STATIONS, "dx_mm": DXS, "dy_mm": DYS, "options": OPTIONS, "leads_mm": LEADS,
                      "trunnion_rule": "x, y = the 5 mm section's largest-circle centre at the trunnion station (+ dx, + dy); z = -station",
                      "option_rule": "centre: body centred on the trunnion (a4); lower_end: trunnion at the body's lower face, body above it",
                      "geometries_total": len(geoms), "dead_centre_ok": sum(r["kin"]["dc_ratio"] >= L.B5_RATIO for r in geoms)},
             "pruned": pruned, "bodies": {}}

    def full_ref(bk, gi, opt, lead):
        e, n = bk.split("|")[0], int(bk.split("|")[1])
        rec = geoms[gi]
        od, lm = body(e, n)
        t_off = 0.0 if opt == "centre" else lm / 2.0
        s0 = lm / 2.0 - t_off
        bb = rec["b"][(bk, opt)]
        tube_len = rec["kin"]["stroke_mm"] + L.NUT_MM
        pmf = float(g.margin_foot([rec["pin"]])[0])
        d = {"kit": e, "n": n, "gi": gi, "option": opt, "pin_foot_mm": rec["pin"], "pin_margin_foot_mm": pmf, "trunnion_mm": rec["P"],
             "station_mm": rec["station"], "dx_mm": rec["dx"], "lead_mm": lead, "kin": rec["kin"], "housed_mm": [od, lm], "tube_len_mm": tube_len,
             "B": {"B1_pin_margin_minus_radius_mm": pmf - L.PIN_R1, "B2_rod_axis": {f"{x:.0f}": bb["seg"][f"rod{x:.0f}"] for x in L.RODS},
                   "B2_rod_capsule_oracle": {f"{x:.0f}": capsule_off(rec["P"], rec["pin"], s0, tube_len, x) for x in L.RODS},
                   "B3_motor_housed": bb["fit"], "B4_tube_mm": bb["seg"]["tube_mm"], "B4_rod_end_room_mm": bb["seg"]["rod_end_room_mm"],
                   "B5_dc_ratio": rec["kin"]["dc_ratio"], "B5_dc_at_deg": rec["kin"]["dc_at_deg"]},
             "admissible_full": adm(rec, bk, opt, "full"), "admissible_ie0": adm(rec, bk, opt, "ie0")}
        d.update(ref_detail(tand[bk], rec["P"], rec["pin"], lead))
        d["mass"] = mass_rollup(e, n, rec["P"], rec["pin"], rec["kin"], lm, t_off)
        return d

    hold_jobs = []
    for bk, e, n in lever_bodies:
        rr = rows_by[bk]
        opt_of = {}
        for gi, opt in adm_list[bk]:
            opt_of.setdefault(gi, []).append(opt)
        ent = {"housed_mm": list(body(e, n)), "motor": {x: tand[bk][x] for x in ("T_cont", "T_peak", "J_output", "km", "mass_kg", "w_noload", "w_rated")},
               "admissible_by_option": {o: sum(1 for _, oo in adm_list[bk] if oo == o) for o in OPTIONS},
               "admissible_ie0_geometries": sum(1 for r in geoms for o in OPTIONS if adm(r, bk, o, "ie0")),
               "counts": {"admissible_geometries": len({gi for gi, _ in adm_list[bk]}), "admissible_with_lead": len(rr),
                          "pass_D": sum(r["D"] <= 1 for r in rr), "pass_D_sag": sum((r["D_sag"] or 9) <= 1 for r in rr),
                          "pass_A": sum(r["A"] <= 1 for r in rr), "pass_A_sag": sum((r["A_sag"] or 9) <= 1 for r in rr),
                          "best_A": min((r["A"] for r in rr), default=None), "best_D": min((r["D"] for r in rr), default=None)},
               "by_lead": {f"{ld:g}": {"best_D": min((r["D"] for r in rr if r["lead"] == ld), default=None),
                                       "best_A": min((r["A"] for r in rr if r["lead"] == ld), default=None)} for ld in LEADS}}
        comp = {}
        for o in OPTIONS:
            best = None
            for r in geoms:
                sc = compromise_score(r, bk, o)
                if sc is not None and (best is None or sc[0] > best[0]):
                    best = (sc[0], sc[1], r["gi"])
            if best is not None:
                bb = geoms[best[2]]["b"][(bk, o)]
                comp[o] = {"least_slack_mm": best[0], "binding": best[1], "gi": best[2], "station_mm": geoms[best[2]]["station"],
                           "dx_dy_mm": geoms[best[2]]["dx"], "pin_foot_mm": geoms[best[2]]["pin"],
                           "slacks": None if "fit" not in bb else slacks(geoms[best[2]]["kin"], bb["fit"], bb["seg"])}
        ent["best_compromise_by_option"] = comp
        pc = {}
        for r in geoms:
            for o in OPTIONS:
                e_ = r["b"].get((bk, o))
                key = "dead_centre" if r["kin"]["dc_ratio"] < L.B5_RATIO else ("evaluated" if e_ and "fit" in e_ else f"pruned_{e_['pruned']}")
                pc.setdefault(o, {}).setdefault(key, 0)
                pc[o][key] += 1
        ent["geometry_counts_by_option"] = pc
        if not rr:
            ent["no_admissible"] = True
            det = {}
            for o, c_ in comp.items():               # rows and mass at the best compromise (NOT admissible): the lead with the lowest D at the sag
                gi = c_["gi"]
                ds = {ld: L.rows_1dof(L.sag(tand[bk]), "D", geoms[gi]["P"], geoms[gi]["pin"], ld, L.trials())["worst_u"] for ld in LEADS}
                ld = min(LEADS, key=lambda x: (ds[x], x))
                det[o] = dict(full_ref(bk, gi, o, ld), admissible=False, lead_rule="lowest D at the bus sag over the leads",
                              D_sag_by_lead={f"{x:g}": v for x, v in ds.items()})
            ent["best_compromise_detail"] = det
            lever["bodies"][bk] = ent
            continue
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            passing = [r for r in rr if r[b + "_sag"] is not None and r[b + "_sag"] <= 1.0]
            best = min(passing, key=lambda r: r[b + "_sag"]) if passing else min(rr, key=lambda r: r[b])
            opt = "centre" if "centre" in opt_of[best["gi"]] else opt_of[best["gi"]][0]
            ent[name] = {"gi": best["gi"], "lead": best["lead"], "option": opt, "options_admissible": opt_of[best["gi"]], "passes": bool(passing),
                         "rank_value": best[b + "_sag"] if passing else best[b],
                         "rank_on": f"{b} at bus sag" if passing else f"{b} nominal (nothing passes at the sag)"}
            ent[name].update(full_ref(bk, best["gi"], opt, best["lead"]))
        lever["bodies"][bk] = ent
        gis = sorted({r["gi"] for r in rr})
        for grp in (0, 1):
            for gi in gis:
                hold_jobs.append(((bk, grp), (gi, geoms[gi]["P"], geoms[gi]["pin"], tand[bk], grp)))
    hout = pool.map(rows_task, [j for _, j in hold_jobs], chunksize=2)
    pool.close()
    pool.join()
    per = {}
    for (key, _), chunk in zip(hold_jobs, hout):
        per.setdefault(key, {}).update({(r["gi"], r["lead"]): r for r in chunk})
    holds = []
    for bk, _, _ in lever_bodies:
        if (bk, 0) not in per:
            continue
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            for pick, held in ((0, 1), (1, 0)):
                P_, H_ = per[(bk, pick)], per[(bk, held)]
                passing = [kk for kk, r in P_.items() if r[b + "_sag"] is not None and r[b + "_sag"] <= 1.0]
                kb = min(passing, key=lambda kk: P_[kk][b + "_sag"]) if passing else min(P_, key=lambda kk: P_[kk][b])
                hs, ps = dict(H_[kb]), dict(P_[kb])
                for rec_, grp_ in ((hs, held), (ps, pick)):
                    if rec_[b + "_sag"] is None:
                        rec_[b + "_sag"] = L.rows_1dof(L.sag(tand[bk]), b, geoms[kb[0]]["P"], geoms[kb[0]]["pin"], kb[1], L.trials(grp_))["worst_u"]
                holds.append({"body": bk, "rule": name, "picked_on_group": pick, "scored_on_group": held, "gi": kb[0], "lead": kb[1],
                              "passes_on_picking_group": bool(passing), "in_sample": {b: ps[b], b + "_sag": ps[b + "_sag"]},
                              "held_out": {"A": hs["A"], "D": hs["D"], b + "_sag": hs[b + "_sag"]}, "candidates": len(P_),
                              "passing_on_picking_group": len(passing),
                              "of_those_passing_held_out_at_sag": sum((H_[kk][b + "_sag"] or 9) <= 1.0 for kk in passing)})
    full_tr = L.trials()
    subjects = sorted(set(full_tr["1.4"]["subject"]) | set(full_tr["1.6"]["subject"]))
    lever["holdout"] = {"groups": [subjects[0::2], subjects[1::2]], "picks": holds}
    res["lever"] = lever

    # ---------------- 4. mass comparison
    first, tag = next((v["reference_D"] for v in lever["bodies"].values() if "reference_D" in v), None), "reference_D"
    if first is None:
        first = next((v["best_compromise_detail"]["centre"] for v in lever["bodies"].values() if "centre" in v.get("best_compromise_detail", {})), None)
        tag = "best compromise (centre, NOT admissible)"
    res["mass_compare_ro100"] = None if first is None else dict(ro100_rollup(first["mass"]), drive_train_of=f"{first['kit']} x{first['n']} {tag}")
    res["ie_locked_note"] = "skipped (nothing to compute)"
    OUT.mkdir(exist_ok=True)
    (OUT / "a5_tandem.json").write_text(json.dumps(L.rnd(res), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    summary(L.rnd(res))
    print(f"wall seconds (not stored): screen {t_screen:.0f}, fit {t_fit:.0f}, lever geometry {t_geom:.0f}, lever rows {t_rows:.0f}, "
          f"total {time.time() - t0:.0f} on {workers} workers")


# ---------------------------------------------------------------------------------------------------------------- summary

def f2(v):
    return "  -  " if v is None else f"{v:5.2f}"


def print_ref(title: str, r: dict) -> None:
    B, m = r["B"], r["mass"]
    print(f"   {title}: {r['option']} pin ({r['pin_foot_mm'][0]:g},{r['pin_foot_mm'][2]:g}) st {r['station_mm']:g} dxdy {r['dx_mm']} "
          f"lead {r['lead_mm']:g} lever {r['kin']['lever_pf_mm']:.1f} stroke {r['kin']['stroke_mm']:.0f} | motor {B['B3_motor_housed']['margin_mm']:.1f} "
          f"knee {B['B3_motor_housed']['knee_clearance_mm']:.0f} tube {B['B4_tube_mm']:.1f} rod10 {B['B2_rod_axis']['10']['full']:.1f}"
          f"/caps {B['B2_rod_capsule_oracle']['10']['full']:.1f} dc {B['B5_dc_ratio']:.2f}")
    for b in ("D", "A"):
        x, lf = r[b], r[b]["life"]
        print(f"    {b}: env {x['envelope']:.2f} rpk {x['recurring_peak']:.2f} tail {x['tail']:.2f} thm {x['thermal']:.2f} -> {x['worst_u']:.2f} "
              f"({x['worst_row'][:7]}) sag {x['at_bus_sag']['worst_u']:.2f} ({x['at_bus_sag']['worst_row'][:7]}) eta.85 {x['eta_0.85_worst_u']:.2f} "
              f"w/w0 {x['omega_max_over_noload']:.2f} | F p95/max {lf['peak_force_p95_n']:.0f}/{lf['peak_force_max_n']:.0f} N req Ca "
              f"{lf['required_Ca_n']:.0f} N u_life {lf['u_life']}")
    print("    N " + " ".join(f"{a}:{v:.0f}" for a, v in r["N"].items()) + " | Trep " +
          " ".join(f"{v:.0f}" for v in r["torque_at_T_rep_nm"].values()) + " | Tcont " + " ".join(f"{v:.0f}" for v in r["torque_at_T_cont_nm"].values()))
    print(f"    mass {m['total_kg']:.2f} kg (motor+housing {m['motor_and_housing']['kg']:.2f}) CoM st {m['com_station_mm']:.0f} mm, I knee "
          f"{m['I_knee_kgm2']:.4f} hip {m['I_hip_kgm2']:.4f} kg m2")


def summary(res: dict) -> None:
    S, F = res["screen"], res["inline_fit"]["by_kit"]
    print("SCREEN fixed ratio, eta 0.90, worse of 1.4/1.6. Per n: u D / D sag / A / A sag (N on D) | housed inline: best margin mm, 5 mm centre span")
    for e in res["kits"]:
        s = S["by_kit"][e]
        cells = []
        for n in res["n"]:
            c = str(n)
            h = F[e][c]["housed"]
            sp = h["span_5mm"]
            sps = "-" if sp is None else "%.0f-%.0f" % (sp["from_mm"], sp["to_mm"])
            bm = "-" if h["best"] is None else "%.1f" % h["best"]["margin_mm"]
            cells.append(f"n{n} {s['D_nom'][c]['u']:.2f}/{s['D_sag'][c]['u']:.2f}/{s['A_nom'][c]['u']:.2f}/{s['A_sag'][c]['u']:.2f} "
                         f"({s['D_nom'][c]['N']:.0f}) {bm}[{sps}]")
        print(f" {e[:10]:10} " + " | ".join(cells))
    print("smallest passing n (D, A, D sag, A sag; 60 V sens D, A) | spring k200/k300 on D at n=1..5 | bare fit 5 mm span (upper bound) n=1..5")
    for e in res["kits"]:
        sm = S["smallest_passing_n"][e]
        s = S["by_kit"][e]
        spr = " ".join(f"{s['D_nom_spring200'][str(n)]['u']:.2f}/{s['D_nom_spring300'][str(n)]['u']:.2f}" for n in res["n"])
        bsp = [F[e][str(n)]["bare"]["span_5mm"] for n in res["n"]]
        bare = " ".join("-" if x is None else "%.0f-%.0f" % (x["from_mm"], x["to_mm"]) for x in bsp)
        print(f" {e[:10]:10} {sm['D']}/{sm['A']}/{sm['D_sag']}/{sm['A_sag']}; {sm['D_60v']}/{sm['A_60v']} | {spr} | {bare}")
    lv = res["lever"]
    print(f"LEVER: {lv['grid']['pins_admissible']} pins, {lv['grid']['geometries_total']} (pin, trunnion), {lv['grid']['dead_centre_ok']} without dead "
          f"centre. Pruned: " + "; ".join(f"{e[:10]}: {v}" for e, v in lv["pruned"].items()))
    for bk, ent in lv["bodies"].items():
        c = ent["counts"]
        print(f" {bk}: housed {ent['housed_mm'][0]:.1f}x{ent['housed_mm'][1]:.0f} adm {c['admissible_geometries']} geo ({ent['admissible_by_option']}) "
              f"pass D {c['pass_D']} Ds {c['pass_D_sag']} A {c['pass_A']} As {c['pass_A_sag']} best D {f2(c['best_D'])} A {f2(c['best_A'])}")
        if "no_admissible" in ent:
            for o, c_ in ent["best_compromise_by_option"].items():
                sl = c_["slacks"] or {}
                print(f"   nothing admissible; best {o}: least slack {c_['least_slack_mm']:.2f} mm on {c_['binding']} at st {c_['station_mm']:g} dxdy "
                      f"{c_['dx_dy_mm']} pin ({c_['pin_foot_mm'][0]:g},{c_['pin_foot_mm'][2]:g}) | " + " ".join(f"{a} {b:.1f}" for a, b in sl.items()))
            det = ent.get("best_compromise_detail", {}).get("centre")
            if det:
                print_ref("best compromise, centre (NOT admissible)", det)
            continue
        shown = None
        for name in ("reference_D", "reference_A"):
            r = ent[name]
            sig = (r["gi"], r["lead"])
            if sig == shown:
                print(f"   {name}: same as above")
                continue
            shown = sig
            print_ref(f"{name} passes {r['passes']}", r)
    for h in lv["holdout"]["picks"]:
        print(f" holdout {h['body']} {h['rule']} pick {h['picked_on_group']}: gi {h['gi']} L{h['lead']:g} in {h['in_sample']} -> out {h['held_out']} "
              f"({h['passing_on_picking_group']}/{h['candidates']} pass, {h['of_those_passing_held_out_at_sag']} hold)")
    r = res["mass_compare_ro100"]
    if r:
        print(f" ro100-lite at st 120 (does not fit) + {r['drive_train_of']} train: {r['total_kg']:.2f} kg CoM {r['com_station_mm']:.0f} mm I knee "
              f"{r['I_knee_kgm2']:.4f} hip {r['I_hip_kgm2']:.4f}; motor+housing {r['motor_and_housing']['kg']:.2f} kg")


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summary(json.loads((OUT / "a5_tandem.json").read_text(encoding="utf-8")))
    else:
        main()
