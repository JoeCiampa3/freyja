"""
What a file page needs beyond the bytes (thread viewer brief 1, T5), each read by the library that owns it: YAML and front matter through
PyYAML as tools/thread reads records (normalised to plain JSON), a CSV through tools/thread's own CSV source parser (CONVENTIONS section 3:
first column the key, `#` lines skipped), an STL through tools/envelope/registry.read_stl, and a `consumes` list checked against the
thread build's current hashes.
"""
from __future__ import annotations

import csv
import json

import yaml

from thread import addr
from thread import store as st

FRONT_MAX = 64 * 1024  # bytes of front matter parsed for the key-value panel
CHAR_SCHEMA = "segment-characterization/1"  # its writer (tools/characterization/writer.py) defines `inputs` as the hash of {address: hash} over consumes


def extras(path: str, doc: dict, data: bytes, thread_build) -> dict:
    """Fields added to /api/ui/file's answer for a text or STL file."""
    out = {}
    if doc.get("binary"):
        if path.lower().endswith(".stl"):
            out["stl"] = stl_facts(data)
        return out
    text = doc["content"]
    parsed = None
    if path.endswith(".md"):
        fm = front_matter(text)
        if fm is not None:
            out["front_matter"] = fm
    elif path.endswith((".yaml", ".yml")):
        try:
            parsed = st.normalise(yaml.load(text, Loader=st._YAML_LOADER))
            out["data"] = parsed
        except (yaml.YAMLError, ValueError) as e:
            out["parse_error"] = str(e).splitlines()[0]
    elif path.endswith(".json"):
        try:
            parsed = json.loads(text)
        except ValueError as e:
            out["parse_error"] = str(e)
    elif path.endswith(".csv"):
        out["table"] = csv_table(text, path)
    if isinstance(parsed, dict) and isinstance(parsed.get("consumes"), list) and thread_build is not None:
        out["consumes_check"] = consumes_check(parsed, thread_build())
    return out


def front_matter(text: str):
    """{"data": mapping} or {"error": text} for a Markdown file opening with ---, else None."""
    if not text.startswith("---"):
        return None
    m = st.FRONT_MATTER.match(text[:FRONT_MAX])
    if m is None:
        return {"error": "unclosed front matter"}
    try:
        data = yaml.load(m.group(1), Loader=st._YAML_LOADER)
    except (yaml.YAMLError, ValueError) as e:
        return {"error": str(e).splitlines()[0]}
    return {"data": st.normalise(data)} if isinstance(data, dict) else {"error": "front matter is not a mapping"}


def csv_table(text: str, path: str) -> dict:
    """The rows as written (header first), and the address source's parse: whether it parses, and why not (tools/thread's csv_doc)."""
    lines = [ln for ln in text.splitlines() if ln.strip() and not ln.startswith("#")]  # the rule csv_doc applies, kept for display order
    rows = list(csv.reader(lines))
    try:
        st.csv_doc(text, path)
        error = None
    except ValueError as e:
        error = str(e)
    return {"header": rows[0] if rows else [], "rows": rows[1:], "error": error}


def stl_facts(data: bytes) -> dict:
    import os
    import tempfile

    from envelope import registry
    fd, tmp = tempfile.mkstemp(suffix=".stl")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        try:
            v, faces = registry.read_stl(tmp)
        except ValueError as e:
            return {"error": str(e).split(": ", 1)[-1]}
    finally:
        os.unlink(tmp)
    return {"triangles": int(len(faces)), "vertices": int(len(v)), "bounds_min": [float(x) for x in v.min(axis=0)] if len(v) else None,
            "bounds_max": [float(x) for x in v.max(axis=0)] if len(v) else None, "units": "as the file holds (CAD exports: mm, model body frame)"}


def consumes_check(doc: dict, b) -> dict:
    """Each consumed address against the thread build's current hash. Entries {address, hash} say unchanged or moved since written; plain
    address strings carry no hash, so only the whole is compared, through the `inputs` banner when it is the hash of {address: hash}."""
    rows, plain = [], []
    for c in doc["consumes"]:
        if isinstance(c, dict) and isinstance(c.get("address"), str):
            cur = b.address_hash(c["address"])
            state = "does not resolve" if cur is None else ("unchanged" if cur == c.get("hash") else "moved since written")
            rows.append({"address": c["address"], "written": c.get("hash"), "current": cur, "state": state})
        elif isinstance(c, str):
            cur = b.address_hash(c)
            plain.append(c)
            rows.append({"address": c, "written": None, "current": cur, "state": "does not resolve" if cur is None else "no hash recorded"})
    out = {"rows": rows, "moved": sum(r["state"] == "moved since written" for r in rows), "unresolved": sum(r["state"] == "does not resolve" for r in rows)}
    if plain and doc.get("schema") == CHAR_SCHEMA and isinstance(doc.get("inputs"), str) and doc["inputs"].startswith("sha256:"):
        now = "sha256:" + addr.hash_value({a: b.address_hash(a) for a in plain})
        out["whole"] = {"written": doc["inputs"], "current": now, "state": "unchanged" if now == doc["inputs"] else "moved since written",
                        "rule": "the inputs banner is the hash of {address: address hash} over consumes"}
    return out
