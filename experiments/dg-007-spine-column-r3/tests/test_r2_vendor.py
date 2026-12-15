"""The vendored copy of round 2 (package/r2) matches its manifest, and the scripts read round 2 only from there.

Each copy's sha256 must equal package/r2/MANIFEST.json. Where the source file exists in the working tree (not in a referee's export,
which carries no other goal's directory), the source must still have the recorded sha256; where it is absent that half is skipped.
Offline, no meshes, well under a second.
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
REPO = G.parents[1]
R2 = G / "package" / "r2"
MAN = json.loads((R2 / "MANIFEST.json").read_text(encoding="utf-8"))


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


@pytest.mark.parametrize("row", MAN["files"], ids=lambda r: r["copy"])
def test_copy_matches_manifest(row):
    p = G / row["copy"]
    assert p.exists(), row["copy"]
    assert sha(p) == row["sha256_copy"]
    if not row["path_repointed"]:
        assert row["sha256_copy"] == row["sha256_source"]


@pytest.mark.parametrize("row", MAN["files"], ids=lambda r: r["source"])
def test_source_unchanged_where_present(row):
    src = REPO / row["source"]
    if not src.exists():
        pytest.skip("round 2 source absent (export without other goals)")
    assert sha(src) == row["sha256_source"]


def test_manifest_covers_every_vendored_file():
    on_disk = {p.relative_to(G).as_posix() for p in R2.rglob("*") if p.is_file() and "__pycache__" not in p.parts
               and p.name not in ("MANIFEST.json", "README.md")}
    assert on_disk == {r["copy"] for r in MAN["files"]}
    assert MAN["n_files"] == len(MAN["files"]) and MAN["edited_copies"] == []


def test_no_script_reads_round2_by_path():
    """No script or test names round 2's directory in a path; only comments and provenance strings may."""
    pat = re.compile(r"""(["'])dg-006-spine-column-r2\1|/\s*["']dg-006-spine-column-r2["']""")
    for p in sorted(list((G / "package" / "scripts").glob("*.py")) + list((G / "tests").glob("*.py"))):
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            code = line.split("#", 1)[0]
            assert not pat.search(code), f"{p.name}:{i} joins round 2's directory into a path"
