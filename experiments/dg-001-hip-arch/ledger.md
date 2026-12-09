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
| 23 | 03:50 | The continuous optimum is a knife edge: it puts the fastest sample on the boundary, so with the ratios held any added torque at that sample sends the utilization to 2, 11 or 1e6 (friction 0.8, the dataset's own flexion moment, a 3 degree turn error). Added a "speed margin" design point (fastest sample at 0.90 of the zero-torque speed) and reported both. | chart: 1.123 bare, 1.235 with the margin; two-point: 0.957, 1.027 | 30 min. My mistake: the first sensitivity table was read at the knife edge and meant nothing |
| 24 | 04:00 | `needed` with a turn scan for three units and the 1+2 and 2+2 layouts (the first version scored 2+1 at the two-unit turn, which is the wrong turn for it). | chart, AKE90-8: pair closes at 1.127 (bare) / 1.237 (margin) x T_cont; three units 0.921 / 1.002 at +15 deg; four 0.592 / 0.640 | 40 min CPU |
| 25 | 04:12 | `coupled` done (chart, frozen): any 2 x 2 coupling, both units pelvis-fixed, both units on the carrier, at five turns. | any: 1.124 to 1.128 (no gain over 1.123); both in the pelvis on the model's axes with c = 0.49: 1.131; both on the carrier at -25 deg: 1.145 | 30 min CPU |
| 26 | 04:15 | Fit: carrier parts made to follow the turned chain (they followed the model's first two hinges, which is a different link when the axes are turned). PC and CC packs rerun turned. | PC turned -27: +4.06 mm (was -3.98 on the model's axes); CC turned -25: +2.39 | my mistake, found before any claim was written; the model-axes PC / CC rows are kept and labelled |
| 27 | 04:20 | Second-stage pack search (finer sampling from the first stage's placement), because the coarse search's optimum lost 2 to 6 mm at verification. | PC on the model's axes: -3.98 to -0.19 mm | 5 to 15 min a pack |
| 28 | 04:07 | Relay from the trunk goal: its proposed record 0041 puts all three spine modules in the thorax; alternative `tp` keeps one on the pelvis midline. | one pelvis AKE90-8 beside `tp`'s module: -9.0 mm (first stage); beside `m2p`'s: -5.0 | - |
| 29 | 04:37 | The session's machine shut down a third time, and the turn was cut by an API error until 07:42. Jobs resumed from their files. | lost: about 3 h of wall clock, no results | - |
| 30 | 07:45 | Second flexion basis (the dataset's own moment) run through `needed` with a two-unit turn scan, both boundaries. | chart: model's axes 1.11, best turn -10 deg 1.06, -27 deg 1.23; worse of the two bases least at -25 deg (1.22; 1.27 with margin). Two-point at -27: 1.08 | 40 min CPU. My mistake: ENVELOPE.md names this basis for the sagittal hip and I ran it last |
| 31 | 08:10 | Last packs: three units (PPC, PCC at +15 deg), joint sphere 35 and 55 mm, both units below the joint beside `tp`'s module. | -4.37, -4.59; +5.99, -1.90; -15.75 | 45 min of 2 CPUs |
| 32 | 08:48 | Athena round 1 (Sonnet subagent, 35 min, 37 tool calls). | 13 upheld, 7 weakened, 3 untested, 0 refuted | she reran demand, direct, sweep, final (both), needed (chart), the fit verification and K |
| 33 | 09:24 | After review 1: the recommended layout against the reservation as the ticket writes it, and with an AKE90-8 as the rotation can. | base -9.96 (m_F -0.80), r0047 -10.41 (m_F 0.72); AKE90-8 rotation can +3.11 | 20 min of 3 CPUs. My mistake: C23 said "promising by the ticket as written" for an F scored with the reservation removed |
| 34 | 09:30 | Athena round 2 (Sonnet subagent). | 14 upheld, 1 weakened (C23), 8 untested, 0 refuted | C19 and C23 narrowed to a sphere-free geometric fact plus best-found search values |
| 35 | 10:16 | Athena round 3 (Sonnet subagent). | 10 upheld, 8 weakened, 5 untested, 0 refuted | new finding: the frameless kits were never scored although adr-0046 gives them T_rep = T_mom |
| 36 | 10:50 | Frameless kits under adr-0046: one kit per main axis through an external ratio, both bases, four turns (`study_frameless.py`). | motor rows close: RI115 0.48, RO100 lite 0.52, RI85 0.63 (-25 deg, two stages, with margin); 8 of 21 close on both bases; ratios 23:1 to 87:1, no catalog reducer in the torque class | 25 min of 4 CPUs. My mistake: I pruned the kits in P2 without checking what adr-0046 allows them. A second mistake cost 10 min: the first resume read the results file from the workers while the parent rewrote it, and 10 kits had to be rerun |
| 37 | 11:00 | Athena round 4 (Sonnet subagent, 9 min, 30 tool calls), the cap. | 12 upheld, 3 weakened (C5, C20, C21), 9 untested, 0 refuted; `fy agents verdicts`: stop on the cap | C5 reworded after the round (the chart is slower than the table line only below about 43 N m); report.md written |
| 38 | 12:55 | The product for Joe: proposed record 0010 and memo 101 on `claude/project-thread-tvkasd`, pull request 103 to main (no experiment code). A turn cut by an API error cost 11:15 to 12:42. | `fy test` on that branch: 15 failures, the same 15 as untouched main in the cloud container; `fy state` 3525 of 3612 | status to j2-awaiting-joe |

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
- **Speed margin (03:50).** adr-0009 puts no factor on speed, and the ticket's L verdict reads the bare optimum. A design at the bare optimum has zero torque allowance at its
  fastest sample, so I report a second point with the fastest sample at 0.90 of the zero-torque speed [design, this goal] and make the recommendation on it. The ticket's verdict is
  still given at the bare optimum, as written.
- **Verdict L of the turned pair, self-assessed (04:30).** By the ticket's letter (two-point boundary, bare optimum) the turned AKE90-8 pair is promising at 0.957. I report it as
  open: it is 1.027 with the speed margin, and 1.123 / 1.235 under the vendor's chart. The single change that closes it is a repeatable torque of 62 to 68 N m (1.13 to 1.24 x the
  continuous rating), which a vendor statement or a bench test settles. Reading my own ticket more strictly than written is allowed; reading it more loosely is not.
- **The PR.** It carries the proposed record, the memo and its figures, and no experiment code (charter: experiment code reaches main only through an integration brief). The
  trunk goal's PR carries its experiment directory; I did not copy that.
