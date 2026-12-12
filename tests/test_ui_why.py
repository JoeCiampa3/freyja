"""
Thread viewer brief 1, T11: the stale trace (#/thread/<work>/why), the rework count in the top bar, and (Amendment 1) a work item's output
file showing the item's work status with per-address freshness read from its baseline stamp.

Gate G-B5: after the reallocation fixture's move, each stale item's page lists exactly the moved addresses `fy thread why --json` gives,
with the stamped and current values and both hashes; the rework count equals T11's definition computed by Python.

Run from the repo root:
    python -m pytest tests/test_ui_why.py
"""
import json
from urllib.parse import quote

import pytest
from rmhelp import REPO
from test_ui_graph import HOST, JS, app_for, app_page, make
from thread_help import edit_record, restamped
from thread import store

from thread import build, cli
from thread import fixture as tfixture

REALLOC_WORK = ["work.thigh-houses", "work.pelvis-houses", "work.m2-mount", "work.pelvis-mass", "work.hip-actuation", "work.shank-only"]


def cli_json(root, *args):
    out = []
    assert cli.main([*args, "--json", "--root", str(root)], say=out.append) == 0, out
    return json.loads("\n".join(out))


@pytest.fixture(scope="module")
def moved(tmp_path_factory):
    """The reallocation fixture stamped current, then M2 moved from the thigh to the pelvis (the thread T4 acceptance test's edit), built."""
    root = tmp_path_factory.mktemp("realloc") / "r"
    tfixture.reallocation(root)
    b = build.build_root(root)
    for w in REALLOC_WORK:
        build.write_stamp(root, b, w, stamp="20261001-1000", by="test", pinned=(w == "work.pelvis-mass"))
    edit_record(root, "part.hip.m2", housed_in="seg.pelvis", reacts_into="seg.pelvis")
    b = build.build_root(root)
    assert not b.errors
    build.write_outputs(root, b)
    return root


def py_rework(root):
    """T11's definition, from the build and graph.json's `consumes` edges (the app reads addresses through the build)."""
    b = build.build_root(root)
    graph = json.loads((root / "thread" / "graph.json").read_bytes())
    work = sum(w["status"] in ("stale", "drifted", "unknown") for w in b.work.values())
    unsourced_cases = {i for i, s in b.sourcing.items() if s["sourcing"] == "unsourced"}
    unsourced = sum(1 for w, r in b.recs.items() if r["kind"] == "work_item" and any(e["from"] == w and e["type"] == "consumes" and e["to"] in unsourced_cases for e in graph["edges"]))
    over = sum(1 for s in b.budgets["segments"].values() if s["over"]) + (1 if b.budgets["body"]["over"] else 0)
    proposed = {e["to"] for e in graph["edges"] if e["type"] == "consumes" and b.recs[e["from"]]["status"] == "active" and b.recs[e["to"]]["status"] == "proposed"}
    return {"work": work, "unsourced_consumption": unsourced, "over": over, "proposed_consumed": len(proposed), "errors": len(b.errors)}


def test_g_b5_the_trace_lists_what_fy_thread_why_gives(tmp_path, moved):
    why = {w: cli_json(moved, "why", w) for w in REALLOC_WORK}
    stale = [w for w in REALLOC_WORK if why[w]["status"] in ("stale", "drifted", "unknown")]
    assert sorted(stale) == sorted(["work.thigh-houses", "work.pelvis-houses", "work.m2-mount", "work.pelvis-mass"])  # the T4 acceptance test's four
    app = app_for(moved)
    targets = ["/api/ui/index", "/api/thread/status"] + [f"/api/thread/{k}/{w}" for w in stale for k in ("why", "record")]
    targets += ["/api/ui/address?a=" + quote(m["address"], safe="") for w in stale for m in why[w]["moved"]]
    r = app_page(tmp_path, app, targets, JS + r"""
await sleep(200);
extra.pages = {};
for (const w of D.stale) {
  await go("#/thread/" + w + "/why", 150);
  extra.pages[w] = $$(".moved").map((box) => ({ address: box.querySelector("h2").textContent.replace("⧉", ""),
    hashes: [...box.querySelectorAll(".vals .small .mono")].map((e) => e.textContent), values: [...box.querySelectorAll(".vals pre")].map((e) => e.textContent) }));
  extra["cmd " + w] = $(".cmd") ? $(".cmd").textContent.replace("⧉", "") : null;
}
extra.rework = $("#rework").textContent;
""", data={"stale": stale}, start="#/home")
    assert r["fails"] == [], r["fails"]
    for w in stale:
        want = why[w]["moved"]
        got = r["pages"][w]
        assert [g["address"] for g in got] == [m["address"] for m in want], w
        for g, m in zip(got, want):
            assert g["hashes"] == [m["stamped_hash"], m["current_hash"]], (w, m["address"])
            assert g["values"] == [json.dumps(m["stamped"], indent=2, ensure_ascii=False), json.dumps(m["current"], indent=2, ensure_ascii=False)], (w, m["address"])
        assert r["cmd " + w] == "python tools/fy thread stamp " + w
    want = py_rework(moved)
    assert r["rework"] == "rework " + str(sum(want.values()))


@pytest.mark.parametrize("name", ["real", "general", "reallocation-moved", "sources"])
def test_the_rework_count_is_t11s_definition(name, moved):
    root = {"real": REPO, "reallocation-moved": moved}.get(name)
    if root is None:
        root = make(name, __import__("pathlib").Path(__import__("tempfile").mkdtemp()) / "r")
    c = json.loads(app_for(root).handle("GET", "/api/thread/status", HOST).body)["rework_count"]
    want = py_rework(root)
    assert {k: c[k] for k in want} == want and c["total"] == sum(want.values()), (c, want)
    if name == "reallocation-moved":
        assert c["work"] == 4 and c["over"] >= 1  # the four stale and drifted items; the pelvis goes over (the T4 acceptance test)


def test_a_work_items_output_shows_its_status_from_the_baseline_stamp(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    app = app_for(REPO)
    d = json.loads(app.handle("GET", "/api/ui/file?path=data/characterization/upper_arm.json", HOST).body)
    wo = d["work_output"]
    b = build.build_root(REPO)
    assert [w["work"] for w in wo] == ["work.upper-arm-characterization"]
    w = wo[0]
    assert w["status"] == b.work[w["work"]]["status"] and w["stamp"] == b.work[w["work"]]["stamp"] and len(w["rows"]) == 111
    stamp = dict(store.load(REPO).stamps[w["work"]])[w["stamp"]]  # as the thread loads it: the restamp is in memory only
    recorded = {c["address"]: c["hash"] for c in stamp["consumes"]}
    for row in w["rows"]:
        assert row["stamped"] == recorded.get(row["address"]) and row["current"] == b.address_hash(row["address"])
        assert row["state"] == ("unchanged" if row["current"] == row["stamped"] else "moved since the stamp")
    assert "consumes_check" in d  # the whole-file comparison stays, as the secondary line
    assert "work_output" not in json.loads(app.handle("GET", "/api/ui/file?path=data/characterization/inputs/upper_arm.yaml", HOST).body)
    r = app_page(tmp_path, app, ["/api/ui/index", "/api/thread/status", "/api/ui/file?path=" + quote("data/characterization/upper_arm.json", safe=""), "/api/ui/history?path=" + quote("data/characterization/upper_arm.json", safe="")], JS + r"""
await sleep(300);
const p = $(".workout");
extra.summary = p ? p.querySelector("summary").textContent : null;
extra.link = p ? p.querySelector("summary a[href$='/why']").getAttribute("href") : null;
extra.rows = p ? p.querySelectorAll("tr").length - 1 : 0;
""", start="#/files/data%2Fcharacterization%2Fupper_arm.json")
    assert r["fails"] == [], r["fails"]
    assert "work.upper-arm-characterization" in r["summary"] and "111 of 111 addresses as stamped" in r["summary"]
    assert r["link"] == "#/thread/work.upper-arm-characterization/why" and r["rows"] == 111


def test_the_stamp_command_is_the_cad_bridges_for_a_sidecar(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    r = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/thread/status"] + [f"/api/thread/{k}/{w}" for w in ("work.upper-arm-cad", "work.upper-arm-characterization") for k in ("why", "record")], JS + r"""
await sleep(200);
await go("#/thread/work.upper-arm-cad/why", 150); extra.cad = $(".cmd").textContent.replace("⧉", "");
extra.nothing = $(".sec-why").textContent.includes("Nothing has moved since the baseline stamp.");
await go("#/thread/work.upper-arm-characterization/why", 150); extra.char = $(".cmd").textContent.replace("⧉", "");
""", start="#/home")
    assert r["fails"] == [], r["fails"]
    assert r["cad"] == "python tools/fy cad stamp part.arm.upper_member" and r["nothing"]
    assert r["char"] == "python tools/fy thread stamp work.upper-arm-characterization"
