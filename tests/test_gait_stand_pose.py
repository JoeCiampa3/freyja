"""Record 0040 (proposed): the gait runner can stand the model in the sculpt stance (the trunk segment angles of data/envelope/trunk_joints.json) instead of the
design stance, selected by the spec's `stand_pose`, so the gait can be rerun to see whether the trunk angles matter. The default is unchanged."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "tools"))

import gait  # noqa: E402
import leanpose  # noqa: E402

MODEL = str(REPO / "sim" / "models" / "freyja.xml")
TJ = json.loads((REPO / "data/envelope/trunk_joints.json").read_text(encoding="utf-8"))


def test_the_default_stand_is_still_the_design_stance():
    c = gait.Context(MODEL)
    want = leanpose.design_stance(c.model, gait.snapshot_stand_tilt_deg(), gait.STANDING_FEET, trunk_deg=gait.snapshot_stand_trunk_deg()).qpos
    assert np.allclose(c.stand, want, atol=1e-12)


def test_the_sculpt_stand_takes_the_trunk_angles_and_the_same_lean_rule():
    c = gait.Context(MODEL, stand_pose="sculpt")
    pose = TJ["sculpt_stance"]["pose"]
    want = leanpose.solve_lean(c.model, 0.0, gait.STANDING_FEET, leanpose.pose_offsets(c.model, pose)).qpos
    assert np.allclose(c.stand, want, atol=1e-12)
    assert not np.allclose(c.stand, gait.Context(MODEL).stand)


def test_an_unknown_stand_pose_is_refused():
    with pytest.raises(gait.GaitError):
        gait.check_stand_pose({"stand_pose": "slouch"})
    assert gait.check_stand_pose({}) == "design"


def test_the_tasks_carry_the_stand_pose():
    spec = gait.load_spec("walk_treadmill_sculpt")
    manifest = {"subjects": {"AB06": {"strides": {"0.5": 1, "1.4": 1, "1.6": 1}}}}
    spec = {**spec, "subjects": ["AB06"]}
    t = gait._tasks(spec, manifest, MODEL, "processed", ["B"], 6.0, 0.0, 1, False, False, False)
    assert {x["stand_pose"] for x in t} == {"sculpt"}


def test_the_sculpt_spec_is_walk_treadmill_with_only_the_name_and_the_stand_pose_changed():
    a = yaml.safe_load((REPO / "sim/scenarios/gait/walk_treadmill.yaml").read_text(encoding="utf-8"))
    b = yaml.safe_load((REPO / "sim/scenarios/gait/walk_treadmill_sculpt.yaml").read_text(encoding="utf-8"))
    assert b.pop("stand_pose") == "sculpt" and b.pop("name") == "walk_treadmill_sculpt"
    a.pop("name")
    assert a == b
