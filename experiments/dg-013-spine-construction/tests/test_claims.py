"""dg-013: every check line in package/claims.md matches the package JSON it names.

The checker is dg-007's (tests/test_claims.py there), copied: `check: <file> :: <path> [<op> <term> ...] == <value>`; a numeric
value passes when the computed number rounds to it at the value's own number of decimals. dg-007's prose lint (every number in
a claim's prose must be cited) is not copied; the prose here was checked by hand against the check lines.

Run: python -m pytest experiments/dg-013-spine-construction/tests/test_claims.py -q -p no:cacheprovider   (offline, reads JSON only)
"""
import json
import math
import re
from pathlib import Path

import pytest

GOAL = Path(__file__).resolve().parents[1]
PKG = GOAL / "package"
CLAIMS = PKG / "claims.md"

CLAIM_RE = re.compile(r"^C(\d+):")
OPS = (" / ", " * ", " - ", " + ")
_cache = {}


def load(rel):
    p = PKG / rel
    if rel not in _cache:
        _cache[rel] = json.loads(p.read_text(encoding="utf-8"))
    return _cache[rel]


def split_path(path):
    toks, i = [], 0
    while i < len(path):
        c = path[i]
        if c == ".":
            i += 1
            continue
        if c == "[":
            j = path.index("]", i)
            inner = path[i + 1:j]
            if inner.startswith('"'):
                j = path.index('"]', i + 2) + 1
                toks.append(path[i + 2:j - 1])
                i = j + 1
            else:
                toks.append(int(inner))
                i = j + 1
            continue
        j = i
        while j < len(path) and path[j] not in ".[":
            j += 1
        toks.append(path[i:j])
        i = j
    return toks


def resolve(obj, path):
    for t in split_path(path):
        obj = obj[t]
    return obj


def parse_blocks(text):
    """[(claim id, prose lines, check lines, nocheck lines)] in file order."""
    blocks, cur = [], None
    for raw in text.splitlines():
        line = raw.strip()
        m = CLAIM_RE.match(line)
        if m:
            cur = {"id": int(m.group(1)), "prose": [line], "checks": [], "nochecks": []}
            blocks.append(cur)
            continue
        if cur is None:
            continue
        if line.startswith("#") or line.startswith("<!--"):
            cur = None
            continue
        if line.startswith("check:"):
            cur["checks"].append(line[len("check:"):].strip())
        elif line.startswith("nocheck:"):
            cur["nochecks"].append(line[len("nocheck:"):].strip())
        elif line:
            cur["prose"].append(line)
    return blocks


def eval_term(term, default_file):
    term = term.strip()
    if re.fullmatch(r"-?\d+(\.\d+)?", term):
        return float(term)
    m = re.fullmatch(r"len\((.+)\)", term)
    if m:
        return len(eval_term(m.group(1), default_file))
    if " :: " in term:
        f, p = term.split(" :: ", 1)
        return resolve(load(f.strip()), p.strip())
    raise ValueError("bad term: " + term)


def split_ops(lhs):
    """Split on the operators, but never inside a ["quoted key"] (keys such as "levers + knee 0.5 x5" hold one)."""
    parts, ops, start, i, quoted = [], [], 0, 0, False
    while i < len(lhs):
        if lhs.startswith('["', i):
            quoted = True
        elif quoted and lhs.startswith('"]', i):
            quoted = False
        if not quoted:
            op = next((o for o in OPS if lhs.startswith(o, i)), None)
            if op:
                parts.append(lhs[start:i])
                ops.append(op.strip())
                i += len(op)
                start = i
                continue
        i += 1
    parts.append(lhs[start:])
    return parts, ops


def evaluate(check):
    lhs, rhs = check.rsplit(" == ", 1)
    parts, ops = split_ops(lhs)
    x = eval_term(parts[0], None)
    for op, part in zip(ops, parts[1:]):
        y = eval_term(part, None)
        x = {"/": lambda a, b: a / b, "*": lambda a, b: a * b, "-": lambda a, b: a - b, "+": lambda a, b: a + b}[op](x, y)
    return x, rhs.strip()


def matches(actual, cited):
    if cited in ("true", "false", "null"):
        return actual is {"true": True, "false": False, "null": None}[cited]
    if cited.startswith('"'):
        return actual == json.loads(cited)
    if isinstance(actual, bool) or actual is None or isinstance(actual, str):
        return False
    v = float(cited)
    dec = len(cited.split(".")[1]) if "." in cited else 0
    return abs(float(actual) - v) <= 0.5 * 10 ** (-dec) + 1e-9


def all_checks():
    out = []
    for b in parse_blocks(CLAIMS.read_text(encoding="utf-8")):
        for c in b["checks"]:
            out.append(pytest.param(b["id"], c, id="C%d:%s" % (b["id"], c[:70])))
    return out


def test_claims_file_has_numbered_claims_in_order():
    ids = [b["id"] for b in parse_blocks(CLAIMS.read_text(encoding="utf-8"))]
    assert ids, "no claims found"
    assert ids == list(range(1, len(ids) + 1)), ids


def test_every_claim_has_a_check_or_says_why():
    for b in parse_blocks(CLAIMS.read_text(encoding="utf-8")):
        assert b["checks"] or b["nochecks"], "C%d has neither check nor nocheck" % b["id"]


@pytest.mark.parametrize("cid,check", all_checks())
def test_check_line(cid, check):
    actual, cited = evaluate(check)
    assert matches(actual, cited), "C%d: %s -> actual %r" % (cid, check, actual)
