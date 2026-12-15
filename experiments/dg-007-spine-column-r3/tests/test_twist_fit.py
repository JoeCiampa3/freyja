"""dg-007 twist fit: rerun the core at the recommended level's chosen axis point and check twist_fit.json and twist_choice.json.

Updated in round 3's settling pass: rib rule 1 (ribs by piece; crossing ribs ride with the chest after a head cut), the axis grid, and the
choice of record (twist_choice.json).
Run: .venv/bin/python -m pytest experiments/dg-007-spine-column-r3/tests/test_twist_fit.py -q -p no:cacheprovider
Skips when the regenerated meshes (inputs/meshes, gitignored) or the outputs are absent.
"""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
MESH = G / "inputs" / "meshes"
FIT = G / "package" / "data" / "twist_fit.json"
CHOICE = G / "package" / "data" / "twist_choice.json"

pytestmark = pytest.mark.skipif(not (MESH / "freyja-ribcage-spine.obj").exists() or not FIT.exists() or not CHOICE.exists(),
                                reason="regenerated meshes or outputs absent")


@pytest.fixture(scope="module")
def fit():
    return json.loads(FIT.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def choice():
    return json.loads(CHOICE.read_text(encoding="utf-8"))


def test_meshlib_cube_voxel_volume_and_cylinder_distance():
    import meshlib as ml
    V = np.array([[x, y, z] for x in (0, 10) for y in (0, 10) for z in (0, 10)], float)
    F = np.array([[0, 1, 3], [0, 3, 2], [4, 6, 7], [4, 7, 5], [0, 4, 5], [0, 5, 1], [2, 3, 7], [2, 7, 6], [0, 2, 6], [0, 6, 4],
                  [1, 5, 7], [1, 7, 3]])
    occ = ml.voxelize(V, F, np.array([-1.0, -1.0, -1.0]), (24, 24, 24), 0.5)
    assert abs(occ.sum() * 0.125 - 1000.0) < 1e-6
    d = ml.cyl_sdist(np.array([5.0, 5.0, 20.0]), np.array([12.0, 18.0, 15.0]), 0.0, 10.0, 10.0, 15.0)
    assert np.allclose(d, [-2.0, 3.0, 10.0])


def test_choice_contract(choice):
    assert choice["schema"] == "dg-007-twist-choice/1"
    rec = choice["recommended"]
    for k in ("level", "option", "axis_point_mm", "axis_dir", "axis_rule", "range_each_way_deg", "stop_deg", "bearings", "spacing_mm", "shaft",
              "housing", "s0", "departure_from_bone_mm", "skin_clearance_mm", "visible", "spinous_cut_mm3", "jog_mm_at_full", "ribs",
              "anti_twist_below", "drive", "cage_volume_ml"):
        assert k in rec, k
    for k in ("runner_up", "thin_ring", "level_table", "gates", "open", "for_joe"):
        assert k in choice
    for k in ("G1", "G3", "G4", "G5", "promising"):
        assert isinstance(choice["gates"][k]["pass"], bool)
    lt = choice["level_table"]
    assert [r["rank"] for r in lt] == list(range(1, len(lt) + 1))
    assert lt[0]["level"] == rec["level"] and lt[1]["level"] == choice["runner_up"]["level"]
    assert [r["rank_key"] for r in lt] == sorted(r["rank_key"] for r in lt)


def test_gates_follow_numbers(choice, fit):
    rec = choice["recommended"]
    gates = choice["gates"]
    # the reshaped-block reading is the package's fit gates; G4 itself is the ticket's wording
    assert gates["G4_with_block_reshaped"]["pass"] == rec["fit_gates"]["all_pass"]
    aw = gates["G4_as_written"]
    assert aw["pass"] == all(it["pass"] for it in aw["items"].values())
    for k in ("inside_fitted_vertebra_outline", "inside_the_body", "clear_of_the_canal"):
        it = aw["items"][k]
        assert it["pass"] == (it["value_mm"] <= it["limit_mm"]), k
    assert aw["items"]["inside_fitted_vertebra_outline"]["value_mm"] == rec["departure_from_bone_mm"]
    assert gates["G4"]["pass"] == aw["pass"]
    pr = gates["promising"]
    if not aw["pass"] or gates["G5_as_written"]["pass"] is not True:
        assert pr["pass"] is False
    assert gates["G5_as_written"]["pass"] is (None if not gates["G5"]["rating_sourced"] else gates["G5"]["pass"])
    sh = rec["shaft"]
    assert sh["von_mises_with_factored_twist_mpa"] >= sh["von_mises_mpa"] - 1e-9
    fg = rec["fit_gates"]
    assert fg["rib_clearance_other_piece_1mm"]["pass"] == (fg["rib_clearance_other_piece_1mm"]["value_mm"] >= 1.0)
    assert fg["skin_offset_5mm"]["pass"] == (rec["skin_clearance_mm"] >= 5.0)
    assert choice["gates"]["G5"]["items"]["bearing_s0_ge_1_5"] == (rec["s0"] >= 1.5)
    lo = fit["levels"][rec["level"]]
    assert lo["chosen_point"] == rec["axis_point_id"]
    for r in rec["ribs"]:
        assert r["piece"] in ("upper", "lower", "upper (rides with the cage)")


def test_rerun_chosen_point(fit, choice):
    import twist_fit as tf
    rec = choice["recommended"]
    lev = rec["level"]
    design = json.loads((G / fit["design_file"]).read_text(encoding="utf-8"))
    L = design["levels"][lev]
    geo = tf.Geo()
    bv = tf.BackView(geo)
    topo = tf.rib_topology(geo)
    cls = tf.rib_classes(geo, topo, lev)
    want = fit["levels"][lev]
    assert {k: v["class"] for k, v in cls.items()} == {k: v["class"] for k, v in want["rib_classes"].items()}
    g = next(x for x in L["axis_grid"] if x["id"] == want["chosen_point"])
    ax = tf.axis_from_point(geo, lev, g["axis_point_mm"], L["axis_dir"])
    rng = want["range_each_way_deg"]
    rsw = tf.rib_sweep(geo, lev, ax, rng, cls)
    assert abs(rsw["gate_min_mm"] - want["chosen"]["rib_sweep"]["gate_min_mm"]) < 1e-3
    assert abs(rsw["cut_total_mm3"] - want["chosen"]["rib_sweep"]["cut_total_mm3"]) < 1e-3
    opt = next(o for o in L["options"] if o["id"] == rec["option"])
    allparts = [tf.parts_of(o) for o in L["options"]]
    prof = tf.outline_profiles(geo, ax, min(p["s0"] for ps in allparts for p in ps) - 1, max(p["s1"] for ps in allparts for p in ps) + 1)
    r = tf.eval_option(geo, bv, lev, ax, opt, prof, cls, rsw)
    w = want["chosen"]["options"][rec["option"]]
    for k in ("max_departure_mm", "rib_gate_mm", "visible_max_mm", "min_to_skin_mm", "reroot_max_mm"):
        assert abs(r["headline"][k] - w["headline"][k]) < 1e-3, k
    assert r["gates"]["all_pass"] == w["gates"]["all_pass"]
