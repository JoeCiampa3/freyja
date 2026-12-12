"""Volume-extractor brief 8, item 5: the spine reservations. The module volume check, the placement search on synthetic bodies with an analytic answer, the registry of reserved modules and the free
numbers. The committed result (`data/envelope/reservations_result.json`) is tested at the end."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import field, registry, reserve  # noqa: E402
from envelope.synthetic import frustum  # noqa: E402

MODULE = {"count": 3, "diameter_mm": 90, "length_mm": 81.5, "mass_kg": 1.4}


def cylinder_body(radius, length=200.0):
    v, f = frustum(radius, radius, 60.0, -length - 60.0)
    return field.build_segment(v, f, length=length, voxel=2.0, z_top=0.0, margin=40.0)


def test_the_module_volume_matches_the_briefs_figure():
    chk = reserve.module_check(reserve.load(REPO))
    assert chk["volume_mm3"] == pytest.approx(3 * np.pi / 4 * 90 ** 2 * 81.5)
    assert chk["within_2_percent"] and abs(chk["relative_difference"]) < 0.02
    assert chk["candidates"] == ["abdomen", "pelvis", "thorax"] and chk["clearance_mm"] == 5


def test_three_modules_fit_in_a_cylinder_up_to_the_analytic_margin_and_sit_on_its_axis():
    # three discs of radius 45 with centres 95 apart: the centres lie on a circle of radius 95 / sqrt(3) = 54.85 mm; the body of radius R holds them to a skin margin of R - 45 - 54.85
    R = 110.0
    r = reserve.search(cylinder_body(R), MODULE, 5.0, (0.0, 0.0))
    assert not r["none"]
    # the centres are taken on a 6 mm lattice (GRID_STRIDE), so the margin found is a lower bound, short by up to about one lattice step, and never above the analytic value
    assert R - 45 - 95 / np.sqrt(3) - 6.0 <= r["max_skin_margin_mm"] <= R - 45 - 95 / np.sqrt(3) + 1.0
    c = np.array(r["centres_mm"])
    d = [np.linalg.norm(c[i, :2] - c[j, :2]) for i in range(3) for j in range(i + 1, 3)]
    assert min(d) >= 95.0 - 1e-9
    assert np.linalg.norm(c[:, :2].mean(axis=0)) < 10.0 and r["centroid_offset_from_trunk_axis_mm"] < 10.0
    assert -200.0 + 81.5 / 2 - 1 <= r["module_centre_height_mm"] <= -81.5 / 2 + 1


def test_a_body_too_narrow_for_three_modules_says_none():
    r = reserve.search(cylinder_body(80.0), MODULE, 5.0, (0.0, 0.0))
    assert r == {"none": True, "reason": "no three modules fit even with a skin margin of 0"}


def test_a_body_shorter_than_the_module_says_none():
    r = reserve.search(cylinder_body(150.0, length=70.0), MODULE, 5.0, (0.0, 0.0))
    assert r["none"] is True


def test_the_registry_of_reserved_modules_is_valid_and_in_the_model_frame():
    body = cylinder_body(110.0)
    r = reserve.search(body, MODULE, 5.0, (-56.7, 0.0))
    off = (-56.7, 0.0, 0.0)
    doc = reserve.registry_doc("pelvis", r, MODULE, 5.0, off)
    reg = registry.parse(doc, REPO, "test")
    assert [c.status for c in reg.components] == ["reserved"] * 3 and all(c.occupies for c in reg.components)
    assert all(c.clearance_mm == 5.0 and c.mass_kg == 1.4 and c.primitive == {"type": "cylinder", "diameter": 90, "length": 81.5} for c in reg.components)
    for c, centre in zip(reg.components, r["centres_mm"]):
        assert c.pose[0] == pytest.approx(centre[0] - off[0], abs=1e-3)           # the pose is in the model frame; the segment frame is the model's plus the offset
    assert reserve.registry_doc("abdomen", {"none": True}, MODULE, 5.0, off) is None


def test_the_free_numbers_take_the_modules_and_their_clearance_out_of_the_inner_volume():
    body = cylinder_body(110.0)
    r = reserve.search(body, MODULE, 5.0, (0.0, 0.0))
    reg = registry.parse(reserve.registry_doc("pelvis", r, MODULE, 5.0, (0.0, 0.0, 0.0)), REPO, "test")
    n = reserve.free_numbers(body, [(reg, np.zeros(3))], 5.0, 9.49, 4.2)
    inner = np.pi * (110 - 5) ** 2 * 200 / 1e6
    assert n["inner_volume_l"] == pytest.approx(inner, rel=0.01)
    modules = 3 * np.pi / 4 * 90 ** 2 * 81.5 / 1e6
    assert n["occupied_volume_l"] >= modules * 0.99 and n["free_volume_l"] == pytest.approx(n["inner_volume_l"] - n["occupied_volume_l"], rel=1e-6)
    assert n["module_mass_fraction_of_sheet_mass"] == pytest.approx(4.2 / 9.49)
    assert n["density_remaining_inside_budget_kg_per_l"] == pytest.approx((9.49 - 4.2) / n["free_volume_l"])
    assert n["density_remaining_modules_additional_kg_per_l"] == pytest.approx(9.49 / n["free_volume_l"])


def test_a_pinned_layout_is_checked_not_searched_and_reports_its_own_margin():
    """Memo 104b finding 3 (memo 96 finding 1): the search's best layout flips between near-mirror arrangements on sub-percent geometry changes. A body with pinned centres keeps
    them: reserve reports the margin they hold, and stops if they do not fit even at the skin."""
    R = 110.0
    body = cylinder_body(R)
    r = reserve.search(body, MODULE, 5.0, (0.0, 0.0))
    p = reserve.pinned(body, MODULE, 5.0, r["centres_mm"], (0.0, 0.0))
    assert p["pinned"] and not p["none"] and p["centres_mm"] == r["centres_mm"]
    assert p["max_skin_margin_mm"] == r["max_skin_margin_mm"]                          # the same cells, the same 0.5 mm grid
    assert p["centroid_offset_from_trunk_axis_mm"] == pytest.approx(r["centroid_offset_from_trunk_axis_mm"], abs=1e-9)
    assert p["station_of_centre_mm"] == r["station_of_centre_mm"]
    mirrored = [[c[0], -c[1], c[2]] for c in r["centres_mm"]]                          # a mirror of a feasible layout in a symmetric body is feasible and kept as given
    assert reserve.pinned(body, MODULE, 5.0, mirrored, (0.0, 0.0))["centres_mm"] == mirrored
    close = [r["centres_mm"][0], r["centres_mm"][0], r["centres_mm"][1]]
    with pytest.raises(reserve.StopAndAsk):
        reserve.pinned(body, MODULE, 5.0, close, (0.0, 0.0))                           # closer than D + clearance
    with pytest.raises(reserve.StopAndAsk):
        reserve.pinned(body, MODULE, 5.0, [[c[0] + 60.0, c[1], c[2]] for c in r["centres_mm"]], (0.0, 0.0))   # outside the skin


def test_the_committed_result_uses_the_pinned_layouts_of_the_reservation_file():
    doc = reserve.load(REPO)
    pins = doc["spine_v2"]["pinned_centres_mm"]
    res = json.loads((REPO / "data/envelope/reservations_result.json").read_text())
    for b, cs in pins.items():
        s = res["bodies"][b]["search"]
        assert s["pinned"] and s["centres_mm"] == cs and s["max_skin_margin_mm"] >= 5.0
        assert "search_best" in res["bodies"][b]


MEMO_106_PINS = {   # memo 106: memo 104's search output, the layout every committed packaging result used; segment frame, before adr-0048
    "pelvis": [[-18.911303893389075, -0.3562431584425383, -57.0], [29.088696106610925, -84.35624315844254, -57.0], [29.088696106610925, 83.64375684155746, -57.0]],
    "thorax": [[-24.06130389338908, 2.930234301000013, -133.0], [11.93869610661092, -87.06976569899999, -133.0], [23.93869610661092, 86.93023430100001, -133.0]]}


def test_adr_0048_the_pins_are_memo_106s_layout_held_to_the_sculpt_and_keep_its_margins():
    """Memo 113b, record 0048 D1 (Joe's ruling of 2026-12-12: a frame correction, not a design change). The segment frame follows the model's joints, and the sculpt's
    trunk now sits 21 mm further back in it, so each pinned centre moves -21.0 mm in x and the modules keep their place in the body. Unmoved, the thorax layout
    overran the skin by 3.95 mm and the pelvis held 2.5 mm. Held to the sculpt they keep memo 106's margins, pelvis 17.0 and thorax 13.0 mm. No layout is searched or tuned:
    the reservation is a placeholder until the modules become Harmonia components."""
    from envelope import register
    pins = reserve.load(REPO)["spine_v2"]["pinned_centres_mm"]
    assert set(pins) == set(MEMO_106_PINS)
    for b, cs in MEMO_106_PINS.items():
        assert np.allclose(pins[b], [[x - register.HIP_AP_OFFSET_MM, y, z] for x, y, z in cs], rtol=0.0, atol=1e-9), b
    res = json.loads((REPO / "data/envelope/reservations_result.json").read_text())
    hjc_x = json.loads((REPO / "data/envelope/trunk_offsets.json").read_text())["model_hjc_x_mm"]
    for b, margin in (("pelvis", 17.0), ("thorax", 13.0)):
        assert res["bodies"][b]["frame_offset_mm"][0] == pytest.approx(-hjc_x, abs=1e-3), b       # built on the current model
        assert res["bodies"][b]["search"]["max_skin_margin_mm"] == margin, b


def test_the_committed_result_is_for_the_file_and_has_an_answer_per_candidate():
    res = json.loads((REPO / "data/envelope/reservations_result.json").read_text())
    assert res["module_check"]["within_2_percent"] and set(res["bodies"]) == {"abdomen", "pelvis", "thorax"}
    assert res["orientation_assumed"].startswith("vertical")
    for b, e in res["bodies"].items():
        assert "without_modules" in e
        if e["search"]["none"]:
            assert "with_modules" not in e and not (REPO / f"data/envelope/reserved/{b}.yaml").exists()
        else:
            doc = yaml.safe_load((REPO / f"data/envelope/reserved/{b}.yaml").read_text())
            assert len(doc["components"]) == 3 and registry.parse(doc, REPO, b).segment == b
            w = e["with_modules"]["at_required_margin"]
            assert w["free_volume_l"] < w["inner_volume_l"] and w["module_mass_kg"] == pytest.approx(4.2)
