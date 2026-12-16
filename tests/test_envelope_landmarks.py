"""Volume-extractor brief 1, Phase A: landmarks.json schema, OBJ reading, topology check, frame map."""
import json
import sys
from pathlib import Path

import numpy as np
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))

from envelope import landmarks, meshio  # noqa: E402

OBJ = REPO / "data" / "makehuman" / "freyja-body-v1.obj"
REF = OBJ     # base.obj was a placeholder name: the exported body is its own topology reference (Joe, memo 27 follow-up)


def good():
    return {"schema": "landmarks/1", "topology": 13380,
            "landmarks": {n: {"vertex": i} for i, n in enumerate(landmarks.REQUIRED)}}


def test_required_names_are_the_trial_checklist():
    assert landmarks.REQUIRED == ("ASIS_R", "ASIS_L", "SACRAL_MID", "EPI_MED_R", "EPI_LAT_R")


def test_good_file_validates():
    assert landmarks.validate(good()) == []


@pytest.mark.parametrize("mutate,word", [
    (lambda d: d.update(topology=13381), "topology"),
    (lambda d: d.update(schema="x"), "schema"),
    (lambda d: d["landmarks"].pop("ASIS_L"), "ASIS_L"),
    (lambda d: d["landmarks"]["ASIS_L"].update(vertex=13380), "ASIS_L"),
    (lambda d: d["landmarks"]["ASIS_L"].update(vertex=-1), "ASIS_L"),
    (lambda d: d["landmarks"]["ASIS_L"].update(vertex=1.5), "ASIS_L"),
    (lambda d: d["landmarks"]["ASIS_L"].update(vertex=True), "ASIS_L"),
    (lambda d: d.pop("landmarks"), "landmarks"),
])
def test_bad_files_are_rejected(mutate, word):
    d = good()
    mutate(d)
    problems = landmarks.validate(d)
    assert problems and any(word in p for p in problems)


def test_committed_landmarks_file_validates_when_present():
    p = REPO / "data" / "makehuman" / "landmarks.json"
    if not p.exists():
        pytest.skip("no picks committed yet")
    assert landmarks.validate(json.loads(p.read_text())) == []


def test_obj_has_13380_body_vertices_and_the_reference_topology():
    v, polys = meshio.read_obj(OBJ)
    assert v.shape == (13380, 3)
    assert max(max(p) for p in polys) < 13380
    assert meshio.topology_difference(OBJ, REF) is None


def test_topology_difference_names_the_first_difference(tmp_path):
    lines = OBJ.read_text().splitlines()
    k = next(i for i, l in enumerate(lines) if l.startswith("f "))
    parts = lines[k].split()
    parts[1], parts[2] = parts[2], parts[1]
    lines[k] = " ".join(parts)
    bad = tmp_path / "bad.obj"
    bad.write_text("\n".join(lines) + "\n")
    d = meshio.topology_difference(bad, REF)
    assert d is not None and "face 0" in d


def test_vertex_count_mismatch_is_reported(tmp_path):
    bad = tmp_path / "short.obj"
    bad.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    assert "vertices" in meshio.topology_difference(bad, REF)


def test_frame_map_is_a_proper_rotation_and_sends_mh_axes_to_the_sheet_frame():
    R = meshio.MH_TO_SHEET
    assert np.isclose(np.linalg.det(R), 1.0)
    assert np.allclose(R @ R.T, np.eye(3))
    # MakeHuman (x left, y up, z anterior) -> sheet (x anterior, y left, z up)
    assert np.allclose(R @ [0, 0, 1], [1, 0, 0])
    assert np.allclose(R @ [1, 0, 0], [0, 1, 0])
    assert np.allclose(R @ [0, 1, 0], [0, 0, 1])


def test_to_sheet_mm_converts_decimeters():
    out = meshio.to_sheet_mm(np.array([[0.1, 0.2, 0.3]]))   # dm, MH axes
    assert np.allclose(out, [[30.0, 10.0, 20.0]])


def test_topology_against_a_reference_that_carries_helper_geometry(tmp_path):
    """MakeHuman's base.obj has helper vertices and faces after the body's 13,380; only the body faces are compared, in order and by index."""
    text = OBJ.read_text()
    ref = tmp_path / "base.obj"
    ref.write_text(text + "v 0 0 0\nv 1 0 0\nv 0 1 0\nf 13381 13382 13383\n")
    assert meshio.topology_difference(OBJ, ref) is None
    lines = text.splitlines()
    k = next(i for i, l in enumerate(lines) if l.startswith("f "))
    p = lines[k].split()
    p[2], p[3] = p[3], p[2]
    lines[k] = " ".join(p)
    ref.write_text("\n".join(lines) + "\nv 0 0 0\nf 13381 13381 13381\n")
    d = meshio.topology_difference(OBJ, ref)
    assert d is not None and d.startswith("face 0")


def test_topology_reference_with_too_few_vertices_is_reported(tmp_path):
    ref = tmp_path / "small.obj"
    ref.write_text("v 0 0 0\nv 1 0 0\nv 0 1 0\nf 1 2 3\n")
    assert "fewer than" in meshio.topology_difference(OBJ, ref)


# ---- workbench brief 1, T10: `fy envelope landmarks [--write]` reads landmarks/1 from stdin, validates it, and writes it with --write ----

def _landmarks(root, argv, stdin_text, monkeypatch, capsys):
    import io
    from envelope import cli
    monkeypatch.setattr(sys, "stdin", io.StringIO(stdin_text))
    code = cli.main(["landmarks", *argv], default_root=root)
    out = capsys.readouterr()
    return code, out.out + out.err


def test_t10_write_puts_a_valid_document_at_the_one_home(tmp_path, monkeypatch, capsys):
    doc = good()
    code, text = _landmarks(tmp_path, ["--write"], json.dumps(doc), monkeypatch, capsys)
    p = tmp_path / "data" / "makehuman" / "landmarks.json"
    assert code == 0 and "data/makehuman/landmarks.json" in text, text
    assert p.read_text(encoding="utf-8") == json.dumps(doc, indent=2) + "\n"  # the picker's own export format
    assert landmarks.validate(json.loads(p.read_text(encoding="utf-8"))) == []


def test_t10_without_write_it_validates_and_writes_nothing(tmp_path, monkeypatch, capsys):
    code, text = _landmarks(tmp_path, [], json.dumps(good()), monkeypatch, capsys)
    assert code == 0 and "--write" in text
    assert not (tmp_path / "data").exists()


@pytest.mark.parametrize("why,text", [  # G-B8: three bad files, and two that are not landmarks documents at all
    ("another schema", json.dumps({**good(), "schema": "landmarks/2"})),
    ("another topology", json.dumps({**good(), "topology": 13381})),
    ("a vertex off the body", json.dumps({**good(), "landmarks": {**good()["landmarks"], "ASIS_R": {"vertex": 13380}}})),
    ("not JSON", "{schema: landmarks/1"),
    ("a list", "[]"),
])
def test_t10_g_b8_write_refuses_anything_not_landmarks_1_on_the_13380_vertex_topology(tmp_path, monkeypatch, capsys, why, text):
    p = tmp_path / "data" / "makehuman" / "landmarks.json"
    p.parent.mkdir(parents=True)
    p.write_text("the picks before\n", encoding="utf-8")
    code, out = _landmarks(tmp_path, ["--write"], text, monkeypatch, capsys)
    assert code == 1 and "refused" in out, (why, out)
    assert p.read_text(encoding="utf-8") == "the picks before\n", why  # untouched
