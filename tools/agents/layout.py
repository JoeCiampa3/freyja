"""`fy agents new <goal-id>`: a goal's working files on its branch, from its ticket (agent team brief 2, T5; brief 1, T3).

experiments/<id>/: proposal.md (P1's output, ending in the `## Joe` block), ledger.md and ideas.md (Daedalus only; never in Athena's copy),
package/claims.md (what Athena reviews), reviews/, responses/, memos/, tests/, and status.json (`agent-status/1`, phase p1-explore)."""
from __future__ import annotations

from pathlib import Path

from . import status, ticket


class LayoutError(RuntimeError):
    pass


PROPOSAL = """# {id}: proposal (P1)

Ticket: `docs/briefs/daedalus/{id}.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

## Approaches

## Pruned in P1

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

"""
CLAIMS = """# {id}: claims

Numbered claims, one per line, `C<n>:` first. Each names the script in this directory that reproduces it and the number it produces.
"""


def new(root, goal: str, commit: str) -> list[Path]:
    root = Path(root)
    t = ticket.load(root, goal)
    g = root / "experiments" / goal
    if g.exists():
        raise LayoutError(f"experiments/{goal}/ exists")
    files = {
        "proposal.md": PROPOSAL.format(id=goal),
        "ledger.md": f"# {goal}: ledger\n\nDaedalus's attempt log. Athena never reads it.\n",
        "ideas.md": f"# {goal}: ideas outside the goal\n\nOne paragraph each. Never pursued.\n",
        "package/claims.md": CLAIMS.format(id=goal),
        "reviews/.gitkeep": "",
        "responses/.gitkeep": "",
        "memos/.gitkeep": "",
        "tests/.gitkeep": "",
        "status.json": status.dumps(status.initial(goal, t["title"], ticket.placement_text(t),
                                                   {"daedalus": t["daedalus_model"], "athena": t["athena_model"]}, commit[:12])),
    }
    made = []
    for rel, text in files.items():
        p = g / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8", newline="\n")
        made.append(p)
    return made
