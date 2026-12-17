"""Write package/r2/MANIFEST.json: every vendored round 2 file, its source path in the repo, and the sha256 of the source and of the copy.

The copies under package/r2/ are byte-for-byte copies of round 2's pinned package (experiments/dg-006-spine-column-r2), kept so this
package runs where round 2 is absent (the referee's export). No copy is edited (package/r2/README.md), so the two hashes are equal
for every file. Run from anywhere: python package/scripts/r2_manifest.py. It needs the source tree (it refuses to write a manifest it
cannot check against the sources); tests/test_r2_vendor.py checks the manifest in either case.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import r2path  # noqa: E402

REPO = r2path.G.parents[1]
SRC_ROOT = REPO / r2path.SOURCE


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main():
    files = sorted(p for p in r2path.R2.rglob("*") if p.is_file() and "__pycache__" not in p.parts
                   and p.name not in ("MANIFEST.json", "README.md"))
    rows = []
    for p in files:
        rel = p.relative_to(r2path.R2).as_posix()
        src = SRC_ROOT / rel
        if not src.exists():
            raise SystemExit(f"source missing for {rel}: {src.relative_to(REPO).as_posix()} (run where round 2 is present)")
        s, c = sha(src), sha(p)
        rows.append({"copy": f"package/r2/{rel}", "source": f"{r2path.SOURCE}/{rel}", "sha256_source": s, "sha256_copy": c,
                     "identical": s == c, "path_repointed": False})
    out = {"schema": "dg-007-r2-manifest/1",
           "what": ("round 2's pinned package files that this package's scripts and tests import or read at run time, copied byte for byte "
                    "(found by grepping the scripts and by an open-file trace of every entry point and the tests)"),
           "source_root": r2path.SOURCE, "copy_root": "package/r2", "layout": "round 2's own: package/r2/package/{scripts,data}, package/r2/inputs",
           "edited_copies": [], "files": rows, "n_files": len(rows)}
    (r2path.R2 / "MANIFEST.json").write_text(json.dumps(out, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote package/r2/MANIFEST.json: {len(rows)} files, all identical: {all(r['identical'] for r in rows)}")


if __name__ == "__main__":
    main()
