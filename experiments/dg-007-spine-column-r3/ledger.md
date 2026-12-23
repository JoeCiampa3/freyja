# dg-007-spine-column-r3: ledger

Daedalus's attempt log. Athena never reads it.

Branch: `claude/project-thread-yfpwpx` (assigned; the dispatch prompt overrides the charter's `exp/daedalus-<id>`). Base: main at 9848887.
Models: Daedalus on Fable 5.2; Opus subagents for scripts, sources and geometry; Athena on Sonnet. Times are UTC on 2026-12-15, from commits.

| # | attempt | number | cost |
|---|---|---|---|
| 1 | P1: ticket (hash checked), round 2 report, memo 121, memo 123, extracts; `p1_explore.py` on round 2's pinned data | spinous springs 144 to 1031 N/mm, 0.9 to 1.6 kN at full bend; front placement 2.5 to 3.4 kN (pruned); single leaf strains 0.6 to 1.6 % in the lumbar; the two-joint moment line grows above TJ (bug, not used) | 03:22 to about 04:00 |
| 2 | P2 first pass: range table, spring solver, spring room, twist axis and loads, detail first cuts (Opus workers in parallel) | reference reproduced 5.43 deg / 16.21 mm; midline room 0 to 3.4 mm; twist 29.3 N m | 04:00 to 04:44 |
| 3 | P2 second pass: spring placement search over gutter, front outriggers, side sites | 12 of 18 level-axes fit at 1200 N; four lowest levels open; verdict fallback | 04:44 to 05:54 |
| 4 | P2 third pass: canal discs, front-face stacks, push-pull cages, balanced units; claims draft | canal 8.2 to 12.8 mm against 13.5; front stacks over by 3 to 40 mm; balanced custom units 5.1 to 5.2 deg | 05:54 to 06:35 |
| 5 | Join pass: one evaluation of the lead column as detailed (`lead_column.py`), slider page, cross-file fixes | no springs 14.01 deg / 37.2 mm; stock that fits 11.07 / 27.9; 954 goal tests pass | 06:35 to 08:13 |
| 6 | P3 round 1 (Athena, Sonnet): could not rerun, her export drops round 2 files; vendored them under `package/r2/` | 15 upheld, 17 weakened, 0 refuted, 44 untested | 08:13 to 10:31, about 55 min of it stopped at a usage limit |
| 7 | P3 round 2: reruns work; tie labels fixed, levers added | 29 upheld, 12 weakened, 0 refuted, 36 untested; stopped on budget | 10:31 to 10:55 |
