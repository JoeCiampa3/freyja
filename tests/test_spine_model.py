"""Spine model brief 1, T1: tools/skeleton/spine_model.py and data/skeleton/spine_model.json (`spine-model/1`). Gates G1 (rest), G2 (human
pose) and G8 (determinism and staleness). The fitted meshes are gitignored: the tests that rebuild from them skip where they are absent;
the rest read the committed file."""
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

from skeleton import spine_model as sm  # noqa: E402

MESHES = (ROOT / sm.DISCS).exists()
needs_meshes = pytest.mark.skipif(not MESHES, reason="the fitted skeleton meshes (gitignored) are absent")


@pytest.fixture(scope="module")
def model():
    return sm.load(ROOT)


def _centres(model, X):
    return {v["name"]: sm.apply(X[v["name"]], np.array([v["body_centre_mm"]]))[0] for v in model["vertebrae"]}


# -- the file


def test_the_file_has_its_schema_banner_and_17_levels_over_the_pelvis(model):
    assert model["schema"] == "spine-model/1"
    assert model["generated_by"].startswith("tools/skeleton/spine_model.py")
    assert model["inputs"].startswith("sha256:") and len(model["inputs"]) == 19
    assert [L["name"] for L in model["levels"]] == sm.LEVELS and len(sm.LEVELS) == 17
    assert [v["name"] for v in model["vertebrae"]] == sm.VERTEBRAE and model["base"] == "pelvis"
    assert model["levels"][-1]["upper"] == "L5" and model["levels"][-1]["lower"] == "pelvis"
    text = (ROOT / sm.OUT).read_text(encoding="utf-8")
    assert "vertices" not in json.loads(text) and len(text) < 200_000            # no mesh vertices; small


def test_the_frames_are_orthonormal_right_handed_and_up(model):
    for L in model["levels"]:
        ap, n, ml = (np.array(L["frame"][k]) for k in ("ap", "n", "ml"))
        M = np.stack([ap, n, ml])
        assert np.allclose(M @ M.T, np.eye(3), atol=1e-5)
        assert np.allclose(np.cross(ap, n), ml, atol=1e-5)
        assert n[1] > 0.8 and ap[0] > 0.4 and abs(ap[2]) < 1e-6


# Memo 172b: how far a woman's bones in the new body put each level from round 2's (mm: forward, up, right). Round 2 and 3 designed the machine spine on the old places.
FROM_ROUND_2 = {"T7/8": [-0.2, -3.2, 0.2], "T8/9": [0.4, -4.2, -0.0], "T9/10": [1.4, -4.9, -0.3], "T10/11": [-1.1, -4.5, -0.7],
               "T11/12": [-6.5, -2.3, -1.0], "T12/L1": [-12.8, 1.0, -1.0], "L1/2": [-15.5, 2.5, -1.2], "L2/3": [-12.5, 1.8, -0.9],
               "L3/4": [-8.0, 1.2, -0.7], "L4/5": [-3.5, 0.5, -0.2], "L5/S1": [-0.3, 0.1, -0.0]}
TURNED_DEG = {"L1/2": 4.6, "L3/4": 1.9}                 # and how far it tips; the others stay


def test_the_level_centres_and_normals_are_round_2s_moved_by_what_memo_172b_reports(model):
    """T0: round 2's levels.json (T7/8 .. L5/S1, written to 0.1 mm and 0.001), on the bones of its day, and today's."""
    lj = json.loads((ROOT / sm.R3 / "r2/package/data/levels.json").read_text(encoding="utf-8"))
    r2 = {x["level"]: x for x in lj["levels"]}
    levels = {L["name"]: L for L in model["levels"] if L["name"] in r2}
    assert set(levels) == set(FROM_ROUND_2)
    for k, L in levels.items():
        assert np.allclose(np.array(L["centre_mm"]) - r2[k]["disc"]["centre_mm"], FROM_ROUND_2[k], atol=0.11), k
        turn = np.degrees(np.arccos(np.clip(np.dot(L["frame"]["n"], r2[k]["frame"]["n"]), -1, 1)))
        assert turn == pytest.approx(TURNED_DEG.get(k, 0.0), abs=0.11), k


def test_the_machine_joints_are_rigid_above_t8_the_twist_at_t8_9_and_pivots_below(model):
    kinds = [L["machine"]["kind"] for L in model["levels"]]
    assert kinds == ["rigid"] * 7 + ["twist"] + ["pivot"] * 9
    tw = model["machine"]["twist"]
    assert tw["level"] == "T8/9" and tw["range_each_way_deg"] == 30.9
    assert tw["axis_point_mm"] == pytest.approx([1.4175, 1261.8079, 0.7]) and tw["axis_dir"] == pytest.approx([-0.204, 0.9788, 0.02])
    sums = model["machine"]["stop_sums_deg"]
    assert sums["flex"] == pytest.approx(57.0724, abs=1e-4) and sums["ext"] == pytest.approx(20.4276, abs=1e-4) and sums["lb"] == pytest.approx(31.4)


def test_each_pivot_is_its_disc_centre_moved_by_the_seat_shift_and_drop(model):
    det = json.loads((ROOT / sm.DETAIL).read_text(encoding="utf-8"))
    pf = {r["level"]: r["chosen"] for r in det["pivot_fit"]["levels"]}
    for L in model["levels"]:
        m = L["machine"]
        if m["kind"] != "pivot":
            continue
        c, ap, n = (np.array(x) for x in (L["centre_mm"], L["frame"]["ap"], L["frame"]["n"]))
        want = c + pf[L["name"]]["ap_mm"] * ap - pf[L["name"]].get("pivot_drop_mm", 0.0) * n
        assert np.allclose(m["pivot_mm"], want, atol=2e-6)
    l5 = next(L for L in model["levels"] if L["name"] == "L5/S1")["machine"]
    assert l5["seat_shift_ap_mm"] == -1.0 and l5["seat_drop_mm"] == 1.0


def test_the_human_ranges_and_shares_are_rom_json_whole_spine(model):
    rom = json.loads((ROOT / sm.ROM).read_text(encoding="utf-8"))
    for L in model["levels"]:
        for key, rk in sm.HUMAN_KEYS.items():
            assert L["human"]["ranges_deg"][key] == pytest.approx(float(rom["in_vivo"][rk][L["name"]]["value"]))
            assert L["human"]["shares"][key] == rom["shares"]["whole_t1_s1"][key][L["name"]]
            assert L["human"]["sources"][key]["tag"] == rom["in_vivo"][rk][L["name"]].get("tag", "unsourced")
    lim = model["human"]["limits_deg"]
    assert lim["flex"]["sum_of_ranges"] == pytest.approx(93.7324) and lim["ar"]["sum_of_ranges"] == pytest.approx(27.4)


# -- G1: rest


def test_g1_at_zero_bend_every_vertebra_is_at_its_fitted_position_in_both_variants(model):
    zero = {L: {"fe": 0.0, "lb": 0.0, "ar": 0.0} for L in sm.LEVELS}
    for X in (sm.pose_human(model, {})[1], sm.pose_machine(model, zero)):
        for name, c in _centres(model, X).items():
            v = next(v for v in model["vertebrae"] if v["name"] == name)
            assert np.linalg.norm(c - np.array(v["body_centre_mm"])) <= 0.001
            assert np.allclose(X[name], np.eye(4), atol=1e-12)


# -- the signs


def test_flexion_takes_t1_forward_side_bend_right_takes_it_right_and_twist_turns_its_front_left(model):
    rest = np.array(model["vertebrae"][0]["body_centre_mm"])
    f = _centres(model, sm.pose_human(model, {"fe": 20.0})[1])["T1"]
    r = _centres(model, sm.pose_human(model, {"lb": 15.0})[1])["T1"]
    assert f[0] - rest[0] > 50.0 and r[2] - rest[2] > 50.0
    X = sm.pose_human(model, {"ar": 10.0})[1]["T1"]
    assert (X[:3, :3] @ np.array([1.0, 0.0, 0.0]))[2] < -0.1          # the front turns to the person's left (-z)


def test_a_lower_levels_turn_carries_every_bone_above_it(model):
    lv = {L["name"]: L for L in model["levels"]}
    T = sm.about(lv["L3/4"]["centre_mm"], sm.level_turn(lv["L3/4"]["frame"], fe=5.0))
    X = sm.chain(model, {"L3/4": T})
    for b in ("L4", "L5", "pelvis"):
        assert np.allclose(X[b], np.eye(4))
    for b in ("L3", "L1", "T1"):
        assert np.allclose(X[b], T)


# -- G2: the human pose


@pytest.mark.parametrize("total", [{"fe": 20.0}, {"fe": 60.0}, {"fe": -15.0}, {"lb": 30.0}, {"lb": -15.0}, {"ar": 20.0}, {"ar": -10.0},
                                   {"fe": 3.0, "lb": 8.0, "ar": 4.25}])
def test_g2_each_level_takes_total_times_its_share_and_none_passes_its_range(model, total):
    ang = sm.human_angles(model, total)
    for L in model["levels"]:
        a = ang[L["name"]]
        for ax, t in total.items():
            key = ("flex" if t > 0 else "ext") if ax == "fe" else ax
            assert abs(a[ax] - t * L["human"]["shares"][key]) <= 1e-9
            assert abs(a[ax]) <= L["human"]["ranges_deg"][key] + 1e-9
        for ax in sm.AXES:
            if ax not in total:
                assert a[ax] == 0.0


@pytest.mark.parametrize("total,word", [({"fe": 94.0}, "forward"), ({"fe": -45.0}, "back"), ({"lb": 38.0}, "side"),
                                        ({"ar": 30.9}, "twist"), ({"ar": -30.9}, "twist")])
def test_g2_a_total_past_the_sum_of_the_ranges_is_refused_with_a_message_not_clipped(model, total, word):
    with pytest.raises(sm.RangeRefused) as e:
        sm.human_angles(model, total)
    msg = str(e.value)
    assert msg.startswith(f"human: {word}") and "refused, not clipped" in msg and "sum is" in msg


def test_g2_the_rounded_shares_refuse_a_little_below_the_sum_and_say_which_level(model):
    lim = model["human"]["limits_deg"]["flex"]
    assert lim["largest_total"] < lim["sum_of_ranges"]
    sm.human_angles(model, {"fe": lim["largest_total"] - 1e-6})
    with pytest.raises(sm.RangeRefused, match=lim["limiting_level"].replace("/", "/")):
        sm.human_angles(model, {"fe": (lim["largest_total"] + lim["sum_of_ranges"]) / 2})


def test_the_machine_refuses_a_bend_inside_the_rigid_block_or_a_twist_at_a_pivot(model):
    with pytest.raises(ValueError):
        sm.pose_machine(model, {"T4/5": {"fe": 1.0}})
    with pytest.raises(ValueError):
        sm.pose_machine(model, {"L3/4": {"ar": 1.0}})
    with pytest.raises(ValueError):
        sm.pose_machine(model, {"T8/9": {"fe": 1.0}})


def test_the_machine_twist_turns_the_block_about_the_twist_axis_and_leaves_t9_down(model):
    X = sm.pose_machine(model, {"T8/9": {"ar": 30.9}})
    tw = model["machine"]["twist"]
    P = np.array(tw["axis_point_mm"])
    for b in ("T8", "T1"):
        assert np.allclose(sm.apply(X[b], P[None])[0], P, atol=1e-9)
        assert np.allclose(X[b][:3, :3] @ np.array(tw["axis_dir"]), tw["axis_dir"], atol=1e-6)
        assert math.degrees(math.acos((np.trace(X[b][:3, :3]) - 1) / 2)) == pytest.approx(30.9)
    for b in ("T9", "L5", "pelvis"):
        assert np.allclose(X[b], np.eye(4))


# -- G8: determinism and staleness


@needs_meshes
def test_g8_two_builds_give_identical_bytes_and_the_committed_file_is_current():
    a, b = sm.dumps(sm.build(ROOT)), sm.dumps(sm.build(ROOT))
    assert a == b
    assert a == (ROOT / sm.OUT).read_text(encoding="utf-8"), "data/skeleton/spine_model.json is stale: run `fy skeleton spine-model`"


def test_g8_the_committed_file_names_its_inputs_and_they_have_not_moved(model):
    files = model["input_files"]
    assert set(files) >= {sm.ROM, sm.TWIST, sm.DETAIL, sm.DISCS, sm.COLUMN}
    moved = [k for k in sm.stale_inputs(model, ROOT) if (ROOT / k).exists()]
    assert moved == [], f"inputs moved since the build: {moved}; run `fy skeleton spine-model`"


def test_g8_a_changed_input_marks_the_file_stale_by_its_inputs_hash(model, tmp_path):
    for k in model["input_files"]:
        if (ROOT / k).exists():
            (tmp_path / k).parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / k, tmp_path / k)
    (tmp_path / sm.OUT).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / sm.OUT).write_text((ROOT / sm.OUT).read_text(encoding="utf-8"), encoding="utf-8")
    if MESHES:
        assert sm.run(tmp_path, check=True, out=lambda s: None) == 0
    p = tmp_path / sm.ROM
    p.write_text(p.read_text(encoding="utf-8") + " ", encoding="utf-8")
    said = []
    assert sm.run(tmp_path, check=True, out=said.append) == 1
    assert sm.ROM in said[0] and "stale" in said[0]


def test_fy_skeleton_spine_model_check_is_wired():
    from fy import cli as fy_cli
    from skeleton import cli as sk_cli
    said = []
    code = sk_cli.main(["spine-model", "--check", "--root", str(ROOT)], out=said.append)
    assert said and said[0].startswith("fy skeleton spine-model: ")
    assert code == (0 if MESHES else 1)
    assert "skeleton" in fy_cli.__doc__
