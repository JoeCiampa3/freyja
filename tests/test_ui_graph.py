"""
Thread viewer brief 1, T9a as Amendment 2 rewrote it: the graph page's two views laid out from the records, the health rule ("light"), the
station table, interaction and the keyboard list (#/thread in tools/ui/static/app.js; the logic in logic.js; /api/thread/scene in
tools/ui/threadview.py). The look (graph-render.js) is T9b's, tested in tests/test_ui_render.py.

Gates:
- G-B1 (the page holds exactly the records; its relations are thread/graph.json's edges, authored by default and all with the toggle, on the
  real store and the general, reallocation and sources fixtures);
- G-B2 (every relation type's panel shows its doc from thread/graph.json; no doc text is copied into tools/ui/static/);
- G-B3 (both layouts are pure: the same graph in any order gives the same positions; in the orrery no two discs come closer than their
  radii plus 4 px at fit in a 1400 x 900 window, on the real store, the general fixture and a 300-record fixture; each arm follows the body
  tree as Python reads it from sim/models/freyja.xml; in the thread view every record has the station the table gives, as Python computes it);
- G-B10 (a table of cases gives the specified light, station and stretch; on the real store and the fixtures every record's light equals
  Python's computation of the rule);
- G-B14 (the list holds every record; keyboard movement through it moves the canvas focus and the reverse; v, Esc and f work in both views).

Run from the repo root:
    python -m pytest tests/test_ui_graph.py
"""
import atexit
import json
import re
import shutil
import tempfile
from collections import Counter, defaultdict
from urllib.parse import quote
from pathlib import Path

import pytest
from rmhelp import REPO
from test_ui_harness import app_page as _app_page, run_page
from thread_help import restamped

from thread import addr, build
from thread import fixture as tfixture
from ui import server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}
BIG = 300  # records in the scale fixture (the brief)
WINDOW = (1400, 900)  # G-B3's window
THREAD = ["/api/ui/index", "/api/thread/graph", "/api/thread/status", "/api/thread/scene"]
JS = "const L = window.FreyjaLogic, eq = (a, b) => JSON.stringify(a) === JSON.stringify(b);\n"  # app_page's script has check, $, key; not these
STATIONS = ["sheet", "snapshot", "model", "envelope", "load cases", "characterization", "requirements", "CAD", "validation"]


# ---- fixtures

def big_fixture(root, n=BIG) -> Path:
    """The general fixture grown to n records: parts, interfaces, load cases and work items spread over the segments, the hand's parts heavy
    enough to put its mass budget OVER. Built and written, as `fy thread build` leaves it."""
    tfixture.generate(root, 0)
    rec = root / "thread" / "records"
    segs = sorted(p.stem for p in rec.glob("seg.*.yaml"))
    have = len(list(rec.glob("*.yaml")))
    extra = n - have
    parts_n, ifaces_n, cases_n = extra * 47 // 100, extra * 24 // 100, extra * 16 // 100
    work_n = extra - parts_n - ifaces_n - cases_n
    state = lambda i: {"status": ("open", "defined")[i % 2], "notes": ""}
    recs = []
    bilateral = {s for s in segs if build.is_bilateral_segment(s)}
    for i in range(parts_n):
        s = segs[i % len(segs)]
        sides = {"sides": ["left", "right"]} if s in bilateral else {}
        recs.append(tfixture._part(f"part.fx.p{i:03d}", f"Fixture part {i}.", s, 1.0 if s == "seg.hand" else 0.01, status=("proposed", "active")[i % 2], **sides))
    for i in range(ifaces_n):
        p = recs[i % parts_n]
        recs.append(tfixture._record("interface", f"if.fx-i{i:03d}", f"Fixture interface {i}.", between=[p["id"], p["housed_in"]],
                                     mechanical=state(i), electrical=state(i + 1), thermal=state(i)))
    for i in range(cases_n):
        recs.append(tfixture._record("load_case", f"lc.fx-c{i:03d}", f"Fixture fall case {i}.", zone_in=segs[i % len(segs)], independent_source_required=True,
                                     source={"zone": "fixture", "direction": "lateral", "energy_j": 100 + i, "energy_basis": "E_max"}))
    for i in range(work_n):
        p = recs[(i * 7) % parts_n]
        recs.append(tfixture._record("work_item", f"work.fx-w{i:03d}", f"Fixture work {i}.", of=p["id"], mode="assisted", consumes=[f"{p['id']}#/mass", f"thread/derived/{p['housed_in']}.json#/houses"]))
    for r in recs:
        tfixture._yaml(rec / f"{r['id']}.yaml", r)
    b = build.build_root(root)
    assert not b.errors, [i.to_dict() for i in b.errors[:3]]
    assert len(b.recs) == n
    build.write_outputs(root, b)
    return root


def make(kind, root):
    {"general": lambda: tfixture.generate(root, 0), "reallocation": lambda: tfixture.reallocation(root), "sources": lambda: tfixture.sources(root)}[kind]()
    b = build.build_root(root)
    assert not b.errors
    build.write_outputs(root, b)
    return root


REDUCED = (r"const __mm = window.matchMedia.bind(window); window.matchMedia = (q) => /prefers-reduced-motion:\s*reduce/.test(q) "
           "? { matches: true, media: q, addEventListener() {}, removeEventListener() {}, addListener() {}, removeListener() {} } : __mm(q);")


def app_page(*args, pre="", **kw):
    """This file's pages ask for reduced motion: they test layout, light and interaction, and a page that draws only when something changes
    keeps the suite's browsers free. The animation is tests/test_ui_render.py's."""
    return _app_page(*args, pre=REDUCED + pre, **kw)


_ROOTS, _BUILDS = {}, {}


def store_root(name) -> Path:
    """A store by name, built on first use and kept for the process (this file's and tests/test_ui_render.py's tests share it), so a
    pytest-xdist worker builds only the stores its own tests need."""
    if name not in _ROOTS:
        if name == "real":
            _ROOTS[name] = REPO
        else:
            d = Path(tempfile.mkdtemp(prefix="fy-ui-store-"))
            atexit.register(shutil.rmtree, d, True)
            _ROOTS[name] = big_fixture(d / "r") if name == "big" else make(name, d / "r")
    return _ROOTS[name]


def store_build(name):
    if name not in _BUILDS:
        _BUILDS[name] = build.build_root(store_root(name))
    return _BUILDS[name]


def app_for(root):
    return server.App(root, port=PORT, token="t", opener=lambda p: None)


def docs(root):
    app = app_for(root)
    out = {}
    for u in ("/api/thread/graph", "/api/thread/status", "/api/thread/scene"):
        r = app.handle("GET", u, HOST)
        assert r.status == 200, (u, r.status)
        out[u.rsplit("/", 1)[1]] = json.loads(r.body)
    return out


# ---- Python's own reading of the brief's rules, to compare the page's with

def py_station_of_source(s):
    """Amendment 2's table, address-source column, read independently of logic.js."""
    if s == "snapshot" or s.startswith("params/"):
        return 1
    if s.startswith("sim/models/") or s == "checks/joint_polarity.yaml" or re.fullmatch(r"(seg|jnt)\.[^/]+", s) or re.fullmatch(r"thread/derived/(seg|jnt)\.[^/]+\.json", s):
        return 2
    if s.startswith(("data/envelope/", "data/shoulder/", "data/makehuman/", "data/ansur2/")):
        return 3
    if re.fullmatch(r"lc\.[^/]+", s) or re.fullmatch(r"thread/derived/lc\.[^/]+\.json", s) or s.startswith(("data/falls/", "sim/runs/", "sim/gait/", "sim/benchmarks/")):
        return 4
    if s.startswith("data/characterization/"):
        return 5
    if s.startswith("requirements/"):
        return 6
    if s.startswith("cad/") or re.fullmatch(r"(part|if|hn)\.[^/]+", s):
        return 7
    if s.startswith(("fea/", "bench/")):
        return 8
    return None


def py_station_of_record(b, id, seen=None):
    """The record column, by kind (logic.js reads the id's prefix)."""
    kind = b.recs[id]["kind"]
    if kind in ("segment", "joint"):
        return 2
    if kind == "load_case":
        return 4
    if kind in ("part", "interface", "harness_run"):
        return 7
    if kind == "work_item":
        out = b.docs[id].get("output")
        if out:
            return 5 if out.startswith("data/characterization/") else 7 if out.startswith("cad/") else 8 if out.startswith(("fea/", "bench/")) else None
        seen = seen or {id}
        of = b.docs[id].get("of")
        if of is None or of in seen or of not in b.recs:
            return None
        return py_station_of_record(b, of, seen | {of})
    return None


RANK = {"red": 4, "amber": 3, "violet": 2, "blue": 1, None: 0}
WORK_LIGHT = {"current": "blue", "reverified": "blue", "stale": "amber", "drifted": "amber", "unknown": "red", "unstamped": "violet"}


def py_lights(b):
    """The health rule from the build: work items by status; any other record the worst light of the work of it, of a part housed in it, or
    consuming an address in it (read from the addresses, where the page reads graph.json's `consumes` edges); red for an unsourced load case
    that is consumed, an OVER segment or a validation error; violet for a proposed record not red or amber; none otherwise."""
    work = {i: w["status"] for i, w in b.work.items()}
    touch = defaultdict(set)
    for w, r in b.recs.items():
        if r["kind"] != "work_item":
            continue
        d = b.docs[w]
        of = d.get("of")
        if of:
            touch[of].add(w)
            if of in b.recs and b.recs[of]["kind"] == "part" and b.docs[of].get("housed_in"):
                touch[b.docs[of]["housed_in"]].add(w)
        for a in d.get("consumes") or []:
            rec = b._record_of_address(a)
            if rec:
                touch[rec].add(w)
    unsourced = {i for i, s in b.sourcing.items() if s["sourcing"] == "unsourced" and b.docs[i]["consumed_by"]}
    over = {i for i, s in (b.budgets or {}).get("segments", {}).items() if s.get("over")}
    errors = {i for x in b.issues if x.level == "error" for i in x.ids}
    out = {}
    for i, r in b.recs.items():
        if r["kind"] == "work_item":
            out[i] = WORK_LIGHT.get(work.get(i))
            continue
        best = max((WORK_LIGHT.get(work.get(w)) for w in touch[i]), key=lambda l: RANK[l], default=None)
        if i in unsourced or i in over or i in errors:
            best = "red"
        elif r["status"] == "proposed" and RANK[best] < RANK["violet"]:
            best = "violet"
        out[i] = best
    return out


def model_tree(b):
    """From the model, not the graph: {child segment: parent segment} and {joint: (parent segments, child segments)}. A body belongs to the
    segment that binds it; a hinge's body is its child; the parent is the segment of the nearest ancestor body bound to another segment."""
    m = b.store.model
    seg_of = {body: i for i, d in b.docs.items() if d["kind"] == "segment" for body in [d["body"], *d["bound_bodies"]]}

    def parent_seg(body):
        p = m.bodies.get(body)
        while p is not None and p not in seg_of:
            p = m.bodies.get(p)
        return seg_of.get(p) if p is not None else None
    up, joints = {}, {}
    for j, d in b.docs.items():
        if d["kind"] != "joint":
            continue
        kids = {seg_of[m.hinges[h]] for h in d["bound_hinges"]}
        pars = {parent_seg(m.hinges[h]) for h in d["bound_hinges"]} - {None}
        joints[j] = (sorted(pars), sorted(kids))
        for c in kids:
            if pars and c not in pars:
                up.setdefault(c, min(pars))
    return up, joints


# ---- the scene document

def test_the_scene_carries_what_the_layouts_need():
    d = docs(REPO)["scene"]
    recs = d["records"]
    b = build.build_root(REPO)
    assert sorted(recs) == sorted(b.recs)
    ch = recs["work.upper-arm-characterization"]
    assert ch["of"] == "seg.upper_arm" and ch["output"] == "data/characterization/upper_arm.json"
    assert sum(ch["sources"].values()) == len(b.docs["work.upper-arm-characterization"]["consumes"]) == 111
    assert ch["sources"] == dict(sorted(Counter(addr.parse(a)[0] for a in b.docs["work.upper-arm-characterization"]["consumes"]).items()))
    assert recs["lc.fall-hand-arm"]["energy_j"] == 430 and "energy_j" not in recs["lc.walk-1p4"]
    assert recs["seg.upper_arm"]["sides"] == ["left", "right"] and "sides" not in recs["seg.pelvis"]
    assert d["sheet"] is True and d["regions"]["arm"] == "#5b7081" and d["behind"] is None
    gen = docs(store_root("general"))["scene"]
    assert gen["sheet"] is False and gen["regions"] == {}  # a fixture has no params/snapshot.meta.json and no roadmap
    hn = [r for i, r in gen["records"].items() if i.startswith("hn.")]
    assert hn and all(len(r["path"]) >= 2 for r in hn)  # in the record's order, which graph.json's sorted edges lose


def test_the_scene_is_get_only_and_needs_a_thread(tmp_path):
    app = app_for(REPO)
    assert app.handle("POST", "/api/thread/scene", {**HOST, "X-Roadmap-Token": "t", "Origin": "http://" + HOST["Host"]}).status == 405
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")
    assert app_for(tmp_path).handle("GET", "/api/thread/scene", HOST).status == 404


# ---- G-B10: the rule on a table of cases (pure)

def case_table():
    """A graph, status and scene built by hand: one record per case of the rule, and stations and stretches with a known answer."""
    nodes = [("work.cur", "work_item", "proposed"), ("work.rev", "work_item", "proposed"), ("work.st", "work_item", "proposed"),
             ("work.dr", "work_item", "proposed"), ("work.un", "work_item", "proposed"), ("work.us", "work_item", "proposed"),
             ("seg.a", "segment", "active"), ("seg.b", "segment", "active"), ("seg.c", "segment", "active"), ("seg.d", "segment", "active"),
             ("seg.f", "segment", "proposed"), ("seg.g", "segment", "proposed"), ("seg.h", "segment", "active"), ("part.x.p", "part", "proposed"),
             ("lc.u", "load_case", "proposed"), ("lc.v", "load_case", "proposed"), ("jnt.e", "joint", "active"), ("req.r", "requirement", "active")]
    edges = [("work.st", "seg.b", "of"), ("part.x.p", "seg.d", "housed_in"), ("work.cur", "part.x.p", "of"), ("work.cur", "lc.u", "consumes"),
             ("work.cur", "seg.f", "consumes"), ("work.st", "seg.g", "consumes"), ("work.un", "seg.h", "consumes"), ("work.st", "seg.h", "consumes")]
    graph = {"nodes": [{"id": i, "kind": k, "status": s} for i, k, s in nodes], "edges": [{"from": a, "to": b, "type": t} for a, b, t in edges],
             "edge_types": [{"name": t, "origin": "authored"} for t in ("of", "housed_in", "consumes")],
             "work_statuses": {"work.cur": "current", "work.rev": "reverified", "work.st": "stale", "work.dr": "drifted", "work.un": "unknown", "work.us": "unstamped"}}
    status = {"budgets": {"segments": {"seg.c": {"over": True, "claimed_kg": 2, "target_kg": 1}, "seg.a": {"over": False, "claimed_kg": 0, "target_kg": 1}}},
              "unsourced": [{"id": "lc.u", "consumers": [{"id": "work.cur"}]}, {"id": "lc.v", "consumers": []}],
              "problems": [{"level": "error", "code": "x", "ids": ["jnt.e"], "message": "a bad field"}, {"level": "warning", "code": "y", "ids": ["seg.a"], "message": "w"}],
              "rework": [{"id": "work.st", "moved": [{"address": "snapshot#/x"}]}, {"id": "work.un", "moved": [{"address": "data/envelope/a.yaml#/x"}]}]}
    scene = {"sheet": True, "records": {"work.st": {"output": "data/characterization/x.json", "sources": {"snapshot": 1}},
                                        "work.un": {"output": "cad/x.step", "sources": {"data/envelope/a.yaml": 1}}, "work.cur": {"of": "part.x.p"}}}
    want = {"work.cur": ["blue", "✓"], "work.rev": ["blue", "✓"], "work.st": ["amber", "!"], "work.dr": ["amber", "≈"], "work.un": ["red", "?"], "work.us": ["violet", "∅"],
            "seg.a": [None, None], "seg.b": ["amber", None], "seg.c": ["red", None], "seg.d": ["blue", None], "seg.f": ["violet", None], "seg.g": ["amber", None],
            "seg.h": ["red", None], "part.x.p": ["violet", None], "lc.u": ["red", None], "lc.v": ["violet", None], "jnt.e": ["red", None], "req.r": [None, None]}
    return graph, status, scene, want


def test_g_b10_the_rule_on_a_table_of_cases(tmp_path):
    graph, status, scene, want = case_table()
    r = run_page(tmp_path, {"graph": graph, "status": status, "scene": scene, "want": want}, r"""
const m = L.threadModel(D.graph, D.status, D.scene, {}), lit = L.lights(m, null);
for (const [id, [light, glyph]] of Object.entries(D.want)) {
  check("light " + id, lit[id].light === light, [lit[id], light]);
  if (glyph) check("glyph " + id, lit[id].glyph === glyph, lit[id]);
  check("reason " + id, typeof lit[id].reason === "string" && lit[id].reason.length > 5, lit[id]);
}
const ts = L.threadState(m, lit, null);
check("stations", eq(ts.stations.map((s) => [s.name, s.nonEmpty, s.light]), [["sheet", true, null], ["snapshot", true, null], ["model", true, "red"], ["envelope", true, null],
  ["load cases", true, "red"], ["characterization", true, "amber"], ["requirements", true, null], ["CAD", true, "red"], ["validation", false, null]]), ts.stations.map((s) => [s.name, s.nonEmpty, s.light]));
check("stretches", eq(ts.stretches.map((s) => s.state), ["blue", "amber", "amber", "red", "red", "red", "red", "dark"]), ts.stretches);
// a what-if: work.cur goes stale with a moved snapshot address
const wi = { status_changes: { "work.cur": { from: "current", to: "stale" } }, moved: { "work.cur": ["snapshot#/y"] } };
const lw = L.lights(m, wi);
check("what-if work", lw["work.cur"].light === "amber" && lw["work.cur"].glyph === "!", lw["work.cur"]);
check("what-if housed part's segment", lw["seg.d"].light === "amber", lw["seg.d"]);
check("what-if proposed part turns amber", lw["part.x.p"].light === "amber", lw["part.x.p"]);
check("what-if leaves red red", lw["lc.u"].light === "red", lw["lc.u"]);
const tw = L.threadState(m, lw, wi);
check("what-if stretch from snapshot to CAD", eq(tw.stretches.map((s) => s.state), ["blue", "amber", "amber", "red", "red", "red", "red", "dark"]), tw.stretches);
check("the input is untouched", m.work["work.cur"] === "current");
""")
    assert r["fails"] == [], r["fails"]
    assert r["checks"] == 2 * 18 + 6 + 8, r["checks"]


def test_the_station_table_row_by_row(tmp_path):
    sources = {"snapshot": 1, "params/snapshot.csv": 1, "sim/models/freyja.xml": 2, "checks/joint_polarity.yaml": 2, "seg.thigh": 2, "jnt.knee": 2,
               "thread/derived/seg.thigh.json": 2, "thread/derived/jnt.knee.json": 2, "data/envelope/x.yaml": 3, "data/shoulder/inputs/a.yaml": 3,
               "data/makehuman/a.obj": 3, "data/ansur2/a.csv": 3, "lc.fall-x": 4, "thread/derived/lc.fall-x.json": 4, "data/falls/room.json": 4,
               "sim/runs/DIGEST.md": 4, "sim/gait/a/GAIT.md": 4, "sim/benchmarks/a.json": 4, "data/characterization/upper_arm.json": 5,
               "requirements/req.x.yaml": 6, "cad/sidecars/a.json": 7, "part.arm.upper_member": 7, "if.a-b": 7, "hn.leg": 7, "fea/a.json": 8, "bench/a.csv": 8,
               "thread/derived/part.arm.upper_member.json": None, "req.x": None, "docs/memos/memo1.md": None, "data/other.json": None, "thread/graph.json": None}
    recs = {"seg.a": 2, "jnt.b": 2, "lc.c": 4, "req.d": 6, "part.e.f": 7, "if.g": 7, "hn.h": 7, "work.char": 5, "work.cad": 7, "work.fea": 8, "work.bench": 8,
            "work.none": 7, "work.chain": 7, "work.loop": None, "work.elsewhere": None, "other.x": None}
    scene = {"work.char": {"output": "data/characterization/a.json"}, "work.cad": {"output": "cad/x.step"}, "work.fea": {"output": "fea/x"}, "work.bench": {"output": "bench/x"},
             "work.none": {"of": "part.e.f"}, "work.chain": {"of": "work.none"}, "work.loop": {"of": "work.loop"}, "work.elsewhere": {"output": "sim/x.json"}}
    for s, want in sources.items():
        assert py_station_of_source(s) == want, s  # the Python reading agrees with the table as written here
    r = run_page(tmp_path, {"sources": sources, "recs": recs, "scene": scene}, r"""
for (const [s, want] of Object.entries(D.sources)) check("source " + s, L.stationOfSource(s) === want, [L.stationOfSource(s), want]);
for (const [id, want] of Object.entries(D.recs)) check("record " + id, L.stationOfRecord(id, D.scene) === want, [L.stationOfRecord(id, D.scene), want]);
check("names", eq(L.STATIONS, ["sheet", "snapshot", "model", "envelope", "load cases", "characterization", "requirements", "CAD", "validation"]));
""")
    assert r["fails"] == [], r["fails"]
    assert r["checks"] == len(sources) + len(recs) + 1


# ---- G-B1, G-B3, G-B10 on the page, per store

PAGE = JS + r"""
await sleep(400);
const g = window.FreyjaGraph, m = g.model(), o = g.orrery(), t = g.thread();
extra.records = [...document.querySelectorAll(".glist a[data-id]")].map((a) => a.getAttribute("data-id"));
extra.hrefs = [...document.querySelectorAll(".glist a[data-id]")].slice(0, 3).map((a) => a.getAttribute("href"));
extra.shown = m.shown.map((e) => [e.from, e.to, e.type]);
const box = document.getElementById("gderived");
box.checked = true; box.dispatchEvent(new Event("change", { bubbles: true }));
extra.shownAll = g.model().shown.length;
extra.window = [window.innerWidth, window.innerHeight];
extra.z = o.camera.z; extra.gap = o.gap;
extra.overlaps = L.overlaps(o.pos, o.camera.z, 4);
extra.discs = Object.keys(o.pos).length;
extra.ghostNotDiscs = Object.keys(o.ghost).every((id) => o.pos[id]) && Object.keys(o.ghost).length;
extra.arms = o.arms;
extra.placedBy = o.placedBy;
extra.station = t.station; extra.unplaced = t.unplaced;
extra.lights = Object.fromEntries(Object.entries(g.lights()).map(([k, v]) => [k, v.light]));
extra.thread = g.threadState().stretches.map((s) => s.state);
// pure: the same graph in any order gives the same positions
const gr = m.graph, rev = Object.assign({}, gr, { nodes: gr.nodes.slice().reverse(), edges: gr.edges.slice().reverse() });
const st = await (await fetch("/api/thread/status")).json(), sc = await (await fetch("/api/thread/scene")).json();
const mA = L.threadModel(gr, st, sc, {}), mB = L.threadModel(rev, st, sc, {});
check("orrery is pure", eq(L.orrery(mA, o.gap).pos, L.orrery(mB, o.gap).pos));
check("thread is pure", eq(L.threadLayout(mA, null).pos, L.threadLayout(mB, null).pos));
check("fit is pure", eq(L.orreryFit(mA, 1400, 798).camera, L.orreryFit(mB, 1400, 798).camera));
"""


@pytest.mark.parametrize("name", ["real", "general", "reallocation", "sources", "big"])
def test_g_b1_g_b3_g_b10_on_the_page(tmp_path, name, monkeypatch):
    if name == "real":
        restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    root, b = store_root(name), store_build(name)
    r = app_page(tmp_path, app_for(root), THREAD, PAGE, start="#/thread", size=WINDOW)
    assert r["fails"] == [], r["fails"]
    graph = json.loads((root / "thread" / "graph.json").read_bytes())
    authored = {t["name"] for t in graph["edge_types"] if t["origin"] == "authored"}
    # G-B1: the records, and the relations as graph.json gives them
    assert sorted(r["records"]) == sorted(n["id"] for n in graph["nodes"]) == sorted(b.recs)
    assert r["hrefs"][0].startswith("#/thread/")
    assert sorted(map(tuple, r["shown"])) == sorted((e["from"], e["to"], e["type"]) for e in graph["edges"] if e["type"] in authored)
    assert r["shownAll"] == len(graph["edges"])
    # G-B3: discs at fit in a 1400 x 900 window
    assert r["window"] == list(WINDOW)
    assert r["overlaps"] == [], r["overlaps"][:5]
    kinds = {i: b.recs[i]["kind"] for i in b.recs}
    assert r["discs"] == sum(1 for k in kinds.values() if k not in ("interface", "harness_run"))
    assert {v for v in r["placedBy"].values()} <= {"midline", "branch", "hinge", "inner", "moon", "meteor", "belt", "belt (not placed by the orrery's rules)", "link", "path"}
    assert sorted(r["placedBy"]) == sorted(b.recs)
    up, joints = model_tree(b)
    triples = set()
    for arm in r["arms"]:  # [parent, joint, segment, joint, segment, ...]; an inner joint (the toe) may close an arm
        assert kinds[arm[0]] == "segment", arm
        prev = arm[0]
        for i in range(1, len(arm)):
            if kinds[arm[i]] == "joint":
                pars, kids = joints[arm[i]]
                if i == len(arm) - 1 or kinds[arm[i + 1]] != "segment":
                    assert pars == kids == [prev], (arm, arm[i])  # a joint inside its segment
                    triples.add((prev, arm[i], prev))
            else:
                j = arm[i - 1]
                assert kinds[j] == "joint" and up[arm[i]] == prev and prev in joints[j][0] and arm[i] in joints[j][1], (arm, arm[i])
                triples.add((prev, j, arm[i]))
                prev = arm[i]
    model = set()
    for j, (pars, kids) in joints.items():
        if pars == kids and len(kids) == 1:
            model.add((kids[0], j, kids[0]))  # a joint inside one segment
        else:
            model |= {(up[c], j, c) for c in kids if c not in pars and up.get(c) in pars}
    assert triples == model, sorted(triples ^ model)
    # G-B3: every record's station by the table, as Python computes it
    for i in b.recs:
        want = py_station_of_record(b, i)
        assert r["station"].get(i) == want, (i, r["station"].get(i), want)
    assert sorted(r["unplaced"]) == sorted(i for i in b.recs if py_station_of_record(b, i) is None)
    # G-B10: every record's light, as Python computes the rule
    py = py_lights(b)
    assert r["lights"] == py, {i: (r["lights"][i], py[i]) for i in py if r["lights"][i] != py[i]}
    if name == "real":
        assert r["thread"] == ["blue", "blue", "blue", "blue", "blue", "dark", "dark", "dark"]  # the stretch into CAD is dark: requirements is empty
        assert r["z"] > 0.8


# ---- G-B2

def test_g_b2_each_relation_types_panel_is_its_registry_doc(tmp_path):
    graph = json.loads((REPO / "thread" / "graph.json").read_bytes())
    r = app_page(tmp_path, app_for(REPO), THREAD + ["/api/thread/record/work.upper-arm-characterization"], JS + r"""
await sleep(300);
const g = window.FreyjaGraph;
click($(".gtypes")); await sleep(50);
extra.listed = $$(".gtypelist [data-type]").map((b) => b.getAttribute("data-type"));
extra.docs = {};
for (const t of extra.listed) { g.setEdge(t); await sleep(5); const d = $(".gpanel .doc"); const c = d.cloneNode(true); c.querySelectorAll(".copy").forEach((x) => x.remove()); extra.docs[t] = c.textContent; }
""", start="#/thread", size=WINDOW)
    assert r["fails"] == [], r["fails"]
    assert r["listed"] == [t["name"] for t in graph["edge_types"]] and len(r["listed"]) == 25
    for t in graph["edge_types"]:
        assert r["docs"][t["name"]] == t["doc"], t["name"]


def test_g_b2_no_doc_text_is_copied_into_the_static_files():
    graph = json.loads((REPO / "thread" / "graph.json").read_bytes())
    static = REPO / "tools" / "ui" / "static"
    texts = [p.read_text(encoding="utf-8") for p in static.rglob("*") if p.suffix in (".js", ".html", ".css", ".md")]
    for t in graph["edge_types"]:
        assert not any(t["doc"] in x for x in texts), t["name"]


# ---- G-B14, interaction and the URL

def test_g_b14_the_list_and_the_keys(tmp_path):
    r = app_page(tmp_path, app_for(REPO), THREAD + ["/api/thread/record/work.upper-arm-characterization", "/api/thread/record/seg.thorax"], JS + r"""
await sleep(300);
const g = window.FreyjaGraph, links = () => $$(".glist a[data-id]");
extra.n = links().length;
// list to canvas
links()[0].focus(); await sleep(30);
check("list focus moves the canvas focus", g.state().focus === links()[0].getAttribute("data-id"), g.state().focus);
check("the list opens", $(".sec-thread").classList.contains("list-open"));
key("ArrowDown", links()[0]); await sleep(30);
check("arrow moves through the list", document.activeElement === links()[1], document.activeElement && document.activeElement.outerHTML.slice(0, 80));
check("and the canvas follows", g.state().focus === links()[1].getAttribute("data-id"), g.state().focus);
key("End", links()[1]); await sleep(30);
check("End", document.activeElement === links()[links().length - 1]);
// canvas to list
document.activeElement.blur();
g.setFocus("seg.thorax"); await sleep(30);
const cur = $$('.glist a[aria-current="true"]');
check("canvas focus marks the list", cur.length === 1 && cur[0].getAttribute("data-id") === "seg.thorax", cur.map((a) => a.getAttribute("data-id")));
check("focus is in the URL", location.hash.includes("focus=seg.thorax") && location.hash.includes("view=orrery"), location.hash);
// arrows on the canvas move along relations
$(".gscene").focus();
key("ArrowUp", $(".gscene")); await sleep(30);
const hood = L.neighbourhood({ edges: g.model().shown }, "seg.thorax", 25).nodes;
check("an arrow moves to a neighbour", g.state().focus !== "seg.thorax" && hood.includes(g.state().focus), g.state().focus);
// v, Esc and f in both views
for (const view of ["orrery", "thread"]) {
  if (g.state().view !== view) { key("v"); await sleep(30); }
  check("v gives " + view, g.state().view === view && location.hash.includes("view=" + view), [g.state().view, location.hash]);
  g.setFocus("seg.hand"); await sleep(10);
  key("Escape"); await sleep(10);
  check("Esc clears in " + view, g.state().focus === null && !location.hash.includes("focus="), g.state().focus);
  g.zoomAt(2, 300, 300);
  check("zoomed in " + view, !!g.state().userCam);
  key("f"); await sleep(10);
  check("f fits in " + view, g.state().userCam === null);
}
key("v"); await sleep(20);
check("back to the orrery", g.state().view === "orrery", g.state().view);
// Enter opens the focused record's page
g.setFocus("seg.thorax"); $(".gscene").focus(); key("Enter", $(".gscene")); await sleep(50);
check("Enter opens the record", location.hash === "#/thread/seg.thorax", location.hash); // the record page (memo 79 finding 9)
""", start="#/thread", size=WINDOW, virtual=False)
    assert r["fails"] == [], r["fails"]
    assert r["n"] == 36


def test_hover_card_click_focus_and_the_url(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    r = app_page(tmp_path, app_for(REPO), THREAD + ["/api/thread/record/work.upper-arm-characterization"], JS + r"""
await sleep(300);
const g = window.FreyjaGraph, cv = $(".gscene"), at = (id) => { const p = g.frame().P[id], b = cv.getBoundingClientRect(); return [b.left + p.x, b.top + p.y]; };
check("opens where the URL says", g.state().view === "thread" && g.state().focus === "seg.hand", [g.state().view, g.state().focus]);
g.setView("orrery", true); await sleep(60);
const [x, y] = at("seg.thorax");
cv.dispatchEvent(new PointerEvent("pointermove", { clientX: x, clientY: y, bubbles: true, pointerId: 1 })); await sleep(20);
const tip = $(".gtip");
extra.tip = tip.hidden ? null : tip.textContent;
check("pick", eq(g.pick(x - cv.getBoundingClientRect().left, y - cv.getBoundingClientRect().top), { id: "seg.thorax" }));
cv.dispatchEvent(new MouseEvent("click", { clientX: x, clientY: y, bubbles: true })); await sleep(20);
check("click focuses", g.state().focus === "seg.thorax", g.state().focus);
check("the panel shows it", !$(".gpanel").hidden && $(".gpanel").textContent.includes("seg.thorax"));
const rel = g.frame().rel;
check("its relations are drawn", rel.length > 0 && rel.every((e) => e.from === "seg.thorax" || e.to === "seg.thorax"), rel.length);
cv.dispatchEvent(new MouseEvent("click", { clientX: 5, clientY: 300, bubbles: true })); await sleep(20);
check("empty space clears", g.state().focus === null);
const [wx, wy] = at("work.upper-arm-characterization");
cv.dispatchEvent(new MouseEvent("click", { clientX: wx, clientY: wy, bubbles: true })); await sleep(80);
extra.panel = $(".gpanel").textContent;
cv.dispatchEvent(new MouseEvent("dblclick", { clientX: wx, clientY: wy, bubbles: true })); await sleep(20);
check("double-click opens the record", location.hash === "#/thread/work.upper-arm-characterization", location.hash); // the record page (memo 79 finding 9)
""", start="#/thread?view=thread&focus=seg.hand", size=WINDOW, virtual=False)
    assert r["fails"] == [], r["fails"]
    assert "seg.thorax" in r["tip"] and "Light: none" in r["tip"] and "segment, active" in r["tip"]
    assert "Consumes111addresses" in r["panel"].replace(" ", "") and "Light: current ✓" in r["panel"]


def test_a_what_if_on_the_graph(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    whatif = {"edits": ["snapshot#/upper_arm_right_length=0.3"], "status_changes": {"work.upper-arm-cad": {"from": "current", "to": "stale"},
              "work.upper-arm-characterization": {"from": "current", "to": "stale"}},
              "moved": {"work.upper-arm-cad": ["snapshot#/upper_arm_right_length"], "work.upper-arm-characterization": ["snapshot#/upper_arm_right_length"]}}
    pre = "sessionStorage.setItem('freyja.whatif', " + json.dumps(json.dumps(whatif)) + ");"
    r = app_page(tmp_path, app_for(REPO), THREAD, JS + r"""
await sleep(300);
const g = window.FreyjaGraph;
extra.banner = $(".gbanner.whatif") ? $(".gbanner.whatif").textContent : null;
extra.lit = Object.fromEntries(["work.upper-arm-cad", "work.upper-arm-characterization", "seg.upper_arm", "part.arm.upper_member", "seg.pelvis"].map((i) => [i, g.lights()[i].light]));
extra.stretches = g.threadState().stretches.map((s) => s.state);
extra.pulses = g.frame().pulses.length;
click($(".gbanner.whatif button")); await sleep(30);
extra.after = { banner: !!$(".gbanner.whatif"), cad: g.lights()["work.upper-arm-cad"].light, hash: location.hash };
""", start="#/thread?view=thread&whatif=1", pre=pre, size=WINDOW)
    assert r["fails"] == [], r["fails"]
    assert r["banner"].startswith("what-if, nothing written") and "snapshot#/upper_arm_right_length=0.3" in r["banner"]
    assert r["lit"] == {"work.upper-arm-cad": "amber", "work.upper-arm-characterization": "amber", "seg.upper_arm": "amber", "part.arm.upper_member": "amber", "seg.pelvis": None}
    assert r["stretches"] == ["blue", "amber", "amber", "amber", "amber", "dark", "dark", "dark"]  # snapshot to characterization; CAD's stretches are dark
    assert r["pulses"] >= 1
    assert r["after"] == {"banner": False, "cad": "blue", "hash": "#/thread?view=thread"}


def test_the_edge_panel_carries_the_instance(tmp_path):
    targets = THREAD + ["/api/thread/record/work.upper-arm-characterization"] + ["/api/ui/address?a=" + quote(a, safe="")
                                                                               for a in json.loads((REPO / "thread/derived/work.upper-arm-characterization.json").read_bytes())["consumes"]
                                                                               if a.startswith(("seg.forearm", "thread/derived/seg.forearm.json"))]
    r = app_page(tmp_path, app_for(REPO), targets, JS + r"""
await sleep(300);
const g = window.FreyjaGraph;
g.setFocus("part.arm.upper_member"); g.setEdge("housed_in|part.arm.upper_member|seg.upper_arm"); await sleep(30);
extra.claim = $(".gpanel").textContent;
g.setEdge("consumes|work.upper-arm-characterization|seg.forearm"); await sleep(200);
extra.consumes = $$(".gpanel table tr").length;
extra.hashes = $$(".gpanel table td.mono").map((td) => td.textContent);
""", start="#/thread", size=WINDOW)
    assert r["fails"] == [], r["fails"]
    assert "Claim: 1 x 0.121239 kg" in r["claim"] and "target 1.43 kg" in r["claim"]
    assert r["consumes"] == 3 and all(re.fullmatch(r"[0-9a-f]{12}", h) for h in r["hashes"]), r["hashes"]


def test_the_behind_banner(tmp_path):
    root = tmp_path / "r"
    tfixture.generate(root, 0)  # records, no build written
    r = app_page(tmp_path, app_for(root), THREAD, JS + r"""
await sleep(300);
extra.banner = $(".gbanner") ? $(".gbanner").textContent : null;
extra.records = $$(".glist a[data-id]").length;
""", start="#/thread", size=WINDOW)
    assert r["fails"] == [], r["fails"]
    assert r["banner"] and r["banner"].startswith("the generated thread is behind its inputs") and "python tools/fy thread build" in r["banner"]
    assert r["records"] == 46
