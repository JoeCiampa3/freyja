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
