"""Brief 11 Part B, the scaled arms: as tests/test_envelope_arm_independence.py (its docstring), in a file of its own so that its leg builds run beside
that file's (memo 114)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from arm_independence_help import _same, leg_outputs, load, moved, scaled  # noqa: E402


@pytest.fixture(scope="module")
def body():
    inp, arm = load()
    return inp, arm, leg_outputs(inp)


@pytest.mark.slow
@pytest.mark.parametrize("change", [scaled], ids=lambda f: f.__name__)
def test_moving_the_arms_leaves_every_leg_output_bit_identical(body, change):
    inp, arm, base = body
    got = leg_outputs(moved(inp, change(inp.V, arm)))
    # within float noise, as tests/test_envelope_arm_independence.py says (Joe's ruling of 2026-12-08, memo 96)
    assert {k: (got[k], base[k]) for k in got if not _same(got[k], base[k])} == {}
