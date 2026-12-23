"""
The Pickers pane's data (docs/briefs/architecture/workbench-brief1.md, T10).

    picker_csp   the landmark picker's own policy (Joe's choice, 2026-12-15): the app's CSP with script-src 'self' plus the sha256 of
                 each inline <script> of the file as served, and frame-ancestors 'self', so the page can sit in the app's iframe and run
                 its one inline script and nothing else inline; every other response keeps the app's CSP
    body_doc     the body the pane hands the picker: data/makehuman/freyja-body-v3.obj (the mesh `fy envelope build` reads) and Joe's
                 data/makehuman/landmarks.json, each only when tracked
    inspect_doc  the inspect bundles in data/envelope/cache/inspect/ (gitignored, written by `fy envelope build`): that directory and each
                 directory in it holding an inspect.json, their files, and whether each is older than the committed ledgers
    inspect_file one file of a bundle, by a name its directory lists

A bundle's age is the oldest modification time of the meshes the build writes into it (original.obj, conformed.obj, envelope_t5.obj;
inspect.json alone if none is there): `fy envelope free` rewrites inspect.json and adds free_*.obj later, so their times say nothing about
the build. The ledgers are the tracked YAML files directly in data/envelope/ that carry `inputs_sha256_12` (the ones `fy envelope build`
writes; Joe's reservations.yaml carries none). A bundle is stale when its age is older than the newest ledger's modification time: the
ledgers were written, checked out or pulled after the bundle was built. Modification times cannot tell a rewrite from a touch, so a touched
ledger reads stale; that errs towards naming the cache, never towards hiding it.

The only gitignored area read is data/envelope/cache/inspect/ (T4), read-only. Nothing here writes.
"""
import base64
import hashlib
import re
from pathlib import Path

from . import repo as repo_mod

PICKER = Path(__file__).resolve().parents[1] / "landmark-picker" / "index.html"
PICKER_THREE = PICKER.parent / "vendor" / "three.min.js"
BODY = "data/makehuman/freyja-body-v3.obj"
LANDMARKS = "data/makehuman/landmarks.json"
INSPECT = "data/envelope/cache/inspect"
LEDGER_DIR = "data/envelope/"
LEDGER_MARK = "inputs_sha256_12"
CORE = ("original.obj", "conformed.obj", "envelope_t5.obj")  # what `fy envelope build` writes into a bundle; loadBundle needs these and inspect.json
SUFFIXES = (".obj", ".json")
INLINE = re.compile(r"<script>(.*?)</script>", re.S)  # an inline script: a <script> tag with no attributes


class PickerError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


def picker_csp(html: str, app_csp: str) -> str:
    hashes = " ".join("'sha256-" + base64.b64encode(hashlib.sha256(s.encode("utf-8")).digest()).decode("ascii") + "'" for s in INLINE.findall(html))
    out = []
    for d in app_csp.split("; "):
        if d.startswith("script-src "):
            d = "script-src 'self'" + (" " + hashes if hashes else "")
        elif d.startswith("frame-ancestors "):
            d = "frame-ancestors 'self'"
        out.append(d)
    return "; ".join(out)


def _tracked(root, paths):
    if paths is not None:
        return set(paths)
    out = repo_mod.git(root, "ls-files", "-z")
    return {p for p in (out or "").split("\0") if p}


def body_doc(root, paths) -> dict:
    root, tracked = Path(root), _tracked(root, paths)
    if BODY not in tracked:
        raise PickerError(404, f"not found: {BODY} is not tracked")
    doc = {"mesh": BODY, "obj": (root / BODY).read_text(encoding="utf-8"), "landmarks_path": LANDMARKS, "landmarks": None, "landmarks_note": None}
    if LANDMARKS in tracked:
        doc["landmarks"] = (root / LANDMARKS).read_text(encoding="utf-8")
    elif (root / LANDMARKS).exists():
        doc["landmarks_note"] = f"{LANDMARKS} is not tracked yet (a save writes it; commit it to have the pane load it)"
    else:
        doc["landmarks_note"] = f"no {LANDMARKS} yet: the checklist starts empty"
    return doc


def _ledgers(root, tracked):
    out = []
    for p in sorted(tracked):
        rest = p[len(LEDGER_DIR):] if p.startswith(LEDGER_DIR) else ""
        if not rest.endswith(".yaml") or "/" in rest:
            continue
        try:
            if LEDGER_MARK in (root / p).read_text(encoding="utf-8"):
                out.append((int((root / p).stat().st_mtime), p))
        except OSError:
            continue
    return out


def _bundle_dirs(root):
    top = root / INSPECT
    dirs = [(".", top)] if (top / "inspect.json").is_file() else []
    dirs += [(d.name, d) for d in sorted(top.iterdir(), key=lambda d: d.name) if d.is_dir() and (d / "inspect.json").is_file()]
    return dirs


def _files(d):
    return [f for f in sorted(d.iterdir(), key=lambda f: f.name) if f.is_file() and f.suffix.lower() in SUFFIXES]


def inspect_doc(root, paths) -> dict:
    root = Path(root)
    ledgers = _ledgers(root, _tracked(root, paths))
    newest = max(ledgers) if ledgers else None
    doc = {"cache": INSPECT, "exists": (root / INSPECT).is_dir(), "bundles": [], "message": None,
           "ledgers": {"count": len(ledgers), "newest": newest[1] if newest else None, "newest_s": newest[0] if newest else None}}
    if not doc["exists"]:
        doc["message"] = f"no inspect cache: {INSPECT}/ is missing. `fy envelope build` writes it."
        return doc
    for bid, d in _bundle_dirs(root):
        files = _files(d)
        names = [f.name for f in files]
        core = [int(f.stat().st_mtime) for f in files if f.name in CORE] or [int((d / "inspect.json").stat().st_mtime)]
        built = min(core)
        b = {"id": bid, "path": INSPECT if bid == "." else f"{INSPECT}/{bid}", "files": [{"name": f.name, "bytes": f.stat().st_size} for f in files],
             "missing": [n for n in CORE if n not in names], "built_s": built, "stale": False, "behind_s": 0, "note": None}
        if newest and built < newest[0]:
            b["stale"], b["behind_s"] = True, newest[0] - built
            b["note"] = (f"older than the committed ledgers: its meshes were written {_span(newest[0] - built)} before {newest[1]}. "
                         "`fy envelope build` rewrites it.")
        doc["bundles"].append(b)
    if not doc["bundles"]:
        doc["message"] = f"no bundle in {INSPECT}/: no inspect.json there or in a directory in it. `fy envelope build` writes one."
    return doc


def _span(s):
    return f"{s} s" if s < 120 else f"{s / 60:.0f} min" if s < 7200 else f"{s / 3600:.1f} h" if s < 172800 else f"{s / 86400:.1f} days"


def inspect_file(root, bundle: str, name: str) -> Path:
    root = Path(root)
    if not bundle or not name:
        raise PickerError(400, "give bundle and name, once each")
    if not (root / INSPECT).is_dir():
        raise PickerError(404, f"not found: {INSPECT}/ is missing")
    d = dict(_bundle_dirs(root)).get(bundle)
    if d is None:
        raise PickerError(404, f"not found: no bundle {bundle}")
    f = next((f for f in _files(d) if f.name == name), None)
    if f is None:
        raise PickerError(404, f"not found: {name} is not in bundle {bundle}")
    return f
