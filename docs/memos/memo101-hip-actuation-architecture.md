STATE: base 72def64252cf | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3525/3612 | dirty no

# Memo 101: the hip actuation architecture (research goal dg-001-hip-arch, proposed record 0010)

## Decision summary

- **What it means for Freyja.** The hip gets three motors a side. Two identical main motors (CubeMars AKE90-8) do the walking work. Neither sits on a joint axis: each pulls its axis through one short cable stage of about 3:1. A smaller third motor turns the thigh about its long axis. The two main axes are not "swing forward" and "swing sideways": seen from above they are turned about 25°, so each motor carries half of both motions and the two share the load evenly. One main motor lies flat in the pelvis just above the joint, the other rides in the top of the thigh. The motor bodies fit inside the skin with 4 mm to spare, provided the spine's motors leave the pelvis, which the trunk research already proposes.
- **The earlier AKH70 plan does not work.** The AKH70-48 is too slow for walking at any gearing (3.7 rad/s flat out; the hip needs 5.3 to 6.2). The AKH70-16 would need four motors a hip and still fails.
- **What "fits" covers.** Motor bodies and a 45 mm ball for the joint, nothing else. No cable, pulley, bearing, frame, driver or wiring has been placed. It shows the layout is possible, not that it is packaged.
- **The catch.** By adr-0009's rule the two AKE90-8 are 12 to 29 % short on one check out of four: the worst stride of all, times 1.5, must stay inside what the motor may repeat forever. The other checks pass with room. The gap closes if the motor may repeat 62 to 71 N m; it is rated 55 continuous and 170 peak. That is one question for CubeMars or a bench, and the record is conditional on it. The motor's magnets and windings are not the limit; the unknown is what its built-in 8:1 gears may repeat.
- **Checked by a referee.** A separate model tried to break the 24 claims behind this over four rounds. None was refuted. She corrected five of my statements along the way (listed under "My mistakes").
- **Numbers that matter** (pass is 1.00 or less):

  | | this result | beside |
  |---|---|---|
  | worst-stride check, two AKE90-8, axes turned 27° | 1.12 (1.24 with a 10 % speed margin) | 1.43 on the model's own axes; AKH70-16 pair 3.9; AKH70-48 pair 5.1 |
  | the same on the dataset's own flexion torque | 1.23 (1.29) | 1.11 on the model's own axes |
  | typical hard stride (95th percentile × 1.5) / heating | 0.86 / 0.23 | pass at 1.00 |
  | torque the AKE90-8 must repeat to pass | 62 to 71 N m | rated 55 continuous, 170 peak |
  | fit: spare room / skin margin | +4.1 mm / 9.2 mm | 5 mm skin margin required; both motors in the pelvis: 7.7 mm short |
  | main motors a hip | 2.8 kg, 968 USD, no drivers or encoders included | AKH70-48 pair: 2.8 kg, 1398 USD with both |

- **Decisions for Joe**
  1. Accept record 0010 as the hip architecture, conditional on the motor question. Recommend yes.
  2. Put the motor question to CubeMars now (the 48 V torque-speed curve as data, and the torque the AKE90-8 may repeat every stride), and bench one unit if the answer is vague. Recommend yes; nothing else should be ordered first. If the answer is "55 N m", the choice is between a third AKE90-8 and a frameless motor with a gearbox that has a printed repeated-torque rating (finding 14); neither is ready today.
  3. Keep the spine's motors out of the pelvis (record 0041 as the trunk research proposes it, not its `tp` alternative). Recommend yes.
  4. Leave the turn at 25° until the flexion-torque question (the ankle gain in ENVELOPE.md) is settled. Recommend yes: 25° is the turn that is least bad whichever torque is right.
  5. Bring the hip's axis map into the main tools by a builder's brief once the record is accepted. Recommend yes.
- **What would change the conclusion.** CubeMars saying 55 N m is the most it may repeat (then a third main motor is needed, and it does not fit yet). The real torque-speed curve being more than about 10 % slower than the chart image. A task faster or harder at the hip than walking at 1.6 m/s (stairs, sit-to-stand, running: no data in the repo). Pelvis structure failing to pass around two flat motors that span the pelvis side to side.

## Findings

Each finding opens with one plain sentence. "Claim Cn" points at `experiments/dg-001-hip-arch/package/claims.md` on the branch `exp/daedalus-dg-001-hip-arch`, where the script and file behind the number are named. The referee's verdict on each claim is in the table near the end.

1. **A motor straight on the axis cannot carry the hip.** With no gearing outside the motor, the best catalog unit that is fast enough is at 2.15 on flexion and 2.38 on adduction against the typical hard stride (kill line 1.5). Claim C3.

2. **Through a cable stage, only the AKE90-8 comes close with one motor an axis.** On the model's own axes it is at 1.43 on flexion and 0.95 on adduction. Next is the AK10-9 V3 at 2.9; the AKH70-16 is at 4.8 and the AKH70-48 at 5.1 (table line for the last two). Claims C4 to C6.

3. **The vendor's chart disagrees with the catalog's two table points, and it changes the answer.** The AKE90-8's 48 V chart reads 172 rpm at zero torque where the table says 210, and 132 rpm at 55 N m where the table says 120. The chart is slower below about 43 N m and faster above; the hip's fastest moments are at low torque, so the chart is the harder limit here. On the table line the turned pair passes (0.96); on the chart it does not (1.12). The chart is the better evidence, so the recommendation is made on it. Claim C5. Figure 1.

   ![Figure 1](memo101-assets/torque_speed.png)

4. **Turning the two main axes about 27° shares the load between the two motors.** On the model's axes the flexion motor is overloaded (1.43) while the adduction motor idles (0.95). Turned, both are at 1.12. The turn keeps the joint well-conditioned over the whole range (0.63, floor 0.5) and costs rotation travel: the rotation axis has to turn through 151° instead of 89°. Claims C7 to C9. Figure 2.

   ![Figure 2](memo101-assets/turn_angle.png)

5. **Only one of the four checks is open, and only on the worst 1 to 3 % of strides.** Typical hard stride 0.86, heating 0.23, tail 0.24. The open check is the worst-stride envelope: it is exceeded on 1.4 % of strides at 1.6 m/s (2.8 % with the speed margin). Two or three of the 17 subjects set it. Claims C10, C14.

6. **The gap is one number: the torque the AKE90-8 may repeat.** The pair passes at 62 N m (68 with the speed margin, 69 to 71 on the dataset's own flexion), against 55 rated continuous and 170 peak. At the peak rating it would be at 0.40. Claims C11, C12.

7. **Which flexion torque is right moves the best turn, not the conclusion.** ENVELOPE.md names the dataset's own flexion moment as the sagittal sizing basis until the ankle gain is explained. On it the model's own axes are at 1.11 and the best turn is 10° (1.06); the 27° turn is at 1.23. A_filtered punishes a small turn much harder (1.34 at 10°), so the turn that is least bad on both is 25° (1.22, or 1.27 with margin). Claim C17. Figure 3.

   ![Figure 3](memo101-assets/turn_basis.png)

8. **Coupling the two motors gains nothing.** The best of every way of mixing two motors onto the two axes is 1.124 against 1.123 uncoupled. A differential on the model's axes is worse (1.47). Claim C13.

9. **The motor bodies fit with one main motor in the pelvis and one below the joint, by 4 mm.** Skin margin 9.2 mm at the neutral pose (5 required) and 5.0 mm over the hip's whole range. Both below the joint also fits (2.4 mm) and costs 2 % of load. Both in the pelvis does not (7.7 mm short). "Fits" means the motor bodies and a 45 mm joint sphere only, and it depends on that sphere: with a 55 mm joint the layout is 1.9 mm short, with 35 mm it has 6.0 mm. Claims C20, C22. Figure 4.

   ![Figure 4](memo101-assets/fit_pelvis_and_carrier.png)

10. **A spine motor in the pelvis takes the hip motor's place.** With the modules where main reserves them today, not even one AKE90-8 fits in the pelvis (9.9 mm short), and they overlap the hip joint itself by 44 mm. With the trunk research's `tp` alternative (one module on the midline) the layout of finding 9 is 5.3 mm short and the both-below-the-joint variant 15.8 mm short. One reserved module sits on the hip joint itself: its bottom face is 0.31 mm above the joint centre. The research ticket's fit gate asks the hip to clear today's reservation, so by the ticket as written no layout passes (the recommended one is 10 mm short); the result in finding 9 is with the spine motors gone from the pelvis. The numbers beside `tp` are best-found values, good to a few millimetres. Claims C19, C21, C23.

11. **The fallback of a third main motor is not shown to fit.** Three AKE90-8 (two sharing axis 1) pass the load check as rated (0.92, or 1.00 with margin), but the best placements found are 4.4 and 4.6 mm short. Claim C22.

12. **Moving the hip joint centre 13.5 mm back (adr-0047) changes no hip torque.** Checked on Joe's PC on a subset; the files did not reach the branch, so the referee could not rerun it. Claim C2.

13. **The rotation motor is a smaller question and stays with record 0013.** On the thigh's axis, through a ratio of 3.5 to 6.7, an AK10-9 V3 (0.94 kg) passes on the table line and an AKE90-8 on the chart. With an AKE90-8 body as the rotation motor the layout still fits, by 3.1 mm. Claim C15.

14. **A frameless motor with our own gearbox passes the motor checks, but it is a route, not a candidate.** Accepted record adr-0046 lets a frameless motor repeat its peak torque, with heat checked separately. On that rule a CubeMars RI115 (1.1 kg) is at 0.48 to 0.50, an RO100 lite (0.5 kg) at 0.52 to 0.55 and an RI85 (0.4 kg) at 0.63 to 0.67 on the turned axes. Each needs 23:1 to 87:1, which means a gearbox ahead of the cable stage, and the catalog has no gearbox near the hip's torque (the largest is rated 15 N m; the axis sees 111 to 203 N m). No gearbox, housing, bearing or encoder for it has a size or a mass, so fit is unknown. What it tells us: the motor is not the limit. The open number is what the gears may repeat, and a gearbox with a printed repeated-torque rating would answer it from a datasheet. The referee asked for this check in round 3; it was added after her last rerun and she did not rerun it. Claim C24.

## Decisions for Joe, in full

1. **Accept record 0010 (proposed in this PR)?** It fixes the kinematics (three axes through the hip joint centre, the two main ones turned), the motor and its count, that each main motor works through its own cable stage, and where the bodies sit. It does not fix ratios, cable, pulleys, bearings or the rotation motor. Recommend accepting it as conditional (its D5).
2. **The motor question.** Ask CubeMars for the AKE90-8 KV35's torque-speed data at 48 V and for the torque it may repeat on every stride, about once a second, for hours. If they give no number, bench one unit (484 USD plus a driver). Recommend doing this before anything else on the hip. If the answer is 62 N m or more on the chart's curve, the record stands as written; at 71 N m it stands on every reading here.
3. **Spine motors out of the pelvis.** Record 0041 as proposed already does this. Its `tp` alternative forces both hip motors below the joint. Recommend 0041 as proposed.
4. **The turn angle.** 25° to 27°, provisional. Recommend not fixing it until the flexion-torque question is settled; nothing downstream needs the exact angle yet.
5. **The axis map as a tool.** The turned-axis map and the chart reader live on the experiment branch. Recommend a builder's brief to bring them into `tools/drives/` and the catalog after the record is accepted.

## My mistakes

- **I called the layout "promising by the ticket as written", and it is not.** The ticket's fit gate keeps the spine reservation, which no layout clears. The referee caught it in round 1.
- **"No hip layout can clear the reservation" was more than a search can show.** The referee caught it in round 2. It is now a geometric fact (the module sits on the joint) plus best-found numbers.
- **I dropped the frameless motors without checking adr-0046,** which gives them a higher repeated torque. The referee caught it in round 3; finding 14 is the result.
- **"The chart is slower than the table line" was half true.** It is slower below about 43 N m and faster above. The referee caught it in round 4. The numbers were right; the sentence is corrected here and in the record.
- **The rotation motor's ratio stage is not placed,** and my first wording of the fit did not say so. The referee caught it in round 1.
- **I wrote the scoring ticket myself.** The charter wants Joe and the planning thread to write it. The gates were committed before any score and never changed, but nobody else checked them first.
- **The ticket scores on the wrong flexion torque by the repo's own statement.** I made A_filtered the headline although ENVELOPE.md names the dataset's own flexion as the sagittal basis. I ran the second basis only at the end. It moved the table-line result from pass (0.96) to fail (1.08) and the best turn from 27° to 10°; the recommendation now covers both.
- **I scored for an hour on the catalog's two table points before finding the vendor charts in the repo.** The charts reversed the first headline.
- **My first sensitivity table was read at a knife edge.** The best ratio puts the fastest sample exactly on the speed limit, so any small added torque gave absurd numbers. The speed margin fixes it; both numbers are reported.
- **The fit search first moved the lower motor with the wrong link** (the model's axes, not the turned ones). Found before any claim was written; rerun.
- **Lost work.** The first family search held its results in memory and died with a machine restart (20 minutes). Three restarts and one three-hour stall cost about four hours of wall clock in all.
- **The adr-0047 what-if files are not in the repo.** The PC session that produced them hit its usage limit before committing.

## What was not done

- No structure, bearing, pulley, cable run, driver, encoder or wiring is placed. The fit is motor bodies and a 45 mm joint sphere in the skin.
- No cable type, size, preload or pulley radius is chosen (record 0011). The cable efficiency is assumed 0.95 [design]; 0.90 costs 5 %.
- The four-bar candidate for the second axis was not assessed.
- No task other than walking at 0.5, 1.4 and 1.6 m/s and the static rows. Stairs and sit-to-stand would add slow, high torque, which the cable stage serves well (128 and 174 N m continuous at the joint). Running would add speed, which it does not (the hip tops out at 6.7 and 4.9 rad/s on the two axes).
- The AKE90-8's friction, gear inertia and life are not published; friction of 0.8 to 2.2 N m costs 2 to 5 %.
- The charts were read from images for two units only (AKE90-8, AK10-9 V3). Other units are scored on their table points.

## The referee's verdicts

Athena (Sonnet, started through `fy agents package`, with no access to my notes) reviewed the package four times, the cap. No claim was refuted in any round. Her last table, unedited (`reviews/review-4.md` on the experiment branch): 12 upheld, 3 weakened, 9 untested.

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | reran `demand`: all 17 per-speed statistics equal the claim and the stored file; 31 tests pass including the 18-value record check |
| C2 | untested | the package concedes the evidence files are absent; only a code argument (root_ref = hip_midpoint) which I read but did not run |
| C3 | upheld | reran `direct`: AKE90-8 2.1488 / 2.3831 recurring peak; AKH70-48 1.82 / 1.88 with speed row 1.69 |
| C4 | untested | 15 minute sweep not rerun; stored values consistent with summary, and the AKE90-8 turned-scan model-axes numbers (1.283 / 0.823 / 0.465) match |
| C5 | weakened | chart numbers read off the image match, but "slower than the line" is false at the rated point (about 132 against 120 rpm) and the AKE90-8 axis calibration lacks the printed-rated-point check |
| C6 | untested | 25 minute candidate search not rerun; only the one-per-hinge 1.283 / 1.434 matches reruns of the scan values |
| C7 | upheld | chain tests pass; my K recomputation uses `chain.solve` and gives the identity at zero turn |
| C8 | upheld | reran `final` for both boundaries: byte-identical, 0.957 / 0.951 and 1.123 / 1.117 at -27, speed fractions 0.973 / 0.985 / 0.996 |
| C9 | upheld | independent recomputation of the singular floor in both directions: 0.633 at -27, 0.581, 0.490, 0.535, 1.0 |
| C10 | upheld | `final --boundary chart` identical: rows 1.123 / 0.858 / 0.242 / 0.743 / 0.230 and strides outside 0.0135 |
| C11 | upheld | `final` reruns identical for margin points 1.026 and 1.235 and every sensitivity row; the margin is a [design] choice and is labelled |
| C12 | untested | `needed` searches not rerun |
| C13 | untested | 30 minute coupling search not rerun |
| C14 | upheld | chart holdout rerun byte-identical (two-point not rerun); wording about AB14 / AB15 matches the stored file |
| C15 | untested | the menu numbers match the `final` rerun (0.912 at 6.70, 0.528 at 3.55), but the rotation pack at +3.11 mm was not rerun |
| C16 | upheld | reported figures (2.8 kg, 113.9 / 135.7 N m, 3.5 W, inertia 0.16 / 0.29) match the `final` rerun's `reported` block |
| C17 | untested | `needed --basis dataset_direct_fe` not rerun |
| C18 | upheld | the 11 fit tests pass; stored placements re-verify to within 0.001 mm |
| C19 | upheld | reservation geometry recomputed by hand: bottom face 0.31 mm above the HJC, HJC under the footprint at 29.3 mm radial distance; sphere overlaps match the stored values |
| C20 | weakened | A5 pack re-verifies at +4.056 mm and `m_F` 9.156, but "fits" covers cans and a [design] 45 mm sphere only, with no ratio stage placed, and flips at 55 mm |
| C21 | weakened | r0047 and base packs re-verify at -10.413 / -9.960 and `m_F` 0.718 / -0.801, but the package itself calls the trunk-arrangement values unconverged and non-monotone |
| C22 | untested | the three-unit packs (25000 evaluations) and the 35 / 55 mm sphere packs were not rerun |
| C23 | upheld | the reservation geometry checks and the verdict follows the ticket's F; the A5 reading with the reservation removed is labelled as the proposal's choice and L is reported open |
| C24 | untested | the 25 minute frameless run was not rerun; the claim is correctly scoped as a route with the gear stage unscored |

- **"Untested" means she did not rerun that script in the last round.** The 15 to 30 minute searches were rerun in some rounds and not others (round 1: 13 upheld, 7 weakened, 3 untested; round 2: 14, 1, 8; round 3: 10, 8, 5). Three claims rest on my runs alone: C13 (couplings gain nothing), C24 (frameless motors, added after round 3) and C2 (the adr-0047 check, whose files are not in the repo).
- **Her standing reservations.** The fit is motor bodies and an assumed 45 mm joint ball, not the ticket's full fit test, and it flips at 55 mm. The conditioning margin is thin: 0.63 at 27°, 0.49 at 35°. The best ratio and turn were chosen on the same strides they are scored on; leaving subjects out keeps the turn but moves the result by up to 0.1 (two fast subjects set the speed limit). The ticket and its approval block were written by me under Joe's standing instruction and are not Joe's approval of the gates.
- **Why the loop stopped on the cap and not on agreement.** Each round reran a different subset, so verdicts kept moving between "upheld" and "untested". No verdict moved to "refuted".

## Tests

- **This branch adds no code to main,** so the repo's suite tests only that the record, the memo and the regenerated roadmap files parse. `fy test` before the record's commit ran 33 files and reused 169: 490 passed, 15 failed, 2 skipped. `fy state` after it: 3525 of 3612.
- **The 15 failures are not this branch's.** The same 15 fail on untouched main (dd2b1cd) in this cloud container: `test_bias` (2), `test_characterization_file` gf5, `test_drives_shoulder` g6, `test_shoulder_packaging` g5, `test_thread_csv` gs5, `test_thread_hook` (1), `test_ui_graph` (3), `test_ui_impact` (2), `test_ui_why` (2) and `test_ui_library`'s memo-date test. I ran main's suite in a second worktree to check. Most look like the Linux and Windows difference the portability memos describe; I did not investigate them.
- **The research code has its own tests** on the experiment branch: `python -m pytest experiments/dg-001-hip-arch/tests`, 31 passed (the load engine against adr-0009's rows and `sim/benchmarks/gait_extract.json`, the turned-axis map against MuJoCo, the fit engine against `tools/envelope`).

## Reproduce

Branch `exp/daedalus-dg-001-hip-arch`, directory `experiments/dg-001-hip-arch/`. `package/claims.md` lists every claim with its script and results file; `python experiments/dg-001-hip-arch/package/summary.py` prints every headline number from the stored results in seconds; `report.md` has the run's costs, the approaches that failed and the referee's table; `ledger.md` has every attempt. The experiment branch was at commit 0297b6d when this memo was written (the report and the final referee table); a later commit there only sets the run's status to "awaiting Joe". This pull request carries the record, this memo and its four figures, and no experiment code (the charter: experiment code reaches main only through a builder's integration brief).
