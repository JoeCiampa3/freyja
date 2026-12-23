"""
Thread viewer brief 1, T4: the page's static rules. script-src 'self' only (no inline script, no inline handler, no eval); nothing loads
from outside the server; HTML is built from data only through FreyjaLogic.renderMarkdown, assigned at one site; logic.js touches no DOM;
each page's CSS lives under its section's root class.

Run from the repo root:
    python -m pytest tests/test_ui_static.py
"""
import re

from rmhelp import REPO

STATIC = REPO / "tools" / "ui" / "static"
INDEX = (STATIC / "index.html").read_text(encoding="utf-8")
APP = (STATIC / "app.js").read_text(encoding="utf-8")
LOGIC = (STATIC / "logic.js").read_text(encoding="utf-8")
RENDER = (STATIC / "graph-render.js").read_text(encoding="utf-8")  # T9b: the thread graph's drawing
BODY = (STATIC / "body.js").read_text(encoding="utf-8")  # T18, Amendment 4: the body page
TOOLS = (STATIC / "tools.js").read_text(encoding="utf-8")  # record 0040 (proposed): the Tools menu's pages
AGENTS = (STATIC / "agents.js").read_text(encoding="utf-8")  # agent team brief 2, T8: the Agents tab
HARMONIA = (STATIC / "harmonia.js").read_text(encoding="utf-8")  # body plans brief 1: the Harmonia tab
GRAPH_CSS = (STATIC / "graph.css").read_text(encoding="utf-8")  # T9b: its look and the vendored fonts' faces
# workbench brief 1: the Claude tab (T5), MuJoCo's page side (T6), the sim pane (T8), the CAD pane (T9) and the Pickers pane (T10);
# posing-worker.js is the one file that runs under the worker policy (tests/test_workbench.py) and it evaluates nothing itself; spine.js is
# spine-model brief 1's Spine pane (T5, memo 130)
PANES = {n: (STATIC / n).read_text(encoding="utf-8") for n in ("claude.js", "posing.js", "posing-worker.js", "sim.js", "cad.js", "pickers.js", "spine.js")}


def test_t10_the_pickers_pane_talks_only_to_its_own_frame_on_this_origin():
    text = PANES["pickers.js"]
    assert text.count('addEventListener("message"') == 1
    assert "e.origin !== location.origin" in text and "e.source !== current.frame.contentWindow" in text
    posts = re.findall(r"postMessage\(([^;]*)\)", text)
    assert posts == ["m, location.origin"]
    assert '"*"' not in text


def test_the_page_is_compatible_with_the_content_security_policy():
    assert not re.findall(r"<script(?![^>]*\bsrc=)[^>]*>", INDEX)
    assert not re.search(r"\son[a-z]+\s*=", re.sub(r"<style.*?</style>", "", INDEX, flags=re.S))
    for name, text in (("app.js", APP), ("logic.js", LOGIC), ("graph-render.js", RENDER), ("body.js", BODY), ("tools.js", TOOLS), ("agents.js", AGENTS), ("harmonia.js", HARMONIA), *PANES.items()):
        assert "eval(" not in text and "new Function" not in text and "document.write" not in text, name
        assert "javascript:" not in text.replace('"javascript:"', ""), name
    assert "javascript:" not in INDEX


def test_nothing_loads_from_outside_the_server():
    scripts = re.findall(r'<script[^>]*\bsrc="([^"]+)"', INDEX)
    assert scripts == ["/vendor/marked.min.js", "/vendor/d3.min.js", "/static/logic.js", "/static/graph-render.js", "/static/body.js", "/static/tools.js", "/static/agents.js", "/static/harmonia.js", "/static/claude.js", "/static/posing.js", "/static/sim.js", "/static/cad.js", "/static/pickers.js", "/static/spine.js", "/static/app.js"]  # spine.js: spine-model brief 1 T5; d3: T13's lineage fan; body.js: T18; tools.js: record 0040; agents.js: brief 2 T8; harmonia.js: body plans brief 1; claude.js: workbench brief 1 T5; posing.js and sim.js: T6 and T8
    assert re.findall(r"<link[^>]+href=\"([^\"]+)\"", INDEX) == ["/static/graph.css"] and not re.findall(r"@import|url\(", INDEX)
    assert not re.findall(r"@import", GRAPH_CSS) and all(u.startswith("/static/fonts/") for u in re.findall(r"url\(([^)]*)\)", GRAPH_CSS))
    for name, text in (("index.html", INDEX), ("app.js", APP), ("logic.js", LOGIC), ("graph-render.js", RENDER), ("body.js", BODY), ("tools.js", TOOLS), ("agents.js", AGENTS), ("harmonia.js", HARMONIA), ("graph.css", GRAPH_CSS), *PANES.items()):
        urls = [u for u in re.findall(r"https?://[^\s\"')]+", text) if u != "http://www.w3.org/2000/svg"]
        assert urls == [], (name, urls)
        assert "cdn" not in text.lower(), name


def test_html_from_data_enters_only_through_the_markdown_renderer():
    sites = [m.start() for m in re.finditer(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", APP)]
    assert len(sites) == 1, len(sites)
    near = APP[sites[0] - 300: sites[0] + 80]
    assert "L.renderMarkdown(" in near and "div.innerHTML = out.html" in near
    assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", LOGIC)
    assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", BODY)  # T18: the body page builds by DOM construction
    assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", TOOLS)  # record 0040: so does the Tools page
    assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", AGENTS)  # brief 2 T8: and the Agents tab (Markdown through mdEl)
    assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", HARMONIA)  # body plans brief 1: and the Harmonia tab
    for name, text in PANES.items():  # workbench brief 1: and the panes
        assert not re.search(r"innerHTML|insertAdjacentHTML|outerHTML|DOMParser|createContextualFragment", text), name


def test_logic_touches_no_dom():
    code = re.sub(r"/\*.*?\*/|//[^\n]*", "", LOGIC, flags=re.S)
    for word in ("document", "window.location", "localStorage", "createElement", "querySelector", "addEventListener", "fetch("):
        assert word not in code, word
    assert "window.FreyjaLogic = " in code


def test_browser_storage_is_always_guarded():
    assert APP.count("localStorage") == 3  # all inside pref(), which catches
    body = APP.split("function pref(", 1)[1].split("\n  }\n", 1)[0]
    assert body.count("localStorage") == 3 and "try {" in body and "catch (e)" in body


def test_each_pages_css_lives_under_its_section_root():
    css = INDEX.split("<style>", 1)[1].split("</style>", 1)[0]
    pages = css.split("/* ---- pages", 1)[1].split("*/", 1)[1]
    rules = [r.strip() for r in re.findall(r"([^{}]+)\{[^{}]*\}", re.sub(r"/\*.*?\*/", "", pages, flags=re.S))]
    for sel in (s.strip() for r in rules for s in r.split(",")):
        assert sel.startswith((".page", ".sec-")), sel
    css = re.sub(r"@font-face\s*\{[^{}]*\}", "", re.sub(r"/\*.*?\*/", "", GRAPH_CSS, flags=re.S))  # graph.css: every rule under .sec-thread
    css = re.sub(r"@media[^{]*\{((?:[^{}]*\{[^{}]*\})*)\s*\}", r"", css)
    for sel in (s.strip() for r in re.findall(r"([^{}]+)\{[^{}]*\}", css) for s in r.split(",")):
        assert sel.startswith(".sec-thread"), sel


def test_a_name_that_names_nothing_is_dotted():
    css = INDEX.split("<style>", 1)[1].split("</style>", 1)[0]
    rule = re.search(r"\.ref\.missing \{([^}]*)\}", css).group(1)
    assert "underline dotted" in rule and "cursor: help" in rule


def test_the_top_bar_has_every_section_search_live_and_theme():
    nav = [n for n in re.findall(r'<a href="([^"]+)" data-sec="([a-z]+)">([A-Za-z]+)</a>', INDEX) if n[1] != "tools"]  # the Tools menu's pages are not sections
    assert [n[2] for n in nav] == ["Home", "Roadmap", "Thread", "Body", "Library", "Files", "Agents", "Harmonia"]
    assert 'id="q"' in INDEX and 'id="live"' in INDEX and 'id="theme"' in INDEX
    for k in ("<kbd>/</kbd>", "<kbd>?</kbd>", "<kbd>Esc</kbd>") + tuple(f"<kbd>g</kbd> <kbd>{c}</kbd>" for c in "htbrlf"):
        assert k in INDEX, k
