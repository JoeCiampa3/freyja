"""
Peeks: the hover preview of any id, path or address (thread viewer brief 1, T3), and the registry of known ids the page links. Each fact is
read from the library that owns it: roadmap nodes from tools/roadmap's derived state, records, decisions and addresses from the tools/thread
build, files from the repo index. Each id opens its own page: a record its record page (T10; memo 79 finding 9), a decision, memo, schema or
check its library page (T14, T15), a node the roadmap page.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

from thread import addr
from thread import store as st

from . import ids, threadview

STATE_PATH = "docs/STATE.md"
CHECK_LINE = re.compile(r"^- (check\.[a-z0-9_.-]+) \| (\w+) \| (\w+)\s*$", re.M)
CHECK_MARK = re.compile(r"""mark\.check\(\s*["'](check\.[a-z0-9_.-]+)["']""")
TITLE_LEN = 160


def files_href(path: str) -> str:
    return "#/files/" + ids.enc(path)


def address_href(a: str) -> str:
    return "#/address/" + ids.enc(a)


class Peeks:
    """Built from one App's sources on each call; the sources cache themselves."""

    def __init__(self, app):
        self.app = app

    # -- sources
    def rm(self):
        return self.app.roadmap.backend.snapshot().rm

    def thread(self):
        return self.app.thread.get() if self.app.thread.has_thread() else None

    def index(self):
        return self.app.repo()

    def text(self, rel):
        e = self.index().lookup(rel)
        if e is None:
            return None
        try:
            return (self.app.root / e.path).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            return None

    def memos(self) -> dict:
        """{memo id: path}"""
        out = {}
        for p in self.index().paths:
            if p.startswith("docs/memos/"):
                m = ids.memo_id(p.rsplit("/", 1)[-1])
                if m:
                    out[m] = p
        return out

    def checks(self) -> dict:
        """{check id: {tier, result, defined: "file:line" or None}} from docs/STATE.md and the @pytest.mark.check markers under checks/."""
        out = {}
        state = self.text(STATE_PATH) or ""
        for cid, tier, result in CHECK_LINE.findall(state):
            out[cid] = {"tier": tier, "result": result, "defined": None}
        for p in self.index().paths:
            if p.startswith("checks/") and p.endswith(".py"):
                for n, line in enumerate((self.text(p) or "").splitlines(), 1):
                    for cid in CHECK_MARK.findall(line):
                        out.setdefault(cid, {"tier": None, "result": None, "defined": None})
                        out[cid]["defined"] = out[cid]["defined"] or f"{p}:{n}"
        return out

    def runs(self) -> dict:
        """{run or gait id: its record path}"""
        out = {}
        for p in self.index().paths:
            m = re.fullmatch(r"sim/runs/([0-9]{8}-[0-9]{4}-[^/]+)/summary\.json", p)
            if m:
                out["run." + m.group(1)] = p
            m = re.fullmatch(r"sim/gait/([0-9]{8}-[0-9]{4}-[^/]+)/GAIT\.md", p)
            if m:
                out["gait." + m.group(1)] = p
        return out

    def known(self) -> dict:
        """{id: kind} of every id that names something."""
        out = {}
        rm = self.rm()
        if rm is not None:
            out.update({i: "node" for i in rm.nodes})
        b = self.thread()
        if b is not None:
            out.update({d["id"]: "decision" for d in b.store.decisions})
            out.update({i: "record" for i in b.store.records})
        out.update({m: "memo" for m in self.memos()})
        out.update({c: "check" for c in self.checks()})
        for r in self.runs():
            out[r] = "run" if r.startswith("run.") else "gait"
        for p in self.index().paths:
            m = re.fullmatch(r"requirements/(req\.[^/]+)\.ya?ml", p)
            if m:
                out[m.group(1)] = "requirement"
        return dict(sorted(out.items()))

    # -- the peek
    def peek(self, q: str) -> dict:
        q = q if isinstance(q, str) else ""
        if "#" in q:
            return self._address(q)
        kind = ids.kind_of(q)
        fn = {"node": self._node, "decision": self._decision, "record": self._record, "memo": self._memo, "check": self._check,
              "requirement": self._requirement, "run": self._run, "gait": self._run}.get(kind)
        if fn:
            return fn(q)
        idx = self.index()
        schemas = idx.schemas
        if q in schemas:
            return self._schema(q, schemas[q])
        if idx.lookup(q) is not None:
            return self._path(q)
        if q.rstrip("/") in idx.dirs or any(p.startswith(q.rstrip("/") + "/") for p in idx.paths):
            return self._dir(q.rstrip("/"))
        return missing(q, None)

    def _node(self, q):
        rm = self.rm()
        if rm is None or q not in rm.nodes:
            return missing(q, "node")
        n = rm.nodes[q]
        dw = n.done_when or {}
        crit = dw.get("type", "no criterion") if dw else ("children" if rm.kind(q) == "interior" else "no criterion")
        ev = rm.evaluation(q)
        facts = [["kind", rm.kind(q)], ["criterion", crit + (f": {ev.result}" if ev is not None else "")]]
        if n.parent:
            facts.append(["parent", n.parent])
        return found(q, "node", n.title, rm.status(q), facts, "/roadmap/#/node/" + ids.enc(q))

    def _decision(self, q):
        b = self.thread()
        d = next((d for d in b.store.decisions if d["id"] == q), None) if b else None
        if d is None:
            return missing(q, "decision")
        text = self.text(d["path"]) or ""
        title = decision_title(d, self.app.root)
        date = re.search(r"^date:\s*(\S+)", text, re.M)
        facts = [["date", date.group(1) if date else "none"], ["links", ", ".join(d["links"]) or "none"], ["file", d["path"]]]
        return found(q, "decision", title, d["status"], facts, decision_href(q))

    def _record(self, q):
        b = self.thread()
        if b is None or q not in b.store.records:
            return missing(q, "record")
        r = b.store.records[q]
        facts = [["kind", str(r.get("kind"))]]
        if q in b.work:
            facts.append(["work status", b.work[q]["status"]])
        for key in ("of", "housed_in", "body", "zone_in", "between"):
            if key in r and len(facts) < 3:
                v = r[key]
                facts.append([key, ", ".join(v) if isinstance(v, list) else str(v)])
        return found(q, "record", short(str(r.get("purpose") or q)), str(r.get("status")), facts[:3], record_href(q))

    def _memo(self, q):
        path = self.memos().get(q)
        if path is None:
            return missing(q, "memo")
        text = self.text(path) or ""
        brief = re.search(r"^Brief:\s*(.+)$", text, re.M)
        facts = [["brief", brief.group(1).strip()[:TITLE_LEN] if brief else "none named"], ["STATE line", "yes" if text.startswith("STATE:") else "no"],
                 ["file", path]]
        return found(q, "memo", first_heading(text) or q, None, facts, memo_href(q))

    def _check(self, q):
        c = self.checks().get(q)
        if c is None:
            return missing(q, "check")
        facts = [["tier", c["tier"] or "not listed in docs/STATE.md"], ["defined in", c["defined"] or "no marker found"]]
        href = "#/library/checks?h=" + ids.enc(q)  # T15: its row on the checks page
        return found(q, "check", q, c["result"], facts, href)

    def _requirement(self, q):
        path = f"requirements/{q}.yaml"
        if self.index().lookup(path) is None:
            return missing(q, "requirement")
        return self._path(path) | {"id": q, "kind": "requirement"}

    def _run(self, q):
        path = self.runs().get(q)
        if path is None:
            return missing(q, "run" if q.startswith("run.") else "gait")
        facts = [["file", path]]
        status = None
        if path.endswith(".json"):
            try:
                doc = json.loads(self.text(path) or "{}")
                status = doc.get("outcome")
                facts.insert(0, ["scenario", str((doc.get("scenario") or {}).get("name"))])
            except ValueError:
                pass
        return found(q, "run" if q.startswith("run.") else "gait", q, status, facts, files_href(path))

    def _schema(self, sid, path):
        idx = self.index()
        try:
            doc = json.loads(self.text(path) or "{}")
        except ValueError:
            doc = {}
        declared = sum(1 for p in idx.paths if idx.entries[p].schema == sid)
        title = str(doc.get("title") or doc.get("description") or sid)
        return found(sid, "schema", short(title), None, [["file", path], ["declared by", f"{declared} files"]], "#/library/schema/" + ids.enc(sid))

    def _path(self, path):
        idx = self.index()
        e = idx.lookup(path)
        meta = idx.meta(e)
        kind = "path"
        if path.startswith("docs/briefs/") and path.endswith(".md"):
            kind = "brief"
        elif path.startswith("docs/schemas/") and path.endswith(".json"):
            kind = "schema"
        text = None if e.binary else self.text(path)
        title = (first_heading(text) if text and path.endswith(".md") else None) or path
        facts = [["kind", meta["kind"] + (f" by {e.banner['tool']}" if e.banner else "")], ["size", f"{meta['size']} bytes"]]
        if meta["schema"]:
            facts.append(["schema", meta["schema"]])
        else:
            d = path.rsplit("/", 1)[0] if "/" in path else ""
            desc = idx.dirs.get(d, {}).get("description")
            if desc:
                facts.append(["directory", short(desc)])
        return found(path, kind, short(title), None, facts[:3], files_href(path))

    def _dir(self, d):
        idx = self.index()
        n = sum(1 for p in idx.paths if p.startswith(d + "/"))
        desc = idx.dirs.get(d, {}).get("description")
        facts = [["files", str(n)]] + ([["kind", idx.dirs[d]["kind"]]] if d in idx.dirs else [])
        return found(d, "dir", short(desc) if desc else d + "/", None, facts, files_href(d))

    def _address(self, q):
        b = self.thread()
        if b is None:
            return missing(q, "address")
        r = threadview.resolve(b, q)
        if not r["resolves"]:
            return missing(q, "address", reason=r["reason"])
        value = r.get("value")
        shown = short(addr.canonical(value)) if "value" in r else r["value_omitted"]
        return found(q, "address", shown, None, [["hash", r["hash"]], ["file", r["file"]]], address_href(q))


def found(id, kind, title, status, facts, href) -> dict:
    return {"id": id, "kind": kind, "found": True, "title": title, "status": status, "facts": facts, "href": href}


def missing(id, kind, reason=None) -> dict:
    return {"id": id, "kind": kind, "found": False, "title": reason or "not found", "status": None, "facts": [],
            "href": "#/search?q=" + ids.enc(id)}


def decision_title(d: dict, root) -> str:
    """Amendment 1, ruling 3: the filename's slug (`0045-upper-arm-characterization-contract.md` gives "upper arm characterization contract"),
    or the front matter's `title:` where the record has one, as tools/thread/store reads the front matter."""
    from . import library
    try:
        front, _ = st._read_decision(Path(root) / d["path"])
    except (OSError, ValueError):
        front = None
    return library.title_of(d["path"], front) or d["id"]


def decision_href(id: str, label=None) -> str:
    return "#/library/decision/" + ids.enc(id) + (f"?h={ids.enc(label)}" if label else "")


def record_href(id: str) -> str:
    """A thread record's page (T10), which carries its dossier; memo 79 finding 9."""
    return "#/thread/" + ids.enc(id)


def memo_href(memo_id: str) -> str:
    return "#/library/memo/" + ids.enc(memo_id[4:])


def first_heading(text: str):
    if not text:
        return None
    body = text
    if body.startswith("---"):
        end = body.find("\n---", 3)
        body = body[end + 4:] if end > 0 else body
    m = re.search(r"^#{1,6}\s+(.+?)\s*#*\s*$", body, re.M)
    return m.group(1).strip() if m else None


def short(s: str) -> str:
    s = " ".join(str(s).split())
    return s if len(s) <= TITLE_LEN else s[: TITLE_LEN - 1] + "…"
