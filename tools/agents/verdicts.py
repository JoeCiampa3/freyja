"""Athena's verdict tables and the loop's stop rule (agent team brief 2, Decision 4).

Every `experiments/<id>/reviews/review-N.md` ends with a `## Verdicts` section holding one table (claim | verdict | reason), the verdict one of
upheld, weakened, refuted, untested. `decide` reports, in this order of precedence:
  stable    no claim's verdict changed between the last two rounds (a claim present in one round and not the other is a change);
  cap       the ticket's round cap is reached;
  budget    the P2 and P3 wall clock in status.json has reached the ticket's p2p3_minutes;
  continue  otherwise.
Daedalus runs `fy agents verdicts <goal-id>` after every round and stops on anything but `continue`."""
from __future__ import annotations

import re
from pathlib import Path

VERDICTS = ("upheld", "weakened", "refuted", "untested")
STOPS = ("stable", "cap", "budget")


class VerdictError(ValueError):
    pass


def parse(text: str) -> dict:
    text = text.replace("\r\n", "\n")
    heads = [m.end() for m in re.finditer(r"^## Verdicts[ \t]*$", text, re.M)]
    if not heads:
        raise VerdictError("no ## Verdicts section")
    body = text[heads[-1]:]
    nxt = re.search(r"^#{1,2} ", body, re.M)
    if nxt:
        body = body[:nxt.start()]
    rows = [ln.strip() for ln in body.splitlines() if ln.strip().startswith("|")]
    if len(rows) < 2:
        raise VerdictError("no table under ## Verdicts")
    head = [c.strip().lower() for c in rows[0].strip("|").split("|")]
    if head[:2] != ["claim", "verdict"]:
        raise VerdictError(f"the table's first columns are {head[:2]}, not claim and verdict")
    out = {}
    for ln in rows[2:]:
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if len(cells) < 2:
            raise VerdictError(f"row {ln!r} has fewer than two cells")
        claim, verdict = cells[0].strip("`* "), cells[1].strip("`* ").lower()
        if verdict not in VERDICTS:
            raise VerdictError(f"claim {claim}: verdict {cells[1]!r} is not one of {VERDICTS}")
        if claim in out:
            raise VerdictError(f"claim {claim} appears twice")
        out[claim] = verdict
    if not out:
        raise VerdictError("the verdict table is empty")
    return out


def reviews(goal_dir: Path) -> list[Path]:
    rd = Path(goal_dir) / "reviews"
    found = {}
    for p in rd.glob("review-*.md") if rd.is_dir() else []:
        m = re.fullmatch(r"review-([0-9]+)\.md", p.name)
        if m:
            found[int(m.group(1))] = p
    for n in range(1, max(found, default=0) + 1):
        if n not in found:
            raise VerdictError(f"review-{n}.md is missing (reviews are numbered from 1 without gaps)")
    return [found[n] for n in sorted(found)]


def decide(goal_dir: Path, cap: int, clock_minutes: float | None = None, budget_minutes: float | None = None) -> dict:
    tables = [parse(p.read_text(encoding="utf-8")) for p in reviews(goal_dir)]
    n = len(tables)
    changed = []
    if n >= 2:
        a, b = tables[-2], tables[-1]
        changed = sorted(c for c in set(a) | set(b) if a.get(c) != b.get(c))
    elif n == 1:
        changed = sorted(tables[0])
    if n >= 2 and not changed:
        decision = "stable"
    elif n >= cap:
        decision = "cap"
    elif budget_minutes is not None and clock_minutes is not None and clock_minutes >= budget_minutes:
        decision = "budget"
    else:
        decision = "continue"
    return {"decision": decision, "rounds": n, "cap": cap, "changed": changed, "latest": tables[-1] if tables else {},
            "clock_minutes": clock_minutes, "budget_minutes": budget_minutes}


def review_clock(status: dict) -> float:
    """P2 plus P3 wall-clock minutes from a status file: the span the ticket's p2p3_minutes budgets."""
    clock = status.get("clock") or {}
    return float(sum((clock.get(ph) or {}).get("minutes", 0) for ph in ("p2-execute", "p3-review")))


def format_result(r: dict) -> list[str]:
    lines = [f"{r['decision']} after {r['rounds']} round(s) of a cap of {r['cap']}"
             + (f"; P2+P3 wall clock {r['clock_minutes']:g} of {r['budget_minutes']:g} min" if r.get("budget_minutes") is not None else "")]
    if r["changed"]:
        lines.append("changed since the previous round: " + ", ".join(r["changed"]))
    if r["latest"]:
        lines.append("latest: " + ", ".join(f"{c} {v}" for c, v in sorted(r["latest"].items())))
    lines.append("stop and report" if r["decision"] in STOPS else "run another round")
    return lines
