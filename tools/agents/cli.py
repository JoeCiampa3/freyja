"""fy agents: the agent team's commands (agent team brief 2, T5).

    fy agents new <goal-id> [--branch]          the goal's files under experiments/<id>/ from its ticket; --branch first creates and
                                                switches to exp/daedalus-<id>
    fy agents package <goal-id> [--plant] [--round N] [--scratch DIR] [--include PATH ...]
                                                Athena's scratch copy, manifest and prompt; prints the prompt, commits nothing
    fy agents collect <goal-id> --round N       copy Athena's review-N.md from the scratch copy onto the branch, unedited
    fy agents verdicts <goal-id> [--json]       stable | cap | budget | continue, from the reviews, the ticket and status.json
    fy agents status-check <goal-id>            validate experiments/<id>/status.json; exit 1 on a problem
    fy agents fetch                             fetch the goal and audit branches from origin into their remote-tracking refs and say
                                                which changed (brief 2, T8): the only command that fetches; the app's Agents tab reads
                                                the refs as they are
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

from . import layout, package, status, ticket, verdicts

FETCH_REFSPECS = ("+refs/heads/exp/daedalus-*:refs/remotes/origin/exp/daedalus-*", "+refs/heads/audit/*:refs/remotes/origin/audit/*")
FETCH_PATTERNS = ("refs/remotes/origin/exp/daedalus-*", "refs/remotes/origin/audit/*")


def find_root(start) -> Path | None:
    start = Path(start).resolve()
    for d in (start, *start.parents):
        if (d / "CONVENTIONS.md").is_file():
            return d
    return None


def _agent_refs(root) -> dict:
    out = subprocess.run(["git", "for-each-ref", "--format=%(refname) %(objectname)", *FETCH_PATTERNS], cwd=root, capture_output=True,
                         text=True, check=True).stdout
    return dict(line.split(" ", 1) for line in out.splitlines())


def fetch(root) -> int:
    """git fetch origin with the goal and audit refspecs only, then one line per ref: new, updated (old..new), unchanged; and a ref that
    is still here but no longer on origin is left as it is (no prune) and said so by git's own output, which passes through."""
    before = _agent_refs(root)
    r = subprocess.run(["git", "fetch", "origin", *FETCH_REFSPECS], cwd=root, capture_output=True, text=True)
    for line in (r.stderr or "").splitlines():
        print(f"git: {line}")
    if r.returncode != 0:
        print(f"fy agents fetch: git fetch exited {r.returncode}", file=sys.stderr)
        return 1
    after = _agent_refs(root)
    n = {"new": 0, "updated": 0, "unchanged": 0}
    for ref in sorted(after):
        branch = ref[len("refs/remotes/origin/"):]
        if ref not in before:
            print(f"new {branch} {after[ref][:9]}")
            n["new"] += 1
        elif before[ref] != after[ref]:
            print(f"updated {branch} {before[ref][:9]}..{after[ref][:9]}")
            n["updated"] += 1
        else:
            print(f"unchanged {branch}")
            n["unchanged"] += 1
    print(f"fy agents fetch: {n['new']} new, {n['updated']} updated, {n['unchanged']} unchanged")
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="fy agents", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("fetch").add_argument("--root", default=None)
    for name in ("new", "package", "collect", "verdicts", "status-check"):
        p = sub.add_parser(name)
        p.add_argument("goal")
        p.add_argument("--root", default=None)
        if name == "new":
            p.add_argument("--branch", action="store_true")
        if name == "package":
            p.add_argument("--plant", action="store_true")
            p.add_argument("--round", type=int, default=None)
            p.add_argument("--scratch", default=None)
            p.add_argument("--include", action="append", default=[])
        if name == "collect":
            p.add_argument("--round", type=int, required=True)
            p.add_argument("--scratch", default=None)
        if name == "verdicts":
            p.add_argument("--json", action="store_true")
    return ap


def main(argv=None, default_root=None) -> int:
    ns = build_parser().parse_args(argv)
    root = Path(ns.root) if ns.root else (default_root or find_root(Path.cwd()))
    if root is None:
        print("fy agents: no repo root", file=sys.stderr)
        return 2
    if ns.cmd == "fetch":
        return fetch(root)
    try:
        if ns.cmd == "new":
            if ns.branch:
                subprocess.run(["git", "switch", "-c", f"exp/daedalus-{ns.goal}"], cwd=root, check=True)
            commit = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, capture_output=True, text=True, check=True).stdout.strip()
            made = layout.new(root, ns.goal, commit)
            print(f"fy agents new: {len(made)} files under experiments/{ns.goal}/")
            return 0
        if ns.cmd == "package":
            res = package.build(root, ns.goal, scratch=ns.scratch, round_no=ns.round, plant=ns.plant, include=ns.include)
            m = res.manifest
            print(f"# fy agents package: round {m['round']}, commit {m['commit'][:12]}, scratch {m['scratch']}, {m['tree']['files']} files, "
                  f"{len(m['excluded'])} excluded, {len(m['goal_files'])} goal files{', planted' if m['planted'] else ''}; "
                  f"prompt and manifest written to experiments/{ns.goal}/reviews/. Pass everything below this line verbatim.",
                  file=sys.stderr)
            sys.stdout.write(res.prompt)
            return 0
        if ns.cmd == "collect":
            dest = package.collect(root, ns.goal, ns.round, scratch=ns.scratch)
            print(f"fy agents collect: {dest.relative_to(Path(root).resolve()).as_posix()}")
            return 0
        if ns.cmd == "verdicts":
            t = ticket.load(root, ns.goal)
            sp = status.path(root, ns.goal)
            clock = verdicts.review_clock(json.loads(sp.read_text(encoding="utf-8"))) if sp.is_file() else None
            r = verdicts.decide(Path(root) / "experiments" / ns.goal, cap=t["budget"]["rounds"], clock_minutes=clock,
                                budget_minutes=float(t["budget"]["p2p3_minutes"]))
            if ns.json:
                print(json.dumps(r, indent=2))
            else:
                print("\n".join(verdicts.format_result(r)))
            return 0
        if ns.cmd == "status-check":
            problems = status.check(root, ns.goal)
            for p in problems:
                print(p)
            print(f"status-check {ns.goal}: " + ("ok" if not problems else f"{len(problems)} problem(s)"))
            return 1 if problems else 0
    except (package.PackageError, verdicts.VerdictError, ticket.TicketError, layout.LayoutError) as e:
        print(f"fy agents {ns.cmd}: {e}", file=sys.stderr)
        return 1
    return 2
