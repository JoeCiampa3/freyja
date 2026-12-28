"""bodyplan/placement.yaml, the contents it covers, the run files and their board (body plans brief 2). Builds no placement: a committed run is
read for its shape and its currency only."""
import json
import re
import sys
from pathlib import Path

import jsonschema
import numpy as np
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement_fixture import cylinder, tube  # noqa: E402

from placement import board, rules as rl, runs, solve  # noqa: E402

SCHEMA = lambda k: json.loads((ROOT / "docs/schemas" / f"{k}-1.schema.json").read_text(encoding="utf-8"))
CAGE = {"cage": {"segment": "seg.x", "file": "", "rib_depth_mm": 8, "no_hardware": []}, "shapes": {}, "segments": {}}


def tenant(tid, rule, shape, count=1, clearance=5.0, **kw):
    return {"id": tid, "name": tid, "count": count, "shape": shape, "clearance_mm": clearance, "estimate": False, "rule": rule, **kw}


def content(*tenants):
    return rl.Content("seg.tube", list(tenants))


def test_the_authored_rules_pass_their_schema_and_cover_every_content():
    rules = yaml.safe_load((ROOT / rl.RULES).read_text(encoding="utf-8"))
    jsonschema.Draft202012Validator(SCHEMA("placement-rules")).validate(rules)
    cs = runs.all_contents(ROOT, rules)
    assert {c.segment for c in cs} == set(rules["segments"])


def test_the_authored_shapes_are_their_tenants_volume():
    rules = rl.load(ROOT)
    for c in {c.segment + str(c.splits): c for c in runs.all_contents(ROOT, rules)}.values():
        if c.segment != rules["cage"]["segment"]:
            rl.build(c, rules, None)
    # the thorax's shapes are the same dictionaries; its pieces are checked by the same call, which needs no field
    rl.build(next(c for c in runs.all_contents(ROOT, rules) if c.segment == rules["cage"]["segment"]), rules, None)


def test_a_tenant_without_a_rule_stops_the_run():
    with pytest.raises(rl.RulesError, match="no rule for the tenant 'ghost'"):
        rl.rule_for({"segments": {"seg.a": {}}}, "seg.a", {"id": "ghost", "from": "allowance"})


def test_a_shape_that_is_not_the_volume_stops_the_run():
    t = tenant("pack", {"role": "float"}, {"volume_l": 1.0}, clearance=None, shapes=[{"name": "brick", "type": "box", "half": [50, 50, 60]}])
    with pytest.raises(rl.RulesError, match="1.2000 l"):
        rl.build(content(t), CAGE, None)


def test_an_attached_part_rides_on_its_motor_and_a_variant_can_drop_either():
    m = tenant("motor", {"role": "near", "tilt": {"axis": [0, 0, -1], "max_deg": 10}}, cylinder(80, 60))
    s = tenant("screw", {"role": "attached", "to": "motor", "shape": {"type": "cylinder", "diameter": 28, "length": 130}}, {"volume_l": 0.08}, clearance=None)
    p, _ = rl.build(content(m, s), CAGE, None)
    assert len(p.movers) == 1 and p.movers[0].signed and p.choices[0][0].shapes[1][1].tolist() == [0, 0, 95]
    assert len(rl.build(content(m, s), CAGE, None, {"without": "screw"})[0].choices[0][0].shapes) == 1
    assert rl.build(content(m, s), CAGE, None, {"without": "motor"})[0].movers == []


def test_a_run_file_repeats_byte_for_byte_and_passes_its_schema(monkeypatch):
    """Gate P6 on a made-up content: the same inputs give the same bytes, and a changed shape, rule or envelope gives another key."""
    monkeypatch.setattr(runs, "segment_inputs", lambda *a: {"envelope": "aaa"})
    c = lambda d, **r: content(tenant("motor", {"role": "float", "not_placed": "its cable", **r}, cylinder(d, 60), count=2), tenant("harness", {"role": "spread"}, {"volume_l": 0.05}))
    st = solve.Settings(starts=2, refine=1, push=10, throws=0, rethrow=0, lps=10)
    go = lambda: runs.run(ROOT, c(90), CAGE, tube(60, 200), st)
    a, b = go(), go()
    assert runs.dump(a) == runs.dump(b)
    jsonschema.Draft202012Validator(SCHEMA("placement-run")).validate(a)
    assert a["outcome"] == "fits" and a["not_placed"] == [{"tenant": "motor", "what": "its cable"}] and a["spread"]["segment"]["ok"]
    k = lambda x, inp="aaa", v=None: runs.key(x, CAGE, {"envelope": inp}, st, v)
    assert len({k(c(90)), k(c(91)), k(c(90, within_mm=5, point=[0, 0, 0])), k(c(90), "bbb"), k(c(90), v={"without": "motor"})}) == 5


def test_a_fit_needs_the_gap_room_too(monkeypatch):
    monkeypatch.setattr(runs, "segment_inputs", lambda *a: {})
    c = content(tenant("motor", {"role": "float"}, cylinder(90, 60)), tenant("harness", {"role": "spread"}, {"volume_l": 9.0}))
    d = runs.run(ROOT, c, CAGE, tube(60, 200), solve.Settings(starts=2, refine=1, push=10, throws=0, rethrow=0, lps=10))
    assert d["slack_mm"] > 0 and d["outcome"] == "no fit found" and not d["spread"]["segment"]["ok"]


# ---- the committed runs and board ---------------------------------------------------------------------------------------------------------

RUNS = sorted((ROOT / runs.RUN_DIR).glob("*.json"))


# Gate P2 is missed by these chest runs (memo 136): the verified slack, the one reported, is 1.0 to 2.7 mm worse than the search's own. All of
# them are more than 10 mm short, most held by the ribcage. The gate still holds for every other run; a new miss is a failure here.
P2_MISSES = frozenset("""
pl.134cdb443e1f pl.144acba01ae5 pl.20ffe51787ca pl.26660997e30a pl.271df0a97bdf pl.29fe97c3513b
pl.2d8e34382838 pl.36b8ddd4452d pl.389ba2c0f372 pl.38bd3e5ce57e pl.39deb176042f pl.526673dd8028
pl.5734243b81a6 pl.5a558d2b0d26 pl.5f0ef25179f1 pl.787242969d34 pl.7beafe075154 pl.a4ce6c1bbaaf
pl.b1f598d3456b pl.b50984a9a018 pl.c951e38111e9 pl.ca6d9f8a94fe pl.dbab820a9b8b pl.dec2ac9bff00
pl.e10d401a99a5 pl.e97ee2d2c2c1 pl.ec39f0ef97b1 pl.ff31206fe296
""".split())


# Gate H2, the same gate for memo 148's mounted runs: missed by these, all more than 10 mm short, by 1.2 to 2.7 mm, and by 5.4 mm by the six chests
# with the side-bend drive at the top of the spine, which has parts far outside the ribs. The last line is memo 171's bellies, 17 to 24 mm short, by 1.0 to 1.7 mm.
H2_MISSES = frozenset("""
pl.db019d4c602f pl.1d1abd5864b6 pl.9b5a80f2b9e5 pl.129c5e978355 pl.2329b57a084a pl.23e4a6d22e43
pl.394cce879a52 pl.385a8879516c pl.c83fc4433a53 pl.efe4d70c5a27 pl.9aeb335729a4 pl.0a94f0b05a7c
pl.97d884636f32 pl.1b4180141dfe pl.d89a5bb9e53c pl.9b7322edb168 pl.7b8d3cf55db1 pl.d4d59ee2c641
pl.15a34e7650f6 pl.4c968d6282f5 pl.d1cdbfdb5561 pl.ae0e4e2da96d
""".split())


def test_the_committed_runs_pass_their_schema_and_agree_with_the_oracle():
    """Gate P2: the search's own slack and the verified one agree within 1 mm. The misses are named, not hidden."""
    v = jsonschema.Draft202012Validator(SCHEMA("placement-run"))
    for f in RUNS:
        d = json.loads(f.read_text(encoding="utf-8"))
        v.validate(d)
        assert d["id"] == f.stem and b"\r" not in f.read_bytes()
        if f.stem in P2_MISSES:
            assert d["segment"] == "seg.thorax" and d["slack_mm"] < -10 and d["slack_mm"] < d["sampled_slack_mm"], f.stem
        elif f.stem in H2_MISSES:
            assert d["slack_mm"] < -10 and d["slack_mm"] < d["sampled_slack_mm"], f.stem
        else:
            assert not d["parts"] or abs(d["slack_mm"] - d["sampled_slack_mm"]) <= 1.0, f.stem


def test_every_placed_part_is_held():
    """Gate H3 (body plans brief 3): each mounted part's gap to what holds it is in the run file and within its reach, to half a voxel. Missed by 30 parts
    of 545, by up to 19 mm, only in runs that do not fit: there the reach is stretched like every other rule, never by more than the shortfall."""
    n = missed = 0
    for f in RUNS:
        d = json.loads(f.read_text(encoding="utf-8"))
        if d["solver"] == runs.BARE_SOLVER or (d["variant"] or {}).get("rule_off") == "held":
            continue
        reach = {k for k, s in (d["inputs"].get("regions") or {}).items() if "reach_mm" in s}
        want = sum(2 if p["mirrored"] else 1 for p in d["parts"] if p["region"] in reach)
        assert len(d["held"]) == want, f.stem
        n += want
        over = [h["gap_mm"] - h["reach_mm"] for h in d["held"]]
        assert all(x <= max(0.0, -(d["slack_mm"] or 0.0)) + 1.0 for x in over), f.stem
        missed += sum(x > 1.0 for x in over)
    assert (n, missed) == (545, 30)  # the 25th: the side-swing motor of the thigh with the geared motor in the bone (memo 158b), 14.7 mm over in a run 14.7 mm short; five in memo 171's bellies


def test_the_board_is_what_the_runs_say():
    doc = board.build_doc(ROOT)
    assert doc["missing"] == []
    assert (ROOT / board.OUT_JSON).read_text(encoding="utf-8") == board.dump(doc), "run `python tools/fy bodyplan place --board`"
    assert (ROOT / board.OUT_MD).read_text(encoding="utf-8") == board.render(doc)
    assert not re.search("[\u2014\u2192]", board.render(doc))


def test_the_cage_wall_table_is_whole():
    d = json.loads((ROOT / "data/skeleton/cage_wall.json").read_text(encoding="utf-8"))
    n = int(360 / d["angle_step_deg"])
    assert d["schema"] == "cage-wall/1" and abs(d["check"]["diff_pct"]) < 1
    assert all(len(r["r_mm"]) == len(r["region"]) == n and set(r["region"]) <= set(d["region_codes"]) for r in d["rows"])
    assert (np.diff([r["z_mm"] for r in d["rows"]]) < 0).all()
