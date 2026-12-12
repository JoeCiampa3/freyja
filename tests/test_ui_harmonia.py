"""
Body plans brief 1 (Joe's addition at dispatch): the app's Harmonia tab, tools/ui/harmoniaview.py at /api/ui/harmonia, and its script.

The route serves the committed bodyplan/derived/level0.json and says whether it is stale; it builds nothing. Fixture roots come from
tests/bodyplan_fixture.py; the real-repo test reads the committed board.

Run from the repo root:
    python -m pytest tests/test_ui_harmonia.py
"""
import copy
import json
import re
import sys
from pathlib import Path

import pytest
from rmhelp import REPO
from test_ui_repo import HOST, app_for

sys.path.insert(0, str(Path(__file__).resolve().parent))
import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0  # noqa: E402
from ui import harmoniaview  # noqa: E402


def test_an_unbuilt_board_says_how_to_build_it(tmp_path):
    root = fx.make(tmp_path)
    st, d = harmoniaview.board_doc(root)
    assert st == 200 and d["built"] is False and d["hint"] == "python tools/fy bodyplan build"


def test_a_built_board_is_served_and_fresh_then_stale_after_an_edit(tmp_path):
    root = fx.make(tmp_path)
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    st, d = harmoniaview.board_doc(root)
    assert st == 200 and d["built"] and d["stale"] is False
    assert d["level0"]["counts"]["plans"] == 3 and d["board"] == "bodyplan/STATUS.md"
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["summary"] = "Beta A, reworded."
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    assert harmoniaview.board_doc(root)[1]["stale"] is True
    assert not (root / "bodyplan" / "derived" / "level0.json").read_text(encoding="utf-8").count("Beta A, reworded.")  # nothing rebuilt


def test_a_board_that_does_not_parse_is_a_500(tmp_path):
    root = fx.make(tmp_path)
    (root / "bodyplan" / "derived").mkdir(parents=True)
    (root / "bodyplan" / "derived" / "level0.json").write_text("{", encoding="utf-8")
    st, d = harmoniaview.board_doc(root)
    assert st == 500 and "does not parse" in d["error"]


def test_the_route_on_the_real_repo_serves_the_committed_board_fresh():
    r = app_for(REPO).handle("GET", "/api/ui/harmonia", HOST)
    assert r.status == 200
    d = json.loads(r.body)
    assert d["built"] and d["stale"] is False, "bodyplan/derived/level0.json is stale: run python tools/fy bodyplan build"
    assert d["level0"]["counts"]["plans"] == 288


def test_the_harmonia_view_imports_neither_mujoco_nor_adsk():
    for name in ("harmoniaview.py", "server.py"):
        text = (REPO / "tools" / "ui" / name).read_text(encoding="utf-8")
        assert not re.search(r"^\s*(import|from)\s+(mujoco|adsk)\b", text, re.M), name


def test_the_nav_has_the_harmonia_tab_and_its_script_is_served():
    index = (REPO / "tools" / "ui" / "static" / "index.html").read_text(encoding="utf-8")
    assert '<a href="#/harmonia" data-sec="harmonia">Harmonia</a>' in index
    assert '<script src="/static/harmonia.js"></script>' in index
    r = app_for(REPO).handle("GET", "/static/harmonia.js", HOST)
    assert r.status == 200 and b"FreyjaHarmonia" in r.body


def test_the_routes_are_parsed_and_formatted():
    logic = (REPO / "tools" / "ui" / "static" / "logic.js").read_text(encoding="utf-8")
    assert 'case "harmonia": return "#/harmonia" + (r.item ? "/" + enc(r.item) : "");' in logic
    assert re.search(r'harmonia: "harmonia"', logic)


def test_the_tab_draws_a_segments_zones_from_the_build():
    """Body plans brief 1b: the zones come from level0.json as built (the script computes no fill), drawn only for a segment that has them."""
    js = (REPO / "tools" / "ui" / "static" / "harmonia.js").read_text(encoding="utf-8")
    assert "function zoneBlock(" in js and "if (!s.zones) return null;" in js
    for key in ("fill_if_unzoned_pct", "unzoned_l", "d.zones", "zd.walls"):
        assert key in js, key
    status, body = harmoniaview.board_doc(REPO)
    assert status == 200 and "inside-cage" in body["level0"]["zones"]["seg.thorax"]["zones"]
