"""
The Agents tab (agent team brief 2, T8): every Daedalus goal branch and every Heimdall audit branch, as this clone's remote-tracking refs have
them. Read-only and offline: the refs are listed with `git for-each-ref`, files are read with `git show <ref>:<path>` and links are checked
with `git rev-parse --verify`, and nothing here fetches (`fy agents fetch` is the one command that does). A ref's age is its commit's
committer date.

    goal     refs/remotes/origin/exp/daedalus-<goal id>   experiments/<goal id>/status.json (agent-status/1), checked by
                                                          tools/agents/status.problems_of; a file that fails is shown with its problems
    audit    refs/remotes/origin/audit/<n>                the newest docs/audits/audit<N>-<slug>.md, its "## Ranked findings" table
                                                          (docs/agents/heimdall-prompt.md defines the format)

Imports neither mujoco nor adsk.
"""
from __future__ import annotations

import json
import re
import subprocess
import time
from datetime import datetime

from agents import status as agent_status

REMOTE = "refs/remotes/origin/"
GOAL_BRANCH = "exp/daedalus-"
AUDIT_BRANCH = "audit/"
PATTERNS = (REMOTE + GOAL_BRANCH + "*", REMOTE + AUDIT_BRANCH + "*")
GIT_SUBCOMMANDS = ("for-each-ref", "show", "rev-parse", "log", "rev-list")  # read-only; _git refuses any other
FETCH_HINT = "python tools/fy agents fetch"
TOP = 10  # an audit's findings shown in the list: the charter's top ten
VERDICTS = ("upheld", "weakened", "refuted", "untested")  # docs/schemas/agent-status-1.schema.json, $defs.verdict
SHOW_MAX = 1 << 20  # bytes: the largest file the show route returns
GOAL_ID = re.compile(r"^dg-[0-9]{3}-[a-z0-9-]+$")
BRANCH_NAME = re.compile(r"^(exp/daedalus-dg-[0-9]{3}-[a-z0-9-]+|audit/[A-Za-z0-9._-]+)$")
AUDIT_FILE = re.compile(r"^audit([0-9]+)(?:-[a-z0-9-]+)?\.md$")
AUDIT_COLUMNS = ("rank", "criterion", "location", "evidence", "severity", "owner")
SEVERITIES = ("high", "medium", "low")
CRITERIA = ("1", "2", "3", "4", "5")


class GitError(Exception):
    pass


def _git(root, *args, ok=(0,)) -> subprocess.CompletedProcess:
    if not args or args[0] not in GIT_SUBCOMMANDS:
        raise ValueError(f"agentsview runs no git {args[:1]}")
    r = subprocess.run(["git", *args], cwd=root, capture_output=True)
    if r.returncode not in ok:
        raise GitError(r.stderr.decode("utf-8", "replace").strip() or f"git {args[0]} exited {r.returncode}")
    return r


def age_text(seconds) -> str:
    s = max(0, int(seconds))
    if s < 60:
        return "just now"
    if s < 3600:
        return f"{s // 60} min"
    if s < 86400:
        return f"{s // 3600} h"
    d, h = divmod(s // 3600, 24)
    return f"{d} d {h} h" if h else f"{d} d"


def _dated(info: dict, now: float) -> dict:
    age = now - datetime.fromisoformat(info["date"]).timestamp()
    return {**info, "age_s": int(age), "age": age_text(age)}


def refs(root) -> list[dict]:
    """Every goal and audit remote-tracking ref: {ref, branch, kind, commit, date}, goals then audits, each sorted by branch name."""
    out = _git(root, "for-each-ref", "--format=%(refname)%00%(objectname)%00%(committerdate:iso-strict)", *PATTERNS).stdout
    rows = []
    for line in out.decode("utf-8", "replace").splitlines():
        ref, commit, date = line.split("\0")
        branch = ref[len(REMOTE):]
        kind = "goal" if branch.startswith(GOAL_BRANCH) else "audit"
        rows.append({"ref": ref, "branch": branch, "kind": kind, "commit": commit, "date": date})
    return sorted(rows, key=lambda r: (r["kind"] != "goal", r["branch"]))


def _ref_info(root, branch: str) -> dict | None:
    """One goal or audit branch's ref, without listing: None when the clone has no such remote-tracking ref."""
    ref = REMOTE + branch
    r = _git(root, "log", "-1", "--format=%H%x00%cI", ref, "--", ok=(0, 128))
    if r.returncode != 0 or not r.stdout.strip():
        return None
    commit, date = r.stdout.decode("utf-8").strip().split("\0")
    return {"ref": ref, "branch": branch, "kind": "goal" if branch.startswith(GOAL_BRANCH) else "audit", "commit": commit, "date": date}


def _show(root, ref: str, path: str) -> bytes | None:
    r = _git(root, "show", f"{ref}:{path}", ok=(0, 128))
    return r.stdout if r.returncode == 0 else None


def _exists(root, ref: str, path: str) -> bool:
    return _git(root, "rev-parse", "--verify", "--quiet", f"{ref}:{path}", ok=(0, 1, 128)).returncode == 0


def _is_blob(root, ref: str, path: str) -> bool:
    """A file, not a directory: the object at ref:path peels to a blob (after the colon git reads the rest as the path, so peel its id)."""
    r = _git(root, "rev-parse", "--verify", "--quiet", f"{ref}:{path}", ok=(0, 1, 128))
    oid = r.stdout.decode("ascii", "replace").strip()
    return r.returncode == 0 and bool(oid) and _git(root, "rev-parse", "--verify", "--quiet", oid + "^{blob}", ok=(0, 1, 128)).returncode == 0


def _load_status(root, info: dict, goal: str) -> tuple[dict | None, list[str]]:
    path = f"experiments/{goal}/status.json"
    raw = _show(root, info["ref"], path)
    if raw is None:
        return None, [f"no {path} on {info['branch']}"]
    try:
        d = json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as e:
        return None, [f"status.json is not JSON: {e}"]
    return d, agent_status.problems_of(d, goal, lambda link: _exists(root, info["ref"], link), root)


def _links(d) -> list[str]:
    if not isinstance(d, dict):
        return []
    out = []
    for it in [*(d.get("approaches") or []), *(d.get("findings") or [])]:
        for link in (it.get("links") or []) if isinstance(it, dict) else []:
            if isinstance(link, str) and link not in out:
                out.append(link)
    return out


def _safe_path(p: str) -> bool:
    return bool(p) and not p.startswith(("/", "\\")) and not re.match(r"^[A-Za-z]:", p) and ".." not in re.split(r"[/\\]", p) \
        and "\0" not in p and ":" not in p


# ---- audits -------------------------------------------------------------------------------------------------------------------------

def newest_audit(names) -> str | None:
    """The newest audit file of a docs/audits/ listing: the largest N of audit<N>[-<slug>].md."""
    found = [(int(m.group(1)), n) for n in names if (m := AUDIT_FILE.match(n))]
    return max(found)[1] if found else None


def _cells(line: str) -> list[str]:
    s = line.strip()
    if s.startswith("|"):
        s = s[1:]
    if s.endswith("|") and not s.endswith("\\|"):
        s = s[:-1]
    return [c.strip().replace("\\|", "|") for c in re.split(r"(?<!\\)\|", s)]


def parse_audit(text: str) -> tuple[list[dict], list[str]]:
    """The audit's "## Ranked findings" table (docs/agents/heimdall-prompt.md): the first table after that heading, columns rank, criterion,
    location, evidence, severity, owner. Returns the rows sorted by rank and the problems found; a table that does not parse gives no rows."""
    lines = text.splitlines()
    try:
        start = next(i for i, ln in enumerate(lines) if ln.strip().lower() == "## ranked findings")
    except StopIteration:
        return [], ["no '## Ranked findings' section"]
    i = start + 1
    while i < len(lines) and not lines[i].lstrip().startswith("|"):
        if lines[i].startswith("#"):
            return [], ["the '## Ranked findings' section has no table"]
        i += 1
    if i >= len(lines):
        return [], ["the '## Ranked findings' section has no table"]
    head = [c.lower() for c in _cells(lines[i])]
    if tuple(head) != AUDIT_COLUMNS:
        return [], [f"the ranked findings table's columns are {', '.join(head)}, not {', '.join(AUDIT_COLUMNS)}"]
    rows, problems = [], []
    for ln in lines[i + 2:]:
        if not ln.lstrip().startswith("|"):
            break
        c = _cells(ln)
        if len(c) != len(AUDIT_COLUMNS):
            problems.append(f"a row has {len(c)} cells, not {len(AUDIT_COLUMNS)}: {ln.strip()[:80]}")
            continue
        if not c[0].isdigit():
            problems.append(f"rank {c[0]!r} is not a whole number")
            continue
        row = dict(zip(AUDIT_COLUMNS, c))
        row["rank"] = int(c[0])
        rows.append(row)
    if [r["rank"] for r in rows] != list(range(1, len(rows) + 1)):
        problems.append(f"ranks are not 1 to {len(rows)} in order")
    rows.sort(key=lambda r: r["rank"])
    for r in rows:
        if r["criterion"] not in CRITERIA:
            problems.append(f"rank {r['rank']}: criterion {r['criterion']} is not 1 to 5")
        if r["severity"].lower() not in SEVERITIES:
            problems.append(f"rank {r['rank']}: severity {r['severity']} is not high, medium or low")
    return rows, problems


def _audit_summary(root, info: dict) -> dict:
    d = {**info, "file": None, "findings": [], "total": 0, "problems": []}
    listing = _show(root, info["ref"], "docs/audits/")
    names = listing.decode("utf-8", "replace").splitlines()[2:] if listing else []
    name = newest_audit(names)
    if name is None:
        d["problems"] = [f"no docs/audits/audit<N>-<slug>.md on {info['branch']}"]
    else:
        d["file"] = f"docs/audits/{name}"
        rows, problems = parse_audit(_show(root, info["ref"], d["file"]).decode("utf-8", "replace"))
        d.update(findings=rows[:TOP], total=len(rows), problems=problems)
    merged = _git(root, "rev-list", "--count", f"{REMOTE}main..{info['ref']}", "--", ok=(0, 128))
    d["merged"] = merged.returncode == 0 and merged.stdout.strip() == b"0"
    return d


# ---- the routes' documents ----------------------------------------------------------------------------------------------------------

def list_doc(root, now: float | None = None) -> dict:
    now = time.time() if now is None else now
    goals, audits = [], []
    for info in refs(root):
        if info["kind"] == "goal":
            goal = info["branch"][len(GOAL_BRANCH):]
            d, problems = _load_status(root, info, goal)
            dd = d if isinstance(d, dict) else {}
            aps = [a for a in dd.get("approaches") or [] if isinstance(a, dict)]
            verdicts = dict.fromkeys(VERDICTS + ("none",), 0)  # Athena's word on each approach, for the home page's cards (memo 122)
            for a in aps:
                v = a.get("athena")
                verdicts[v if v in VERDICTS else "none"] += 1
            goals.append({**_dated(info, now), "goal": goal, "title": dd.get("title"), "phase": dd.get("phase"),
                          "rounds": dd.get("rounds"), "approaches": len(dd.get("approaches") or []), "problems": problems,
                          "verdicts": verdicts, "models": dd.get("models") if isinstance(dd.get("models"), dict) else {}})
        else:
            audits.append(_dated(_audit_summary(root, info), now))
    return {"goals": goals, "audits": audits, "fetch": FETCH_HINT}


def goal_doc(root, goal: str, now: float | None = None) -> tuple[int, dict]:
    now = time.time() if now is None else now
    if not GOAL_ID.match(goal or ""):
        return 400, {"error": "a goal id is dg-NNN-<slug>"}
    info = _ref_info(root, GOAL_BRANCH + goal)
    if info is None:
        return 404, {"error": f"no {REMOTE}{GOAL_BRANCH}{goal} in this clone; {FETCH_HINT} fetches the goal branches"}
    d, problems = _load_status(root, info, goal)
    links = {p: (_safe_path(p) and _exists(root, info["ref"], p)) for p in _links(d)}
    return 200, {**_dated(info, now), "goal": goal, "path": f"experiments/{goal}/status.json", "status": d, "problems": problems,
                 "links": links}


def show_doc(root, branch: str, path: str) -> tuple[int, dict]:
    """A file at a goal or audit branch, for the links the file view cannot follow (it reads the working tree only)."""
    if not BRANCH_NAME.match(branch or "") or ".." in branch:
        return 400, {"error": "ref is a goal branch (exp/daedalus-<id>) or an audit branch (audit/<n>)"}
    if not _safe_path(path or ""):
        return 400, {"error": "path is a repo-relative path"}
    info = _ref_info(root, branch)
    if info is None:
        return 404, {"error": f"no {REMOTE}{branch} in this clone"}
    raw = _show(root, info["ref"], path) if _is_blob(root, info["ref"], path) else None
    if raw is None:
        return 404, {"error": f"no file {path} on {branch}"}
    if len(raw) > SHOW_MAX:
        return 413, {"error": f"{path} is {len(raw)} bytes; this view shows at most {SHOW_MAX}"}
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return 415, {"error": f"{path} is not UTF-8 text"}
    return 200, {"branch": branch, "ref": info["ref"], "commit": info["commit"], "date": info["date"], "path": path, "text": text,
                 "size": len(raw)}
