"""analysis/makehuman_v4.py (memo 172): v4 is v2 with the arm targets at v4's weights and a hand-made shape edit, kept as whole steps of the OBJ's last decimal."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools"), str(ROOT / "analysis")]
import makehuman_v4 as v4  # noqa: E402

BASE = b"mtllib freyja-body-v3.mtl\nv 0.0000 1.0000 2.0000\nv -0.5000 0.2500 0.1000\nv 3.0000 3.0000 3.0000\nvt 0 0\nf 1/1 2/1 3/1\n"
PICKED = BASE.replace(b"v -0.5000 0.2500 0.1000", b"v -0.5123 0.2500 0.1001")


def test_the_edit_is_what_the_picked_file_changes_and_puts_it_back():
    e = v4.shape_edit(BASE, PICKED)
    assert e.tolist() == [[0, 0, 0], [-123, 0, 1], [0, 0, 0]]
    assert v4.apply_edit(BASE, e) == PICKED.replace(b"body-v3.mtl", b"body-v4.mtl")


def test_the_edit_survives_its_file():
    e = v4.shape_edit(BASE, PICKED)
    assert np.array_equal(v4.parse_edit(v4.edit_text(e, "picked.obj", "ab" * 32)), e)


def test_a_picked_file_with_other_faces_is_refused():
    with pytest.raises(ValueError, match="other than its vertices"):
        v4.shape_edit(BASE, PICKED.replace(b"f 1/1 2/1", b"f 2/1 1/1"))
