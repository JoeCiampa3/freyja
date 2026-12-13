"""
testkit: what `fy test` and `fy state` use to avoid repeating a test run whose inputs have not changed (memo 61). Staleness is a hash
mismatch (CONVENTIONS section 1), here applied to test results. Nothing in this module depends on time.

Two things, and `build_generated`, which `fy test` and `fy state` call before a suite run (test economy brief 1, T2):

1. The tree key. `tree_key(root)` is the sha256 of the path and content of every file git tracks or would track (untracked and not
   ignored) in the working tree, leaving out NEUTRAL: docs/STATE.md, which `fy state` writes, and docs/memos/, which is written after the
   run it reports. It follows content, not commits: committing the working tree does not change it.

2. The traced records (test economy brief 1, Part B): trace.py records what each test file's process reads, lists, probes and runs;
   deps.py turns that into `.fy-cache/deps.json` and selects the files whose recorded inputs changed; runner.py runs each file in its
   own pytest process and is what `fy test` and `fy state` call. `.fy-cache/last-all.json` (written by `fy test --all`) keeps the tree
   key beside HEAD.

The `inputs` marker and its skip on unchanged inputs (memo 61) are retired (test economy brief 1, T8): the records cover what it did, more
narrowly, and need no hand-kept list of paths.
"""
from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path

CACHE_DIR = ".fy-cache"

# Left out of the tree key: a trailing slash names a directory.
NEUTRAL = ("docs/STATE.md", "docs/memos/")


# How `fy test` and `fy state` spread the suite over pytest-xdist's workers: one file on one worker at a time, because module-scoped fixtures
# build whole bodies and must not be rebuilt on every worker. The worker count is two fewer than the logical CPUs, capped at MAX_WORKERS (Amendment 2, AB3), not `-n auto`:
# on 32 logical CPUs `-n auto` started 32 workers, which ran out of memory (MemoryError, WinError 8), and 12 ran the whole suite in 205 s
# (memo 68 finding 4; shoulder-room brief, Amendment 1, T0a).
MAX_WORKERS = 12


def workers() -> int:
    """PYTEST_XDIST_AUTO_NUM_WORKERS when it is a positive integer (test economy brief 1, AA3 and G-B4 choose the count with it), else
    max(1, min(logical CPUs - 2, MAX_WORKERS)) (Amendment 2, AB3: on the primary's 6 logical CPUs, 4 workers ran the full suite as fast as 6
    did, memo 88); os.cpu_count() returning None counts as one CPU."""
    asked = os.environ.get("PYTEST_XDIST_AUTO_NUM_WORKERS", "")
    if asked.isdigit() and int(asked) > 0:
        return int(asked)
    return max(1, min(int(os.cpu_count() or 1) - 2, MAX_WORKERS))


def rebuild_or_attest(output, build, root=None) -> str:
    """The rebuild tests' helper (test economy brief 1, T12): see attest.py."""
    from .attest import rebuild_or_attest as helper
    return helper(output, build, root)


def differences_from_committed(output, built: str) -> list:
    """JSON pointers where the build `built` differs from the committed JSON file `output` beyond float noise (attest.json_differences,
    the bounds rebuild_or_attest uses; memo 99b decision 1, memo 116). The determinism tests compare two builds on one machine byte for
    byte and the committed file, which may have been built on the other OS, through this."""
    import json
    from .attest import json_differences
    return json_differences(json.loads(Path(output).read_text(encoding="utf-8")), json.loads(built))


def all_only():
    """The mark for a determinism test that builds twice: `fy test --all` only (T12; see attest.py)."""
    from .attest import all_only as mark
    return mark()


def parallel_args() -> tuple:
    return ("-n", str(workers()), "--dist", "loadfile")


def xdist_available() -> bool:
    import importlib.util
    return importlib.util.find_spec("xdist") is not None


def backslashreplace(stream) -> None:
    """Make a text stream write what its encoding cannot hold as a backslash escape instead of raising UnicodeEncodeError (pipeline guards
    brief 1, T2). A redirected stdout on Windows is cp1252, and a test's failure text can hold U+FFFD or any other character outside it
    (memo 91 finding 3). A stream without reconfigure() (a capture object) is left as it is."""
    reconfigure = getattr(stream, "reconfigure", None)
    if reconfigure is not None:
        try:
            reconfigure(errors="backslashreplace")
        except (ValueError, OSError):
            pass


def say(text="", file=None) -> None:
    """print() for the runner's console lines: a character the stream cannot encode is written escaped, never raised. The stream is looked up
    at the call, so a redirected or replaced sys.stdout is honoured."""
    out = file or sys.stdout
    try:
        print(text, file=out, flush=True)
    except UnicodeEncodeError:
        encoding = getattr(out, "encoding", None) or "ascii"
        out.write(str(text).encode(encoding, "backslashreplace").decode(encoding) + "\n")
        out.flush()


def build_generated(root, say=say) -> int:
    """`fy roadmap build`, then `fy thread build`, in this process: what the pre-commit hook rebuilds, done before a suite run so that the run
    sees the generated files the commit will carry (test economy brief 1, T2). Without it the hook rewrote roadmap/STATUS.md after the suite
    had passed, the tree key moved and `fy state` ran the suite again (memo 76 finding 12). A root without roadmap/nodes/ or thread/ skips
    that build, as the hook skips the thread's. Returns 0, or 1 at the first build that fails; the build's own lines, through `say`, say why."""
    root = Path(root)
    tools = str(Path(__file__).resolve().parents[1])
    if tools not in sys.path:
        sys.path.insert(0, tools)
    if (root / "roadmap" / "nodes").is_dir():
        from roadmap import cli as roadmap_cli
        if roadmap_cli.main(["build"], say=say, default_root=root):
            return 1
    if (root / "thread").is_dir():
        from thread import cli as thread_cli
        if thread_cli.main(["build"], default_root=root, say=say):
            return 1
    return 0


def repo_files(root) -> list:
    """Repo-relative posix paths of every file in the working tree that git tracks or would track, sorted."""
    out = subprocess.run(["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=root, check=True, capture_output=True).stdout
    names = sorted({n for n in out.decode("utf-8").split("\0") if n and not n.startswith(CACHE_DIR + "/")})  # never its own records, ignored or not
    return [n for n in names if (Path(root) / n).is_file()]  # a tracked file deleted from the working tree is listed by -c


_SHA = {}


def _sha(path: Path) -> str:
    st = path.stat()
    memo = (str(path), st.st_mtime_ns, st.st_size)
    if memo not in _SHA:
        _SHA[memo] = hashlib.sha256(path.read_bytes()).hexdigest()
    return _SHA[memo]


def _key(root, names) -> str:
    h = hashlib.sha256()
    for n in sorted(names):
        h.update(n.encode("utf-8") + b"\0" + _sha(Path(root) / n).encode("ascii") + b"\n")
    return h.hexdigest()


def _under(name: str, path: str) -> bool:
    return name == path or name.startswith(path.rstrip("/") + "/")


def tree_key(root, neutral=NEUTRAL) -> str:
    return _key(root, [n for n in repo_files(root) if not any(_under(n, x) if x.endswith("/") else n == x for x in neutral)])


# ---- reading and writing the files under .fy-cache ---------------------------------------------------------------------------------

def _read(path: Path, schema: str):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) and data.get("schema") == schema else None


def _write(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    with open(tmp, "w", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(data, indent=1, sort_keys=True) + "\n")
    os.replace(tmp, path)
