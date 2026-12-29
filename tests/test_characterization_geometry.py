"""
The characterization geometry (docs/briefs/ariadne/upper-arm-characterization-brief.md, T6; gates G-G1 to G-G7) on the real repository: tools/characterization
reads every value through tools/thread's address resolution and computes the frames, bars, tilt bound, interface sections with ray labels, the room at
the elbow node, the ROM and the volume.

    python -m pytest tests/test_characterization_geometry.py
"""
import csv
import math
import sys
from pathlib import Path

import numpy as np
import pytest
import yaml

REPO = Path(__file__).resolve().parents[1]
for _p in (str(REPO / "tools"),):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from characterization import cli, geometry  # noqa: E402
from characterization.reader import CharacterizationError, Reader  # noqa: E402
from envelope import registry  # noqa: E402

LEDGER = REPO / "data" / "envelope" / "upper_arm_R.yaml"
CSV = REPO / "data" / "envelope" / "upper_arm_R_sections.csv"
SNAP = {r["placeholder"]: r["value"] for r in csv.DictReader(open(REPO / "params" / "snapshot.csv", encoding="utf-8"))}
L_MM = 1000 * float(SNAP["upper_arm_right_length"])


@pytest.fixture(scope="module")
def run():
    rd = Reader(REPO)
    g = geometry.geometry(rd, "upper_arm")
    g["consumes"] = rd.consumes
    return g


def csv_rows():
    return {r["s_mm"]: r for r in csv.DictReader(l for l in open(CSV, encoding="utf-8") if not l.startswith("#"))}


# ---- the label and bracket rules ---------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, label", [("34.3", "skin"), ("45.68", "skin"), ("3.0", "cut_plane"), ("0.0", "cut_plane"), ("45.75", "cut_plane"),
                                         ("4.75", "cut_plane"), ("30.01", "skin"), ("0.01", "skin")])
def test_a_ray_is_skin_only_when_its_value_cannot_be_a_step_multiple(text, label):
    assert geometry.ray_label(text) == label


def _row(s, area, cx="1.0"):
    return {"s_mm": s, "area_mm2": area, "cheb_cx_mm": cx}


def test_an_empty_end_section_is_skipped_and_an_interior_one_is_kept():
    """memo 96c: the ledger rebuilt at k 1.054395 has an empty top row (station 0: area 0, no Chebyshev centre, nan rays). An end row of zero area holds
    no section and is skipped, at either end; an empty row between two sections is kept, so its nan still stops the run."""
    rows = [_row("0.0", "0.0", "nan"), _row("10.0", "5.0"), _row("20.0", "0.0", "nan"), _row("30.0", "4.0"), _row("40.0", "0.0", "nan")]
    kept, skipped = geometry.strip_empty_ends(rows)
    assert [r["s_mm"] for r in kept] == ["10.0", "20.0", "30.0"] and skipped == [0.0, 40.0]
    assert geometry.strip_empty_ends(rows[1:4]) == (rows[1:4], [])
    with pytest.raises(CharacterizationError, match="every section"):
        geometry.strip_empty_ends([_row("0.0", "0.0", "nan")])


def test_to_cad_is_the_transpose_of_isb_to_segment():
    P = np.array([[1.0, 2.0, 3.0], [-4.0, 5.0, -6.0]])
    assert np.allclose(registry.isb_to_segment(geometry.to_cad(P)), P) and np.allclose(geometry.to_cad(registry.isb_to_segment(P)), P)
    assert np.allclose(geometry.to_cad([[0, 1, 0]]), [[0, 0, -1]])  # the ledger's left is the CAD frame's -z (medial for the right arm)
    assert np.allclose(geometry.to_cad([[0, 0, 1]]), [[0, 1, 0]])   # up is proximal


# ---- G-G1 provenance ---------------------------------------------------------------------------------------------------------------------

def test_gg1_both_ledgers_name_the_v3_mesh(run):
    prov = run["report"]["provenance"]
    assert set(prov) == {"upper_arm_R", "forearm_R"}
    assert all(v["mesh_file"] == "data/makehuman/freyja-body-v4.obj" for v in prov.values())
    assert all(len(v["inputs_sha256_12"]) == 12 for v in prov.values())


# ---- G-G2 frames -------------------------------------------------------------------------------------------------------------------------

def test_gg2_frames(run):
    fc = run["report"]["frame_checks"]
    assert fc["orthonormal_error"] <= 1e-9 and abs(fc["determinant"] - 1.0) <= 1e-9 and fc["axes_shared"]
    assert abs(fc["distal_distance_mm"] - L_MM) <= 0.1
    assert fc["distal_direction"] == [0.0, -1.0, 0.0]
    assert abs(fc["ledger_length_less_joint_station_mm"] - L_MM) <= 0.1
    assert abs(fc["ledger_mesh_length_mm"] / L_MM - 1.0) <= 6e-3         # the sculpt's arm is 1.0055 short of the sheet at k 1.054395 (adr-0042 Amendments, 2026-12-08)
    ifs = run["part"]["interfaces"]
    assert ifs["shoulder"]["frame"]["axes"] == ifs["elbow"]["frame"]["axes"] == [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]
    assert run["part"]["frame"]["origin"] == "shoulder" and ifs["shoulder"]["frame"]["origin"]["mm"] == [0.0, 0.0, 0.0]


# ---- G-G3 bars -------------------------------------------------------------------------------------------------------------------------

def test_gg3_bars_and_the_tilt_bound(run):
    a = run["part"]["anchors"]
    assert a["elbow"]["position"]["bar"]["value_mm"] == 7 and a["elbow"]["position"]["bar"]["direction"] == "anteroposterior"
    assert a["wrist"]["position"]["bar"]["value_mm"] == 5
    assert a["shoulder"]["position"]["bar"]["value_mm"] == "unstated"
    t = run["part"]["axis_tilt_bound"]["value_deg"]
    assert abs(t - math.degrees(math.atan(7 / L_MM))) < 1e-6 and abs(t - 1.485) <= 0.005                                         # 1.57 on the 255.4 mm arm


def test_the_wrist_is_the_two_sheet_lengths_below_the_shoulder_at_the_zero_pose(run):
    w = run["part"]["anchors"]["wrist"]["position"]["mm"]
    assert np.allclose(w, [0, -(L_MM + 1000 * float(SNAP["forearm_right_length"])), 0], atol=1e-6)


# ---- G-G4 interface sections -----------------------------------------------------------------------------------------------------------

def test_gg4_each_interface_carries_its_two_bracketing_rows_uninterpolated(run):
    ifs, rows = run["part"]["interfaces"], csv_rows()
    sh, el = ifs["shoulder"], ifs["elbow"]
    # the ledger rebuilt at k 1.054395 (memo 96; memo 96c): the joint station 36 -> 38 mm and the last row 291.2 -> 294.2; at k 1.052736 (memo 104b) 38 -> 36 and 294.2 -> 291.8;
    # the top authored at 38 mm (memo 106): 38 and 293.8 at k 1.052736
    assert sh["joint_station_mm"] == yaml.safe_load(LEDGER.read_text(encoding="utf-8"))["stations"]["joint_station_mm"] == 38.0
    assert [x["station_mm"] for x in sh["sections"]] == [30.0, 40.0]
    assert [x["offset_from_joint_mm"] for x in sh["sections"]] == [8.0, -2.0]                # [6.0, -4.0] at memo 104b's 36 mm top
    assert [x["station_mm"] for x in el["sections"]] == [300.0, 308.0]                        # memo 172b, the 270 mm arm; [290.0, 294.2] at k 1.054395; [290.0, 291.8] at memo 104b's 36 mm top; [290.0, 293.8] at memo 106 (k 1.052736); 293.4 at k 1.051120 (memo 113b)
    assert abs(el["joint_station_mm"] - (38.0 + L_MM)) < 1e-6                                 # 36.0 + L at memo 104b's top
    for i in (sh, el):
        for x in i["sections"]:
            r = rows[f"{x['station_mm']:.1f}"]
            assert {**x["values"], **{k: v["mm"] for k, v in x["rays"].items()}} == {k: float(v) for k, v in r.items() if k != "s_mm"}  # unchanged in value


# memo 106 finding 6's strict xfail (station 40's lateral skin distance exactly 34.00 mm, a 0.25 mm step multiple) removed at memo 113b: its stated removal condition,
# "a rebuild moves it off the step", is met by the rebuild at k 1.051120 (34.21 mm)
def test_gg4_every_ray_is_labelled_and_the_shoulder_s_first_lateral_skin_ray_is_station_40(run):
    sh = run["part"]["interfaces"]["shoulder"]["sections"]
    for i in run["part"]["interfaces"].values():
        for x in i["sections"]:
            assert len(x["rays"]) == 16 and all(v["label"] in ("skin", "cut_plane") for v in x["rays"].values())
    first = next(r for r in run["part"]["volume"]["stations"] if r["rays"]["hw_lat_mm"]["label"] == "skin")
    assert first["station_mm"] == 40.0 and sh[1]["rays"]["hw_lat_mm"] == {"mm": 39.98, "label": "skin"}     # memo 172b (the joint 24 mm further in, the arm 5 mm thicker); 33.97 printed (memo 104b); 34.21 at k 1.051120 (memo 113b); 34.3 before the k 1.054395 rebuild (memo 96c); 33.78 before memo 104b's
    assert abs(first["rays"]["hw_lat_mm"]["mm"] - 39.98) <= 0.01


def test_no_ray_labelled_skin_is_a_step_multiple(run):
    """The rule's one-sidedness: a cut-plane ray (field.py:271-272 returns a step multiple) is never labelled skin."""
    for r in run["part"]["volume"]["stations"]:
        for v in r["rays"].values():
            if v["label"] == "skin":
                assert abs(v["mm"] * 4 - round(v["mm"] * 4)) > 1e-9


# ---- G-G5 elbow room ---------------------------------------------------------------------------------------------------------------------

def test_gg5_the_room_around_the_elbow_node(run):
    d = run["report"]["distal_room"]
    assert d["station_mm"] == 290.0                                                      # memo 172b, the 270 mm arm; 270.0 on the ledger at k 1.054395 (last row 294.2; memo 104b: 291.8); 260.0 at memo 106 (row 270's hw_lat exactly 32.25, a step multiple); 270.0 at k 1.051120 (memo 113b)
    assert len(d["r_mm"]) == 8 and all(v > 0 for v in d["r_mm"].values())
    assert len(d["hw_mm"]) == 8 and all(v > 0 for v in d["hw_mm"].values())
    rows = csv_rows()
    assert all(not all(geometry.ray_label(rows[s][k]) == "skin" for k in rows[s] if k.startswith(("hw_", "r_"))) for s in ("300.0", "308.0"))   # memo 172b; "280.0", "290.0" and "293.4" on the 255.4 mm arm; "294.2" at k 1.054395, "291.8" at memo 104b's 36 mm top (memo 106), "293.8" at memo 106, "293.4" at k 1.051120 (memo 113b)


# ---- G-G6 ROM ----------------------------------------------------------------------------------------------------------------------------

def test_gg6_rom(run):
    rom = run["part"]["rom"]
    assert rom["anatomical"]["min_deg"] == -float(SNAP["elbow_extension"]) and rom["anatomical"]["max_deg"] == float(SNAP["elbow_flexion"])
    assert rom["mechanism"]["min_deg"] == -float(SNAP["elbow_extension"]) and rom["mechanism"]["max_deg"] == 157.0
    assert rom["sign"].startswith("flexion positive, extension negative")
    assert rom["loaded_arc"] == {"min_deg": None, "max_deg": None, "basis": rom["loaded_arc"]["basis"], "source_needed": True}


# ---- G-G7 volume -------------------------------------------------------------------------------------------------------------------------

def test_gg7_volume_is_read_not_recomputed(run):
    v = run["part"]["volume"]
    led = yaml.safe_load(LEDGER.read_text(encoding="utf-8"))
    assert v["shell_mm"] == 5.0 and v["inner_volume_l"] == led["inner_volume_l"]["cover"]
    rows = csv_rows()
    assert run["report"]["empty_end_rows_mm"] == [0.0]                                   # the empty top row of a 38 mm top (memo 96c; memo 106); none at memo 104b's 36 mm top
    assert [r["station_mm"] for r in v["stations"]] == [float(s) for s in rows if float(s) not in run["report"]["empty_end_rows_mm"]]
    for r in v["stations"]:
        assert r["y_mm"] == pytest.approx(38.0 - r["station_mm"], abs=1e-9)     # 36.0 - station at memo 104b's top (memo 106)


# ---- addresses, the schema fragment, the CLI ----------------------------------------------------------------------------------------------

def test_everything_is_read_by_address_and_nothing_under_catalog(run):
    c = run["consumes"]
    assert "data/envelope/upper_arm_R_sections.csv#" in c and "snapshot#/upper_arm_right_length" in c
    assert "data/envelope/upper_arm_R.yaml#/inner_volume_l/cover" in c and any(a.startswith("data/characterization/inputs/upper_arm.yaml#") for a in c)
    assert not any(a.startswith("catalog/") for a in c)


def test_the_parts_validate_against_the_schema(run):
    import json
    import jsonschema
    schema = json.loads((REPO / "docs" / "schemas" / "segment-characterization-1.schema.json").read_text(encoding="utf-8"))
    defs = schema["$defs"]
    for key in ("frame", "anchors", "axis_tilt_bound", "interfaces", "volume"):
        sub = {**schema["properties"][key], "$defs": defs}
        assert list(jsonschema.Draft202012Validator(sub).iter_errors(json.loads(json.dumps(run["part"][key])))) == [], key
    rom = schema["properties"]["rom"]["properties"]
    assert set(rom) == set(run["part"]["rom"])
    for k, s in rom.items():
        assert list(jsonschema.Draft202012Validator({**s, "$defs": defs}).iter_errors(run["part"]["rom"][k])) == [], k


def test_a_missing_input_fails_naming_the_address(tmp_path):
    import shutil
    from thread import build
    root = tmp_path / "r"
    for d in ("thread", "params", "sim/models", "decisions", "checks", "data/envelope", "data/characterization", "data/drives", "docs/schemas", "requirements", "cad/sidecars", "roadmap"):
        if (REPO / d).is_dir():
            shutil.copytree(REPO / d, root / d, ignore=shutil.ignore_patterns("cache", "*.png", "*.npz"))
    p = root / "data" / "characterization" / "inputs" / "upper_arm.yaml"
    doc = yaml.safe_load(p.read_text(encoding="utf-8"))
    del doc["shell"]
    p.write_text(yaml.safe_dump(doc), encoding="utf-8")
    with pytest.raises(CharacterizationError, match=r"inputs/upper_arm\.yaml#/shell"):
        geometry.geometry(Reader(root, build.build_root(root)), "upper_arm")


CLEARANCE = "data/characterization/upper_arm_flexion_clearance.json"


def test_the_flexion_clearance_is_m1_read_by_address(run):
    """Amendment 1, T7c: rom.flexion_clearance is M1 of the committed clearance file (rows, first contact, zone height), with M2's skin values at the same angles."""
    import json
    d = json.loads((REPO / CLEARANCE).read_text(encoding="utf-8"))
    fc = run["part"]["rom"]["flexion_clearance"]
    assert fc["source"] == f"{CLEARANCE}#/hardware_clearance"
    assert fc["inner_first_contact_deg"] == d["hardware_clearance"]["first_contact_deg"]
    assert fc["zone_h_mm"] == d["hardware_clearance"]["zone_h_mm"] == 25.0
    skin = {r["angle_deg"]: r["skin_interpenetration_mm"] for r in d["skin"]["rows"]}
    assert fc["rows"] == [{"angle_deg": r["angle_deg"], "inner_separation_mm": r["inner_separation_mm"], "skin_interpenetration_mm": skin[r["angle_deg"]]}
                          for r in d["hardware_clearance"]["rows"]]
    for p in ("/hardware_clearance/rows", "/hardware_clearance/first_contact_deg", "/hardware_clearance/zone_h_mm", "/skin/rows"):
        assert f"{CLEARANCE}#{p}" in run["consumes"]
    assert not any(a.startswith(f"{CLEARANCE}#/no_exclusion") or a.startswith(f"{CLEARANCE}#/sensitivity") for a in run["consumes"])


def test_the_dry_run_prints_a_summary_and_writes_nothing(capsys):
    lines = []
    assert cli.main(["upper_arm", "--dry-run"], default_root=REPO, say=lines.append) == 0
    text = "\n".join(lines)
    assert "seg.upper_arm" in text and "unstated" in text and "1.1246" in text and "station 38.0" in text     # station 36.0 at memo 104b's top (memo 106); volume 0.8351 l at memo 106, 0.8346 at k 1.051120 (memo 113b)
    assert "flexion clearance" in text and "first contact 72" in text and "zones 25 mm" in text
    assert len(lines) < 40 and all(len(ln) < 400 for ln in lines)          # the loads joined the summary at T11; writing is tested in test_characterization_file
