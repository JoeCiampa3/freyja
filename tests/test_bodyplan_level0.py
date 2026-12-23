"""tools/bodyplan level 0 (body plans brief 1, T2): the join into body plans, the volume arithmetic, the bands, the single-part screen,
the mass and centre-of-mass numbers, the rank and level0.json, on the synthetic fixture (tests/bodyplan_fixture.py).

The fixture's three body plans, by hand (usable alpha 10 l, beta 2 l; clearance 5 mm):
- rod: cylinder 40 x 90 grown to 50 x 100: pi/4 * 50^2 * 100 = 196349.54 mm^3 = 0.19635 l
- fo.alpha.a + sp.box.alpha: alpha 1 + 4 + 0.19635 + 2 x 0.5 = 6.19635 l (61.963 %), beta 0 l (0 %): clear, worst 61.963
- fo.alpha.a + sp.box.beta:  alpha 2.19635 l (21.963 %), beta 1 l (50 %): clear, worst 50, mean 35.982
- fo.alpha.b + sp.box.beta:  alpha 2.19635 + 0.05 (plate 50 x 50 x 20) = 2.24635 l (22.463 %), beta 50 %: clear, worst 50, mean 36.232
- fo.alpha.b + sp.box.alpha: no plan (fo.alpha.b supports no box split)
"""
import copy
import json
import math
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import bodyplan_fixture as fx  # noqa: E402
from bodyplan import level0, load  # noqa: E402

POLICY = {"fill_clear": 0.75, "fill_tight": 0.85, "clearance_mm": 5.0}

# a made-up model for the centre of mass: mass kg and position mm (x forward, y left, z up)
MODEL = {"bodies": {"alpha": {"mass_kg": 5.0, "pos_mm": [0.0, 0.0, 1000.0]}, "beta": {"mass_kg": 2.0, "pos_mm": [100.0, 0.0, 500.0]},
                    "gamma_right": {"mass_kg": 1.0, "pos_mm": [0.0, -100.0, 0.0]}, "gamma_left": {"mass_kg": 1.0, "pos_mm": [0.0, 100.0, 0.0]}},
         "hash": "fixture"}


@pytest.fixture
def root(tmp_path):
    return fx.make(tmp_path)


def doc_of(root, model=MODEL):
    return level0.build_doc(load.load(root), model)


def plan_by(doc, alpha, box):
    hits = [p for p in doc["plans"] if p["fitouts"]["seg.alpha"] == alpha and p["splits"]["sys.box"] == box]
    assert len(hits) == 1
    return hits[0]


# ---- volume arithmetic

def test_cylinder_by_diameter_and_by_radius():
    want = math.pi / 4 * 50 ** 2 * 100 / 1e6
    assert level0.tenant_volume_l({"primitive": {"type": "cylinder", "diameter": 40, "length": 90}}, POLICY) == pytest.approx(want, rel=1e-12)
    assert level0.tenant_volume_l({"primitive": {"type": "cylinder", "radius": 20, "length": 90}}, POLICY) == pytest.approx(want, rel=1e-12)


def test_capsule_grows_its_radius_only():
    r, length = 15.0, 30.0
    want = (math.pi * r ** 2 * length + 4 / 3 * math.pi * r ** 3) / 1e6
    assert level0.tenant_volume_l({"primitive": {"type": "capsule", "radius": 10, "length": 30}}, POLICY) == pytest.approx(want, rel=1e-12)


def test_box_grows_two_clearances_on_each_edge():
    assert level0.tenant_volume_l({"primitive": {"type": "box", "half": [20, 20, 5]}}, POLICY) == pytest.approx(50 * 50 * 20 / 1e6, rel=1e-12)


def test_a_tenants_own_clearance_wins():
    assert level0.tenant_volume_l({"primitive": {"type": "box", "half": [20, 20, 5]}, "clearance_mm": 0}, POLICY) == pytest.approx(0.016)


def test_count_and_inside_fraction_multiply():
    t = {"primitive": {"type": "box", "half": [20, 20, 5]}, "count": 3, "inside_fraction": 0.5}
    assert level0.tenant_volume_l(t, POLICY) == pytest.approx(0.05 * 3 * 0.5)


def test_volume_l_counts_as_written_times_count_and_ignores_clearance():
    assert level0.tenant_volume_l({"volume_l": 0.6, "count": 2, "clearance_mm": 50}, POLICY) == pytest.approx(1.2)


# ---- bands

@pytest.mark.parametrize("fill,band", [(0.0, "clear"), (75.0, "clear"), (75.001, "tight"), (85.0, "tight"), (85.001, "over")])
def test_band_edges_a_fill_on_a_line_is_in_the_lower_band(fill, band):
    assert level0.band(fill, POLICY) == band


def test_band_edges_end_to_end(root):
    data = copy.deepcopy(fx.SPLITS["sys.box"])
    data["splits"][0]["hosts"]["seg.alpha"][0]["volume_l"] = 5.5          # alpha 1 + 5.5 + 1 + rod
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    rod = copy.deepcopy(fx.SPLITS["sys.rod"])
    rod["splits"][0]["hosts"]["seg.alpha"][0] = {"id": "rod", "name": "Rod", "volume_l": 0.0, "mass_kg": 0.5, "confidence": "known"}
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", rod)
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    assert p["segments"]["seg.alpha"]["fill_pct"] == 75.0 and p["band"] == "clear"
    data["splits"][0]["hosts"]["seg.alpha"][0]["volume_l"] = 6.5
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    assert p["segments"]["seg.alpha"]["fill_pct"] == 85.0 and p["band"] == "tight"


# ---- the join

def test_the_fixture_gives_three_plans_and_the_incompatible_pair_none(root):
    doc = doc_of(root)
    combos = sorted((p["fitouts"]["seg.alpha"], p["splits"]["sys.box"]) for p in doc["plans"])
    assert combos == [("fo.alpha.a", "sp.box.alpha"), ("fo.alpha.a", "sp.box.beta"), ("fo.alpha.b", "sp.box.beta")]
    assert doc["counts"] == {"plans": 3, "clear": 3, "tight": 0, "over": 0, "blocked": 0}
    assert doc["scope"] == ["seg.alpha", "seg.beta"]
    assert doc["subjects_in_play"] == ["jnt.knuckle", "sys.box", "sys.rod"]


def test_the_hand_computed_fills_and_the_rank(root):
    doc = doc_of(root)
    order = [(p["rank"], p["fitouts"]["seg.alpha"], p["splits"]["sys.box"], p["worst_fill_pct"], p["mean_fill_pct"]) for p in doc["plans"]]
    assert order == [(1, "fo.alpha.a", "sp.box.beta", 50.0, 35.982), (2, "fo.alpha.b", "sp.box.beta", 50.0, 36.232),
                     (3, "fo.alpha.a", "sp.box.alpha", 61.963, 30.982)]
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    assert p["segments"]["seg.alpha"]["volume_l"] == 6.1963 and p["segments"]["seg.beta"]["volume_l"] == 0.0
    assert p["worst_segment"] == "seg.alpha"


def test_a_retired_fitout_or_split_makes_no_plan(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.b"])
    fo.update(status="retired", retired_because="fixture")
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.b.yaml", fo)
    data = copy.deepcopy(fx.SPLITS["sys.box"])
    data["splits"][1].update(status="retired", retired_because="fixture")
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.box.yaml", data)
    doc = doc_of(root)
    assert [(p["fitouts"]["seg.alpha"], p["splits"]["sys.box"]) for p in doc["plans"]] == [("fo.alpha.a", "sp.box.alpha")]


def test_a_subject_no_fitout_can_host_leaves_no_plan_and_says_why(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["supports"]["sys.box"] = []
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    a = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    a["supports"]["sys.box"] = []
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.a.yaml", a)
    doc = doc_of(root)
    assert doc["plans"] == [] and doc["counts"]["plans"] == 0


def test_an_open_port(root):
    doc = doc_of(root)
    assert doc["open_ports"] == [{"segment": "seg.gamma", "split": "sp.knuckle.alpha-drives", "subject": "jnt.knuckle"}]


def test_the_max_plans_stop_reports_the_count_and_keeps_no_plan(root):
    fx.write_yaml(root / "bodyplan" / "policy.yaml", dict(fx.POLICY, max_plans=2))
    doc = doc_of(root)
    assert doc["stopped"] == {"count": 3, "max_plans": 2}
    assert doc["plans"] == []
    assert level0.build_cli(root, model=MODEL) == 1


def test_plan_ids_are_the_hash_of_the_sorted_ids(root):
    import hashlib
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    ids = sorted(["fo.alpha.a", "fo.beta.a", "sp.box.alpha", "sp.rod.alpha", "sp.knuckle.alpha-drives"])
    assert p["id"] == "bp." + hashlib.sha256("\n".join(ids).encode()).hexdigest()[:12]


# ---- the single-part screen

def test_the_screen_box_is_length_by_the_widest_widths_less_twice_the_shell(root):
    doc = doc_of(root)
    assert doc["segments"]["seg.alpha"]["box_mm"] == [200.0, 190.0, 110.0]


def test_a_part_that_fits_the_box_passes_and_one_that_does_not_blocks_the_plan(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.b"])
    fo["tenants"].append({"id": "slab", "name": "Slab", "primitive": {"type": "box", "half": [100, 60, 10]}, "mass_kg": 1, "confidence": "known"})
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.b.yaml", fo)
    assert all(p["band"] != "blocked" for p in doc_of(root)["plans"])        # 20 x 120 x 200 fits 110 x 190 x 200
    fo["tenants"].append({"id": "lump", "name": "Lump", "primitive": {"type": "box", "half": [105, 60, 60]}, "mass_kg": 1, "confidence": "known"})
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.b.yaml", fo)
    doc = doc_of(root)
    p = plan_by(doc, "fo.alpha.b", "sp.box.beta")
    assert p["band"] == "blocked"
    assert p["blocked"] == [{"box_mm": [200.0, 190.0, 110.0], "extents_mm": [210.0, 120.0, 120.0], "from": "fo.alpha.b", "segment": "seg.alpha",
                             "tenant": "lump"}]
    assert doc["plans"][-1]["id"] == p["id"]                                    # blocked ranks last
    assert doc["counts"]["blocked"] == 1


def test_a_straddling_part_is_not_screened(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.b"])
    fo["tenants"].append({"id": "lump", "name": "Lump", "primitive": {"type": "box", "half": [105, 60, 60]}, "mass_kg": 1, "confidence": "known",
                          "inside_fraction": 0.5})
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.alpha.b.yaml", fo)
    assert all(p["band"] != "blocked" for p in doc_of(root)["plans"])


# ---- mass, centre of mass, estimate share, heat

def test_mass_against_the_sheet(root):
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    a, b = p["segments"]["seg.alpha"], p["segments"]["seg.beta"]
    assert (a["mass_kg"], a["sheet_mass_kg"], a["mass_diff_kg"]) == (4.3, 5.0, -0.7)
    assert (b["mass_kg"], b["sheet_mass_kg"], b["mass_diff_kg"]) == (0.5, 2.0, -1.5)
    assert p["mass_diff_kg"] == -2.2


def test_the_centre_of_mass_shift(root):
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    bodies = MODEL["bodies"]
    m = sum(b["mass_kg"] for b in bodies.values())
    old = [sum(b["mass_kg"] * b["pos_mm"][i] for b in bodies.values()) / m for i in (0, 2)]
    dm = {"alpha": -0.7, "beta": -1.5}
    new = [(sum(b["mass_kg"] * b["pos_mm"][i] for b in bodies.values()) + sum(d * bodies[k]["pos_mm"][i] for k, d in dm.items())) / (m - 2.2)
           for i in (0, 2)]
    assert p["com_shift_mm"] == {"dx": round(new[0] - old[0], 2), "dz": round(new[1] - old[1], 2)}


def test_no_model_means_no_centre_of_mass_shift_and_says_so(root):
    doc = level0.build_doc(load.load(root), None)
    assert all(p["com_shift_mm"] is None for p in doc["plans"])
    assert "model" in doc["notes"][0]


def test_estimate_share_and_heat(root):
    data = copy.deepcopy(fx.SPLITS["sys.rod"])
    data["splits"][0]["hosts"]["seg.alpha"][0]["heat_w"] = 12.5
    fx.write_yaml(root / "bodyplan" / "splits" / "sys.rod.yaml", data)
    p = plan_by(doc_of(root), "fo.alpha.a", "sp.box.alpha")
    a = p["segments"]["seg.alpha"]
    assert a["estimate_share_pct"] == round(100 * 2.0 / (1 + 4 + 0.19634954084936207 + 1), 3)   # frame 1 l and knuckle units 2 x 0.5 l
    assert a["heat_w"] == 12.5


# ---- determinism and the written file

def test_two_builds_write_identical_files(root):
    assert level0.build_cli(root, model=MODEL) == 0
    first = (root / "bodyplan" / "derived" / "level0.json").read_bytes()
    assert level0.build_cli(root, model=MODEL) == 0
    assert (root / "bodyplan" / "derived" / "level0.json").read_bytes() == first
    d = json.loads(first)
    assert d["generated_by"].startswith("fy bodyplan build") and len(d["inputs"]) == 12
    assert b"\r\n" not in first and str(root) not in first.decode()


def test_the_inputs_hash_moves_with_an_authored_file(root):
    a = doc_of(root)["inputs"]
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["summary"] = "Beta A, reworded."
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    assert doc_of(root)["inputs"] != a


def test_a_validation_problem_builds_no_plans_and_exits_1(root):
    fo = copy.deepcopy(fx.FITOUTS["fo.beta.a"])
    fo["status"] = "maybe"
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.beta.a.yaml", fo)
    doc = doc_of(root)
    assert doc["plans"] == [] and doc["problems"]
    assert level0.build_cli(root, model=MODEL) == 1


# ---- the referee's review: edges the first tests missed

def test_no_scope_means_no_plan_and_says_so(root):
    for f in (root / "bodyplan" / "fitouts").glob("*.yaml"):
        f.unlink()
    doc = doc_of(root)
    assert doc["plans"] == [] and doc["counts"]["plans"] == 0 and "no scope" in " ".join(doc["notes"])


def test_the_stop_counts_by_product_without_enumerating(root):
    fx.write_yaml(root / "bodyplan" / "policy.yaml", dict(fx.POLICY, max_plans=1))
    fo = copy.deepcopy(fx.FITOUTS["fo.alpha.a"])
    for i in range(30):                                                    # 30 extra alpha fit-outs: 33 plans, counted not built
        fo2 = dict(fo, id=f"fo.alpha.x{i}")
        fx.write_yaml(root / "bodyplan" / "fitouts" / f"fo.alpha.x{i}.yaml", fo2)
    assert doc_of(root)["stopped"] == {"count": 3 + 30 * 2, "max_plans": 1}


def test_a_fill_is_banded_as_written_to_0_001_percent():
    assert level0.r_pct(75.0004) == 75.0 and level0.band(level0.r_pct(75.0004), POLICY) == "clear"
    assert level0.band(level0.r_pct(75.0006), POLICY) == "tight"


def test_cylinder_and_capsule_extents_for_the_screen():
    assert level0.extents_mm({"type": "cylinder", "diameter": 90, "length": 81.5}) == [90.0, 90.0, 81.5]
    assert level0.extents_mm({"type": "capsule", "radius": 10, "length": 30}) == [50.0, 20.0, 20.0]
    assert level0.extents_mm({"type": "box", "half": [5, 20, 10]}) == [40.0, 20.0, 10.0]


def test_a_bilateral_segment_in_scope_is_scored_once_per_side_and_moves_both_bodies(root):
    fx.write_yaml(root / "bodyplan" / "fitouts" / "fo.gamma.a.yaml", {
        "schema": "fitout/1", "id": "fo.gamma.a", "segment": "seg.gamma", "status": "proposed", "summary": "Gamma A.", "source": "fixture",
        "supports": {"jnt.knuckle": ["sp.knuckle.alpha-drives"]},
        "tenants": [{"id": "pad", "name": "Pad", "volume_l": 0.1, "count": 2, "mass_kg": 0.1, "confidence": "known"}]})
    doc = doc_of(root)
    assert doc["open_ports"] == [] and "seg.gamma" in doc["scope"]
    p = plan_by(doc, "fo.alpha.a", "sp.box.alpha")
    g = p["segments"]["seg.gamma"]
    assert (g["volume_l"], g["fill_pct"], g["mass_kg"], g["mass_diff_kg"]) == (0.2, 20.0, 0.2, -0.8)
    assert p["mass_diff_kg"] == round(-0.7 - 1.5 - 2 * 0.8, 3)
    bodies = MODEL["bodies"]
    m = sum(b["mass_kg"] for b in bodies.values())
    dm = {"alpha": -0.7, "beta": -1.5, "gamma_right": -0.8, "gamma_left": -0.8}
    old = sum(b["mass_kg"] * b["pos_mm"][2] for b in bodies.values()) / m
    new = (sum(b["mass_kg"] * b["pos_mm"][2] for b in bodies.values()) + sum(d * bodies[k]["pos_mm"][2] for k, d in dm.items())) / (m - 3.8)
    assert p["com_shift_mm"]["dz"] == round(new - old, 2)


def test_the_library_reads_nothing_from_tools_envelope_and_no_npz():
    """The brief's test cost rules, on the code (docstrings excluded): no import of tools/envelope, no .npz path, mujoco only in com.py."""
    import ast
    for f in sorted((ROOT / "tools" / "bodyplan").glob("*.py")):
        tree = ast.parse(f.read_text(encoding="utf-8"))
        docs = {id(n.body[0].value) for n in ast.walk(tree) if isinstance(n, (ast.Module, ast.FunctionDef, ast.ClassDef)) and n.body
                and isinstance(n.body[0], ast.Expr) and isinstance(n.body[0].value, ast.Constant)}
        mods = {a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
        mods |= {n.module or "" for n in ast.walk(tree) if isinstance(n, ast.ImportFrom)}
        assert not any(m.split(".")[0] in ("envelope", "mujoco") for m in mods), (f.name, mods)
        if f.name != "com.py":
            assert "checklib" not in mods, f.name
        strings = [n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str) and id(n) not in docs]
        assert not any(".npz" in t or "tools/envelope" in t for t in strings), f.name
