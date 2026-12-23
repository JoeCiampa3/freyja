# dg-005-spine-column: ledger

Daedalus's attempt log. Athena never reads it.

Branch: `claude/project-thread-v3wjwm` (the session's assigned branch; the dispatch prompt overrides the charter's `exp/daedalus-<id>`).
Models: Daedalus on Fable 5.2 (high effort); Athena on Sonnet; Opus subagents for script and source work.

| # | when (UTC) | attempt | number | cost |
|---|---|---|---|---|
| 1 | 19:25 to 19:38 | P1: read the ticket, doc, record 0049, the column data; first-order mechanics by hand | three results in proposal.md (lift-off set by disc stiffness; k_tilt = k_squeeze a^2/4; load mismatch "about 10 times" the closed-disc capacity, later corrected to 3.4) | 13 min by the commit times (logged first as 55, then as 22: both wrong) |
| 2 | about 19:38 to 19:57 | Three Opus agents in parallel: per-level geometry from the meshes (levels.py), materials and hardware sources, anatomy and prior-art sources | levels.json (11 levels), two source files; finding: mesh copies stale below L1 (19.1 mm at L5) | 19 min wall, about 76 searches |
| 3 | about 19:57 to 20:07 | Part A audit script (audit.py, spinelib.py) | 9 verdicts; K1 nod 7.25 deg; mismatch 3.4 x; three P1 magnitudes corrected | 10 min |
| 4 | about 20:05 | K2a (ball in a cup inside a soft ring): friction check | friction 0.66 to 2.24 of the ring's moment: dropped | minutes |
| 5 | about 20:07 to 20:12 | K2b first version: crown radius = travel / range, residual-over-capacity score | every lever layout scored the same (4.75): the worst case used the front tendon, so the score could not tell layouts apart; wrong tool | 5 min |
| 6 | about 20:12 to 20:27 | K2b second version: radius = c x lever / range, position-controlled shape solver, stops as straps, spring loop, pulley, twist options, cable patterns; K1 put through the same solver | worst level error 4.69 deg (K2b) and 6.05 deg (K1): the under-load share test fails for both | 10 min |
| 7 | about 20:27 to 20:32 | tests (23 pass), claims C1 to C29 | | 5 min |
| 8 | 20:32 to 20:36 | Athena round 1 (Sonnet, fresh subagent, package at 656632f) | 18 upheld, 11 weakened, 0 refuted | 3 min, 101 k tokens |
| 9 | 20:36 to 20:45 | Response 1: share-matched K1 disc set, profiled pulley, contact-stress source, facet stress, spinous fill, C16 text fixed; spec written | K1 share error 25 % (now promising); pulley mismatch 10.2 mm to 2.0 mm; claims C30, C31 added | 9 min |
| 10 | 20:45 to 20:49 | Athena round 2 (Sonnet, package at c7e25fd) | 22 upheld, 9 weakened, 0 refuted | 3 min, 97 k tokens |
| 11 | 20:49 to 20:51 | Response 2: stop depth under the skin from the committed tip depths; C21 reworded (5.2 deg lost motion not solved); C29, C30 | junction stops 17 to 31 mm under the skin against tips at 7 to 13 mm | 2 min of edits after the review (most of the change was prepared while the referee ran) |
| 12 | 20:52 to 20:55 | Athena round 3, the cap (Sonnet, package at 0eaedf7) | 26 upheld, 5 weakened (C6, C7, C21, C23, C24), 0 refuted | 3 min, 92 k tokens |
| 13 | 20:55 to 21:05 | Response 3 (one spec sentence on the thin nod margin in PETG); P4: report, memo 118, ideas. Found and corrected my own error in the spec's walking-twist paragraph (stride peak called peak-to-peak) | 26 upheld, 5 weakened carried into the report | 10 min |
| 14 | 20:57 to 22:32 | The one `fy test` (first started on the system Python, which lacks the simulator; restarted on the repo's venv at 21:00), then `fy state` | 219 files, 3820 passed, 0 failed, 5336.5 s; `fy state` reran 32 files, 470 passed | 95 min, nearly all waiting |

Times: the phase boundaries are the commit times (P1 closed 19:38, P2 closed 20:32, round 1 closed 20:45, round 2 closed 20:51). The
times inside P2 (rows 2 to 7) were not logged as they happened and are rebuilt to fit those boundaries; treat them as within 5 minutes.
Earlier versions of this table ran up to 8 minutes ahead of the clock.
