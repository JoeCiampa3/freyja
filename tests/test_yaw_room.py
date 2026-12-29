"""analysis/yaw_room.py (yaw concept brief, Group A): the humerus's coaxial room for the yaw actuator.

G-A1 the free-centre radius under the ledger's own region rule equals the ledger's cheb_r_t5_mm at every station (committed file, by address);
G-A2 the pinhole rule's disc against the ledger's inscribed radius at stations 100 to 140 (memo 81 finding 1's xfail at 120 and 130 removed at memo 96c);
G-A3 a synthetic tube with the column wall, a box keep-out and the pinhole rule reproduces its analytic budget and free lengths within a voxel;
G-A4 is tests/test_analysis_inputs_hash.py's G-H1 run on this script (it is in that file's SCRIPTS);
G-A5 two builds are byte-identical and the committed file equals a fresh build (needs data/envelope/cache/, gitignored).
Also: the recomputed M3 keep-out equals the clearance file's summary by address (Joe, 2026-12-02), and every addressed value in the output
equals its address."""
import importlib.util
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))
SPEC = importlib.util.spec_from_file_location("yaw_room", ROOT / "analysis" / "yaw_room.py")
yr = importlib.util.module_from_spec(SPEC)
sys.modules["yaw_room"] = yr
SPEC.loader.exec_module(yr)

from envelope import field, registry  # noqa: E402
from thread import inputs as ti  # noqa: E402

OUT = ROOT / yr.OUT
CACHE = ROOT / "data" / "envelope" / "cache"
HAS_CACHE = (CACHE / "upper_arm_R.npz").exists() and (CACHE / "forearm_R.npz").exists()
VOXEL = 2.0                     # the cache's voxel and the synthetic field's: the brief's "one voxel"


def committed() -> dict:
    return json.loads(OUT.read_text(encoding="utf-8"))


# ---- the synthetic tube (G-A3) ------------------------------------------------------------------------------------------------------------

R0, T, Z_TOP, LENGTH, R_B, STAGE, ZONE, HARNESS_D = 40.0, 5.0, 30.0, 250.0, 20.0, 15.0, 25.0, 6.0
AREA, W_MIN = 125.0, 1.5
M3_X0, M3_S = 12.0, (140.0, 180.0)          # the box keep-out: x >= 12 mm, |y| <= 10 mm, stations 140 to 180
PINHOLE_S = 131.0                            # a voxel-centre layer (z = -101): a one-voxel hole interpolates to 0.5 midway between layers, which 0.49 holds


def tube(pinhole=True):
    """A cylinder of radius R0 about the z axis, the slab from Z_TOP down LENGTH, 2 mm voxels; one unlabelled voxel near the axis at PINHOLE_S."""
    h = VOXEL
    o = np.array([-50.0, -50.0, Z_TOP - LENGTH - 20.0])
    n = (50, 50, int(round((LENGTH + 40.0) / h)))
    c = [o[i] + h * (np.arange(n[i]) + 0.5) for i in range(3)]
    X, Y, Z = np.meshgrid(*c, indexing="ij")
    sd = R0 - np.hypot(X, Y)
    region = (Z <= Z_TOP) & (Z >= Z_TOP - LENGTH)
    if pinhole:
        i, j, k = 25, 25, int(np.argmin(np.abs(c[2] - (Z_TOP - PINHOLE_S))))
        region[i, j, k] = False
    zweight = np.ones(n[2])
    seg = field.Segment(o=o, h=h, sd=sd, region=region, length=LENGTH, z_top=Z_TOP, zweight=zweight)
    m3 = (X >= M3_X0) & (np.abs(Y) <= 10.0) & (Z <= Z_TOP - M3_S[0]) & (Z >= Z_TOP - M3_S[1]) & (sd >= T)
    return seg, m3


def room(seg, m3):
    return yr.Room(seg, t=T, R_B=R_B, zone_h=ZONE, m3=m3, harness_d=HARNESS_D, area_min=AREA, w_min=W_MIN)


def analytic_box(R_tube_skin, R_m3):
    """The budget by hand: the tube's outer radius is the least of the skin's (R0 - t) and the keep-out's distance; the harness lies outside the
    tube where the section leaves room, else inside the bore; the wall is the larger of the area's and the floor."""
    def w(R):
        return max(R - math.sqrt(R * R - AREA / math.pi), W_MIN)
    R = min(R_tube_skin, R_m3)
    R_h = R_tube_skin - HARNESS_D          # the harness's far edge at the skin limit on the open side
    Rp = min(R, R_h)
    return max(Rp - w(Rp), R - w(R) - HARNESS_D)


def test_ga3_the_wall_is_the_larger_of_the_areas_and_the_floor():
    for R in (7.0, 10.0, 12.0, 20.0, 35.0):
        w, governs = yr.wall(R, AREA, W_MIN)
        wa = R - math.sqrt(R * R - AREA / math.pi)
        assert w == pytest.approx(max(wa, W_MIN), abs=1e-12)
        assert governs == ("area" if wa > W_MIN else "floor")
        if governs == "area":
            assert math.pi * (R * R - (R - w) ** 2) == pytest.approx(AREA, rel=1e-12)
    assert yr.wall(math.sqrt(AREA / math.pi) - 1e-6, AREA, W_MIN) == (None, "area"), "a tube that cannot carry the area at any wall is flagged"


def test_ga3_the_synthetic_budget_equals_the_analytic_one_within_a_voxel():
    seg, m3 = tube()
    r = room(seg, m3)
    for s in (70.0, 100.0, 125.0, 130.0, 150.0, 170.0, 200.0, 220.0):
        st = r.station(s)
        in_m3 = M3_S[0] <= s <= M3_S[1]
        R_m3 = M3_X0 if in_m3 else math.inf
        assert st["r_skin_mm"] == pytest.approx(R0 - T, abs=VOXEL), s
        assert st["r_box_mm"] == pytest.approx(analytic_box(R0 - T, R_m3), abs=VOXEL), s
        assert st["binds"] == ("m3" if in_m3 else "harness"), (s, st["binds"])
        if in_m3:
            assert st["r_m3_mm"] == pytest.approx(M3_X0, abs=VOXEL)
            assert st["skin_side"] in ("ant", "med", "post", "lat")


def test_ga3_the_pinhole_rule_ignores_a_region_hole_outside_the_joint_zones_and_the_ledger_rule_does_not():
    seg, m3 = tube()
    r = room(seg, m3)
    pin = r.station(PINHOLE_S)
    led = r.station(PINHOLE_S, rule="ledger")
    assert pin["r_skin_mm"] == pytest.approx(R0 - T, abs=VOXEL)
    assert led["r_skin_mm"] < 5.0, "the ledger's rule must see the unlabelled voxel on the axis"
    # inside the joint zones the label is used: the ball at the SJC and the elbow zone
    P = np.array([[0.0, 0.0, -5.0], [0.0, 0.0, Z_TOP - LENGTH + 5.0], [0.0, 0.0, -100.0]])
    seg2, _ = tube(pinhole=False)
    seg2.region[:] = False
    held = room(seg2, m3).held(P)
    assert held.tolist() == [False, False, True]


def test_ga3_the_free_lengths_with_and_without_the_proxy_equal_the_tubes_within_a_voxel():
    seg, m3 = tube()
    r = room(seg, m3)
    ends = r.ends(stage_h=STAGE)
    assert ends["ball_lower_face_s_mm"] == pytest.approx(Z_TOP + R_B, abs=1e-9)
    assert ends["stage_lower_face_s_mm"] == pytest.approx(Z_TOP + R_B + STAGE, abs=1e-9)
    assert ends["elbow_zone_upper_face_s_mm"] == pytest.approx(LENGTH - ZONE, abs=1e-9)
    for proxy, start in ((True, Z_TOP + R_B + STAGE), (False, Z_TOP + R_B)):
        s = yr.samples(ends["stage_lower_face_s_mm"] if proxy else ends["ball_lower_face_s_mm"], ends["elbow_zone_upper_face_s_mm"], 1.0)
        prof = [r.station(x)["r_box_mm"] for x in s]
        # a small box fits everywhere: the free length is the whole range
        b = yr.boxes(s, prof, [20.0], pinch=(100.0, 10.0))[0]
        assert b["overall"]["length_mm"] == pytest.approx(LENGTH - ZONE - start, abs=VOXEL), proxy
        # a 30 mm box stops at the keep-out: above it from the start, below it to the elbow zone
        b30 = yr.boxes(s, prof, [30.0], pinch=(100.0, 10.0))[0]
        assert b30["overall"]["length_mm"] == pytest.approx(max(M3_S[0] - start, LENGTH - ZONE - M3_S[1]), abs=VOXEL)
        assert b30["above"]["length_mm"] == pytest.approx(90.0 - start, abs=VOXEL)
        assert b30["through"]["length_mm"] == pytest.approx(M3_S[0] - start, abs=VOXEL)
        assert b30["below"]["length_mm"] == pytest.approx(LENGTH - ZONE - M3_S[1], abs=VOXEL)


def test_the_longest_run_and_the_zones():
    s = [float(x) for x in range(0, 11)]
    ok = [True, True, False, True, True, True, True, False, True, True, True]
    assert yr.longest_run(s, ok) == (3.0, 6.0)
    assert yr.longest_run(s, ok, within=(7.0, 10.0)) == (8.0, 10.0)
    assert yr.longest_run(s, ok, containing=(4.0, 5.0)) == (3.0, 6.0)
    assert yr.longest_run(s, ok, containing=(1.0, 4.0)) is None
    assert yr.longest_run(s, [False] * 11) is None
    assert yr.samples(80.33, 83.0, 1.0) == [80.33, 81.0, 82.0, 83.0]


def test_stations_convert_to_the_cad_frame_through_the_ledgers_joint_station_and_isb_to_segment():
    assert yr.cad_y(120.0, 36.0) == pytest.approx(-84.0)
    P = np.array([[1.0, 2.0, 3.0], [-4.0, 5.0, -6.0]])          # segment frame: x anterior, y left, z up
    Q = yr.to_cad(P)                                              # CAD: x anterior, y proximal, z lateral
    assert np.allclose(registry.isb_to_segment(Q), P)
    assert np.allclose(Q[0], [1.0, 3.0, -2.0])


def test_the_hw_side_of_a_direction():
    assert [yr.side(a) for a in (0.0, 44.0, 46.0, 90.0, 180.0, 225.1, 270.0, 359.0)] == ["ant", "ant", "med", "med", "post", "lat", "lat", "ant"]


# ---- the committed file -------------------------------------------------------------------------------------------------------------------

def test_every_addressed_value_in_the_output_equals_its_address():
    c = committed()
    get = lambda a: ti.resolve(ROOT, a)  # noqa: E731
    v = c["values"]
    assert v["R_B_mm"] == get(f"{yr.ROOM}#/ball/R_B_mm")
    assert v["shell_t_mm"] == get(f"{yr.ARM_INPUTS}#/shell/value")
    assert v["harness_d_mm"] == get(f"{yr.PACKAGING_INPUTS}#/harness/value")
    assert v["column_force_kN"] == get(f"{yr.ARM_INPUTS}#/fall_contact_points/lc.fall-hand-arm/rating/value")
    assert v["stage_height_mm"] == get(f"{yr.INPUTS}#/stage_height/value")
    assert v["yield_strength_MPa"] == get(f"{yr.INPUTS}#/column/yield_strength/value")
    assert v["area_min_mm2"] == pytest.approx(1000.0 * v["column_force_kN"] / v["yield_strength_MPa"], abs=1e-9)
    assert v["moment_at_stop_Nm"] == pytest.approx(abs(get(f"{yr.CHAR}#/load_cases/fall/0/wrenches/elbow/moment_nm/2")))
    assert v["moment_band_Nm"] == [get(f"{yr.CHAR}#/load_cases/fall/0/wrenches/elbow/moment_band_nm/low"),
                                   get(f"{yr.CHAR}#/load_cases/fall/0/wrenches/elbow/moment_band_nm/high")]
    assert v["joint_station_mm"] == get(f"{yr.ARM_LEDGER}#/stations/joint_station_mm")
    assert v["zone_h_mm"] == get(f"{yr.ARM_LEDGER}#/joint_zone_volumes_l/zone_h_mm")
    assert v["axilla_mesh_mm"] == get(f"{yr.THORAX_LEDGER}#/axilla_mesh_mm")
    e = c["ends"]
    assert e["stage_lower_face_s_mm"] == pytest.approx(v["joint_station_mm"] + v["R_B_mm"] + v["stage_height_mm"], abs=1e-9)
    assert e["ball_lower_face_s_mm"] == pytest.approx(v["joint_station_mm"] + v["R_B_mm"], abs=1e-9)
    assert e["elbow_zone_upper_face_s_mm"] == pytest.approx(get(f"{yr.ARM_LEDGER}#/length_mm") - v["zone_h_mm"], abs=yr.LEDGER_PRECISION_MM)   # the ledger prints 0.01 mm


def test_ga1_the_free_centre_radius_under_the_ledgers_rule_equals_cheb_r_cover_at_every_station():
    g = committed()["gates"]["G-A1"]
    assert len(g["rows"]) == len(yr.SECTION_STATIONS)
    for row in g["rows"]:
        assert row["ledger_mm"] == float(ti.resolve(ROOT, f"{yr.ARM_SECTIONS}#/{row['key']}/cheb_r_cover_mm"))
        assert abs(row["measured_mm"] - row["ledger_mm"]) <= yr.LEDGER_PRECISION_MM, row
    assert g["pass"] is True


def test_the_recomputed_m3_keep_out_equals_the_clearance_files_summary():
    g = committed()["gates"]["M3"]
    ref = ti.resolve(ROOT, f"{yr.CLEARANCE}#/keep_out/upper_arm_R")
    assert g["address"] == ref
    assert g["recomputed"] == ref
    assert g["pass"] is True


def test_the_section_stations_are_the_ledgers_rows_and_follow_its_length(tmp_path):
    """Memo 135 (Heimdall audits 3 to 5): the distal station moves with k, and was a typed copy of the ledger's length."""
    rows = [line.split(",")[0] for line in (ROOT / yr.ARM_SECTIONS).read_text(encoding="utf-8").splitlines() if line[:1].isdigit()]
    assert yr.SECTION_STATIONS == yr.section_stations(ROOT) == rows
    led = tmp_path / yr.ARM_LEDGER
    led.parent.mkdir(parents=True)
    for length, last in ((293.81, ["290.0", "293.8"]), (301.24, ["300.0", "301.2"]), (289.5, ["280.0", "289.5"])):
        led.write_text(f"length_mm: {length}\n", encoding="utf-8")
        assert yr.section_stations(tmp_path)[-2:] == last
    assert '"293.4"' not in (ROOT / "analysis" / "yaw_room.py").read_text(encoding="utf-8")


def test_ga2_the_region_held_disc_reproduces_memo_75s_oracle():
    rows = {r["station_mm"]: r for r in committed()["gates"]["G-A2"]["rows"]}
    # re-recorded for memo 96c on the arm cache rebuilt at k 1.054395 (memo 96): the region field moved, so the held disc did (memo 75's values were 3.23 and 14.14)
    # memo 106 (top authored at 38, k 1.052736): 0.89 at 100 (9.46 at k 1.054395), 0.0 at 110
    # memo 113b (k 1.051120): 1.28 at 100 and 14.14 at 110; the ledger's pinhole moved from 130 to 110 (cheb_r_t5 32.28 -> 17.81 at 110, 24.49 -> 31.50 at 130)
    # memo 172b (the arm 5 mm thicker, the joint 24 mm further in): 38.69 and 29.72; the region gives out at 130 and 140 instead
    assert rows[100.0]["region_held_disc_mm"] == pytest.approx(38.69, abs=0.1)
    assert rows[110.0]["region_held_disc_mm"] == pytest.approx(29.72, abs=0.1)
    for s, r in rows.items():
        assert r["pass"] == (abs(r["pinhole_disc_mm"] - r["ledger_mm"]) <= VOXEL), s


# memo 81 finding 1's strict xfail removed (memo 96c): the ledger rebuilt at k 1.054395 has no pinhole at 120 or 130 (31.85 and 31.37 mm, were 19.21 and 21.11)
@pytest.mark.xfail(strict=True, reason="memo 106 finding 5 (memo 81 finding 1 again): at 110 mm the pinhole rule's disc is 15.31 mm against the ledger's 17.81 (memo 113b; it was at 130 mm, 22.32 against 24.49); remove when a rebuild has no pinhole at 100 to 140 or the pinhole rule changes; owner Joe; review by 2027-01-11 (memo 111)")
def test_ga2_the_pinhole_rules_disc_is_within_a_voxel_of_the_ledger_at_100_to_140():
    g = committed()["gates"]["G-A2"]
    assert [r["station_mm"] for r in g["rows"]] == [100.0, 110.0, 120.0, 130.0, 140.0]
    assert g["pass"] is True


def test_the_committed_file_carries_no_timestamp_or_absolute_path():
    text = OUT.read_text(encoding="utf-8")
    assert not re.search(r"\b20\d\d-\d\d-\d\dT\d\d:", text)
    assert not re.search(r"[A-Za-z]:[\\/]|/Users/|/home/", text)
    c = json.loads(text)
    assert c["generated_by"] == "analysis/yaw_room.py" and c["inputs"] == f"sha256:{yr.inputs_hash(ROOT)}"


# ---- G-A5 ------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.slow
@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): G-A5 rebuilds data/shoulder/yaw_room.json from the upper-arm and forearm caches")
def test_ga5_the_committed_file_is_attested_or_a_fresh_build():
    testkit.rebuild_or_attest(OUT, lambda: yr.render(yr.build(ROOT)))  # test economy brief 1, T12


@testkit.all_only()
@pytest.mark.slow
@pytest.mark.skipif(not HAS_CACHE, reason="data/envelope/cache/ is absent (gitignored): G-A5 rebuilds data/shoulder/yaw_room.json from the upper-arm and forearm caches")
def test_ga5_two_builds_are_byte_identical_and_match_the_committed_file_within_float_noise():
    a = yr.render(yr.build(ROOT))
    b = yr.render(yr.build(ROOT))
    assert a == b
    diffs = testkit.differences_from_committed(OUT, a)  # the committed file may come from the other OS: float noise (memo 116)
    assert not diffs, diffs[:5]


def test_the_pinch_station_is_an_authored_input_not_the_ledgers_list():
    """memo 96c (Joe, 2026-12-08): the zones are cut at memo 81's station 120 mm, typed in the inputs. The ledger's pinch list held one pinhole (memo 81 A3)
    that the envelope rebuilt on the re-closed k no longer has, so the list is empty and no longer read."""
    import yaml
    doc = yaml.safe_load((ROOT / yr.INPUTS).read_text(encoding="utf-8"))
    assert doc["zones"]["pinch_station"]["value"] == 120 and doc["zones"]["pinch_station"]["unit"] == "mm"
    assert "zones/pinch_station" in yr.INPUT_KEYS
    assert not any(a.endswith("#/pinch_stations") for a in yr.INPUTS_DECL.addresses)
    out = json.loads((ROOT / yr.OUT).read_text(encoding="utf-8").split("\n", 1)[1] if (ROOT / yr.OUT).read_text(encoding="utf-8").startswith("#") else (ROOT / yr.OUT).read_text(encoding="utf-8"))
    assert out["values"]["pinch_station_mm"] == 120.0
