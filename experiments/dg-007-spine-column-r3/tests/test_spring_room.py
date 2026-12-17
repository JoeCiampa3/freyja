"""dg-007 spring room: rerun the core on two levels and check the committed JSON's headline numbers and gates (offline)."""
import json
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
SCRIPTS = G / "package" / "scripts"
DATA = G / "package" / "data"
MESH = G / "inputs" / "meshes"


def _load():
    return json.loads((DATA / "spring_room.json").read_text(encoding="utf-8"))


def test_catalogue_rows_and_tags():
    cat = json.loads((DATA / "spring_catalogue.json").read_text(encoding="utf-8"))
    rows = cat["rows"]
    assert len(rows) == cat["n_rows"] >= 40
    assert {r["type"] for r in rows} == {"die", "disc"}
    assert all(r["tag"] in ("primary", "fetch-summary", "unsourced") for r in rows)
    for r in rows:  # internal consistency of the transcription: load at max = rate x max deflection within 3 %
        if r["type"] == "die":
            assert abs(r["rate_n_mm"] * r["max_defl_mm"] / r["max_load_n"] - 1) < 0.03, r["id"]
            assert r["life_defl_mm"] < r["max_defl_mm"]


def test_committed_headline():
    res = _load()
    assert [l["level"] for l in res["levels"]] == ["T9/10", "T10/11", "T11/12", "T12/L1", "L1/2", "L2/3", "L3/4", "L4/5", "L5/S1"]
    s = res["summary_by_t_full"]["1200"]
    assert s["levels_fe_fit"] == ["T9/10", "T10/11", "T11/12"]
    assert res["largest_t_full_all_levels_fit"] is None
    assert res["gates"]["G4_fit_at_1200"] is False
    # the midline between the spinous processes has no room for a 20 mm long cartridge at any level (d < 4 mm)
    assert max(l["sites"]["midline"]["d_max_for_len"]["20"] for l in res["levels"]) < 4.0
    # gates are computed: G4 at 1200 equals the summary flag
    assert res["gates"]["G4_fit_at_1200"] == s["all_levels_both_axes"]


@pytest.mark.skipif(not (MESH / "freyja-ribcage-spine.obj").exists(), reason="G/inputs/meshes absent")
def test_rerun_two_levels(tmp_path):
    sys.path.insert(0, str(SCRIPTS))
    import spring_room  # noqa: E402
    out = tmp_path / "sr.json"
    spring_room.main(["--levels", "T10/11,L4/5", "--no-figures", "--out", str(out)])
    new = {l["level"]: l for l in json.loads(out.read_text(encoding="utf-8"))["levels"]}
    old = {l["level"]: l for l in _load()["levels"]}
    for name in ("T10/11", "L4/5"):
        for site in ("gutter_left", "transverse_left", "midline_hollowed"):
            a, b = new[name]["sites"][site], old[name]["sites"][site]
            assert a["d_max_for_len"] == b["d_max_for_len"]
            assert a["travel_flex_mm"] == b["travel_flex_mm"]
