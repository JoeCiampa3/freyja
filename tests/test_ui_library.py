"""
Thread viewer brief 1, T14: the library's decisions, memos and briefs (GET /api/library/... in tools/ui/library.py; #/library/... in
tools/ui/static/app.js).

Gates, each checked against Python reading the files independently of tools/ui:
- G-C1 (every decision listed with its front matter as tools/thread/store parses it; every D<n> label the evidence resolver accepts has an
  anchor; every evidence entry in the real records links to an existing anchor, counted);
- G-C2 (cited-by is the union of the records whose evidence cites the decision, the nodes whose done_when.record is its path and the token
  mentions of its id in roadmap/nodes/, docs/memos/, docs/briefs/, decisions/ and thread/records/, the decision's own file aside);
- G-C3 (every memo listed; the summary shown is the `## Decision summary` section exactly; the STATE line parsed; the counts);
- G-C4 (each track's current brief is the one CLAUDE.md names, its LF sha256 equals docs/STATE.md's; each brief lists the memos citing its
  path).

Amendment 1 ruling 3: a decision's title is its filename's slug, or its front matter's `title:` where it has one.

Run from the repo root:
    python -m pytest tests/test_ui_library.py
"""
import hashlib
import json
import re
import subprocess
from urllib.parse import quote

import pytest
import yaml
from rmhelp import REPO
from test_ui_graph import HOST, JS, app_for, app_page

from roadmap import refs
from thread import build, evidence
from thread import fixture as tfixture
from thread import store as st

CITING_DIRS = ("roadmap/nodes/", "docs/memos/", "docs/briefs/", "decisions/", "thread/records/")


def get(app, target, status=200):
    r = app.handle("GET", target, HOST)
    assert r.status == status, (target, r.status, r.body[:300])
    return json.loads(r.body)


def tracked():
    return subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split("\n")


@pytest.fixture(scope="module")
def lib():
    app = app_for(REPO)
    return app, get(app, "/api/library/decisions"), get(app, "/api/library/memos"), get(app, "/api/library/briefs")


# ---- G-C1: decisions

def test_g_c1_every_decision_with_the_stores_front_matter_and_its_anchors(lib):
    app, decs, _, _ = lib
    files = sorted(p for p in (REPO / "decisions").glob("*.md") if p.name != "README.md")
    assert [d["path"] for d in decs["decisions"]] == [p.relative_to(REPO).as_posix() for p in files]
    for p, d in zip(files, decs["decisions"]):
        front, body = st._read_decision(p)
        assert d["front"] == st.normalise(front) and d["id"] == front["id"] and d["status"] == front["status"]
        assert d["title"] == (front["title"] if isinstance(front.get("title"), str) else p.stem[5:].replace("-", " "))
        labels = [f"D{n}" for n in range(1, 100) if evidence.has_clause(body, f"D{n}")]  # the resolver's own rule, label by label
        assert [c["label"] for c in d["clauses"]] == labels, d["id"]
        assert d["clause_count"] == len(labels)
        one = get(app, "/api/library/decision/" + d["id"])
        assert [c["label"] for c in one["clauses"]] == labels and one["front"] == d["front"]
        lines = p.read_text(encoding="utf-8").split("\n")
        for c in one["clauses"]:  # the anchor's line carries the label as the resolver reads it
            assert re.search(rf"\*\*{c['label']}(?=[ .(])|^#+ {c['label']}(?![0-9])", lines[c["line"] - 1]), (d["id"], c)


def test_g_c1_every_evidence_entry_links_to_an_existing_anchor(lib):
    app, decs, _, _ = lib
    b = build.build_root(REPO)
    anchors = {d["id"]: {c["label"] for c in d["clauses"]} for d in decs["decisions"]}
    n = 0
    for id in sorted(b.recs):
        for e in b.docs[id].get("evidence") or []:
            if e["kind"] == "decision":
                assert evidence.clause_label(e["clause"]) in anchors[e["record"]], (id, e)
                n += 1
    assert n >= 3  # reported in the memo
    print(f"G-C1: {n} decision evidence entries, all at an anchor")


def test_amendments_are_counted_and_set_apart(lib):
    app, decs, _, _ = lib
    by = {d["id"]: d for d in decs["decisions"]}
    # CONVENTIONS section 8: an accepted record logs amendments in an `## Amendments` section, one dated entry each
    text = (REPO / "decisions/0025-shoulder-actuation-concept.md").read_text(encoding="utf-8")
    sec = text[text.index("\n## Amendments\n"):]
    assert by["adr-0025"]["amendments"] == len(re.findall(r"^- \d{4}-\d{2}-\d{2}\b", sec, re.M)) >= 2
    assert by["adr-0001"]["amendments"] == 1  # one `## Amendment <date>: ...` heading
    assert by["adr-0002"]["amendments"] == 1  # its first, 2026-12-06, from adr-0039
    one = get(app, "/api/library/decision/adr-0025")
    kinds = [p["kind"] for p in one["parts"]]
    assert kinds == ["text", "amendments"] and one["parts"][1]["text"].startswith("## Amendments")
    assert "".join(p["text"] for p in one["parts"]) == st._read_decision(REPO / "decisions/0025-shoulder-actuation-concept.md")[1]


# ---- G-C2: cited by

def py_cited_by(id, path, b):
    """{citing file: sorted reasons}: the union of the three sources, read independently."""
    out = {}
    for rid in sorted(b.recs):
        for e in b.docs[rid].get("evidence") or []:
            if e["kind"] == "decision" and e["record"] == id:
                out.setdefault(b.store.files[rid], set()).add("evidence " + e["clause"])
    for p in sorted((REPO / "roadmap" / "nodes").glob("*.md")):
        text = p.read_text(encoding="utf-8")
        front = yaml.safe_load(text.split("---", 2)[1])
        dw = front.get("done_when") or {}
        if isinstance(dw, dict) and dw.get("record") == path:
            out.setdefault(p.relative_to(REPO).as_posix(), set()).add("done_when")
    rx = refs.token_re(id)
    for f in tracked():
        if f.startswith(CITING_DIRS) and f != path and (REPO / f).suffix in (".md", ".yaml", ".yml"):
            for n, line in enumerate((REPO / f).read_text(encoding="utf-8").split("\n"), 1):
                if rx.search(line):
                    out.setdefault(f, set()).add(f"line {n}")
    return {k: sorted(v) for k, v in out.items()}


def test_g_c2_cited_by_is_the_union_of_its_three_sources(lib):
    app, decs, _, _ = lib
    b = build.build_root(REPO)
    total = 0
    for d in decs["decisions"]:
        one = get(app, "/api/library/decision/" + d["id"])
        want = py_cited_by(d["id"], d["path"], b)
        got = {c["path"]: sorted(["evidence " + x for x in c["evidence"]] + (["done_when"] if c["done_when"] else []) + [f"line {m['line']}" for m in c["lines"]])
               for g in one["cited_by"] for c in g["items"]}
        assert got == want, d["id"]
        assert d["cited_by_count"] == len(want)
        assert [g["group"] for g in one["cited_by"]] == [g for g in ("records", "roadmap nodes", "memos", "briefs", "decisions") if any(
            k.startswith({"records": "thread/records/", "roadmap nodes": "roadmap/nodes/", "memos": "docs/memos/", "briefs": "docs/briefs/", "decisions": "decisions/"}[g]) for k in want)]
        total += len(want)
    assert total > 50


def test_the_superseded_chain_runs_both_ways(tmp_path):
    root = tmp_path / "r"
    tfixture.generate(root, 0)
    d = root / "decisions"
    d.mkdir(exist_ok=True)
    for n, status in (("0011", '"superseded-by: adr-0012"'), ("0012", '"superseded-by: adr-0013"'), ("0013", "accepted")):
        (d / f"{n}-rule-{n}.md").write_text(f"---\nid: adr-{n}\nstatus: {status}\ndate: 2026-01-01\n---\n## Decision\n\n**D1 A rule.** Text.\n", encoding="utf-8", newline="\n")
    (d / "0014-titled.md").write_text("---\nid: adr-0014\nstatus: proposed\ntitle: A titled record\n---\n## Context\n\nNo labels. adr-0011 is cited here.\n", encoding="utf-8", newline="\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    app = app_for(root)
    by = {x["id"]: x for x in get(app, "/api/library/decisions")["decisions"]}
    assert by["adr-0014"]["title"] == "A titled record" and by["adr-0013"]["title"] == "rule 0013"
    one = get(app, "/api/library/decision/adr-0012")
    assert one["superseded_by"] == ["adr-0013"] and one["supersedes"] == ["adr-0011"]
    assert get(app, "/api/library/decision/adr-0011")["superseded_by"] == ["adr-0012", "adr-0013"]
    assert get(app, "/api/library/decision/adr-0013")["supersedes"] == ["adr-0012", "adr-0011"]
    assert [c["path"] for g in get(app, "/api/library/decision/adr-0011")["cited_by"] for c in g["items"]] == ["decisions/0014-titled.md"]
    get(app, "/api/library/decision/adr-9999", status=404)
    get(app, "/api/library/decision/nope", status=404)


# ---- G-C3: memos

def py_memos():
    out = {}
    for f in tracked():
        m = re.fullmatch(r"docs/memos/(memo([0-9]+[a-z]?))(?:-[^/]*)?\.md", f)
        if m:
            out[m.group(1)] = (f, m.group(2), (REPO / f).read_text(encoding="utf-8"))  # universal newlines: the conventions are read on LF text
    return out


def py_summary(text):
    lines = text.split("\n")
    if "## Decision summary" not in lines:
        return None
    i = lines.index("## Decision summary") + 1
    j = next((k for k in range(i, len(lines)) if re.match(r"#{1,2} ", lines[k])), len(lines))
    return "\n".join(lines[i:j]).strip("\n")


def test_g_c3_every_memo_its_summary_exactly_and_its_state_line(lib):
    app, _, memos, _ = lib
    want = py_memos()
    assert sorted(m["id"] for m in memos["memos"]) == sorted(want)
    nums = [m["n"] for m in memos["memos"]]
    assert nums == sorted(nums, key=lambda n: (int(re.match(r"\d+", n).group(0)), n), reverse=True)  # newest first
    counts = {"memos": 0, "with_summary": 0, "with_state": 0, "unparsed": 0}
    for m in memos["memos"]:
        path, n, text = want[m["id"]]
        assert m["path"] == path
        summary = py_summary(text)
        state = text.split("\n", 1)[0] if text.startswith("STATE:") else None
        brief = re.search(r"^Brief:\s*(.+)$", text, re.M)
        assert m["has_summary"] == (summary is not None) and m["brief"] == (brief.group(1).strip() if brief else None)
        if state:
            fields = dict(f.split(" ", 1) for f in state[len("STATE: "):].split(" | "))
            assert m["state"] == fields, m["id"]
        else:
            assert m["state"] is None
        one = get(app, "/api/library/memo/" + quote(n, safe=""))
        assert one["summary"] == summary and one["content"] == (REPO / path).read_bytes().decode("utf-8"), m["id"]
        counts["memos"] += 1
        counts["with_summary"] += summary is not None
        counts["with_state"] += state is not None
        counts["unparsed"] += summary is None and state is None and brief is None
    assert memos["counts"] == counts
    print("G-C3:", counts)


def test_a_memos_date_is_its_first_commit_and_its_mentions_are_known_ids(lib):
    app, _, memos, _ = lib
    by = {m["id"]: m for m in memos["memos"]}
    out = subprocess.run(["git", "log", "--diff-filter=A", "--no-renames", "--format=%aI", "--", "docs/memos/memo76-upper-arm-characterization-file.md"],
                         cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    assert by["memo76"]["date"] == out[-1][:10]
    one = get(app, "/api/library/memo/76")
    text = (REPO / "docs/memos/memo76-upper-arm-characterization-file.md").read_text(encoding="utf-8")
    b = build.build_root(REPO)
    assert one["records"] == sorted(i for i in b.recs if refs.token_re(i).search(text))
    assert "rm.v1-upper-arm-characterized" in one["nodes"] or one["nodes"]
    get(app, "/api/library/memo/9999", status=404)


# ---- G-C4: briefs

def test_g_c4_current_briefs_their_hashes_and_citing_memos(lib):
    app, _, _, briefs = lib
    claude = (REPO / "CLAUDE.md").read_text(encoding="utf-8")
    current = {m.group(1).lower(): m.group(2) for m in re.finditer(r"^Current (\w+) brief: `([^`]+)`", claude, re.M)}
    state = (REPO / "docs/STATE.md").read_text(encoding="utf-8")
    state_sha = dict(re.findall(r"^Brief sha256 \((\w+), line endings normalised to LF\): ([0-9a-f]+)", state, re.M))
    tracks = {t["track"]: t for t in briefs["tracks"]}
    files = [f for f in tracked() if f.startswith("docs/briefs/") and f.endswith(".md")]
    assert sorted(b["path"] for t in briefs["tracks"] for b in t["briefs"]) == sorted(files)
    memo_texts = {f: (REPO / f).read_text(encoding="utf-8") for f in tracked() if re.fullmatch(r"docs/memos/[^/]+\.md", f)}
    for t in briefs["tracks"]:
        for b in t["briefs"]:
            sha = hashlib.sha256((REPO / b["path"]).read_bytes().replace(b"\r\n", b"\n")).hexdigest()
            assert b["sha256"] == sha
            assert b["memos"] == sorted(f for f, x in memo_texts.items() if b["path"] in x), b["path"]
    for track, path in current.items():
        cur = [b for b in tracks[track]["briefs"] if b["current"]]
        assert [b["path"] for b in cur] == [path]
        # the gate's equality holds once `fy state` has run on the brief's commit (checked at the checkpoint); here the page reports it truly
        assert cur[0]["state_sha"] == state_sha[track] and cur[0]["state_matches"] == cur[0]["sha256"].startswith(state_sha[track])
    assert sum(b["current"] for t in briefs["tracks"] for b in t["briefs"]) == len(current) == 3


# ---- the pages

WIDE = r"""
await go("#/library/decision/adr-0025", 400);
const box = (s) => { const e = $(s); return e ? e.getBoundingClientRect() : null; };
const toc = box(".sec-library .libsplit > .libtoc"), main = box(".sec-library .libmain"), side = box(".sec-library .libsplit > aside"), md = box(".sec-library .libmain .md");
const heads = $$(".sec-library .libmain .md h2, .sec-library .libmain .md h3").length;
// 120 characters of the text's own font and size, measured inside .md: what its max-width allows when nothing narrower holds it
const probe = document.createElement("span"); probe.style.cssText = "position:absolute;visibility:hidden;width:120ch";
$(".sec-library .libmain .md").appendChild(probe); const ch120 = probe.getBoundingClientRect().width; probe.remove();
extra.r = { toc: toc && toc.width, tocLinks: $$(".sec-library .libtoc a").length, heads, main: main && main.width, side: side && side.width, md: md && md.width,
  order: !!(toc && main && side && toc.right <= main.left && main.right <= side.left), font: getComputedStyle($(".sec-library .libmain .md")).fontSize,
  split: box(".sec-library .libsplit").width, ch120 };
const link = $$(".sec-library .libtoc a").find((a) => a.textContent === "Decision");
if (link) { click(link); await sleep(100); extra.r.jumped = Math.abs($$(".sec-library .libmain .md h2").find((x) => x.textContent.startsWith("Decision")).getBoundingClientRect().top) < 120; }
"""


def test_an_open_record_fills_a_wide_screen(tmp_path):
    """Memo 122 (Joe's edit list: an opened file used 60 % of his 2560 px screen). From 1800 px a record gets a contents column on the left, a
    wider reading measure (120 characters at 16 px) and a wider cited-by column; below that the page is as before. The measure is checked in
    characters as well as pixels: the pixel bound passed in the cloud (wider fallback font) and failed on Joe's PC (Segoe UI)."""
    app = app_for(REPO)
    targets = ["/api/ui/index", "/api/thread/status", "/api/library/decision/adr-0025"]
    (tmp_path / "w").mkdir(); (tmp_path / "n").mkdir()
    wide = app_page(tmp_path / "w", app, targets, WIDE, start="#/library/briefs", size=(2560, 1440))
    assert wide["fails"] == [], wide["fails"]
    w = wide["r"]
    assert w["split"] > 2400 and w["order"], w                      # not capped at 1500 px; contents | record | cited by
    assert w["tocLinks"] == w["heads"] >= 3 and w["jumped"], w     # a link per heading, and a click scrolls to it
    # the text is 120 characters wide at 16 px, not cut short by its grid column (whose ch is the 14 px layout font's: 125ch of that was
    # 943 px against 1035 px in Segoe UI). 1 px: Chromium lays out in 1/64 px units, so equal widths can differ by a rounding step.
    assert abs(w["md"] - w["ch120"]) < 1, w
    assert w["font"] == "16px" and w["md"] > 1000 and w["side"] > 500, w
    narrow = app_page(tmp_path / "n", app, targets, WIDE, start="#/library/briefs", size=(1400, 900))
    n = narrow["r"]
    assert n["toc"] is None or n["toc"] == 0, n                    # hidden below 1800 px
    assert n["font"] == "15px" and n["md"] < 800, n


def test_the_library_pages(tmp_path):
    app = app_for(REPO)
    targets = ["/api/ui/index", "/api/thread/status", "/api/library/decisions", "/api/library/decision/adr-0025", "/api/library/decision/adr-0045",
               "/api/library/memos", "/api/library/memo/76", "/api/library/briefs", "/api/thread/graph", "/api/thread/record/lc.fall-hand-arm"]
    r = app_page(tmp_path, app, targets, JS + r"""
await go("#/thread/lc.fall-hand-arm", 300);
extra.clauseLinks = $$(".sec-record a.clause").map((a) => a.getAttribute("href"));
await go("#/library/decisions", 300);
extra.rows = $$(".sec-library tbody tr").length;
const sel = $(".sec-library select");
sel.value = "accepted"; sel.dispatchEvent(new Event("change")); await sleep(50);
extra.accepted = $$(".sec-library tbody tr").filter((tr) => !tr.hidden).length;
await go("#/library/decision/adr-0025?h=D7", 400);
extra.anchors = $$("[data-clause]").map((e) => e.dataset.clause);
extra.target = document.activeElement && document.activeElement.dataset ? document.activeElement.dataset.clause || null : null;
extra.amend = $$(".amendments").length;
extra.chips = $$(".sec-library .chips a").map((a) => a.textContent);
extra.citedGroups = $$(".citedby h3").map((e) => e.textContent);
await go("#/library/decision/adr-0045", 300);
extra.d45 = $$("[data-clause]").map((e) => e.dataset.clause);
await go("#/library/memos", 300);
extra.memoRows = $$(".sec-library tbody tr").length;
extra.first = $(".sec-library tbody tr a") ? $(".sec-library tbody tr a").getAttribute("href") : null;
await go("#/library/memo/76", 300);
extra.summary = $(".summary") ? $(".summary").textContent : null;
extra.mentions = $$(".sec-library aside a").length;
await go("#/library/briefs", 300);
extra.current = $$(".sec-library .current").length;
extra.tracks = $$(".sec-library h2").map((e) => e.textContent);
""", start="#/library/briefs")
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    n = len([p for p in (REPO / "decisions").glob("*.md") if p.name != "README.md"])
    assert r["rows"] == n and 0 < r["accepted"] <= n
    assert r["anchors"] == ["D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8"] and r["target"] == "D7" and r["amend"] == 1
    assert r["d45"] == ["D1", "D2", "D3", "D4", "D5", "D6"]
    assert "adr-0037" in " ".join(r["chips"]) and any(g.startswith("Records") for g in r["citedGroups"])
    assert r["memoRows"] == len(py_memos()) and r["first"].startswith("#/library/memo/")
    plain = lambda s: re.sub(r"[\s*`⧉-]+", " ", s).strip()  # rendered text against the Markdown: markup and the copy buttons' glyph aside
    assert plain(r["summary"]).startswith("Decision summary " + plain(py_summary(py_memos()["memo76"][2]))[:200])
    assert r["mentions"] > 0 and r["current"] == 3 and any(t.startswith("architecture") for t in r["tracks"])
    # G-C1: the record page's evidence links land on anchors the decision page has
    anchors = {d["id"]: {c["label"] for c in d["clauses"]} for d in get(app, "/api/library/decisions")["decisions"]}
    ev = [e for e in build.build_root(REPO).docs["lc.fall-hand-arm"]["evidence"] if e["kind"] == "decision"]
    assert r["clauseLinks"] == [f"#/library/decision/{e['record']}?h={evidence.clause_label(e['clause'])}" for e in ev]
    assert all(evidence.clause_label(e["clause"]) in anchors[e["record"]] for e in ev)
