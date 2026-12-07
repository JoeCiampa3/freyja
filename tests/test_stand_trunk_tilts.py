"""Record 0040 D4: the design standing posture takes the sculpt's trunk tilts. The sheet's design range carries three optional keys (the abdomen, thorax and head and
neck tilts, degrees forward of vertical); the snapshot passes them on; every reader of the design stance (leanpose.design_stance, gait, simrun, the top-of-head
check, the envelope offsets) poses the trunk by them. Absent keys give the old plumb trunk."""
import csv
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "sim" / "scripts"))
sys.path.insert(0, str(REPO / "tools"))

import foot_help as fh  # noqa: E402
import gait  # noqa: E402
import leanpose  # noqa: E402
import pre_processor as pp  # noqa: E402
import simrun  # noqa: E402
from envelope import offsets, trunk_joints as tj  # noqa: E402

TRUNK = {"abdomen": 16.6, "thorax": 3.8, "head_neck": 2.5}
SHEET_KEYS = {"stand_abdomen_tilt_deg": "abdomen", "stand_thorax_tilt_deg": "thorax", "stand_head_neck_tilt_deg": "head_neck"}


def read(rows):
    r = pp.Report()
    return pp.read_design(pp.RawTable("design", "BSIP Reference", 10, 1, rows), r), r


def test_the_trunk_tilts_are_optional_design_keys():
    out, r = read([[k, v] for k, v in fh.SPEC_DESIGN.items()])
    assert r.errors == [] and not any(k in out for k in SHEET_KEYS)
    out, r = read([[k, v] for k, v in fh.SPEC_DESIGN.items()] + [[k, TRUNK[v]] for k, v in SHEET_KEYS.items()])
    assert r.errors == [] and r.warnings == []
    assert {v: out[k].value for k, v in SHEET_KEYS.items()} == TRUNK               # degrees, the model's angle unit, as the pelvis tilt
    out, r = read([[k, v] for k, v in fh.SPEC_DESIGN.items()] + [["stand_head_neck_tilt_deg", -3.0]])
    assert r.errors == [] and out["stand_head_neck_tilt_deg"].value == -3.0        # a backward tilt is a tilt
    _, r = read([[k, v] for k, v in fh.SPEC_DESIGN.items()] + [["stand_thorax_tilt_deg", 60.0]])
    assert r.errors                                                                  # beyond 45 degrees: a wrong unit, not a posture


def test_the_design_pose_takes_the_trunk_tilts_as_joint_offsets():
    assert leanpose.design_pose(12.0) == {"pelvic_tilt_deg": 12.0, "lsj_fe_deg": -12.0}
    p = leanpose.design_pose(12.0, TRUNK)
    assert p == pytest.approx({"pelvic_tilt_deg": 12.0, "lsj_fe_deg": 16.6 - 12.0, "tj_fe_deg": 3.8 - 16.6, "cj_fe_deg": 2.5 - 3.8})
    assert p == pytest.approx(tj.stance_pose({"pelvis_tilt_deg": 12.0, "abdomen_deg": 16.6, "thorax_deg": 3.8, "head_neck_deg": 2.5}))


def test_the_design_stance_puts_the_trunk_at_the_tilts():
    m = offsets.load_model()
    q = leanpose.design_stance(m, 12.0, offsets.FEET, upright=True, trunk_deg=TRUNK).qpos
    s = offsets.sim_stack(m, q)
    L = tj.model_lengths(m)
    ljc = np.array([s["ljc"]["x"], s["ljc"]["z"]])
    assert [s["tjc"]["x"], s["tjc"]["z"]] == pytest.approx(ljc + L["abdomen"] * tj.unit_from_tilt(16.6), abs=1e-6)
    plumb = leanpose.design_stance(m, 12.0, offsets.FEET, upright=True).qpos
    assert np.array_equal(leanpose.design_stance(m, 12.0, offsets.FEET, upright=True, trunk_deg={}).qpos, plumb)
    assert np.allclose(offsets.stance_qpos(m, 12.0, trunk_deg=TRUNK), q, atol=1e-12)


def _snapshot(tmp_path, values, name="snapshot.csv"):
    p = tmp_path / name
    with p.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["placeholder", "value", "source"])
        for k, v in values.items():
            w.writerow([k, v, "test"])
    return p


def test_the_snapshot_trunk_tilts_reach_gait_and_simrun(tmp_path):
    snap = _snapshot(tmp_path, {"stand_pelvis_tilt_deg": 12.0, **{k: TRUNK[v] for k, v in SHEET_KEYS.items()}})
    assert gait.snapshot_stand_trunk_deg(snap) == TRUNK
    assert gait.snapshot_stand_trunk_deg(_snapshot(tmp_path, {"stand_pelvis_tilt_deg": 12.0}, "plain.csv")) == {}
    p = simrun.pose_with_design_tilt({"com_x_rel_ankle_m": 0.0}, snap)
    assert p == pytest.approx({**leanpose.design_pose(12.0, TRUNK), "com_x_rel_ankle_m": 0.0})
    p = simrun.pose_with_design_tilt({"com_x_rel_ankle_m": 0.0, "tj_fe_deg": 0.0}, snap)
    assert p["tj_fe_deg"] == 0.0                                                       # the scenario's own value wins, as for the tilt
    model = REPO / "sim" / "models" / "freyja.xml"
    c = gait.Context(model, stand_tilt_deg=12.0, stand_trunk_deg=TRUNK)
    want = leanpose.design_stance(c.model, 12.0, gait.STANDING_FEET, trunk_deg=TRUNK).qpos
    assert np.allclose(c.stand, want, atol=1e-12)


def test_the_top_of_head_check_stands_the_trunk_at_its_tilts():
    sys.path.insert(0, str(REPO))
    from checks import checklib as cl, mjcf_checks  # noqa: F401
    ctx = cl.Context.from_xml_text((REPO / "sim" / "models" / "freyja.xml").read_text(encoding="utf-8"),
                                   {"stand_pelvis_tilt_deg": 12.0, "target_stature": 1.7})
    plumb = mjcf_checks.top_of_head(ctx).measured["top_of_head_m"]
    ctx2 = cl.Context.from_xml_text(ctx.xml_text, {"stand_pelvis_tilt_deg": 12.0, "target_stature": 1.7, **{k: TRUNK[v] for k, v in SHEET_KEYS.items()}})
    tilted = mjcf_checks.top_of_head(ctx2).measured["top_of_head_m"]
    L = tj.model_lengths(offsets.load_model())
    drop = sum(L[s] * (1 - np.cos(np.radians(TRUNK[s]))) for s in TRUNK) / 1000.0
    assert plumb - tilted == pytest.approx(drop, abs=1e-6)


SHEET_PENDING = pytest.mark.xfail(strict=True, reason="record 0040 D4: the sheet's design range does not carry the trunk tilts yet. Owner: Joe (the sheet). Remove "
                                                      "when the snapshot has stand_abdomen_tilt_deg, stand_thorax_tilt_deg and stand_head_neck_tilt_deg. Review by 2027-01-31.")


@SHEET_PENDING
def test_the_sheet_tilts_are_the_sculpt_placement():
    """The sheet's three tilts are typed from data/envelope/trunk_joints.json; they must agree to the 0.05 degrees of a value typed to one decimal."""
    got = gait.snapshot_stand_trunk_deg()
    a = json.loads((REPO / tj.RESULT_PATH).read_text(encoding="utf-8"))["angles_deg"]
    want = {"abdomen": a["abdomen_deg"], "thorax": a["thorax_deg"], "head_neck": a["head_neck_deg"]}
    assert set(got) == set(want)
    for k in want:
        assert got[k] == pytest.approx(want[k], abs=0.05), k
