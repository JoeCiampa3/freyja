"""
Thread T8: the pre-commit hook builds the thread after the roadmap and stages its outputs, in a throwaway repository, as the roadmap's hook
test does.

    python -m pytest tests/test_thread_hook.py
"""
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
from thread_help import REPO, edit_record, edit_snapshot, make_root, write_record

# ---- the hook

SH = shutil.which("sh") or next((p for p in (r"C:\Program Files\Git\bin\sh.exe", r"C:\Program Files\Git\usr\bin\sh.exe") if Path(p).exists()), None)


def git(root, *args, env=None, check=True):
    return subprocess.run(["git", *args], cwd=root, capture_output=True, text=True, encoding="utf-8", check=check, env=env)


def _tools_ignore(d, names):
    """What the copy of tools/ leaves out: the bytecode caches, and the desktop shell's gitignored build output (tools/workbench/target and
    gen, gigabytes with paths past Windows' 260-character limit; workbench brief 1, T1)."""
    skip = {"__pycache__"} | ({"target", "gen"} if Path(d) == REPO / "tools" / "workbench" else set())
    return [n for n in names if n in skip]


@pytest.fixture
def repo(tmp_path):
    """A throwaway repository: its own tools/, the hook, a tiny model and snapshot, valid thread records and a valid roadmap."""
    from rmhelp import leaf, make
    root = tmp_path / "r"
    make_root(root)
    (root / "CONVENTIONS.md").write_text("marker\n")
    shutil.copytree(REPO / "tools", root / "tools", ignore=_tools_ignore)
    shutil.copytree(REPO / "docs" / "schemas", root / "docs" / "schemas")
    (root / "sim" / "scripts").mkdir(parents=True, exist_ok=True)
    shutil.copy(REPO / "sim" / "scripts" / "pre_processor.py", root / "sim" / "scripts" / "pre_processor.py")
    shutil.copytree(REPO / ".githooks", root / ".githooks")
    shutil.copy(REPO / ".gitignore", root / ".gitignore")
    make(root, {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "config", "core.hooksPath", ".githooks")
    return root


@pytest.mark.skipif(SH is None, reason="no POSIX sh available to run a git hook")
def test_the_hook_builds_the_thread_stages_its_outputs_and_blocks_on_errors(repo):
    env = {**os.environ, "FREYJA_PYTHON": sys.executable}
    git(repo, "add", ".gitignore", "CONVENTIONS.md", "tools", "docs", "sim", ".githooks", "roadmap/nodes", "params", "thread/records", "decisions", "checks")
    r = git(repo, "commit", "-q", "-m", "first", env=env, check=False)
    assert r.returncode == 0, r.stdout + r.stderr
    tracked = git(repo, "ls-files").stdout.split()
    for want in ("thread/STATUS.md", "thread/graph.json", "thread/derived/seg.thigh.json", "thread/dossiers/seg.thigh.md", "roadmap/state.json"):
        assert want in tracked, want
    assert git(repo, "status", "--porcelain").stdout.strip() == ""
    # a broken record blocks the commit, with the error text, and the generated files are not touched
    before = (repo / "thread" / "STATUS.md").read_bytes()
    edit_record(repo, "part.base.p2", housed_in="seg.nowhere")
    git(repo, "add", "thread/records")
    r = git(repo, "commit", "-q", "-m", "broken", env=env, check=False)
    assert r.returncode != 0 and "ref-unresolved" in r.stdout + r.stderr
    assert (repo / "thread" / "STATUS.md").read_bytes() == before
    assert git(repo, "log", "--oneline").stdout.count("\n") == 1


# ---- pipeline guards brief 1, T3: the hook builds what is committed (memo 91 finding 4) ----------------------------------------------------


def _first_commit(repo):
    env = {**os.environ, "FREYJA_PYTHON": sys.executable}
    git(repo, "add", ".gitignore", "CONVENTIONS.md", "tools", "docs", "sim", ".githooks", "roadmap/nodes", "params", "thread/records", "decisions", "checks")
    r = git(repo, "commit", "-q", "-m", "first", env=env, check=False)
    assert r.returncode == 0, r.stdout + r.stderr
    return env


def _commit_a_note(repo, env):
    """A commit of one staged file that is not a thread input: the thread's inputs sit unstaged beside it."""
    (repo / "note.txt").write_text("a note\n", encoding="utf-8")
    git(repo, "add", "note.txt")
    return git(repo, "commit", "-q", "-m", "note", env=env, check=False)


@pytest.mark.skipif(SH is None, reason="no POSIX sh available to run a git hook")
def test_a_commit_is_refused_when_a_thread_input_has_unstaged_changes_and_the_files_are_named(repo):
    env = _first_commit(repo)
    heads = git(repo, "rev-parse", "HEAD").stdout
    before = (repo / "thread" / "STATUS.md").read_bytes()
    edit_record(repo, "part.base.p2", purpose="Changed after the last commit, and not staged.")          # a record the build reads
    edit_snapshot(repo, "thigh_right_mass", "9.5")                                                         # and the snapshot
    r = _commit_a_note(repo, env)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "thread/records/part.base.p2.yaml" in out and "params/snapshot.csv" in out, out
    assert "unstaged" in out and "git add" in out and "stash" in out, out                                  # it says what to do
    assert git(repo, "rev-parse", "HEAD").stdout == heads                                                  # no commit was made
    assert (repo / "thread" / "STATUS.md").read_bytes() == before                                          # and nothing was built or staged


@pytest.mark.skipif(SH is None, reason="no POSIX sh available to run a git hook")
def test_staged_inputs_unrelated_unstaged_files_and_an_unrelated_untracked_file_do_not_block(repo):
    env = _first_commit(repo)
    edit_record(repo, "part.base.p2", purpose="Changed and staged.")
    git(repo, "add", "thread/records/part.base.p2.yaml")                                                    # staged: the build and the commit agree
    (repo / "docs" / "scratch.md").write_text("an untracked note\n", encoding="utf-8")                     # untracked, not read by the build
    (repo / "CONVENTIONS.md").write_text("marker, edited and left unstaged\n", encoding="utf-8")           # tracked and unstaged, but not read by the build
    r = _commit_a_note(repo, env)
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.skipif(SH is None, reason="no POSIX sh available to run a git hook")
def test_a_new_untracked_record_the_build_would_read_blocks_too(repo):
    env = _first_commit(repo)
    import yaml
    doc = yaml.safe_load((repo / "thread" / "records" / "part.base.p2.yaml").read_text(encoding="utf-8"))
    write_record(repo, **{**doc, "id": "part.base.p9"})                                                     # a valid record, so the refusal is the guard's and not a build error
    r = _commit_a_note(repo, env)
    out = r.stdout + r.stderr
    assert r.returncode != 0 and "thread/records/part.base.p9.yaml" in out and "unstaged changes or are not tracked yet" in out, out


def test_the_read_set_names_the_records_the_stamps_the_snapshot_the_model_and_the_addressed_files(repo):
    sys.path.insert(0, str(REPO / "tools"))
    from thread import readset
    git(repo, "add", "-A")
    files = readset.read_set(repo)
    assert "thread/records/part.base.p2.yaml" in files and "params/snapshot.csv" in files and "sim/models/freyja.xml" in files
    assert "thread/STATUS.md" not in files and "thread/derived/seg.thigh.json" not in files and "CONVENTIONS.md" not in files   # generated or not read


def test_the_hook_text_builds_the_thread_after_the_roadmap_and_keeps_the_roadmap_lines():
    hook = (REPO / ".githooks" / "pre-commit").read_text(encoding="utf-8")
    assert hook.index("roadmap build") < hook.index("thread build")
    assert "git add -- roadmap/state.json roadmap/STATUS.md" in hook and "thread/derived" in hook and "\r" not in hook


# ---- fy state

def test_the_state_line_counts_records_work_items_rework_and_errors(tmp_path):
    from thread import fixture
    sys.path.insert(0, str(REPO / "tools"))
    import state
    recs = REPO / "thread" / "records"
    from thread import build
    b = build.build_root(REPO)  # the repo's rework count is whatever its stamps make it today (memo 111): the line must report it, not be 0
    rework = sum(w["status"] in ("stale", "drifted", "unknown") for w in b.work.values())
    assert state.thread_line(REPO).startswith(f"Thread: {len(list(recs.glob('*.yaml')))} records | {len(list(recs.glob('work.*.yaml')))} work items | rework {rework} | errors 0")
    fixture.generate(tmp_path / "f", 0)
    assert state.thread_line(tmp_path / "f") == "Thread: 46 records | 6 work items | rework 3 | errors 0"
    edit_record(tmp_path / "f", "part.hip.m1", housed_in="seg.nowhere")
    assert state.thread_line(tmp_path / "f") == "Thread: 46 records | 6 work items | rework 0 | errors 1"
    (tmp_path / "e").mkdir()
    assert state.thread_line(tmp_path / "e") == "Thread: no thread/"


def test_the_state_file_has_the_thread_line_right_after_the_roadmap_line():
    sys.path.insert(0, str(REPO / "tools"))
    import state
    text = state.generate(REPO, run=False)
    lines = text.splitlines()
    i = next(n for n, ln in enumerate(lines) if ln.startswith("Roadmap: "))
    assert lines[i + 1].startswith("Thread: ")
    assert len(lines) <= state.MAX_LINES
