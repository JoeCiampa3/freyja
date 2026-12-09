"""dg-001-hip-arch, verdict L for a hip whose two main axes are turned about the vertical (approach A5 with the exact, pose-dependent map of hiparch/chain.py).

    python study_turned.py scan       results/turned_scan.json    per unit and T_rep rule: over the turn phi, each mechanism axis's least utilization at its best cable ratio
    python study_turned.py holdout    results/turned_holdout.json the AKE90-8 optimum chosen without one subject and judged on that subject (15 folds)
    python study_turned.py final      results/turned_final.json   every row of the scan's best turned hip, the rotation unit's menu, sensitivities, reported numbers
    python study_turned.py needed     results/trep_needed.json    the least T_rep / T_cont at which each layout closes (the bench question)
    python study_turned.py coupled    results/turned_coupled_ake90-8_t_cont.json  both main units fixed in the pelvis: the routed and the general coupling per turn

One unit per mechanism axis through its own cable stage (ratio n, efficiency hiparch/layouts.CABLE_ETA): axis 1 is pelvis-fixed and turned by phi from the model's flexion axis toward
its adduction axis, axis 2 is carried by axis 1 and perpendicular to it at the zero pose, axis 3 is the thigh's long axis (the rotation unit, where the model has it). phi = 0 is the
model's own chain (approach A2). Each port depends only on its own ratio, so the scan is a grid: phi every 5 degrees, refined to 1 degree around the best, and 61 ratios from 0.5 to 12.
The cases are the ticket's: walking at 1.4 and 1.6 m/s, both limbs, and the two static rows.
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hiparch import chain, demand, layouts, rows  # noqa: E402
from candidates import scorer_cases  # noqa: E402
from study_load import dump, result_name, resume, unit  # noqa: E402

RATIOS = np.round(np.geomspace(0.5, 12.0, 61), 4)
PHI_COARSE = np.arange(-45.0, 46.0, 5.0)
K_FLOOR = 0.5                     # the ticket's verdict K
SETS = (("ake90-8", "t_cont"), ("ake90-8", "t_pk"), ("ak10-9", "t_cont"), ("ak10-9", "t_pk"), ("akh70-16", "t_cont"), ("akh70-16", "t_pk"), ("akh70-48", "t_pk"), ("ak80-64", "t_pk"))
PORTS = ("fe", "aa", "ier")       # hiparch/layouts.serial's port names; here they are mechanism axes 1, 2 and 3


def axis_u(u, tc, k: int, n: float, eta: float | None = None) -> tuple:
    """(utilization, binding row) of the unit behind mechanism axis k at ratio n: the largest closing row over the (already turned) cases. The same number as rows.evaluate's for
    that port of a diagonal layout (tests/test_engine.py), computed for the one port."""
    lay = layouts.serial([u] * 3, n=(n, n, n), eta=[layouts.CABLE_ETA if eta is None else eta] * 3)
    worst = (0.0, None)
    for c in tc:
        tau, w = rows.port_trials(c, lay)
        r = rows.unit_rows(u, tau[:, :, k], w[:, :, k], c.dt)
        for row in rows.CLOSING:
            if r[row] > worst[0]:
                worst = (min(r[row], rows.BIG), row)
    return worst


def refine(u, tc, k: int, j: int, col) -> tuple:
    """The grid's best ratio RATIOS[j] for axis k made continuous: a bounded scalar search between the grid's two neighbours (the utilization falls with the ratio until a speed
    limit binds, so there is one minimum). Returns (u, n, binding row); never worse than the grid's value."""
    from scipy.optimize import minimize_scalar
    lo, hi = RATIOS[max(j - 1, 0)], RATIOS[min(j + 1, len(RATIOS) - 1)]
    m = minimize_scalar(lambda n: axis_u(u, tc, k, float(n))[0], bounds=(float(lo), float(hi)), method="bounded", options={"xatol": 2e-3})
    if m.fun < col[j]:
        return float(m.fun), float(m.x), axis_u(u, tc, k, float(m.x))[1]
    return float(col[j]), float(RATIOS[j]), axis_u(u, tc, k, float(RATIOS[j]))[1]


SPEED_MARGIN = 0.90              # [design, this goal] a design point keeps the fastest sample at or below this share of the unit's zero-torque speed; 1.0 is the bare optimum


def speed_cap(u, tc, k: int, margin: float) -> float:
    """The largest ratio at which the fastest sample of the cases on axis k stays at `margin` of the unit's zero-torque speed."""
    return margin * u.w_free / max(float(np.abs(c.qd[:, :, k]).max()) for c in tc)


def best_ratio(u, tc, k: int, margin: float | None = None) -> tuple:
    """(u, n, binding row) of axis k at its best ratio: the grid, then refine(). With `margin`, among the ratios no larger than speed_cap()."""
    if margin is None:
        col = [axis_u(u, tc, k, float(n))[0] for n in RATIOS]
        return refine(u, tc, k, int(np.argmin(col)), col)
    cap = speed_cap(u, tc, k, margin)
    ns = [float(n) for n in RATIOS if n < cap] + [cap]
    col = [axis_u(u, tc, k, n) for n in ns]
    j = int(np.argmin([c[0] for c in col]))
    return float(col[j][0]), ns[j], col[j][1]


def at_phi(u, phi, cs, per_trial=False):
    """For one unit on every axis: (u[ratio, axis], binding row[ratio][axis], largest |p2| in degrees[, per-trial envelope utilization per walking case])."""
    tc = [chain.to_chain(c, phi) for c in cs]
    grid = np.zeros((len(RATIOS), 3))
    bind = [[None] * 3 for _ in RATIOS]
    trials = {}
    for i, n in enumerate(RATIOS):
        lay = layouts.serial([u] * 3, n=(n, n, n), eta=[layouts.CABLE_ETA] * 3)
        ev = rows.evaluate(lay, tc)
        for k, port in enumerate(PORTS):
            worst = max(((r[row], row) for r in ev["ports"][port]["cases"].values() for row in rows.CLOSING), key=lambda t: t[0])
            grid[i, k], bind[i][k] = min(worst[0], rows.BIG), worst[1]
        if per_trial:
            for c in tc:
                if c.info.get("static"):
                    continue
                tau, w = rows.port_trials(c, lay)
                trials.setdefault(c.name, []).append(np.stack([rows.envelope_per_trial(u, tau[:, :, k], w[:, :, k]) for k in range(3)], axis=1))
    p2 = max(c.info.get("p2_abs_max_deg", 0.0) for c in tc)
    return (grid, bind, p2, {k: np.array(v) for k, v in trials.items()}) if per_trial else (grid, bind, p2)


def k_floor(phi: float) -> dict:
    """Verdict K for the turned chain over the model's hip range (the 590 poses of tools/envelope/foreign.default_samples): the smallest singular value of the hinge-to-mechanism rate
    map with each mechanism axis's row scaled to unit length (1 for the model's own chain), and the mechanism's own angle ranges."""
    from hiparch import fit
    if not hasattr(k_floor, "q"):
        k_floor.q = np.radians(fit.hip_rotations()[1])
    p, M = chain.solve(k_floor.q, phi)
    sv = np.linalg.svd(M / np.linalg.norm(M, axis=2, keepdims=True), compute_uv=False)[:, -1]
    return {"sigma_floor": float(sv.min()), "p2_abs_max_deg": float(np.degrees(np.abs(p[:, 1]).max())),
            "range_deg": [[float(np.degrees(p[:, k].min())), float(np.degrees(p[:, k].max()))] for k in range(3)]}


def scan_doc() -> dict:
    cs = scorer_cases()
    out = {"note": "u = the largest closing-row utilization of that mechanism axis's port over the ticket's cases at its best ratio (the grid, then a bounded search between the grid's neighbours; u_grid, n_grid: the grid's own best); pair = max(axis 1, axis 2); u <= 1 passes",
           "ratios": [float(RATIOS[0]), float(RATIOS[-1]), len(RATIOS)], "cable_efficiency": layouts.CABLE_ETA, "sets": {}}
    from hiparch import catalog, curves
    from study_load import UNITS
    out["sets"] = resume("turned_scan.json", "sets", {"note": out["note"]})
    for name, trep in SETS:
        if catalog.BOUNDARY == "chart" and UNITS[name] not in curves.CALIB:
            continue                                                   # no chart: the two-point result stands
        if f"{name}|{trep}" in out["sets"]:
            continue
        u = unit(name, trep)
        phis = list(PHI_COARSE)
        res = {}
        for rnd_ in range(2):
            for phi in phis:
                if phi in res:
                    continue
                grid, bind, p2 = at_phi(u, float(phi), cs)
                j = grid.argmin(axis=0)
                tc_ = [chain.to_chain(c, float(phi)) for c in cs]
                fine = [refine(u, tc_, k, int(j[k]), grid[:, k]) for k in range(3)]
                res[phi] = {"axis": [{"u": fine[k][0], "n": fine[k][1], "binding_row": fine[k][2], "u_grid": float(grid[j[k], k]), "n_grid": float(RATIOS[j[k]])} for k in range(3)],
                            "K": k_floor(float(phi))}
                res[phi]["pair"] = max(res[phi]["axis"][0]["u"], res[phi]["axis"][1]["u"])
            ok = [p for p in res if res[p]["K"]["sigma_floor"] >= K_FLOOR]
            best = min(ok, key=lambda p: res[p]["pair"])
            phis = [best + d for d in np.arange(-4.0, 4.5, 1.0)]
        ok = [p for p in res if res[p]["K"]["sigma_floor"] >= K_FLOOR]
        best = min(ok, key=lambda p: res[p]["pair"])
        out["sets"][f"{name}|{trep}"] = {"unit": u.id, "t_rep_rule": u.trep_rule, "best_phi_deg": float(best), "best": res[best], "model_axes_phi_0": res[0.0],
                                         "by_phi": {f"{p:g}": res[p] for p in sorted(res)}}
        b = res[best]
        print(f"  {name}|{trep}: phi {best:g} (K {b['K']['sigma_floor']:.2f})  axis1 {b['axis'][0]['u']:.3f} (n {b['axis'][0]['n']:g})  axis2 {b['axis'][1]['u']:.3f} (n {b['axis'][1]['n']:g})  axis3 {b['axis'][2]['u']:.3f}"
              f"   at phi 0: {res[0.0]['axis'][0]['u']:.3f} / {res[0.0]['axis'][1]['u']:.3f} / {res[0.0]['axis'][2]['u']:.3f}", flush=True)
        dump("turned_scan.json", out)
    return out


def holdout_doc() -> dict:
    """Leave one subject out: phi and the two ratios are chosen on the other subjects' strides (the envelope row only: it is the row that binds), then the held-out subject's strides
    are judged with them. Says whether the turn is fitted to particular strides."""
    cs = [c for c in scorer_cases() if not c.info.get("static")]
    u = unit("ake90-8", "t_cont")
    phis = np.array([p for p in np.arange(-45.0, 26.0, 2.5) if k_floor(float(p))["sigma_floor"] >= K_FLOOR])
    E = {}                                                         # phi -> case -> (ratio, trial, axis)
    for phi in phis:
        E[phi] = at_phi(u, float(phi), cs, per_trial=True)[3]
    subjects = sorted(set(cs[0].info["subject"]))
    folds = {}
    for s in subjects + [None]:
        best = None
        for phi in phis:
            m = np.zeros((len(RATIOS), 3))
            for c in cs:
                keep = np.array([x != s for x in c.info["subject"]])
                m = np.maximum(m, E[phi][c.name][:, keep, :].max(axis=1))
            j = m.argmin(axis=0)
            pair = max(m[j[0], 0], m[j[1], 1])
            if best is None or pair < best[0]:
                best = (float(pair), float(phi), int(j[0]), int(j[1]))
        rec = {"chosen_phi_deg": best[1], "n1": float(RATIOS[best[2]]), "n2": float(RATIOS[best[3]]), "u_pair_on_the_fitting_subjects": best[0]}
        if s is not None:
            held = 0.0
            for c in cs:
                only = np.array([x == s for x in c.info["subject"]])
                e = E[best[1]][c.name]
                held = max(held, float(e[best[2], only, 0].max()), float(e[best[3], only, 1].max()))
            rec["u_pair_on_the_held_out_subject"] = held
        folds["all" if s is None else s] = rec
        print(f"  {s}: {rec}", flush=True)
    held = [v["u_pair_on_the_held_out_subject"] for k, v in folds.items() if k != "all"]
    over = [v["u_pair_on_the_held_out_subject"] / v["u_pair_on_the_fitting_subjects"] for k, v in folds.items() if k != "all"]
    chosen = [v["chosen_phi_deg"] for k, v in folds.items() if k != "all"]
    return {"note": "envelope row only (the binding row); AKE90-8 at T_rep = T_cont on both main axes; ratios on the 61-point grid (no refinement: the grid's 5 % step is the "
                    "speed margin here)", "phi_grid_deg": [float(phis[0]), float(phis[-1]), len(phis)],
            "folds": folds, "held_out_u_max": max(held), "held_out_u_median": float(np.median(held)), "held_out_folds_over_1": int(sum(h > 1.0 for h in held)),
            "held_out_over_fit": {"median": float(np.median(over)), "max": float(min(max(over), rows.BIG)), "folds_where_held_out_is_worse": int(sum(o > 1.0 for o in over))},
            "chosen_phi_deg": {"min": min(chosen), "max": max(chosen), "folds_at_the_all_subjects_choice": int(sum(c == folds["all"]["chosen_phi_deg"] for c in chosen)), "folds": len(chosen)}}


def _coupled_k(phi: float, Jc) -> float:
    """Verdict K's sigma floor for actuators coupled to the turned chain by a constant Jc: actuator rows Jc M(q), each scaled to unit length, over the model's hip range."""
    k_floor(phi)
    _, M = chain.solve(k_floor.q, phi)
    JM = np.asarray(Jc, float) @ M
    return float(np.linalg.svd(JM / np.linalg.norm(JM, axis=2, keepdims=True), compute_uv=False)[:, -1].min())


def coupled_doc(name="ake90-8", trep="t_cont", phis=None, seeds=(1, 2), maxiter=40, popsize=10) -> dict:
    """Both main units fixed in the pelvis. Per turn phi, the least pair utilization over two couplings of the turned chain's first two axes (exact map), two equal units:
        routed   unit 1 drives axis 1 alone; unit 2's cable passes axis 1 on an idler and drives axis 2: rows [n1, 0], [n2 c, n2], with |c| >= 0.25 (the idler's radius over
                 axis 2's pulley radius cannot be zero) [design: 0.25, a 10 mm idler under a 40 mm pulley]
        any      any invertible 2 x 2 (a cable differential with unequal radii realises it): the bound
        routed_from_below   both units on the link below the joint: rows [n1, n1 c], [0, n2], |c| >= 0.25
    The rotation unit is apart (axis 3)."""
    from scipy.optimize import differential_evolution
    from hiparch import search
    cs = scorer_cases()
    u = unit(name, trep)
    yaw = unit("ak80-64")
    phis = [-30.0, -25.0, -20.0, -10.0, 0.0] if phis is None else phis
    fams = {
        "routed": (lambda p: np.array([[p[0], 0.0, 0.0], [p[1] * p[2], p[1], 0.0], [0.0, 0.0, 1.0]]), [(0.5, 10.0), (0.5, 10.0), (-2.0, 2.0)], lambda p: abs(p[2]) >= 0.25),
        "any": (lambda p: np.array([[p[0], p[1], 0.0], [p[2], p[3], 0.0], [0.0, 0.0, 1.0]]), [(-10.0, 10.0)] * 4, lambda p: True),
        # both main units on the link below the joint: unit 2 drives axis 2 alone, unit 1's cable passes axis 2 on an idler to reach axis 1
        "routed_from_below": (lambda p: np.array([[p[0], p[0] * p[2], 0.0], [0.0, p[1], 0.0], [0.0, 0.0, 1.0]]), [(0.5, 10.0), (0.5, 10.0), (-2.0, 2.0)], lambda p: abs(p[2]) >= 0.25),
    }
    out = {"note": "u = max over the two main ports of the largest closing-row utilization, the ticket's cases, exact map of hiparch/chain.py; sigma_floor is verdict K's over the hip range",
           "unit": u.id, "t_rep_rule": u.trep_rule, "search": {"seeds": list(seeds), "maxiter": maxiter, "popsize": popsize}, "by_phi": {}}
    out["by_phi"] = resume(f"turned_coupled_{name}_{trep}.json", "by_phi", {"search": out["search"]})
    for phi in phis:
        rec = out["by_phi"].get(f"{phi:g}", {"chain_K": k_floor(float(phi))["sigma_floor"]})
        if all(fam in rec for fam in fams):
            continue
        tc = [chain.to_chain(c, float(phi)) for c in cs]
        for fam, (J, bounds, ok) in fams.items():
            if fam in rec:
                continue

            def f(p, J=J, ok=ok):
                if not ok(p):
                    return 1e6
                Jc = J(p)
                if abs(np.linalg.det(Jc)) < 1e-6:
                    return 1e9
                return search.objective(rows.Layout("c", Jc, [u, u, yaw], [layouts.CABLE_ETA] * 3, ["m1", "m2", "ier"]), tc, (0, 1))
            best = None
            for seed in seeds:
                r = differential_evolution(f, bounds, seed=seed, maxiter=maxiter, popsize=popsize, tol=1e-6, polish=False, updating="immediate")
                if best is None or r.fun < best.fun:
                    best = r
            Jc = J(best.x)
            ev = rows.evaluate(rows.Layout("c", Jc, [u, u, yaw], [layouts.CABLE_ETA] * 3, ["m1", "m2", "ier"]), tc)
            uL = max(min(r[row], rows.BIG) for port in ("m1", "m2") for r in ev["ports"][port]["cases"].values() for row in rows.CLOSING)
            rec[fam] = {"u": float(uL), "params": [float(x) for x in best.x], "Jc": Jc[:2, :2].tolist(), "sigma_floor": _coupled_k(float(phi), Jc)}
        out["by_phi"][f"{phi:g}"] = rec
        print(f"  phi {phi:g} (chain K {rec['chain_K']:.2f}): " + "   ".join(f"{fam} {rec[fam]['u']:.3f} (K {rec[fam]['sigma_floor']:.2f}, p {np.round(rec[fam]['params'], 2).tolist()})" for fam in fams), flush=True)
        dump(f"turned_coupled_{name}_{trep}.json", out)
    return out


def needed_doc(basis="a_filtered") -> dict:
    """The bench question. Per unit and layout, the least repeated-peak rating T_rep (as a multiple of the unit's continuous rating, the same on both main axes) at which the two
    main ports close every row, the ratios chosen again at each trial value (bisection between T_cont and T_pk). Layouts: the model's own axes (phi = 0, approach A2) and the turned
    chain at the T_cont scan's best turn; one unit an axis; two units on axis 1 with one on axis 2 (approach A3) on the model's axes and at the turn that suits three units best
    (a 5 degree scan, kept in turn_scan_2_plus_1); and the scan's best turn with the second axis, or both, doubled."""
    import json
    from hiparch import catalog, curves
    from study_load import UNITS
    scan = json.loads((HERE / "results" / result_name("turned_scan.json")).read_text(encoding="utf-8"))["sets"]
    cs = scorer_cases(basis)
    tag = "" if basis == "a_filtered" else "_" + basis
    out = {"demand_basis": basis, "note": "multiple = T_rep / T_cont; u_at_t_cont is the pair's utilization under the frozen default; closes_at None: not even at T_rep = T_pk; "
                                          "ratios continuous (the grid, then a bounded search); with_speed_margin: the same with every ratio held at or below the one that puts the fastest sample at "
                                          f"{SPEED_MARGIN} of the unit's zero-torque speed", "units": {}}
    out["units"] = resume(f"trep_needed{tag}.json", "units", {"note": out["note"]})
    for name in ("ake90-8", "ak10-9", "akh70-16"):
        if catalog.BOUNDARY == "chart" and UNITS[name] not in curves.CALIB:
            continue
        base = unit(name, "t_cont")
        hi = base.t_pk / base.t_cont
        phi_t = float(scan[f"{name}|t_cont"]["best_phi_deg"])
        rec = out["units"].get(name, {"t_cont_nm": base.t_cont, "t_pk_nm": base.t_pk, "layouts": {}})
        out["units"][name] = rec
        if "turn_scan_2_plus_1" not in rec:
            # three main units: which turn suits two units on axis 1 and one on axis 2 (frozen rule, turns with K >= 0.5 only)
            sc = {}
            for phi in np.arange(-15.0, 21.0, 5.0):
                if k_floor(float(phi))["sigma_floor"] < K_FLOOR:
                    continue
                tc = [chain.to_chain(c, float(phi)) for c in cs]
                sc[f"{phi:g}"] = max(best_ratio(catalog.gang(base, g) if g > 1 else base, tc, k)[0] for k, g in enumerate((2, 1)))
            rec["turn_scan_2_plus_1"] = sc
            dump(f"trep_needed{tag}.json", out)
        phi_21 = float(min(rec["turn_scan_2_plus_1"], key=rec["turn_scan_2_plus_1"].get))
        todo = [("model axes, 1 + 1", 0.0, (1, 1)), (f"turned {phi_t:g} deg, 1 + 1", phi_t, (1, 1)), ("model axes, 2 + 1", 0.0, (2, 1)),
                (f"turned {phi_21:g} deg (the best turn for it), 2 + 1", phi_21, (2, 1)), (f"turned {phi_t:g} deg, 1 + 2", phi_t, (1, 2)),
                (f"turned {phi_t:g} deg, 2 + 2", phi_t, (2, 2))]
        if True:
            # phi_t is the bare optimum's best turn on the a_filtered basis (the scan's). The two-unit hip also gets a 5 degree scan here on this run's basis, bare and with the
            # speed margin, so that the two bases can be compared turn by turn (summary.py, "robust turn").
            if "turn_scan_1_plus_1" not in rec:
                sc = {}
                for phi in np.arange(-40.0, 21.0, 5.0):
                    if k_floor(float(phi))["sigma_floor"] < K_FLOOR:
                        continue
                    tc = [chain.to_chain(c, float(phi)) for c in cs]
                    sc[f"{phi:g}"] = {"bare": max(best_ratio(base, tc, k)[0] for k in (0, 1)), "with_speed_margin": max(best_ratio(base, tc, k, SPEED_MARGIN)[0] for k in (0, 1))}
                    print(f"  {name:9s} 1 + 1 at {phi:g} deg: {sc[f'{phi:g}']}", flush=True)
                rec["turn_scan_1_plus_1"] = sc
                dump(f"trep_needed{tag}.json", out)
            phi_b = float(min(rec["turn_scan_1_plus_1"], key=lambda q: rec["turn_scan_1_plus_1"][q]["with_speed_margin"]))
            if phi_b != phi_t:
                todo.append((f"turned {phi_b:g} deg (the best turn on this basis, with the speed margin), 1 + 1", phi_b, (1, 1)))
        for label, phi, gangs in todo:
            if label in rec["layouts"]:
                continue
            tc = [chain.to_chain(c, phi) for c in cs]

            def pair(mult, margin=None, tc=tc, gangs=gangs):
                best = []
                for k, g in enumerate(gangs):
                    u = base.with_trep(mult * base.t_cont, f"what-if: T_rep = {mult:.3f} T_cont")
                    u = catalog.gang(u, g) if g > 1 else u
                    b = best_ratio(u, tc, k, margin)
                    best.append((b[0], b[1]))
                return max(b[0] for b in best), [b[1] for b in best]

            def closing(margin):
                u1, n_1 = pair(1.0, margin)
                uh, n_h = pair(hi, margin)
                r = {"u_at_t_cont": u1, "n_at_t_cont": n_1, "u_at_t_pk": uh, "n_at_t_pk": n_h}
                if u1 <= 1.0:
                    r["closes_at"] = 1.0
                elif uh > 1.0:
                    r["closes_at"] = None
                else:
                    lo, h = 1.0, hi
                    for _ in range(9):
                        mid = 0.5 * (lo + h)
                        lo, h = (lo, mid) if pair(mid, margin)[0] <= 1.0 else (mid, h)
                    r["closes_at"], r["t_rep_nm"], r["t_rep_over_t_pk"], r["n_at_closing"] = h, h * base.t_cont, h * base.t_cont / base.t_pk, pair(h, margin)[1]
                return r

            r = closing(None)
            r["with_speed_margin"] = closing(SPEED_MARGIN)
            u1, uh = r["u_at_t_cont"], r["u_at_t_pk"]
            rec["layouts"][label] = r
            print(f"  {name:9s} {label:46s} u at T_cont {u1:6.3f}   closes at T_rep = {r['closes_at']} x T_cont   u at T_pk {uh:6.3f}   | with the speed margin: {r['with_speed_margin']['u_at_t_cont']:6.3f}, closes at {r['with_speed_margin']['closes_at']}", flush=True)
            dump(f"trep_needed{tag}.json", out)
    return out


AX = ("axis1", "axis2", "axis3")


def _layout(units, n, eta=None):
    return rows.Layout("turned", np.diag(n), list(units), list(eta if eta is not None else [layouts.CABLE_ETA] * 3), list(AX))


def _worst(ev, ports=AX[:2]) -> tuple:
    best = (0.0, None)
    for port in ports:
        for cname, r in ev["ports"][port]["cases"].items():
            for k in rows.CLOSING:
                if r[k] > best[0]:
                    best = (min(r[k], rows.BIG), {"port": port, "case": cname, "row": k})
    return best


def final_doc(trep="t_cont") -> dict:
    """Every row of the turned two-unit hip at the scan's best turn and ratios (AKE90-8, T_rep = T_cont), the rotation unit's menu at that turn, and the sensitivities."""
    import json
    from dataclasses import replace
    from hiparch import catalog
    from study_load import UNITS, cases
    scan = json.loads((HERE / "results" / result_name("turned_scan.json")).read_text(encoding="utf-8"))["sets"][f"ake90-8|{trep}"]
    phi = float(scan["best_phi_deg"])
    n1, n2 = scan["best"]["axis"][0]["n"], scan["best"]["axis"][1]["n"]
    cs = scorer_cases()
    tc = [chain.to_chain(c, phi) for c in cs]
    A = unit("ake90-8", trep)
    out = {"design": {"phi_deg": phi, "n": [n1, n2], "main_unit": A.id, "K": k_floor(phi)}, "cases": [c.name for c in cs]}
    # the rotation unit at this turn: every housed geared catalog unit with a complete rating, at its best ratio
    menu = {}
    for path in sorted(catalog.CATALOG.glob("*.md")):
        if path.name.startswith("_"):
            continue
        d = catalog.front_matter(path)
        if not (d["integration"]["gearbox"] and d["integration"]["housed"]):
            continue
        y = None
        for r in d["ratings"]:
            try:
                c = catalog.load(path.stem, r["voltage_v"])
            except (ValueError, TypeError):
                continue
            y = c if y is None or c.voltage > y.voltage else y
        if y is None:
            continue
        best = None
        for n3 in [1.0] + list(RATIOS):
            ev = rows.evaluate(_layout([A, A, y], (n1, n2, n3), eta=[layouts.CABLE_ETA, layouts.CABLE_ETA, 1.0 if n3 == 1.0 else layouts.CABLE_ETA]), tc)
            uu, bind = _worst(ev, ("axis3",))
            if n3 == 1.0:
                direct = uu
            if best is None or uu < best[0]:
                best = (uu, float(n3), bind["row"])
        menu[path.stem] = {"u_direct": direct, "u_best": best[0], "n_best": best[1], "binding_row": best[2], "mass_kg": y.mass, "diameter_mm": y.diameter, "length_mm": y.length, "driver": y.driver}
    out["rotation_menu"] = menu
    passing = {k: v for k, v in menu.items() if v["u_best"] <= 1.0}
    pick = min(passing, key=lambda k: passing[k]["mass_kg"])
    out["rotation_pick"] = {"unit": pick, **menu[pick], "rule": "the lightest unit that closes at its best ratio"}
    Y = catalog.load(pick, 48)
    n3 = menu[pick]["n_best"]
    n = (n1, n2, n3)

    def run(units=(A, A, Y), n=n, eta=None, cases_=tc):
        ev = rows.evaluate(_layout(units, n, eta), cases_)
        return ev, _worst(ev, AX[:2]), _worst(ev, AX)

    ev, pair, all3 = run()
    out["rows"] = {port: {"unit": ev["ports"][port]["unit"], "n": n[k], "cases": ev["ports"][port]["cases"]} for k, port in enumerate(AX)}
    out["u_L_pair"], out["binding_pair"], out["u_L"], out["binding"] = pair[0], pair[1], all3[0], all3[1]
    out["strides_outside"] = {c: {port: ev["ports"][port]["cases"][c]["envelope_trials_outside_fraction"] for port in AX[:2]} for c in ("walk_1.4", "walk_1.6")}
    # The bare optimum puts the fastest sample on the boundary, where the allowed torque is near zero: any added torque there sends the utilization up without bound.
    # A design point therefore keeps a speed margin [design: SPEED_MARGIN]; the sensitivities with the ratios held are taken there.
    nm = tuple(min(n[k], speed_cap(A, tc, k, SPEED_MARGIN)) for k in range(2)) + (n3,)
    evm, pairm, _ = run(n=nm)
    out["margin_design"] = {"speed_margin": SPEED_MARGIN, "n": list(nm), "u_L_pair": pairm[0], "binding_pair": pairm[1],
                            "rows": {port: {"n": nm[k], "cases": evm["ports"][port]["cases"]} for k, port in enumerate(AX[:2])},
                            "strides_outside": {c: {port: evm["ports"][port]["cases"][c]["envelope_trials_outside_fraction"] for port in AX[:2]} for c in ("walk_1.4", "walk_1.6")}}
    slow = [chain.to_chain(c, phi) for c in cases("a_filtered", ("0.5",))]
    for c in slow:
        c.sizing = True
    variants = {}
    for e in (0.90, 1.00):
        variants[f"cable efficiency {e:.2f} (0.95 used)"] = (A, tc, e)
    for fr in (0.8, 2.2):
        variants[f"AKE90-8 friction {fr} N m at its output (the entry cites none: 0 used)"] = (replace(A, friction=fr), tc, None)
    variants["AKE90-8 inertia doubled (gear inertia is not published)"] = (replace(A, inertia=2 * A.inertia), tc, None)
    variants["flexion torque from the dataset's own moment (dataset_direct_fe)"] = (A, [chain.to_chain(c, phi) for c in scorer_cases("dataset_direct_fe")], None)
    variants["walking at 0.5 m/s only (the acceptance speed)"] = (A, slow, None)
    for sp in ("walk_1.4", "walk_1.6"):
        variants[f"{sp} only"] = (A, [c for c in tc if c.name == sp], None)
    for dphi in (-5.0, -3.0, 3.0, 5.0):
        variants[f"turn {phi + dphi:g} deg"] = (A, [chain.to_chain(c, phi + dphi) for c in cs], None)
    held, again, again_m = {}, {}, {}
    for label, (Av, cases_v, e) in variants.items():
        held[label] = run(units=(Av, Av, Y), n=nm, eta=None if e is None else [e] * 3, cases_=cases_v)[1][0]
        both = [[best_ratio(Av, cases_v, k, m) if e is None else min(((axis_u(Av, cases_v, k, float(x), e)[0], float(x)) for x in RATIOS if m is None or x <= speed_cap(Av, cases_v, k, m)))
                 for k in range(2)] for m in (None, SPEED_MARGIN)]
        again[label] = {"u": max(b[0] for b in both[0]), "n": [b[1] for b in both[0]]}
        again_m[label] = {"u": max(b[0] for b in both[1]), "n": [b[1] for b in both[1]]}
    held["what-if, not adr-0009: the envelope row read at the 95th percentile of the strides' worst samples"] = max(
        evm["ports"][port]["cases"][c]["u_envelope_p95_of_trial_max"] for port in AX[:2] for c in ("walk_1.4", "walk_1.6"))
    out["sensitivity_u_L_pair"] = {"note": "the pair's utilization under each change. held: the margin design's ratios kept. again: the two ratios chosen again for the changed case, bare "
                                           "optimum (grid only for the efficiency rows). again_with_margin: chosen again under the speed margin.",
                                   "held": held, "again": again, "again_with_margin": again_m}
    # reported numbers
    walk = [c for c in tc if not c.info.get("static")]
    tq = np.concatenate([np.abs(c.tau).reshape(-1, 3) for c in walk])
    pk = np.concatenate([np.abs(c.tau).max(axis=1) for c in walk])
    rep = {"mass_kg": {"main_units": 2 * A.mass, "rotation_unit": Y.mass, "total": 2 * A.mass + Y.mass},
           "mechanism_axis_torque_nm": {"largest": tq.max(axis=0).tolist(), "p95_of_stride_peaks": np.percentile(pk, 95, axis=0).tolist()},
           "cable_tension_n_at_the_largest_torque": {f"joint pulley radius {r} mm": (tq.max(axis=0)[:2] / (r / 1000.0)).tolist() for r in (35, 45, 55)},
           "inertia_at_the_mechanism_axis_kg_m2": [A.inertia * n1 ** 2, A.inertia * n2 ** 2, Y.inertia * n3 ** 2],
           "zero_torque_speed_at_the_mechanism_axis_rad_s": [A.w_free / n1, A.w_free / n2, Y.w_free / n3],
           "actuator_travel_turns": [float(np.radians(r[1] - r[0]) * n[k] / (2 * np.pi)) for k, r in enumerate(out["design"]["K"]["range_deg"])],
           "dissipation_w": {c: {port: ev["ports"][port]["cases"][c]["dissipation_w"] for port in AX} for c in ("walk_1.4", "walk_1.6")}}
    out["reported"] = rep
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("scan", "holdout", "coupled", "final", "needed"))
    ap.add_argument("--boundary", choices=("two_point", "chart"), default="two_point")
    ap.add_argument("--basis", choices=("a_filtered", "dataset_direct_fe"), default="a_filtered", help="needed: the flexion demand's basis (the ticket's is a_filtered)")
    ap.add_argument("--trep", choices=("t_cont", "t_pk"), default="t_cont", help="final: which rule's best turn and ratios")
    ns = ap.parse_args(argv)
    from hiparch import catalog
    catalog.BOUNDARY = ns.boundary
    if ns.what == "scan":
        print(dump("turned_scan.json", scan_doc()))
    elif ns.what == "coupled":
        coupled_doc()
    elif ns.what == "needed":
        needed_doc(ns.basis)
    elif ns.what == "final":
        doc = final_doc(ns.trep)
        print(dump("turned_final.json" if ns.trep == "t_cont" else f"turned_final_{ns.trep}.json", doc))
        print(doc["design"], doc["rotation_pick"], doc["u_L_pair"], doc["u_L"], doc["binding"])
        print("margin design", doc["margin_design"]["n"], doc["margin_design"]["u_L_pair"], doc["margin_design"]["strides_outside"])
        sv = doc["sensitivity_u_L_pair"]
        for k, v in sv["held"].items():
            print(f"   held {v:8.3f}   again {sv['again'].get(k, {}).get('u', float('nan')):8.3f}   again with margin {sv['again_with_margin'].get(k, {}).get('u', float('nan')):8.3f}   {k}")
    else:
        print(dump("turned_holdout.json", holdout_doc()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
