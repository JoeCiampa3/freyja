"""
The dependency records (test economy brief 1, T4 and T5): what each test file's run read, turned into keys, and the selection rule.

The store is `.fy-cache/deps.json` (schema `fy-deps/1`, gitignored, per clone). One record per test file (repo-relative POSIX path):

    reads        {path: sha256}           every repo file it opened for reading, by content (`missing` when it was not there, `dir` for a
                                          directory); gitignored files count (the envelope cache, the processed gait arrays)
    listings     {dir: sha256}            every repo directory it listed, by the sorted names in it
    metadata     {dir: sha256}            every directory importlib.metadata's distribution scan listed (the sys.path entries), by its
                                          .dist-info, .egg-info and .pth names only (Amendment 3, AC3); repo-relative or absolute
    probes       {path: bool}             every repo path whose existence it tested, with what it found
    external     {abs path: [size, mtime_ns] | null}   files outside the repo, the venv, the standard library and the temporary directory that
                                          it read (the Camargo raw directory); null when absent; a device by its number and a /proc or /sys
                                          entry by its existence (external()). Directories listed there are keyed by their
                                          names under external_listings, and paths only probed there by existence under external_probes
    git          {[cwd, args]: sha256}    each git command a process ran with its working directory inside the repo, keyed by what it reads
                                          (git_read_key; Amendment 2, AB5). A subcommand outside that list makes the file untraceable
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
import shutil
import stat
import subprocess
import sys
import tempfile
from pathlib import Path

from . import CACHE_DIR, _read, _write, allow

DEPS_FILE = "deps.json"
DEPS_SCHEMA = "fy-deps/1"
FINISHED_DIR = "deps.d"  # one file per test file that finished in a run still going (memo 135): see finished()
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


# What a run leaves behind that no test reads: the bytecode caches and MuJoCo's error log. A directory's listing leaves them out, and a shared
# record drops the paths under them (share.portable), because whether they exist depends on which file of a clone ran first (memo 111).
RUN_LITTER = ("__pycache__", "MUJOCO_LOG.TXT")
# The checks' report (checks/last_run.json, gitignored) is written during a run too, so a listing leaves it out; a read of it stays keyed,
# since a run record quotes it.
LISTING_LITTER = RUN_LITTER + ("last_run.json",)


def listing(path) -> str:
    try:
        names = sorted(n for n in os.listdir(path) if n not in LISTING_LITTER)
    except FileNotFoundError:
        return "missing"
    except NotADirectoryError:
        return "notdir"
    except OSError:
        return "unreadable"
    return hashlib.sha256("\0".join(names).encode("utf-8")).hexdigest()


METADATA_SUFFIXES = (".dist-info", ".egg-info", ".pth")


def metadata_listing(path) -> str:
    """A directory as importlib.metadata's distribution scan sees it: the sorted names that end in .dist-info, .egg-info or .pth (Amendment 3,
    AC3). Path(root) / an absolute path is that absolute path, so external directories key the same way."""
    try:
        names = sorted(n for n in os.listdir(path) if n.lower().endswith(METADATA_SUFFIXES))
    except FileNotFoundError:
        return "missing"
    except NotADirectoryError:
        return "notdir"
    except OSError:
        return "unreadable"
    return hashlib.sha256("\0".join(names).encode("utf-8")).hexdigest()


KERNEL = ("/proc/", "/sys/")


def external(path):
    """What keys a file outside the repo: its size and modification time. Two kinds have no such stamp, because the system makes their entries
    afresh whenever a machine or a container starts, and keying one discarded every record at each restart (memo 135): a device (/dev/null)
    is keyed by its kind and number, and an entry of /proc or /sys, which says size 0 and the time it was made, by its existence."""
    try:
        st = os.stat(path)
    except OSError:
        return None
    if stat.S_ISCHR(st.st_mode) or stat.S_ISBLK(st.st_mode):
        return ["device", stat.S_IFMT(st.st_mode), getattr(st, "st_rdev", 0)]
    if os.name != "nt" and os.path.abspath(path).startswith(KERNEL):
        return ["kernel"]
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


# PATH is keyed by what it resolves, not by its value (Amendment 3, AC2): the executables the records' child processes name (the allow-list's,
# the untraceable files' cmd and fyedit), git, python and the browsers tests/test_roadmap_viewer.py's find_browser asks for. A shell or a
# scheduler whose PATH finds the same files reuses the records.
PATH_EXES = ("git", "python", "msedge", "chrome", "chromium", "chromium-browser", "google-chrome", "google-chrome-stable", "powershell",
             "taskkill", "cmd", "fyedit")


def _resolved(path):
    """An executable's path, case-normalised; one inside the running Python's prefix (the clone's venv) by its place there, so that two
    clones, each with its own venv, key PATH alike (memo 111: shared records)."""
    if not path:
        return "-"
    p, prefix = os.path.normcase(os.path.abspath(path)), os.path.normcase(os.path.abspath(sys.prefix))
    if p.startswith(prefix + os.sep):
        return "<sys.prefix>" + p[len(prefix):].replace(os.sep, "/")
    return p


# A cloud session puts wrappers of its own first on PATH (a `git` that runs /usr/bin/git), in <home>/.claude/rm-guard/<random>, a new name in
# every session. They are the session's, not the repo's: the key resolves past them, and a probe there is not recorded (memo 135).
SESSION_DIR = "/.claude/rm-guard/"


def of_session(path) -> bool:
    return SESSION_DIR in os.path.abspath(path).replace("\\", "/") + "/"


def _env_value(k, environ):
    if k != "PATH":
        return environ[k]
    path = os.pathsep.join(d for d in environ[k].split(os.pathsep) if not (d and of_session(d)))
    return "\n".join(f"{n}={_resolved(shutil.which(n, path=path))}" for n in PATH_EXES)


def env_key(environ=None) -> dict:
    environ = os.environ if environ is None else environ
    return {k: hashlib.sha256(("set\0" + _env_value(k, environ)).encode("utf-8") if k in environ else b"unset").hexdigest()[:16]
            for k in ENV_VARS}


# ---- the git key (Amendment 2, AB5): each git command the run started in the repo, keyed by what that command reads ------------------

# Global options that take a value. -C is not among them: the tracer has already moved the command's directory by it.
GIT_VALUED = ("-c", "--git-dir", "--work-tree", "--namespace", "--super-prefix", "--config-env")
# HEAD, the index, and the status and content of the paths they name (rev-list: AC4). for-each-ref (tracer probes brief 1, T2) lists refs
# and fields of the objects they name, which a ref's object id fixes, so show-ref keys it; its %(upstream) and %(push) fields would also
# read the config, which this key leaves out (memo 99).
GIT_HEAD = ("rev-parse", "log", "show", "rev-list", "for-each-ref")
GIT_TREE = {"diff": "no", "status": "all"}  # the same, and the whole tree when they name no path (diff does not show untracked files)
UNKEYED_GIT = "not a subcommand the records can key (Amendment 2, AB5)"


def git_split(args):
    """(the global options, the subcommand or None, its arguments)."""
    args, glob, i = list(args), [], 0
    while i < len(args) and args[i].startswith("-"):
        if args[i] == "-C":
            i += 2
            continue
        n = 2 if args[i] in GIT_VALUED else 1
        glob += args[i:i + n]
        i += n
    return (glob, args[i], args[i + 1:]) if i < len(args) else (glob, None, [])


def _git(cwd, *args) -> bytes:
    r = subprocess.run(["git", *args], cwd=cwd, capture_output=True)
    return str(r.returncode).encode("ascii") + b"\0" + r.stdout


def _named_paths(rest, cwd):
    """What a command names as paths: everything after `--`, else the arguments that are not options and exist under its directory."""
    if "--" in rest:
        return rest[rest.index("--") + 1:]
    return [a for a in rest if not a.startswith("-") and os.path.exists(os.path.join(cwd, a))]


def _status(cwd, glob, paths, untracked) -> bytes:
    """`git status` of these paths, and the content of every path it reports, so that a second edit to a modified file changes the key."""
    out = _git(cwd, *glob, "--no-optional-locks", "status", "--porcelain=v1", "-z", f"--untracked-files={untracked}", "--", *paths)
    top = _git(cwd, "rev-parse", "--show-toplevel").split(b"\0", 1)[1].decode("utf-8", "replace").strip()
    names = out.split(b"\0", 1)[1].split(b"\0") if b"\0" in out else []
    h = hashlib.sha256(out)
    skip = False
    for entry in names:
        if skip or len(entry) < 4:
            skip = False
            continue
        skip = entry[:1] in (b"R", b"C")  # a rename or copy: the next entry is its source
        p = os.path.join(top, entry[3:].decode("utf-8", "replace"))
        try:
            h.update(hashlib.sha256(open(p, "rb").read()).digest() if os.path.isfile(p) else b"-")
        except OSError:
            h.update(b"?")
    return h.hexdigest().encode("ascii")


def _config_files(cwd):
    gd = _git(cwd, "rev-parse", "--git-dir").split(b"\0", 1)[1].decode("utf-8", "replace").strip()
    home = os.environ.get("HOME") or os.path.expanduser("~")
    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    return (("repo", os.path.join(cwd, gd, "config") if gd else None), ("user", os.path.join(home, ".gitconfig")),
            ("xdg", os.path.join(xdg, "git", "config")))


def _content(label, p) -> bytes:
    try:
        return label.encode("utf-8") + b"\0" + hashlib.sha256(open(p, "rb").read()).digest() + b"\1"
    except OSError:
        return label.encode("utf-8") + b"\0missing\1"


def _ignore_key(where, glob, rest) -> bytes | None:
    """`check-ignore` (Amendment 3, AC4): the paths it names, whether the index tracks them, and every ignore file that applies to them:
    each .gitignore from the top down to the path's directory, info/exclude and core.excludesFile (else the XDG git/ignore). None when it
    reads its paths from stdin."""
    if "--stdin" in rest:
        return None
    paths = rest[rest.index("--") + 1:] if "--" in rest else [a for a in rest if not a.startswith("-")]
    top = _git(where, "rev-parse", "--show-toplevel").split(b"\0", 1)[1].decode("utf-8", "replace").strip()
    exclude = _git(where, "rev-parse", "--git-path", "info/exclude").split(b"\0", 1)[1].decode("utf-8", "replace").strip()
    configured = _git(where, *glob, "config", "--path", "--get", "core.excludesFile").split(b"\0", 1)[1].decode("utf-8", "replace").strip()
    home = os.environ.get("HOME") or os.path.expanduser("~")
    xdg = os.environ.get("XDG_CONFIG_HOME") or os.path.join(home, ".config")
    h = hashlib.sha256(json.dumps(paths).encode("utf-8") + b"\1")
    h.update(_git(where, "ls-files", "-s", "-z", "--", *paths) + b"\1")
    h.update(_content("exclude", os.path.join(where, exclude) if exclude else ""))
    h.update(_content("excludesFile " + configured, configured or os.path.join(xdg, "git", "ignore")))
    dirs = set()
    for p in paths:
        rel = os.path.relpath(os.path.normpath(os.path.join(where, p)), top) if top else "."
        parts = [] if rel == "." else rel.replace(os.sep, "/").split("/")[:-1]
        if parts[:1] == [".."]:
            parts = []
        for i in range(len(parts) + 1):
            dirs.add("/".join(parts[:i]))
    for d in sorted(dirs):
        h.update(_content(".gitignore in " + (d or "."), os.path.join(top, *d.split("/"), ".gitignore") if d else os.path.join(top, ".gitignore")))
    return h.hexdigest().encode("ascii")


def git_read_key(root, cwd, args) -> str | None:
    """The key of one git command run in `cwd` (repo-relative POSIX, "" for the root) with `args` (after `git`), from what it reads; None
    for a subcommand outside AB5's list, which leaves its file untraceable.
      ls-files               the same command's output, run again where it ran: the list under its pathspec
      rev-parse, log, show,  HEAD (and every ref), the index (`ls-files -s`), and the status and content of the paths they name
      rev-list, for-each-ref
      diff, status           the same; with no path named, of the whole tree (diff: tracked files only)
      config                 the repo's config file and the user's (~/.gitconfig and the XDG one), by content
      check-ignore           the paths it names, their index entries and the ignore files that apply to them (_ignore_key; AC4)"""
    glob, sub, rest = git_split(args)
    where = os.path.join(str(root), *cwd.split("/")) if cwd else str(root)
    if not os.path.isdir(where):
        return "missing"
    h = hashlib.sha256(f"{sub}\n".encode("utf-8"))
    if sub == "ls-files":
        h.update(_git(where, *glob, "ls-files", *rest))
    elif sub in GIT_HEAD or sub in GIT_TREE:
        for q in (("rev-parse", "HEAD"), ("symbolic-ref", "-q", "HEAD"), ("show-ref",), ("ls-files", "-s", "-z")):
            h.update(_git(where, *q) + b"\1")
        paths = _named_paths(rest, where)
        if sub in GIT_TREE:
            h.update(_status(where, glob, paths or [":/"], GIT_TREE[sub]))
        elif paths:
            h.update(_status(where, glob, paths, "all"))
    elif sub == "config":
        for label, p in _config_files(where):
            try:
                h.update(label.encode("ascii") + b"\0" + hashlib.sha256(open(p, "rb").read()).digest() if p else b"-")
            except OSError:
                h.update(label.encode("ascii") + b"\0missing")
    elif sub == "check-ignore":
        k = _ignore_key(where, glob, rest)
        if k is None:
            return None
        h.update(k)
    else:
        return None
    return h.hexdigest()


# ---- from the trace directory to a record ------------------------------------------------------------------------------------------

def collect(trace_dir) -> dict:
    """Everything the processes of one file's run wrote to its trace directory, merged. A probe keeps the first answer any process saw."""
    raw = {"r": set(), "w": set(), "l": set(), "m": set(), "p": {}, "g": set(), "u": set(), "c": set(), "processes": 0}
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
            elif kind == "g":
                raw["g"].add((item[1], tuple(item[2]) if len(item) > 2 else None))
            elif kind in ("r", "w", "l", "m", "u"):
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
        """Outside the repo, the venv, the standard library and the temporary directory, and not a Windows device or a session's wrapper."""
        if path.startswith("\\\\.\\") or path.startswith("\\\\?\\"):
            return False  # devices (\\.\nul) and pipes
        if of_session(path):
            return False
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
    metadata = {}
    for p in raw.get("m", ()):
        rel = places.rel(p)
        if rel is not None:
            metadata[once(rel) if rel else ""] = None
        elif places.external(p):
            metadata[os.path.abspath(p)] = None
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
    git, untraceable, children = {}, set(raw["u"]), set()
    for c, args in raw["g"]:
        cwd = "" if _norm(c) == _norm(places.root) else places.rel(c)
        if cwd is None:
            continue  # a git command in a repo of the test's own making, outside this one
        if args is None:
            untraceable.add("a git child recorded without its arguments")
            continue
        key = git_read_key(root, cwd, args)
        if key is None:
            untraceable.add(f"git {git_split(args)[1] or '(no subcommand)'}: {UNKEYED_GIT}")
        else:
            git[json.dumps([cwd, list(args)])] = key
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
        "metadata": {k: metadata_listing(Path(root) / k) for k in sorted(metadata)},
        "probes": dict(sorted(probes.items())),
        "external": {k: external(k) for k in sorted(ext)},
        "external_listings": dict(sorted(ext_listings.items())),
        "external_probes": dict(sorted(ext_probes.items())),
        "git": dict(sorted(git.items())),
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
    """deps.json, with the files that finished in a run that never reached its end (finished) over it."""
    data = _read(Path(root) / CACHE_DIR / DEPS_FILE, DEPS_SCHEMA)
    files = dict(data["files"]) if data and isinstance(data.get("files"), dict) else {}
    d = Path(root) / CACHE_DIR / FINISHED_DIR
    for p in sorted(d.glob("*.json")) if d.is_dir() else ():
        one = _read(p, DEPS_SCHEMA)
        if one and isinstance(one.get("file"), str):
            if one.get("record"):
                files[one["file"]] = one["record"]
            else:
                files.pop(one["file"], None)
    return files


def save(root, files: dict):
    _write(Path(root) / CACHE_DIR / DEPS_FILE, {"schema": DEPS_SCHEMA, "files": dict(sorted(files.items()))})
    d = Path(root) / CACHE_DIR / FINISHED_DIR
    for p in list(d.glob("*.json")) if d.is_dir() else ():
        p.unlink(missing_ok=True)  # deps.json holds it now


def finished(root, rel: str, rec: dict | None):
    """Keep one file's record as soon as the file finishes, so that a run stopped midway loses only what was running (memo 122; memo 135). A
    file of its own, because deps.json is tens of megabytes; load() reads it over deps.json and the run's save() clears it. None: the file
    has no record any more (its process ended without a report)."""
    _write(Path(root) / CACHE_DIR / FINISHED_DIR / (rel.replace("/", "__") + ".json"), {"schema": DEPS_SCHEMA, "file": rel, "record": rec})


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

    def git(self, cwd, args):
        if self._git is None:
            self._git = {}
        k = (cwd, tuple(args))
        if k not in self._git:
            self._git[k] = git_read_key(self.root, cwd, args)
        return self._git[k]

    def read(self, rel):
        return self.hasher.rel(rel)

    def listing(self, rel):
        if rel not in self._listing:
            self._listing[rel] = listing(self.root / rel)
        return self._listing[rel]

    def metadata(self, k):
        key = ("metadata", k)
        if key not in self._listing:
            self._listing[key] = metadata_listing(self.root / k)
        return self._listing[key]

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
    for k, v in rec.get("metadata", {}).items():
        if tree.metadata(k) != v:
            return f"the distributions on sys.path changed (.dist-info, .egg-info or .pth in {k or '.'})"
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
    git = rec.get("git")
    if git is not None and not isinstance(git, dict):
        return "its git key is in the form before Amendment 2, AB5"
    for k, v in (git or {}).items():
        cwd, args = json.loads(k)
        if tree.git(cwd, args) != v:
            shown = " ".join(args)
            return f"what `git {shown if len(shown) <= 60 else shown[:57] + '...'}` reads changed"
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
