"""dg-007 spring_fit3: rerun the core on the committed inputs (two levels' rooms, the sizing at 1200 N, the springs-off column) and check the
committed JSON's headline numbers and gates."""
import json
import sys
from pathlib import Path

import pytest

G = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(G / "package" / "scripts"))
MESH = G / "inputs" / "meshes"
DATA = G / "package" / "data"

pytestmark = pytest.mark.skipif(not (MESH / "freyja-body-v3-workbench.obj").exists(), reason="meshes absent (G/inputs/meshes)")


@pytest.fixture(scope="module")
def committed():
    return json.loads((DATA / "spring_fit3.json").read_text(encoding="utf-8")), json.loads((DATA / "spring_set.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rerun():
    import spring_fit3 as F3
    names = ["T10/11", "L4/5"]
    inp, objs, skin, geos, cat, E, arr = F3.setup(names)
    sv = {n: F3.survey3(geos[n], inp["raw"][n]) for n in names}
    sh = F3.S.load_shares(basis="round2")
    lv = F3.F.side_levers(inp["levers_back"])
    Kf, Kb, Ks = F3.S.target_stiffness(1200.0, sh, lv)
    th = F3.ranges(sh)
    out = {}
    for n in names:
        i = inp["names"].index(n)
        out[n] = {k: F3.size_level(n, geos[n], sv[n], 1200.0, (Kf[i], Kb[i], Ks[i]), th[i], arr, "couple", k) for k in ("opposed", "push_pull")}
    return F3, inp, sv, out


def test_contract(committed):
    o, ss = committed
    assert ss["schema"] == "dg-007-spring-set/1" and ss["status"] == "final"
    assert ss["verdict"] in ("fits_and_beats", "fits_not_beats", "fallback")
    for k in ("G1", "G2", "G3", "G4", "G5_cables", "G5_pivot", "G5_spring_life", "nod", "share_25pct", "beats_reference"):
        assert k in ss["gates"]
    for k in ("buildable_today", "levels", "results", "fallback", "levers_named", "hypothetical"):
        assert k in ss
    assert set(ss["levels"]) == set(o["levels_order"])
    assert len(ss["levers_named"]) >= 4 + 3
    assert ss["generated_by"].endswith("spring_fit3.py")


def test_verdict_consistent(committed):
    o, ss = committed
    complete = [k for k in o["part2"]["complete"] if "|couple|" in k]
    assert (ss["verdict"] == "fallback") == (not complete)
    if ss["verdict"] == "fallback":
        assert ss["gates"]["G4"]["pass"] is False
        assert ss["fallback"]["used"] is True
        assert "5.43" in ss["fallback"]["shape"] and "NOT memo 121" in ss["fallback"]["shape"]


def test_fallback_numbers_are_part1(committed):
    _, ss = committed
    so = ss["buildable_today"]["springs_off"]["round2_basis"]
    ring = ss["results"]["reference_ring"]["round2_basis"]
    assert so["hang_lean_60"]["redistribution_deg"] > ring["hang_lean_60"]["redistribution_deg"]
    assert so["holds_levels_on_stops_max"] >= 7
    assert abs(ring["hang_lean_60"]["redistribution_deg"] - 5.43) < 0.2


def test_canal_too_small_for_stock_discs(rerun, committed):
    F3, inp, sv, out = rerun
    o, _ = committed
    for n in ("T10/11", "L4/5"):
        got = sv[n]["canal_section"]["largest_room_d_mm"]
        assert abs(got - o["part2"]["canal"][n]["largest_room_d_mm"]) < 0.05
        assert got < 12.5 + F3.cv("canal_extra_mm")


def test_sizing_rerun_matches(rerun, committed):
    F3, inp, sv, out = rerun
    o, _ = committed
    for kind in ("opposed", "push_pull"):
        rec = o["part2"]["sweep"][f"{kind}|couple|1200"]["levels"]
        for n in ("T10/11", "L4/5"):
            assert out[n][kind]["fits"] == rec[n]["fits"]
            m = out[n][kind]["misses"].get("fe", {}).get("front_face", {})
            if "len_over_mm" in m:
                assert abs(m["len_over_mm"] - rec[n]["fe"]["front_face"]["len_over_mm"]) < 0.05
    assert out["L4/5"]["push_pull"]["lb"] is not None          # the L4/5 disc side pair that the best buildable set uses


def test_springs_off_reproduces(committed):
    import springlib as S
    import spring_fit2 as F
    o, ss = committed
    inp = F.load_inputs()
    ev = S.evaluate({"levels": {}, "levers_back_mm": inp["levers_back"], "cable_preload_n": inp["preload_j6"]}, sh=S.load_shares(basis="round2"), full=False)
    want = ss["buildable_today"]["springs_off"]["round2_basis"]
    assert abs(ev["worst_redistribution"]["value"] - want["worst_redistribution_deg"]) < 1e-2
    assert abs(ev["worst_chest_shift"]["value"] - want["worst_chest_shift_mm"]) < 0.1


def test_couple_balances_the_pivot(committed):
    _, ss = committed
    pc = ss["pivot_by_arrangement"]
    assert pc["couple"]["largest_spring_axial_n"] < 1.0
    assert pc["front"]["lowest_N_pivot_n"] < pc["couple"]["lowest_N_pivot_n"]
    assert pc["canal"]["highest_N_pivot_n"] > pc["couple"]["highest_N_pivot_n"]


def test_gates_computed_not_written(committed):
    _, ss = committed
    g = ss["gates"]
    assert g["G4"]["value"]["levels_not_fitting"]
    assert g["share_25pct"]["round2_basis"]["pass"] == (g["share_25pct"]["round2_basis"]["value_pct"] <= 25.0)
    assert g["beats_reference"]["pass"] == (g["beats_reference"]["value"][0] < 5.4 and g["beats_reference"]["value"][1] < 16.0)
