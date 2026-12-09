# dg-003-trunk: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (2026-12-09, 01:41 to 01:53 UTC)

- Branch: the session's harness allows pushes to `claude/project-thread-hkay5v` only, so the goal runs there, not on `exp/daedalus-dg-003-trunk`
  (the app's Agents tab reads `exp/daedalus-*` refs and will not show this status file). Charter deviation, recorded.
- Ticket written by Daedalus on the coordinator's dispatch; J1 answered in-run under Joe's standing rule (see proposal.md, `## Joe`).
- Envelope cache `envelope-cache-d06247595f10` pulled (10 files, 267.5 MB).
- Camargo host `data.mendeley.com`: refused by the network policy (HTTP 403 at the proxy). No stride can be recomputed in the cloud.
- Coarse single-module margin fields on the union skin field (7 mm surface samples, voxel-rounded shifts, 3 s per axis): one module fits with
  42 to 53 mm of margin on the midline in every body and for every axis tried; the lateral axis is best (53.0 mm in the thorax at z = -153).
- Coordinator's design input 01:46 UTC: adr-0047 accepted, HJC x 56.94 -> 43.47 mm from the LSJ once the sheet edit lands; main still has 56.94.

## P2 (from 01:53 UTC)

- Clock correction: P1 ran 01:41 to 01:53 UTC (12 minutes by the commit times), not the 75 minutes first written into status.json. Fixed there.
- 01:52 UTC, coordinator: the hip goal exported per-stride trials on Joe's PC. That removes P1's reason for pruning A4 (no stride data in the cloud).
  Change of plan, decided in-run: `export_root.py` (the pelvis motion of every stride) written here, run on the PC by the hip thread (commit 42295d3,
  1285 strides), and the trunk modes recomputed in the cloud from it (`modes.py`). A4 is revived in that form; A3 stays pruned.
- B1 (`run_b1.py`). Harness against committed numbers: inner volumes identical (14.478 / 4.0228 / 5.1244 l); column 70.0 mm at d = -5; the oracle's
  least skin distance of the committed placements 17.92 (search margin 17.0) and 14.24 mm (13.5), inside the search's 0.5 mm step plus one voxel.
  Rest density 1.6953 against the committed 1.7088 (pelvis) and 1.0413 against 1.0448 (thorax): my taken volume is 1.2 to 1.9% smaller (analytic
  dilated cylinder on the voxel ramp against the tool's lattice dilation). Kill criterion passed.
- B1 finding: the committed thorax placement fails the ticket's gate 3. Module 2 is 0.2 mm inside the shoulder's axial channel (adr-0025 D8(a)),
  module 3 is 0.39 mm clear; the gate asks 5 mm. My P1 guess that it sat in the breast volume was wrong: it is 20 to 68 mm behind the cap.
- Frame error caught before use: the sculpt-stance joint points (adr-0040) are positions in the unmoved sculpt (hip-line frame, the oracle's x),
  and the envelope tools place parts by a pure translation of the zero-pose body frames (adr-0007 D9, `frames.py`). adr-0040 D5 says trunk parts
  are placed in the model frames posed by the stance. The two differ by the stance's tilts and by 21.6 / 58.7 / 80.6 mm in x at the LJC / TJC / CJC.
  This goal judges fit against the skin (oracle frame), places the spine line by the stance (physical), the shoulder keep-outs by adr-0025's own
  registered SJC, and hands positions over in workbench coordinates by the translation convention together with the skin outlines in the same frame.
  The conflict itself goes to Joe as a question.
- adr-0047: the hip line does not move in the mesh; the model's trunk axis moves 13.47 mm forward in it. Skin-fixed positions keep their oracle x;
  their workbench x is `hjc_x + constant`. The stance LJC moves 13.2 mm forward and 2.8 mm down in the skin (`Trunk.stack_for`, which reproduces
  the committed stack to 0.001 mm at the snapshot's HJC x).
- Modes (`modes.py`): rigid reproduces the exported torques to 1.3e-5 N m; the hip goal's counter_rotate angles through this script reproduce its
  torques to 0.003 N m. New modes: `sagittal` and `level`. Level at 1.6 m/s: lsj_fe p95 55.5 (rigid 119.4), lsj_lat 22.7 (113.3), lsj_ax 2.1 (21.4).
- Ticket mistake, mine: Promising A tests 1.5 x p95 against the module's PEAK torque. adr-0009 D4/D6 test it against T_rep, which defaults to the
  continuous rating (74 N m) for a unit with no repeated-peak rating. The ticket's gate stands as written (it is never loosened or re-cut after
  results); both rows are reported and the report says which is the accepted record's.
- A5: one source with numbers, Sibson et al. 2024 (Sci. Rep. 14:234, Table 4): L5/S1 RMS moments in walking, normalised to body weight x height.
  Hendershot and Wolf 2014: abstract only, no absolute values; not used. Callaghan 1999: not reached. 20 minutes.
- Search (`search.py`): coarse fields 13 axes in 4.5 min, 65 gap tables in 1.3 min, S1 10 s, S2 12 s. 34 proposals polished and scored exactly
  (`run_candidates.py`, about 8 minutes with the baseline test run competing for the CPUs).
- The breast cap and the member radius never bind on a best arrangement (cap excess -40 mm or less; member 13.36 mm kept everywhere but one row).
- Joint-coaxial idea scored: a module pair on the model's lateral axis through the stance LJC pokes 12.5 mm through the skin (0.2 mm through
  with adr-0047's HJC x, predicted). Disproven as placed.
- 02:26 UTC: the session's container restarted mid-turn. Files on disk survived; the baseline `fy test` run was killed part-way (to be rerun).
- Hip goal's note (02:18 UTC), not checked here: pelvis modules 2 and 3 of the committed reservation sit directly above each hip joint centre
  (bottom face 0.3 mm above the hip plane), where hip hardware wants to be.

## P3

- 02:54 UTC: phase p3-review. Round 1 packaged at commit fc774f6 with the three trunk caches included; Athena on Sonnet, fresh subagent, the printed
  prompt verbatim. Her scratch copy had no interpreter with scipy; I linked the repo's `.venv` into the scratch directory before starting her (nothing
  else added). She installed the packages into the system Python instead.
- Review 1: 13 upheld, 6 weakened (C3, C5, C6, C7, C15, C20), 1 untested (C19), 0 refuted. Her reruns of modes, candidates, tube trade and both
  searches were byte-identical; the committed `b1_baseline.json` was stale (my refactor of `tube` after the run).
- Answer (`responses/response-1.md`): static rows and the extract check added to `modes.py`; first cut of the digest parser read the wrong table
  (16.53 instead of the stand_static 16.15), fixed before any commit; tracking-fraction modes `level_g80` / `level_g50`; pelvis-origin shift for
  adr-0047 (largest p95 change 1.15 N m); `check_fine.py` (channel gap without the 1 mm sampling, 0.008 mm at most); Sibson Table 4 re-read from the
  table page with SDs. Claims C3, C5, C6, C7, C11, C12, C14, C15, C19, C20 reworded, C21 to C26 new. 17 tests pass.
- Round 2 packaged at 55e2c94 (same includes, `.venv` linked into the scratch copy again). Review 2: 23 upheld, 2 weakened (C25, C26), 1 untested
  (C19, the publisher refused her proxy). Her reruns were byte-identical except `modes.json` at 1e-6 N m.
- Her finding that mattered: the repo's own human-like trunk reference (`first_harmonic`) puts the lateral hinge at 38.0 N m p95, above my level row
  and my 80 % margin. I had not looked at it. Rebuilt it in `modes.py` with the pipeline's functions (matches the extract to 0.0004 N m), added
  `fh_level`, raised the sizing answer to 62.9 / 38.6 / 5.9 N m and the fallback to 120.8 / 38.0 / 5.4.
- C19 recomputed with the table's own statistic (per-subject RMS of the mean curve): the human lateral value lies between level and the human-like
  reference; the axial row (omitted before) is far below human because the model has no arm swing.
- New claims C27 (s5) and C28 (hand-over and its limits). `responses/response-2.md`.
- About 03:46 UTC: the baseline `fy test` finished: 3524 passed, 15 failed, 73 skipped in 202 files, 3759 s on 2 workers. The 15 are in 10 files, none
  under `experiments/`: test_bias (2), test_characterization_file, test_drives_shoulder (g6), test_shoulder_packaging (g5), test_thread_csv,
  test_thread_hook, test_ui_graph (3), test_ui_impact (2), test_ui_library, test_ui_why (2). The branch differed from main only under `experiments/`
  and the ticket when it ran.
- About 03:47 UTC: the container restarted again; the scratch fields under the temp directory are gone (rebuildable in 6 minutes, not needed again).

## P4

- Report, records 0005 and 0041 (proposed) and memo 103 written after review 3 and to its objection (walking mode and sizing row made one pair).
  PR 100 opened. Committed before the full `fy test` finished (the coordinator's instruction after three container restarts); the related test
  files were run directly first.
- 04:29 UTC, from the CAD workbench thread: Joe is switching the workbench to ISB axes (x forward, y up, z right; `cjc_y`, `hjc_y` heights). No
  branch carried it yet. `handover.py` now also writes `fusion_parameters_isb.csv`, `sections_3d_isb.dxf` and the two `_isb` meshes: (x, y, z) of
  the z-up set is (x, z, -y). Names follow that thread's description, not a file; HANDOVER.md says so.
- The session paused for about three hours on a usage limit; the full `fy test` was killed after 4 of 202 files and restarted at 07:5x UTC.
- 08:44 UTC: full `fy test` finished, 3524 passed, 15 failed, 73 skipped in 202 files, the baseline's 15 ids. Memo and PR updated; phase j2-awaiting-joe.
- 09:25 UTC, from the hip goal (dg-001): tp's pelvis module is 5.3 mm short beside its recommended hip layout (m2p 5.0, p3 11.5); the all-thorax
  record is what the hip needs. Added to record 0041 (D5 and Context) and memo 103 as reported, not checked here.

