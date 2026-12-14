"""
The files the thread build reads, and the guard the pre-commit hook makes of them (pipeline guards brief 1, T3; memo 91 finding 4).

The hook builds the thread from the working tree and stages its outputs. A commit made with an input of that build modified and not
staged therefore carries generated outputs that disagree with the inputs it commits. `fy thread index-check` lists the files the build
reads that have unstaged changes (the working tree differs from the index) or that git does not track yet (and does not ignore), and exits 1 naming them when there are any: the hook calls it first and refuses the commit.

The read set is a superset on purpose, since a refusal that misses a file is the defect and one that names an extra file only costs a
`git add`: the directories the build loads whole (records, stamps, decisions, the roadmap nodes it scans for references), the single
files it loads (snapshot, model, hinge polarity, `pre_processor`), and every file an address anywhere in a record, a stamp or a build
source names. Generated outputs are not inputs.
"""
from __future__ import annotations

import subprocess
from pathlib import Path

from . import addr, build
from . import store as st

FIXED_DIRS = (st.RECORDS_DIR, st.STAMPS_DIR, st.DECISIONS_DIR, st.REQUIREMENTS_DIR, "roadmap/nodes")
FIXED_FILES = (st.SNAPSHOT_PATH, st.MODEL_PATH, "checks/joint_polarity.yaml", "sim/scripts/pre_processor.py")
GENERATED_DIRS = ("thread/derived", "thread/dossiers")
GENERATED_FILES = ("thread/graph.json", "thread/STATUS.md")
FILE_SUFFIXES = (".json", ".yaml", ".yml", ".csv", ".md", ".xml", ".txt")


def _git(root, *args) -> list:
    out = subprocess.run(["git", *args], cwd=root, check=True, capture_output=True).stdout.decode("utf-8")
    return [n for n in out.split("\0") if n]


def _under(rel: str, d: str) -> bool:
    return rel.startswith(d.rstrip("/") + "/")


def _strings(x):
    if isinstance(x, dict):
        for v in x.values():
            yield from _strings(v)
    elif isinstance(x, list):
        for v in x:
            yield from _strings(v)
    elif isinstance(x, str):
        yield x


def addressed_files(b) -> set:
    """Repo-relative paths of the files named by an address in a record, a stamp or a build source."""
    found = set()

    def take(s):
        try:
            source, _ = addr.parse(s)
        except ValueError:
            return
        if source == "snapshot" or source.startswith("refs/"):
            return
        if "/" in source or source.endswith(FILE_SUFFIXES):
            found.add(source)

    for r in b.recs.values():
        for s in _strings(r):
            take(s)
            if s.endswith(FILE_SUFFIXES) and "/" in s and " " not in s:      # an evidence `file:` or `path:`, or a registry path, named bare
                found.add(s)
    for lst in b.store.stamps.values():
        for _, doc in lst:
            for c in doc["consumes"]:
                take(c["address"])
    for srcs in b.sources.values():
        for a in srcs:
            take(a)
    return found


def read_set(root, b=None) -> list:
    """Sorted repo-relative paths, tracked or untracked and not ignored, that the thread build reads."""
    root = Path(root)
    b = b or build.build_root(root)
    present = set(_git(root, "ls-files", "-z", "-c", "-o", "--exclude-standard"))
    named = addressed_files(b)
    want = {n for n in present if any(_under(n, d) for d in FIXED_DIRS) or n in FIXED_FILES or n in named}
    return sorted(n for n in want if not any(_under(n, d) for d in GENERATED_DIRS) and n not in GENERATED_FILES)


def unstaged(root, b=None) -> list:
    """The part of the read set whose working-tree bytes are not what the index holds: tracked files with unstaged changes (a deletion included)
    and files git does not track yet."""
    root = Path(root)
    moved = set(_git(root, "diff", "-z", "--name-only")) | set(_git(root, "ls-files", "-z", "-o", "--exclude-standard"))
    reads = set(read_set(root, b)) | {n for n in moved if n in FIXED_FILES or any(_under(n, d) for d in FIXED_DIRS)}   # a deleted input is not on disk to be listed
    return sorted(moved & reads)
