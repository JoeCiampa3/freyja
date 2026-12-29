"""Spine-model brief 1, T4: the pose table (`data/skeleton/spine_diff.json`, `fy skeleton spine-diff`). G6 (the difference numbers, checked
on a hand-built two-level case with a closed-form answer), G7 and G7b (reported, not pass/fail: present and well formed), G8 (determinism
and staleness). Every machine number comes once per spring set (memo 130, Joe's decision 2): the pose's own keys are the 'off' set, the
brief's machine; `springs` holds round 3's other presets, each checked against its solver and against round 3's spring_set.json. spine-diff/3
(memo 130c): the shape measures (surface, matched chest, silhouette) in every set and for the ideal-sharing machine, with memo 130's and
130b's numbers pinned unchanged; the measures themselves are checked on closed forms in test_spine_shape.py. The fitted meshes are
gitignored: the tests that rebuild from them skip where they are absent."""
from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import skin as sk  # noqa: E402
from skeleton import spine_diff as sd  # noqa: E402
from skeleton import spine_machine as smc  # noqa: E402
from skeleton import spine_model as sm  # noqa: E402

MESHES = (ROOT / sm.DISCS).exists()
needs_meshes = pytest.mark.skipif(not MESHES, reason="the fitted skeleton meshes (gitignored) are absent")
G6_MM = 1e-3

POSES = ["upright", "forward 20", "forward 40", "forward 60", "extension 15", "side 15 right", "side 15 left", "side 30 right",
         "side 30 left", "twist 10 left", "twist 10 right", "twist 20 left", "twist 20 right", "twist 30.9 left", "twist 30.9 right",
         "hang lean 30", "hang lean 60", "side lean 45", "reach lean 30", "walking peak"]


@pytest.fixture(scope="module")
def doc():
    return json.loads((ROOT / sd.OUT).read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def model():
    return sm.load(ROOT)


# -- G6 on a hand-built case

def _toy():
    """Seventeen levels with the workbench axes (ap x, n y, ml z); only L4/5 (centre y 100) and L5/S1 (centre at the origin) take flexion,
    half each in the human; the machine puts the whole 20 deg at L5/S1. The twist joint is T8/9 about the vertical through x 0, z 0."""
    frame = {"ap": [1.0, 0.0, 0.0], "n": [0.0, 1.0, 0.0], "ml": [0.0, 0.0, 1.0]}
    y = {L: (0.0 if L == "L5/S1" else 100.0 + 30.0 * (15 - i)) for i, L in enumerate(sm.LEVELS)}
    levels = []
    for i, L in enumerate(sm.LEVELS):
        share = 0.5 if L in ("L4/5", "L5/S1") else 0.0
        kind = "rigid" if i < 7 else ("twist" if L == "T8/9" else "pivot")
        levels.append({"name": L, "centre_mm": [0.0, y[L], 0.0], "frame": frame,
                       "human": {"shares": {"flex": share, "ext": share, "lb": share, "ar": share}},
                       "machine": {"kind": kind, "pivot_mm": [0.0, y[L], 0.0]}})
    vert = [{"name": v, "body_centre_mm": [10.0, 900.0 - 40.0 * i, 0.0], "spinous_tip_mm": [-60.0, 900.0 - 40.0 * i, 0.0]}
            for i, v in enumerate(sm.VERTEBRAE)]
    big = {"sum_of_ranges": 1e3, "largest_total": 1e3, "limiting_level": "-"}
    return {"base": sm.BASE, "levels": levels, "vertebrae": vert, "human": {"limits_deg": {k: big for k in ("flex", "ext", "lb", "ar")}},
            "machine": {"twist": {"axis_point_mm": [0.0, y["T8/9"], 0.0], "axis_dir": [0.0, 1.0, 0.0]}}}


def _turn_z(p, c, deg):
    """Flexion by `deg` about -z through c, by hand: (x, y) -> (x cos + y sin, -x sin + y cos) about c."""
    t = math.radians(deg)
    x, yy = p[0] - c[0], p[1] - c[1]
    return np.array([c[0] + x * math.cos(t) + yy * math.sin(t), c[1] - x * math.sin(t) + yy * math.cos(t), p[2]])


def test_g6_a_hand_built_two_level_case_gives_the_closed_form_to_0_001_mm():
    m = _toy()
    bones = sm.VERTEBRAE + [sm.BASE]
    k = {b: i for i, b in enumerate(bones)}
    # vertices: on T1 behind, on L4 in front, on L5 behind, on the pelvis, and one half L4 half L5 at the waist side
    rest = np.array([[-50.0, 800.0, 0.0], [60.0, 150.0, 0.0], [-40.0, 60.0, 0.0], [-30.0, -20.0, 0.0], [0.0, 80.0, 120.0]])
    index = np.array([[k["T1"], 0], [k["L4"], 0], [k["L5"], 0], [k["pelvis"], 0], [k["L4"], k["L5"]]])
    weight = np.array([[1.0, 0.0], [1.0, 0.0], [1.0, 0.0], [1.0, 0.0], [0.5, 0.5]])
    _, Xh = sm.pose_human(m, {"fe": 20.0})
    Xm = sm.pose_machine(m, {"L5/S1": {"fe": 20.0, "lb": 0.0, "ar": 0.0}})
    Vh = sk.spine_lbs(rest, index, weight, sd.transforms(bones, Xh))
    Vm = sk.spine_lbs(rest, index, weight, sd.transforms(bones, Xm))
    masks = sd.regions(m, rest, np.ones(len(rest), bool))
    assert [int(i) for i in np.flatnonzero(masks["back"])] == [0, 2, 3]
    assert [int(i) for i in np.flatnonzero(masks["front"])] == [1]
    assert [int(i) for i in np.flatnonzero(masks["waist"])] == [4]
    g = sd.g6(m, Xm, Xh, Vm, Vh, masks)
    c1, c2 = np.zeros(3), np.array([0.0, 100.0, 0.0])
    rigid = 2 * 100.0 * math.sin(math.radians(5.0))                     # |(I - R(10)) (c2 - c1)|: every point on L4 and above
    l5 = 2 * np.linalg.norm(rest[2] - c1) * math.sin(math.radians(5.0))  # L5 turns 10 against 20 about c1
    hum = 0.5 * (_turn_z(_turn_z(rest[4], c2, 10), c1, 10) + _turn_z(rest[4], c1, 10))
    mac = _turn_z(rest[4], c1, 20)
    assert rigid == pytest.approx(17.4311, abs=1e-4)
    assert g["skin"]["back"]["max_mm"] == pytest.approx(rigid, abs=G6_MM)
    assert g["skin"]["front"]["max_mm"] == pytest.approx(rigid, abs=G6_MM)
    assert g["skin"]["waist"]["max_mm"] == pytest.approx(np.linalg.norm(hum - mac), abs=G6_MM)
    assert g["skin"]["back"]["vertices"] == 3
    d_back = sorted([rigid, l5, 0.0])
    assert g["skin"]["back"]["p95_mm"] == pytest.approx(float(np.percentile(d_back, 95)), abs=G6_MM)
    assert g["chest_top_mm"] == pytest.approx(rigid, abs=G6_MM)
    assert g["spinous_step_t8_t9_mm"] == pytest.approx(0.0, abs=G6_MM)


def test_g6_the_spinous_step_at_t8_9_is_the_tip_swing_across_t9s_side_axis():
    m = _toy()
    tw = 25.0
    Xm = sm.pose_machine(m, {"T8/9": {"fe": 0.0, "lb": 0.0, "ar": tw}})
    # T8's tip, 60 mm behind the twist axis, swings sideways by 60 sin(tw) along T9's ml (z); left twist (front to the left) takes the
    # back to the right: + z
    assert sd.spinous_step(m, Xm) == pytest.approx(60.0 * math.sin(math.radians(tw)), abs=G6_MM)
    assert sd.spinous_step(m, sm.chain(m, {})) == pytest.approx(0.0, abs=1e-12)


# -- the table

def test_the_file_has_its_banner_and_the_briefs_pose_table(doc):
    assert doc["schema"] == sd.SCHEMA == "spine-diff/4"
    assert doc["generated_by"].startswith("tools/skeleton/spine_diff.py")
    assert doc["inputs"].startswith("sha256:")
    assert [p["name"] for p in doc["poses"]] == POSES
    assert doc["display_threshold_back_mm"] == 3.0


def test_the_file_is_under_5_mb():
    assert (ROOT / sd.OUT).stat().st_size < 5 * 2 ** 20


def test_each_pose_has_both_variants_angles_and_the_g6_numbers(doc):
    for p in doc["poses"]:
        assert set(p["machine"]["angles_deg"]) == set(sm.LEVELS), p["name"]
        assert (p["human"]["angles_deg"] is None) == (p["human"]["refused"] is not None), p["name"]
        for r in ("back", "waist", "front"):
            s = p["difference"]["skin"][r]
            assert 0.0 <= s["p95_mm"] <= s["max_mm"], (p["name"], r)
        for k in ("chest_top_mm", "chest_top_vector_mm", "spinous_step_t8_t9_mm"):
            assert k in p["difference"], (p["name"], k)
        assert p["back_over_display_mm"] == (p["difference"]["skin"]["back"]["max_mm"] > 3.0)


def test_the_machine_angles_in_the_file_are_the_round_3_solvers(doc, model):
    for p in doc["poses"]:
        if p["name"] not in ("upright", "forward 40", "side 15 right", "twist 20 left", "hang lean 60", "walking peak"):
            continue
        ang, _ = smc.machine_angles(model, p["total_deg"], p["loads"], ROOT)
        for L in sm.LEVELS:
            for a in sm.AXES:
                assert p["machine"]["angles_deg"][L][a] == pytest.approx(ang[L][a], abs=1e-3), (p["name"], L, a)


MACHINE_KEYS = {"machine", "round3_2d", "sharing_only", "difference", "back_over_display_mm", "overlap_mm3", "housing_to_skin_mm",
                "surface", "matched_chest", "silhouette"}
SHAPE_KEYS = {"surface", "matched_chest", "silhouette"}
REGIONS = ("back", "waist", "front")


def test_every_pose_carries_each_spring_set_with_the_same_numbers(doc):
    ss = doc["spring_sets"]
    assert ss["order"] == list(smc.SETS) and ss["default"] == "off" == smc.DEFAULT_SET
    assert set(ss["labels"]) == set(smc.SETS)
    for p in doc["poses"]:
        assert MACHINE_KEYS <= set(p), p["name"]
        assert set(p["springs"]) == set(smc.SETS) - {"off"}, p["name"]
        for k, b in p["springs"].items():
            assert set(b) == MACHINE_KEYS, (p["name"], k)
            assert set(b["machine"]["angles_deg"]) == set(sm.LEVELS)
            assert b["difference"]["against"] == p["difference"]["against"]
            for r in ("back", "waist", "front"):
                s = b["difference"]["skin"][r]
                assert 0.0 <= s["p95_mm"] <= s["max_mm"], (p["name"], k, r)
            assert b["back_over_display_mm"] == (b["difference"]["skin"]["back"]["max_mm"] > 3.0)
            assert set(b["overlap_mm3"]) == {"machine", "housing_marker_machine"}


# memo 130b's table: back max, machine against human, and in brackets the sharing-only part, per set (off, stock, couple, ring); memo 130's
# last column: the ideal-sharing machine against the human. Printed to 0.1 mm, so held to half of that.
# Remeasured on the v4 body and its CT bones (memo 172c); the memo's own number stands beside each.
BACK_MAX = {
    "upright": [(23.9, 23.9), (5.9, 5.9), (0.0, 0.0), (0.0, 0.0)],   # memo 130b: [(25.5, 25.5), (5.9, 5.9), (0.0, 0.0), (0.0, 0.0)]
    "forward 20": [(47.3, 27.7), (51.2, 31.2), (29.0, 8.6), (29.0, 8.6)],   # memo 130b: [(49.8, 29.7), (51.9, 31.6), (29.5, 8.8), (29.4, 8.8)]
    "forward 40": [(94.1, 54.9), (83.7, 43.3), (58.0, 17.1), (58.0, 17.1)],   # memo 130b: [(98.4, 58.1), (85.1, 44.3), (58.8, 17.7), (58.8, 17.7)]
    "forward 60": [(68.8, 24.4), (69.1, 23.9), (69.1, 23.9), (69.1, 23.9)],   # memo 130b: [(71.4, 25.4), (71.2, 24.9), (71.2, 25.0), (71.2, 24.9)]
    "extension 15": [(22.7, 8.8), (33.8, 15.4), (26.7, 8.2), (26.7, 8.1)],   # memo 130b: [(22.2, 9.4), (34.3, 15.5), (27.2, 8.3), (27.1, 8.3)]
    "side 15 right": [(41.1, 36.1), (22.1, 9.6), (19.7, 5.4), (18.4, 2.6)],   # memo 130b: [(42.0, 36.8), (22.5, 9.3), (20.3, 5.4), (18.9, 2.5)]
    "side 15 left": [(31.6, 32.1), (22.4, 9.3), (19.7, 5.4), (18.4, 2.6)],   # memo 130b: [(29.8, 30.3), (22.8, 9.0), (20.3, 5.4), (18.9, 2.5)]
    "side 30 right": [(44.4, 31.9), (38.3, 8.9), (35.9, 4.7), (36.8, 5.7)],   # memo 130b: [(45.0, 32.0), (39.2, 8.6), (36.9, 4.6), (37.8, 5.5)]
    "side 30 left": [(44.2, 31.1), (38.7, 8.5), (36.0, 4.7), (36.9, 5.7)],   # memo 130b: [(44.9, 31.0), (39.6, 8.2), (36.9, 4.6), (37.9, 5.5)]
    "twist 10 left": [(32.3, 23.8), (13.5, 5.9), (10.3, 0.0), (10.3, 0.0)],   # memo 130b: [(33.8, 25.4), (13.6, 5.9), (10.4, 0.0), (10.4, 0.0)]
    "twist 10 right": [(33.2, 23.9), (13.2, 5.9), (10.3, 0.0), (10.3, 0.0)],   # memo 130b: [(34.3, 25.6), (13.2, 5.9), (10.4, 0.0), (10.4, 0.0)]
    "twist 20 left": [(41.7, 23.8), (23.6, 5.9), (20.8, 0.0), (20.8, 0.0)],   # memo 130b: [(43.6, 25.1), (23.8, 5.9), (20.9, 0.0), (20.9, 0.0)]
    "twist 20 right": [(43.5, 23.9), (23.0, 5.9), (20.8, 0.0), (20.8, 0.0)],   # memo 130b: [(44.5, 25.6), (23.4, 5.9), (21.0, 0.0), (21.0, 0.0)]
    "twist 30.9 left": [(55.4, 23.7), (37.2, 5.9), (36.8, 0.0), (36.8, 0.0)],   # memo 130b: [(54.1, 24.9), (36.3, 5.9), (36.9, 0.0), (36.9, 0.0)]
    "twist 30.9 right": [(59.0, 23.9), (37.4, 5.9), (36.7, 0.0), (36.7, 0.0)],   # memo 130b: [(59.9, 25.6), (36.9, 5.9), (36.6, 0.0), (36.6, 0.0)]
    "hang lean 30": [(74.9, 56.3), (54.9, 36.0), (38.4, 19.1), (38.2, 18.8)],   # memo 130b: [(77.2, 58.3), (55.6, 36.3), (39.0, 19.5), (38.7, 19.2)]
    "hang lean 60": [(93.6, 56.3), (82.5, 44.0), (70.9, 32.2), (70.9, 32.1)],   # memo 130b: [(97.7, 59.4), (83.9, 45.1), (72.1, 33.1), (72.0, 33.0)]
    "side lean 45": [(87.6, 59.7), (69.7, 41.0), (56.1, 27.1), (55.8, 26.7)],   # memo 130b: [(90.7, 62.2), (70.7, 41.6), (57.0, 27.7), (56.6, 27.4)]
    "reach lean 30": [(74.9, 56.3), (53.3, 34.3), (35.4, 16.0), (34.8, 15.5)],   # memo 130b: [(77.2, 58.3), (53.9, 34.6), (35.9, 16.3), (35.3, 15.8)]
    "walking peak": [(40.8, 37.1), (14.1, 7.2), (13.0, 5.8), (10.5, 2.3)],   # memo 130b: [(41.5, 38.2), (13.5, 6.9), (12.3, 5.8), (10.5, 2.3)]
}
BACK_MAX_IDEAL = {
    "upright": 0.0,   # memo 130: 0.0
    "forward 20": 20.5,   # memo 130: 20.7
    "forward 40": 41.1,   # memo 130: 41.3
    "forward 60": 45.5,   # memo 130: 46.3
    "extension 15": 18.7,   # memo 130: 19.0
    "side 15 right": 16.8,   # memo 130: 17.3
    "side 15 left": 16.8,   # memo 130: 17.3
    "side 30 right": 33.6,   # memo 130: 34.6
    "side 30 left": 33.7,   # memo 130: 34.6
    "twist 10 left": 10.3,   # memo 130: 10.4
    "twist 10 right": 10.3,   # memo 130: 10.4
    "twist 20 left": 20.8,   # memo 130: 20.9
    "twist 20 right": 20.8,   # memo 130: 21.0
    "twist 30.9 left": 36.8,   # memo 130: 36.9
    "twist 30.9 right": 36.7,   # memo 130: 36.6
    "hang lean 30": 19.5,   # memo 130: 19.7
    "hang lean 60": 39.1,   # memo 130: 39.3
    "side lean 45": 29.3,   # memo 130: 29.6
    "reach lean 30": 19.5,   # memo 130: 19.7
    "walking peak": 9.4,   # memo 130: 9.5
}


def _blocks(p):
    """(set, block) for every spring set of a pose, the default first."""
    return [("off", p)] + [(k, p["springs"][k]) for k in smc.SETS[1:]]


def test_the_back_skin_table_of_memos_130_and_130b_is_the_recorded_one(doc):
    assert set(BACK_MAX) == set(POSES) == set(BACK_MAX_IDEAL)
    for p in doc["poses"]:
        for (k, b), (tot, share) in zip(_blocks(p), BACK_MAX[p["name"]]):
            assert b["difference"]["skin"]["back"]["max_mm"] == pytest.approx(tot, abs=0.05), (p["name"], k)
            assert b["sharing_only"]["skin"]["back"]["max_mm"] == pytest.approx(share, abs=0.05), (p["name"], k)
        assert p["ideal"]["difference"]["skin"]["back"]["max_mm"] == pytest.approx(BACK_MAX_IDEAL[p["name"]], abs=0.05), p["name"]


def test_every_set_reaches_the_same_totals_so_one_ideal_machine_serves_them_all(doc, model):
    lv = {L["name"]: L for L in model["levels"]}
    for p in doc["poses"]:
        tot = p["machine"]["reached_total_deg"]
        for k, b in _blocks(p):
            assert b["machine"]["reached_total_deg"] == tot, (p["name"], k)
        idl = p["ideal"]["angles_deg"]
        for a in ("fe", "lb"):
            assert sum(idl[L][a] for L in sm.PIVOTS) == pytest.approx(tot[a], abs=1e-3), (p["name"], a)
            assert all(idl[L][a] == 0.0 for L in sm.LEVELS if L not in sm.PIVOTS)
        assert idl["T8/9"]["ar"] == p["machine"]["angles_deg"]["T8/9"]["ar"]
        sh = lv["T9/10"]["machine"]["moving_column_shares"]
        if tot["lb"]:
            assert idl["T9/10"]["lb"] == pytest.approx(tot["lb"] * sh["lb"], abs=1e-3)


def _shape_blocks(p):
    return _blocks(p) + [("ideal", p["ideal"])]


def test_every_set_and_the_ideal_machine_carry_the_three_shape_measures(doc):
    assert doc["measures"]["silhouette"]["pixel_mm"] == 0.25 and doc["measures"]["silhouette"]["curve_step_mm"] == 1.0
    assert doc["trunk"]["thorax_vertices"] > 1000 and doc["trunk"]["cut_vertices"] > 0
    for p in doc["poses"]:
        assert set(p["ideal"]) >= SHAPE_KEYS | {"angles_deg", "difference", "back_over_display_mm"}, p["name"]
        for k, b in _shape_blocks(p):
            assert SHAPE_KEYS <= set(b), (p["name"], k)
            for way in ("machine_to_human", "human_to_machine"):
                for r in REGIONS:
                    s = b["surface"][way][r]
                    assert 0.0 <= s["p95_mm"] <= s["max_mm"], (p["name"], k, way, r)
                    assert s["vertices"] == doc["regions"][r]
            mc = b["matched_chest"]
            assert set(mc["transform"]) == {"shift_mm", "shift_norm_mm", "rotation_deg", "rotation_vector_deg"}
            assert set(mc["skin"]) == set(REGIONS) and set(mc["surface"]) == {"machine_to_human", "human_to_machine"}
            for v in ("side", "behind"):
                s = b["silhouette"][v]
                assert s["gap_mm"] == max(s["machine_to_human_mm"], s["human_to_machine_mm"]) >= 0.0, (p["name"], k, v)
                assert min(s["points"]) > 100, (p["name"], k, v)


def test_surface_distance_never_exceeds_the_vertex_metric(doc):
    """The human vertex a machine vertex is compared with lies on the human's surface, so the nearest point is at most as far (file
    rounding, 1e-4 mm, allowed)."""
    for p in doc["poses"]:
        for k, b in _shape_blocks(p):
            for r in REGIONS:
                assert b["surface"]["machine_to_human"][r]["max_mm"] <= b["difference"]["skin"][r]["max_mm"] + 2e-4, (p["name"], k, r)
                assert b["matched_chest"]["surface"]["machine_to_human"][r]["max_mm"] <= b["matched_chest"]["skin"][r]["max_mm"] + 2e-4


def test_the_matched_chest_fit_lowers_the_thorax_rms_and_upright_with_balanced_springs_needs_none(doc):
    for p in doc["poses"]:
        for k, b in _shape_blocks(p):
            rms = b["matched_chest"]["thorax_rms_mm"]
            assert rms["after"] <= rms["before"] + 1e-4, (p["name"], k)
    up = next(p for p in doc["poses"] if p["name"] == "upright")
    for b in (up["springs"]["couple"], up["ideal"]):
        assert b["matched_chest"]["transform"]["shift_norm_mm"] <= 1e-3 and b["matched_chest"]["transform"]["rotation_deg"] <= 1e-3


def test_each_spring_sets_angles_in_the_file_are_the_round_3_solvers(doc, model):
    for p in doc["poses"]:
        if p["name"] not in ("upright", "forward 40", "side 15 right", "hang lean 60", "walking peak"):
            continue
        for k in smc.SETS[1:]:
            ang, _ = smc.machine_angles(model, p["total_deg"], p["loads"], ROOT, k)
            for L in sm.LEVELS:
                for a in sm.AXES:
                    assert p["springs"][k]["machine"]["angles_deg"][L][a] == pytest.approx(ang[L][a], abs=1e-3), (p["name"], k, L, a)


def test_hang_lean_60_gives_round_3s_spring_set_numbers_for_every_set(doc):
    """Round 3's spring_set.json, hang lean 60 on the round 2 basis (the V1 ranges' own shares, memo 124's headline), as the 2D page's
    expected_presets reads it. Tolerances: round 3's own bar for its page's presets against this file, 0.05 deg (claims.md C4, [design]
    there; it measured up to 0.004633 deg), and half a unit of the printed last digit for the shift (0.005 mm). Measured here (memo 130b):
    off 0.0046 deg / 0.0048 mm, stock 0.0032 / 0.0017, couple 0.0007 / 0.0035, ring 0.0002 / 0.0044."""
    ss = json.loads((ROOT / sm.R3 / "data/spring_set.json").read_text(encoding="utf-8"))
    want = {"off": ss["buildable_today"]["springs_off"]["round2_basis"], "stock": ss["fallback"]["best_buildable"],
            "couple": ss["hypothetical"]["couple_required_rates_1200"]["round2_basis"], "ring": ss["results"]["reference_ring"]["round2_basis"]}
    p = next(x for x in doc["poses"] if x["name"] == "hang lean 60")
    for k in smc.SETS:
        got = (p if k == "off" else p["springs"][k])["round3_2d"]["fe"]["v1"]
        w = want[k]["hang_lean_60"]
        assert abs(got["redistribution_deg"] - w["redistribution_deg"]) <= 0.05, (k, got, w)
        assert abs(got["column_top_shift_mm"] - w["chest_shift_mm"]) <= 0.005, (k, got, w)


def test_the_human_angles_in_the_file_are_total_times_share_and_twist_30_9_is_refused(doc, model):
    lv = {L["name"]: L for L in model["levels"]}
    for p in doc["poses"]:
        if p["human"]["refused"]:
            continue
        for L in sm.LEVELS:
            for a in sm.AXES:
                t = p["total_deg"][a]
                key = ("flex" if t > 0 else "ext") if a == "fe" else a
                want = t * lv[L]["human"]["shares"][key] if t else 0.0
                assert p["human"]["angles_deg"][L][a] == pytest.approx(want, abs=1e-4), (p["name"], L, a)
    refused = [p["name"] for p in doc["poses"] if p["human"]["refused"]]
    assert refused == ["twist 30.9 left", "twist 30.9 right"]
    for name in refused:
        p = next(x for x in doc["poses"] if x["name"] == name)
        assert "refused, not clipped" in p["human"]["refused"]
        assert p["difference"]["against"] == "human at its largest total"


def test_forward_60_is_past_the_machines_reach_and_the_file_says_so(doc, model):
    p = next(x for x in doc["poses"] if x["name"] == "forward 60")
    assert p["machine"]["reachable"]["fe"] is False
    assert p["machine"]["reach_limit_deg"]["fe"] == pytest.approx(model["machine"]["stop_sums_deg"]["flex"], abs=1e-3)


def test_the_regions_are_the_ruled_vertex_sets(doc):
    n = {k: len(v) for k, v in doc["regions_vertices"].items()}
    assert n == doc["regions"]
    sets = [set(v) for v in doc["regions_vertices"].values()]
    assert not (sets[0] & sets[1] or sets[0] & sets[2] or sets[1] & sets[2])
    assert all(n.values())


# -- G7, G7b (reported)

def test_g7_overlaps_are_reported_per_pose_for_both_variants_and_the_marker(doc):
    pairs = {f"{sm.upper_lower(L)[0]}-{sm.upper_lower(L)[1]}" for L in sm.LEVELS}
    assert set(doc["rest"]["overlap_mm3"]) == pairs
    for p in doc["poses"]:
        for v in ("machine", "human"):
            assert set(p["overlap_mm3"][v]) == pairs, p["name"]
            assert all(x >= 0 for x in p["overlap_mm3"][v].values())
        assert all(x > 0 for x in p["overlap_mm3"]["housing_marker_machine"].values())


def test_g7b_the_6905_housing_is_the_6805_pair_with_bigger_bearings_and_both_are_reported(doc):
    o = doc["housing"]["fit"]["options"]
    assert set(o) == {sd.OPTION_6805, sd.OPTION_6905}
    a = {p["name"].replace(" (6805)", ""): p for p in o[sd.OPTION_6805]["parts"]}
    b = {p["name"].replace(" (6905)", ""): p for p in o[sd.OPTION_6905]["parts"]}
    assert set(a) == set(b) == {"shaft", "bearing 1", "bearing 2", "sleeve"}
    assert b["shaft"] == a["shaft"]
    for k in ("bearing 1", "bearing 2"):   # the 6905 is 5 mm larger in OD (2.5 mm in radius) and 2 mm wider, about the same centre
        assert b[k]["r_out"] - a[k]["r_out"] == pytest.approx(2.5)
        assert (b[k]["s1"] - b[k]["s0"]) - (a[k]["s1"] - a[k]["s0"]) == pytest.approx(2.0)
        assert b[k]["s0"] + b[k]["s1"] == pytest.approx(a[k]["s0"] + a[k]["s1"])
    # round 3's own 6805 numbers reproduced (twist_choice.json recommended: skin 37.0099, L9 re-rooted on the housing by 1.2709 mm;
    # on the v4 body's bones by 2.4856 mm, memo 172c, the housing itself not moved)
    assert o[sd.OPTION_6805]["skin_rest_mm"]["min_to_skin_mm"] == pytest.approx(37.0099, abs=1e-3)
    assert o[sd.OPTION_6805]["ribs_9_12_mm"]["L9"] == pytest.approx(-2.4856, abs=1e-3)
    for row in o.values():
        assert set(row["ribs_9_12_mm"]) == set(sd.G7B_RIBS)
        assert set(row["spinous_mm"]) == {"T8", "T9"}
        assert set(row["skin_rest_mm"]) == {"min_to_skin_mm", "min_to_back_skin_mm"}
    assert doc["housing"]["marker"]["option"] == sd.OPTION_6905
    for name in ("twist 30.9 left", "twist 30.9 right", "upright"):
        p = next(x for x in doc["poses"] if x["name"] == name)
        assert isinstance(p["housing_to_skin_mm"], float)


def test_g7b_option_6905_adds_5_mm_to_the_sleeve_and_keeps_the_centres():
    o5 = {"id": sd.OPTION_6805, "sleeve_od_mm": 43.0, "bearings": [{"designation": "6805", "od_mm": 37, "width_mm": 7, "s_mm": 6.5},
                                                                  {"designation": "6805", "od_mm": 37, "width_mm": 7, "s_mm": 51.5}]}
    o9 = sd.option_6905(o5)
    assert o9["id"] == sd.OPTION_6905 and o9["sleeve_od_mm"] == 48.0
    assert [(b["designation"], b["od_mm"], b["width_mm"], b["s_mm"]) for b in o9["bearings"]] == [("6905", 42, 9, 6.5), ("6905", 42, 9, 51.5)]
    assert o5["sleeve_od_mm"] == 43.0 and o5["bearings"][0]["od_mm"] == 37


# -- G8

@needs_meshes
def test_g8_a_fresh_build_is_the_committed_bytes():
    text = sd.dumps(sd.build(ROOT))
    assert text == (ROOT / sd.OUT).read_text(encoding="utf-8"), "data/skeleton/spine_diff.json is stale: run `fy skeleton spine-diff`"


def test_g8_a_changed_input_marks_the_file_stale_by_its_inputs_hash(doc, tmp_path):
    for k in doc["input_files"]:
        if (ROOT / k).exists():
            (tmp_path / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / k, tmp_path / k)
    (tmp_path / sd.OUT).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / sd.OUT).write_text((ROOT / sd.OUT).read_text(encoding="utf-8"), encoding="utf-8")
    if MESHES:
        assert sd.run(tmp_path, check=True, out=lambda s: None) == 0
    p = tmp_path / sd.SKIN
    p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    said = []
    assert sd.run(tmp_path, check=True, out=said.append) == 1
    assert sd.SKIN in said[0] and "stale" in said[0]


TRACE = r"""
import builtins, io, json, sys, pathlib
root = pathlib.Path(sys.argv[1]).resolve()
seen = set()
_open = builtins.open
def traced(f, *a, **k):
    seen.add(str(f))
    return _open(f, *a, **k)
builtins.open = io.open = traced
sys.path.insert(0, str(root / "tools"))
from skeleton import spine_model as sm, spine_machine as smc, spine_diff as sd
model = sm.load(root)
smc.hold_cases(root)
for k in smc.SETS:
    smc.machine_angles(model, {"fe": 20.0, "lb": 10.0, "ar": 5.0}, None, root, k)
sd.poses(model, root)
if (root / sm.DISCS).exists():
    sm.build(root)
    sd.housing_fit(root)
files = {pathlib.Path(p).resolve() for p in seen} | {pathlib.Path(m.__file__).resolve() for m in list(sys.modules.values()) if getattr(m, "__file__", None)}
print(json.dumps(sorted(p.relative_to(root).as_posix() for p in files if p.is_relative_to(root / "experiments"))))
"""


def test_g8_every_round_2_and_3_file_the_builds_read_or_import_is_hashed(doc, tmp_path):
    """A fresh process runs the builds' round 3 calls with open() traced and lists every file under experiments/ it read or imported: each
    must be in spine_model.json's or spine_diff.json's input_files, or a change to it would not mark the files stale."""
    import subprocess
    (tmp_path / "trace.py").write_text(TRACE, encoding="utf-8")
    p = subprocess.run([sys.executable, str(tmp_path / "trace.py"), str(ROOT)], capture_output=True, text=True, timeout=600)
    assert p.returncode == 0, p.stderr[-2000:]
    read = json.loads(p.stdout.strip().splitlines()[-1])
    assert len(read) >= 15, read
    hashed = set(sm.load(ROOT)["input_files"]) | set(doc["input_files"])
    assert [f for f in read if f not in hashed] == []


def test_fy_skeleton_spine_outlines_draws_the_side_and_behind_overlays(tmp_path):
    from skeleton import cli
    from skeleton import spine_shape as ss
    said = []
    assert cli.main(["spine-outlines", "--out", str(tmp_path)], default_root=ROOT, out=said.append) == 0
    assert ss.FIGURE_POSES == ["forward 20", "forward 40", "side 30 right", "twist 20 left", "hang lean 60", "walking peak"]
    assert ss.FIGURE_SETS == ["off", "stock", "couple", "ideal"]
    for v in ("side", "behind"):
        p = tmp_path / f"outline-{v}.png"
        assert p.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n" and p.stat().st_size > 20_000
    assert "outline-side.png" in said[-1]


def test_fy_skeleton_spine_diff_check_is_wired():
    from skeleton import cli
    said = []
    code = cli.main(["spine-diff", "--check"], default_root=ROOT, out=said.append)
    assert "spine_diff.json" in said[0]
    assert code == (0 if MESHES else 1)
