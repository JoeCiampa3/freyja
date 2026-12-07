"""Record 0040 (proposed): the trunk joint centres placed in the unmoved sculpt from surface landmarks (Dumas et al. 2015 Table 1), the segment angles that follow, the
sculpt stance that gives the model those angles, and the success gates. The method is tested on synthetic geometry with a known answer; the committed result is
tested against a fresh run and against its gates."""
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import offsets, trunk_joints as tj  # noqa: E402

RESULT = REPO / tj.RESULT_PATH
TABLE_C7, TABLE_SUP = np.array([-61.0, 28.0]), np.array([49.0, -35.0])          # Dumas 2015 Table 1, female thorax, (X, Y) mm, origin the CJC


def _rot(deg):
    a = math.radians(deg)
    # a forward tilt of the segment's long axis: its Y axis (0, 1) goes to (sin a, cos a) in (x anterior, z up)
    return np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]])


def test_the_landmark_fit_recovers_a_known_cjc_tilt_and_scale():
    cjc, tilt, scale = np.array([10.0, 560.0]), 9.0, 0.93
    c7 = cjc + scale * _rot(tilt) @ TABLE_C7
    sup = cjc + scale * _rot(tilt) @ TABLE_SUP
    fit = tj.fit_thorax(c7, sup, TABLE_C7, TABLE_SUP)
    assert fit["cjc"] == pytest.approx(cjc, abs=1e-9)
    assert fit["tilt_deg"] == pytest.approx(tilt, abs=1e-9)
    assert fit["scale"] == pytest.approx(scale, abs=1e-12)
    assert fit["axis"] == pytest.approx([math.sin(math.radians(tilt)), math.cos(math.radians(tilt))], abs=1e-12)


def test_the_rotation_convention_is_a_forward_tilt():
    assert _rot(10.0) @ np.array([0.0, 1.0]) == pytest.approx([math.sin(math.radians(10)), math.cos(math.radians(10))])
    assert tj.tilt_deg(np.array([1.0, 1.0])) == pytest.approx(45.0)                 # top forward is positive
    assert tj.tilt_deg(np.array([-1.0, 1.0])) == pytest.approx(-45.0)


def _box():
    """A closed box x -50..70, y -100..100, z 0..1000 as triangles."""
    xs, ys, zs = (-50.0, 70.0), (-100.0, 100.0), (0.0, 1000.0)
    V = np.array([(x, y, z) for x in xs for y in ys for z in zs])
    idx = lambda i, j, k: i * 4 + j * 2 + k  # noqa: E731
    quads = [(idx(0, 0, 0), idx(0, 1, 0), idx(0, 1, 1), idx(0, 0, 1)), (idx(1, 0, 0), idx(1, 0, 1), idx(1, 1, 1), idx(1, 1, 0)),
             (idx(0, 0, 0), idx(0, 0, 1), idx(1, 0, 1), idx(1, 0, 0)), (idx(0, 1, 0), idx(1, 1, 0), idx(1, 1, 1), idx(0, 1, 1)),
             (idx(0, 0, 0), idx(1, 0, 0), idx(1, 1, 0), idx(0, 1, 0)), (idx(0, 0, 1), idx(0, 1, 1), idx(1, 1, 1), idx(1, 0, 1))]
    F = np.array([t for q in quads for t in ((q[0], q[1], q[2]), (q[0], q[2], q[3]))])
    return V, F


def test_the_midline_profile_reads_the_back_and_front_skin():
    V, F = _box()
    segs = tj.midline_segments(V, F)
    assert tj.skin_x(segs, 500.0, "back") == pytest.approx(-50.0)
    assert tj.skin_x(segs, 500.0, "front") == pytest.approx(70.0)
    with pytest.raises(ValueError):
        tj.skin_x(segs, 1500.0, "back")


def test_the_back_landmarks_recover_a_known_tjc():
    """Second TJC estimate (record 0040 open item 1): RR10's height fixes the TJC's height, MSR10 on the back skin fixes its x, the abdomen axis running from the LJC."""
    V, F = _box()
    segs = tj.midline_segments(V, F)
    s = 0.95
    msr, rr = s * np.array([-53.0, -1.0]), s * np.array([32.0, -21.0])
    u = tj.unit_from_tilt(14.0)
    X = np.array([u[1], -u[0]])
    tjc = np.array([-50.0 - (msr[0] * X[0] + msr[1] * u[0]), 500.0])
    ljc = tjc - 120.0 * u
    z_rr10 = tjc[1] + rr[0] * X[1] + rr[1] * u[1]
    got = tj.tjc_from_back(segs, {"dx": 0.0, "dz": 0.0}, ljc, z_rr10, msr, rr, start=tjc + np.array([25.0, -15.0]))
    assert got == pytest.approx(tjc, abs=1e-6)


def test_two_correlated_estimates_combine_by_least_variance():
    w, var = tj.combine_weight(var1=4.0, var2=1.0, cov=0.0)
    assert w == pytest.approx(0.2) and var == pytest.approx(0.8)              # independent: inverse variance, w on the first
    w, var = tj.combine_weight(var1=9.0, var2=4.0, cov=3.0)
    assert w == pytest.approx((4.0 - 3.0) / (9.0 + 4.0 - 6.0))
    assert var == pytest.approx(w * w * 9.0 + (1 - w) ** 2 * 4.0 + 2 * w * (1 - w) * 3.0)
    for ww in (w - 0.05, w + 0.05):                                             # and it is the minimum
        assert ww * ww * 9.0 + (1 - ww) ** 2 * 4.0 + 2 * ww * (1 - ww) * 3.0 > var


def test_the_chain_closes_on_the_landmark_cjc_when_the_lengths_agree():
    ljc = np.array([-35.0, 107.0])
    u_ab, u_th = tj.unit_from_tilt(20.0), tj.unit_from_tilt(9.0)
    tjc = ljc + 127.0 * u_ab
    cjc = tjc + 329.0 * u_th
    ch = tj.chain(ljc, tjc_landmark=tjc, u_thorax=u_th, u_head=tj.unit_from_tilt(-3.0), lengths={"abdomen": 127.0, "thorax": 329.0, "head_neck": 280.0})
    assert ch["cjc"] == pytest.approx(cjc, abs=1e-9)
    assert ch["closure_mm"] == pytest.approx(0.0, abs=1e-9)
    ch2 = tj.chain(ljc, tjc_landmark=ljc + 137.0 * u_ab, u_thorax=u_th, u_head=tj.unit_from_tilt(-3.0), lengths={"abdomen": 127.0, "thorax": 329.0, "head_neck": 280.0})
    assert ch2["closure_mm"] == pytest.approx(-10.0, abs=1e-9)                       # sheet minus measured abdomen length, along the abdomen axis


def test_the_sculpt_stance_gives_the_model_the_requested_segment_angles():
    """The stance offsets are applied through leanpose's own pose parameters; forward kinematics must put the model's LJC, TJC and CJC where the analytic chain does."""
    m = offsets.load_model()
    angles = {"pelvis_tilt_deg": 12.0, "abdomen_deg": 18.0, "thorax_deg": 7.0, "head_neck_deg": -2.0}
    q = tj.stance_qpos(m, tj.stance_pose(angles), lean=False)
    s = offsets.sim_stack(m, q)
    base = offsets.sim_stack(m, offsets.stance_qpos(m, 12.0))
    ljc = np.array([base["ljc"]["x"], base["ljc"]["z"]])
    assert [s["ljc"]["x"], s["ljc"]["z"]] == pytest.approx(ljc, abs=1e-6)
    L = tj.model_lengths(m)
    tjc = ljc + L["abdomen"] * tj.unit_from_tilt(18.0)
    cjc = tjc + L["thorax"] * tj.unit_from_tilt(7.0)
    assert [s["tjc"]["x"], s["tjc"]["z"]] == pytest.approx(tjc, abs=1e-6)
    assert [s["cjc"]["x"], s["cjc"]["z"]] == pytest.approx(cjc, abs=1e-6)
    top = tj.head_top(m, q)
    assert [top[0], top[1]] == pytest.approx(cjc + L["head_neck"] * tj.unit_from_tilt(-2.0), abs=1e-6)


def test_section_margin_is_the_distance_to_the_skin_inside_a_known_section():
    inside = np.zeros((40, 40), bool)
    inside[5:35, 5:35] = True                                                          # a 60 mm square on a 2 mm grid
    m = tj.section_margin(inside, origin_xy=(0.0, 0.0), h=2.0, point_xy=(40.0, 40.0))  # the centre: 30 mm from every side
    assert m == pytest.approx(30.0, abs=2.0)
    assert tj.section_margin(inside, (0.0, 0.0), 2.0, (2.0, 40.0)) < 0                 # outside the section


# ---- the committed result -------------------------------------------------------------------------------------------------------------------

needs_result = pytest.mark.skipif(not RESULT.exists(), reason=f"{tj.RESULT_PATH} not generated (fy envelope trunk-joints)")


@pytest.fixture(scope="module")
def result():
    return json.loads(RESULT.read_text(encoding="utf-8"))


@needs_result
def test_the_committed_result_is_what_the_tool_produces_now(result):
    fresh = json.loads(json.dumps(tj.run(REPO, REPO / "data/makehuman/freyja-body-v3.obj")))
    assert fresh == result


@needs_result
def test_every_gate_is_evaluated_from_its_own_numbers(result):
    g = result["gates"]
    assert set(g) == set(tj.GATES)
    for name, row in g.items():
        assert row["pass"] == tj.evaluate_gate(name, row), name


G6_XFAIL = pytest.mark.xfail(strict=True, reason="memo 95 finding 2: tilting the abdomen, thorax and head to the sculpt's angles lowers the vertex below ADR 0038's stature "
                                                    "closure, which is closed with the pelvis tilt only. Owner: Joe (the sheet's k). Remove when k is closed on the sculpt stance. "
                                                    "Review by 2027-01-31.")


@needs_result
@pytest.mark.parametrize("name", [pytest.param(n, marks=G6_XFAIL) if n == "G6_stature_in_the_sculpt_stance" else n for n in sorted(tj.GATES)])
def test_gate(result, name):
    row = result["gates"][name]
    assert row["pass"], f"{name}: {row['measured']} against {row['limit']} ({row['why']})"
