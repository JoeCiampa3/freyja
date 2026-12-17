"""Schema and tag sanity for package/data/materials.json (dg-007 materials worker). Offline, fast."""
import importlib.util
import json
import os

G = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
SCRIPT = os.path.join(G, "package", "scripts", "materials.py")
JSON = os.path.join(G, "package", "data", "materials.json")
TAGS = ("primary", "fetch-summary", "carried", "derived", "unsourced", "[design]")


def _load_script():
    spec = importlib.util.spec_from_file_location("dg007_materials", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_committed_json_matches_script():
    mod = _load_script()
    with open(JSON, encoding="utf-8") as f:
        committed = json.load(f)
    assert committed == json.loads(json.dumps(mod.build())), "materials.json is stale: rerun materials.py"


def test_contract_keys():
    d = json.load(open(JSON, encoding="utf-8"))
    assert d["schema"] == "dg-007-materials/1"
    for k in ("materials", "pivot_cup_verdict", "pads", "cf_on_cf", "cable", "shop", "gaps"):
        assert k in d
    for metal in ("al_6061_t6", "al_7075_t6"):
        for p in ("yield_mpa", "uts_mpa", "e_gpa", "fatigue_5e8_mpa"):
            assert isinstance(d["materials"][metal][p]["value"], (int, float))
            assert d["materials"][metal][p]["tag"] in TAGS
    assert set(d["cable"]["steel_7x19"]["mbl_kn"]) == {"3.0", "4.0"}
    assert d["shop"]["machines"]["lathe"]["value"] is False


def test_every_prop_tagged():
    d = json.load(open(JSON, encoding="utf-8"))
    for key, mat in d["materials"].items():
        for name, p in mat["props"].items():
            assert p["tag"] in TAGS, (key, name, p["tag"])
            assert p["source"], (key, name)
            if p["tag"] == "fetch-summary":
                assert p["source"] in d["sources"], (key, name)
    # nothing in this round may claim primary for a maker number
    for key, mat in d["materials"].items():
        for name, p in mat["props"].items():
            if p["tag"] == "primary":
                assert p["source"].startswith("ADR"), (key, name)


def test_verdict_is_computed():
    d = json.load(open(JSON, encoding="utf-8"))
    for r in d["pivot_cup_verdict"]:
        if r["ratio_at_9_6"] is None or r["ratio_at_14_0"] is None:
            assert r["passes"] is None
        else:
            assert r["passes"] == (r["ratio_at_9_6"] <= 1 and r["ratio_at_14_0"] <= 1)
            assert abs(r["ratio_at_9_6"] - 9.6 / r["long_term_allow_mpa"]) < 1e-3 * r["ratio_at_9_6"]
    pom = d["pivot_cup_verdict"][0]
    assert pom["material"].startswith("pom_c")
    assert 0.8 < pom["ratio_at_9_6"] < 0.85 and pom["passes"] is True
    assert pom["passes_spring_36pct"] is False and pom["passes_spring_58pct"] is False


def test_scallop_geometry():
    mod = _load_script()
    # small-stepover approximations: flat s^2/(8r); dome s^2/8 (1/r + 1/R); cup s^2/8 (1/r - 1/R)
    R, r, s = 12.0, 3.0, 0.05
    assert abs(mod.scallop(R, r, s, "flat") - s * s / (8 * r)) < 1e-7
    assert abs(mod.scallop_convex(R, r, s) - s * s / 8 * (1 / r + 1 / R)) < 1e-7
    assert abs(mod.scallop(R, r, s, "concave") - s * s / 8 * (1 / r - 1 / R)) < 1e-7
