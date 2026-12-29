"""tools/placement: parts that are held, tool room, turned pieces and named regions (body plans brief 3, gate H1), on made-up cases."""
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))

from placement_fixture import cylinder, problem, tube  # noqa: E402

from envelope import occupancy, oracle  # noqa: E402
from placement import board, bodies as bd, rules as rl, runs, solve, verify  # noqa: E402

QUICK = solve.Settings(starts=8, refine=2, push=40, throws=3, rethrow=20, lps=60, more=0)
UP = (np.array([0.0, 0.0, 1.0]), np.radians(5))


def sealed(radius, length, **regions):
    sp = tube(radius, length)
    sp.regions = {k.replace("_", "-"): v for k, v in regions.items()}
    return sp


def go(sp, parts):
    """parts: [(Body fields, [Choice])]."""
    movers = [bd.Body(f"part {i}", f"part-{i}", ch[0].shapes, 5.0, **kw) for i, (kw, ch) in enumerate(parts)]
    p = solve.Problem(sp, movers, [ch for _, ch in parts], [])
    X, s = p.search(0, QUICK)[0]
    rows = verify.margins(p, X)
    return p, X, s, verify.slack(rows), rows


def one(s, region="any", **kw):
    return solve.Choice([(s, np.zeros(3))], region, **kw)


# ---- H1 (a): held ------------------------------------------------------------------------------------------------------------------------

BAR = {"type": "box", "half": [10.0, 200.0, 200.0], "at": [70.0, 0.0, -100.0], "name": "bar"}       # its near face is the plane x = 60


def test_h1a_a_reach_costs_exactly_the_slack_it_moves_the_part_by():
    """A 40 mm radius in a 60 mm tube with a 5 mm shell has 15 mm all round. Its side is 20 mm from the bar: a 10 mm reach moves it 10 mm."""
    c = cylinder(80, 100)
    for reach, want in ((25.0, 15.0), (10.0, 5.0)):
        sp = sealed(60, 200, held={"base": "any", "hold": [BAR], "reach_mm": reach})
        p, X, s, v, rows = go(sp, [({"cone": UP}, [one(c, "held", grip=[(c, np.zeros(3))], reach_mm=reach)])])
        assert v == pytest.approx(want, abs=0.5) and s == pytest.approx(v, abs=1.0)
        h = verify.held(p, X)[0]
        assert h["holder"] == "bar" and h["gap_mm"] <= reach + 0.5
    assert any(r["rule"] == "held" for r in verify.binding(rows))


def test_h1a_only_the_grip_has_to_be_near():
    """The same part held by a plate on its top end, near the upper rim: it goes up, and pays nothing."""
    c, plate = cylinder(80, 60), (cylinder(80, 6), np.array([0.0, 0.0, 33.0]))
    sp = sealed(60, 200, held={"base": "any", "hold": ["upper rim"], "reach_mm": 25.0})
    p, X, s, v, _ = go(sp, [({"cone": UP, "signed": True}, [solve.Choice([(c, np.zeros(3)), plate], "held", grip=[plate], reach_mm=25.0)])])
    assert v == pytest.approx(15.0, abs=0.5)
    assert X[0][1][2] + 36 >= -25.5


# ---- H1 (b): turned and offset pieces ----------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("piece", [{"type": "box", "half": [20, 9, 4], "at": [3, -8, 12], "axis": [1, 0.4, 0.2]}, {"type": "cylinder", "diameter": 30, "length": 12, "at": [0, 5, -9], "axis": [0, 1, 0]}])
def test_h1b_a_turned_piece_is_measured_as_the_oracle_measures_it(piece):
    s, o = rl._local(piece)
    Q = np.random.default_rng(3).uniform(-40, 40, (400, 3))
    want = occupancy.shape_sdf({**s, "offset": o.tolist()})(Q)
    d, g = bd.sdf(s, Q - o)
    assert np.abs(d - want).max() < 0.1
    e = 1e-4
    num = np.stack([(bd.sdf(s, Q - o + e * a)[0] - bd.sdf(s, Q - o - e * a)[0]) / (2 * e) for a in np.eye(3)], axis=1)
    assert np.median(np.abs(num - g)) < 1e-6
    assert np.abs(occupancy.shape_sdf({**s, "offset": o.tolist()})(bd.samples(s, 4.0) + o)).max() < 0.1
    a, b = bd.samples(s, 1.0), oracle.sample_shape(s)
    assert np.allclose(a.min(0), b.min(0), atol=0.6) and np.allclose(a.max(0), b.max(0), atol=0.6)


def test_h1b_the_gradients_hold_for_a_part_with_all_of_it():
    c, plate, drum = cylinder(50, 30), (cylinder(56, 6), np.array([0.0, 0.0, 18.0])), ({"type": "box", "half": [8.0, 4.0, 10.0], "rpy_deg": [20.0, 40.0, 0.0]}, np.array([5.0, 0.0, 30.0]))
    sp = sealed(60, 200, beside={"base": "any", "avoid": [{**cylinder(20, 200), "at": [0, 0, -100]}], "hold": [BAR], "reach_mm": 10.0, "planes": [[0.6, 0.0, 0.8, 10.0]]})
    ch = solve.Choice([(c, np.zeros(3)), plate, drum], "beside", air=[(cylinder(50, 20), np.array([0.0, 0.0, 31.0]))], grip=[plate], reach_mm=10.0)
    other = one(cylinder(30, 30), "beside")
    b = [bd.Body(f"p{i}", f"p{i}", x.shapes, 5.0) for i, x in enumerate((ch, other))]
    p = solve.Problem(sp, b, [[ch], [other]], [])
    X = [(bd.rotation([0.2, 0.1, 0.0]), np.array([12.0, 3.0, -70.0]), 0), (bd.rotation([0.3, -0.5, 0.2]), np.array([4.0, 6.0, -140.0]), 0)]
    v, h, J, *_ = p.contacts(X, 12.0, 1e9)
    for i in range(2):
        for a in range(6):
            D = np.zeros((2, 6))
            D[i, a] = 1e-4
            v2 = p.contacts(p.move(X, D), 12.0, 1e9)[0]
            assert len(v2) == len(v)
            assert np.median(np.abs((v2 - v) / 1e-4 - J[:, i, a])) < 0.05 * (1 if a < 3 else 40)


# ---- H1 (c): tool room -------------------------------------------------------------------------------------------------------------------

def test_h1c_air_keeps_a_part_out_and_lets_other_air_in():
    """200 mm of tube, two 60 mm parts facing each other: 80 mm between them, 75 of it tool room. Each one's air is 5 mm short of the other part,
    and the two airs overlap by 70 mm at no cost. With the airs solid it would be hopeless."""
    c = cylinder(80, 60)
    ch = lambda: [solve.Choice([(c, np.zeros(3))], "any", air=[(cylinder(80, 75), np.array([0.0, 0.0, 67.5]))])]
    down = (np.array([0.0, 0.0, -1.0]), np.radians(5))
    p, X, s, v, rows = go(tube(60, 200), [({"cone": UP, "signed": True, "z_range": (-200, -120)}, ch()), ({"cone": down, "signed": True, "z_range": (-80, 0)}, ch())])
    assert v == pytest.approx(5.0, abs=1.0) and s == pytest.approx(v, abs=1.0)
    assert {r["rule"] for r in verify.binding(rows)} >= {"tool room"}


def test_h1c_air_crosses_a_reserved_room_but_its_part_does_not():
    c = cylinder(80, 60)
    room = bd.Body("room", "room", [(cylinder(100, 60), np.zeros(3))], 0.0, free="none", t=np.array([0.0, 0.0, -30.0]), room=True)
    ch = solve.Choice([(c, np.zeros(3))], "any", air=[(cylinder(80, 100), np.array([0.0, 0.0, 80.0]))])
    p = solve.Problem(tube(60, 200), [bd.Body("m", "m", ch.shapes, 5.0, cone=UP, signed=True)], [[ch]], [room])
    X, s = p.search(0, QUICK)[0]
    assert verify.slack(verify.margins(p, X)) == pytest.approx(15.0, abs=1.0)


# ---- H1 (d): beside a bone or in line with it --------------------------------------------------------------------------------------------

BONE = {"type": "cylinder", "diameter": 20, "length": 200, "at": [0, 0, -100], "name": "bone"}
LIMB = {"beside": {"base": "any", "avoid": [BONE], "hold": [BONE], "reach_mm": 25.0},
        "in-line": {"base": "any", "hold": [{"type": "capsule", "radius": 0.001, "length": 200, "at": [0, 0, -100], "name": "bone line"}], "reach_mm": 15.0, "casing_mm": 4.0}}


def rules_for(regions):
    return {"cage": {"segment": "seg.x"}, "shapes": {}, "segments": {}, "regions": {"seg.tube": regions}}


def motor(d, length, names, **rule):
    return {"id": "motor", "name": "motor", "count": 1, "shape": cylinder(d, length), "clearance_mm": 5.0, "estimate": False,
            "rule": {"role": "near", "tilt": {"axis": [0, 0, 1], "max_deg": 5}, "regions": names, **rule}}


def test_h1d_beside_the_bone_and_in_line_with_it():
    """Beside: 40 mm between the bone's 5 mm and the shell's leaves 30 mm of motor 5 each side. In line: 72 + 2 x 4 mm of casing leaves 15."""
    sp = tube(60, 200)
    sp.regions = LIMB
    for name, d, want in (("beside", 30, 5.0), ("in-line", 72, 15.0)):
        p, _ = rl.build(rl.Content("seg.tube", [motor(d, 60, [name])]), rules_for(LIMB), sp)
        X, s = p.search(0, QUICK)[0]
        rows = verify.margins(p, X)
        assert verify.slack(rows) == pytest.approx(want, abs=1.0), name
        assert s == pytest.approx(verify.slack(rows), abs=1.0)


# ---- the rules file's new words ----------------------------------------------------------------------------------------------------------

def test_a_kit_rides_on_its_motor_with_its_plate_as_the_grip():
    kit = {"id": "motor-mount", "name": "k", "count": 1, "shape": {"volume_l": 0.05}, "clearance_mm": None, "estimate": True, "rule": {"role": "attached", "to": "motor", "pieces": [
        {"type": "cylinder", "diameter": 86, "length": 6, "at": [0, 0, 33], "grip": True}, {"type": "cylinder", "diameter": 30, "length": 21, "at": [0, 0, 46.5]}]}}
    p, _ = rl.build(rl.Content("seg.tube", [motor(80, 60, ["beside"], tool_mm=20), kit]), rules_for(LIMB), None)
    ch = p.choices[0][0]
    assert len(ch.shapes) == 3 and len(ch.grip) == 1 and ch.reach_mm == 25.0
    assert ch.air[0][0]["length"] == 20 and ch.air[0][1].tolist() == [0, 0, 46]
    kit["shape"] = {"volume_l": 0.06}
    with pytest.raises(rl.RulesError, match="motor-mount"):
        rl.build(rl.Content("seg.tube", [motor(80, 60, ["beside"], tool_mm=20), kit]), rules_for(LIMB), None)


def test_a_variant_switches_one_rule_off():
    specs = {"on": {"hold": ["lower rim"], "reach_mm": 25, "planes": [[0, 0, 1, 0]], "wall_mm": 0}}
    off = lambda n: set(rl.region_specs(rules_for(specs), "seg.tube", {"rule_off": n})["on"])
    assert off("held") == {"planes", "wall_mm"} and off("bend") == {"hold", "reach_mm", "wall_mm"} and off("built-in") == {"hold", "reach_mm", "planes"}


def test_a_posed_part_only_chooses_which_way_it_faces():
    r = {"role": "posed", "point": [0, 0, -100], "regions": ["any"], "options": [
        {"name": "wide", "pieces": [{"type": "box", "half": [58, 10, 10], "at": [0, 0, 0]}]}, {"name": "tall", "pieces": [{"type": "box", "half": [10, 10, 58], "at": [0, 0, 0]}]}]}
    t = {"id": "set", "name": "set", "count": 1, "shape": {"volume_l": 0.0464}, "clearance_mm": None, "estimate": True, "rule": r}
    p, _ = rl.build(rl.Content("seg.tube", [t]), rules_for({}), tube(60, 200))
    X, s = p.search(0, QUICK)[0]
    assert p.choices[0][X[0][2]].names == {"set": "tall"} and X[0][1].tolist() == [0, 0, -100]


def test_the_slim_upper_spine_keeps_its_ridge_and_frees_the_rest():
    rules = rl.load(ROOT)
    from bodyplan import load as bload
    from envelope import registry
    old, new = (registry.load(ROOT / "data/envelope/reserved/thorax.yaml") for _ in range(2))
    runs.slim_column(ROOT, new, rules["column"])
    names = [c.name for c in new.components]
    assert "spine_t1_fin" in names and "spine_t9_fin" not in names
    f = lambda reg: (lambda Q: np.min([occupancy.shape_sdf(c.primitive, c.pose)(Q) for c in reg.components], axis=0))
    import json
    levels = json.loads((ROOT / "data/skeleton/spine_column.json").read_text(encoding="utf-8"))["levels"]
    t9 = next(c for c in old.components if c.name == "spine_t9")
    e9 = next(e for e in levels if e["level"] == "T9")
    move = np.array([t9.pose[0] - e9["centre_xz_mm"][0], 0.0, t9.pose[2] - sum(e9["y_mm"]) / 2])
    tips = np.array([[e["spinous_tip"]["mm"][0], -e["spinous_tip"]["mm"][2], e["spinous_tip"]["mm"][1]] for e in levels if e["level"] in rules["column"]["levels"]]) + move
    fins = {c.name: c for c in new.components}
    own = [occupancy.shape_sdf(fins[f"spine_{n.lower()}_fin"].primitive, fins[f"spine_{n.lower()}_fin"].pose)(tips[i:i + 1])[0] for i, n in enumerate(rules["column"]["levels"])]
    assert len(own) == len(tips) and np.abs(own).max() < 1.0            # each fin ends at its own spinous tip (memo 172b: T3's tip lies inside T4's fin, T1 is cut by the neck's plane)
    assert f(new)(tips[-1:])[0] < 0                         # T8's tip lies over T9, which keeps its column
    side = np.array([[old.by_name("spine_t5").pose[0], 35.0, old.by_name("spine_t5").pose[2]]])
    assert f(old)(side)[0] < 0 < f(new)(side)[0]


def test_a_bare_content_keeps_its_question_and_a_mounted_one_is_asked_the_new_ones():
    rules = {"cage": {"segment": "seg.x", "file": "", "rib_depth_mm": 8, "no_hardware": []}, "shapes": {}, "segments": {}, "regions": {"seg.tube": {"by": {"base": "any"}}}}
    t = lambda **r: {"id": "motor", "name": "motor", "count": 1, "shape": cylinder(80, 60), "clearance_mm": 5.0, "estimate": False, "rule": {"role": "float", **r}}
    bare, mounted = rl.Content("seg.tube", [t()]), rl.Content("seg.tube", [t(regions=["by"])])
    assert not bare.mounted and mounted.mounted
    st = solve.Settings()
    doc = {"outcome": "no fit found", "inputs": {"regions": {"by": {"base": "any", "hold": ["lower rim"]}}}}
    assert {"rule_off": "held"} in runs.variants_of(mounted, doc) and {"without": "motor"} in runs.variants_of(mounted, doc)
    assert runs.key(bare, rules, {}, st, None) != runs.key(mounted, rules, {}, st, None)


def test_a_belly_with_its_real_boxes_is_asked_the_two_smaller_ones():
    """Memo 148's levers: a quarter brick for the enclosed converter, the switch and fuse box in two halves, and both. A part without them is asked nothing."""
    c = SimpleNamespace(mounted=True, tenants=[{"id": "dcdc"}, {"id": "switchgear"}])
    small = {"swap": ["dcdc", runs.SMALL_CONVERTER]}
    assert runs.levers_of(c, {"outcome": "no fit found", "inputs": {}}) == [small, {"halves": "switchgear"}, {**small, "halves": "switchgear"}]
    assert runs.levers_of(c, {"outcome": "fits", "inputs": {}}) == []
    assert runs.levers_of(SimpleNamespace(mounted=True, tenants=[{"id": "dcdc"}]), {"outcome": "no fit found", "inputs": {"spine": 1}}) == []
    assert board.say({**small, "halves": "switchgear"}) == "lever: dcdc 70 x 50 x 25 mm, switchgear as two half boxes"


def test_the_union_of_many_pieces_skips_only_what_cannot_matter():
    rng = np.random.default_rng(3)
    shapes = [({"type": "box", "half": list(rng.uniform(5, 40, 3)), "rpy_deg": list(rng.uniform(-90, 90, 3))}, rng.uniform(-80, 80, 3)) for _ in range(9)] + [(cylinder(50, 30), rng.uniform(-80, 80, 3))]
    Q = rng.uniform(-150, 150, (4000, 3))
    d, g = solve._union(shapes, Q)
    every = [bd.sdf(s, Q - o) for s, o in shapes]
    k = np.argmin([e[0] for e in every], axis=0)
    assert np.array_equal(d, np.min([e[0] for e in every], axis=0)) and np.allclose(g, np.stack([e[1] for e in every])[k, np.arange(len(Q))])


def test_the_bellys_planes_are_the_spine_models_stops():
    """The chest's lower face seen from the pelvis and the pelvis's upper face seen from the chest, with L2/3 to L5/S1 at their stops together, from
    data/skeleton/spine_model.json (workbench frame: x forward, y up, z right; the abdomen's own is x - 41.63, -z, y - 1105.69)."""
    import json
    from scipy.spatial.transform import Rotation
    levels = [x for x in json.loads((ROOT / "data/skeleton/spine_model.json").read_text(encoding="utf-8"))["levels"] if x["name"] in ("L2/3", "L3/4", "L4/5", "L5/S1")]
    assert len(levels) == 4
    top, low, ax = 1105.69, 978.78, 41.63
    vec, here = lambda n: np.array([n[0], -n[2], n[1]]), lambda P: np.array([P[0] - ax, -P[2], P[1] - top])
    regions = rl.load(ROOT)["regions"]["seg.abdomen"]
    for k, (axis, sign, stop) in enumerate((("ml", -1, "flex"), ("ml", 1, "ext"), ("ap", 1, "lb"), ("ap", -1, "lb"))):
        A = np.eye(4)
        for x in reversed(levels):                                  # from the pelvis up
            u = np.array(x["frame"][axis], float)
            T, p = np.eye(4), np.array(x["machine"]["pivot_mm"], float)
            T[:3, :3] = Rotation.from_rotvec(sign * np.radians(x["machine"]["stops_deg"][stop]) * u / np.linalg.norm(u)).as_matrix()
            T[:3, 3] = p - T[:3, :3] @ p
            A = A @ T
        B = np.linalg.inv(A)
        for name, M, y, side in (("on the pelvis", A, top, 1.0), ("on the chest", B, low, -1.0)):
            n = side * vec(M[:3, :3] @ [0, 1, 0])
            d = float(n @ here((M @ [ax, y, 0, 1])[:3]))
            got = regions[name]["planes"][k]
            assert np.allclose(got[:3], n, atol=0.01) and got[3] == pytest.approx(d, abs=0.5), (name, stop, n, d)


@pytest.mark.parametrize("a, b, depth", [(cylinder(80, 60), cylinder(80, 60), 30.0), (cylinder(98, 61.7), cylinder(79, 67), 33.5), (cylinder(40, 200), cylinder(80, 60), 30.0),
                                         ({"type": "box", "half": [47.6, 23.6, 43]}, {"type": "box", "half": [47.6, 23.6, 43]}, 23.6),
                                         ({"type": "capsule", "radius": 20, "length": 60}, {"type": "box", "half": [60, 50, 30]}, 30.0)])
def test_two_parts_inside_one_another_read_as_deep_as_they_are(a, b, depth):
    """Memo 148: measured on the parts' outsides alone, two motors about one centre read 0 mm of overlap, so the search hid parts in one another."""
    p = problem(tube(300, 600), [a, b])
    X = [(np.eye(3), np.array([0.0, 0.0, -300.0]), 0) for _ in (a, b)]
    pair = [m["margin_mm"] for m in verify.margins(p, X) if m["rule"] == "part to part"]
    assert min(pair) == pytest.approx(-depth - 5.0, abs=0.5)
    assert p.slack(X, 4.0) == pytest.approx(min(pair), abs=1.0)


def test_memo_136s_measure_hid_one_motor_in_another():
    """The bare contents keep that measure, so that their run files stay what they say: two like motors about one centre ask only their 5 mm gap."""
    p = problem(tube(300, 600), [cylinder(80, 60), cylinder(80, 60)])
    X = [(np.eye(3), np.array([0.0, 0.0, -300.0]), 0) for _ in range(2)]
    p.core = False
    assert min(m["margin_mm"] for m in verify.margins(p, X) if m["rule"] == "part to part") == pytest.approx(-5.0, abs=0.1)
