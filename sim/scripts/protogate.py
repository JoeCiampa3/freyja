"""
`fy proto`: the controller prototype's gate runner and command line (controller prototype brief 1, M0). The harness is
sim/scripts/proto.py, the metrics sim/scripts/protometrics.py, the result files sim/scripts/protoresult.py, the recordings
sim/scripts/protorecord.py, the numerics evidence sim/scripts/protonumerics.py, the shove map sim/scripts/protoshovemap.py.

    fy proto gate <milestone> [--dev [--held-out-seed HEX]] [--jobs N] [--half-step]
    fy proto case <milestone> <case-id> [--seed K] [--held-out-seed HEX]
    fy proto status
    fy proto record <milestone> <case-id> [--seed K] [--view side|front] [--out DIR] [--replay-dir DIR]
    fy proto numerics [--jobs N] [--only 0.5,0.25]
    fy proto shovemap [--jobs N] [--out DIR] [--dev]
    fy proto scorecard <milestone> [--seed N] [--dev] [--out DIR] [--reference-dir DIR]
    fy proto experiment <name>|all [--jobs N] [--dev] [--out DIR] [--cases a,b] [--seeds 0,1,2] [--record CASE [--seed N] [--view V]]

An official gate run (no --dev) needs a clean git tree, takes held_out_seed = the first 8 hex digits of HEAD, refuses a
milestone that has used gates.yaml's max_gate_attempts, logs the attempt and writes the tracked
sim/benchmarks/proto_<milestone>.json. --dev runs the published cases (and held-out ones only for an explicit
--held-out-seed), logs nothing and writes .fy-cache/proto/proto_<milestone>.json. --half-step repeats the cases of the
tracked passing result at half the timestep and stores that verdict in it.
"""
from __future__ import annotations

import argparse
import copy
import subprocess
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path


import proto
import protoresult as pr

REPO = proto.REPO
SCHEMA_FILE = REPO / "docs" / "schemas" / "proto-result-1.schema.json"
MEMO_ASSETS = REPO / "docs" / "memos" / "memo129-assets"
REPLAY_DIR = REPO / "sim" / "benchmarks" / "proto_replays"
ZERO = "zero_torque"


def result_path(milestone: str, dev: bool, root=REPO) -> Path:
    return (Path(root) / ".fy-cache" / "proto" if dev else Path(root) / "sim" / "benchmarks") / f"proto_{milestone}.json"


def seeds(gates) -> list:
    """The noise seeds of every case: 0 .. seeds_per_case - 1 (numpy.random.default_rng(seed) draws the noise)."""
    return list(range(int(gates["common"]["seeds_per_case"])))


# ------------------------------------------------------------------------------ running cases

def _job(args) -> dict:
    case, seed, scenario, options, scale = args
    r = proto.run_case(case, seed, scenario, options=options, timestep_scale=scale)
    sim = r["sim"]
    dt = float(r["setup"].derived.model.opt.timestep)
    return {"case": case["id"], "seed": int(seed), "outcome": r["outcome"], "passed": bool(r["passed"]), "findings": r["findings"],
            "report": r["report"], "simulated_s": sim.steps * dt, "wall_s": sim.wall_s, "loads": r["loads"], "steps": sim.steps,
            "controller": r["controller"], "numerics": proto.numerics_of(r["setup"].derived.model),
            "locked": sorted(r["setup"].derived.locked), "lock_method": r["setup"].derived.method}


def run_jobs(jobs: list, n: int) -> list:
    if n <= 1 or len(jobs) <= 1:
        return [_job(j) for j in jobs]
    with ProcessPoolExecutor(max_workers=n) as ex:
        return list(ex.map(_job, jobs))


def case_entries(cases: list, runs: list) -> list:
    out = []
    for c in cases:
        mine = sorted((r for r in runs if r["case"] == c["id"]), key=lambda r: r["seed"])
        spec = {k: v for k, v in c.items() if k not in ("id", "milestone", "kind", "held_out")}
        entry = {"id": c["id"], "kind": c["kind"], "held_out": bool(c["held_out"]), "spec": spec,
                 "runs": [{"seed": r["seed"], "outcome": r["outcome"], "passed": int(r["passed"]), "simulated_s": r["simulated_s"],
                           "findings": r["findings"], "report": r["report"]} for r in mine]}
        entry["verdict"] = pr.case_verdict(entry)
        out.append(entry)
    return out


def _with_controller(scenario, name, params=None) -> dict:
    s = copy.deepcopy(scenario)
    s["controller"] = {"name": name}
    s["params"] = dict(params or {})
    return s


def _say(msg):
    print(msg, flush=True)


# ------------------------------------------------------------------------------ the gates

def run_gate(milestone: str, *, held_out_seed=None, jobs=3, scale=1.0, gates=None, options=None, recording=None, say=_say) -> dict:
    """Run a gate's cases. -> the result dict without attempts (the caller adds them). recording: {"out_dir", "replay_dir"} for M0."""
    gates = gates or proto.load_gates()
    options = options if options is not None else proto.load_options()
    scenario = proto.load_scenario(milestone)
    cases = proto.gate_cases(gates, milestone, held_out_seed)
    t0 = time.perf_counter()
    work = [(c, s, scenario, options, scale) for c in cases for s in seeds(gates)]
    controllers = [scenario["controller"]["name"]]
    checks = None
    extra = []
    if milestone == "harness":
        zero = _with_controller(scenario, ZERO)
        shove_cases = proto.gate_cases(gates, "stand")
        shove_cases = [c for c in shove_cases if c["kind"] == "push"]
        extra = [("zero", c, s, zero) for c in cases for s in seeds(gates)] + [("shove", c, s, scenario) for c in shove_cases for s in seeds(gates)]
        work += [(c, s, sc, options, scale) for _, c, s, sc in extra]
        controllers.append(ZERO)
    say(f"proto gate {milestone}: {len(work)} runs on {jobs} processes")
    runs = run_jobs(work, jobs)
    own = runs[:len(cases) * len(seeds(gates))]
    entries = case_entries(cases, own)
    first = own[0]
    result = {"schema": pr.SCHEMA, "milestone": milestone, "held_out_seed": held_out_seed, "numerics": first["numerics"],
              "locked_joints": {"method": first["lock_method"], "joints": first["locked"]},
              "controller": {"name": first["controller"]["name"], "version": first["controller"]["version"], "rate_hz": first["controller"]["rate_hz"]},
              "cases": entries, "half_step": None,
              "inputs": pr.input_hashes(REPO, pr.input_files(milestone, controllers, REPO, scenario)),
              "joint_loads": pr.combine_loads([(r["loads"], r["steps"]) for r in own if r["passed"]]),
              "joint_loads_from": "every passing run of the gate's own cases",
              "wall_s_per_simulated_s": sum(r["wall_s"] for r in runs) / max(1e-9, sum(r["simulated_s"] for r in runs))}
    if milestone == "harness":
        rest = runs[len(own):]
        zero_runs = [r for r, e in zip(rest, extra) if e[0] == "zero"]
        shove_runs = [r for r, e in zip(rest, extra) if e[0] == "shove"]
        shove_entries = case_entries(shove_cases, shove_runs)
        for e in shove_entries:
            e["balance_failures"] = pr.balance_failures(e)
            e["failed_metrics"] = sorted({f["metric"] for r in e["runs"] for f in r["findings"] if not pr.finding_ok(f)})
        import protoplants
        checks = {"plants": protoplants.run_all(gates),
                  "negative_controls": {"zero_torque_stand": {"controller": ZERO, "cases": case_entries(cases, zero_runs)},
                                        "pd_hold_stand_pushes": {"controller": scenario["controller"]["name"], "gate": "stand", "cases": shove_entries}},
                  "recording": {"files": []}}
        if recording is not None:
            try:
                import protorecord
                rec = protorecord.record("harness", "stand-10s", 0, view="side", out_dir=recording["out_dir"], replay_dir=recording["replay_dir"],
                                         gates=gates, options=options)
                checks["recording"] = {"files": sorted(_rel(p) for p in rec["files"]), "case": "stand-10s", "seed": 0, "view": "side",
                                       "webp_bytes": rec["webp_bytes"], "frames": rec["frames"]}
            except Exception as e:      # noqa: BLE001 - a recording that cannot be made is part (d) failing, not a crash
                checks["recording"] = {"files": [], "error": f"{type(e).__name__}: {e}"}
        result["checks"] = checks
        checks["parts"] = pr.harness_parts(result)
    result["passed"] = pr.rederive_passed(result)
    say(f"proto gate {milestone}: {len(runs)} runs in {time.perf_counter() - t0:.0f} s")
    return result


def _rel(p) -> str:
    p = Path(p).resolve()
    try:
        return p.relative_to(REPO.resolve()).as_posix()
    except ValueError:
        return p.name


def git(*args, root=REPO) -> str:
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, check=True).stdout.strip()


def official_gate(milestone, jobs, root=REPO, say=_say) -> tuple:
    gates = proto.load_gates()
    if git("status", "--porcelain", root=root):
        raise proto.ProtoError("an official gate run needs a clean git tree (commit or stash first); --dev runs without one")
    head = git("rev-parse", "HEAD", root=root)
    path = result_path(milestone, False, root)
    existing = pr.read(path) if path.is_file() else None
    attempts = pr.next_attempts(existing, int(gates["common"]["max_gate_attempts"]), head, head[:8])
    rec = {"out_dir": MEMO_ASSETS, "replay_dir": REPLAY_DIR} if milestone == "harness" else None
    result = run_gate(milestone, held_out_seed=head[:8], jobs=jobs, gates=gates, recording=rec, say=say)
    attempts["log"][-1]["passed"] = result["passed"]
    result.update(attempts=attempts, generated_by=f"fy proto gate {milestone}", dev=0)
    return result, pr.write(result, path)


def dev_gate(milestone, jobs, held_out_seed=None, root=REPO, say=_say) -> tuple:
    gates = proto.load_gates()
    rec = {"out_dir": Path(root) / ".fy-cache" / "proto" / "recordings", "replay_dir": Path(root) / ".fy-cache" / "proto" / "recordings"} if milestone == "harness" else None
    result = run_gate(milestone, held_out_seed=held_out_seed, jobs=jobs, gates=gates, recording=rec, say=say)
    result.update(attempts={"count": 0, "max": int(gates["common"]["max_gate_attempts"]), "log": []},
                  generated_by=f"fy proto gate {milestone} --dev", dev=1)
    return result, pr.write(result, result_path(milestone, True, root))


def half_step(milestone, jobs, root=REPO, say=_say) -> tuple:
    path = result_path(milestone, False, root)
    if not path.is_file():
        raise proto.ProtoError(f"no official result {path.name} to repeat")
    result = pr.read(path)
    if not result["passed"]:
        raise proto.ProtoError(f"{path.name} did not pass: --half-step repeats a passing result")
    if pr.stale(result, root):
        raise proto.ProtoError(f"{path.name} is stale ({', '.join(pr.stale(result, root))}): run the gate again first")
    gates = proto.load_gates()
    scenario = proto.load_scenario(milestone)
    cases = proto.gate_cases(gates, milestone, result["held_out_seed"])
    runs = run_jobs([(c, s, scenario, proto.load_options(), 0.5) for c in cases for s in seeds(gates)], jobs)
    entries = case_entries(cases, runs)
    before = {c["id"]: c["verdict"] for c in result["cases"]}
    result["half_step"] = {"timestep_s": runs[0]["numerics"]["timestep_s"], "passed": int(all(e["verdict"] for e in entries)),
                           "cases": [{"id": e["id"], "verdict": e["verdict"]} for e in entries],
                           "changed": sorted(e["id"] for e in entries if before.get(e["id"]) != e["verdict"])}
    return result, pr.write(result, path)


# ------------------------------------------------------------------------------ one case

def resolve_case(milestone, case_id, held_out_seed=None, gates=None) -> tuple:
    """-> (case, scenario). Gate M0 also answers 'zero-torque' (its first negative control) and the stand gate's push ids
    (its second, with harness.yaml's controller)."""
    gates = gates or proto.load_gates()
    if milestone == "harness" and case_id == "zero-torque":
        case = proto.gate_cases(gates, "harness")[0]
        return case, _with_controller(proto.load_scenario("harness"), ZERO)
    if milestone == "harness" and case_id.startswith("push-"):
        cases = {c["id"]: c for c in proto.gate_cases(gates, "stand")}
        if case_id in cases:
            return cases[case_id], proto.load_scenario("harness")
    cases = {c["id"]: c for c in proto.gate_cases(gates, milestone, held_out_seed)}
    if case_id not in cases:
        raise proto.ProtoError(f"gate {milestone} has no case '{case_id}' (cases: {', '.join(cases)})")
    return cases[case_id], proto.load_scenario(milestone)


def print_findings(r, say=_say):
    for f in r["findings"] + r["report"]:
        lim = f["limit"]
        mark = "ok  " if f["ok"] else "FAIL"
        val = "n/a" if f["value"] is None else f"{f['value']:.4g}"
        at = "" if f["at_s"] is None else f" at {f['at_s']:.3f} s"
        rep = " (report)" if f in r["report"] else ""
        say(f"  {mark} {f['metric']:<20} {val:>10} {f['unit']:<9} limit {lim}{at} {f['detail']}{rep}")


# ------------------------------------------------------------------------------ command line

def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="fy proto", description="The controller prototype's gates (controller prototype brief 1).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    g = sub.add_parser("gate", help="run a gate's cases and write its result file")
    g.add_argument("milestone")
    g.add_argument("--dev", action="store_true", help="published cases only (or --held-out-seed), no attempt logged, written under .fy-cache/proto/")
    g.add_argument("--held-out-seed", help="with --dev: draw the held-out cases from this hex seed")
    g.add_argument("--jobs", type=int, default=3)
    g.add_argument("--half-step", action="store_true", help="repeat the tracked passing result's cases at half the timestep")
    c = sub.add_parser("case", help="run one case and print its findings")
    c.add_argument("milestone")
    c.add_argument("case_id")
    c.add_argument("--seed", type=int, default=0)
    c.add_argument("--held-out-seed")
    sub.add_parser("status", help="every result file: passed, stale, attempts, consistency")
    r = sub.add_parser("record", help="re-simulate a case and write its recording and replay file", add_help=False)
    n = sub.add_parser("numerics", help="the evidence for the numerical settings", add_help=False)
    m = sub.add_parser("shovemap", help="the largest shove survived per direction, on the spot and with stepping", add_help=False)
    s = sub.add_parser("scorecard", help="a walking gate's walk beside the human band, one figure (report only)", add_help=False)
    e = sub.add_parser("experiment", help="the extra experiments E2 and E3: one change, M1's shoves and M3's walk (report only)", add_help=False)
    del r, n, m, s, e
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv[:1] == ["record"]:
        import protorecord
        return protorecord.main(argv[1:])
    if argv[:1] == ["numerics"]:
        import protonumerics
        return protonumerics.main(argv[1:])
    if argv[:1] == ["shovemap"]:
        import protoshovemap
        return protoshovemap.main(argv[1:])
    if argv[:1] == ["scorecard"]:
        import protoscore
        return protoscore.main(argv[1:])
    if argv[:1] == ["experiment"]:
        import protoexperiment
        return protoexperiment.main(argv[1:])
    args = ap.parse_args(argv)
    try:
        if args.cmd == "gate":
            if args.half_step:
                result, path = half_step(args.milestone, args.jobs)
                h = result["half_step"]
                _say(f"half step ({h['timestep_s']} s): passed {h['passed']}; changed verdicts: {h['changed'] or 'none'} -> {_rel(path)}")
                return 0 if not h["changed"] else 1
            if args.held_out_seed and not args.dev:
                raise proto.ProtoError("--held-out-seed is for --dev runs; an official run takes the commit's")
            result, path = dev_gate(args.milestone, args.jobs, args.held_out_seed) if args.dev else official_gate(args.milestone, args.jobs)
            summarize(result)
            _say(f"-> {_rel(path)}")
            return 0 if result["passed"] else 1
        if args.cmd == "case":
            case, scenario = resolve_case(args.milestone, args.case_id, args.held_out_seed)
            res = proto.run_case(case, args.seed, scenario)
            sim = res["sim"]
            dt = float(res["setup"].derived.model.opt.timestep)
            _say(f"{args.milestone} {args.case_id} seed {args.seed}: {res['outcome']}, {sim.steps * dt:.3f} s simulated, "
                 f"{'PASS' if res['passed'] else 'FAIL'}; {sim.wall_s / max(sim.steps * dt, 1e-9):.2f} s wall per simulated s")
            print_findings(res)
            return 0 if res["passed"] else 1
        if args.cmd == "status":
            return status()
    except (proto.ProtoError, proto.ModelHashError, pr.AttemptCapError) as e:
        print(f"proto: {e}", file=sys.stderr)
        return 2
    return 0


def summarize(result, say=_say):
    say(f"gate {result['milestone']}: {'PASSED' if result['passed'] else 'FAILED'} (held-out seed {result['held_out_seed']}, "
        f"{result['wall_s_per_simulated_s']:.2f} s wall per simulated s)")
    for c in result["cases"]:
        bad = sorted({f["metric"] for r in c["runs"] for f in r["findings"] if not f["ok"]})
        say(f"  {c['id']:<16} {'pass' if c['verdict'] else 'FAIL'} {', '.join(bad)}")
    if result["milestone"] == "harness":
        ch = result["checks"]
        say(f"  parts: {ch['parts']}")
        for c in ch["negative_controls"]["pd_hold_stand_pushes"]["cases"]:
            say(f"  pd_hold {c['id']:<14} {'pass' if c['verdict'] else 'FAIL'} balance: {', '.join(c['balance_failures']) or '-'}; all failed: {', '.join(c['failed_metrics'])}")


def result_files(root=REPO) -> list:
    """The gate result files: sim/benchmarks/proto_<milestone>.json for a milestone of gates.yaml (not, say, the shove map)."""
    milestones = set(proto.load_gates()["gates"])
    return [p for p in sorted((Path(root) / "sim" / "benchmarks").glob("proto_*.json")) if p.stem[len("proto_"):] in milestones]


def status(root=REPO, say=_say) -> int:
    files = result_files(root)
    if not files:
        say("proto: no result files yet")
    for p in files:
        res = pr.read(p)
        st, bad = pr.stale(res, root), pr.problems(res)
        say(f"{p.name}: passed {res['passed']}, attempts {res['attempts']['count']}/{res['attempts']['max']}, "
            f"{'STALE (' + ', '.join(st) + ')' if st else 'current'}, {'INCONSISTENT: ' + '; '.join(bad) if bad else 'consistent'}"
            + ("" if res.get("half_step") is None else f", half step passed {res['half_step']['passed']}"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
