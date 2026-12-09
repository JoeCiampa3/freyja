"""Seeded searches over a layout family's parameters for the least u_L (rows.CLOSING over the sizing cases).

The objective is rows.u_L with one change that only orders infeasible points: a port that runs faster than its no-load speed has an infinite
envelope utilization, which gives an optimiser nothing to descend, so such a point is ranked by 1e3 times its worst speed ratio instead. A
point with every port inside its speed range is ranked by its true u_L. Reported values are always rows.evaluate's, never the ranking number.
"""
from __future__ import annotations

import numpy as np
from scipy.optimize import differential_evolution

from . import layouts, rows


def objective(layout: rows.Layout, cases: list, ports=None) -> float:
    """`ports`: the indices of the actuator ports that count (default all)."""
    worst, speed = 0.0, 0.0
    for case in cases:
        if not case.sizing:
            continue
        tau, w = rows.port_trials(case, layout)
        for k, unit in enumerate(layout.units):
            if ports is not None and k not in ports:
                continue
            s = float(np.abs(w[:, :, k]).max() / unit.w_noload)
            speed = max(speed, s)
            if s <= 1.0:
                r = rows.unit_rows(unit, tau[:, :, k], w[:, :, k], case.dt)
                worst = max(worst, max(min(r[row], 999.0) for row in rows.CLOSING))
    return 1e3 * speed if speed > 1.0 else worst


FAMILIES = {
    # name: (builder from a parameter vector, bounds)
    "serial": (lambda u, p: layouts.serial(u, n=tuple(p)), [(0.3, 8.0)] * 3),
    "diff": (lambda u, p: layouts.diff(u, n_f=p[0], k=p[1], n_ier=p[2]), [(0.15, 6.0), (0.2, 5.0), (0.3, 8.0)]),
    "rotated": (lambda u, p: layouts.rotated(u, psi_deg=p[0], n1=p[1], n2=p[2], n_ier=p[3]), [(0.0, 90.0), (0.3, 8.0), (0.3, 8.0), (0.3, 8.0)]),
    "rotated45": (lambda u, p: layouts.rotated(u, psi_deg=45.0, n1=p[0], n2=p[1], n_ier=p[2]), [(0.3, 8.0)] * 3),
    "planar": (lambda u, p: layouts.planar(u, p[0], p[1], p[2], p[3], n_ier=p[4]), [(-6.0, 6.0)] * 4 + [(0.3, 8.0)]),
    "full": (lambda u, p: layouts.full(u, np.reshape(p, (3, 3))), [(-6.0, 6.0)] * 9),
}


def best_of(build, bounds, units: list, cases: list, seed: int = 1, maxiter: int = 150, popsize: int = 20, tol: float = 1e-6, name: str = "layout", ports=None) -> dict:
    """The least-u_L point of `build(units, p)` over `bounds` (no bounds: the layout is fixed and only evaluated). `ports`: the port indices the search ranks by (default all)."""
    def f(p):
        try:
            lay = build(units, p)
            if abs(np.linalg.det(lay.J)) < 1e-6:
                return 1e9
            return objective(lay, cases, ports)
        except np.linalg.LinAlgError:
            return 1e9

    if bounds:
        r = differential_evolution(f, bounds, seed=seed, maxiter=maxiter, popsize=popsize, tol=tol, polish=False, updating="immediate")
        x, fun, nfev = r.x, float(r.fun), int(r.nfev)
    else:
        x, fun, nfev = np.zeros(0), float(f(np.zeros(0))), 1
    lay = build(units, x)
    lay.name = name
    ev = rows.evaluate(lay, cases)
    return {"family": name, "params": [float(v) for v in x], "J": lay.J.tolist(), "objective": fun, "u_L": ev["u_L"], "binding": ev["binding"],
            "evaluations": nfev, "seed": seed, "sigma_floor": layouts.sigma_floor(lay.J), "layout": lay, "rows": ev}


def best(family: str, units: list, cases: list, seed: int = 1, maxiter: int = 150, popsize: int = 20, tol: float = 1e-6) -> dict:
    build, bounds = FAMILIES[family]
    out = best_of(build, bounds, units, cases, seed=seed, maxiter=maxiter, popsize=popsize, tol=tol, name=f"{family}*")
    out["family"] = family
    return out
