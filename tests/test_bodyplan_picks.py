"""Working picks (memo 158): bodyplan/picks.yaml, the page made from it, and the search held to it. A pick sorts plans; it never removes one."""
import json
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT / "tests"))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import cli, level0, picks  # noqa: E402


def pick(**kw):
    out = {"id": "pick.no-box-in-alpha", "status": "picked", "title": "The box stays out of alpha", "rule": {"segment": "seg.alpha", "tenants": ["box*"], "present": False},
           "why": "Because.", "agreed": "the fixture", "source": "fixture", "reopen": ["Something changes."]}
    out.update(kw)
    return out


@pytest.fixture
def root(tmp_path):
    r = fx.make(tmp_path)
    assert level0.build_cli(r, model=None, say=lambda m: None) == 0
    return r


def write(root, *ps, **kw):
    fx.write_yaml(root / picks.FILE, {"schema": "picks/1", "picks": list(ps), **kw})


def plans(root):
    return level0.read(root / level0.OUT_JSON)["plans"]


def holds(root, p, seg, tid):
    return any(r["id"] == tid for r in level0.contents(level0.read(root / level0.OUT_JSON), p["fitouts"], p["splits"], seg))


def test_a_pick_sorts_the_plans_by_what_a_segment_holds(root):
    write(root, pick())
    v = picks.view(root)
    want = [p["id"] for p in plans(root) if not holds(root, p, "seg.alpha", "box")]
    assert v["match"] == want and 0 < len(want) < len(plans(root))
    write(root, pick(rule={"segment": "seg.alpha", "tenants": ["box*"], "present": True}))
    assert picks.view(root)["match"] == [p["id"] for p in plans(root) if p["id"] not in want]


def test_each_pick_names_its_own_plans_so_one_can_be_switched_alone(root):
    """Memo 158b: `ids` are the plans of a pick by itself, whatever its status; the plans of several picks are those in all of their lists."""
    write(root, pick(), pick(id="pick.box-in-alpha", status="open", rule={"segment": "seg.alpha", "tenants": ["box*"], "present": True}))
    v = picks.view(root)
    a, b = (p["ids"] for p in v["picks"])
    assert a == v["match"] and len(a) == v["picks"][0]["plans"] and sorted(a + b) == sorted(p["id"] for p in plans(root))


def test_undoing_a_pick_is_one_word_and_nothing_is_lost(root):
    write(root, pick())
    before = {p: (root / p).read_bytes() for p in (level0.OUT_JSON, level0.OUT_MD)}
    assert picks.build_cli(root, say=lambda m: None) == 0
    held = (root / picks.OUT_MD).read_text(encoding="utf-8")
    write(root, pick(status="open"))
    assert picks.build_cli(root, say=lambda m: None) == 0
    v = picks.view(root)
    assert v["match"] == [p["id"] for p in plans(root)] and v["on"] == 0 and v["picks"][0]["plans"] < len(v["match"])
    assert (root / picks.OUT_MD).read_text(encoding="utf-8") != held
    assert before == {p: (root / p).read_bytes() for p in before}                  # neither the plans nor their board know about picks


def test_two_picks_that_no_plan_carries_say_so(root):
    write(root, pick(), pick(id="pick.box-in-alpha", rule={"segment": "seg.alpha", "tenants": ["box*"], "present": True}))
    v = picks.view(root)
    assert v["match"] == [] and all(p["plans"] for p in v["picks"])
    assert "No body plan carries all the picks" in picks.render(v)


@pytest.mark.parametrize("bad, word", [(pick(status="retired"), "status"), (pick(rule={"segment": "seg.alpha", "tenants": ["bx-*"], "present": False}), "bx-*"),
                                       (pick(rule={"segment": "seg.nowhere", "tenants": ["box"], "present": False}), "seg.nowhere"), (pick(reopen=[]), "reopen")])
def test_a_pick_that_means_nothing_is_a_problem(root, bad, word, capsys):
    """A mistyped tenant would match every plan without a word, so it is named instead."""
    write(root, bad)
    probs = picks.problems(root)
    assert probs and word in " ".join(probs)
    assert picks.view(root)["match"] is None and picks.build_cli(root, say=lambda m: None) == 1
    assert cli.main(["validate", "--root", str(root)]) == 1 and word in capsys.readouterr().out


def test_two_picks_with_one_id_are_a_problem(root):
    write(root, pick(), pick())
    assert "twice" in " ".join(picks.problems(root))


def test_no_picks_file_holds_nothing(root):
    v = picks.view(root)
    assert v["picks"] == [] and v["match"] == [p["id"] for p in plans(root)]


def assume(**kw):
    out = {"id": "assume.slow-wave", "status": "picked", "title": "A slower wave", "now": "2 s", "was": "1 s", "why": "Because.", "costs": "Speed.",
           "agreed": "the fixture", "source": "fixture", "reopen": ["Something changes."]}
    out.update(kw)
    return out


def test_an_assumption_is_listed_and_sorts_no_plans(root):
    write(root, pick(), assumptions=[assume()])
    v = picks.view(root)
    write(root, pick())
    assert v["assumptions"] == [assume()] and v["match"] == picks.view(root)["match"] and v["on"] == 1
    page = picks.render(v)
    assert "## Working assumptions" in page and "2 s, not 1 s" in page and "Something changes." in page
    assert "undone" in picks.render({**v, "assumptions": [assume(status="open")]})


@pytest.mark.parametrize("bad", [assume(status="maybe"), assume(reopen=[]), assume(id="pick.slow-wave")])
def test_an_assumption_says_what_would_reopen_it(root, bad):
    write(root, assumptions=[bad])
    assert picks.problems(root)


# ---- the repo's own -----------------------------------------------------------------------------------------------------------------------

def test_each_pick_says_what_it_does_by_itself():
    """Memo 158b: with two picks, the plans that lack one may carry the other, so what a pick costs or buys is asked of it alone."""
    side, turn = (the_pick(i)["alone"] for i in ("pick.side-bend-out-of-pelvis", "pick.leg-turn-in-the-thigh-bone"))
    assert set(side) == {"seg.pelvis", "seg.thorax"} and set(turn) == {"seg.thigh"}
    assert turn["seg.thigh"]["picks"] > turn["seg.thigh"]["rest"]
    assert "By itself:** thigh -14.7 mm with it, -20.5 without" in (ROOT / picks.OUT_MD).read_text(encoding="utf-8")


def the_pick(pid):
    return next(p for p in picks.view(ROOT)["picks"] if p["id"] == pid)


def test_the_first_pick_keeps_side_bend_out_of_the_pelvis_and_retires_nothing():
    ids = set(the_pick("pick.side-bend-out-of-pelvis")["ids"])
    assert picks.problems(ROOT) == []
    doc = level0.read(ROOT / level0.OUT_JSON)
    kept = {p["splits"]["sys.spine"] for p in doc["plans"] if p["id"] in ids}
    others = {p["splits"]["sys.spine"] for p in doc["plans"]} - kept
    assert kept and others and all("split" in s for s in kept) and not any("split" in s for s in others)
    live = {s["id"] for s in yaml.safe_load((ROOT / "bodyplan/splits/sys.spine.yaml").read_text(encoding="utf-8"))["splits"] if s["status"] != "retired"}
    assert kept | others == live


def test_the_leg_turn_pick_carries_joes_condition_and_retires_nothing():
    """Joe, 2026-12-24, on memo 159: fine as a pick that can be switched, with no proof yet that a real motor does it."""
    p = the_pick("pick.leg-turn-in-the-thigh-bone")
    doc = level0.read(ROOT / level0.OUT_JSON)
    hip = {q["splits"]["jnt.hip"] for q in doc["plans"] if q["id"] in set(p["ids"])}
    assert hip == {"sp.hip.ake90-geared-bone"} and {q["splits"]["jnt.hip"] for q in doc["plans"]} == hip | {"sp.hip.ake90-mounted"}
    said = " ".join([p["why"], p["agreed"], *p["reopen"]])
    assert all(w in said for w in ("No real motor", "crossed roller", "planetary", "strain wave", "96 x 120.8 mm"))


def test_the_thigh_is_stacked_in_an_order_that_can_be_built():
    """Memo 158b: what moves the hip sits above the joint that turns the leg, and the knee's motor below it, where it turns with the leg. The first
    run had the knee motor on top."""
    d = json.loads((ROOT / "bodyplan/derived/level1.json").read_text(encoding="utf-8"))
    runs_ = [json.loads((ROOT / f"bodyplan/placements/{c['run']}.json").read_text(encoding="utf-8")) for c in d["contents"] if c["segment"] == "seg.thigh"]
    z = [{p["tenant"]: p["centre_mm"][2] for p in r["parts"]} for r in runs_]
    z = [q for q in z if "leg-turn-in-bone" in q]
    assert z and all(q["hip2-motor"] > q["leg-turn-in-bone"] > q["knee-drive"] for q in z)


def test_the_slower_bow_is_an_assumption_and_changes_no_load():
    """Joe, 2026-12-24, on memo 157: a working assumption for the next pelvis study. The arm's speed is not decided, so it is not here."""
    bow, = picks.view(ROOT)["assumptions"]
    assert bow["id"] == "assume.bow-1p5-s" and bow["status"] == "picked" and (bow["now"], bow["was"]) == ("1.5 s", "1 s") and len(bow["reopen"]) >= 2
    assert "1 s with empty hands" in (ROOT / "decisions/0049-spine-load-basis.md").read_text(encoding="utf-8")


def test_the_committed_page_is_current():
    assert (ROOT / picks.OUT_MD).read_text(encoding="utf-8") == picks.render(picks.view(ROOT))


def test_a_search_can_be_held_to_the_picks(monkeypatch):
    """`fy bodyplan place --picks` asks only for contents that a matching plan holds."""
    from placement import rules as rl, runs
    rules = rl.load(ROOT)
    every = runs.all_contents(ROOT, rules)
    match = set(picks.view(ROOT)["match"])
    held = runs.picked(ROOT, every)
    assert held == {i for i, c in enumerate(every) if match & set(c.plans)} and 0 < len(held) < len(every)
    pelvis = [every[i] for i in held if every[i].segment == "seg.pelvis"]
    assert pelvis and not any(t["id"].startswith("spine-side") for c in pelvis for t in c.tenants)
    assert json.dumps(sorted(held))
