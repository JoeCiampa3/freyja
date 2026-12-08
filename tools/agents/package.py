"""`fy agents package <goal-id>`: Athena's scratch copy, its manifest and her prompt (agent team brief 2, Decision 3 and T5).

It commits nothing. It exports the goal branch's HEAD with `git archive` (a plain tree, no `.git`, so no history through which the ledger
could be read) into a scratch directory beside the repo, dropping every file `excluded_by` names before it reaches the disk. It then
scans what it wrote for anything forbidden and refuses the package if it finds one, writes the manifest (`agent-manifest/1`) and the
prompt into the goal's `reviews/` (uncommitted; Daedalus commits them with the review) and returns the prompt, which is
docs/agents/athena-prompt.md with only FIELDS filled. Daedalus passes that prompt verbatim to a fresh subagent on the ticket's
athena_model. Only the goal directory is listed file by file in the manifest; the rest of the tree is counted and hashed as a path list.

`--plant` (the toy run only, brief 1 T8): on round 1, applies tools/agents/plants/<goal>.yaml to the scratch copy, never to the branch."""
from __future__ import annotations

import fnmatch
import hashlib
import io
import json
import re
import shutil
import subprocess
import tarfile
from dataclasses import dataclass
from pathlib import Path

import yaml

FIELDS = ("goal_id", "commit", "scratch", "ticket", "proposal", "package", "review")
TEMPLATE = Path("docs") / "agents" / "athena-prompt.md"
PLANTS = Path("tools") / "agents" / "plants"


class PackageError(RuntimeError):
    pass


class IsolationError(PackageError):
    """A forbidden file reached the scratch copy: an isolation breach (brief 2, Report as a finding)."""


# (pattern, reason); {goal} is the goal id. Patterns are fnmatch globs on the repo-relative POSIX path ('*' crosses '/').
GOAL_RULES = (
    ("experiments/{goal}/ledger.md", "Daedalus's attempt log"),
    ("experiments/{goal}/ideas.md", "Daedalus's idea backlog"),
    ("experiments/{goal}/responses/*", "Daedalus's answers to earlier reviews"),
    ("experiments/{goal}/status.json", "Daedalus's own summary of the goal"),
    ("experiments/{goal}/memos/*", "Daedalus's memos"),
    ("experiments/{goal}/reviews/prompt-*", "the loop's own records"),
    ("experiments/{goal}/reviews/manifest-*", "the loop's own records"),
)
GLOBAL_RULES = (
    ("*.log", "a session log"),
    ("*/logs/*", "a session log"),
    ("logs/*", "a session log"),
    ("*.jsonl", "a session transcript"),
    ("*transcript*", "a session transcript"),
    ("tools/agents/plants/*", "a planted flaw"),
    ("tools/agents/*", "the loop's own tooling (it names the plant mechanism)"),
    ("tests/test_agents.py", "the loop's own tests"),
    ("tests/agents_toy_*", "the toy goal's independent check"),
    ("docs/briefs/architecture/agent-team-*", "describes the referee loop and its planted flaw"),
    ("docs/memos/*agent-team*", "reports on the referee loop"),
)
# docs/agents/: Athena's copy keeps only her own prompt template and the frozen list her prompt points to
DOCS_AGENTS_KEPT = ("docs/agents/athena-prompt.md", "docs/agents/frozen.md")
FORBIDDEN_NAMES = ("ledger.md", "ideas.md")
FORBIDDEN_DIRS = ("responses", "logs")


def excluded_by(rel: str, goal: str) -> str | None:
    """The reason `rel` stays out of Athena's copy, or None."""
    for pat, why in GOAL_RULES:
        if fnmatch.fnmatchcase(rel, pat.format(goal=goal)):
            return why
    if rel.startswith("experiments/") and not rel.startswith(f"experiments/{goal}/"):
        return "another goal's files"
    if rel.startswith("docs/agents/") and rel not in DOCS_AGENTS_KEPT:
        return "the other roles' charters and notes on the loop"
    for pat, why in GLOBAL_RULES:
        if fnmatch.fnmatchcase(rel, pat):
            return why
    return None


def forbidden(rel: str) -> bool:
    """The independent scan after the export (G-A1): no ledger, ideas, responses, logs or transcripts anywhere, plant files and goal notes."""
    parts = rel.split("/")
    name = parts[-1]
    return (name in FORBIDDEN_NAMES or any(d in parts[:-1] for d in FORBIDDEN_DIRS) or name.endswith((".log", ".jsonl"))
            or "transcript" in name or rel.startswith("tools/agents/plants/")
            or (rel.startswith("experiments/") and len(parts) > 2 and (name == "status.json" or parts[2] == "memos")))


@dataclass
class Result:
    scratch: Path
    manifest: dict
    prompt: str


def git(root: Path, *args, binary=False):
    r = subprocess.run(["git", *args], cwd=root, capture_output=True, check=False)
    if r.returncode != 0:
        raise PackageError(f"git {' '.join(args)}: {r.stderr.decode(errors='replace').strip()}")
    return r.stdout if binary else r.stdout.decode().strip()


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def render(template: str, fields: dict) -> str:
    names = set(re.findall(r"\{\{(\w+)\}\}", template))
    unknown = names - set(FIELDS)
    if unknown:
        raise PackageError(f"the template names fields that are not allowed: {sorted(unknown)}")
    missing = set(FIELDS) - set(fields)
    if missing:
        raise PackageError(f"no value for {sorted(missing)}")
    return re.sub(r"\{\{(\w+)\}\}", lambda m: str(fields[m.group(1)]), template)


def check_prompt(prompt: str, template: str, fields: dict) -> bool:
    """True when `prompt` is `template` with only FIELDS filled, with these values."""
    return prompt == render(template, fields)


def prompt_fields(manifest: dict, scratch_rel: str) -> dict:
    g = manifest["goal"]
    return {"goal_id": g, "commit": manifest["commit"], "scratch": scratch_rel,
            "ticket": f"docs/briefs/daedalus/{g}.md", "proposal": f"experiments/{g}/proposal.md",
            "package": f"experiments/{g}/package/", "review": f"experiments/{g}/reviews/review-{manifest['round']}.md"}


def next_round(goal_dir: Path) -> int:
    nums = [int(m.group(1)) for p in (goal_dir / "reviews").glob("review-*.md") if (m := re.fullmatch(r"review-([0-9]+)\.md", p.name))]
    return max(nums, default=0) + 1


def _apply_plant(root: Path, scratch: Path, goal: str) -> dict:
    pf = root / PLANTS / f"{goal}.yaml"
    if not pf.is_file():
        raise PackageError(f"--plant: no {(PLANTS / f'{goal}.yaml').as_posix()}")
    raw = pf.read_bytes()
    spec = yaml.safe_load(raw) or {}
    for f in spec.get("files") or []:
        target = scratch / "experiments" / goal / f["path"]
        if not target.is_file():
            raise PackageError(f"--plant: {f['path']} is not in the package")
        target.write_text(target.read_text(encoding="utf-8") + f["append"], encoding="utf-8", newline="\n")
    return {"file": (PLANTS / f"{goal}.yaml").as_posix(), "sha256": sha256(raw)}


def build(root, goal: str, scratch=None, round_no: int | None = None, plant: bool = False, include=()) -> Result:
    root = Path(root).resolve()
    goal_dir = root / "experiments" / goal
    if not goal_dir.is_dir():
        raise PackageError(f"no experiments/{goal}/")
    dirty = git(root, "status", "--porcelain", "--untracked-files=all", "--", f"experiments/{goal}", f"docs/briefs/daedalus/{goal}.md")
    dirty = [ln for ln in dirty.splitlines() if not re.search(r"reviews/(prompt|manifest)-[0-9]+\.(md|json)$", ln)]
    if dirty:
        raise PackageError("the goal has uncommitted changes; commit them first, Athena reviews a commit:\n" + "\n".join(dirty))
    rnd = round_no or next_round(goal_dir)
    if plant and rnd != 1:
        raise PackageError("--plant applies to round 1 only")
    commit = git(root, "rev-parse", "HEAD")
    scratch = Path(scratch) if scratch else root.parent / f"freyja-athena-{goal}-r{rnd}"
    scratch = scratch.resolve()
    if scratch.exists():
        raise PackageError(f"the scratch directory {scratch.name} exists; remove it or pass another")
    try:
        scratch_rel = Path(scratch).relative_to(root.parent).as_posix()
        scratch_rel = f"../{scratch_rel}"
    except ValueError:
        scratch_rel = scratch.name
    for rel in include:
        if excluded_by(rel, goal) or forbidden(rel):
            raise PackageError(f"--include {rel}: a forbidden file")
        if not (root / rel).is_file():
            raise PackageError(f"--include {rel}: no such file")

    tar = tarfile.open(fileobj=io.BytesIO(git(root, "archive", "--format=tar", commit, binary=True)))
    excluded = []
    scratch.mkdir(parents=True)
    for m in tar.getmembers():
        if not m.isfile():
            continue
        why = excluded_by(m.name, goal)
        if why:
            excluded.append({"path": m.name, "rule": why})
            continue
        dest = scratch / m.name
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(tar.extractfile(m).read())
    included = []
    for rel in include:
        dest = scratch / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(root / rel, dest)
        included.append({"path": rel, "sha256": sha256(dest.read_bytes())})
    planted = _apply_plant(root, scratch, goal) if plant else None

    files = sorted(p.relative_to(scratch).as_posix() for p in scratch.rglob("*") if p.is_file())
    bad = [f for f in files if forbidden(f)]
    if bad:
        shutil.rmtree(scratch)
        raise IsolationError("forbidden files reached the scratch copy: " + ", ".join(bad))
    prefix = f"experiments/{goal}/"
    manifest = {
        "schema": "agent-manifest/1", "goal": goal, "round": rnd, "commit": commit, "scratch": scratch_rel,
        "planted": bool(plant), **({"plant": planted} if planted else {}),
        "goal_files": [{"path": f, "sha256": sha256((scratch / f).read_bytes())} for f in files if f.startswith(prefix)],
        "included": included,
        "excluded": sorted(excluded, key=lambda e: e["path"]),
        "tree": {"files": len(files), "paths_sha256": sha256("\n".join(files).encode())},
        "forbidden_found": bad,
    }
    template = (root / TEMPLATE).read_text(encoding="utf-8")
    fields = prompt_fields(manifest, scratch_rel)
    prompt = render(template, fields)
    rd = goal_dir / "reviews"
    rd.mkdir(exist_ok=True)
    (rd / f"prompt-{rnd}.md").write_text(prompt, encoding="utf-8", newline="\n")
    (rd / f"manifest-{rnd}.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8", newline="\n")
    return Result(scratch=scratch, manifest=manifest, prompt=prompt)


def collect(root, goal: str, round_no: int, scratch=None) -> Path:
    """Copy Athena's review-N.md from the scratch copy onto the branch, byte for byte, after checking its verdict table parses."""
    from . import verdicts
    root = Path(root).resolve()
    scratch = Path(scratch) if scratch else root.parent / f"freyja-athena-{goal}-r{round_no}"
    src = scratch / "experiments" / goal / "reviews" / f"review-{round_no}.md"
    if not src.is_file():
        raise PackageError(f"no review-{round_no}.md in the scratch copy")
    verdicts.parse(src.read_text(encoding="utf-8"))
    dest = root / "experiments" / goal / "reviews" / f"review-{round_no}.md"
    if dest.exists():
        raise PackageError(f"{dest.relative_to(root).as_posix()} exists")
    dest.write_bytes(src.read_bytes())
    return dest
