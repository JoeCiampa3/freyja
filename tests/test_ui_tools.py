"""The app's Tools menu (record 0040, proposed; Joe's request in the trunk offset thread): a 3D view of the sculpt with the trunk joints placed in it
(`fy envelope trunk-joints`), the model's chain in the sculpt stance and the design-stance stack for comparison. A ballpark check by eye, not a measurement.
The server's payload is checked here against the committed result; tools/ui imports no MuJoCo and no SciPy."""
import json
import re
import sys

import numpy as np
import pytest
from rmhelp import REPO
from test_ui_graph import HOST, app_for

sys.path.insert(0, str(REPO / "tools"))
from envelope import meshio  # noqa: E402

RESULT = json.loads((REPO / "data/envelope/trunk_joints.json").read_text(encoding="utf-8"))
STATIC = REPO / "tools" / "ui" / "static"


@pytest.fixture(scope="module")
def doc():
    r = app_for(REPO).handle("GET", "/api/ui/tools/trunk-joints", HOST)
    assert r.status == 200, r.body[:300]
    return json.loads(r.body)


def test_the_mesh_is_the_sculpt_in_the_trunk_frame(doc):
    v = np.array(doc["mesh"]["v"], float).reshape(-1, 3)
    f = np.array(doc["mesh"]["f"], int).reshape(-1, 3)
    assert len(v) == meshio.BODY_VERTICES and f.max() < len(v) and len(f) > len(v)
    i = RESULT["inputs_used"]["vertex_index"]
    assert [v[i, 0], v[i, 2]] == pytest.approx(RESULT["landmarks"]["vertex"], abs=0.051)   # the trunk frame's top of head is the result's
    assert v[i, 1] == pytest.approx(0.0, abs=0.051)


def test_the_points_and_chains_are_the_results(doc):
    p = doc["points"]
    assert p["placed"]["cjc"] == [RESULT["placed"]["cjc"][0], 0.0, RESULT["placed"]["cjc"][1]]
    assert p["landmarks"]["c7"] == [RESULT["landmarks"]["c7"][0], 0.0, RESULT["landmarks"]["c7"][1]]
    for name, key in (("sculpt_stance", "model_stack"), ("design_stance", "stack"), ("zero_pose", "stack")):
        got = doc["chains"][name]["points"]
        want = RESULT[name][key] if name != "sculpt_stance" else RESULT["sculpt_stance"]["model_stack"]
        assert got[:3] == [[want[k][0], 0.0, want[k][1]] for k in ("ljc", "tjc", "cjc")]
    assert doc["chains"]["sculpt_stance"]["points"][3] == [RESULT["sculpt_stance"]["model_vertex"][0], 0.0, RESULT["sculpt_stance"]["model_vertex"][1]]
    assert doc["gates"] == {k: g["pass"] for k, g in RESULT["gates"].items()}
    assert doc["source"] == "data/envelope/trunk_joints.json" and doc["record"] == "rm.v1-trunk-offset-decided"


def test_the_ui_imports_neither_mujoco_nor_scipy():
    text = (REPO / "tools/ui/trunkview.py").read_text(encoding="utf-8")
    assert not re.search(r"^\s*(import|from)\s+(mujoco|scipy)", text, re.M)
    assert not re.search(r"^\s*from envelope import .*\b(offsets|trunk_joints|features|trial)\b", text, re.M)


def test_the_tools_menu_lists_the_view_and_its_script_is_served():
    index = (STATIC / "index.html").read_text(encoding="utf-8")
    assert '<details id="toolsmenu"' in index and 'href="#/tools/trunk-joints"' in index
    assert '<script src="/static/tools.js"></script>' in index
    r = app_for(REPO).handle("GET", "/static/tools.js", HOST)
    assert r.status == 200
