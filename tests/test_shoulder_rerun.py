"""The shoulder rerun brief (docs/briefs/ariadne/shoulder-rerun-brief.md), Group A: T0 here; G-A1 to G-A6 in the sections below as they are written."""
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "analysis"))


# ---- T0 -----------------------------------------------------------------------------------------------------------------------------------------

def _packaging_yaw():
    return yaml.safe_load((ROOT / "data/shoulder/inputs/packaging.yaml").read_text(encoding="utf-8"))["yaw"]


def test_t0_the_yaw_entries_cite_memo_81_and_adr_0025s_amendments_of_2026_12_02_and_keep_their_values():
    yaw = _packaging_yaw()
    assert yaw["section"]["value"] == [45, 75] and yaw["dip"]["value"] == [85, 95]     # no value moves: shoulder_packaging.py reads section[0] (at_section_top)
    for k in ("section", "dip"):
        text = " ".join(str(s) for s in yaw[k]["source"]) + " " + str(yaw[k].get("note", ""))
        assert "memo 81" in text and "Amendments of 2026-12-02" in text, k
    sec = " ".join(str(s) for s in yaw["section"]["source"])
    assert "24.0 to 25.5" in sec and "free-centre" in sec                              # the 32 to 35 mm is the radius about the section's own centre
    dip = " ".join(str(s) for s in yaw["dip"]["source"])
    assert "unlabelled hole" in dip and "neither" in dip                               # the dip is closed: neither fold nor cut artefact
    assert "adr-0025 D4(f)" in sec and "adr-0025 D4(f)" in dip                         # the original citation stays beside the correction
