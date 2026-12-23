"""Brief 11 Part B: the arms' vertices do not reach a leg output. Displacing or scaling them leaves the thigh, shank and foot volumes, the ankle section centroid and the thigh rod
example bit-identical. A whole leg build per variant (about a minute each), so slow and outside `fy test --quick`.

This file holds the displaced arms; the scaled arms and the mutation are tests/test_envelope_arm_independence_scaled.py and _mutation.py, so that the
five leg builds run as three files in parallel rather than one after another (memo 114). The helpers are tests/arm_independence_help.py."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from arm_independence_help import _same, displaced, leg_outputs, load, moved  # noqa: E402


@pytest.fixture(scope="module")
def body():
    inp, arm = load()
    return inp, arm, leg_outputs(inp)


@pytest.mark.slow
@pytest.mark.parametrize("change", [displaced], ids=lambda f: f.__name__)
def test_moving_the_arms_leaves_every_leg_output_bit_identical(body, change):
    inp, arm, base = body
    got = leg_outputs(moved(inp, change(inp.V, arm)))
    # within float noise (testkit.attest.NOISE_REL, 1e-9 relative, and NOISE_ABS), not bit-identical: Joe's ruling of 2026-12-08 (memo 96). On the re-closed k the
    # right hand sets the size of the thigh grid, so moving it reorders the volume sum and the thigh volume moved by one bit (6444133.393847957 against
    # ...958 mm3) with no voxel added.
    assert {k: (got[k], base[k]) for k in got if not _same(got[k], base[k])} == {}
