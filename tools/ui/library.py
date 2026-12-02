"""
The library (thread viewer brief 1, T14 and T15): decisions, memos, briefs, schemas, checks, the catalog and requirements, each parsed only by
the conventions the brief names. A file that does not follow them is shown whole and counted as unparsed, never guessed at.

- Decisions: front matter as tools/thread/store reads it (`_read_decision`, imported); `D<n>` clause anchors where tools/thread/evidence's
  resolver accepts the label (`has_clause`, imported); the `## Amendments` section CONVENTIONS section 8 defines, and `## Amendment <...>`
  headings, set apart; the title from the filename's slug unless the front matter has `title:` (Amendment 1, ruling 3).
- Cited by: the union of the records whose evidence cites the decision, the nodes whose done_when.record is its path, and the token
  mentions of its id (tools/roadmap/refs.token_re) in roadmap/nodes/, docs/memos/, docs/briefs/, decisions/ and thread/records/; keyed by
  the citing file, the decision's own file aside.
- Memos: the `## Decision summary` section, the STATE line, the `Brief:` line; the date is that of the first commit adding the file.
- Briefs: by track (the directory under docs/briefs/), the current one of each as CLAUDE.md names it, the LF-normalised sha256 against
  docs/STATE.md's, the memos and roadmap nodes that name its path.
"""
from __future__ import annotations

import hashlib
import re

from roadmap import refs
from thread import evidence
from thread import store as st

from . import ids, repo

LABEL_CANDIDATE = re.compile(r"\*\*(D[0-9]+)|^#+ (D[0-9]+)", re.M)  # candidates only; evidence.has_clause decides
AMEND_HEADING = re.compile(r"^## Amendments?\b")
DATED_ENTRY = re.compile(r"^- \d{4}-\d{2}-\d{2}\b")
CITING = (("records", "thread/records/"), ("roadmap nodes", "roadmap/nodes/"), ("memos", "docs/memos/"), ("briefs", "docs/briefs/"), ("decisions", "decisions/"))
SUPERSEDED = re.compile(r"superseded-by:\s*(adr-[0-9]{4})")
SUMMARY_HEADING = "## Decision summary"
BRIEF_LINE = re.compile(r"^Brief:\s*(.+)$", re.M)
CURRENT_BRIEF = re.compile(r"^Current (\w+) brief: `([^`]+)`", re.M)
STATE_SHA = re.compile(r"^Brief sha256 \((\w+), line endings normalised to LF\): ([0-9a-f]+)", re.M)
MENTION_TEXT = 200  # characters of a citing line shown


def _text(app, path):
    return app.repo().texts().get(path)


# ---- decisions

def _decision_files(app) -> list:
    return sorted(p for p in app.repo().paths if p.startswith(st.DECISIONS_DIR + "/") and p.endswith(".md") and p.count("/") == 1
                  and p.rsplit("/", 1)[1] != st.DECISION_README)


def _read(app, path):
    """(front, body, error) through the store's own reader."""
    try:
        front, body = st._read_decision(app.root / path)
        return st.normalise(front), body, None
    except ValueError as e:
        return None, None, str(e)


def _lf(app, path) -> str:
    """The file as the store reads it (universal newlines), so that line numbers agree with its body."""
    try:
        return (app.root / path).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def title_of(path: str, front) -> str:
    if isinstance(front, dict) and isinstance(front.get("title"), str) and front["title"].strip():
        return front["title"].strip()
    return path.rsplit("/", 1)[1][5:-3].replace("-", " ")


def clauses(text: str, body: str) -> list:
    """[{label, line}]: each label the resolver accepts, at its first bold run or heading; line is 1-based in the whole file."""
    offset = text[: len(text) - len(body)].count("\n") if text.endswith(body) else 0
    out, seen = [], set()
    for m in LABEL_CANDIDATE.finditer(body):
        label = m.group(1) or m.group(2)
        if label in seen or not evidence.has_clause(body, label):
            continue
        hit = _first(body, label)
        seen.add(label)
        out.append({"label": label, "line": offset + body.count("\n", 0, hit) + 1})
    return sorted(out, key=lambda c: int(c["label"][1:]))


def _first(body, label):
    a = re.search(rf"\*\*{label}(?=[ .(])", body)
    b = re.search(rf"(?m)^#+ {label}(?![0-9])", body)
    return min(x.start() for x in (a, b) if x)


def parts(body: str) -> list:
    """The body split into running text and amendment sections ([{kind, text}], in order; joined they are the body)."""
    lines = body.split("\n")
    out, cur, kind = [], [], "text"
    for i, ln in enumerate(lines):
        k = "amendments" if AMEND_HEADING.match(ln) else ("text" if ln.startswith("## ") or ln.startswith("# ") else kind)
        if k != kind and cur:
            out.append({"kind": kind, "text": "\n".join(cur) + "\n"})
            cur = []
        kind = k
        cur.append(ln)
    if cur:
        out.append({"kind": kind, "text": "\n".join(cur)})
    merged = []
    for p in out:
        if merged and merged[-1]["kind"] == p["kind"]:
            merged[-1]["text"] += p["text"]
        else:
            merged.append(p)
    return merged


def amendment_count(body: str) -> int:
    n = 0
    for p in parts(body):
        if p["kind"] != "amendments":
            continue
        for ln in p["text"].split("\n"):
            if ln.startswith("## Amendment ") or ln.startswith("## Amendment:"):
                n += 1
            elif DATED_ENTRY.match(ln):
                n += 1
    return n


def _supersede_maps(rows):
    fwd = {}
    for r in rows:
        m = SUPERSEDED.match(str(r.get("status") or ""))
        if m:
            fwd[r["id"]] = m.group(1)
    back = {}
    for a, b in fwd.items():
        back.setdefault(b, []).append(a)
    return fwd, {k: sorted(v) for k, v in back.items()}


def _chain(start, step):
    out, seen, cur = [], {start}, start
    while True:
        nxt = step(cur)
        if not nxt or nxt in seen:
            return out
        out.append(nxt)
        seen.add(nxt)
        cur = nxt


def cited_by(app, id: str, path: str) -> list:
    """[{group, items: [{path, id, evidence: [clause], done_when, lines: [{line, text}]}]}], groups in CITING's order, items by path."""
    out = {}
    b = app.thread.get() if app.thread.has_thread() else None
    if b is not None:
        for rid in sorted(b.recs):
            for e in (b.docs.get(rid) or {}).get("evidence") or []:
                if e.get("kind") == "decision" and e.get("record") == id and rid in b.store.files:
                    out.setdefault(b.store.files[rid], _item(b.store.files[rid], rid))["evidence"].append(e["clause"])
    rm = app.roadmap.backend.snapshot().rm
    if rm is not None:
        for nid, n in sorted(rm.nodes.items()):
            dw = n.done_when or {}
            if isinstance(dw, dict) and dw.get("record") == path:
                f = f"roadmap/nodes/{nid}.md"
                out.setdefault(f, _item(f, nid))["done_when"] = True
    rx = refs.token_re(id)
    texts = app.repo().texts()
    for f in sorted(texts):
        if f == path or not f.startswith(tuple(p for _, p in CITING)) or not f.endswith((".md", ".yaml", ".yml")):
            continue
        t = texts[f]
        if id not in t:
            continue
        for n, line in enumerate(t.split("\n"), 1):
            if rx.search(line):
                out.setdefault(f, _item(f, _id_of(f)))["lines"].append({"line": n, "text": line.strip()[:MENTION_TEXT]})
    groups = []
    for name, prefix in CITING:
        items = [out[k] for k in sorted(out) if k.startswith(prefix)]
        if items:
            groups.append({"group": name, "items": items})
    return groups


def _item(path, id):
    return {"path": path, "id": id, "evidence": [], "done_when": False, "lines": []}


def _id_of(path):
    m = re.fullmatch(r"(?:thread/records|roadmap/nodes)/([^/]+)\.(?:md|ya?ml)", path)
    if m:
        return m.group(1)
    m = re.fullmatch(r"docs/memos/([^/]+)", path)
    if m and ids.memo_id(m.group(1)):
        return ids.memo_id(m.group(1))
    m = re.fullmatch(r"decisions/([0-9]{4})-[^/]*\.md", path)
    return f"adr-{m.group(1)}" if m else None


def decisions_doc(app) -> dict:
    rows, problems = [], []
    for path in _decision_files(app):
        front, body, err = _read(app, path)
        if err:
            problems.append({"path": path, "error": err})
            rows.append({"path": path, "id": None, "status": None, "title": title_of(path, None), "front": None, "error": err, "date": None,
                         "clauses": [], "clause_count": 0, "amendments": 0, "cited_by_count": 0, "links": []})
            continue
        cl = clauses(_lf(app, path), body)
        rows.append({"path": path, "id": front.get("id"), "status": front.get("status"), "title": title_of(path, front), "front": front, "error": None,
                     "date": str(front.get("date")) if front.get("date") is not None else None, "clauses": cl, "clause_count": len(cl),
                     "amendments": amendment_count(body), "links": [str(x) for x in front.get("links") or []] if isinstance(front.get("links"), list) else []})
    for r in rows:
        if r["id"]:
            r["cited_by_count"] = sum(len(g["items"]) for g in cited_by(app, r["id"], r["path"]))
    statuses = sorted({r["status"] for r in rows if r["status"]})
    return {"decisions": rows, "statuses": statuses, "problems": problems}


def decision_doc(app, id: str):
    if not re.fullmatch(r"adr-[0-9]{4}", id or ""):
        return None
    files = _decision_files(app)
    path = next((p for p in files if p.split("/")[1].startswith(id[4:] + "-")), None)
    if path is None:
        return None
    front, body, err = _read(app, path)
    text = _text(app, path) or ""
    if err:
        return {"id": id, "path": path, "error": err, "content": text, "front": None, "clauses": [], "parts": [{"kind": "text", "text": text}],
                "cited_by": cited_by(app, id, path), "superseded_by": [], "supersedes": [], "title": title_of(path, None), "links": []}
    rows = []
    for p in files:
        f, _, e = _read(app, p)
        if not e:
            rows.append(f)
    fwd, back = _supersede_maps(rows)
    return {"id": id, "path": path, "error": None, "front": front, "title": title_of(path, front), "status": front.get("status"),
            "date": str(front.get("date")) if front.get("date") is not None else None,
            "links": [str(x) for x in front.get("links") or []] if isinstance(front.get("links"), list) else [],
            "clauses": clauses(_lf(app, path), body), "amendments": amendment_count(body), "parts": parts(body),
            "superseded_by": _chain(id, fwd.get), "supersedes": _chain_back(id, back),
            "cited_by": cited_by(app, id, path)}


def _chain_back(id, back):
    """Every record that this one supersedes, nearest first (breadth-first over the reverse map)."""
    out, queue, seen = [], list(back.get(id, [])), {id}
    while queue:
        x = queue.pop(0)
        if x in seen:
            continue
        seen.add(x)
        out.append(x)
        queue.extend(back.get(x, []))
    return out


# ---- memos

def summary_of(text: str):
    lines = text.split("\n")
    if SUMMARY_HEADING not in lines:
        return None
    i = lines.index(SUMMARY_HEADING) + 1
    j = next((k for k in range(i, len(lines)) if re.match(r"#{1,2} ", lines[k])), len(lines))
    return "\n".join(lines[i:j]).strip("\n")


def state_of(text: str):
    if not text.startswith("STATE: "):
        return None
    line = text.split("\n", 1)[0][len("STATE: "):]
    out = {}
    for f in line.split(" | "):
        k, _, v = f.partition(" ")
        out[k] = v
    return out


def brief_of(text: str):
    m = BRIEF_LINE.search(text)
    return m.group(1).strip() if m else None


_DATES = {}


def memo_dates(app) -> dict:
    """{path: YYYY-MM-DD of the first commit adding it}; one git call per repo version."""
    idx = app.repo()
    key = (str(app.root), idx.version)
    if key not in _DATES:
        out = repo.git(app.root, "log", "--diff-filter=A", "--no-renames", "--format=%x1e%aI", "--name-only", "--", "docs/memos/") or ""
        dates = {}
        for block in out.split("\x1e"):
            lines = [x for x in block.strip().split("\n") if x]
            if not lines:
                continue
            for p in lines[1:]:
                dates[p] = lines[0][:10]  # git log runs newest first: the last write is the first commit
        _DATES.clear()
        _DATES[key] = dates
    return _DATES[key]


def _memos(app):
    out = []
    for p in app.repo().paths:
        if p.startswith("docs/memos/") and p.count("/") == 2:
            m = ids.memo_id(p.rsplit("/", 1)[1])
            if m:
                out.append((m, p))
    return out


def _memo_key(n):
    m = re.match(r"(\d+)(.*)", n)
    return (int(m.group(1)), m.group(2))


def memos_doc(app) -> dict:
    from . import peek
    dates = memo_dates(app)
    rows = []
    counts = {"memos": 0, "with_summary": 0, "with_state": 0, "unparsed": 0}
    for mid, path in _memos(app):
        text = (_text(app, path) or "").replace("\r\n", "\n")
        summ, state, brief = summary_of(text), state_of(text), brief_of(text)
        rows.append({"id": mid, "n": mid[4:], "path": path, "title": peek.first_heading(text) or mid, "brief": brief, "date": dates.get(path),
                     "state": state, "has_summary": summ is not None})
        counts["memos"] += 1
        counts["with_summary"] += summ is not None
        counts["with_state"] += state is not None
        counts["unparsed"] += summ is None and state is None and brief is None
    rows.sort(key=lambda r: _memo_key(r["n"]), reverse=True)
    return {"memos": rows, "counts": counts}


def memo_doc(app, n: str):
    from . import peek
    hit = next(((m, p) for m, p in _memos(app) if m == "memo" + str(n)), None)
    if hit is None:
        return None
    mid, path = hit
    raw = _text(app, path) or ""
    text = raw.replace("\r\n", "\n")
    known = app.peeks.known()
    found = {i["id"] for i in ids.find(text)}
    return {"id": mid, "n": mid[4:], "path": path, "title": peek.first_heading(text) or mid, "brief": brief_of(text), "state": state_of(text),
            "date": memo_dates(app).get(path), "summary": summary_of(text), "content": raw,
            "nodes": sorted(i for i in found if known.get(i) == "node"), "records": sorted(i for i in found if known.get(i) == "record")}


# ---- briefs

def briefs_doc(app) -> dict:
    from . import peek
    texts = app.repo().texts()
    claude = texts.get("CLAUDE.md") or ""
    current = {m.group(1).lower(): m.group(2) for m in CURRENT_BRIEF.finditer(claude)}
    state_sha = {k.lower(): v for k, v in STATE_SHA.findall(texts.get("docs/STATE.md") or "")}
    memo_texts = {p: texts.get(p) or "" for _, p in _memos(app)}
    memo_texts.update({p: texts.get(p) or "" for p in app.repo().paths if p.startswith("docs/memos/") and p.count("/") == 2 and p.endswith(".md")})
    node_texts = {p: t for p, t in texts.items() if p.startswith("roadmap/nodes/")}
    tracks = {}
    for p in app.repo().paths:
        if not (p.startswith("docs/briefs/") and p.endswith(".md")):
            continue
        rest = p[len("docs/briefs/"):]
        track = rest.split("/", 1)[0] if "/" in rest else ""
        data = (app.root / p).read_bytes().replace(b"\r\n", b"\n")
        cur = current.get(track) == p
        text = texts.get(p) or ""
        tracks.setdefault(track, []).append({
            "path": p, "title": peek.first_heading(text) or p, "sha256": hashlib.sha256(data).hexdigest(), "current": cur,
            "state_sha": state_sha.get(track) if cur else None,
            "state_matches": (bool(state_sha.get(track)) and hashlib.sha256(data).hexdigest().startswith(state_sha[track])) if cur else None,
            "memos": sorted(m for m, t in memo_texts.items() if p in t),
            "nodes": sorted(n.rsplit("/", 1)[1][:-3] for n, t in node_texts.items() if p in t)})
    out = []
    for t in sorted(tracks, key=lambda t: (t == "", t)):
        bs = sorted(tracks[t], key=lambda b: (not b["current"], _natural(b["path"])))
        out.append({"track": t, "briefs": bs, "current": current.get(t)})
    return {"tracks": out, "current": current, "state_sha": state_sha}


def _natural(s):
    return [int(x) if x.isdigit() else x for x in re.split(r"(\d+)", s)]


# ---- T15: schemas, checks, the catalog and requirements

SCHEMAS_DIR = "docs/schemas/"
WAIVERS = "checks/waivers.yaml"
REQ_FILE = re.compile(r"requirements/(req\.[^/]+)\.ya?ml")


def _declared(app) -> dict:
    """{schema id: [paths]}: the repo index's own reading of each tracked file's `schema` (JSON and YAML top level, Markdown front matter)."""
    idx = app.repo()
    out = {}
    for p in idx.paths:
        s = idx.entries[p].schema
        if s:
            out.setdefault(s, []).append(p)
    return {k: sorted(v) for k, v in out.items()}


def _schema_files(app):
    return sorted(p for p in app.repo().paths if p.startswith(SCHEMAS_DIR) and p.count("/") == 2)


def _load_json(app, path):
    import json
    try:
        return json.loads(_text(app, path) or "")
    except ValueError:
        return None


def schemas_doc(app) -> dict:
    declared = _declared(app)
    rows, other = [], []
    for p in _schema_files(app):
        doc = _load_json(app, p) if p.endswith(".json") else None
        sid = doc.get("$id") if isinstance(doc, dict) else None
        if not isinstance(sid, str):
            other.append({"path": p, "reason": "not a JSON Schema with an $id" if p.endswith(".json") else "not a JSON Schema file"})
            continue
        rows.append({"id": sid, "path": p, "title": str(doc.get("title") or sid), "description": str(doc.get("description") or ""),
                     "declared_by": declared.get(sid, [])})
    return {"schemas": rows, "other": other}


def schema_doc(app, sid: str):
    for p in _schema_files(app):
        if p.endswith(".json"):
            doc = _load_json(app, p)
            if isinstance(doc, dict) and doc.get("$id") == sid:
                return {"id": sid, "path": p, "schema": doc, "text": _text(app, p), "declared_by": _declared(app).get(sid, [])}  # text: the authored key order
    return None


def _waivers(app) -> list:
    """checks/waivers.yaml's entries as written (the list CONVENTIONS section 7 defines); dates as YYYY-MM-DD."""
    import yaml
    text = _text(app, WAIVERS)
    if not text:
        return []
    try:
        data = yaml.safe_load(text) or []
    except yaml.YAMLError:
        return []
    out = []
    for w in data if isinstance(data, list) else []:
        if isinstance(w, dict):
            out.append({k: (str(v) if k in ("recorded", "review_by") and v is not None else v) for k, v in w.items()})
    return out


def _node_fronts(app):
    """{node id: front matter mapping} of every roadmap node file, parsed as the file reader parses front matter."""
    from . import views
    out = {}
    for p, t in sorted(app.repo().texts().items()):
        if p.startswith("roadmap/nodes/") and p.endswith(".md"):
            fm = views.front_matter(t)
            if fm and "data" in fm:
                out[p.rsplit("/", 1)[1][:-3]] = fm["data"]
    return out


def checks_doc(app) -> dict:
    import json
    checks = app.peeks.checks()
    waivers = _waivers(app)
    fronts = _node_fronts(app)
    rows = []
    for cid in sorted(checks):
        c = checks[cid]
        rx = refs.token_re(cid)
        nodes = sorted(n for n, f in fronts.items() if f.get("done_when") is not None and rx.search(json.dumps(f.get("done_when"))))
        rows.append({"id": cid, "tier": c["tier"], "result": c["result"], "defined": c["defined"], "waivers": [w for w in waivers if w.get("check") == cid],
                     "nodes": nodes})
    return {"checks": rows, "waivers_file": WAIVERS, "waivers": waivers}


def catalog_doc(app) -> dict:
    from . import views
    rows = []
    for p in app.repo().paths:
        if p.startswith("catalog/") and p.endswith(".md"):
            fm = views.front_matter(_text(app, p) or "")
            rows.append({"path": p, "front": fm.get("data") if fm else None, "error": fm.get("error") if fm else None})
    return {"files": rows}


def requirements_doc(app) -> dict:
    from . import views
    files, records = [], []
    for p in app.repo().paths:
        m = REQ_FILE.fullmatch(p)
        if m:
            import yaml
            try:
                data = yaml.safe_load(_text(app, p) or "")
            except yaml.YAMLError as e:
                data = {"error": str(e).splitlines()[0]}
            records.append({"id": m.group(1), "path": p, "data": data})
        elif p.startswith("requirements/") and p != "requirements/README.md":
            files.append({"path": p})
    return {"records": records, "files": files, "readme": "requirements/README.md" if app.repo().lookup("requirements/README.md") else None}
