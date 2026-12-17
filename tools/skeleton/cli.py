"""
`fy skeleton` commands (tools/fy only dispatches here). Every command takes --root DIR (default: the repo root).

    spine-model [--check]    write data/skeleton/spine_model.json (spine-model brief 1, T1: the levels, the vertebrae, the human's and the
                             machine's joints and ranges, the solver's inputs), then data/skeleton/spine_skin.json (T2: the body
                             skin's spine split, tools/envelope/skin.py); both read gitignored fitted meshes. --check writes nothing
                             and exits 1 naming the inputs that moved or are absent
    spine-diff [--check]     write data/skeleton/spine_diff.json (T4: the pose table, human against machine: per-level angles, the skin
                             difference per region, chest top, T8/9 spinous step, bone overlaps and the 6905 twist housing's
                             clearances); reads the gitignored fitted meshes and round 3's twist_fit read-only
"""
from __future__ import annotations

import argparse
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def _parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="fy skeleton", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--root", help="a repo-shaped directory (default: the repo root)")
    common.add_argument("--check", action="store_true", help="write nothing; exit 1 when the file is stale, missing or cannot be checked")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("spine-model", parents=[common], help="the spine model")
    sub.add_parser("spine-diff", parents=[common], help="the pose table: human against machine")
    return ap


def main(argv=None, default_root=None, out=print) -> int:
    args = _parser().parse_args(argv)
    root = Path(args.root) if args.root else Path(default_root or REPO)
    if args.command == "spine-model":
        from . import spine_model
        code = spine_model.run(root, check=args.check, out=out)
        if code and not args.check:
            return code
        import sys
        if str(root / "tools") not in sys.path:
            sys.path.insert(0, str(root / "tools"))
        from envelope import skin
        return max(code, skin.run_spine(root, check=args.check, out=out))
    if args.command == "spine-diff":
        from . import spine_diff
        return spine_diff.run(root, check=args.check, out=out)
    return 2
