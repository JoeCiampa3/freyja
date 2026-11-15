"""Checkpoint B's search: per family, seeded differential_evolution restarts under a wall-clock cap, the population evaluated on a process pool.

    python experiments/hip-packing/scripts/run_search.py [--families A B C] [--restarts 3] [--minutes 45] [--workers 5] [--popsize 2] [--seed0 1]

Each family gets `--minutes` of wall clock, split evenly over its restarts; restart k uses seed seed0 + k. Writes results/search/<family>/restart<k>.json (deterministic
up to where the time cap stopped it, which the file records) and appends wall clock, evaluations and the best score to results/search/<family>/log.txt.
"""
from __future__ import annotations

import argparse
import json
import multiprocessing as mp
import sys
import time
from pathlib import Path

EXP = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(EXP), str(EXP.parents[1])]

from hippack import families, search  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--families", nargs="+", default=["A", "B", "C"])
    ap.add_argument("--restarts", type=int, default=3)
    ap.add_argument("--minutes", type=float, default=45.0)
    ap.add_argument("--workers", type=int, default=5)
    ap.add_argument("--popsize", type=int, default=2)
    ap.add_argument("--seed0", type=int, default=1)
    ap.add_argument("--out", default=str(EXP / "results" / "search"))
    a = ap.parse_args(argv)
    cap = a.minutes * 60.0 / a.restarts
    with mp.get_context("spawn").Pool(a.workers) as pool:
        for fam in a.families:
            out = Path(a.out) / fam
            out.mkdir(parents=True, exist_ok=True)
            plist = families.params(fam)
            for k in range(a.restarts):
                seed = a.seed0 + k
                res, wall = search.run(search.FamilyObjective(fam), plist, seed=seed, maxiter=100000, popsize=a.popsize, pool=pool, time_cap_s=cap,
                                       label=f"family {fam} restart {k}", keep=50)
                res["workers"] = a.workers
                res["time_cap_s"] = cap
                (out / f"restart{k}.json").write_text(search.dumps(res), encoding="utf-8", newline="\n")
                line = (f"family {fam} restart {k} seed {seed}: wall {wall:.0f} s, {res['nfev']} evaluations, {res['nit']} generations, stopped by {res['stopped_by']}, "
                        f"best {res['best']['score']:.3f} mm")
                with open(out / "log.txt", "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(line + "\n")
                print(line, flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
