"""
The runner's case of a child process the tracer cannot follow (test economy brief 1, T5), moved here unchanged from tests/test_testkit.py
(Amendment 2, AB4 item 1): its `cmd /c echo` child (`sh -c` off Windows) runs under this file's own trace, so the file that holds it is untraceable and runs on
every `fy test`. Kept alone, it costs that run seconds instead of tests/test_testkit.py's whole minute.

Run from the repo root:
    python -m pytest tests/test_testkit_untraceable.py
"""
from test_testkit import SHELL_ECHO, _runner_controls, go, suite  # noqa: F401 (the fixtures and the runner helper these cases share)


def test_a_child_process_the_tracer_cannot_follow_makes_its_file_always_run(suite):
    (suite / "tests" / "test_child.py").write_text(f"import subprocess\n\ndef test_child():\n    subprocess.run({SHELL_ECHO!r}, capture_output=True)\n")
    go(suite)
    res, said = go(suite)
    assert res.selected == {"tests/test_child.py": f"untraceable: child process: {SHELL_ECHO[0]}"} and res.untraceable == ["tests/test_child.py"]
