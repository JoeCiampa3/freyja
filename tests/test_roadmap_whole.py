"""
The whole-project roadmap (memo 141): the tree's root is the project's end goal, v1 is one node below it, and v1 stays the default. The
library's counts and frontier are v1's; the whole project's are beside them. The viewer's page is driven in a headless browser on a small
graph: it opens on v1 as before, `w` and the button show the whole project with v1 drawn closed, and a node's place decides the view.

Run from the repo root:
    python -m pytest tests/test_roadmap_whole.py
"""
import json

import pytest
from jsonschema import Draft202012Validator
from rmhelp import REPO, leaf, make
from test_roadmap_viewer import BROWSER, dump_dom
from test_roadmap_viewer_ui import UI_STUBS, UI_TEST, build_ui_page, read_out

import roadmap
from roadmap import cli, notify, render
from roadmap.derive import HOME

STATE_SCHEMA = json.loads((REPO / "docs" / "schemas" / "roadmap-state-4.schema.json").read_text(encoding="utf-8"))

NODES = {
    "rm.freyja": {"title": "The end goal reached", "short": "End goal"},
    "rm.freyja-v1": {"parent": "rm.freyja", "title": "Version one walks", "short": "Freyja v1"},
    "rm.v1-legs": {"parent": "rm.freyja-v1", "title": "Legs built"},
    "rm.v1-hip": leaf("rm.v1-legs", done=True, title="Hip chosen"),
    "rm.v1-knee": leaf("rm.v1-legs", title="Knee chosen"),
    "rm.v1-old": {"parent": "rm.freyja-v1", "title": "Retired idea", "superseded_by": "rm.v1-knee"},
    "rm.freyja-v2": {"parent": "rm.freyja", "title": "Version two uses its hands", "blocked_by": ["rm.freyja-v1"]},
    "rm.v2-hands": {"parent": "rm.freyja-v2", "title": "Hands hold a cup", "stub": True},
    "rm.brisingamen": {"parent": "rm.freyja", "title": "The mind holds together", "short": "Brisingamen"},
    "rm.bris-needs": leaf("rm.brisingamen", title="Needs recorded"),
    "rm.bris-core": {"parent": "rm.brisingamen", "title": "Core loop runs", "stub": True, "blocked_by": ["rm.bris-needs"]},
}


@pytest.fixture()
def root(tmp_path):
    return make(tmp_path / "r", NODES)


# ---- the library

def test_the_counts_and_frontier_are_v1s_and_the_whole_projects_are_beside_them(root):
    rm = roadmap.compute(root)
    assert rm.errors == [] and rm.home == HOME == "rm.freyja-v1"
    assert rm.node_count == 4 and rm.superseded_count == 1 and rm.frontier == ["rm.v1-knee"]
    assert rm.counts == {"done": 1, "ready": 1, "in_progress": 2}
    assert rm.whole.node_count == 10 and rm.whole.superseded_count == 1
    assert rm.whole.frontier == ["rm.bris-needs", "rm.v1-knee"]
    assert sum(rm.whole.counts.values()) == 10
    assert rm.summary_line() == "roadmap: 4 nodes | frontier 1 | errors 0"


def test_a_graph_without_the_home_node_is_counted_whole(tmp_path):
    rm = roadmap.compute(make(tmp_path / "r", {"rm.root": {"title": "T"}, "rm.a": leaf("rm.root")}))
    assert rm.home is None and rm.node_count == rm.whole.node_count == 2 and rm.frontier == rm.whole.frontier == ["rm.a"]


def test_the_state_carries_home_and_the_whole_and_fits_its_schema(root):
    render.build(root)
    st = json.loads((root / "roadmap" / "state.json").read_text(encoding="utf-8"))
    assert list(Draft202012Validator(STATE_SCHEMA).iter_errors(st)) == []
    assert st["schema"] == "roadmap-state/4" and st["home"] == "rm.freyja-v1" and st["node_count"] == 4
    assert st["whole"]["node_count"] == 10 and st["whole"]["frontier"] == ["rm.bris-needs", "rm.v1-knee"]


def test_status_md_reads_as_v1s_with_the_rest_of_the_project_in_its_own_section(root):
    render.build(root)
    text = (root / "roadmap" / "STATUS.md").read_text(encoding="utf-8")
    v1, rest = text.split("\n## Rest of the project\n")
    assert "- nodes: 4\n" in v1 and "`rm.v1-knee`" in v1 and "bris" not in v1
    assert "- `rm.bris-needs` Needs recorded" in rest and "rm.v1-knee" not in rest
    for id in ("rm.freyja-v1", "rm.freyja-v2", "rm.brisingamen"):
        assert f"`{id}`" in rest  # one line for each part of the project


def test_the_frontier_command_lists_v1_and_all_adds_the_rest(root):
    out = []
    assert cli.main(["frontier", "--json", "--root", str(root)], say=out.append) == 0
    assert [r["id"] for r in json.loads(out[0])] == ["rm.v1-knee"]
    out.clear()
    assert cli.main(["frontier", "--all", "--json", "--root", str(root)], say=out.append) == 0
    assert [r["id"] for r in json.loads(out[0])] == ["rm.bris-needs", "rm.v1-knee"]


def test_work_that_opens_outside_v1_still_gets_its_issue(root):
    before = render.state_dict(roadmap.compute(root))
    make(root, {"rm.bris-needs": {**NODES["rm.bris-needs"], "signed_off": True}})
    after = render.state_dict(roadmap.compute(root))
    assert before["frontier"] == after["frontier"]
    assert [g.id for g in notify.plan(before, after, [], "link")] == ["rm.bris-core"]


# ---- the real roadmap

def test_the_real_roadmap_has_the_agreed_shape():
    """The versions chain, v1 waits on nothing outside itself, and the mind can be worked on beside v1."""
    rm = roadmap.compute(REPO)
    assert rm.errors == [] and rm.home == "rm.freyja-v1"
    assert [i for i, n in rm.nodes.items() if n.parent is None] == ["rm.freyja"]
    inside = {"rm.freyja-v1", *rm.graph.descendants("rm.freyja-v1")}
    assert all(set(rm.effective_blockers(i)) <= inside for i in inside)
    for later, earlier in (("rm.freyja-v2", "rm.freyja-v1"), ("rm.freyja-v3", "rm.freyja-v2"), ("rm.freyja-v4", "rm.freyja-v3")):
        assert earlier in rm.effective_blockers(later)
    assert rm.uncleared("rm.brisingamen") == []
    outside = [i for i in rm.whole.frontier if i not in inside]
    assert outside == [] or all("rm.brisingamen" in rm.graph.ancestors(i) for i in outside) or rm.status("rm.freyja-v1") == "done"


# ---- the page

PAGE_TEST = r"""
<script>
(async () => {
  const D = window.DATA, N = D.state.nodes, fails = []; let checks = 0;
  const check = (name, ok, detail) => { checks++; if (!ok) fails.push(name + (detail === undefined ? "" : ": " + JSON.stringify(detail))); };
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  const key = (k) => document.body.dispatchEvent(new KeyboardEvent("keydown", { key: k, bubbles: true, cancelable: true }));
  const cur = () => ($("#crumbs .cur") || { getAttribute: () => undefined }).getAttribute("title");
  const hash = () => decodeURIComponent(location.hash);
  const rows = () => $$(".orow").map((r) => r.dataset.id);
  const cards = () => $$("#view .card[data-id]").map((r) => r.dataset.id).sort();
  const marks = () => $$("#mapsvg g.mk").map((g) => g.dataset.id).sort();
  const wait = () => sleep(100);
  const V1 = ["rm.freyja-v1", "rm.v1-hip", "rm.v1-knee", "rm.v1-legs"], WHOLE = ["rm.bris-core", "rm.bris-needs", "rm.brisingamen", "rm.freyja", "rm.freyja-v1", "rm.freyja-v2", "rm.v2-hands"];
  const same = (a, b) => JSON.stringify(a) === JSON.stringify(b);
  try {
    await sleep(300);
    // the default view is v1, as it was
    check("no script errors at boot", window.errors.length === 0, window.errors);
    check("opens on v1", cur() === N["rm.freyja-v1"].title, cur());
    check("the breadcrumb starts at v1", $$("#crumbs button[title]").every((b) => b.getAttribute("title") !== N["rm.freyja"].title));
    check("the outline holds v1 only", rows()[0] === "rm.freyja-v1" && rows().every((i) => V1.includes(i)), rows());
    check("the status bar counts v1", $("#statusbar").textContent.includes("4 nodes"), $("#statusbar").textContent);
    check("v1's panel does not list what waits outside v1", !$("#drawer").textContent.includes("rm.freyja-v2") && !$("#drawer").textContent.includes("rm.v2-hands"));
    key("ArrowUp"); await wait();
    check("Up at v1 stays on v1", $("#drawer h3").textContent === N["rm.freyja-v1"].title);
    key("m"); await wait();
    check("the map holds v1 only", same(marks(), V1), marks());
    // with the map open, w swaps the map and keeps it open
    key("w"); await wait();
    check("w keeps the map open", !$("#map").hidden && hash() === "#/node/rm.freyja?map=1", hash());
    check("the whole map draws v1 as one closed marker", same(marks(), WHOLE), marks());
    const v1mk = $("#mapsvg g.mk[data-id='rm.freyja-v1']");
    check("the closed marker is a ring with v1's own progress", v1mk.dataset.kind === "interior" && Number(v1mk.querySelector(".ring").dataset.frac) === 0.5, v1mk.outerHTML);
    check("the map's button says which view is on", $("#map-whole").getAttribute("aria-pressed") === "true");
    key("w"); await wait();
    check("w returns to v1 with the map still open", !$("#map").hidden && same(marks(), V1) && hash() === "#/node/rm.freyja-v1?map=1", [hash(), marks()]);
    key("Escape"); await wait();
    // the button, the cards and the counts
    location.hash = "#/node/rm.v1-legs"; await wait();
    $("#wholebtn").click(); await wait();
    check("the button opens the whole project on its goal", cur() === N["rm.freyja"].title && $("#wholebtn").getAttribute("aria-pressed") === "true", cur());
    check("the cards stop at v1", same(cards(), WHOLE), cards());
    check("v1's card carries its progress", $("#view .card[data-id='rm.freyja-v1'] .bar") !== null && $("#view .card[data-id='rm.freyja-v1'] .cm").textContent.includes("1/2 done"));
    const v1card = $("#view .card[data-id='rm.freyja-v1']"), one = window.RoadmapLogic.LAYOUT;
    check("v1's closed card has an interior card's height", parseFloat(v1card.style.height) === one.cardH, v1card.style.height);
    const parts = ["rm.brisingamen", "rm.freyja-v1", "rm.freyja-v2"].map((i) => parseFloat($("#view .card[data-id='" + i + "']").style.left));
    check("the parts of the project stand in id order", parts[0] < parts[1] && parts[1] < parts[2], parts);
    check("the outline holds the whole project without v1's inside", rows().includes("rm.brisingamen") && !rows().includes("rm.v1-legs"), rows());
    check("the status bar counts the whole project", $("#statusbar").textContent.includes("10 nodes"), $("#statusbar").textContent);
    $("#tab-frontier").click(); await wait();
    check("the frontier lists what is outside v1 and counts v1's", $("#side-body").textContent.includes("rm.bris-needs") && !$("#side-body").textContent.includes("rm.v1-knee") && $("#side-body").textContent.includes("1 more in Freyja v1"), $("#side-body").textContent);
    $("#wholebtn").click(); await wait();
    check("the button goes back to where v1 was left", cur() === N["rm.v1-legs"].title, cur());
    check("and the frontier is v1's again", $("#side-body").textContent.includes("rm.v1-knee") && !$("#side-body").textContent.includes("rm.bris-needs"));
    $("#tab-outline").click();
    // a node's place decides the view
    location.hash = "#/node/rm.bris-needs"; await wait();
    check("a link outside v1 opens in the whole project", cur() === N["rm.bris-needs"].title && $("#wholebtn").getAttribute("aria-pressed") === "true");
    history.back(); await sleep(200);
    check("back returns to v1", cur() === N["rm.v1-legs"].title && $("#wholebtn").getAttribute("aria-pressed") === "false", cur());
    key("w"); await wait();
    check("w returns to where the whole project was left", cur() === N["rm.bris-needs"].title, cur());
    location.hash = "#/node/rm.freyja"; await wait();
    $("#view .card[data-id='rm.freyja-v1']").dispatchEvent(new MouseEvent("dblclick", { bubbles: true })); await wait();
    check("opening v1's card goes into v1", cur() === N["rm.freyja-v1"].title && rows().includes("rm.v1-legs"), [cur(), rows()]);
    // search stays in the view
    const q = $("#search"), type = (t) => { q.value = t; q.dispatchEvent(new Event("input", { bubbles: true })); };
    type("needs"); check("search in v1 does not offer the rest", !$("#cands").textContent.includes("rm.bris-needs"), $("#cands").textContent);
    type(""); key("w"); await wait();
    type("needs"); check("search in the whole project does", $("#cands").textContent.includes("rm.bris-needs"));
    type("knee"); check("and reaches into v1", $("#cands").textContent.includes("rm.v1-knee"));
    type("");
    // typing w in the search box is a letter
    const was = hash(); q.focus(); q.dispatchEvent(new KeyboardEvent("keydown", { key: "w", bubbles: true })); await wait();
    check("w in the search box does nothing", hash() === was);
    q.blur();
    // live updates keep the view; an unknown id falls back to v1
    window.es.listeners.changed(); await sleep(300);
    check("a live update keeps the whole project open", $("#wholebtn").getAttribute("aria-pressed") === "true");
    location.hash = "#/node/rm.nope"; await wait();
    check("an unknown id falls back to v1", cur() === N["rm.freyja-v1"].title, cur());
    const lay = window.RoadmapLogic.mapLayout(window.RoadmapLogic.buildIndex(D.state, false, true), "top");
    check("the top-down map leaves room below its lowest row for the titles", lay.bounds.y1 >= Math.max(...lay.nodes.map((n) => n.y)) + 40, lay.bounds);
    check("no script errors at the end", window.errors.length === 0, window.errors);
  } catch (e) { fails.push("exception: " + e + " " + (e.stack || "")); }
  document.getElementById("out").textContent = JSON.stringify({ fails, checks });
})();
</script>
<pre id="out">pending</pre>
"""


def test_the_page_opens_on_v1_and_toggles_the_whole_project(root, tmp_path):
    if BROWSER is None:
        pytest.skip("no Chromium-family browser found")
    state = render.state_dict(roadmap.compute(root))
    page = build_ui_page({"state": state}, tmp_path)
    html = page.read_text(encoding="utf-8")
    assert UI_TEST in html and "<script>" in UI_STUBS
    page.write_text(html.replace(UI_TEST, PAGE_TEST), encoding="utf-8")
    got = read_out(dump_dom(page.resolve().as_uri(), tmp_path))
    assert got["fails"] == [], got["fails"][:12]
    assert got["checks"] == PAGE_TEST.count('check("')  # so a script that stops early cannot pass
