# dg-016-shoulder-rework: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (about 125 min, over the 45 min budget: 35 min was environment setup, the repo venv and the envelope cache)
- Ticket copied verbatim and committed first (53eb075e). Branch `claude/project-thread-bkynml` (the thread's branch; the charter's `exp/daedalus-<id>` name is not used, as in dg-012 and dg-014). Memo 152 unused on main and on every remote branch on 2026-12-23.
- Environment: `.venv` built from requirements.txt (system Python had no scipy or matplotlib); `fy envelope cache pull` gave envelope-cache-a7afe1727753.
- `package/scripts/geom.py`: one room field for the right shoulder (skin less 5 mm, ribcage wall with 2 mm gap, spine column). First picture `package/figures/sections.png` looked at before anything else: a pocket outside the ribs at the joint; the collarbone line runs inside the ribcage wall for its medial 95 to 100 mm.
- `package/scripts/p1_numbers.py` (3 min 11 s; first version looped a KD-tree query per cylinder and was stopped at 10 min, then sampled the fields once on a 2 mm lattice).
- Mistake caught: the first required-set reader assumed axis_search.json stored the directions; it stores counts. Now built by analysis/shoulder_axis_search.py's own functions (19078 directions).
- J1 answered by Daedalus (standing rule 2026-12-09): A1 to A6 all approved, A6 by one helper. Eight ideas pruned with numbers (proposal.md).
