"""
tools/testkit: the tree key, the worker count, the builds before a run, the tracer, the dependency records and the runner (test economy
brief 1), and the nightly script.

The runner's cases run in a throwaway git repository, so nothing here depends on this repo's own tests or reads its cache. Run from the
repo root:
    python -m pytest tests/test_testkit.py
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

import testkit  # noqa: E402

# A child the tracer cannot follow into (not Python, not git), present on every platform the suite runs on: Windows' cmd, a POSIX sh
# elsewhere (the Linux cloud has no cmd). The tracer names it by its executable's stem, so SHELL_ECHO[0] is also its recorded name.
SHELL_ECHO = ["cmd", "/c", "echo", "x"] if os.name == "nt" else ["sh", "-c", "echo x"]

TEST_FILE = """def test_plain():
    pass
"""


def git(root, *args):
    return subprocess.run(["git", *args], cwd=root, check=True, capture_output=True, text=True).stdout


@pytest.fixture(autouse=True)
def _runner_controls(monkeypatch):
    """The runner these tests start reads FY_NO_TRACE. An outer `FY_NO_TRACE=1 fy test --all` (G-B6) must not reach it: it failed 10
    of these tests and 2 of test_state.py's at the first G-B6 run."""
    monkeypatch.delenv("FY_NO_TRACE", raising=False)


@pytest.fixture()
def repo(tmp_path):
    root = tmp_path / "r"
    (root / "src").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "checks").mkdir()
    (root / "docs" / "memos").mkdir(parents=True)
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests checks\n")
    (root / ".gitignore").write_text(".fy-cache/\n__pycache__/\n.pytest_cache/\nignored.bin\n")
    (root / "src" / "a.txt").write_text("good")
    (root / "src" / "b.txt").write_text("b")
    (root / "other.txt").write_text("o")
    (root / "docs" / "memos" / "memo1.md").write_text("m\n")
    (root / "tests" / "test_x.py").write_text(TEST_FILE)
    (root / "checks" / "test_c.py").write_text("def test_check():\n    pass\n")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


# ---- the inputs marker is retired (test economy brief 1, T8) ----

def test_the_inputs_marker_its_skip_and_its_store_are_gone():
    """The dependency records reuse a result now (CONVENTIONS section 7), more narrowly than the marker did (memo 61 finding 5): nothing
    skips a test on a key of its own, no conftest registers a plugin, and no test names its inputs by hand."""
    assert not (REPO / "tools" / "testkit" / "plugin.py").exists()
    assert not (REPO / "tests" / "input_sets.py").exists()
    for name in ("inputs_key", "passed_store", "record_passes", "InputsError", "select", "INPUTS_FILE", "INPUTS_SCHEMA", "ALWAYS"):
        assert not hasattr(testkit, name), name
    assert not hasattr(runner, "_has_inputs_option")
    assert "--rerun-cached" not in (REPO / "tools" / "testkit" / "runner.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*inputs\(", (REPO / "pytest.ini").read_text(encoding="utf-8"), re.M)
    for conftest in ("tests/conftest.py", "checks/conftest.py"):
        text = (REPO / conftest).read_text(encoding="utf-8")
        assert "testkit.plugin" not in text and "rerun-cached" not in text, conftest
    marked = sorted(p.relative_to(REPO).as_posix() for d in ("tests", "checks") for p in (REPO / d).rglob("*.py")
                    if p.name != "test_testkit.py" and re.search(r"mark\.inputs\b|\binput_sets\b", p.read_text(encoding="utf-8")))
    assert marked == []


# ---- the tree key -----------------------------------------------------------------------------------------------------------------

def test_the_tree_key_follows_content_and_not_commits(repo):
    k0 = testkit.tree_key(repo)
    assert re.fullmatch(r"[0-9a-f]{64}", k0) and testkit.tree_key(repo) == k0
    (repo / "other.txt").write_text("changed")
    k1 = testkit.tree_key(repo)
    assert k1 != k0
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "edit")
    assert testkit.tree_key(repo) == k1  # committing what was in the working tree changes nothing
    (repo / "stray.txt").write_text("x")
    assert testkit.tree_key(repo) != k1  # an untracked file that git would track counts
    (repo / "stray.txt").unlink()
    (repo / "other.txt").unlink()
    assert testkit.tree_key(repo) not in (k0, k1)  # a deleted tracked file counts


def test_the_tree_key_ignores_memos_the_state_file_and_gitignored_files(repo):
    k0 = testkit.tree_key(repo)
    (repo / "docs" / "memos" / "memo1.md").write_text("edited\n")
    (repo / "docs" / "memos" / "memo2.md").write_text("new\n")
    (repo / "docs" / "STATE.md").write_text("state\n")
    (repo / "ignored.bin").write_text("x")
    assert testkit.tree_key(repo) == k0
    (repo / "docs" / "other.md").write_text("any other file under docs counts\n")
    assert testkit.tree_key(repo) != k0


# ---- the worker cap (shoulder-room brief, Amendment 1, T0a; memo 68 finding 4) ----

@pytest.mark.parametrize("cpus, expected", [(32, 12), (14, 12), (6, 4), (4, 2), (3, 1), (2, 1), (1, 1), (None, 1)])
def test_xdist_workers_are_two_fewer_than_the_logical_cpus_capped_at_twelve(monkeypatch, cpus, expected):
    """Memo 68: on 32 logical CPUs `-n auto` started 32 workers, which ran out of memory; 12 ran the suite in 205 s. Memo 88 (AA3): on the
    primary's 6 logical CPUs, 4 workers ran the full suite in 2951 s against 2957 s for 6, with 27% less summed per-file time, so the default
    leaves two CPUs free (Amendment 2, AB3). os.cpu_count() may return None, which counts as one CPU; the count is never below one."""
    monkeypatch.setattr(testkit.os, "cpu_count", lambda: cpus)
    monkeypatch.delenv("PYTEST_XDIST_AUTO_NUM_WORKERS", raising=False)
    assert testkit.MAX_WORKERS == 12
    assert testkit.workers() == expected
    assert testkit.parallel_args() == ("-n", str(expected), "--dist", "loadfile")


# ---- the builds before a suite run (test economy brief 1, T2) ----

def test_build_generated_writes_the_roadmaps_files_and_skips_what_the_root_does_not_have(tmp_path):
    from roadmap import fixture as roadmap_fixture
    root = tmp_path / "rm"
    roadmap_fixture.generate(20, root)
    assert not (root / "roadmap" / "STATUS.md").exists() and not (root / "thread").exists()
    said = []
    assert testkit.build_generated(root, say=said.append) == 0
    assert (root / "roadmap" / "STATUS.md").exists() and (root / "roadmap" / "state.json").exists()
    assert any("roadmap/STATUS.md" in s for s in said)
    assert testkit.build_generated(tmp_path / "empty", say=said.append) == 0  # neither roadmap/nodes/ nor thread/: nothing to build


def test_build_generated_fails_on_a_roadmap_error_and_says_why(tmp_path):
    from roadmap import fixture as roadmap_fixture
    root = tmp_path / "rm"
    roadmap_fixture.generate(20, root)
    node = root / "roadmap" / "nodes" / "rm.n001-wrist.md"
    node.write_text(node.read_text(encoding="utf-8").replace("parent: rm.n000-root", "parent: rm.nope"), encoding="utf-8")
    said = []
    assert testkit.build_generated(root, say=said.append) == 1
    assert said and "roadmap not built" in said[-1]
    assert not (root / "roadmap" / "STATUS.md").exists()


# ---- the tracer (test economy brief 1, T4) ------------------------------------------------------------------------------------------

from testkit import deps, trace  # noqa: E402


def traced(tmp_path, code, cwd=None, extra_env=None):
    """Run `code` in a Python process started as the runner starts a test file's: the shim first on PYTHONPATH, FY_TRACE naming a fresh
    record directory. Returns the merged trace (deps.collect)."""
    out = tmp_path / "trace"
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir()
    env = {k: v for k, v in os.environ.items() if k not in (trace.ENV, "PYTHONPATH")}
    env.update({trace.ENV: str(out), "PYTHONPATH": trace.SHIM}, **(extra_env or {}))
    r = subprocess.run([sys.executable, "-c", code], cwd=cwd or tmp_path, env=env, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return deps.collect(out)


def _has(paths, p) -> bool:
    return os.path.normcase(os.path.abspath(p)) in {os.path.normcase(os.path.abspath(x)) for x in paths}


@pytest.fixture()
def tree(tmp_path):
    t = tmp_path / "t"
    (t / "pkg").mkdir(parents=True)
    (t / "data.txt").write_text("d")
    (t / "listed").mkdir()
    (t / "listed" / "one").write_text("1")
    (t / "pkg" / "__init__.py").write_text("")
    (t / "pkg" / "mod.py").write_text("X = 1\n")
    return t


def test_the_tracer_records_reads_writes_listings_and_existence_probes(tmp_path, tree):
    code = (f"import os, pathlib, glob\nt = pathlib.Path({str(tree)!r})\n(t / 'data.txt').read_text()\n(t / 'out.txt').write_text('o')\n"
            "os.listdir(t / 'listed')\nglob.glob(str(t / 'pkg' / '*.py'))\n(t / 'absent.txt').exists()\nos.path.isfile(t / 'data.txt')\n")
    raw = traced(tmp_path, code)
    assert raw["processes"] == 1
    assert _has(raw["r"], tree / "data.txt") and not _has(raw["r"], tree / "out.txt")
    assert _has(raw["w"], tree / "out.txt")
    assert _has(raw["l"], tree / "listed") and _has(raw["l"], tree / "pkg")
    probes = {os.path.normcase(k): v for k, v in raw["p"].items()}
    assert probes[os.path.normcase(str(tree / "absent.txt"))] is False and probes[os.path.normcase(str(tree / "data.txt"))] is True
    assert not raw["u"] and not raw["g"]


PATH_PROBES = ("isfile", "isdir", "exists", "lexists", "islink", "isjunction")
PATHLIB_PROBES = ("exists", "is_file", "is_dir", "is_symlink", "is_junction", "lexists")  # lexists: exists(follow_symlinks=False)
if sys.version_info < (3, 12):  # Path.exists(follow_symlinks=) and is_junction are 3.12's (memo 131 finding 5; memo 135)
    PATHLIB_PROBES = tuple(n for n in PATHLIB_PROBES if n not in ("is_junction", "lexists"))


def test_the_os_path_and_pathlib_existence_functions_are_probes_recorded_with_whether_the_path_exists(tmp_path):
    """Tracer probes brief 1, T1. Since Python 3.12, Windows' ntpath answers isfile, isdir, exists, lexists, islink and isjunction in C
    (nt._path_isfile and the others), never through os.stat. Each is called through os.path and through pathlib on a present file, a
    present directory and an absent path, each its own path so that no probe hides another, and every probe records whether the path
    exists, whatever the function answered (isfile on a directory, islink on a plain file: the path exists)."""
    t = tmp_path / "p"
    t.mkdir()
    calls, expected = [], {}
    for via, names in (("os", PATH_PROBES), ("pl", PATHLIB_PROBES)):
        for name in names:
            for kind in ("file", "dir", "absent"):
                p = t / f"{via}_{name}_{kind}"
                if kind == "file":
                    p.write_text("x")
                elif kind == "dir":
                    p.mkdir()
                expected[os.path.normcase(str(p))] = kind != "absent"
                if via == "pl":
                    calls.append(f"pathlib.Path({str(p)!r}).exists(follow_symlinks=False)" if name == "lexists"
                                 else f"getattr(pathlib.Path({str(p)!r}), {name!r}, lambda: None)()")
                else:
                    calls.append(f"getattr(os.path, {name!r}, lambda p: None)({str(p)!r})")
    code = ("import os, pathlib, ntpath, posixpath\n" + "\n".join(calls) + "\n"
            f"names = {PATH_PROBES!r}\n"
            "bare = [f'{m.__name__}.{n}' for m in (os.path, ntpath, posixpath) for n in names\n"
            "        if hasattr(m, n) and not hasattr(getattr(m, n), '__wrapped__')]\n"
            "assert not bare, bare\n")
    raw = traced(tmp_path, code)
    probes = {os.path.normcase(k): v for k, v in raw["p"].items()}
    if not hasattr(os.path, "isjunction"):  # before Python 3.12 there is no isjunction to probe
        expected = {k: v for k, v in expected.items() if "_isjunction_" not in k and "_is_junction_" not in k}
    missing = sorted(os.path.basename(k) for k in expected if k not in probes)
    assert not missing, f"no probe recorded for {missing}"
    wrong = sorted(os.path.basename(k) for k, v in expected.items() if probes[k] is not v)
    assert not wrong, f"probe value is not whether the path exists for {wrong}"
    assert not raw["u"]


def test_a_path_probe_through_a_descriptor_or_a_wrapped_function_called_twice_records_one_probe(tmp_path, tree):
    """A descriptor is not a path, so it records nothing; the second call of another function on the same path keeps the first answer."""
    code = (f"import os\nfd = os.open({str(tree / 'data.txt')!r}, os.O_RDONLY)\nos.path.exists(fd)\nos.close(fd)\n"
            f"os.path.isfile({str(tree / 'data.txt')!r})\nos.path.isdir({str(tree / 'data.txt')!r})\n")
    raw = traced(tmp_path, code)
    probes = {os.path.normcase(k): v for k, v in raw["p"].items() if os.path.normcase(str(tree)) in os.path.normcase(k)}
    assert probes == {os.path.normcase(str(tree / "data.txt")): True}


def test_an_import_is_a_read_of_its_source_even_from_bytecode_and_records_where_a_shadowing_module_would_be_found(tmp_path, tree):
    code = f"import sys\nsys.path[:0] = [{str(tree / 'listed')!r}, {str(tree)!r}]\nimport pkg.mod\n"
    import compileall
    assert compileall.compile_dir(str(tree / "pkg"), quiet=1)  # bytecode beside the source, whatever PYTHONDONTWRITEBYTECODE says
    assert any(p.name.endswith(".pyc") for p in (tree / "pkg" / "__pycache__").iterdir())
    raw = traced(tmp_path, code)
    assert _has(raw["r"], tree / "pkg" / "mod.py") and _has(raw["r"], tree / "pkg" / "__init__.py")
    assert not any(p.endswith(".pyc") for p in raw["r"])
    probes = {os.path.normcase(k): v for k, v in raw["p"].items()}
    # a pkg.py or pkg/ in the earlier directory would shadow the package: the probe records that there is none
    assert probes[os.path.normcase(str(tree / "listed" / "pkg.py"))] is False
    assert probes[os.path.normcase(str(tree / "listed" / "pkg"))] is False
    assert probes[os.path.normcase(str(tree / "pkg"))] is True
    assert not _has(raw["l"], tree / "listed")  # the import system's own directory listings are not keyed


def test_a_python_child_traces_itself_into_the_same_record_even_with_an_explicit_environment(tmp_path, tree):
    child = f"open({str(tree / 'data.txt')!r}).read()"
    code = ("import subprocess, sys, os\n"
            f"subprocess.run([sys.executable, '-c', {child!r}], check=True)\n"
            f"subprocess.run([sys.executable, '-c', {child.replace('data.txt', 'pkg/mod.py')!r}], check=True, env={{'SYSTEMROOT': os.environ.get('SYSTEMROOT', '')}})\n")
    raw = traced(tmp_path, code)
    assert raw["processes"] == 3
    assert _has(raw["r"], tree / "data.txt") and _has(raw["r"], tree / "pkg" / "mod.py")
    assert not raw["u"]


def test_a_multiprocessing_child_traces_itself(tmp_path, tree):
    code = ("from concurrent.futures import ProcessPoolExecutor\n"
            f"def f(p):\n    return open(p).read()\n"
            f"if __name__ == '__main__':\n    with ProcessPoolExecutor(1) as ex:\n        print(list(ex.map(f, [{str(tree / 'data.txt')!r}])))\n")
    script = tmp_path / "mp.py"
    script.write_text(code)
    raw = traced(tmp_path, f"import runpy; runpy.run_path({str(script)!r}, run_name='__main__')")
    assert raw["processes"] >= 2 and _has(raw["r"], tree / "data.txt") and not raw["u"]


def test_a_git_child_is_recorded_with_its_directory_and_any_other_child_or_an_isolated_python_is_untraceable(tmp_path, tree):
    code = ("import subprocess, sys\n"
            f"subprocess.run(['git', 'status'], cwd={str(tree)!r}, capture_output=True)\n"
            + ("subprocess.run(['cmd', '/c', 'ver'], capture_output=True)\n" if os.name == "nt" else "")  # Windows only: no cmd elsewhere
            + "subprocess.run([sys.executable, '-I', '-c', 'pass'])\n")
    raw = traced(tmp_path, code)
    assert {(os.path.normcase(c), a) for c, a in raw["g"]} == {(os.path.normcase(str(tree)), ("status",))}  # its directory and its argv (AB5)
    assert any("-I" in u for u in raw["u"])
    assert not raw["c"]  # platform's `cmd /c ver`, which importing mujoco runs, reads no file
    raw = traced(tmp_path, f"import subprocess\nsubprocess.run({SHELL_ECHO!r}, capture_output=True)\n")
    assert raw["c"] == {(SHELL_ECHO[0], tuple(SHELL_ECHO))} and not raw["u"]  # deps.record decides, from tools/testkit/allow.py


# ---- the allow-list of children (Amendment 2, AB4) ----------------------------------------------------------------------------------

from testkit import allow  # noqa: E402


def _child_record(tmp_path, own, *children):
    """The record deps.record makes for `own` when its run started only these children: (name, argv) pairs as deps.collect gives them."""
    root = tmp_path / "rr"
    (root / own).parent.mkdir(parents=True, exist_ok=True)
    (root / own).write_text("def test_x():\n    pass\n")
    raw = {"r": set(), "w": set(), "l": set(), "p": {}, "g": set(), "u": set(), "c": {(n, tuple(a)) for n, a in children}, "processes": 1}
    return deps.record(root, raw, own, deps.Hasher(root), "base", {}, {}, 0.0, 0.0)


PROFILE_PS = ("$n = 0; Get-CimInstance Win32_Process -Filter \"Name='$env:FY_UI_EXE'\" | "
              "Where-Object { $_.CommandLine -and $_.CommandLine.Contains($env:FY_UI_PROFILE) } | "
              "ForEach-Object { $n++; if ($env:FY_UI_KILL -eq '1') { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue } }; $n")
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"


def _harness_browser(profile):
    return [EDGE, "--headless", "--disable-gpu", "--no-sandbox", f"--user-data-dir={profile}", "--remote-debugging-port=0",
            "--allow-file-access-from-files", "--window-size=1500,900", "--no-first-run", "--no-default-browser-check", "about:blank"]


def _dump_dom_ps(page_uri, work):
    """The PowerShell command line tests/test_roadmap_viewer.py's dump_dom starts on Windows."""
    base = ["--headless", "--disable-gpu", "--no-sandbox", f"--user-data-dir={work}\\profile", "--allow-file-access-from-files", "--window-size=1500,900",
            "--virtual-time-budget=20000", "--dump-dom"]
    quoted = ",".join(f'"{a}"' for a in base + [page_uri])
    ps = (f'$p = Start-Process -FilePath "{EDGE}" -ArgumentList {quoted} -RedirectStandardOutput "{work}\\dom.txt" '
          f'-RedirectStandardError "{work}\\err.txt" -Wait -PassThru -NoNewWindow; exit $p.ExitCode')
    return ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps]


def test_an_allowed_child_leaves_its_file_traceable_and_the_record_names_the_entry(tmp_path):
    tmp = tmp_path / "pytest-of-x" / "t0"
    rec = _child_record(tmp_path, "tests/test_ui_home.py", ("msedge", _harness_browser(tmp / "profile")),
                        ("powershell", ["powershell", "-NoProfile", "-NonInteractive", "-Command", PROFILE_PS]),
                        ("taskkill", ["taskkill", "/F", "/T", "/PID", "4242"]))
    assert rec["untraceable"] == []
    assert len(rec["children"]) == 3 and all(c in {e.name for e in allow.ALLOWED} for c in rec["children"])
    rec = _child_record(tmp_path, "tests/test_landmark_picker.py", ("powershell", _dump_dom_ps((tmp / "h.html").as_uri(), tmp)))
    assert rec["untraceable"] == []


def test_the_workbench_tests_browser_and_its_helpers_leave_the_file_traceable(tmp_path):
    """Workbench brief 1, memo 126 decision 2: tests/test_workbench.py starts the harness's browser on about:blank and points it at pages
    a server in the traced process serves (App.handle on 127.0.0.1), so every repo file the browser sees was read by the traced process."""
    tmp = tmp_path / "pytest-of-x" / "t0"
    rec = _child_record(tmp_path, "tests/test_workbench.py", ("msedge", _harness_browser(tmp / "profile")),
                        ("powershell", ["powershell", "-NoProfile", "-NonInteractive", "-Command", PROFILE_PS]),
                        ("taskkill", ["taskkill", "/F", "/T", "/PID", "4242"]))
    assert rec["untraceable"] == []
    assert "ui-browser-served" in rec["children"]


def test_the_workbench_tests_pages_reach_the_browser_only_from_its_own_server():
    src = (REPO / "tests" / "test_workbench.py").read_text(encoding="utf-8")
    assert "as_uri(" not in src and "file:///" not in src
    calls = re.findall(r"page_out\(([^\n]*)", src)
    assert calls and all(c.startswith('f"http://127.0.0.1:{') for c in calls), calls


def test_a_child_that_matches_the_executable_but_not_the_arguments_keeps_its_file_untraceable(tmp_path):
    tmp = tmp_path / "pytest-of-x" / "t0"
    for own, name, argv in [
            ("tests/test_ui_home.py", "taskkill", ["taskkill", "/F", "/IM", "msedge.exe"]),
            ("tests/test_ui_home.py", "msedge", _harness_browser(tmp / "profile")[:-1] + ["file:///C:/somewhere/page.html"]),
            ("tests/test_ui_home.py", "powershell", ["powershell", "-NoProfile", "-NonInteractive", "-Command", PROFILE_PS + "; Get-Content x"]),
            ("tests/test_landmark_picker.py", "powershell", _dump_dom_ps((tmp / "other.html").as_uri(), tmp))]:
        assert _child_record(tmp_path, own, (name, argv))["untraceable"] == [f"child process: {name}"], argv


def test_an_allowed_pattern_in_a_file_it_does_not_list_or_naming_a_repo_path_keeps_the_file_untraceable(tmp_path):
    tmp = tmp_path / "pytest-of-x" / "t0"
    # tests/test_roadmap_viewer.py starts its browser through PowerShell only, so the browser entry does not list it
    assert _child_record(tmp_path, "tests/test_roadmap_viewer.py", ("msedge", _harness_browser(tmp / "profile")))["untraceable"] == ["child process: msedge"]
    root = tmp_path / "rr"
    in_repo = _dump_dom_ps((root / "tools" / "h.html").as_uri(), tmp)  # the pattern matches, but the page is the repo's own
    assert _child_record(tmp_path, "tests/test_landmark_picker.py", ("powershell", in_repo))["untraceable"] == ["child process: powershell"]


@pytest.mark.parametrize("argv", [
    ["powershell", "-NoProfile", "-NonInteractive", "-Command", allow.PROFILE_PS],
    ["powershell", "-Command", '$p = Start-Process -FilePath "C:\\Program Files (x86)\\x\\msedge.exe" -ArgumentList "--a","b c"; exit $p.ExitCode'],
    ["x", "", "a\\b", "a\\\\", 'q"', 'tail\\\\"x', "two  spaces", "tab\there"]])
def test_the_tracer_splits_a_windows_command_line_back_into_the_argv_subprocess_joined(argv):
    """On Windows subprocess joins a list with list2cmdline before its audit event, so the tracer sees one string: split_windows must give
    back the list, or no allow-list entry with a quote in it can match (memo 90: the PowerShell entries never had)."""
    assert trace.split_windows(subprocess.list2cmdline(argv)) == argv


def test_an_unlisted_child_keeps_its_file_untraceable(tmp_path):
    assert _child_record(tmp_path, "tests/test_ui_home.py", ("notepad", ["notepad", "x.txt"]))["untraceable"] == ["child process: notepad"]
    assert _child_record(tmp_path, "tests/test_x.py", ("cmd", ["cmd", "/c", "echo", "x"]))["untraceable"] == ["child process: cmd"]


def test_every_allow_list_entry_has_files_a_pattern_and_a_one_line_reason():
    names = [e.name for e in allow.ALLOWED]
    assert len(names) == len(set(names))
    for e in allow.ALLOWED:
        assert e.files and all(isinstance(f, str) and f.startswith("tests/") for f in e.files), e.name
        assert e.exe and e.args, e.name
        assert e.reason and "\n" not in e.reason, e.name


def test_the_files_whose_browser_is_admitted_load_no_repo_file_into_it():
    """The browser entries' reason: every page is a file the traced process wrote to a temporary directory, with the repo scripts inline
    (Amendment 3, AC1). A line that turns a repo path into a file:// URI, or a page template that loads a script by src, breaks it."""
    files = {f for e in allow.ALLOWED if e.name in ("ui-browser", "dump-dom-inline-page") for f in e.files}
    files |= {"tests/test_ui_harness.py", "tests/test_roadmap_viewer.py"}  # the helpers every one of them loads pages through
    for f in sorted(files):
        src = (REPO / f).read_text(encoding="utf-8")
        for line in src.splitlines():
            if "as_uri(" in line:
                assert not re.search(r"\b(REPO|ROOT|STATIC|MARKED|VIEWER|PICKER|THREE|INDEX)\b", line), (f, line)
        assert not re.search(r'src="(__|file:)', src), f
    picker = (REPO / "tests" / "test_landmark_picker.py").read_text(encoding="utf-8")
    harness = picker.split('HARNESS = """', 1)[1].split('"""', 1)[0]
    assert "src=" not in harness and "href=" not in harness  # the picker's page is all inline


RUNRECORD_FILES = ("test_bias", "test_gait", "test_scenario_tilt", "test_scenarios", "test_simrun", "test_sweep")


def test_the_files_that_write_a_run_summary_stamp_it_from_a_fixture_repo():
    """Amendment 3, AC5: runrecord.git_state runs `git rev-parse HEAD` and `git diff HEAD`, which every commit changes. These files
    take the autouse fixture that points runrecord's repo root at a one-commit repository outside this one, so those commands are
    not keyed and the files are selected only by what they read."""
    for name in RUNRECORD_FILES:
        src = (REPO / "tests" / f"{name}.py").read_text(encoding="utf-8")
        assert re.search(r"^from runrecord_help import runrecord_in_a_fixture_repo\b", src, re.M), name
    help_src = (REPO / "tests" / "runrecord_help.py").read_text(encoding="utf-8")
    assert "autouse=True" in help_src and 'setattr(runrecord, "REPO"' in help_src


# ---- the git key (Amendment 2, AB5) ------------------------------------------------------------------------------------------------

def _gk(root, *args, cwd=""):
    return deps.git_read_key(root, cwd, list(args))


def test_git_ls_files_is_keyed_by_the_list_under_its_pathspec(repo):
    k = _gk(repo, "ls-files", "src")
    (repo / "other2.txt").write_text("x")
    git(repo, "add", "other2.txt")  # outside the pathspec
    (repo / "src" / "a.txt").write_text("edited")  # ls-files lists names, not content
    (repo / "src" / "c.txt").write_text("c")  # untracked: plain ls-files does not list it
    assert _gk(repo, "ls-files", "src") == k
    git(repo, "add", "src/c.txt")
    assert _gk(repo, "ls-files", "src") != k
    k = _gk(repo, "ls-files", "-o", "--exclude-standard")
    (repo / "ignored.bin").write_text("i")
    assert _gk(repo, "ls-files", "-o", "--exclude-standard") == k
    (repo / "new.txt").write_text("n")
    assert _gk(repo, "ls-files", "-o", "--exclude-standard") != k
    assert _gk(repo, "ls-files", cwd="src") != _gk(repo, "ls-files")  # run where it ran


def test_git_rev_parse_log_and_show_are_keyed_by_head_and_the_index_and_not_by_the_working_tree(repo):
    def keys():
        return [_gk(repo, "rev-parse", "HEAD"), _gk(repo, "log", "-1", "--format=%H"), _gk(repo, "show", "HEAD:src/a.txt"),
                _gk(repo, "--no-optional-locks", "-c", "core.quotepath=off", "rev-parse", "--show-toplevel")]
    k = keys()
    assert None not in k
    (repo / "src" / "a.txt").write_text("edited")
    (repo / "new.txt").write_text("n")
    assert keys() == k
    git(repo, "add", "new.txt")
    k2 = keys()
    assert all(a != b for a, b in zip(k, k2))  # the index changed
    git(repo, "commit", "-q", "-m", "n")
    assert all(a != b for a, b in zip(k2, keys()))  # HEAD moved
    k3 = _gk(repo, "log", "--format=%H", "--", "src/a.txt")
    (repo / "src" / "a.txt").write_text("edited again")  # a named path: its status and content are in the key
    assert _gk(repo, "log", "--format=%H", "--", "src/a.txt") != k3


def test_git_diff_and_status_are_keyed_by_the_status_and_content_of_the_paths_they_name(repo):
    named, whole = _gk(repo, "status", "--porcelain", "--", "src"), _gk(repo, "diff")
    (repo / "other.txt").write_text("o2")
    assert _gk(repo, "status", "--porcelain", "--", "src") == named
    assert _gk(repo, "diff") != whole  # no pathspec: the whole tree
    (repo / "src" / "a.txt").write_text("edit 1")
    k1 = _gk(repo, "status", "--porcelain", "--", "src")
    assert k1 != named
    (repo / "src" / "a.txt").write_text("edit 2")  # the same status letters, other content: a diff would differ
    assert _gk(repo, "status", "--porcelain", "--", "src") != k1
    d, s = _gk(repo, "diff", "HEAD"), _gk(repo, "status", "--porcelain")
    (repo / "untracked.txt").write_text("u")
    assert _gk(repo, "diff", "HEAD") == d  # a diff does not show an untracked file
    assert _gk(repo, "status", "--porcelain") != s


def test_git_config_is_keyed_by_the_repos_and_the_users_config_files(repo, tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    k = _gk(repo, "config", "user.name")
    (repo / "src" / "a.txt").write_text("edited")
    git(repo, "add", "src/a.txt")
    assert _gk(repo, "config", "user.name") == k
    git(repo, "config", "x.y", "1")
    k2 = _gk(repo, "config", "user.name")
    assert k2 != k
    (home / ".gitconfig").write_text("[x]\n\tz = 2\n")
    k3 = _gk(repo, "config", "user.name")
    assert k3 != k2
    (home / ".config" / "git").mkdir(parents=True)
    (home / ".config" / "git" / "config").write_text("[x]\n\tw = 3\n")
    assert _gk(repo, "config", "user.name") != k3


def test_git_check_ignore_is_keyed_by_the_ignore_files_that_apply_and_the_paths_it_names(repo, tmp_path, monkeypatch):
    """Amendment 3, AC4: the .gitignore files from the top down to each named path, .git/info/exclude and core.excludesFile."""
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("HOME", str(home))
    monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    (repo / "src" / "deep").mkdir()
    k = _gk(repo, "check-ignore", "-q", "src/deep/x.bin")
    assert k is not None
    assert _gk(repo, "check-ignore", "-q", "src/deep/y.bin") != k  # the path it names
    (repo / "other.txt").write_text("unrelated")
    (repo / "checks" / ".gitignore").write_text("*.bin\n")  # not on the path
    (repo / "src" / "deep" / "x.bin").write_text("the file itself")  # check-ignore reads the patterns, not the file
    assert _gk(repo, "check-ignore", "-q", "src/deep/x.bin") == k
    seen = {k}
    for edit in (lambda: (repo / ".gitignore").write_text("*.bin\n"),                           # the top's
                 lambda: (repo / "src" / ".gitignore").write_text("!x.bin\n"),                  # one between
                 lambda: (repo / "src" / "deep" / ".gitignore").write_text("x.bin\n"),          # the path's own directory
                 lambda: (repo / ".git" / "info").mkdir(exist_ok=True) or (repo / ".git" / "info" / "exclude").write_text("y\n"),
                 lambda: (home / ".config" / "git").mkdir(parents=True) or (home / ".config" / "git" / "ignore").write_text("z\n"),
                 lambda: ((home / "ex").write_text("w\n"), git(repo, "config", "core.excludesFile", str(home / "ex"))),
                 lambda: (home / "ex").write_text("v\n"),
                 lambda: git(repo, "add", "-f", "src/deep/x.bin")):                              # tracked: no longer reported
        edit()
        now = _gk(repo, "check-ignore", "-q", "src/deep/x.bin")
        assert now not in seen, f"edit {len(seen)} left the key unchanged"
        seen.add(now)
    assert _gk(repo, "check-ignore", "--stdin") is None  # names its paths on stdin: nothing to key


def test_git_rev_list_is_keyed_like_log(repo):
    k = _gk(repo, "rev-list", "--count", "HEAD")
    assert k is not None
    (repo / "src" / "a.txt").write_text("edited")
    assert _gk(repo, "rev-list", "--count", "HEAD") == k
    git(repo, "add", "src/a.txt")
    k2 = _gk(repo, "rev-list", "--count", "HEAD")
    assert k2 != k
    git(repo, "commit", "-q", "-m", "a")
    assert _gk(repo, "rev-list", "--count", "HEAD") != k2


def test_git_for_each_ref_is_keyed_by_the_refs_and_not_by_the_working_tree_and_leaves_its_file_traceable(repo):
    """Tracer probes brief 1, T2 (memo 98b, finding 4): for-each-ref lists refs and fields of the objects they name, which a ref's object
    id fixes, so the refs (show-ref) and HEAD key it, as they key rev-parse, log, show and rev-list."""
    args = ("for-each-ref", "--format=%(refname)%00%(objectname)%00%(committerdate:iso-strict)", "refs/heads", "refs/remotes/origin/exp/")
    k = _gk(repo, *args)
    assert k is not None
    (repo / "src" / "a.txt").write_text("edited")
    (repo / "untracked.txt").write_text("u")
    assert _gk(repo, *args) == k  # the working tree is not a ref
    seen = {k}
    for edit in (lambda: git(repo, "branch", "side"),                                              # a new ref
                 lambda: git(repo, "commit", "-q", "--allow-empty", "-m", "e"),                     # a ref moves
                 lambda: git(repo, "update-ref", "refs/remotes/origin/exp/daedalus-x", "HEAD")):   # a remote-tracking ref, as the Agents tab lists
        before = now if len(seen) > 1 else k
        edit()
        now = _gk(repo, *args)
        assert now not in seen, f"edit {len(seen)} left the key unchanged"
        seen.add(now)
    git(repo, "update-ref", "-d", "refs/remotes/origin/exp/daedalus-x")
    assert _gk(repo, *args) == before  # its removal: the same refs as before it, so the same key
    (repo / "tests" / "test_x.py").write_text(TEST_FILE)
    raw = {"r": set(), "w": set(), "l": set(), "p": {}, "u": set(), "c": set(), "processes": 1, "g": {(str(repo), args)}}
    rec = deps.record(repo, raw, "tests/test_x.py", deps.Hasher(repo), "b", {}, {}, 0, 0)
    assert rec["untraceable"] == [] and rec["git"] == {json.dumps(["", list(args)]): _gk(repo, *args)}


def test_any_other_git_subcommand_in_the_repo_leaves_its_file_untraceable_and_one_outside_the_repo_is_not_keyed(repo, tmp_path):
    assert _gk(repo, "gc") is None and _gk(repo, "fsck") is None and _gk(repo) is None
    (repo / "tests" / "test_x.py").write_text(TEST_FILE)
    outside = tmp_path / "elsewhere"
    outside.mkdir()
    raw = {"r": set(), "w": set(), "l": set(), "p": {}, "u": set(), "c": set(), "processes": 1,
           "g": {(str(repo), ("fsck",)), (str(repo / "src"), ("rev-parse", "HEAD")), (str(outside), ("worktree", "add"))}}
    rec = deps.record(repo, raw, "tests/test_x.py", deps.Hasher(repo), "b", {}, {}, 0, 0)
    assert rec["untraceable"] == ["git fsck: not a subcommand the records can key (Amendment 2, AB5)"]
    assert rec["git"] == {json.dumps(["src", ["rev-parse", "HEAD"]]): _gk(repo, "rev-parse", "HEAD", cwd="src")}


HEAD_READER = """import pathlib, subprocess
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_head():
    assert subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True, text=True).stdout.strip()
"""


def test_a_commit_selects_a_rev_parse_head_reader_and_an_unstaged_edit_does_not(suite):
    (suite / "tests" / "test_head.py").write_text(HEAD_READER)
    git(suite, "add", "tests/test_head.py")
    git(suite, "commit", "-q", "-m", "a HEAD reader")
    go(suite)
    (suite / "docs" / "memos" / "memo1.md").write_text("edited\n")
    assert go(suite)[0].ran == {}  # nothing reads the memo, and HEAD and the index have not moved
    git(suite, "commit", "-q", "-am", "edit a memo")
    res, said = go(suite)
    assert res.selected == {"tests/test_head.py": "what `git rev-parse HEAD` reads changed"}
    assert "run   tests/test_head.py: what `git rev-parse HEAD` reads changed" in said


def test_the_record_keeps_the_repos_paths_and_the_external_ones_and_drops_the_temporary_directory_and_python(tmp_path, tree, monkeypatch):
    ext = tmp_path / "ext"  # tmp_path is under the temporary directory, which the record drops: stand in an outside directory for it
    ext.mkdir()
    (ext / "raw.csv").write_text("r")
    monkeypatch.setattr(deps.tempfile, "gettempdir", lambda: str(tmp_path / "nowhere"))
    (tree / "own.py").write_text("x")
    raw = {"r": {str(tree / "data.txt"), str(ext / "raw.csv"), os.path.join(sys.prefix, "Lib", "os.py"), str(tree / "gone.txt")},
           "w": {str(tree / "out.txt")}, "l": {str(tree / "listed")}, "p": {str(tree / "absent"): False, str(ext / "probe"): False},
           "g": set(), "u": set(), "processes": 1}
    h = deps.Hasher(tree)
    rec = deps.record(tree, raw, "own.py", h, "b", {"PATH": "x"}, {"own.py::t": "passed"}, 1.5, 2.0)
    assert rec["reads"] == {"data.txt": hashlib.sha256(b"d").hexdigest(), "gone.txt": "missing"}
    assert list(rec["external"]) == [str(ext / "raw.csv")] and rec["external"][str(ext / "raw.csv")][0] == 1
    assert rec["listings"] == {"listed": deps.listing(tree / "listed")}
    assert rec["probes"] == {"absent": False} and rec["external_probes"] == {str(ext / "probe"): False}
    assert rec["writes"] == ["out.txt"] and rec["untraceable"] == [] and rec["git"] == {}
    assert rec["self"] == hashlib.sha256(b"x").hexdigest()
    none = deps.record(tree, {**raw, "processes": 0}, "own.py", h, "b", {}, {}, 0, 0)
    assert none["untraceable"] == ["no trace was written (the tracer did not run in this file's process)"]


def test_the_hash_cache_reads_a_file_again_only_when_its_size_or_mtime_changes(tmp_path):
    (tmp_path / ".fy-cache").mkdir()
    f = tmp_path / "big.npz"
    f.write_bytes(b"a" * 10)
    h = deps.Hasher(tmp_path)
    first = h.rel("big.npz")
    h.save()
    h2 = deps.Hasher(tmp_path)
    h2.memo[str(f)][2] = "remembered"  # what the cache holds is what it answers while the stamp matches
    assert h2.rel("big.npz") == "remembered"
    f.write_bytes(b"b" * 11)
    assert h2.rel("big.npz") == hashlib.sha256(b"b" * 11).hexdigest() != first
    assert h2.rel("nope") == "missing"


@pytest.mark.skipif(not os.path.exists("/dev/null"), reason="POSIX: a device file")
def test_a_device_is_keyed_by_what_it_is_and_a_real_file_still_by_size_and_time(tmp_path, monkeypatch):
    """Memo 135: /dev is made afresh when a container starts, so /dev/null's modification time is the boot's, and keying it discarded
    every record at each restart. A device is keyed by its kind and number; a real file keeps its size and time."""
    real = os.stat

    def later(path, *a, **k):
        st = real(path, *a, **k)
        fields = list(st)
        fields[8] += 3600
        return os.stat_result(fields, {"st_mtime_ns": st.st_mtime_ns + 3600 * 10 ** 9, "st_rdev": st.st_rdev})
    f = tmp_path / "raw.csv"
    f.write_text("r")
    null, own = deps.external("/dev/null"), deps.external(str(f))
    assert own == [1, real(f).st_mtime_ns] and null is not None and null != deps.external("/dev/zero")
    monkeypatch.setattr(deps.os, "stat", later)  # a restart: every time an hour on
    assert deps.external("/dev/null") == null
    assert deps.external(str(f)) != own
    monkeypatch.undo()
    assert deps.external("/dev/no-such-device") is None  # its absence still shows


@pytest.mark.skipif(not os.path.exists("/proc/cpuinfo"), reason="Linux: procfs")
def test_a_proc_file_is_keyed_by_existence_only(tmp_path):
    """/proc files report size 0 and the time the kernel made the entry, so [size, mtime] said nothing about them but the restart."""
    assert deps.external("/proc/cpuinfo") == ["kernel"] and deps.external("/proc/no-such-entry") is None


def test_an_existence_probe_that_flips_selects_the_file_and_one_that_holds_does_not(tmp_path, tree):
    (tree / "own.py").write_text("x")
    h = deps.Hasher(tree)
    base, env = deps.base_key(tree, h), deps.env_key()
    raw = {"r": set(), "w": set(), "l": set(), "p": {str(tree / "later.txt"): False, str(tree / "data.txt"): True}, "g": set(), "u": set(),
           "processes": 1}
    rec = deps.record(tree, raw, "own.py", h, base, env, {"own.py::t": "passed"}, 0, 0)
    assert deps.reason("own.py", rec, deps.Tree(tree)) is None
    (tree / "later.txt").write_text("now")
    assert deps.reason("own.py", rec, deps.Tree(tree)) == "later.txt appeared"
    (tree / "later.txt").unlink()
    (tree / "data.txt").unlink()
    assert deps.reason("own.py", rec, deps.Tree(tree)) == "data.txt disappeared"


ENV_READ = re.compile(r"""(?:environ\.get|getenv|environ\[|env\.get|env\[|setting)\(?\s*["']([A-Z][A-Z0-9_]+)["']""")


def test_the_environment_inventory_names_every_variable_the_code_reads():
    """T4: every environment variable read in tools/, analysis/, sim/scripts/, tests/ and checks/ is keyed (deps.ENV_VARS), except the
    tracer's own and the ones a test sets for a child it starts. A new read that is not in the inventory fails here."""
    own = {"FY_TRACE", "FY_RESULT", "FY_NO_TRACE", "PYTEST_XDIST_AUTO_NUM_WORKERS", "PYTHONPATH", "FREYJA_PYTHON", "FY_UI_EXE",
           "FY_UI_PROFILE", "FY_UI_KILL", "FREYJA_X", "SYSTEMROOT", "FOO",
           "FY_UNKEYED_TEST_VAR",  # the trace-hole fixture below reads it on purpose: unkeyed is the point
           "HOME", "XDG_CONFIG_HOME",  # deps.git_read_key's: they choose the user's git config files, whose content is the key (AB5)
           "FREYJA_FUSION_MCP_URL",  # set by the Freyja Claude add-in for the claude it starts (test_cad_claude's stand-in reads it, memo 150)
           "FY_TEST_ALL", "FY_ATTEST_CHILD"}  # the runner's and attest.cli's own (T12)
    found = set()
    for d in ("tools", "analysis", "sim/scripts", "tests", "checks"):
        for p in (REPO / d).rglob("*.py"):
            if "__pycache__" not in p.parts:
                found |= set(ENV_READ.findall(p.read_text(encoding="utf-8", errors="replace")))
    for var in ("VISUAL", "EDITOR"):  # read in a loop in tools/roadmap/editor.py
        found.add(var)
    assert {"CAMARGO_RAW_DIR", "COMSPEC", "FUSION_MCP_PORT", "FREYJA_SHEET_KEY", "FREYJA_CREDENTIALS", "FREYJA_EDITOR", "PATH"} <= found
    assert found - own <= set(deps.ENV_VARS), sorted(found - own - set(deps.ENV_VARS))
    assert tuple(sorted(deps.ENV_VARS)) == deps.ENV_VARS


def test_the_environment_key_hashes_each_variable_and_stores_no_value():
    k = deps.env_key({"PATH": "secret-ish", "COMSPEC": "c"})
    assert set(k) == set(deps.ENV_VARS) and "secret-ish" not in json.dumps(k)
    assert k["COMSPEC"] != deps.env_key({"COMSPEC": "other"})["COMSPEC"] and k["VISUAL"] == deps.env_key({})["VISUAL"]
    assert k["PATH"] != deps.env_key({})["PATH"]  # PATH set or not; what it resolves is AC2's test above


# ---- the records and `fy test --changed` (test economy brief 1, T5) ---------------------------------------------------------------

from testkit import runner  # noqa: E402

READS = """import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_reads_{name}():
    assert (ROOT / "src" / "{name}.txt").read_text() != "bad"


def test_env_{name}():
    assert os.environ.get("FY_UNKEYED_TEST_VAR") != "{name}"  # a dependency the tracer cannot see: the trace-hole case
"""


@pytest.fixture()
def suite(tmp_path):
    """A throwaway repo with three test files: tests/test_a.py reads src/a.txt, tests/test_b.py reads src/b.txt, checks/test_c.py reads nothing."""
    root = tmp_path / "s"
    for d in ("src", "tests", "checks", "docs/memos"):
        (root / d).mkdir(parents=True)
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests checks\n")
    (root / ".gitignore").write_text(".fy-cache/\n__pycache__/\n")
    for n in ("a", "b"):
        (root / "src" / f"{n}.txt").write_text(n)
        (root / "tests" / f"test_{n}.py").write_text(READS.format(name=n))
    (root / "checks" / "test_c.py").write_text("def test_check():\n    pass\n")
    (root / "docs" / "memos" / "memo1.md").write_text("m\n")
    git(root, "init", "-q")
    git(root, "config", "user.email", "t@example.com")
    git(root, "config", "user.name", "t")
    git(root, "config", "core.autocrlf", "false")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "init")
    return root


def go(root, mode="changed", files=None, args=()):
    said = []
    res = runner.Runner(root, say=said.append, jobs=2).run(mode, files, list(args))
    return res, said


def test_the_first_run_runs_every_file_and_writes_a_record_for_each(suite):
    res, said = go(suite)
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"} and res.ok
    assert all(res.selected[f] == "no record" for f in res.ran)
    recs = deps.load(suite)
    assert set(recs) == set(res.ran)
    a = recs["tests/test_a.py"]
    assert "src/a.txt" in a["reads"] and "src/b.txt" not in a["reads"] and "tests/test_a.py" in a["reads"]
    assert a["outcomes"] == {"tests/test_a.py::test_env_a": "passed", "tests/test_a.py::test_reads_a": "passed"}
    assert a["untraceable"] == [] and a["wall"] > 0 and a["self"] == hashlib.sha256((suite / "tests/test_a.py").read_bytes()).hexdigest()
    assert any(line.startswith("====") and "5 passed in 3 files" in line for line in said)


def test_an_unchanged_tree_selects_nothing_and_says_what_it_reused(suite):
    go(suite)
    res, said = go(suite)
    assert res.ran == {} and set(res.reused) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"}
    assert any(line.startswith("testkit: 3 files, 5 tests reused: passed on identical inputs (saves") and "0 files to run" in line for line in said)


def test_a_changed_read_selects_only_the_files_that_read_it_and_says_why(suite):
    go(suite)
    (suite / "src" / "a.txt").write_text("a2")
    res, said = go(suite)
    assert set(res.ran) == {"tests/test_a.py"} and res.selected == {"tests/test_a.py": "read src/a.txt changed"}
    assert "run   tests/test_a.py: read src/a.txt changed" in said
    (suite / "docs" / "memos" / "memo2.md").write_text("new memo\n")  # nothing reads the memos here
    assert go(suite)[0].ran == {}


def test_a_file_whose_test_failed_runs_again_until_it_passes(suite):
    go(suite)
    (suite / "src" / "b.txt").write_text("bad")
    res, said = go(suite)
    assert not res.ok and any(line.startswith("FAILED tests/test_b.py::test_reads_b") for line in said)
    assert go(suite)[0].selected == {"tests/test_b.py": "failed at its last run (tests/test_b.py::test_reads_b)"}
    (suite / "src" / "b.txt").write_text("b")
    assert go(suite)[0].ok and go(suite)[0].ran == {}


DIES = """import os


def test_dies():
    if os.environ.get("FY_UNKEYED_TEST_VAR", "").startswith("exit"):
        os._exit(int(os.environ["FY_UNKEYED_TEST_VAR"][4:]))
"""


@pytest.mark.parametrize("code", [0, 1, 9])
def test_a_file_whose_process_ends_without_a_report_is_an_error_and_runs_again(suite, monkeypatch, code):
    """Memo 119 finding 3: a file killed from outside was printed as "ok ... no tests" (taskkill ends a process with status 1, which is
    also pytest's status for failed tests). A process that wrote no outcomes is an error, whatever its status."""
    (suite / "tests" / "test_dies.py").write_text(DIES)
    go(suite)
    assert "tests/test_dies.py" in deps.load(suite)
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", f"exit{code}")
    res, said = go(suite, mode="all")
    assert not res.ok and res.ran["tests/test_dies.py"].failed and res.run_counts["error"] == 1
    line = next(s for s in said if s.startswith(("ok ", "FAIL ")) and "tests/test_dies.py" in s)
    assert line.startswith("FAIL") and f"ended without a report (exit {code})" in line and "no tests" not in line
    assert f"FAILED tests/test_dies.py: its process ended without a report (exit {code})" in said
    monkeypatch.delenv("FY_UNKEYED_TEST_VAR")
    res, _ = go(suite)
    assert res.selected == {"tests/test_dies.py": "no record"} and res.ok  # its earlier pass is not reused


WAITS = """import os, time


def test_waits():
    for _ in range(1200):  # at most 60 s
        if not os.path.exists(HOLD):
            break
        time.sleep(0.05)
"""


def _until(ready, seconds=60):
    import time
    end = time.monotonic() + seconds
    while time.monotonic() < end:
        if ready():
            return True
        time.sleep(0.05)
    return False


def test_a_run_killed_midway_keeps_the_records_of_the_files_that_had_finished(suite, tmp_path):
    """Memo 122: the records were saved only when the whole run ended, so a stopped container lost every finished file."""
    hold = tmp_path / "hold"
    hold.write_text("")
    (suite / "tests" / "test_waits.py").write_text(WAITS.replace("HOLD", repr(str(hold))))
    code = (f"import sys\nsys.path.insert(0, {str(REPO / 'tools')!r})\nfrom testkit import runner\n"
            f"runner.Runner({str(suite)!r}, jobs=2).run('changed')\n")
    proc = subprocess.Popen([sys.executable, "-c", code], cwd=suite, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    done = {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"}
    try:
        assert _until(lambda: done <= set(deps.load(suite))), sorted(deps.load(suite))
    finally:
        proc.kill()
        proc.wait()
        hold.unlink()
    assert _until((suite / ".fy-cache" / "run" / "tests__test_waits.py.json").exists)  # the killed run's child has ended
    assert not (suite / ".fy-cache" / "deps.json").exists()  # the run never reached its end
    res, _ = go(suite)
    assert set(res.ran) == {"tests/test_waits.py"} and set(res.reused) == done
    assert (suite / ".fy-cache" / "deps.json").exists() and not list((suite / ".fy-cache" / "deps.d").glob("*"))  # merged


def test_its_own_file_a_new_file_and_a_deleted_file(suite):
    go(suite)
    (suite / "tests" / "test_a.py").write_text(READS.format(name="a") + "\n")
    (suite / "tests" / "test_new.py").write_text("def test_new():\n    pass\n")
    (suite / "checks" / "test_c.py").unlink()
    res, _ = go(suite)
    assert res.selected == {"tests/test_a.py": "its own file changed", "tests/test_new.py": "no record"}
    assert set(deps.load(suite)) == {"tests/test_a.py", "tests/test_b.py", "tests/test_new.py"}


def test_a_narrowed_run_writes_no_record(suite):
    go(suite)
    before = (suite / ".fy-cache" / "deps.json").read_bytes()
    (suite / "src" / "a.txt").write_text("a3")
    res, said = go(suite, args=["-k", "reads"])
    assert set(res.ran) == {"tests/test_a.py"} and any("is narrowed" in line for line in said)
    assert (suite / ".fy-cache" / "deps.json").read_bytes() == before
    assert go(suite)[0].selected == {"tests/test_a.py": "read src/a.txt changed"}


LISTER = """import os, pathlib
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_lists_tests():
    assert "test_lister.py" in os.listdir(ROOT / "tests")
"""


def test_a_new_py_file_on_sys_path_selects_only_what_reads_or_lists_its_directory_and_a_new_dist_info_selects_all(suite):
    """Amendment 3, AC3: importlib.metadata's distribution scan lists every sys.path directory (the repo root under `python -m pytest`); that
    listing is keyed by its .dist-info, .egg-info and .pth names only. A listing for any other reason keeps every name."""
    (suite / "tests" / "test_lister.py").write_text(LISTER)
    go(suite)
    (suite / "new_module.py").write_text("X = 1\n")  # the root: listed by the metadata scan only
    (suite / "tests" / "helper_new.py").write_text("Y = 2\n")  # tests/: listed by test_lister for its own reason
    res, _ = go(suite)
    assert res.selected == {"tests/test_lister.py": "listing of tests changed"}
    (suite / "extra-1.0.dist-info").mkdir()  # a distribution the scan would find: every file's metadata key moves
    res, _ = go(suite)
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py", "tests/test_lister.py"}
    assert set(res.selected.values()) == {"the distributions on sys.path changed (.dist-info, .egg-info or .pth in .)"}


def test_a_path_that_differs_but_resolves_the_same_reuses_and_one_that_resolves_git_elsewhere_selects(suite, monkeypatch, tmp_path):
    """Amendment 3, AC2: PATH is keyed by what shutil.which resolves for the executables the code starts, not by its value."""
    go(suite)
    empty = tmp_path / "empty-bin"
    empty.mkdir()
    monkeypatch.setenv("PATH", os.environ["PATH"] + os.pathsep + str(empty))  # another shell's PATH: a directory more, same executables
    assert go(suite)[0].ran == {}
    other = tmp_path / "other-git"
    other.mkdir()
    (other / ("git.bat" if os.name == "nt" else "git")).write_text("@echo off\n" if os.name == "nt" else "#!/bin/sh\n")
    if os.name != "nt":
        (other / "git").chmod(0o755)
    monkeypatch.setenv("PATH", str(other) + os.pathsep + os.environ["PATH"])  # shutil.which now finds this git first
    res, _ = go(suite)
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"}
    assert set(res.selected.values()) == {"environment variable PATH changed"}


GUARDS = ("0" * 32, "f" * 32)


def test_the_cloud_sessions_command_guards_leave_the_key_alone_whatever_their_random_directory(suite, monkeypatch, tmp_path):
    """Memo 129 decision 4, done in memo 135: a cloud session puts <home>/.claude/rm-guard/<random> first on PATH, with a `git` in it, so
    git resolved to a new path in every session and no record held."""
    path, dirs = os.environ["PATH"], []
    for g in GUARDS:
        d = tmp_path / "home" / ".claude" / "rm-guard" / g
        d.mkdir(parents=True)
        (d / ("git.bat" if os.name == "nt" else "git")).write_text("#!/bin/sh\n")
        (d / ("git.bat" if os.name == "nt" else "git")).chmod(0o755)
        dirs.append(str(d))
    plain = deps.env_key({"PATH": path})["PATH"]
    assert [deps.env_key({"PATH": d + os.pathsep + path})["PATH"] for d in dirs] == [plain, plain]
    elsewhere = tmp_path / "home" / "rm-guard"  # only the session's own directory is left out, not any directory of that name
    elsewhere.mkdir()
    (elsewhere / ("git.bat" if os.name == "nt" else "git")).write_text("#!/bin/sh\n")
    (elsewhere / ("git.bat" if os.name == "nt" else "git")).chmod(0o755)
    assert deps.env_key({"PATH": str(elsewhere) + os.pathsep + path})["PATH"] != plain
    places = deps.Places(suite)
    monkeypatch.setattr(places, "temp", os.path.join(os.path.abspath(os.sep), "no-such-temp") + os.sep)
    assert not places.external(os.path.join(dirs[0], "git")) and places.external(str(elsewhere / "git"))  # shutil.which's probes there


def test_the_path_key_covers_every_executable_the_allow_list_names():
    names = {n for e in allow.ALLOWED for n in e.exe.split("|")}
    assert names <= set(deps.PATH_EXES) and {"git", "python", "msedge", "cmd", "fyedit"} <= set(deps.PATH_EXES)


def test_an_environment_variable_of_the_inventory_selects_every_file(suite, monkeypatch):
    go(suite)
    monkeypatch.setenv("CAMARGO_RAW_DIR", "somewhere-else")
    res, _ = go(suite)
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"}
    assert set(res.selected.values()) == {"environment variable CAMARGO_RAW_DIR changed"}


# test_a_child_process_the_tracer_cannot_follow_makes_its_file_always_run is in tests/test_testkit_untraceable.py (Amendment 2, AB4 item 1).


def test_the_files_start_longest_first_and_a_file_without_a_record_before_them():
    recs = {"a.py": {"wall": 5.0}, "b.py": {"wall": 50.0}, "c.py": {"wall": 1.0}}
    assert runner.order(["a.py", "b.py", "c.py", "new.py"], recs) == ["new.py", "b.py", "a.py", "c.py"]


def test_all_runs_everything_writes_last_all_and_reports_a_trace_hole(suite, monkeypatch):
    go(suite)
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", "a")  # not in the inventory: --changed reuses test_a.py, and it now fails
    res, said = go(suite)
    assert res.ran == {}
    res, said = go(suite, mode="all")
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"} and not res.ok
    assert res.holes == [("tests/test_a.py::test_env_a", "tests/test_a.py")]
    assert "TRACE HOLE tests/test_a.py::test_env_a (the record's reads are in .fy-cache/trace-holes.txt)" in said
    holes = (suite / ".fy-cache" / "trace-holes.txt").read_text(encoding="utf-8")
    assert "TRACE HOLE tests/test_a.py::test_env_a" in holes and "    src/a.txt" in holes
    last = runner.last_all(suite)
    assert last["head"] == git(suite, "rev-parse", "HEAD").strip() and last["tree_key"] == testkit.tree_key(suite)
    assert last["outcomes"]["tests/test_a.py::test_env_a"] == "failed" and last["outcomes"]["checks/test_c.py::test_check"] == "passed"


def test_a_clean_all_removes_the_trace_holes_an_earlier_all_wrote(suite, monkeypatch):
    """Memo 99b finding 1 / decision 2, done in memo 116: trace-holes.txt describes only the latest --all, so it is removed as an --all
    starts and written again only when that run finds a hole."""
    go(suite)
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", "a")
    go(suite)
    go(suite, mode="all")
    holes = suite / ".fy-cache" / "trace-holes.txt"
    assert holes.exists()
    monkeypatch.delenv("FY_UNKEYED_TEST_VAR")
    res, _ = go(suite, mode="all")
    assert res.ok and res.holes == [] and not holes.exists()


HELD = """import os, pytest

ALL = os.environ.get("FY_TEST_ALL") == "1"  # attest.ALL_ENV, the switch all_only reads
BROKEN = os.environ.get("FY_UNKEYED_TEST_VAR") == "e"  # unkeyed: the record of this file still holds when it is set


def test_held():
    assert not BROKEN  # (a) passed in the record, fails now: a hole


@pytest.mark.skipif(not ALL, reason="all_only")
def test_all_only():
    assert False  # (b) skipped in the record, runs only under --all and fails there: not a hole


if BROKEN:
    def test_new():
        assert False  # (c) absent from the record: not a hole
"""


def test_all_reports_a_hole_only_for_a_test_the_held_record_has_passed(suite, monkeypatch):
    """memo 99 finding 2, Joe's ruling F2: a failure under --all in a file whose record held is a trace hole only when the held record has
    that test as passed. A test the record has skipped (an all_only test outside --all) or does not have at all is no hole."""
    (suite / "tests" / "test_e.py").write_text(HELD)
    go(suite)
    held = deps.load(suite)["tests/test_e.py"]["outcomes"]
    assert held == {"tests/test_e.py::test_held": "passed", "tests/test_e.py::test_all_only": "skipped"}
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", "e")
    assert go(suite)[0].ran == {}  # the record holds
    res, said = go(suite, mode="all")
    ran = res.ran["tests/test_e.py"].outcomes
    assert ran == {"tests/test_e.py::test_held": "failed", "tests/test_e.py::test_all_only": "failed",
                   "tests/test_e.py::test_new": "failed"}
    assert res.holes == [("tests/test_e.py::test_held", "tests/test_e.py")]
    shown = [line for line in said if line.startswith("TRACE HOLE")]
    assert shown == ["TRACE HOLE tests/test_e.py::test_held (the record's reads are in .fy-cache/trace-holes.txt)"]
    assert {"FAILED tests/test_e.py::test_all_only", "FAILED tests/test_e.py::test_new"} <= set(said)
    holes = (suite / ".fy-cache" / "trace-holes.txt").read_text(encoding="utf-8")
    assert [line for line in holes.splitlines() if line.startswith("TRACE HOLE")] == [
        "TRACE HOLE tests/test_e.py::test_held: its file's record held on this tree and recorded it passed; reads of that record:"]


def test_all_ignores_and_rewrites_every_record(suite):
    go(suite)
    recs = deps.load(suite)
    recs["tests/test_a.py"]["wall"] = 1234.5
    deps.save(suite, recs)
    res, _ = go(suite, mode="all")
    assert set(res.ran) == {"tests/test_a.py", "tests/test_b.py", "checks/test_c.py"} and res.ok and res.holes == []
    assert deps.load(suite)["tests/test_a.py"]["wall"] != 1234.5


def test_untraced_runs_write_no_record(suite, monkeypatch):
    monkeypatch.setenv("FY_NO_TRACE", "1")
    res, said = go(suite)
    assert res.ok and len(res.ran) == 3 and not (suite / ".fy-cache" / "deps.json").exists()
    assert any("FY_NO_TRACE" in line for line in said)


# ---- the report survives a console that cannot encode the log (pipeline guards brief 1, T2; memo 91 finding 3) ----------------------------

import io  # noqa: E402

CP1252 = "cp1252"  # the encoding a redirected stdout has on Windows when PYTHONIOENCODING and -X utf8 are not set


def _cp1252_console():
    """A stdout that raises UnicodeEncodeError on U+FFFD, as Windows' redirected one does. Returns (stream, bytes of what it was given)."""
    raw = io.BytesIO()
    return io.TextIOWrapper(raw, encoding=CP1252, errors="strict", write_through=True, newline="\n"), raw


PLUS_MINUS, REPLACEMENT = chr(0xB1), chr(0xFFFD)  # the two characters memo 91 finding 3 met; the file itself stays ASCII


def _failing_suite(root):
    """A new file, tests/test_d.py, whose one test fails with a message holding both characters, so the child's log holds them."""
    text = f"def test_env_a():\n    assert {PLUS_MINUS + REPLACEMENT!r} == 'x'\n"
    (root / "tests" / "test_d.py").write_text(text, encoding="utf-8")


def test_the_summary_and_a_trace_hole_line_survive_a_console_that_cannot_encode_the_log(suite, monkeypatch):
    go(suite)
    _failing_suite(suite)
    monkeypatch.setenv("PYTHONIOENCODING", "utf-8")  # the child writes the log in UTF-8, whatever the platform's default
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", "a")
    stream, raw = _cp1252_console()
    monkeypatch.setattr(sys, "stdout", stream)
    res = runner.Runner(suite, jobs=2).run("all")  # the default `say`: what `fy test` uses
    stream.flush()
    shown = raw.getvalue().decode(CP1252)
    assert not res.ok
    assert "\\ufffd" in shown  # written escaped, not lost and not an exception
    assert "TRACE HOLE tests/test_a.py::test_env_a (the record's reads are in .fy-cache/trace-holes.txt)" in shown
    assert re.search(r"==== .*failed.* in 4 files", shown), shown  # the summary line
    assert "FAILED tests/test_a.py::test_env_a" in shown and "FAILED tests/test_d.py::" in shown


def test_the_records_and_the_trace_hole_file_are_written_before_the_report_prints(suite, monkeypatch):
    go(suite)
    monkeypatch.setenv("FY_UNKEYED_TEST_VAR", "a")  # test_a's record holds, then fails: a hole
    go(suite)
    events = []
    real_write = Path.write_text

    def spy_write(self, *a, **k):
        if self.name == runner.HOLES_FILE:
            events.append("holes file written")
        return real_write(self, *a, **k)

    monkeypatch.setattr(Path, "write_text", spy_write)
    res = runner.Runner(suite, say=events.append, jobs=2).run("all")
    assert res.holes
    at = events.index("holes file written")
    report = [i for i, e in enumerate(events) if e.startswith(("====", "TRACE HOLE", "FAILED "))]
    assert report and min(report) > at, events  # the report's first line comes after the file; only per-file progress lines come before it
    assert (suite / ".fy-cache" / "last-all.json").is_file() and (suite / ".fy-cache" / "deps.json").is_file()


@pytest.mark.parametrize("passes", [True, False])
def test_fy_tests_exit_code_follows_the_result_on_a_console_that_cannot_encode(suite, monkeypatch, passes):
    from fy import cli
    if not passes:
        _failing_suite(suite)
    monkeypatch.setenv("PYTHONIOENCODING", "utf-8")
    stream, raw = _cp1252_console()
    monkeypatch.setattr(sys, "stdout", stream)
    assert cli.run_suite(suite, "changed", None, []) == (0 if passes else 1)
    stream.flush()
    assert "====" in raw.getvalue().decode(CP1252)


def test_a_stream_that_cannot_encode_is_reconfigured_once_and_a_stream_that_can_is_left_alone():
    bad, raw = _cp1252_console()
    testkit.backslashreplace(bad)
    bad.write("a" + REPLACEMENT + "b\n")
    bad.flush()
    assert raw.getvalue().decode(CP1252) == "a\\ufffdb\n"
    testkit.backslashreplace(object())  # a captured or replaced stream without reconfigure() is not an error


@pytest.mark.parametrize("env, cpus, expected", [("4", 6, 4), ("6", 6, 6), ("12", 32, 12), (None, 32, 12), ("0", 6, 4), ("x", 6, 4)])
def test_workers_honour_pytest_xdist_auto_num_workers(monkeypatch, env, cpus, expected):
    """Amendment 1, AA3 and G-B4 set PYTEST_XDIST_AUTO_NUM_WORKERS to choose the count; a value that is not a positive integer is ignored."""
    monkeypatch.setattr(testkit.os, "cpu_count", lambda: cpus)
    if env is None:
        monkeypatch.delenv("PYTEST_XDIST_AUTO_NUM_WORKERS", raising=False)
    else:
        monkeypatch.setenv("PYTEST_XDIST_AUTO_NUM_WORKERS", env)
    assert testkit.workers() == expected


# ---- the nightly task (T7). Code never runs the script (the brief): these read it. Running it, even to parse it, would start
# PowerShell, which the tracer cannot follow, and make this file untraceable. ----

NIGHTLY = REPO / "tools" / "testkit" / "register-nightly.ps1"


# ---- rebuild attestations (test economy brief 1, T12) ---------------------------------------------------------------------------------

GENERATOR = """import sys
from pathlib import Path
sys.path.insert(0, {tools!r})
from testkit import attest
ROOT = Path(__file__).resolve().parent


def render():
    return (ROOT / "src" / "a.txt").read_text(encoding="utf-8").upper()


def main(argv):
    with open(ROOT / "out.txt", "w", encoding="utf-8", newline="\\n") as f:
        f.write(render())
    return 0


if __name__ == "__main__":
    sys.exit(attest.cli(main, __file__))
"""


@pytest.fixture()
def gen(repo, monkeypatch):
    """The throwaway repo with a toy generator: gen.py writes out.txt, src/a.txt upper-cased, through attest.cli."""
    monkeypatch.delenv("FY_TEST_ALL", raising=False)
    (repo / "gen.py").write_text(GENERATOR.format(tools=str(REPO / "tools")), encoding="utf-8")
    r = subprocess.run([sys.executable, str(repo / "gen.py")], cwd=repo, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return repo


def _built():
    raise AssertionError("the helper built: it should have passed on the attestation")


def test_the_generators_cli_writes_an_attestation_of_its_reads_and_its_output(gen):
    att = json.loads((gen / ".fy-cache" / "attest" / "out.txt.json").read_text(encoding="utf-8"))
    assert att["schema"] == "fy-attest/1" and att["output"] == "out.txt" and att["generator"] == "gen.py"
    assert att["sha256"] == hashlib.sha256(b"GOOD").hexdigest() and (gen / "out.txt").read_text() == "GOOD"
    rec = att["record"]
    assert rec["reads"]["src/a.txt"] == hashlib.sha256(b"good").hexdigest() and "gen.py" in rec["reads"] and rec["base"] and rec["env"]


def test_the_helper_passes_on_a_holding_attestation_without_building(gen):
    assert testkit.rebuild_or_attest(gen / "out.txt", _built) == "attested"


def test_a_stale_attestation_builds_and_compares(gen):
    (gen / "src" / "a.txt").write_text("Good")  # an input changed, the output would not: the helper builds, and the build matches
    calls = []
    assert testkit.rebuild_or_attest(gen / "out.txt", lambda: calls.append(1) or "GOOD") == "built" and calls == [1]
    (gen / "src" / "a.txt").write_text("better")  # now the build differs from the committed file
    with pytest.raises(AssertionError, match="differs from a fresh build"):
        testkit.rebuild_or_attest(gen / "out.txt", lambda: "BETTER")


def test_a_committed_file_edited_by_hand_is_not_attested(gen):
    (gen / "out.txt").write_text("HAND")
    with pytest.raises(AssertionError, match="differs from a fresh build"):
        testkit.rebuild_or_attest(gen / "out.txt", lambda: "GOOD")


def test_under_all_the_helper_always_builds(gen, monkeypatch):
    monkeypatch.setenv("FY_TEST_ALL", "1")
    calls = []
    assert testkit.rebuild_or_attest(gen / "out.txt", lambda: calls.append(1) or "GOOD") == "built" and calls == [1]


def test_without_an_attestation_the_helper_builds(gen):
    (gen / ".fy-cache" / "attest" / "out.txt.json").unlink()
    assert testkit.rebuild_or_attest(gen / "out.txt", lambda: "GOOD") == "built"


def test_the_helper_reads_the_attestations_inputs_so_the_tests_record_carries_them_and_a_traced_build_attests(gen, tmp_path):
    code = (f"import sys\nsys.path.insert(0, {str(REPO / 'tools')!r})\nimport testkit\n"
            f"assert testkit.rebuild_or_attest({str(gen / 'out.txt')!r}, lambda: 1 / 0) == 'attested'\n")
    raw = traced(tmp_path, code)
    assert _has(raw["r"], gen / "src" / "a.txt") and _has(raw["r"], gen / "gen.py") and not raw["u"] and not raw["c"]
    (gen / "src" / "a.txt").write_text("Good")  # stale: a traced build that matches writes a fresh attestation from its process's reads
    code = (f"import sys\nsys.path.insert(0, {str(REPO / 'tools')!r})\nimport testkit\n"
            f"sys.path.insert(0, {str(gen)!r})\nimport gen\n"
            f"assert testkit.rebuild_or_attest({str(gen / 'out.txt')!r}, gen.render) == 'built'\n")
    traced(tmp_path, code)
    assert testkit.rebuild_or_attest(gen / "out.txt", _built) == "attested"
    (gen / "src" / "a.txt").write_text("bad")
    with pytest.raises(AssertionError):
        testkit.rebuild_or_attest(gen / "out.txt", lambda: "BAD")  # the fresh attestation keys src/a.txt too


# ---- float noise across platforms (cloud portability): a JSON output built on another OS may differ in the last bits of a float -----------

from testkit import attest  # noqa: E402


def _json_out(gen, doc) -> Path:
    p = gen / "out.json"
    p.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    return p


@pytest.mark.parametrize("a, b", [
    (1.31363359814e-15, 1.1322097734e-15),      # a residual at machine epsilon: axis_search.json's max_error, Windows against Linux
    (123.456789012, 123.456789013),             # the 12th significant digit of a written value
    (2, 2.0), (0.0, -0.0), (1e-13, 0)])
def test_float_noise_is_within_the_cross_platform_tolerance(a, b):
    assert attest.json_differences({"x": [a]}, {"x": [b]}) == []


@pytest.mark.parametrize("a, b", [
    (1.0, 1.0 + 1e-8),          # a relative change ten times the tolerance
    (1e-11, 0.0),               # an absolute change ten times the floor
    ("sha256:abc", "sha256:abd"), (True, 1), (None, 0.0), ([1.0], [1.0, 2.0]), ({"a": 1}, {"b": 1}), (float("nan"), 1.0)])
def test_anything_beyond_float_noise_is_a_difference(a, b):
    diffs = attest.json_differences({"x": a}, {"x": b})
    assert diffs and diffs[0].startswith("/x")


def test_a_json_build_that_differs_by_float_noise_only_passes_and_says_so(gen, capsys):
    out = _json_out(gen, {"inputs": "sha256:1", "v": [1.31363359814e-15, 0.5]})
    got = json.dumps({"inputs": "sha256:1", "v": [1.1322097734e-15, 0.5]}, indent=1, sort_keys=True) + "\n"
    assert testkit.rebuild_or_attest(out, lambda: got) == "built"
    assert "within float noise" in capsys.readouterr().out


def test_a_json_build_that_differs_beyond_float_noise_still_fails(gen):
    out = _json_out(gen, {"inputs": "sha256:1", "v": [0.5]})
    with pytest.raises(AssertionError, match="differs from a fresh build.*/v/0"):
        testkit.rebuild_or_attest(out, lambda: json.dumps({"inputs": "sha256:1", "v": [0.5000001]}))
    with pytest.raises(AssertionError, match="differs from a fresh build.*/inputs"):
        testkit.rebuild_or_attest(out, lambda: json.dumps({"inputs": "sha256:2", "v": [0.5]}))


def test_a_determinism_test_compares_its_build_with_the_committed_json_within_float_noise(gen):
    """Memo 116 (memo 99b decision 1): the --all-only tests that also compared a build with the committed file byte for byte now do it
    through testkit.differences_from_committed, so a committed file built on the other OS passes when only last bits differ."""
    out = _json_out(gen, {"inputs": "sha256:1", "v": [1.31363359814e-15, 0.5]})
    noise = json.dumps({"inputs": "sha256:1", "v": [1.1322097734e-15, 0.5]}, indent=1, sort_keys=True) + "\n"
    assert testkit.differences_from_committed(out, noise) == []
    assert testkit.differences_from_committed(out, out.read_text(encoding="utf-8")) == []
    assert testkit.differences_from_committed(out, json.dumps({"inputs": "sha256:1", "v": [1.31363359814e-15, 0.5000001]})) == ["/v/1: 0.5 != 0.5000001"]
    assert testkit.differences_from_committed(out, json.dumps({"inputs": "sha256:2", "v": [1.31363359814e-15, 0.5]}))[0].startswith("/inputs")


def test_a_text_output_that_is_not_json_is_still_compared_byte_for_byte(gen):
    (gen / ".fy-cache" / "attest" / "out.txt.json").unlink()  # so the helper builds
    with pytest.raises(AssertionError, match="differs from a fresh build"):
        testkit.rebuild_or_attest(gen / "out.txt", lambda: "GOOD ")


def test_the_nightly_script_registers_fy_test_all_in_its_own_clone_with_the_repo_venv():
    text = NIGHTLY.read_text(encoding="ascii")
    assert "$PSScriptRoot" in text  # the clone the script sits in
    assert re.search(r'\[string\]\$At\s*=\s*"02:30"', text)  # the default time, which Joe can pass
    assert re.search(r"\.venv\\Scripts\\python\.exe", text)
    assert re.search(r"tools\\fy test --all", text)
    assert re.search(r'"\.fy-cache"', text) and "nightly.log" in text
    for cmdlet in ("New-ScheduledTaskAction", "New-ScheduledTaskTrigger -Daily", "Register-ScheduledTask"):
        assert cmdlet in text


def test_the_nightly_script_has_no_absolute_path_and_lf_endings():
    raw = NIGHTLY.read_bytes()
    assert b"\r" not in raw and raw.endswith(b"\n")
    text = raw.decode("ascii")
    assert not re.search(r"\b[A-Za-z]:[\\/]", text) and "/Users/" not in text and "\\Users\\" not in text


# ---- model files MuJoCo reads in C (the trace hole of 2026-12-06) -----------------------------------------------------------------------
# mujoco.MjModel.from_xml_path opens the XML, its <include>s and its asset files from C, where the `open` audit event does not fire. After
# a model change `fy test` reused passes of files that load sim/models/freyja.xml this way. The tracer now records what such a load reads.

OBJ = "v 0 0 0\nv 1 0 0\nv 0 1 0\nv 0 0 1\nf 1 3 2\nf 1 2 4\nf 1 4 3\nf 2 3 4\n"


def _model_tree(root):
    (root / "inc").mkdir(parents=True, exist_ok=True)
    (root / "meshes").mkdir(exist_ok=True)
    (root / "meshes" / "tet.obj").write_text(OBJ)
    (root / "inc" / "body.xml").write_text(
        '<mujoco><worldbody><body name="b"><freejoint/><geom type="mesh" mesh="tet"/></body></worldbody></mujoco>\n')
    (root / "m.xml").write_text('<mujoco>\n  <compiler meshdir="meshes"/>\n  <asset><mesh name="tet" file="tet.obj"/></asset>\n'
                                '  <include file="inc/body.xml"/>\n</mujoco>\n')
    return root / "m.xml"


def test_a_model_loaded_from_c_is_a_read_of_its_xml_its_includes_and_its_assets(tmp_path):
    pytest.importorskip("mujoco")
    xml = _model_tree(tmp_path / "model")
    for loader in ("mujoco.MjModel.from_xml_path", "mujoco.MjSpec.from_file"):
        raw = traced(tmp_path, f"import mujoco\nm = {loader}({str(xml)!r})\n")
        for p in (xml, xml.parent / "inc" / "body.xml", xml.parent / "meshes" / "tet.obj"):
            assert _has(raw["r"], p), (loader, p)
        assert not raw["u"]


MODEL_TEST = """import pathlib
import mujoco
ROOT = pathlib.Path(__file__).resolve().parents[1]


def test_loads_model():
    m = mujoco.MjModel.from_xml_path(str(ROOT / "src" / "model" / "m.xml"))
    assert m.nbody == 2
"""


def test_a_change_to_a_models_include_or_mesh_selects_the_file_that_loads_it_from_c(suite):
    pytest.importorskip("mujoco")
    _model_tree(suite / "src" / "model")
    (suite / "tests" / "test_model.py").write_text(MODEL_TEST)
    go(suite)
    assert go(suite)[0].ran == {}
    inc = suite / "src" / "model" / "inc" / "body.xml"
    inc.write_text(inc.read_text().replace('<body name="b">', '<body name="b"><body name="c"/>'))  # nbody 3: the test now fails
    res, _ = go(suite)
    assert res.selected == {"tests/test_model.py": "read src/model/inc/body.xml changed"} and not res.ok
    inc.write_text(inc.read_text().replace('<body name="c"/>', ""))
    assert go(suite)[0].ran  # failed last time: runs again and passes
    (suite / "src" / "model" / "meshes" / "tet.obj").write_text(OBJ.replace("v 0 0 1", "v 0 0 2"))
    assert go(suite)[0].selected == {"tests/test_model.py": "read src/model/meshes/tet.obj changed"}
