"""
Agent team brief 2, T8: the app's Agents tab (tools/ui/agentsview.py, routes /api/ui/agents...) and `fy agents fetch`.

The fixture is a real git setup in tmp_path: a bare "origin", a working clone that pushes main, two goal branches (exp/daedalus-dg-001-good
with a valid status file, exp/daedalus-dg-002-bad with one that fails the status check) and audit/1 with a ranked audit; the app runs on a
second clone, whose remote-tracking refs are all it reads. The app runs no git fetch (its .git/FETCH_HEAD is untouched and a commit pushed to
origin after the clone stays unseen); `fy agents fetch` is the one command that fetches. G-B1's real-branch test reads
origin/exp/daedalus-dg-000-toy and is skipped when this clone has not fetched it.

Run from the repo root:
    python -m pytest tests/test_ui_agents.py
"""
import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from urllib.parse import quote

import pytest
from rmhelp import REPO
from test_ui_repo import FILES, GIT_ID, HOST, app_for, make_repo

from agents import cli as agents_cli
from agents import status as agents_status
from ui import agentsview

SCHEMA = REPO / "docs" / "schemas" / "agent-status-1.schema.json"
GOOD, BAD = "dg-001-good", "dg-002-bad"
GOOD_DATE, BAD_DATE, AUDIT_DATE = "2026-12-01T10:00:00+00:00", "2026-12-05T08:30:00+00:00", "2026-12-06T12:00:00+00:00"

AUDIT_ROWS = [  # rank, criterion, location, evidence, severity, owner
    (i, (i % 5) + 1, f"tools/x{i}.py:{10 * i}", f"evidence {i} \\| with an escaped bar", ("high", "medium", "low")[i % 3],
     ("Hephaestus brief", "Joe", "no action")[i % 3]) for i in range(1, 13)]


def audit_text(rows=AUDIT_ROWS, header="| Rank | Criterion | Location | Evidence | Severity | Owner |"):
    lines = ["# Audit 1: baseline", "", "Inputs: main at abc1234; no earlier audit.", "", "## Ranked findings", "", header,
             "|---|---|---|---|---|---|"]
    lines += [f"| {r} | {c} | `{loc}` | {ev} | {sev} | {own} |" for r, c, loc, ev, sev, own in rows]
    lines += ["", "## Detail", "", "1. More words.", ""]
    return "\n".join(lines)


def good_status(commit="0e46108"):
    return {
        "schema": "agent-status/1", "goal": GOOD, "title": "A good goal", "phase": "p3-review", "placement": "cloud",
        "models": {"daedalus": "fable", "athena": "opus"},
        "approaches": [
            {"id": "A1", "title": "Axial grid", "idea": "Grid, then refine.", "state": "promising", "why": "0.5 L, reproduced.",
             "athena": "upheld", "links": [f"experiments/{GOOD}/package/claims.md", f"experiments/{GOOD}/report.md"]},
            {"id": "A2", "title": "Tilted axis", "idea": "Tilt it.", "state": "pruned", "why": "Under 1%.", "athena": None, "links": []},
        ],
        "findings": [
            {"text": "The binding section is the elbow end.", "verdict": "upheld", "links": [f"experiments/{GOOD}/reviews/review-1.md"]},
            {"text": "A claim nobody tested.", "verdict": None, "links": []},
        ],
        "questions": ["Is 0.5 L enough?"],
        "rounds": 1,
        "clock": {"p1-explore": {"minutes": 20, "turns": 12}, "p3-review": {"minutes": 15, "turns": 6}},
        "updated_commit": commit,
    }


def bad_status():
    d = good_status()
    d["goal"] = BAD
    del d["phase"]
    d["approaches"] = [dict(d["approaches"][0], links=[f"experiments/{BAD}/gone.md"])]
    d["findings"] = []
    return d


def g(cwd, *args, date=None):
    env = dict(os.environ)
    if date:
        env.update(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
    return subprocess.run(["git", *GIT_ID, *args], cwd=cwd, capture_output=True, text=True, check=True, env=env)


def write(root, files):
    for rel, text in files.items():
        p = Path(root) / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")


def branch(work, name, files, date):
    g(work, "switch", "-q", "-c", name, "main")
    write(work, files)
    g(work, "add", "-A")
    g(work, "commit", "-q", "-m", f"{name}: work", date=date)
    g(work, "push", "-q", "origin", name)
    g(work, "switch", "-q", "main")


def make_agents_repo(base: Path):
    """(app root, origin, work): the app's clone sees two goal branches and audit/1 as remote-tracking refs."""
    origin, work = base / "origin.git", base / "work"
    files = {**FILES, "docs/schemas/agent-status-1.schema.json": SCHEMA.read_text(encoding="utf-8")}
    make_repo(work, files)
    g(base, "init", "-q", "--bare", "-b", "main", str(origin))
    g(work, "remote", "add", "origin", str(origin))
    g(work, "push", "-q", "origin", "main")
    branch(work, f"exp/daedalus-{GOOD}", {
        f"experiments/{GOOD}/status.json": json.dumps(good_status(), indent=2) + "\n",
        f"experiments/{GOOD}/package/claims.md": "# Claims\n\nC1: the elbow end binds.\n",
        f"experiments/{GOOD}/report.md": "# Report\n\nA1 holds 0.5 L.\n",
        f"experiments/{GOOD}/reviews/review-1.md": "# Review 1\n\n| claim | verdict |\n|---|---|\n| C1 | upheld |\n",
    }, GOOD_DATE)
    branch(work, f"exp/daedalus-{BAD}", {f"experiments/{BAD}/status.json": json.dumps(bad_status(), indent=2) + "\n"}, BAD_DATE)
    branch(work, "audit/1", {"docs/audits/audit1-baseline.md": audit_text()}, AUDIT_DATE)
    app_root = base / "app"
    g(base, "clone", "-q", str(origin), str(app_root))
    return app_root, origin, work


@pytest.fixture(scope="module")
def fx(tmp_path_factory):
    return make_agents_repo(tmp_path_factory.mktemp("agents"))


def get(app, url):
    r = app.handle("GET", url, HOST)
    return r.status, (json.loads(r.body) if r.body else None)


def epoch(iso):
    return datetime.fromisoformat(iso).timestamp()


# ---- the list -------------------------------------------------------------------------------------------------------------------------

def test_the_list_names_every_goal_and_audit_ref(fx):
    app_root = fx[0]
    st, d = get(app_for(app_root), "/api/ui/agents")
    assert st == 200, d
    assert [x["goal"] for x in d["goals"]] == [GOOD, BAD]
    good, bad = d["goals"]
    assert good["branch"] == f"exp/daedalus-{GOOD}" and good["ref"] == f"refs/remotes/origin/exp/daedalus-{GOOD}"
    assert good["title"] == "A good goal" and good["phase"] == "p3-review" and good["rounds"] == 1 and good["problems"] == []
    assert good["commit"] == g(app_root, "rev-parse", f"origin/exp/daedalus-{GOOD}").stdout.strip()
    assert bad["phase"] is None and any("phase" in p for p in bad["problems"]), bad["problems"]
    # memo 122: the home page's agent cards show Athena's verdicts and the models without opening each goal
    assert good["verdicts"] == {"upheld": 1, "weakened": 0, "refuted": 0, "untested": 0, "none": 1} and good["models"] == {"daedalus": "fable", "athena": "opus"}
    assert [a["branch"] for a in d["audits"]] == ["audit/1"]
    assert d["fetch"] == "python tools/fy agents fetch"


def test_ages_are_the_refs_commit_dates(fx):
    st, d = get(app_for(fx[0]), "/api/ui/agents")
    now = time.time()
    for x, date in ((d["goals"][0], GOOD_DATE), (d["goals"][1], BAD_DATE), (d["audits"][0], AUDIT_DATE)):
        assert epoch(x["date"]) == epoch(date)
        assert abs(x["age_s"] - (now - epoch(date))) < 60
        assert x["age"] == agentsview.age_text(x["age_s"])


def test_age_text():
    assert agentsview.age_text(30) == "just now"
    assert agentsview.age_text(5 * 60) == "5 min"
    assert agentsview.age_text(3 * 3600 + 120) == "3 h"
    assert agentsview.age_text(2 * 86400 + 5 * 3600) == "2 d 5 h"
    assert agentsview.age_text(-10) == "just now"  # a clock behind the commit's


# ---- one goal ------------------------------------------------------------------------------------------------------------------------

def test_one_goal_carries_its_whole_status_and_its_links_at_the_ref(fx):
    st, d = get(app_for(fx[0]), f"/api/ui/agents/goal?id={GOOD}")
    assert st == 200, d
    assert d["status"] == good_status() and d["problems"] == []
    assert d["branch"] == f"exp/daedalus-{GOOD}" and epoch(d["date"]) == epoch(GOOD_DATE)
    assert d["links"] == {f"experiments/{GOOD}/package/claims.md": True, f"experiments/{GOOD}/report.md": True,
                          f"experiments/{GOOD}/reviews/review-1.md": True}
    assert d["path"] == f"experiments/{GOOD}/status.json"


def test_a_status_that_fails_the_check_is_shown_with_its_problems(fx):
    st, d = get(app_for(fx[0]), f"/api/ui/agents/goal?id={BAD}")
    assert st == 200, d
    assert d["status"] == bad_status()  # shown, not hidden
    assert any(p.startswith("schema: (top): 'phase' is a required property") for p in d["problems"]), d["problems"]
    assert f"link experiments/{BAD}/gone.md does not exist" in d["problems"]
    assert d["links"] == {f"experiments/{BAD}/gone.md": False}


def test_the_ref_check_is_the_status_checks(fx, tmp_path):
    """The tab and `fy agents status-check` give the same problems: both are status.problems_of."""
    work = fx[2]
    g(work, "switch", "-q", f"exp/daedalus-{BAD}")
    try:
        want = agents_status.check(work, BAD)
    finally:
        g(work, "switch", "-q", "main")
    st, d = get(app_for(fx[0]), f"/api/ui/agents/goal?id={BAD}")
    assert d["problems"] == want


def test_a_status_that_is_not_json_or_absent_is_a_problem(tmp_path):
    app_root, origin, work = make_agents_repo(tmp_path)
    branch(work, "exp/daedalus-dg-003-broken", {"experiments/dg-003-broken/status.json": "{not json\n"}, GOOD_DATE)
    branch(work, "exp/daedalus-dg-004-empty", {"experiments/dg-004-empty/notes.md": "nothing yet\n"}, GOOD_DATE)
    g(app_root, "fetch", "-q", "origin")  # the test's own fetch, standing in for `fy agents fetch`
    app = app_for(app_root)
    st, d = get(app, "/api/ui/agents/goal?id=dg-003-broken")
    assert st == 200 and d["status"] is None and d["problems"][0].startswith("status.json is not JSON")
    st, d = get(app, "/api/ui/agents/goal?id=dg-004-empty")
    assert st == 200 and d["status"] is None and d["problems"] == ["no experiments/dg-004-empty/status.json on exp/daedalus-dg-004-empty"]
    st, d = get(app, "/api/ui/agents")
    assert [x["goal"] for x in d["goals"]] == [GOOD, BAD, "dg-003-broken", "dg-004-empty"]


def test_an_unknown_or_malformed_goal_is_refused(fx):
    app = app_for(fx[0])
    assert get(app, "/api/ui/agents/goal?id=dg-999-none")[0] == 404
    for bad in ("", "..", "dg-001-good:x", "dg-001-good/../x", "-x"):
        assert get(app, "/api/ui/agents/goal?id=" + quote(bad, safe=""))[0] in (400, 404), bad


# ---- audits --------------------------------------------------------------------------------------------------------------------------

def test_the_audit_summary_is_the_newest_audits_ranked_findings(fx):
    st, d = get(app_for(fx[0]), "/api/ui/agents")
    a = d["audits"][0]
    assert a["file"] == "docs/audits/audit1-baseline.md" and a["problems"] == [] and a["total"] == 12
    assert [f["rank"] for f in a["findings"]] == list(range(1, 11))  # the top ten
    assert a["findings"][0] == {"rank": 1, "criterion": "2", "location": "`tools/x1.py:10`", "evidence": "evidence 1 | with an escaped bar",
                                "severity": "medium", "owner": "Joe"}
    assert epoch(a["date"]) == epoch(AUDIT_DATE) and a["merged"] is False


def test_the_audit_parser():
    rows, problems = agentsview.parse_audit(audit_text())
    assert len(rows) == 12 and problems == []
    rows, problems = agentsview.parse_audit("# Audit\n\nNo table.\n")
    assert rows == [] and problems == ["no '## Ranked findings' section"]
    rows, problems = agentsview.parse_audit(audit_text(header="| Rank | Where | Evidence | Severity | Owner | Criterion |"))
    assert rows == [] and problems[0].startswith("the ranked findings table's columns are")
    shuffled = [AUDIT_ROWS[1], AUDIT_ROWS[0], *AUDIT_ROWS[2:]]
    rows, problems = agentsview.parse_audit(audit_text(rows=shuffled))
    assert [r["rank"] for r in rows] == list(range(1, 13)) and problems == ["ranks are not 1 to 12 in order"]
    rows, problems = agentsview.parse_audit(audit_text(rows=[(1, 9, "x", "y", "severe", "Joe")]))
    assert problems == ["rank 1: criterion 9 is not 1 to 5", "rank 1: severity severe is not high, medium or low"]


def test_heimdalls_prompt_defines_the_format_the_tab_parses():
    """T9: docs/agents/heimdall-prompt.md fixes the audit file's layout; its own example table parses with no problem, its column rule is
    the parser's, and it says that criterion 4 is out of reach until a nightly summary is pushed."""
    text = (REPO / "docs" / "agents" / "heimdall-prompt.md").read_text(encoding="utf-8")
    example = re.search(r"```\n(# Audit <n>.*?)```", text, re.S).group(1)
    rows, problems = agentsview.parse_audit(example)
    assert problems == [] and [r["rank"] for r in rows] == [1, 2]
    assert "| " + " | ".join(c.capitalize() for c in agentsview.AUDIT_COLUMNS) + " |" in text
    assert "exactly `high`, `medium` or `low`" in text and "exactly `Hephaestus brief`, `Joe` or `no action`" in text
    assert "Criterion 4 (test-time regressions from the nightly run) cannot be reached until a nightly summary is pushed" in text
    assert "docs/agents/heimdall-prompt.md" in (REPO / "docs" / "agents" / "heimdall.md").read_text(encoding="utf-8")


def test_the_newest_audit_file():
    assert agentsview.newest_audit(["README.md", "audit1-baseline.md", "audit10-x.md", "audit2-y.md", "audit3.md"]) == "audit10-x.md"
    assert agentsview.newest_audit(["README.md"]) is None


# ---- a file at a ref -----------------------------------------------------------------------------------------------------------------

def test_a_file_at_a_ref_is_read_with_git_show(fx):
    app = app_for(fx[0])
    p = f"experiments/{GOOD}/report.md"
    assert not (fx[0] / p).exists()  # not in the app's working tree: the file view cannot show it
    st, d = get(app, f"/api/ui/agents/show?ref={quote(f'exp/daedalus-{GOOD}', safe='')}&path={quote(p, safe='')}")
    assert st == 200, d
    assert d["text"] == "# Report\n\nA1 holds 0.5 L.\n" and d["path"] == p and d["branch"] == f"exp/daedalus-{GOOD}"
    st, d = get(app, "/api/ui/agents/show?ref=audit%2F1&path=" + quote("docs/audits/audit1-baseline.md", safe=""))
    assert st == 200 and d["text"] == audit_text()
    assert get(app, f"/api/ui/agents/show?ref={quote(f'exp/daedalus-{GOOD}', safe='')}&path=nope.md")[0] == 404


@pytest.mark.parametrize("ref,path", [
    ("main", "CONVENTIONS.md"),                       # only goal and audit branches
    ("HEAD", "CONVENTIONS.md"),
    ("exp/daedalus-dg-001-good~1", "CONVENTIONS.md"),  # a ref, not a revision expression
    ("exp/daedalus-dg-001-good", "../x"),
    ("exp/daedalus-dg-001-good", "/etc/passwd"),
    ("exp/daedalus-dg-001-good", "C:/x"),
    ("exp/daedalus-dg-001-good", ""),
])
def test_show_refuses_anything_but_a_path_on_a_goal_or_audit_branch(fx, ref, path):
    st, d = get(app_for(fx[0]), f"/api/ui/agents/show?ref={quote(ref, safe='')}&path={quote(path, safe='')}")
    assert st in (400, 404), d


# ---- no fetch, and fy agents fetch ---------------------------------------------------------------------------------------------------

def test_the_app_runs_no_fetch(tmp_path):
    app_root, origin, work = make_agents_repo(tmp_path)
    fetch_head = app_root / ".git" / "FETCH_HEAD"
    before = fetch_head.read_bytes() if fetch_head.exists() else None
    seen = g(app_root, "rev-parse", f"origin/exp/daedalus-{GOOD}").stdout.strip()
    g(work, "switch", "-q", f"exp/daedalus-{GOOD}")
    write(work, {f"experiments/{GOOD}/later.md": "later\n"})
    g(work, "add", "-A")
    g(work, "commit", "-q", "-m", "later")
    g(work, "push", "-q", "origin", f"exp/daedalus-{GOOD}")
    branch(work, "exp/daedalus-dg-005-new", {"experiments/dg-005-new/status.json": "{}\n"}, GOOD_DATE)
    app = app_for(app_root)
    st, d = get(app, "/api/ui/agents")
    get(app, f"/api/ui/agents/goal?id={GOOD}")
    get(app, f"/api/ui/agents/show?ref={quote(f'exp/daedalus-{GOOD}', safe='')}&path={quote(f'experiments/{GOOD}/report.md', safe='')}")
    assert (fetch_head.read_bytes() if fetch_head.exists() else None) == before
    assert d["goals"][0]["commit"] == seen and [x["goal"] for x in d["goals"]] == [GOOD, BAD]
    assert "fetch" not in agentsview.GIT_SUBCOMMANDS  # _git refuses any subcommand outside this list


def test_fy_agents_fetch_updates_the_goal_and_audit_refs_and_says_which(tmp_path, capsys):
    app_root, origin, work = make_agents_repo(tmp_path)
    old = g(app_root, "rev-parse", f"origin/exp/daedalus-{GOOD}").stdout.strip()
    g(work, "switch", "-q", f"exp/daedalus-{GOOD}")
    write(work, {f"experiments/{GOOD}/later.md": "later\n"})
    g(work, "add", "-A")
    g(work, "commit", "-q", "-m", "later")
    g(work, "push", "-q", "origin", f"exp/daedalus-{GOOD}")
    new = g(work, "rev-parse", "HEAD").stdout.strip()
    g(work, "switch", "-q", "main")
    branch(work, "exp/daedalus-dg-005-new", {"experiments/dg-005-new/notes.md": "x\n"}, GOOD_DATE)
    branch(work, "audit/2", {"docs/audits/audit2-second.md": audit_text()}, AUDIT_DATE)
    branch(work, "other", {"o.md": "o\n"}, GOOD_DATE)
    write(work, {"main-later.md": "m\n"})
    g(work, "add", "-A")
    g(work, "commit", "-q", "-m", "main later")
    g(work, "push", "-q", "origin", "main")
    main_before = g(app_root, "rev-parse", "origin/main").stdout.strip()
    assert agents_cli.main(["fetch", "--root", str(app_root)]) == 0
    out = capsys.readouterr().out
    assert g(app_root, "rev-parse", f"origin/exp/daedalus-{GOOD}").stdout.strip() == new
    assert f"updated exp/daedalus-{GOOD} {old[:9]}..{new[:9]}" in out, out
    assert "new exp/daedalus-dg-005-new" in out and "new audit/2" in out
    assert f"unchanged exp/daedalus-{BAD}" in out and "unchanged audit/1" in out
    assert g(app_root, "rev-parse", "origin/main").stdout.strip() == main_before  # only the two refspecs
    assert g(app_root, "for-each-ref", "refs/remotes/origin/other").stdout == ""
    assert agents_cli.FETCH_REFSPECS == ("+refs/heads/exp/daedalus-*:refs/remotes/origin/exp/daedalus-*",
                                         "+refs/heads/audit/*:refs/remotes/origin/audit/*")


# ---- the module's rules ---------------------------------------------------------------------------------------------------------------

def test_the_agents_view_imports_neither_mujoco_nor_adsk():
    for name in ("agentsview.py", "server.py"):
        text = (REPO / "tools" / "ui" / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(mujoco|adsk)\b", text, re.M), name


def test_the_nav_has_the_agents_tab_and_its_script_is_served():
    index = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    assert '<a href="#/agents" data-sec="agents">Agents</a>' in index
    assert '<script src="/static/agents.js"></script>' in index
    r = app_for(REPO).handle("GET", "/static/agents.js", HOST)
    assert r.status == 200 and b"FreyjaAgents" in r.body


# ---- G-B1 on the real branch ----------------------------------------------------------------------------------------------------------

TOY_REF = "refs/remotes/origin/exp/daedalus-dg-000-toy"


def _has_toy():
    return subprocess.run(["git", "rev-parse", "--verify", "--quiet", TOY_REF], cwd=REPO, capture_output=True).returncode == 0


@pytest.mark.skipif(not _has_toy(), reason="origin/exp/daedalus-dg-000-toy is not fetched in this clone (python tools/fy agents fetch)")
def test_g_b1_the_real_toy_goal_renders():
    st, d = get(app_for(REPO), "/api/ui/agents/goal?id=dg-000-toy")
    assert st == 200, d
    s = d["status"]
    assert d["problems"] == [], d["problems"]
    assert s["phase"] == "j2-awaiting-joe" and s["rounds"] == 3
    assert len(s["approaches"]) == 4 and len(s["findings"]) == 3
    assert all(a["state"] for a in s["approaches"])
    assert d["links"] and all(d["links"].values())
    p = "experiments/dg-000-toy/report.md"
    st, f = get(app_for(REPO), "/api/ui/agents/show?ref=" + quote("exp/daedalus-dg-000-toy", safe="") + "&path=" + quote(p, safe=""))
    assert st == 200 and f["text"].startswith("#")
