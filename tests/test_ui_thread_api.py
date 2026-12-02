"""
Thread viewer brief 1, T8: the thread API (tools/ui/threadview.py, routes in tools/ui/server.py). Every route answers from the app's cached
store and build (the ones the address route uses), and every answer says whether the generated thread is behind its inputs.

    GET /api/thread/graph            thread/graph.json as written, plus the staleness note
    GET /api/thread/record/<id>      the derived document, the authored YAML text, the dossier Markdown; a work item's stamps newest first
    GET /api/thread/status           STATUS.md's content as structured data from the build
    GET /api/thread/why/<work id>    what `fy thread why --json` gives

Gate: part of G-B1 (the graph's nodes are exactly the records and its edges exactly thread/graph.json's, on the real store and on the
general, reallocation and sources fixtures).

Run from the repo root:
    python -m pytest tests/test_ui_thread_api.py
"""
import hashlib
import json
import re
from urllib.parse import quote

import pytest
from rmhelp import REPO

from thread import build, cli
from thread import fixture as tfixture
from ui import server, threadview

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}
BEHIND = "the generated thread is behind its inputs: run `python tools/fy thread build`"
ROUTES = ("/api/thread/graph", "/api/thread/status")


def get(app, target):
    return app.handle("GET", target, HOST)


def doc(app, target):
    r = get(app, target)
    assert r.status == 200, (target, r.status, r.body[:200])
    return r.json()


def app_for(root):
    app = server.App(root, port=PORT, token="t", opener=lambda p: None)
    app.thread.fresh_s = 0  # the tests edit between requests
    return app


def cli_json(root, *args):
    out = []
    code = cli.main([*args, "--json", "--root", str(root)], say=out.append)
    assert code == 0, out
    return json.loads("\n".join(out))


@pytest.fixture(scope="module")
def real():
    return app_for(REPO)


@pytest.fixture(scope="module")
def real_build():
    return build.build_root(REPO)


def make(kind, root):
    if kind == "general":
        tfixture.generate(root, 0)
    elif kind == "reallocation":
        tfixture.reallocation(root)
    else:
        tfixture.sources(root)
    return root


@pytest.fixture(scope="module", params=["general", "reallocation", "sources"])
def built(request, tmp_path_factory):
    """A fixture root with its generated outputs written, as `fy thread build` writes them."""
    root = make(request.param, tmp_path_factory.mktemp(request.param) / "r")
    b = build.build_root(root)
    assert not b.errors, [i.to_dict() for i in b.errors]
    build.write_outputs(root, b)
    return root


# ---- the graph: part of G-B1

def graph_sets(g):
    return {n["id"] for n in g["nodes"]}, {(e["type"], e["from"], e["to"]) for e in g["edges"]}


def test_the_graph_is_graph_json_as_written_on_the_real_store(real, real_build):
    got = doc(real, "/api/thread/graph")
    written = json.loads((REPO / "thread" / "graph.json").read_bytes())
    assert got["graph"] == written and got["graph_source"] == "file"
    assert got["behind"] is None
    nodes, edges = graph_sets(got["graph"])
    assert nodes == set(real_build.recs)
    assert edges == graph_sets(written)[1]
    print(f"G-B1 (API), real store: {len(nodes)} nodes, {len(edges)} edges")


def test_the_graph_is_graph_json_as_written_on_each_fixture(built):
    app = app_for(built)
    got = doc(app, "/api/thread/graph")
    written = json.loads((built / "thread" / "graph.json").read_bytes())
    assert got["graph"] == written and got["behind"] is None
    nodes, edges = graph_sets(got["graph"])
    assert nodes == set(build.build_root(built).recs) and edges == graph_sets(written)[1] and edges
    print(f"G-B1 (API), {built.parent.name}: {len(nodes)} nodes, {len(edges)} edges")


def test_an_unbuilt_root_answers_from_the_build_and_says_it_is_behind(tmp_path):
    root = make("general", tmp_path / "r")
    app = app_for(root)
    got = doc(app, "/api/thread/graph")
    b = build.build_root(root)
    assert got["graph_source"] == "build" and got["graph"] == json.loads(b.outputs["thread/graph.json"])
    assert got["behind"]["message"] == BEHIND
    assert got["behind"]["outputs"] == sorted(b.outputs)  # every output is missing


def test_an_edit_to_an_input_makes_every_route_say_behind_and_the_graph_stays_as_written(tmp_path):
    root = make("general", tmp_path / "r")
    build.write_outputs(root, build.build_root(root))
    app = app_for(root)
    before = doc(app, "/api/thread/graph")["graph"]
    rid = "seg.pelvis"
    p = root / "thread" / "records" / f"{rid}.yaml"
    text = p.read_text(encoding="utf-8")
    p.write_text(re.sub(r"(?m)^purpose: .*$", "purpose: An edited purpose.", text, count=1), encoding="utf-8", newline="\n")
    for t in (*ROUTES, f"/api/thread/record/{rid}", "/api/thread/why/work.hip-fea"):
        got = doc(app, t)
        assert got["behind"]["message"] == BEHIND, t
        assert f"thread/derived/{rid}.json" in got["behind"]["outputs"] and f"thread/dossiers/{rid}.md" in got["behind"]["outputs"], t
    assert doc(app, "/api/thread/graph")["graph"] == before
    build.write_outputs(root, build.build_root(root))
    assert doc(app, "/api/thread/graph")["behind"] is None


def test_a_stale_generated_file_the_build_would_remove_is_behind(tmp_path):
    root = make("general", tmp_path / "r")
    build.write_outputs(root, build.build_root(root))
    (root / "thread" / "dossiers" / "seg.gone.md").write_text("old\n", encoding="utf-8", newline="\n")
    app = app_for(root)
    assert doc(app, "/api/thread/graph")["behind"]["outputs"] == ["thread/dossiers/seg.gone.md"]


def test_the_behind_note_is_a_content_comparison_not_file_times(tmp_path):
    """Checking out or touching a file changes its time, not what a build would write; only the latter makes the thread behind."""
    import os
    root = make("general", tmp_path / "r")
    build.write_outputs(root, build.build_root(root))
    rec = root / "thread" / "records" / "seg.pelvis.yaml"
    st = (root / "thread" / "graph.json").stat()
    os.utime(rec, ns=(st.st_atime_ns, st.st_mtime_ns + 10**10))  # the input is now 10 s newer than graph.json
    assert doc(app_for(root), "/api/thread/graph")["behind"] is None


# ---- the record

@pytest.mark.parametrize("rid", ["seg.upper_arm", "part.arm.upper_member", "work.upper-arm-characterization", "lc.fall-hand-arm-backward"])
def test_a_real_record_carries_its_derived_authored_and_dossier_text(real, real_build, rid):
    got = doc(real, "/api/thread/record/" + quote(rid, safe=""))
    rel = real_build.store.files[rid]
    assert got["id"] == rid and got["file"] == rel and got["kind"] == real_build.recs[rid]["kind"] and got["status"] == real_build.recs[rid]["status"]
    assert got["authored"] == (REPO / rel).read_bytes().decode("utf-8")
    assert got["derived"] == json.loads((REPO / "thread" / "derived" / f"{rid}.json").read_bytes()) and got["derived_source"] == "file"
    assert got["derived"]["generated_by"]
    assert got["dossier"] == (REPO / "thread" / "dossiers" / f"{rid}.md").read_bytes().decode("utf-8") and got["dossier_source"] == "file"
    assert got["derived_file"] == f"thread/derived/{rid}.json" and got["dossier_file"] == f"thread/dossiers/{rid}.md"
    assert got["behind"] is None
    assert ("stamps" in got) is (got["kind"] == "work_item")


def test_every_real_record_answers(real, real_build):
    for rid in sorted(real_build.store.records):
        assert get(real, "/api/thread/record/" + quote(rid, safe="")).status == 200, rid


def test_a_work_items_stamps_are_newest_first_with_the_baseline_and_pins_marked(tmp_path):
    root = make("general", tmp_path / "r")
    b = build.build_root(root)
    w = "work.hip-fea"
    base = b.work[w]["stamp"]
    later = "29991231-2359"  # a pinned stamp written after the fixture's, so the item has two
    build.write_stamp(root, b, w, stamp=later, note="a later stamp", pinned=True, by="fixture")
    app = app_for(root)
    got = doc(app, f"/api/thread/record/{w}")
    names = [s["stamp"] for s in got["stamps"]]
    assert names == sorted([base, later], reverse=True)
    assert [s["baseline"] for s in got["stamps"]] == [True, False]
    top = got["stamps"][0]
    on_disk = json.loads((root / "thread" / "stamps" / w / f"{later}.json").read_text(encoding="utf-8"))
    assert top["pinned"] is True and top["note"] == "a later stamp" and top["by"] == "fixture" and top["file"] == f"thread/stamps/{w}/{later}.json"
    assert top["consumes"] == [{"address": c["address"], "hash": c["hash"]} for c in on_disk["consumes"]]
    assert top["time"] == "2999-12-31T23:59"
    assert doc(app, "/api/thread/record/work.pelvis-cad")["stamps"] == []


def test_the_stamp_time_comes_from_the_stamp_id():
    assert threadview.stamp_time("20261130-1340") == "2026-11-30T13:40"
    assert threadview.stamp_time("20261130-1340-b") is None
    assert threadview.stamp_time("first") is None


@pytest.mark.parametrize("target", ["/api/thread/record/seg.no-such", "/api/thread/record/", "/api/thread/record/..%2F..%2FCONVENTIONS.md",
                                    "/api/thread/record/seg.upper_arm/extra", "/api/thread/why/work.no-such", "/api/thread/why/"])
def test_an_unknown_id_answers_404(real, target):
    assert get(real, target).status == 404


def test_why_of_a_record_that_is_not_a_work_item_answers_400(real):
    r = get(real, "/api/thread/why/seg.upper_arm")
    assert r.status == 400 and "not a work item" in r.json()["error"]


# ---- status

def status_header(text):
    m = re.search(r"^(\d+) records \| (\d+) work items \| rework (\d+) \| errors (\d+) \| warnings (\d+)$", text, re.M)
    return dict(zip(("records", "work_items", "rework", "errors", "warnings"), map(int, m.groups())))


def check_status(got, b, status_md):
    assert got["summary"] == status_header(status_md)
    by_kind = {}
    for r in b.recs.values():
        by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
    assert got["by_kind"] == by_kind
    rework = sorted(i for i, w in b.work.items() if w["status"] in ("stale", "drifted", "unknown"))
    assert [r["id"] for r in got["rework"]] == rework
    for r in got["rework"]:
        w = b.work[r["id"]]
        assert r["status"] == w["status"] and r["stamp"] == w["stamp"] and r["pinned"] == w["pinned"] and r["moved"] == json.loads(json.dumps(w["moved"]))
        assert f"### {r['id']}: {r['status']}" in status_md
    assert got["budgets"] == json.loads(json.dumps(b.budgets))
    unsourced = sorted(i for i, s in b.sourcing.items() if s["sourcing"] == "unsourced")
    assert [u["id"] for u in got["unsourced"]] == unsourced
    for u in got["unsourced"]:
        assert [c["id"] for c in u["consumers"]] == b.docs[u["id"]]["consumed_by"]
        assert all(c["status"] == b.recs[c["id"]]["status"] and c["work_status"] == b.work[c["id"]]["status"] for c in u["consumers"])
    assert got["proposed"] == [{"id": i, "kind": r["kind"]} for i, r in sorted(b.recs.items()) if r["status"] == "proposed"]
    assert got["problems"] == [i.to_dict() for i in sorted(b.issues, key=lambda i: (i.level, i.code, i.ids, i.message))]
    for p in got["problems"]:
        assert f"- {p['level']} {p['code']}: {p['message']}" in status_md


def test_status_is_structured_from_the_build_and_agrees_with_status_md_on_the_real_store(real, real_build):
    got = doc(real, "/api/thread/status")
    check_status(got, real_build, (REPO / "thread" / "STATUS.md").read_text(encoding="utf-8"))
    assert got["behind"] is None


def test_status_agrees_with_status_md_on_each_fixture(built):
    got = doc(app_for(built), "/api/thread/status")
    b = build.build_root(built)
    check_status(got, b, (built / "thread" / "STATUS.md").read_text(encoding="utf-8"))
    if built.parent.name.startswith("general"):
        assert {r["status"] for r in got["rework"]} == {"stale", "drifted", "unknown"}
    if built.parent.name.startswith("sources"):
        assert got["unsourced"] and got["problems"]


def test_status_of_a_thread_with_errors_lists_them_and_nothing_derived(tmp_path):
    root = make("general", tmp_path / "r")
    p = root / "thread" / "records" / "seg.pelvis.yaml"
    p.write_text(p.read_text(encoding="utf-8") + "no_such_field: 1\n", encoding="utf-8", newline="\n")
    b = build.build_root(root)
    assert b.errors
    got = doc(app_for(root), "/api/thread/status")
    assert got["summary"]["errors"] == len(b.errors) and got["rework"] == [] and got["budgets"] is None
    assert [x for x in got["problems"] if x["level"] == "error"] == [i.to_dict() for i in sorted(b.errors, key=lambda i: (i.level, i.code, i.ids, i.message))]
    assert got["behind"]["message"] == BEHIND
    assert got["rework_count"]["errors"] == len(b.errors) and got["rework_count"]["work"] == 0 and got["rework_count"]["over"] == 0  # T11: nothing derived


# ---- why

def test_why_equals_fy_thread_why_json_for_every_real_work_item(real, real_build):
    works = sorted(i for i, r in real_build.recs.items() if r["kind"] == "work_item")
    assert works
    for w in works:
        got = doc(real, "/api/thread/why/" + quote(w, safe=""))
        assert got["why"] == cli_json(REPO, "why", w), w


def test_why_equals_fy_thread_why_json_on_each_fixture(built):
    app = app_for(built)
    b = build.build_root(built)
    works = sorted(i for i, r in b.recs.items() if r["kind"] == "work_item")
    for w in works:
        assert doc(app, f"/api/thread/why/{w}")["why"] == cli_json(built, "why", w), w


def test_why_on_a_thread_with_errors_answers_409_with_them(tmp_path):
    root = make("general", tmp_path / "r")
    p = root / "thread" / "records" / "seg.pelvis.yaml"
    p.write_text(p.read_text(encoding="utf-8") + "no_such_field: 1\n", encoding="utf-8", newline="\n")
    r = get(app_for(root), "/api/thread/why/work.hip-fea")
    assert r.status == 409 and r.json()["errors"] and r.json()["behind"]["message"] == BEHIND


# ---- the routes as a whole

def test_a_root_without_a_thread_answers_404_on_every_thread_route(tmp_path):
    app = app_for(tmp_path)
    for t in (*ROUTES, "/api/thread/record/seg.pelvis", "/api/thread/why/work.x"):
        r = get(app, t)
        assert r.status == 404 and "no thread/" in r.json()["error"], t


def test_the_thread_routes_are_get_only(real):
    for t in (*ROUTES, "/api/thread/record/seg.upper_arm", "/api/thread/why/work.upper-arm-characterization"):
        assert real.handle("POST", t, {**HOST, "X-Roadmap-Token": "t"}).status == 405, t


def test_the_answers_are_stable_byte_for_byte(real):
    for t in (*ROUTES, "/api/thread/record/work.upper-arm-characterization", "/api/thread/why/work.upper-arm-characterization"):
        assert get(real, t).body == get(real, t).body, t


def fingerprint(root):
    return {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(root.rglob("*")) if p.is_file()}


def test_the_thread_routes_leave_the_root_byte_identical(tmp_path):
    root = make("general", tmp_path / "r")
    build.write_outputs(root, build.build_root(root))
    before = fingerprint(root)
    app = app_for(root)
    b = build.build_root(root)
    targets = list(ROUTES)
    for rid in sorted(b.store.records):
        targets += [f"/api/thread/record/{rid}", f"/api/thread/why/{rid}"]
    targets += ["/api/thread/record/..%2F..%2Fx", "/api/thread/why/%00", "/api/thread/nope", "/api/thread/record"]
    for t in targets:
        assert get(app, t).status in (200, 400, 404), t
    assert fingerprint(root) == before
