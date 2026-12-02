"""
The thread as the app sees it (thread viewer brief 1, T3 and T8): a tools/thread store and build, cached on the signature of the thread's
inputs (the records, stamps and decisions directories, the snapshot, the model and the polarity file) and on the repo index's version, so a
change to any tracked file an address reads also rebuilds. Every address resolves through Build.resolve, address_hash and why_unresolved,
the functions `fy thread` uses; nothing here re-derives what the library derives.

T8's documents (graph, record, status, why) are read from the generated files as written where the brief says "as written", and otherwise
from the build. Each carries `behind`: null when the generated thread is what `fy thread build` would write now, else the brief's message and
the generated paths a build would write or remove. "Behind its inputs" is decided by content, not file times: a checkout or a touch changes
a time and nothing a build would write.
"""
from __future__ import annotations

import json
import os
import re
import threading
import time
from pathlib import Path

from thread import addr, build
from thread import store as st

INPUT_DIRS = (st.RECORDS_DIR, st.STAMPS_DIR, st.DECISIONS_DIR)
INPUT_FILES = (st.SNAPSHOT_PATH, st.MODEL_PATH, build.POLARITY_PATH)
FRESH_S = 0.5  # s: within this long of the last check the cached build is reused without walking the inputs again (as the repo index)
VALUE_MAX = 256 * 1024  # bytes of canonical JSON: a larger value is answered by its hash and size only, never clipped
BEHIND = "the generated thread is behind its inputs: run `python tools/fy thread build`"
GRAPH_PATH = "thread/graph.json"
STATUS_PATH = "thread/STATUS.md"
GENERATED_DIRS = ("thread/derived", "thread/dossiers")  # write_outputs removes a file here that the build no longer makes
STAMP_ID = re.compile(r"([0-9]{4})([0-9]{2})([0-9]{2})-([0-9]{2})([0-9]{2})")  # thread-stamp/1's pattern; the id encodes the time (CONVENTIONS section 6)
REWORK = ("stale", "drifted", "unknown")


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

    # ---- T8: is the generated thread behind its inputs?
    def _outputs_sig(self):
        files = []
        for rel in (GRAPH_PATH, STATUS_PATH):
            try:
                s = (self.root / rel).stat()
                files.append((rel, s.st_mtime_ns, s.st_size))
            except OSError:
                files.append((rel, None))
        return tuple(files), tuple(_tree_sig(self.root / d) for d in GENERATED_DIRS)

    def behind(self) -> dict | None:
        """None when every generated thread file holds what a fresh build would write and none is left over; else the message, the paths
        that differ (sorted) and the thread's error count (a thread with errors cannot be rebuilt, so it is behind whatever is written)."""
        b = self.get()
        key = (self.sig, self._outputs_sig())
        with self.lock:
            if getattr(self, "_behind_key", None) == key:
                return self._behind
        if b.errors:
            out = {"message": BEHIND, "outputs": [], "errors": len(b.errors)}
        else:
            differ = []
            for rel, data in b.outputs.items():
                try:
                    if (self.root / rel).read_bytes() != data:
                        differ.append(rel)
                except OSError:
                    differ.append(rel)
            for d in GENERATED_DIRS:
                base = self.root / d
                if base.is_dir():
                    differ += [f"{d}/{p.name}" for p in base.iterdir() if p.is_file() and f"{d}/{p.name}" not in b.outputs]
            out = {"message": BEHIND, "outputs": sorted(differ), "errors": 0} if differ else None
        with self.lock:
            self._behind_key, self._behind = key, out
        return out

    def written(self, rel: str, b: build.Build):
        """(the generated file's bytes as written, "file"), else the fresh build's bytes ("build"), else (None, None)."""
        try:
            return (self.root / rel).read_bytes(), "file"
        except OSError:
            data = b.outputs.get(rel)
            return (data, "build") if data is not None else (None, None)


# ---- T8: the thread API's documents

def stamp_time(name: str):
    """'YYYY-MM-DDTHH:MM' from a stamp id (the id encodes the time), or None for a name that is not one."""
    m = STAMP_ID.fullmatch(name)
    return f"{m[1]}-{m[2]}-{m[3]}T{m[4]}:{m[5]}" if m else None


def graph_doc(cache: ThreadCache) -> dict:
    b = cache.get()
    data, source = cache.written(GRAPH_PATH, b)
    return {"graph": json.loads(data) if data is not None else None, "graph_source": source, "behind": cache.behind()}


def stamps_of(b: build.Build, work: str) -> list:
    """Every schema-valid stamp of a work item, newest first; the newest by name is the baseline (CONVENTIONS section 8)."""
    out = []
    for i, (name, d) in enumerate(reversed(b.store.stamps.get(work, []))):
        out.append({"stamp": name, "file": f"{st.STAMPS_DIR}/{work}/{name}.json", "time": stamp_time(name), "baseline": i == 0,
                    "pinned": d["pinned"], "by": d["by"], "note": d["note"], "consumes": [{"address": c["address"], "hash": c["hash"]} for c in d["consumes"]]})
    return out


def work_of_output(b: build.Build, path: str) -> list:
    """T11's addition (Amendment 1): the work items whose `output` is this path, each with its work status and baseline stamp and, per
    consumed address, the hash that stamp recorded beside the hash now. Empty when the thread has errors (no work status is derived)."""
    out = []
    if b.errors:
        return out
    for w in sorted(b.work):
        d = b.docs.get(w) or {}
        if d.get("output") != path:
            continue
        wk = b.work[w]
        base = next((s for s in stamps_of(b, w) if s["baseline"]), None)
        stamped = {c["address"]: c["hash"] for c in (base or {}).get("consumes", [])}
        rows = []
        for a in d.get("consumes") or []:
            cur, was = b.address_hash(a), stamped.get(a)
            state = "does not resolve" if cur is None else "not in the stamp" if was is None else "unchanged" if cur == was else "moved since the stamp"
            rows.append({"address": a, "stamped": was, "current": cur, "state": state})
        out.append({"work": w, "status": wk["status"], "stamp": wk["stamp"], "pinned": wk["pinned"], "rows": rows,
                    "moved": sum(r["state"] != "unchanged" for r in rows)})
    return out


def rework_of(b: build.Build) -> dict:
    """T11's rework count: stale, drifted and unknown work items; unsourced-consumption warnings; budgets OVER; proposed records that an
    active work item consumes; thread errors. The parts and their sum."""
    work = sum(w["status"] in REWORK for w in getattr(b, "work", {}).values()) if not b.errors else 0  # with errors nothing is derived
    unsourced = sum(i.code == "unsourced-consumption" for i in b.warnings)
    budgets = (getattr(b, "budgets", None) or {}) if not b.errors else {}
    over = sum(1 for s in (budgets.get("segments") or {}).values() if s.get("over")) + (1 if (budgets.get("body") or {}).get("over") else 0)
    proposed = set()
    for w, r in b.recs.items():
        if r["kind"] == "work_item" and r["status"] == "active":
            for a in (b.docs.get(w) or {}).get("consumes") or []:
                t = b._record_of_address(a)
                if t in b.recs and b.recs[t]["status"] == "proposed":
                    proposed.add(t)
    parts = {"work": work, "unsourced_consumption": unsourced, "over": over, "proposed_consumed": len(proposed), "errors": len(b.errors)}
    return {**parts, "total": sum(parts.values()), "proposed_records": sorted(proposed)}


def record_doc(cache: ThreadCache, id: str):
    """The record's page data, or None when no record has the id."""
    b = cache.get()
    s = b.store
    if id not in s.records:
        return None
    rec, rel = s.records[id], s.files[id]
    out = {"id": id, "kind": rec.get("kind"), "status": rec.get("status"), "file": rel,
           "authored": (cache.root / rel).read_bytes().decode("utf-8"), "behind": cache.behind(),
           "problems": [i for i in _issues(b) if id in i["ids"]]}  # T19 (G-C11): the build's errors and warnings that name this record
    for key, path in (("derived", f"thread/derived/{id}.json"), ("dossier", f"thread/dossiers/{id}.md")):
        data, source = cache.written(path, b)
        out[key] = None if data is None else (json.loads(data) if key == "derived" else data.decode("utf-8"))
        out[f"{key}_file"], out[f"{key}_source"] = path, source
    if out["kind"] == "work_item":
        out["stamps"] = stamps_of(b, id)
        # T10: each consumed address with its source and its hash now (no values; the address page has them), in the record's order
        out["consumed"] = []
        for a in (b.docs.get(id) or rec).get("consumes") or []:
            r = resolve(b, a)
            out["consumed"].append({"address": a, "source": r.get("source"), "resolves": r["resolves"], "hash": r.get("hash")})
    return out


def _issues(b) -> list:
    return [i.to_dict() for i in sorted(b.issues, key=lambda i: (i.level, i.code, i.ids, i.message))]  # STATUS.md's order


def status_doc(cache: ThreadCache) -> dict:
    """STATUS.md's sections as data, from the build (render.Context.status is the Markdown of the same fields)."""
    b = cache.get()
    by_kind = {}
    for r in b.recs.values():
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
    rework = [{"id": i, "status": w["status"], "stamp": w["stamp"], "pinned": w["pinned"], "moved": w["moved"]}
              for i, w in sorted(b.work.items()) if w["status"] in REWORK]
    unsourced = []
    if not b.errors:
        for i, srec in sorted(b.sourcing.items()):
            if srec["sourcing"] == "unsourced":
                unsourced.append({"id": i, "consumers": [{"id": w, "status": b.recs[w]["status"], "work_status": b.work[w]["status"]} for w in b.docs[i]["consumed_by"]]})
    return {"summary": {"records": len(b.recs), "work_items": len(b.work), "rework": len(rework), "errors": len(b.errors), "warnings": len(b.warnings)},
            "by_kind": by_kind, "rework": rework, "budgets": None if b.errors else b.budgets, "unsourced": unsourced,
            "proposed": [{"id": i, "kind": r["kind"]} for i, r in sorted(b.recs.items()) if r["status"] == "proposed"],
            "problems": _issues(b), "rework_count": rework_of(b), "behind": cache.behind()}


TAGS_PATH = "roadmap/tags.yaml"
SCENE_KEYS = ("of", "output", "sides", "path", "housed_in")  # read as the record (or its derived document) gives them; `path` keeps its order


def scene_doc(cache: ThreadCache) -> dict:
    """What the graph page lays out and lights by beyond graph.json and the status document (Amendment 2): per record its purpose, the
    SCENE_KEYS it has, energy_j for an energy-defined load case (its `source` gives one), and the sources of its consumed addresses with a
    count each; whether params/snapshot.meta.json exists (the thread view's first station); and roadmap/tags.yaml's region colours."""
    import yaml
    b = cache.get()
    recs = {}
    for i in sorted(b.store.records):
        d = b.docs.get(i) or b.store.records[i]
        r = {"purpose": d.get("purpose")}
        for k in SCENE_KEYS:
            if d.get(k) is not None:
                r[k] = d[k]
        src = d.get("source")
        if isinstance(src, dict) and isinstance(src.get("energy_j"), (int, float)) and not isinstance(src.get("energy_j"), bool):
            r["energy_j"] = src["energy_j"]
        counts = {}
        for a in d.get("consumes") or []:
            try:
                s, _ = addr.parse(a)
            except ValueError:
                s = None
            if s is not None:
                counts[s] = counts.get(s, 0) + 1
        if counts:
            r["sources"] = dict(sorted(counts.items()))
        recs[i] = r
    regions = {}
    tags = cache.root / TAGS_PATH
    if tags.is_file():
        doc = yaml.safe_load(tags.read_text(encoding="utf-8")) or {}
        regions = dict(sorted(((doc.get("namespaces") or {}).get("region") or {}).items()))
    return {"records": recs, "sheet": (cache.root / "params" / "snapshot.meta.json").is_file(), "regions": regions, "behind": cache.behind()}


def why_doc(cache: ThreadCache, id: str):
    """(HTTP status, document). 200: {"why": what `fy thread why --json` prints, "behind"}; 404 no such record; 400 not a work item; 409 the
    thread has errors (the command prints them and exits 1)."""
    b = cache.get()
    if id not in b.store.records:
        return 404, {"error": f"no record {id!r}"}
    if b.errors:
        return 409, {"error": "the thread has errors, so no work status is derived", "errors": [i.to_dict() for i in b.errors], "behind": cache.behind()}
    r = b.recs.get(id)
    if r is None or r["kind"] != "work_item":
        return 400, {"error": f"{id} is not a work item ({b.store.records[id].get('kind')})"}
    return 200, {"why": {"id": id, **b.work[id], "unsourced": b.unsourced_of(id)}, "behind": cache.behind()}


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


def impact_doc(root, address=None, edits=None) -> dict:
    """T12: what `fy thread impact --json` answers for the address and the edits, on a store loaded fresh from the root, plus `graph`: the
    what-if as the graph page shows it (the edits, the status changes and, per work item, its moved addresses after the edits). A bad
    address or edit raises ValueError with the library's own message. Nothing is written."""
    from thread import impact as imp
    store = st.load(root)
    out = {}
    if address:
        out["impact"] = imp.impact(store, address)
    if edits:
        w = imp.whatif(store, edits)
        out["whatif"] = w
        moved = {}
        if not w["errors"]:
            edited = store.edited()
            for a, v in [imp.parse_edit(e) for e in edits]:
                st.apply_edit(edited, a, v)
            after = build.Build(edited)
            moved = {i: [m["address"] for m in x["moved"]] for i, x in sorted(after.work.items()) if x["moved"]}
        out["graph"] = {"edits": list(edits), "status_changes": w["status_changes"], "moved": moved}
    return out


LINEAGE_DEPTH = 4  # T13: upstream through work items' outputs, at most this many work items deep


def _source(a: str):
    try:
        return addr.parse(a)[0]
    except ValueError:
        return None


def lineage_doc(cache: ThreadCache, path: str) -> dict:
    """T13: a file's lineage. Upstream: the work item whose `output` is the file, its consumed addresses grouped by source with each source's
    file, and, where that file is itself a work item's output, its upstream in turn, to LINEAGE_DEPTH work items. Downstream: the work items
    consuming addresses into the file, and the generated outputs the thread build records as built from it (Build.sources). A source's file
    is where file_of puts it (`snapshot` is params/snapshot.csv; a record id its YAML)."""
    b = cache.get()
    writers = {}
    for w in sorted(b.recs):
        if b.recs[w]["kind"] == "work_item" and (b.docs.get(w) or {}).get("output"):
            writers.setdefault(b.docs[w]["output"], []).append(w)

    def up(p, depth, seen):
        out = []
        for w in writers.get(p, []):
            groups = {}
            for a in (b.docs.get(w) or {}).get("consumes") or []:
                groups.setdefault(_source(a), []).append(a)
            sources = []
            for src in sorted(groups, key=lambda x: (x is None, x or "")):
                f = file_of(b, src)[0] if src is not None else None
                deeper = up(f, depth + 1, seen | {p}) if f and f in writers and f not in seen and depth + 1 < LINEAGE_DEPTH else []
                sources.append({"source": src, "file": f, "addresses": groups[src], "upstream": deeper, "cut": bool(f in writers and depth + 1 >= LINEAGE_DEPTH)})
            out.append({"work": w, "status": (b.work.get(w) or {}).get("status") if not b.errors else None, "sources": sources})
        return out

    def into(a):
        src = _source(a)
        return src is not None and file_of(b, src)[0] == path
    consumers = []
    for w in sorted(b.recs):
        if b.recs[w]["kind"] == "work_item":
            hits = [a for a in (b.docs.get(w) or {}).get("consumes") or [] if into(a)]
            if hits:
                consumers.append({"work": w, "addresses": hits})
    outputs = [{"output": o, "addresses": sorted(a for a in srcs if into(a))} for o, srcs in sorted(b.sources.items()) if any(into(a) for a in srcs)]
    return {"path": path, "upstream": up(path, 0, frozenset()), "downstream": {"work": consumers, "outputs": outputs},
            "depth": LINEAGE_DEPTH, "thread_errors": len(b.errors), "behind": cache.behind()}
