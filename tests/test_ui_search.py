"""
Thread viewer brief 1, T6, gate G-A9: search. The cold index build takes at most 5 s on the real repo; the p95 query time over the fixed list
of 50 queries below (ids, paths, words) is at most 150 ms; for every id in the list the first result is that id's own page. `memo 76` and
`memo76` both find the memo. Groups come ids first; generated files rank below authored ones; the group and directory filters narrow.

Times are measured warm (after the cold build), on whatever machine runs the test, and printed. In the suite the test asserts three times
each gate (Amendment 1, AF2: a timing test failing under machine load says nothing about the app); the gate itself is measured standalone
at each checkpoint, with no other test running, from the line this test prints:
    python -m pytest tests/test_ui_search.py -s -p no:xdist -k query_times
"""
import time

import pytest
from rmhelp import REPO
from test_ui_harness import SUITE_FACTOR

from ui import peek, search, server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}
COLD_GATE_S = 5.0  # the brief's G-A9
P95_GATE_MS = 150.0  # the brief's G-A9
COLD_MAX_S = SUITE_FACTOR * COLD_GATE_S  # 15 s in the suite
P95_MAX_MS = SUITE_FACTOR * P95_GATE_MS  # 450 ms in the suite

# The fixed list (committed with the test, as the brief asks). Ids first: the first result of each must be that id's own page.
QUERY_IDS = ["rm.v1-thread-viewer", "rm.v1-thread-viewer-api", "rm.v1-upper-arm-char-file", "adr-0045", "adr-0008", "adr-0037", "seg.upper_arm",
             "seg.thigh", "jnt.elbow", "jnt.hip", "part.arm.upper_member", "lc.fall-hand-arm", "lc.fall-shoulder-lateral",
             "work.upper-arm-characterization", "work.upper-arm-cad", "memo76", "memo1b", "memo61", "check.mjcf.mirror", "check.thread.coverage",
             "segment-characterization/1", "thread-record/2"]
QUERY_PATHS = ["CONVENTIONS.md", "tools/ui/server.py", "data/characterization/upper_arm.json", "cad/sidecars/part.arm.upper_member.json",
               "thread/STATUS.md", "docs/STATE.md", "params/snapshot.csv", "sim/models", "roadmap/README.md", "upper_arm_R_sections.csv"]
QUERY_WORDS = ["memo 76", "elbow", "hinge axis", "fall arc", "mass budget", "clearance", "token_re", "stamp", "drifted", "characterization",
               "shoulder room", "Camargo", "joint_polarity", "pre_processor", "sidecar", "rework queue", "gimbal bypass", "walk_treadmill"]
QUERIES = QUERY_IDS + QUERY_PATHS + QUERY_WORDS


@pytest.fixture(scope="module")
def warm():
    app = server.App(REPO, port=PORT, token="t", opener=lambda p: None)
    t = time.perf_counter()
    app.search.get()
    cold = time.perf_counter() - t
    return app, cold


def test_the_suite_asserts_three_times_the_gates():
    assert SUITE_FACTOR == 3 and (COLD_MAX_S, P95_MAX_MS) == (15.0, 450.0)


def test_the_list_is_fifty_queries():
    assert len(QUERIES) == 50 and len(set(QUERIES)) == 50


def test_the_cold_build_and_the_query_times(warm):
    app, cold = warm
    times = []
    for q in QUERIES:
        t = time.perf_counter()
        r = app.handle("GET", "/api/ui/search?q=" + q.replace(" ", "+").replace("/", "%2F"), HOST)
        times.append((time.perf_counter() - t) * 1000)
        assert r.status == 200, q
    times.sort()
    p95 = times[int(round(0.95 * (len(times) - 1)))]
    print(f"G-A9: cold build {cold:.2f} s (index included; gate {COLD_GATE_S:g} s), p95 {p95:.1f} ms (gate {P95_GATE_MS:g} ms), max {times[-1]:.1f} ms, "
          f"median {times[len(times) // 2]:.1f} ms over {len(times)} queries; the suite asserts {SUITE_FACTOR} times each gate")
    assert cold <= COLD_MAX_S
    assert p95 <= P95_MAX_MS


def test_every_id_in_the_list_finds_its_own_page_first(warm):
    app, _ = warm
    for q in QUERY_IDS:
        res = app.handle("GET", "/api/ui/search?q=" + q.replace("/", "%2F"), HOST).json()
        first = res["groups"][0]["results"][0]
        assert res["groups"][0]["name"] == "id" and first["id"] == q, (q, first)
        assert first["href"] == app.peeks.peek(q)["href"], q


def test_a_record_id_finds_its_record_page(warm):
    """Memo 79 finding 9: a thread record's own page is the record page (T10), not its dossier's file page."""
    app, _ = warm
    for q in ("seg.upper_arm", "work.upper-arm-characterization", "lc.fall-hand-arm"):
        first = app.search.get().query(q)["groups"][0]["results"][0]
        assert first["id"] == q and first["href"] == "#/thread/" + q, (q, first["href"])


def test_memo_76_and_memo76_both_find_the_memo(warm):
    app, _ = warm
    for q in ("memo 76", "memo76", "Memo 76"):
        first = app.search.get().query(q)["groups"][0]["results"][0]
        assert first["id"] == "memo76" and first["href"] == "#/library/memo/76", q  # T14: its library page


def test_groups_come_ids_first_and_in_the_briefs_order(warm):
    app, _ = warm
    order = [g["name"] for g in app.search.get().query("elbow")["groups"]]
    assert order == [g for g in search.GROUPS if g in order] and "text" in order and "records" in order
    seg = app.search.get().query("upper_arm")
    assert seg["groups"][0]["name"] == "id" and seg["groups"][0]["results"][0]["id"] == "seg.upper_arm"  # the kind-prefixed id


def test_generated_files_rank_below_authored_ones(warm):
    app, _ = warm
    for q, top in (("upper_arm", None), ("hinge", None), ("upper_arm", "thread"), ("elbow", "data")):
        res = app.search.get().query(q, group="text", top=top)["groups"][0]["results"]
        ranks = [search.KIND_RANK[r["file_kind"]] for r in res]
        assert ranks == sorted(ranks), (q, top)
        if top:
            assert 2 in ranks and min(ranks) < 2, (q, top, ranks)  # both kinds present, the generated ones last


def test_the_filters_narrow(warm):
    app, _ = warm
    only = app.search.get().query("toe", group="decisions")
    assert [g["name"] for g in only["groups"]] == ["decisions"] and any(r["id"] == "adr-0001" for r in only["groups"][0]["results"])
    in_dir = app.search.get().query("elbow", group="text", top="decisions")["groups"][0]["results"]
    assert in_dir and all(r["id"].startswith("decisions/") for r in in_dir)
    assert app.handle("GET", "/api/ui/search?q=x&group=nope", HOST).status == 400


def test_a_text_hit_carries_its_line_and_snippet(warm):
    app, _ = warm
    res = app.search.get().query("gimbal bypass", group="text")["groups"][0]["results"]
    p = res[0]["id"]
    lines = (REPO / p).read_text(encoding="utf-8").splitlines()
    for ln in res[0]["lines"]:  # a query's words all appear in the line, in any order (not a phrase)
        assert all(w in lines[ln["line"] - 1].lower() for w in ("gimbal", "bypass")) and "gimbal" in ln["text"].lower()


def test_the_answer_is_deterministic(warm):
    app, _ = warm
    a = app.handle("GET", "/api/ui/search?q=fall+arc", HOST).body
    b = app.handle("GET", "/api/ui/search?q=fall+arc", HOST).body
    assert a == b
