"""tools/placement/gaps.py (memo 171): small parts put into the room the placed parts leave, on made-up cases, and the committed gap runs."""
import json
import sys
from pathlib import Path

import jsonschema
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement_fixture import cylinder, tube  # noqa: E402

from placement import bodies as bd, gaps, rules as rl, runs, solve  # noqa: E402

RULES = {"cage": {"segment": "seg.x", "file": "", "rib_depth_mm": 8, "no_hardware": []}, "shapes": {}, "segments": {}}
QUICK = solve.Settings(starts=2, refine=1, push=10, throws=0, rethrow=0, lps=10)
BOX = lambda a, b, c: {"type": "box", "half": [a / 2, b / 2, c / 2]}


def tenant(tid, rule, shape, count=1, clearance=5.0):
    return {"id": tid, "name": tid, "count": count, "shape": shape, "clearance_mm": clearance, "estimate": False, "rule": rule}


def big(d=60, z=-100.0):
    return tenant("motor", {"role": "near", "point": [0, 0, z], "within_mm": 0.0, "regions": ["any"], "tilt": {"axis": [0, 0, 1], "max_deg": 0.0}}, cylinder(d, 60))


def piece(size, count=1, tid="piece", **rule):
    return tenant(tid, {"role": "gap", "regions": ["any"], **rule}, BOX(*size), count, 3.0)


@pytest.fixture
def go(monkeypatch):
    monkeypatch.setattr(runs, "segment_inputs", lambda *a: {"envelope": "aaa"})

    def run(*tenants, radius=60):
        c, sp = rl.Content("seg.tube", list(tenants)), tube(radius, 200)
        d = runs.run(ROOT, c, RULES, sp, QUICK)
        return c, sp, d, gaps.run(c, RULES, sp, d)
    return run


def test_a_gap_part_changes_neither_the_run_nor_its_key(go):
    with_, _, d, _ = go(big(), piece((20, 10, 8), 3))
    without, _, e, _ = go(big())
    assert runs.dump(d) == runs.dump(e)
    assert runs.key(with_, RULES, {}, QUICK, None) == runs.key(without, RULES, {}, QUICK, None)
    assert gaps.key(with_, RULES, d["id"]) != gaps.key(rl.Content("seg.tube", [big(), piece((20, 10, 8), 2)]), RULES, d["id"])


def test_the_pieces_clear_the_big_part_the_skin_and_each_other(go):
    _, _, d, g = go(big(), piece((20, 10, 8), 4))
    assert g["placed"] == 4 and g["missing"] == []
    boxes = []
    for p in g["parts"]:
        R, t = gaps.matrix(p["rpy_deg"]), np.array(p["centre_mm"])
        Q = bd.samples(p["shape"], 1.0) @ R.T + t
        assert np.hypot(Q[:, 0], Q[:, 1]).max() <= 55.5 and Q[:, 2].max() <= 0.5 and Q[:, 2].min() >= -200.5
        assert bd.sdf(cylinder(60, 60), Q - np.array(d["parts"][0]["centre_mm"]))[0].min() >= 4.5
        for R2, t2, s2 in boxes:
            assert bd.sdf(s2, (Q - t2) @ R2)[0].min() >= 2.5
        boxes.append((R, t, p["shape"]))


def test_what_does_not_fit_is_named_and_a_fit_then_is_not_one(go):
    """A motor nearly as wide as the tube leaves nothing beside it, and a box longer than what is left above and below it has no place."""
    _, _, d, g = go(big(100), piece((90, 90, 90)), piece((14, 10, 8), tid="small"))
    assert d["outcome"] == "fits" and g["placed"] == 1 and g["missing"] == [{"tenant": "piece", "count": 1}]
    assert gaps.outcome(d["outcome"], g) == "no fit found" and gaps.outcome("impossible", g) == "impossible"


def test_a_piece_beside_a_part_is_against_it_and_two_take_two(go):
    two = {**big(40), "count": 1}
    other = tenant("pack", {"role": "near", "point": [0, 0, -30.0], "within_mm": 0.0, "regions": ["any"], "tilt": {"axis": [0, 0, 1], "max_deg": 0.0}}, cylinder(40, 30))
    _, _, d, g = go(two, other, piece((20, 10, 8), 2, beside="pack", within_mm=10))
    assert g["placed"] == 1 and g["parts"][0]["against"] == "pack"                          # one pack carries one switch
    assert g["tight"]["placed"] == 1                                                         # the fatter pack does not push its own switch out of reach
    t, R = np.array(g["parts"][0]["centre_mm"]), gaps.matrix(g["parts"][0]["rpy_deg"])
    Q = bd.samples(g["parts"][0]["shape"], 1.0) @ R.T + t
    c = np.array(next(p for p in d["parts"] if p["tenant"] == "pack")["centre_mm"])
    assert bd.sdf(cylinder(40, 30), Q - c)[0].min() <= 10.5


def test_a_piece_for_a_hatch_is_just_under_the_skin(go):
    _, _, _, g = go(big(30), piece((20, 10, 8), skin_mm=6))
    p, = g["parts"]
    Q = bd.samples(p["shape"], 1.0) @ gaps.matrix(p["rpy_deg"]).T + np.array(p["centre_mm"])
    assert 60 - np.hypot(Q[:, 0], Q[:, 1]).max() <= 5 + 6 + 0.5


def test_the_same_question_gives_the_same_bytes(go):
    a, b = go(big(), piece((20, 10, 8), 2))[3], go(big(), piece((20, 10, 8), 2))[3]
    assert gaps.dump(a) == gaps.dump(b)
    jsonschema.Draft202012Validator(json.loads((ROOT / "docs/schemas/gap-run-1.schema.json").read_text(encoding="utf-8"))).validate(a)


# ---- the repo's own ----------------------------------------------------------------------------------------------------------------------

def test_the_committed_gap_runs_pass_their_schema_and_every_piece_keeps_its_clearance():
    v = jsonschema.Draft202012Validator(json.loads((ROOT / "docs/schemas/gap-run-1.schema.json").read_text(encoding="utf-8")))
    files = sorted((ROOT / gaps.RUN_DIR).glob("*.json"))
    assert files
    for f in files:
        g = json.loads(f.read_text(encoding="utf-8"))
        v.validate(g)
        assert g["id"] == f.stem and g["placed"] == len(g["parts"]) and g["placed"] + sum(m["count"] for m in g["missing"]) == g["of"]
        assert all(p["margin_mm"] >= -gaps.TOL_MM for p in g["parts"])
        assert (ROOT / runs.RUN_DIR / f"{g['run']}.json").is_file()


def test_fifteen_switch_box_pieces_are_in_every_body_plan():
    """Memo 170's fifteen: three string switches with the batteries, the other twelve spread over chest and pelvis, and the old box nowhere."""
    from bodyplan import level0
    doc = level0.read(ROOT / level0.OUT_JSON)
    want = {"string-switch": 3, "stop-board": 1, "limb-fuse": 6, "bus-capacitor": 4, "service-plug": 1}
    for p in doc["plans"]:
        n = {}
        for seg in doc["scope"]:
            for r in level0.contents(doc, p["fitouts"], p["splits"], seg):
                assert r["id"] not in ("switchgear", "brake-resistor")
                n[r["id"]] = n.get(r["id"], 0) + r["count"]
        assert {k: n[k] for k in want} == want
        assert (n.get("brake-plate"), n.get("brake-resistor-small")) in ((3, None), (None, 8))


def test_a_picture_shows_the_small_parts_of_its_own_run_only():
    from placement import draw
    doc = {"id": "pl.a", "parts": [{"part": "motor"}]}
    p = {"part": "piece", "tenant": "piece", "shape": BOX(20, 10, 8), "centre_mm": [0, 0, 0], "rpy_deg": [0, 0, 0], "region": "any"}
    got = draw.with_gaps(doc, [{"run": "pl.a", "parts": [p]}, {"run": "pl.b", "parts": [p]}])
    assert [q["part"] for q in got["parts"]] == ["motor", "piece"] and len(doc["parts"]) == 1
    assert got["parts"][1]["shapes"] == [{**BOX(20, 10, 8), "at_mm": [0, 0, 0]}] and not got["parts"][1]["mirrored"]
