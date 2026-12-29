"""tools/skeleton/girdle.py and data/skeleton/skeleton_refit.json (memo 172): the female skeleton inside the inner skin, and the shoulder joint read off it."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
from skeleton import girdle  # noqa: E402

OUT = ROOT / "data/skeleton/skeleton_refit.json"


def ball_margin(p):
    return 50.0 - np.linalg.norm(p, axis=1)


def test_tuck_brings_a_point_inside_and_leaves_far_points_alone():
    v = np.array([[51.0, 0, 0], [48.0, 5, 0], [0.0, 0, 0]])
    w, moved = girdle.tuck(v, ball_margin)
    assert ball_margin(w).min() >= 0 and 1.0 <= moved < 1.2 and np.array_equal(w[2], v[2])


def test_tuck_refuses_a_large_move():
    with pytest.raises(ValueError, match="tuck"):
        girdle.tuck(np.array([[60.0, 0, 0]]), ball_margin)


def test_the_collarbone_ends_are_its_inner_and_outer_ends():
    v = np.array([[0, 0, 20.0], [2, 0, 24.0], [10, 5, 90.0], [20, 10, 150.0], [22, 10, 146.0]])
    a, b = girdle.ends(v)
    assert a.tolist() == [1, 0, 22] and b.tolist() == [21, 10, 148]


@pytest.fixture(scope="module")
def res():
    return json.loads(OUT.read_text(encoding="utf-8"))


def test_every_bone_is_inside_the_regional_inner_skin(res):
    assert len(res["bones"]) > 40
    assert min(b["least_margin_mm"] for b in res["bones"].values()) >= 0
    assert max(b["tucked_mm"] for b in res["bones"].values()) <= 6.0


def test_the_ball_is_nearer_the_arms_middle_line_than_todays_joint(res):
    s, a = res["shoulder_joint"], res["upper_arm"]
    assert s["off_arm_middle_line_mm"] < s["today_off_arm_middle_line_mm"]
    assert a["ball_to_elbow_mm"] == pytest.approx(np.linalg.norm(np.subtract(s["ball_mm"], a["elbow_mm"])), abs=0.2)


def test_the_shoulder_bones_clear_the_ribs(res):
    assert min(res["shoulder_fit"]["rib_gap_mm"].values()) > 0


def test_the_record_matches_its_inputs(res):
    """The inputs inside the repo; the source set is outside it, so its share of the hash cannot be rebuilt here."""
    assert res["body"] == "data/makehuman/freyja-body-v4.obj" and set(res["sensitivity"]) and res["schema"] == "skeleton-refit/1"
