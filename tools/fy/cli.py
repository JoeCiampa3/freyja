"""
fy: thin command-line glue for the repo. Wrappers only; every command calls into the module that owns
the logic (pre_processor, watch, pytest, checks/checklib). It finds the repo root by walking up to
CONVENTIONS.md, so it works from any directory.

    fy build [pre_processor options]     python sim/scripts/pre_processor.py  (e.g. --dry-run, --xlsx FILE)
    fy watch [watch options]             python sim/scripts/watch.py
    fy test [--changed | --all | --quick | --ui] [--serial] [--no-build] [pytest options]   `fy roadmap build` and `fy thread build` first
                                         (--no-build skips them), then the suite through tools/testkit's runner: each test file in its own
                                         traced process, longest first. --changed (the default) runs only the files whose recorded inputs
                                         changed and reuses the rest; --all runs everything fresh and rewrites the records; --quick: only the
                                         CAD, thread, roadmap, registry and conventions files; --ui: only the app's, the roadmap viewer's, fy's
                                         and the conventions' files. Named files, --serial, -n or --pdb run one pytest directly, untraced.
                                         --rerun-cached is accepted as an alias of --all and says so
    fy check [--tier gate|advisory]      the model checks on the committed model and snapshot
    fy run <scenario>                    run sim/scenarios/<scenario>.yaml and write its run record
    fy sweep <spec>                      sweep pose parameters and record the static standing torques
    fy state [--no-run | --rerun] [--no-build]   write docs/STATE.md: the exact state of this copy of the repo; the roadmap and thread
                                         builds first, then the suite, which is not run again when the tree is unchanged since the last full run
    fy gait <spec>                       walking joint loads from the Camargo dataset (sim/scenarios/gait/)
    fy gait replay <spec> --speed S [--subject ID] [--strides N]
                                         a stride for the sim pane (body mesh brief 1, T5): sim/gait/<id>/replay/, gitignored
    fy view <scenario> [--set k=v] [--speed x] [--look [human|shapes]]   watch a scenario live in the MuJoCo viewer; --look draws her as a person or a mannequin;
                                         fy view --replay FILE [--speed x] plays a replay file of `fy proto record`
    fy look still|sheet|film|play        the human-looking figure (tools/look, memo 142): a picture, a review sheet, a video of a run or
                                         replay, or the live viewer; display only
    fy proto gate|case|status|record|numerics   the controller prototype's gates (sim/scripts/protogate.py, controller prototype
                                         brief 1): gate <milestone> [--dev] [--jobs N] [--half-step], case <milestone> <case-id> [--seed K],
                                         status, record <milestone> <case-id> [--seed K] [--view side|front] [--out DIR], numerics
    fy proto lumbar [--jobs N] [--record free|rigid]   experiment E4: the lumbosacral joint rigid against free at 1.4 m/s
    fy proto loads [--dev]               the load table of the official gate results, sim/benchmarks/PROTO_LOADS.md (sim/scripts/protoloads.py)
    fy proto bodies [--only a,b | --without a,b] [--scale S] [--jobs N]   100 bodies with wrong masses, motors, delays, floors and sensors
                                         (sim/scripts/protobodies.py); report only
    fy proto learn [--fit]               practice walks and the fit of the learned changes to a fast step (sim/scripts/protolearn.py)
    fy proto selfmeasure [the same options | --none]   the same bodies after each has measured its tilt error and leg motors standing
                                         (sim/scripts/protoselfmeasure.py); report only
    fy proto arms [--walking] [--moves a,b] [--speeds a,b] [--kg 0,1] [--replays DIR] [--dev]   arm movements at several speeds: shoulder and
                                         elbow torque, speed and acceleration (sim/scripts/protoarms.py); report only
    fy proto chair [--seats a,b] [--seeds N] [--half] [--replays DIR] [--dev]   she stands up from a chair and sits down again: the joints'
                                         loads (sim/scripts/protochair.py); report only
    fy proto stairs [--flights a,b] [--ways up,down] [--seeds N] [--half] [--replays DIR] [--dev]   she goes up and down stairs: the joints'
                                         loads (sim/scripts/protostairs.py); report only
    fy runs list|show|compare|digest|envelope   read run records; digest and envelope write sim/runs/*.md
    fy roadmap validate|build|show|frontier|refs|open|fixture|notify|serve|install-hooks   the roadmap graph (tools/roadmap); serve starts the
                                         app below at its roadmap page
    fy ui [--port N] [--open QUERY] [--no-browser]   the local app over the repo, 127.0.0.1 only, read-only (tools/ui)
    fy workbench [--build] [--port N]    the same app in a desktop window (tools/workbench, workbench brief 1): builds the shell when its
                                         inputs changed, then starts it; the shell runs `fy ui` and stops it when the window closes
    fy thread validate|build|show|refs|impact|why|stamp|fixture   the system model: records, work status, impact (tools/thread)
    fy cad validate|push|pull|drift|stamp|status|workbench   the CAD bridge to Fusion: bindings, sidecars, drift, the work item's stamp, the workbench parameters (tools/cad)
    fy characterize <segment> --dry-run   a segment's characterization (tools/characterization): the geometry summary; writes nothing yet
    fy drive validate|map <joint id>     the actuator map (tools/drives, adr-0035): validate drives/<id>.yaml; write data/drives/<id>.json
    fy agents new|package|collect|verdicts|status-check <goal-id>   the agent team (tools/agents, agent team brief 2): a goal's files,
                                         Athena's isolated package and prompt, the loop's stop rule, the status file
    fy agents fetch                      fetch the exp/daedalus-* and audit/* branches into origin's remote-tracking refs (the Agents tab
                                         reads them; nothing else fetches)
    fy bodyplan validate|build|show      Harmonia, the body plans (tools/bodyplan, body plans brief 1): fit-outs and splits joined into
                                         body plans and screened by volume and mass; build writes bodyplan/derived/level0.json and STATUS.md
    fy skeleton spine-model [--check]    the spine model (tools/skeleton, spine-model brief 1): writes data/skeleton/spine_model.json
    fy skeleton spine-diff [--check]     the pose table, human against machine: writes data/skeleton/spine_diff.json
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

MARKER = "CONVENTIONS.md"
HERE = Path(__file__).resolve().parent


def find_root(start) -> Path | None:
    """The nearest directory at or above `start` that contains CONVENTIONS.md."""
    start = Path(start).resolve()
    for d in (start, *start.parents):
        if (d / MARKER).is_file():
            return d
    return None


def locate_root() -> Path | None:
    """From the current directory, else from where fy itself is installed (so it also works from outside the repo)."""
    return find_root(Path.cwd()) or find_root(HERE)


def _use(root: Path, *subdirs):
    for sub in subdirs:
        path = str(root / sub)
        if path not in sys.path:
            sys.path.insert(0, path)


# ---- the functions each subcommand calls ------------------------------------------------------

def run_build(root: Path, args: list):
    _use(root, "sim/scripts")
    import pre_processor
    rc = pre_processor.main(args)
    if not rc and "--dry-run" not in args:
        refresh_workbench(root)
    return rc


def refresh_workbench(root: Path):
    """Regenerate cad/workbench/params.json after a build, so the Fusion add-in picks up the new values without a separate command. A failure is
    reported and does not fail the build; `fy test` (tests/test_cad_workbench.py) catches a stale file."""
    _use(root, "tools")
    from cad import workbench as wb
    try:
        changed = wb.write(root)
        print("fy build: CAD workbench " + ("updated" if changed.get(wb.PARAMS) else "unchanged"))
    except Exception as e:          # noqa: BLE001 - a workbench problem must not hide the build's own result
        print(f"fy build: CAD workbench NOT updated: {e}")


def run_watch(root: Path, args: list):
    _use(root, "sim/scripts")
    import watch
    return watch.main(args)


# `fy test --quick`: the files that cover the CAD bridge, the thread, the roadmap, the envelope registry and the conventions: for use between commits. The full
# suite stays the gate when a commit leaves the bridge's own paths (CLAUDE.md).
QUICK_GLOBS = ("test_cad_*.py", "test_thread_*.py", "test_roadmap_*.py", "test_ui_*.py", "test_envelope_registry.py", "test_envelope_occupancy*.py", "test_conventions.py", "test_fy.py")


def quick_files(root: Path) -> list:
    return sorted({p.as_posix() for g in QUICK_GLOBS for p in (root / "tests").glob(g)})


# `fy test --ui`: the files that cover the local app (tools/ui), the roadmap viewer it composes, the fy commands that start it and the conventions it
# amends: for commits under the thread viewer brief's waiver (Joe's ruling, Part A). The full suite stays the gate at every checkpoint (fy state).
UI_GLOBS = ("test_ui_*.py", "test_roadmap_viewer*.py", "test_roadmap_server.py", "test_roadmap_pins.py", "test_fy.py", "test_conventions.py")


def ui_files(root: Path) -> list:
    return sorted({p.as_posix() for g in UI_GLOBS for p in (root / "tests").glob(g)})


# When fy chooses the files (the whole suite, --quick or --ui) tools/testkit's runner runs them, one process per file (test economy brief 1, T5). Named
# targets run in one pytest, as does anything given --serial, its own -n or a debugger.
_OWN_WORKERS = re.compile(r"-n(\d+|auto|logical)?|--numprocesses(=.*)?|--pdb|--trace|-pno:xdist")


def xdist_available() -> bool:
    import testkit
    return testkit.xdist_available()


def run_builds(root: Path) -> int:
    """`fy roadmap build` and `fy thread build`, in this process, before any suite run (test economy brief 1, T2; tools/testkit.build_generated)."""
    _use(root, "tools")
    import testkit
    return testkit.build_generated(root)


def run_suite(root: Path, mode: str, files, args: list) -> int:
    """The suite through tools/testkit's runner (test economy brief 1, T5): each file in its own traced process, `testkit.workers()` at a
    time, longest first; `changed` runs only the files whose recorded inputs changed."""
    _use(root, "tools")
    from testkit import runner
    return 0 if runner.Runner(root).run(mode, files, args).ok else 1


TEST_HELP = """usage: fy test [--changed | --all | --quick | --ui] [--serial] [--no-build] [pytest options]
       fy test <file> ... [pytest options]

Runs `fy roadmap build` and `fy thread build`, then the tests. With no file named, each test file runs in its own traced process.

  --changed    the default: run the files whose recorded inputs changed, reuse the rest
  --all        run every file fresh and rewrite the records (--rerun-cached is an alias)
  --quick      only the CAD, thread, roadmap, UI, envelope registry and conventions files
  --ui         only the app's, the roadmap viewer's, fy's and the conventions' files
  --serial     one pytest in this process, untraced; so do a named file, -n and --pdb
  --no-build   skip the two builds
  -h, --help   print this and run nothing

PYTEST_XDIST_AUTO_NUM_WORKERS sets how many files run at a time, FY_SHARE_DIR a folder of records shared between clones, and FY_NO_TRACE=1
runs untraced and writes no record. pytest's own options: python -m pytest --help"""


def run_tests(root: Path, args: list) -> int:
    if "-h" in args or "--help" in args:
        print(TEST_HELP)
        return 0
    import pytest
    _use(root, "tools")
    import testkit
    testkit.backslashreplace(sys.stdout)  # a redirected cp1252 stdout must not crash on a character in a failure's text (pipeline guards brief 1, T2)
    testkit.backslashreplace(sys.stderr)
    serial = "--serial" in args
    build = "--no-build" not in args
    if "--rerun-cached" in args:  # the retired `inputs` marker's option (test economy brief 1, T8), kept as an alias
        print("fy test: --rerun-cached is now --all (the `inputs` marker is retired; --all runs every file fresh)")
        args = ["--all", *(a for a in args if a not in ("--rerun-cached", "--all"))]
    args = [a for a in args if a not in ("--serial", "--no-build")]
    if build and run_builds(root):
        print("fy test: a build failed (above), so the suite was not run; --no-build skips the builds", file=sys.stderr)
        return 1
    subset = quick_files if args[:1] == ["--quick"] else ui_files if args[:1] == ["--ui"] else None
    mode = "subset" if subset else "all" if args[:1] == ["--all"] else "changed"
    if subset or args[:1] in (["--all"], ["--changed"]):
        args = args[1:]
    named = bool(args) and not args[0].startswith("-")
    own = any(_OWN_WORKERS.fullmatch(a) or (a == "no:xdist" and i and args[i - 1] == "-p") for i, a in enumerate(args))
    if not named and not serial and not own:
        files = [Path(f).relative_to(root).as_posix() for f in subset(root)] if subset else None
        return run_suite(root, mode, files, args)
    # named files, --serial, an explicit worker count or a debugger: one pytest in this process, as before the runner
    targets = subset(root) if subset else (() if named else (str(root / "tests"), str(root / "checks")))
    return int(pytest.main(["--rootdir", str(root), "-c", str(root / "pytest.ini"), *targets, *args]))


def run_scenario(root: Path, args: list):
    _use(root, "sim/scripts")
    import simrun
    return simrun.main(args)


def run_sweep(root: Path, args: list):
    _use(root, "sim/scripts")
    import sweep
    return sweep.main(args)


def run_gait(root: Path, args: list):
    _use(root, "sim/scripts")
    if args[:1] == ["replay"]:  # body mesh brief 1, T5: a stride for the sim pane
        import gait_replay
        return gait_replay.main(args[1:])
    import gait
    return gait.main(args)


def run_state(root: Path, args: list):
    _use(root, "tools")
    import state
    return state.main(args)


def run_proto(root: Path, args: list):
    _use(root, "sim/scripts")
    if args[:1] == ["lumbar"]:            # here and not in protogate.py: that file is an input of every gate result
        import protolumbar
        return protolumbar.main(args[1:])
    if args[:1] == ["loads"]:
        import protoloads
        return protoloads.main(args[1:])
    if args[:1] == ["bodies"]:
        import protobodies
        return protobodies.main(args[1:])
    if args[:1] == ["learn"]:
        import protolearn
        return protolearn.main(args[1:])
    if args[:1] == ["selfmeasure"]:
        import protoselfmeasure
        return protoselfmeasure.main(args[1:])
    if args[:1] == ["arms"]:
        import protoarms
        return protoarms.main(args[1:])
    if args[:1] == ["chair"]:
        import protochair
        return protochair.main(args[1:])
    if args[:1] == ["stairs"]:
        import protostairs
        return protostairs.main(args[1:])
    import protogate
    return protogate.main(args)


def run_view(root: Path, args: list):
    _use(root, "sim/scripts")
    import viewscenario
    return viewscenario.main(args)


def run_look(root: Path, args: list):
    _use(root, "tools")
    from look import cli as look_cli
    return look_cli.main(args, default_root=root)


def run_runs(root: Path, args: list):
    _use(root, "sim/scripts")
    import runs_report
    return runs_report.main(args)


def run_roadmap(root: Path, args: list):
    _use(root, "tools")
    if args[:1] == ["serve"]:  # the roadmap page of the one composed server (thread viewer brief 1, T1); the roadmap library does not import tools/ui
        from ui import server as ui_server
        return ui_server.roadmap_serve_main(args[1:], default_root=root)
    from roadmap import cli as roadmap_cli
    return roadmap_cli.main(args, default_root=root)


def run_ui(root: Path, args: list):
    _use(root, "tools")
    from ui import server as ui_server
    return ui_server.main(args, default_root=root)


def run_workbench(root: Path, args: list):
    _use(root, "tools")
    from ui import workbench
    return workbench.main(args, default_root=root)


def run_envelope(root: Path, args: list):
    _use(root, "tools")
    from envelope import cli as envelope_cli
    return envelope_cli.main(args, default_root=root)


def run_cad(root: Path, args: list):
    _use(root, "tools")
    from cad import cli as cad_cli
    return cad_cli.main(args, default_root=root)


def run_thread(root: Path, args: list):
    _use(root, "tools")
    from thread import cli as thread_cli
    return thread_cli.main(args, default_root=root)


def run_drive(root: Path, args: list):
    _use(root, "tools")
    from drives import cli as drive_cli
    return drive_cli.main(args, default_root=root)


def run_characterize(root: Path, args: list):
    _use(root, "tools")
    from characterization import cli as char_cli
    return char_cli.main(args, default_root=root)


def run_agents(root: Path, args: list):
    _use(root, "tools")
    from agents import cli as agents_cli
    return agents_cli.main(args, default_root=root)


def run_bodyplan(root: Path, args: list):
    _use(root, "tools")
    from bodyplan import cli as bodyplan_cli
    return bodyplan_cli.main(args, default_root=root)


def run_skeleton(root: Path, args: list):
    _use(root, "tools")
    from skeleton import cli as skeleton_cli
    return skeleton_cli.main(args, default_root=root)


def run_check(root: Path, tier: str | None, say=print) -> int:
    """Run the checks on the committed model and snapshot. Exit code 1 only when a gate check fails."""
    _use(root, "checks")
    import checklib
    import mjcf_checks  # noqa: F401  (registers the checks)
    import sim_checks  # noqa: F401
    import thread_checks  # noqa: F401
    report = checklib.run_checks(checklib.Context.from_files(), tier=tier, waivers=checklib.load_waivers())
    if tier is None:  # a full run is the 'status from the last run' that run records quote; a partial one is not
        checklib.write_last_run(report)
    for line in report.format().splitlines():
        say(line)
    return 1 if report.blocking else 0


# ---- argument handling ------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="fy", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="build freyja.xml and the snapshot from the sheet", add_help=False)
    sub.add_parser("watch", help="rebuild whenever the sheet or template changes", add_help=False)
    sub.add_parser("test", help="run the tests and checks under pytest", add_help=False)
    sub.add_parser("run", help="run a scenario and write its run record", add_help=False)
    sub.add_parser("sweep", help="sweep pose parameters (static standing torques)", add_help=False)
    sub.add_parser("gait", help="walking joint loads from the Camargo dataset", add_help=False)
    sub.add_parser("state", help="write docs/STATE.md (--no-run skips the tests and checks)", add_help=False)
    sub.add_parser("view", help="watch a scenario in the MuJoCo viewer, or play a replay file (--replay)", add_help=False)
    sub.add_parser("proto", help="the controller prototype's gates: gate, case, status, record, numerics", add_help=False)
    sub.add_parser("look", help="the human-looking figure: still, sheet, film, play (display only)", add_help=False)
    sub.add_parser("roadmap", help="the roadmap graph: validate, build, show, frontier, refs, open, fixture, install-hooks", add_help=False)
    sub.add_parser("thread", help="the system model: validate, build, show, refs, impact, why, stamp, fixture", add_help=False)
    sub.add_parser("cad", help="the CAD bridge to Fusion: validate, push, pull, drift, stamp, status, workbench", add_help=False)
    sub.add_parser("envelope", help="body-envelope trial: build the conformed thigh, gates, clearance check", add_help=False)
    sub.add_parser("runs", help="list, show and compare run records; write the digest and envelope", add_help=False)
    sub.add_parser("characterize", help="a segment's characterization: --dry-run prints the geometry summary", add_help=False)
    sub.add_parser("drive", help="the actuator map: validate a drive file, write its map (adr-0035)", add_help=False)
    sub.add_parser("ui", help="the local app over the repo: home, files, search, every id a link", add_help=False)
    sub.add_parser("workbench", help="the app in a desktop window, with fy ui started and stopped by it", add_help=False)
    sub.add_parser("agents", help="the agent team: new, package, collect, verdicts, status-check, fetch", add_help=False)
    sub.add_parser("bodyplan", help="Harmonia, the body plans: validate, build, show", add_help=False)
    sub.add_parser("skeleton", help="the spine model: spine-model, spine-diff", add_help=False)
    chk = sub.add_parser("check", help="run the model checks")
    chk.add_argument("--tier", choices=("gate", "advisory"), help="only results of this tier")
    return ap


def main(argv=None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    ap = build_parser()
    # build, watch, test, run and runs hand everything after the command to the tool that owns the options
    if argv[:1] and argv[0] in ("build", "watch", "test", "run", "runs", "view", "sweep", "gait", "state", "roadmap", "thread", "envelope", "cad", "characterize", "drive", "ui", "workbench", "agents", "bodyplan", "proto", "skeleton", "look"):
        command, rest = argv[0], argv[1:]
        tier = None
    else:
        ns = ap.parse_args(argv)
        command, rest, tier = ns.command, [], ns.tier
    root = locate_root()
    if root is None:
        sys.exit(f"fy: could not find {MARKER} above {Path.cwd()} or above {HERE}; is this the freyja repo?")
    if command == "build":
        return run_build(root, rest) or 0
    if command == "watch":
        return run_watch(root, rest) or 0
    if command == "test":
        return run_tests(root, rest)
    if command == "run":
        return run_scenario(root, rest)
    if command == "runs":
        return run_runs(root, rest)
    if command == "view":
        return run_view(root, rest)
    if command == "look":
        return run_look(root, rest)
    if command == "sweep":
        return run_sweep(root, rest)
    if command == "gait":
        return run_gait(root, rest)
    if command == "state":
        return run_state(root, rest)
    if command == "roadmap":
        return run_roadmap(root, rest)
    if command == "thread":
        return run_thread(root, rest)
    if command == "envelope":
        return run_envelope(root, rest)
    if command == "cad":
        return run_cad(root, rest)
    if command == "characterize":
        return run_characterize(root, rest)
    if command == "drive":
        return run_drive(root, rest)
    if command == "ui":
        return run_ui(root, rest)
    if command == "workbench":
        return run_workbench(root, rest)
    if command == "agents":
        return run_agents(root, rest)
    if command == "bodyplan":
        return run_bodyplan(root, rest)
    if command == "proto":
        return run_proto(root, rest)
    if command == "skeleton":
        return run_skeleton(root, rest)
    return run_check(root, tier)
