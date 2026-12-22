"""Copy the files this package reads from other goals and from the repo into package/inputs, with a manifest of sha256 values.

Run once from a full repo tree; every other script reads only package/inputs, so the package runs where the other trees are absent.
Entry point: python package/scripts/vendor.py [--check]
"""
from __future__ import annotations

import hashlib
import json
import shutil
import sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
REPO = PKG.parents[2]
INP = PKG / "inputs"
R3 = "experiments/dg-007-spine-column-r3/package"

# source (repo-relative) -> destination under package/inputs. Round 2's files keep round 2's layout so spinelib's own paths resolve.
COPIES = {
    f"{R3}/r2/package/scripts/spinelib.py": "r2/package/scripts/spinelib.py",
    f"{R3}/r2/package/data/targets.json": "r2/package/data/targets.json",
    f"{R3}/r2/package/data/levels.json": "r2/package/data/levels.json",
    f"{R3}/r2/inputs/spine_articulation.json": "r2/inputs/spine_articulation.json",
    f"{R3}/data/lead_column.json": "r3/lead_column.json",
    "sim/benchmarks/spine_articulation.json": "sim/spine_articulation.json",
    "sim/benchmarks/spine_gait_signed.json": "sim/spine_gait_signed.json",
    "data/maker-extracts/spine-r4/cable.md": "maker/cable.md",
    "data/maker-extracts/spine-r4/bearings.md": "maker/bearings.md",
    "data/maker-extracts/spine-r4/shaft.md": "maker/shaft.md",
}
# small extracts of large round 3 files: (source, json pointer list) -> destination
EXTRACTS = {
    "r3/levers.json": (f"{R3}/data/detail.json", lambda d: {"rows": [{k: r[k] for k in ("level", "back_new_mm", "front_new_mm", "side_mm", "pivot_ap_mm")}
                                                                     for r in d["levers"]["layout"]["rows"]]}),
    "r3/twist_drive.json": (f"{R3}/data/twist_choice.json", lambda d: {"drive": {k: v for k, v in d["recommended"]["drive"].items() if k != "sheaf"}}),
    "r3/twist_t89.json": (f"{R3}/data/twist_design.json", lambda d: {k: d["levels"]["T8/9"][k] for k in ("axis_dir", "axis_point_mm", "loads", "loads_unfactored", "range_each_way_deg", "stop_deg")}),
}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(check: bool) -> int:
    man = {"copies": {}, "extracts": {}}
    bad = []
    for src, dst in COPIES.items():
        s, d = REPO / src, INP / dst
        if not check:
            d.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(s, d)
        man["copies"][dst] = {"source": src, "sha256": sha(d)}
        if s.exists() and sha(s) != sha(d):
            bad.append(dst)
    for dst, (src, fn) in EXTRACTS.items():
        s, d = REPO / src, INP / dst
        if not check:
            d.parent.mkdir(parents=True, exist_ok=True)
            d.write_text(json.dumps(fn(json.loads(s.read_text(encoding="utf-8"))), indent=1, sort_keys=True) + "\n", encoding="utf-8")
        man["extracts"][dst] = {"source": src, "source_sha256": sha(s) if s.exists() else None, "sha256": sha(d)}
        if s.exists() and json.loads(d.read_text(encoding="utf-8")) != json.loads(json.dumps(fn(json.loads(s.read_text(encoding="utf-8"))))):
            bad.append(dst)
    mp = INP / "MANIFEST.json"
    if check:
        old = json.loads(mp.read_text(encoding="utf-8"))
        for grp in ("copies", "extracts"):
            for k, v in man[grp].items():
                if old[grp].get(k, {}).get("sha256") != v["sha256"]:
                    bad.append(k)
        print("vendor check:", "ok" if not bad else f"MISMATCH {sorted(set(bad))}")
        return 1 if bad else 0
    mp.write_text(json.dumps(man, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(f"vendored {len(COPIES)} copies and {len(EXTRACTS)} extracts into {INP.relative_to(REPO)}")
    return 0


if __name__ == "__main__":
    sys.exit(main("--check" in sys.argv))
