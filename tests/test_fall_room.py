"""analysis/fall_room.py (fall inputs brief, T1): the room at each zone's contact and the lowest fitting first cap."""
import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pytest
import testkit  # test economy brief 1, T12: rebuild_or_attest and all_only

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("fall_room", ROOT / "analysis" / "fall_room.py")
fr = importlib.util.module_from_spec(SPEC)
sys.modules["fall_room"] = fr
SPEC.loader.exec_module(fr)

STROKES = {10: 113, 20: 57, 40: 29}


def test_lowest_cap_takes_the_lowest_force_whose_stroke_fits():
    assert fr.lowest_cap(113.0, STROKES) == 10
    assert fr.lowest_cap(112.9, STROKES) == 20
    assert fr.lowest_cap(57.0, STROKES) == 20
    assert fr.lowest_cap(29.0, STROKES) == 40
    assert fr.lowest_cap(28.9, STROKES) is None


def test_ray_hits_a_vertical_cylinder_at_its_near_face():
    cyl = {"cx": 0.0, "cy": -80.0, "r": 45.0, "s_top": 0.0, "s_bottom": 100.0, "clearance": 5.0}
    # along +y from the skin at y = -160, through the axis: the near face is at y = -125
    assert fr.ray_to_cylinder((0.0, -160.0), (0.0, 1.0), 50.0, cyl) == pytest.approx(35.0)
    # offset 27 of 45: half chord 36
    assert fr.ray_to_cylinder((27.0, -160.0), (0.0, 1.0), 50.0, cyl) == pytest.approx(160.0 - 80.0 - 36.0)


def test_ray_misses_a_cylinder_it_passes_beside_or_below():
    cyl = {"cx": 0.0, "cy": -80.0, "r": 45.0, "s_top": 0.0, "s_bottom": 100.0, "clearance": 5.0}
    assert fr.ray_to_cylinder((46.0, -160.0), (0.0, 1.0), 50.0, cyl) is None
    assert fr.ray_to_cylinder((0.0, -160.0), (0.0, 1.0), 106.0, cyl) is None


def test_the_clearance_extends_a_cylinder_axially():
    cyl = {"cx": 0.0, "cy": -80.0, "r": 45.0, "s_top": 0.0, "s_bottom": 100.0, "clearance": 5.0}
    assert fr.ray_to_cylinder((0.0, -160.0), (0.0, 1.0), 104.0, cyl) == pytest.approx(35.0)


def test_gap_is_the_room_beside_a_ray_that_misses():
    cyl = {"id": "m", "cx": 0.0, "cy": -80.0, "r": 45.0, "s_top": 0.0, "s_bottom": 100.0, "clearance": 5.0}
    assert fr.side_gap((60.0, -160.0), (0.0, 1.0), 50.0, [cyl]) == {"occupant": "m", "gap_mm": 10.0}
    assert fr.side_gap((0.0, -160.0), (0.0, 1.0), 50.0, [cyl]) is None
    assert fr.side_gap((60.0, -160.0), (0.0, 1.0), 200.0, [cyl]) is None


def test_a_file_from_another_mesh_is_reported_and_not_used():
    assert fr.usable({"mesh_file": fr.BASELINE_MESH}) is True
    assert fr.usable({"mesh_file": "data/makehuman/freyja-body-v2.obj"}) is False
    assert fr.usable({}) is False


def test_a_ledger_built_from_another_mesh_stops_the_room(tmp_path):
    (tmp_path / "pelvis.yaml").write_text("mesh_file: data/makehuman/freyja-body-v2.obj\ninputs_sha256_12: abc\n", encoding="utf-8")
    (tmp_path / "pelvis_sections.csv").write_text("# banner\ns_mm,hw_right_mm\n0.0,100.0\n", encoding="utf-8")
    with pytest.raises(fr.NotBaseline):
        fr.Ledger(tmp_path, "pelvis")


def _two_lobes(r_left=62.0, r_right=60.0, cy=60.0):
    """A synthetic body of two overlapping vertical cylinders, one each side of the midline (memo 97 finding 2: the pelvis section's two
    near-equal inscribed circles, one per buttock). The left lobe is the larger, so the whole section's Chebyshev centre lies in the left half."""
    h = 2.0
    o = np.array([-100.0, -150.0, -30.0])
    n = (100, 150, 20)
    c = [o[i] + h * (np.arange(n[i]) + 0.5) for i in range(3)]
    X, Y, _ = np.meshgrid(*c, indexing="ij")
    sd = np.maximum(r_left - np.hypot(X, Y - cy), r_right - np.hypot(X, Y + cy))
    return fr.field.Segment(o=o, h=h, sd=sd, region=np.ones(n, bool), length=20.0, z_top=0.0, zweight=np.ones(n[2]), meta={})


def test_memo97_f2_a_two_lobed_section_gives_a_right_half_ray_origin():
    """Joe's ruling on memo 97 finding 2 (2026-12-08): the posterior ray starts at the Chebyshev centre of the section's right half (y < 0), and
    its depth is the skin distance along -x from there, even when the whole section's centre falls in the left half."""
    seg = _two_lobes()
    whole = seg.section(10.0).chebyshev(0.0)
    assert whole[1] > 0.0                                   # the premise: the whole section's centre is in the left lobe
    cx, cy, depth, cov = fr.right_half_ray(seg, 10.0)
    assert cy < 0.0
    assert cy == pytest.approx(-60.0, abs=2.0) and cx == pytest.approx(0.0, abs=2.0)
    assert depth == pytest.approx(60.0 + cx, abs=1.0)      # the right lobe's skin along -x from the origin


def test_strokes_are_read_from_the_decision_records():
    s = fr.read_strokes(ROOT)
    assert s["hip"] == {10: 113, 20: 57, 40: 29}
    assert s["knee"] == {10: 55, 20: 28, 40: 14}
    assert s["hand_arm"] == {10: 90, 20: 45, 40: 23}


def test_claims_are_read_from_the_decision_record():
    c = fr.read_claims(ROOT)
    assert c["hip"]["kg_per_unit_now"] == 0.40 and c["hip"]["units"] == 2
    assert c["shoulder"]["element_kg"][20] == 0.117
    assert fr.released_kg(c["hip"], 20) == pytest.approx(0.30)
    assert fr.released_kg(c["shoulder"], 40) == pytest.approx(0.0)
    assert fr.released_kg(c["buttock"], None) is None


@pytest.fixture(scope="module")
def outputs():
    """The output the tests read (test economy brief 1, T12): the committed file when its attestation holds, which is then what a build on
    these inputs writes; otherwise one build, which the helper asserts equal to the committed file. Under `fy test --all` always a build."""
    built = []
    testkit.rebuild_or_attest(ROOT / fr.OUT, lambda: built.append(fr.render(fr.build(ROOT))) or built[0])
    return (built[0] if built else (ROOT / fr.OUT).read_text(encoding="utf-8"),)


@testkit.all_only()
def test_g3_two_runs_are_byte_identical(outputs):
    assert outputs[0] == fr.render(fr.build(ROOT))  # under --all, outputs[0] is itself a build: two builds


def test_g3_the_committed_output_is_a_fresh_build_within_float_noise(outputs):
    diffs = testkit.differences_from_committed(ROOT / fr.OUT, outputs[0])  # the committed file may come from the other OS: float noise (memo 116)
    assert not diffs, diffs[:5]


def test_g3_the_script_refuses_any_argument():
    r = subprocess.run([sys.executable, str(ROOT / "analysis" / "fall_room.py"), "--out", "x"], capture_output=True, cwd=ROOT)
    assert r.returncode == 2


def test_g3_the_output_records_its_arguments_and_no_path_of_this_machine(outputs):
    assert json.loads(outputs[0])["arguments"] == {}
    assert str(ROOT).replace("\\", "/") not in outputs[0].replace("\\\\", "/")


def test_g1_every_room_number_names_its_file_mesh_hash_and_shell(outputs):
    d = json.loads(outputs[0])
    for name, z in d["zones"].items():
        for src in z.get("sources", []):
            assert src["mesh_file"] == fr.BASELINE_MESH, name
            assert len(src["inputs_sha256_12"]) == 12, name
            assert src["file"] and src["column"] and 0.0 <= src["cover_mm"] <= 25.0, name


def test_g4_every_zone_has_an_outcome(outputs):
    d = json.loads(outputs[0])
    assert set(d["zones"]) == {"hip", "shoulder", "buttock", "back", "knee", "hand_arm"}
    for name, z in d["zones"].items():
        assert z["outcome"] in ("answered", "cannot be answered"), name
        if z["outcome"] == "answered":
            assert "reading_a" in z and "reading_b" in z, name
            assert set(z["station"]) >= {"vertex", "segment", "section_station_mm", "frame", "point_mm"}, name
        else:
            assert z["reason"], name


@pytest.mark.parametrize("zone", ["buttock", "back"])
def test_memo97_f2_the_posterior_ray_starts_in_the_right_half(outputs, zone):
    """On the real build, the buttock's and the back's ray origins lie in the right half (y < 0), and the origin and depth name the body's cache
    file and the station as their source, not the ledger's cheb_cx_mm, cheb_cy_mm and r_post_mm."""
    z = json.loads(outputs[0])["zones"][zone]
    assert z["ray_origin_mm"][1] < 0.0
    cols = {s["column"] for s in z["sources"]}
    assert not cols & {"cheb_cx_mm", "cheb_cy_mm", "r_post_mm"}
    cache = [s for s in z["sources"] if s["file"].startswith("data/envelope/cache/")]
    assert len(cache) == 2 and all(s["station_mm"] == z["station"]["section_station_mm"] for s in cache)
    assert "hw_post_mm" in cols                             # the midline variant stays on the ledger


def test_memo115_the_spine_the_fall_room_reads_is_the_fitted_column(outputs):
    """memo 115: the pinned modules and the corridor are gone; the thorax's occupants are the spine column's levels (`fy envelope column`)."""
    assert fr.REGISTRIES == ("data/envelope/reserved/thorax.yaml",)
    cyl = fr.cylinders(ROOT / fr.REGISTRIES[0], 40.0, 329.0, "thorax")
    assert cyl and all(c["id"].startswith("part.spine.") and c["id"] not in ("part.spine.m1", "part.spine.m2", "part.spine.m3", "part.spine.corridor") for c in cyl)
    d = json.loads(outputs[0])
    assert "registry_ties" not in d
    text = json.dumps(d)
    assert "corridor/thorax.yaml" not in text and "spine modules" not in text


# ---- G5 (shoulder fall arc brief, T1): memo 59's two "mesh SJC x" rows take the SJC from shoulder-room R1's chain -------------------------------

PRE_FIX = ROOT / "tests" / "fixtures" / "falls" / "room_pre_t1.json"   # data/falls/room.json as committed at 8b822f7, before T1
MEMO68_SJC_X_LEDGER_MM = -17.13                                       # memo 172b: the ball of the bones; before it -26.11, memo 68 finding 3: R1's SJC x in the thorax ledger frame, on the k of the abdomen tilt 3.4 with the hip line 21 mm ahead (memo 68 printed -5.12;
#                                                                       -5.07 on the k of adr-0040 D6, memo 96; -5.09 at the abdomen tilt 11.9, memo 104b; memo 113b: -21.0 from adr-0048 D1, the ledger
#                                                                       frame's origin is the model's hip line and the sculpt's thorax sits 21 mm further back in it, and -0.02 from k)
SJC_X_TOL_MM = 0.01                                                   # G5
MESH_ROWS = "mesh SJC x"


def _strip_rows(d):
    """The output without its banner keys and without the two rows T1 changes."""
    d = json.loads(json.dumps(d))
    for k in ("generated_by", "inputs"):
        d.pop(k, None)
    sh = d["zones"]["shoulder"]
    sh["variants"] = [v for v in sh["variants"] if MESH_ROWS not in v["label"]]
    return d


def test_g5_the_sjc_x_comes_from_the_shoulder_room_chain_by_import():
    src = (ROOT / "analysis" / "fall_room.py").read_text(encoding="utf-8")
    assert "def conformed_sjc" not in src                      # shared through an import, not a copy
    assert fr.conformed_sjc.__module__ == "shoulder_room"
    assert fr.envelope_sjc_x_ledger_mm(ROOT) == pytest.approx(MEMO68_SJC_X_LEDGER_MM, abs=SJC_X_TOL_MM)


def test_g5_the_two_mesh_sjc_rows_are_at_r1s_x(outputs):
    rows = [v for v in json.loads(outputs[0])["zones"]["shoulder"]["variants"] if MESH_ROWS in v["label"]]
    assert len(rows) == 1                                     # memo 115: one spine state (the column), was two (modules in the thorax, corridor only)
    for v in rows:
        assert f"({MEMO68_SJC_X_LEDGER_MM:.2f} mm)" in v["label"], v["label"]


def test_g5_every_other_value_is_unchanged(outputs):
    before = json.loads(PRE_FIX.read_text(encoding="utf-8"))
    assert len([v for v in before["zones"]["shoulder"]["variants"] if MESH_ROWS in v["label"]]) == 1    # memo 115: the fixture follows the column
    assert _strip_rows(json.loads(outputs[0])) == _strip_rows(before)
