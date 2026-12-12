"""
Thread viewer brief 1, T12: impact and what-if (POST /api/thread/impact in tools/ui/server.py and threadview.impact_doc; #/impact in
tools/ui/static/app.js), with Amendment 2's "show on graph".

Gate G-B6:
- for 10 committed addresses and 5 committed edits on the `general` and `sources` fixtures and on the real store, the response equals
  `fy thread impact --json` field for field;
- the root is byte-identical after every request, the thread-sources brief's G5 case included (`lc.src-adr#/evidence=[]` with
  `work.a-src-adr` stamped);
- a second request while one runs answers 429, and a request past 30 s answers 504 (the limit is the App's, shortened here).

Run from the repo root:
    python -m pytest tests/test_ui_impact.py
"""
import hashlib
import json
import subprocess
import threading
import time

import pytest
from rmhelp import REPO
from test_ui_graph import JS, app_for, app_page, make
from thread_help import restamped

from thread import cli
from thread import fixture as tfixture
from ui import server, threadview

HOST = {"Host": "127.0.0.1:8765", "X-Roadmap-Token": "t", "Origin": "http://127.0.0.1:8765"}

# The committed cases: ten addresses and five edits per store. An address need not resolve (impact parses it); every edit is valid.
CASES = {
    "real": (["snapshot#/upper_arm_right_length", "snapshot#/forearm_right_mass", "seg.upper_arm#/purpose", "thread/derived/seg.upper_arm.json#/houses",
              "lc.fall-hand-arm#/source/energy_j", "data/envelope/upper_arm_R.yaml#/envelope", "checks/joint_polarity.yaml#/joints/elbow_right",
              "part.arm.upper_member#/housed_in", "cad/sidecars/part.arm.upper_member.json#/mass_properties/mass_kg", "data/falls/room.json#/height"],
             ["snapshot#/upper_arm_right_length=0.3", "lc.fall-hand-arm#/source/energy_j=500", "seg.upper_arm#/purpose=a new purpose",
              "part.arm.upper_member#/housed_in=seg.forearm", "snapshot#/forearm_right_mass=1.0"]),
    "general": (["part.ankle.drive#/mass/kg", "part.hip.m2#/mass", "part.torso.battery#/mass", "snapshot#/hip_flexion", "snapshot#/pelvis_length",
                 "snapshot#/pelvis_mass", "thread/derived/jnt.hip.json#/acted_on_by", "thread/derived/seg.pelvis.json#/houses",
                 "thread/derived/seg.shank.json#/budgets/mass", "seg.thigh#/purpose"],
                ["snapshot#/pelvis_mass=12.5", "part.hip.m2#/housed_in=seg.pelvis", "part.ankle.drive#/mass/kg=0.9", "snapshot#/hip_flexion=100",
                 "part.torso.battery#/mass/kg=3"]),
    "sources": (["lc.fall-sample#/source/energy_j", "lc.src-adr#/source", "lc.src-adr#/evidence", "lc.src-mixed#/source", "lc.src-none#/source",
                 "lc.src-row#/source", "lc.src-test#/source", "snapshot#/pelvis_mass", "thread/derived/lc.src-none.json#/sourcing", "lc.src-post#/source"],
                ["lc.src-adr#/evidence=[]", "lc.fall-sample#/source/energy_j=600", "snapshot#/pelvis_mass=11", "lc.src-none#/purpose=changed",
                 "lc.src-mixed#/evidence=[]"]),
}


def cli_json(root, *args):
    out = []
    assert cli.main(["impact", *args, "--json", "--root", str(root)], say=out.append) == 0, out
    return json.loads("\n".join(out))


def post(app, body):
    r = app.handle("POST", "/api/thread/impact", HOST, json.dumps(body).encode("utf-8"))
    return r.status, json.loads(r.body)


def fingerprint(root, real=False):
    """Every file's hash; on the real store the thread's inputs and outputs and the snapshot, with git's view of the tree."""
    if real:
        files = [p for d in ("thread", "params", "decisions", "cad") for p in (root / d).rglob("*") if p.is_file()]
        git = subprocess.run(["git", "status", "--porcelain"], cwd=root, capture_output=True, text=True).stdout
    else:
        files, git = [p for p in root.rglob("*") if p.is_file()], ""
    return git, {p.relative_to(root).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(files)}


def store(name, tmp_path):
    if name == "real":
        return REPO
    root = make(name, tmp_path / "r")
    if name == "sources":
        assert cli.main(["stamp", "work.a-src-adr", "--by", "t", "--root", str(root)], say=lambda s: None) == 0  # G5's set-up
    return root


@pytest.mark.parametrize("name", ["real", "general", "sources"])
def test_g_b6_the_response_is_fy_thread_impacts_and_nothing_is_written(name, tmp_path):
    root = store(name, tmp_path)
    app = server.App(root, port=8765, token="t", opener=lambda p: None)
    addresses, edits = CASES[name]
    before = fingerprint(root, real=name == "real")
    for i, a in enumerate(addresses):  # the first five carry an edit each: impact and what-if in one request, as one command
        body, args = {"address": a}, [a]
        if i < len(edits):
            body["edits"], args = [edits[i]], [a, "--edit", edits[i]]
        status, got = post(app, body)
        want = cli_json(root, *args)
        assert status == 200, (a, got)
        assert {k: got[k] for k in want} == want, a
        if "whatif" in want:
            assert got["graph"]["edits"] == [edits[i]] and got["graph"]["status_changes"] == want["whatif"]["status_changes"]
        assert fingerprint(root, real=name == "real") == before, (name, a)
    if name == "sources":  # G5: the edit that strips the stamped case's evidence reports the new warning
        _, got = post(app, {"edits": ["lc.src-adr#/evidence=[]"]})
        assert any(w["code"] == "unsourced-consumption" and "work.a-src-adr" in w["message"] for w in got["whatif"]["warnings"])
        assert got["whatif"]["status_changes"] == {}
        assert fingerprint(root) == before


def test_the_moved_addresses_for_the_graph_are_the_builds_after_the_edit(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    _, got = post(app_for(REPO), {"edits": ["snapshot#/upper_arm_right_length=0.3"]})
    assert got["graph"]["moved"] == {"work.upper-arm-cad": ["snapshot#/upper_arm_right_length"], "work.upper-arm-characterization": ["snapshot#/upper_arm_right_length"]}


def test_bad_requests_answer_400_with_the_librarys_words():
    app = app_for(REPO)
    for body, word in (({}, "give an address"), ({"edits": ["nope"]}, "an edit is <address>=<YAML value>"), ({"address": "no hash here"}, ""),
                       ({"edits": "x=1"}, "a list"), ({"address": 3}, "a string")):
        status, got = post(app, body)
        assert status == 400 and word in got["error"], (body, got)
    assert app.handle("POST", "/api/thread/impact", HOST, b"{not json").status == 400
    assert app.handle("GET", "/api/thread/impact", HOST).status == 405
    assert app.handle("POST", "/api/thread/impact", {**HOST, "X-Roadmap-Token": "wrong"}, b"{}").status == 403


def test_one_request_at_a_time_and_a_time_limit(monkeypatch):
    app = app_for(REPO)
    assert app.impact_timeout_s == 30.0
    assert app._impact_lock.acquire(blocking=False)  # a request is running
    try:
        status, got = post(app, {"address": "snapshot#/pelvis_mass"})
        assert status == 429 and "running" in got["error"]
    finally:
        app._impact_lock.release()
    gate = threading.Event()
    monkeypatch.setattr(threadview, "impact_doc", lambda *a, **k: (gate.wait(5), {})[1])
    app.impact_timeout_s = 0.2
    t0 = time.monotonic()
    status, got = post(app, {"address": "snapshot#/pelvis_mass"})
    assert status == 504 and "longer than 0.2 s" in got["error"] and time.monotonic() - t0 < 2
    assert post(app, {"address": "snapshot#/pelvis_mass"})[0] == 429  # the slow one still holds the slot
    gate.set()
    for _ in range(100):
        if not app._impact_lock.locked():
            break
        time.sleep(0.02)
    assert post(app, {"address": "snapshot#/pelvis_mass"})[0] == 200


def test_the_server_reads_a_post_body_and_refuses_a_large_one():
    import urllib.request
    app = app_for(REPO)
    srv = server.make_server(app, 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    try:
        url = f"http://127.0.0.1:{app.port}/api/thread/impact"
        hdr = {"Host": f"127.0.0.1:{app.port}", "Origin": f"http://127.0.0.1:{app.port}", "X-Roadmap-Token": "t", "Content-Type": "application/json"}
        with urllib.request.urlopen(urllib.request.Request(url, data=json.dumps({"address": "snapshot#/upper_arm_right_length"}).encode(), headers=hdr)) as r:
            assert json.loads(r.read())["impact"]["work"] == ["work.upper-arm-cad", "work.upper-arm-characterization"]
        try:
            urllib.request.urlopen(urllib.request.Request(url, data=b"x" * (server.BODY_MAX + 1), headers=hdr))
            raise AssertionError("a body over BODY_MAX was read")
        except urllib.error.HTTPError as e:
            assert e.code == 413
    finally:
        srv.shutdown()
        srv.server_close()


def test_the_page_shows_the_answer_and_hands_the_what_if_to_the_graph(tmp_path, monkeypatch):
    restamped(monkeypatch)  # the real thread with its stale work items restamped in memory (memo 111)
    r = app_page(tmp_path, app_for(REPO), ["/api/ui/index", "/api/thread/status", "/api/thread/graph", "/api/thread/scene",
                                           ("POST /api/thread/impact", json.dumps({"address": "snapshot#/upper_arm_right_length",
                                                                                   "edits": ["snapshot#/upper_arm_right_length=0.3"]}).encode())], JS + r"""
await sleep(400);
extra.text = $(".sec-impact").textContent;
extra.work = $$(".sec-impact section:first-of-type a[href$='/why']").length;
extra.changes = $$(".sec-impact .pill").length;
click($(".showgraph")); await sleep(300);
extra.hash = location.hash;
extra.stored = JSON.parse(sessionStorage.getItem("freyja.whatif"));
extra.banner = $(".gbanner.whatif") ? $(".gbanner.whatif").textContent : null;
""", start="#/impact?a=" + "snapshot%23%2Fupper_arm_right_length" + "&edit=" + "snapshot%23%2Fupper_arm_right_length%3D0.3")
    assert r["fails"] == [], r["fails"]
    assert "Nothing is written." in r["text"] and "Work status changes 2" in r["text"] and "Show on graph" in r["text"]
    assert r["work"] == 2 and r["changes"] >= 4
    assert r["hash"] == "#/thread?view=orrery&whatif=1" and r["stored"]["moved"]["work.upper-arm-cad"] == ["snapshot#/upper_arm_right_length"]
    assert r["banner"] and r["banner"].startswith("what-if, nothing written")
