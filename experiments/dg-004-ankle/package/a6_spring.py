"""dg-004-ankle A6: a spring in parallel with the plantar-dorsiflexion drive (an "Achilles spring"). Writes out/a6_spring.json.

Run: python experiments/dg-004-ankle/package/a6_spring.py      (multiprocessing over the spring grid, 4 processes; the run time is printed)

The spring sits in parallel at the joint, so the recorded trials' joint torque and motion are unchanged and the drive supplies the rest:
    tau_drive = tau_joint - tau_s(q)
Spring models, the torque the spring applies to the foot in the model's sign (pf angle and torque positive in dorsiflexion), q in rad:
    S1 one-way linear   tau_s = -k max(q - q0, 0)   engages when the ankle dorsiflexes past q0 and pushes toward plantarflexion (a slack tendon)
    S2 two-way linear   tau_s = -k (q - q0)         for every q
Grid: k in K_GRID (N m/rad), q0 in Q0_GRID_DEG. The asked grid was k 0..900 step 100, q0 -10..10 step 5. Run 1 put the best spring at
q0 = -10 (the edge) for 22 of 24 motor x share x basis cases; run 2 (q0 to -20) put it at q0 = -15/-20 with k = 100/200, i.e. at or next to the
low-k edge; so q0 now runs to -30 and k = 50 is added. A spring with q0 far below the walking range and a small k is a near-constant
plantarflexing bias torque, which is what the grid search drifts toward (see the report). k = 0 is the no-spring baseline (identical for every model and q0, so it is scored once).
To score through anklelib without editing it, with_spring() returns a shallow copy of a trial dict whose tau_pf_a and tau_pf_d are replaced by the
drive's torque (times the share); the input dict is not changed.

1. joint level, no motor: the drive's per-stride peak |torque| (p95, max), pooled RMS, per-stride peak positive power (p95), positive work per
   stride (mean), and the per-stride dorsiflexion-direction peak max(tau_drive, 0) (p95, max; the spring's cost); each also as a ratio to k = 0.
   The spring's own per-stride peak |torque| and peak stored energy (p95, max). Statics: tau_s at the model's dorsiflexion limit (+25 deg), at quiet
   standing (+0.5 deg) with the drive torque that holds it, and at the plantarflexion limit (-62.1 deg, S2 only).
   Quiet standing: sim/runs/DIGEST.md stand_static gives ankle_pdflex 0.30 N m at 0.5 deg (the 1.77 N m at 0.4..0.5 deg is hold_pose, which
   CLAUDE.md says not to use for standing loads); the digest gives a magnitude, not a sign, so the holding torque is reported for both signs of
   the joint torque and for both values.
2. reference: the trials' own quasi-stiffness, least squares of joint torque on angle (with intercept) over the stance samples with q > 0 and
   dq/dt > 0, all samples of all stride-limbs equally weighted; K = -slope, R^2, and the angle where the fit crosses zero torque.
3. motor level: one drive at a fixed ratio N with one 0.90 stage (map_1dof with a constant jac = N); the rows are anklelib.rows (adr-0009 D3/D4,
   balance factors), worse of the sizing speeds 1.4 and 1.6 m/s row by row (anklelib._combine). N is searched on 17 log-spaced points over 10..120,
   then 9 log-spaced points strictly between the best point's neighbours (ties to the lower N); `N_at_edge` marks a best N at 10 or 120. Two drives sharing pf: each sees
   tau_drive / 2 with its own rotor inertia (ie_scale 0; not map_2dof). At each best spring, the quiet-standing hold at the port
   (|drive hold| x share / N / eta, eta dividing because a static hold counts as driving in map_1dof) over T_cont: not an adr-0009 row, a flag.
4. honesty: the subjects (sorted ids, all speeds) split into two fixed halves by alternation; on each half the best (model, k, q0, N) is picked
   per motor, share and basis, and its u is reported on the other half at the same N. Sensitivity of the in-sample chosen point: u at k x 0.8,
   k x 1.2, q0 -3 deg, q0 +3 deg and the four corners, N held. All of this is done for three families of candidates: `all` (the whole grid),
   `q0_ge_0` (q0 >= 0, so the spring is near zero at quiet standing; added after run 2 showed the best springs hold up to 2.4 x T_cont while
   standing) and `no_spring` (k = 0: the same holdout with only N picked, the reference for the spring's holdout loss).
5. at the in-sample chosen spring (families `all` and `q0_ge_0`) for the RI75-PH (one drive) and the RI70 (one and two drives): the rows at 0.5 m/s (N held; reported, not for
   sizing) and the swing-phase cost (stance flag 0): per-stride peak |tau_drive| over swing samples (p95, max) and the time-weighted RMS over swing
   samples, beside k = 0.

Choice rule for "best": the lowest worst-row u; ties go to the smaller k, then S1 before S2, then the lower q0 (stated before any result was read).
Floats in the json are rounded to 4 decimals for size; the run time goes to stdout only.
"""
from __future__ import annotations

import json
import math
import multiprocessing as mp
import os
import time

import numpy as np

import anklelib as al

OUT = al.HERE / "out"
SPEEDS = ("0.5", "1.4", "1.6")
KEYS = ("q_pf", "qd_pf", "tau_pf_a", "tau_pf_d", "q_ie", "qd_ie", "tau_ie", "q_knee", "stance", "T", "subject", "side")
MODELS = ("S1", "S2")
K_GRID = (0, 50) + tuple(range(100, 1000, 100))                          # N m/rad; 50 added (see the docstring)
Q0_GRID_DEG = (-30.0, -25.0, -20.0, -15.0, -10.0, -5.0, 0.0, 5.0, 10.0)   # widened from -10..10 (see the docstring)
FAMILIES = {"all": lambda s: True,                                        # every spring on the grid
            "q0_ge_0": lambda s: s[1] == 0 or s[2] >= 0.0,                 # standing-neutral: |tau_s| at quiet standing <= k x 0.5 deg
            "no_spring": lambda s: s[1] == 0}
MOTORS = ("cubemars-ri50-kv100", "cubemars-ri60-kv120", "cubemars-ri70-kv95", "cubemars-ri75-ph-kv70-welded", "cubemars-ri80-v2-kv75",
          "cubemars-ri85-ph-kv85-welded")
SHARES = {"one": 1.0, "two": 0.5}
ETA = 0.90                                     # [est.] one external stage
N_COARSE = np.geomspace(10.0, 120.0, 17)       # steps of x 1.168
N_FINE = 11                                     # endpoints included, so 9 new points between the best's neighbours: steps of x 1.039
Q_DF_LIMIT_DEG, Q_PF_LIMIT_DEG = 25.0, -62.1   # the model's range (sim/runs/DIGEST.md)
Q_STAND_DEG = 0.5
TAU_STAND = {"stand_static": 0.30, "hold_pose": 1.77}   # sim/runs/DIGEST.md, ankle_pdflex peak magnitude
SENS = ((0.8, 0.0), (1.2, 0.0), (1.0, -3.0), (1.0, 3.0), (0.8, -3.0), (0.8, 3.0), (1.2, -3.0), (1.2, 3.0))   # (k factor, q0 shift deg)
CHECK_MOTORS = (("cubemars-ri75-ph-kv70-welded", "one"), ("cubemars-ri70-kv95", "one"), ("cubemars-ri70-kv95", "two"))


# ---------------------------------------------------------------------------------------------------------------- the spring

def spring_torque(model: str, k: float, q0_deg: float, q):
    """The torque the spring applies to the foot (model sign), N m, at pf angle q (rad)."""
    d = np.asarray(q, float) - math.radians(q0_deg)
    if model == "S1":
        d = np.maximum(d, 0.0)
    elif model != "S2":
        raise ValueError(f"model {model!r}: 'S1' or 'S2'")
    return -float(k) * d


def spring_energy(model: str, k: float, q0_deg: float, q):
    d = np.asarray(q, float) - math.radians(q0_deg)
    if model == "S1":
        d = np.maximum(d, 0.0)
    return 0.5 * float(k) * d * d


def with_spring(tr: dict, model: str, k: float, q0_deg: float, share: float = 1.0) -> dict:
    """A shallow copy of a trial dict with tau_pf_a / tau_pf_d replaced by the drive's torque (tau_joint - tau_s) x share."""
    ts = spring_torque(model, k, q0_deg, tr["q_pf"])
    out = dict(tr)
    out["tau_pf_a"] = (tr["tau_pf_a"] - ts) * share
    out["tau_pf_d"] = (tr["tau_pf_d"] - ts) * share
    return out


def subset(tr: dict, mask) -> dict:
    out = {k: tr[k][mask] for k in KEYS}
    out["speed"], out["mass"] = tr["speed"], tr["mass"]
    return out


def halves(trs: dict) -> tuple:
    ids = sorted({str(s) for tr in trs.values() for s in tr["subject"]})
    return tuple(ids[0::2]), tuple(ids[1::2])


def spring_key(model: str, k: float, q0_deg: float) -> str:
    return "none" if k == 0 else f"{model}|{k:g}|{q0_deg:g}"


def springs() -> list:
    return [("S1", 0.0, 0.0)] + [(mo, float(k), q0) for mo in MODELS for k in K_GRID if k > 0 for q0 in Q0_GRID_DEG]


# ---------------------------------------------------------------------------------------------------------------- joint level

def _dt(T, F=100):
    return (np.asarray(T, float) / F)[:, None]


def joint_stats(tr: dict, basis: str, model: str, k: float, q0_deg: float) -> dict:
    tau = al.tau_pf(tr, basis)
    q, qd, T = tr["q_pf"], tr["qd_pf"], tr["T"]
    ts = spring_torque(model, k, q0_deg, q)
    td = tau - ts
    p = td * qd
    dt = _dt(T, q.shape[1])
    return {"peak_p95_max": al.p95_max(al.trial_peaks(td)), "rms": al.pooled_rms(td, T),
            "pos_power_p95": float(np.percentile(np.maximum(p, 0.0).max(axis=1), 95)),
            "work_pos_mean": float((np.maximum(p, 0.0) * dt).sum(axis=1).mean()),
            "df_peak_p95_max": al.p95_max(np.maximum(td, 0.0).max(axis=1)),
            "spring_peak_p95_max": al.p95_max(al.trial_peaks(ts)),
            "spring_energy_p95_max": al.p95_max(spring_energy(model, k, q0_deg, q).max(axis=1))}


def ratios(s: dict, s0: dict) -> dict:
    f = lambda a, b: None if b == 0 else a / b  # noqa: E731
    return {"peak_p95": f(s["peak_p95_max"][0], s0["peak_p95_max"][0]), "peak_max": f(s["peak_p95_max"][1], s0["peak_p95_max"][1]),
            "rms": f(s["rms"], s0["rms"]), "pos_power_p95": f(s["pos_power_p95"], s0["pos_power_p95"]),
            "work_pos_mean": f(s["work_pos_mean"], s0["work_pos_mean"]), "df_peak_p95": f(s["df_peak_p95_max"][0], s0["df_peak_p95_max"][0])}


def statics(model: str, k: float, q0_deg: float) -> dict:
    t_df = float(spring_torque(model, k, q0_deg, math.radians(Q_DF_LIMIT_DEG)))
    t_st = float(spring_torque(model, k, q0_deg, math.radians(Q_STAND_DEG)))
    hold = {name: max(abs(v - t_st), abs(-v - t_st)) for name, v in TAU_STAND.items()}   # worst sign of the joint torque
    return {"tau_s_df_limit": t_df, "tau_s_stand": t_st, "drive_hold_stand_abs_max": hold,
            "tau_s_pf_limit": float(spring_torque(model, k, q0_deg, math.radians(Q_PF_LIMIT_DEG))) if model == "S2" else None}


def stiffness_fit(tr: dict, basis: str) -> dict:
    q, qd, tau = tr["q_pf"], tr["qd_pf"], al.tau_pf(tr, basis)
    sel = (tr["stance"] > 0.5) & (q > 0.0) & (qd > 0.0)
    x, y = q[sel], tau[sel]
    slope, icpt = np.polyfit(x, y, 1)
    res = y - (slope * x + icpt)
    r2 = 1.0 - float((res ** 2).sum() / ((y - y.mean()) ** 2).sum())
    return {"K_nm_per_rad": float(-slope), "R2": r2, "n_samples": int(sel.sum()), "q_at_zero_torque_deg": float(math.degrees(-icpt / slope)),
            "q_range_deg": [float(np.degrees(x.min())), float(np.degrees(x.max()))]}


def swing_cost(tr: dict, basis: str, model: str, k: float, q0_deg: float) -> dict:
    tau = al.tau_pf(tr, basis) - spring_torque(model, k, q0_deg, tr["q_pf"])
    sw = tr["stance"] < 0.5
    w = np.repeat(_dt(tr["T"], tau.shape[1]), tau.shape[1], axis=1) * sw
    pk = np.where(sw, np.abs(tau), 0.0).max(axis=1)
    return {"peak_p95_max": al.p95_max(pk), "rms": float(np.sqrt((tau ** 2 * w).sum() / w.sum()))}


# ---------------------------------------------------------------------------------------------------------------- motor level

def evaluate(trs: dict, basis: str, m: dict, N: float, speeds=al.SIZING_SPEEDS) -> dict:
    """adr-0009 D4 rows at a fixed ratio N with one ETA stage, worse of `speeds` row by row; trs already carry the drive's torque."""
    return al._combine({sp: al.rows(al.map_1dof(trs[sp], basis, m, float(N), ETA), m) for sp in speeds})


def best_N(trs: dict, basis: str, m: dict) -> dict:
    coarse = [(evaluate(trs, basis, m, N), float(N)) for N in N_COARSE]
    i = min(range(len(coarse)), key=lambda j: (coarse[j][0]["worst_u"], coarse[j][1]))
    lo, hi = N_COARSE[max(i - 1, 0)], N_COARSE[min(i + 1, len(N_COARSE) - 1)]
    cand = [coarse[i]] + [(evaluate(trs, basis, m, N), float(N)) for N in np.geomspace(lo, hi, N_FINE)[1:-1]]
    r, Nb = min(cand, key=lambda c: (c[0]["worst_u"], c[1]))
    return {"N": Nb, "u": r["worst_u"], "row": r["worst_row"], "rows": {x: r[x] for x in al.ROWS}, "N_at_edge": bool(i in (0, len(N_COARSE) - 1))}


_W: dict = {}


def _init():
    _W["trs"] = {sp: al.load_trials(sp) for sp in al.SIZING_SPEEDS}
    h = halves(_W["trs"])
    _W["half"] = [{sp: subset(tr, np.isin(tr["subject"], list(h[j]))) for sp, tr in _W["trs"].items()} for j in (0, 1)]


def _spring_trs(trs: dict, spr, share: float) -> dict:
    return {sp: with_spring(tr, *spr, share=share) for sp, tr in trs.items()}


def _task(args):
    mid, share_name, basis, spr = args
    m, share = al.motor(mid), SHARES[share_name]
    full = best_N(_spring_trs(_W["trs"], spr, share), basis, m)
    ho = []
    for j in (0, 1):
        tin, tout = _spring_trs(_W["half"][j], spr, share), _spring_trs(_W["half"][1 - j], spr, share)
        b = best_N(tin, basis, m)
        r = evaluate(tout, basis, m, b["N"])
        ho.append({"N": b["N"], "u_in": b["u"], "u_out": r["worst_u"], "row_out": r["worst_row"]})
    return args, full, ho


def _order(spr):
    mo, k, q0 = spr
    return (k, mo, q0)


def _pick(cands: dict, key) -> tuple:
    """cands {spring: result}; the lowest key(result), ties by smaller k, S1 before S2, lower q0."""
    return min(cands.items(), key=lambda kv: (key(kv[1]),) + _order(kv[0]))


# ---------------------------------------------------------------------------------------------------------------- output

def rnd(x, n=4):
    if isinstance(x, float):
        return None if math.isnan(x) else (x if math.isinf(x) else round(x, n))
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    return x


def main() -> None:
    t0 = time.time()
    trs = {sp: al.load_trials(sp) for sp in SPEEDS}
    h = halves(trs)
    res = {"schema": "dg-004-ankle-a6/1", "settings": {
        "models": {"S1": "tau_s = -k max(q - q0, 0)", "S2": "tau_s = -k (q - q0)"}, "k_grid_nm_per_rad": list(K_GRID), "q0_grid_deg": list(Q0_GRID_DEG),
        "motors": list(MOTORS), "eta_stage": ETA, "N_search": {"coarse": [10.0, 120.0, len(N_COARSE)], "fine_points": N_FINE},
        "shares": SHARES, "sizing_speeds": list(al.SIZING_SPEEDS), "halves": {"h0": list(h[0]), "h1": list(h[1])},
        "stand": {"q_deg": Q_STAND_DEG, "joint_torque_abs_nm": TAU_STAND}, "limits_deg": [Q_PF_LIMIT_DEG, Q_DF_LIMIT_DEG]}}

    # 2. the trials' own stiffness
    res["fitted_stiffness"] = {sp: {b: stiffness_fit(trs[sp], b) for b in ("A", "D")} for sp in SPEEDS}

    # 1. joint level
    joint = {}
    base = {(b, sp): joint_stats(trs[sp], b, "S1", 0.0, 0.0) for b in ("A", "D") for sp in SPEEDS}
    for mo in MODELS:
        for k in K_GRID:
            for q0 in Q0_GRID_DEG:
                e = {"statics": statics(mo, k, q0)}
                for b in ("A", "D"):
                    e[b] = {}
                    for sp in SPEEDS:
                        s = joint_stats(trs[sp], b, mo, k, q0)
                        s["ratio_to_k0"] = ratios(s, base[(b, sp)])
                        e[b][sp] = s
                joint[f"{mo}|{k:g}|{q0:g}"] = e
    res["joint"] = joint

    # 3, 4. motor level over the grid
    sprs = springs()
    tasks = [(mid, sh, b, spr) for mid in MOTORS for sh in SHARES for b in ("D", "A") for spr in sprs]
    with mp.get_context("spawn" if os.name == "nt" else "fork").Pool(min(4, os.cpu_count() or 1), initializer=_init) as pool:
        out = pool.map(_task, tasks, chunksize=4)
    grid = {}
    for (mid, sh, b, spr), full, ho in out:
        grid.setdefault((mid, sh, b), {})[spr] = (full, ho)

    _init()   # the main process's own copy for the sensitivity and the checks
    motors = {}
    chosen = {}
    for (mid, sh, b), g in sorted(grid.items()):
        m = al.motor(mid)
        full = {s: v[0] for s, v in g.items()}
        e = {"grid": {spring_key(*s): [r["N"], r["u"], r["row"], r["N_at_edge"]] for s, r in sorted(full.items(), key=lambda kv: _order(kv[0]))},
             "none": full[("S1", 0.0, 0.0)], "pass_smallest_k": {}}
        for mo in MODELS:
            ok = [(s, r) for s, r in full.items() if r["u"] <= 1.0 and (s[1] == 0 or s[0] == mo)]
            if ok:
                s, r = min(ok, key=lambda kv: (kv[0][1], kv[1]["u"], kv[0][2]))
                e["pass_smallest_k"][mo] = {"k": s[1], "q0": s[2], "N": r["N"], "u": r["u"]}
            else:
                e["pass_smallest_k"][mo] = None
        for fam, keep in FAMILIES.items():
            fg = {s: v for s, v in g.items() if keep(s)}
            s_best, r_best = _pick({s: v[0] for s, v in fg.items()}, lambda r: r["u"])
            chosen[(mid, sh, b, fam)] = (s_best, r_best)
            f = {"best": dict(r_best, spring=spring_key(*s_best)),
                 "best_at_grid_edge": {"k": s_best[1] in (min(K_GRID[1:]), max(K_GRID)) and s_best[1] > 0,
                                       "q0": s_best[1] > 0 and s_best[2] in (min(Q0_GRID_DEG), max(Q0_GRID_DEG))}}
            hold = statics(*s_best)["drive_hold_stand_abs_max"]["stand_static"] * SHARES[sh]
            f["best"]["stand_hold"] = {"drive_nm": hold, "port_nm": hold / r_best["N"] / ETA, "port_over_T_cont": hold / r_best["N"] / ETA / m["T_cont"]}
            ho = {}
            for j in (0, 1):
                s, r = _pick({s: v[1][j] for s, v in fg.items()}, lambda r: r["u_in"])
                ho[f"pick_h{j}_test_h{1 - j}"] = dict(r, spring=spring_key(*s))
            f["holdout"] = ho
            sens = []
            mo, k, q0 = s_best
            if k > 0:
                for fk, dq in SENS:
                    r = evaluate(_spring_trs(_W["trs"], (mo, k * fk, q0 + dq), SHARES[sh]), b, m, r_best["N"])
                    sens.append({"k": k * fk, "q0": q0 + dq, "u": r["worst_u"], "row": r["worst_row"]})
            f["sensitivity_N_held"] = sens
            e[fam] = f
        motors.setdefault(mid, {}).setdefault(sh, {})[b] = e
    res["motor"] = motors

    # 5. checks at the chosen spring
    checks = {}
    for mid, sh in CHECK_MOTORS:
        m = al.motor(mid)
        for b in ("D", "A"):
            r0 = chosen[(mid, sh, b, "no_spring")][1]
            sp05_0 = {"0.5": with_spring(trs["0.5"], "S1", 0.0, 0.0, share=SHARES[sh])}
            a0 = evaluate(sp05_0, b, m, r0["N"], speeds=("0.5",))
            c = {"N_no_spring": r0["N"], "rows_0p5_no_spring": {x: a0[x] for x in al.ROWS}, "worst_0p5_no_spring": [a0["worst_row"], a0["worst_u"]],
                 "swing_no_spring": {sp: swing_cost(trs[sp], b, "S1", 0.0, 0.0) for sp in SPEEDS}}
            for fam in ("all", "q0_ge_0"):
                s, r = chosen[(mid, sh, b, fam)]
                a = evaluate({"0.5": with_spring(trs["0.5"], *s, share=SHARES[sh])}, b, m, r["N"], speeds=("0.5",))
                c[fam] = {"spring": spring_key(*s), "N": r["N"], "rows_0p5": {x: a[x] for x in al.ROWS}, "worst_0p5": [a["worst_row"], a["worst_u"]],
                          "swing": {sp: swing_cost(trs[sp], b, *s) for sp in SPEEDS}}
            checks[f"{mid}|{sh}|{b}"] = c
    res["chosen_checks"] = checks

    OUT.mkdir(exist_ok=True)
    (OUT / "a6_spring.json").write_text(json.dumps(rnd(res), indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    report(res, time.time() - t0)


def report(res: dict, secs: float) -> None:
    j = res["joint"]
    b0 = j["S1|0|0"]["D"]["1.6"]
    print(f"A6 parallel ankle spring. Joint level, basis D, 1.6 m/s, S1. k = 0: |peak| p95 {b0['peak_p95_max'][0]:.1f}, rms {b0['rms']:.1f}, DF peak p95 "
          f"{b0['df_peak_p95_max'][0]:.1f} N m, P+ p95 {b0['pos_power_p95']:.0f} W, W+ {b0['work_pos_mean']:.1f} J")
    print("  cells: drive |peak| p95 / rms / DF peak p95, N m (W+ in the json); columns q0 = " + ", ".join(f"{q:+g}" for q in Q0_GRID_DEG) + " deg")
    for k in K_GRID[1:]:
        cells = []
        for q0 in Q0_GRID_DEG:
            s = j[f"S1|{k}|{q0:g}"]["D"]["1.6"]
            cells.append(f"{s['peak_p95_max'][0]:3.0f}/{s['rms']:3.0f}/{s['df_peak_p95_max'][0]:3.0f}")
        print(f"  k {k:3d}: " + "  ".join(cells))
    st = j["S1|500|0"]["statics"], j["S2|500|0"]["statics"]
    print(f"  statics k 500, q0 0: S1 tau_s at +25 deg {st[0]['tau_s_df_limit']:.0f}, at stand {st[0]['tau_s_stand']:.1f}; S2 at +25 {st[1]['tau_s_df_limit']:.0f}, "
          f"at stand {st[1]['tau_s_stand']:.1f}, at -62.1 {st[1]['tau_s_pf_limit']:.0f} N m")
    s10 = j[f"S1|900|{min(Q0_GRID_DEG):g}"]["statics"]
    print(f"  worst standing hold (S1/S2 k 900 q0 {min(Q0_GRID_DEG):g}): tau_s {s10['tau_s_stand']:.0f} N m, drive hold "
          f"{s10['drive_hold_stand_abs_max']['stand_static']:.0f} N m")
    print("Fitted quasi-stiffness (stance, q > 0, dq/dt > 0): K N m/rad (R^2, zero-torque angle deg)")
    for sp, v in res["fitted_stiffness"].items():
        print(f"  {sp}: " + "  ".join(f"{b} {v[b]['K_nm_per_rad']:.0f} (R2 {v[b]['R2']:.2f}, {v[b]['q_at_zero_torque_deg']:+.1f}; n {v[b]['n_samples']})" for b in ("A", "D")))
    print("Per motor (fixed ratio, eta 0.90, worse of 1.4/1.6): u no spring (N) | best of all: u (spring, N, row) [EDGE] stand-hold/T_cont |")
    print("  best with q0 >= 0: u (spring, N) stand/T_cont | smallest passing k S1/S2 [k,q0]. Line 2: holdout u_in/u_out pick h0->h1, h1->h0 per family;"
          " sensitivity worst u (k +-20 %, q0 +-3 deg, N held)")
    for mid, e1 in res["motor"].items():
        for sh in SHARES:
            for b in ("D", "A"):
                e = e1[sh][b]
                n, a, z = e["none"], e["all"], e["q0_ge_0"]
                pk = "/".join("-" if e["pass_smallest_k"][mo] is None else f"[{e['pass_smallest_k'][mo]['k']:g},{e['pass_smallest_k'][mo]['q0']:g}]" for mo in MODELS)
                ed = a["best_at_grid_edge"]
                edge = (" EDGE" + ("k" if ed["k"] else "") + ("q0" if ed["q0"] else "")) if (ed["k"] or ed["q0"]) else ""
                ab, zb = a["best"], z["best"]
                print(f"  {mid[9:]:19} {sh} {b}: {n['u']:.2f} (N {n['N']:.0f}) | {ab['u']:.2f} ({ab['spring']}, N {ab['N']:.0f}, {ab['row'][:7]}){edge} "
                      f"{ab['stand_hold']['port_over_T_cont']:.2f} | {zb['u']:.2f} ({zb['spring']}, N {zb['N']:.0f}) {zb['stand_hold']['port_over_T_cont']:.2f} | {pk}")
                h = lambda f: "{:.2f}/{:.2f}, {:.2f}/{:.2f}".format(*(e[f]["holdout"][p][x] for p in ("pick_h0_test_h1", "pick_h1_test_h0") for x in ("u_in", "u_out")))  # noqa: E731
                sv = lambda f: max((x["u"] for x in e[f]["sensitivity_N_held"]), default=float("nan"))  # noqa: E731
                print(f"      holdout all {h('all')}; q0>=0 {h('q0_ge_0')}; none {h('no_spring')} | sens all {sv('all'):.2f}, q0>=0 {sv('q0_ge_0'):.2f}")
    print("Checks at the chosen spring (N held): 0.5 m/s worst row; swing |peak| p95 / rms at 1.6 m/s (N m). no spring | all | q0>=0")
    for key, c in res["chosen_checks"].items():
        s0 = c["swing_no_spring"]["1.6"]
        cell = lambda f: (f"{c[f]['spring']}: {c[f]['worst_0p5'][0][:7]} {c[f]['worst_0p5'][1]:.2f}, swing {c[f]['swing']['1.6']['peak_p95_max'][0]:.0f}/"  # noqa: E731
                          f"{c[f]['swing']['1.6']['rms']:.0f}")
        print(f"  {key[9:]}: {c['worst_0p5_no_spring'][0][:7]} {c['worst_0p5_no_spring'][1]:.2f}, swing {s0['peak_p95_max'][0]:.0f}/{s0['rms']:.0f} | "
              f"{cell('all')} | {cell('q0_ge_0')}")
    print(f"run time {secs:.0f} s")


if __name__ == "__main__":
    main()
