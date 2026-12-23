"""
tools/testkit/share.py: test-result records and rebuild attestations shared between clones through a directory (FY_SHARE_DIR), so that a fresh
cloud container reuses what an earlier one ran instead of running every file (memo 111).

A shared record is adopted only when deps.reason holds it on this tree, the same rule a local record meets; only passing, traceable records
are published; records are kept apart by platform and Python version. Every case runs in throwaway git repositories:
    python -m pytest tests/test_testkit_share.py
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from testkit import attest, deps, runner, share  # noqa: E402

READS = """import pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_reads_{name}():
    assert (ROOT / "src" / "{name}.txt").read_text() != "bad"
"""


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


@pytest.fixture(autouse=True)
def _controls(monkeypatch):
    monkeypatch.delenv("FY_NO_TRACE", raising=False)
    monkeypatch.delenv(share.ENV, raising=False)


@pytest.fixture()
def origin(tmp_path):
    """A repo with tests/test_a.py (reads src/a.txt) and tests/test_b.py (reads src/b.txt)."""
    root = tmp_path / "origin"
    for d in ("src", "tests"):
        (root / d).mkdir(parents=True)
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n")
    (root / ".gitignore").write_text(".fy-cache/\n__pycache__/\n")
    for n in ("a", "b"):
        (root / "src" / f"{n}.txt").write_text(n)
        (root / "tests" / f"test_{n}.py").write_text(READS.format(name=n))
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def clone(origin, tmp_path, name):
    dest = tmp_path / name
    subprocess.run(["git", "clone", "-q", "-c", "core.autocrlf=false", str(origin), str(dest)], check=True, capture_output=True)
    return dest


def go(root, shared=None):
    said = []
    res = runner.Runner(root, say=said.append, jobs=2, share_dir=shared).run("changed")
    return res, said


def test_a_fresh_clone_of_the_same_tree_adopts_every_shared_record_and_runs_nothing(origin, tmp_path):
    store = tmp_path / "store"
    first, _ = go(origin, store)
    assert set(first.ran) == {"tests/test_a.py", "tests/test_b.py"} and first.ok
    second, said = go(clone(origin, tmp_path, "c1"), store)
    assert second.ran == {} and set(second.reused) == {"tests/test_a.py", "tests/test_b.py"}
    assert any(line.startswith("testkit: 2 files adopted from the shared records") for line in said), said


def test_a_shared_record_whose_reads_changed_is_not_adopted(origin, tmp_path):
    store = tmp_path / "store"
    go(origin, store)
    c = clone(origin, tmp_path, "c1")
    (c / "src" / "a.txt").write_text("a2")
    res, said = go(c, store)
    assert set(res.ran) == {"tests/test_a.py"} and set(res.reused) == {"tests/test_b.py"}
    assert "run   tests/test_a.py: no record" in said


def test_a_failing_file_is_not_published_and_runs_again_in_the_next_clone(origin, tmp_path):
    store = tmp_path / "store"
    (origin / "src" / "b.txt").write_text("bad")
    git(origin, "commit", "-q", "-am", "bad b")
    assert not go(origin, store)[0].ok
    assert share.candidates(store, "tests/test_b.py") == [] and len(share.candidates(store, "tests/test_a.py")) == 1
    res, _ = go(clone(origin, tmp_path, "c1"), store)
    assert set(res.ran) == {"tests/test_b.py"}


def test_without_a_share_directory_nothing_is_read_or_written(origin, tmp_path, monkeypatch):
    go(origin)
    assert not any(p.name == "store" for p in tmp_path.iterdir())
    monkeypatch.setenv(share.ENV, str(tmp_path / "store"))  # the variable is what fy test and fy state use
    go(origin)
    assert len(share.candidates(tmp_path / "store", "tests/test_a.py")) == 1


def test_records_are_kept_apart_by_platform_and_python_and_deduplicated_by_their_keys(origin, tmp_path):
    store = tmp_path / "store"
    go(origin, store)
    go(origin, store)  # the same keys again: no second copy
    tag = f"{sys.platform}-py{sys.version_info[0]}.{sys.version_info[1]}.{sys.version_info[2]}"
    assert share.tag() == tag
    assert len(list((store / tag / "deps").rglob("*.json.gz"))) == 2


def test_each_file_keeps_at_most_keep_records_newest_first(tmp_path):
    store = tmp_path / "store"
    for i in range(share.KEEP + 3):
        rec = {"reads": {"src/a.txt": str(i)}, "outcomes": {"t::x": "passed"}, "untraceable": [], "seconds": 1.0, "wall": 1.0}
        share.publish_record(store, "tests/test_a.py", rec)
        newest = share.candidates(store, "tests/test_a.py")[0]
        os.utime(newest[0], (1_000_000 + i, 1_000_000 + i))  # filesystems with coarse modification times
    kept = share.candidates(store, "tests/test_a.py")
    assert len(kept) == share.KEEP
    assert kept[0][1]["reads"]["src/a.txt"] == str(share.KEEP + 2)


def test_an_attestation_that_holds_is_adopted_and_one_that_does_not_is_left(origin, tmp_path):
    store = tmp_path / "store"
    (origin / "gen.py").write_text("print('gen')\n")
    (origin / "out.txt").write_text("built from a\n")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "gen")
    raw = {"r": {str(origin / "src" / "a.txt")}, "w": {str(origin / "out.txt")}, "l": set(), "m": set(), "p": {}, "g": set(), "u": set(),
           "c": set(), "processes": 1}
    assert attest._write_attestations(origin, raw, "gen.py", say=lambda m: None) == ["out.txt"]
    assert share.publish_attestations(origin, store) == 1
    good = clone(origin, tmp_path, "c1")
    assert share.adopt_attestations(good, store) == ["out.txt"]
    assert attest.stale(good, json.loads(attest.attestation_path(good, "out.txt").read_text()), "out.txt") is None
    bad = clone(origin, tmp_path, "c2")
    (bad / "src" / "a.txt").write_text("a2")
    assert share.adopt_attestations(bad, store) == []
    assert not attest.attestation_path(bad, "out.txt").exists()


def test_a_published_record_leaves_out_bytecode_cache_paths_which_depend_on_which_file_ran_first(tmp_path):
    rec = {"reads": {"src/a.txt": "h", "tests/__pycache__/x.pyc": "h"}, "probes": {"tests/__pycache__": True, "src": True},
           "listings": {"tests/__pycache__": "h"}, "outcomes": {"t::x": "passed"}, "untraceable": []}
    share.publish_record(tmp_path, "tests/test_a.py", rec)
    got = share.candidates(tmp_path, "tests/test_a.py")[0][1]
    assert got["reads"] == {"src/a.txt": "h"} and got["probes"] == {"src": True} and got["listings"] == {}


def test_a_share_directory_whose_parent_is_missing_shares_nothing_and_the_run_goes_on(origin, tmp_path):
    res, said = go(origin, tmp_path / "no-such-mount" / "store")
    assert res.ok and set(res.ran) == {"tests/test_a.py", "tests/test_b.py"}
    assert not (tmp_path / "no-such-mount").exists()
    assert any("not shared" in line and "no-such-mount" in line for line in said), said


def test_a_shallow_clone_is_named_because_tests_that_read_history_differ_in_one(origin, tmp_path):
    (origin / "src" / "a.txt").write_text("a2")
    git(origin, "commit", "-q", "-am", "second")
    shallow = tmp_path / "shallow"
    subprocess.run(["git", "clone", "-q", "--depth", "1", f"file://{origin.as_posix()}", str(shallow)], check=True, capture_output=True)
    said = go(shallow)[1]
    assert any(line.startswith("testkit: this clone is shallow") for line in said), said
    assert not any(line.startswith("testkit: this clone is shallow") for line in go(origin)[1])


def test_the_test_processes_do_not_see_the_share_directory(origin, tmp_path, monkeypatch):
    """A test file that starts a runner of its own (tests/test_testkit.py, tests/test_state.py) must not adopt from, or publish its throwaway
    repositories' records into, the real shared folder: the runner removes FY_SHARE_DIR from the processes it starts (memo 111)."""
    (origin / "tests" / "test_env.py").write_text("import os\n\n\ndef test_env():\n    assert '%s' not in os.environ\n" % share.ENV)
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "env")
    monkeypatch.setenv(share.ENV, str(tmp_path / "store"))
    res, _ = go(origin)
    assert res.ok and "tests/test_env.py" in res.ran


def test_the_path_key_names_an_executable_in_the_running_pythons_prefix_by_its_place_there_so_each_clones_venv_keys_alike(tmp_path):
    """Each clone has its own .venv, so `python` on PATH resolves to a different absolute file in each, and every shared record failed on
    `environment variable PATH changed` in the first trial (memo 111). An executable under sys.prefix is keyed by its path inside it."""
    bindir = Path(sys.prefix) / ("Scripts" if os.name == "nt" else "bin")
    other = tmp_path / "elsewhere" / bindir.name
    other.mkdir(parents=True)
    exe = "python.exe" if os.name == "nt" else "python"
    shutil.copy(bindir / exe, other / exe) if (bindir / exe).exists() else None
    ours = deps._env_value("PATH", {"PATH": str(bindir)})
    assert "<sys.prefix>" in ours and sys.prefix not in ours
    assert deps._env_value("PATH", {"PATH": str(other)}) != ours  # a python outside the prefix is still its own file


def test_a_listing_leaves_out_what_a_run_leaves_behind(tmp_path):
    """memo 111's second trial: the producing clone's root listed MUJOCO_LOG.TXT and its tools/ listed __pycache__, a fresh clone's did not."""
    (tmp_path / "a.txt").write_text("a")
    before = deps.listing(tmp_path)
    (tmp_path / "__pycache__").mkdir()
    (tmp_path / "MUJOCO_LOG.TXT").write_text("log")
    assert deps.listing(tmp_path) == before
    (tmp_path / "b.txt").write_text("b")
    assert deps.listing(tmp_path) != before


def test_a_listing_leaves_out_the_checks_last_run_report_which_a_run_writes(tmp_path):
    """memo 111's third trial: 21 files' records listed checks/ with last_run.json in it (the checks write it during the run, gitignored),
    a fresh clone's checks/ has none. A read of it stays keyed."""
    (tmp_path / "checklib.py").write_text("x")
    before = deps.listing(tmp_path)
    (tmp_path / "last_run.json").write_text("{}")
    assert deps.listing(tmp_path) == before


def test_a_published_attestation_leaves_out_run_litter_too(origin, tmp_path):
    store = tmp_path / "store"
    (origin / "out.txt").write_text("o\n")
    (origin / "gen.py").write_text("g\n")
    git(origin, "add", "-A")
    git(origin, "commit", "-q", "-m", "gen")
    raw = {"r": {str(origin / "src" / "a.txt")}, "w": {str(origin / "out.txt")}, "l": set(), "m": set(),
           "p": {str(origin / "MUJOCO_LOG.TXT"): True}, "g": set(), "u": set(), "c": set(), "processes": 1}
    attest._write_attestations(origin, raw, "gen.py", say=lambda m: None)
    share.publish_attestations(origin, store)
    got = [share._load(p) for p in (store / share.tag() / "attest").rglob("*" + share.SUFFIX)]
    assert len(got) == 1 and "MUJOCO_LOG.TXT" not in got[0]["record"]["probes"]
    assert share.adopt_attestations(clone(origin, tmp_path, "c1"), store) == ["out.txt"]


def test_a_published_record_leaves_out_this_clones_own_cache_whose_attestations_are_adopted_on_their_own_terms():
    """A rebuild test reads its attestation in .fy-cache/attest/; a fresh clone adopts the shared attestation only when attest.stale holds it,
    and the test's record keys the generator's inputs as well, so the file's bytes are not a key between clones (memo 111)."""
    rec = {"reads": {".fy-cache/attest/data/x.json.json": "h", "src/a.txt": "h"}, "probes": {".fy-cache": True}, "outcomes": {"t": "passed"},
           "untraceable": []}
    got = share.portable(rec)
    assert got["reads"] == {"src/a.txt": "h"} and got["probes"] == {}


def test_a_shared_record_s_wall_orders_a_file_this_clone_has_no_record_of(tmp_path):
    """Memo 114: a fresh clone has no record to order its files by, so it took them alphabetically and could start its longest file last. The newest
    shared record of a file gives its wall time, whether or not that record holds on this tree; a local record still wins."""
    store = tmp_path / "store"
    for rel, wall in (("tests/test_a.py", 9.5), ("tests/test_b.py", 900.0)):
        share._store(store / share.tag() / "deps" / share._slug(rel) / ("k" + share.SUFFIX), {"file": rel, "record": {"wall": wall, "outcomes": {}}})
    hints = share.walls(store, ["tests/test_a.py", "tests/test_b.py", "tests/test_new.py"])
    assert hints == {"tests/test_a.py": {"wall": 9.5}, "tests/test_b.py": {"wall": 900.0}}
    local = {"tests/test_a.py": {"wall": 2000.0}}
    files = ["tests/test_a.py", "tests/test_b.py", "tests/test_c.py", "tests/test_new.py"]
    assert runner.order(files, runner.with_hints(local, share.walls(store, [f for f in files if f not in local]))) == [
        "tests/test_c.py", "tests/test_new.py", "tests/test_a.py", "tests/test_b.py"]
    assert share.walls(None, files) == {}


def test_ordering_and_adopting_read_no_older_record_than_they_need(tmp_path, monkeypatch):
    """Memo 135: with 236 files of up to KEEP records each on the network mount, reading them all took over two minutes before the first test."""
    store, d = tmp_path / "store", tmp_path / "store" / share.tag() / "deps" / "tests__test_a.py"
    for i in range(share.KEEP):
        share._dump(d / f"{i}{share.SUFFIX}", {"file": "tests/test_a.py", "record": {"wall": float(i), "outcomes": {"t": "passed"}}})
        os.utime(d / f"{i}{share.SUFFIX}", ns=(i * 10 ** 9, i * 10 ** 9))
    read, load = [], share._load
    monkeypatch.setattr(share, "_load", lambda p: read.append(p.name) or load(p))
    newest = f"{share.KEEP - 1}{share.SUFFIX}"
    assert share.walls(store, ["tests/test_a.py"]) == {"tests/test_a.py": {"wall": float(share.KEEP - 1)}} and read == [newest]
    read.clear()
    monkeypatch.setattr(deps, "reason", lambda rel, rec, tree: None)
    assert share.adopt(store, "tests/test_a.py", None)["wall"] == share.KEEP - 1 and read == [newest]
