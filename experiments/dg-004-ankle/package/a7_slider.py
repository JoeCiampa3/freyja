"""dg-004-ankle A7 (slider-crank): the a5 tandem with the motor and screw FIXED in the shank; the nut travels on the fixed screw axis and a
connecting rod of fixed length joins the nut's pivot to the heel pin (pf only; inversion not driven). Writes out/a7_slider.json, prints a summary.

Run: python experiments/dg-004-ankle/package/a7_slider.py      (needs data/envelope/cache/shank_R.npz, foot_R.npz; A7_WORKERS processes, default 4)
     python experiments/dg-004-ankle/package/a7_slider.py --summary   (reprint from the json)

NOT an admitted element type: adr-0035 D2 lists the elements a map may be built from; a slider-crank (fixed screw + connecting rod) is not one.
The map below is adr-0035 D1's one-DOF form (map_1dof with jac = d(motor angle)/d(pf)), exactly as a4/a5 feed it.

KINEMATICS (exact, 3-D). Screw axis: S0 (the housed body's centre, shank frame) and unit d (the body's axis, pointing DOWN the shank). Nut pivot
P(s) = S0 + s d. Heel pin A(pf, ie) as a4_lever.pin_shank. Rod length Lr: |P(s) - A| = Lr, so with w = A - S0, b = w.d,
disc = b^2 - |w|^2 + Lr^2, s = b - sqrt(disc) (the branch with the nut ABOVE the pin along d); no real root where disc < 0. With r = P - A,
ds/dq = (r . dA/dq) / (r . d) (r . d = -sqrt(disc): dead centre where the rod is perpendicular to the axis). Motor angle 2 pi s / lead, so
jac = 2 pi / lead x ds/dpf (rad/rad). SIGN (as a4): pf > 0 dorsiflexion; for a pin behind the ankle the heel goes down in dorsiflexion, the nut
follows it away from the motor: ds/dpf > 0, LENGTHENING (nut away from the motor) DORSIFLEXES, push-off is carried with the rod in TENSION.
Axial nut force F = tau / (ds/dq) (> 0 compression), rod force F / cos(alpha), nut side force |F| tan(alpha), alpha = angle rod-to-axis.

SEARCH. Bodies: tandems (a5_tandem.tandem, a5's housed body) of ro60-kv115-lite, ri75-ph-kv70-welded, ri70-kv95, n = 3 and 4. Body pose: a5's inline
placement rule (a3_fit_survey.place, inline, tilt <= 10 deg, free centre; re-placed with the knee keep-out where it intrudes) at centre stations
from the start of a5's 3 mm span (out/a5_tandem.json inline_fit housed span_3mm) to its end, step 10 mm, plus a5's best station. Pins: a4's grid
(x -20..-44 step 4, z +10..-40 step 5) with y = 0 and with y = the screw axis's y at the pin's neutral height (`axis`); B1 (margin_foot >= 8 + 5) on
each. Nut neutral (pf = ie = 0) position s_n: s_lo, the s_n at which the nut's highest position over the stroke poses (a4's STROKE_POSES: the full
pose set, pf -62.1..25 at ie 0, ie -25..36.2 at pf 0) just meets rule 6, then s_lo + 30 and s_lo + 60 [design: three rod lengths about 60 mm apart];
Lr = |P(s_n) - A(0, 0)|. Leads 4, 5, 8, 10 mm (Ca cited at 4 and 5 only).

ADMISSIBILITY (5 mm skin margin, union_margin over a4's full pose set unless said; each number stored):
  1 pin:    margin_foot(pin) >= 8 + 5 (a4 B1).
  2 rod:    10 mm rod as the axis at 1 mm less 5 mm (a4's grid method) from P(s) to A at every pose of a4's POSES: full set gates; reduced and ie0
            reported; 12 mm reported; references re-checked on the oracle's capsule sample. A pose without a real root fails.
  3 motor:  the housed tandem at its one fixed pose: oracle margin (a3.place) >= 5, no slab overrun, knee keep-out (42 mm) clearance >= 0.
  4 tube:   20 mm, from the motor's lower face (s = l/2) to s_max + 40 (a4's NUT_MM, as the nut allowance), axis margin less 10 >= 5.
     guide: [est.] a 30 mm cylinder on the axis over the nut's travel, s_min - 20 .. s_max + 20 (nut 40 mm long, pivot at its centre), less 15 >= 5.
  5 dead centre: over pf -62.1..25 at ie 0 (0.5 deg) a real root everywhere, ds/dq of one sign, min |ds/dq| >= 0.20 max; real roots at every
            stroke pose too. Rod angle <= 15 deg over pf -37..27 at ie 0 [design].
  6 travel: s_min - 20 (the nut's upper end at its highest) >= l/2 + 10 (motor face + 10). The lower end holds by construction of the tube.
Reported, not gated: rod-tube interference (the rod's offset from the axis where it crosses the tube's end, less the 5 mm between rod and tube
radii: > 0 means a closed 20 mm tube is struck and needs a slot or an outboard carrier) and the rod angle over the full pose set (ie != 0).

ROWS, LIFE, MASS: as a5 (a4_lever's constants): eta 0.90 (sens 0.85), screw inertia a4.J_SCREW, bus sag both cited speeds x 0.90, worse of 1.4 /
1.6 m/s, bases A and D; life a4's rule on the 1.4 m/s trials with ds/dq for dl/dq. Mass: a5's lines with the stations of the slider (the housing
line keeps the knee's 0.35 kg x length / 55.5 mm, now a fixed mount), the rod line at Lr, plus a linear guide 0.15 kg [est.] at the nut.
Holdout: a5's subject split (pick on one half, score on the other, both ways). Spring: a6 S1, q0 = 0, k 200 / 300 (a5.screen_trials).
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
import a5_tandem as T
import anklegeom as g
import anklelib as k

OUT = k.HERE / "out"
T5 = g.SHELL_MM
PRE = "cubemars-"
CASES = [("ro60-kv115-lite", 3), ("ro60-kv115-lite", 4), ("ri75-ph-kv70-welded", 3), ("ri75-ph-kv70-welded", 4), ("ri70-kv95", 3), ("ri70-kv95", 4)]
LEADS = (4.0, 5.0, 8.0, 10.0)
NEUTRAL_OFFSETS = (0.0, 30.0, 60.0)                     # [design] s_n = s_lo + offset
STATION_STEP = 10.0
NUT_LEN = 40.0                                          # [est.] a4 NUT_MM: nut length; pivot at its centre
TUBE_EXTRA = 40.0                                       # tube end = s_max + 40 (the brief's nut allowance)
FACE_GAP = 10.0                                         # rule 6
GUIDE_D = 30.0                                          # [est.] nut carrier envelope
GUIDE_KG = 0.15                                         # [est.] linear guide
ROD_ANGLE_MAX = 15.0                                    # [design]
ROD_GAP_TUBE = (L.TUBE_D_MM - L.RODS[0]) / 2.0          # 5 mm: rod radius inside the tube radius
Z_PROFILE_END = -530.0                                  # axis profile reaches this shank z (below every pin's reach)
N_ANGLES = (-62.1, -37.0, -20.0, 0.0, 15.0, 25.0)
SPRINGS = (200.0, 300.0)
STAND_ANGLES = (0.0, 10.0)
WALK_PF = L.WALK_PF
DC_PF = L.DC_PF
SP_PF = np.radians([p for p, _ in L.STROKE_POSES])
SP_IE = np.radians([i for _, i in L.STROKE_POSES])
PO_PF = np.radians([p for p, _ in L.POSES])
PO_IE = np.radians([i for _, i in L.POSES])
I_FULL, I_RED, I_IE0 = L.I_FULL, L.I_RED, L.I_IE0
AJC_Z = None
_PLS: list = []
SLACK_TOL = 1e-6                                        # round-off only: s_lo makes the travel slack exactly 0 by construction


# ---------------------------------------------------------------------------------------------------------------- kinematics

def nut_kin(S0, d, Lr, pin, pf, ie=0.0) -> dict:
    """s (mm along d from S0), ds/dpf and ds/die (mm/rad), rod angle to the axis (rad), real-root mask; pf, ie in radians (broadcast)."""
    S0, d = np.asarray(S0, float), np.asarray(d, float)
    A, dpf, die = L.pin_shank(pin, pf, ie)
    w = A - S0
    b = (w * d).sum(-1)
    disc = b * b - (w * w).sum(-1) + Lr * Lr
    ok = disc >= 0.0
    sq = np.sqrt(np.maximum(disc, 0.0))
    s = b - sq
    r = S0 + s[..., None] * d - A
    with np.errstate(divide="ignore", invalid="ignore"):
        ds = (r * dpf).sum(-1) / (-sq)
        di = (r * die).sum(-1) / (-sq)
        ang = np.arccos(np.clip(sq / Lr, -1.0, 1.0))
    return {"s": s, "ds": ds, "di": di, "angle": ang, "ok": ok, "A": A}


def jac_fn(geo, lead):
    """map_1dof's jac: 2 pi / lead x ds/dpf at ie = 0 (rad/rad)."""
    return lambda q: 2.0 * math.pi / lead * nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], q, 0.0)["ds"]


def axis_from_pose(cx, cy, station, rx, ry) -> tuple:
    R = g.euler_xyz(rx, ry, 0.0)
    u = R[:, 2]
    d = -u if u[2] > 0 else u
    return np.array([cx, cy, -station], float), d / np.linalg.norm(d)


def travel(S0, d, Lr, pin) -> dict:
    kk = nut_kin(S0, d, Lr, pin, SP_PF, SP_IE)
    return {"ok": bool(kk["ok"].all()), "s_min": float(np.nanmin(np.where(kk["ok"], kk["s"], np.nan))) if kk["ok"].any() else np.nan,
            "s_max": float(np.nanmax(np.where(kk["ok"], kk["s"], np.nan))) if kk["ok"].any() else np.nan}


def lr_for(S0, d, s_n, pin) -> float:
    A0 = L.pin_shank(pin, 0.0, 0.0)[0]
    return float(np.linalg.norm(S0 + s_n * d - A0))


def s_low(S0, d, pin, lm) -> float:
    """The neutral nut position at which the nut's highest position (stroke poses) meets rule 6: s_min - NUT/2 = l/2 + FACE_GAP."""
    target = lm / 2.0 + FACE_GAP + NUT_LEN / 2.0
    s_n = target + 50.0
    for _ in range(30):
        tv = travel(S0, d, lr_for(S0, d, s_n, pin), pin)
        if not np.isfinite(tv["s_min"]):
            return np.nan
        step = tv["s_min"] - target
        s_n -= step
        if abs(step) < 1e-6:
            break
    return float(s_n)


# ---------------------------------------------------------------------------------------------------------------- placement + axis profile

def place_task(args):
    """a5_tandem.fit_task's per-station rule (a3.place inline, keep-out re-place), then the axis margin profile at every pose of a4's POSES."""
    ci, eid, n, st = args
    od, lm = T.body(eid, n)
    r = a3.place(od, lm, st, "inline")
    if r["knee_clearance_mm"] < 0.0:
        r = a3.place(od, lm, st, "inline", keep=True, start=r["centre_mm"] + (r["tilt_deg"] or [0.0, 0.0]))
    return _finish_place(ci, eid, n, st, od, lm, r)


def place_free_task(args):
    """place_task without the knee keep-out: a3.place inline, free (no re-place)."""
    ci, eid, n, st = args
    od, lm = T.body(eid, n)
    return _finish_place(ci, eid, n, st, od, lm, a3.place(od, lm, st, "inline"))


def _finish_place(ci, eid, n, st, od, lm, r):
    S0, d = axis_from_pose(r["centre_mm"][0], r["centre_mm"][1], st, r["tilt_deg"][0], r["tilt_deg"][1])
    s_end = (S0[2] - Z_PROFILE_END) / -d[2]
    ps = np.arange(0.0, s_end + 1.0, 1.0)
    pts = S0 + ps[:, None] * d
    prof = np.array([g.union_margin(pts, pf, ie) for pf, ie in L.POSES])
    over = r["slab_overrun_mm"]
    eff = r["raw_margin_mm"] if over <= 1e-9 else min(r["raw_margin_mm"], -over)
    return {"ci": ci, "eid": eid, "n": n, "station": st, "od": od, "lm": lm, "S0": S0, "d": d, "centre_mm": r["centre_mm"], "tilt_deg": r["tilt_deg"],
            "motor_margin_mm": float(eff), "raw_margin_mm": r["raw_margin_mm"], "slab_overrun_mm": over, "knee_clearance_mm": r["knee_clearance_mm"],
            "binding_station_mm": r["binding_station_mm"], "prof_s": ps, "prof": prof}


def prof_min(pl, a, b, idx=I_FULL) -> float:
    sel = (pl["prof_s"] >= a) & (pl["prof_s"] <= b)
    if not sel.any():
        return np.inf
    return float(pl["prof"][np.asarray(idx)][:, sel].min())


# ---------------------------------------------------------------------------------------------------------------- geometry

def rod_margins(S0, d, Lr, pin) -> tuple:
    """Per pose of a4's POSES: least union_margin on the rod axis (1 mm) from P(s) to A; -inf where there is no real root."""
    kk = nut_kin(S0, d, Lr, pin, PO_PF, PO_IE)
    out = np.full(len(L.POSES), -np.inf)
    for j, (pf, ie) in enumerate(L.POSES):
        if not kk["ok"][j]:
            continue
        P = S0 + kk["s"][j] * d
        A = kk["A"][j]
        ss = np.append(np.arange(0.0, Lr, 1.0), Lr)
        pts = P + ss[:, None] * ((A - P) / Lr)
        out[j] = float(g.union_margin(pts, pf, ie).min())
    return out, kk


def evaluate(pl, pin, s_n, yopt, off) -> dict:
    S0, d, lm = pl["S0"], pl["d"], pl["lm"]
    Lr = lr_for(S0, d, s_n, pin)
    rec = {"pin": [float(v) for v in pin], "y_option": yopt, "neutral_offset_mm": off, "s_n": float(s_n), "Lr": Lr}
    b0 = float((L.pin_shank(pin, 0.0, 0.0)[0] - S0) @ d)
    rec["nut_above_pin"] = bool(s_n <= b0 + 1e-9)
    km = nut_kin(S0, d, Lr, pin, DC_PF, 0.0)
    roots_model = bool(km["ok"].all())
    a = np.abs(km["ds"])
    sign_change = bool(roots_model and (np.sign(km["ds"]) != np.sign(km["ds"][0])).any())
    dc = 0.0 if (not roots_model or sign_change or not np.isfinite(a).all()) else float(a.min() / a.max())
    tv = travel(S0, d, Lr, pin)
    kw = nut_kin(S0, d, Lr, pin, WALK_PF, 0.0)
    ang_walk = float(np.degrees(np.nanmax(np.where(kw["ok"], kw["angle"], np.nan)))) if kw["ok"].any() else 90.0
    rod, kp = rod_margins(S0, d, Lr, pin)
    ang_full = float(np.degrees(np.where(kp["ok"], kp["angle"], np.pi / 2)[I_FULL].max()))
    rec.update(roots_model=roots_model, roots_stroke=tv["ok"], sign_change=sign_change, dc_ratio=dc,
               dc_at_deg=float(np.degrees(DC_PF[int(np.nanargmin(a))])) if roots_model else None,
               s_min=tv["s_min"], s_max=tv["s_max"], stroke_mm=tv["s_max"] - tv["s_min"],
               stroke_walk_mm=float(np.ptp(kw["s"])) if kw["ok"].all() else None,
               stroke_model_mm=float(np.ptp(km["s"])) if roots_model else None,
               lever_pf_mm=float(km["ds"][int(np.argmin(np.abs(DC_PF)))]) if roots_model else None,
               rod_angle_walk_deg=ang_walk, rod_angle_full_deg=ang_full)
    tube_end = tv["s_max"] + TUBE_EXTRA
    rec["tube_end_s"] = tube_end
    rec["tube_mm"] = prof_min(pl, lm / 2.0, tube_end) - L.TUBE_D_MM / 2.0
    rec["guide_mm"] = prof_min(pl, tv["s_min"] - NUT_LEN / 2.0, tv["s_max"] + NUT_LEN / 2.0) - GUIDE_D / 2.0
    rec["travel_slack_mm"] = (tv["s_min"] - NUT_LEN / 2.0) - (lm / 2.0 + FACE_GAP)
    for dia in L.RODS:
        r_ = rod - dia / 2.0
        rec[f"rod{dia:.0f}"] = {"full": float(r_[I_FULL].min()), "reduced": float(r_[I_RED].min()), "ie0": float(r_[I_IE0].min()),
                                "worst_pose": list(L.POSES[I_FULL[int(np.argmin(r_[I_FULL]))]])}
    # rod-tube interference (reported): lateral offset of the rod where it crosses s = tube_end, per full pose with a root
    inter = []
    for j in I_FULL:
        if not kp["ok"][j]:
            continue
        ax = tube_end - kp["s"][j]
        axial_len = Lr * math.cos(kp["angle"][j])
        if ax <= axial_len:
            inter.append(ax * math.tan(kp["angle"][j]) - ROD_GAP_TUBE)
    rec["rod_tube_interference_mm"] = float(max(inter)) if inter else None
    return rec


def hard_ok(pl, rec) -> bool:
    return bool(rec["nut_above_pin"] and rec["roots_model"] and rec["roots_stroke"] and rec["dc_ratio"] >= L.B5_RATIO
                and rec["rod_angle_walk_deg"] <= ROD_ANGLE_MAX)


def slacks(pl, rec) -> dict:
    return {"motor": pl["motor_margin_mm"] - T5, "knee": pl["knee_clearance_mm"], "tube": rec["tube_mm"] - T5, "guide": rec["guide_mm"] - T5,
            "rod10_full": rec["rod10"]["full"] - T5, "travel": rec["travel_slack_mm"]}


def admissible(pl, rec, pose_set="full") -> bool:
    if not hard_ok(pl, rec):
        return False
    s = slacks(pl, rec)
    s["rod10_full"] = rec["rod10"][pose_set] - T5
    return all(v >= -SLACK_TOL for v in s.values())


def geom_task(args):
    """One placement and one pin (x, z): both y options x three neutral positions."""
    pi_, x, z = args
    pl = _PLS[pi_]
    S0, d = pl["S0"], pl["d"]
    zA = AJC() + z
    y_axis = float(S0[1] + (zA - S0[2]) / d[2] * d[1])
    out = []
    for yopt, y in (("y0", 0.0), ("axis", y_axis)):
        pin = [x, y, z]
        if yopt == "axis":
            if float(g.margin_foot([pin])[0]) < L.PIN_R1 + T5:
                out.append({"pin": pin, "y_option": yopt, "pruned": "B1"})
                continue
        s_lo = s_low(S0, d, pin, pl["lm"])
        if not np.isfinite(s_lo):
            out.append({"pin": pin, "y_option": yopt, "pruned": "no root"})
            continue
        for off in NEUTRAL_OFFSETS:
            out.append(evaluate(pl, pin, s_lo + off, yopt, off))
    return out


def AJC() -> float:
    global AJC_Z
    if AJC_Z is None:
        AJC_Z = float(g.ajc()[2])
    return AJC_Z


# ---------------------------------------------------------------------------------------------------------------- rows

def rows_g(m, basis, geo, lead, trs, eta=L.ETA_SCREW, cache=None) -> dict:
    per = {}
    for sp, tr in trs.items():
        key = (sp, id(tr["q_pf"]))
        if cache is not None and key in cache:
            ds = cache[key]
        else:
            ds = nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], tr["q_pf"], 0.0)["ds"]
            if cache is not None:
                cache[key] = ds
        arr = 2.0 * math.pi / lead * ds
        with np.errstate(invalid="ignore", divide="ignore"):
            per[sp] = k.rows(k.map_1dof(tr, basis, m, lambda q, arr=arr: arr, eta, L.J_SCREW), m)
    return k._combine(per)


def life_g(tr, basis, geo, lead) -> dict:
    """a4_lever.life with ds/dq for dl/dq."""
    kk = nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], tr["q_pf"], 0.0)
    dl = kk["ds"] / 1000.0
    F = k.tau_pf(tr, basis) / dl
    w = 2.0 * math.pi / (lead / 1000.0) * dl * tr["qd_pf"]
    Fm = k.cubic_mean(F, w, tr["T"])
    revs = float((np.abs(w) * (np.asarray(tr["T"]) / 100.0)[:, None]).sum(axis=1).mean() / (2.0 * math.pi))
    need = L.LIFE_STRIDES * revs
    ca_req = Fm * (need / 1e6) ** (1.0 / 3.0)
    Ca = L.SCREWS.get(lead, {}).get("Ca_N")
    return {"cubic_mean_force_n": Fm, "revs_per_stride": revs, "required_revs": need, "required_Ca_n": ca_req, "Ca_n": Ca,
            "u_life": None if Ca is None else ca_req / Ca,
            "Ca_source": "Steinmeyer 1416 (dg-002 sources.md)" if Ca else "source needed (no cited Ca at this lead)",
            "peak_force_p95_n": float(np.percentile(np.abs(F).max(axis=1), 95)), "peak_force_max_n": float(np.abs(F).max()),
            "max_tension_n": float(-F.min()), "max_compression_n": float(F.max())}


def side_force(trs, basis, geo) -> dict:
    """Rod force F / cos(alpha) and nut side force |F| tan(alpha), per sample, both speeds pooled: trial-peak p95 and max."""
    rod, side = [], []
    for tr in trs.values():
        kk = nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], tr["q_pf"], 0.0)
        F = k.tau_pf(tr, basis) / (kk["ds"] / 1000.0)
        rod.append(np.abs(F) / np.cos(kk["angle"]))
        side.append(np.abs(F) * np.tan(kk["angle"]))
    rod, side = np.vstack(rod), np.vstack(side)
    i = np.unravel_index(int(np.argmax(rod)), rod.shape)
    pr = np.percentile(rod.max(axis=1), 95)
    return {"rod_force_p95_n": float(pr), "rod_force_max_n": float(rod.max()), "side_force_p95_n": float(np.percentile(side.max(axis=1), 95)),
            "side_force_max_n": float(side.max()), "side_force_at_max_rod_force_n": float(side[i])}


def rows_task(args):
    """Every lead of one geometry for one tandem: worst u on A and D, at the sag where the nominal passes (a5.rows_task); life u at cited leads."""
    key, geo, m, group = args
    trs = L.trials(group)
    cache, out = {}, []
    ms = L.sag(m)
    for lead in LEADS:
        rec = {"key": key, "lead": lead}
        for basis in ("A", "D"):
            r = rows_g(m, basis, geo, lead, trs, cache=cache)
            rec[basis], rec[basis + "_row"] = r["worst_u"], r["worst_row"]
            rec[basis + "_sag"] = rows_g(ms, basis, geo, lead, trs, cache=cache)["worst_u"] if r["worst_u"] <= 1.0 else None
            if group is None:
                rec[basis + "_life"] = life_g(trs["1.4"], basis, geo, lead)["u_life"]
        out.append(rec)
    return out


def ref_detail(m, geo, lead) -> dict:
    trs = L.trials()
    out = {}
    for basis in ("A", "D"):
        r = rows_g(m, basis, geo, lead, trs)
        rs = rows_g(L.sag(m), basis, geo, lead, trs)
        sens = rows_g(m, basis, geo, lead, trs, eta=L.ETA_SENS)
        trial_rms = {}
        for sp, tr in trs.items():
            port = k.map_1dof(tr, basis, m, jac_fn(geo, lead), L.ETA_SCREW, L.J_SCREW)
            trial_rms[sp] = float(np.sqrt((port["torque"] ** 2).mean(axis=1)).max())
        out[basis] = {**{x: r[x] for x in k.ROWS}, "worst_row": r["worst_row"], "worst_u": r["worst_u"], "at_speed": r["at_speed"],
                      "at_bus_sag": {**{x: rs[x] for x in k.ROWS}, "worst_row": rs["worst_row"], "worst_u": rs["worst_u"]},
                      "eta_0.85_worst_u": sens["worst_u"], "life": life_g(trs["1.4"], basis, geo, lead), "nut_side": side_force(trs, basis, geo),
                      "dissipation_w": {sp: d["dissipation_w"] for sp, d in r["detail"].items()},
                      "omega_max_over_noload": max(d["omega_max"] / d["omega_noload"] for d in r["detail"].values()),
                      "omega_max_over_noload_at_sag": max(d["omega_max"] / d["omega_noload"] for d in rs["detail"].values()),
                      "inertia_share_of_peak_p95": {sp: d["inertia_share_of_peak_p95"] for sp, d in r["detail"].items()},
                      "largest_single_trial_rms_nm": trial_rms, "pooled_rms_nm": {sp: d["rms"] for sp, d in r["detail"].items()}}
    N = {f"{a:g}": abs(2.0 * math.pi / lead * float(nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], math.radians(a), 0.0)["ds"]))
         for a in N_ANGLES}
    out["N"] = N
    out["torque_at_T_rep_nm"] = {a: k.rep_torque(m) * v * L.ETA_SCREW for a, v in N.items()}
    out["torque_at_T_cont_nm"] = {a: m["T_cont"] * v * L.ETA_SCREW for a, v in N.items()}
    out["required_Ca_by_lead"] = {f"{ld:g}": {b: (lambda x: {"required_Ca_n": x["required_Ca_n"], "u_life": x["u_life"], "Ca_source": x["Ca_source"]})(
        life_g(trs["1.4"], b, geo, ld)) for b in ("A", "D")} for ld in LEADS}
    return out


def capsule_rod(geo, dia) -> dict:
    """The rod as the oracle's capsule surface sample (1 mm), P(s) to A, union_margin at every pose of POSES (a4.capsule_check's method)."""
    from envelope import oracle
    kk = nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], PO_PF, PO_IE)
    out = []
    pts0 = oracle.sample_shape({"type": "capsule", "diameter": dia, "length": geo["Lr"]})
    for j, (pf, ie) in enumerate(L.POSES):
        if not kk["ok"][j]:
            out.append(-np.inf)
            continue
        P = geo["S0"] + kk["s"][j] * geo["d"]
        A = kk["A"][j]
        u = (A - P) / geo["Lr"]
        z = np.array([0.0, 0.0, 1.0])
        kx = np.cross(z, u)
        s, c = np.linalg.norm(kx), float(z @ u)
        if s < 1e-12:
            R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
        else:
            kx = kx / s
            K = np.array([[0, -kx[2], kx[1]], [kx[2], 0, -kx[0]], [-kx[1], kx[0], 0]])
            R = np.eye(3) + s * K + (1 - c) * K @ K
        out.append(float(g.union_margin(pts0 @ R.T + (P + A) / 2.0, pf, ie).min()))
    out = np.array(out)
    return {"full": float(out[I_FULL].min()), "reduced": float(out[I_RED].min()), "ie0": float(out[I_IE0].min())}


def mass_rollup(eid, n, pl, geo, rec) -> dict:
    """a5_tandem.mass_rollup's lines at the slider's stations (station = -z of the point at pf = ie = 0), plus the linear guide [est.]."""
    S0, d, lm = pl["S0"], pl["d"], pl["lm"]
    st = lambda s: float(-(S0 + s * d)[2])  # noqa: E731
    face = lm / 2.0
    screw_len = rec["stroke_mm"] + T.NUT_LEN_MM + T.JOURNAL_MM
    tube_len = rec["tube_end_s"] - face
    A0 = L.pin_shank(geo["pin"], 0.0, 0.0)[0]
    lines = [(f"motor, {n} x {eid}", k.motor(PRE + eid)["mass_kg"] * n, "catalog", st(0.0)),
             (f"screw, 16 mm steel, {screw_len:.0f} mm", math.pi / 4 * 0.016 ** 2 * screw_len / 1000 * T.STEEL, "derived (solid), [est.] journals",
              st(face + screw_len / 2.0)),
             ("ball nut", T.NUT_KG, "[est.] (knee)", st(geo["s_n"])),
             (f"housing, bearings, mount ({lm:.0f} mm)", T.HOUSING_KG * lm / T.HOUSING_REF_LEN, "[est.] knee 0.35 kg x length / 55.5 mm", st(0.0)),
             ("nut tube, rod end, pin and lug", T.TUBE_KG, "[est.] (knee)", st(face + tube_len / 2.0)),
             (f"rod, 10 mm steel, {geo['Lr']:.0f} mm", math.pi / 4 * (T.ROD_D_MM / 1000) ** 2 * geo["Lr"] / 1000 * T.STEEL, "[est.] material, diameter",
              float(-((S0 + geo["s_n"] * d + A0) / 2.0)[2])),
             ("linear guide (nut side load)", GUIDE_KG, "[est.] no part chosen", st(geo["s_n"]))]
    return T.finish_rollup([{"item": a, "kg": b, "basis": c, "station_mm": s} for a, b, c, s in lines])


# ---------------------------------------------------------------------------------------------------------------- referee additions
# Three sections added after the search, nothing upstream changed: ie_range (rod, tube, guide over wider ie sets), no_knee_keepout, threshold_sensitivity.

IE_SETS = (("a_locked", (0.0,)),                                         # an inversion hinge that is locked
           ("b_search", tuple(L.IE_SET)),                                # the search's set (a4 IE_SET)
           ("c_model_limits", (L.IE_MODEL[0], 0.0, L.IE_MODEL[1])),     # sim/models/freyja.xml ankle_ie_right
           ("d_trial_extremes", (-41.6, -30.6, 0.0, 31.8)))              # the trials' ie extremes (a1_demand.json, claims C4)
IE_SCAN = tuple(float(i) for i in range(-45, 46))                         # 1 deg grid for the largest ranges
ROD_ANGLE_TIGHT = (12.0, 10.0)
DC_TIGHT = 0.30
KNEE_TIGHT = 47.0
SKIN_TIGHT = 6.0
TILT_RELAX = 15.0
TIGHT_ORDER = ["base"] + [f"rod_angle_{a:g}" for a in ROD_ANGLE_TIGHT] + [f"dc_ratio_{DC_TIGHT:.2f}", f"knee_keepout_{KNEE_TIGHT:g}",
                                                                          f"motor_skin_{SKIN_TIGHT:g}"]


def _capsule_at(pts0, P, A, Lr, pf_deg, ie_deg) -> tuple:
    """capsule_rod's method at one pose: least union_margin of the rod's capsule surface sample, and where it binds (mm from the nut pivot along the
    rod; < 0 or > Lr on the end caps)."""
    u = (A - P) / Lr
    z = np.array([0.0, 0.0, 1.0])
    kx = np.cross(z, u)
    s, c = np.linalg.norm(kx), float(z @ u)
    if s < 1e-12:
        R = np.eye(3) if c > 0 else np.diag([1.0, -1.0, -1.0])
    else:
        kx = kx / s
        K = np.array([[0, -kx[2], kx[1]], [kx[2], 0, -kx[0]], [-kx[1], kx[0], 0]])
        R = np.eye(3) + s * K + (1 - c) * K @ K
    pts = pts0 @ R.T + (P + A) / 2.0
    m = g.union_margin(pts, pf_deg, ie_deg)
    j = int(np.argmin(m))
    return float(m[j]), float((pts[j] - P) @ u)


def _axis_pts(S0, d, a, b):
    """The axis samples of place_task's profile (1 mm from S0) with a <= s <= b."""
    s_end = (S0[2] - Z_PROFILE_END) / -d[2]
    ps = np.arange(0.0, s_end + 1.0, 1.0)
    ps = ps[(ps >= a) & (ps <= b)]
    return S0 + ps[:, None] * d


def ie_ref_task(args) -> dict:
    """One reference geometry: rod (10 mm capsule), tube and guide margins over PF_SET x each ie set; the largest ie ranges keeping the rod at 5 mm."""
    key, geo, lm, tube_end, s_min, s_max = args
    from envelope import oracle
    S0, d, Lr, pin = geo["S0"], geo["d"], geo["Lr"], geo["pin"]
    pts0 = oracle.sample_shape({"type": "capsule", "diameter": L.RODS[0], "length": Lr})
    tube_pts = _axis_pts(S0, d, lm / 2.0, tube_end)
    guide_pts = _axis_pts(S0, d, s_min - NUT_LEN / 2.0, s_max + NUT_LEN / 2.0)
    cache = {}

    def pose(pf, ie):
        if (pf, ie) not in cache:
            kk = nut_kin(S0, d, Lr, pin, math.radians(pf), math.radians(ie))
            if bool(kk["ok"]):
                s = float(kk["s"])
                rm, at = _capsule_at(pts0, S0 + s * d, np.asarray(kk["A"], float), Lr, pf, ie)
                cache[(pf, ie)] = {"ok": True, "rod": rm, "at": at, "angle": float(np.degrees(kk["angle"])), "s": s}
            else:
                cache[(pf, ie)] = {"ok": False, "rod": -np.inf, "at": None, "angle": None, "s": None}
        return cache[(pf, ie)]

    sets = {}
    for name, ies in IE_SETS:
        poses = [(pf, ie) for pf in L.PF_SET for ie in ies]
        rs = [pose(*p) for p in poses]
        tube = [float(g.union_margin(tube_pts, *p).min()) - L.TUBE_D_MM / 2.0 for p in poses]
        guide = [float(g.union_margin(guide_pts, *p).min()) - GUIDE_D / 2.0 for p in poses]
        jr = int(np.argmin([r["rod"] for r in rs]))
        jt, jg = int(np.argmin(tube)), int(np.argmin(guide))
        el = {"rod": rs[jr]["rod"], "tube": tube[jt], "guide": guide[jg]}
        b = min(el, key=lambda x: el[x])
        ss = [r["s"] for r in rs if r["ok"]]
        angs = [r["angle"] for r in rs if r["ok"]]
        sets[name] = {"ie_deg": list(ies), "rod_capsule_mm": el["rod"], "rod_pose": list(poses[jr]), "rod_at_mm_from_nut": rs[jr]["at"],
                      "tube_mm": el["tube"], "tube_pose": list(poses[jt]), "guide_mm": el["guide"], "guide_pose": list(poses[jg]),
                      "least_mm": el[b], "binding": b, "meets_5mm": bool(el[b] >= T5 - SLACK_TOL),
                      "all_roots": all(r["ok"] for r in rs), "poses_without_root": sum(not r["ok"] for r in rs),
                      "rod_angle_max_deg": max(angs) if angs else None, "rod_angle_within_15": bool(angs and max(angs) <= ROD_ANGLE_MAX),
                      "nut_above_designed_travel_mm": max(s_min - min(ss), 0.0) if ss else None,
                      "nut_below_designed_travel_mm": max(max(ss) - s_max, 0.0) if ss else None}
    okm = {ie: all(pose(pf, ie)["ok"] and pose(pf, ie)["rod"] >= T5 - SLACK_TOL for pf in L.PF_SET) for ie in IE_SCAN}

    def reach(sides):
        if not okm[0.0]:
            return None
        x = 0
        while x + 1 <= 45 and all(okm[float(sg * (x + 1))] for sg in sides):
            x += 1
        return x

    def fail_at(ie):
        if ie is None or abs(ie) > 45:
            return None
        rr = [pose(pf, float(ie)) for pf in L.PF_SET]
        j = int(np.argmin([r["rod"] for r in rr]))
        return {"ie_deg": float(ie), "pf_deg": L.PF_SET[j], "rod_capsule_mm": rr[j]["rod"], "all_roots": all(r["ok"] for r in rr)}

    sym, inv, ev = reach((-1, 1)), reach((1,)), reach((-1,))
    sym_angs = [] if sym is None else [pose(pf, float(i))["angle"] for pf in L.PF_SET for i in range(-sym, sym + 1) if pose(pf, float(i))["ok"]]
    rng = {"symmetric_deg": sym, "inversion_deg": inv, "eversion_deg": ev, "grid": "1 deg, 0..45, every pf of PF_SET, rod capsule >= 5 mm with a root",
           "inversion_first_fail": None if inv is None else fail_at(inv + 1), "eversion_first_fail": None if ev is None else fail_at(-(ev + 1)),
           "rod_angle_max_in_symmetric_deg": max(sym_angs) if sym_angs else None}
    return {"key": key, "rod_length_mm": Lr, "sets": sets, "ranges": rng}


def rod_axis_poses(S0, d, Lr, pin, poses) -> np.ndarray:
    """rod_margins at arbitrary (pf, ie) poses (degrees), less the 10 mm rod's radius: the search's axis gate; -inf where there is no real root."""
    kk = nut_kin(S0, d, Lr, pin, np.radians([p for p, _ in poses]), np.radians([i for _, i in poses]))
    out = np.full(len(poses), -np.inf)
    for j, (pf, ie) in enumerate(poses):
        if not kk["ok"][j]:
            continue
        P = S0 + kk["s"][j] * d
        A = kk["A"][j]
        ss = np.append(np.arange(0.0, Lr, 1.0), Lr)
        out[j] = float(g.union_margin(P + ss[:, None] * ((A - P) / Lr), pf, ie).min())
    return out - L.RODS[0] / 2.0


def ie_count_task(args) -> dict:
    gi, geo = args
    out = {"gi": gi}
    for name, ies in IE_SETS[2:]:
        out[name] = float(rod_axis_poses(geo["S0"], geo["d"], geo["Lr"], geo["pin"], [(pf, ie) for pf in L.PF_SET for ie in ies]).min())
    return out


def tilt_task(args) -> dict:
    """a5's placement rule (free, re-placed with the keep-out where it intrudes) with a3's tilt bound set to tmax."""
    ci, eid, n, st, tmax = args
    old = a3.TILT_MAX
    a3.TILT_MAX = tmax
    try:
        od, lm = T.body(eid, n)
        r = a3.place(od, lm, st, "inline")
        if r["knee_clearance_mm"] < 0.0:
            r = a3.place(od, lm, st, "inline", keep=True, start=r["centre_mm"] + (r["tilt_deg"] or [0.0, 0.0]))
    finally:
        a3.TILT_MAX = old
    over = r["slab_overrun_mm"]
    eff = r["raw_margin_mm"] if over <= 1e-9 else min(r["raw_margin_mm"], -over)
    return {"ci": ci, "station": st, "motor_margin_mm": float(eff), "knee_clearance_mm": r["knee_clearance_mm"], "tilt_deg": r["tilt_deg"]}


def _tally(geos_, rows_by, pls_) -> dict:
    rr = [x for r in geos_ for x in rows_by.get(r["gi"], [])]
    return {"admissible_geometries": len(geos_), "pass_D_sag": sum((x["D_sag"] or 9) <= 1 for x in rr), "pass_A_sag": sum((x["A_sag"] or 9) <= 1 for x in rr),
            "best_D_sag": min((x["D_sag"] for x in rr if x["D_sag"] is not None), default=None),
            "best_A_sag": min((x["A_sag"] for x in rr if x["A_sag"] is not None), default=None),
            "best_motor_margin_mm": max((pls_[r["pl"]]["motor_margin_mm"] for r in geos_), default=None)}


def referee(res, a5, pls, geos, evald, adm, rows_by, tand, ref_recs, pins_xz, workers) -> None:
    def geo_at(rec, pls_):
        pl = pls_[rec["pl"]]
        return {"S0": pl["S0"], "d": pl["d"], "Lr": rec["Lr"], "pin": rec["pin"], "s_n": rec["s_n"]}

    pool = Pool(workers)
    # ---- 1. ie_range: references, then the search-level rod count under sets c and d
    rjobs = [((bk, name), geo_at(r, pls), pls[r["pl"]]["lm"], r["tube_end_s"], r["s_min"], r["s_max"])
             for bk, d_ in ref_recs.items() for name, r in d_.items()]
    rout = {o["key"]: o for o in pool.map(ie_ref_task, rjobs, chunksize=1)}
    cjobs = [(r["gi"], geo_at(r, pls)) for ci in range(len(CASES)) for r in adm[ci]]
    cout = {o["gi"]: o for o in pool.map(ie_count_task, cjobs, chunksize=8)}
    # ---- 2. no_knee_keepout: free placements at the body's stations and at a5's 10 mm grid stations above its 3 mm span
    ftasks, below = [], {}
    for ci, (eid, n) in enumerate(CASES):
        h = a5["inline_fit"]["by_kit"][eid][str(n)]["housed"]
        below[ci] = [float(s) for s in np.arange(h["centre_stations_mm"][0], h["span_3mm"]["from_mm"] - 1e-9, STATION_STEP)]
        ftasks += [(ci, eid, n, st) for st in below[ci] + body_stations(a5, eid, n)]
    free = pool.map(place_free_task, ftasks, chunksize=1)
    # ---- 3. tilt bound relaxed (n = 4 bodies), with 10 deg rerun as the control
    ttasks = [(ci, eid, n, st, tm) for ci, (eid, n) in enumerate(CASES) if n == 4 for st in body_stations(a5, eid, n) for tm in (a3.TILT_MAX, TILT_RELAX)]
    tout = pool.map(tilt_task, ttasks, chunksize=1)
    pool.close()
    pool.join()

    existing = {(pl["ci"], pl["station"]): pl for pl in pls}
    new_pls, span_start, added = [], {}, {}
    for ci in range(len(CASES)):
        fr = [p for p in free if p["ci"] == ci]
        ok3 = sorted(p["station"] for p in fr if p["motor_margin_mm"] >= 3.0)
        span_start[ci] = ok3[0] if ok3 else None
        added[ci] = [s for s in below[ci] if span_start[ci] is not None and s >= span_start[ci]]
        for p in fr:
            ex = existing.get((ci, p["station"]))
            if ex is not None:
                if np.allclose(ex["S0"], p["S0"], atol=1e-9) and np.allclose(ex["d"], p["d"], atol=1e-12):
                    continue
            elif p["station"] not in added[ci]:
                continue
            new_pls.append(p)
    base_n = len(pls)
    allpl = list(pls) + new_pls
    _PLS[:] = allpl
    new_geos = []
    if new_pls:
        pool = Pool(workers)
        gout = pool.map(geom_task, [(base_n + i, x, z) for i in range(len(new_pls)) for x, z in pins_xz], chunksize=8)
        gi = len(geos)
        for ti, recs in enumerate(gout):
            for rec in recs:
                rec["gi"], rec["pl"] = gi, base_n + ti // len(pins_xz)
                gi += 1
                if "pruned" not in rec:
                    new_geos.append(rec)

    def adm_nk(r):
        pl = allpl[r["pl"]]
        if not hard_ok(pl, r):
            return False
        s = slacks(pl, r)
        s.pop("knee")
        return all(v >= -SLACK_TOL for v in s.values())

    nk_adm = {ci: [r for r in evald + new_geos if allpl[r["pl"]]["ci"] == ci and adm_nk(r)] for ci in range(len(CASES))}
    rows_nk = dict(rows_by)
    need = [(r["gi"], geo_at(r, allpl), tand[ci], None) for ci in range(len(CASES)) for r in nk_adm[ci] if r["gi"] not in rows_by]
    if need:
        if not new_pls:
            pool = Pool(workers)
        for chunk in pool.map(rows_task, need, chunksize=2):
            for rr in chunk:
                rows_nk.setdefault(rr["key"], []).append(rr)
    if new_pls or need:
        pool.close()
        pool.join()

    res["referee_additions"] = {
        "note": "added after the search; nothing upstream of these keys changed. Counts per (geometry, lead) as the body's counts.",
        "ie_range": {"ie_sets_deg": {k_: list(v) for k_, v in IE_SETS}, "pf_set_deg": list(L.PF_SET),
                     "rod": "10 mm capsule, oracle surface sample, union_margin (capsule_rod's method), >= 5 mm; at_mm_from_nut along the rod from the nut pivot",
                     "tube_guide": "axis profile margin less the radius (tube_mm, guide_mm as the search), >= 5 mm; tube and guide extents as designed",
                     "search_count": "admissible geometries (set b) that keep the search's axis-method rod gate (rod10 >= 5 mm, a root at every pose) over "
                                     "PF_SET x set c and x set d; the other constraints as admitted"},
        "no_knee_keepout": "candidates: every placement of the search (keep-out rule) plus a3.place free (no keep-out) at the body's stations where it "
                           "differs and at a5's 10 mm grid stations from the first with a free margin >= 3 mm up to a5's 3 mm span; the knee slack dropped",
        "threshold_sensitivity": "each limit tightened alone over the base admissible set, same placements and rows (knee 47 mm: the 42 mm "
                                 "placements filtered on clearance >= 5, not re-placed: a lower bound on the count)",
        "tilt_relax_deg": TILT_RELAX}

    for ci, (eid, n) in enumerate(CASES):
        bk = f"{eid}|{n}"
        e = res["bodies"][bk]
        # ---- ie_range
        ir = {"refs": {}}
        for name, r in ref_recs.get(bk, {}).items():
            o = rout[(bk, name)]
            ir["refs"][name] = {"gi": r["gi"], "rod_length_mm": o["rod_length_mm"], "sets": o["sets"], "ranges": o["ranges"]}
        srch = {"admissible_b": len(adm[ci])}
        for name, _ in IE_SETS[2:]:
            keep = [r for r in adm[ci] if cout[r["gi"]][name] >= T5 - SLACK_TOL]
            t_ = _tally(keep, rows_by, pls)
            srch[name] = {"admissible": len(keep), "pass_D_sag": t_["pass_D_sag"], "best_D_sag": t_["best_D_sag"],
                          "best_rod_axis_mm_over_admissible": max((cout[r["gi"]][name] for r in adm[ci]), default=None)}
        ir["search"] = srch
        e["ie_range"] = ir
        # ---- no_knee_keepout
        w = _tally(adm[ci], rows_by, pls)
        wo = _tally(nk_adm[ci], rows_nk, allpl)
        delta = {x: (None if (w[x] is None or wo[x] is None) else wo[x] - w[x]) for x in w}
        bm = max(nk_adm[ci], key=lambda r: allpl[r["pl"]]["motor_margin_mm"], default=None)
        e["no_knee_keepout"] = {"free_3mm_span_start_mm": span_start[ci], "stations_added_mm": added[ci],
                                "placements_added": sum(p["ci"] == ci for p in new_pls),
                                "free_differs_at_existing_stations": sum(p["ci"] == ci and p["station"] not in added[ci] for p in new_pls),
                                "with_keepout": w, "without_keepout": wo, "difference": delta,
                                "changed": any(v not in (None, 0) and abs(v) > 1e-9 for v in delta.values()) or (w["best_D_sag"] is None) != (wo["best_D_sag"] is None),
                                "best_motor_station_mm": None if bm is None else allpl[bm["pl"]]["station"],
                                "best_motor_knee_clearance_mm": None if bm is None else allpl[bm["pl"]]["knee_clearance_mm"]}
        # ---- threshold_sensitivity
        filt = {f"rod_angle_{a:g}": (lambda pl, r, a=a: r["rod_angle_walk_deg"] <= a) for a in ROD_ANGLE_TIGHT}
        filt[f"dc_ratio_{DC_TIGHT:.2f}"] = lambda pl, r: r["dc_ratio"] >= DC_TIGHT
        filt[f"knee_keepout_{KNEE_TIGHT:g}"] = lambda pl, r: pl["knee_clearance_mm"] - (KNEE_TIGHT - L.KNEE_R) >= -SLACK_TOL
        filt[f"motor_skin_{SKIN_TIGHT:g}"] = lambda pl, r: pl["motor_margin_mm"] - SKIN_TIGHT >= -SLACK_TOL
        ts = {"base": w}
        for nm, f in filt.items():
            ts[nm] = _tally([r for r in adm[ci] if f(pls[r["pl"]], r)], rows_by, pls)
        tilt = {"bound_deg": a3.TILT_MAX, "admissible_at_bound": sum(max(abs(v) for v in pls[r["pl"]]["tilt_deg"]) >= a3.TILT_MAX - 1e-6 for r in adm[ci]),
                "refs": {}}
        for name in ("reference_D", "reference_A", "best_compromise_detail"):
            if name in e:
                tdeg = e[name]["body_tilt_deg"]
                tilt["refs"][name] = {"tilt_deg": tdeg, "at_bound": bool(max(abs(v) for v in tdeg) >= a3.TILT_MAX - 1e-6)}
        if n == 4:
            per = {}
            for o in tout:
                if o["ci"] == ci:
                    per.setdefault(o["station"], []).append(o)
            best = {}
            for tm_i, tm in enumerate((a3.TILT_MAX, TILT_RELAX)):
                ok = [v[tm_i] for v in per.values() if v[tm_i]["knee_clearance_mm"] >= 0.0]
                b = max(ok, key=lambda o: o["motor_margin_mm"], default=None)
                best[f"tilt_{tm:g}"] = None if b is None else {"motor_margin_mm": b["motor_margin_mm"], "station_mm": b["station"], "tilt_deg": b["tilt_deg"]}
            ex = [pl for pl in pls if pl["ci"] == ci and pl["knee_clearance_mm"] >= 0.0]
            best["search_placements_tilt_10"] = max((pl["motor_margin_mm"] for pl in ex), default=None)
            mine_pl = {pl["station"]: pl for pl in pls if pl["ci"] == ci}
            best["control_tilt_10_max_abs_diff_mm"] = max(abs(v[0]["motor_margin_mm"] - mine_pl[s_]["motor_margin_mm"]) for s_, v in per.items())
            best["stations_improved_by_0.01mm"] = sum(v[1]["motor_margin_mm"] > v[0]["motor_margin_mm"] + 0.01 for v in per.values())
            best["at_reference_station"] = {
                name: {"station_mm": e[name]["station_mm"], "tilt_10_mm": per[e[name]["station_mm"]][0]["motor_margin_mm"],
                       "tilt_15_mm": per[e[name]["station_mm"]][1]["motor_margin_mm"], "tilt_15_deg": per[e[name]["station_mm"]][1]["tilt_deg"],
                       "tilt_15_knee_clearance_mm": per[e[name]["station_mm"]][1]["knee_clearance_mm"]}
                for name in ("reference_D", "reference_A", "best_compromise_detail") if name in e and e[name]["station_mm"] in per}
            tilt["best_motor_margin_relaxed"] = best
        ts["tilt"] = tilt
        e["threshold_sensitivity"] = ts


# ---------------------------------------------------------------------------------------------------------------- main

def body_stations(a5, eid, n) -> list:
    h = a5["inline_fit"]["by_kit"][eid][str(n)]["housed"]
    sp = h["span_3mm"]
    best = h["best"]["station_mm"] if h["best"] else None
    sts = [] if sp is None else [float(s) for s in np.arange(sp["from_mm"], sp["to_mm"] + 1e-9, STATION_STEP)]
    if best is not None and best not in sts:
        sts.append(float(best))
    return sorted(sts)


def a5_compare(a5, eid, n) -> dict:
    bk = f"{eid}|{n}"
    ent = a5["lever"]["bodies"].get(bk)
    scr = a5["screen"]["by_kit"][eid]["D_sag"][str(n)]["u"]
    inl = a5["inline_fit"]["by_kit"][eid][str(n)]["housed"]["best"]
    out = {"a5_screen_D_sag_fixed_ratio": scr, "a5_inline_best_margin_mm": None if inl is None else inl["margin_mm"]}
    if ent is None:
        out["a5_trunnion"] = "not searched: " + a5["lever"]["pruned"].get(eid, "")
        return out
    if "reference_D" in ent:
        r = ent["reference_D"]
        out["a5_trunnion"] = {"admissible": True, "motor_margin_mm": r["B"]["B3_motor_housed"]["margin_mm"], "D_sag": r["D"]["at_bus_sag"]["worst_u"]}
    else:
        r = ent["best_compromise_detail"]["centre"]
        out["a5_trunnion"] = {"admissible": False, "motor_margin_mm": r["B"]["B3_motor_housed"]["margin_mm"], "D_sag": r["D"]["at_bus_sag"]["worst_u"],
                              "note": "best compromise, centre trunnion (NOT admissible)"}
    return out


def main() -> None:
    t0 = time.time()
    workers = int(os.environ.get("A7_WORKERS", "4"))
    g.segments()
    L.trials()
    for sk in SPRINGS:
        T.screen_trials(sk)
    a5 = json.loads((OUT / "a5_tandem.json").read_text(encoding="utf-8"))
    pool = Pool(workers)

    # ---------------- placements
    ptasks = []
    for ci, (eid, n) in enumerate(CASES):
        for st in body_stations(a5, eid, n):
            ptasks.append((ci, eid, n, st))
    pls = pool.map(place_task, ptasks, chunksize=1)
    t_place = time.time() - t0

    # ---------------- geometry
    pins_xz = [(x, z) for x, z in itertools.product(L.PIN_X, L.PIN_Z) if float(g.margin_foot([[x, 0.0, z]])[0]) >= L.PIN_R1 + T5]
    pool.close()
    pool.join()
    _PLS[:] = pls                              # the forked workers inherit the placements (their profiles are large to pickle)
    pool = Pool(workers)
    gtasks = [(pi_, x, z) for pi_ in range(len(pls)) for x, z in pins_xz]
    gout = pool.map(geom_task, gtasks, chunksize=8)
    geos = []
    gi = 0
    for ti, recs in enumerate(gout):
        pidx = ti // len(pins_xz)
        for rec in recs:
            rec["gi"], rec["pl"] = gi, pidx
            geos.append(rec)
            gi += 1
    t_geom = time.time() - t0

    def geo_of(rec):
        pl = pls[rec["pl"]]
        return {"S0": pl["S0"], "d": pl["d"], "Lr": rec["Lr"], "pin": rec["pin"], "s_n": rec["s_n"]}

    tand = {ci: T.tandem(k.motor(PRE + eid), n) for ci, (eid, n) in enumerate(CASES)}
    evald = [r for r in geos if "pruned" not in r]
    adm = {ci: [r for r in evald if pls[r["pl"]]["ci"] == ci and admissible(pls[r["pl"]], r)] for ci in range(len(CASES))}
    jobs = [(r["gi"], geo_of(r), tand[ci], None) for ci in range(len(CASES)) for r in adm[ci]]
    rout = pool.map(rows_task, jobs, chunksize=2)
    rows_by = {}
    for chunk in rout:
        for rr in chunk:
            rows_by.setdefault(rr["key"], []).append(rr)
    t_rows = time.time() - t0

    res = {"schema": "dg-004-ankle-a7-slider/1", "shell_mm": T5,
           "element_type_note": "slider-crank (fixed screw + connecting rod) is not an admitted element type under adr-0035 D2; map_1dof (D1) used as a4/a5",
           "sign_convention": "pf > 0 dorsiflexion; for a pin behind the ankle ds/dpf > 0 (nut moves away from the motor in dorsiflexion): lengthening "
                              "dorsiflexes, push-off is carried with the rod in tension (F < 0), as a4. F = tau / (ds/dq), > 0 compression.",
           "constants": {"leads_mm": LEADS, "neutral_offsets_mm": NEUTRAL_OFFSETS, "station_step_mm": STATION_STEP, "nut_len_mm": NUT_LEN,
                         "tube_extra_mm": TUBE_EXTRA, "face_gap_mm": FACE_GAP, "guide_d_mm": GUIDE_D, "guide_kg": GUIDE_KG, "rod_angle_max_deg": ROD_ANGLE_MAX,
                         "tube_d_mm": L.TUBE_D_MM, "rods_mm": L.RODS, "pin_r_mm": L.PIN_R1, "knee_keepout_mm": L.KNEE_R, "dc_ratio_min": L.B5_RATIO,
                         "eta_screw": L.ETA_SCREW, "eta_sens": L.ETA_SENS, "screw_inertia_kgm2": L.J_SCREW, "bus_sag": L.BUS_SAG, "springs_S1_q0_0_k": SPRINGS,
                         "est_tags": ["guide envelope 30 mm", "guide 0.15 kg", "nut 40 mm, pivot at centre", "tube end s_max + 40", "a5 housing and mass lines",
                                      "eta 0.90", "screw inertia", "bus sag scaling", "tandem model (a5)"]},
           "grid": {"pins_xz_admissible_B1_at_y0": len(pins_xz), "placements": len(pls), "geometries": len(geos), "evaluated": len(evald)},
           "bodies": {}}

    def full_ref(ci, rec, lead):
        eid, n = CASES[ci]
        pl = pls[rec["pl"]]
        geo = geo_of(rec)
        pmf = float(g.margin_foot([rec["pin"]])[0])
        d = {"kit": eid, "n": n, "gi": rec["gi"], "lead_mm": lead, "pin_foot_mm": rec["pin"], "y_option": rec["y_option"],
             "station_mm": pl["station"], "body_centre_mm": [float(v) for v in pl["S0"]], "body_tilt_deg": pl["tilt_deg"],
             "axis_down": [float(v) for v in pl["d"]], "housed_mm": [pl["od"], pl["lm"]], "neutral_offset_mm": rec["neutral_offset_mm"],
             "nut_neutral_s_mm": rec["s_n"], "rod_length_mm": rec["Lr"],
             "kin": {x: rec[x] for x in ("s_min", "s_max", "stroke_mm", "stroke_walk_mm", "stroke_model_mm", "lever_pf_mm", "dc_ratio", "dc_at_deg",
                                         "rod_angle_walk_deg", "rod_angle_full_deg", "tube_end_s")},
             "margins": {"pin_margin_minus_radius_mm": pmf - L.PIN_R1, "rod_axis": {f"{x:.0f}": rec[f"rod{x:.0f}"] for x in L.RODS},
                         "rod_capsule_oracle": {f"{x:.0f}": capsule_rod(geo, x) for x in L.RODS},
                         "motor": {x: pl[x] for x in ("motor_margin_mm", "raw_margin_mm", "slab_overrun_mm", "knee_clearance_mm", "binding_station_mm")},
                         "tube_mm": rec["tube_mm"], "guide_mm": rec["guide_mm"], "travel_slack_mm": rec["travel_slack_mm"],
                         "rod_tube_interference_mm": rec["rod_tube_interference_mm"]},
             "admissible_full": admissible(pl, rec, "full"), "admissible_ie0": admissible(pl, rec, "ie0")}
        d.update(ref_detail(tand[ci], geo, lead))
        d["mass"] = mass_rollup(eid, n, pl, geo, rec)
        return d, geo

    hold_jobs, spring, stand = [], {}, {}
    ref_recs = {}                              # body -> reference name -> geometry record (for the referee additions)
    for ci, (eid, n) in enumerate(CASES):
        bk = f"{eid}|{n}"
        mine = [r for r in evald if pls[r["pl"]]["ci"] == ci]
        rr = [x for r in adm[ci] for x in rows_by.get(r["gi"], [])]
        cited = [x for x in rr if x["lead"] in L.SCREWS]
        ent = {"housed_mm": list(T.body(eid, n)), "placements": [{x: pl[x] for x in ("station", "centre_mm", "tilt_deg", "motor_margin_mm", "knee_clearance_mm")}
                                                                 for pl in pls if pl["ci"] == ci],
               "motor": {x: tand[ci][x] for x in ("T_cont", "T_peak", "J_output", "km", "mass_kg", "w_noload", "w_rated")},
               "counts": {"geometries_evaluated": len(mine), "hard_ok": sum(hard_ok(pls[r["pl"]], r) for r in mine),
                          "admissible_geometries": len(adm[ci]), "admissible_ie0": sum(admissible(pls[r["pl"]], r, "ie0") for r in mine),
                          "admissible_with_lead": len(rr), "pass_D": sum(x["D"] <= 1 for x in rr), "pass_D_sag": sum((x["D_sag"] or 9) <= 1 for x in rr),
                          "pass_A": sum(x["A"] <= 1 for x in rr), "pass_A_sag": sum((x["A_sag"] or 9) <= 1 for x in rr),
                          "pass_everything_cited_lead": sum((x["D_sag"] or 9) <= 1 and (x["A_sag"] or 9) <= 1 and (x["D_life"] or 9) <= 1
                                                            and (x["A_life"] or 9) <= 1 for x in cited),
                          "best_D": min((x["D"] for x in rr), default=None), "best_A": min((x["A"] for x in rr), default=None)},
               "by_y_option": {}, "compare_a5": a5_compare(a5, eid, n)}
        for yo in ("y0", "axis"):
            ga = [r for r in adm[ci] if r["y_option"] == yo]
            ry = [x for r in ga for x in rows_by.get(r["gi"], [])]
            ent["by_y_option"][yo] = {"evaluated": sum(r["y_option"] == yo for r in mine), "admissible": len(ga),
                                      "pass_D_sag": sum((x["D_sag"] or 9) <= 1 for x in ry),
                                      "best_D_sag": min((x["D_sag"] for x in ry if x["D_sag"] is not None), default=None)}
        # binding counts over hard-ok geometries
        bind = {}
        for r in mine:
            if hard_ok(pls[r["pl"]], r):
                s = slacks(pls[r["pl"]], r)
                fails = [a for a, v in s.items() if v < -SLACK_TOL]
                for a in fails:
                    bind[a] = bind.get(a, 0) + 1
            else:
                why = ("nut_below_pin" if not r["nut_above_pin"] else "no_root" if not (r["roots_model"] and r["roots_stroke"])
                       else "dead_centre" if r["dc_ratio"] < L.B5_RATIO else "rod_angle")
                bind["hard_" + why] = bind.get("hard_" + why, 0) + 1
        ent["failures_by_constraint"] = bind
        # best compromise (hard constraints required, largest least mm slack)
        best = None
        for r in mine:
            if not hard_ok(pls[r["pl"]], r):
                continue
            s = slacks(pls[r["pl"]], r)
            b = min(s, key=lambda a: s[a])
            if best is None or s[b] > best[0]:
                best = (s[b], b, r, s)
        if best is not None:
            ent["best_compromise"] = {"least_slack_mm": best[0], "binding": best[1], "gi": best[2]["gi"], "slacks": best[3]}
        if not rr:
            ent["no_admissible"] = True
            if best is not None:
                r = best[2]
                ref_recs.setdefault(bk, {})["best_compromise_detail"] = r
                geo = geo_of(r)
                ds = {ld: rows_g(L.sag(tand[ci]), "D", geo, ld, L.trials())["worst_u"] for ld in LEADS}
                ld = min(LEADS, key=lambda x: (ds[x], x))
                det, _ = full_ref(ci, r, ld)
                ent["best_compromise_detail"] = dict(det, admissible=False, lead_rule="lowest D at the bus sag over the leads",
                                                     D_sag_by_lead={f"{x:g}": v for x, v in ds.items()})
            res["bodies"][bk] = ent
            continue
        byg = {r["gi"]: r for r in adm[ci]}
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            passing = [x for x in rr if x[b + "_sag"] is not None and x[b + "_sag"] <= 1.0]
            bx = min(passing, key=lambda x: x[b + "_sag"]) if passing else min(rr, key=lambda x: x[b])
            ref_recs.setdefault(bk, {})[name] = byg[bx["key"]]
            det, geo = full_ref(ci, byg[bx["key"]], bx["lead"])
            ent[name] = dict(det, passes=bool(passing), rank_value=bx[b + "_sag"] if passing else bx[b],
                             rank_on=f"{b} at bus sag" if passing else f"{b} nominal (nothing passes at the sag)")
            sg = {"N_0": det["N"]["0"]}
            for a in STAND_ANGLES:
                Nq = abs(2.0 * math.pi / bx["lead"] * float(nut_kin(geo["S0"], geo["d"], geo["Lr"], geo["pin"], math.radians(a), 0.0)["ds"]))
                sg[f"pf_{a:g}"] = {"N": Nq, "T_cont_nm": tand[ci]["T_cont"] * Nq * L.ETA_SCREW, "T_rep_nm": k.rep_torque(tand[ci]) * Nq * L.ETA_SCREW}
            sg.pop("N_0")
            stand.setdefault(bk, {})[name] = sg
            if name == "reference_D":
                sp = {}
                for kk_ in SPRINGS:
                    trs = T.screen_trials(kk_)
                    e_ = {}
                    for basis in ("A", "D"):
                        r0 = rows_g(tand[ci], basis, geo, bx["lead"], trs)
                        r1 = rows_g(L.sag(tand[ci]), basis, geo, bx["lead"], trs)
                        lf = life_g(trs["1.4"], basis, geo, bx["lead"])
                        e_[basis] = {**{x: r0[x] for x in k.ROWS}, "worst_u": r0["worst_u"], "worst_row": r0["worst_row"], "at_bus_sag": r1["worst_u"],
                                     "at_bus_sag_row": r1["worst_row"],
                                     "life": {x: lf[x] for x in ("required_Ca_n", "u_life", "Ca_source", "peak_force_p95_n", "peak_force_max_n",
                                                                 "max_tension_n", "max_compression_n")}}
                    sp[f"k{kk_:g}"] = e_
                spring[bk] = {"gi": bx["key"], "lead": bx["lead"], "model": "a6 S1, q0 = 0", "by_k": sp}
        res["bodies"][bk] = ent
        for grp in (0, 1):
            for r in adm[ci]:
                hold_jobs.append(((ci, grp), (r["gi"], geo_of(r), tand[ci], grp)))
    hout = pool.map(rows_task, [j for _, j in hold_jobs], chunksize=2)
    pool.close()
    pool.join()
    per = {}
    for (key, job), chunk in zip(hold_jobs, hout):
        per.setdefault(key, {}).update({(x["key"], x["lead"]): (x, job[1]) for x in chunk})
    holds = []
    for ci, (eid, n) in enumerate(CASES):
        if (ci, 0) not in per:
            continue
        for name, b in (("reference_D", "D"), ("reference_A", "A")):
            for pick, held in ((0, 1), (1, 0)):
                P_, H_ = per[(ci, pick)], per[(ci, held)]
                passing = [kk for kk, (x, _) in P_.items() if x[b + "_sag"] is not None and x[b + "_sag"] <= 1.0]
                kb = min(passing, key=lambda kk: P_[kk][0][b + "_sag"]) if passing else min(P_, key=lambda kk: P_[kk][0][b])
                hs, ps = dict(H_[kb][0]), dict(P_[kb][0])
                geo = P_[kb][1]
                for rec_, grp_ in ((hs, held), (ps, pick)):
                    if rec_[b + "_sag"] is None:
                        rec_[b + "_sag"] = rows_g(L.sag(tand[ci]), b, geo, kb[1], L.trials(grp_))["worst_u"]
                holds.append({"body": f"{eid}|{n}", "rule": name, "picked_on_group": pick, "scored_on_group": held, "gi": kb[0], "lead": kb[1],
                              "passes_on_picking_group": bool(passing), "in_sample": {b: ps[b], b + "_sag": ps[b + "_sag"]},
                              "held_out": {"A": hs["A"], "D": hs["D"], b + "_sag": hs[b + "_sag"]}, "candidates": len(P_),
                              "passing_on_picking_group": len(passing),
                              "of_those_passing_held_out_at_sag": sum((H_[kk][0][b + "_sag"] or 9) <= 1.0 for kk in passing)})
    full_tr = L.trials()
    subjects = sorted(set(full_tr["1.4"]["subject"]) | set(full_tr["1.6"]["subject"]))
    res["holdout"] = {"groups": [subjects[0::2], subjects[1::2]], "picks": holds}
    res["spring"] = spring
    res["stand_and_stairs"] = {"note": "static joint torque available = T x N(q) x 0.90, N = 2 pi / lead x |ds/dpf| at ie 0", "by_body": stand}
    t_hold = time.time() - t0
    referee(res, a5, pls, geos, evald, adm, rows_by, tand, ref_recs, pins_xz, workers)
    print(f"wall seconds (not stored): holdout done {t_hold:.0f}, referee additions {time.time() - t0 - t_hold:.0f}")
    OUT.mkdir(exist_ok=True)
    (OUT / "a7_slider.json").write_text(json.dumps(L.rnd(res), indent=1, sort_keys=True) + "\n", encoding="utf-8")
    summary(L.rnd(res))
    print(f"wall seconds (not stored): placements {t_place:.0f}, geometry {t_geom:.0f}, rows {t_rows:.0f}, total {time.time() - t0:.0f} on {workers} workers")


# ---------------------------------------------------------------------------------------------------------------- summary

def f2(v):
    return "-" if v is None else f"{v:.2f}"


def print_ref(title, r, short=False):
    M, kn = r["margins"], r["kin"]
    D, A = r["D"], r["A"]
    geo = (f"st {r['station_mm']:g} pin ({r['pin_foot_mm'][0]:g},{r['pin_foot_mm'][1]:.1f},{r['pin_foot_mm'][2]:g}) Lr {r['rod_length_mm']:.0f} "
           f"L{r['lead_mm']:g}")
    if short:
        print(f"   {title}: {geo} motor {M['motor']['motor_margin_mm']:.2f} D {D['worst_u']:.2f}/sag {D['at_bus_sag']['worst_u']:.2f} A {A['worst_u']:.2f}/"
              f"sag {A['at_bus_sag']['worst_u']:.2f} reqCa D {D['life']['required_Ca_n']:.0f} u_life D {f2(D['life']['u_life'])}")
        return
    print(f"   {title}: {geo} lever {kn['lever_pf_mm']:.1f} stroke walk/model {kn['stroke_walk_mm']:.0f}/{kn['stroke_model_mm']:.0f} rod ang "
          f"{kn['rod_angle_walk_deg']:.1f} dc {kn['dc_ratio']:.2f} | motor {M['motor']['motor_margin_mm']:.2f} knee {M['motor']['knee_clearance_mm']:.1f} "
          f"tube {M['tube_mm']:.1f} guide {M['guide_mm']:.1f} rod10 {M['rod_axis']['10']['full']:.1f}/caps {M['rod_capsule_oracle']['10']['full']:.1f} "
          f"pin {M['pin_margin_minus_radius_mm']:.1f} rod-tube {f2(M['rod_tube_interference_mm'])}")
    print("    " + " | ".join(f"{b} {x['worst_u']:.2f}({x['worst_row'][:3]}) sag {x['at_bus_sag']['worst_u']:.2f} eta.85 {x['eta_0.85_worst_u']:.2f} "
                                f"F p95/max {x['life']['peak_force_p95_n']:.0f}/{x['life']['peak_force_max_n']:.0f} reqCa {x['life']['required_Ca_n']:.0f} "
                                f"u_life {f2(x['life']['u_life'])} side {x['nut_side']['side_force_p95_n']:.0f}/{x['nut_side']['side_force_max_n']:.0f}"
                                for b, x in (("D", D), ("A", A))) + f" w/w0 {D['omega_max_over_noload']:.2f}")
    m = r["mass"]
    angs = sorted(r["N"], key=float)
    print("    N " + " ".join(f"{a}:{r['N'][a]:.0f}" for a in angs) + " | Trep " + " ".join(f"{r['torque_at_T_rep_nm'][a]:.0f}" for a in angs)
          + " Tcont " + " ".join(f"{r['torque_at_T_cont_nm'][a]:.0f}" for a in angs)
          + f" | mass {m['total_kg']:.2f} kg CoM {m['com_station_mm']:.0f} I knee {m['I_knee_kgm2']:.4f} hip {m['I_hip_kgm2']:.4f}")


def summary(res):
    gr = res["grid"]
    print(f"A7 slider-crank: {gr['placements']} body placements, {gr['pins_xz_admissible_B1_at_y0']} pins (x,z), {gr['geometries']} geometries "
          f"({gr['evaluated']} evaluated). Counts per (geometry, lead).")
    order = [f"{a}|{b}" for a, b in CASES]
    for bk in order:
        e = res["bodies"][bk]
        c = e["counts"]
        ca = e["compare_a5"]
        tr = ca["a5_trunnion"]
        trs = tr if isinstance(tr, str) else f"motor {tr['motor_margin_mm']:.2f} D sag {tr['D_sag']:.2f}{'' if tr['admissible'] else ' (NOT adm)'}"
        print(f" {bk}: hard ok {c['hard_ok']}/{c['geometries_evaluated']} adm {c['admissible_geometries']} (ie0 {c['admissible_ie0']}) | pass D {c['pass_D']} "
              f"Ds {c['pass_D_sag']} A {c['pass_A']} As {c['pass_A_sag']} all+life {c['pass_everything_cited_lead']} | y0 vs axis adm "
              f"{e['by_y_option']['y0']['admissible']}/{e['by_y_option']['axis']['admissible']} best Ds {f2(e['by_y_option']['y0']['best_D_sag'])}/"
              f"{f2(e['by_y_option']['axis']['best_D_sag'])}")
        bc = e.get("best_compromise")
        sl = "" if bc is None else f"best slack {bc['least_slack_mm']:.2f} on {bc['binding']}; "
        print(f"   a5 trunnion: {trs} | slider: {sl}fails " + " ".join(f"{a} {v}" for a, v in sorted(e["failures_by_constraint"].items())))
        if e.get("no_admissible"):
            if "best_compromise_detail" in e:
                print_ref("best compromise NOT admissible", e["best_compromise_detail"])
            continue
        rD, rA = e["reference_D"], e["reference_A"]
        print_ref(f"ref_D passes {rD['passes']}", rD)
        if (rA["gi"], rA["lead_mm"]) == (rD["gi"], rD["lead_mm"]):
            print("   ref_A: same as ref_D")
        else:
            print_ref(f"ref_A passes {rA['passes']}", rA, short=True)
    for bk, s in sorted(res["spring"].items(), key=lambda x: order.index(x[0])):
        print(f" spring {bk} L{s['lead']:g}: " + "; ".join(f"{kk} D {v['D']['worst_u']:.2f}/sag {v['D']['at_bus_sag']:.2f} A {v['A']['worst_u']:.2f}/sag "
                                                         f"{v['A']['at_bus_sag']:.2f} reqCa D {v['D']['life']['required_Ca_n']:.0f}" for kk, v in s["by_k"].items()))
    for bk, s in sorted(res["stand_and_stairs"]["by_body"].items(), key=lambda x: order.index(x[0])):
        print(f" stand {bk}: " + "; ".join(f"{nm[10:]} " + " ".join(f"pf{a[3:]} cont {v['T_cont_nm']:.0f} rep {v['T_rep_nm']:.0f}" for a, v in x.items())
                                          for nm, x in s.items()) + " N m")
    print(" holdout (rule, pick group: in-sample u at sag -> held-out u at sag, passing on pick / of those holding out)")
    hb = {}
    for h in res["holdout"]["picks"]:
        b = h["rule"][10:]
        hb.setdefault(h["body"], []).append(f"{b}{h['picked_on_group']} {h['in_sample'][b + '_sag']:.2f}->{h['held_out'][b + '_sag']:.2f} "
                                            f"({h['passing_on_picking_group']}/{h['of_those_passing_held_out_at_sag']})")
    for bk, v in sorted(hb.items(), key=lambda x: order.index(x[0])):
        print(f"  {bk}: " + "; ".join(v))
    if "referee_additions" in res:
        summary_referee(res, order)


def f1(v):
    return "-" if v is None else f"{v:.1f}"


def summary_referee(res, order):
    ra = res["referee_additions"]["ie_range"]["ie_sets_deg"]
    print(" referee: ie sets " + " | ".join(f"{k_[0]} {','.join(f'{x:g}' for x in v)}" for k_, v in ra.items())
          + "; set: rod capsule @pf,ie/mm from nut, t tube, g guide (all vs 5 mm), ang max rod angle; then largest ie +-sym, +inv, -ev (rod >= 5)")
    short = {"reference_D": "D", "reference_A": "A", "best_compromise_detail": "BC"}
    for bk in order:
        refs = res["bodies"][bk]["ie_range"]["refs"]
        for nm, o in sorted(refs.items(), key=lambda x: list(short).index(x[0])):    # fixed order: the json is written with sorted keys
            ss = []
            for sk, s in o["sets"].items():
                ss.append(f"{sk[0]} {f1(s['rod_capsule_mm'])}@{s['rod_pose'][0]:g},{s['rod_pose'][1]:g}/{f1(s['rod_at_mm_from_nut'])} t {f1(s['tube_mm'])} "
                          f"g {f1(s['guide_mm'])} ang {f1(s['rod_angle_max_deg'])}{'' if s['all_roots'] else ' NOROOT'}")
            g_ = o["ranges"]
            cap = lambda x: f">={x}" if x == 45 else f"{x}"  # noqa: E731  (45 = the scan's end)
            nut = max((s["nut_above_designed_travel_mm"] or 0.0) for s in o["sets"].values())
            print(f"  {bk} {short[nm]} gi {o['gi']}: " + " | ".join(ss) + f" | +-{cap(g_['symmetric_deg'])} +{cap(g_['inversion_deg'])} "
                  f"-{cap(g_['eversion_deg'])} nut up {nut:.1f}")
    for bk in order:
        e = res["bodies"][bk]
        s = e["ie_range"]["search"]
        nk = e["no_knee_keepout"]
        w, wo = nk["with_keepout"], nk["without_keepout"]
        print(f"  {bk}: ie rod gate adm b/c/d {s['admissible_b']}/{s['c_model_limits']['admissible']}/{s['d_trial_extremes']['admissible']} Ds "
              f"{s['c_model_limits']['pass_D_sag']}/{s['d_trial_extremes']['pass_D_sag']} best Ds {f2(s['c_model_limits']['best_D_sag'])}/"
              f"{f2(s['d_trial_extremes']['best_D_sag'])} | no keep-out (span from {nk['free_3mm_span_start_mm']}, +{len(nk['stations_added_mm'])} st, "
              f"+{nk['placements_added']} pl): adm {w['admissible_geometries']}->{wo['admissible_geometries']} Ds {w['pass_D_sag']}->{wo['pass_D_sag']} "
              f"As {w['pass_A_sag']}->{wo['pass_A_sag']} best Ds {f2(w['best_D_sag'])}->{f2(wo['best_D_sag'])} As {f2(w['best_A_sag'])}->"
              f"{f2(wo['best_A_sag'])} motor {f2(w['best_motor_margin_mm'])}->{f2(wo['best_motor_margin_mm'])}{'' if nk['changed'] else ' (no change)'}")
        ts = e["threshold_sensitivity"]
        parts = [f"{nm.replace('rod_angle_', 'ang').replace('dc_ratio_', 'dc').replace('knee_keepout_', 'knee').replace('motor_skin_', 'skin')} "
                 f"{v['admissible_geometries']}/{v['pass_D_sag']}/{v['pass_A_sag']}/{f2(v['best_D_sag'])}/{f2(v['best_A_sag'])}"
                 for nm, v in sorted(((a, b) for a, b in ts.items() if a != "tilt"), key=lambda x: TIGHT_ORDER.index(x[0]))]
        tl = ts["tilt"]
        tr = " ".join(f"{short[nm]} ({x['tilt_deg'][0]:.1f},{x['tilt_deg'][1]:.1f}){'*' if x['at_bound'] else ''}"
                      for nm, x in sorted(tl["refs"].items(), key=lambda x: list(short).index(x[0])))
        rl = tl.get("best_motor_margin_relaxed")
        rs = "" if rl is None else (f" motor best tilt {TILT_RELAX:g}: {f2((rl['tilt_15'] or {}).get('motor_margin_mm'))}@"
                                    f"{(rl['tilt_15'] or {}).get('station_mm')} (10: {f2((rl['tilt_10'] or {}).get('motor_margin_mm'))}), at ref st "
                                    + " ".join(f"{short[nm]} {x['station_mm']:g} {x['tilt_10_mm']:.2f}->{x['tilt_15_mm']:.2f}"
                                               for nm, x in sorted(rl["at_reference_station"].items(), key=lambda x: list(short).index(x[0]))))
        print("   tighten adm/Ds/As/bestDs/bestAs: " + " | ".join(parts) + f" | tilt (* at 10 bound) {tr}, adm at bound {tl['admissible_at_bound']}{rs}")


if __name__ == "__main__":
    if "--summary" in sys.argv:
        summary(json.loads((OUT / "a7_slider.json").read_text(encoding="utf-8")))
    else:
        main()
