"""Volume-extractor brief 8, Phase A: the committed result of `fy envelope gates` for the arms (`data/envelope/arm_bodies.json`, the gates in `leg_R_trial.json`, the closure and the share table in
`trunk_bodies.json`), the arm ledgers, and the worked examples through `fy envelope check`. The result is read, not rebuilt; the code that makes it is tested in test_envelope_arms.py."""
import csv
import json
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import arms, field  # noqa: E402

ENV = REPO / "data" / "envelope"
CACHE = ENV / "cache"
EX = ENV / "examples"
NAMES = ("upper_arm", "forearm", "hand")
built = pytest.mark.skipif(not (CACHE / "upper_arm_R.npz").exists(), reason="the built segments are a gitignored cache (fy envelope build)")


@pytest.fixture(scope="module")
def res():
    return json.loads((ENV / "arm_bodies.json").read_text())


@pytest.fixture(scope="module")
def snap():
    return {r["placeholder"]: float(r["value"]) for r in csv.DictReader(open(REPO / "params/snapshot.csv"))}


def cli(*args):
    return subprocess.run([sys.executable, str(REPO / "tools" / "fy"), "envelope", *args], capture_output=True, text=True, cwd=REPO)


def test_every_gate_passes_and_the_arm_gates_are_in_the_table():
    gates = json.loads((ENV / "leg_R_trial.json").read_text())["gates"]
    assert all(g["pass"] for g in gates)
    names = " | ".join(g["gate"] for g in gates)
    for body in ("upper_arm_R", "forearm_R", "hand_R"):
        assert f"1 {body}: topology matches base; surface watertight" in names
    for want in ("2 arms: |stretch-1| within 8%", "3b arms: field volume", "5 oracle example upper_arm_cylinder", "5 oracle example forearm_box", "5 oracle union query arm_union", "7 closure"):
        assert want in names


def test_the_stretches_are_against_the_8_percent_gate_on_the_d1_nodes(res, snap):
    r = res["registration"]
    assert "sigma_mm" not in r
    for n in ("upper_arm", "forearm"):
        L = snap[f"{n}_right_length"] * 1000.0
        assert r["lengths_sheet_mm"][n] == pytest.approx(L)
        assert r["gate"][n] == 0.08
        assert r["stretch"][n] == pytest.approx(L / r["lengths_mesh_mm"][n])
        assert abs(r["stretch"][n] - 1.0) < r["gate"][n]
    assert r["stretch"]["upper_arm"] == pytest.approx(1.0, abs=6e-3) and r["stretch"]["forearm"] == pytest.approx(1.0, abs=6e-3)        # v3's arms at the sheet's lengths (adr-0042 D3) to 1e-3 at the old k; on the re-closed k the stretch is 1.0055 / 1.0036, which Joe accepted 2026-12-08 over a re-sculpt (memo 96)
    assert r["hand"]["stretch"] == 1.0
    ang = r["angle_from_vertical_deg"]
    assert 35 < ang["upper_arm"] < 40 and 55 < ang["forearm"] < 61                                       # the A-pose on the D1 nodes: far from vertical, hence a rotation and not a shear
    assert r["mirror_gap_mm"] == pytest.approx(0.0, abs=1e-6)


def test_the_ansur_arm_lengths_are_context_and_the_forearm_is_about_three_percent_long(res):
    a = res["ansur_cross_check"]
    assert set(a) == {"shoulder_elbow", "radiale_stylion", "forearm_hand", "hand_length"}
    assert a["radiale_stylion"]["mesh_over_ansur"] == pytest.approx(1.03, abs=0.01)


def test_design_numbers_are_the_sheet_mass_over_the_volumes_and_the_conform_adds_volume(res, snap):
    for n in NAMES:
        d = res["design"][n]
        assert d["sheet_mass_kg"] == pytest.approx(snap[f"{n}_right_mass"])
        assert d["required_density_skin_kg_per_l"] == pytest.approx(d["sheet_mass_kg"] / d["skin_volume_l"], rel=1e-9)
        v = [d["skin_volume_l"]] + [d["inner_volume_l"][t] for t in ("t3", "t5", "t8", "t10")]
        assert v == sorted(v, reverse=True)
        assert d["conform_volume_change_l"] == pytest.approx(d["skin_volume_l"] - d["unconformed_skin_volume_l"], abs=1e-9)
        assert d["unconformed_skin_volume_l"] == pytest.approx(d["skin_volume_l"] / d["axial_stretch"], rel=1e-9)
    assert res["design"]["hand"]["conform_volume_change_l"] == 0.0
    assert sum(res["design"][n]["conform_volume_change_l"] for n in NAMES) * 2 == pytest.approx(res["closure"]["conform_effect_arms_l"], abs=1e-9)
    assert abs(res["closure"]["conform_effect_arms_l"]) < 0.02                                           # v3: 0.01 at the old k; the accepted 1.0055 / 1.0036 stretch adds 0.0167 l (Joe, 2026-12-08, memo 96)


def test_the_hand_is_the_whole_hand_with_its_wrist_interface_section(res):
    h = res["hand"]
    assert h["volume_l"] == pytest.approx(res["design"]["hand"]["skin_volume_l"])
    bb = h["bounding_box_mm"]
    assert 150 < bb["z_axial"] < 200 and 60 < bb["x_anterior"] < 130 and 60 < bb["y_lateral"] < 130
    w = h["wrist_section"]
    assert 800 < w["area_mm2"] < 2000 and w["width_x_mm"] > w["width_y_mm"] > 0
    assert abs(res["interface_sections"]["wrist"]["relative"]) < 0.03                                    # the hand starts where the forearm ends (same rotation)


def test_the_joint_zones_are_reported_with_and_without_and_the_upper_arm_without_the_girdle(res):
    z = res["joint_zone_volumes_l"]
    u = z["upper_arm"]
    assert u["without_all_l"] < u["with_zones_l"] and u["without_girdle_l"] == pytest.approx(u["with_zones_l"] - u["girdle_l"], abs=1e-9)
    assert 0.2 < u["girdle_l"] < 0.6 and set(u["slab_l"]) == {"elbow", "sjc_sphere"}
    # 0.267 l up to memo 172b; 0.507 there: the joint is 24 mm further into the torso, so the zone takes in more of it
    assert set(z["forearm"]["slab_l"]) == {"elbow", "wrist"} and set(z["hand"]["slab_l"]) == {"wrist"}


def test_nodes_sit_on_the_centre_lines_inside_the_skin(res):
    nd = res["registration"]["node_skin_distance"]
    assert nd["upper_arm"]["proximal_node_skin_distance_mm"] > 20                                          # the SJC is deep inside
    assert 20 < nd["upper_arm"]["distal_node_skin_distance_mm"] < 35                                       # adr-0042 D1: the elbow on the section centre line, not 4 mm under the lateral skin
    assert 10 < nd["forearm"]["distal_node_skin_distance_mm"] < 20                                         # the wrist, not on the skin


def test_the_closure_has_no_remainder_the_arms_included_and_the_shares_sum_to_one(res):
    c = res["closure"]
    assert c["remainder_l"] == {} and c["within_tolerance"] and abs(c["relative_difference"]) <= 0.005
    assert c["sum_l"] == pytest.approx(sum(c["built_l"].values()))
    assert sum(c["shares"].values()) == pytest.approx(1.0)
    for k in ("upper_arms", "forearms", "hands"):
        assert k in c["built_l"]
    assert abs(c["arms_built_minus_raster_l"]) / c["arms_and_girdles_raster_l"] < 0.01
    t = json.loads((ENV / "trunk_bodies.json").read_text())
    assert t["closure"]["sum_l"] == pytest.approx(c["sum_l"]) and t["share_table"] == res["share_table"]


def test_the_share_table_has_the_briefs_roles_and_the_sum_of_conformed_volumes_as_denominator(res):
    s = res["share_table"]
    rows = s["rows"]
    assert {k for k, v in rows.items() if v["role"] == "result"} == {"head_neck", "thorax", "forearms", "hands", "whole_arms", "lumped_abdomen_to_thigh", "shanks", "feet"}
    assert {k for k, v in rows.items() if v["role"] == "diagnostic"} == {"upper_arms", "abdomen", "pelvis", "thighs"}
    assert s["denominator_l"] == pytest.approx(res["closure"]["sum_l"])
    for k, v in rows.items():
        assert v["volume_share"] == pytest.approx(v["volume_l"] / s["denominator_l"]) and v["raw_ratio"] == pytest.approx(v["mass_share"] / v["volume_share"])
        assert v["required_density_kg_per_l"] == pytest.approx(v["sheet_mass_kg"] / v["volume_l"])
    assert rows["whole_arms"]["volume_l"] == pytest.approx(rows["upper_arms"]["volume_l"] + rows["forearms"]["volume_l"] + rows["hands"]["volume_l"])
    assert rows["lumped_abdomen_to_thigh"]["volume_l"] == pytest.approx(rows["abdomen"]["volume_l"] + rows["pelvis"]["volume_l"] + rows["thighs"]["volume_l"])


def test_the_left_arm_is_built_the_same_way_and_the_difference_is_reported(res):
    lr = res["left_right"]
    assert set(lr["bodies"]) == set(NAMES)
    assert all(abs(v["left_minus_right_percent"]) < 3 for v in lr["bodies"].values())
    assert set(lr["left_stretch"]) == {"upper_arm", "forearm"} and all(abs(v - 1.0) < 0.01 for v in lr["left_stretch"].values())         # the left's nodes come from the Ruler lists directly
    assert set(lr["raster_girdle_l"]) == {"right", "left", "left_minus_right_percent"}


@pytest.mark.parametrize("name", NAMES)
def test_the_ledger_matches_the_result_and_the_csv_has_a_row_every_10_mm(res, name):
    h = yaml.safe_load((ENV / f"{arms.SEG_KEY[name]}.yaml").read_text().split("\n", 1)[1])
    d = res["design"][name]
    assert h["skin_volume_l"] == pytest.approx(d["skin_volume_l"], abs=1e-4) and h["segment"] == arms.SEG_KEY[name]
    assert h["stretch"] == pytest.approx(d["axial_stretch"], abs=1e-4)
    rows = list(csv.DictReader(l for l in (ENV / f"{arms.SEG_KEY[name]}_sections.csv").read_text().splitlines() if not l.startswith("#")))
    s = [float(r["s_mm"]) for r in rows]
    assert s[0] == 0.0 and all(abs((b - a) - 10.0) < 1e-6 for a, b in zip(s[:-2], s[1:-1])) and s[-1] == pytest.approx(h["length_mm"], abs=0.05)         # the csv rounds stations to 0.1 mm
    for ext in ("sagittal", "coronal"):
        assert (ENV / f"{arms.SEG_KEY[name]}_{ext}.png").stat().st_size > 5000


@built
def test_the_upper_arm_top_is_authored_not_the_girdle_rounded_to_the_voxel():
    """Memo 104b finding 2: the top was the highest girdle vertex + 6 mm rounded up to the 2 mm voxel, so a 0.16% k change flipped it 38 -> 36 (memo 96c: 36 -> 38) and every
    station below it moved 2 mm. The top is now an authored constant; the girdle must still clear it by the 6 mm pad, or the build stops."""
    assert arms.UPPER_ARM_TOP_MM == 38.0
    assert arms.upper_arm_top(29.9) == arms.upper_arm_top(30.1) == 38.0          # the old rule gave 36 and 38
    assert arms.upper_arm_top(32.0) == 38.0
    with pytest.raises(arms.StopAndAsk):
        arms.upper_arm_top(32.01)


def test_the_upper_arm_reaches_above_the_sjc_by_the_girdle_and_the_arm_frames_need_no_offset():
    ua = field.Segment.load(CACHE / "upper_arm_R.npz")
    assert ua.z_top > 20.0 and ua.length == pytest.approx(ua.z_top + 270.0, abs=0.01)     # 270 mm since memo 172b (255.4221 at k 1.051120); the upper arm length, 255.2347 at k 1.0504, 256.2179 at k 1.054395 (adr-0040 D6; memo 104b), 255.8149 at k 1.052736 (memo 113b: x k_new / k_old)
    assert ua.meta["joint_station_mm"] == pytest.approx(ua.z_top)
    assert ua.meta["origin_xyz"] == [0.0, 0.0, 0.0]
    fa = field.Segment.load(CACHE / "forearm_R.npz")
    assert fa.meta["origin_xyz"][2] == pytest.approx(-270.0, abs=1e-3)                  # memo 172b (-255.4221 at k 1.051120); -256.2179 at k 1.054395 (memo 104b); -255.8149 at k 1.052736 (memo 113b)
    from envelope import frames
    assert frames.segment_offset_mm("upper_arm_R", ua.meta) == (0.0, 0.0, 0.0)


@built
def test_the_cylinder_and_the_box_examples_through_the_cli():
    # skin only (--no-occupied): since Stage 3b the upper arm has a component registry, the bridge's placeholder tube, which the cylinder example collides with
    for ex, seg in (("upper_arm_cylinder", "upper_arm_R"), ("forearm_box", "forearm_R")):
        ok = cli("check", "--segment", seg, "--shapes", str(EX / f"{ex}_shapes.yaml"), "--poses", str(EX / f"{ex}_feasible_poses.csv"), "--no-occupied")
        no = cli("check", "--segment", seg, "--shapes", str(EX / f"{ex}_shapes.yaml"), "--poses", str(EX / f"{ex}_infeasible_poses.csv"), "--no-occupied")
        assert ok.returncode == 0 and "FEASIBLE" in ok.stdout and "INFEASIBLE" not in ok.stdout, ok.stdout + ok.stderr
        assert no.returncode == 1 and "INFEASIBLE" in no.stdout


@built
def test_the_union_across_the_elbow_holds_a_rod_neither_body_holds_alone():
    args = ("--shapes", str(EX / "arm_union_shapes.yaml"), "--no-occupied")      # skin only: since Stage 3b the upper arm has a registry (the bridge's placeholder tube)
    alone = cli("check", "--segment", "upper_arm_R", *args, "--poses", str(EX / "arm_union_feasible_poses.csv"))
    both = cli("check", "--segment", "upper_arm_R,forearm_R", *args, "--poses", str(EX / "arm_union_feasible_poses.csv"))
    bad = cli("check", "--segment", "upper_arm_R,forearm_R", *args, "--poses", str(EX / "arm_union_infeasible_poses.csv"))
    assert alone.returncode == 1 and "slab overrun 65.23" in alone.stdout          # memo 172b: the upper arm is 14.58 mm longer (79.81 before); 80.00 at k 1.0504: the upper arm is 0.98 mm longer; 79.02 at k 1.054395, the arm 0.40 mm shorter at 1.052736 (memo 104b); 79.42 there, the arm 0.39 mm shorter at 1.051120 (memo 113b)
    assert both.returncode == 0 and "FEASIBLE" in both.stdout and "slab overrun 0.00" in both.stdout, both.stdout
    assert bad.returncode == 1
