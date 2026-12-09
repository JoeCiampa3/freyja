"""dg-001-hip-arch, verdict L: the walking demand against hip layouts, scored by adr-0009's rows on adr-0035's map.

    python study_load.py demand                   results/demand.json      what the trials hold: per-hinge statistics and their simultaneity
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


def dump(name: str, doc: dict) -> Path:
    RESULTS.mkdir(exist_ok=True)
    p = RESULTS / name
    with open(p, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rnd(doc), indent=1, sort_keys=True) + "\n")
    return p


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
                 fams=("serial", "diff", "rotated45", "rotated", "planar", "full"), seeds=(1, 2), maxiter=80, popsize=15) -> dict:
    tasks = [{"unit": u, "trep": tr, "family": f, "seed": s, "maxiter": maxiter, "popsize": popsize}
             for u in units for tr in treps for f in fams for s in seeds]
    with ProcessPoolExecutor(max_workers=jobs) as ex:
        res = list(ex.map(_family_task, tasks))
    best = {}
    for r in res:
        k = f"{r['unit']}|{r['trep']}|{r['family']}"
        if k not in best or r["u_L"] < best[k]["u_L"]:
            best[k] = r
    return {"note": "the least u_L found per (unit on all three ports, T_rep rule, family); t_pk rows are what-ifs and never make a candidate promising",
            "search": {"optimizer": "scipy differential_evolution, updating immediate, polish off", "maxiter": maxiter, "popsize": popsize, "seeds": list(seeds)},
            "runs": res, "best": best}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", choices=("demand", "families", "candidates"))
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--quick", action="store_true", help="a smoke run: one seed, few generations (not for results)")
    ns = ap.parse_args(argv)
    if ns.what == "demand":
        print(dump("demand.json", demand_doc()))
    elif ns.what == "families":
        doc = families_doc(ns.jobs, **({"seeds": (1,), "maxiter": 5, "popsize": 5, "units": ("akh70-16",), "fams": ("serial", "diff")} if ns.quick else {}))
        print(dump("families_quick.json" if ns.quick else "families.json", doc))
        for k, r in sorted(doc["best"].items()):
            print(f"  {k:32s} u_L {r['u_L']:10.3f}  {r['binding']['row']:16s} sigma {r['sigma_floor']:.2f}  p {np.round(r['params'], 3).tolist()}")
    else:
        import candidates
        doc = candidates.build()
        print(dump("candidates.json", doc))
    return 0


if __name__ == "__main__":
    sys.exit(main())
