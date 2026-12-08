"""`fy drive validate <joint id>` and `fy drive map <joint id>` (adr-0035 D7): validate drives/<joint id>.yaml; write data/drives/<joint id>.json."""
from __future__ import annotations

import argparse
from pathlib import Path

from . import drivefile, elements, mapper

DRIVES_DIR = "drives"
MAPS_DIR = "data/drives"


def drive_path(root, joint: str) -> Path:
    return Path(root) / DRIVES_DIR / f"{joint}.yaml"


def map_path(root, joint: str) -> Path:
    return Path(root) / MAPS_DIR / f"{joint}.json"


def build_text(root, joint: str) -> str:
    """The map's text, as `fy drive map` writes it (the rebuild test's `build`)."""
    d = drivefile.load(drive_path(root, joint), root=root)
    return mapper.render(mapper.build(d))


def main(args, default_root=None, say=print) -> int:
    ap = argparse.ArgumentParser(prog="fy drive", description=__doc__)
    ap.add_argument("action", choices=("validate", "map"))
    ap.add_argument("joint", help="a jnt. id with a drive file under drives/")
    ap.add_argument("--root", default=None, help="repo root (default: this repo)")
    ns = ap.parse_args(args)
    root = Path(ns.root or default_root)
    p = drive_path(root, ns.joint)
    if not p.is_file():
        say(f"fy drive: no drive file {p.relative_to(root).as_posix()}")
        return 2
    d = drivefile.load(p, root=root)
    if d.errors:
        for e in d.errors:
            say(f"  {e}")
        say(f"fy drive: {d.rel} is not valid ({len(d.errors)} errors)")
        return 1
    if ns.action == "validate":
        say(f"{d.rel}: valid; {len(d.specs())} elements, {len(d.doc['cases'])} cases, {len(d.read)} addresses")
        return 0
    try:
        result = mapper.build(d)
    except elements.DriveError as e:
        say(f"fy drive: {e}")
        return 1
    out = map_path(root, ns.joint)
    out.parent.mkdir(parents=True, exist_ok=True)
    with open(out, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(mapper.render(result))
    pb = result["checks"]["power_balance"]
    say(f"wrote {out.relative_to(root).as_posix()}: {sum(c['n_trials'] for c in result['cases'].values())} trials in {len(result['cases'])} cases; "
        f"power balance worst {pb['max_relative']:.3g} ({pb['at']})")
    return 0
