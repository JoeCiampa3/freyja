"""
`fy bodyplan` commands, Harmonia (tools/fy only dispatches here). Every command takes --root DIR (default: the repo root).

    validate [--json]        the schemas and the four rules; every problem names its file and key; exit 1 on any problem
    build                    validate, then join the fit-outs and splits into body plans, screen them (level 0) and write
                             bodyplan/derived/level0.json and bodyplan/STATUS.md; on a problem or a max_plans stop the files say so and the
                             exit is 1
    show <id> [--json]       a body plan's segment tables (bp. id, or a unique part of one), or a fit-out's or split's definition and
                             the body plans that use it; read from the committed level0.json
    place [--segment SEG] [--probe N | --levers N] | --board
                             level 1 (body plans brief 2, tools/placement): place the parts of every distinct segment content that has no
                             run file in bodyplan/placements/ (needs the envelope cache), then write bodyplan/derived/level1.json and
                             bodyplan/PLACEMENT.md; --probe N runs the variants of each segment's N best contents (a proposed shape alone, a
                             guess 20 % smaller, a part left out) and --levers N asks the levers of docs/levers.md of them; --board only rewrites the board from the committed runs
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import load as ld
from . import validate as vd

REPO = Path(__file__).resolve().parents[2]


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="fy bodyplan", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", help="a repo-shaped directory containing bodyplan/ (default: the repo root)")
    sub = ap.add_subparsers(dest="command", required=True)
    v = sub.add_parser("validate", parents=[common], help="check the authored files")
    v.add_argument("--json", action="store_true")
    sub.add_parser("build", parents=[common], help="write bodyplan/derived/level0.json and bodyplan/STATUS.md")
    s = sub.add_parser("show", parents=[common], help="one body plan, fit-out or split")
    s.add_argument("query")
    s.add_argument("--json", action="store_true")
    p = sub.add_parser("place", parents=[common], help="level 1: put each segment's parts in its real shape")
    p.add_argument("--segment", help="only this segment, as seg.thorax")
    p.add_argument("--probe", type=int, default=0, metavar="N", help="run the variants of each segment's N best contents")
    p.add_argument("--levers", type=int, default=0, metavar="N", help="ask the levers of each segment's N best contents that do not fit")
    p.add_argument("--board", action="store_true", help="only rewrite the board from the committed runs")
    return ap


def main(argv=None, default_root=None) -> int:
    args = _parser().parse_args(argv)
    root = Path(args.root) if args.root else Path(default_root or REPO)
    if args.command == "validate":
        probs = vd.validate(ld.load(root))
        if args.json:
            print(json.dumps([p.__dict__ for p in probs], indent=1))
        else:
            for p in probs:
                print(p)
            print(f"fy bodyplan validate: {len(probs)} problem{'s' if len(probs) != 1 else ''}")
        return 1 if probs else 0
    if args.command == "build":
        from . import level0
        return level0.build_cli(root)
    if args.command == "show":
        from . import render
        return render.show_cli(root, args.query, args.json)
    if args.command == "place":
        from placement import runs             # a library of its own: this one reads no envelope cache (CONVENTIONS section 2)
        return runs.place_cli(root, args.segment, args.board, args.probe, args.levers)
    return 2


if __name__ == "__main__":
    sys.exit(main())
