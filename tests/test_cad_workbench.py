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

import numpy as np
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
    bad["scalars"].append({"name": "zp_hjc_l_x", "unit": "mm", "expr": "stature * 0", "comment": "clashes with the mirror"})
    # the clash is found when the mirrored point is defined after the scalar
    assert any("zp_hjc_l_x" in p and "defined twice" in p for p in wb.check(bad))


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
    assert set(checks) == {"zp_" + n for n in ("ljc", "tjc", "cjc", "hjc", "hjc_l", "kjc", "kjc_l", "ajc", "ajc_l", "sjc", "sjc_l", "ejc", "ejc_l", "wjc", "wjc_l")}
    assert max(c["max_abs_error_mm"] for c in checks.values()) <= spec["point_tolerance_mm"] == 0.001


def test_wrong_chain_is_refused(spec):
    """Mutation: the knee one shank length below the hip (instead of one thigh length) must fail the model check."""
    bad = copy.deepcopy(spec)
    knee = next(p for p in bad["points"] if p["name"] == "zp_kjc")
    knee["y"] = "zp_hjc_y - shank_len"
    with pytest.raises(wb.WorkbenchError, match="zp_kjc"):
        wb.build(REPO, bad)


def test_parameter_names_and_tags(built):
    rows = built["parameters"]
    names = [r["name"] for r in rows]
    assert len(names) == len(set(names))
    assert all(r["comment"].startswith(wb.OWNER_TAG) for r in rows)
    assert all(r["unit"] in ("mm", "deg", "kg", "") for r in rows)
    assert {"hjc_x", "hjc_y", "hjc_z", "tjc_y", "zp_hjc_l_z", "mesh_ref_y"} <= set(names)


def test_known_values(built):
    by = {r["name"]: r for r in built["parameters"]}
    # ISB axes (memo 100b): x anterior, y up, z right
    # the zero pose, prefixed zp_ since memo 100d
    # k 1.050687 since the chest lean 3.8 -> 1.0, and the shoulder from the bones (memo 172b); before it k 1.051120 since the abdomen tilt 11.9 -> 3.4 (adr-0048 D3, memo 113b); before it k 1.052736 (the abdomen tilt 16.6 -> 11.9, adr-0040 D4 amendment of 2026-12-09, memo 104b)
    assert by["zp_ljc_y"]["value"] == pytest.approx(969.043793853)        # 969.415949638 at k 1.051120; 860 k + 65.453; was 970.805914326 at k 1.052736, 972.232402745 at k 1.054395
    assert by["zp_hjc_z"]["value"] == pytest.approx(87.8)           # right side: z is right, so positive
    assert by["zp_hjc_y"]["value"] == pytest.approx(969.043793853 - 97.7139021506)        # was 970.805914326 - 97.904457039
    assert by["zp_hjc_x"]["value"] == pytest.approx(43.1497794312)        # 43.1874277489 at k 1.051120; 87 k - 48.26 (adr-0047 D1); was 43.3280404558 at k 1.052736, 56.9373194515 before adr-0047
    assert by["zp_hjc_l_z"]["value"] == pytest.approx(-87.8)
    assert by["zp_hjc_l_z"]["expression"] == "-zp_hjc_z"
    assert by["zp_hjc_l_y"]["expression"] == "zp_hjc_y"
    assert by["zp_kjc_y"]["expression"] == "zp_hjc_y - thigh_len"
    assert by["hip_off_z"]["value"] == pytest.approx(87.8) and by["hip_off_z"]["source"] == "-snapshot#/thigh_right_pos_y"
    assert by["zp_sjc_z"]["value"] == pytest.approx(168.6)        # the bones' joint, memo 172b; 192.470091884 at k 1.051120; was 192.76604051 at k 1.052736, 193.069765699 at k 1.054395
    # the mesh's posture (memo 100d)
    assert by["ljc_z"]["expression"] == "0 mm" and by["mesh_ref_x"]["expression"] == "0 mm"
    assert by["mesh_ref_y"]["value"] == pytest.approx(9.96)       # the original OBJ's sole is 9.96 mm below its origin
    assert by["hjc_z"]["value"] == pytest.approx(87.8) and by["hjc_x"]["value"] == pytest.approx(20.631303893389074 + 21.0)   # adr-0048 D1: the section centroid plus 21 mm; was 20.6313
    assert by["leg_hjc_mx"]["value"] == pytest.approx(20.631303893389074)     # the hip-plane section centroid itself does not move (adr-0048 D2)
    assert by["kjc_z"]["value"] == pytest.approx(138.30905511811022)
    assert by["thigh_len"]["expression"] == "398.210418442 mm"          # 398.37442663 at k 1.051120; was 398.986980836 mm at k 1.052736, 399.615630965 mm at k 1.054395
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
    assert set(sk) == {"midline", "hjc", "kjc", "ajc", "sjc", "ejc", "wjc"}
    assert sk["midline"]["offset"] is None and sk["hjc"]["offset"] == "hjc_z" and sk["wjc"]["offset"] == "wjc_z"
    assert [p["name"] for p in sk["midline"]["points"]] == ["ljc", "tjc", "cjc"]
    hjc = sk["hjc"]["points"][0]
    assert hjc["x"] == "hjc_x" and hjc["y"] == "hjc_y"
    assert hjc["init_cm"] == pytest.approx([units.mm_to_fusion_length(v) for v in (20.631303893389074 + 21.0, 874.2289379187658, 87.8)], abs=1e-9)   # adr-0048 D1


def test_a_point_off_its_sketch_plane_is_refused(spec):
    bad = copy.deepcopy(spec)
    leg = next(s for s in bad["sketches"] if s["name"] == "hjc")
    leg["points"].append("sjc")                     # 193 mm lateral, not on the hip's 87.8 mm plane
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
    plan = wbsync.sketch_plan({"fy joints kjc", "my sketch"}, built["sketches"])
    assert [(a["op"], a["name"]) for a in plan] == [("build", "midline"), ("build", "hjc"), ("skip", "kjc"), ("build", "ajc"), ("build", "sjc"),
                                                    ("build", "ejc"), ("build", "wjc")]
    assert plan[0]["sketch_name"] == "fy joints midline"


# ---- the mesh's posture (memo 100d): each point against the registration it comes from ------------------------------------------------------

def _mesh_frame(by, n):
    """A workbench point back in the envelope's mesh frame (x anterior, y left, z up)."""
    return np.array([by[f"{n}_x"]["value"], -by[f"{n}_z"]["value"], by[f"{n}_y"]["value"]])


@pytest.fixture(scope="module")
def registration():
    from envelope import trial
    inp = trial.load_inputs(REPO, REPO / wb.MESH_SRC)
    return inp, trial.make_registration(inp, trial.find_features(inp), "chords")


def test_mesh_leg_joints_conform_onto_the_model_leg(built, registration):
    """The leg registration maps each mesh-posture leg joint onto one vertical line at the model's lateral, at the model's joint heights."""
    _, reg = registration
    by = {r["name"]: r for r in built["parameters"]}
    P = np.array([_mesh_frame(by, n) for n in ("hjc", "kjc", "ajc")])
    C = reg.apply(P)
    assert np.ptp(C[:, 0]) < 1e-6                                       # one vertical line in x
    assert C[:, 1] == pytest.approx([-87.8] * 3, abs=1e-6)               # the model's right lateral (y left)
    assert C[:, 2] == pytest.approx([by[f"zp_{n}_y"]["value"] for n in ("hjc", "kjc", "ajc")], abs=1e-6)


def test_adr_0048_the_mesh_hjc_point_is_the_section_centroid_plus_the_registrations_hip_line_offset(built, registration):
    """The 21 mm enters the workbench as a parameter read from the registration's output, not a number in an expression (adr-0048 D2)."""
    _, reg = registration
    by = {r["name"]: r for r in built["parameters"]}
    assert by["leg_hjc_ap"]["source"] == "data/envelope/leg_R_trial.json#/registration/hip_ap_offset_mm"
    assert by["leg_hjc_ap"]["value"] == pytest.approx(reg.hip_ap_offset_mm, abs=1e-12) and reg.hip_ap_offset_mm == 21.0
    assert by["hjc_x"]["expression"] == "leg_hjc_mx + leg_hjc_ap"
    assert by["hjc_x"]["value"] == pytest.approx(reg.hjc_sculpt_x_mm, abs=1e-6)


def test_mesh_trunk_joints_are_the_model_in_the_sculpt_stance():
    """Forward kinematics of the model in trunk_joints.json's sculpt-stance pose, moved by its frame constants, gives the mesh-posture LJC, TJC, CJC."""
    import mujoco
    from envelope import offsets, trunk_joints as tj
    d = json.loads((REPO / "data/envelope/trunk_joints.json").read_text(encoding="utf-8"))
    built = wb.build(REPO)
    by = {r["name"]: r for r in built["parameters"]}
    model = offsets.load_model(None)
    data = mujoco.MjData(model)
    data.qpos[:] = tj.stance_qpos(model, d["sculpt_stance"]["pose"])
    mujoco.mj_forward(model, data)
    fr = d["inputs_used"]["frame_constants_mm"]
    hjc = data.xpos[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_BODY, "thigh_right")] * 1000
    for n, j in (("ljc", "lsj_fe"), ("tjc", "tj_fe"), ("cjc", "cj_fe")):
        p = data.xanchor[mujoco.mj_name2id(model, mujoco.mjtObj.mjOBJ_JOINT, j)] * 1000 - hjc
        assert [by[f"{n}_x"]["value"], by[f"{n}_y"]["value"]] == pytest.approx([p[0] - fr["dx"], p[2] - fr["dz"]], abs=0.01)   # json keeps 3 decimals
        assert by[f"{n}_z"]["value"] == 0.0


def test_mesh_arm_joints_are_the_arm_registration_nodes(built):
    d = json.loads((REPO / "data/envelope/arm_bodies.json").read_text(encoding="utf-8"))["registration"]["nodes_mesh_mm"]
    by = {r["name"]: r for r in built["parameters"]}
    for n, node in (("sjc", "sjc"), ("ejc", "elbow"), ("wjc", "wrist")):
        assert _mesh_frame(by, n) == pytest.approx(d[node], abs=1e-6)


def test_converted_mesh_is_the_envelope_mesh_frame(built, registration):
    """The converted OBJ is the envelope's mesh (sole at 0, midline at 0) in workbench axes, vertex for vertex."""
    inp, _ = registration
    V = np.array([[float(v) for v in line.split()[1:]] for line in (REPO / wb.MESH_OUT).read_text(encoding="utf-8").splitlines() if line.startswith("v ")])
    assert V.shape == inp.V.shape == (13380, 3)
    assert V == pytest.approx(np.column_stack([inp.V[:, 0], inp.V[:, 2], -inp.V[:, 1]]), abs=1e-3)
    assert V[:, 1].min() == pytest.approx(0.0, abs=1e-3)


def test_to_isb_goes_through_the_registrys_rotation_not_its_own():
    """Heimdall audit 2, rank 10 (memo 116): the model-to-ISB turn is the inverse of tools/envelope/registry's ISB_TO_SEGMENT, the one
    route CONVENTIONS names for tools/cad, not a third inline copy; so a change to the registry's matrix reaches the workbench."""
    import inspect
    from envelope import registry
    v = [12.5, -3.25, 1001.0]
    assert wb.to_isb(v) == [12.5, 1001.0, 3.25]
    assert np.allclose(registry.isb_to_segment(np.array(wb.to_isb(v)))[0], v)
    assert "ISB_TO_SEGMENT" in inspect.getsource(wb.to_isb)
