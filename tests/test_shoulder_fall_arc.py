"""analysis/shoulder_fall_arc.py (shoulder fall arc brief): gates G1 to G4 and G6, and the units the paths are built from.

The synthetic tests (G2's closed form, G3's contacts, G4's empty fixed set, the margin against `occupancy.component_margins`) need no cache. The output
tests read the committed data/shoulder/fall_arc.json; the one that rebuilds it (G6) needs data/envelope/cache/ (gitignored) and skips without it, saying so."""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only
import yaml
from scipy.spatial.transform import Rotation

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
SPEC = importlib.util.spec_from_file_location("shoulder_fall_arc", ROOT / "analysis" / "shoulder_fall_arc.py")
fa = importlib.util.module_from_spec(SPEC)
sys.modules["shoulder_fall_arc"] = fa
SPEC.loader.exec_module(fa)

from envelope import occupancy, oracle, registry  # noqa: E402

OUT = ROOT / fa.OUT
CACHE = ROOT / "data" / "envelope" / "cache" / "thorax.npz"
CONTACT_TOL_MM = oracle.SAMPLE_MM + 0.1          # G3: the oracle's sample spacing plus the 0.1 mm bisection
BISECT = 0.1


def cylinder_registry(tmp_path, centre, r=45.0, length=81.5, clearance=5.0):
    doc = {"schema": "components/1", "segment": "thorax",
           "components": [{"id": "part.test.cyl", "name": "cyl", "status": "reserved", "owner": "thorax",
                           "primitive": {"type": "cylinder", "diameter": 2 * r, "length": length},
                           "pose": {"tx": float(centre[0]), "ty": float(centre[1]), "tz": float(centre[2]), "rx": 0, "ry": 0, "rz": 0}, "clearance_mm": clearance}]}
    p = tmp_path / "reg.yaml"
    p.write_text(yaml.safe_dump(doc), encoding="utf-8")
    return p


# ---- inputs and strokes --------------------------------------------------------------------------------------------------------------------

def test_inputs_hold_no_value_an_address_holds():
    doc = yaml.safe_load((ROOT / fa.INPUTS).read_text(encoding="utf-8"))
    assert doc["schema"] == "shoulder-fall-arc-inputs/1" and doc["side"] == "right"
    text = (ROOT / fa.INPUTS).read_text(encoding="utf-8")
    for typed in ("540", "430", "57.3: ", "29.33"):
        assert f"value: {typed}" not in text
    assert doc["directions"]["backward"]["epsilon_limit"]["address"] == "snapshot#/shoulder_extension"


def test_s_res_is_computed_from_the_energy():
    assert fa.s_res_mm(540, 10, 0.6, 1.25) == pytest.approx(112.5)
    assert fa.s_res_mm(540, 40, 0.6, 1.25) == pytest.approx(28.125)
    assert fa.s_res_mm(430, 20, 0.6, 1.25) == pytest.approx(44.791666, abs=1e-5)
    assert fa.lowest_cap(56.25, {10: 112.5, 20: 56.25, 40: 28.125}) == 20
    assert fa.lowest_cap(28.0, {10: 112.5, 20: 56.25, 40: 28.125}) is None


def test_g1_every_direction_is_unit_and_in_its_family():
    inp = yaml.safe_load((ROOT / fa.INPUTS).read_text(encoding="utf-8"))
    dirs = fa.directions(inp, 57.3)
    assert len(dirs) == 4 + 3 + 3 + 5
    for d in dirs:
        assert d["unit_residual"] <= fa.UNIT_TOL
    f = {(d["family"], d["deg"]): d["f"] for d in dirs}
    assert np.allclose(f[("forward", 90.0)], [-1, 0, 0])            # arm forward: the shoulder is pushed back
    assert np.allclose(f[("sideways", 90.0)], [0, 1, 0])            # arm out to the right: pushed medially
    assert np.allclose(f[("backward", 30.0)], [0.5, 0, math.cos(math.radians(30))])
    assert np.allclose(f[("lateral", 0.0)], [0, 1, 0])
    assert f[("lateral", 45.0)][2] > 0                               # tilted up for positive gamma


# ---- G2: rotation kinematics -----------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("seed", range(6))
def test_g2_the_closed_form_matches_the_rotated_centre(seed):
    rng = np.random.default_rng(seed)
    P = rng.normal(0, 50, 3)
    r0 = rng.normal(0, 100, 3)
    f = fa.unit(rng.normal(0, 1, 3))
    n, lev = fa.rotation_axis(r0, f)
    for th in np.linspace(0.0, math.radians(80), 41):
        c = P + Rotation.from_rotvec(n * th).as_matrix() @ r0
        assert abs(np.linalg.norm(c - P) - np.linalg.norm(r0)) <= fa.KINEMATIC_TOL_MM
        assert abs(float(f @ (c - P - r0)) - float(fa.s_closed(th, r0, f))) <= fa.KINEMATIC_TOL_MM
    s_target = 0.5 * float(np.linalg.norm(r0)) * (1 + float(f @ -r0) / np.linalg.norm(r0))
    th = fa.theta_for_s(s_target, r0, f)
    assert float(fa.s_closed(th, r0, f)) == pytest.approx(s_target, abs=1e-9)
    assert fa.theta_for_s(float(np.linalg.norm(r0)) * (1 + float(f @ -r0) / np.linalg.norm(r0)) + 1.0, r0, f) is None


def test_g2_the_rotation_path_keeps_the_radius_and_the_closed_form():
    P, sjc, f = np.array([80.0, -25.0, -37.0]), np.array([50.0, -190.0, -78.0]), np.array([-1.0, 0.0, 0.0])
    rest = [fa.Part("ball", sjc, sjc, 29.0), fa.Part("capsule", P, sjc, 10.0)]
    path = fa.rotation_path(P, sjc, f, rest, 90.0, 0.25)
    kc = fa.kinematics_check(path, P, sjc - P, f)
    assert kc["radius_mm"] <= fa.KINEMATIC_TOL_MM and kc["s_mm"] <= fa.KINEMATIC_TOL_MM
    assert path.s(path.p_end) == pytest.approx(90.0, abs=1e-9)
    moved = path.parts(path.p_end)
    assert np.linalg.norm(moved[1].a - P) <= 1e-9                    # the pivot stays put


# ---- the oracle's component margin --------------------------------------------------------------------------------------------------------

def test_margins_equal_the_oracles_component_margins(tmp_path):
    reg = registry.load(cylinder_registry(tmp_path, (70.0, -90.0, -119.0)))
    items = fa.module_items(tmp_path / "reg.yaml")
    P, sjc, f = np.array([89.0, -25.0, -37.0]), np.array([51.6, -192.3, -77.6]), np.array([0.0, 0.0, -1.0])
    rest = [fa.Part("ball", sjc, sjc, 29.33), fa.Part("capsule", P, sjc, 9.0)]
    path = fa.rotation_path(P, sjc, f, rest, 200.0, 0.25)
    n, _ = fa.rotation_axis(sjc - P, f)
    for theta in (0.0, 0.2, 0.4):
        mine = fa.margins(path.parts(theta), items, cull=False)[0]["margin_mm"]
        # the same rigid motion as an oracle pose on the rest shapes: p = R p + t, R = Rz Ry Rx (extrinsic xyz)
        Rm = Rotation.from_rotvec(n * theta).as_matrix()
        pose = [*(P - Rm @ P), *Rotation.from_matrix(Rm).as_euler("xyz", degrees=True)]
        ref = occupancy.component_margins([p.shape() for p in rest], [pose], reg)[0]["margin_mm"]
        assert mine == pytest.approx(ref, abs=1e-9)


def test_the_cull_never_hides_a_negative_margin(tmp_path):
    items = fa.module_items(cylinder_registry(tmp_path, (0.0, 0.0, 0.0)))
    rng = np.random.default_rng(3)
    for _ in range(200):
        c = rng.uniform(-120, 120, 3)
        parts = [fa.Part("ball", c, c, 20.0)]
        full = fa.margins(parts, items, cull=False)[0]
        culled = fa.margins(parts, items, cull=True)[0]
        assert culled["lower_bound_mm"] <= full["margin_mm"] + 1e-9
        if culled["margin_mm"] is None:
            assert full["margin_mm"] >= 0.0


def test_segment_distance():
    assert fa.seg_seg_distance([0, 0, 0], [10, 0, 0], [5, 3, 0], [5, 3, 0]) == pytest.approx(3.0)
    assert fa.seg_seg_distance([0, 0, 0], [10, 0, 0], [5, 2, -5], [5, 2, 5]) == pytest.approx(2.0)
    assert fa.seg_seg_distance([0, 0, 0], [10, 0, 0], [12, 0, 0], [20, 0, 0]) == pytest.approx(2.0)
    assert fa.seg_seg_distance([0, 0, 0], [1, 0, 0], [0, 0, 0], [1, 0, 0]) == pytest.approx(0.0)


# ---- G3: contact, synthetic -------------------------------------------------------------------------------------------------------------------

R_CYL, CLR, R_BALL = 45.0, 5.0, 20.0


def test_g3_a_translated_ball_meets_a_cylinder_at_the_analytic_distance(tmp_path):
    items = fa.module_items(cylinder_registry(tmp_path, (0.0, 0.0, 0.0), r=R_CYL, clearance=CLR))
    start = np.array([-150.0, 10.0, 0.0])
    g = np.array([1.0, 0.0, 0.0])
    ball = fa.Part("ball", start, start, R_BALL)
    path = fa.Path_("T", lambda d: [ball.moved(np.eye(3), d * g)], lambda d: d, 200.0, 0.5, "mm", "limit")
    r = fa.run(path, items, BISECT)
    analytic = (150.0 - math.sqrt((R_CYL + CLR + R_BALL) ** 2 - 10.0 ** 2))
    assert not r["reached_run_limit"] and r["binding"]["id"] == "part.test.cyl"
    assert abs(r["s_avail_mm"] - analytic) <= CONTACT_TOL_MM
    assert r["first_contact_s_mm"] - r["s_avail_mm"] <= BISECT + 1e-9


def test_g3_a_rotated_ball_meets_a_cylinder_at_the_analytic_angle(tmp_path):
    items = fa.module_items(cylinder_registry(tmp_path, (0.0, 0.0, 0.0), r=R_CYL, clearance=CLR))
    P = np.array([0.0, -150.0, 0.0])
    sjc = P + np.array([150.0, 0.0, 0.0])
    f = np.array([0.0, 1.0, 0.0])                       # rotating in the horizontal plane about z through P, toward the cylinder at the origin
    path = fa.rotation_path(P, sjc, f, [fa.Part("ball", sjc, sjc, R_BALL)], 140.0, 0.25)
    r = fa.run(path, items, BISECT)
    # the centre at angle t: P + 150 (cos t, sin t, 0); contact when its distance to the axis is R_CYL + CLR + R_BALL
    D = R_CYL + CLR + R_BALL
    t = np.linspace(0, math.pi / 2, 200001)
    dist = np.hypot(150 * np.cos(t), -150 + 150 * np.sin(t))
    t_c = t[np.argmax(dist <= D)]
    s_c = 150 * math.sin(t_c)
    assert r["binding"]["id"] == "part.test.cyl"
    assert abs(r["s_avail_mm"] - s_c) <= CONTACT_TOL_MM


# ---- G4: order, and the empty fixed set ----------------------------------------------------------------------------------------------------

def test_g4_with_no_fixed_item_an_axial_path_reports_its_run_limit():
    P, sjc = np.array([89.0, -25.0, -37.0]), np.array([51.6, -192.3, -77.6])
    f = np.array([0.0, 1.0, 0.0])
    rest = [fa.Part("ball", sjc, sjc, 29.33), fa.Part("capsule", P, sjc, 13.0)]
    for path in (fa.axial_member_path(P, sjc, f, rest, 112.5, 0.5, 13.0), fa.axial_shared_path(P, sjc, f, rest, 112.5, 0.5)):
        r = fa.run(path, [], BISECT)
        assert r["reached_run_limit"] and r["s_avail_mm"] == pytest.approx(112.5, abs=1e-9) and r["binding"] is None


def test_g4_a_fixed_item_can_only_lower_the_stroke(tmp_path):
    items = fa.module_items(cylinder_registry(tmp_path, (0.0, 0.0, 0.0)))
    start = np.array([-150.0, 0.0, 0.0])
    ball = fa.Part("ball", start, start, R_BALL)
    path = fa.Path_("T", lambda d: [ball.moved(np.eye(3), d * np.array([1.0, 0, 0]))], lambda d: d, 200.0, 0.5, "mm", "limit")
    assert fa.run(path, items, BISECT)["s_avail_mm"] <= fa.run(path, [], BISECT)["s_avail_mm"]


# ---- pipeline guards brief 1, T5: the seam's at_s_mm on a plateau (memo 91 finding 7) -------------------------------------------------------

class _At:
    """A moving set that knows its parameter, so a seam function can be written as a function of the stroke."""
    name = "capsule"

    def __init__(self, d):
        self.d = d


def _seam_run(seam_of_d, p_end=100.0):
    path = fa.Path_("T", lambda d: [_At(d)], lambda d: d, p_end, 0.5, "mm", "limit")
    return fa.run(path, [], BISECT, seam=lambda parts: seam_of_d(parts[0].d))["seam"]


def test_t5_a_plateau_flat_to_rounding_noise_gives_the_same_at_s_whatever_the_noise():
    """Memo 91 finding 7: 190 to 255 samples within 5.3e-15 mm of the minimum, so the argmin followed the envelope's 1e-13 mm rounding. Two builds that
    differ only by that noise must name the same stroke: the smallest s within 1e-9 mm of the minimum."""
    def noise(lowest_at):
        return lambda d: 26.25 + 1e-13 * abs(d - lowest_at) / 100.0         # a plateau flat to 1e-13 mm (the envelope rounding), the rounding putting its lowest sample at `lowest_at`
    a, b = _seam_run(noise(60.0)), _seam_run(noise(30.0))
    assert a["at_s_mm"] == b["at_s_mm"] == 0.0                                  # the whole path is the plateau: the smallest s is the rest sample
    assert a["path_min_mm"] == pytest.approx(26.25, abs=1e-12)
    # the old rule (strict <, first occurrence) named different strokes for the same two builds
    def old(seam_of_d):
        best, at = seam_of_d(0.0), 0.0
        for d in np.arange(0.0, 100.0, 0.5)[1:]:
            v = seam_of_d(d)
            if v < best:
                best, at = v, d
        return at
    assert old(noise(60.0)) > old(noise(30.0)) > 0.0


def test_t5_a_real_minimum_beyond_the_tolerance_still_wins_and_a_tie_inside_it_takes_the_smallest_s():
    dip = lambda d: 50.0 - (3.0 if d >= 40.0 else 0.0)                        # 3 mm lower from s = 40 on: not a tie
    r = _seam_run(dip)
    assert r["path_min_mm"] == pytest.approx(47.0) and r["at_s_mm"] == 40.0
    tie = lambda d: 50.0 - (5e-10 if d >= 40.0 else 0.0)                      # 5e-10 mm lower: inside 1e-9, so the first s stays
    assert _seam_run(tie)["at_s_mm"] == 0.0
    outside = lambda d: 50.0 - (2e-9 if d >= 40.0 else 0.0)                   # 2e-9 mm lower: outside, so it moves
    assert _seam_run(outside)["at_s_mm"] == 40.0
    assert fa.SEAM_TIE_MM == 1e-9


def test_t5_the_least_value_does_not_move_with_the_rule():
    r = _seam_run(lambda d: 30.0 + (d - 60.0) ** 2 * 1e-3)
    assert r["path_min_mm"] == pytest.approx(30.0, abs=1e-6) and r["at_s_mm"] == pytest.approx(60.0, abs=0.2)


def test_the_member_path_ends_where_the_member_has_telescoped_to_nothing():
    P, sjc = np.array([89.0, -25.0, -37.0]), np.array([51.6, -192.3, -77.6])
    f = fa.unit(np.array([0.5, 0.0, 0.866]))                         # a backward arrest: g . f about 0.3, so the 10 kN s_res lies beyond the member
    rest = [fa.Part("ball", sjc, sjc, 29.33), fa.Part("capsule", P, sjc, 13.0)]
    path = fa.axial_member_path(P, sjc, f, rest, 89.58, 0.5, 13.0)
    assert path.p_end == pytest.approx(np.linalg.norm(sjc - P)) and "member" in path.reached_label
    ball, cap = path.parts(path.p_end)
    assert np.allclose(ball.a, P) and np.allclose(cap.b, P)


def test_a_path_that_reaches_its_run_limit_takes_the_10_kN_cap():
    P, sjc, f = np.array([89.0, -25.0, -37.0]), np.array([51.6, -192.3, -77.6]), np.array([0.0, 1.0, 0.0])
    s10 = fa.s_res_mm(430, 10, 0.6, 1.25)
    rest = [fa.Part("ball", sjc, sjc, 29.33)]
    caps = {10: s10, 20: s10 / 2, 40: s10 / 4}
    for f_, path in ((f, fa.axial_shared_path(P, sjc, f, rest, s10, 0.5)),
                     (np.array([-1.0, 0.0, 0.0]), fa.rotation_path(P, sjc, np.array([-1.0, 0.0, 0.0]), rest, s10, 0.25))):
        r = fa.run(path, [], BISECT)
        assert r["reached_run_limit"] and r["_s_raw"] == s10          # exactly the s_res, not the float s(theta*) a hair below it
        assert fa.lowest_cap(r["_s_raw"], caps) == 10


def test_the_seam_holds_points_as_the_thorax_body_does():
    if not CACHE.exists():
        pytest.skip("data/envelope/cache/thorax.npz is absent (gitignored)")
    import shoulder_room as sr
    from envelope import field, frames
    T = field.Segment.load(CACHE)
    body = sr.Body("thorax", T, frames.segment_offset_mm("thorax", T.meta))
    seam = fa.Seam(body, 5.0, -192.33)
    rng = np.random.default_rng(0)
    P = np.column_stack([rng.uniform(-60, 160, 20000), rng.uniform(-260, 60, 20000), rng.uniform(-200, 20, 20000)])
    assert np.array_equal(seam.held(P), body.held(P))


def test_the_left_set_is_the_right_rest_set_mirrored():
    P, sjc = np.array([89.0, -25.0, -37.0]), np.array([51.6, -192.3, -77.6])
    left = fa.left_items([fa.Part("ball", sjc, sjc, 29.33), fa.Part("capsule", P, sjc, 13.0)])
    assert np.allclose(left[0].a, [51.6, 192.3, -77.6]) and np.allclose(left[1].a, [89.0, 25.0, -37.0])
    assert all(it.clearance == 0.0 for it in left)


# ---- the committed output -------------------------------------------------------------------------------------------------------------------

@pytest.fixture(scope="module")
def committed():
    if not OUT.exists():
        pytest.skip(f"{fa.OUT} is not built yet")
    return json.loads(OUT.read_text(encoding="utf-8"))


def test_g1_frames_in_the_output(committed):
    g = committed["gates"]["G1"]
    assert g["sjc_difference_mm"] <= fa.SJC_TOL_MM
    for n in g["nodes"]:
        assert n["node_difference_mm"] <= fa.SJC_TOL_MM, n
        assert abs(n["length_mm"] - n["memo70_length_mm"]) <= fa.LENGTH_TOL_MM, n
    assert g["f_unit_residual_max"] <= fa.UNIT_TOL and g["pass"]


def test_g1_the_m4_lengths_are_room_jsons_and_not_a_typed_copy(committed):
    """Memo 135 (Heimdall audits 3 to 5): the lengths move with k, and each change of k had them typed again."""
    rows = {r["c_mm"]: r["length_mm"] for r in json.loads((ROOT / fa.ROOM).read_text(encoding="utf-8"))["m4"]["rows"]}
    assert not hasattr(fa, "MEMO70_LENGTHS_MM")
    assert all(n["memo70_length_mm"] == round(rows[n["c_mm"]], 1) for n in committed["gates"]["G1"]["nodes"])


def test_g2_in_the_output(committed):
    g = committed["gates"]["G2"]
    assert g["radius_dev_max_mm"] <= fa.KINEMATIC_TOL_MM and g["s_dev_max_mm"] <= fa.KINEMATIC_TOL_MM and g["pass"]


def test_g4_on_never_above_off_in_the_output(committed):
    g = committed["gates"]["G4"]
    assert g["pass"], g["violations"][:5]


def test_the_member_radius_is_the_on_state_radius_in_both_states(committed):
    """Joe's ruling on memo 71 Q1 (a), shoulder demand brief T0a: one moving set per (c, i), the member capsule at the on-state radius in both states."""
    on = {(r["c_mm"], r["i_mm"]): r["r_c_mm"] for r in committed["rows"] if r["state"] == "on"}
    pa = {(e["c_mm"], e["i_mm"]): e["on"]["capsule_radius_mm"] for e in committed["element"]["P-A"]}
    for r in committed["rows"]:
        assert r["r_c_mm"] == on[(r["c_mm"], r["i_mm"])], (r["family"], r["deg"], r["c_mm"], r["i_mm"], r["state"])
    for k, v in on.items():
        assert v == pytest.approx(pa[k], abs=1e-4), k


def test_every_row_is_present(committed):
    keys = {(r["family"], r["deg"], r["c_mm"], r["i_mm"], r["state"]) for r in committed["rows"]}
    assert len(keys) == len(committed["rows"]) == len(committed["directions"]) * 3 * 3 * 2


def test_the_output_records_no_path_of_this_machine(committed):
    text = OUT.read_text(encoding="utf-8")
    assert committed["arguments"] == {}
    assert str(ROOT).replace("\\", "/") not in text.replace("\\\\", "/")


def test_g6_the_committed_output_is_a_fresh_build():
    if not CACHE.exists():
        pytest.skip("data/envelope/cache/thorax.npz is absent (gitignored): build it with `fy envelope build` to run G6")
    testkit.rebuild_or_attest(OUT, lambda: fa.render(fa.build(ROOT)))  # test economy brief 1, T12: attested, or built and compared


def test_the_script_refuses_any_argument():
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "analysis" / "shoulder_fall_arc.py"), "--out", "x"], capture_output=True, cwd=ROOT)
    assert r.returncode == 2
