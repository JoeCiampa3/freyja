"""Record 0040 (proposed): standing statics in the sculpt stance against the design stance. The design-stance row must reproduce stand_static's latest
run (sim/runs/DIGEST.md, run.20261028-1653-stand_static), so the comparison is with the same machinery."""
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "analysis"))

import sculpt_stance_statics as sss  # noqa: E402

RESULT = REPO / sss.RESULT_PATH


def test_the_design_row_is_stand_static():
    rows = sss.compare(REPO)
    d = rows["design_stance"]["torque_nm"]
    # DIGEST.md, stand_static peak torque (absolute values), run.20261028-1653
    for joint, want in {"lsj_fe": 5.04, "hip_fe_right": 3.88, "knee_right": 3.60, "ankle_pdflex_right": 0.30, "cj_fe": 0.39}.items():
        assert abs(d[joint]) == pytest.approx(want, abs=0.006), joint
    assert rows["design_stance"]["feasible"] and rows["sculpt_stance"]["feasible"]


@pytest.mark.skipif(not RESULT.exists(), reason="not generated")
def test_the_committed_comparison_is_current():
    assert json.loads(json.dumps(sss.compare(REPO))) == json.loads(RESULT.read_text(encoding="utf-8"))["stances"]
