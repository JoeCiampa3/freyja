"""tools/skeleton/column.py (memo 115): the spine as placeholder volumes per zone, from the fitted vertebrae. Synthetic geometry for the helpers;
the committed result (data/skeleton/spine_column.json) is checked at the end. The BodyParts3D files stay outside the repo."""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import column  # noqa: E402


def test_the_enclosing_circle_of_a_square_is_its_circumcircle():
    P = np.array([[0.0, 0.0], [2.0, 0.0], [2.0, 2.0], [0.0, 2.0], [1.0, 1.0], [0.5, 1.5]])
    c, r = column.enclosing_circle(P)
    assert c.tolist() == pytest.approx([1.0, 1.0]) and r == pytest.approx(2 ** 0.5)


def test_the_enclosing_circle_is_set_by_two_points_when_they_are_a_diameter():
    P = np.array([[-5.0, 0.0], [5.0, 0.0], [0.0, 1.0], [1.0, -2.0]])
    c, r = column.enclosing_circle(P)
    assert c.tolist() == pytest.approx([0.0, 0.0], abs=1e-12) and r == pytest.approx(5.0)


def test_the_enclosing_circle_holds_every_point_of_a_random_cloud():
    rng = np.random.default_rng(115)
    P = rng.normal(size=(400, 2)) * [30.0, 12.0] + [4.0, -7.0]
    c, r = column.enclosing_circle(P)
    d = np.linalg.norm(P - c, axis=1)
    assert d.max() <= r + 1e-9
    assert (np.abs(d - r) < 1e-6).sum() >= 2          # at least two points on the circle: it cannot shrink


def test_the_slabs_meet_halfway_between_body_centres_and_the_ends_take_half_a_spacing():
    y = [500.0, 470.0, 430.0]                         # top level first, as the column is listed
    s = column.slabs(y)
    assert s == [pytest.approx((515.0, 485.0)), pytest.approx((485.0, 450.0)), pytest.approx((450.0, 410.0))]


def test_every_level_from_t1_to_l5_has_exactly_one_zone_and_the_zones_are_joes_four():
    assert column.LEVELS == [f"T{i}" for i in range(1, 13)] + [f"L{i}" for i in range(1, 6)]
    zs = [column.zone_of(lv) for lv in column.LEVELS]
    assert zs[:9] == ["cage_block"] * 9 and zs[9:13] == ["junction"] * 4 and zs[13:] == ["lumbar"] * 4
    assert set(column.ZONES) == {"cage_block", "junction", "lumbar"} and "neck" in column.ZONES_NOT_PLACED
    with pytest.raises(KeyError):
        column.zone_of("C7")


def test_a_level_cylinder_grows_the_bone_footprint_by_the_allowance():
    v = np.array([[10.0, 100.0, -20.0], [-30.0, 110.0, 20.0], [-30.0, 95.0, -20.0], [10.0, 105.0, 20.0]])    # x ant, y up, z right
    cyl = column.level_cylinder(v, (112.0, 90.0), allowance_mm=10.0)
    assert cyl["centre_xz_mm"] == pytest.approx([-10.0, 0.0])
    assert cyl["bone_radius_mm"] == pytest.approx(800 ** 0.5)
    assert cyl["diameter_mm"] == pytest.approx(2 * (800 ** 0.5 + 10.0))
    assert cyl["y_mm"] == pytest.approx([90.0, 112.0])


# ---------------------------------------------------------------- the committed result

RESULT = ROOT / "data/skeleton/spine_column.json"


@pytest.fixture(scope="module")
def res():
    return json.loads(RESULT.read_text(encoding="utf-8"))


def test_the_result_lists_t1_to_l5_top_down_contiguous_and_in_their_zones(res):
    lv = res["levels"]
    assert [x["level"] for x in lv] == column.LEVELS
    for a, b in zip(lv, lv[1:]):
        assert a["y_mm"][0] == pytest.approx(b["y_mm"][1], abs=1e-6)       # each slab's bottom is the next one's top: no gap, no overlap
    assert all(x["zone"] == column.zone_of(x["level"]) for x in lv)


def test_the_result_grows_every_level_by_the_recorded_allowance(res):
    a = res["allowance_mm"]
    assert a == column.ALLOWANCE_MM == 10.0
    for x in res["levels"]:
        assert x["diameter_mm"] == pytest.approx(2 * (x["bone_radius_mm"] + a), abs=0.002)


def test_the_result_reports_each_spinous_tip_under_the_skin_and_the_zone_sums(res):
    for x in res["levels"]:
        assert set(x["spinous_tip"]) == {"mm", "skin_depth_mm"}
    for z, s in res["zones"].items():
        mine = [x for x in res["levels"] if x["zone"] == z]
        assert s["levels"] == [x["level"] for x in mine]
        vol = sum(np.pi * (x["diameter_mm"] / 2) ** 2 * (x["y_mm"][1] - x["y_mm"][0]) for x in mine) / 1e6
        assert s["keep_out_l"] == pytest.approx(vol, abs=1e-3)


def test_harmonia_takes_the_bone_grown_by_the_allowance_and_the_cylinders_hold_more(res):
    for z, s in res["zones"].items():
        assert s["harmonia_l"] == s["grown_bone_less_frame_bone_l_by_allowance_mm"]["10"]
        assert all(s["cylinders_less_frame_bone_l_by_allowance_mm"]["10"][seg] >= s["harmonia_l"][seg] for seg in ("thorax", "abdomen"))
        assert s["bone_in_thorax_frame_allowance"] == (z != "lumbar")          # T1 to L1 are memo 108's spine group, in the thorax frame


def test_every_spine_split_carries_the_column_volumes_of_the_result(res):
    import yaml
    doc = yaml.safe_load((ROOT / "bodyplan/splits/sys.spine.yaml").read_text(encoding="utf-8"))
    # the subject is the spine, no longer its pinned modules (memo 115 decision 2, renamed in memo 116)
    assert doc["subject"] == "sys.spine" and all(sp["id"].startswith("sp.spine.") for sp in doc["splits"])
    want = {("seg.thorax", "spine-column-block"): res["zones"]["cage_block"]["harmonia_l"]["thorax"],
            ("seg.thorax", "spine-column-junction"): res["zones"]["junction"]["harmonia_l"]["thorax"],
            ("seg.thorax", "spine-column-lumbar"): res["zones"]["lumbar"]["harmonia_l"]["thorax"],
            ("seg.abdomen", "spine-column-lumbar"): res["zones"]["lumbar"]["harmonia_l"]["abdomen"]}
    slim = {**want, ("seg.thorax", "spine-column-block"): SLIM_BLOCK_L}      # memo 148: the rigid upper spine, in the mounted splits only
    as_fitted = {"sp.spine.all-thorax", "sp.spine.thorax-pair-pelvis-one", "sp.spine.all-pelvis"}
    assert as_fitted < {sp["id"] for sp in doc["splits"]}
    for sp in doc["splits"]:
        got = {(seg, t["id"]): t["volume_l"] for seg, ts in sp["hosts"].items() for t in ts if t["id"].startswith("spine-column")}
        assert got == (want if sp["id"] in as_fitted else slim), sp["id"]


# memo 148: T1 to T8 as a tube and fins, T9 as memo 115 fitted it (grown bone), less the bone the thorax frame allowance already counts
SLIM_UPPER_L, T9_L, SLIM_BLOCK_L = 0.298, 0.071, 0.239          # memo 172b, her bones; T9 is a ninth of the block with its bone, as before (was 0.307, 0.078, 0.229)


def test_the_slim_upper_spines_volume_is_that_of_the_tube_and_fins_the_placement_keeps_clear(res):
    from envelope import occupancy, registry
    from placement import rules as rl
    from placement import runs
    reg, rules = registry.load(ROOT / "data/envelope/reserved/thorax.yaml"), rl.load(ROOT)
    runs.slim_column(ROOT, reg, rules["column"])
    upper = [c for c in reg.components if c.name.split("_")[1].upper() in rules["column"]["levels"]]
    assert len(upper) == 16                                                 # a tube and a fin a level
    P, h = np.array([c.pose[:3] for c in upper]), 2.0
    axes = [np.arange(lo + h / 2, hi, h) for lo, hi in zip(P.min(0) - 70, P.max(0) + 70)]
    Q = np.stack(np.meshgrid(*axes, indexing="ij"), axis=-1).reshape(-1, 3)
    inside = np.min([occupancy.shape_sdf(c.primitive, c.pose)(Q) for c in upper], axis=0) < 0
    assert inside.sum() * h ** 3 / 1e6 == pytest.approx(SLIM_UPPER_L, abs=0.005)      # the 2 mm grid's own error is about 0.002 l
    bone = res["zones"]["cage_block"]["bone_in_inner_skin_l"]["thorax"]
    assert SLIM_UPPER_L + T9_L - bone == pytest.approx(SLIM_BLOCK_L, abs=0.001)
