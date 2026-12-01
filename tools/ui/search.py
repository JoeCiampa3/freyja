"""
Search (thread viewer brief 1, T6): an in-memory index over the tracked text files up to 2 MB, rebuilt when the repo index moves on (the
`repo-changed` signal), and a catalog of every id with its title, each read from the library that owns it (roadmap nodes from tools/roadmap,
records and decisions from the tools/thread build, memos, briefs and schemas from their files).

Results come in groups, ids first: the exact id (or the query with a kind prefix added, or `memo 76` read as memo76), then roadmap nodes,
records, decisions, memos, briefs and schemas by title, then paths, then full text with line snippets, where generated files rank below
authored ones. Filters: one group, and one top directory.
"""
from __future__ import annotations

import bisect
import re
import threading

from . import ids, peek

GROUPS = ("id", "nodes", "records", "decisions", "memos", "briefs", "schemas", "paths", "text")
LABELS = {"id": "Exact id", "nodes": "Roadmap nodes", "records": "Thread records", "decisions": "Decisions", "memos": "Memos", "briefs": "Briefs",
          "schemas": "Schemas", "paths": "Paths", "text": "Text"}
PREFIXES = ("rm.", "seg.", "jnt.", "part.", "if.", "lc.", "hn.", "work.", "check.", "req.", "run.", "gait.")  # the kind prefixes tried on a bare query
GROUP_MAX = 25  # results shown per title or path group
TEXT_FILES_MAX = 40  # files listed in the text group
TEXT_LINES_MAX = 4  # lines shown per file in the text group
SNIPPET = 220  # characters of a line shown
KIND_RANK = {"authored": 0, "event": 1, "imported": 1, "unmarked": 1, "generated": 2}  # written by hand first, rebuilt last (AF4 adds the middle two)


class SearchIndex:
    def __init__(self, app):
        self.app = app
        self.lock = threading.Lock()
        self.key = None
        self.catalog = []  # [{group, id, title, href, kind}]
        self.lower = {}  # path -> lowercased text
        self.texts = {}
        self.kinds = {}
        self.build_s = None

    def get(self):
        idx = self.app.repo()
        rm_version = self.app.roadmap.backend.version
        thread = self.app.thread.get() if self.app.thread.has_thread() else None
        key = (idx.version, rm_version, id(thread))
        with self.lock:
            if key != self.key:
                import time
                t = time.perf_counter()
                self._build(idx, thread)
                self.build_s = time.perf_counter() - t
                self.key = key
        return self

    def _build(self, idx, b):
        self.texts = idx.texts()
        self.lower = {p: t.lower() for p, t in self.texts.items()}
        self._line_starts = {}
        for p in self.lower:
            self._starts(p)
        self.kinds = {p: idx.kind(idx.entries[p]) for p in idx.paths}
        cat = []
        rm = self.app.roadmap.backend.snapshot().rm
        if rm is not None:
            for i, n in rm.nodes.items():
                cat.append({"group": "nodes", "id": i, "title": n.title, "href": "/roadmap/#/node/" + ids.enc(i), "status": rm.status(i)})
        if b is not None:
            for i, r in b.store.records.items():
                dossier = f"thread/dossiers/{i}.md"
                href = peek.files_href(dossier if dossier in idx.entries else b.store.files[i])
                cat.append({"group": "records", "id": i, "title": str(r.get("purpose") or ""), "href": href, "status": str(r.get("status"))})
            for d in b.store.decisions:
                title = peek.decision_title(d, b.store.decision_bodies.get(d["id"], ""))
                cat.append({"group": "decisions", "id": d["id"], "title": title, "href": peek.files_href(d["path"]), "status": d["status"]})
        for p in idx.paths:
            if p.startswith("docs/memos/"):
                m = ids.memo_id(p.rsplit("/", 1)[-1])
                if m:
                    cat.append({"group": "memos", "id": m, "title": peek.first_heading(self.texts.get(p, "")) or m, "href": peek.files_href(p), "status": None})
            elif p.startswith("docs/briefs/") and p.endswith(".md"):
                cat.append({"group": "briefs", "id": p, "title": peek.first_heading(self.texts.get(p, "")) or p, "href": peek.files_href(p), "status": None})
        for sid, p in idx.schemas.items():
            cat.append({"group": "schemas", "id": sid, "title": p, "href": peek.files_href(p), "status": None})
        self.catalog = sorted(cat, key=lambda c: (GROUPS.index(c["group"]), c["id"]))
        self.ids = {c["id"]: c for c in cat if c["group"] != "briefs"}
        for c in self.app.peeks.checks():  # checks, runs and requirements are found by their exact id only
            self.ids[c] = {"group": "checks", "id": c, "title": c, "href": self.app.peeks.peek(c)["href"], "status": None}
        for r, p in self.app.peeks.runs().items():
            self.ids[r] = {"group": "runs", "id": r, "title": p, "href": peek.files_href(p), "status": None}
        for p in idx.paths:
            m = re.fullmatch(r"requirements/(req\.[^/]+)\.ya?ml", p)
            if m:
                self.ids[m.group(1)] = {"group": "requirements", "id": m.group(1), "title": p, "href": peek.files_href(p), "status": None}
        self.paths = list(idx.paths)
        self.dirs = sorted({p.split("/")[0] for p in idx.paths if "/" in p})

    # ---- a query
    def query(self, q: str, group=None, top=None) -> dict:
        q = " ".join(str(q or "").split())
        out = {"query": q, "group": group, "dir": top, "groups": []}
        if not q:
            return out
        words = [w for w in q.lower().split(" ") if w]
        want = (lambda g: group in (None, "", g))
        in_dir = (lambda p: not top or p.startswith(top.rstrip("/") + "/"))
        if want("id"):
            hits = self._exact(q)
            if hits:
                out["groups"].append({"name": "id", "label": LABELS["id"], "total": len(hits), "results": hits})
        for g in ("nodes", "records", "decisions", "memos", "briefs", "schemas"):
            if not want(g):
                continue
            hits = [c for c in self.catalog if c["group"] == g and (_all_in(words, c["title"].lower()) or _all_in(words, c["id"].lower()))
                    and (not top or _top_of(c) in (None, top.rstrip("/")))]
            if hits:
                hits.sort(key=lambda c: (0 if q.lower() in c["id"].lower() else 1, c["id"]))
                out["groups"].append({"name": g, "label": LABELS[g], "total": len(hits),
                                      "results": [{"kind": g, "id": c["id"], "title": c["title"], "href": c["href"], "status": c["status"]} for c in hits[:GROUP_MAX]]})
        if want("paths"):
            hits = [p for p in self.paths if in_dir(p) and _all_in(words, p.lower())]
            if hits:
                hits.sort(key=lambda p: (KIND_RANK.get(self.kinds.get(p), 1), 0 if q.lower() in p.lower() else 1, len(p), p))
                out["groups"].append({"name": "paths", "label": LABELS["paths"], "total": len(hits),
                                      "results": [{"kind": "path", "id": p, "title": p, "href": peek.files_href(p), "file_kind": self.kinds.get(p)} for p in hits[:GROUP_MAX]]})
        if want("text"):
            files = [p for p, t in self.lower.items() if in_dir(p) and _all_in(words, t)]
            files.sort(key=lambda p: (KIND_RANK.get(self.kinds.get(p), 1), p))
            results = []
            for p in files[:TEXT_FILES_MAX]:
                lines = []
                low = self.lower[p]
                starts = self._starts(p)
                i = low.find(words[0])
                seen = set()
                while i >= 0 and len(lines) < TEXT_LINES_MAX:  # jump from one hit of the first word to the next, testing only those lines
                    n = bisect.bisect_right(starts, i)  # 1-based line number
                    if n not in seen:
                        seen.add(n)
                        a, b = starts[n - 1], (starts[n] - 1 if n < len(starts) else len(low))
                        if _all_in(words, low[a:b]):
                            orig = self.texts[p] if len(self.texts[p]) == len(low) else low  # lower() can change a length (rare Unicode); offsets then hold for the lowered text only
                            lines.append({"line": n, "text": _snippet(orig[a:b].rstrip("\r"), words[0])})
                    i = low.find(words[0], i + 1)
                results.append({"kind": "text", "id": p, "title": p, "href": peek.files_href(p), "file_kind": self.kinds.get(p), "lines": lines})
            if results:
                out["groups"].append({"name": "text", "label": LABELS["text"], "total": len(files), "results": results})
        return out

    def _starts(self, p) -> list:
        """The offset at which each line of a file starts, cached until the next build."""
        s = self._line_starts.get(p)
        if s is None:
            t = self.lower[p]
            s = [0]
            i = t.find("\n")
            while i >= 0:
                s.append(i + 1)
                i = t.find("\n", i + 1)
            if s[-1] == len(t) and len(s) > 1:
                s.pop()  # a final newline does not start a line
            self._line_starts[p] = s
        return s

    def _exact(self, q: str) -> list:
        cands = [q]
        m = re.fullmatch(r"memo\s*([0-9]+[a-z]?)", q, re.I)
        if m:
            cands.insert(0, "memo" + m.group(1).lower())
        m = re.fullmatch(r"(?:adr[- ]?)?([0-9]{1,4})", q, re.I)
        if m and q.lower().startswith("adr"):
            cands.insert(0, "adr-" + m.group(1).zfill(4))
        cands += [p + q for p in PREFIXES if not q.startswith(p)]
        seen, out = set(), []
        for c in cands:
            if c in self.ids and c not in seen:
                seen.add(c)
                e = self.ids[c]
                out.append({"kind": e["group"], "id": c, "title": e["title"], "href": e["href"], "status": e["status"]})
        return out


def _all_in(words, text) -> bool:
    return all(w in text for w in words)


def _top_of(c):
    h = c["href"]
    if h.startswith("#/files/"):
        from urllib.parse import unquote
        p = unquote(h[len("#/files/"):])
        return p.split("/")[0] if "/" in p else None
    return "roadmap" if h.startswith("/roadmap/") else None


def _snippet(line: str, word: str) -> str:
    s = line.strip()
    if len(s) <= SNIPPET:
        return s
    i = s.lower().find(word)
    start = max(0, i - SNIPPET // 3)
    return ("…" if start else "") + s[start:start + SNIPPET] + "…"
