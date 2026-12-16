"""
The Tests page's server side (workbench brief 1, T11; tools/ui/testsview.py): the last outcome of every test file as tools/testkit recorded it
in .fy-cache/ (gitignored, per clone), read-only: Joe allowed this third gitignored area on 2026-12-15 (memo 126b, decision 1). The page
is the Tools menu's "Tests" (static/tools.js); its browser side is in tests/test_workbench.py.

Run from the repo root:
    python -m pytest tests/test_ui_testsview.py
"""
import json

from rmhelp import REPO, leaf, make

from ui import server as ui_server
from ui import testsview

HOST = {"Host": "127.0.0.1:8765"}


def _rec(outcomes, wall, untraceable=(), children=()):
    return {"outcomes": outcomes, "seconds": wall * 0.9, "wall": wall, "untraceable": list(untraceable), "children": list(children), "reads": {"x": "y"}}


def _root(tmp_path, holes=None, last_all=True):
    root = make(tmp_path / "r", {"rm.root": {"title": "Top"}, "rm.a": leaf("rm.root")})
    c = root / ".fy-cache"
    c.mkdir()
    files = {
        "tests/test_fast.py": _rec({"tests/test_fast.py::a": "passed", "tests/test_fast.py::b": "skipped"}, 1.5),
        "tests/test_slow.py": _rec({"tests/test_slow.py::a": "passed", "tests/test_slow.py::b": "xfailed"}, 90.0),
        "tests/test_broken.py": _rec({"tests/test_broken.py::a": "failed", "tests/test_broken.py::b": "passed", "tests/test_broken.py::c": "error"}, 3.0),
        "tests/test_shell.py": _rec({"tests/test_shell.py::a": "passed"}, 2.0, untraceable=["child process: cmd"]),
        "tests/test_browser.py": _rec({"tests/test_browser.py::a": "passed"}, 5.0, children=["ui-browser"]),
    }
    (c / "deps.json").write_text(json.dumps({"schema": "fy-deps/1", "files": files}), encoding="utf-8")
    if last_all:
        (c / "last-all.json").write_text(json.dumps({"schema": "fy-last-all/1", "head": "e591e856d780" + "0" * 28, "tree_key": "k",
                                                     "outcomes": {"a::1": "passed", "a::2": "failed", "a::3": "skipped"}}), encoding="utf-8")
    if holes is not None:
        (c / "trace-holes.txt").write_text(holes, encoding="utf-8")
    (c / "msg.txt").write_text("a scratch file: not read", encoding="utf-8")
    return root


def test_t11_a_missing_cache_says_which_command_writes_it(tmp_path):
    root = make(tmp_path / "r", {"rm.root": {"title": "Top"}})
    d = testsview.tests_doc(root)
    assert d["exists"] is False and d["files"] == [] and "fy test" in d["message"] and ".fy-cache/deps.json" in d["message"]


def test_t11_each_file_counts_its_outcomes_failing_first_then_untraceable_then_longest(tmp_path):
    d = testsview.tests_doc(_root(tmp_path))
    assert [f["file"] for f in d["files"]] == ["tests/test_broken.py", "tests/test_shell.py", "tests/test_slow.py", "tests/test_browser.py", "tests/test_fast.py"]
    broken = d["files"][0]
    assert broken["counts"] == {"passed": 1, "failed": 1, "error": 1, "skipped": 0, "xfailed": 0, "xpassed": 0}
    assert d["files"][1]["untraceable"] == ["child process: cmd"] and d["files"][3]["children"] == ["ui-browser"]
    assert d["totals"] == {"files": 5, "tests": 9, "passed": 5, "failed": 1, "error": 1, "skipped": 1, "xfailed": 1, "xpassed": 0, "untraceable": 1}
    assert "reads" not in broken  # what a file read is the testkit's business, not the page's


def test_t11_the_last_full_run_and_its_holes(tmp_path):
    d = testsview.tests_doc(_root(tmp_path, holes="TRACE HOLE tests/test_x.py::a: its file's record held\n  reads: a.py\n"))
    assert d["last_all"] == {"head": "e591e856d780", "tests": 3, "failed": 1, "is_head": None}  # the fixture is no git repo: unknown
    assert d["holes"] == ["TRACE HOLE tests/test_x.py::a: its file's record held", "  reads: a.py"]
    d = testsview.tests_doc(_root(tmp_path / "b", last_all=False))
    assert d["last_all"] is None and d["holes"] == []


def test_t11_the_last_full_run_says_whether_it_ran_on_this_checkouts_head(tmp_path):
    import subprocess
    root = _root(tmp_path)
    for args in (("init", "-q"), ("config", "user.email", "t@example.com"), ("config", "user.name", "t"), ("add", "roadmap"), ("commit", "-q", "-m", "x")):
        subprocess.run(["git", *args], cwd=root, check=True, capture_output=True)
    assert testsview.tests_doc(root)["last_all"]["is_head"] is False
    head = subprocess.run(["git", "rev-parse", "HEAD"], cwd=root, check=True, capture_output=True, text=True).stdout.strip()
    (root / ".fy-cache" / "last-all.json").write_text(json.dumps({"head": head, "outcomes": {}}), encoding="utf-8")
    assert testsview.tests_doc(root)["last_all"]["is_head"] is True


def test_t11_a_cache_that_does_not_parse_is_named_not_hidden(tmp_path):
    root = _root(tmp_path)
    (root / ".fy-cache" / "deps.json").write_text("{not json", encoding="utf-8")
    d = testsview.tests_doc(root)
    assert d["exists"] is True and d["files"] == [] and "deps.json" in d["message"] and "fy test" in d["message"]


def test_t11_the_route_serves_it_get_only(tmp_path):
    app = ui_server.App(_root(tmp_path), port=8765, token="t", opener=lambda p: None)
    r = app.handle("GET", "/api/ui/tests", HOST)
    assert r.status == 200 and json.loads(r.body)["totals"]["files"] == 5
    assert app.handle("POST", "/api/ui/tests", {**HOST, "X-Roadmap-Token": "t"}).status == 405


def test_t11_the_module_reads_three_named_files_and_writes_nothing():
    text = (REPO / "tools" / "ui" / "testsview.py").read_text(encoding="utf-8")
    for bad in ("write_text", "write_bytes", "open(", "unlink", "mkdir", "glob(", "iterdir("):
        assert bad not in text, bad
    assert 'FILES = ("deps.json", "last-all.json", "trace-holes.txt")' in text


def test_t11_conventions_names_the_third_gitignored_area():
    text = (REPO / "CONVENTIONS.md").read_text(encoding="utf-8")
    ui = next(l for l in text.splitlines() if l.startswith("| `tools/ui/` |"))
    assert "`.fy-cache/deps.json`, `last-all.json` and `trace-holes.txt`" in ui and "memo 126b" in ui
