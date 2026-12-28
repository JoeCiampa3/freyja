"""
Body plans brief 1 (Joe's addition at dispatch): the app's Harmonia tab, tools/ui/harmoniaview.py at /api/ui/harmonia, and its script.

The route serves the committed bodyplan/derived/level0.json and says whether it is stale; it builds nothing. Fixture roots come from
tests/bodyplan_fixture.py; the real-repo test reads the committed board.

Run from the repo root:
    python -m pytest tests/test_ui_harmonia.py
"""
import copy
import json
import re
import sys
from pathlib import Path

import pytest
from rmhelp import REPO
from test_ui_harness import BROWSER, app_page
from test_ui_repo import HOST, app_for

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0  # noqa: E402
from ui import harmoniaview  # noqa: E402


def test_an_unbuilt_board_says_how_to_build_it(tmp_path):
    root = fx.make(tmp_path)
    st, d = harmoniaview.board_doc(root)
    assert st == 200 and d["built"] is False and d["hint"] == "python tools/fy bodyplan build"


def test_a_built_board_is_served_and_fresh_then_stale_after_an_edit(tmp_path):
    root = fx.make(tmp_path)
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    st, d = harmoniaview.board_doc(root)
    assert st == 200 and d["built"] and d["stale"] is False
    assert d["level0"]["counts"]["plans"] == 3 and d["board"] == "bodyplan/STATUS.md"
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["summary"] = "Beta A, reworded."
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    assert harmoniaview.board_doc(root)[1]["stale"] is True
    assert not (root / "bodyplan" / "derived" / "level0.json").read_text(encoding="utf-8").count("Beta A, reworded.")  # nothing rebuilt


def test_each_segments_distinct_contents_are_served_with_every_plans_pick(tmp_path):
    """Memo 122: the front page lists a segment's distinct contents (its configurations) and filters the plans by one, so the route serves
    level0.json's local[seg] entries as configs[seg] (fit-out, the splits that involve the segment, its level 0 numbers, how many plans use it)
    and each plan's index into them as pick[seg]. Nothing here computes a fill: every number is the stored entry's."""
    root = fx.add_limbs(fx.make(tmp_path))
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    stored = json.loads((root / "bodyplan" / "derived" / "level0.json").read_text(encoding="utf-8"))
    st, d = harmoniaview.board_doc(root)
    doc = d["level0"]
    assert st == 200 and doc["counts"]["plans"] == 6
    assert set(doc["configs"]) == set(doc["scope"])
    for seg in doc["scope"]:
        cfgs = doc["configs"][seg]
        assert len(cfgs) == len(stored["local"][seg])
        assert sum(c["plans"] for c in cfgs) == 6
        for c, e in zip(cfgs, stored["local"][seg]):
            assert (c["fitout"], c["splits"], c["fill_pct"], c["band"]) == (e["fitout"], e["splits"], e["fill_pct"], e["band"])
            assert "tenants" not in c   # the plan page has the rows; the list needs only the numbers
    for p, row in zip(doc["plans"], stored["plans"]):
        assert p["pick"] == dict(zip(doc["scope"], row["pick"]))
        for seg, i in p["pick"].items():
            assert doc["configs"][seg][i]["fill_pct"] == p["segments"][seg]["fill_pct"]
    assert len(doc["configs"]["seg.delta"]) == 2 and len(doc["configs"]["seg.beta"]) == 2   # the pin's motor and the box move between them


needs_browser = pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser (msedge, chrome, chromium) found; the page tests need one")
CLEAR_PREFS = 'for (const k of Object.keys(localStorage)) if (k.startsWith("freyja.harmonia.")) localStorage.removeItem(k);'


@needs_browser
def test_the_front_page_is_a_compact_graded_table_ranked_by_a_chosen_segment(tmp_path):
    """Memo 122 (Joe, 2026-12-14): the front page is a table that fits the screen. Each fill is a percentage inside a cell shaded within its
    band (lighter is roomier), with the clear/tight/full lines kept as a small bar; 10 rows at first, 5 to all on - and +; a segment chosen on
    the body (here the fixture's segments, which have no shape, are buttons) ranks the plans by it, best or worst first (w), and lists its
    distinct contents, any of which filters the table; what decides the ranking and the fit-outs sit side by side; p opens the chosen plan
    full width, with a line per segment, and p, b or Esc come back."""
    root = fx.add_limbs(fx.make(tmp_path / "fx"))
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    doc = harmoniaview.board_doc(root)[1]["level0"]
    ids = {p["rank"]: p["id"] for p in doc["plans"]}
    script = r"""
    await go("#/home"); """ + CLEAR_PREFS + r""" await go("#/harmonia");
    const ranks = () => $$(".sec-harmonia table.hgrid tbody tr").map((r) => +r.querySelector("td.rk").textContent);
    const cell = (rank, seg) => $(".sec-harmonia table.hgrid tbody tr[data-plan='" + D.ids[rank] + "'] td.fc[data-seg='" + seg + "']");
    const lum = (el) => { const m = getComputedStyle(el).backgroundColor.match(/\d+/g).map(Number); return 0.2126 * m[0] + 0.7152 * m[1] + 0.0722 * m[2]; };
    check("the tab is current", $("#nav a[aria-current=page]") && $("#nav a[aria-current=page]").dataset.sec === "harmonia");
    check("every plan, in level 0 order (fewer than 10)", ranks().join() === "1,2,3,4,5,6", ranks());
    const c1 = cell(1, "seg.alpha"), c5 = cell(5, "seg.alpha");
    check("the percentage is inside the cell", c1 && /^22\.0\s*%/.test(c1.textContent.trim()) && /^62\.0\s*%/.test(c5.textContent.trim()), [c1 && c1.textContent, c5 && c5.textContent]);
    check("both clear, shaded apart: the roomier one is lighter", lum(c1) > lum(c5) + 20, [lum(c1), lum(c5)]);
    const g = getComputedStyle(c5).backgroundColor.match(/\d+/g).map(Number);
    check("and still green", g[1] > g[0] && g[1] > g[2], g);
    check("the clear and tight lines are dotted ticks and the full line solid", c1.querySelectorAll(".mini .tk").length === 3 && c1.querySelectorAll(".mini .tk.full").length === 1);
    check("a legend explains the shades", $(".sec-harmonia .hlegend") && /lighter/i.test($(".sec-harmonia .hside").textContent));
    key("-");
    check("- shows 5", ranks().length === 5 && $(".sec-harmonia .hcontrols select").value === "5", ranks());
    key("+");
    check("+ shows 10 again (all 6)", ranks().length === 6 && $(".sec-harmonia .hcontrols select").value === "10");
    click($(".sec-harmonia .hsegchip[data-seg='seg.alpha']"));
    check("choosing alpha ranks by it, roomiest first, ties by rank", ranks().join() === "1,3,2,4,5,6", ranks());
    check("its header is marked", $(".sec-harmonia th.segh.on[data-seg='seg.alpha']"));
    const cfg = $$(".sec-harmonia .hsegpanel[data-seg='seg.alpha'] table.hcfg tr[data-config]");
    check("alpha's three distinct contents are listed", cfg.length === 3, cfg.length);
    key("w");
    check("w puts the fullest first", ranks().slice(0, 2).join() === "5,6", ranks());
    check("and lists the fullest contents first", /^62\.0/.test($(".sec-harmonia .hsegpanel table.hcfg tr[data-config] td.fc").textContent.trim()));
    click($(".sec-harmonia .hsegpanel table.hcfg tr[data-config] button"));
    check("a content's 'show these' keeps only its plans", ranks().join() === "5,6" && $(".sec-harmonia .hfilter"), ranks());
    click($(".sec-harmonia .hfilter button"));
    key("Escape");
    check("Esc goes back to the level 0 rank", ranks().join() === "1,2,3,4,5,6" && !$(".sec-harmonia th.segh.on"), ranks());
    const panels = $$(".sec-harmonia .hpanels > section.hpanel").map((s) => s.getBoundingClientRect());
    check("what decides the ranking and the fit-outs sit side by side", panels.length === 2 && Math.abs(panels[0].top - panels[1].top) < 2 && panels[1].left > panels[0].right, panels.map((b) => [b.left, b.top]));
    click($(".sec-harmonia table.hgrid tbody tr[data-plan='" + D.ids[3] + "'] td.ch, .sec-harmonia table.hgrid tbody tr[data-plan='" + D.ids[3] + "'] td.fc"));
    check("a row click draws that plan", $(".sec-harmonia table.hgrid tbody tr.sel") && $(".sec-harmonia table.hgrid tbody tr.sel").dataset.plan === D.ids[3] && $(".sec-harmonia .hfigcap").textContent.includes("#3"));
    key("p"); await sleep(250);
    check("p opens it in full", location.hash === "#/harmonia/" + D.ids[3] && $(".sec-harmonia h1").textContent.startsWith("Body plan #3"), location.hash);
    check("one card per segment and one summary line per segment", $$(".sec-harmonia .hsegs section.hseg").length === 4 && $$(".sec-harmonia table.hsummary tbody tr").length === 4);
    key("b"); await sleep(250);
    check("b goes back to the board, the plan still drawn", location.hash === "#/harmonia" && $(".sec-harmonia table.hgrid tbody tr.sel") && $(".sec-harmonia table.hgrid tbody tr.sel").dataset.plan === D.ids[3]);
    await go("#/harmonia/fo.alpha.a");
    check("a fit-out page lays its tenants and its plans side by side", $$(".sec-harmonia .hcols > section").length === 2);
    """
    out = app_page(tmp_path, app_for(root), ["/api/ui/index", "/api/ui/harmonia"], script, data={"ids": ids}, size=(2560, 1440))
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 23


@needs_browser
def test_the_body_figure_ranks_the_real_board_by_a_segment(tmp_path):
    """Memo 122: on the committed board every segment in scope is a shape on the front-view figure; choosing the thorax ranks the shown plans by
    it, roomiest first, and lists every distinct content of the thorax."""
    doc = harmoniaview.board_doc(REPO)[1]["level0"]
    data = {"n": len(doc["configs"]["seg.thorax"]), "scope": doc["scope"]}
    script = r"""
    await go("#/home"); """ + CLEAR_PREFS + r""" await go("#/harmonia");
    const shapes = $$(".sec-harmonia svg.hfig g.hsegshape").map((g) => g.dataset.seg).sort();
    check("every segment is a shape, none a button", shapes.join() === D.scope.slice().sort().join() && !$(".sec-harmonia .hsegchip"), shapes);
    check("10 rows at first", $$(".sec-harmonia table.hgrid tbody tr").length === 10);
    click($(".sec-harmonia svg.hfig g.hsegshape[data-seg='seg.thorax']"));
    const v = $$(".sec-harmonia table.hgrid tbody td.fc[data-seg='seg.thorax']").map((c) => parseFloat(c.textContent));
    check("the thorax ranks them, roomiest first", v.length === 10 && v.every((x, i) => !i || x >= v[i - 1]), v);
    check("the shape is marked chosen", $(".sec-harmonia svg.hfig g.hsegshape.on[data-seg='seg.thorax']"));
    check("every distinct content of the thorax is listed", $$(".sec-harmonia .hsegpanel[data-seg='seg.thorax'] table.hcfg tr[data-config]").length === D.n);
    """
    out = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/ui/harmonia"], script, data=data, size=(2560, 1440))
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 6


def test_the_route_serves_the_picks_as_they_stand_and_the_slot_map():
    """Memo 158: the picks are read from their file, not from the build, so undoing one needs no rebuild to show."""
    d = harmoniaview.board_doc(REPO)[1]
    pk = d["picks"]
    assert pk["on"] == 4 and pk["problems"] == [] and [p["plans"] for p in pk["picks"]] == [384, 576, 576, 576] and len(pk["match"]) == 48 and pk["total"] == 1152
    assert set(pk["match"]) == set.intersection(*(set(p["ids"]) for p in pk["picks"]))
    assert [a["id"] for a in pk["assumptions"]] == ["assume.bow-1p5-s"]
    seg = d["slots"]["segments"]["seg.pelvis"]
    assert {r["motor"] for r in seg} == set(d["slots"]["motors"]) and all(set(r["ways"]) <= set(d["slots"]["directions"]) for r in seg)


@needs_browser
def test_the_board_shows_only_the_plans_with_the_picks_and_a_segments_motors(tmp_path):
    d = harmoniaview.board_doc(REPO)[1]
    data = {"ids": {p["id"]: p["ids"] for p in d["picks"]["picks"]}, "match": d["picks"]["match"], "rows": len(d["slots"]["segments"]["seg.pelvis"])}
    script = r"""
    await go("#/home"); """ + CLEAR_PREFS + r""" await go("#/harmonia");
    const [A, B, C, E] = ["pick.side-bend-out-of-pelvis", "pick.leg-turn-in-the-thigh-bone", "pick.flat-brake-resistor", "pick.small-converter-board"];
    const box = (id) => $(".sec-harmonia .hpickw input[data-switch='" + id + "']");
    const shown = () => $$(".sec-harmonia table.hgrid tbody tr").map((r) => r.dataset.plan);
    const says = (t) => $(".sec-harmonia .hcontrols").textContent.includes(t);
    check("the picks are off at first", box(A) && box(B) && !box(A).checked && !box(B).checked && says("of 1152"));
    check("the fold lists the pick and what reopens it", $(".sec-harmonia .hpicks li[data-pick='pick.side-bend-out-of-pelvis']") && /reopen/.test($(".sec-harmonia .hpicks").textContent));
    check("and the slower bow apart from it", /1\.5 s, not 1 s/.test(($(".sec-harmonia .hpicks li[data-assume='assume.bow-1p5-s']") || {}).textContent));
    click(box(B));
    check("one alone", box(B).checked && !box(A).checked && shown().length === 10 && shown().every((p) => D.ids[B].includes(p)) && says("of 576 (of 1152)"), shown());
    click(box(A));
    check("both: only the plans that carry both", box(A).checked && box(B).checked && shown().length === 10 && shown().every((p) => D.ids[A].includes(p) && D.ids[B].includes(p)) && says("of 192 (of 1152)"), shown());
    click(box(C));
    click(box(E));
    check("all four: only the plans that carry them all", shown().length === 10 && shown().every((p) => D.match.includes(p)) && says("of 48 (of 1152)"), shown());
    click(box(E));
    click(box(C));
    click(box(B));
    check("the other alone", box(A).checked && !box(B).checked && shown().every((p) => D.ids[A].includes(p)) && says("of 384 (of 1152)"), shown());
    click(box(A));
    check("and every plan comes back", says("of 1152 body plans"));
    click($(".sec-harmonia svg.hfig g.hsegshape[data-seg='seg.pelvis']"));
    check("the pelvis lists its motors", $$(".sec-harmonia .hslots tr[data-motor]").length === D.rows, $$(".sec-harmonia .hslots tr").length);
    """
    out = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/ui/harmonia"], script, data=data, size=(2560, 1440))
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 10


def test_a_board_that_does_not_parse_is_a_500(tmp_path):
    root = fx.make(tmp_path)
    (root / "bodyplan" / "derived").mkdir(parents=True)
    (root / "bodyplan" / "derived" / "level0.json").write_text("{", encoding="utf-8")
    st, d = harmoniaview.board_doc(root)
    assert st == 500 and "does not parse" in d["error"]


def test_the_route_on_the_real_repo_serves_the_committed_board_fresh():
    r = app_for(REPO).handle("GET", "/api/ui/harmonia", HOST)
    assert r.status == 200
    d = json.loads(r.body)
    assert d["built"] and d["stale"] is False, "bodyplan/derived/level0.json is stale: run python tools/fy bodyplan build"
    assert d["level0"]["counts"]["plans"] == 1152


def test_the_harmonia_view_imports_neither_mujoco_nor_adsk():
    for name in ("harmoniaview.py", "server.py"):
        text = (REPO / "tools" / "ui" / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(mujoco|adsk)\b", text, re.M), name


def test_the_nav_has_the_harmonia_tab_and_its_script_is_served():
    index = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    assert '<a href="#/harmonia" data-sec="harmonia">Harmonia</a>' in index
    assert '<script src="/static/harmonia.js"></script>' in index
    r = app_for(REPO).handle("GET", "/static/harmonia.js", HOST)
    assert r.status == 200 and b"FreyjaHarmonia" in r.body


def test_the_routes_are_parsed_and_formatted():
    logic = (REPO / "tools" / "ui" / "static" / "logic.js").read_text(encoding="utf-8")
    assert 'case "harmonia": return "#/harmonia" + (r.item ? "/" + enc(r.item) : "");' in logic
    assert re.search(r'harmonia: "harmonia"', logic)


def test_the_tab_draws_a_segments_zones_from_the_build():
    """Body plans brief 1b: the zones come from level0.json as built (the script computes no fill), drawn only for a segment that has them."""
    js = (REPO / "tools" / "ui" / "static" / "harmonia.js").read_text(encoding="utf-8")
    assert "function zoneBlock(" in js and "if (!s.zones) return null;" in js
    for key in ("fill_if_unzoned_pct", "unzoned_l", "d.zones", "zd.walls"):
        assert key in js, key
    status, body = harmoniaview.board_doc(REPO)
    assert status == 200 and "inside-cage" in body["level0"]["zones"]["seg.thorax"]["zones"]
