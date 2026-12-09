"""dg-001-hip-arch, verdict L: the walking demand against hip layouts, scored by adr-0009's rows on adr-0035's map.

    python study_load.py demand                   results/demand.json      what the trials hold: per-hinge statistics and their simultaneity
    python study_load.py sweep                    results/catalog_sweep.json  every housed geared catalog unit on each hinge alone, at its best external ratio
    python study_load.py direct                   results/catalog_direct.json every housed geared catalog unit on each hinge with no external ratio
    python study_load.py families [--jobs N]      results/families.json    the least u_L each layout family can reach, per unit and T_rep rule
    python study_load.py candidates               results/candidates.json  named candidates, every row

Every number is computed from package/data/trials_walk_treadmill.npy (method A_filtered, the hinges sampled at the same instants) and
catalog/actuators/. Results are deterministic: seeded searches, sorted keys, no timestamps.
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
from hiparch import catalog, demand, layouts, rows, search  # noqa: E402

RESULTS = HERE / "results"
UNITS = {
    "akh70-16": "cubemars-akh70-16-v1-kv41",
    "akh70-48": "cubemars-akh70-48-v1-kv41",
    "ake90-8": "cubemars-ake90-8-kv35",
    "ak10-9": "cubemars-ak10-9-v3-kv60",
    "ak80-64": "cubemars-ak80-64-kv80",
}
SIZING = ("1.4", "1.6")
_CASES = {}


def cases(basis="a_filtered", speeds=SIZING) -> list:
    key = (basis, tuple(speeds))
    if key not in _CASES:
        arr, meta = demand.load_export()
        c = demand.walking_cases(arr, meta, speeds=speeds, basis=basis)
        _CASES[key] = [c[s] for s in speeds]
    return _CASES[key]


def unit(name: str, trep: str = "t_cont", gang: int = 1) -> catalog.Unit:
    u = catalog.load(UNITS[name], 48)
    if trep == "t_pk":
        u = u.with_trep(u.t_pk, "what-if: T_rep = T_pk")
    elif trep != "t_cont":
        f = float(trep)
        u = u.with_trep(f * u.t_pk, f"what-if: T_rep = {f:g} T_pk")
    return catalog.gang(u, gang) if gang > 1 else u


def rnd(x, n=4):
    if isinstance(x, dict):
        return {k: rnd(v, n) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rnd(v, n) for v in x]
    if isinstance(x, (float, np.floating)):
        return None if not np.isfinite(x) else float(round(float(x), n))
    if isinstance(x, (np.integer,)):
        return int(x)
    return x


def result_name(name: str) -> str:
    """Results scored with the vendor-chart boundary carry `_chart` in their name."""
    return name if catalog.BOUNDARY == "two_point" else name.replace(".json", f"_{catalog.BOUNDARY}.json")


def dump(name: str, doc: dict) -> Path:
    RESULTS.mkdir(exist_ok=True)
    if isinstance(doc, dict):
        doc = dict(doc, boundary=catalog.BOUNDARY)
    p = RESULTS / result_name(name)
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rnd(doc), indent=1, sort_keys=True) + "\n")
    return p


def resume(name: str, key: str, same: dict | None = None) -> dict:
    """The dict under `key` of a results file a stopped run left behind ({} when there is none, or when one of the `same` fields differs): a study that writes as it goes
    takes its finished entries from here and runs only the rest. The session's machine restarts without warning (ledger, attempts 4 and 20)."""
    p = RESULTS / result_name(name)
    if not p.exists():
        return {}
    doc = json.loads(p.read_text(encoding="utf-8"))
    if any(doc.get(k) != v for k, v in (same or {}).items()):
        return {}
    return doc.get(key, {})


# ------------------------------------------------------------------------------ demand

def demand_doc() -> dict:
    arr, meta = demand.load_export()
    out = {"source": {k: meta[k] for k in ("spec", "method", "model_sha256", "snapshot_sha256", "git_commit", "npy_sha256", "dataset_manifest_sha256")},
           "attribution": meta["attribution"], "speeds": {}}
    for basis in ("a_filtered", "dataset_direct_fe"):
        cs = demand.walking_cases(arr, meta, speeds=("0.5", "1.4", "1.6"), basis=basis)
        for sp, c in cs.items():
            pk = np.abs(c.tau).max(axis=1)
            w = np.broadcast_to(c.dt[:, None, None], c.tau.shape)
            P = c.tau * c.qd
            Ptot = P.sum(axis=2)
            i_fe, i_aa = np.abs(c.tau[:, :, 0]).argmax(axis=1), np.abs(c.tau[:, :, 1]).argmax(axis=1)
            ar = np.arange(c.trials)
            l1 = np.abs(c.tau[:, :, 0]) + np.abs(c.tau[:, :, 1])
            d = {
                "trials": c.trials,
                "peak_torque_p95_nm": np.percentile(pk, 95, axis=0), "peak_torque_max_nm": pk.max(axis=0),
                "rms_torque_nm": np.sqrt((c.tau ** 2 * w).sum(axis=(0, 1)) / w[:, :, 0].sum()),
                "peak_speed_p95_rad_s": np.percentile(np.abs(c.qd).max(axis=1), 95, axis=0), "peak_speed_max_rad_s": np.abs(c.qd).max(axis=(0, 1)),
                "peak_acc_p95_rad_s2": np.percentile(np.abs(c.qdd).max(axis=1), 95, axis=0),
                "peak_power_pos_p95_w": np.percentile(np.clip(P, 0, None).max(axis=1), 95, axis=0),
                "peak_power_pos_max_w": np.clip(P, 0, None).max(axis=(0, 1)),
                "total_hip_power_pos_p95_w": float(np.percentile(np.clip(Ptot, 0, None).max(axis=1), 95)),
                "total_hip_power_pos_max_w": float(np.clip(Ptot, 0, None).max()),
                "aa_torque_at_fe_peak_median_nm": float(np.median(np.abs(c.tau[ar, i_fe, 1]))),
                "fe_torque_at_aa_peak_median_nm": float(np.median(np.abs(c.tau[ar, i_aa, 0]))),
                "sum_abs_fe_aa_peak_p95_nm": float(np.percentile(l1.max(axis=1), 95)),
                "sum_of_separate_fe_aa_p95_nm": float(np.percentile(pk[:, 0], 95) + np.percentile(pk[:, 1], 95)),
                "angle_range_deg": [np.degrees(c.q.min(axis=(0, 1))), np.degrees(c.q.max(axis=(0, 1)))],
            }
            out["speeds"].setdefault(sp, {})[basis] = {k: (v.tolist() if isinstance(v, np.ndarray) else ([x.tolist() for x in v] if isinstance(v, list) else v)) for k, v in d.items()}
    out["hinge_order"] = list(demand.HINGES)
    return out


# ------------------------------------------------------------------------------ families

def _family_task(t: dict) -> dict:
    cs = cases(t.get("basis", "a_filtered"))
    u = unit(t["unit"], t["trep"], t.get("gang", 1))
    b = search.best(t["family"], [u] * 3, cs, seed=t["seed"], maxiter=t["maxiter"], popsize=t["popsize"])
    ev = b["rows"]
    worst = {}
    for port, d in ev["ports"].items():
        for cname, r in d["cases"].items():
            for row in rows.CLOSING + ("u_speed",):
                worst[row] = max(worst.get(row, 0.0), min(r[row], rows.BIG))
    return {**{k: t[k] for k in ("unit", "trep", "family", "seed")}, "gang": t.get("gang", 1), "basis": t.get("basis", "a_filtered"),
            "u_L": min(b["u_L"], rows.BIG), "binding": b["binding"], "params": b["params"], "J": b["J"], "sigma_floor": b["sigma_floor"],
            "evaluations": b["evaluations"], "worst_by_row": worst}


def families_doc(jobs: int, units=("akh70-16", "akh70-48", "ake90-8", "ak10-9", "ak80-64"), treps=("t_cont", "t_pk"),
                 fams=("serial", "diff", "rotated45", "rotated", "planar", "full"), seeds=(1, 2), maxiter=40, popsize=10, name="families.json") -> dict:
    """Runs are written as they finish, and a rerun keeps the runs the file already holds (same key, same search settings)."""
    settings = {"optimizer": "scipy differential_evolution, updating immediate, polish off", "maxiter": maxiter, "popsize": popsize, "seeds": list(seeds)}
    path = RESULTS / result_name(name)
    old = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    done = {f"{r['unit']}|{r['trep']}|{r['family']}|{r['seed']}": r for r in old.get("runs", [])} if old.get("search") == settings else {}
    tasks = [{"unit": u, "trep": tr, "family": f, "seed": s, "maxiter": maxiter, "popsize": popsize}
             for u in units for tr in treps for f in fams for s in seeds]
    todo = [t for t in tasks if f"{t['unit']}|{t['trep']}|{t['family']}|{t['seed']}" not in done]

    def doc():
        res = sorted(done.values(), key=lambda r: (r["unit"], r["trep"], r["family"], r["seed"]))
        best = {}
        for r in res:
            k = f"{r['unit']}|{r['trep']}|{r['family']}"
            if k not in best or r["u_L"] < best[k]["u_L"]:
                best[k] = r
        return {"note": "the least u_L found per (unit on all three ports, T_rep rule, family); t_pk rows are what-ifs and never make a candidate promising",
                "search": settings, "runs": res, "best": best}

    with ProcessPoolExecutor(max_workers=jobs) as ex:
        for r in ex.map(_family_task, todo):
            done[f"{r['unit']}|{r['trep']}|{r['family']}|{r['seed']}"] = rnd(r)
            dump(name, doc())
            print(f"  {r['unit']}|{r['trep']}|{r['family']}|{r['seed']}  u_L {r['u_L']:.3f}", flush=True)
    return doc()


# ------------------------------------------------------------------------------ catalog sweep

def sweep_doc(ratios=None, gangs=(1, 2, 3)) -> dict:
    """Every geared, housed catalog unit with a complete rating, on each hinge by itself through an ideal external ratio n (cable efficiency where n != 1): the least port utilization
    over n, under the frozen T_rep = T_cont and under the what-if T_rep = T_pk, for 1, 2 and 3 ganged units. One unit per hinge is the serial family; a coupled family is searched
    in `families` only for the units this sweep does not rule out by a wide margin."""
    ratios = np.round(np.geomspace(0.25, 16.0, 97), 4) if ratios is None else ratios
    cs = cases()
    out = {"note": "u = the largest closing-row utilization of that hinge's port over the two sizing cases, at the best external ratio of the grid; u <= 1 passes",
           "ratios": [float(ratios[0]), float(ratios[-1]), len(ratios)], "units": {}, "skipped": {}}
    from hiparch import curves
    for path in sorted(catalog.CATALOG.glob("*.md")):
        if path.name.startswith("_") or (catalog.BOUNDARY == "chart" and path.stem not in curves.CALIB):
            continue                                                   # under the chart boundary only the units with a chart are rerun
        d = catalog.front_matter(path)
        if not (d["integration"]["gearbox"] and d["integration"]["housed"]):
            out["skipped"][path.stem] = "not a housed geared unit (a frameless kit needs a gearbox and housing of our own: outside this goal's catalog scoring)"
            continue
        best_v = None
        for r in d["ratings"]:
            try:
                u = catalog.load(path.stem, r["voltage_v"])
            except (ValueError, TypeError) as e:
                out["skipped"].setdefault(path.stem, f"incomplete rating: {str(e)[:80]}")
                continue
            if best_v is None or u.voltage > best_v.voltage:
                best_v = u
        if best_v is None:
            continue
        out["skipped"].pop(path.stem, None)
        rec = {"voltage_v": best_v.voltage, "t_cont_nm": best_v.t_cont, "t_pk_nm": best_v.t_pk, "w_noload_rad_s": best_v.w_noload, "mass_kg": best_v.mass,
               "diameter_mm": best_v.diameter, "length_mm": best_v.length, "driver": best_v.driver, "rows": {}}
        for trep in ("t_cont", "t_pk"):
            for g in gangs:
                u = best_v if trep == "t_cont" else best_v.with_trep(best_v.t_pk, "what-if: T_rep = T_pk")
                u = catalog.gang(u, g) if g > 1 else u
                grid = np.full((len(ratios), 3), np.inf)
                bind = [[None] * 3 for _ in ratios]
                for i, n in enumerate(ratios):
                    ev = rows.evaluate(layouts.serial([u] * 3, n=(n, n, n)), cs)
                    for k, port in enumerate(("fe", "aa", "ier")):
                        worst = max(((r[row], row) for r in ev["ports"][port]["cases"].values() for row in rows.CLOSING), key=lambda t: t[0])
                        grid[i, k], bind[i][k] = min(worst[0], rows.BIG), worst[1]
                j = grid.argmin(axis=0)
                rec["rows"][f"{trep}/x{g}"] = {h: {"u": float(grid[j[k], k]), "n": float(ratios[j[k]]), "binding_row": bind[j[k]][k]} for k, h in enumerate(("fe", "aa", "ier"))}
        out["units"][path.stem] = rec
    return out


def direct_doc() -> dict:
    """Every housed geared unit on each hinge with no external ratio (approach A1's best catalog pairing): the rows that the ticket's Disproven gate reads, and the rest."""
    cs = cases()
    out = {"note": "one unit on its hinge, ratio 1, efficiency 1; the largest value of each row over the two sizing cases", "units": {}}
    for path in sorted(catalog.CATALOG.glob("*.md")):
        if path.name.startswith("_"):
            continue
        d = catalog.front_matter(path)
        if not (d["integration"]["gearbox"] and d["integration"]["housed"]):
            continue
        u = None
        for r in d["ratings"]:
            try:
                c = catalog.load(path.stem, r["voltage_v"])
            except (ValueError, TypeError):
                continue
            u = c if u is None or c.voltage > u.voltage else u
        if u is None:
            continue
        ev = rows.evaluate(layouts.serial([u] * 3), cs)
        out["units"][path.stem] = {h: {row: max(min(r[row], rows.BIG) for r in ev["ports"][h]["cases"].values()) for row in rows.CLOSING + ("u_speed",)} for h in ("fe", "aa", "ier")}
    best = {h: min(((v[h]["u_recurring_peak"], k) for k, v in out["units"].items() if v[h]["u_speed"] <= 1.0), default=(None, None)) for h in ("fe", "aa", "ier")}
    out["least_recurring_peak_among_units_fast_enough"] = {h: {"unit": b[1], "u_recurring_peak": b[0]} for h, b in best.items()}
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("demand", "sweep", "direct", "families", "candidates"))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--quick", action="store_true", help="a smoke run: one seed, few generations (not for results)")
    ap.add_argument("--units", default="ake90-8,ak10-9,akh70-16,akh70-48,ak80-64", help="families: the units, in the order they are searched")
    ap.add_argument("--boundary", choices=("two_point", "chart"), default="two_point", help="chart: the vendor chart's speed trace for the units that have one (hiparch/curves.py)")
    ns = ap.parse_args(argv)
    catalog.BOUNDARY = ns.boundary
    if ns.what == "demand":
        print(dump("demand.json", demand_doc()))
    elif ns.what == "sweep":
        doc = sweep_doc()
        print(dump("catalog_sweep.json", doc))
        for k, r in doc["units"].items():
            print(f"  {k:28s}", "  ".join(f"{key}: " + "/".join(f"{r['rows'][key][h]['u']:.2f}" for h in ("fe", "aa", "ier")) for key in ("t_cont/x1", "t_cont/x2", "t_pk/x1", "t_pk/x2")))
    elif ns.what == "direct":
        doc = direct_doc()
        print(dump("catalog_direct.json", doc))
        print(doc["least_recurring_peak_among_units_fast_enough"])
        for k, v in doc["units"].items():
            print(f"  {k:28s}", "  ".join(f"{h}: rep {v[h]['u_recurring_peak']:.2f} th {v[h]['u_thermal']:.2f} speed {v[h]['u_speed']:.2f}" for h in ("fe", "aa", "ier")))
    elif ns.what == "families":
        doc = families_doc(ns.jobs, **({"seeds": (1,), "maxiter": 5, "popsize": 5, "units": ("akh70-16",), "fams": ("serial", "diff"), "name": "families_quick.json"} if ns.quick else {"units": tuple(ns.units.split(","))}))
        for k, r in sorted(doc["best"].items()):
            print(f"  {k:32s} u_L {r['u_L']:10.3f}  {r['binding']['row']:16s} sigma {r['sigma_floor']:.2f}  p {np.round(r['params'], 3).tolist()}")
    else:
        import candidates
        doc = candidates.build()
        print(dump("candidates.json", doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
