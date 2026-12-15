"""dg-007: every number cited in package/claims.md matches the package JSON it names.

claims.md ends each claim with machine-readable lines:

    check: <file under package/> :: <term> [<op> <term> ...] == <value>
    nocheck: <why a number in the claim has no JSON key (ticket figure, label, design input)>

A <term> is `data/<file>.json :: <path>`, `len(data/<file>.json :: <path>)`, or a plain number; terms are joined by
` / `, ` * `, ` - ` or ` + ` (spaces around the operator) and evaluated left to right. The first term carries the file in
the `check:` line itself, so a one-term line reads `check: data/rom.json :: ar_t1_s1.t1_s1_each_way_deg[0] == 28.9`.

A <path> is dotted keys with list indexes in brackets; a key that holds a dot or a bracket is written ["like.this"].
A numeric <value> passes when the computed number rounds to it at the value's own number of decimals (|x - v| <= half a
unit in its last place). true, false and null compare exactly; a "quoted string" compares exactly.

A second test lints the prose: every number written in a claim, outside backticks and outside labels such as T9/10, G1 or
memo 121, must equal (at its own precision, or as a percentage of a fraction) a value cited by one of the claim's check
lines or a number in one of its nocheck lines. A claim with no checkable number must carry a nocheck line saying why.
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
    # Cap raised from 75 to 90 at the join pass: the spring-set block (8 claims) and the lead-column block (5) were
    # added and part A / twist Promising got a claim each; 76 claims at that pass.
    assert 40 <= len(ids) <= 90


def test_every_claim_has_a_check_or_says_why():
    for b in parse_blocks(CLAIMS.read_text(encoding="utf-8")):
        assert b["checks"] or b["nochecks"], "C%d has neither check nor nocheck" % b["id"]


@pytest.mark.parametrize("cid,check", all_checks())
def test_check_line(cid, check):
    actual, cited = evaluate(check)
    assert matches(actual, cited), "C%d: %s -> actual %r" % (cid, check, actual)


LABELS = [
    r"`[^`]*`",                                           # code spans: paths, keys, part numbers
    r"\b(?:round|Round|rounds|memo|record|records|Stage|stage|Table|Fig\.)\s\d+(?:[-.]\d+)?\b",
    r"\b[A-Za-z][A-Za-z_]*-?\d+(?:[./-][A-Za-z]*\d+)*[A-Za-z]*\b",   # T9/10, L5/S1, G1, C33, adr-0022, A1, x1
    r"\b\d+(?:st|nd|rd|th)\b",
]


def prose_numbers(text):
    for pat in LABELS:
        text = re.sub(pat, " ", text)
    return re.findall(r"(?<![\w.])\d+(?:\.\d+)?(?![\w])", text)


def covered(n, values):
    dec = len(n.split(".")[1]) if "." in n else 0
    tol = 0.5 * 10 ** (-dec) + 1e-9
    v = float(n)
    for c in values:
        if abs(abs(c) - v) <= tol or abs(abs(c) * 100 - v) <= tol:
            return True
    return False


def test_every_number_in_a_claim_has_a_check():
    missing = []
    for b in parse_blocks(CLAIMS.read_text(encoding="utf-8")):
        vals = []
        for c in b["checks"]:
            actual, cited = evaluate(c)
            for x in (cited,):
                try:
                    vals.append(float(x))
                except ValueError:
                    pass
            if isinstance(actual, (int, float)) and not isinstance(actual, bool):
                vals.append(float(actual))
            parts, _ = split_ops(c.rsplit(" == ", 1)[0])
            vals += [float(t) for t in (x.strip() for x in parts) if re.fullmatch(r"-?\d+(\.\d+)?", t)]
        for nc in b["nochecks"]:
            vals += [float(t) for t in re.findall(r"\d+(?:\.\d+)?", nc)]
        for n in prose_numbers(" ".join(b["prose"])):
            if not covered(n, vals):
                missing.append("C%d: %s" % (b["id"], n))
    assert not missing, "numbers with no check line: " + ", ".join(missing)


def test_spring_set_block_filled():
    # Was test_spring_set_left_to_the_lead (asserted spring_fit3 absent while the lead owned the block). The join pass
    # filled the block, so the test now asserts the placeholder is gone and the spring set and lead column are cited.
    text = CLAIMS.read_text(encoding="utf-8")
    assert "lead fills C-numbers here" not in text
    assert "data/spring_set.json ::" in text
    assert "data/lead_column.json ::" in text
