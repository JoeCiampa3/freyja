"""
The run-summary stamp for the tests that write one (test economy brief 1, Amendment 3, AC5).

runrecord.git_state runs `git rev-parse HEAD` and `git diff HEAD` in runrecord's repo root. In this repo every commit changes what those
read, so a test file that writes a run summary would be selected by every commit. A file that imports `runrecord_in_a_fixture_repo`
gets it as an autouse fixture: runrecord's repo root is a one-commit repository in a temporary directory, made once per process, and the
summaries carry its commit (40 hex digits, clean). The repo's own sources, models and scenarios are read as before.

Import it after the file has put sim/scripts on sys.path.
"""
import atexit
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest
import runrecord

FIXTURE_GIT = ("-c", "user.name=fixture", "-c", "user.email=fixture@example.invalid", "-c", "commit.gpgsign=false")
_repo = []


def fixture_repo() -> Path:
    if not _repo:
        d = Path(tempfile.mkdtemp(prefix="fy-runrecord-"))
        for args in (("init", "-q"), (*FIXTURE_GIT, "commit", "-q", "--allow-empty", "-m", "fixture")):
            subprocess.run(["git", *args], cwd=d, check=True, capture_output=True)
        atexit.register(shutil.rmtree, d, True)
        _repo.append(d)
    return _repo[0]


@pytest.fixture(autouse=True, scope="module")
def runrecord_in_a_fixture_repo():
    """Module scope, so it is in place before a unittest class's setUpClass runs (test_bias and test_scenarios run there)."""
    with pytest.MonkeyPatch.context() as mp:
        mp.setattr(runrecord, "REPO", fixture_repo())
        yield
