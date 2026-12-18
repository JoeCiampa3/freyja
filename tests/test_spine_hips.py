"""Memo 130d (Joe's ask of 2026-12-18): the hips in the spine model. The pelvis turns about the line through both hip joint centres, the
thighs and everything below stay fixed; three settings: off (memo 130 to 130c, unchanged), the human rhythm (a total trunk flexion split
into hip and spine by a sourced lumbopelvic rhythm, the same hip for both bodies) and the machine matching the chest (the machine's pelvis
takes an extra hip flexion so its thorax turns as the human's). `tools/skeleton/spine_hips.py`; the table is `spine_diff.json`'s `hips`
section (`spine-diff/4`). The rhythm's numbers are `data/skeleton/inputs/lumbopelvic_rhythm.yaml`'s, quoted from
`data/literature-extracts/spine-hips/`."""
from __future__ import annotations

import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from skeleton import spine_diff as sd  # noqa: E402
from skeleton import spine_hips as hp  # noqa: E402
from skeleton import spine_machine as smc  # noqa: E402
from skeleton import spine_model as sm  # noqa: E402

EXACT = 1e-9
FILE = 1.1e-4               # the file writes 4 places


@pytest.fixture(scope="module")
def rh():
    return hp.Rhythm(hp.load_inputs(ROOT))


@pytest.fixture(scope="module")
def doc():
    return json.loads((ROOT / sd.OUT).read_text(encoding="utf-8"))


# -- the rhythm

def test_the_inputs_quote_the_extracts():
    inp = hp.load_inputs(ROOT)
    assert inp["schema"] == "lumbopelvic-rhythm-inputs/1"
    es = (ROOT / "data/literature-extracts/spine-hips/esola-1996.md").read_text(encoding="utf-8")
    assert inp["forward"]["lumbar_to_hip_ratios"]["value"] == [1.9, 0.9, 0.4]
    assert "early, middle, and late forward bending were 1.9, 0.9, and 0.4" in es
    tj = (ROOT / "data/literature-extracts/spine-hips/tojima-2016.md").read_text(encoding="utf-8")
    assert inp["backward"]["quadratic_lumbar_on_hip"]["value"] == [0.058, 0.746, 0.724]
    assert "y = 0.058x^2 + 0.746x + 0.724" in tj and "17.1" in tj
    for blk in ("forward", "backward"):
        for k, e in inp[blk].items():
            assert e["source"], (blk, k)


def test_forward_the_hip_takes_each_interval_over_one_plus_its_ratio(rh):
    h30, h60, h90 = 30 / 2.9, 30 / 2.9 + 30 / 1.9, 30 / 2.9 + 30 / 1.9 + 30 / 1.4
    assert rh.hip(0.0) == 0.0
    assert rh.hip(30.0) == pytest.approx(h30, abs=EXACT)
    assert rh.hip(60.0) == pytest.approx(h60, abs=EXACT)
    assert rh.hip(90.0) == pytest.approx(h90, abs=EXACT)
    assert rh.hip(15.0) == pytest.approx(h30 / 2, abs=EXACT)
    assert rh.hip(40.0) == pytest.approx(h30 + 10 / 1.9, abs=EXACT)
    assert rh.hip(100.0) == pytest.approx(h90 + 10 / 1.4, abs=EXACT), "past 90 the late ratio is held"
    assert not rh.extrapolated(90.0) and rh.extrapolated(90.5)


def test_backward_the_hip_solves_tojimas_quadratic(rh):
    a, b, c = 0.058, 0.746, 0.724
    for x in (1.0, 5.0, 10.0, 17.1):
        e = x + a * x * x + b * x + c
        assert rh.hip(-e) == pytest.approx(-x, abs=EXACT), x
    e1 = 1.0 + a + b + c
    assert rh.hip(-e1 / 2) == pytest.approx(-0.5, abs=EXACT), "below 1 deg of hip, linear from zero"
    assert not rh.extrapolated(-(17.1 + a * 17.1 ** 2 + b * 17.1 + c) + 1e-6)
    assert rh.extrapolated(-50.0)


def test_the_rhythm_is_continuous_and_monotone(rh):
    T = np.linspace(-60, 110, 3401)
    H = np.array([rh.hip(t) for t in T])
    assert np.all(np.diff(H) > 0)
    assert np.all(np.diff(T - H) > 0), "the spine's share grows too: neither takes the whole bend back"
    assert np.max(np.abs(np.diff(H))) < 0.05 * 1.0 + 1e-9


def test_the_rhythm_as_the_file_and_the_page_carry_it_gives_the_same_hips(rh):
    blk = rh.doc()
    for t in (-45.0, -15.0, -1.0, 0.0, 7.0, 40.0, 95.0):
        assert hp.hip_from_doc(blk, t) == pytest.approx(rh.hip(t), abs=EXACT)


def test_a_holds_lean_is_round_2s_pose_fraction_inverted():
    assert hp.lean_of_hold(1 / 3, ROOT) == pytest.approx(30.0, abs=EXACT)
    assert hp.lean_of_hold(2 / 3, ROOT) == pytest.approx(60.0, abs=EXACT)


# -- the hip axis and the turn

def test_t0_the_hip_axis_is_the_models_hip_joint_in_the_sculpt_posture():
    ax = hp.hip_axis(ROOT)
    p = {q["name"]: q["value"] for q in json.loads((ROOT / hp.PARAMS).read_text(encoding="utf-8"))["parameters"]}
    assert ax["point_mm"] == pytest.approx([p["hjc_x"], p["hjc_y"], 0.0], abs=EXACT)
    assert ax["direction"] == [0.0, 0.0, 1.0]
    assert p["hjc_z"] == p["zp_hjc_z"] and p["zp_hjc_l_z"] == -p["zp_hjc_z"], "both hips at one height and depth: the line is along z"
    ck = ax["check"]
    assert ck["ljc_to_hjc_mm"]["sculpt"] == pytest.approx(ck["ljc_to_hjc_mm"]["zero_pose"], abs=1e-3)
    assert ck["pelvis_turn_deg"] == pytest.approx(p["stand_pelvis_tilt"], abs=1e-3)


def test_a_hip_flexion_carries_the_trunk_forward_about_the_axis():
    ax = {"point_mm": [40.0, 900.0, 0.0], "direction": [0.0, 0.0, 1.0]}
    X = hp.hip_turn(ax, 90.0)
    assert sm.apply(X, np.array([[40.0, 900.0, 55.0]]))[0] == pytest.approx([40.0, 900.0, 55.0], abs=EXACT)
    assert sm.apply(X, np.array([[40.0, 1000.0, 0.0]]))[0] == pytest.approx([140.0, 900.0, 0.0], abs=EXACT)
    assert np.allclose(hp.hip_turn(ax, 0.0), np.eye(4))


def test_with_hips_puts_every_spine_bone_on_the_pelvis_and_the_legs_stay():
    ax = {"point_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0]}
    Xs = {"pelvis": np.eye(4), "L5": sm.about([0, 100, 0], sm.rot([0, 0, -1], 10.0))}
    out = hp.with_hips(Xs, hp.hip_turn(ax, 20.0))
    assert np.allclose(out[hp.LEGS], np.eye(4))
    assert np.allclose(out["pelvis"], hp.hip_turn(ax, 20.0))
    assert np.allclose(out["L5"], hp.hip_turn(ax, 20.0) @ Xs["L5"])


# -- the skin at the hip

def test_the_pelvis_weight_splits_by_the_body_skins_pelvis_and_leg_weights():
    bodies = ["pelvis", "abdomen", "thigh_right", "shank_right"]
    W = np.array([[0.6, 0.0, 0.4, 0.0], [0.0, 1.0, 0.0, 0.0], [0.0, 0.0, 0.7, 0.3], [0.5, 0.5, 0.0, 0.0]])
    f = hp.pelvis_fraction(W, bodies)
    assert f.tolist() == [0.6, 1.0, 0.0, 1.0]


def test_hip_skin_keeps_the_sum_and_moves_only_what_rides_the_pelvis():
    rest = np.array([[0.0, 100.0, 0.0], [0.0, 100.0, 0.0], [0.0, 100.0, 0.0]])
    bones = ["L5", "pelvis"]
    index = np.array([[1, 0], [1, 0], [0, 1]])
    weight = np.array([[1.0, 0.0], [1.0, 0.0], [0.5, 0.5]])
    f = np.array([1.0, 0.0, 0.5])
    i2, w2, b2 = hp.hip_skin(index, weight, bones, f)
    assert b2 == bones + [hp.LEGS]
    assert np.allclose(w2.sum(1), 1.0)
    ax = {"point_mm": [0.0, 0.0, 0.0], "direction": [0.0, 0.0, 1.0]}
    X = hp.with_hips({"L5": np.eye(4), "pelvis": np.eye(4)}, hp.hip_turn(ax, 90.0))
    from envelope import skin as sk
    V = sk.spine_lbs(rest, i2, w2, [X[b] for b in b2])
    assert V[0] == pytest.approx([100.0, 0.0, 0.0], abs=EXACT), "all on the pelvis: turns with it"
    assert V[1] == pytest.approx([0.0, 100.0, 0.0], abs=EXACT), "all on the legs: stays"
    assert V[2] == pytest.approx([75.0, 25.0, 0.0], abs=EXACT)
    X0 = hp.with_hips({"L5": np.eye(4), "pelvis": np.eye(4)}, np.eye(4))
    assert np.allclose(sk.spine_lbs(rest, i2, w2, [X0[b] for b in b2]), rest)


# -- the matched chest

def test_the_chest_turn_is_the_sagittal_least_squares_angle():
    rng = np.random.default_rng(7)
    H = rng.normal(size=(200, 3)) * [80, 120, 60] + [50, 1200, 0]
    for d in (-12.0, 3.5, 25.0):
        X = hp.hip_turn({"point_mm": [40.0, 870.0, 0.0], "direction": [0.0, 0.0, 1.0]}, d)
        M = sm.apply(X, H) + [5.0, -3.0, 0.0]
        assert hp.chest_turn(M, H, np.ones(len(H), bool)) == pytest.approx(-d, abs=1e-9)
        X2 = hp.hip_turn({"point_mm": [40.0, 870.0, 0.0], "direction": [0.0, 0.0, 1.0]}, -d)
        assert hp.chest_turn(sm.apply(X2, M), H, np.ones(len(H), bool)) == pytest.approx(0.0, abs=1e-9)


# -- the table (spine-diff/4)

def test_the_file_carries_the_hips_section(doc):
    assert doc["schema"] == sd.SCHEMA == "spine-diff/4"
    h = doc["hips"]
    assert h["settings"]["order"] == list(hp.SETTINGS) == ["off", "rhythm", "chest"]
    assert [p["name"] for p in h["poses"]] == hp.POSES
    assert set(h["holds_lean_deg"]) == {"hang lean 30", "hang lean 60", "side lean 45", "reach lean 30"}
    assert h["axis"]["point_mm"] == pytest.approx(hp.hip_axis(ROOT)["point_mm"], abs=FILE)
    for k in ("inputs", "forward", "backward"):
        assert k in h["rhythm"]
    assert len(h["skin"]["thorax_vertices"]) == doc["trunk"]["thorax_vertices"]
    for p in h["poses"]:
        assert set(p["settings"]) == set(hp.SETTINGS), p["name"]
        for s in hp.SETTINGS:
            assert set(p["settings"][s]["bodies"]) == set(smc.SETS) | {"ideal"}, (p["name"], s)


def test_off_is_the_pose_table_unchanged(doc):
    rows = {p["name"]: p for p in doc["poses"]}
    for p in doc["hips"]["poses"]:
        off, row = p["settings"]["off"], rows[p["name"]]
        assert off["hip_deg"] == 0.0 and off["trunk_deg"] == pytest.approx(row["total_deg"]["fe"], abs=FILE)
        blocks = {"off": row, **row["springs"], "ideal": row["ideal"]}
        for k, b in off["bodies"].items():
            ref = blocks[k]
            for reg in ("back", "waist", "front"):
                assert b["skin"][reg]["max_mm"] == pytest.approx(ref["difference"]["skin"][reg]["max_mm"], abs=FILE), (p["name"], k)
                for way in ("machine_to_human", "human_to_machine"):
                    assert b["surface"][way][reg]["max_mm"] == pytest.approx(ref["surface"][way][reg]["max_mm"], abs=FILE), (p["name"], k)
            for v in ("side", "behind"):
                assert b["silhouette"][v]["gap_mm"] == pytest.approx(ref["silhouette"][v]["gap_mm"], abs=FILE), (p["name"], k, v)


def test_with_the_rhythm_both_bodies_take_the_same_hip_and_the_spines_the_rest(doc, rh):
    lean = doc["hips"]["holds_lean_deg"]
    reach = sm.load(ROOT)["machine"]["stop_sums_deg"]["flex"]
    for p in doc["hips"]["poses"]:
        r = p["settings"]["rhythm"]
        T = lean.get(p["name"], r["trunk_deg"])
        assert r["trunk_deg"] == pytest.approx(T, abs=FILE)
        assert r["hip_deg"] == pytest.approx(rh.hip(T), abs=FILE)
        assert r["human"]["spine_total_deg"] == pytest.approx(T - rh.hip(T), abs=FILE)
        for k, b in r["bodies"].items():
            assert b["hip_deg"] == r["hip_deg"] and b["extra_hip_deg"] == 0.0, (p["name"], k)
            assert b["spine_total_deg"] <= reach + 1e-3
            if k != "ideal":
                assert b["spine_total_deg"] == pytest.approx(min(T - rh.hip(T), reach - 1e-4 * 180 / math.pi), abs=2e-3), (p["name"], k)


def test_matching_the_chest_leaves_no_sagittal_turn_and_reports_the_extra_hip_and_the_offset(doc):
    for p in doc["hips"]["poses"]:
        r, c = p["settings"]["rhythm"], p["settings"]["chest"]
        assert c["hip_deg"] == r["hip_deg"] and c["human"] == r["human"]
        for k, b in c["bodies"].items():
            assert b["chest"]["turn_deg"] == pytest.approx(0.0, abs=FILE), (p["name"], k)
            # one closed-form step would be exact for a rigid thorax; thorax vertices with some pelvis weight follow the hip by f only, so
            # the extra is stepped (spine_hips.CHEST_STOP_DEG): it agrees with the rhythm's turn in sign, and the steps after the first
            # moved it by 0.0004 deg at most (measured, memo 130d), under 1e-3
            first = r["bodies"][k]["chest"]["turn_deg"]
            assert b["extra_hip_deg"] * first > 0 and b["extra_hip_deg"] == pytest.approx(first, abs=1e-3), (p["name"], k)
            assert b["hip_deg"] == pytest.approx(c["hip_deg"] + b["extra_hip_deg"], abs=2 * FILE)
            assert b["chest"]["offset_mm"] >= 0.0
