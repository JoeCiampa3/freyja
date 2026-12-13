"""analysis/arm_speed_sources.py (arm speed source brief, Group A, T2): candidate sourced speed rows from Valevicius et al. 2019, as memo
arithmetic from data/shoulder/sources/valevicius2019.yaml. Computed, not chosen: Joe names the rows at Checkpoint A.

  R1  task peak: the largest mean peak humeral elevation-type velocity (shoulder flexion/extension or abduction/adduction, "mean of peaks")
      over both tasks and every movement;
  R2  task peak plus spread: R1 + 2 x the SD of R1's own row (about the 97.5th percentile of participants if the participants' mean peaks are
      normal: assumed, not reported);
  R3  axial rotation: the largest mean peak shoulder internal/external rotation velocity, for yaw as information;
beside them Rosenberg 2024's mean (data/shoulder/inputs/demand.yaml#/speed/sourced/0) and its minimum-jerk peak, 1.875 x the mean.

Also, as information: the speed at which memo 82's K032100 + GP 32 HP 103:1 concept (the Ø32 box, f 0.5) stops passing, from its committed
utilizations (speed rows are linear in the row's speed: omega_m = N omega_out); what the elevation strokes already ask of q3 at a stroke speed
(data/shoulder/demand.json, axis 3); and the Cardan bound on the humerus's angular speed at R1's instant, |omega| >= cos(beta) x the first
angle's rate when abduction is the middle angle, beta its largest magnitude in R1's movement (the context cells).

Writes nothing. `python analysis/arm_speed_sources.py` prints the rows.
"""
from __future__ import annotations

import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from cad.units import RAD_PER_DEG  # noqa: E402  (degrees to radians: the shared constant, Heimdall audit 2 rank 12, memo 116)
from thread.inputs import Inputs  # noqa: E402

EXTRACT = "data/shoulder/sources/valevicius2019.yaml"
DEMAND_INPUTS = "data/shoulder/inputs/demand.yaml"
DEMAND = "data/shoulder/demand.json"
YAW_CONCEPTS = "data/shoulder/yaw_concepts.json"

ELEVATION_DOFS = ("flexion/extension", "abduction/adduction")   # brief T2: an elevation, flexion or abduction rate maps directly
AXIAL_DOF = "internal/external rotation"
MEAN, SD = "mean of peaks", "SD"
SD_MULTIPLE = 2.0          # brief T2, R2: plus 2 SD
MINJERK_PEAK_OVER_MEAN = 1.875   # a minimum-jerk stroke's peak over its mean speed (the demand's T = 1.875 A / omega_pk; memo 72)
# memo 82's one loaded-passing concept, found by its catalog ids, box and split (yaw_concepts.json#/concepts)
CONCEPT_103 = {"motor": "parker-k032100-7y", "reducer": "maxon-gp-32-hp", "ratio": 103, "box_D_mm": 32.0}      # memo 82's concept; the fit rule no longer keys it (the shoulder rerun brief, T1), and its speed rows do not depend on the fit
MEMO82_UNLOADED_DEG_S = 540.0      # memo 82's unloaded basis row, at which memo 83 stated the 205.13 deg/s limit

INPUTS_DECL = Inputs([f"{EXTRACT}#/rows", f"{EXTRACT}#/context", f"{DEMAND_INPUTS}#/speed/sourced",
                      f"{DEMAND}#/D4/3/D1_peak_speed_rad_s", f"{DEMAND}#/D4/3/D3_swing_peak_speed_rad_s", f"{YAW_CONCEPTS}#/concepts",
                      f"{YAW_CONCEPTS}#/demand/rows"], [])


def get(root, a):
    return INPUTS_DECL.get(root, a)


def _pick(rows, joint, dofs, statistic):
    """(index, row) of the largest value among the rows matching; the first in file order on a tie."""
    best = None
    for n, r in enumerate(rows):
        if r["joint"] == joint and r["dof"] in dofs and r["statistic"] == statistic:
            if best is None or r["value"] > best[1]["value"]:
                best = (n, r)
    if best is None:
        raise LookupError(f"no {statistic} row for {joint} {dofs}")
    return best


def _sibling(rows, row, statistic):
    """(index, row) of the same cell's other statistic."""
    for n, r in enumerate(rows):
        if all(r[k] == row[k] for k in ("joint", "dof", "task", "phase", "table_or_figure")) and r["statistic"] == statistic:
            return n, r
    raise LookupError(f"no {statistic} beside {row}")


def candidates(rows) -> dict:
    """R1, R2, R3 from the extract's rows (each with the row indices it reads)."""
    i1, r1 = _pick(rows, "shoulder", ELEVATION_DOFS, MEAN)
    j1, s1 = _sibling(rows, r1, SD)
    i3, r3 = _pick(rows, "shoulder", (AXIAL_DOF,), MEAN)
    j3, s3 = _sibling(rows, r3, SD)
    cell = lambda r: {k: r[k] for k in ("task", "phase", "dof", "table_or_figure", "page")}
    return {
        "R1": {"value": r1["value"], "rows": [i1], **cell(r1)},
        "R2": {"value": r1["value"] + SD_MULTIPLE * s1["value"], "rows": [i1, j1], "sd": s1["value"], **cell(r1)},
        "R3": {"value": r3["value"], "rows": [i3], "sd": s3["value"], "plus_2sd": r3["value"] + SD_MULTIPLE * s3["value"], **cell(r3)},
    }


def rosenberg(sourced) -> dict:
    e = next(s for s in sourced if s["id"] == "rosenberg2024_elevation_mean")
    return {"mean": e["value"], "minjerk_peak": MINJERK_PEAK_OVER_MEAN * e["value"]}


def cardan_bound(rows, context, r1) -> dict:
    """|omega| >= cos(beta_max) x R1 at R1's instant, abduction the middle angle; beta from the mean peak and mean RoM of R1's movement."""
    same = [c for c in context if c["task"] == r1["task"] and c["phase"] == r1["phase"] and c["dof"] == "abduction/adduction"]
    peak = next(c["value"] for c in same if c["statistic"] == "mean of peak angle")
    rom = next(c["value"] for c in same if c["statistic"] == "mean of range of motion")
    beta = max(abs(peak), abs(peak - rom))
    return {"beta_max_deg": beta, "cos": math.cos(beta * RAD_PER_DEG), "lower": math.cos(beta * RAD_PER_DEG) * r1["value"]}


def concept_103_limit(concepts, demand_rows) -> dict:
    """The stroke speed at which the 103:1 concept's worst speed row reaches u = 1, from memo 82's unloaded row (540 deg/s, no payload; u linear in
    speed). The row is found by its speed and payload, not its name: since the arm speed source brief's Amendment 1 it is an information row."""
    c = next(c for c in concepts if c["motor"] == CONCEPT_103["motor"] and c["reducer"] == CONCEPT_103["reducer"]
             and c["ratio"] == CONCEPT_103["ratio"] and c["box"]["D_mm"] == CONCEPT_103["box_D_mm"])
    name = next(n for n, r in demand_rows.items() if float(r["omega_deg_s"]) == MEMO82_UNLOADED_DEG_S and r["payload"] == "none")
    u = c["rows"][name]["u"]
    worst = max(("reducer_speed", "motor_speed"), key=lambda k: u[k])
    speed = demand_rows[name]["omega_deg_s"]
    return {"row": worst, "u_at_row": u[worst], "row_deg_s": speed, "limit_deg_s": speed / u[worst]}


def q3_demand(d1, d3) -> dict:
    """What a stroke of each family speed asks of q3, deg/s: worst over R (D1) and the swing trials' peak (D3)."""
    return {s: {"worst_over_R": d1[s] / RAD_PER_DEG, "swing_trials": d3[s]["value"] / RAD_PER_DEG, "gain": d1[s] / (float(s) * RAD_PER_DEG)} for s in sorted(d1, key=float)}


def build(root: Path = ROOT) -> dict:
    rows = get(root, f"{EXTRACT}#/rows")
    cand = candidates(rows)
    return {
        "candidates": cand,
        "rosenberg": rosenberg(get(root, f"{DEMAND_INPUTS}#/speed/sourced")),
        "cardan_bound_R1": cardan_bound(rows, get(root, f"{EXTRACT}#/context"), cand["R1"]),
        "concept_103": concept_103_limit(get(root, f"{YAW_CONCEPTS}#/concepts"), get(root, f"{YAW_CONCEPTS}#/demand/rows")),
        "q3": q3_demand(get(root, f"{DEMAND}#/D4/3/D1_peak_speed_rad_s"), get(root, f"{DEMAND}#/D4/3/D3_swing_peak_speed_rad_s")),
    }


def main(argv) -> int:
    b = build()
    c = b["candidates"]
    for k in ("R1", "R2", "R3"):
        r = c[k]
        print(f"{k}: {r['value']:.4f} deg/s  ({r['task']}, {r['phase']}, shoulder {r['dof']}, {r['table_or_figure']} p. {r['page']}, rows {r['rows']})")
    print(f"R3 + 2 SD: {c['R3']['plus_2sd']:.4f} deg/s (information)")
    print(f"Rosenberg 2024: mean {b['rosenberg']['mean']}, minimum-jerk peak {b['rosenberg']['minjerk_peak']:.4f} deg/s")
    cb = b["cardan_bound_R1"]
    print(f"Cardan bound at R1: beta_max {cb['beta_max_deg']:.1f} deg, cos {cb['cos']:.4f}, |omega| >= {cb['lower']:.2f} deg/s")
    k = b["concept_103"]
    print(f"103:1 concept: {k['row']} u {k['u_at_row']} at {k['row_deg_s']} deg/s, limit {k['limit_deg_s']:.2f} deg/s")
    for s, q in b["q3"].items():
        print(f"q3 at {s} deg/s: worst over R {q['worst_over_R']:.1f} deg/s (gain {q['gain']:.4f}), swing trials {q['swing_trials']:.1f} deg/s")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
