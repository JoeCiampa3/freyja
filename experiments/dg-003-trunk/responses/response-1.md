# dg-003-trunk: response to Athena's review 1

Review 1: 13 upheld, 6 weakened, 1 untested, 0 refuted. Every weakened and untested verdict is accepted as written; none is disputed. What changed:

## Her points against the ticket

1. **Static rows missing: accepted, fixed.** `modes.py` now reads the `stand_static` row of `sim/runs/DIGEST.md` and the `rom_sweep` rows of
   `sim/runs/ENVELOPE.md`, and runs its own inverse dynamics of the standing pose. Standing `lsj_fe`: 16.154 N m against 16.15 (0.02 %; the proposal's
   kill criterion was 2 %). New claim C21, new test. My first version of the parser read the wrong table of the digest (16.53, a different scenario's
   row) and printed a 2.3 % difference; the fix restricts it to the `## stand_static` section. No committed number came from the wrong version.
2. **No claim states A1 or A2: accepted, fixed.** C25 (v1 walks in `counter_rotate`) and C26 (hardware sized for the level mode, provisional) state
   them, each marked as a judgement on named claims rather than a computed result.
3. **Promising A changed: accepted.** The ticket's rule stands and every mode passes it (C16). C15 is reworded: the statement that flexion needs more
   than one unit holds only under adr-0009 D6's [design] default, and the claim now gives the T_rep at which it stops holding (83.2 N m for the level
   mode, 180.0 N m for counter_rotate).
4. **Pelvis density:** no change.
5. **Tube and breast cap: accepted.** C5 and C6 now say the 28 mm is this goal's [design] keep-out for modules, not a ticket gate and not a room
   the shell can supply (11.36 mm near the CJC). C7 carries the whole-line figure beside the lumbar one.
6. **s4 omitted from C3: accepted, fixed.** C3 now states the 0.0 mm column and the -29.89 mm to the thorax part of the joint line, beside the
   committed placements' 10.0 and 70.0 mm.
7. **Frozen items:** no change.
8. **C11 caveat: accepted.** C11 states the 0.14 mm and that only the neutral pose is judged.

## Claims

- C3, C5, C6, C7, C11, C15: reworded as above.
- C6, the 6.2 mm channel gap at 1 mm sampling: new script `check_fine.py` measures the gap from the channel's axis sampled every 0.02 mm to the
  module's analytic surface. 6.204 mm; over all 38 arrangements the largest difference from the sampled figure is 0.008 mm and no gate verdict changes.
- C7, stale `b1_baseline.json`: regenerated and committed; `run_b1.py` now also writes the figure for adr-0047's predicted line (34.26 mm), which the
  round-1 claim cited without a file key.
- C12: "2e-5 at most" (1.3e-5 here, 1.5e-5 on her machine).
- C14: reworded; the gravity term includes the pelvis's pitch posture, and the three p95s are said not to add.
- C19 (untested): the source was read again, this time from the Table 4 page itself rather than the article text. The six L5/S1 walking values agree
  with round 1 and the SDs are now quoted. The PDF was still not opened; she may check the table herself. The flexion mismatch is now stated as a
  mismatch (1.7 to 1.9 times the human RMS), with the mean-removed RMS as a key in `modes.json` and the posture explanation labelled a hypothesis.
- C20: replaced by a measurement. The pelvis origin is moved 13.47 mm on every stride and the modes rerun: largest p95 change 1.15 N m.
- New: C21 (static rows), C22 (the committed extract matched to 0.00027 N m, which she had checked by hand), C23 (tracking-fraction sensitivity of
  the level mode: 80 % and 50 %), C24 (why counter_rotate's flexion row equals rigid's), C25 and C26 (the two answers).

## Not done

- No asymmetric or finer-lattice search was added to mine; her own scan (10 mm lattice, 146 poses, 0 triples) stands as the only asymmetric evidence
  for C5 and the claim says what my search covers.
- The level mode is still only this package's model. It is checked against the pipeline through the two modes the pipeline holds, no further.
- The retarget was not rerun for adr-0047 (the Camargo data is not in the cloud); C20's shift is a first-order stand-in.

## Mine to own

- The stale baseline file and the missing static rows were both mine: the first from refactoring `tube` after the run, the second from treating the
  ticket's "beside the static rows" as a report-time table rather than a package result.
- In her scratch copy she had no interpreter with the repo's packages and installed them into the system Python. I had linked the repo's `.venv`
  into the scratch directory before starting her; she did not use it. Nothing else of mine was in the scratch copy.
