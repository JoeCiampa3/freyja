"""
Rebuild attestations (test economy brief 1, T12): a byte-identical rebuild test passes without building when the generator was last run, through
its own CLI, on the inputs the tree has now and wrote the bytes that are committed.

- `cli(main, script)` is what an analysis/ generator's `__main__` calls. It runs the script again as a child traced from its first line (the
  shim, as the runner starts a test file), with FY_ATTEST_CHILD set so the child just runs main. When the child exits 0 and started nothing
  the tracer cannot follow, it writes `.fy-cache/attest/<output path>.json` for every repo file the child wrote: the child's reads, listings,
  probes, external files and git commands keyed as a test file's record is (deps.record), the base and environment keys, and the sha256 of
  the output's bytes.
- `rebuild_or_attest(output, build)` is what the rebuild tests call. It first opens, lists, probes and runs again everything the attestation
  names, so that the test's own trace, and so its record, carries the generator's inputs. Then, unless `fy test --all` started the run
  (FY_TEST_ALL), it returns "attested" when every key still holds and the committed file's sha256 is the attested one. Otherwise it builds
  and compares as the tests did; on a match, in a traced process, it writes a new attestation from everything that process has read so far
  (a superset of the build's reads, since a build can use what an earlier test loaded).

Nothing here depends on time.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

from . import CACHE_DIR, _read, _write, deps, trace

ATTEST_DIR = "attest"
SCHEMA = "fy-attest/1"
ALL_ENV = "FY_TEST_ALL"          # set by the runner in the processes of `fy test --all`
CHILD_ENV = "FY_ATTEST_CHILD"    # set by cli() in the generator's traced child
KEYS = ("reads", "listings", "metadata", "probes", "external", "external_listings", "external_probes", "git", "base", "env")


def root_of(path) -> Path:
    p = Path(path).resolve()
    for d in (p.parent, *p.parents):
        if (d / ".git").exists():
            return d
    raise ValueError(f"{path} is not inside a git repository")


def attestation_path(root, rel: str) -> Path:
    return Path(root) / CACHE_DIR / ATTEST_DIR / (rel + ".json")


def deps_under(path: str, d: str) -> bool:
    return path == d or path.startswith(d + "/")


def _file_sha(p: Path) -> str:
    try:
        return hashlib.sha256(p.read_bytes()).hexdigest()
    except OSError:
        return "missing"


def _write_attestations(root: Path, raw: dict, generator: str, say=print) -> list:
    hasher = deps.Hasher(root)
    rec = deps.record(root, raw, generator, hasher, deps.base_key(root, hasher), deps.env_key(), {}, 0.0, 0.0)
    if rec["untraceable"]:
        say(f"attest: nothing attested: {rec['untraceable'][0]}")
        return []
    own = f"{CACHE_DIR}/{ATTEST_DIR}"  # an attestation is not an input of the next one: the helper read the old one, which this replaces
    for k in ("reads", "listings", "probes"):
        rec[k] = {p: v for p, v in rec[k].items() if not deps_under(p, own)}
    written = []
    for out in rec["writes"]:
        data = {"schema": SCHEMA, "output": out, "generator": generator, "sha256": _file_sha(root / out),
                "record": {k: rec[k] for k in KEYS}}
        _write(attestation_path(root, out), data)
        written.append(out)
    hasher.save()
    return written


def cli(main, script, argv=None) -> int:
    """Run a generator's main(argv) so that what it writes is attested (see the module's text). Returns main's exit status."""
    argv = list(sys.argv[1:] if argv is None else argv)
    if os.environ.get(CHILD_ENV):
        return main(argv)
    script = Path(script).resolve()
    root = root_of(script)
    tmp = tempfile.mkdtemp(prefix="fy-attest-")
    try:
        env = dict(os.environ)
        env[CHILD_ENV] = "1"
        env[trace.ENV] = tmp + (os.pathsep + env[trace.ENV] if env.get(trace.ENV) else "")
        env["PYTHONPATH"] = trace.SHIM + (os.pathsep + env["PYTHONPATH"] if env.get("PYTHONPATH") else "")
        code = subprocess.call([sys.executable, str(script), *argv], env=env)
        if code == 0:
            for out in _write_attestations(root, deps.collect(tmp), script.relative_to(root).as_posix()):
                print(f"attest: {out} attested in {CACHE_DIR}/{ATTEST_DIR}/{out}.json")
        return code
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


# ---- the helper the rebuild tests call ---------------------------------------------------------------------------------------------

def _recorder():
    mod = sys.modules.get("_fy_trace")  # the shim loads trace.py under this name in a traced process
    return getattr(mod, "_rec", None) if mod else None


@contextmanager
def _untraced():
    """The staleness check's own git commands (show-ref, symbolic-ref) are not the test's inputs: the tracer does not see them."""
    rec = _recorder()
    if rec is None:
        yield
        return
    with rec.lock:
        before, rec.busy = rec.busy, True
        try:
            yield
        finally:
            rec.busy = before


def _touch(root: Path, rec: dict):
    """Open, list, probe and run again what the attestation names, so the calling process's trace records each of them."""
    for k in rec.get("reads", {}):
        p = root / k
        if p.is_file():
            open(p, "rb").close()
    for k in rec.get("listings", {}):
        try:
            os.listdir(root / k if k else root)
        except OSError:
            pass
    tracer = _recorder()
    for k in rec.get("metadata", {}):  # as the metadata scan's listing, so the test's record keys it as narrowly (AC3)
        if tracer is not None:
            tracer.emit(["m", str(root / k)])
    for k in rec.get("probes", {}):
        os.path.exists(root / k)
    for k in rec.get("external", {}):
        try:
            open(k, "rb").close()
        except OSError:
            os.path.exists(k)
    for k in rec.get("external_listings", {}):
        try:
            os.listdir(k)
        except OSError:
            pass
    for k in rec.get("external_probes", {}):
        os.path.exists(k)
    for k in rec.get("git", {}):
        cwd, args = json.loads(k)
        subprocess.run(["git", *args], cwd=root / cwd if cwd else root, capture_output=True)


def stale(root: Path, att: dict, rel: str) -> str | None:
    """Why the attestation does not hold on this tree, or None when it does."""
    if _file_sha(root / rel) != att.get("sha256"):
        return "the committed file is not the bytes the generator wrote"
    rec = att.get("record", {})
    with _untraced():
        tree = deps.Tree(root)
        if tree.base() != rec.get("base"):
            return "the base changed"
        if tree.env() != rec.get("env"):
            return "an environment variable of the inventory changed"
        full = {**rec, "outcomes": {}, "untraceable": [], "self": tree.read(att.get("generator", ""))}
        why = deps.reason(att.get("generator", ""), full, tree)
        tree.hasher.save()
    return why


def _attest_from_this_process(root: Path, rel: str, say=print):
    rec = _recorder()
    if rec is None:
        return
    raw = {"r": set(), "w": set(), "l": set(), "m": set(), "p": {}, "g": set(), "u": set(), "c": set(), "processes": 1}
    with _untraced():
        for key in list(rec.seen):
            if isinstance(key, tuple) and key[0] in ("r", "l", "m", "u"):
                raw[key[0]].add(key[1])
            elif isinstance(key, tuple) and key[0] == "p":
                raw["p"][key[1]] = os.path.exists(key[1])
            elif isinstance(key, str):
                item = json.loads(key)
                if item[0] == "g":
                    raw["g"].add((item[1], tuple(item[2])))
                elif item[0] == "c":
                    raw["c"].add((item[1], tuple(item[2])))
        raw["w"].add(str(root / rel))
        _write_attestations(root, raw, rel, say=lambda m: None)


def rebuild_or_attest(output, build, root=None) -> str:
    """'attested' when the attestation of `output` holds (outside `fy test --all`); else build() (str or bytes), assert it equals the
    committed file and return 'built'. Prints which, so `pytest -rP` shows it."""
    output = Path(output)
    root = Path(root) if root else root_of(output)
    rel = output.resolve().relative_to(root.resolve()).as_posix()
    att = _read(attestation_path(root, rel), SCHEMA)
    if att:
        _touch(root, att.get("record", {}))
        if os.environ.get(ALL_ENV) != "1" and stale(root, att, rel) is None:
            print(f"testkit: {rel} attested")
            return "attested"
    got = build()
    committed = output.read_bytes() if isinstance(got, bytes) else output.read_text(encoding="utf-8")
    assert got == committed, f"{rel} differs from a fresh build: rerun its generator"
    _attest_from_this_process(root, rel)
    print(f"testkit: {rel} built and equal to the committed file")
    return "built"


def all_only():
    """The mark for a determinism test that builds twice: it runs under `fy test --all` only (T12)."""
    import pytest
    return pytest.mark.skipif(os.environ.get(ALL_ENV) != "1", reason="builds twice to prove determinism: runs under fy test --all only (T12)")
