"""Harmonia on every segment (memo 110): the compact level0.json (bodyplan-level0/2), what each split costs in every segment it involves,
the segments at a glance, and limbs (bilateral segments with limb-style ledgers) in scope. Synthetic fixture only (tests/bodyplan_fixture.py
with add_limbs): seg.gamma and seg.delta are bilateral, jnt.pin joins them, and its two splits put one 0.3 l, 0.2 kg motor on either side.
"""
import copy
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0, load, render  # noqa: E402


@pytest.fixture
def root(tmp_path):
    return fx.add_limbs(fx.make(tmp_path))


def build(root):
    return level0.build_doc(load.load(root), None)


def plain(x):
    return json.loads(json.dumps(x, sort_keys=True))


def test_limbs_come_into_scope_and_double_the_plans(root):
    d = build(root)
    assert d["problems"] == [] and d["open_ports"] == []
    assert d["scope"] == ["seg.alpha", "seg.beta", "seg.delta", "seg.gamma"]
    assert d["counts"]["plans"] == 6


def test_a_limb_style_ledger_gives_the_screen_box(root):
    d = build(root)
    assert d["segments"]["seg.delta"]["box_mm"] == [120.0, 30.0, 30.0]     # 2 x 20 less twice the 5 mm shell, both ways
    assert d["segments"]["seg.delta"]["bilateral"] is True


def test_the_file_is_schema_2_and_round_trips(root):
    d = build(root)
    text = level0.dumps(d)
    stored = json.loads(text)
    assert stored["schema"] == "bodyplan-level0/2" == level0.SCHEMA
    assert plain(level0.expand(stored)) == plain(d)


def test_each_segments_contents_are_stored_once_and_plans_pick_them(root):
    d = build(root)
    stored = json.loads(level0.dumps(d))
    for i, seg in enumerate(d["scope"]):
        distinct = {json.dumps([p["fitouts"][seg], sorted((s, v) for s, v in p["splits"].items()
                                                          if seg in d["subjects"][s]["splits"][v]["involves"])]) for p in d["plans"]}
        assert len(stored["local"][seg]) == len(distinct), seg
        assert all(0 <= row["pick"][i] < len(stored["local"][seg]) for row in stored["plans"])
    assert len(stored["local"]["seg.delta"]) == 2 and len(stored["local"]["seg.gamma"]) == 2
    assert set(stored["plans"][0]) == {"id", "rank", "band", "worst_segment", "worst_fill_pct", "mean_fill_pct", "mass_diff_kg",
                                       "com_shift_mm", "pick"}


def test_each_plan_row_is_one_line(root):
    d = build(root)
    lines = level0.dumps(d).splitlines()
    for p in d["plans"]:
        hits = [ln for ln in lines if f'"id": "{p["id"]}"' in ln]
        assert len(hits) == 1 and '"pick": [' in hits[0], p["id"]


def test_the_real_seed_round_trips_with_its_zones():
    """The repo's own seed declares thorax zones (memo 109), whose plans carry worst_zone: the file must keep it."""
    d = level0.build_doc(load.load(ROOT), None)
    assert "worst_zone" in d["plans"][0]
    assert plain(level0.expand(json.loads(level0.dumps(d)))) == plain(d)


def test_two_dumps_are_identical(root):
    assert level0.dumps(build(root)) == level0.dumps(build(root))


def test_what_each_split_costs_in_each_segment_it_involves(root):
    r = build(root)["reach"]["jnt.pin"]
    g, dl = r["sp.pin.gamma"]["segments"], r["sp.pin.delta"]["segments"]
    assert g["seg.gamma"] == {"adds_l": 0.3, "adds_pct": 30.0, "adds_kg": 0.2, "fill_min_pct": 30.0, "fill_max_pct": 30.0}
    assert g["seg.delta"] == {"adds_l": 0.0, "adds_pct": 0.0, "adds_kg": 0.0, "fill_min_pct": 0.0, "fill_max_pct": 0.0}
    assert dl["seg.delta"] == {"adds_l": 0.3, "adds_pct": 60.0, "adds_kg": 0.2, "fill_min_pct": 60.0, "fill_max_pct": 60.0}
    assert r["sp.pin.gamma"]["plans"] == 3 == r["sp.pin.delta"]["plans"]


def test_a_split_that_adds_to_a_segment_other_choices_also_fill_reports_the_range(root):
    """sys.box puts 4 l in alpha or 1 l in beta: alpha's fill under sp.rod.alpha then ranges over both fit-outs and both box splits."""
    s = build(root)["reach"]["sys.rod"]["sp.rod.alpha"]["segments"]["seg.alpha"]
    rod = level0.tenant_volume_l({"primitive": {"type": "cylinder", "diameter": 40, "length": 90}}, {"clearance_mm": 5.0})
    assert s["adds_l"] == level0.r_l(rod) and s["adds_pct"] == level0.r_pct(rod / 10.0 * 100)
    assert s["fill_min_pct"] < s["fill_max_pct"]


def test_segments_at_a_glance(root):
    seg = build(root)["segments"]
    assert seg["seg.delta"]["fill_min_pct"] == 0.0 and seg["seg.delta"]["fill_max_pct"] == 60.0
    assert seg["seg.delta"]["configs"] == 2 and seg["seg.delta"]["bands"] == ["clear"]


def test_a_segment_over_in_every_plan_is_named_on_the_board(root):
    alw = copy.deepcopy(fx.ALLOWANCES)
    alw["segments"]["seg.delta"] = [{"id": "pad", "name": "Pad", "volume_l": 0.45, "mass_kg": 0.1, "confidence": "estimate", "source": "fixture"}]
    fx.write_yaml(root / "bodyplan" / "allowances.yaml", alw)
    d = build(root)
    assert d["segments"]["seg.delta"]["bands"] == ["over"]
    assert all(p["band"] == "over" for p in d["plans"])
    assert "delta is over in every body plan" in render.status_md(d)


def test_the_board_has_the_glance_and_the_cost_tables(root):
    md = render.status_md(build(root))
    assert "## Segments at a glance" in md and "## What each choice costs" in md
    assert md.index("## Segments at a glance") < md.index("## What each choice costs") < md.index("## Ranked body plans")
    assert "| `pin.gamma` | gamma (each side) | 0.3000 | +30.000 | 30.000 to 30.000 % |" in md
    assert "| `pin.gamma` | delta (each side) | 0.0000 | +0.000 | 0.000 to 0.000 % |" in md


def test_show_reads_the_compact_file(root, capsys):
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    d = build(root)
    assert render.show_cli(root, d["plans"][0]["id"], False) == 0
    assert "### delta" in capsys.readouterr().out


def test_the_app_serves_the_plans_expanded(root):
    from ui import harmoniaview
    assert level0.build_cli(root, model=None, say=lambda m: None) == 0
    st, d = harmoniaview.board_doc(root)
    assert st == 200 and d["stale"] is False
    p = d["level0"]["plans"][0]
    assert set(p["segments"]) == {"seg.alpha", "seg.beta", "seg.delta", "seg.gamma"}
    assert p["pick"] == dict(zip(d["level0"]["scope"], p["pick"].values())) and set(p["pick"]) == set(p["segments"])  # memo 122: keyed, not the stored list
    assert p["splits"]["jnt.pin"] in ("sp.pin.gamma", "sp.pin.delta")
