"""landmarks.json (`landmarks/1`): vertex picks on the 13,380-vertex MakeHuman body, made in tools/landmark-picker.

`fy envelope landmarks [--write]` (workbench brief 1, T10) reads one document from stdin, validates it and, with --write, writes it to its
one home, data/makehuman/landmarks.json, in the picker's own export format. Anything that does not validate is refused and nothing is
written. The workbench's Pickers pane saves through it (the `envelope.landmarks` action).
"""
from __future__ import annotations

import json
from pathlib import Path

SCHEMA = "landmarks/1"
TOPOLOGY = 13380
HOME = Path("data") / "makehuman" / "landmarks.json"
# ASIS_R/ASIS_L: right and left anterior superior iliac spine. SACRAL_MID: midline skin point at PSIS level (stands in for MPSIS).
# EPI_MED_R/EPI_LAT_R: right medial and lateral femoral epicondyle (skin).
REQUIRED = ("ASIS_R", "ASIS_L", "SACRAL_MID", "EPI_MED_R", "EPI_LAT_R")


def validate(doc) -> list[str]:
    """Every problem with a landmarks document, as text; an empty list means valid."""
    if not isinstance(doc, dict):
        return ["document is not an object"]
    out = []
    if doc.get("schema") != SCHEMA:
        out.append(f"schema is {doc.get('schema')!r}, expected {SCHEMA!r}")
    if doc.get("topology") != TOPOLOGY or isinstance(doc.get("topology"), bool):
        out.append(f"topology is {doc.get('topology')!r}, expected {TOPOLOGY}")
    lm = doc.get("landmarks")
    if not isinstance(lm, dict):
        return out + ["landmarks is missing or not an object"]
    for name in REQUIRED:
        if name not in lm:
            out.append(f"{name}: missing")
            continue
        v = lm[name].get("vertex") if isinstance(lm[name], dict) else None
        if not isinstance(v, int) or isinstance(v, bool) or not 0 <= v < TOPOLOGY:
            out.append(f"{name}: vertex {v!r} is not an integer in [0, {TOPOLOGY})")
    return out


def text_of(doc) -> str:
    """The file's text: the picker's export format (two-space indent, a final newline)."""
    return json.dumps(doc, indent=2) + "\n"


def run(root, stdin_text: str, write: bool, say) -> int:
    """`fy envelope landmarks [--write]`: 0 when the document validates (and, with write, was written), 1 when it is refused."""
    try:
        doc = json.loads(stdin_text)
    except ValueError as e:
        say(f"fy envelope landmarks: refused: stdin is not JSON ({e})")
        return 1
    problems = validate(doc)
    if problems:
        for p in problems:
            say(f"fy envelope landmarks: refused: {p}")
        return 1
    n = len(doc["landmarks"])
    if not write:
        say(f"valid {SCHEMA} with {n} landmarks; --write would write {HOME.as_posix()}")
        return 0
    path = Path(root) / HOME
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text_of(doc), encoding="utf-8", newline="\n")
    say(f"wrote {HOME.as_posix()} ({n} landmarks)")
    return 0
