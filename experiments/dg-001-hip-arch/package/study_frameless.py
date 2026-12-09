"""dg-001-hip-arch: the frameless motor kits under adr-0046 (asked by review 3).

    python study_frameless.py run      results/frameless.json   every frameless kit of the catalog, one per main axis of the turned hip, through an external ratio
    python study_frameless.py table    prints the file's ranking

adr-0046 D1 (accepted) gives a gearless electromagnetic element T_rep = T_mom, where an integrated geared unit keeps T_rep = T_cont; D2 keeps the thermal row on T_cont. The catalog
sweep (study_load.py sweep) skipped the 26 kits as "not a housed geared unit". Here each kit with a complete rating is scored on the motor's own rows only: one kit per main mechanism
axis (hiparch/chain.py), ratio n continuous on a wide grid, at the model's axes and at turns of -10, -25 and -27 degrees, on both flexion bases, bare and with the speed margin of
study_turned.py. No kit has a chart in the catalog, so the boundary is the two-point line.

What this does NOT score: the ratio stage. A kit needs 10:1 to 100:1 here, which one cable stage cannot give, so the ratio is a gear stage plus (or instead of) the cable stage; the
gear stage is its own element with its own rows (adr-0009 D2(d); reducer-spec/v1: T_rep = the repeated peak where published, else the rated torque), and the catalog holds no
reducer of the hip's torque class (catalog/reducers: 2.4, 8 and 15 N m rated). `reducer_must_carry` gives the torque that stage's output would see. Efficiency: one stage at
hiparch/layouts.CABLE_ETA, and two stages at its square [design, this goal].
"""
from __future__ import annotations

import argparse
import json
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hiparch import catalog, chain, layouts, rows  # noqa: E402
from candidates import scorer_cases  # noqa: E402
from study_load import RESULTS, dump, resume  # noqa: E402
from study_turned import SPEED_MARGIN, axis_u, speed_cap  # noqa: E402

RATIOS = np.round(np.geomspace(2.0, 400.0, 93), 4)
TURNS = (0.0, -10.0, -25.0, -27.0)
BASES = ("a_filtered", "dataset_direct_fe")
ETAS = {"one_stage": layouts.CABLE_ETA, "two_stages": layouts.CABLE_ETA ** 2}
RULE = "adr-0046 D1: T_rep = T_mom (a gearless electromagnetic element)"
NAME = "frameless.json"


def kit(unit_id: str) -> catalog.Unit:
    """A frameless kit at the highest voltage its entry rates completely, with adr-0046 D1's repeated peak. Raises ValueError for anything with a gear stage or a housing
    (adr-0046 D4: the catalog entry decides the class) and for an entry with no complete rating."""
    d = catalog.front_matter(catalog.CATALOG / f"{unit_id}.md")
    if not d.get("frameless") or d["integration"]["gearbox"] or d["integration"]["housed"]:
        raise ValueError(f"{unit_id}: not a frameless kit (adr-0046 D1 does not apply)")
    best = None
    err = None
    for r in d["ratings"]:
        try:
            u = catalog._load(unit_id, r["voltage_v"])
        except (ValueError, TypeError) as e:
            err = e
            continue
        if best is None or u.voltage > best.voltage:
            best = u
    if best is None:
        raise ValueError(f"{unit_id}: no complete rating ({str(err)[:80]})")
    return best.with_trep(best.t_pk, RULE)


def best(u, tc, k: int, eta: float, margin: float | None = None) -> tuple:
    """(utilization, ratio, binding row) of axis k at its best ratio of RATIOS, made continuous by a bounded search between the grid's neighbours; with `margin`, among the ratios
    no larger than the one that puts the fastest sample at `margin` of the kit's no-load speed."""
    from scipy.optimize import minimize_scalar
    if margin is not None:
        cap = speed_cap(u, tc, k, margin)
        ns = [float(n) for n in RATIOS if n < cap] + [float(cap)]
    else:
        ns = [float(n) for n in RATIOS]
    col = [axis_u(u, tc, k, n, eta) for n in ns]
    j = int(np.argmin([c[0] for c in col]))
    out = (float(col[j][0]), ns[j], col[j][1])
    lo, hi = ns[max(j - 1, 0)], ns[min(j + 1, len(ns) - 1)]
    if hi > lo:
        m = minimize_scalar(lambda n: axis_u(u, tc, k, float(n), eta)[0], bounds=(lo, hi), method="bounded", options={"xatol": 1e-2})
        if m.fun < out[0]:
            out = (float(m.fun), float(m.x), axis_u(u, tc, k, float(m.x), eta)[1])
    return out


def _kit_task(task: tuple) -> tuple:
    unit_id, old = task
    try:
        u = kit(unit_id)
    except ValueError as e:
        return unit_id, {"skipped": str(e)}
    rec = {"voltage_v": u.voltage, "t_cont_nm": u.t_cont, "t_mom_nm": u.t_pk, "w_noload_rad_s": u.w_noload, "w_rated_rad_s": u.w_rated, "mass_kg": u.mass,
           "diameter_mm": u.diameter, "length_mm": u.length, "rotor_inertia_g_cm2": u.inertia * 1e7, "rows": {}}
    if old and len(old.get("rows", {})) == len(BASES) * len(TURNS) * len(ETAS) * 2:
        return unit_id, dict(rec, rows=old["rows"])               # a finished kit of an earlier run with the same settings: its rows are kept, its catalog fields read again
    for basis in BASES:
        cs = scorer_cases(basis)
        for phi in TURNS:
            tc = [chain.to_chain(c, phi) for c in cs]
            for tag, eta in ETAS.items():
                for mtag, margin in (("bare", None), ("with_speed_margin", SPEED_MARGIN)):
                    ax = [best(u, tc, k, eta, margin) for k in (0, 1)]
                    rec["rows"][f"{basis}|{phi:g}|{tag}|{mtag}"] = {"u_pair": max(a[0] for a in ax), "u": [a[0] for a in ax], "n": [a[1] for a in ax], "binding_row": [a[2] for a in ax]}
    return unit_id, rec


def reducer_must_carry() -> dict:
    """What a gear stage between a kit and the mechanism axis would see at its output if it drove the axis directly (no cable stage after it): the largest and the 95th percentile
    stride peak of each main axis's torque over the two walking cases, with adr-0009 D4's factors (1.5 on both), in N m. With a cable stage of ratio c after it, divide by c."""
    out = {}
    for basis in BASES:
        cs = scorer_cases(basis)
        for phi in TURNS:
            tc = [c for c in (chain.to_chain(c, phi) for c in cs) if not c.info.get("static")]
            row = []
            for k in (0, 1):
                peak = np.concatenate([np.abs(c.tau[:, :, k]).max(axis=1) for c in tc])
                row.append({"envelope_x1.5_nm": float(rows.FACTORS["envelope"] * peak.max()), "recurring_p95_x1.5_nm": float(rows.FACTORS["recurring_peak"] * np.percentile(peak, rows.PCTL))})
            out[f"{basis}|{phi:g}"] = row
    return out


def run_doc(jobs: int = 4) -> dict:
    ids = sorted(p.stem for p in catalog.CATALOG.glob("*.md") if not p.name.startswith("_") and catalog.front_matter(p).get("frameless"))
    out = {"note": "one frameless kit per main mechanism axis through an external ratio n; T_rep = T_mom (adr-0046 D1), thermal row on T_cont (D2); u_pair = the larger of the two "
                   "axes' largest closing row; key = basis|turn in degrees|one_stage (efficiency 0.95) or two_stages (0.9025)|bare or with_speed_margin. The ratio stage is not "
                   "scored and no catalog reducer is in the hip's torque class: a u_pair under 1 closes the motor's rows only.",
           "rule": RULE, "ratios": [float(RATIOS[0]), float(RATIOS[-1]), len(RATIOS)], "turns_deg": list(TURNS), "speed_margin": SPEED_MARGIN,
           "reducer_must_carry": reducer_must_carry(), "kits": {}, "skipped": {}}
    # the finished kits of an earlier run with the same settings, read once here (a worker must not read the file the parent is rewriting)
    old = resume(NAME, "kits", {"rule": RULE, "ratios": out["ratios"], "turns_deg": out["turns_deg"], "speed_margin": SPEED_MARGIN})
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for unit_id, rec in ex.map(_kit_task, [(i, old.get(i)) for i in ids]):
            if "skipped" in rec:
                out["skipped"][unit_id] = rec["skipped"]
            else:
                out["kits"][unit_id] = rec
            dump(NAME, out)
            print(f"  {unit_id}  {'skipped' if 'skipped' in rec else 'done'}", flush=True)
    return out


def table() -> None:
    doc = json.loads((RESULTS / NAME).read_text(encoding="utf-8"))
    for basis in BASES:
        for eta in ETAS:
            print(f"\n{basis}, {eta}, with the speed margin: the pair's largest row at each turn (ratios of axis 1 / axis 2 and binding rows at the kit's best turn)")
            print(f"{'kit':34s} {'kg':>5s} {'T_c':>5s} {'T_m':>5s} " + " ".join(f"{t:>7g}" for t in TURNS) + "   best turn: n1 / n2, rows")
            ranked = sorted(doc["kits"].items(), key=lambda kv: min(kv[1]["rows"][f"{basis}|{t:g}|{eta}|with_speed_margin"]["u_pair"] for t in TURNS))
            for uid, r in ranked:
                vals = [r["rows"][f"{basis}|{t:g}|{eta}|with_speed_margin"] for t in TURNS]
                b = min(vals, key=lambda v: v["u_pair"])
                print(f"{uid:34s} {r['mass_kg']:5.2f} {r['t_cont_nm']:5.2f} {r['t_mom_nm']:5.2f} " + " ".join(f"{v['u_pair']:7.3f}" for v in vals)
                      + f"   {b['n'][0]:.1f} / {b['n'][1]:.1f}, {b['binding_row'][0][2:]} / {b['binding_row'][1][2:]}, rotor inertia at the axes "
                      + f"{r['rotor_inertia_g_cm2'] * 1e-7 * b['n'][0] ** 2:.2f} / {r['rotor_inertia_g_cm2'] * 1e-7 * b['n'][1] ** 2:.2f} kg m2")
    print("\nskipped:", json.dumps(doc["skipped"], indent=1))
    print("\nreducer_must_carry (N m at the mechanism axis, axis 1 / axis 2):")
    for k, v in doc["reducer_must_carry"].items():
        print(f"  {k:28s} envelope {v[0]['envelope_x1.5_nm']:.0f} / {v[1]['envelope_x1.5_nm']:.0f}   recurring {v[0]['recurring_p95_x1.5_nm']:.0f} / {v[1]['recurring_p95_x1.5_nm']:.0f}")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("what", choices=("run", "table"))
    ap.add_argument("--jobs", type=int, default=4)
    a = ap.parse_args(argv)
    if a.what == "run":
        run_doc(a.jobs)
    table()
    return 0


if __name__ == "__main__":
    sys.exit(main())
