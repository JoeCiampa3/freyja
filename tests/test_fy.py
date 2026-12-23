"""
T5: the thin `fy` entry point. Each subcommand must dispatch to the right function, find the repo
root by walking up to CONVENTIONS.md, and work from any directory.

Run from the repo root:
    python -m pytest tests
"""
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "checks"))

from fy import cli  # noqa: E402
import testkit  # noqa: E402


class InDir:
    """chdir for the length of a with block"""

    def __init__(self, path):
        self.path = path

    def __enter__(self):
        self.old = os.getcwd()
        os.chdir(self.path)

    def __exit__(self, *exc):
        os.chdir(self.old)


class FindRoot(unittest.TestCase):
    def test_walks_up_from_any_subdirectory(self):
        for sub in ("sim/scripts", "checks", "docs/briefs", "."):
            self.assertEqual(cli.find_root(REPO / sub), REPO, sub)

    def test_a_directory_without_the_marker_has_no_root(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(cli.find_root(Path(d)))

    def test_falls_back_to_the_install_location_when_run_from_elsewhere(self):
        with tempfile.TemporaryDirectory() as d, InDir(d):
            self.assertEqual(cli.locate_root(), REPO)

    def test_marker_in_a_parent_directory_is_found_for_a_temp_tree(self):
        with tempfile.TemporaryDirectory() as d:
            root = Path(d)
            (root / "CONVENTIONS.md").write_text("x", encoding="utf-8")
            deep = root / "a" / "b"
            deep.mkdir(parents=True)
            self.assertEqual(cli.find_root(deep), root.resolve())


def _no_builds(case):
    """`fy test` runs the roadmap and thread builds first (test economy brief 1, T2); a test that only inspects pytest's argv must not
    rewrite the real repo's generated files, so the builds are stubbed for its length."""
    p = mock.patch.object(cli, "run_builds", return_value=0)
    p.start()
    case.addCleanup(p.stop)


class Dispatch(unittest.TestCase):
    """Each subcommand calls exactly one function with the repo root and its arguments, from a subdirectory."""

    def setUp(self):
        _no_builds(self)

    def run_from_subdir(self, argv, patched):
        with mock.patch.object(cli, patched, return_value=0) as fn, InDir(REPO / "sim" / "scripts"):
            code = cli.main(argv)
        return code, fn

    def test_build_passes_its_arguments_to_the_pre_processor(self):
        code, fn = self.run_from_subdir(["build", "--dry-run", "--xlsx", "x.xlsx"], "run_build")
        self.assertEqual(code, 0)
        fn.assert_called_once_with(REPO, ["--dry-run", "--xlsx", "x.xlsx"])

    def test_watch_passes_its_arguments_to_the_watcher(self):
        code, fn = self.run_from_subdir(["watch", "--interval", "10"], "run_watch")
        fn.assert_called_once_with(REPO, ["--interval", "10"])

    def test_test_runs_pytest_with_the_given_arguments(self):
        code, fn = self.run_from_subdir(["test", "-k", "mirror"], "run_tests")
        fn.assert_called_once_with(REPO, ["-k", "mirror"])

    def test_cad_passes_its_subcommand_and_arguments_to_the_bridge(self):
        code, fn = self.run_from_subdir(["cad", "pull", "part.arm.upper_member", "--root", "x"], "run_cad")
        fn.assert_called_once_with(REPO, ["pull", "part.arm.upper_member", "--root", "x"])

    def test_characterize_passes_its_segment_and_arguments_to_the_library(self):
        code, fn = self.run_from_subdir(["characterize", "upper_arm", "--dry-run"], "run_characterize")
        self.assertEqual(code, 0)
        fn.assert_called_once_with(REPO, ["upper_arm", "--dry-run"])

    def test_drive_passes_its_action_and_joint_to_the_map_library(self):
        code, fn = self.run_from_subdir(["drive", "map", "jnt.shoulder"], "run_drive")
        self.assertEqual(code, 0)
        fn.assert_called_once_with(REPO, ["map", "jnt.shoulder"])

    def _suite_call(self, args):
        """What `fy test <args>` hands the runner (test economy brief 1, T5): (mode, files, pytest options)."""
        with mock.patch.object(cli, "run_suite", return_value=0) as rs:
            self.assertEqual(cli.run_tests(REPO, list(args)), 0)
        rs.assert_called_once()
        root, mode, files, rest = rs.call_args.args
        self.assertEqual(root, REPO)
        return mode, files, rest

    def test_quick_runs_only_the_quick_subset_and_passes_the_other_options_on(self):
        mode, files, rest = self._suite_call(["--quick", "-x"])
        names = {Path(f).name for f in files}
        self.assertEqual((mode, rest), ("subset", ["-x"]))
        self.assertTrue({"test_cad_lib.py", "test_thread_validate.py", "test_roadmap_evaluate.py", "test_envelope_registry.py", "test_conventions.py", "test_fy.py"} <= names)
        self.assertNotIn("test_gait_extract.py", names)
        self.assertTrue(all((REPO / f).is_file() and not Path(f).is_absolute() for f in files))

    def test_quick_subset_is_a_sorted_list_of_existing_files_and_not_the_whole_suite(self):
        files = cli.quick_files(REPO)
        self.assertEqual(files, sorted(files))
        self.assertTrue(0 < len(files) < len(list((REPO / "tests").glob("test_*.py"))) / 2)

    def test_ui_runs_only_the_viewer_set_and_passes_the_other_options_on(self):
        mode, files, rest = self._suite_call(["--ui", "-x"])
        names = {Path(f).name for f in files}
        self.assertEqual((mode, rest), ("subset", ["-x"]))
        self.assertTrue({"test_ui_server.py", "test_roadmap_viewer.py", "test_roadmap_viewer_ui.py", "test_roadmap_server.py", "test_roadmap_pins.py",
                         "test_fy.py", "test_conventions.py"} <= names)
        self.assertFalse(any(n.startswith(("test_thread_", "test_cad_", "test_envelope_")) for n in names))

    def test_no_mode_is_changed_and_all_and_changed_are_named_modes(self):
        self.assertEqual(self._suite_call([]), ("changed", None, []))
        self.assertEqual(self._suite_call(["--changed", "-k", "mirror"]), ("changed", None, ["-k", "mirror"]))
        self.assertEqual(self._suite_call(["--all"]), ("all", None, []))
        self.assertEqual(self._suite_call(["-k", "mirror"]), ("changed", None, ["-k", "mirror"]))

    def test_the_ui_set_is_a_sorted_list_of_existing_files_inside_the_quick_set(self):
        files = cli.ui_files(REPO)
        self.assertEqual(files, sorted(files))
        self.assertTrue(files and all(Path(f).is_file() for f in files))
        self.assertTrue(set(files) <= set(cli.quick_files(REPO)))

    def test_run_passes_the_scenario_and_options_to_the_runner(self):
        code, fn = self.run_from_subdir(["run", "hold_pose"], "run_scenario")
        self.assertEqual(code, 0)
        fn.assert_called_once_with(REPO, ["hold_pose"])

    def test_sweep_passes_the_spec_to_the_sweep_tool(self):
        code, fn = self.run_from_subdir(["sweep", "posture_sensitivity"], "run_sweep")
        fn.assert_called_once_with(REPO, ["posture_sensitivity"])

    def test_view_passes_the_scenario_and_options_to_the_viewer(self):
        code, fn = self.run_from_subdir(["view", "hold_pose", "--speed", "0.5"], "run_view")
        fn.assert_called_once_with(REPO, ["hold_pose", "--speed", "0.5"])

    def test_runs_passes_its_subcommand_and_arguments_to_the_report_module(self):
        for argv in (["runs", "list", "--scenario", "hold_pose"], ["runs", "compare", "a", "b"], ["runs", "digest"], ["runs", "envelope"]):
            code, fn = self.run_from_subdir(argv, "run_runs")
            fn.assert_called_once_with(REPO, argv[1:])

    def test_check_defaults_to_every_tier(self):
        code, fn = self.run_from_subdir(["check"], "run_check")
        fn.assert_called_once_with(REPO, None)

    def test_check_takes_a_tier(self):
        for tier in ("gate", "advisory"):
            code, fn = self.run_from_subdir(["check", "--tier", tier], "run_check")
            fn.assert_called_once_with(REPO, tier)

    def test_check_rejects_an_unknown_tier(self):
        with mock.patch.object(cli, "run_check") as fn, self.assertRaises(SystemExit):
            cli.main(["check", "--tier", "bogus"])
        fn.assert_not_called()

    def test_the_exit_code_of_the_function_is_the_exit_code_of_fy(self):
        with mock.patch.object(cli, "run_check", return_value=1):
            self.assertEqual(cli.main(["check"]), 1)

    def test_unknown_command_and_no_command_print_usage(self):
        for argv in ([], ["frobnicate"]):
            with self.assertRaises(SystemExit) as cm:
                cli.main(argv)
            self.assertNotEqual(cm.exception.code, 0)

    def test_no_repo_root_is_a_clear_error(self):
        with mock.patch.object(cli, "locate_root", return_value=None), self.assertRaises(SystemExit) as cm:
            cli.main(["check"])
        self.assertIn("CONVENTIONS.md", str(cm.exception))


class BuildsFirst(unittest.TestCase):
    """Test economy brief 1, T2: every `fy test` mode runs `fy roadmap build` and `fy thread build` in-process before pytest, so a suite run
    sees the generated files the pre-commit hook would write (memo 76 finding 12). A failing build stops the run; --no-build skips them."""

    def _run(self, args, build_code=0):
        """`fy test` with the builds, pytest and the runner stubbed; `order` lists what ran: the runner for the suite modes (T5), pytest for
        named files and --serial."""
        import pytest
        order, seen = [], []
        with mock.patch.object(cli, "run_builds", side_effect=lambda root: order.append("build") or build_code) as b, \
                mock.patch.object(pytest, "main", side_effect=lambda argv: order.append("run") or seen.append(list(argv)) or 0) as m, \
                mock.patch.object(cli, "run_suite", side_effect=lambda root, mode, files, rest: order.append("run") or seen.append([*(files or []), *rest]) or 0) as s:
            code = cli.run_tests(REPO, list(args))
        return code, order, b, (m, s), seen

    def test_help_prints_the_options_and_runs_nothing(self):
        """Memo 119 finding 4: `fy test --help` ran the builds and the whole suite."""
        import contextlib
        import io
        for args in (["--help"], ["-h"], ["--quick", "--help"], ["tests/test_fy.py", "-h"]):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code, order, _, _, _ = self._run(args)
            self.assertEqual((code, order), (0, []), args)
            for word in ("--changed", "--all", "--quick", "--ui", "--serial", "--no-build"):
                self.assertIn(word, out.getvalue(), args)

    def test_every_mode_builds_first_then_runs_pytest(self):
        for args in ([], ["--quick"], ["--ui"], ["--all"], ["--changed"], ["tests/test_fy.py"], ["--serial"], ["-k", "mirror"], ["--rerun-cached"]):
            code, order, b, _, _ = self._run(args)
            self.assertEqual((code, order), (0, ["build", "run"]), args)
            b.assert_called_once_with(REPO)

    def test_a_failing_build_stops_the_run_with_a_nonzero_code(self):
        for args in ([], ["--quick"], ["--all"], ["tests/test_fy.py"]):
            code, order, b, (m, s), _ = self._run(args, build_code=1)
            self.assertEqual((code, order), (1, ["build"]), args)
            m.assert_not_called()
            s.assert_not_called()

    def test_no_build_skips_the_builds_and_is_not_passed_to_pytest(self):
        for args in (["--no-build"], ["--quick", "--no-build"], ["--no-build", "--quick"], ["tests/test_fy.py", "--no-build"]):
            code, order, b, _, seen = self._run(args)
            self.assertEqual(order, ["run"], args)
            argv = seen[0]
            self.assertNotIn("--no-build", argv)
            self.assertEqual("--quick" in args, any(a.endswith("test_cad_lib.py") for a in argv), args)  # --quick still means the subset

    def test_rerun_cached_is_an_alias_of_all_that_says_so_in_one_line(self):
        """Test economy brief 1, T8: the `inputs` marker is retired, and `--rerun-cached` is kept as an accepted alias of `--all`."""
        import contextlib
        import io
        for args in (["--rerun-cached"], ["--rerun-cached", "--no-build"]):
            out = io.StringIO()
            with mock.patch.object(cli, "run_builds", return_value=0), \
                    mock.patch.object(cli, "run_suite", return_value=0) as s, contextlib.redirect_stdout(out):
                self.assertEqual(cli.run_tests(REPO, list(args)), 0, args)
            self.assertEqual(s.call_args.args[1:], ("all", None, []), args)
            lines = out.getvalue().splitlines()
            self.assertEqual(len(lines), 1, lines)
            self.assertIn("--rerun-cached", lines[0])
            self.assertIn("--all", lines[0])

    def test_run_builds_calls_testkit_with_the_root(self):
        with mock.patch.object(testkit, "build_generated", return_value=0) as g:
            self.assertEqual(cli.run_builds(REPO), 0)
        self.assertEqual(g.call_args.args[0], REPO)


class RealFunctions(unittest.TestCase):
    """The wrappers call the real modules; stubbed one level down so nothing builds or touches the sheet."""

    def setUp(self):
        _no_builds(self)

    def test_run_build_calls_pre_processor_main(self):
        import pre_processor
        with mock.patch.object(pre_processor, "main") as m:
            cli.run_build(REPO, ["--dry-run"])
        m.assert_called_once_with(["--dry-run"])

    def test_run_scenario_calls_the_runner_main(self):
        import simrun
        with mock.patch.object(simrun, "main", return_value=0) as m:
            self.assertEqual(cli.run_scenario(REPO, ["hold_pose"]), 0)
        m.assert_called_once_with(["hold_pose"])

    def test_run_runs_calls_the_report_main(self):
        import runs_report
        with mock.patch.object(runs_report, "main", return_value=0) as m:
            self.assertEqual(cli.run_runs(REPO, ["digest"]), 0)
        m.assert_called_once_with(["digest"])

    def test_run_watch_calls_watch_main(self):
        import watch
        with mock.patch.object(watch, "main") as m:
            cli.run_watch(REPO, ["--interval", "10"])
        m.assert_called_once_with(["--interval", "10"])

    def test_run_suite_runs_the_testkit_runner_and_returns_its_verdict(self):
        """T5: the suite modes run tools/testkit's runner, one process per file, `testkit.workers()` at a time."""
        from testkit import runner
        for ok in (True, False):
            fake = mock.Mock(ok=ok)
            with mock.patch.object(runner, "Runner") as R:
                R.return_value.run.return_value = fake
                self.assertEqual(cli.run_suite(REPO, "changed", None, ["-k", "x"]), 0 if ok else 1)
            R.assert_called_once_with(REPO)
            R.return_value.run.assert_called_once_with("changed", None, ["-k", "x"])

    def _pytest_argv(self, args, xdist=True):
        import pytest
        with mock.patch.object(pytest, "main", return_value=0) as m, mock.patch.object(cli, "xdist_available", return_value=xdist), \
                mock.patch.object(cli, "run_suite", side_effect=AssertionError("the runner was called")):
            self.assertEqual(cli.run_tests(REPO, list(args)), 0)
        return m.call_args.args[0]

    def test_the_whole_suite_and_the_subsets_go_to_the_runner_not_to_xdist(self):
        """T5 replaces pytest-xdist's workers with one process per file (memo 88); the runner needs no xdist."""
        for xdist in (True, False):
            with mock.patch.object(cli, "xdist_available", return_value=xdist), mock.patch.object(cli, "run_suite", return_value=0) as rs, \
                    mock.patch("pytest.main", side_effect=AssertionError("pytest was called directly")):
                for args in ([], ["--quick"], ["-k", "mirror"], ["--quick", "-x"], ["--all"]):
                    self.assertEqual(cli.run_tests(REPO, list(args)), 0)
            self.assertEqual(rs.call_count, 5)

    def test_named_targets_serial_or_an_explicit_worker_count_are_left_alone(self):
        for args in (["tests/test_fy.py"], ["tests/test_fy.py", "-x"], ["--serial"], ["--quick", "--serial"], ["-n", "3"], ["--quick", "-n3"],
                     ["--numprocesses=2"], ["-p", "no:xdist"], ["--pdb"]):
            argv = self._pytest_argv(args)
            self.assertNotIn("--serial", argv)
            self.assertNotIn("--dist", argv, args)
            self.assertNotIn("loadfile", argv, args)
        self.assertIn(str(REPO / "tests"), self._pytest_argv(["--serial"]))  # --serial alone is still the whole suite
        self.assertEqual(self._pytest_argv(["-n", "3"])[-2:], ["-n", "3"])

    def test_run_check_exits_nonzero_only_on_a_blocking_failure(self):
        out = []
        self.assertEqual(cli.run_check(REPO, None, say=out.append), 0)  # the committed model passes its gates
        self.assertTrue(any("check.mjcf.mirror" in line for line in out))
        gate_only = []
        self.assertEqual(cli.run_check(REPO, "gate", say=gate_only.append), 0)
        self.assertFalse(any("advisory" in line for line in gate_only if line.startswith(("PASS", "FAIL"))))


class LastRun(unittest.TestCase):
    """`fy check` leaves checks/last_run.json behind, with the model hash, so run records can say whether it is stale."""

    def test_full_run_writes_last_run_with_the_model_hash_and_a_tier_run_does_not(self):
        import json
        import checklib
        with tempfile.TemporaryDirectory() as d, mock.patch.object(checklib, "LAST_RUN_FILE", Path(d) / "last_run.json"):
            cli.run_check(REPO, "gate", say=lambda line: None)
            self.assertFalse((Path(d) / "last_run.json").exists())
            cli.run_check(REPO, None, say=lambda line: None)
            data = json.loads((Path(d) / "last_run.json").read_text(encoding="utf-8"))
            self.assertEqual(data["model_sha256"], checklib.hashlib.sha256(checklib.MODEL_FILE.read_bytes()).hexdigest())


class Subprocess(unittest.TestCase):
    """`python tools/fy ...` from a subdirectory, the way a person runs it."""

    def test_check_runs_from_a_subdirectory(self):
        r = subprocess.run([sys.executable, str(REPO / "tools" / "fy"), "check", "--tier", "gate"],
                           cwd=REPO / "sim" / "scripts", capture_output=True, text=True, timeout=120)
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        self.assertIn("check.mjcf.mirror", r.stdout)

    def test_help_lists_the_four_commands(self):
        r = subprocess.run([sys.executable, str(REPO / "tools" / "fy"), "--help"], cwd=REPO / "docs",
                           capture_output=True, text=True, timeout=60)
        self.assertEqual(r.returncode, 0)
        for word in ("build", "watch", "test", "check"):
            self.assertIn(word, r.stdout)


if __name__ == "__main__":
    unittest.main()
