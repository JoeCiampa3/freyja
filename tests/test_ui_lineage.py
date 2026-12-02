"""
Thread viewer brief 1, T13: lineage (GET /api/thread/lineage?path= in tools/ui/threadview.lineage_doc; #/lineage/<path> in app.js, drawn
with d3).

Gate G-B7, checked by equality against Python:
- upstream of data/characterization/upper_arm.json: the set of sources is exactly the sources of work.upper-arm-characterization's consumes;
- downstream of cad/sidecars/part.arm.upper_member.json: it includes part.arm.upper_member's mass address and the budgets and outputs built
  from it (the build's Build.sources).

Run from the repo root:
    python -m pytest tests/test_ui_lineage.py
"""
import json
from urllib.parse import quote

from rmhelp import REPO
from test_ui_graph import HOST, JS, app_for, app_page, make

from thread import addr, build

CHAR = "data/characterization/upper_arm.json"
SIDECAR = "cad/sidecars/part.arm.upper_member.json"


def lineage(app, path):
    r = app.handle("GET", "/api/thread/lineage?path=" + quote(path, safe=""), HOST)
    assert r.status == 200, (path, r.body[:200])
    return json.loads(r.body)


def test_g_b7_upstream_is_the_work_items_consumed_sources():
    b = build.build_root(REPO)
    d = lineage(app_for(REPO), CHAR)
    assert [w["work"] for w in d["upstream"]] == ["work.upper-arm-characterization"]
    w = d["upstream"][0]
    consumes = b.docs["work.upper-arm-characterization"]["consumes"]
    assert {s["source"] for s in w["sources"]} == {addr.parse(a)[0] for a in consumes}
    assert sorted(a for s in w["sources"] for a in s["addresses"]) == sorted(consumes)
    assert w["status"] == b.work["work.upper-arm-characterization"]["status"]
    snap = next(s for s in w["sources"] if s["source"] == "snapshot")
    assert snap["file"] == "params/snapshot.csv" and snap["upstream"] == []


def test_g_b7_downstream_holds_the_mass_address_and_what_is_built_from_it():
    b = build.build_root(REPO)
    d = lineage(app_for(REPO), SIDECAR)
    mass = "cad/sidecars/part.arm.upper_member.json#/mass_properties/mass_kg"
    assert b.docs["part.arm.upper_member"]["mass"]["address"] == mass
    want = sorted(p for p, srcs in b.sources.items() if any(a.split("#", 1)[0] == SIDECAR for a in srcs))
    assert [o["output"] for o in d["downstream"]["outputs"]] == want
    assert all(mass in o["addresses"] for o in d["downstream"]["outputs"])
    assert "thread/derived/seg.upper_arm.json" in want  # the segment's mass budget claims it
    assert d["downstream"]["work"] == [{"work": w, "addresses": [a for a in b.docs[w]["consumes"] if a.split("#", 1)[0] == SIDECAR]}
                                       for w in sorted(b.recs) if b.recs[w]["kind"] == "work_item" and any(a.split("#", 1)[0] == SIDECAR for a in b.docs[w]["consumes"])]
    assert [w["work"] for w in d["upstream"]] == ["work.upper-arm-cad"]


def test_downstream_of_the_snapshot_and_a_recursive_upstream(tmp_path):
    b = build.build_root(REPO)
    d = lineage(app_for(REPO), "params/snapshot.csv")
    consumers = sorted(w for w in b.recs if b.recs[w]["kind"] == "work_item" and any(a.startswith("snapshot#") for a in b.docs[w]["consumes"]))
    assert [c["work"] for c in d["downstream"]["work"]] == consumers
    assert [o["output"] for o in d["downstream"]["outputs"]] == sorted(p for p, s in b.sources.items() if any(a.startswith("snapshot#") for a in s))
    assert d["upstream"] == []
    # a chain: a work item consuming another's output shows that output's upstream nested under it
    root = make("general", tmp_path / "r")
    rec = root / "thread" / "records" / "work.chain.yaml"
    rec.write_text("schema: thread-record/2\nid: work.chain\nkind: work_item\nstatus: proposed\npurpose: A chained fixture item.\nof: seg.pelvis\nmode: assisted\n"
                   "output: cad/chain.json\nconsumes:\n- cad/work.arm-cad.step#/x\n", encoding="utf-8", newline="\n")
    assert not build.build_root(root).errors
    d = lineage(app_for(root), "cad/chain.json")
    src = d["upstream"][0]["sources"][0]
    assert src["source"] == "cad/work.arm-cad.step" and [w["work"] for w in src["upstream"]] == ["work.arm-cad"]


def test_bad_paths_and_no_thread(tmp_path):
    app = app_for(REPO)
    for p in ("", "/etc/passwd", "a/../b", "a\\b"):
        assert app.handle("GET", "/api/thread/lineage?path=" + quote(p, safe=""), HOST).status == 400, p
    (tmp_path / "x.txt").write_text("x", encoding="utf-8")
    assert app_for(tmp_path).handle("GET", "/api/thread/lineage?path=x.txt", HOST).status == 404


def test_the_page_draws_the_fan_and_every_box_is_a_link(tmp_path):
    q = quote(SIDECAR, safe="")
    r = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/thread/status", "/api/thread/lineage?path=" + q, "/api/ui/file?path=" + q], JS + r"""
await sleep(400);
extra.d3 = !!window.d3;
extra.boxes = $$(".fan a").map((a) => a.getAttribute("href"));
extra.paths = $$(".fan .links path").length;
extra.text = $(".sec-lineage").textContent;
""", start="#/lineage/" + q)
    assert r["fails"] == [], r["fails"]
    assert r["d3"] and len(r["boxes"]) == 7 and all(h.startswith("#/") for h in r["boxes"]) and r["paths"] == 6
    assert "#/thread/work.upper-arm-cad" in r["boxes"] and "#/files/thread%2Fgraph.json" in r["boxes"]
    assert "Generated outputs built from it 4" in r["text"]
