"""
The thread as the app sees it (thread viewer brief 1, T3): a tools/thread store and build, cached on the signature of the thread's inputs
(the records, stamps and decisions directories, the snapshot, the model and the polarity file) and on the repo index's version, so a
change to any tracked file an address reads also rebuilds. Every address resolves through Build.resolve, address_hash and why_unresolved,
the functions `fy thread` uses; nothing here re-derives what the library derives.
"""
from __future__ import annotations

import os
import threading
import time
from pathlib import Path

from thread import addr, build
from thread import store as st

INPUT_DIRS = (st.RECORDS_DIR, st.STAMPS_DIR, st.DECISIONS_DIR)
INPUT_FILES = (st.SNAPSHOT_PATH, st.MODEL_PATH, build.POLARITY_PATH)
FRESH_S = 0.5  # s: within this long of the last check the cached build is reused without walking the inputs again (as the repo index)
VALUE_MAX = 256 * 1024  # bytes of canonical JSON: a larger value is answered by its hash and size only, never clipped


def _tree_sig(base: Path):
    out = []
    if base.is_dir():
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames.sort()
            for f in sorted(filenames):
                p = Path(dirpath) / f
                try:
                    s = p.stat()
                    out.append((p.relative_to(base).as_posix(), s.st_mtime_ns, s.st_size))
                except OSError:
                    pass
    return tuple(out)


class ThreadCache:
    def __init__(self, root, index_version=lambda: 0):
        self.root = Path(root)
        self.index_version = index_version
        self.lock = threading.Lock()
        self.sig = None
        self.store = None
        self.build = None
        self.fresh_s = FRESH_S
        self._checked = 0.0

    def signature(self):
        files = []
        for rel in INPUT_FILES:
            try:
                s = (self.root / rel).stat()
                files.append((rel, s.st_mtime_ns, s.st_size))
            except OSError:
                files.append((rel, None))
        return (self.index_version(), tuple(files), tuple(_tree_sig(self.root / d) for d in INPUT_DIRS))

    def get(self) -> build.Build:
        now = time.monotonic()
        if self.build is not None and now - self._checked < self.fresh_s:
            return self.build
        self._checked = now
        sig = self.signature()
        with self.lock:
            if sig != self.sig or self.build is None:
                self.store = st.load(self.root)
                self.build = build.Build(self.store)
                self.sig = sig
            return self.build

    def has_thread(self) -> bool:
        return (self.root / "thread").is_dir()


def file_of(b: build.Build, source: str):
    """(repo path the source lives in, True when the value comes from the in-memory build rather than the file)."""
    if source == "snapshot":
        return st.SNAPSHOT_PATH, False
    if source in b.store.files:
        return b.store.files[source], False
    if source.startswith("req.") and "/" not in source:
        return f"requirements/{source}.yaml", False
    in_memory = (source.startswith("thread/derived/") and source.endswith(".json")) or source == "thread/graph.json"
    return source, in_memory


def resolve(b: build.Build, address: str) -> dict:
    try:
        source, pointer = addr.parse(address)
    except ValueError as e:
        return {"address": address, "resolves": False, "reason": str(e)}
    path, in_memory = file_of(b, source)
    out = {"address": address, "source": source, "pointer": pointer, "file": path, "in_memory": in_memory, "thread_errors": len(b.errors)}
    ok, value = b.resolve(address)
    if not ok:
        return {**out, "resolves": False, "reason": b.why_unresolved(address)}
    text = addr.canonical(value)
    out.update({"resolves": True, "hash": addr.hash_value(value), "bytes": len(text.encode("utf-8"))})
    if len(text.encode("utf-8")) <= VALUE_MAX:
        out["value"] = value
    else:
        out["value_omitted"] = f"the value is {len(text.encode('utf-8'))} bytes of canonical JSON; open the file to read it"
    return out
