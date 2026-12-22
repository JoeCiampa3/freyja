"""Single-failure tally from data/failure_model.yaml: per set, how many single sensor failures lose a quantity the controller reads.

Checks that every fallback a degraded quantity names is a unit the set has. Writes data/results/failures.json.
Entry point: python failures.py
"""
from __future__ import annotations

import yaml

import sensorlib as sl

CONTROLLER_READS = {"Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "Q8"}


def main() -> None:
    model = yaml.safe_load((sl.DATA / "failure_model.yaml").read_text(encoding="utf-8"))
    out = {"sets": {}}
    for sid, s in model["sets"].items():
        has = set(s["has"])
        if set(s["failures"]) != has:
            raise SystemExit(f"{sid}: failures {sorted(s['failures'])} do not match has {sorted(has)}")
        rows, losing, losing_reads = {}, 0, 0
        for unit, f in s["failures"].items():
            for q, fb in f["degraded"].items():
                missing = set(fb) - has
                if missing:
                    raise SystemExit(f"{sid} {unit} {q}: fallback {sorted(missing)} is not in the set")
            lost = sorted(f["lost"])
            rows[unit] = {"what": model["units"][unit]["what"], "lost": lost, "degraded": sorted(f["degraded"]),
                          "seen_by": f["seen_by"], "why": f["why"]}
            losing += bool(lost)
            losing_reads += bool(set(lost) & CONTROLLER_READS)
        out["sets"][sid] = {"units": rows, "unit_kinds": len(has), "single_failures_that_lose_a_quantity": losing,
                            "single_failures_that_lose_a_quantity_the_controller_reads": losing_reads}
    sl.write("failures.json", out, "failures.py")


if __name__ == "__main__":
    main()
