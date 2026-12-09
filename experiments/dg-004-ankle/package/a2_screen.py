"""dg-004-ankle A2: every catalog actuator entry against the ankle's walking rows, one actuator on the plantar-dorsiflexion hinge and an equal pair on
both hinges, joined with the calf fit survey. Writes out/a2_screen.json.

Run: python experiments/dg-004-ankle/package/a2_screen.py   (about 6 minutes on 4 CPUs; A2_WORKERS=n sets the pool size)
The rows are anklelib.rows (adr-0009 D3/D4 for a balance joint; T_rep = T_cont for an entry with a gear stage, adr-0009 D6; T_rep = the datasheet
peak for a gearless frameless kit, adr-0046 D1); every result is the worse of the sizing speeds 1.4 and 1.6 m/s (anklelib's worst over speeds);
a row passes at u <= 1 and a candidate's u is its worst row. No external-stage inertia (j_extra = 0) and no friction are added (adr-0009 D3 asks
for the cited friction; no entry cites one the map uses).

Part 1, one actuator on the pf hinge alone (ie ignored). N is the external ratio (joint radians to entry-output radians), fixed; the best N
minimises the worst row, found on RATIOS (log grid 0.2..150, 111 points, 6.2 % apart) and refined around the best (REFINE points over +-1 step per
pass, until the step is below 0.3 %). Per basis (A, D):
    real       one external stage with efficiency ETA_STAGE [est.] at every N, N = 1 included: an inline calf body is never on the ankle axis, so
               a rod or a linkage always sits between it and the hinge (the knee's a2 used efficiency 1 at N = 1);
    ideal      the same, lossless;
    trep_peak  `real` with T_rep = the datasheet peak for the geared entries: a labelled sensitivity, not adr-0009 D6;
    window     [N_min, N_max] where u_real <= 1 (edges bisected between grid points to 0.1 %), null if no grid point passes; `contiguous`
               false if the passing grid points have a gap; an edge on the grid's end is flagged;
    link       the angle-only variable-ratio bound (as the knee's a2 `linkage`): one N per 2-degree pf-angle bin, serving every sample of the bin,
               envelope row only, lossless, no inertia torque, motoring / braking by the sign of tau * qd, both speeds pooled, N on LINK_RATIOS
               (log 0.05..2000, 400 points). Bound guaranteed: u_link <= u_fixed_env, the same computation with one N for all bins (the best fixed
               lossless ratio's envelope row without inertia). It is not a bound on the recurring-peak, tail or thermal rows, which a ratio that
               varies with angle changes in ways this ignores, nor on u_ideal's envelope row exactly (that row carries the inertia torque);
    cvt        the same with N free per sample (nothing can beat it on the envelope row under the same simplifications).
Part 2, an equal pair on both hinges through a symmetric two-rod linkage: constant J = N [[1, k], [1, -k]] (adr-0035 D1, anklelib.map_2dof), k in
KS, ie_scale in IE_SCALES (the ie torque, basis A only and unverified, scaled for a bracket), bases A and D (they differ only in the pf torque),
efficiency ETA_STAGE. Best N as in Part 1 but from a coarser grid (PAIR_RATIOS, 29 points 26.7 % apart); u = the worse actuator's worst row. map_2dof is evaluated once at N = 1 per case and scaled
(rates x N, loads / N, inertia torque x N; the power-flow signs do not depend on N > 0); the test checks this against anklelib.worst_over_speeds_2dof.
`single_half` is Part 1's real variant on half the pf torque: with ie_scale 0 each actuator carries tau_pf / (2N), so the pair equals it exactly
when the ie hinge does not move; the gap on the real trials is the ie motion's effect on the actuators' speeds.
Part 3, the fit survey (out/a3_fit_survey.json): inline housed body with 5 mm to the skin (span without the knee keep-out; the span with it beside
it), the best housed inline margin, and the same body stacked over itself with a 12 mm bypass rod. null where the entry was not surveyed.
"""
from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import time

import numpy as np

import anklelib as a

OUT = a.HERE / "out"
ETA_STAGE = 0.90   # [est.] one external stage (a rod linkage, a screw or a gear pair) between the entry's output and the hinge(s)
RATIOS = np.geomspace(0.2, 150.0, 111)
PAIR_RATIOS = np.geomspace(0.2, 150.0, 29)  # Part 2's coarse grid, 26.7 % apart (the pair costs about 2x a single evaluation, 32 cases)
REFINE = 11        # points per refinement pass over +-1 step of the previous grid
FINAL_STEP = 0.003  # refine until the log step is below this (0.3 %)
LINK_RATIOS = np.geomspace(0.05, 2000.0, 400)
BIN_DEG = 2.0      # the link bound's pf-angle bins
KS = (0.26, 0.4, 0.67, 1.0)      # ie lever / pf lever; 0.26 = 10 mm / 38 mm, what the heel geometry allows
IE_SCALES = (0.0, 0.25, 0.5, 1.0)
BASES = ("A", "D")
K_FIT = 0.26
STACK_ROD_MM = 12
NEEDS = ("T_cont", "T_peak", "w_rated", "w_noload", "J_rotor")
_UNITS: dict = {}


# ---------------------------------------------------------------------------------------------------------------- trials and evaluation

def trials(half: bool = False, zero_ie: bool = False) -> dict:
    """The sizing speeds' trials; half halves both pf torque bases; zero_ie stops the ie hinge (q_ie, qd_ie = 0), for the pair's limiting test."""
    out = {}
    for sp in a.SIZING_SPEEDS:
        t = dict(a._trials(sp))
        if half:
            t["tau_pf_a"], t["tau_pf_d"] = 0.5 * t["tau_pf_a"], 0.5 * t["tau_pf_d"]
        if zero_ie:
            t["q_ie"], t["qd_ie"] = np.zeros_like(t["q_ie"]), np.zeros_like(t["qd_ie"])
        out[sp] = t
    return out


def single(m: dict, trs: dict, basis: str, N: float, eta: float) -> dict:
    """One actuator on the pf hinge at fixed ratio N: anklelib.worst_over_speeds_1dof on the given trials."""
    with np.errstate(invalid="ignore"):  # rows(): 0 / 0 where the boundary is 0 and the torque is 0, in the branch np.where discards
        return a._combine({sp: a.rows(a.map_1dof(t, basis, m, float(N), eta), m) for sp, t in trs.items()})


def unit_ports(trs: dict, basis: str, ie_scale: float, k: float, eta: float = ETA_STAGE) -> dict:
    """map_2dof at N = 1 with zero inertia, per speed: each actuator's load (efficiency applied), rate and rate derivative."""
    zero = {"J_output": 0.0}
    J1 = np.array([[1.0, k], [1.0, -k]])
    out = {}
    for sp, t in trs.items():
        ports = a.map_2dof(t, basis, ie_scale, (zero, zero), J1, eta)
        out[sp] = [{"load": p["load"], "omega": p["omega"], "domega": a.ddt(p["omega"], p["T"]), "T": p["T"]} for p in ports]
    return out


def pair(m: dict, units: dict, N: float) -> dict:
    """The pair at ratio N from unit_ports (equal actuators): anklelib.worst_over_speeds_2dof's result, built by scaling."""
    per = [{}, {}]
    for sp, ports in units.items():
        for k, p in enumerate(ports):
            load, w, inertia = p["load"] / N, p["omega"] * N, m["J_output"] * N * p["domega"]
            tq = load + inertia
            with np.errstate(invalid="ignore"):
                per[k][sp] = a.rows({"torque": tq, "load": load, "inertia": inertia, "omega": w, "T": p["T"], "motoring": tq * w >= 0.0}, m)
    acts = [a._combine(per[k]) for k in range(2)]
    kw = max(range(2), key=lambda k: acts[k]["worst_u"])
    return {"actuators": acts, "worst_actuator": kw, "worst_row": acts[kw]["worst_row"], "worst_u": acts[kw]["worst_u"],
            "at_speed": acts[kw]["at_speed"][acts[kw]["worst_row"]]}


def best_ratio(f, grid=RATIOS) -> dict:
    """Minimise f(N)['worst_u'] on the grid, then refinement passes of REFINE points over +-1 step around the best until the step is below
    FINAL_STEP (log). Returns the optimum and the coarse grid's u (for the feasible window)."""
    us = np.array([f(N)["worst_u"] for N in grid])
    i = int(np.argmin(us))
    best_N, best_u = float(grid[i]), float(us[i])
    step = math.log(grid[1] / grid[0])
    while step > FINAL_STEP:
        lo, hi = max(math.log(grid[0]), math.log(best_N) - step), min(math.log(grid[-1]), math.log(best_N) + step)
        for N in np.exp(np.linspace(lo, hi, REFINE)):
            u = f(N)["worst_u"]
            if u < best_u:
                best_N, best_u = float(N), float(u)
        step = 2.0 * step / (REFINE - 1)
    r = f(best_N)
    return {"N": best_N, "at_grid_edge": i in (0, len(grid) - 1), "r": r, "grid_u": us}


def summary(b: dict, pair_result: bool = False) -> dict:
    r = b["r"]
    src = r["actuators"][r["worst_actuator"]] if pair_result else r
    out = {"u": r["worst_u"], "N": b["N"], "row": r["worst_row"], "at_grid_edge": b["at_grid_edge"],
           "rows": {x: src[x] for x in a.ROWS}, "at_speed": src["at_speed"][src["worst_row"]]}
    if pair_result:
        out["actuator"] = r["worst_actuator"]
    return out


def window(f, us) -> dict | None:
    """[N_min, N_max] with u <= 1 from the coarse grid, each edge bisected against its failing neighbour to 0.1 %."""
    ok = us <= 1.0
    if not ok.any():
        return None
    idx = np.flatnonzero(ok)

    def edge(i_pass, i_fail):
        lp, lf = math.log(RATIOS[i_pass]), math.log(RATIOS[i_fail])
        while abs(lp - lf) > 1e-3:
            mid = 0.5 * (lp + lf)
            if f(math.exp(mid))["worst_u"] <= 1.0:
                lp = mid
            else:
                lf = mid
        return math.exp(lp)
    lo = float(RATIOS[0]) if idx[0] == 0 else edge(idx[0], idx[0] - 1)
    hi = float(RATIOS[-1]) if idx[-1] == len(RATIOS) - 1 else edge(idx[-1], idx[-1] + 1)
    return {"N_min": lo, "N_max": hi, "contiguous": bool(idx[-1] - idx[0] + 1 == len(idx)),
            "open_at_grid_edge": bool(idx[0] == 0 or idx[-1] == len(RATIOS) - 1)}


def bounds(m: dict, basis: str) -> dict:
    """link: max over pf-angle bins of min over N of max over the bin's samples of 1.5 |tau| / (N x available(|qd| N)); fixed_env: one N for all
    bins (min over N of the max over every sample); cvt: N per sample. Lossless, no inertia torque, both sizing speeds pooled."""
    T_rep = a.rep_torque(m)
    trs = [a._trials(sp) for sp in a.SIZING_SPEEDS]
    tau = np.concatenate([a.tau_pf(t, basis).ravel() for t in trs])
    qd = np.concatenate([t["qd_pf"].ravel() for t in trs])
    q = np.degrees(np.concatenate([t["q_pf"].ravel() for t in trs]))
    N = LINK_RATIOS
    mot, w = tau * qd >= 0, np.abs(qd)
    need = a.FACTOR["envelope"] * np.abs(tau)
    cvt, link, per_N = 0.0, 0.0, np.zeros(len(N))
    bins = np.floor(q / BIN_DEG).astype(int)
    for b in np.unique(bins):
        sl = bins == b
        cap = a.torque_available(m, w[sl, None] * N[None, :], T_rep, mot[sl, None]) * N[None, :]
        with np.errstate(divide="ignore", invalid="ignore"):
            u = np.where(cap > 0, need[sl, None] / cap, np.inf)
        worst = u.max(axis=0)
        cvt = max(cvt, float(u.min(axis=1).max()))
        link = max(link, float(worst.min()))
        per_N = np.maximum(per_N, worst)
    j = int(np.argmin(per_N))
    return {"link": link, "fixed_env": float(per_N[j]), "fixed_env_N": float(N[j]), "cvt": cvt, "n_bins": int(len(np.unique(bins)))}


# ---------------------------------------------------------------------------------------------------------------- fit survey

def fit(eid: str, survey: dict) -> dict:
    short = eid.removeprefix("cubemars-")
    body = survey["inline_bodies"].get(short)
    st = survey["stack"]["pairs"].get(f"{short} over {short}, rod {STACK_ROD_MM}")
    out = {"surveyed_inline": body is not None, "fits_inline_housed_5mm": None, "span_5mm": None, "span_5mm_with_knee_keepout": None,
           "best_housed_margin_mm": None, "stack_feasible_12mm": None if st is None else bool(st["feasible"]),
           "stack_worst_margin_mm": None if st is None or st.get("best") is None else st["best"]["worst_margin_mm"]}
    if body is not None:
        h = body["housed"]
        out["fits_inline_housed_5mm"] = h["inline"]["stations_5mm"] is not None
        out["span_5mm"] = h["inline"]["stations_5mm"]
        out["span_5mm_with_knee_keepout"] = (h.get("knee_keepout") or {}).get("stations_5mm_with")
        out["best_housed_margin_mm"] = None if h["inline"]["best"] is None else h["inline"]["best"]["margin_mm"]
        out["housed_od_x_length_mm"] = [h["od_mm"], h["length_mm"]]
    return out


# ---------------------------------------------------------------------------------------------------------------- one entry

def units() -> dict:
    if not _UNITS:
        trs = trials()
        for basis in BASES:
            for ie in IE_SCALES:
                for k in KS:
                    _UNITS[(basis, ie, k)] = unit_ports(trs, basis, ie, k)
    return _UNITS


def entry(eid: str) -> tuple:
    m = a.motor(eid)
    trs, half = trials(), trials(half=True)
    e = {"category": m["category"], "gearless": m["gearless"], "mass_kg": m["mass_kg"], "od_mm": m["od_mm"], "length_mm": m["length_mm"],
         "price_usd": m["price_usd"], "T_cont": m["T_cont"], "T_peak": m["T_peak"], "T_rep": a.rep_torque(m), "N_internal": m["N_internal"],
         "w_noload": m["w_noload"], "corner_power_w": m["T_cont"] * m["w_rated"], "single": {}, "pair": {}}
    for basis in BASES:
        f_real = lambda N, b=basis: single(m, trs, b, N, ETA_STAGE)
        real = best_ratio(f_real)
        s = {"real": summary(real), "ideal": summary(best_ratio(lambda N, b=basis: single(m, trs, b, N, 1.0))),
             "window": window(f_real, real["grid_u"]), **bounds(m, basis)}
        if not m["gearless"]:
            m2 = dict(m, gearless=True)  # rep_torque then returns the datasheet peak
            s["trep_peak"] = summary(best_ratio(lambda N, b=basis: single(m2, trs, b, N, ETA_STAGE)))
        e["single"][basis] = s
        p = {"single_half": summary(best_ratio(lambda N, b=basis: single(m, half, b, N, ETA_STAGE)))}
        for ie in IE_SCALES:
            for k in KS:
                u = units()[(basis, ie, k)]
                p[pk(ie, k)] = summary(best_ratio(lambda N, u=u: pair(m, u, N), PAIR_RATIOS), pair_result=True)
        e["pair"][basis] = p
    return eid, e


# ---------------------------------------------------------------------------------------------------------------- output

def rnd(x):
    if isinstance(x, dict):
        return {k: rnd(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v) for v in x]
    if isinstance(x, (bool, np.bool_)):
        return bool(x)
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(f"{float(x):.4g}") + 0.0
    if isinstance(x, np.integer):
        return int(x)
    return x


def pk(ie: float, k: float = K_FIT) -> str:
    return f"ie{ie:g}_k{k:g}"


def lists(entries: dict) -> dict:
    ok = {i: e for i, e in entries.items() if "skipped" not in e}
    a_ = sorted(i for i, e in ok.items() if all(e["single"][b]["real"]["u"] <= 1.0 for b in BASES))
    b_ = [i for i in a_ if ok[i]["fit"]["fits_inline_housed_5mm"]]
    c_ = {f"{ie:g}": sorted(i for i, e in ok.items() if all(e["pair"][b][pk(ie)]["u"] <= 1.0 for b in BASES)) for ie in IE_SCALES}
    d_ = {ie: [i for i in v if ok[i]["fit"]["stack_feasible_12mm"]] for ie, v in c_.items()}
    integ = {i: e for i, e in ok.items() if e["category"] not in a.GEARLESS}
    ib = {}
    for b in BASES:
        def best(key, ids=integ):
            j = min(ids, key=lambda i: key(ids[i]))
            return {"id": j, "u": key(ids[j])}
        ib[b] = {"single_real": best(lambda e: e["single"][b]["real"]["u"]),
                 "single_ideal": best(lambda e: e["single"][b]["ideal"]["u"]),
                 "single_trep_peak": best(lambda e: e["single"][b]["trep_peak"]["u"]),
                 "single_link": best(lambda e: e["single"][b]["link"]),
                 f"pair_ie0_k{K_FIT:g}": best(lambda e: e["pair"][b][pk(0.0)]["u"]),
                 "pair_ie0_any_k": best(lambda e: min(e["pair"][b][pk(0.0, k)]["u"] for k in KS))}
    return {"a_single_pass_both_bases": a_, "b_of_a_fit_housed_5mm": b_, "c_pair_pass_k0.26_both_bases": c_, "d_of_c_stack_12mm": d_,
            "integrated_best": ib, "integrated_ids": sorted(integ)}


def main() -> None:
    t0 = time.time()
    survey = json.loads((OUT / "a3_fit_survey.json").read_text(encoding="utf-8"))
    res = {"schema": "dg-004-ankle-a2/1", "eta_stage": ETA_STAGE, "ratio_grid": [float(RATIOS[0]), float(RATIOS[-1]), len(RATIOS)],
           "refine": f"2 passes of {REFINE} points over +-1 step", "link_ratio_grid": [float(LINK_RATIOS[0]), float(LINK_RATIOS[-1]), len(LINK_RATIOS)],
           "bin_deg": BIN_DEG, "ks": list(KS), "ie_scales": list(IE_SCALES), "k_fit": K_FIT, "stack_rod_mm": STACK_ROD_MM,
           "speeds": list(a.SIZING_SPEEDS), "entries": {}}
    todo = []
    for eid in a.catalog_ids():
        try:
            m = a.motor(eid)
        except ValueError as ex:
            res["entries"][eid] = {"skipped": str(ex).split(": ", 1)[1]}
            continue
        miss = [x for x in NEEDS if m[x] is None]
        if miss or m["w_noload"] <= m["w_rated"]:
            res["entries"][eid] = {"skipped": f"not cited: {', '.join(miss)}" if miss else "no-load speed <= rated speed"}
            continue
        todo.append(eid)
    units()  # before the fork, so the workers share it
    workers = int(os.environ.get("A2_WORKERS", min(4, os.cpu_count() or 1)))
    with mp.Pool(workers) as pool:
        for eid, e in pool.imap_unordered(entry, todo):
            e["fit"] = fit(eid, survey)
            res["entries"][eid] = e
    res["entries"] = rnd(dict(sorted(res["entries"].items())))
    res["lists"] = lists(res["entries"])
    OUT.mkdir(exist_ok=True)
    (OUT / "a2_screen.json").write_text(json.dumps(res, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    report(res)
    print(f"run time {time.time() - t0:.0f} s on {workers} workers")


def report(res: dict) -> None:
    ent = res["entries"]
    ok = {i: e for i, e in ent.items() if "skipped" not in e}
    sk = {i: e["skipped"] for i, e in ent.items() if "skipped" in e}
    ab = {"envelope": "env", "recurring_peak": "rpk", "tail": "tail", "thermal": "thm"}
    print(f"{len(ok)} entries scored, {len(sk)} skipped: " + "; ".join(f"{i} ({r})" for i, r in sk.items()))
    print(f"eta {ETA_STAGE}; u = worst row, worse of {'/'.join(a.SIZING_SPEEDS)} m/s; pair: k = {K_FIT}, worse of A and D, per ie_scale; "
          f"fit: housed inline 5 mm span / stack 12 mm rod (- = not surveyed)")
    print(f"{'entry':23} {'cat':4} {'kg':>4} | A u_real   N  row  ideal  link | D u_real   N  row  ideal  link | Trep=pk A/D | half  "
          f"pair ie0  .25   .5    1 | fit5     stack")
    for i, e in sorted(ok.items(), key=lambda kv: max(kv[1]["single"][b]["real"]["u"] for b in BASES)):
        s = f"{i.removeprefix('cubemars-'):23} {e['category'][:4]:4} {e['mass_kg'] or 0:4.2f} |"
        for b in BASES:
            r = e["single"][b]
            edge = "*" if r["real"]["at_grid_edge"] else " "
            s += f"  {r['real']['u']:6.2f} {r['real']['N']:5.1f}{edge}{ab[r['real']['row']]:4} {r['ideal']['u']:5.2f} {r['link']:5.2f} |"
        s += f" {e['single']['A']['trep_peak']['u']:5.2f}/{e['single']['D']['trep_peak']['u']:<5.2f}|" if not e["gearless"] else f" {'':11}|"
        s += f" {max(e['pair'][b]['single_half']['u'] for b in BASES):4.2f}  "
        s += " ".join(f"{max(e['pair'][b][pk(ie)]['u'] for b in BASES):5.2f}" for ie in IE_SCALES)
        f = e["fit"]
        fs = "-" if f["fits_inline_housed_5mm"] is None else (f"{f['span_5mm']['from_mm']:.0f}-{f['span_5mm']['to_mm']:.0f}" if f["fits_inline_housed_5mm"] else "no")
        st = "-" if f["stack_feasible_12mm"] is None else ("yes" if f["stack_feasible_12mm"] else "no")
        print(s + f" | {fs:8} {st}")
    L = res["lists"]
    print("(* = best N on the grid's end.) half = single actuator on half the pf torque (the pair's ie0 limit if the ie hinge stood still)")
    print(f"(a) single passes both bases (u_real <= 1): {L['a_single_pass_both_bases'] or 'none'}")
    print(f"(b) of (a), fits housed inline at 5 mm: {L['b_of_a_fit_housed_5mm'] or 'none'}")
    for ie in IE_SCALES:
        key = f"{ie:g}"
        print(f"(c) pair passes k={K_FIT} both bases, ie_scale {key}: {L['c_pair_pass_k0.26_both_bases'][key] or 'none'}")
        print(f"(d)   of those, stacks with a 12 mm rod: {L['d_of_c_stack_12mm'][key] or 'none'}")
    for b in BASES:
        ib = L["integrated_best"][b]
        print(f"integrated geared best, basis {b}: " + "; ".join(f"{k} {v['u']:.2f} ({v['id'].removeprefix('cubemars-')})" for k, v in ib.items()))


if __name__ == "__main__":
    main()
