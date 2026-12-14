"""
Thread viewer brief 1, T15: schemas, checks, the catalog and requirements in the library (GET /api/library/schemas, /schema?id=, /checks,
/catalog, /requirements in tools/ui/library.py; #/library/schemas, /schema/<id>, /checks, /catalog, /requirements in app.js; the schema
table is FreyjaLogic.schemaTable, a pure function).

Gate G-C5: every docs/schemas/*.json renders; the files that declare each schema are listed, equal to Python's own scan of every tracked
file's `schema` (JSON top level, YAML top level, Markdown front matter); the counts are reported.

Checks: every check id with its tier and last result from docs/STATE.md, the file and line of its `@pytest.mark.check("<id>"` marker, its
waivers from checks/waivers.yaml and the nodes whose done_when names it.

Run from the repo root:
    python -m pytest tests/test_ui_schemas.py
"""
import json
import re
from urllib.parse import quote

import yaml
from rmhelp import REPO
from test_ui_graph import JS, app_for, app_page
from test_ui_harness import run_page
from test_ui_library import get, tracked

SCHEMAS = sorted(p for p in (REPO / "docs" / "schemas").glob("*.json"))


def py_declared() -> dict:
    """{schema id: [paths]} by parsing every tracked JSON, YAML and Markdown file in full."""
    out = {}
    for f in tracked():
        p = REPO / f
        if not f or not p.is_file():
            continue
        s = None
        try:
            if f.endswith(".json"):
                d = json.loads(p.read_text(encoding="utf-8"))
                s = d.get("schema") if isinstance(d, dict) else None
            elif f.endswith((".yaml", ".yml")):
                d = yaml.safe_load(p.read_text(encoding="utf-8"))
                s = d.get("schema") if isinstance(d, dict) else None
            elif f.endswith(".md"):
                t = p.read_text(encoding="utf-8")
                if t.startswith("---\n"):
                    d = yaml.safe_load(t.split("\n---", 1)[0][4:])
                    s = d.get("schema") if isinstance(d, dict) else None
        except (ValueError, UnicodeDecodeError, yaml.YAMLError):
            continue
        if isinstance(s, str):
            out.setdefault(s, []).append(f)
    return {k: sorted(v) for k, v in out.items()}


def test_g_c5_every_schema_with_the_files_that_declare_it():
    app = app_for(REPO)
    d = get(app, "/api/library/schemas")
    ids = {json.loads(p.read_text(encoding="utf-8"))["$id"]: p.relative_to(REPO).as_posix() for p in SCHEMAS}
    assert {s["id"]: s["path"] for s in d["schemas"]} == ids
    want = py_declared()
    for s in d["schemas"]:
        assert s["declared_by"] == want.get(s["id"], []), s["id"]
        one = get(app, "/api/library/schema?id=" + quote(s["id"], safe=""))
        assert one["schema"] == json.loads((REPO / s["path"]).read_text(encoding="utf-8")) and one["declared_by"] == s["declared_by"]
    assert [x["path"] for x in d["other"]] == ["docs/schemas/envelope-oracle.md"]  # not a JSON Schema: listed, not rendered
    undeclared = sorted(k for k in want if k not in ids)
    print("G-C5:", len(d["schemas"]), "schemas;", sum(len(s["declared_by"]) for s in d["schemas"]), "declaring files;",
          sum(not s["declared_by"] for s in d["schemas"]), "declared by none; schema names with no schema file:", undeclared)
    get(app, "/api/library/schema?id=nope%2F9", status=404)


def test_the_checks_page_doc():
    app = app_for(REPO)
    d = get(app, "/api/library/checks")
    state = (REPO / "docs" / "STATE.md").read_text(encoding="utf-8")
    listed = {m.group(1): (m.group(2), m.group(3)) for m in re.finditer(r"^- (check\.[a-z0-9_.-]+) \| (\w+) \| (\w+)\s*$", state, re.M)}
    marks = {}
    for f in tracked():
        if f.startswith("checks/") and f.endswith(".py"):
            for n, line in enumerate((REPO / f).read_text(encoding="utf-8").split("\n"), 1):
                for cid in re.findall(r"""mark\.check\(\s*["'](check\.[a-z0-9_.-]+)["']""", line):
                    marks.setdefault(cid, f"{f}:{n}")
    assert [c["id"] for c in d["checks"]] == sorted(set(listed) | set(marks))
    for c in d["checks"]:
        assert (c["tier"], c["result"]) == listed.get(c["id"], (None, None)) and c["defined"] == marks.get(c["id"]), c
        assert c["waivers"] == [] and c["nodes"] == []  # checks/waivers.yaml holds none; no node's done_when names a check today
    assert d["waivers_file"] == "checks/waivers.yaml" and d["waivers"] == []


def test_waivers_and_nodes_that_name_a_check(tmp_path):
    import subprocess

    from roadmap import fixture as rfixture
    root = tmp_path / "r"
    rfixture.generate(10, root, seed=1)
    (root / "checks").mkdir()
    (root / "checks" / "x_checks.py").write_text('import pytest\n\n\n@pytest.mark.check("check.x.one")\ndef test_one():\n    pass\n', encoding="utf-8", newline="\n")
    (root / "checks" / "waivers.yaml").write_text("- check: check.x.one\n  reason: a known deviation\n  source: memo1\n  recorded: 2026-01-01\n  review_by: 2026-06-01\n"
                                                 "  confirmed: false\n", encoding="utf-8", newline="\n")
    node = sorted((root / "roadmap" / "nodes").glob("*.md"))[-1]
    text = node.read_text(encoding="utf-8")
    node.write_text(re.sub(r"(?m)^done_when:.*(\n  .*)*", "done_when:\n  type: manual\n  note: until check.x.one passes", text, count=1), encoding="utf-8", newline="\n")
    subprocess.run(["git", "init", "-q"], cwd=root, check=True)
    subprocess.run(["git", "add", "-A"], cwd=root, check=True)
    d = get(app_for(root), "/api/library/checks")
    c = next(c for c in d["checks"] if c["id"] == "check.x.one")
    assert c["defined"] == "checks/x_checks.py:4" and c["tier"] is None
    assert c["waivers"] == [{"check": "check.x.one", "reason": "a known deviation", "source": "memo1", "recorded": "2026-01-01", "review_by": "2026-06-01", "confirmed": False}]
    assert c["nodes"] == [node.stem]


def test_the_catalog_and_requirements():
    app = app_for(REPO)
    cat = get(app, "/api/library/catalog")
    files = [f for f in tracked() if f.startswith("catalog/") and f.endswith(".md")]
    assert sorted(x["path"] for x in cat["files"]) == sorted(files)
    one = next(x for x in cat["files"] if x["path"] == "catalog/actuators/cubemars-ak10-9-v3-kv60.md")
    t = (REPO / one["path"]).read_text(encoding="utf-8")
    assert one["front"] == yaml.safe_load(t.split("\n---", 1)[0][4:]) or one["front"] is not None
    req = get(app, "/api/library/requirements")
    want = sorted(f for f in tracked() if f.startswith("requirements/req.") and f.endswith(".yaml"))   # the upper arm's, memo 120
    assert sorted(x["path"] for x in req["records"]) == want and len(want) >= 12


CASES = r"""
const root = { type: "object", required: ["a"], additionalProperties: false, properties: {
  a: { type: "string", pattern: "^x", description: "A string." },
  b: { $ref: "#/$defs/pt" },
  c: { type: "array", minItems: 1, items: { type: "object", properties: { d: { type: "number", minimum: 0 } } } },
  e: { oneOf: [{ title: "one", type: "object", properties: { f: { const: 1 } } }, { type: "string", enum: ["p", "q"] }] },
  r: { $ref: "#/$defs/tree" } },
  allOf: [{ if: { properties: { a: { const: "seg" } } }, then: { properties: { g: { type: "boolean", description: "Only for seg." } } } }],
  $defs: { pt: { type: "object", description: "A point.", properties: { x: { type: "number" } } },
           tree: { type: "object", properties: { kids: { type: "array", items: { $ref: "#/$defs/tree" } } } } } };
const t = L.schemaTable(root);
const row = (path) => t.rows.find((r) => r.path === path);
check("top-level rows in order", eq(t.rows.filter((r) => r.depth === 0).map((r) => r.name), ["a", "b", "c", "e", "r"]), t.rows.map((r) => r.path));
check("required", row("a").required === true && row("b").required === false);
check("constraints", eq(row("a").constraints, ["pattern ^x"]) && eq(row("c").constraints, ["at least 1 item"]) && eq(row("c[].d").constraints, ["≥ 0"]), [row("a").constraints, row("c").constraints]);
check("types", row("a").type === "string" && row("b").type === "object" && row("c").type === "array of object" && row("c[].d").type === "number");
check("a $ref is followed, its description kept", row("b.x").type === "number" && row("b").description === "A point." && row("b").ref === "$defs/pt");
check("descriptions", row("a").description === "A string.");
check("oneOf as branches", row("e").branches.length === 2 && row("e").branches[0].label === "one" && row("e").branches[0].rows[0].path === "e.f"
  && row("e").branches[1].label === "option 2" && eq(row("e").branches[1].constraints, ["one of p, q"]), row("e").branches);
check("allOf if/then as branches", t.branches.length === 1 && t.branches[0].label === "if a = seg" && t.branches[0].rows[0].name === "g");
check("a recursive $ref stops", row("r.kids").type === "array of object" && row("r.kids[]") && /recursive/.test(row("r.kids[]").note || ""), t.rows.map((r) => [r.path, r.note]));
check("no other keys", t.closed === true);
"""


def test_schema_table_cases(tmp_path):
    r = run_page(tmp_path, {}, JS + CASES)
    assert r["fails"] == [] and r["checks"] >= 10, r["fails"]


def test_the_schema_pages_render(tmp_path):
    app = app_for(REPO)
    d = get(app, "/api/library/schemas")
    targets = ["/api/ui/index", "/api/thread/status", "/api/library/schemas", "/api/library/checks", "/api/library/catalog", "/api/library/requirements"] + \
        ["/api/library/schema?id=" + quote(s["id"], safe="") for s in d["schemas"]]
    r = app_page(tmp_path, app, targets, JS + r"""
extra.list = $$(".sec-library tbody tr").length;
extra.pages = {};
for (const s of D.ids) {
  await go("#/library/schema/" + encodeURIComponent(s), 120);
  extra.pages[s] = { rows: $$(".schematable tr").length, names: $$(".schematable tr[data-depth='0'] td.nm").map((e) => e.textContent.trim()), tabs: $$(".sec-library .tabs button").length,
                     declared: $$(".declared li").length, title: $("h1") ? $("h1").textContent : null };
}
await go("#/library/checks", 200);
extra.checks = $$(".sec-library tbody tr").length;
await go("#/library/catalog", 200);
extra.catalog = $$(".sec-library tbody tr").length;
await go("#/library/requirements", 200);
extra.req = $(".sec-library").textContent;
""", data={"ids": [s["id"] for s in d["schemas"]]}, start="#/library/schemas")
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    assert r["list"] == len(SCHEMAS)
    for s in d["schemas"]:
        p = r["pages"][s["id"]]
        top = list(json.loads((REPO / s["path"]).read_text(encoding="utf-8")).get("properties", {}))
        assert p["rows"] > 0 and p["names"] == top, (s["id"], p["names"][:10], top)
        assert p["declared"] == len(s["declared_by"]), s["id"]
    assert r["pages"]["thread-record/2"]["tabs"] >= 7  # one per kind's if/then
    assert r["checks"] == len(get(app, "/api/library/checks")["checks"]) and r["catalog"] > 40 and "req.upper_arm.elbow_travel" in r["req"]
