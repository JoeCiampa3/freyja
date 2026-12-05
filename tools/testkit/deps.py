"""
The dependency records (test economy brief 1, T4 and T5): what each test file's run read, turned into keys, and the selection rule.

The store is `.fy-cache/deps.json` (schema `fy-deps/1`, gitignored, per clone). One record per test file (repo-relative POSIX path):

    reads        {path: sha256}           every repo file it opened for reading, by content (`missing` when it was not there, `dir` for a
                                          directory); gitignored files count (the envelope cache, the processed gait arrays)
    listings     {dir: sha256}            every repo directory it listed, by the sorted names in it
    probes       {path: bool}             every repo path whose existence it tested, with what it found
    external     {abs path: [size, mtime_ns] | null}   files outside the repo, the venv, the standard library and the temporary directory that
                                          it read (the Camargo raw directory); null when absent. Directories listed there are keyed by their
                                          names under external_listings, and paths only probed there by existence under external_probes
    git          sha256 | null            `git ls-files -z` of the repo, when a git child ran with its working directory inside the repo
    untraceable  [reason, ...]            a child process the tracer cannot follow and allow.py does not admit for this file, and the like:
                                          the file is always selected
    children     [entry, ...]             the allow.py entries that admitted a child of this run (Amendment 2, AB4; reported, not keyed)
    base         sha256                   the Python version and requirements.txt, pytest.ini, both conftests and tools/testkit
    env          {name: sha256}           each variable of ENV_VARS, hashed (a value is never stored)
    self         sha256                   the test file itself
    outcomes     {node id: outcome}       passed, failed, error, skipped, xfailed or xpassed
    seconds      float                    the summed setup, call and teardown time of its tests
    wall         float                    the time its process took, which orders the next run longest first
    writes       [path, ...]              repo files it opened for writing (reported, not keyed)

Nothing in a record depends on time except the external files' modification times, which is how they are keyed (the brief, T4).
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from . import CACHE_DIR, _read, _write, allow

DEPS_FILE = "deps.json"
DEPS_SCHEMA = "fy-deps/1"
HASHES_FILE = "hashes.json"
HASHES_SCHEMA = "fy-hashes/1"

# Every environment variable read anywhere in tools/, analysis/, sim/scripts/, tests/ and checks/ (the brief, T4; the inventory is in memo 88).
# PATH is read by tests/test_roadmap_refs_query.py and decides what shutil.which and every child process find.
ENV_VARS = ("CAMARGO_RAW_DIR", "COMSPEC", "EDITOR", "FREYJA_CREDENTIALS", "FREYJA_EDITOR", "FREYJA_SHEET_KEY", "FUSION_MCP_PORT", "PATH", "VISUAL")

# What decides how any test runs, keyed into every record as `base`.
BASE = ("requirements.txt", "pytest.ini", "tests/conftest.py", "checks/conftest.py", "tools/testkit")

FAILED = ("failed", "error")


def _norm(p: str) -> str:
    return os.path.normcase(os.path.abspath(p))


# ---- the hash cache ----------------------------------------------------------------------------------------------------------------

class Hasher:
    """sha256 of files, memoised on (path, size, mtime_ns) in .fy-cache/hashes.json so that an unchanged npz is not read again."""

    def __init__(self, root):
        self.root = Path(root)
        data = _read(self.root / CACHE_DIR / HASHES_FILE, HASHES_SCHEMA)
        self.memo = dict(data["files"]) if data and isinstance(data.get("files"), dict) else {}
        self.dirty = False

    def file(self, path) -> str:
        p = Path(path)
        try:
            st = os.stat(p)
        except OSError:
            return "missing"
        if not os.path.isfile(p):
            return "dir" if os.path.isdir(p) else "special"
        key = str(p)
        stamp = [st.st_size, st.st_mtime_ns]
        hit = self.memo.get(key)
        if hit and hit[0] == stamp[0] and hit[1] == stamp[1]:
            return hit[2]
        h = hashlib.sha256()
        try:
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
        except OSError:
            return "unreadable"
        digest = h.hexdigest()
        self.memo[key] = [*stamp, digest]
        self.dirty = True
        return digest

    def rel(self, rel: str) -> str:
        return self.file(self.root / rel)

    def save(self):
        if self.dirty:
            live = {k: v for k, v in self.memo.items() if os.path.exists(k)}
            _write(self.root / CACHE_DIR / HASHES_FILE, {"schema": HASHES_SCHEMA, "files": live})
            self.dirty = False


def listing(path) -> str:
    try:
        names = sorted(os.listdir(path))
    except FileNotFoundError:
        return "missing"
    except NotADirectoryError:
        return "notdir"
    except OSError:
        return "unreadable"
    return hashlib.sha256("\0".join(names).encode("utf-8")).hexdigest()


def external(path):
    try:
        st = os.stat(path)
    except OSError:
        return None
    return [st.st_size, st.st_mtime_ns]


# ---- the keys every record shares ----------------------------------------------------------------------------------------------------

def base_key(root, hasher: Hasher) -> str:
    root = Path(root)
    names = []
    for b in BASE:
        p = root / b
        if p.is_dir():
            names += sorted(q.relative_to(root).as_posix() for q in p.rglob("*") if q.is_file() and "__pycache__" not in q.parts)
        elif p.is_file():
            names.append(b)
    h = hashlib.sha256(("python %d.%d.%d\n" % sys.version_info[:3]).encode("ascii"))
    for n in names:
        h.update(f"{n}\0{hasher.rel(n)}\n".encode("utf-8"))
    return h.hexdigest()


def env_key(environ=None) -> dict:
    environ = os.environ if environ is None else environ
    return {k: hashlib.sha256(("set\0" + environ[k]).encode("utf-8") if k in environ else b"unset").hexdigest()[:16] for k in ENV_VARS}


def git_key(root) -> str:
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True).stdout
    return hashlib.sha256(out).hexdigest()


# ---- from the trace directory to a record ------------------------------------------------------------------------------------------

def collect(trace_dir) -> dict:
    """Everything the processes of one file's run wrote to its trace directory, merged. A probe keeps the first answer any process saw."""
    raw = {"r": set(), "w": set(), "l": set(), "p": {}, "g": set(), "u": set(), "c": set(), "processes": 0}
    d = Path(trace_dir)
    for f in sorted(d.glob("*.jsonl")) if d.is_dir() else ():
        raw["processes"] += 1
        for line in f.read_text(encoding="utf-8", errors="replace").splitlines():
            try:
                item = json.loads(line)
            except ValueError:
                continue  # a process killed mid-line
            kind = item[0] if item else None
            if kind == "p":
                raw["p"].setdefault(item[1], bool(item[2]))
            elif kind in ("r", "w", "l", "g", "u"):
                raw[kind].add(item[1])
            elif kind == "c" and len(item) > 2:
                raw["c"].add((item[1], tuple(item[2])))
    return raw


class Places:
    """Which of the paths a trace wrote belong to the repo (and not its venv), which are external, and which are neither."""

    def __init__(self, root):
        self.root = os.path.abspath(str(root))
        self.rootn = _norm(self.root) + os.sep
        python = {_norm(p) + os.sep for p in (sys.prefix, sys.base_prefix, sys.exec_prefix) if p}
        self.python = tuple(sorted(python))  # the venv (inside the repo here) and the standard library
        self.temp = _norm(tempfile.gettempdir()) + os.sep
        self.fycache = self.rootn + _norm(os.path.join(CACHE_DIR, "trace")) + os.sep  # the tracer's own output

    def rel(self, path):
        """The repo-relative POSIX path ("" for the root itself), or None when the path is not the repo's."""
        n = _norm(path) + os.sep
        if not n.startswith(self.rootn) or any(n.startswith(x) for x in self.python) or n.startswith(self.fycache):
            return None
        return os.path.abspath(path)[len(self.root) + 1:].replace("\\", "/")

    def external(self, path) -> bool:
        """Outside the repo, the venv, the standard library and the temporary directory, and not a device."""
        if path.startswith("\\\\.\\") or path.startswith("\\\\?\\"):
            return False  # devices (\\.\nul) and pipes
        n = _norm(path) + os.sep
        return not n.startswith(self.rootn) and not n.startswith(self.temp) and not any(n.startswith(x) for x in self.python)


def record(root, raw: dict, own: str, hasher: Hasher, base: str, env: dict, outcomes: dict, seconds: float, wall: float) -> dict:
    """The record of one file's whole run, from what its processes traced. Keys are computed now, on the tree the run has just seen."""
    places = Places(root)
    reads, listings, probes, ext, ext_listings, writes = {}, {}, {}, {}, {}, set()
    seen = {}

    def once(rel):  # one spelling per path: Windows paths compare without case
        return seen.setdefault(rel.lower() if os.name == "nt" else rel, rel)

    for p in raw["r"]:
        rel = places.rel(p)
        if rel is not None:
            reads[once(rel)] = None
        elif places.external(p):
            ext[os.path.abspath(p)] = None
    for p in raw["l"]:
        rel = places.rel(p)
        if rel is not None:
            listings[once(rel) if rel else ""] = None
        elif places.external(p):
            ext_listings[os.path.abspath(p)] = listing(p)
    ext_probes = {}
    for p, exists in raw["p"].items():
        rel = places.rel(p)
        if rel is not None:
            probes.setdefault(once(rel) if rel else "", exists)
        elif places.external(p):
            ext_probes.setdefault(os.path.abspath(p), exists)
    for p in raw["w"]:
        rel = places.rel(p)
        if rel is not None and not rel.startswith(CACHE_DIR + "/"):
            writes.add(once(rel))
    git = None
    if any(places.rel(c) is not None or _norm(c) == _norm(places.root) for c in raw["g"]):
        git = git_key(root)
    untraceable, children = set(raw["u"]), set()
    for name, argv in raw.get("c", ()):
        entry = allow.admitted(own, name, argv, root)
        if entry is None:
            untraceable.add(f"child process: {name}")
        else:
            children.add(entry.name)
    untraceable = sorted(untraceable)
    if not raw["processes"]:
        untraceable.append("no trace was written (the tracer did not run in this file's process)")
    return {
        "reads": {k: hasher.rel(k) for k in sorted(reads)},
        "listings": {k: listing(Path(root) / k) for k in sorted(listings)},
        "probes": dict(sorted(probes.items())),
        "external": {k: external(k) for k in sorted(ext)},
        "external_listings": dict(sorted(ext_listings.items())),
        "external_probes": dict(sorted(ext_probes.items())),
        "git": git,
        "untraceable": untraceable,
        "children": sorted(children),
        "base": base,
        "env": dict(env),
        "self": hasher.rel(own),
        "outcomes": dict(sorted(outcomes.items())),
        "seconds": round(float(seconds), 3),
        "wall": round(float(wall), 3),
        "writes": sorted(writes),
    }


# ---- the store ---------------------------------------------------------------------------------------------------------------------

def load(root) -> dict:
    data = _read(Path(root) / CACHE_DIR / DEPS_FILE, DEPS_SCHEMA)
    return dict(data["files"]) if data and isinstance(data.get("files"), dict) else {}


def save(root, files: dict):
    _write(Path(root) / CACHE_DIR / DEPS_FILE, {"schema": DEPS_SCHEMA, "files": dict(sorted(files.items()))})


# ---- the selection rule (T5) -------------------------------------------------------------------------------------------------------

class Tree:
    """The current tree, as the selection asks about it: each answer computed once."""

    def __init__(self, root, hasher: Hasher | None = None):
        self.root = Path(root)
        self.hasher = hasher or Hasher(root)
        self._base = None
        self._env = None
        self._git = None
        self._listing, self._exists, self._external, self._names = {}, {}, {}, {}

    def base(self):
        if self._base is None:
            self._base = base_key(self.root, self.hasher)
        return self._base

    def env(self):
        if self._env is None:
            self._env = env_key()
        return self._env

    def git(self):
        if self._git is None:
            self._git = git_key(self.root)
        return self._git

    def read(self, rel):
        return self.hasher.rel(rel)

    def listing(self, rel):
        if rel not in self._listing:
            self._listing[rel] = listing(self.root / rel)
        return self._listing[rel]

    def exists(self, rel):
        """From the parent directory's listing, read once: most probes are the import system's, thousands in a few directories."""
        if rel not in self._exists:
            parent, _, name = rel.rpartition("/")
            if parent not in self._names:
                try:
                    names = os.listdir(self.root / parent) if parent else os.listdir(self.root)
                    self._names[parent] = {n.lower() for n in names} if os.name == "nt" else set(names)
                except OSError:
                    self._names[parent] = None
            names = self._names[parent]
            if not name or name in (".", ".."):
                self._exists[rel] = os.path.exists(self.root / rel)
            else:
                self._exists[rel] = names is not None and (name.lower() if os.name == "nt" else name) in names
        return self._exists[rel]

    def external(self, path):
        if path not in self._external:
            self._external[path] = external(path)
        return self._external[path]


def reason(own: str, rec: dict | None, tree: Tree) -> str | None:
    """Why `own` must run, or None when its record holds on this tree: the first of the brief's T5 conditions that holds."""
    if not rec:
        return "no record"
    bad = sorted(n for n, o in rec.get("outcomes", {}).items() if o in FAILED)
    if bad:
        return f"failed at its last run ({bad[0]})"
    if rec.get("untraceable"):
        return f"untraceable: {rec['untraceable'][0]}"
    if tree.read(own) != rec.get("self"):
        return "its own file changed"
    if tree.base() != rec.get("base"):
        return "the base changed (Python, requirements.txt, pytest.ini, a conftest or tools/testkit)"
    env = tree.env()
    for k in sorted(set(env) | set(rec.get("env", {}))):
        if env.get(k) != rec.get("env", {}).get(k):
            return f"environment variable {k} changed"
    for k, v in rec.get("reads", {}).items():
        if tree.read(k) != v:
            return f"read {k} changed"
    for k, v in rec.get("listings", {}).items():
        if tree.listing(k) != v:
            return f"listing of {k or '.'} changed"
    for k, v in rec.get("probes", {}).items():
        if tree.exists(k) != v:
            return f"{k} {'appeared' if not v else 'disappeared'}"
    for k, v in rec.get("external", {}).items():
        if tree.external(k) != v:
            return f"external {k} changed"
    for k, v in rec.get("external_listings", {}).items():
        if listing(k) != v:
            return f"external listing of {k} changed"
    for k, v in rec.get("external_probes", {}).items():
        if os.path.exists(k) != v:
            return f"external {k} {'appeared' if not v else 'disappeared'}"
    if rec.get("git") is not None and tree.git() != rec["git"]:
        return "the repo's tracked-file list changed (a git child ran in the repo)"
    return None


def select(root, files, records: dict, tree: Tree | None = None) -> dict:
    """file -> the reason it runs, for every file that must; the rest are reused."""
    tree = tree or Tree(root)
    out = {}
    for f in files:
        why = reason(f, records.get(f), tree)
        if why is not None:
            out[f] = why
    tree.hasher.save()
    return out
