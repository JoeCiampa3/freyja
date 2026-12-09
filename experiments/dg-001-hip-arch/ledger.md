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

## Decisions taken in the run (J-gates answered by Daedalus under Joe's standing instruction)

- **J1 (03:05).** All six approaches approved, order A4, A2, A3, A1, A5, A6; F run with and without the spine modules. Reasons in `proposal.md`.
- **Branches.** Research on `exp/daedalus-dg-001-hip-arch` (charter). The final record and memo go to `claude/project-thread-tvkasd` as a PR to main, because the dispatch asks
  for a PR and the session may push only there; the charter's "never a PR against main" is for experiment branches, and the PR carries no experiment code. Stated in the report.
- **The what-if export.** Not rerun: the result matches the argument (method A references the root to the hip midpoint, so a hip torque depends on the leg below it and the foot
  force only) and the PC's check of 66 channels. The demand is taken as independent of adr-0047.
- **The envelope row.** Implemented as adr-0009 D4 writes it: every sample, factor 1.5, torque no higher than T_rep. It makes the largest of 988 strides govern. Not softened;
  the 95th-percentile reading is reported beside it as a what-if only.
