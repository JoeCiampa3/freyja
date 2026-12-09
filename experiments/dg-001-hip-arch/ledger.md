# dg-001-hip-arch: ledger

Daedalus's attempt log. Athena never reads it.

| # | When (UTC, 2026-12-09) | Attempt | Number | Cost |
|---|---|---|---|---|
| 1 | 01:45 | Read the contract, charters, adr-0009, 0035, 0047, the hip-packing memos, the catalog. Wrote the ticket (gates before any score). | - | 25 min |
| 2 | 01:55 | `export_trials.py`: method A_filtered rerun with `keep_torque`, hinges sampled together. Cloud cannot reach the dataset host (403), so the export ran on Joe's PC by Remote Control. | 1285 strides x 100 x 66; 18 of 18 record values reproduced | 20 min, 1 PC session |
| 3 | 02:05 | Engine: catalog, demand, rows, layouts, search; 12 tests. | serial AKH70-48 direct: speed 1.69, rep 1.82/1.88 | 25 min |
| 4 | 02:11 | First family search (120 runs, results held to the end). Lost at 02:30 when the session's worker restarted. | nothing kept | 20 min of 3 CPUs wasted: my mistake, results were not written as they came |
| 5 | 02:15 | Fit engine `fit.py`, 8 tests against the oracle and the model. | union margin to 1e-9; rotations to 1e-6 mm | 30 min |
| 6 | 02:41 | PC what-if export with the hip joint centre at 43.47 mm (adr-0047). | every hip and knee channel identical to the unshifted cap-2 export; only the three lumbosacral torques move (up to 6.0 N m) | 1 PC session; the files stayed untracked on the PC (its usage limit was reached) |
| 7 | 02:45 | Catalog sweep: 25 housed geared units x 3 hinges x 97 ratios x {T_cont, T_pk} x {1, 2, 3 ganged}. | envelope row binds everywhere; best flexion 1.30 (AKE90-8, 3.08:1) | 15 min CPU |
| 8 | 02:50 | Fit probe. | spine module 2 overlaps a 45 mm joint sphere by 49.2 mm; yaw can on the thigh axis fits 80 to 230 mm below the joint (98 x 62) | 5 min CPU |
| 9 | 02:58 | Family search restarted, resumable, AKE90-8 first. | AKE90-8 x 3 same unit: serial 1.283, diff 1.228 | running |
| 10 | 03:00 | Pack searches, 64 specs in priority order, resumable. | pelvis, one AKE90-8: +4.7 mm without the modules, -15.6 / -12.6 mm with them | running |
| 11 | 03:05 | Direct-drive table (A1). | least recurring-peak utilization of any unit fast enough: flexion 2.15, adduction 2.38 (AKE90-8) | 1 min |
| 12 | 03:06 | Family search stopped after the AKE90-8 (same unit on every port, T_rep = T_cont). | serial 1.283, diff 1.228, rotated45 1.186, rotated 0.950, planar 0.96, full 0.794 (seed 2 unconverged, 1.077) | 45 min of 3 CPUs; the other units were not run: the sweep already ranks them |
| 13 | 03:08 | `chain.py`: the exact map for two main axes turned about the vertical (the constant-map `rotated` family is its zero-pose value). Scan over the turn. | AKE90-8 pair 0.966 at -27 deg (K 0.63); model axes 1.283 | 10 min CPU |
| 14 | 03:09 | Hold-out by subject of the turned optimum. | turn -27.5 in 16 of 17 folds; 15 of 17 held-out subjects pass; AB14, AB15 fail on speed | 2 min |
| 15 | 03:12 | Found the vendor's 48 V test charts in `catalog/actuators/actuator-torque-curves/`. Digitised two (`curves.py`), tested against the table's points. The ticket's two-point line is faster than the AKE90-8's chart (210 against 172 rpm at zero torque). Both boundaries kept from here on. | turned pair 1.175 under the chart | 20 min. My mistake: the charts were in the repo and I scored without looking for them |
| 16 | 03:15 | Candidates table (23 pairings, two-point). | serial 2+1 AKE90-8 0.822; AK10-9 3+2 0.859; AKH70-16 2+2 2.43 | 25 min CPU |
| 17 | 03:20 | Pack search found too slow (0.1 s an evaluation), cut: 12 mm surface spacing and every 8th pose in the search, 33 specs; every result verified at 3 mm over 590 poses. | 7 of 33 so far | running. The first 64-spec run was thrown away |
| 18 | 03:25 | `needed`: the least T_rep that closes, ratios chosen again at each trial value. | chart: turned 1+1 closes at 1.18 x T_cont; model axes 1+1 at 1.55; model axes 2+1 at 1.0 | running |
| 19 | 03:33 | `coupled` (both main units pelvis-fixed on the turned chain), chart boundary. | - | running |
| 20 | 03:39 | The session's machine restarted a second time; every background job stopped (packs at 8 of 33, the chart candidates table, the coupled study, the deep pack, the refined scan). | files intact; nothing committed was lost | about 15 min of 4 CPUs. Every study now writes each entry as it finishes and resumes from its results file (`study_load.resume`) |
| 21 | 03:40 | Ratios made continuous (`study_turned.refine`: the 61-point grid, then a bounded search between the grid's neighbours); scan, final, needed and hold-out rerun under both boundaries. | - | running |
| 22 | 03:45 | Read the trunk goal's shortlist (its branch, commit 55e2c94; copied to `package/data/trunk_shortlist.json`). Its five arrangements leave the pelvis empty (t3, t3t), put one module on the pelvis midline (tp, m2p) or three in the pelvis (p3). Packs added against tp, m2p and p3. | 45 mm joint sphere against tp / m2p: 2.6 / 2.8 mm short of the 5 mm clearance; against p3: 49 mm overlap | 5 min |

## Decisions taken in the run (J-gates answered by Daedalus under Joe's standing instruction)

- **J1 (03:05).** All six approaches approved, order A4, A2, A3, A1, A5, A6; F run with and without the spine modules. Reasons in `proposal.md`.
- **Branches.** Research on `exp/daedalus-dg-001-hip-arch` (charter). The final record and memo go to `claude/project-thread-tvkasd` as a PR to main, because the dispatch asks
  for a PR and the session may push only there; the charter's "never a PR against main" is for experiment branches, and the PR carries no experiment code. Stated in the report.
- **The what-if export.** Not rerun: the result matches the argument (method A references the root to the hip midpoint, so a hip torque depends on the leg below it and the foot
  force only) and the PC's check of 66 channels. The demand is taken as independent of adr-0047.
- **Two boundaries (03:12).** The ticket says "built from the entry's cited points at its rated voltage"; the catalog entries cite the table's two points and do not link the
  chart images. The verdicts of the ticket are given under the ticket's boundary as written. The vendor chart is the better evidence and gives the opposite answer for the turned
  pair, so every headline number is given under both and the recommendation is made on the chart. The gate itself is not changed.
- **Best turn restricted to K >= 0.5 (03:10).** The first scan chose +65 deg, where the chain is near-singular inside the range (K 0.07). The ticket's K gate is applied inside
  the scan, not after it.
- **The envelope row.** Implemented as adr-0009 D4 writes it: every sample, factor 1.5, torque no higher than T_rep. It makes the largest of 988 strides govern. Not softened;
  the 95th-percentile reading is reported beside it as a what-if only.
