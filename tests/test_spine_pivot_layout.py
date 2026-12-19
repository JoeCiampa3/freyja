"""analysis/spine_pivot_layout.py (spine pivot CAD brief 1, T1): the L4/5 bench article's layout, data/spine_bench/l45_layout.json.

The file must reproduce the round 3 package's printed numbers for the level (spec 4.1, 4.3, 4.4, 5.2), carry a source for every value,
and agree with the fitted disc mesh on the disc centre within the meshes' accuracy (spec 3, 1 mm).
"""
import importlib.util
import json
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # rebuild_or_attest (test economy brief 1, T12)

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("spine_pivot_layout", ROOT / "analysis" / "spine_pivot_layout.py")
lay = importlib.util.module_from_spec(SPEC)
sys.modules["spine_pivot_layout"] = lay
SPEC.loader.exec_module(lay)

OUT = ROOT / "data" / "spine_bench" / "l45_layout.json"


@pytest.fixture(scope="module")
def doc():
    return json.loads(OUT.read_text(encoding="utf-8"))


def v(entry):
    return entry["value"]


def entries(o, path=""):
    """Every value entry ({value, unit, source}) in the file, with its JSON pointer."""
    if isinstance(o, dict):
        if "value" in o and "source" in o:
            yield path, o
            return
        for k, x in o.items():
            yield from entries(x, f"{path}/{k}")
    elif isinstance(o, list):
        for i, x in enumerate(o):
            yield from entries(x, f"{path}/{i}")


# ---- spec 4.1, 4.3, 4.4, 5.2 to the printed digits ------------------------------------------------------------------------------

def test_the_pivot_is_spec_4_1s_l45_seat(doc):
    p = doc["pivot"]
    assert round(v(p["r_p"]), 2) == 12.00
    assert round(v(p["rim"]), 1) == 1.5
    assert round(v(p["seat_od"]), 1) == 27.0
    assert round(v(p["margin"]), 2) == 4.28
    assert v(p["bore_d"]) == 14.0 and v(p["cup_wall"]) == 3.0
    assert v(p["pocket_depth_band"]) == [-0.05, 0.05]
    assert p["pocket_depth_band"]["source"].startswith("[design")


def test_the_cup_is_pre_tilted_as_round_2s_and_every_stop_acts_at_or_before_the_rim(doc):
    """Spec 17 check 3 at L4/5 (seat not moved, so round 2's tilt holds): pre-tilt = half the forward-back range's asymmetry, and the dome's
    tilt from the cup axis at each stop and each forward-or-back-with-side corner is at most the tilt before the rim."""
    p, r = doc["pivot"], doc["stops"]["ranges_deg"]
    fwd, back, side = v(r["forward"]), v(r["back"]), v(r["side"])
    pre = (fwd - back) / 2
    assert v(p["cup_pre_tilt_deg"]) == pytest.approx(pre, abs=1e-4)
    ax = np.array(v(p["cup_axis"]))
    assert ax == pytest.approx([math.sin(math.radians(pre)), math.cos(math.radians(pre)), 0.0], abs=1e-6)  # toward the front: forward bend
    m = p["rim_margin_deg"]
    assert v(m["forward"]) == pytest.approx(v(p["tilt_before_rim_deg"]) - (fwd - pre), abs=1e-3)
    assert v(m["side"]) == pytest.approx(v(p["tilt_before_rim_deg"]) - math.hypot(pre, side), abs=1e-3)
    assert v(m["corner"]) == pytest.approx(v(p["tilt_before_rim_deg"]) - math.hypot((fwd + back) / 2, side), abs=1e-3)
    assert min(v(m[k]) for k in ("forward", "back", "side", "corner")) >= -1e-3
    assert v(m["untilted_forward"]) < 0          # drawn without the pre-tilt, the dome meets the rim before the forward stop


def test_the_levers_are_spec_5_2s_and_hold_0_57_within_c56(doc):
    t = doc["tendons"]
    assert round(v(t["levers"]["back"]), 2) == 48.80
    assert round(v(t["levers"]["front"]), 2) == 27.82
    assert round(v(t["levers"]["side"]), 2) == 31.30
    tol = v(t["levers"]["ratio_tolerance"])
    assert abs(v(t["levers"]["front"]) / v(t["levers"]["back"]) - 0.57) <= tol
    # C56: tube positions to 0.256 mm all one way; the ratio error that allows at the L4/5 back lever is (1 + 0.57) x 0.256 / 48.8
    assert tol == pytest.approx((1 + 0.57) * 0.2558 / 48.8, rel=1e-3)


def test_the_tube_lengths_are_spec_4_3s(doc):
    assert round(v(doc["plates"]["tube_left"]["L4"]), 2) == 8.00
    assert round(v(doc["plates"]["tube_left"]["L5"]), 2) == 8.70
    assert v(doc["plates"]["thickness"]) == 5.0


def test_the_facet_pads_are_spec_4_4s(doc):
    f = doc["facets"]
    assert round(v(f["face_needed"]), 2) == 6.70
    assert round(v(f["play_deg"]), 2) == 0.13
    assert v(f["pad_bom"]) == [10.0, 10.0, 2.0]
    for side in ("left", "right"):
        assert v(f["pads"][side]["gap"]) == pytest.approx(v(f["play_deg"]) * math.pi / 180 * v(f["pads"][side]["lever"]), abs=1e-4)


def test_the_stop_gaps_are_lever_times_range(doc):
    s = doc["stops"]
    ranges = {k: v(s["ranges_deg"][k]) for k in ("forward", "back", "side")}
    assert (round(ranges["forward"], 2), round(ranges["back"], 2), round(ranges["side"], 1)) == (12.74, 1.96, 4.3)
    for name, rng in (("forward", "forward"), ("back", "back"), ("side_left", "side"), ("side_right", "side")):
        g = s["gaps"][name]
        assert v(g["rule"]) == pytest.approx(v(g["lever"]) * math.radians(ranges[rng]), abs=1e-4)


def test_the_spinous_pad_plan_clearance_is_detail_jsons(doc):
    d = json.loads((ROOT / lay.DETAIL).read_text(encoding="utf-8"))
    want = d["pads"]["plan_clearance_spinous_to_back_bosses"][lay.LEVEL_INDEX]["clearance_to_back_boss_mm"]
    assert v(doc["stops"]["spinous"]["plan_clearance_to_back_bosses"]) == pytest.approx(want, abs=1e-4)
    assert round(want, 1) == -2.1          # adr-0056 D2: 2.1 mm overlap in plan


def test_the_back_mouth_kinks_are_spec_5_4s(doc):
    k = doc["tendons"]["paths"]
    assert round(v(k["back_L"]["largest_kink_deg"]), 1) == 13.4
    assert round(v(k["back_R"]["largest_kink_deg"]), 1) == 13.8
    assert v(k["back_L"]["flare_fits"]) is False and v(k["back_R"]["flare_fits"]) is False


def test_the_tendon_lever_points_are_detail_json_routing(doc):
    d = json.loads((ROOT / lay.DETAIL).read_text(encoding="utf-8"))
    row = d["routing"]["rows"][lay.LEVEL_INDEX]
    for tn, t in doc["tendons"]["paths"].items():
        assert v(t["lever_point"])[0] == pytest.approx(row["tendons"][tn]["ap_ml_mm"][0], abs=1e-4)
        assert v(t["lever_point"])[2] == pytest.approx(row["tendons"][tn]["ap_ml_mm"][1], abs=1e-4)
        assert v(t["largest_kink_deg"]) == pytest.approx(row["tendons"][tn]["largest_kink_deg"], abs=1e-4)


# ---- the frame ---------------------------------------------------------------------------------------------------------------

def test_the_bench_frame_puts_the_pivot_at_the_origin(doc):
    fr = doc["frame"]
    R = np.array(v(fr["rotation"]))
    t = np.array(v(fr["pivot_workbench"]))
    assert np.allclose(R @ R.T, np.eye(3), atol=1e-6) and np.linalg.det(R) == pytest.approx(1.0, abs=1e-6)
    assert np.allclose(lay.to_bench_with(R, t, t), 0.0)
    # x is ap (forward), y the disc normal (up), z ml (right): the normal is near the workbench's +y and ap near +x
    assert R[1, 1] > 0.9 and R[0, 0] > 0.9 and R[2, 2] > 0.9
    assert v(doc["pivot"]["centre"]) == [0.0, 0.0, 0.0]


def test_the_disc_centre_agrees_with_the_fitted_disc_mesh_within_1_mm(doc):
    mesh = ROOT / lay.DISC_MESH
    if not mesh.exists():
        pytest.skip(f"{lay.DISC_MESH} is gitignored and absent here")
    c = lay.mesh_disc_centre(ROOT)
    got = lay.to_bench_with(np.array(v(doc["frame"]["rotation"])), np.array(v(doc["frame"]["pivot_workbench"])), c)
    disc = np.array(v(doc["frame"]["disc_centre"]))
    assert float(np.linalg.norm(got - disc)) <= 1.0          # spec 3: the 2 mm decimated meshes are good to about 1 mm


# ---- provenance and the generated-file rules ---------------------------------------------------------------------------------

def test_every_value_names_a_package_key_or_a_tag(doc):
    seen = 0
    for ptr, e in entries(doc):
        seen += 1
        src = e["source"]
        assert isinstance(src, str) and src, ptr
        if src.startswith("["):
            assert src.split(":")[0].split(",")[0].rstrip("]") in ("[design", "[derived", "[source"), (ptr, src)
        else:
            file, _, pointer = src.partition("#")
            assert file in lay.SOURCES, (ptr, src)
            assert pointer.startswith("/"), (ptr, src)
    assert seen > 50


def test_a_package_key_resolves_to_the_value_it_carries(doc):
    """Each value copied from a package file equals what its pointer resolves to (scalars; rounded as the file writes them)."""
    checked = 0
    for ptr, e in entries(doc):
        src = e["source"]
        if src.startswith("[") or not isinstance(e["value"], (int, float)) or isinstance(e["value"], bool):
            continue
        file, _, pointer = src.partition("#")
        got = lay.resolve(ROOT, file, pointer)
        assert round(float(got), lay.ROUND) == pytest.approx(e["value"], abs=1e-9), (ptr, src)
        checked += 1
    assert checked >= 20


def test_a_wrong_pointer_is_caught():
    """Mutation: a value whose pointer names another number does not resolve to it."""
    got = lay.resolve(ROOT, lay.DETAIL, "/pivot_fit/levels/7/chosen/seat_od_mm")
    assert got == 27.0
    assert lay.resolve(ROOT, lay.DETAIL, "/pivot_fit/levels/7/chosen/rim_mm") != 27.0


def test_the_file_is_generated_with_banner_keys_and_no_timestamps(doc):
    assert doc["schema"] == "spine-bench-layout/1"
    assert doc["generated_by"] == "analysis/spine_pivot_layout.py"
    assert doc["inputs"].startswith("sha256:") and len(doc["inputs"]) == 19
    text = OUT.read_text(encoding="utf-8")
    assert "20" + "26-" not in text and "C:\\" not in text and "/Users/" not in text


def test_the_committed_file_is_attested_or_a_fresh_build():
    assert testkit.rebuild_or_attest(OUT, lambda: lay.render(lay.build(ROOT))) in ("attested", "built")
