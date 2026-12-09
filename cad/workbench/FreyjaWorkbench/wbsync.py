"""
The pure half of the Freyja Workbench add-in: which document to act on and what to change in it. Standard library only, so it is tested offline
(tests/test_cad_workbench.py); FreyjaWorkbench.py does the Fusion calls.

The add-in owns exactly the parameters whose comment starts with the owner tag in params.json ("fy:"). It creates a missing one, sets the expression
of an owned one that differs, and never deletes, renames or saves. A parameter of the same name without the tag is Joe's: it is a conflict and is
left alone. An owned parameter the file no longer lists is an orphan: reported, left alone, because a feature may still reference it.
"""
import hashlib
import json
import re

_VERSION_SUFFIX = re.compile(r"\s+v\d+$")


def base_name(doc_name: str) -> str:
    """A document name without Fusion's version suffix ('Freyja Workbench v3' -> 'Freyja Workbench')."""
    return _VERSION_SUFFIX.sub("", (doc_name or "").strip())


def doc_matches(doc_name: str, target: str) -> bool:
    return base_name(doc_name) == target


def read_params(path):
    """(sha256 of the file's bytes, the parsed document)."""
    with open(path, "rb") as f:
        data = f.read()
    return hashlib.sha256(data).hexdigest(), json.loads(data.decode("utf-8"))


def _norm(expr: str) -> str:
    return " ".join((expr or "").split())


def plan(existing: dict, wanted: list, owner_tag: str) -> list:
    """The actions that bring the document's user parameters to `wanted`, in `wanted`'s order (its dependency order), then orphans.

    `existing`: {name: {"expression", "unit", "comment"}} as Fusion reports them. `wanted`: params.json's rows. Each action is a dict with `op`:
    create, update (expression and/or comment differ), keep, conflict (same name, not owned, or owned with another unit) or orphan."""
    actions, listed = [], set()
    for row in wanted:
        name = row["name"]
        listed.add(name)
        have = existing.get(name)
        if have is None:
            actions.append({"op": "create", "name": name, "expression": row["expression"], "unit": row["unit"], "comment": row["comment"]})
            continue
        if not (have.get("comment") or "").startswith(owner_tag):
            actions.append({"op": "conflict", "name": name, "why": "a parameter of this name exists without the owner tag; rename yours or delete it"})
            continue
        if (have.get("unit") or "") != row["unit"]:
            actions.append({"op": "conflict", "name": name, "why": f"unit {have.get('unit')!r} in Fusion, {row['unit']!r} in the repo; delete it to recreate"})
            continue
        change = {}
        if _norm(have.get("expression")) != _norm(row["expression"]):
            change["expression"] = row["expression"]
        if (have.get("comment") or "") != row["comment"]:
            change["comment"] = row["comment"]
        actions.append({"op": "update", "name": name, **change} if change else {"op": "keep", "name": name})
    for name in sorted(existing):
        if name not in listed and (existing[name].get("comment") or "").startswith(owner_tag):
            actions.append({"op": "orphan", "name": name, "why": "owned but no longer in params.json; left in place"})
    return actions


def summary(actions: list) -> str:
    counts = {}
    for a in actions:
        counts[a["op"]] = counts.get(a["op"], 0) + 1
    return ", ".join(f"{k} {counts[k]}" for k in ("create", "update", "keep", "conflict", "orphan") if k in counts) or "nothing to do"


# ---- joint sketches (memo 100c) ----------------------------------------------------------------------------------------------------------

SKETCH_PREFIX = "fy joints "
ZERO_MM = 1e-6          # a coordinate this close to 0 gets no dimension (Fusion refuses a zero-length one): the point is constrained onto the axis instead


def dimension_expression(name: str, value_mm: float):
    """The expression of a sketch dimension from the origin to a point along one axis, or None when the coordinate is zero. Sketch dimensions are
    unsigned distances, so a negative coordinate is dimensioned as abs(name) with the point placed on the negative side."""
    if abs(value_mm) < ZERO_MM:
        return None
    return name if value_mm > 0 else f"abs({name})"


def sketch_plan(existing_sketch_names, sketches: list) -> list:
    """Build each sketch whose name ('fy joints <name>') is not in the document yet; skip the rest. Never rebuilds: delete a sketch to rebuild it."""
    out = []
    for s in sketches:
        full = SKETCH_PREFIX + s["name"]
        out.append({"op": "skip" if full in existing_sketch_names else "build", "name": s["name"], "sketch_name": full})
    return out
