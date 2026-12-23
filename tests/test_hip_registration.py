"""adr-0039 D2 to D4 on the committed products: registration at the hip is mesh-native, the hip check reports a step under its 5 mm flag in all
three quantities, the closure is within 0.5%, and the section centroid is no longer called the mesh's HJC (D3).

The committed data/envelope/hip_registration.json is `fy envelope hip`'s output on the current build; test_envelope_liveorigin checks that its
origins are the live registration's, so these numbers are the live ones."""
import json
import re
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from envelope import hipcheck, register  # noqa: E402

HIP = json.loads((ROOT / "data/envelope/hip_registration.json").read_text(encoding="utf-8"))
SNAP = register.sheet_nodes(ROOT / "params/snapshot.csv")


def test_the_report_was_made_under_the_mesh_native_target():
    assert HIP["registration"]["hip_target"] == "section" == register.HIP_LATERAL_TARGET


def test_d2_the_pelvis_is_not_moved_sideways_and_the_thigh_origin_is_the_models_hjc():
    o = HIP["origins_conformed_mm"]
    assert o["pelvis"][1] == 0.0                                            # the trunk is not translated laterally at the hip
    assert o["thigh"][1] == pytest.approx(SNAP.lateral_y, abs=1e-9)          # the thigh frame's origin: the model's HJC, 87.8 mm, in the unmoved sculpt
    assert o["thigh"][0] == pytest.approx(o["pelvis"][0], abs=1e-9)          # both on the leg line's x (the knee section's)


@pytest.mark.parametrize("quantity,key", [("signed skin distance", ("signed_skin_distance_at_hjc_mm", "difference")),
                                          ("lateral skin distance", ("lateral_skin_distance_at_hjc_plane_mm", "difference")),
                                          ("section step", ("lateral_extent_right_half_pelvis_frame_mm", "step_model_frames"))])
def test_d4_each_of_the_three_quantities_is_under_the_5_mm_flag(quantity, key):
    assert hipcheck.FLAG_MM == 5.0 == HIP["flag"]["limit_mm"]
    assert abs(HIP[key[0]][key[1]]) < hipcheck.FLAG_MM, quantity


def test_d4_the_flag_is_down():
    assert HIP["flag"]["frames_differ_by_more_than_limit"] is False
    assert not any(HIP["flag"][k] for k in ("signed_distance", "lateral_distance", "step"))


def test_d2_the_thigh_shear_changed_by_the_hip_section_centroid_minus_the_hjc():
    r = HIP["registration"]["thigh_shear_mm"]
    assert HIP["model_hjc_minus_hip_section_centroid_mm"] == pytest.approx(abs(SNAP.lateral_y) - HIP["hip_section_centroid_from_midline_mm"], abs=1e-9)
    assert round(HIP["model_hjc_minus_hip_section_centroid_mm"], 1) == 11.8      # adr-0039 D2: "11.8 mm at 87.8 mm"
    assert r["adr_0039"] != pytest.approx(r["status_quo"], abs=0.1)


def test_adr_0048_the_report_was_made_with_the_hip_line_21_mm_ahead_and_compares_the_section_centroid():
    r = HIP["registration"]
    assert r["hip_ap_target"] == "adr-0048" == register.HIP_AP_TARGET and r["hip_ap_offset_mm"] == register.HIP_AP_OFFSET_MM == 21.0
    lean = r["thigh_lean_x_mm"]                                              # hip-to-knee lean in x (memo 113 finding 5: 29.4 under the centroid, 8.3 at 21 mm)
    assert lean["section_centroid"] - lean["adr_0048"] == pytest.approx(21.0, abs=1e-9)
    assert abs(lean["adr_0048"]) < abs(lean["section_centroid"])
    assert r["thigh_shear_mm"]["adr_0039"] < r["thigh_shear_mm"]["section_centroid_ap"]       # the live thigh shear shrinks against the pre-0048 target


def test_the_status_quo_target_changes_no_volume():
    sq = HIP["status_quo_shear_target"]
    assert sq["hip_target"] == "model" and sq["target_lateral_y_mm"] == pytest.approx(SNAP.lateral_y, abs=1e-9)
    thigh = yaml.safe_load((ROOT / "data/envelope/thigh_R.yaml").read_text(encoding="utf-8").split("\n", 1)[1])
    pelvis = yaml.safe_load((ROOT / "data/envelope/pelvis.yaml").read_text(encoding="utf-8").split("\n", 1)[1])
    assert sq["thigh_volume_l"] == pytest.approx(thigh["skin_volume_l"], rel=1e-3)        # a re-shear changes no section; 0.1% is above the voxel noise of a re-voxelised lean
    assert sq["pelvis_volume_l"] == pytest.approx(pelvis["skin_volume_l"], rel=1e-3)


def test_d4_closure_within_half_a_percent():
    c = json.loads((ROOT / "data/envelope/trunk_bodies.json").read_text(encoding="utf-8"))["closure"]
    assert c["tolerance"] == 0.005 and abs(c["relative_difference"]) <= 0.005 and c["within_tolerance"] is True


def test_d3_the_section_centroid_is_not_called_the_meshs_hjc():
    pat = re.compile(r"(?<!\")mesh(?:'s)?[ _]hjc", re.I)        # a quoted "mesh HJC" is the history, not the name
    assert not pat.search(json.dumps(HIP))
    for p in sorted((ROOT / "tools/envelope").glob("*.py")):
        hits = [i for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1) if pat.search(line)]
        assert not hits, f"{p.name} lines {hits}"
