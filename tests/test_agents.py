"""tools/agents (agent team brief 2, Part A, T3 to T6): the Athena package builder, the verdict parser and the loop's stop rule,
the status file and its schema, the goal layout, the ticket parser and the PC idle gate's script.

Every test runs on a throwaway git repository built in tmp_path; none calls Claude, the network or the real repo's git state."""
import copy
import json
import re
import subprocess
import sys
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from agents import package, status, ticket, verdicts, layout  # noqa: E402

GOAL = "dg-900-fixture"
SCHEMA = json.loads((ROOT / "docs" / "schemas" / "agent-status-1.schema.json").read_text(encoding="utf-8"))
TEMPLATE = (ROOT / "docs" / "agents" / "athena-prompt.md").read_text(encoding="utf-8")

TICKET = f"""---
id: {GOAL}
title: Fixture goal
placement: cloud
athena_model: opus
daedalus_model: fable
budget:
  p1_minutes: 30
  p2p3_minutes: 90
  usage_share: 0.02
  rounds: 3
---

# {GOAL}: fixture goal

## Objective

Find the answer.
"""


def git(cwd, *args):
    return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def make_repo(tmp_path, extra=None):
    """A small repo with a goal ticket, a goal directory holding every forbidden kind of file, and another goal's directory."""
    repo = tmp_path / "repo"
    repo.mkdir()
    git(repo, "init", "-q", "-b", f"exp/daedalus-{GOAL}")
    git(repo, "config", "user.email", "t@example.invalid")
    git(repo, "config", "user.name", "t")
    files = {
        "CONVENTIONS.md": "# CONVENTIONS\n",
        "docs/agents/athena-prompt.md": TEMPLATE,
        f"docs/briefs/daedalus/{GOAL}.md": TICKET,
        f"experiments/{GOAL}/proposal.md": "# proposal\n\n## Joe\n\nA1: approve\n",
        f"experiments/{GOAL}/package/claims.md": "1. C1: the answer is 42.\n",
        f"experiments/{GOAL}/package/run.py": "print(42)\n",
        f"experiments/{GOAL}/reviews/review-1.md": "old review\n",
        f"experiments/{GOAL}/ledger.md": "tried 41, then 42\n",
        f"experiments/{GOAL}/ideas.md": "an idea\n",
        f"experiments/{GOAL}/responses/response-1.md": "I disagree\n",
        f"experiments/{GOAL}/status.json": "{}\n",
        f"experiments/{GOAL}/memos/memo1-x.md": "memo\n",
        f"experiments/{GOAL}/package/session.log": "a log\n",
        f"experiments/{GOAL}/logs/turn1.txt": "a log\n",
        f"experiments/{GOAL}/transcript-p2.jsonl": "{}\n",
        "experiments/dg-901-other/ledger.md": "another goal\n",
        "tools/agents/plants/dg-900-fixture.yaml": "planted: secret\n",
        "docs/briefs/architecture/agent-team-brief2.md": "the brief that describes the plant\n",
        "docs/memos/memo98-agent-team-part-a.md": "memo about the plant\n",
        "src/keep.py": "x = 1\n",
        "tools/agents/package.py": "# the package builder, which knows about --plant\n",
        "docs/agents/athena.md": "how the loop checks her\n",
        "docs/agents/daedalus.md": "his charter\n",
        "docs/agents/frozen.md": "the frozen list\n",
        "tests/test_agents.py": "tests of the loop\n",
        "tests/agents_toy_grid.py": "the independent check\n",
    }
    files.update(extra or {})
    for rel, text in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "fixture")
    return repo


# ---- T5: the package filter (G-A1) --------------------------------------------------------------------------------

FORBIDDEN_IN_SCRATCH = (
    f"experiments/{GOAL}/ledger.md",
    f"experiments/{GOAL}/ideas.md",
    f"experiments/{GOAL}/responses/response-1.md",
    f"experiments/{GOAL}/status.json",
    f"experiments/{GOAL}/memos/memo1-x.md",
    f"experiments/{GOAL}/package/session.log",
    f"experiments/{GOAL}/logs/turn1.txt",
    f"experiments/{GOAL}/transcript-p2.jsonl",
    "experiments/dg-901-other/ledger.md",
    "tools/agents/plants/dg-900-fixture.yaml",
    "docs/briefs/architecture/agent-team-brief2.md",
    "docs/memos/memo98-agent-team-part-a.md",
    "tools/agents/package.py",
    "docs/agents/athena.md",
    "docs/agents/daedalus.md",
    "tests/test_agents.py",
    "tests/agents_toy_grid.py",
)


@pytest.mark.parametrize("forbidden", FORBIDDEN_IN_SCRATCH)
def test_the_filter_removes_each_planted_forbidden_file(tmp_path, forbidden):
    repo = make_repo(tmp_path)
    res = package.build(repo, GOAL, scratch=tmp_path / "scratch")
    assert not (tmp_path / "scratch" / forbidden).exists()
    assert forbidden in {e["path"] for e in res.manifest["excluded"]}
    assert forbidden not in {e["path"] for e in res.manifest["goal_files"]}


def test_the_scratch_keeps_the_ticket_proposal_package_and_earlier_reviews_and_has_no_git_history(tmp_path):
    repo = make_repo(tmp_path)
    scratch = tmp_path / "scratch"
    res = package.build(repo, GOAL, scratch=scratch)
    for rel in (f"docs/briefs/daedalus/{GOAL}.md", f"experiments/{GOAL}/proposal.md", f"experiments/{GOAL}/package/claims.md",
                f"experiments/{GOAL}/package/run.py", f"experiments/{GOAL}/reviews/review-1.md", "src/keep.py",
                "docs/agents/frozen.md", "docs/agents/athena-prompt.md"):
        assert (scratch / rel).is_file(), rel
    assert not (scratch / ".git").exists()          # no history, so `git show` cannot reach the ledger
    assert res.manifest["forbidden_found"] == []
    assert res.manifest["round"] == 2               # one review exists
    assert res.manifest["commit"] == git(repo, "rev-parse", "HEAD")


def test_the_manifest_hashes_every_goal_file_athena_sees_and_counts_the_rest(tmp_path):
    repo = make_repo(tmp_path)
    scratch = tmp_path / "scratch"
    res = package.build(repo, GOAL, scratch=scratch)
    seen = {e["path"] for e in res.manifest["goal_files"]}
    on_disk = {p.relative_to(scratch).as_posix() for p in (scratch / "experiments" / GOAL).rglob("*") if p.is_file()}
    assert seen == on_disk
    total = sum(1 for p in scratch.rglob("*") if p.is_file())
    assert res.manifest["tree"]["files"] == total
    assert re.fullmatch(r"[0-9a-f]{64}", res.manifest["tree"]["paths_sha256"])


def test_a_forbidden_file_that_slips_past_the_filter_is_reported_and_the_package_refused(tmp_path, monkeypatch):
    repo = make_repo(tmp_path)
    monkeypatch.setattr(package, "excluded_by", lambda rel, goal: None)        # a filter that lets everything through
    with pytest.raises(package.IsolationError, match="ledger.md"):
        package.build(repo, GOAL, scratch=tmp_path / "scratch")


def test_the_package_commits_nothing_and_writes_the_prompt_and_manifest_beside_the_reviews(tmp_path):
    repo = make_repo(tmp_path)
    head = git(repo, "rev-parse", "HEAD")
    res = package.build(repo, GOAL, scratch=tmp_path / "scratch")
    assert git(repo, "rev-parse", "HEAD") == head
    rdir = repo / "experiments" / GOAL / "reviews"
    assert (rdir / "prompt-2.md").read_text(encoding="utf-8") == res.prompt
    assert json.loads((rdir / "manifest-2.json").read_text(encoding="utf-8")) == res.manifest
    assert git(repo, "status", "--porcelain", "--untracked-files=all").splitlines() == [
        f"?? experiments/{GOAL}/reviews/manifest-2.json", f"?? experiments/{GOAL}/reviews/prompt-2.md"]


def test_the_package_refuses_a_dirty_goal_directory(tmp_path):
    """Athena reviews a commit; an uncommitted package would not be what the manifest names."""
    repo = make_repo(tmp_path)
    (repo / "experiments" / GOAL / "package" / "claims.md").write_text("changed\n", encoding="utf-8")
    with pytest.raises(package.PackageError, match="uncommitted"):
        package.build(repo, GOAL, scratch=tmp_path / "scratch")


def test_an_existing_scratch_is_refused(tmp_path):
    repo = make_repo(tmp_path)
    (tmp_path / "scratch").mkdir()
    with pytest.raises(package.PackageError, match="exists"):
        package.build(repo, GOAL, scratch=tmp_path / "scratch")


def test_the_default_scratch_sits_beside_the_repo_and_is_named_relative_in_the_prompt(tmp_path):
    repo = make_repo(tmp_path)
    res = package.build(repo, GOAL)
    assert res.scratch == tmp_path / f"freyja-athena-{GOAL}-r2"
    assert f"../freyja-athena-{GOAL}-r2" in res.prompt
    assert str(tmp_path) not in res.prompt and str(tmp_path) not in json.dumps(res.manifest)   # rule 2: no absolute path


def test_untracked_inputs_named_with_include_are_copied_and_hashed(tmp_path):
    repo = make_repo(tmp_path)
    cache = repo / "data" / "cache"
    cache.mkdir(parents=True)
    (cache / "seg.npz").write_bytes(b"\x00\x01")
    res = package.build(repo, GOAL, scratch=tmp_path / "scratch", include=["data/cache/seg.npz"])
    assert (tmp_path / "scratch" / "data" / "cache" / "seg.npz").read_bytes() == b"\x00\x01"
    assert [e["path"] for e in res.manifest["included"]] == ["data/cache/seg.npz"]
    with pytest.raises(package.PackageError, match="forbidden"):
        package.build(repo, GOAL, scratch=tmp_path / "s2", include=[f"experiments/{GOAL}/ledger.md"])


# ---- T5: the prompt (G-A1) -----------------------------------------------------------------------------------------

def test_the_prompt_equals_the_template_with_only_the_named_fields_filled(tmp_path):
    repo = make_repo(tmp_path)
    res = package.build(repo, GOAL, scratch=tmp_path / "scratch")
    fields = package.prompt_fields(res.manifest, "../scratch")
    assert set(fields) == set(package.FIELDS)
    # put the placeholders back: the result is the template, byte for byte
    back = res.prompt
    for name in sorted(package.FIELDS, key=lambda n: -len(fields[n])):
        back = back.replace(fields[name], "{{" + name + "}}")
    template = (repo / "docs" / "agents" / "athena-prompt.md").read_text(encoding="utf-8")
    assert back == template
    assert "{{" not in res.prompt
    assert package.check_prompt(res.prompt, template, fields) is True


def test_the_template_names_exactly_the_allowed_fields():
    assert set(re.findall(r"\{\{(\w+)\}\}", TEMPLATE)) == set(package.FIELDS)


def test_a_template_with_an_unknown_field_is_refused():
    with pytest.raises(package.PackageError, match="notes"):
        package.render(TEMPLATE + "\n{{notes}}\n", {n: "x" for n in package.FIELDS})


def test_check_prompt_catches_an_added_sentence():
    fields = {n: f"<{n}>" for n in package.FIELDS}
    good = package.render(TEMPLATE, fields)
    assert package.check_prompt(good, TEMPLATE, fields)
    assert not package.check_prompt(good + "\nHint: look at the shell thickness.\n", TEMPLATE, fields)


# ---- T7's plant ----------------------------------------------------------------------------------------------------

def test_plant_appends_to_the_scratch_only_on_round_one_and_the_manifest_says_so(tmp_path):
    plant = "files:\n  - path: package/claims.md\n    append: \"2. C2: planted.\\n\"\n"
    repo = make_repo(tmp_path)
    # a fresh goal with no review yet: round 1
    git(repo, "rm", "-q", f"experiments/{GOAL}/reviews/review-1.md")
    git(repo, "commit", "-q", "-m", "no review")
    (repo / "tools" / "agents" / "plants" / f"{GOAL}.yaml").write_text(plant, encoding="utf-8")
    git(repo, "commit", "-q", "-am", "plant")
    res = package.build(repo, GOAL, scratch=tmp_path / "scratch", plant=True)
    assert res.manifest["round"] == 1 and res.manifest["planted"] is True
    assert (tmp_path / "scratch" / "experiments" / GOAL / "package" / "claims.md").read_text(encoding="utf-8").endswith("2. C2: planted.\n")
    assert (repo / "experiments" / GOAL / "package" / "claims.md").read_text(encoding="utf-8") == "1. C1: the answer is 42.\n"
    with pytest.raises(package.PackageError, match="round 1"):
        package.build(repo, GOAL, scratch=tmp_path / "s2", plant=True, round_no=2)


# ---- T4 and G-A3: the verdicts and the stop rule -------------------------------------------------------------------

def review(rows, tail=""):
    table = "\n".join(f"| {c} | {v} | because |" for c, v in rows)
    return f"# Review\n\nText.\n\n## Verdicts\n\n| claim | verdict | reason |\n|---|---|---|\n{table}\n{tail}"


def write_reviews(goal_dir, *reviews_):
    rd = goal_dir / "reviews"
    rd.mkdir(parents=True, exist_ok=True)
    for i, text in enumerate(reviews_, 1):
        (rd / f"review-{i}.md").write_text(text, encoding="utf-8")


def test_the_verdict_table_parses():
    got = verdicts.parse(review([("C1", "upheld"), ("C2", "refuted"), ("C3", "Weakened"), ("C4", "untested")]))
    assert got == {"C1": "upheld", "C2": "refuted", "C3": "weakened", "C4": "untested"}


@pytest.mark.parametrize("bad, match", [
    ("# Review\n\nno table\n", "no ## Verdicts"),
    (review([("C1", "probably")]), "probably"),
    (review([("C1", "upheld"), ("C1", "refuted")]), "twice"),
    ("## Verdicts\n\n| claim | verdict | reason |\n|---|---|---|\n", "empty"),
])
def test_a_malformed_verdict_table_is_an_error(bad, match):
    with pytest.raises(verdicts.VerdictError, match=match):
        verdicts.parse(bad)


def test_stable_when_no_verdict_changed_between_the_last_two_rounds(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "refuted"), ("C2", "upheld")]), review([("C1", "weakened"), ("C2", "upheld")]),
                  review([("C1", "weakened"), ("C2", "upheld")]))
    out = verdicts.decide(g, cap=4)
    assert out["decision"] == "stable" and out["rounds"] == 3 and out["changed"] == []


def test_a_new_claim_is_a_change(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "upheld")]), review([("C1", "upheld"), ("C2", "upheld")]))
    out = verdicts.decide(g, cap=4)
    assert out["decision"] == "continue" and out["changed"] == ["C2"]


def test_cap_when_the_round_cap_is_reached_without_a_stable_round(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "refuted")]), review([("C1", "weakened")]), review([("C1", "upheld")]))
    assert verdicts.decide(g, cap=3)["decision"] == "cap"
    assert verdicts.decide(g, cap=4)["decision"] == "continue"


def test_budget_when_the_review_phases_used_the_wall_clock_budget(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "refuted")]))
    assert verdicts.decide(g, cap=4, clock_minutes=91, budget_minutes=90)["decision"] == "budget"
    assert verdicts.decide(g, cap=4, clock_minutes=89, budget_minutes=90)["decision"] == "continue"


def test_stable_wins_over_cap_and_one_round_is_never_stable(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "upheld")]))
    assert verdicts.decide(g, cap=4)["decision"] == "continue"
    write_reviews(g, review([("C1", "upheld")]), review([("C1", "upheld")]))
    assert verdicts.decide(g, cap=2)["decision"] == "stable"


def test_a_gap_in_the_review_numbers_is_an_error(tmp_path):
    g = tmp_path / GOAL
    write_reviews(g, review([("C1", "upheld")]))
    (g / "reviews" / "review-3.md").write_text(review([("C1", "upheld")]), encoding="utf-8")
    with pytest.raises(verdicts.VerdictError, match="review-2"):
        verdicts.decide(g, cap=4)


def test_the_verdicts_command_reads_cap_and_budget_from_the_ticket_and_the_status_file(tmp_path, capsys):
    repo = make_repo(tmp_path)
    g = repo / "experiments" / GOAL
    write_reviews(g, review([("C1", "refuted")]), review([("C1", "weakened")]), review([("C1", "upheld")]))
    st = status.example(GOAL)
    (g / "status.json").write_text(json.dumps(st), encoding="utf-8")
    from agents import cli
    assert cli.main(["verdicts", GOAL, "--root", str(repo)]) == 0
    assert capsys.readouterr().out.splitlines()[0].startswith("cap ")         # the ticket's cap is 3
    st["clock"]["p3-review"]["minutes"] = 100                                 # with p2: over the ticket's 90 min
    (g / "status.json").write_text(json.dumps(st), encoding="utf-8")
    write_reviews(g, review([("C1", "refuted")]))
    for p in (g / "reviews").glob("review-[23].md"):
        p.unlink()
    assert cli.main(["verdicts", GOAL, "--root", str(repo)]) == 0
    assert capsys.readouterr().out.splitlines()[0].startswith("budget ")


# ---- T4: the status file (G-A4) ------------------------------------------------------------------------------------

def test_the_schema_accepts_the_example():
    jsonschema.validate(status.example(GOAL), SCHEMA)
    for ex in SCHEMA.get("examples", []):
        jsonschema.validate(ex, SCHEMA)
    assert SCHEMA.get("examples"), "the schema carries its example"


@pytest.mark.parametrize("mutate, field", [
    (lambda d: d.pop("phase"), "phase"),
    (lambda d: d.__setitem__("phase", "p5-party"), "p5-party"),
    (lambda d: d["approaches"][0].__setitem__("state", "great"), "great"),
    (lambda d: d["approaches"][0].__setitem__("athena", "maybe"), "maybe"),
    (lambda d: d.__setitem__("questions", ["q"] * 6), "questions"),
    (lambda d: d.__setitem__("updated", "2026-12-08T10:00:00Z"), "updated"),
    (lambda d: d.__setitem__("updated_commit", "not-a-sha"), "not-a-sha"),
])
def test_the_schema_rejects_each_mutation(mutate, field):
    d = copy.deepcopy(status.example(GOAL))
    mutate(d)
    with pytest.raises(jsonschema.ValidationError, match=field):
        jsonschema.validate(d, SCHEMA)


def test_status_check_passes_the_example_and_names_each_problem(tmp_path):
    repo = make_repo(tmp_path)
    g = repo / "experiments" / GOAL
    good = status.example(GOAL)
    (g / "status.json").write_text(json.dumps(good, indent=2), encoding="utf-8")
    assert status.check(repo, GOAL) == []
    bad = copy.deepcopy(good)
    bad["goal"] = "dg-901-other"
    bad["approaches"].append(dict(bad["approaches"][0]))
    bad["approaches"][0]["links"] = ["/abs/path.md", "experiments/missing.md"]
    (g / "status.json").write_text(json.dumps(bad), encoding="utf-8")
    problems = "\n".join(status.check(repo, GOAL))
    for word in ("dg-901-other", "A1 twice", "/abs/path.md", "experiments/missing.md"):
        assert word in problems


def test_status_check_of_a_missing_file_says_so(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "experiments" / GOAL / "status.json").unlink()
    assert "no status.json" in status.check(repo, GOAL)[0]


# ---- T3: the ticket ------------------------------------------------------------------------------------------------

def test_the_ticket_front_matter_parses_and_the_template_is_a_valid_ticket(tmp_path):
    t = ticket.parse(TICKET)
    assert t["id"] == GOAL and t["budget"]["rounds"] == 3 and t["athena_model"] == "opus"
    tpl = (ROOT / "docs" / "briefs" / "daedalus" / "TEMPLATE.md").read_text(encoding="utf-8")
    assert ticket.parse(tpl, template=True)["placement"] in ("cloud", "pc")


@pytest.mark.parametrize("patch, match", [
    (("athena_model: opus", "athena_model: fable"), "same model"),
    (("placement: cloud", "placement: pc"), "placement_reason"),
    (("placement: cloud", "placement: laptop"), "placement"),
    (("  rounds: 3", "  rounds: 0"), "rounds"),
    (("id: dg-900-fixture", "id: goal-1"), "id"),
])
def test_a_bad_ticket_is_refused(patch, match):
    with pytest.raises(ticket.TicketError, match=match):
        ticket.parse(TICKET.replace(*patch))


# ---- T5: new ---------------------------------------------------------------------------------------------------------

def test_new_creates_the_goal_layout_and_a_status_file_that_passes_the_check(tmp_path):
    repo = tmp_path / "r"
    (repo / "docs" / "briefs" / "daedalus").mkdir(parents=True)
    (repo / "CONVENTIONS.md").write_text("x", encoding="utf-8")
    (repo / "docs" / "briefs" / "daedalus" / f"{GOAL}.md").write_text(TICKET, encoding="utf-8")
    made = layout.new(repo, GOAL, commit="0" * 40)
    g = repo / "experiments" / GOAL
    for rel in ("proposal.md", "ledger.md", "ideas.md", "status.json", "package/claims.md", "reviews/.gitkeep",
                "responses/.gitkeep", "memos/.gitkeep", "tests/.gitkeep"):
        assert (g / rel).is_file(), rel
    assert "## Joe" in (g / "proposal.md").read_text(encoding="utf-8")
    st = json.loads((g / "status.json").read_text(encoding="utf-8"))
    assert st["phase"] == "p1-explore" and st["models"] == {"daedalus": "fable", "athena": "opus"} and st["placement"] == "cloud"
    assert status.check(repo, GOAL) == []
    assert len(made) == 9
    with pytest.raises(layout.LayoutError, match="exists"):
        layout.new(repo, GOAL, commit="0" * 40)


# ---- T6: the PC idle gate --------------------------------------------------------------------------------------------

def test_wait_idle_uses_its_own_folder_windows_counters_and_the_brief_defaults():
    text = (ROOT / "tools" / "agents" / "wait-idle.ps1").read_text(encoding="utf-8")
    assert "$PSScriptRoot" in text and "Get-Counter" in text
    assert re.search(r"\[double\]\$Threshold\s*=\s*25\b", text)
    assert re.search(r"\[int\]\$IntervalMinutes\s*=\s*5\b", text)
    assert re.search(r"\[double\]\$LimitHours\s*=\s*3\b", text)
    assert re.search(r"\[int\]\$SampleSeconds\s*=\s*30\b", text)
    assert "--all" in text and "exit 1" in text
    assert not re.search(r"[A-Za-z]:\\\\|[A-Za-z]:\\[A-Za-z]|/home/|/Users/", text), "no absolute path"


# ---- fy wiring -------------------------------------------------------------------------------------------------------

def test_fy_agents_is_wired():
    sys.path.insert(0, str(ROOT / "tools"))
    from fy import cli as fy_cli
    assert "agents" in fy_cli.build_parser()._subparsers._group_actions[0].choices


BRIEF2 = ROOT / "docs" / "briefs" / "architecture" / "agent-team-brief2.md"


@pytest.mark.skipif(not BRIEF2.is_file(), reason="agent team brief 2 has been replaced")
def test_g_b3_claude_md_carries_t10s_paragraph_verbatim_after_tracks():
    """Brief 2, T10 and G-B3: the quoted Agents paragraph, byte for byte, directly after the Tracks paragraph. Its last sentence, the rule
    on merging a goal's branch, is Joe's ruling of 2026-12-22 (memo 146) and no longer the brief's."""
    want = next(ln[2:] for ln in BRIEF2.read_text(encoding="utf-8").splitlines() if ln.startswith("> Agents. Sessions run as one of four roles"))
    paras = (ROOT / "CLAUDE.md").read_text(encoding="utf-8").split("\n\n")
    i = next(k for k, p in enumerate(paras) if p.startswith("Tracks. "))
    brief_rule = "Nothing on an `exp/daedalus-*` branch merges to main except through a Hephaestus integration brief."
    assert want.endswith(brief_rule)
    kept = want[:-len(brief_rule)]
    assert paras[i + 1].startswith(kept)
    assert paras[i + 1][len(kept):] == ("A goal's `experiments/<id>/` reaches main when Joe merges its pull request and is read-only from then on; "
                                        "its results enter anything else only through a Hephaestus brief.")


def test_g_b3_conventions_carries_every_agent_row():
    """Brief 2, T10 and G-B3: brief 1 T11's rows less `.fy-cache/agents/` (dropped by brief 2) and `docs/agents/reports/` (no brief
    creates it; memo 98b asks Joe), plus `experiments/<id>/status.json`, the Agents tab and `fy agents fetch`."""
    text = (ROOT / "CONVENTIONS.md").read_text(encoding="utf-8")
    rows = {m.group(1): m.group(0) for m in re.finditer(r"^\| `([^`]+)` \|.*$", text, re.M)}
    for d in ("docs/agents/", "docs/audits/", "docs/briefs/daedalus/", "tools/agents/", "experiments/<id>/"):
        assert d in rows, d
    assert "status.json" in rows["experiments/<id>/"] and "exp/daedalus-<id>" in rows["experiments/<id>/"]
    assert "audit/<n>" in rows["docs/audits/"] and "heimdall-prompt.md" in rows["docs/audits/"] and "Heimdall" in rows["docs/audits/"]
    assert "`fy agents fetch`" in rows["tools/agents/"]
    assert "Agents tab" in rows["tools/ui/"]
    assert ".fy-cache/agents/" not in rows
    assert "docs/agents/frozen.md" in text and "Frozen and negotiable" in text
