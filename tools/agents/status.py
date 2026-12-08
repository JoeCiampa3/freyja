"""The goal status file, experiments/<id>/status.json (`agent-status/1`, docs/schemas/agent-status-1.schema.json; agent team brief 2, T4).

`check` is `fy agents status-check`: the schema, then what a schema cannot say (the goal matches its directory, approach ids are unique,
every link is a repo-relative path that exists in the working tree)."""
from __future__ import annotations

import copy
import json
import re
from pathlib import Path

import jsonschema

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_PATH = Path("docs") / "schemas" / "agent-status-1.schema.json"


def schema(root: Path | None = None) -> dict:
    base = Path(root) if root is not None and (Path(root) / SCHEMA_PATH).is_file() else ROOT
    return json.loads((base / SCHEMA_PATH).read_text(encoding="utf-8"))


def example(goal: str) -> dict:
    """The schema's example with its goal id replaced by `goal` (links included)."""
    ex = copy.deepcopy(schema()["examples"][0])
    return json.loads(json.dumps(ex).replace(ex["goal"], goal))


def initial(goal: str, title: str, placement: str, models: dict, commit: str) -> dict:
    return {"schema": "agent-status/1", "goal": goal, "title": title, "phase": "p1-explore", "placement": placement,
            "models": dict(models), "approaches": [], "findings": [], "questions": [], "rounds": 0, "clock": {},
            "updated_commit": commit}


def path(root: Path, goal: str) -> Path:
    return Path(root) / "experiments" / goal / "status.json"


def dumps(d: dict) -> str:
    return json.dumps(d, indent=2, ensure_ascii=False) + "\n"


def _bad_link(link: str) -> bool:
    return link.startswith(("/", "\\")) or bool(re.match(r"^[A-Za-z]:", link)) or ".." in Path(link).parts


def check(root: Path, goal: str) -> list[str]:
    p = path(root, goal)
    if not p.is_file():
        return [f"no status.json at experiments/{goal}/status.json"]
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        return [f"status.json is not JSON: {e}"]
    return problems_of(d, goal, lambda link: (Path(root) / link).exists(), root)


def problems_of(d, goal: str, exists, root: Path | None = None) -> list[str]:
    """The status check of a parsed status file: `exists(link)` says whether a repo-relative link exists where the file lives (the working
    tree for `status-check`, a ref for the app's Agents tab, brief 2 T8). The schema is read from `root` when it has one, else this repo's."""
    problems = []
    v = jsonschema.Draft202012Validator(schema(root))
    for err in sorted(v.iter_errors(d), key=lambda e: list(e.absolute_path)):
        where = "/".join(str(x) for x in err.absolute_path) or "(top)"
        problems.append(f"schema: {where}: {err.message}")
    if not isinstance(d, dict):
        return problems
    if d.get("goal") != goal:
        problems.append(f"goal {d.get('goal')!r} is not the directory's goal {goal}")
    seen = set()
    for a in d.get("approaches") or []:
        aid = a.get("id") if isinstance(a, dict) else None
        if aid in seen:
            problems.append(f"approach {aid} twice")
        seen.add(aid)
    items = [*(d.get("approaches") or []), *(d.get("findings") or [])]
    for it in items:
        for link in (it.get("links") or []) if isinstance(it, dict) else []:
            if not isinstance(link, str):
                continue
            if _bad_link(link):
                problems.append(f"link {link} is not a repo-relative path")
            elif not exists(link):
                problems.append(f"link {link} does not exist")
    return problems
