"""
The Tests page's data (workbench brief 1, T11): the last outcome of every test file, as tools/testkit recorded it in .fy-cache/ (gitignored,
per clone). Joe allowed the app to read this third gitignored area, read-only, on 2026-12-15 (memo 126b, decision 1).

    tests_doc   from .fy-cache/deps.json each file's outcomes counted, its seconds and wall time, and why the tracer cannot follow it (its
                untraceable reasons) or which allow.py entries admitted its children; failing files first, then untraceable ones, then the
                longest; from last-all.json the last `fy test --all` (its commit, whether that is HEAD now, and counts); trace-holes.txt's
                lines, if a full run
                wrote one

Only the three files named in FILES are read, and nothing is written. A record says what the last run of that file found; whether it would
be selected now is the testkit's question (`fy test` answers it), not this page's.
"""
import json
from pathlib import Path

from . import repo

CACHE = ".fy-cache"
FILES = ("deps.json", "last-all.json", "trace-holes.txt")
OUTCOMES = ("passed", "failed", "error", "skipped", "xfailed", "xpassed")
HOLES_MAX = 400  # lines of trace-holes.txt shown; the page says when there are more


def _read(root, name):
    p = Path(root) / CACHE / name
    return p.read_text(encoding="utf-8") if p.is_file() else None


def tests_doc(root) -> dict:
    root = Path(root)
    deps_name, last_name, holes_name = FILES
    doc = {"cache": CACHE, "exists": False, "message": None, "written_s": None, "files": [], "totals": None, "last_all": None, "holes": [],
           "holes_more": 0}
    text = _read(root, deps_name)
    if text is None:
        doc["message"] = f"no {CACHE}/{deps_name}: `fy test` writes it."
        return doc
    doc["exists"] = True
    doc["written_s"] = int((root / CACHE / deps_name).stat().st_mtime)
    try:
        files = json.loads(text)["files"]
        if not isinstance(files, dict):
            raise ValueError("files is not an object")
    except (ValueError, KeyError, TypeError) as e:
        doc["message"] = f"{CACHE}/{deps_name} does not parse ({e}); `fy test --all` rewrites it."
        return doc
    rows = []
    for name, rec in files.items():
        outcomes = (rec or {}).get("outcomes") or {}
        counts = {o: 0 for o in OUTCOMES}
        for v in outcomes.values():
            if v in counts:
                counts[v] += 1
        rows.append({"file": name, "counts": counts, "tests": len(outcomes), "seconds": rec.get("seconds"), "wall": rec.get("wall"),
                     "untraceable": list(rec.get("untraceable") or []), "children": list(rec.get("children") or [])})
    rows.sort(key=lambda r: (-(r["counts"]["failed"] + r["counts"]["error"] > 0), -bool(r["untraceable"]), -(r["wall"] or 0), r["file"]))
    doc["files"] = rows
    totals = {"files": len(rows), "tests": sum(r["tests"] for r in rows)}
    totals.update({o: sum(r["counts"][o] for r in rows) for o in OUTCOMES})
    totals["untraceable"] = sum(1 for r in rows if r["untraceable"])
    doc["totals"] = totals
    last = _read(root, last_name)
    if last is not None:
        try:
            j = json.loads(last)
            o = j.get("outcomes") or {}
            full = str(j.get("head", ""))
            now = repo.git(root, "rev-parse", "HEAD")  # None outside a git repo
            doc["last_all"] = {"head": full[:12], "tests": len(o), "failed": sum(1 for v in o.values() if v in ("failed", "error")),
                               "is_head": None if now is None else now.strip() == full}
        except (ValueError, AttributeError):
            doc["last_all"] = {"head": None, "tests": 0, "failed": 0, "error": f"{CACHE}/{last_name} does not parse"}
    holes = _read(root, holes_name)
    if holes:
        lines = [l for l in holes.splitlines() if l.strip()]
        doc["holes"], doc["holes_more"] = lines[:HOLES_MAX], max(0, len(lines) - HOLES_MAX)
    return doc
