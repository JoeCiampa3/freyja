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
    # the plumb-trunk stance of decisions/0004 at k 1.052736 (memo 104b; through the stance re-solve, Joe's ruling). It was stand_static's until adr-0040 D4 (DIGEST.md run.20261028-1653:
    # 5.04, 3.88, 3.60, 0.30, 0.39 at k 1.0504); 5.056, 3.893, 3.615, 0.30, 0.389 at k 1.05439 before adr-0047 D1; 4.334, 1.928, 2.528, 0.30, 0.331 at memo 104 (unpinned);
    # 4.323, 1.914, 2.518, 0.299, 0.331 at k 1.052736 (memo 104b); at k 1.051120 (the abdomen tilt 3.4, record 0048 D3, memo 113b):
    # 4.312, 1.900, 2.508, 0.299, 0.330; the shoulders back at the bones' joint and the chest lean 1.0 (memo 172b):
    for joint, want in {"lsj_fe": 3.348, "hip_fe_right": 2.340, "knee_right": 2.751, "ankle_pdflex_right": 0.298, "cj_fe": 0.343}.items():
        assert abs(d[joint]) == pytest.approx(want, abs=0.006), joint
    assert rows["design_stance"]["feasible"] and rows["sculpt_stance"]["feasible"]


@pytest.mark.skipif(not RESULT.exists(), reason="not generated")
def test_the_committed_comparison_is_current():
    assert json.loads(json.dumps(sss.compare(REPO))) == json.loads(RESULT.read_text(encoding="utf-8"))["stances"]
