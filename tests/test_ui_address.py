"""
Thread viewer brief 1, T3: addresses and peeks (tools/ui/threadview.py, tools/ui/ids.py, tools/ui/peek.py). Every address resolves through
tools/thread's own resolver (Build.resolve, address_hash, why_unresolved: the ones `fy thread` uses), on a store and build cached on the
thread inputs. A peek is the hover preview of any id: kind, title or purpose, status and up to three facts, with the page it opens.

Gate: G-A6 (every address in every real record's consumes, every stamp and every sidecar's consumes resolves through the app to the hash
the thread build computes; an address that does not resolve returns the resolver's reason).

Run from the repo root:
    python -m pytest tests/test_ui_address.py
"""
import json
import re
import subprocess
from urllib.parse import quote

import pytest
from rmhelp import REPO

from thread import addr, build
from thread import fixture as tfixture
from ui import ids, server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}


@pytest.fixture(scope="module")
def real():
    return server.App(REPO, port=PORT, token="t", opener=lambda p: None)


@pytest.fixture(scope="module")
def real_build():
    return build.build_root(REPO)


def get(app, target):
    return app.handle("GET", target, HOST)


def address(app, a):
    return get(app, "/api/ui/address?a=" + quote(a, safe="")).json()


def peek(app, x):
    return get(app, "/api/ui/peek?id=" + quote(x, safe="")).json()


def committed_addresses():
    out = set()
    for p in sorted((REPO / "thread" / "records").glob("*.yaml")):
        import yaml
        doc = yaml.safe_load(p.read_text(encoding="utf-8"))
        out.update(c for c in doc.get("consumes") or [] if isinstance(c, str))
    for p in sorted((REPO / "thread" / "stamps").rglob("*.json")):
        out.update(c["address"] for c in json.loads(p.read_text(encoding="utf-8"))["consumes"])
    for p in sorted((REPO / "cad" / "sidecars").glob("*.json")):
        doc = json.loads(p.read_text(encoding="utf-8"))
        out.update(c["address"] for c in doc.get("consumes") or [])
        out.update(x["address"] for x in doc.get("parameters") or [] if x.get("address"))
    return sorted(out)


# ---- G-A6

def test_every_committed_address_resolves_through_the_app_to_the_thread_builds_hash(real, real_build):
    addrs = committed_addresses()
    assert len(addrs) > 100
    mismatches = []
    for a in addrs:
        got = address(real, a)
        want = real_build.address_hash(a)
        if got.get("hash") != want or got["resolves"] is not (want is not None):
            mismatches.append((a, got.get("hash"), want))
    assert mismatches == [], mismatches[:5]
    print(f"G-A6: {len(addrs)} addresses, {len(mismatches)} mismatches")


def test_an_address_that_does_not_resolve_returns_the_resolvers_reason(real, real_build):
    for a in ("snapshot#/no_such_key", "data/envelope/upper_arm_R_sections.csv#/999.0/hw_lat_mm", "seg.no-such#/purpose", "not an address"):
        got = address(real, a)
        assert got["resolves"] is False and "hash" not in got
        assert got["reason"] == (real_build.why_unresolved(a) if "#" in a else f"not an address (expected <source>#<JSON pointer>): {a!r}"), a


def test_the_file_an_address_lives_in_and_its_pointer(real, real_build):
    a = address(real, "snapshot#/upper_arm_right_length")
    assert a["file"] == "params/snapshot.csv" and a["pointer"] == "/upper_arm_right_length" and a["value"] == real_build.resolve("snapshot#/upper_arm_right_length")[1]
    a = address(real, "seg.upper_arm#/purpose")
    assert a["file"] == "thread/records/seg.upper_arm.yaml" and a["source"] == "seg.upper_arm"
    a = address(real, "thread/derived/jnt.elbow.json#/hinge_axes/elbow_right")
    assert a["file"] == "thread/derived/jnt.elbow.json" and a["in_memory"] is True and a["value"]["clinical_factor"] in (1, -1)
    a = address(real, "data/characterization/upper_arm.json#/schema")
    assert a["file"] == "data/characterization/upper_arm.json" and a["value"] == "segment-characterization/1" and a["in_memory"] is False
    assert a["hash"] == addr.hash_value("segment-characterization/1")


def test_the_app_and_the_cli_agree_on_a_fixture(tmp_path):
    root = tmp_path / "fx"
    tfixture.generate(root, 2)
    app = server.App(root, port=PORT, token="t")
    b = build.build_root(root)
    recs = [r for r in b.recs.values() if r["kind"] == "work_item"]
    assert recs
    n = 0
    for r in recs:
        for a in r["consumes"]:
            got = address(app, a)
            assert got.get("hash") == b.address_hash(a) and got["resolves"] is (b.address_hash(a) is not None), a
            n += got["resolves"]
    assert n > 0


def test_the_cache_follows_an_edit_to_a_record(tmp_path):
    root = tmp_path / "fx"
    tfixture.generate(root, 1)
    app = server.App(root, port=PORT, token="t")
    assert app.thread.fresh_s == 0.5
    app.thread.fresh_s = 0  # this test edits between requests; within 0.5 s of a check the cached build is reused
    rid = sorted(p.stem for p in (root / "thread" / "records").glob("seg.*.yaml"))[0]
    a = f"{rid}#/purpose"
    first = address(app, a)["value"]
    p = root / "thread" / "records" / f"{rid}.yaml"
    p.write_text(p.read_text(encoding="utf-8").replace(first, "a new purpose"), encoding="utf-8", newline="\n")
    assert address(app, a)["value"] == "a new purpose"


# ---- ids and peeks

def test_the_id_grammar_and_its_token_rule():
    found = [m["id"] for m in ids.find("rm.v1-thread-viewer, adr-0045 and seg.upper_arm. lc.fall-hand-arm-backward; memo76 (memo1b) check.mjcf.mirror "
                                      "run.20261028-1653-hold_pose x-rm.no seg.upper_arm.yaml part.arm.upper_member#/mass")]
    assert found == ["rm.v1-thread-viewer", "adr-0045", "seg.upper_arm", "lc.fall-hand-arm-backward", "memo76", "memo1b", "check.mjcf.mirror",
                     "run.20261028-1653-hold_pose", "part.arm.upper_member"]
    assert ids.kind_of("rm.x") == "node" and ids.kind_of("adr-0001") == "decision" and ids.kind_of("work.x") == "record" and ids.kind_of("memo7") == "memo"
    assert ids.kind_of("hello") is None and ids.kind_of("seg.x.yaml") is None


def test_the_known_ids_cover_every_node_record_decision_and_memo(real, real_build):
    known = get(real, "/api/ui/index").json()["ids"]
    nodes = {p.stem for p in (REPO / "roadmap" / "nodes").glob("*.md")}
    tracked = subprocess.run(["git", "ls-files", "docs/memos"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    memos = {m.group(1) for p in tracked for m in [re.fullmatch(r"docs/memos/(memo[0-9]+[a-z]?)(?:-[^/]*)?\.md", p)] if m}  # tracked memo files only, as the app
    assert {k for k, v in known.items() if v == "node"} == nodes
    assert {k for k, v in known.items() if v == "record"} == set(real_build.store.records)
    assert {k for k, v in known.items() if v == "decision"} == {d["id"] for d in real_build.store.decisions}
    assert {k for k, v in known.items() if v == "memo"} == memos and "memo76" in memos and "memo1b" in memos
    assert {"check.mjcf.mirror", "check.thread.coverage"} <= {k for k, v in known.items() if v == "check"}


@pytest.mark.parametrize("query,kind,href", [
    ("rm.v1-thread-viewer-api", "node", "/roadmap/#/node/rm.v1-thread-viewer-api"),
    ("adr-0045", "decision", None),
    ("seg.upper_arm", "record", "#/files/thread%2Fdossiers%2Fseg.upper_arm.md"),
    ("work.upper-arm-characterization", "record", None),
    ("memo76", "memo", "#/files/docs%2Fmemos%2Fmemo76-upper-arm-characterization-file.md"),
    ("docs/briefs/architecture/thread-viewer-brief1.md", "brief", None),
    ("segment-characterization/1", "schema", "#/files/docs%2Fschemas%2Fsegment-characterization-1.schema.json"),
    ("check.mjcf.mirror", "check", None),
    ("CONVENTIONS.md", "path", "#/files/CONVENTIONS.md"),
    ("tools/ui", "dir", "#/files/tools%2Fui"),
    ("snapshot#/upper_arm_right_length", "address", "#/address/snapshot%23%2Fupper_arm_right_length"),
])
def test_a_peek_for_every_kind(real, query, kind, href):
    p = peek(real, query)
    assert p["found"] is True and p["kind"] == kind and p["id"] == query, p
    assert isinstance(p["title"], str) and p["title"] and len(p["facts"]) <= 3, p
    assert all(isinstance(f, list) and len(f) == 2 for f in p["facts"])
    if href:
        assert p["href"] == href, p


def test_peek_facts_come_from_the_libraries(real, real_build):
    rm = real.roadmap.backend.snapshot().rm
    p = peek(real, "rm.v1-thread-viewer-api")
    assert p["title"] == rm.nodes["rm.v1-thread-viewer-api"].title and p["status"] == rm.status("rm.v1-thread-viewer-api")
    p = peek(real, "work.upper-arm-characterization")
    assert p["status"] == real_build.recs["work.upper-arm-characterization"]["status"]
    assert ["work status", real_build.work["work.upper-arm-characterization"]["status"]] in p["facts"]
    p = peek(real, "adr-0045")
    d = next(d for d in real_build.store.decisions if d["id"] == "adr-0045")
    assert p["status"] == d["status"] and p["href"] == "#/files/" + quote(d["path"], safe="")
    p = peek(real, "snapshot#/upper_arm_right_length")
    assert ["hash", real_build.address_hash("snapshot#/upper_arm_right_length")] in p["facts"]


def test_a_name_that_names_nothing_has_a_not_found_peek(real):
    for q in ("rm.no-such-node", "adr-9999", "seg.no_such", "memo999", "no/such/path.md", "snapshot#/no_such_key"):
        p = peek(real, q)
        assert p["found"] is False and p["id"] == q, p
    assert peek(real, "rm.no-such-node")["kind"] == "node"


def test_the_open_flag_resolves_through_the_peek(real):
    assert server.start_url(REPO, 8765, open_query="seg.upper_arm") == "http://127.0.0.1:8765/#/files/thread%2Fdossiers%2Fseg.upper_arm.md"
    assert server.start_url(REPO, 8765, open_query="rm.v1-thread-viewer") == "http://127.0.0.1:8765/roadmap/#/node/rm.v1-thread-viewer"
    assert server.start_url(REPO, 8765, open_query="zzz no such") == "http://127.0.0.1:8765/#/search?q=zzz%20no%20such"
