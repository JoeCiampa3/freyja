"""
The suite runner behind `fy test` and `fy state` (test economy brief 1, T5 to T7): each test file runs in a process of its own, traced
(tools/testkit/trace.py), at most `workers()` at a time, longest first by its last recorded wall time; each file that ran whole leaves a record
in .fy-cache/deps.json (tools/testkit/deps.py), kept from the moment that file finishes (deps.finished), so a run stopped midway is resumed by
the next one. A process that ends without a report (killed, or out of memory) is an error and leaves its file no record.

    changed   select the files whose record does not hold on this tree and run only those (the default of `fy test`)
    all       run every file fresh, ignore every record and rewrite them all; report a TRACE HOLE where a test that a record that held
              had as passed fails now (memo 99b, F2), and write .fy-cache/last-all.json
    subset    run the given files fresh (`fy test --quick`, `--ui`) and update their records

A file's record is replaced only when the file ran whole: nothing narrowed by -k, -m, --deselect, --lf, --ff or --collect-only, and not
stopped early by -x or --maxfail. FY_NO_TRACE=1 runs the files untraced and writes no records, to measure the tracer's cost (G-B6).

Each file's process writes its pytest output to .fy-cache/run/; a file that fails has its output printed after the run.

With FY_SHARE_DIR set (tools/testkit/share.py, memo 111), `changed` first adopts any shared record that holds on this tree for a file its own
records would run, and the shared attestations that hold; after any recorded run it publishes its passing records and its attestations there.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import CACHE_DIR, _read, _write, say as console_say, tree_key, workers
from . import deps, share
from .attest import ALL_ENV
from .trace import ENV as TRACE_ENV, SHIM

RESULT_ENV = "FY_RESULT"  # read by shim/fy_result.py

LAST_ALL_FILE = "last-all.json"
LAST_ALL_SCHEMA = "fy-last-all/1"
HOLES_FILE = "trace-holes.txt"
NARROWING = ("-k", "-m", "--deselect", "-x", "--exitfirst", "--maxfail", "--lf", "--last-failed", "--ff", "--failed-first", "--sw",
             "--stepwise", "--co", "--collect-only")
COUNTED = ("passed", "failed", "error", "skipped", "xfailed", "xpassed")


def suite_files(root) -> list:
    """Every test file of the suite: tests/test_*.py and checks/test_*.py, repo-relative, sorted."""
    root = Path(root)
    return sorted(p.relative_to(root).as_posix() for d in ("tests", "checks") for p in (root / d).glob("test_*.py") if p.is_file())


def narrowed(args) -> bool:
    return any(a == n or a.startswith(n + "=") or (n == "--maxfail" and a.startswith("--maxfail")) for a in args for n in NARROWING)


def counts(outcomes) -> dict:
    out = dict.fromkeys(COUNTED, 0)
    for o in outcomes.values():
        if o in out:
            out[o] += 1
    return out


def order(files, records) -> list:
    """Longest first by the last recorded wall time, so that the longest file never starts last; a file without a record first of all,
    its length unknown."""
    return sorted(files, key=lambda f: (-float((records.get(f) or {}).get("wall", float("inf"))), f))


def with_hints(records, hints) -> dict:
    """The records to order by: this clone's own, and for a file it has none of, the wall time of a shared record (share.walls; memo 114)."""
    return {**(hints or {}), **records}


def _slug(rel: str) -> str:
    return rel.replace("/", "__")


@dataclass
class FileRun:
    rel: str
    outcomes: dict = field(default_factory=dict)
    seconds: float = 0.0
    wall: float = 0.0
    exitstatus: int = 0
    complete: bool = False
    died: bool = False  # its process ended without writing its outcomes, or with another status than it wrote: killed, or crashed
    log: Path | None = None

    @property
    def failed(self) -> bool:
        return self.lost or any(o in deps.FAILED for o in self.outcomes.values())

    @property
    def lost(self) -> bool:
        return self.died or self.exitstatus not in (0, 1, 5)


@dataclass
class Result:
    mode: str
    ran: dict = field(default_factory=dict)        # rel -> FileRun
    selected: dict = field(default_factory=dict)   # rel -> reason
    reused: dict = field(default_factory=dict)     # rel -> record
    holes: list = field(default_factory=list)      # (node id, rel)
    prior: dict = field(default_factory=dict)      # --all: rel -> the reads of a record that held before the run
    prior_passed: dict = field(default_factory=dict)  # --all: rel -> the node ids that record had as passed (memo 99b, F2)
    untraceable: list = field(default_factory=list)
    adopted: list = field(default_factory=list)    # rel: reused through a shared record (share.py)
    adopted_attestations: list = field(default_factory=list)  # outputs whose shared attestation was adopted
    wall: float = 0.0
    recorded: bool = True

    @property
    def run_counts(self) -> dict:
        c = dict.fromkeys(COUNTED, 0)
        for fr in self.ran.values():
            for k, v in counts(fr.outcomes).items():
                c[k] += v
            if fr.lost and not any(o in deps.FAILED for o in fr.outcomes.values()):
                c["error"] += 1  # a process that died without reporting a failure
        return c

    @property
    def reused_counts(self) -> dict:
        c = dict.fromkeys(COUNTED, 0)
        for rec in self.reused.values():
            for k, v in counts(rec.get("outcomes", {})).items():
                c[k] += v
        return c

    @property
    def ok(self) -> bool:
        c = self.run_counts
        return not (c["failed"] or c["error"])


class Runner:
    def __init__(self, root, say=None, jobs=None, share_dir=None):
        self.root = Path(root).resolve()
        self.share = Path(share_dir) if share_dir else share.from_env()  # None: nothing is shared
        self.say = say or console_say  # an escaping print: a console that cannot encode the log does not lose the report (T2)
        self.jobs = jobs or workers()
        self.cache = self.root / CACHE_DIR
        self.trace = os.environ.get("FY_NO_TRACE", "") not in ("1", "true", "yes")

    # ---- one file ----

    def _start(self, rel, args):
        run_dir, trace_dir = self.cache / "run", self.cache / "trace" / _slug(rel)
        run_dir.mkdir(parents=True, exist_ok=True)
        shutil.rmtree(trace_dir, ignore_errors=True)
        result = run_dir / (_slug(rel) + ".json")
        result.unlink(missing_ok=True)
        log = run_dir / (_slug(rel) + ".log")
        env = dict(os.environ)
        env["PYTHONPATH"] = SHIM + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")  # the tracer's start-up and fy_result
        if self.trace:
            trace_dir.mkdir(parents=True, exist_ok=True)
            env[TRACE_ENV] = str(trace_dir) + (os.pathsep + env[TRACE_ENV] if env.get(TRACE_ENV) else "")
        else:
            env.pop(TRACE_ENV, None)
        env[RESULT_ENV] = str(result)
        env.pop(share.ENV, None)  # the runner shares records; a test's own runner (test_testkit, test_state) must not reach the real folder
        if self.mode == "all":
            env[ALL_ENV] = "1"  # the rebuild tests build fresh, whatever their attestations say (T12)
        else:
            env.pop(ALL_ENV, None)
        cmd = [sys.executable, "-m", "pytest", "--rootdir", str(self.root), "-c", str(self.root / "pytest.ini"), "-q", "-rfE",
               "-p", "no:cacheprovider", "-p", "fy_result", *args, str(self.root / rel)]
        out = open(log, "w", encoding="utf-8", errors="replace")
        proc = subprocess.Popen(cmd, cwd=self.root, env=env, stdout=out, stderr=subprocess.STDOUT)
        return proc, out, time.monotonic(), result, log, trace_dir

    def _finish(self, rel, proc, out, t0, result, log, trace_dir, keep, ctx):
        out.close()
        fr = FileRun(rel=rel, wall=time.monotonic() - t0, exitstatus=proc.returncode, log=log)
        data = _read_json(result)
        # The status alone does not tell: taskkill ends a process with 1, pytest's own status for failed tests (memo 119 finding 3).
        fr.died = not data or data.get("exitstatus") != proc.returncode
        if data:
            fr.outcomes, fr.seconds = data.get("outcomes", {}), float(data.get("seconds", 0.0))
            fr.complete = not fr.died and not data.get("stopped") and not data.get("narrowed") and data.get("exitstatus") in (0, 1, 5)
        if keep and fr.complete and self.trace:
            raw = deps.collect(trace_dir)
            ctx["records"][rel] = deps.record(self.root, raw, rel, ctx["hasher"], ctx["base"], ctx["env"], fr.outcomes, fr.seconds, fr.wall)
            deps.finished(self.root, rel, ctx["records"][rel])
            self._publish(rel, ctx["records"][rel])
        elif keep and fr.lost and self.trace:  # an earlier pass must not stand for a file that did not finish
            ctx["records"].pop(rel, None)
            deps.finished(self.root, rel, None)
        shutil.rmtree(trace_dir, ignore_errors=True)
        return fr

    def _publish(self, rel, rec):
        """Share one record as its file finishes: another session reuses it, and so does this one after its container is replaced."""
        if self.share:
            try:
                share.publish_record(self.share, rel, rec)
            except OSError:
                pass  # the run's end publishes again and says why it fails

    def _run(self, files, args, records, keep):
        hasher = deps.Hasher(self.root)
        ctx = {"records": records, "hasher": hasher, "base": deps.base_key(self.root, hasher), "env": deps.env_key()}
        hints = share.walls(self.share, [f for f in files if f not in records]) if self.share else {}
        queue, running, done = order(files, with_hints(records, hints)), {}, {}
        try:
            while queue or running:
                while queue and len(running) < self.jobs:
                    rel = queue.pop(0)
                    running[rel] = self._start(rel, args)
                time.sleep(0.05)
                for rel in [r for r, st in running.items() if st[0].poll() is not None]:
                    fr = self._finish(rel, *running.pop(rel), keep, ctx)
                    done[rel] = fr
                    c = counts(fr.outcomes)
                    parts = [f"{c[k]} {k}" for k in COUNTED if c[k]]
                    if fr.lost:
                        parts.append(f"ended without a report (exit {fr.exitstatus})")
                    parts = parts or ["no tests"]
                    self.say(f"{'FAIL' if fr.failed else 'ok':4} {rel}  {', '.join(parts)}  ({fr.wall:.1f} s)")
        except KeyboardInterrupt:
            for proc, out, *_ in running.values():
                proc.kill()
                out.close()
            raise
        finally:
            hasher.save()
        return done

    # ---- the modes ----

    def run(self, mode="changed", files=None, args=()) -> Result:
        t0 = time.monotonic()
        self.mode = mode
        args = list(args)
        keep = not narrowed(args)
        res = Result(mode=mode, recorded=keep and self.trace)
        self.cache.mkdir(exist_ok=True)  # every run's processes find it there: a fresh clone's first selection must see what a record probed
        shallow = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=self.root, capture_output=True, text=True).stdout.strip()
        if shallow == "true":
            self.say("testkit: this clone is shallow: tests that read the history (a memo's first commit) differ in one; "
                     "`git fetch --unshallow` once (memo 111)")
        if self.share and not self.share.parent.is_dir():
            self.say(f"testkit: not shared: {self.share.parent} does not exist ({share.ENV})")
            self.share = None
        records = deps.load(self.root)
        everything = suite_files(self.root)
        if mode == "subset":
            todo = list(files or [])
            res.selected = {f: "named by the subset" for f in todo}
        elif mode == "all":
            # trace-holes.txt describes the latest --all only: removed as one starts, written again only if it finds a hole (memo 99b
            # finding 1 and decision 2, memo 116).
            (self.cache / HOLES_FILE).unlink(missing_ok=True)
            todo = everything
            tree = deps.Tree(self.root)
            held = {f for f in everything if deps.reason(f, records.get(f), tree) is None}
            tree.hasher.save()
            res.prior = {f: sorted(records[f].get("reads", {})) for f in held}  # what --changed would have reused, and on what
            # Only a test the held record has as passed can be a hole: one it has skipped (an all_only test outside --all) or does not have
            # at all was never reported as passing on these inputs (memo 99 finding 2; Joe's ruling F2, memo 99b).
            res.prior_passed = {f: {n for n, o in records[f].get("outcomes", {}).items() if o == "passed"} for f in held}
            res.selected = {f: "--all" for f in todo}
        else:
            tree = deps.Tree(self.root)
            res.selected = deps.select(self.root, everything, records, tree)
            if self.share and keep and self.trace:
                # attestations first: a test file's record keys the attestation files it read, so they must be in place before it is checked
                res.adopted_attestations = share.adopt_attestations(self.root, self.share) if res.selected else []
                for f in sorted(res.selected):
                    rec = share.adopt(self.share, f, tree)
                    if rec is not None:
                        records[f] = rec
                        res.adopted.append(f)
                        del res.selected[f]
                tree.hasher.save()
            todo = [f for f in everything if f in res.selected]
            for f in everything:
                if f not in res.selected:
                    res.reused[f] = records[f]
        if mode == "changed":
            if self.share and keep and self.trace:
                n_att = len(res.adopted_attestations)
                self.say(f"testkit: {len(res.adopted)} files adopted from the shared records ({share.ENV}, {share.tag()}); "
                         f"{n_att} attestations adopted")
            for f in todo:
                self.say(f"run   {f}: {res.selected[f]}")
            n_tests = sum(len(r.get("outcomes", {})) for r in res.reused.values())
            saved = sum(float(r.get("seconds", 0.0)) for r in res.reused.values())
            self.say(f"testkit: {len(res.reused)} files, {n_tests} tests reused: passed on identical inputs (saves {saved:.0f} s); "
                     f"{len(todo)} files to run")
        if not keep:
            self.say("testkit: the run is narrowed (-k, -m, --deselect, -x, --maxfail, --lf, --ff or --collect-only), so no record is written")
        elif not self.trace:
            self.say("testkit: FY_NO_TRACE is set, so the files run untraced and no record is written")
        res.ran = self._run(todo, args, records, keep) if todo else {}
        if mode == "all":
            for f in [f for f in records if f not in everything]:
                del records[f]
            for rel, fr in sorted(res.ran.items()):
                passed = res.prior_passed.get(rel, set())
                for nodeid, o in sorted(fr.outcomes.items()):
                    if o in deps.FAILED and nodeid in passed:
                        res.holes.append((nodeid, rel))
        if keep and self.trace:
            for f in [f for f in records if f not in everything]:
                del records[f]
            deps.save(self.root, records)
            if self.share:
                try:
                    share.publish_records(self.share, records)
                    share.publish_attestations(self.root, self.share)
                except OSError as e:  # the shared folder is a convenience: losing it never fails a run
                    self.say(f"testkit: publishing to {self.share} failed: {e}")
        res.untraceable = sorted(f for f, r in records.items() if r.get("untraceable"))
        res.wall = time.monotonic() - t0
        if mode == "all" and keep and self.trace:
            self._write_last_all(res, records)
        self._report(res, records)
        return res

    def _write_last_all(self, res, records):
        head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=self.root, capture_output=True, text=True).stdout.strip()
        outcomes = {n: o for fr in res.ran.values() for n, o in fr.outcomes.items()}
        _write(self.cache / LAST_ALL_FILE, {"schema": LAST_ALL_SCHEMA, "head": head, "tree_key": tree_key(self.root),
                                             "outcomes": dict(sorted(outcomes.items()))})

    def _report(self, res, records):
        # Everything the report keeps on disk is written before the first console line, so a console that fails loses nothing but its own
        # output (pipeline guards brief 1, T2; the records and last-all.json are written by run() before this).
        if res.holes:
            lines = []
            for nodeid, rel in res.holes:
                lines.append(f"TRACE HOLE {nodeid}: its file's record held on this tree and recorded it passed; reads of that record:")
                lines += [f"    {k}" for k in res.prior.get(rel, [])]
            (self.cache / HOLES_FILE).write_text("\n".join(lines) + "\n", encoding="utf-8")
        failed = [fr for _, fr in sorted(res.ran.items()) if fr.failed]
        for fr in failed:
            self.say("")
            self.say(f"==== {fr.rel} (exit {fr.exitstatus}); output in {Path(fr.log).relative_to(self.root).as_posix()} ====")
            text = Path(fr.log).read_text(encoding="utf-8", errors="replace") if fr.log and Path(fr.log).exists() else ""
            lines = text.splitlines()
            for line in lines[-200:] if len(lines) > 200 else lines:
                self.say(line)
        for nodeid, rel in res.holes:
            self.say(f"TRACE HOLE {nodeid} (the record's reads are in {CACHE_DIR}/{HOLES_FILE})")
        for fr in failed:
            for nodeid, o in sorted(fr.outcomes.items()):
                if o in deps.FAILED:
                    self.say(f"FAILED {nodeid}")
            if fr.lost:
                self.say(f"FAILED {fr.rel}: its process ended without a report (exit {fr.exitstatus})")
        c, r = res.run_counts, res.reused_counts
        parts = [f"{c[k]} {k}" for k in COUNTED if c[k]] or ["nothing run"]
        reused = f"; reused {sum(r.values())} tests in {len(res.reused)} files" if res.reused else ""
        self.say(f"==== {', '.join(parts)} in {len(res.ran)} files{reused}; {res.wall:.1f} s ({self.jobs} at a time) ====")


def _read_json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def last_all(root):
    return _read(Path(root) / CACHE_DIR / LAST_ALL_FILE, LAST_ALL_SCHEMA)
