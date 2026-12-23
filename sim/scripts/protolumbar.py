"""
Experiment E4 (controller prototype brief 1, section 8): the lumbosacral joint held rigid against free. `fy proto lumbar`.
Report only, never a gate.

Both arms run the published walk of `walk-1p4` with the gate's rules, numerics and noise seeds:

  free    as the gate runs it: lsj_fe, lsj_lat and lsj_ax move and are driven
  rigid   the three join the joints that `gates.yaml` lists as locked, so proto.derive_model removes them and the pelvis and the
          abdomen are one body at the angle of the start pose. The controller is handed that model, as it would be on a robot
          built that way; its parameters are the scenario's, unchanged

Nothing is written to the model file, the scenarios or gates.yaml: the rigid arm's gates are a copy in memory.

Writes sim/benchmarks/proto_lumbar.json, schema proto-lumbar/1: per arm and seed the outcome, every finding, and over the gate's
speed window each leg, arm and lumbosacral joint's peak and RMS torque (the larger side) and the lumbosacral joints' range of
motion; a summary of the medians over the seeds, rigid beside free. Banner `generated_by`, `inputs` hashed as the gate results
are; sorted keys, floats to 7 significant digits, no timestamps or absolute paths. Not a gate result.

    fy proto lumbar [--jobs N] [--seeds 0,1,2] [--dev] [--out DIR]
    fy proto lumbar --record free|rigid [--seed N] [--view side|front] [--dev] [--out DIR]
"""
from __future__ import annotations

import argparse
import copy
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np

import proto
import protogate
import protometrics as pm
import protoresult as pr

REPO = proto.REPO
SCHEMA = "proto-lumbar/1"
MILESTONE = "walk-1p4"                       # brief section 8, E4: at 1.4 m/s
LUMBAR = ("lsj_fe", "lsj_lat", "lsj_ax")
ARMS = ("free", "rigid")


def arm_gates(gates: dict, arm: str) -> dict:
    """The gates an arm runs with: a deep copy, for `rigid` with the lumbosacral joints moved from the driven to the locked."""
    if arm not in ARMS:
        raise proto.ProtoError(f"no arm '{arm}' (arms: {', '.join(ARMS)})")
    g = copy.deepcopy(gates)
    if arm == "rigid":
        joints = g["common"]["joints"]
        missing = [j for j in LUMBAR if j not in joints["actuated"]]
        if missing:
            raise proto.ProtoError(f"{', '.join(missing)}: not among the driven joints of gates.yaml")
        joints["actuated"] = [j for j in joints["actuated"] if j not in LUMBAR]
        joints["locked"] = [*joints["locked"], *LUMBAR]
    return g


def walk_case(gates: dict) -> dict:
    return next(c for c in proto.gate_cases(gates, MILESTONE) if c["kind"] == "walk")


def window(trace, case, section_from_m) -> np.ndarray:
    """The rows of the gate's own speed window, or none when the walk never covered it."""
    a, b = proto.walk_section(case, section_from_m)
    t0, t1 = (None, None) if a is None else (pm._crossing(trace, a), pm._crossing(trace, b))
    if t0 is None or t1 is None:
        return np.zeros(len(trace["t"]), dtype=bool)
    return (trace["t"] >= t0) & (trace["t"] <= t1)


def torques(trace, rows) -> dict:
    """{joint kind: {"peak_nm", "rms_nm"}} over the rows, the larger side of a pair; joints that carry no torque are left out."""
    out = {}
    for i, name in enumerate(trace["joints"]):
        tau = trace["tau"][rows, i]
        if not len(tau) or not np.any(tau):
            continue
        k = out.setdefault(pm.base_name(name), {"peak_nm": 0.0, "rms_nm": 0.0})
        k["peak_nm"] = max(k["peak_nm"], float(np.max(np.abs(tau))))
        k["rms_nm"] = max(k["rms_nm"], float(np.sqrt(np.mean(tau ** 2))))
    return out


def motion(trace, rows) -> dict:
    """The lumbosacral joints' range over the rows, degrees."""
    return {j: float(np.degrees(np.ptp(trace["q"][rows, trace["joints"].index(j)]))) for j in LUMBAR if rows.any() and j in trace["joints"]}


def _job(args) -> dict:
    arm, seed, scenario, gates, options = args
    g = arm_gates(gates, arm)
    case = walk_case(g)
    r = proto.run_case(case, seed, scenario, gates=g, options=options)
    rows = window(r["trace"], case, r["sim"].section_from_m)
    model = r["setup"].derived.model
    return {"arm": arm, "seed": int(seed), "outcome": r["outcome"], "passed": int(r["passed"]), "findings": r["findings"],
            "torque": torques(r["trace"], rows), "lumbar_range_deg": motion(r["trace"], rows), "locked": sorted(r["setup"].derived.locked),
            "numerics": proto.numerics_of(model), "controller": r["controller"]}


def summarize(runs: list) -> dict:
    """The medians over the seeds, per arm: speed, cadence, trunk pitch swing, torques; and per joint kind the rigid arm's over the free's."""
    out = {}
    for arm in ARMS:
        mine = [r for r in runs if r["arm"] == arm]
        value = {m: [f["value"] for r in mine for f in r["findings"] if f["metric"] == m and f["value"] is not None]
                 for m in ("mean_speed", "cadence", "trunk_pitch_swing")}
        kinds = sorted({k for r in mine for k in r["torque"]})
        out[arm] = {"runs": len(mine), "passed": sum(r["passed"] for r in mine),
                    **{m: float(np.median(v)) if v else None for m, v in value.items()},
                    "torque": {k: {q: float(np.median([r["torque"].get(k, {q: 0.0})[q] for r in mine])) for q in ("peak_nm", "rms_nm")} for k in kinds},
                    "lumbar_range_deg": {j: float(np.median([r["lumbar_range_deg"][j] for r in mine])) for j in LUMBAR
                                         if mine and all(j in r["lumbar_range_deg"] for r in mine)}}
    a, b = out["free"]["torque"], out["rigid"]["torque"]
    out["rigid_over_free"] = {k: {q: b[k][q] / a[k][q] for q in ("peak_nm", "rms_nm")} for k in sorted(set(a) & set(b)) if min(a[k].values()) > 0}
    return out


def compare(seeds: list, *, jobs=3, gates=None, options=None, dev=False, job=_job) -> dict:
    """Both arms on every seed. -> the result dict. `job` is injectable (tests)."""
    gates = gates or proto.load_gates()
    options = options if options is not None else proto.load_options()
    scenario = proto.load_scenario(MILESTONE)
    work = [(arm, s, scenario, gates, options) for s in seeds for arm in ARMS]
    if jobs > 1:
        with ProcessPoolExecutor(max_workers=jobs) as ex:
            runs = list(ex.map(job, work))
    else:
        runs = [job(w) for w in work]
    runs.sort(key=lambda r: (ARMS.index(r["arm"]), r["seed"]))
    groups = pr.input_files(MILESTONE, [scenario["controller"]["name"]], REPO, scenario)
    groups["harness"] = sorted({*groups["harness"], "sim/scripts/protolumbar.py"})
    last = runs[-1]
    return {"schema": SCHEMA, "generated_by": "fy proto lumbar" + (" --dev" if dev else ""), "dev": int(dev), "experiment": "E4",
            "complete": int(list(seeds) == protogate.seeds(gates)), "seeds": [int(s) for s in seeds], "milestone": MILESTONE,
            "case": walk_case(gates)["id"], "held_rigid": list(LUMBAR), "inputs": pr.input_hashes(REPO, groups),
            "numerics": last["numerics"], "controller": last["controller"],
            "locked_joints": {arm: next(r["locked"] for r in runs if r["arm"] == arm) for arm in ARMS},
            "runs": [{k: v for k, v in r.items() if k not in ("locked", "numerics", "controller")} for r in runs],
            "summary": summarize(runs)}


class _Named:
    """What protorecord.record wants of a variant, for an arm that changes neither the scenario nor the torque: only the name."""

    def __init__(self, name):
        self.name = name

    def scenario(self, scenario):
        return scenario

    def hook(self):
        return lambda su, driver: driver


def record(arm: str, seed=0, *, view="side", out_dir=None, replay_dir=None) -> dict:
    """`fy proto record`'s files for one arm."""
    import protorecord
    g = arm_gates(proto.load_gates(), arm)
    return protorecord.record(MILESTONE, walk_case(g)["id"], seed, view=view, out_dir=out_dir, replay_dir=replay_dir, gates=g, variant=_Named(f"e4-lumbar-{arm}"))


def result_path(dev: bool, out=None) -> Path:
    return (Path(out) if out else REPO / ".fy-cache" / "proto" if dev else REPO / "sim" / "benchmarks") / "proto_lumbar.json"


def print_result(result: dict, say=print):
    s = result["summary"]
    say(f"experiment E4, {result['case']}: the lumbosacral joint rigid beside free" + ("" if result["complete"] else "  [partial run]"))
    for arm in ARMS:
        x = s[arm]
        say(f"  {arm:<6} {x['passed']} of {x['runs']} runs passed; speed {x['mean_speed']} m/s, cadence {x['cadence']}, trunk pitch swing {x['trunk_pitch_swing']} deg, "
            f"lumbar range {x['lumbar_range_deg']}")
        for r in result["runs"]:
            bad = [f["metric"] for f in r["findings"] if not pr.finding_ok(f)]
            if r["arm"] == arm and (bad or r["outcome"] != "completed"):
                say(f"    seed {r['seed']}: {r['outcome']}; {', '.join(bad)}")
    for k in sorted(set(s["free"]["torque"]) | set(s["rigid"]["torque"])):
        f, r = (s[a]["torque"].get(k) for a in ARMS)
        say(f"    {k:<14} peak " + " -> ".join("rigid" if v is None else f"{v['peak_nm']:.1f}" for v in (f, r)) + " N m, RMS "
            + " -> ".join("rigid" if v is None else f"{v['rms_nm']:.1f}" for v in (f, r)))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto lumbar", description="Experiment E4: the lumbosacral joint rigid against free at 1.4 m/s (report only).")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--seeds", help="only these noise seeds (joined by commas); needs --dev or --out")
    ap.add_argument("--dev", action="store_true", help="write under .fy-cache/proto/")
    ap.add_argument("--out", help="directory for the files")
    ap.add_argument("--record", choices=ARMS, help="make the recording of this arm instead")
    ap.add_argument("--seed", type=int, default=0, help="with --record: the noise seed")
    ap.add_argument("--view", choices=("side", "front"), default="side", help="with --record")
    a = ap.parse_args(argv)
    try:
        if a.record:
            d = Path(a.out) if a.out else REPO / ".fy-cache" / "proto" / "recordings" if a.dev else None
            r = record(a.record, a.seed, view=a.view, out_dir=d, replay_dir=d)
            print(f"{a.record} seed {a.seed}: {r['outcome']}, {'PASS' if r['passed'] else 'FAIL'}; " + ", ".join(Path(f).name for f in r["files"]))
            return 0
        gates = proto.load_gates()
        seeds = [int(s) for s in a.seeds.split(",")] if a.seeds else protogate.seeds(gates)
        if seeds != protogate.seeds(gates) and not (a.dev or a.out):
            raise proto.ProtoError("a run of other seeds is not the experiment: give --dev or --out DIR")
        result = compare(seeds, jobs=max(1, a.jobs), gates=gates, dev=a.dev)
        path = result_path(a.dev, a.out)
        path.parent.mkdir(parents=True, exist_ok=True)
        pr.write(result, path)
        print_result(result)
        print(f"-> {path.name}")
    except proto.ProtoError as e:
        print(f"proto lumbar: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
