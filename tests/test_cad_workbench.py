"""
The CAD workbench (tools/cad/workbench.py, cad/workbench/): the spec's rules, the expression evaluator, the check of every point against the model's
joints, freshness of the generated params.json and PARAMS.md, the add-in's sync plan (wbsync.py) and the add-in's static rules. No Fusion needed.

    python -m pytest tests/test_cad_workbench.py
"""
import ast
import copy
import json
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "tools"))
ADDIN = REPO / "cad" / "workbench" / "FreyjaWorkbench"
sys.path.insert(0, str(ADDIN))

from cad import units  # noqa: E402
from cad import workbench as wb  # noqa: E402
import wbsync  # noqa: E402

STDLIB_OK = {"importlib", "os", "sys", "threading", "traceback", "hashlib", "json", "re"}


@pytest.fixture(scope="module")
def spec():
    return wb.load(REPO)


@pytest.fixture(scope="module")
def built(spec):
    return wb.build(REPO, spec)


# ---- expressions -----------------------------------------------------------------------------------------------------------------------------

def test_evaluate_known_answers():
    env = {"a": 2.0, "b": 3.0}
    assert wb.evaluate("a + b", env) == 5.0
    assert wb.evaluate("-a * 0.5 + b", env) == 2.0
    assert wb.evaluate("(a - b) / 2", env) == -0.5
    assert wb.names_in("a + b - a") == ["a", "b"]


@pytest.mark.parametrize("expr", ["a + 10", "10", "sqrt(a)", "a ** 2", "a.b", "a if b else a", "", "a +"])
def test_expression_refusals(expr):
    with pytest.raises(wb.WorkbenchError):
        wb.evaluate(expr, {"a": 1.0, "b": 1.0})


def test_unknown_name_refused():
    with pytest.raises(wb.WorkbenchError, match="not defined"):
        wb.evaluate("a + c", {"a": 1.0})


# ---- the spec ----------------------------------------------------------------------------------------------------------------------------------

def test_spec_is_valid(spec):
    assert wb.check(spec) == []


def test_forward_reference_and_duplicate_are_problems(spec):
    bad = copy.deepcopy(spec)
    bad["scalars"].insert(0, {"name": "early", "unit": "mm", "expr": "thigh_len * 2", "comment": "reads a later name"})
    bad["scalars"].append(dict(bad["scalars"][1]))
    problems = wb.check(bad)
    assert any("early" in p and "before it is defined" in p for p in problems)
    assert any("defined twice" in p for p in problems)


def test_mirror_name_clash_is_a_problem(spec):
    bad = copy.deepcopy(spec)
    bad["scalars"].append({"name": "hjc_l_x", "unit": "mm", "expr": "stature * 0", "comment": "clashes with the mirror"})
    bad["scalars"] = bad["scalars"]
    # the clash is found when the mirrored point is defined after the scalar
    assert any("hjc_l_x" in p and "defined twice" in p for p in wb.check(bad))


def test_schema_rejects_address_without_unit(spec):
    bad = copy.deepcopy(spec)
    del bad["scalars"][0]["address_unit"]
    assert wb.check(bad)


# ---- the model's joints ----------------------------------------------------------------------------------------------------------------------

FIXTURE = """<mujoco><worldbody>
  <body name="a" pos="0 0 1"><joint type="free"/>
    <body name="b" pos="0.1 -0.2 -0.3"><joint name="jb" pos="0 0 0.05"/>
      <body name="c" pos="0 0 -0.4"><joint name="jc"/></body></body></body>
</worldbody></mujoco>"""


def test_model_joints_known_answer(tmp_path):
    p = tmp_path / "m.xml"
    p.write_text(FIXTURE, encoding="utf-8")
    j = wb.model_joints(p)
    assert j["jb"] == pytest.approx([100.0, -200.0, 750.0])
    assert j["jc"] == pytest.approx([100.0, -200.0, 300.0])


def test_model_to_isb_axes():
    assert wb.to_isb([1.0, 2.0, 3.0]) == [1.0, 3.0, -2.0]      # x anterior stays, y up is the model's z, z right is minus the model's y


def test_model_joints_refuse_a_rotated_body(tmp_path):
    p = tmp_path / "m.xml"
    p.write_text(FIXTURE.replace('name="c" pos', 'name="c" euler="0 0 90" pos'), encoding="utf-8")
    with pytest.raises(wb.WorkbenchError, match="euler"):
        wb.model_joints(p)


# ---- the build ---------------------------------------------------------------------------------------------------------------------------------

def test_every_point_matches_its_joint(spec, built):
    checks = {c["point"]: c for c in built["point_checks"]}
    assert set(checks) == {"ljc", "tjc", "cjc", "hjc", "hjc_l", "kjc", "kjc_l", "ajc", "ajc_l", "sjc", "sjc_l", "ejc", "ejc_l", "wjc", "wjc_l"}
    assert max(c["max_abs_error_mm"] for c in checks.values()) <= spec["point_tolerance_mm"] == 0.001


def test_wrong_chain_is_refused(spec):
    """Mutation: the knee one shank length below the hip (instead of one thigh length) must fail the model check."""
    bad = copy.deepcopy(spec)
    knee = next(p for p in bad["points"] if p["name"] == "kjc")
    knee["z"] = "hjc_z - shank_len"
    with pytest.raises(wb.WorkbenchError, match="kjc"):
        wb.build(REPO, bad)


def test_parameter_names_and_tags(built):
    rows = built["parameters"]
    names = [r["name"] for r in rows]
    assert len(names) == len(set(names))
    assert all(r["comment"].startswith(wb.OWNER_TAG) for r in rows)
    assert all(r["unit"] in ("mm", "deg", "kg", "") for r in rows)
    assert {"hjc_x", "hjc_y", "hjc_z", "tjc_y", "hjc_l_z"} <= set(names)


def test_known_values(built):
    by = {r["name"]: r for r in built["parameters"]}
    # ISB axes (memo 100b): x anterior, y up, z right
    assert by["ljc_y"]["value"] == pytest.approx(972.232402745)
    assert by["hjc_z"]["value"] == pytest.approx(87.8)           # right side: z is right, so positive
    assert by["hjc_y"]["value"] == pytest.approx(972.232402745 - 98.0587168331)
    assert by["hjc_x"]["value"] == pytest.approx(56.9373194515)
    assert by["hjc_l_z"]["value"] == pytest.approx(-87.8)
    assert by["hjc_l_z"]["expression"] == "-hjc_z"
    assert by["hjc_l_y"]["expression"] == "hjc_y"
    assert by["kjc_y"]["expression"] == "hjc_y - thigh_len"
    assert by["hip_off_z"]["value"] == pytest.approx(87.8) and by["hip_off_z"]["source"] == "-snapshot#/thigh_right_pos_y"
    assert by["sjc_z"]["value"] == pytest.approx(193.069765699)
    assert by["thigh_len"]["expression"] == "399.615630965 mm"
    assert by["thigh_mass"]["expression"] == "9.49 kg"


def test_address_rows_are_plain_numbers_with_units(built):
    for r in built["parameters"]:
        if r["source"].lstrip("-").startswith("snapshot#/"):
            num, _, unit = r["expression"].partition(" ")
            float(num)
            assert "e" not in num.lower() and unit == r["unit"]


def test_generated_files_are_fresh():
    assert wb.stale(REPO) == [], "run `python tools/fy cad workbench` and commit cad/workbench/params.json and PARAMS.md"


def test_units_kg():
    assert units.convert(9.49, "kg", "kg") == 9.49
    assert units.format_expression(9.49, "kg") == "9.49 kg"
    with pytest.raises(ValueError):
        units.convert(1.0, "m", "kg")


# ---- the add-in's sync plan ----------------------------------------------------------------------------------------------------------------

TAG = "fy:"
WANT = [{"name": "a", "unit": "mm", "expression": "10 mm", "comment": "fy: a [x]"},
        {"name": "b", "unit": "mm", "expression": "a * 2", "comment": "fy: b [x]"},
        {"name": "c", "unit": "deg", "expression": "5 deg", "comment": "fy: c [x]"},
        {"name": "d", "unit": "mm", "expression": "a", "comment": "fy: d [x]"}]


def test_plan_on_an_empty_document_creates_in_order():
    acts = wbsync.plan({}, WANT, TAG)
    assert [(a["op"], a["name"]) for a in acts] == [("create", "a"), ("create", "b"), ("create", "c"), ("create", "d")]


def test_plan_update_keep_conflict_orphan():
    have = {"a": {"expression": "10  mm", "unit": "mm", "comment": "fy: a [x]"},          # same up to whitespace: keep
            "b": {"expression": "a * 3", "unit": "mm", "comment": "fy: b [x]"},           # owned, differs: update
            "c": {"expression": "5 deg", "unit": "deg", "comment": "mine"},               # Joe's: conflict
            "d": {"expression": "a", "unit": "deg", "comment": "fy: d [x]"},              # owned, wrong unit: conflict
            "old": {"expression": "1 mm", "unit": "mm", "comment": "fy: gone"},           # owned, unlisted: orphan
            "joes": {"expression": "2 mm", "unit": "mm", "comment": "my sketch"}}         # Joe's, unlisted: untouched
    acts = wbsync.plan(have, WANT, TAG)
    ops = {a["name"]: a["op"] for a in acts}
    assert ops == {"a": "keep", "b": "update", "c": "conflict", "d": "conflict", "old": "orphan"}
    assert next(a for a in acts if a["name"] == "b") == {"op": "update", "name": "b", "expression": "a * 2"}
    assert wbsync.summary(acts) == "update 1, keep 1, conflict 2, orphan 1"


def test_plan_on_the_real_file_is_idempotent(built):
    rows = built["parameters"]
    have = {r["name"]: {"expression": r["expression"], "unit": r["unit"], "comment": r["comment"]} for r in rows}
    assert {a["op"] for a in wbsync.plan(have, rows, built["owner_tag"])} == {"keep"}


@pytest.mark.parametrize("name,ok", [("Freyja Workbench", True), ("Freyja Workbench v12", True), ("Freyja Workbench copy", False), ("Untitled", False)])
def test_doc_matches(name, ok):
    assert wbsync.doc_matches(name, "Freyja Workbench") is ok


def test_read_params_hash(tmp_path):
    p = tmp_path / "p.json"
    p.write_text('{"x": 1}', encoding="utf-8")
    sha, doc = wbsync.read_params(p)
    assert len(sha) == 64 and doc == {"x": 1}


# ---- the add-in's static rules -------------------------------------------------------------------------------------------------------------

def _imports(path):
    out = set()
    for n in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            out |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom):
            out.add((n.module or "").split(".")[0])
    return out


def test_addin_imports_only_adsk_stdlib_and_wbsync():
    assert _imports(ADDIN / "FreyjaWorkbench.py") <= {"adsk", "wbsync"} | STDLIB_OK
    assert _imports(ADDIN / "wbsync.py") <= STDLIB_OK


def test_addin_never_assigns_value_and_never_saves():
    src = (ADDIN / "FreyjaWorkbench.py").read_text(encoding="utf-8")
    assigned = {t.attr for n in ast.walk(ast.parse(src)) if isinstance(n, ast.Assign) for t in n.targets if isinstance(t, ast.Attribute)}
    assert assigned <= {"expression", "comment", "name", "action"}       # name: the add-in's own new sketches and planes; action: its handlers
    assert ".save(" not in src and "saveAs(" not in src and "deleteMe()" not in src.split("def stop")[0]


def test_sketch_builder_only_adds_and_names():
    """Build Joint Sketches adds planes, sketches, points, dimensions and constraints, and never edits a sketch it did not just make."""
    src = (ADDIN / "FreyjaWorkbench.py").read_text(encoding="utf-8")
    body = src.split("def build_sketches")[1].split("\nclass ")[0]
    assert "sketch_plan(" in body and "deleteMe" not in body and ".save" not in body
    assert "itemByName" not in body                     # it looks sketches up only to skip them


def test_manifest_parses():
    m = json.loads((ADDIN / "FreyjaWorkbench.manifest").read_text(encoding="utf-8"))
    assert m["type"] == "addin" and m["autodeskProduct"] == "Fusion360"


# ---- joint sketches (memo 100c) ----------------------------------------------------------------------------------------------------------

def test_sketches_are_generated(built):
    sk = {s["name"]: s for s in built["sketches"]}
    assert set(sk) == {"midline", "leg", "arm"}
    assert sk["midline"]["offset"] is None and sk["leg"]["offset"] == "hjc_z" and sk["arm"]["offset"] == "sjc_z"
    assert [p["name"] for p in sk["leg"]["points"]] == ["hjc", "kjc", "ajc"]
    hjc = sk["leg"]["points"][0]
    assert hjc["x"] == "hjc_x" and hjc["y"] == "hjc_y"
    assert hjc["init_cm"] == pytest.approx([units.mm_to_fusion_length(v) for v in (56.9373194515, 874.173685912, 87.8)], abs=1e-9)


def test_a_point_off_its_sketch_plane_is_refused(spec):
    bad = copy.deepcopy(spec)
    leg = next(s for s in bad["sketches"] if s["name"] == "leg")
    leg["points"].append("sjc")                     # 193 mm lateral, not on the 87.8 mm plane
    with pytest.raises(wb.WorkbenchError, match="sjc"):
        wb.build(REPO, bad)


def test_a_sketch_naming_an_unknown_point_is_a_problem(spec):
    bad = copy.deepcopy(spec)
    bad["sketches"][0]["points"].append("zzz")
    assert any("zzz" in p for p in wb.check(bad))


@pytest.mark.parametrize("name,value,want", [("hjc_x", 56.9, "hjc_x"), ("a_x", -3.0, "abs(a_x)"), ("ljc_x", 0.0, None), ("t", 1e-12, None)])
def test_dimension_expression(name, value, want):
    assert wbsync.dimension_expression(name, value) == want


def test_sketch_plan_skips_what_exists(built):
    plan = wbsync.sketch_plan({"fy joints leg", "my sketch"}, built["sketches"])
    assert [(a["op"], a["name"]) for a in plan] == [("build", "midline"), ("skip", "leg"), ("build", "arm")]
    assert plan[0]["sketch_name"] == "fy joints midline"
