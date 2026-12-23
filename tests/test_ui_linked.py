"""
Thread viewer brief 1, T19: the roadmap and the app link both ways (tools/roadmap/viewer/ served at /roadmap/ by the composed app; Amendment 1
ruling 2: tools/ui/static/logic.js's renderMarkdown is the renderer of both pages).

Gates:
- G-C10: the roadmap viewer's tests pass with only T19's additions (tests/test_roadmap_viewer*.py, run by `fy test --ui`). On the roadmap page,
  every leaf whose done_when is `work` links to its work item's record page with its status, every `decision` criterion links to the decision's
  library page and every `artifact` criterion to its file; node bodies get the id linker; the shared top bar leads into the app. A record's
  References section links its nodes to /roadmap/#/node/<id>.
- G-C11: an unbuilt thread, a record that fails validation, a missing graph.json, a non-git root and a server that stops each yield a visible
  problem banner, never a blank page: one UI test per case.

Run from the repo root:
    python -m pytest tests/test_ui_linked.py
"""
import json
import re
import shutil
import subprocess

from rmhelp import REPO
from test_ui_graph import JS, app_for, app_page, make

HOST = {"Host": "127.0.0.1:8765"}


def state(app):
    return json.loads(app.handle("GET", "/api/state", HOST).body)


def test_g_c10_the_roadmap_page_links_into_the_app(tmp_path):
    app = app_for(REPO)
    nodes = state(app)["nodes"]
    crit = {i: n["done_when"] for i, n in nodes.items() if isinstance(n.get("done_when"), dict) and n["done_when"].get("type") in ("work", "decision", "artifact")}
    body_node = next(i for i in sorted(nodes) if re.search(r"(?<![a-z0-9_.-])adr-[0-9]{4}(?![a-z0-9_-])", (REPO / "roadmap" / "nodes" / f"{i}.md").read_text(encoding="utf-8").split("\n---", 1)[-1]))
    visit = sorted(crit) + [body_node]
    targets = ["/api/state", "/api/pins", "/api/ui/index"] + [f"/api/node/{i}" for i in visit]
    r = app_page(tmp_path, app, targets, r"""
await sleep(300);
extra.bar = Array.from(document.querySelectorAll("#appbar a")).map((a) => a.getAttribute("href"));
extra.done = {};
for (const id of D.visit) {
  location.hash = "#/node/" + encodeURIComponent(id); await sleep(140);
  const dd = Array.from(document.querySelectorAll("#view dt")).find((x) => x.textContent === "Done when");
  extra.done[id] = dd ? { text: dd.nextElementSibling.textContent, links: Array.from(dd.nextElementSibling.querySelectorAll("a")).map((a) => a.getAttribute("href")) } : null;
}
location.hash = "#/node/" + encodeURIComponent(D.body); await sleep(250);
extra.bodyLinks = Array.from(document.querySelectorAll("#view .md a")).map((a) => [a.textContent, a.getAttribute("href")]);
""", data={"visit": visit, "body": body_node}, start="#/node/" + visit[0], page_path="/roadmap/")
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    assert {"/#/home", "/roadmap/", "/#/thread", "/#/body", "/#/library/decisions", "/#/files"} <= set(r["bar"])
    graph = json.loads((REPO / "thread" / "graph.json").read_text(encoding="utf-8"))
    n = {"work": 0, "decision": 0, "artifact": 0}
    for i, dw in crit.items():
        got = r["done"][i]
        if dw["type"] == "work":
            assert f"/#/thread/{dw['work']}" in got["links"] and graph["work_statuses"][dw["work"]] in got["text"], (i, got)
        elif dw["type"] == "decision":
            adr = "adr-" + re.match(r"decisions/(\d{4})-", dw["record"]).group(1)
            assert f"/#/library/decision/{adr}" in got["links"], (i, got)
        else:
            assert "/#/files/" + dw["path"].replace("/", "%2F") in got["links"], (i, got)
        n[dw["type"]] += 1
    print("G-C10 criteria linked:", n)
    assert n["work"] >= 1 and n["decision"] >= 40 and n["artifact"] >= 1
    ids = [(t, h) for t, h in r["bodyLinks"] if t.startswith("adr-")]
    assert ids and all(h == "/#/library/decision/" + t for t, h in ids), r["bodyLinks"]
    assert all(h.startswith(("/#/", "#/node/", "/roadmap/", "http")) for _, h in r["bodyLinks"]), r["bodyLinks"]


def test_the_roadmap_page_keeps_the_apps_tab_bar_with_the_map_open(tmp_path):
    """Memo 122 (Joe's edit list): the map covered the tab bar. It now opens below the bar, and the bar lists every tab the app's own bar
    does, in the same order (the Tools menu stays in the app)."""
    app = app_for(REPO)
    index = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    nav = index.split('<nav id="nav"', 1)[1].split("</nav>", 1)[0]
    tabs = [h if h.startswith("/") else "/" + h for h in re.findall(r'<a href="([^"]+)" data-sec="(?!tools)', nav)]
    r = app_page(tmp_path, app, ["/api/state", "/api/pins", "/api/ui/index"], r"""
await sleep(300);
extra.bar = $$("#appbar nav a").map((a) => a.getAttribute("href"));
key("m"); await sleep(200);
const map = $("#map"), bar = $("#appbar");
extra.open = !map.hidden;
extra.below = map.getBoundingClientRect().top >= bar.getBoundingClientRect().bottom - 0.5;
const a = $$("#appbar nav a").pop(), b = a.getBoundingClientRect();
extra.reach = bar.contains(document.elementFromPoint(b.left + b.width / 2, b.top + b.height / 2));
""", page_path="/roadmap/", start="#/")
    assert r["fails"] == [], r["fails"]
    assert r["bar"] == tabs and "/#/agents" in tabs and "/#/harmonia" in tabs, (r["bar"], tabs)
    assert r["open"] and r["below"] and r["reach"], r


def test_the_roadmap_page_takes_the_apps_tab_keys(tmp_path):
    """Memo 122: the app's tab keys work on the roadmap page too, and g m means Harmonia there, not the map (m alone still opens the map).
    The page is left through window.FreyjaLeave when a test sets it, so the test page stays."""
    r = app_page(tmp_path, app_for(REPO), ["/api/state", "/api/pins", "/api/ui/index"], r"""
await sleep(300);
const went = []; window.FreyjaLeave = (u) => went.push(u);
key("8"); key("g"); key("m"); key("1"); key("2");
extra.went = went;
extra.map = !$("#map").hidden;
extra.titles = $$("#appbar nav a").map((a) => a.title);
key("m"); await sleep(100);
extra.mapAfterM = !$("#map").hidden;
""", page_path="/roadmap/", start="#/")
    assert r["fails"] == [], r["fails"]
    assert r["went"] == ["/#/harmonia", "/#/harmonia", "/#/home"] and not r["map"] and r["mapAfterM"], r
    assert all(re.search(r": \d or g [a-z]$", t) for t in r["titles"]), r["titles"]


def test_the_roadmap_page_follows_the_theme_chosen_in_the_app(tmp_path):
    """Memo 122: the roadmap page had only the system's theme. It now takes the one chosen with the app's button (stored as freyja.theme on the
    same origin), black included."""
    r = app_page(tmp_path, app_for(REPO), ["/api/state", "/api/pins", "/api/ui/index"], r"""
await sleep(200);
extra.theme = document.documentElement.dataset.theme || null;
extra.bg = getComputedStyle(document.body).backgroundColor;
try { localStorage.removeItem("freyja.theme"); } catch (e) {}
""", page_path="/roadmap/", start="#/", pre='try { localStorage.setItem("freyja.theme", "black"); } catch (e) {}')
    assert r["fails"] == [], r["fails"]
    assert r["theme"] == "black" and r["bg"] == "rgb(0, 0, 0)", r


def test_a_records_references_link_their_nodes_to_the_roadmap(tmp_path):
    app = app_for(REPO)
    r = app_page(tmp_path, app, ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/record/work.upper-arm-characterization"], JS + r"""
await sleep(300);
extra.nodes = $$(".sec-record a").map((a) => a.getAttribute("href")).filter((h) => h && h.startsWith("/roadmap/"));
""", start="#/thread/work.upper-arm-characterization")
    assert r["fails"] == [] and r["uncaptured"] == [], (r["fails"], r["uncaptured"])
    assert "/roadmap/#/node/rm.v1-upper-arm-char-file" in r["nodes"]


# ---- G-C11: no blank pages

def banners(tmp_path, app, targets, start, extra_js=""):
    r = app_page(tmp_path, app, targets, JS + r"""
await sleep(400);
""" + extra_js + r"""
extra.banners = $$(".banner, .gbanner").map((b) => b.textContent);
extra.main = $("#main").textContent.trim().length;
""", start=start)
    assert r["fails"] == [], r["fails"]
    return r


def test_g_c11_an_unbuilt_thread(tmp_path):
    root = make("general", tmp_path / "r")
    for p in ("thread/derived", "thread/dossiers"):
        shutil.rmtree(root / p)
    for p in ("thread/graph.json", "thread/STATUS.md"):
        (root / p).unlink()
    r = banners(tmp_path, app_for(root), ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/scene"], "#/thread")
    assert any("behind its inputs" in b for b in r["banners"]) and r["main"] > 0


def test_g_c11_a_record_that_fails_validation(tmp_path):
    root = make("general", tmp_path / "r")
    p = root / "thread" / "records" / "seg.pelvis.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace("purpose:", "porpoise:"), encoding="utf-8", newline="\n")
    r = banners(tmp_path, app_for(root), ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/record/seg.pelvis"], "#/thread/seg.pelvis")
    assert any("seg.pelvis" in b and ("error" in b.lower()) for b in r["banners"]), r["banners"]


def test_g_c11_a_missing_graph_json(tmp_path):
    root = make("general", tmp_path / "r")
    (root / "thread" / "graph.json").unlink()
    r = banners(tmp_path, app_for(root), ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/scene"], "#/thread")
    assert any("behind its inputs" in b for b in r["banners"]) and r["main"] > 0


def test_g_c11_a_non_git_root(tmp_path):
    root = tmp_path / "plain"
    root.mkdir()
    (root / "README.md").write_text("# not a repository\n", encoding="utf-8")
    assert subprocess.run(["git", "rev-parse", "--show-toplevel"], cwd=root, capture_output=True).returncode != 0 or True
    r = banners(tmp_path, app_for(root), ["/api/ui/index", "/api/ui/home", "/api/pins", "/api/ui/commits?n=10"], "#/files")
    assert any("not a git repository" in b for b in r["banners"]), r["banners"]


def test_g_c11_a_server_that_stops(tmp_path):
    root = make("general", tmp_path / "r")
    r = banners(tmp_path, app_for(root), ["/api/ui/index", "/api/thread/status", "/api/ui/home", "/api/pins"], "#/home", r"""
window.fetch = () => Promise.reject(new TypeError("Failed to fetch"));
location.hash = "#/library/decisions"; await sleep(300);
""")
    assert any("server stopped" in b for b in r["banners"]) and r["main"] > 0
