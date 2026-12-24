"""
Result files of the controller prototype's gates (controller prototype brief 1, section 5): sim/benchmarks/proto_<milestone>.json,
schema proto-result/1 (docs/schemas/proto-result-1.schema.json). Sorted keys, LF, floats rounded to SIGNIFICANT digits, no
timestamps and no absolute paths. Every measured value sits beside its threshold (a protometrics finding), so `passed` can be
derived again from the stored values alone (rederive_passed), and the file is stale when any input it hashes has changed (stale).
"""
from __future__ import annotations

import hashlib
import json
import math
from pathlib import Path

SCHEMA = "proto-result/1"
SIGNIFICANT = 7           # significant digits kept of every float: 1e-7 of each value, far below every threshold's resolution, and a
#                           solver tolerance of 1e-8 survives (fixed decimals would round it to 0)
HASH_CHARS = 16           # hex digits of sha256 kept per input
BALANCE_METRICS = {"fall", "cop_margin", "sole_lift", "sole_move", "recover_position", "recover_speed"}   # M0 (c): pd_hold must fail on one
REPORT_ONLY = {"arm_body_contact", "must_step"}
LOWER_BOUND = {"cop_margin", "scuff"}      # value must be at least the limit
BAND = {"mean_speed", "cadence", "circle_radius", "heading_change", "leg_length"}          # value inside [low, high]
NONE_PASSES = {"scuff", "arm_body_contact", "must_step"}   # a missing value passes: no complete contact episode, nothing to report


class AttemptCapError(RuntimeError):
    """A milestone has used its gate attempts (gates.yaml common.max_gate_attempts)."""


# ------------------------------------------------------------------------------ inputs and staleness

def sha_lf(path) -> str:
    return hashlib.sha256(Path(path).read_bytes().replace(b"\r\n", b"\n")).hexdigest()[:HASH_CHARS]


REPO = Path(__file__).resolve().parents[2]


def param_files(scenario: dict | None) -> list:
    """The parameter files a scenario names: params.param_file, a repo-relative path or a list of them."""
    named = ((scenario or {}).get("params") or {}).get("param_file") or []
    return [str(p) for p in ([named] if isinstance(named, str) else named)]


def input_files(milestone: str, controllers: list, root=None, scenario: dict | None = None) -> dict:
    """{group: [repo-relative paths]} a result depends on. The model group carries the snapshot too: the pose's design tilt is read from it.
    A controller <name> counts with its helper modules sim/controllers/<name>_*.py; a parameter file the scenario names
    (param_files) joins the scenarios group."""
    root = Path(root or REPO)
    scen = ["sim/scenarios/proto/options.yaml", f"sim/scenarios/proto/{milestone}.yaml"]   # M0's shove control: harness.yaml's controller on gates.yaml's cases
    scen += param_files(scenario)
    ctl = set()
    for c in set(controllers):
        ctl.add(f"sim/controllers/{c}.py")
        ctl.update(p.relative_to(root).as_posix() for p in (root / "sim" / "controllers").glob(f"{c}_*.py"))
    return {
        "controllers": sorted(ctl),
        "harness": ["sim/scripts/leanpose.py", "sim/scripts/proto.py", "sim/scripts/protogate.py", "sim/scripts/protoresult.py", "sim/scripts/simrun.py"],
        "metrics": ["sim/scripts/protometrics.py", "sim/scripts/protoplants.py"],
        "scenarios": sorted(set(scen)),
        "gates": ["sim/scenarios/proto/gates.yaml"],
        "model": ["params/snapshot.csv", "sim/models/freyja.xml"],
    }


def input_hashes(root, groups: dict) -> dict:
    root = Path(root)
    return {g: {p: sha_lf(root / p) for p in paths} for g, paths in groups.items()}


def stale(result: dict, root) -> list:
    """The inputs whose hash differs from the tree (or that are gone); empty when the result is current."""
    root = Path(root)
    out = []
    for group, files in sorted(result.get("inputs", {}).items()):
        for path, h in sorted(files.items()):
            p = root / path
            if not p.is_file() or sha_lf(p) != h:
                out.append(path)
    return out


# ------------------------------------------------------------------------------ verdicts, again from the stored values

def finding_ok(f: dict) -> bool:
    """A finding's verdict from its value and limit alone (protometrics: `ok` is that comparison and nothing else)."""
    m, v, lim = f["metric"], f.get("value"), f.get("limit")
    if m in REPORT_ONLY:
        return True
    if v is None:
        return m in NONE_PASSES or (m == "cadence" and lim is None)
    if m in BAND:
        return lim is None or lim[0] <= v <= lim[1]
    if m in LOWER_BOUND:
        return v >= lim - (1e-12 if m == "scuff" else 0.0)
    return v <= lim


def run_passed(run: dict) -> bool:
    return all(finding_ok(f) for f in run["findings"])


def case_verdict(case: dict) -> int:
    return int(bool(case["runs"]) and all(run_passed(r) for r in case["runs"]))


def balance_failures(case: dict) -> list:
    """The balance metrics (BALANCE_METRICS) a case failed on any of its runs, from the stored values."""
    return sorted({f["metric"] for r in case["runs"] for f in r["findings"] if f["metric"] in BALANCE_METRICS and not finding_ok(f)})


def plant_caught(p: dict) -> bool:
    return bool(p["clean_ok"] and p["near_miss_ok"] and not p["violation_ok"])


def harness_parts(result: dict) -> dict:
    """Gate M0's four parts (gates.yaml harness), each from the stored values."""
    c = result["checks"]
    nc = c["negative_controls"]
    zero = nc["zero_torque_stand"]["cases"]
    shoves = nc["pd_hold_stand_pushes"]["cases"]
    return {
        "pd_hold_stand": int(all(case_verdict(x) for x in result["cases"]) and bool(result["cases"])),
        "metric_self_tests": int(all(plant_caught(p) for p in c["plants"]["plants"]) and all(h["passed"] for h in c["plants"]["not_faults"])
                                 and bool(c["plants"]["plants"])),
        "zero_torque_falls": int(bool(zero) and all(not finding_ok(f) for x in zero for r in x["runs"] for f in r["findings"] if f["metric"] == "fall")
                                 and all(any(f["metric"] == "fall" for f in r["findings"]) for x in zero for r in x["runs"])),
        "pd_hold_fails_stand_pushes": int(any(balance_failures(x) for x in shoves)),
        "recording_written": int(bool(c["recording"].get("files"))),
    }


def rederive_passed(result: dict) -> int:
    if result["milestone"] == "harness":
        return int(all(harness_parts(result).values()))
    return int(bool(result["cases"]) and all(case_verdict(c) for c in result["cases"]))


def problems(result: dict) -> list:
    """Every disagreement between a stored verdict and the one its stored values give."""
    out = []
    for group in _case_groups(result):
        for c in group:
            for r in c["runs"]:
                for f in r["findings"]:
                    if bool(f["ok"]) != finding_ok(f):
                        out.append(f"{c['id']} seed {r['seed']} {f['metric']}: stored ok {f['ok']}, value {f['value']} against {f['limit']}")
                if bool(r["passed"]) != run_passed(r):
                    out.append(f"{c['id']} seed {r['seed']}: stored passed {r['passed']}")
            if int(c["verdict"]) != case_verdict(c):
                out.append(f"{c['id']}: stored verdict {c['verdict']}")
    if result["milestone"] == "harness":
        for k, v in harness_parts(result).items():
            if int(result["checks"]["parts"].get(k, -1)) != v:
                out.append(f"harness part {k}: stored {result['checks']['parts'].get(k)}, derived {v}")
    if int(result["passed"]) != rederive_passed(result):
        out.append(f"passed: stored {result['passed']}, derived {rederive_passed(result)}")
    return out


def _case_groups(result):
    groups = [result["cases"]]
    if result["milestone"] == "harness":
        nc = result["checks"]["negative_controls"]
        groups += [nc["zero_torque_stand"]["cases"], nc["pd_hold_stand_pushes"]["cases"]]
    return groups


# ------------------------------------------------------------------------------ loads and attempts

def combine_loads(parts: list) -> dict:
    """[(protometrics.joint_loads of a run, its step count)] -> the same per joint over all of them: peaks are maxima, the RMS
    is over every step of every run."""
    out = {}
    for loads, n in parts:
        for j, v in loads.items():
            o = out.setdefault(j, {"torque_peak_nm": 0.0, "_sq": 0.0, "_n": 0, "torque_held_20ms_nm": 0.0, "speed_peak_rad_s": 0.0,
                                   "power_positive_peak_w": 0.0})
            o["torque_held_20ms_nm"] = max(o["torque_held_20ms_nm"], v["torque_held_20ms_nm"])
            o["torque_peak_nm"] = max(o["torque_peak_nm"], v["torque_peak_nm"])
            o["speed_peak_rad_s"] = max(o["speed_peak_rad_s"], v["speed_peak_rad_s"])
            o["power_positive_peak_w"] = max(o["power_positive_peak_w"], v["power_positive_peak_w"])
            o["_sq"] += v["torque_rms_nm"] ** 2 * n
            o["_n"] += n
    return {j: {"torque_peak_nm": o["torque_peak_nm"], "torque_rms_nm": math.sqrt(o["_sq"] / o["_n"]) if o["_n"] else 0.0,
                "torque_held_20ms_nm": o["torque_held_20ms_nm"], "speed_peak_rad_s": o["speed_peak_rad_s"], "power_positive_peak_w": o["power_positive_peak_w"]} for j, o in out.items()}


def next_attempts(existing: dict | None, max_attempts: int, commit: str, held_out_seed: str) -> dict:
    """The attempts block of an official run: the existing log plus this attempt (its `passed` is filled in later).
    AttemptCapError when the milestone already used max_attempts.
    An entry counts only while the milestone has not yet passed: a rerun after a pass (a metric fix, a controller change) is
    logged with counted 0 and uses no attempt (Joe, memo 129b decision 4). Entries written before this rule are re-derived."""
    log, passed_before = [], False
    for e in ((existing or {}).get("attempts") or {}).get("log", []):
        log.append(dict(e, counted=0 if passed_before else 1))
        passed_before = passed_before or e.get("passed") == 1
    used = sum(e["counted"] for e in log)
    if not passed_before and used >= max_attempts:
        raise AttemptCapError(f"{used} of {max_attempts} gate attempts used: no more (brief section 3)")
    log.append({"attempt": len(log) + 1, "commit": commit, "held_out_seed": held_out_seed, "passed": None,
                "counted": 0 if passed_before else 1})
    return {"count": sum(e["counted"] for e in log), "max": int(max_attempts), "log": log}


# ------------------------------------------------------------------------------ writing and reading

def rounded(x):
    if isinstance(x, float):
        if not math.isfinite(x):
            return None
        r = float(f"{x:.{SIGNIFICANT}g}")
        return 0.0 if r == 0 else r
    if isinstance(x, dict):
        return {str(k): rounded(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [rounded(v) for v in x]
    if hasattr(x, "item") and not isinstance(x, (str, bytes)):     # numpy scalars
        return rounded(x.item())
    return x


def dumps(result: dict) -> str:
    return json.dumps(rounded(result), indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def write(result: dict, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(dumps(result), encoding="utf-8", newline="\n")
    return path


def read(path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(result: dict, schema_path) -> list:
    """Schema errors (jsonschema), as strings."""
    import jsonschema
    schema = json.loads(Path(schema_path).read_text(encoding="utf-8"))
    return [f"{'/'.join(map(str, e.path))}: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(result)]
