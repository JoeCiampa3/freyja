# dg-012-component-list: resume note (memo 143)

Branch `claude/project-thread-6q06wh`. Ticket `docs/briefs/daedalus/dg-012-component-list.md`. Thread "List every part each segment needs".
Rules: `/mnt/project-files/holiday-window/00-overnight-rules.md` (no PR; shelf page `review-shelf/memo143.md` at the end; commit and push
every 30 min, Joe 2026-12-22).

## State (update at every push)
- 2026-12-22 10:35Z P1 done: proposal.md with J1 self-answered; package/SCHEMA.md and package/scripts/score.py written.
- Next: three helpers (trunk + spine drives + driver boards; leg; arm + neck), each writing only its own files under
  package/data/components/, package/data/shortlists/, package/scripts/, package/sources/. Then structure.py (A3), decision value (A4),
  figures, claims.md, Athena rounds (fy agents package), report.md, docs/memos/memo143-component-list.md, shelf page.

## How to pick up
1. `git log --oneline | head`, read `ledger.md` for what each helper finished.
2. `python experiments/dg-012-component-list/package/scripts/score.py` and read `package/score.md` for what is missing.
3. Continue at the first unfinished item of "Next".
