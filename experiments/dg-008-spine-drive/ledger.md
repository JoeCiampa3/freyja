# dg-008-spine-drive: ledger

Daedalus's attempt log. Athena never reads it.

| # | When (UTC) | What | Number | Cost |
|---|---|---|---|---|
| 1 | 2026-12-22 01:00 to 01:13 | P1: read inputs, vendored round 2 and 3 files, `loads.py` | F 3675 / 3263 N x1, 5292 / 4431 N x1.5; travel 43.9 + 14.9 mm, 13.9 mm | 13 min (budget 45) |
| 2 | P1 | first `loads.py` run included twisted model cases on the side axis | 10157 N side, an artefact of the model twisting at the lumbosacral joint; twisted cases left out of the bend axes | in 1 |
| 3 | 01:13 to 01:40 | three Opus helpers on one shared library: room on the real outline, twist recompute, sources | A1 fits (2.9 mm), A2 does not (-8.9 mm); twist 30.2 N m; 54 source entries, all fetch-summary | 3 helpers |
| 4 | P2 | friction radius first taken as 30.9 mm (round 3's band); adr-0056's amendment says 24.99 mm at r_p 12 | corrected before any scored number | mine |
| 5 | P2 | `interface.py`, `routes.py`, `score.py`, `figures.py` | ratings 253 / 179 / 45.4 N m; open reach 223 / 160 mm bound; conduit 36 / 26 mm | |
| 6 | P2 | `score.py` first passed A2 on room (it read a single-shaft row), and its link headline mixed Dyneema and larger input radii | fixed: pair margin must be > 0; headline is steel at the sector's own radius | mine |
| 7 | P2 | helper's room script drew a 6805 in a 43 mm sleeve on the bend shafts, not the 6905 (42 mm OD) | 0.5 mm of radius on the safe side; not rerun | noted in report |
| 8 | P2 | the score table lists the bearing factor as failing on the side axis too; the side shaft's own factor is 2.05 | wording in the table is per module, not per axis | noted |
| 9 | P3 | Athena round 1 (Sonnet, about 5 min): 10 upheld, 9 weakened, 5 refuted | side shaft fitted as 20 mm with no bearings; link pull missing from bearings; side tendon is the fuse; S1(a) hardcoded | 1 round |
| 10 | P3 | fixes: `room.py` with 25 mm side shaft, 6905 pairs and link input sectors (two runs, about 12 min each in parallel); `interface.py`, `routes.py`, `score.py` reworked | A1 still fits (3.0 mm) but side tendons turn 62 deg; bearings 0.78 to 8.97 by link direction; link needs three cables a strand | tests written after the code this time, not before |
| 11 | P3 | Athena round 2: 17 upheld, 7 weakened, 3 refuted | side tendons 62 deg out of the sector plane with no guides; motor zones on the column side so the link pull adds; per-bearing loads worse than a half share | 1 round |
| 12 | P3 | fixes: per-bearing reactions at the rating, link angle to each zone, guide costs, chest lever radius | 6905 pair fails everywhere (0.60 to 1.42); C0 needed 11.5 / 8.0 kN; guides 3.4 kN each | conclusion narrowed: loads stand, mount is not a working design |
| 13 | P3 | Athena round 3 (cap): 21 upheld, 6 weakened, 0 refuted | link sector width, shaft span, no conduit part, chest lever, half play budget: accepted, carried to the report, not fixed | stop on cap; P2+P3 130 of 240 min |
