"""
The id grammar the app links (thread viewer brief 1, rule 1 and G-A7), and the registry of known ids.

An id is found only as a whole token under tools/roadmap/refs.token_re's rule: bounded on both sides by characters outside [a-z0-9_.-], and a
full stop that ends a sentence (not followed by another id character) does not extend it. A token that ends in a file extension
(`seg.upper_arm.yaml`) is a file name, not an id. static/logic.js carries the same grammar (ID_RE there); tests/test_ui_linker.py checks that
the two find the same occurrences as token_re over every Markdown file of the repo.
"""
from __future__ import annotations

import re
from urllib.parse import quote

KINDS = (  # (kind, pattern); the order is the order of the alternation, which the token rule makes irrelevant to what is found
    ("node", r"rm\.[a-z0-9-]+"),
    ("decision", r"adr-[0-9]{4}"),
    ("record", r"(?:seg|jnt|part|if|lc|hn|work)\.[a-z0-9_.-]*[a-z0-9_-]"),
    ("check", r"check\.[a-z0-9_.-]*[a-z0-9_-]"),
    ("requirement", r"req\.[a-z0-9_.-]*[a-z0-9_-]"),
    ("run", r"run\.[0-9]{8}-[0-9]{4}-[a-z0-9_.-]*[a-z0-9_-]"),
    ("gait", r"gait\.[0-9]{8}-[0-9]{4}-[a-z0-9_.-]*[a-z0-9_-]"),
    ("memo", r"memo[0-9]+[a-z]?"),
)
BEFORE = r"(?<![a-z0-9_.-])"
AFTER = r"(?![a-z0-9_-])(?!\.[a-z0-9_-])"
ID_RE = re.compile(BEFORE + "(?:" + "|".join(p for _, p in KINDS) + ")" + AFTER)
FILE_EXT = re.compile(r"\.(?:md|ya?ml|json|csv|py|js|html|txt|stl|step|png|svg|xml|obj|npz|ini|cmd)$")
_KIND_RES = [(k, re.compile(p)) for k, p in KINDS]


def kind_of(token: str):
    """The kind an id-shaped token would have, or None when it is not one."""
    if not isinstance(token, str) or FILE_EXT.search(token):
        return None
    for k, rx in _KIND_RES:
        if rx.fullmatch(token):
            return k
    return None


def find(text: str) -> list:
    """[{id, kind, start, end}] of every id-shaped token, in order."""
    out = []
    for m in ID_RE.finditer(text):
        t = m.group(0)
        if FILE_EXT.search(t):
            continue
        out.append({"id": t, "kind": kind_of(t), "start": m.start(), "end": m.end()})
    return out


def enc(s: str) -> str:
    """encodeURIComponent, for the hash routes."""
    return quote(s, safe="!~*'()")


def memo_id(filename: str):
    """memo76 from memo76-upper-arm-characterization-file.md, memo1b from memo1b.md; None for other files."""
    m = re.fullmatch(r"(memo[0-9]+[a-z]?)(?:-.*)?\.md", filename)
    return m.group(1) if m else None
