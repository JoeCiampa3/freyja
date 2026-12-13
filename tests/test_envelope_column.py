"""memo 115: `fy envelope column`, the spine column (data/skeleton/spine_column.json) as the reserved components of each trunk body. It replaces
`fy envelope reserve` (the pinned spine modules of reservations.yaml) and the corridor as the spine volume the shoulder and fall analyses read."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import column  # noqa: E402


def test_the_workbench_frame_turns_into_the_envelope_mesh_frame():
    P = np.array([[10.0, 1200.0, 30.0]])                 # x anterior, y up, z right
    assert column.workbench_to_mesh(P).tolist() == [[10.0, -30.0, 1200.0]]          # x anterior, y left, z up


class _Shift:
    """A stand-in for bodies.TrunkMap: a translation in x and y and a stretch in z."""
    def apply(self, V):
        V = np.array(V, float)
        return np.c_[V[:, 0] + 3.0, V[:, 1] - 1.0, 2.0 * V[:, 2]]


def test_a_level_is_cut_at_the_body_planes_and_put_in_each_bodys_model_frame():
    lv = {"level": "L1", "zone": "junction", "centre_xz_mm": [20.0, 0.0], "diameter_mm": 80.0, "y_mm": [540.0, 560.0]}
    bodies = {"thorax": {"upper": 1400.0, "lower": 1100.0, "origin": (5.0, -1.0, 1400.0)},
              "abdomen": {"upper": 1100.0, "lower": 1000.0, "origin": (5.0, -1.0, 1100.0)}}
    pieces = column.pieces(lv, _Shift(), bodies, hjc_x_mm=40.0)
    # conformed: x 23, y -1, z 1080..1120; thorax takes 1100..1120, abdomen 1080..1100
    assert sorted(pieces) == ["abdomen", "thorax"]
    t, a = pieces["thorax"], pieces["abdomen"]
    assert t["primitive"] == {"type": "cylinder", "diameter": 80.0, "length": 20.0}
    assert (t["pose"]["tx"], t["pose"]["ty"], t["pose"]["tz"]) == pytest.approx((23.0 - 5.0 + 40.0, 0.0, 1110.0 - 1400.0))
    assert a["pose"]["tz"] == pytest.approx(1090.0 - 1100.0) and a["primitive"]["length"] == 20.0
    assert t["id"] == a["id"] == "part.spine.l1" and t["status"] == "reserved"


def test_a_level_outside_every_body_gives_nothing():
    lv = {"level": "T1", "zone": "cage_block", "centre_xz_mm": [0.0, 0.0], "diameter_mm": 90.0, "y_mm": [800.0, 810.0]}
    assert column.pieces(lv, _Shift(), {"thorax": {"upper": 1400.0, "lower": 1100.0, "origin": (0.0, 0.0, 1400.0)}}, 40.0) == {}


# ---------------------------------------------------------------- the committed registries

SPINE = json.loads((ROOT / "data/skeleton/spine_column.json").read_text(encoding="utf-8"))


def _reg(body):
    p = ROOT / f"data/envelope/reserved/{body}.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else {"components": []}


def test_every_level_is_reserved_once_over_its_whole_height_and_nothing_else_is():
    regs = {b: _reg(b) for b in column.BODIES}
    got = {}
    for b, r in regs.items():
        for c in r["components"]:
            assert c["source"].startswith("data/skeleton/spine_column.json") and c["status"] == "reserved"
            got.setdefault(c["id"], []).append(c)
    assert sorted(got) == sorted(f"part.spine.{x['level'].lower()}" for x in SPINE["levels"])
    for x in SPINE["levels"]:
        cs = got[f"part.spine.{x['level'].lower()}"]
        assert all(c["primitive"]["diameter"] == pytest.approx(x["diameter_mm"]) for c in cs)
        assert all(c["clearance_mm"] == column.CLEARANCE_MM for c in cs)


def test_the_pins_and_the_reserve_command_are_retired():
    doc = yaml.safe_load((ROOT / "data/envelope/reservations.yaml").read_text(encoding="utf-8"))
    assert "spine_v2" not in doc
    assert not (ROOT / "tools/envelope/reserve.py").exists() and not (ROOT / "data/envelope/reservations_result.json").exists()
    result = json.loads((ROOT / "data/envelope/column_result.json").read_text(encoding="utf-8"))
    assert result["spine_column"].startswith("sha256:") and set(result["bodies"]) <= set(column.BODIES)


def test_the_corridor_is_retired():
    """Memo 115 decision 3, done in memo 116: no analysis read the corridor cylinder once the column replaced it, so `fy envelope corridor`,
    its module, its registries and its result are gone, and trunk_joints.json no longer quotes its best d."""
    import subprocess
    tracked = subprocess.run(["git", "ls-files", "data/envelope/corridor", "data/envelope/corridor_result.json", "tools/envelope/corridor.py"],
                             cwd=ROOT, capture_output=True, text=True).stdout.split()
    assert tracked == [] and not (ROOT / "tools/envelope/corridor.py").exists()
    from envelope import cli
    assert not hasattr(cli, "cmd_corridor")
    assert "corridor_best_d_mm" not in json.loads((ROOT / "data/envelope/trunk_joints.json").read_text(encoding="utf-8"))
