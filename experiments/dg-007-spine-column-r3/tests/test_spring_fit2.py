"""dg-007 spring_fit2: rerun the core on two levels and one evaluation, and check the committed JSON's headline numbers and gates."""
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
    return json.loads((DATA / "spring_fit2.json").read_text(encoding="utf-8")), json.loads((DATA / "spring_set.json").read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def rerun():
    import spring_fit2 as F
    inp = F.load_inputs()
    geos, surveys, _, _ = F.geometry(inp, names=["T10/11", "L4/5"])
    cat = F.catalogue_plus(inp["cat"])
    E, arr = F.elements(cat)
    sh = F.S.load_shares(basis="round2")
    lv = F.side_levers(inp["levers_back"])
    Kf, Kb, Ks = F.S.target_stiffness(1200.0, sh, lv)
    th = F.ranges(sh)
    out = {}
    for name in ("T10/11", "L4/5"):
        i = inp["names"].index(name)
        out[name] = F.fit_level(name, surveys[name], 1200.0, (Kf[i], Kb[i], Ks[i]), th[i], arr, F.FE_PREF["best_fit"])
    return F, out


def test_contract(committed):
    o, ss = committed
    assert ss["schema"] == "dg-007-spring-set/1" and ss["status"] == "final"
    assert ss["verdict"] in ("fits_and_beats", "fits_not_beats", "fallback")
    for k in ("G1", "G2", "G3", "G4", "G5_cables", "G5_pivot", "G5_spring_life", "nod", "share_25pct", "beats_reference"):
        assert k in ss["gates"]
    assert set(ss["levels"]) == set(o["levels_order"])


def test_verdict_consistent(committed):
    o, ss = committed
    complete = [k for k, v in o["sweep"].items() if v["fits_every_level"]]
    assert (ss["verdict"] == "fallback") == (not complete)
    assert ss["gates"]["G4"]["pass"] is False or complete


def test_fit_rerun_matches(rerun, committed):
    F, out = rerun
    o, _ = committed
    rec = o["sweep"]["plus_32_40|best_fit|1200"]["levels"]
    assert out["T10/11"]["fits"] == rec["T10/11"]["fits"]
    assert out["L4/5"]["fits"] == rec["L4/5"]["fits"]
    if not out["L4/5"]["fits"] and "fe" in out["L4/5"]["misses"]:
        got = out["L4/5"]["misses"]["fe"]["front"]["len_over_mm"]
        assert abs(got - rec["L4/5"]["misses"]["fe"]["front"]["len_over_mm"]) < 0.05


def test_evaluation_reproduces(committed):
    import springlib as S
    o, _ = committed
    key = "plus_32_40|best_fit|1200|no_breakaway"
    ev = S.evaluate(o["evaluations"][key]["set"], sh=S.load_shares(basis="round2"), full=False)
    assert abs(ev["worst_redistribution"]["value"] - o["evaluations"][key]["round2"]["worst_redistribution_deg"]) < 1e-2
    assert abs(ev["worst_chest_shift"]["value"] - o["evaluations"][key]["round2"]["worst_chest_shift_mm"]) < 1e-1
