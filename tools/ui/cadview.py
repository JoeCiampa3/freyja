"""
The CAD pane's data (docs/briefs/architecture/workbench-brief1.md, T9): every tracked binding directly in cad/bindings/, parsed, with the
sidecar the bridge wrote for it (cad/sidecars/<part>.json) as it is. Nothing is validated or re-derived here: `fy cad validate` judges a
binding, the thread build judges drift and work status, and the page checks the served STL against the sidecar's triangle count and
sha256. A binding that does not parse is listed with its error, never dropped. Tracked files only; imports neither the bridge nor adsk.
"""
import json
from pathlib import Path

import yaml

BINDINGS = "cad/bindings/"
SIDECARS = "cad/sidecars/"


def parts_doc(root, paths) -> dict:
    root, tracked = Path(root), set(paths)
    parts = []
    for p in sorted(tracked):
        rest = p[len(BINDINGS):] if p.startswith(BINDINGS) else ""
        if not rest.endswith(".yaml") or "/" in rest:
            continue
        stem = rest[:-len(".yaml")]
        entry = {"part": stem, "binding_file": p, "binding": None, "error": None, "sidecar_file": SIDECARS + stem + ".json", "sidecar": None,
                 "sidecar_error": None, "stl": None}
        try:
            doc = yaml.safe_load((root / p).read_text(encoding="utf-8"))
            if isinstance(doc, dict):
                entry["binding"] = doc
            else:
                entry["error"] = f"{rest}: not a mapping"
        except (OSError, UnicodeDecodeError, yaml.YAMLError) as e:
            entry["error"] = f"{rest}: {e}"
        if entry["sidecar_file"] in tracked:
            try:
                entry["sidecar"] = json.loads((root / entry["sidecar_file"]).read_text(encoding="utf-8"))
            except (OSError, ValueError) as e:
                entry["sidecar_error"] = f"{entry['sidecar_file']}: {e}"
        stl = (((entry["sidecar"] or {}).get("exports") or {}).get("stl") or {}).get("path")
        if isinstance(stl, str):
            entry["stl"] = {"path": stl, "tracked": stl in tracked}
        parts.append(entry)
    return {"parts": parts}
