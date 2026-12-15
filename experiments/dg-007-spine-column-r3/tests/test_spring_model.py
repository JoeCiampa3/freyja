"""dg-007 spring-effect model page: the page's JavaScript solver against springlib, and the page's self-containment."""
import json
import re
import shutil
import sys
from pathlib import Path

import pytest

GOAL = Path(__file__).resolve().parents[1]
PKG = GOAL / "package"
sys.path.insert(0, str(PKG / "scripts"))


@pytest.fixture(scope="module")
def built():
    import build_spring_model as B
    data = B.page_data()
    if shutil.which("node") is None:
        pytest.skip("node not on PATH: the JS solver cannot be run here")
    return B, data, B.validate(data)


def test_js_matches_python(built):
    _, _, chk = built
    assert chk["n_cases"] >= 12
    assert chk["gate"]["pass"] is True
    assert chk["max_abs_angle_diff_deg"] <= 0.05
    assert chk["max_abs_redistribution_diff_deg"] <= 0.05
    assert chk["max_abs_metric_port_redistribution_diff_deg"] <= 0.05


def test_reference_reproduced(built):
    _, _, chk = built
    ref = chk["reference_reproduced"]
    assert abs(ref["ring_hang_lean_60_redistribution_v1_basis_deg"] - 5.4) <= 0.3
    assert abs(ref["ring_hang_lean_60_chest_shift_v1_basis_mm"] - 16.0) <= 2.0


def test_committed_check_matches(built):
    _, _, chk = built
    saved = json.loads((PKG / "data" / "spring_model_check.json").read_text(encoding="utf-8"))
    assert saved["gate"]["pass"] is True
    assert saved["n_cases"] == chk["n_cases"]


def test_page_self_contained(built):
    B, data, chk = built
    html = B.build_html(data, chk)
    assert len(html.encode("utf-8")) < 400 * 1024
    assert not re.search(r'(src|href)\s*=\s*["\']?(https?:)?//', html)
    assert "<script src" not in html and "<link" not in html
    assert "/home/" not in html and "C:\\" not in html
