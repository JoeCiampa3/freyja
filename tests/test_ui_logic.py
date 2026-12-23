"""
Thread viewer brief 1, T4: FreyjaLogic (tools/ui/static/logic.js) in a headless browser, against values Python computes independently.
The router round-trips every route the brief names; relative links resolve as posixpath does; the Markdown renderer escapes raw HTML,
drops unsafe link targets, rewrites relative links to the app's pages and gives every heading an anchor; every status has a glyph and a
word; the tree shaping counts what Python counts.

Run from the repo root:
    python -m pytest tests/test_ui_logic.py
"""
import posixpath

import pytest
from test_ui_harness import BROWSER, run_page

pytestmark = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the logic tests need one")

ROUTES = [  # every route of the brief, with a path and an address that need encoding
    ("#/home", {"name": "home"}),
    ("#/search?q=memo+76", {"name": "search", "q": "memo 76"}),
    ("#/search?q=elbow&group=records&dir=thread", {"name": "search", "q": "elbow", "group": "records", "dir": "thread"}),
    ("#/files", {"name": "files", "path": ""}),
    ("#/files/docs%2Fmemos%2Fmemo76-upper-arm-characterization-file.md", {"name": "files", "path": "docs/memos/memo76-upper-arm-characterization-file.md"}),
    ("#/files/data%2Fcharacterization%2Fupper_arm.json?at=%2Finterfaces%2F0%2Fframe", {"name": "files", "path": "data/characterization/upper_arm.json", "at": "/interfaces/0/frame"}),
    ("#/files/CONVENTIONS.md?h=2-layout", {"name": "files", "path": "CONVENTIONS.md", "h": "2-layout"}),
    ("#/address/thread%2Fderived%2Fjnt.elbow.json%23%2Fhinge_axes%2Felbow_right", {"name": "address", "address": "thread/derived/jnt.elbow.json#/hinge_axes/elbow_right"}),
    ("#/address/data%2Fenvelope%2Fupper_arm_R_sections.csv%23%2F40.0%2Fhw_lat_mm", {"name": "address", "address": "data/envelope/upper_arm_R_sections.csv#/40.0/hw_lat_mm"}),
    ("#/thread", {"name": "thread"}),
    ("#/thread/seg.upper_arm", {"name": "record", "id": "seg.upper_arm"}),
    ("#/thread/seg.upper_arm?h=budgets", {"name": "record", "id": "seg.upper_arm", "h": "budgets"}),  # T10: a heading on the record page
    ("#/thread?view=orrery&focus=jnt.elbow&edge=housed_in%7Cpart.a%7Cseg.b&whatif=1",
     {"name": "thread", "view": "orrery", "focus": "jnt.elbow", "edge": "housed_in|part.a|seg.b", "whatif": "1"}),  # Amendment 2: the graph's state
    ("#/thread/work.upper-arm-characterization/why", {"name": "why", "id": "work.upper-arm-characterization"}),
    ("#/impact?a=snapshot%23%2Fupper_arm_right_mass", {"name": "impact", "a": "snapshot#/upper_arm_right_mass"}),
    ("#/impact?a=snapshot%23%2Fx&edit=snapshot%23%2Fx%3D1&edit=seg.a%23%2Fpurpose%3Db", {"name": "impact", "a": "snapshot#/x", "edits": ["snapshot#/x=1", "seg.a#/purpose=b"]}),
    ("#/lineage/data%2Fcharacterization%2Fupper_arm.json", {"name": "lineage", "path": "data/characterization/upper_arm.json"}),
    ("#/body", {"name": "body"}),
    ("#/tools", {"name": "tools"}),
    ("#/tools/trunk-joints", {"name": "tools", "tool": "trunk-joints"}),  # record 0040: the Tools menu
    ("#/library/decisions", {"name": "decisions"}),
    ("#/library/decision/adr-0045", {"name": "decision", "id": "adr-0045"}),
    ("#/library/memos", {"name": "memos"}),
    ("#/library/memo/76", {"name": "memo", "n": "76"}),
    ("#/library/decision/adr-0025?h=D7", {"name": "decision", "id": "adr-0025", "h": "D7"}),
    ("#/library/memo/78?h=findings", {"name": "memo", "n": "78", "h": "findings"}),
    ("#/library/briefs", {"name": "briefs"}),
    ("#/library/schemas", {"name": "schemas"}),
    ("#/library/schema/segment-characterization%2F1", {"name": "schema", "id": "segment-characterization/1"}),
    ("#/library/checks", {"name": "checks"}),
    ("#/library/checks?h=check.mjcf.mirror", {"name": "checks", "h": "check.mjcf.mirror"}),
    ("#/library/catalog", {"name": "catalog"}),
    ("#/library/requirements", {"name": "requirements"}),
    ("#/sim", {"name": "sim"}),
    ("#/sim/20261214-0900-walk_fwd", {"name": "sim", "id": "20261214-0900-walk_fwd"}),  # workbench brief 1, T8: one run
    ("#/cad/upper_arm_shell", {"name": "cad", "id": "upper_arm_shell"}),  # T9: one part
    ("#/claude", {"name": "claude"}),
]

REL = [("docs/memos/memo1.md", "../briefs/x.md"), ("thread/dossiers/seg.a.md", "jnt.b.md"), ("thread/dossiers/seg.a.md", "../records/seg.a.yaml#x"),
       ("thread/STATUS.md", "dossiers/lc.a.md"), ("a/b/c.md", "../../../x.md"), ("a/b.md", "./c/./d.md"), ("a/b.md", "/CONVENTIONS.md"), ("x.md", "y.md?q=1"),
       ("a/b.md", "c%20d.md"), ("a/b.md", "../../..")]


def expected_rel(base, href):
    h = href.split("#")[0].split("?")[0].replace("%20", " ")
    if h.startswith("/"):
        joined = h.lstrip("/")
    else:
        joined = posixpath.join(posixpath.dirname(base), h)
    norm = posixpath.normpath(joined)
    return None if norm.startswith("..") or norm == ".." else ("" if norm == "." else norm)


def test_logic_in_a_real_browser_engine(tmp_path):
    data = {"routes": ROUTES, "rel": [[b, hr, expected_rel(b, hr)] for b, hr in REL],
            "statuses": ["done", "in_progress", "active", "ready", "expandable", "blocked", "not_started", "unknown", "superseded", "stale", "proposed",
                         "accepted", "superseded-by: adr-0001", "unstamped", "current", "drifted", "PASS", "FAIL", "WAIVED", "pass", "fail", "awaiting"],
            "files": [{"path": "a/b/c.md", "size": 3}, {"path": "a/d.md", "size": 5}, {"path": "e.md", "size": 7}, {"path": "a/b/f.json", "size": 11}]}
    script = r"""
for (const [hash, want] of D.routes) {
  const got = L.routeParse(hash);
  check("parse " + hash, eq(Object.keys(got).sort().map((k) => [k, got[k]]), Object.keys(want).sort().map((k) => [k, want[k]])), got);
  check("format " + hash, L.routeFormat(want) === hash, L.routeFormat(want));
  check("round trip " + hash, eq(L.routeParse(L.routeFormat(want)), L.routeParse(hash)));
}
check("empty hash is home", L.routeParse("").name === "home" && L.routeParse("#/").name === "home");
check("an unknown route is notfound", L.routeParse("#/nope").name === "notfound" && L.routeParse("#/library/zzz").name === "notfound");
check("unencoded paths parse too", L.routeParse("#/files/docs/memos/x.md").path === "docs/memos/x.md");
for (const [base, href, want] of D.rel) check("relative " + base + " " + href, L.resolveRelative(base, href) === want, [L.resolveRelative(base, href), want]);
// markdown: raw html escaped, unsafe targets dropped, relative links rewritten, images reduced, headings anchored
const known = { paths: new Set(["docs/briefs/x.md", "docs/memos/a.png", "CONVENTIONS.md"]), dirs: new Set(["docs", "docs/briefs", "docs/memos"]) };
const md = L.renderMarkdown("# Top\n\n<script>alert(1)<\/script>\n\n[x](../briefs/x.md) [bad](javascript:alert(1)) [gone](nope.md) [web](https://example.org) [sec](#top)\n\n![shot](a.png) ![ext](https://example.org/i.png)\n\n## Top\n\n### Third `code`\n", { base: "docs/memos/m.md", known, self: (s) => "#/files/m?h=" + s });
check("raw html escaped", !md.html.includes("<script>") && md.html.includes("&lt;script&gt;"), md.html);
check("a script link is dropped", !/href="javascript/i.test(md.html) && md.html.includes('class="broken"'), md.html);
check("a relative link becomes the app's page for the tracked file", md.html.includes('href="#/files/docs%2Fbriefs%2Fx.md"'), md.html);
check("an untracked relative link is marked broken and counted", eq(md.broken.filter((b) => b === "nope.md"), ["nope.md"]), md.broken);
check("external links open outside", /href="https:\/\/example.org"[^>]*target="_blank"/.test(md.html));
check("in-page anchors go to this page's heading", md.html.includes('href="#/files/m?h=top"'));
check("a tracked image is shown from the reader, an outside one reduced to its alt text", md.html.includes('src="/api/ui/file?path=docs%2Fmemos%2Fa.png&amp;raw=1"') && !md.html.includes("example.org/i.png"), md.html);
check("headings get ids and anchors, repeats numbered", md.html.includes('id="h-top"') && md.html.includes('id="h-top-1"') && md.html.includes('class="hanchor"'));
check("the table of contents lists the headings", eq(md.toc.map((t) => [t.level, t.slug]), [[1, "top"], [2, "top-1"], [3, "third-code"]]), md.toc);
check("front matter splits", eq(L.splitFrontMatter("---\na: 1\n---\nbody\n"), { front: "a: 1\n", body: "body\n" }) && L.splitFrontMatter("no front\n").front === null);
for (const s of D.statuses) { const i = L.statusInfo(s); check("status " + s, i && i.glyph && i.label && i.cls && i.cls !== "", i); }
check("no status is no pill", L.statusInfo(null) === null);
const t = L.treeOf(D.files);
check("tree counts", t.count === 4 && t.size === 26 && t.dirs.length === 1 && t.files.length === 1 && t.dirs[0].count === 3 && t.dirs[0].dirs[0].count === 2, t);
check("subtree", L.subtree(t, "a/b").files.map((f) => f.path).join() === "a/b/c.md,a/b/f.json" && L.subtree(t, "zz") === null);
check("areas", L.areaOf("thread/records/seg.a.yaml") === "records" && L.areaOf("roadmap/nodes/rm.x.md") === "nodes" && L.areaOf("cad/x") === "CAD" && L.areaOf("README.md") === "other");
check("bytes", L.fmtBytes(512) === "512 B" && L.fmtBytes(2048) === "2.0 KB" && L.fmtBytes(3 * 1024 * 1024) === "3.0 MB");
check("ago", L.ago("2026-01-01T00:00:00Z", Date.parse("2026-01-01T00:05:00Z")) === "5 min ago");
const ap = L.addressParts("data/x.csv#/40.0/hw~1lat");
check("address parts", ap.source === "data/x.csv" && eq(ap.tokens, ["40.0", "hw/lat"]) && ap.isPath && L.pointerOf(ap.tokens) === "/40.0/hw~1lat", ap);
const sch = { properties: { a: { description: "the a", items: { $ref: "#/$defs/x" } } }, $defs: { x: { properties: { b: { description: "a b" } } } } };
check("schema descriptions follow properties, items and $ref", L.schemaDescription(sch, ["a"]) === "the a" && L.schemaDescription(sch, ["a", "0", "b"]) === "a b" && L.schemaDescription(sch, ["z"]) === null);
"""
    out = run_page(tmp_path, data, script)
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] > 100


def test_the_harness_detects_a_wrong_answer(tmp_path):
    out = run_page(tmp_path, {"routes": [["#/home", {"name": "files", "path": ""}]]}, r"""
for (const [hash, want] of D.routes) check("parse " + hash, eq(L.routeParse(hash), want), L.routeParse(hash));
""")
    assert out["checks"] == 1 and len(out["fails"]) == 1
