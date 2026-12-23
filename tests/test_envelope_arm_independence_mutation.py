"""Brief 11 Part B's mutation: with the body raster's old bounding box (origin at the body's own extent), displacing the arms does move a leg output, so
tests/test_envelope_arm_independence.py can fail. In a file of its own so that its two leg builds run beside the others (memo 114); it never needed
the unchanged build that file's fixture makes."""
import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from arm_independence_help import _same, displaced, features, leg_outputs, load, moved  # noqa: E402


@pytest.mark.slow
def test_mutation_the_bounding_box_origin_fails_the_above(monkeypatch):
    inp, arm = load()

    def old(self, V, F, z_hi, h=features.GRID_MM, margin=6.0):
        x0, x1 = V[:, 0].min() - margin, V[:, 0].max() + margin
        y0, y1 = V[:, 1].min() - margin, V[:, 1].max() + margin
        self.h, self.o = h, np.array([x0, y0, -margin])
        shape = (int(np.ceil((x1 - x0) / h)), int(np.ceil((y1 - y0) / h)), int(np.ceil((z_hi + margin) / h)))
        self.inside, self.odd = features.field.parity_inside(V, F, self.o, h, shape)
    monkeypatch.setattr(features.BodyRaster, "__init__", old)
    got = leg_outputs(moved(inp, displaced(inp.V, arm)))
    ref = leg_outputs(inp)
    assert any(not _same(got[k], ref[k]) for k in got)          # beyond float noise, as the test above now compares
