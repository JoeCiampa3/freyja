"""
Thread viewer brief 1, T5: what a file page gets beyond the bytes (tools/ui/views.py), and gate G-A8: every relative link in every committed
dossier resolves to an app route or a tracked file (zero broken), checked by Python's path rule and by the page's own renderer; broken
relative links in authored Markdown are counted and listed, not failed.

Run from the repo root:
    python -m pytest tests/test_ui_files.py
"""
import json
import posixpath
import re
import subprocess
from urllib.parse import quote

import pytest
from rmhelp import REPO
from test_ui_harness import BROWSER, run_page
from test_ui_repo import FILES, HOST, app_for, file_url, get, make_repo

from envelope import registry
from thread import addr, build

LINK = re.compile(r"(?<!!)\[(?:[^\]\[]|\[[^\]]*\])*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def tracked():
    return subprocess.run(["git", "ls-files"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()


def relative_links(path, text):
    """[(href, resolved path or None)] for every relative Markdown link outside fenced code."""
    body = re.sub(r"^```.*?^```", "", text, flags=re.S | re.M)
    out = []
    for href in LINK.findall(body):
        if re.match(r"^[a-z][a-z0-9+.-]*:", href, re.I) or href.startswith("#"):
            continue
        h = href.split("#")[0].split("?")[0]
        joined = h.lstrip("/") if h.startswith("/") else posixpath.join(posixpath.dirname(path), h)
        norm = posixpath.normpath(joined)
        out.append((href, None if norm.startswith("..") else norm))
    return out


# ---- G-A8

def test_every_relative_link_in_every_committed_dossier_resolves_to_a_tracked_file():
    files = set(tracked())
    dirs = {"/".join(p.split("/")[:i]) for p in files for i in range(1, p.count("/") + 1)}
    dossiers = sorted(p for p in files if p.startswith("thread/dossiers/") and p.endswith(".md")) + ["thread/STATUS.md"]
    assert len(dossiers) > 30
    broken, n = [], 0
    for p in dossiers:
        for href, target in relative_links(p, (REPO / p).read_text(encoding="utf-8")):
            n += 1
            if target is None or (target not in files and target.rstrip("/") not in dirs):
                broken.append((p, href))
    assert broken == [] and n > 100
    print(f"G-A8: {len(dossiers)} dossiers, {n} relative links, 0 broken")


@pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser found")
def test_the_pages_renderer_finds_no_broken_link_in_any_dossier_and_lists_the_authored_ones(tmp_path):
    files = tracked()
    md = [p for p in files if p.endswith(".md")]
    texts = {p: (REPO / p).read_text(encoding="utf-8") for p in md}
    script = r"""
const known = { paths: new Set(D.files), dirs: new Set() };
for (const f of D.files) { const parts = f.split("/"); for (let i = 1; i < parts.length; i++) known.dirs.add(parts.slice(0, i).join("/")); }
const broken = {};
for (const [p, t] of Object.entries(D.texts)) {
  const r = L.renderMarkdown(L.splitFrontMatter(t).body, { base: p, known });
  if (r.broken.length) broken[p] = r.broken;
}
extra.broken = broken;
check("no dossier has a broken link", Object.keys(broken).filter((p) => p.startsWith("thread/dossiers/") || p === "thread/STATUS.md").length === 0, Object.keys(broken).filter((p) => p.startsWith("thread/")));
"""
    out = run_page(tmp_path, {"files": files, "texts": texts}, script)
    assert out["fails"] == [], out["fails"]
    authored = {p: v for p, v in out["broken"].items() if not p.startswith("thread/")}
    total = sum(len(v) for v in authored.values())
    print(f"G-A8 authored: {len(md)} Markdown files, {total} broken relative links in {len(authored)} files")
    for p, v in sorted(authored.items()):
        print(f"  {p}: {', '.join(v[:6])}{' ...' if len(v) > 6 else ''}")
    # the page's renderer and Python's path rule agree on what is broken
    files_set = set(files)
    dirs = {"/".join(p.split("/")[:i]) for p in files for i in range(1, p.count("/") + 1)}
    py = {}
    for p, t in texts.items():
        fm = re.match(r"---[ \t]*\r?\n.*?^---[ \t]*$\r?\n?", t, re.S | re.M)  # FreyjaLogic.splitFrontMatter's rule
        bad = [href for href, target in relative_links(p, t[fm.end():] if fm else t)
               if target is None or (target not in files_set and target.rstrip("/") not in dirs)]
        if bad:
            py[p] = bad
    assert sorted(py) == sorted(out["broken"]), (sorted(set(py) ^ set(out["broken"])))[:5]


# ---- the file extras, on a git fixture

def test_markdown_carries_its_front_matter(tmp_path):
    root = make_repo(tmp_path / "r", {**FILES, "notes/n.md": "---\nid: rm.x\nlinks: [adr-0001, seg.a]\n---\n# N\n", "notes/bad.md": "---\na: [\n---\nx\n"})
    app = app_for(root)
    assert get(app, file_url("notes/n.md")).json()["front_matter"] == {"data": {"id": "rm.x", "links": ["adr-0001", "seg.a"]}}
    assert "error" in get(app, file_url("notes/bad.md")).json()["front_matter"]
    assert "front_matter" not in get(app, file_url("notes/a.md")).json()


def test_yaml_is_parsed_as_the_thread_reads_records(tmp_path):
    root = make_repo(tmp_path / "r", {**FILES, "notes/y.yaml": "a: 1\nb: [x, 2026-01-02]\n", "notes/bad.yaml": "a: [\n"})
    app = app_for(root)
    assert get(app, file_url("notes/y.yaml")).json()["data"] == {"a": 1, "b": ["x", "2026-01-02"]}
    assert "parse_error" in get(app, file_url("notes/bad.yaml")).json()


def test_a_csv_is_shown_in_file_order_with_the_address_sources_verdict(tmp_path):
    root = make_repo(tmp_path / "r", {**FILES, "data/t.csv": "# note\nstation,hw\n40.0,1\n30.0,2\n", "data/dup.csv": "k,v\na,1\na,2\n"})
    app = app_for(root)
    t = get(app, file_url("data/t.csv")).json()["table"]
    assert t == {"header": ["station", "hw"], "rows": [["40.0", "1"], ["30.0", "2"]], "error": None}
    assert "duplicate first-column key" in get(app, file_url("data/dup.csv")).json()["table"]["error"]


def test_an_stl_is_counted_and_bounded_by_the_registrys_reader():
    app = app_for(REPO)
    stls = [p for p in tracked() if p.endswith(".stl")]
    assert stls
    for p in stls:
        got = get(app, file_url(p)).json()["stl"]
        v, f = registry.read_stl(REPO / p)
        assert got["triangles"] == len(f) and got["vertices"] == len(v)
        assert got["bounds_min"] == [float(x) for x in v.min(axis=0)] and got["bounds_max"] == [float(x) for x in v.max(axis=0)]


def test_consumes_with_hashes_say_unchanged_or_moved(tmp_path):
    app = app_for(REPO)
    b = build.build_root(REPO)
    side = next(p for p in tracked() if p.startswith("cad/sidecars/") and p.endswith(".json"))
    doc = json.loads((REPO / side).read_text(encoding="utf-8"))
    c = get(app, file_url(side)).json()["consumes_check"]
    assert [r["address"] for r in c["rows"]] == [x["address"] for x in doc["consumes"]]
    for r, x in zip(c["rows"], doc["consumes"]):
        cur = b.address_hash(x["address"])
        assert r["current"] == cur and r["state"] == ("unchanged" if cur == x["hash"] else "moved since written")


def test_the_characterization_file_is_compared_whole_through_its_inputs_banner():
    app = app_for(REPO)
    b = build.build_root(REPO)
    p = "data/characterization/upper_arm.json"
    doc = json.loads((REPO / p).read_text(encoding="utf-8"))
    c = get(app, file_url(p)).json()["consumes_check"]
    assert len(c["rows"]) == len(doc["consumes"]) and all(r["state"] == "no hash recorded" for r in c["rows"])
    now = "sha256:" + addr.hash_value({a: b.address_hash(a) for a in doc["consumes"]})
    assert c["whole"]["written"] == doc["inputs"] and c["whole"]["current"] == now
    assert c["whole"]["state"] == ("unchanged" if now == doc["inputs"] else "moved since written")
    print(f"characterization file: inputs {doc['inputs']} written, {now} now: {c['whole']['state']}")


def test_mentions_list_the_lines_naming_the_path(tmp_path):
    root = make_repo(tmp_path / "r", {**FILES, "notes/m.md": "see notes/a.md here\nand again notes/a.md\n"})
    m = get(app_for(root), file_url("notes/a.md")).json()["mentions"]
    assert {"path": "notes/m.md", "line": 1, "text": "see notes/a.md here"} in m and all(x["path"] != "notes/a.md" for x in m)
    assert [x["path"] for x in get(app_for(root), file_url("data/raw.csv")).json()["mentions"]] == ["CONVENTIONS.md", "data/s.yaml"]  # the kinds table and its banner name it
    assert get(app_for(root), file_url("top.md")).json()["mentions"] == []


def test_the_reader_is_unchanged_for_a_binary_file_and_quote_safe(tmp_path):
    root = make_repo(tmp_path / "r", {**FILES, "notes/sp ace.md": "x\n"})
    r = get(app_for(root), "/api/ui/file?path=" + quote("notes/sp ace.md", safe=""))
    assert r.status == 200 and r.json()["content"] == "x\n"
    assert get(app_for(root), file_url("data/img.png")).json().keys() >= {"sha256", "binary"} and HOST
