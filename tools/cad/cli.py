"""
`fy cad` commands (tools/fy only dispatches here). Every command takes --root DIR (default: the repo root).

    validate [<part id>]                   the binding against its schema and the bound document's parameters against the binding; exit 1 on a problem
    push <part id>                         set the inherited parameters from their addresses by expression; on a failed regeneration roll back and exit 1
    pull <part id> [--segment NAME]        read parameters, mass properties and exports; write the sidecar, the STL and the generated component registry
    drift <part id>                        inherited values in Fusion against the current addresses; exit 1 on drift. Reads only
    stamp <part id> [--note TEXT] [--by NAME]   stamp the part's work item for the addresses it consumed; refuses on drift, an unhealthy timeline, stale hashes or active work on an unsourced load case
    status                                 one line per binding: revision, document version, drift, timeline, work status (from the sidecar and thread/graph.json)
    workbench [--check]                    regenerate cad/workbench/params.json and PARAMS.md from workbench.yaml (every point checked against the model);
                                           --check writes nothing and exits 1 when they are stale. Needs no Fusion: the Freyja Workbench add-in applies the file
    bench [--dry-run]                      build the L4/5 bench layout (data/spine_bench/l45_layout.json) into a new, unsaved Fusion document for Joe to save
                                           as "Freyja L45 Bench" (spine pivot CAD brief 1, T2); writes the bench-frame bone meshes first. --dry-run builds
                                           the plan and the meshes and talks to no Fusion

Fusion must be running with its MCP server (port FUSION_MCP_PORT, default 27182) and the bound document active (`bench` opens its own new one). Nothing
here saves a document.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import binding as cb
from . import ops, transport
from . import spine_bench as sb
from . import workbench as wb

REPO = Path(__file__).resolve().parents[2]


def build_parser() -> argparse.ArgumentParser:
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", default=None, help="the repo root (default: this repo)")
    p = argparse.ArgumentParser(prog="fy cad", description="the CAD bridge", parents=[common])
    sub = p.add_subparsers(dest="command", required=True)
    sub.add_parser("validate", parents=[common]).add_argument("part", nargs="?")
    sub.add_parser("push", parents=[common]).add_argument("part")
    sp = sub.add_parser("pull", parents=[common])
    sp.add_argument("part")
    sp.add_argument("--segment", default=None, help="the envelope segment name when the part has no thread record")
    sub.add_parser("drift", parents=[common]).add_argument("part")
    sp = sub.add_parser("stamp", parents=[common])
    sp.add_argument("part")
    sp.add_argument("--note", default="")
    sp.add_argument("--by", default=None)
    sub.add_parser("status", parents=[common])
    sub.add_parser("workbench", parents=[common]).add_argument("--check", action="store_true", help="write nothing; exit 1 when the generated files are stale")
    sub.add_parser("bench", parents=[common]).add_argument("--dry-run", action="store_true", help="the plan and the meshes only; no Fusion")
    return p


class _Lazy:
    """The thread's resolver and the Fusion session are built on first use, so a command that needs neither (status) pays for neither."""

    def __init__(self, root):
        self.root, self._resolve, self._session = root, None, None

    def resolve(self, address):
        if self._resolve is None:
            self._resolve = cb.thread_resolver(self.root)
        return self._resolve(address)

    def bridge(self, verb, **args):
        if self._session is None:
            self._session = transport.Session().open()
        return transport.call(verb, args, session=self._session)


def make_context(root, say=print) -> ops.Context:
    lazy = _Lazy(Path(root))
    return ops.Context(Path(root), lazy.resolve, lazy.bridge, say)


def main(argv=None, default_root=None, say=print, context=None) -> int:
    args = build_parser().parse_args(argv)
    root = Path(args.root) if args.root else Path(default_root or REPO)
    ctx = context or make_context(root, say)
    try:
        return COMMANDS[args.command](args, ctx, say)
    except (ops.Refused, cb.BindingError, transport.FusionError, wb.WorkbenchError) as e:
        say(f"fy cad {args.command}: refused: {e}")
        return 1


def cmd_validate(args, ctx, say) -> int:
    bad = 0
    for part in ([args.part] if args.part else ops.parts(ctx.root)):
        problems = ops.validate(ctx, part)
        say(f"{part}: " + ("ok" if not problems else f"{len(problems)} problem(s)"))
        for pr in problems:
            say(f"  - {pr}")
        bad += bool(problems)
    return 1 if bad else 0


def cmd_push(args, ctx, say) -> int:
    r = ops.push(ctx, args.part)
    if r["ok"]:
        say(f"{args.part}: pushed " + ", ".join(f"{x['name']} = {x['expression']}" for x in r["rows"]))
        say(f"{args.part}: saved as version {r['version']}" if r["saved"] and r["version"] is not None else f"{args.part}: {r['save_note']}" if r["saved"] else f"{args.part}: not saved: {r['save_skipped']}")
        return 0
    why = r.get("refused") or r.get("errors") or r.get("failed_features")
    say(f"{args.part}: push failed: {why}; failed features {r.get('failed_features')}; rolled back {r.get('rolled_back')}"
        f" (expressions restored exactly: {r.get('rollback', {}).get('equal')})")
    return 1


def cmd_pull(args, ctx, say) -> int:
    doc = ops.pull(ctx, args.part, args.segment)
    stl = doc["exports"]["stl"]
    say(f"{args.part}: pulled doc v{doc['document']['version']}; mass {doc['mass_properties']['mass_kg']:.6f} kg; stl {stl['triangles']} triangles, chord bound {stl['chord_bound_mm']:.4f} mm"
        f" (guarantee {stl['chord_guarantee']}); drift {len(doc['drift'])}")
    if doc["document"]["unsaved_changes"]:
        say(f"{args.part}: UNSAVED: the document has unsaved changes, so this pull does not describe doc v{doc['document']['version']} and `stamp` will refuse; save it and pull again")
    return 0


def cmd_drift(args, ctx, say) -> int:
    d = ops.drift_of(ctx, args.part)
    for x in d:
        say(f"{args.part}: DRIFT {x['name']}: Fusion {x['fusion_value']:.9g}, {x['address']} gives {x['address_value']:.9g}")
    if not d:
        say(f"{args.part}: no drift")
    return 1 if d else 0


def cmd_stamp(args, ctx, say) -> int:
    path = ops.stamp(ctx, args.part, note=args.note, by=args.by)
    say(f"{args.part}: stamped {path.relative_to(ctx.root).as_posix()}")
    for line in ops.stamp_warnings(ctx, args.part):
        say(line)
    return 0


def cmd_status(args, ctx, say) -> int:
    for line in ops.status(ctx):
        say(line)
    return 0


def cmd_workbench(args, ctx, say) -> int:
    if args.check:
        bad = wb.stale(ctx.root)
        say("workbench: " + ("fresh" if not bad else "STALE: " + ", ".join(bad) + "; run `fy cad workbench`"))
        return 1 if bad else 0
    changed = wb.write(ctx.root)
    out = json.loads((ctx.root / wb.PARAMS).read_text(encoding="utf-8"))
    worst = max((c["max_abs_error_mm"] for c in out["point_checks"]), default=0.0)
    say(f"workbench: {len(out['parameters'])} parameters for {out['document']!r}, {len(out['point_checks'])} points within {worst:.3g} mm of the model; "
        + ", ".join(f"{k} {'written' if v else 'unchanged'}" for k, v in changed.items()))
    return 0


def bench_build(root, scratch=False, session=None) -> dict:
    """Write the meshes, open a new document in Fusion and build the plan into it, unsaved. Returns the builder's summary."""
    plan = sb.plan(root)
    meshes = sb.write_meshes(root)
    plan["mesh_paths"] = [(Path(root) / p).resolve().as_posix() for p, _ in meshes]
    s = session or transport.Session().open()
    opened = transport.call("new_document", {}, session=s, module="spine_bench_builder")
    out = transport.call("build", {"plan": plan, "scratch": scratch}, session=s, module="spine_bench_builder")
    out["opened"] = opened["name"]
    return out


def cmd_bench(args, ctx, say) -> int:
    if args.dry_run:
        plan = sb.plan(ctx.root)
        meshes = sb.write_meshes(ctx.root)
        say(f"bench: {len(plan['parameters'])} parameters, {len(plan['sketches'])} sketches, "
            f"{sum(len(s['points']) for s in plan['sketches'])} points; meshes " + ", ".join(p for p, _ in meshes) + f" (lumbar sha256:{meshes[0][1]})")
        return 0
    out = bench_build(ctx.root)
    say(f"bench: built {out['parameters']} parameters, {out['sketches']} sketches, {out['points']} points, {out['dimensions']} dimensions, "
        f"{len(out['meshes'])} meshes into {out['document']!r} (unsaved); worst point {out['worst_point_error_mm']:.2g} mm; unhealthy features {out['unhealthy']}")
    for pr in out["problems"]:
        say(f"  - {pr}")
    say("bench: save it yourself as 'Freyja L45 Bench' (cad/spine_bench/README.md); nothing here saves it")
    return 1 if out["problems"] or out["unhealthy"] else 0


COMMANDS = {"validate": cmd_validate, "push": cmd_push, "pull": cmd_pull, "drift": cmd_drift, "stamp": cmd_stamp, "status": cmd_status,
            "workbench": cmd_workbench, "bench": cmd_bench}

if __name__ == "__main__":
    sys.exit(main())
