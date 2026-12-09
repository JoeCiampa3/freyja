"""dg-001-hip-arch, verdict L: the named hip layouts, every adr-0009 row of each (study_load.py candidates -> results/candidates.json).

A candidate is a coupling of flexion-extension and ab-adduction (who drives what, through which ratio) with two equal units, plus a rotation unit on its own hinge. Free ratios are
found by the seeded search of hiparch/search.py for the least u_L. Each candidate is run twice: under adr-0009 D6's frozen default T_rep = T_cont, and under the what-if T_rep = T_pk
(the most any bench value of T_rep could be; a what-if never makes a candidate promising). For the what-if's layout the least T_rep that would close the rows is also found.

Rotation is block-diagonal in every candidate here, so its unit is chosen once (the rotation menu) and reported apart.
"""
from __future__ import annotations

import numpy as np

from hiparch import catalog, demand, layouts, rows, search
from study_load import SIZING, UNITS, cases, dump, resume, unit

SEEDS = (1, 2)
MAXITER, POPSIZE = 40, 10
N = (0.3, 8.0)                    # bounds of an external ratio (actuator turns per hinge turn)
# The ticket's static rows (sim/runs/DIGEST.md at the base commit): the largest |torque| of the hip hinges in stand_static and in rom_sweep, each a one-sample continuous case
STATIC = {"stand_static": (1.31, 0.60, 0.00), "rom_sweep": (35.64, 23.42, 0.01)}

# id: (description, units (m1, m2), builder(units, p), bounds)
PAIRS = {
    "serial-direct": ("one unit on each hinge axis, no external ratio (the usual humanoid hip; hip-packing family B)",
                      lambda u, p: layouts.serial(u, n=(1.0, 1.0, 1.0)), []),
    "serial-cable": ("one unit per hinge through its own cable stage, ratios free",
                     lambda u, p: layouts.serial(u, n=(p[0], p[1], 1.0), eta=[layouts.CABLE_ETA, layouts.CABLE_ETA, 1.0]), [N, N]),
    "diff-cable": ("two units share flexion and adduction through a cable differential, ratio and axis weighting free",
                   lambda u, p: layouts.diff(u, n_f=p[0], k=p[1], n_ier=1.0), [(0.15, 6.0), (0.2, 5.0)]),
    "rot45-direct": ("two units on orthogonal axes turned 45 degrees from the model's, no external ratio (Joe's earlier 45/45 concept, hip-packing family A)",
                     lambda u, p: layouts.rotated(u, psi_deg=45.0, n1=1.0, n2=1.0, n_ier=1.0, eta=[1.0, 1.0, 1.0]), []),
    "rot-cable": ("two units on orthogonal axes turned by a free angle, each through its own cable stage, ratios free",
                  lambda u, p: layouts.rotated(u, psi_deg=p[0], n1=p[1], n2=p[2], n_ier=1.0), [(0.0, 90.0), N, N]),
}
# (pair id, (unit, gang) of the first port, (unit, gang) of the second): for the serial pairs the first port is flexion, the second adduction
LIST = [
    ("serial-direct", ("akh70-48", 1), ("akh70-48", 1)), ("serial-direct", ("akh70-16", 1), ("akh70-16", 1)), ("serial-direct", ("ake90-8", 1), ("ake90-8", 1)),
    ("rot45-direct", ("akh70-48", 1), ("akh70-48", 1)), ("rot45-direct", ("ake90-8", 1), ("ake90-8", 1)),
    ("serial-cable", ("ake90-8", 1), ("ake90-8", 1)), ("serial-cable", ("ake90-8", 2), ("ake90-8", 1)), ("serial-cable", ("ake90-8", 1), ("ak10-9", 1)),
    ("diff-cable", ("ake90-8", 1), ("ake90-8", 1)), ("diff-cable", ("ake90-8", 2), ("ake90-8", 2)), ("rot-cable", ("ake90-8", 1), ("ake90-8", 1)),
    ("serial-cable", ("ak10-9", 3), ("ak10-9", 2)), ("serial-cable", ("ak10-9", 2), ("ak10-9", 1)), ("diff-cable", ("ak10-9", 1), ("ak10-9", 1)), ("diff-cable", ("ak10-9", 2), ("ak10-9", 2)),
    ("serial-cable", ("akh70-16", 1), ("akh70-16", 1)), ("serial-cable", ("akh70-16", 2), ("akh70-16", 1)), ("serial-cable", ("akh70-16", 2), ("akh70-16", 2)),
    ("diff-cable", ("akh70-16", 1), ("akh70-16", 1)), ("diff-cable", ("akh70-16", 2), ("akh70-16", 2)),
    ("serial-cable", ("akh70-48", 1), ("akh70-48", 1)), ("diff-cable", ("akh70-48", 1), ("akh70-48", 1)),
    ("diff-cable", ("ak80-64", 1), ("ak80-64", 1)),
]
YAW = ("ak80-64", "akh70-16", "akh70-48", "ake90-8", "ak10-9")
YAW_REF = "ak80-64"              # the rotation unit carried in every pair's layout (its rows are reported in the rotation menu, not in the pair's u_L)


def _port_rows(ev, ports) -> dict:
    out = {}
    for port in ports:
        d = ev["ports"][port]
        worst = {}
        for cname, r in d["cases"].items():
            for k in rows.CLOSING + ("u_speed", "peak_p95_nm", "peak_max_nm", "rms_nm", "speed_max_rad_s", "dissipation_w", "envelope_outside_fraction"):
                worst[k] = max(worst.get(k, 0.0), min(r[k], rows.BIG))
        out[port] = {"unit": d["unit"], "t_rep_rule": d["t_rep_rule"], **worst}
    return out


def _u(ev, ports) -> tuple:
    best = (0.0, None)
    for port in ports:
        for cname, r in ev["ports"][port]["cases"].items():
            for k in rows.CLOSING:
                if r[k] > best[0]:
                    best = (min(r[k], rows.BIG), {"port": port, "case": cname, "row": k})
    return best


def scorer_cases(basis="a_filtered") -> list:
    """The ticket's L cases: the two walking cases at the sizing speeds and the static rows as one-sample continuous cases."""
    return list(cases(basis)) + [_sized(demand.static_case(k, v)) for k, v in STATIC.items()]


def key_of(pid, a, b) -> str:
    return f"{pid}/{a[0]}x{a[1]}+{b[0]}x{b[1]}"


def _pair(pid, a, b, trep) -> tuple:
    desc, build, bounds = PAIRS[pid]
    u1, u2 = unit(a[0], trep, a[1]), unit(b[0], trep, b[1])
    units = [u1, u2, unit(YAW_REF)]
    cs = scorer_cases()
    best = None
    for seed in (SEEDS if bounds else (1,)):
        # the search ranks by the pair's two ports only: the rotation unit is chosen apart (rotation_menu)
        r = search.best_of(build, bounds, units, cs, seed=seed, maxiter=MAXITER, popsize=POPSIZE, name=key_of(pid, a, b), ports=(0, 1))
        ports2 = r["layout"].ports[:2]
        uL, bind = _u(r["rows"], ports2)
        if best is None or uL < best["u_L"]:
            best = {"u_L": uL, "binding": bind, "params": r["params"], "J": r["J"], "sigma_floor": r["sigma_floor"], "evaluations": r["evaluations"], "layout": r["layout"], "rows": r["rows"]}
    lay = best.pop("layout")
    ev = best.pop("rows")
    ports2 = lay.ports[:2]
    travel = np.abs(lay.J[:2]) @ np.radians([164.8, 66.1, 88.6])
    out = {"description": desc, "units": [UNITS[a[0]], UNITS[b[0]]], "units_per_port": [a[1], b[1]], "t_rep_rule": u1.trep_rule, **best, "ports": _port_rows(ev, ports2),
           "main_unit_count": a[1] + b[1], "mass_kg_main_units": u1.mass + u2.mass, "speed_infeasible": bool(best["u_L"] >= rows.BIG),
           "actuator_travel_turns_over_the_range": [float(t / (2 * np.pi)) for t in travel]}
    # the same layout under other demand: the dataset's own flexion moment, and the acceptance speed
    alt = rows.evaluate(lay, scorer_cases("dataset_direct_fe"))
    out["u_L_dataset_direct_fe"] = _u(alt, ports2)[0]
    slow = rows.evaluate(lay, [_sized(c) for c in cases("a_filtered", ("0.5",))])
    out["u_L_at_0.5_m_s"] = _u(slow, ports2)[0]
    return out, lay


def _sized(c):
    c.sizing = True
    return c


def _trep_needed(lay, a, b) -> dict:
    """The least T_rep (as a multiple of each unit's own T_cont, the same multiple for both ports) at which the pair's rows close in this layout, by bisection up to the smaller T_pk / T_cont."""
    b1, b2 = unit(a[0], "t_cont", a[1]), unit(b[0], "t_cont", b[1])
    cs = scorer_cases()

    def uL(mult):
        us = [x.with_trep(mult * x.t_cont, f"what-if: T_rep = {mult:.3f} T_cont") for x in (b1, b2)]
        ev = rows.evaluate(rows.Layout(lay.name, lay.J, [us[0], us[1], lay.units[2]], lay.eta, lay.ports), cs)
        return _u(ev, lay.ports[:2])[0]

    hi = min(b1.t_pk / b1.t_cont, b2.t_pk / b2.t_cont)
    if uL(hi) > 1.0:
        return {"closes": False, "u_L_at_the_largest_multiple": uL(hi), "largest_multiple": hi}
    if uL(1.0) <= 1.0:
        return {"closes": True, "t_rep_over_t_cont": 1.0}
    lo = 1.0
    for _ in range(40):
        mid = 0.5 * (lo + hi)
        lo, hi = (lo, mid) if uL(mid) <= 1.0 else (mid, hi)
    return {"closes": True, "t_rep_over_t_cont": hi, "t_rep_nm_per_unit": [hi * b1.t_cont / a[1], hi * b2.t_cont / b[1]], "t_rep_over_t_pk": [hi * b1.t_cont / b1.t_pk, hi * b2.t_cont / b2.t_pk]}


def _yaw_menu() -> dict:
    """Rotation on its own hinge: each unit direct, and through the best cable ratio of a grid."""
    cs = scorer_cases()
    grid = np.round(np.geomspace(0.3, 8.0, 77), 4)
    out = {}
    for name in YAW:
        for trep in ("t_cont", "t_pk"):
            u = unit(name, trep)
            rec = {}
            for label, ns in (("direct", [1.0]), ("cable", grid)):
                best = None
                for n in ns:
                    ev = rows.evaluate(layouts.serial([u, u, u], n=(1.0, 1.0, n)), cs)
                    uL, bind = _u(ev, ["ier"])
                    if best is None or uL < best["u_L"]:
                        best = {"u_L": uL, "n": float(n), "binding_row": bind["row"], **{k: v for k, v in _port_rows(ev, ["ier"])["ier"].items() if k.startswith("u_") or k in ("peak_p95_nm", "rms_nm", "speed_max_rad_s")}}
                rec[label] = best
            out[f"{name}|{trep}"] = {"unit": UNITS[name], "mass_kg": u.mass, **rec}
    return out


def build() -> dict:
    doc = {"note": "u_L of a pair is the largest closing-row utilization of its two ports over the sizing cases (walk 1.4 and 1.6 m/s, both limbs, method A_filtered); the rotation unit is in "
                   "rotation_menu. t_pk entries are what-ifs.",
           "sizing_cases": [c.name for c in scorer_cases()], "search": {"seeds": list(SEEDS), "maxiter": MAXITER, "popsize": POPSIZE, "ratio_bounds": list(N)}, "cable_efficiency": layouts.CABLE_ETA,
           "pairs": resume("candidates.json", "pairs"), "rotation_menu": _yaw_menu()}
    from hiparch import curves
    charted = {k for k, v in UNITS.items() if v in curves.CALIB}
    for pid, a, b in LIST:
        if catalog.BOUNDARY == "chart" and not ({a[0], b[0]} <= charted):
            continue                                                   # under the chart boundary only the pairs whose units have a chart are rerun
        key = key_of(pid, a, b)
        if key in doc["pairs"]:
            continue
        frozen, _ = _pair(pid, a, b, "t_cont")
        whatif, lay = _pair(pid, a, b, "t_pk")
        whatif["t_rep_needed"] = _trep_needed(lay, a, b)
        doc["pairs"][key] = {"frozen": frozen, "what_if_t_pk": whatif}
        dump("candidates.json", doc)
        print(f"  {key:40s} frozen u_L {frozen['u_L']:10.3f} ({frozen['binding']['row']}, {frozen['binding']['case']})   T_pk u_L {whatif['u_L']:10.3f}   T_rep needed {whatif['t_rep_needed']}", flush=True)
    return doc
