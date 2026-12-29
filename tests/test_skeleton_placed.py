"""tools/skeleton/placed.py: the placed bones travel with the hash of the run that placed them (memo 172b)."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import placed  # noqa: E402


@pytest.fixture
def repo(tmp_path):
    for rel in (placed.RESULT, placed.FILE):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / placed.RESULT).write_text(json.dumps({"inputs": "sha256:aa"}), encoding="utf-8")
    return tmp_path


def test_the_placed_bones_come_back_as_saved(repo):
    v, f = np.arange(9.0).reshape(3, 3), np.array([[0, 1, 2]])
    placed.save(repo, "sha256:aa", {"FMA1": (v, f)})
    got = placed.load(repo)
    assert list(got) == ["FMA1"] and np.array_equal(got["FMA1"][0], v) and np.array_equal(got["FMA1"][1], f)


def test_bones_from_another_run_or_none_are_refused(repo):
    with pytest.raises(SystemExit, match="missing"):
        placed.load(repo)
    placed.save(repo, "sha256:bb", {})
    with pytest.raises(SystemExit, match="sha256:bb"):
        placed.load(repo)
