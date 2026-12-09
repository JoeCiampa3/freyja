"""
The CAD workbench (CONVENTIONS section 3, CAD terms, Workbench): Freyja's numbers as a Fusion user-parameter set with short names.

`cad/workbench/workbench.yaml` (`cad-workbench/1`, authored) lists scalars, each from an address or an expression of earlier names, and points, each
three expressions checked against the model joint they stand for. `build` resolves the addresses through the thread's resolver, evaluates every
expression, checks every point (and its mirror) against `sim/models/freyja.xml` at q = 0, and returns the generated `cad/workbench/params.json`
(`cad-workbench-params/1`). The Fusion add-in `cad/workbench/FreyjaWorkbench/` applies that file to the document it names; nothing here talks to
Fusion. Imports neither `mujoco` nor `adsk`.
"""
from __future__ import annotations

import ast
import json
import xml.etree.ElementTree as ET
from pathlib import Path

import jsonschema
import yaml

from thread import inputs as ti

from . import units

REPO = Path(__file__).resolve().parents[2]
SPEC = "cad/workbench/workbench.yaml"
PARAMS = "cad/workbench/params.json"
TABLE = "cad/workbench/PARAMS.md"
MODEL = "sim/models/freyja.xml"
SCHEMA_PATH = REPO / "docs" / "schemas" / "cad-workbench-1.schema.json"
OUT_SCHEMA = "cad-workbench-params/1"
GENERATED_BY = "tools/cad (fy cad workbench)"
OWNER_TAG = "fy:"               # every parameter the add-in owns carries a comment starting with this; it never touches any other parameter
FUSION_UNIT = {"mm": "mm", "deg": "deg", "kg": "kg", "unitless": ""}
FRAME = ("ISB axes on the model's world origin at its zero pose (q = 0), mm: x anterior, y up, z right, origin on the floor under the lumbosacral "
         "joint; Fusion's default Y up. Unsuffixed points are the right side (z positive), <point>_l_* the left")


class WorkbenchError(ValueError):
    """The workbench spec breaks a rule, or a point disagrees with the model; the message lists every problem."""


# ---- expressions ---------------------------------------------------------------------------------------------------------------------------

_BINOPS = {ast.Add: lambda a, b: a + b, ast.Sub: lambda a, b: a - b, ast.Mult: lambda a, b: a * b, ast.Div: lambda a, b: a / b}


def _parse(expr: str) -> ast.AST:
    if not isinstance(expr, str) or not expr.strip():
        raise WorkbenchError(f"{expr!r}: an expression must be non-empty text")
    try:
        tree = ast.parse(expr, mode="eval").body
    except SyntaxError as e:
        raise WorkbenchError(f"{expr!r}: not an expression ({e.msg})") from None
    _check_node(tree, expr, factor=False)
    return tree


def _check_node(node, expr, factor):
    if isinstance(node, ast.Name):
        return
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)) and not isinstance(node.value, bool):
        if not factor:
            raise WorkbenchError(f"{expr!r}: a number may appear only as a factor of * or /, since Fusion would read a bare one in the document's units")
        return
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd)):
        _check_node(node.operand, expr, factor)
        return
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        f = isinstance(node.op, (ast.Mult, ast.Div))
        _check_node(node.left, expr, f)
        _check_node(node.right, expr, f)
        return
    raise WorkbenchError(f"{expr!r}: only names, + - * /, parentheses and numeric factors are allowed")


def names_in(expr: str) -> list:
    """The parameter names an expression reads, in order of first appearance."""
    out = []
    for n in ast.walk(_parse(expr)):
        if isinstance(n, ast.Name) and n.id not in out:
            out.append(n.id)
    return out


def evaluate(expr: str, env: dict) -> float:
    """The value of an expression over `env` ({name: value in the parameter's unit}); WorkbenchError on an unknown name."""
    def ev(n):
        if isinstance(n, ast.Name):
            if n.id not in env:
                raise WorkbenchError(f"{expr!r}: {n.id!r} is not defined before this parameter")
            return env[n.id]
        if isinstance(n, ast.Constant):
            return float(n.value)
        if isinstance(n, ast.UnaryOp):
            v = ev(n.operand)
            return -v if isinstance(n.op, ast.USub) else v
        return _BINOPS[type(n.op)](ev(n.left), ev(n.right))
    return float(ev(_parse(expr)))


# ---- the spec ------------------------------------------------------------------------------------------------------------------------------

def load(root=REPO) -> dict:
    path = Path(root) / SPEC
    doc = yaml.safe_load(path.read_text(encoding="utf-8"))
    problems = check(doc) if isinstance(doc, dict) else ["not a mapping"]
    if problems:
        raise WorkbenchError(f"{SPEC}: " + "; ".join(problems))
    return doc


def check(doc: dict) -> list:
    """Schema errors, then the rules the schema cannot say: one parameter per name, expressions valid and reading only earlier names, mirror names free."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    problems = [f"{'/'.join(str(x) for x in e.absolute_path) or '<root>'}: {e.message}" for e in jsonschema.Draft202012Validator(schema).iter_errors(doc)]
    if problems:
        return problems
    defined = set()
    for s in doc["scalars"]:
        if "expr" in s:
            problems += _expr_problems(s["name"], s["expr"], defined)
        problems += _define(s["name"], defined)
    for p in doc["points"]:
        for ax in "xyz":
            name = f"{p['name']}_{ax}"
            problems += _expr_problems(name, p[ax], defined)
            problems += _define(name, defined)
        if p.get("mirror"):
            for ax in "xyz":
                problems += _define(f"{p['name']}_l_{ax}", defined)
    point_names, seen = {p["name"] for p in doc["points"]}, set()
    for s in doc.get("sketches", []):
        if s["name"] in seen:
            problems.append(f"sketch {s['name']}: defined twice")
        seen.add(s["name"])
        if s.get("offset") is not None and s["offset"] not in defined:
            problems.append(f"sketch {s['name']}: offset {s['offset']!r} is not a parameter")
        problems += [f"sketch {s['name']}: {n!r} is not a point" for n in s["points"] if n not in point_names]
    return problems


def _expr_problems(name, expr, defined) -> list:
    try:
        missing = [n for n in names_in(expr) if n not in defined]
    except WorkbenchError as e:
        return [f"{name}: {e}"]
    return [f"{name}: {expr!r} reads {', '.join(missing)} before it is defined"] if missing else []


def _define(name, defined) -> list:
    if name in defined:
        return [f"{name}: defined twice"]
    defined.add(name)
    return []


def addresses(doc: dict) -> list:
    return sorted({s["address"] for s in doc["scalars"] if "address" in s})


def declaration(doc: dict) -> ti.Inputs:
    return ti.Inputs(addresses(doc), files=[SPEC, MODEL])


# ---- the model's joint centres -------------------------------------------------------------------------------------------------------------

def _vec(text):
    return [float(v) for v in (text or "0 0 0").split()]


def model_joints(path) -> dict:
    """{joint name: [x, y, z] in mm}, the world position of every named joint at q = 0. The model has no body rotations (CONVENTIONS section 3: body
    axes parallel to the world at q = 0), so a joint's position is the sum of its bodies' `pos` plus its own; a body with `quat`, `euler`, `axisangle`,
    `xyaxes` or `zaxis` makes that false and is refused."""
    root = ET.parse(path).getroot()
    out = {}

    def walk(body, origin):
        for key in ("quat", "euler", "axisangle", "xyaxes", "zaxis"):
            if key in body.attrib:
                raise WorkbenchError(f"{path}: body {body.get('name')!r} carries {key}; the workbench assumes unrotated bodies")
        o = [a + b for a, b in zip(origin, _vec(body.get("pos")))]
        for j in body.findall("joint"):
            if j.get("name"):
                out[j.get("name")] = [units.convert(a + b, "m", "mm") for a, b in zip(o, _vec(j.get("pos")))]
        for child in body.findall("body"):
            walk(child, o)

    for top in root.find("worldbody").findall("body"):
        walk(top, [0.0, 0.0, 0.0])
    return out


def to_isb(v) -> list:
    """A model world vector (x anterior, y left, z up) in the workbench's ISB axes (x anterior, y up, z right): the CAD frame's axes, so a part
    designed in its ISB segment frame enters the assembly by translation alone (memo 100b)."""
    return [v[0], v[2], -v[1]]


def left_joint(joint: str) -> str:
    if not joint.endswith("_right"):
        raise WorkbenchError(f"{joint}: a mirrored point needs a right-side joint (name ending _right)")
    return joint[: -len("_right")] + "_left"


# ---- the build -----------------------------------------------------------------------------------------------------------------------------

def _row(name, unit, expression, value, comment, source):
    return {"name": name, "unit": FUSION_UNIT[unit], "expression": expression, "value": round(value, 9) + 0.0,   # + 0.0 turns a negated zero into 0
            "comment": f"{OWNER_TAG} {comment} [{source}]", "source": source}


def build(root=REPO, doc: dict | None = None) -> dict:
    """The generated params document. WorkbenchError when an address does not resolve or a point is off its model joint by more than the spec's `point_tolerance_mm`."""
    root = Path(root)
    doc = doc or load(root)
    decl = declaration(doc)
    env, rows, problems = {}, [], []
    for s in doc["scalars"]:
        if "address" in s:
            try:
                raw = decl.get(root, s["address"])
            except KeyError as e:
                raise WorkbenchError(f"{s['name']}: {e}") from None
            v = units.convert(float(raw), s["address_unit"], s["unit"])
            src = s["address"]
            if s.get("negate"):
                v, src = -v, "-" + src
            rows.append(_row(s["name"], s["unit"], units.format_expression(v, s["unit"]), v, s["comment"], src))
        else:
            v = evaluate(s["expr"], env)
            rows.append(_row(s["name"], s["unit"], s["expr"], v, s["comment"], "expression"))
        env[s["name"]] = v
    joints = model_joints(root / MODEL)
    tol = doc["point_tolerance_mm"]
    checks = []
    for p in doc["points"]:
        right = []
        for ax in "xyz":
            name = f"{p['name']}_{ax}"
            v = evaluate(p[ax], env)
            env[name] = v
            right.append(v)
            rows.append(_row(name, "mm", p[ax], v, f"{p['comment']}, {ax}", f"joint {p['joint']}"))
        sides = [(p["name"], p["joint"], right)]
        if p.get("mirror"):
            lj, left = left_joint(p["joint"]), []
            for ax, expr in zip("xyz", (f"{p['name']}_x", f"{p['name']}_y", f"-{p['name']}_z")):
                name = f"{p['name']}_l_{ax}"
                v = evaluate(expr, env)
                env[name] = v
                left.append(v)
                rows.append(_row(name, "mm", expr, v, f"{p['comment']} (left), {ax}", f"joint {lj}"))
            sides.append((f"{p['name']}_l", lj, left))
        for label, joint, got in sides:
            if joint not in joints:
                problems.append(f"{label}: no joint {joint!r} in {MODEL}")
                continue
            want = to_isb(joints[joint])
            err = max(abs(a - b) for a, b in zip(got, want))
            checks.append({"point": label, "joint": joint, "max_abs_error_mm": float(f"{err:.3g}")})
            if err > tol:
                problems.append(f"{label}: {[round(v, 3) for v in got]} mm against {joint} at {[round(v, 3) for v in want]} mm ({err:.4g} mm off)")
    if problems:
        raise WorkbenchError("points disagree with the model: " + "; ".join(problems))
    sketches = [_sketch(s, env, doc["point_tolerance_mm"]) for s in doc.get("sketches", [])]
    return {"sketches": sketches, "schema": OUT_SCHEMA, "generated_by": GENERATED_BY, "inputs": f"sha256:{decl.hash(root)}", "document": doc["document"],
            "owner_tag": OWNER_TAG, "frame": FRAME, "point_tolerance_mm": tol, "point_checks": checks, "parameters": rows}


def _sketch(s: dict, env: dict, tol: float) -> dict:
    """One joint sketch for the add-in: a plane parallel to the sagittal XY plane at `offset` (a parameter name; None is the XY plane itself), and
    each point's in-plane parameters with its starting position in Fusion's internal cm. WorkbenchError when a point is off the plane."""
    z = env[s["offset"]] if s.get("offset") else 0.0
    pts = []
    for n in s["points"]:
        if abs(env[f"{n}_z"] - z) > tol:
            raise WorkbenchError(f"sketch {s['name']}: {n} is at z = {env[f'{n}_z']:.3f} mm, not on its plane at z = {z:.3f} mm")
        pts.append({"name": n, "x": f"{n}_x", "y": f"{n}_y",
                    "init_cm": [units.mm_to_fusion_length(env[f"{n}_{ax}"]) for ax in "xyz"],
                    "values_mm": [round(env[f"{n}_{ax}"], 9) + 0.0 for ax in "xy"]})
    return {"name": s["name"], "offset": s.get("offset"), "comment": s["comment"], "points": pts}


def render_json(out: dict) -> str:
    return json.dumps(out, indent=1, sort_keys=True, ensure_ascii=False) + "\n"


def render_table(out: dict) -> str:
    lines = [f"<!-- GENERATED by {GENERATED_BY} from {SPEC}, the snapshot and {MODEL} (inputs {out['inputs']}). Do not edit; change the inputs and rebuild. -->",
             "", f"# CAD workbench parameters ({len(out['parameters'])})", "",
             f"Fusion document: **{out['document']}**. Frame: {out['frame']}.", "",
             "| Name | Unit | Expression | Value | Source |", "|---|---|---|---|---|"]
    for r in out["parameters"]:
        lines.append(f"| `{r['name']}` | {r['unit'] or '-'} | `{r['expression']}` | {r['value']:.6g} | {r['source']} |")
    if out.get("sketches"):
        lines += ["", "## Joint sketches (Build Joint Sketches)", "", "| Sketch | Plane | Points |", "|---|---|---|"]
        for s in out["sketches"]:
            lines.append(f"| `fy joints {s['name']}` | {'XY offset by `' + s['offset'] + '`' if s['offset'] else 'XY'} | {', '.join(p['name'] for p in s['points'])} |")
    return "\n".join(lines) + "\n"


def write(root=REPO) -> dict:
    """Build and write params.json and PARAMS.md when their content changed; {path: changed}."""
    root = Path(root)
    out = build(root)
    changed = {}
    for rel, text in ((PARAMS, render_json(out)), (TABLE, render_table(out))):
        p = root / rel
        old = p.read_text(encoding="utf-8") if p.is_file() else None
        changed[rel] = old != text
        if old != text:
            p.write_bytes(text.encode("utf-8"))
    return changed


def stale(root=REPO) -> list:
    """The generated workbench files whose committed content differs from a fresh build."""
    root = Path(root)
    out = build(root)
    bad = []
    for rel, text in ((PARAMS, render_json(out)), (TABLE, render_table(out))):
        p = root / rel
        if not p.is_file() or p.read_text(encoding="utf-8").replace("\r\n", "\n") != text:
            bad.append(rel)
    return bad
