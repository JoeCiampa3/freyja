"""
The front door's digest (thread viewer brief 1, T7): where things stand, what needs Joe, what changed. Every number is read from its owner:
docs/STATE.md (the STATE line), CLAUDE.md (the current briefs), tools/roadmap's derived state (counts, frontier, active leaves, criteria,
problems), the tools/thread build (records, work statuses, warnings, budgets, problems) and git. The answer is stable for a given tree: the
age of the last `fy state` and whether a waiver is past its review date are worked out in the page from the dates given here.
"""
from __future__ import annotations

import re

import yaml

from . import peek

STATE_PATH = "docs/STATE.md"
CLAUDE_PATH = "CLAUDE.md"
WAIVERS_PATH = "checks/waivers.yaml"
NOT_TREE = ("docs/STATE.md", "docs/memos/")  # what fy state's tree key leaves out (CONVENTIONS section 7)
CURRENT_BRIEF = re.compile(r"^Current (\w+) brief: `([^`]+)`", re.M)
SUMMARY_HEADING = "## Decision summary"
COMMITS_SHOWN = 15  # the brief
RECENT_MEMOS = 5  # the newest memos on the builder card (memo 122)


def state_line(text: str):
    """{raw, fields: {base, brief, snapshot, tests, dirty, ...}} from the first line starting `STATE:`, or None."""
    line = next((ln for ln in (text or "").splitlines() if ln.startswith("STATE:")), None)
    if line is None:
        return None
    fields = {}
    for part in line[len("STATE:"):].split(" | "):
        part = part.strip()
        if " " in part:
            k, v = part.split(" ", 1)
            fields[k] = v
    if "brief" in fields:
        fields["briefs"] = dict(p.strip().split(" ", 1) for p in fields["brief"].split(",") if " " in p.strip())
    return {"raw": line, "fields": fields}


def decision_summary(text: str):
    """The memo's `## Decision summary` section, exactly (heading excluded), or None."""
    if SUMMARY_HEADING not in (text or ""):
        return None
    lines = text.split("\n")
    try:
        start = next(i for i, ln in enumerate(lines) if ln.rstrip() == SUMMARY_HEADING)
    except StopIteration:
        return None
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return "\n".join(lines[start + 1:end]).strip("\n")


def memo_order(mid: str):
    m = re.fullmatch(r"memo([0-9]+)([a-z]?)", mid)
    return (int(m.group(1)), m.group(2)) if m else (-1, "")


def stamp_command(root, b, work: str) -> str:
    """The command that stamps a work item: `fy cad stamp <part>` when it is of a bound CAD part, else `fy thread stamp`."""
    r = b.store.records.get(work, {})
    of = r.get("of")
    if isinstance(of, str) and of.startswith("part.") and (root / "cad" / "bindings" / f"{of}.yaml").is_file():
        return f"python tools/fy cad stamp {of}"
    return f"python tools/fy thread stamp {work}"


def digest(app) -> dict:
    idx = app.repo()
    root = app.root
    text = lambda p: app.peeks.text(p)
    out = {"problems": list(idx.problems)}

    # -- where things stand
    st = state_line(text(STATE_PATH) or "")
    state_date = None
    changed = []
    if idx.is_git:
        from .repo import git
        state_date = (git(root, "log", "-1", "--format=%cI", "--", STATE_PATH) or "").strip() or None
        base = st["fields"].get("base") if st else None
        if base:
            diff = git(root, "diff", "--name-only", base, "HEAD")
            changed = sorted(set((diff or "").split()) | set(idx.dirty) | set(idx.untracked))
            changed = [p for p in changed if not p.startswith(NOT_TREE)]
    claude = text(CLAUDE_PATH) or ""
    briefs = [{"track": t.lower(), "path": p, "tracked": idx.lookup(p) is not None} for t, p in CURRENT_BRIEF.findall(claude)]
    memos = app.peeks.memos()
    newest = max(memos, key=memo_order) if memos else None
    newest_text = text(memos[newest]) if newest else None
    recent = []  # the builder card: the newest memos, newest first (memo 122)
    for m in sorted(memos, key=memo_order, reverse=True)[:RECENT_MEMOS]:
        recent.append({"id": m, "path": memos[m], "title": peek.first_heading(text(memos[m]) or "") or m})
    out["standing"] = {"state": st, "state_date": state_date, "head": idx.head, "changed_since_state": {"count": len(changed), "files": changed[:20]},
                       "briefs": briefs, "newest_memo": {"id": newest, "path": memos[newest], "title": peek.first_heading(newest_text) or newest} if newest else None,
                       "recent_memos": recent}

    rm = app.roadmap.backend.snapshot().rm
    if rm is not None:
        live = [i for i in rm.nodes if not rm.nodes[i].superseded]
        leaves = [i for i in live if rm.kind(i) == "leaf"]
        active = sorted(i for i in leaves if rm.nodes[i].active)
        out["standing"]["roadmap"] = {"nodes": rm.node_count, "superseded": rm.superseded_count, "counts": dict(sorted(rm.counts.items())),
                                      "frontier": len(rm.frontier), "active": [{"id": i, "title": rm.nodes[i].title, "status": rm.status(i)} for i in active],
                                      "errors": len(rm.errors), "warnings": len(rm.warnings)}
    b = app.thread.get() if app.thread.has_thread() else None
    if b is not None:
        by_kind = {}
        for r in b.recs.values():
            by_kind[r["kind"]] = by_kind.get(r["kind"], 0) + 1
        rework = sorted(i for i, w in b.work.items() if w["status"] in ("stale", "drifted", "unknown"))
        out["standing"]["thread"] = {"records": len(b.recs), "by_kind": dict(sorted(by_kind.items())), "work_items": len(b.work), "rework": len(rework),
                                     "errors": len(b.errors), "warnings": len(b.warnings)}

    # -- what needs Joe
    need = {"decision_summary": None, "proposed_decisions": [], "manual_leaves": [], "awaiting_stamps": [], "rework": [], "unsourced": [],
            "budgets_over": [], "waivers": [], "roadmap_problems": [], "thread_problems": []}
    if newest_text:
        need["decision_summary"] = {"memo": newest, "path": memos[newest], "markdown": decision_summary(newest_text)}
    if b is not None:
        cites = {}
        if rm is not None:
            for i, n in rm.nodes.items():
                dw = n.done_when or {}
                if dw.get("type") == "decision":
                    cites.setdefault(dw.get("record"), []).append(i)
        for d in sorted(b.store.decisions, key=lambda d: d["id"]):
            if d["status"] == "proposed":
                need["proposed_decisions"].append({"id": d["id"], "path": d["path"], "title": peek.decision_title(d, app.root),
                                                   "nodes": sorted(cites.get(d["path"], []))})
        for i in sorted(rework):
            w = b.work[i]
            need["rework"].append({"id": i, "status": w["status"], "moved": len(w["moved"]), "stamp": w["stamp"], "command": stamp_command(root, b, i)})
        need["unsourced"] = [i.to_dict() for i in b.warnings if i.code == "unsourced-consumption"]
        for sid, m in sorted(b.budgets["segments"].items()):
            if m["over"]:
                need["budgets_over"].append({"segment": sid, "target_kg": m["target_kg"], "claimed_kg": m["claimed_kg"], "remaining_kg": m["remaining_kg"]})
        if b.budgets["body"]["over"]:
            bd = b.budgets["body"]
            need["budgets_over"].append({"segment": "whole body", "target_kg": bd["target_kg"], "claimed_kg": bd["claimed_kg"], "remaining_kg": None})
        need["thread_problems"] = [i.to_dict() for i in sorted(b.issues, key=lambda i: (i.level, i.code, i.ids, i.message))]
    if rm is not None:
        for i in sorted(rm.nodes):
            n, dw = rm.nodes[i], rm.nodes[i].done_when or {}
            if rm.kind(i) != "leaf":
                continue
            if dw.get("type") == "manual" and rm.status(i) in ("ready", "active"):
                need["manual_leaves"].append({"id": i, "title": n.title, "status": rm.status(i)})
            ev = rm.evaluation(i)
            if dw.get("type") == "work" and ev is not None and ev.result == "awaiting":
                cmd = stamp_command(root, b, dw.get("work")) if b is not None else f"python tools/fy thread stamp {dw.get('work')}"
                need["awaiting_stamps"].append({"id": i, "title": n.title, "work": dw.get("work"), "command": cmd, "status": rm.status(i)})
        need["roadmap_problems"] = [{"level": "error", **e.to_dict()} for e in rm.errors] + [{"level": "warning", **w.to_dict()} for w in rm.warnings]
    try:
        doc = yaml.safe_load(text(WAIVERS_PATH) or "") or []
    except yaml.YAMLError:
        doc = []
    for w in doc if isinstance(doc, list) else []:
        if isinstance(w, dict):
            need["waivers"].append({"check": str(w.get("check")), "review_by": str(w.get("review_by")), "confirmed": bool(w.get("confirmed")), "reason": str(w.get("reason", ""))})
    out["needs"] = need

    # -- what changed
    out["changed"] = {"commits": idx.commits(COMMITS_SHOWN) if idx.is_git else [], "dirty": sorted(idx.dirty), "untracked": list(idx.untracked)}
    return out
