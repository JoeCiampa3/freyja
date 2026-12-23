"""
Shared records (memo 111): the test-result records (deps.py) and rebuild attestations (attest.py) of one clone, offered to every other clone
that can reach the same directory, so that a fresh container reuses what an earlier one ran instead of running every file.

The directory is FY_SHARE_DIR (unset: nothing is shared). In the project's cloud sessions it is a folder of the shared project files. Layout:

    <dir>/<tag>/deps/<test file slug>/<key>.json.gz       a passing, traceable record of that test file
    <dir>/<tag>/attest/<output path>/<key>.json.gz        an attestation of that generated file

`tag` is the platform and the Python version (linux-py3.13.18), so a Windows record never meets a Linux tree: the platform is an input that
no key carries, and the two do differ (cloud-portability memos 91 and 106b). `key` is the sha256 of the record's keyed fields, so the same
inputs are stored once. Each file keeps its KEEP newest records (by modification time; an adoption refreshes it).

A shared record is adopted only when deps.reason holds it on this tree, the rule a local record meets; an attestation only when
attest.stale holds it. Nothing is adopted over a local record that holds. Only records whose tests all passed (or skipped) and that the
tracer followed whole are published, so a red file always runs. Nothing here depends on time except the pruning order.
"""
from __future__ import annotations

import gzip
import hashlib
import json
import os
import sys
from pathlib import Path

from . import CACHE_DIR, _read, _write, deps

ENV = "FY_SHARE_DIR"
SUFFIX = ".json.gz"
KEEP = 8
# What decides whether a record holds; seconds, wall, writes and children are reported, not keyed.
KEYED = ("reads", "listings", "metadata", "probes", "external", "external_listings", "external_probes", "git", "untraceable", "base", "env",
         "self", "outcomes")


def from_env():
    value = os.environ.get(ENV, "").strip()
    return Path(value) if value else None


def tag() -> str:
    return "%s-py%d.%d.%d" % (sys.platform, *sys.version_info[:3])


def _slug(rel: str) -> str:
    return rel.replace("/", "__")


def _key(rec: dict) -> str:
    return hashlib.sha256(json.dumps({k: rec.get(k) for k in KEYED}, sort_keys=True).encode("utf-8")).hexdigest()[:24]


def _dump(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")  # several clones can publish at once: each writes its own temporary file
    tmp.write_bytes(gzip.compress((json.dumps(data, sort_keys=True) + "\n").encode("utf-8"), mtime=0))  # a record is ~180 KB of JSON
    os.replace(tmp, path)


def _load(path: Path):
    try:
        data = json.loads(gzip.decompress(path.read_bytes()).decode("utf-8"))
    except (OSError, ValueError, EOFError):
        return None
    return data if isinstance(data, dict) else None


def _newest(d: Path) -> list:
    try:
        files = [p for p in d.iterdir() if p.name.endswith(SUFFIX)]
    except OSError:
        return []
    def mtime(p):
        try:
            return p.stat().st_mtime_ns
        except OSError:
            return 0
    return sorted(files, key=lambda p: (-mtime(p), p.name))


def _prune(d: Path):
    for p in _newest(d)[KEEP:]:
        try:
            p.unlink()
        except OSError:
            pass


def _store(path: Path, data: dict):
    """Write `data` at `path`, or refresh its time if the same keys are there already; then keep the directory's KEEP newest."""
    if path.exists():
        try:
            os.utime(path)
        except OSError:
            pass
    else:
        _dump(path, data)
    _prune(path.parent)


# ---- test-file records ----------------------------------------------------------------------------------------------------------

def publishable(rec: dict) -> bool:
    outcomes = rec.get("outcomes") or {}
    return bool(outcomes) and not rec.get("untraceable") and not any(o in deps.FAILED for o in outcomes.values())


# Bytecode caches and MuJoCo's log (deps.RUN_LITTER): a clone's first process writes them and its later ones probe them, so a record's
# answer for them depends on which of its files ran first, and a fresh clone has none. The import system checks a .pyc against its source,
# which the record keys as a read.
NOISE_PARTS = deps.RUN_LITTER


def portable(rec: dict) -> dict:
    """The record without its paths under deps.RUN_LITTER or in this clone's own .fy-cache (an attestation there is adopted only when
    attest.stale holds it, and the test that reads it keys the generator's inputs too)."""
    def keep(path):
        parts = path.replace("\\", "/").split("/")
        return parts[0] != CACHE_DIR and not any(part in NOISE_PARTS for part in parts)
    out = dict(rec)
    for k in ("reads", "listings", "metadata", "probes", "external", "external_listings", "external_probes"):
        if isinstance(rec.get(k), dict):
            out[k] = {p: v for p, v in rec[k].items() if keep(p)}
    return out


def publish_record(store, rel: str, rec: dict) -> bool:
    if not publishable(rec):
        return False
    rec = portable(rec)
    _store(Path(store) / tag() / "deps" / _slug(rel) / (_key(rec) + SUFFIX), {"file": rel, "record": rec})
    return True


def each_candidate(store, rel: str):
    """(path, record) for `rel` on this platform, newest first, each read only when asked for: the folder may be a network mount, where
    reading every file's KEEP records took over two minutes before the first test (memo 135)."""
    for p in _newest(Path(store) / tag() / "deps" / _slug(rel)):
        data = _load(p)
        if data and data.get("file") == rel and isinstance(data.get("record"), dict):
            yield p, data["record"]


def candidates(store, rel: str) -> list:
    return list(each_candidate(store, rel))


def walls(store, files) -> dict:
    """{rel: {"wall": seconds}} from the newest shared record of each file that has one, held or not (memo 114): the runner orders a file this
    clone has no record of by it, so that a fresh clone also starts its longest files first. Order only; nothing is reused through it."""
    out = {}
    if not store:
        return out
    for rel in files:
        for _p, rec in each_candidate(store, rel):
            if isinstance(rec.get("wall"), (int, float)):
                out[rel] = {"wall": float(rec["wall"])}
            break
    return out


def adopt(store, rel: str, tree) -> dict | None:
    """The newest shared record of `rel` that holds on this tree, or None."""
    for p, rec in each_candidate(store, rel):
        if deps.reason(rel, rec, tree) is None:
            try:
                os.utime(p)
            except OSError:
                pass
            return rec
    return None


def publish_records(store, records: dict) -> int:
    return sum(publish_record(store, rel, rec) for rel, rec in sorted(records.items()))


# ---- attestations -----------------------------------------------------------------------------------------------------------------

def _local_attestations(root: Path) -> dict:
    base = root / CACHE_DIR / attest_dir()
    out = {}
    if base.is_dir():
        for p in sorted(base.rglob("*.json")):
            data = _read(p, attest_schema())
            if data and isinstance(data.get("output"), str):
                out[data["output"]] = data
    return out


def attest_dir():
    from .attest import ATTEST_DIR
    return ATTEST_DIR


def attest_schema():
    from .attest import SCHEMA
    return SCHEMA


def publish_attestations(root, store) -> int:
    root, n = Path(root), 0
    for out, data in _local_attestations(root).items():
        data = {**data, "record": portable(data.get("record") or {})}
        key = hashlib.sha256(json.dumps(data, sort_keys=True).encode("utf-8")).hexdigest()[:24]
        _store(Path(store) / tag() / "attest" / out / (key + SUFFIX), data)
        n += 1
    return n


def adopt_attestations(root, store) -> list:
    """Copy into this clone, for each generated file, the newest shared attestation that holds here, unless the local one already holds.
    Returns the outputs adopted."""
    from . import attest
    root, store = Path(root), Path(store)
    base = store / tag() / "attest"
    if not base.is_dir():
        return []
    outs = sorted({p.parent.relative_to(base).as_posix() for p in base.rglob("*" + SUFFIX)})
    adopted = []
    for out in outs:
        local = _read(attest.attestation_path(root, out), attest.SCHEMA)
        if local and attest.stale(root, local, out) is None:
            continue
        for p in _newest(base / out):
            data = _load(p)
            if data and data.get("schema") == attest.SCHEMA and data.get("output") == out and attest.stale(root, data, out) is None:
                _write(attest.attestation_path(root, out), data)
                try:
                    os.utime(p)
                except OSError:
                    pass
                adopted.append(out)
                break
    return adopted
