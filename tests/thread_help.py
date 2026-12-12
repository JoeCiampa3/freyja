"""
Helpers for the thread tests: copy the hand-written base root (a tiny model and snapshot with valid records), overlay a fixture directory on
it, write records and stamps, and load the library from tools/.
"""
import json
import shutil
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"), str(REPO / "sim" / "scripts")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

FIXTURES = Path(__file__).parent / "fixtures" / "thread"
BASE = FIXTURES / "base"


def make_root(dest, overlay=None):
    """A copy of the base root, with the files of `overlay` (a directory) copied over it."""
    dest = Path(dest)
    shutil.copytree(BASE, dest, dirs_exist_ok=True)
    if overlay is not None:
        shutil.copytree(overlay, dest, dirs_exist_ok=True)
    return dest


def write_record(root, **fields):
    """Write thread/records/<id>.yaml with the common fields defaulted."""
    fields.setdefault("schema", "thread-record/2")
    fields.setdefault("status", "proposed")
    fields.setdefault("purpose", "A test record.")
    p = Path(root) / "thread" / "records" / f"{fields['id']}.yaml"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(fields, sort_keys=True), encoding="utf-8", newline="\n")
    return p


def edit_record(root, id, **changes):
    p = Path(root) / "thread" / "records" / f"{id}.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    for k, v in changes.items():
        if v is None:
            doc.pop(k, None)
        else:
            doc[k] = v
    p.write_text(yaml.safe_dump(doc, sort_keys=True), encoding="utf-8", newline="\n")


def edit_snapshot(root, key, value):
    p = Path(root) / "params" / "snapshot.csv"
    lines = p.read_text(encoding="utf-8").splitlines()
    out = [f"{key},{value},{ln.split(',', 2)[2]}" if ln.startswith(key + ",") else ln for ln in lines]
    p.write_text("\n".join(out) + "\n", encoding="utf-8", newline="\n")


def codes(issues):
    return sorted(i.code for i in issues)


RESTAMP = "99991231-2359"  # sorts after any real stamp, so it is each work item's baseline


def restamped(monkeypatch, root=REPO):
    """Load `root`'s thread as if every stale work item had just been restamped, in memory only (nothing is written): each gets a stamp
    named RESTAMP of its current `consumes`, as `build.write_stamp` would write it. The app tests that read the real repo's work items use
    it, so they test the app on the real thread in a known state instead of on whether Joe has restamped since the last sheet propagation
    (memo 111; the rework queue itself is reported by thread/STATUS.md and the STATE line). The app's generated files are served from that
    build too."""
    from thread import addr, build, store as st
    real = st.load
    target = Path(root).resolve()

    def load(r):
        s = real(r)
        if Path(r).resolve() != target:
            return s
        b = build.Build(s)
        for work, item in b.work.items():
            if item["status"] != "stale":
                continue
            rows = []
            for a in b.recs[work]["consumes"]:
                ok, value = b.resolve(a)
                assert ok, a
                rows.append({"address": a, "hash": addr.hash_value(value), "value": value if len(addr.canonical(value)) <= build.VALUE_BYTES else None})
            last = s.stamps[work][-1][1]
            s.stamps[work].append((RESTAMP, {**last, "stamp": RESTAMP, "consumes": rows, "note": "restamped in memory by a test", "pinned": False}))
        return s

    monkeypatch.setattr(st, "load", load)
    # The app serves the generated files as written (thread/graph.json, thread/derived/, STATUS.md), which hold the unrestamped statuses: serve
    # the restamped build's outputs in their place, and so nothing is behind them.
    from ui import threadview
    written, behind = threadview.ThreadCache.written, threadview.ThreadCache.behind

    def ours(cache):
        return Path(cache.root).resolve() == target

    monkeypatch.setattr(threadview.ThreadCache, "written",
                        lambda self, rel, b: (b.outputs[rel], "file") if ours(self) and rel in b.outputs else written(self, rel, b))
    monkeypatch.setattr(threadview.ThreadCache, "behind", lambda self: None if ours(self) else behind(self))
