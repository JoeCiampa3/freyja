"""Spine-model brief 1, T4: the pose table (`data/skeleton/spine_diff.json`, `fy skeleton spine-diff`). G6 (the difference numbers, checked
on a hand-built two-level case with a closed-form answer), G7 and G7b (reported, not pass/fail: present and well formed), G8 (determinism
and staleness). Every machine number comes once per spring set (memo 130, Joe's decision 2): the pose's own keys are the 'off' set, the
brief's machine; `springs` holds round 3's other presets, each checked against its solver and against round 3's spring_set.json. The fitted
meshes are gitignored: the tests that rebuild from them skip where they are absent."""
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
    assert doc["schema"] == sd.SCHEMA == "spine-diff/2"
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


MACHINE_KEYS = {"machine", "round3_2d", "sharing_only", "difference", "back_over_display_mm", "overlap_mm3", "housing_to_skin_mm"}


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
    # round 3's own 6805 numbers reproduced (twist_choice.json recommended: skin 37.0099, L9 re-rooted on the housing by 1.2709 mm)
    assert o[sd.OPTION_6805]["skin_rest_mm"]["min_to_skin_mm"] == pytest.approx(37.0099, abs=1e-3)
    assert o[sd.OPTION_6805]["ribs_9_12_mm"]["L9"] == pytest.approx(-1.2709, abs=1e-3)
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


def test_fy_skeleton_spine_diff_check_is_wired():
    from skeleton import cli
    said = []
    code = cli.main(["spine-diff", "--check"], default_root=ROOT, out=said.append)
    assert "spine_diff.json" in said[0]
    assert code == (0 if MESHES else 1)
