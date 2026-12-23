"""Volume-extractor brief 7, item 2: where the sim's trunk stack stands against the mesh trunk centre line at the LJC, TJC, CJC and SJC planes, in the zero pose and in the design stance
(12 degrees of pelvis tilt, lumbosacral extension 12 degrees, ADR 0004). A report: nothing in the sim changes."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import field, frames, offsets  # noqa: E402
from envelope.synthetic import frustum  # noqa: E402

ENV = REPO / "data" / "envelope"
CACHE = ENV / "cache"
SNAPSHOT = REPO / "params" / "snapshot.csv"
HJC_X = frames.hjc_x_in_pelvis_mm(SNAPSHOT)
import csv as _csv  # noqa: E402
SNAP = {r["placeholder"]: r["value"] for r in _csv.DictReader(SNAPSHOT.open(encoding="utf-8", newline=""))}
MM = lambda k: float(SNAP[k]) * 1000.0  # noqa: E731
HJC_Z = -MM("thigh_right_pos_z")                                              # the model's pelvis-to-hip drop, mm (97.68 at k 1.0504, 98.06 at k 1.05439)
built = pytest.mark.skipif(not (CACHE / "head_neck.npz").exists() or "model_to_segment_mm" not in field.Segment.load(CACHE / "head_neck.npz").meta,
                           reason="the built segments are a gitignored cache (fy envelope build)")


def model():
    return offsets.load_model()


def test_zero_pose_stack_stands_hjc_x_behind_the_hip_on_one_vertical():
    s = offsets.sim_stack(model(), offsets.zero_qpos(model()))
    for k in ("ljc", "tjc", "cjc"):
        assert s[k]["x"] == pytest.approx(-HJC_X, abs=1e-6) and s[k]["y"] == pytest.approx(0.0, abs=1e-9)
    assert s["ljc"]["z"] == pytest.approx(HJC_Z, abs=1e-6)
    assert s["tjc"]["z"] - s["ljc"]["z"] == pytest.approx(MM("abdomen_length"), abs=1e-6) and s["cjc"]["z"] - s["tjc"]["z"] == pytest.approx(MM("thorax_length"), abs=1e-6)
    assert s["sjc"]["point_x"] - s["cjc"]["x"] == pytest.approx(MM("upper_arm_right_pos_x"), abs=1e-6) and s["sjc"]["z"] - s["cjc"]["z"] == pytest.approx(MM("upper_arm_right_pos_z"), abs=1e-6)


def test_design_stance_is_the_pelvis_rotated_about_the_hip_and_the_trunk_plumb():
    m = model()
    s = offsets.sim_stack(m, offsets.stance_qpos(m, 12.0))
    th = np.radians(12.0)
    x = -HJC_X * np.cos(th) + HJC_Z * np.sin(th)                             # the zero-pose LSJ (-56.7, 97.7) rotated forward by the tilt about the hip
    z = HJC_X * np.sin(th) + HJC_Z * np.cos(th)
    assert s["ljc"]["x"] == pytest.approx(x, abs=0.01) and s["ljc"]["z"] == pytest.approx(z, abs=0.01)
    assert z - HJC_Z == pytest.approx(6.843, abs=0.02)                        # 6.896 since adr-0047 D1 (HJC x 56.937 -> 43.472: -13.465 sin 12 = -2.800); memo 34's 9.66 mm at k 1.0504; 9.695 at k 1.05439 (adr-0040 D6);
    #                                                                           6.869 = 97.904 (cos 12 - 1) + 43.328 sin 12 at k 1.052736 (memo 104b); 6.843 = 97.754 (cos 12 - 1) + 43.187 sin 12 at k 1.051120 (memo 113b)
    for k in ("tjc", "cjc"):
        assert s[k]["x"] == pytest.approx(s["ljc"]["x"], abs=1e-6)            # the trunk stack is vertical
    assert s["tjc"]["z"] - s["ljc"]["z"] == pytest.approx(MM("abdomen_length"), abs=1e-6)
    assert -22.33 < s["ljc"]["x"] < -21.33 and 104.20 < s["ljc"]["z"] < 105.20  # (-22.134, 104.954) since adr-0047 D1: ADR 0004's band (-35.5..-34.5, 107.0..108.0; "about 34 forward and 107.5 below at 12.43 degrees") shifted by the hip move, +13.465 cos 12 = +13.171 in x, -13.465 sin 12 = -2.800 in z


def test_the_centroid_of_a_section_is_the_centre_of_an_offset_cylinder():
    v, f = frustum(40, 40, 60, -360)
    seg = field.build_segment(v + np.array([7.0, -3.0, 0.0]), f, length=300.0, voxel=2.0, z_top=0.0, margin=40.0)
    c = offsets.section_centroid(seg, 100.0)
    assert c["x"] == pytest.approx(7.0, abs=0.5) and c["y"] == pytest.approx(-3.0, abs=0.5) and c["area_mm2"] == pytest.approx(np.pi * 40 ** 2, rel=0.01)


ROUNDED_THREE = 1.5e-3      # the three numbers are each rounded to offsets.ROUND = 3 decimals: their sum is off by at most 3 x 0.0005 mm
ROUNDED_FOUR = 4 * 0.5e-3 + 1e-5   # mm: a difference of two displacements is four numbers each rounded to offsets.ROUND = 3 decimals; the predicted side carries the
#                                    stance's rounded x and z times |cos lean - 1| and |sin lean|, under 1e-5 mm for a lean under 0.5 deg


def stance_lean_rad(m) -> float:
    """The lean the report's stance_lean pose carries: the design stance's solved lean about the ankle (positive forward), from the snapshot's tilts as offsets.report reads them."""
    trunk = {s: float(SNAP[k]) for k, s in offsets.TRUNK_TILT_KEYS.items() if k in SNAP}
    return float(offsets._leanpose().design_stance(m, float(SNAP["stand_pelvis_tilt_deg"]), offsets.FEET, com_x_rel_ankle_m=0.0, trunk_deg=trunk).lean_rad)


def lean_turns_the_stack(st, ln, lean) -> bool:
    """stance_lean is the stance turned rigidly about the ankle axis by `lean` (leanpose.solve_lean: the ankle angle, the root pitched to keep the soles flat and shifted
    to keep the ankle). For two trunk joints a above b the difference of their x displacements is then (cos lean - 1)(x_a - x_b) + sin lean (z_a - z_b), the ankle
    cancelling, and it has the lean's sign: the higher joint moves further the lean's way. Sign and size both come from the solved lean, so the statement holds for a
    lean of either sign (Joe's ruling on memo 104, question 3; the lean was -0.016 deg at memo 104 and +0.265 at memo 104b)."""
    s = math.copysign(1.0, lean)
    for a, b in (("tjc", "ljc"), ("cjc", "tjc"), ("cjc", "ljc")):
        got = (ln[a]["sim"]["x"] - st[a]["sim"]["x"]) - (ln[b]["sim"]["x"] - st[b]["sim"]["x"])
        want = (math.cos(lean) - 1.0) * (st[a]["sim"]["x"] - st[b]["sim"]["x"]) + math.sin(lean) * (st[a]["sim"]["z"] - st[b]["sim"]["z"])
        if abs(got - want) > ROUNDED_FOUR or s * got <= 0.0:
            return False
    return True


def test_the_lean_check_fails_on_a_wrong_lean():
    """The mutation test of lean_turns_the_stack, on the committed report (no cache needed): the solved lean passes; its opposite, twice it and half it do not."""
    rep = json.loads((ENV / "trunk_offsets.json").read_text())
    st, ln = rep["poses"]["stance"]["planes"], rep["poses"]["stance_lean"]["planes"]
    lean = stance_lean_rad(model())
    assert lean_turns_the_stack(st, ln, lean)
    for wrong in (-lean, 2.0 * lean, 0.5 * lean):
        assert not lean_turns_the_stack(st, ln, wrong), wrong


@built
def test_the_report_is_sim_less_mesh_and_matches_the_committed_file():
    rep = offsets.report(REPO, CACHE)
    zero = rep["poses"]["zero"]["planes"]
    for plane in ("ljc", "tjc", "cjc", "sjc"):
        for e in zero[plane]["mesh"]:
            assert e["offset_x_mm"] == pytest.approx(zero[plane]["sim"]["x"] - e["centroid_x_mm"], abs=ROUNDED_THREE)
            assert e["offset_y_mm"] == pytest.approx(zero[plane]["sim"]["y"] - e["centroid_y_mm"], abs=ROUNDED_THREE)
    e = zero["tjc"]["mesh"][1]                                                   # the skin margin at the stack point, against the body field read directly
    thorax = field.Segment.load(CACHE / "thorax.npz")
    assert e["body"] == "thorax" and e["skin_margin_at_stack_mm"] == pytest.approx(
        float(thorax.signed_distance([[zero["tjc"]["sim"]["x"], zero["tjc"]["sim"]["y"], -e["station_mm"]]])[0]), abs=1e-3)
    assert len(zero["ljc"]["mesh"]) == 2 and len(zero["cjc"]["mesh"]) == 2        # a plane is the boundary of two bodies: both are reported
    st, ln = rep["poses"]["stance"]["planes"], rep["poses"]["stance_lean"]["planes"]              # the lean about the ankle (a sensitivity) turns the stack about the ankle
    assert ln["cjc"]["sim"]["x"] > ln["tjc"]["sim"]["x"] > ln["ljc"]["sim"]["x"] > st["ljc"]["sim"]["x"] - 5.0           # the tilted stack goes forward with height
    assert lean_turns_the_stack(st, ln, stance_lean_rad(model()))     # by the solved lean, whichever way (was: the leaned CJC ahead of the unleaned, a forward lean assumed)
    assert ln["tjc"]["sim"]["x"] < ln["sjc"]["sim"]["x"] < ln["cjc"]["sim"]["x"]                   # the thorax axis at the SJC's height lies between the TJC and CJC origins
    assert rep["poses"]["stance"]["rise_mm"] == pytest.approx(6.843, abs=0.02)    # 6.896 since adr-0047 D1 (-13.465 sin 12 = -2.800); 9.67 at k 1.0504; 9.695 at k 1.05439 (adr-0040 D6); 6.869 at k 1.052736 (memo 104b); 6.843 at k 1.051120 (memo 113b)
    assert rep["poses"]["stance"]["tilt_deg"] == 12.0 and rep["mesh_hip_line_x_mm"] == pytest.approx(field.Segment.load(CACHE / "pelvis.npz").meta["mesh_hip_line_x_mm"], abs=5.1e-4)      # the report rounds to 3 decimals
    committed = json.loads((ENV / "trunk_offsets.json").read_text())
    assert json.loads(json.dumps(rep, sort_keys=True)) == {k: v for k, v in committed.items() if k not in ("generated_by", "inputs", "input_files")}
