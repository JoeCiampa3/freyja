"""
Thread viewer brief 1, T7, gate G-A10: every number on the home digest equals what Python computes from docs/STATE.md, tools/roadmap
(counts, frontier, active, problems) and tools/thread (rework, unsourced consumption, budgets over, problems), on the real repo and on a
fixture. The page then shows those numbers (a headless-browser check on the fixture), marks the commits since this browser last looked,
and renders the newest memo's decision summary.

Run from the repo root:
    python -m pytest tests/test_ui_home.py
"""
import re
import shutil
import subprocess

import pytest
import yaml
from rmhelp import REPO
from test_ui_harness import BROWSER, app_page

import roadmap
from roadmap import fixture as rmfixture
from thread import build
from thread import fixture as tfixture
from ui import server

PORT = 8765
HOST = {"Host": f"127.0.0.1:{PORT}"}
GIT_ID = ["-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false"]
MEMO = """STATE: base {base} | brief architecture sha256:aaaaaaaaaaaa | snapshot sha256:bbbbbbbbbbbb | tests 10/12 | dirty no

# Memo 3: the fixture's newest memo

## Decision summary

- **What this means.** The fixture stands; rm.n0000 is its root and work.hip-fea is stale.
- Numbers: 3 rework items.

## Findings

1. Nothing else.
"""


def git(root, *args):
    return subprocess.run(["git", *GIT_ID, *args], cwd=root, capture_output=True, text=True, check=True).stdout


def python_numbers(root):
    """The digest's numbers computed here, from the sources, without tools/ui."""
    state = next(l for l in (root / "docs" / "STATE.md").read_text(encoding="utf-8").splitlines() if l.startswith("STATE:"))
    fields = dict(p.strip().split(" ", 1) for p in state[len("STATE:"):].split(" | "))
    rm = roadmap.compute(root)
    live = [i for i in rm.nodes if not rm.nodes[i].superseded]
    def under_v1(i):  # memo 141: the page counts v1 and what is below it; a graph without v1 (the fixture) is counted whole
        while i is not None and i != "rm.freyja-v1":
            i = rm.nodes[i].parent
        return i is not None
    v1 = [i for i in live if under_v1(i)] if "rm.freyja-v1" in rm.nodes else live
    b = build.build_root(root)
    claude = (root / "CLAUDE.md").read_text(encoding="utf-8")
    tracked = git(root, "ls-files", "docs/memos").split()  # tracked only, as the app: an untracked draft memo is not the newest memo
    memos = sorted((root / p for p in tracked if re.fullmatch(r"docs/memos/memo[0-9]+[a-z]?(?:-[^/]*)?\.md", p)), key=lambda p: int(re.match(r"memo(\d+)", p.name).group(1)))
    return {
        "state": fields,
        "roadmap": {"nodes": len(v1), "frontier": len([i for i in v1 if rm.status(i) in ("ready", "expandable")]),
                    "counts": {s: sum(1 for i in v1 if rm.status(i) == s) for s in {rm.status(i) for i in v1}},
                    "active": sorted(i for i in live if rm.kind(i) == "leaf" and rm.nodes[i].active), "errors": len(rm.errors), "warnings": len(rm.warnings)},
        "thread": {"records": len(b.recs), "work_items": sum(1 for r in b.recs.values() if r["kind"] == "work_item"),
                   "rework": sum(1 for w in b.work.values() if w["status"] in ("stale", "drifted", "unknown")), "errors": len(b.errors), "warnings": len(b.warnings)},
        "rework": sorted(i for i, w in b.work.items() if w["status"] in ("stale", "drifted", "unknown")),
        "unsourced": sum(1 for i in b.warnings if i.code == "unsourced-consumption"),
        "budgets_over": sorted(s for s, m in b.budgets["segments"].items() if m["over"]) + (["whole body"] if b.budgets["body"]["over"] else []),
        "thread_problems": len(b.issues),
        "roadmap_problems": len(rm.errors) + len(rm.warnings),
        "manual": sorted(i for i in live if rm.kind(i) == "leaf" and (rm.nodes[i].done_when or {}).get("type") == "manual" and rm.status(i) in ("ready", "active")),
        "awaiting": sorted(i for i in live if rm.kind(i) == "leaf" and (rm.nodes[i].done_when or {}).get("type") == "work" and rm.evaluation(i) and rm.evaluation(i).result == "awaiting"),
        "proposed": sorted(d["id"] for d in b.store.decisions if d["status"] == "proposed"),
        "briefs": re.findall(r"^Current (\w+) brief: `([^`]+)`", claude, re.M),
        "newest_memo": memos[-1].name,
        "commits": git(root, "log", "-n", "15", "--format=%h").split(),
    }


def compare(d, py):
    st, need = d["standing"], d["needs"]
    assert st["state"]["fields"]["base"] == py["state"]["base"] and st["state"]["fields"]["tests"] == py["state"]["tests"]
    assert {k: st["state"]["fields"][k] for k in py["state"]} == py["state"]
    r = st["roadmap"]
    assert (r["nodes"], r["frontier"], r["counts"], [a["id"] for a in r["active"]], r["errors"], r["warnings"]) == \
        (py["roadmap"]["nodes"], py["roadmap"]["frontier"], py["roadmap"]["counts"], py["roadmap"]["active"], py["roadmap"]["errors"], py["roadmap"]["warnings"])
    t = st["thread"]
    assert {k: t[k] for k in py["thread"]} == py["thread"]
    assert [x["id"] for x in need["rework"]] == py["rework"]
    assert len(need["unsourced"]) == py["unsourced"]
    assert [x["segment"] for x in need["budgets_over"]] == py["budgets_over"]
    assert len(need["thread_problems"]) == py["thread_problems"] and len(need["roadmap_problems"]) == py["roadmap_problems"]
    assert [x["id"] for x in need["manual_leaves"]] == py["manual"]
    assert [x["id"] for x in need["awaiting_stamps"]] == py["awaiting"]
    assert [x["id"] for x in need["proposed_decisions"]] == py["proposed"]
    assert [(b["track"], b["path"]) for b in st["briefs"]] == [(t.lower(), p) for t, p in py["briefs"]]
    assert st["newest_memo"]["path"].endswith(py["newest_memo"])
    assert [c["hash"] for c in d["changed"]["commits"]] == py["commits"]


def test_the_home_digest_agrees_with_its_sources_on_the_real_repo():
    app = server.App(REPO, port=PORT, token="t")
    d = app.handle("GET", "/api/ui/home", HOST).json()
    compare(d, python_numbers(REPO))
    memo = (REPO / d["needs"]["decision_summary"]["path"]).read_text(encoding="utf-8")
    section = memo.split("## Decision summary\n", 1)[1].split("\n## ", 1)[0].strip("\n")
    assert d["needs"]["decision_summary"]["markdown"] == section


def make_fixture(root):
    tfixture.generate(root, 0)
    rm_tmp = root.parent / "rm_tmp"
    rmfixture.generate(60, rm_tmp, seed=7)
    shutil.copytree(rm_tmp / "roadmap", root / "roadmap")
    (root / "docs" / "memos").mkdir(parents=True)
    (root / "docs" / "briefs" / "architecture").mkdir(parents=True)
    (root / "docs" / "briefs" / "architecture" / "b1.md").write_text("# Brief 1\n", encoding="utf-8")
    (root / "CLAUDE.md").write_text("# CLAUDE\n\nCurrent Ariadne brief: `docs/briefs/ariadne/none.md`.\nCurrent architecture brief: `docs/briefs/architecture/b1.md`.\n", encoding="utf-8")
    (root / "docs" / "memos" / "memo1-first.md").write_text("# Memo 1\n", encoding="utf-8")
    (root / "docs" / "memos" / "memo2-second.md").write_text("# Memo 2\n\n## Decision summary\n\nold\n", encoding="utf-8")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "fixture: thread and roadmap")
    base = git(root, "rev-parse", "HEAD").strip()[:12]
    (root / "docs" / "STATE.md").write_text("<!-- GENERATED by tools/state from git (snapshot sha256:bbbbbbbbbbbb). Do not edit; rerun `fy state`. -->\n\n"
                                            + MEMO.split("\n", 1)[0].format(base=base) + "\n", encoding="utf-8")
    (root / "docs" / "memos" / "memo3-third.md").write_text(MEMO.format(base=base), encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "memo3 and docs/STATE.md")
    for i in range(3):
        (root / "docs" / f"note{i}.md").write_text(f"note {i} mentions rm.n0001\n", encoding="utf-8")
        git(root, "add", "-A")
        git(root, "commit", "-q", "-m", f"note {i}")
    return root


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    return make_fixture(tmp_path_factory.mktemp("home") / "r")


def test_the_home_digest_agrees_with_its_sources_on_a_fixture(fx):
    app = server.App(fx, port=PORT, token="t")
    d = app.handle("GET", "/api/ui/home", HOST).json()
    py = python_numbers(fx)
    compare(d, py)
    assert d["standing"]["thread"]["rework"] == 3 and len(d["needs"]["rework"]) == 3  # the fixture's stale, drifted and unknown items
    assert d["standing"]["changed_since_state"]["count"] == 3  # the three notes after the STATE commit
    assert d["needs"]["decision_summary"]["memo"] == "memo3" and d["needs"]["decision_summary"]["markdown"].startswith("- **What this means.**")
    recent = d["standing"]["recent_memos"]  # memo 122: the home page's builder card lists the newest memos
    assert [m["id"] for m in recent] == ["memo3", "memo2", "memo1"] and recent[0] == d["standing"]["newest_memo"]
    assert [m["title"] for m in recent[1:]] == ["Memo 2", "Memo 1"]
    assert all(x["command"].startswith("python tools/fy thread stamp ") for x in d["needs"]["rework"])
    assert app.handle("GET", "/api/ui/home", HOST).body == app.handle("GET", "/api/ui/home", HOST).body  # stable for a given tree


def test_a_work_item_of_a_bound_cad_part_is_stamped_through_fy_cad():
    from ui import home
    b = build.build_root(REPO)
    cad = [i for i, r in b.store.records.items() if r.get("kind") == "work_item" and str(r.get("of", "")).startswith("part.")
           and (REPO / "cad" / "bindings" / f"{r['of']}.yaml").is_file()]
    assert cad, "the real repo has a CAD work item (work.upper-arm-cad)"
    for i in cad:
        assert home.stamp_command(REPO, b, i) == f"python tools/fy cad stamp {b.store.records[i]['of']}"
    assert home.stamp_command(REPO, b, "work.upper-arm-characterization") == "python tools/fy thread stamp work.upper-arm-characterization"


def test_waivers_carry_their_review_dates_for_the_page_to_judge(tmp_path):
    from ui import home
    assert "review_by" in (REPO / "CONVENTIONS.md").read_text(encoding="utf-8")
    doc = [{"check": "check.x.y", "reason": "r", "review_by": "2020-01-01", "confirmed": True}]
    (tmp_path / "w.yaml").write_text(yaml.safe_dump(doc), encoding="utf-8")
    assert home.state_line("STATE: base abc | tests 1/2")["fields"] == {"base": "abc", "tests": "1/2"}
    assert home.decision_summary("# M\n\n## Decision summary\n\nA\n\n## Next\n") == "A"
    assert home.decision_summary("# M\n") is None


@pytest.mark.skipif(BROWSER is None, reason="no Chromium-family browser found")
def test_the_home_page_shows_the_digests_numbers(fx, tmp_path):
    app = server.App(fx, port=PORT, token="t")
    d = app.handle("GET", "/api/ui/home", HOST).json()
    third = d["changed"]["commits"][2]["hash"]
    script = r"""
    const d = window.RESP["GET /api/ui/home"][1];
    const tiles = Object.fromEntries($$(".sec-home .num").map((t) => [t.querySelector(".l").textContent, t.querySelector(".v").textContent]));
    check("roadmap tiles", tiles["roadmap nodes"] === String(d.standing.roadmap.nodes) && tiles["on the frontier"] === String(d.standing.roadmap.frontier) && tiles["active leaves"] === String(d.standing.roadmap.active.length), tiles);
    check("thread tiles", tiles["thread records"] === String(d.standing.thread.records) && tiles["work items"] === String(d.standing.thread.work_items) && tiles["rework"] === String(d.standing.thread.rework) && tiles["thread problems"] === String(d.standing.thread.errors + d.standing.thread.warnings), tiles);
    check("a non-zero rework tile is marked", $$(".sec-home .num.warn .l").some((l) => l.textContent === "rework"));
    check("the STATE line's fields", $$(".sec-home .stateline .f").map((f) => f.textContent).join("|") === ["base", "brief", "snapshot", "tests", "dirty"].map((k) => k + d.standing.state.fields[k]).join("|"));
    check("the tree has changed since fy state, and says by how many files", document.body.textContent.includes("the tree has changed since (3 files)"));
    check("the tracked brief and the newest memo are linked; the untracked brief is named, not linked", $$(".sec-home dl.kv .ref").map((r) => r.dataset.peek).join("|") === "docs/briefs/architecture/b1.md|memo3" && document.body.textContent.includes("docs/briefs/ariadne/none.md (not tracked)"), $$(".sec-home dl.kv .ref").map((r) => r.dataset.peek));
    check("the decision summary is rendered first in Needs Joe", $("[aria-label='Needs Joe'] .summary .md li") && $("[aria-label='Needs Joe'] .summary").textContent.includes("What this means."));
    const groups = $$("[aria-label='Needs Joe'] .group h2").map((x) => x.textContent);
    check("the rework queue lists three items with their commands", groups.some((g) => g.startsWith("Rework queue")) && $$("[aria-label='Needs Joe'] .cmd").filter((c) => c.textContent.includes("fy thread stamp")).length === 3, groups);
    check("thread problems are listed", groups.some((g) => g.startsWith("Thread problems")));
    const commits = $$(".sec-home .commit");
    check("fifteen commits or fewer, newest first", commits.length === d.changed.commits.length && commits[0].textContent.includes(d.changed.commits[0].subject));
    check("the commits since this browser last looked are marked", commits.filter((c) => c.classList.contains("new")).length === 2, commits.map((c) => c.className));
    let seen = null; try { seen = localStorage.getItem("freyja.lastSeenHead"); } catch (e) {}
    check("and the newest is now remembered", seen === d.standing.head, seen);
    check("first paint was recorded", Number(document.documentElement.dataset.firstPaint) > 0);
    """
    pre = "try { localStorage.setItem('freyja.lastSeenHead', '" + third + "'); } catch (e) {}"
    out = app_page(tmp_path, app, ["/api/ui/index", "/api/ui/home", "/api/pins"], script, start="#/home", pre=pre)
    assert out["fails"] == [], out["fails"][:8]
    assert out["checks"] == 14
