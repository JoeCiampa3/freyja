# dg-004-ankle: Athena review, round 3

Commit 8752044d. Judged against `docs/briefs/daedalus/dg-004-ankle.md` as written. Scratch copy only. Reviews 1 and 2 were read for what they
flagged; every number below is from this round's own runs.

## What I ran

- `pytest experiments/dg-004-ankle/tests`: 70 passed (17 s).
- All seven scripts rerun from scratch in the scratch copy (a1, a2 1257 s on 4 workers, a3 196 s, a4 879 s, a5 ~400 s, a6 1234 s, a7 90 s; a2/a4/a6
  ran concurrently on 4 CPUs). Committed `out/*.json` copied aside first. A numeric diff of every regenerated json against the committed one at 1e-3
  relative: 0 differences in all seven files. Console numbers match the claim text where I looked (list below). a5 and a7 were rerun after a4/a6 had
  rewritten their jsons, so the chain a4, a6, a5, a7 is closed, not read from committed files.
- An independent per-stride check not using a7's kinematics code (for C19): the n = 3 tandem (`a5_tandem.tandem` of RO60 lite), the reference_D
  ratio table (N = 11, 32, 41, 46, 46, 45 at pf = -62.1, -37, -20, 0, 15, 25 degrees) interpolated over pf, eta 0.90, no screw inertia, through
  `anklelib.map_1dof` and `torque_available`. Envelope row 0.881 / 0.905 on D (1.4 / 1.6 m/s) and 0.957 / 1.052 on A (claim 0.90 and 1.05). Per
  stride on A: 2 of 1976 stride-limbs exceed 1 (AB21 left 1.052, AB15 left 1.002), 5 exceed 0.95, all left limb; on D none exceeds 0.95.
- `a3_fit_survey.json` `second_circle` read for C20 (below).
- ENVELOPE.md / DIGEST.md figures that the claims quote were not re-read this round except through the tests (C1 reproduces the 12 ENVELOPE ankle
  rows, `test_ankle_package.py`).

## Ticket checks

1. **Objective and thresholds as written.** The package tests Fit (oracle, 5 mm, caches), Demand (D4 rows, balance factors, adr-0046 T_rep,
   both bases, both speeds, per-sample rotor inertia), Passage (rod 7.9 mm; structure section stated generically, see below) and Cost. Part 1 of
   the objective (what the undriven ie hinge is instead) is not answered, only bounded (C20); parts 2 and 3 are answered by a concept (RO60 lite
   tandem, slider-crank). Part 4 (load case) has A and D, an ie bracket, standing, and for stairs a "no source: not read in this run" line.
   That is "not obtained", not "none exists"; the ticket accepts a cited source or the statement that none exists, so stairs is still open. No
   claim covers it, so no verdict, but the record may not call it "no source".
2. **Circularity.** The reference geometries are the best of a grid scored on the same trials (in-sample); the package says so in C15 and gives
   holdout halves (0.84 to 0.90 on D for n = 3). The A / D choice is not validated against anything independent (C19). Not circular for the
   ENVELOPE rows (C1).
3. **Baseline.** Catalog motors are scored under the same rules; the n = 3 pass rests on a 0.23 mm fit margin (5.23 against 5) over an `[est.]`
   housing allowance, 0.1 mm of knee keep-out clearance, rod angles 13.6 and 14.7 degrees against a 15 degree `[design]` limit, and body tilt at
   the search bound for n = 3 (my reading of `threshold_sensitivity/tilt`: at_bound true for RO60 lite n = 3 and 4). The package states all
   of these in C15.
4. **Reruns.** See above: all seven jsons reproduce.
5. **Frozen and negotiable.** t = 5 mm held; adr-0009 factors, adr-0046 T_rep (datasheet peak for frameless) used as written; adr-0001 respected
   (heel pin only); no gait run; arrays by hash. Crossed negotiable items costed: knee share (C15(b), C21), tandem needs an adr-0035 D2
   load-sharing rule (stated as a [design] equal-sharing assumption, not written as a rule), slider-crank is not an admitted element type, screw /
   nut / guide / rod / shaft have no catalog entry, ie bracket (C20). Heating between tandem stators is not modelled (thermal row 0.64 at n = 3
   has room).
6. **Citations.** Sun 2018 is quoted as unverified context, nothing rests on it. Screw ratings are the knee goal's. L10 formula `[source needed]`.
   Housing allowances and mass lines are `[est.]`. Stairs: see 1.

## What I found that the claims do not say

1. The per-stride windows cut the left limb's push-off at the edge (carried from review 2, upstream of the package; the same arrays reproduce
   ENVELOPE.md). My per-stride check shows the only A strides above 1 are left-limb, so the A / D discrepancy at n = 3 sits in the strides most
   exposed to that segmentation. Not checked by the package; the check that would settle it is re-segmenting the left limb at its own heel strike.
2. Life row fails at the cited lead (u_life 1.14 at the n = 3 reference, "all+life 0" admissible geometries for every body at n = 3 and 4).
   C16 states this; C15's "fits and passes on basis D" holds for D4's four closable rows only, not life. The ticket's Promising row 2 lists the
   four closable rows, so the ticket is met on its own list.
3. The section left for structure at the reference rod (ticket Promising 3, "the section left for structure is stated") is still the generic
   39.0 mm figure of C5 (free rod, free tube), not computed for the reference rod's line at station 370. Carried from review 2.

## Claim notes

- C1: tests pass; counts and 12 ENVELOPE rows reproduce.
- C2, C3, C4: a1 rerun json identical; console figures as in the claims (135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6; top 5 % at 1.6 m/s on D is
  52 stride-limbs from 2 of 17 subjects, AB07 77 %, on A 13 subjects).
- C5, C6: a3 rerun identical.
- C7, C8: a2 rerun identical; AKE90-8 2.18 / 1.86, 1.98 / 1.69, 1.75 / 1.38, pair 1.22 / 1.05, T_rep at peak 1.57 / 1.36.
- C9, C10, C11: a4 rerun identical.
- C12: a6 rerun identical; held-out and in-sample figures as quoted (RI85-PH 2-hinge 1.19 to 0.97 in-sample, held 1.06/1.14 and 1.14/1.09 for the
  `q0>=0` family; RI75-PH preloaded in-sample 0.99 on A, split 0.76/2.44).
- C13, C14: a5 rerun identical (log: RI75-PH n = 3 0.91 / 1.00 / 1.06 / 1.16 at its columns, 7.7 mm; n = 4 4.6 mm).
- C15: a7 log: `ref_D passes True st 80 pin (-36,0,5) Lr 199 motor 5.23 knee 0.1 rod10 7.9`, D 0.90 sag 0.90 eta.85 0.95, A 1.05; 339 admissible, 123
  pass D at sag, 0 pass A at sag; n = 4 `reference_A` D 0.71 A 0.83, 81 admissible, 82 A-passing geometry-and-lead combinations; tighten table
  base 339/123/0, ang10 181/73/0, skin6 175/65/0; no keep-out 339 to 349, 123 to 136.
- C16, C17: a7 log: u_life 1.14, F 3463/4151, reqCa 11502, side 788/956; N 11/32/41/46, T_rep 74/205/264/298, T_cont 25/.../99.
- C18: json masses 1.915 kg at 138 mm, 0.553 kg m^2 (n = 3); 2.237 kg at 137 mm, 0.644 (n = 4 reference_A); RO100 lite 1.55 kg at 184 mm.
- C19: now says, in so many words, that the package has no check that separates A from D where it matters. My per-stride run supports the
  mechanism it gives: A's n = 3 fail is two left-limb strides (1.052, 1.002 of 1976), D's worst stride is 0.905. D rests on the ENVELOPE.md
  sentence only. The claim is accurately worded.
- C20: the ie rod range (45 degrees either way, a7 `ie_range`) and the load numbers (49 N m p95 at 1.6, 113 N m largest sample, from the 1.4 m/s
  row) reproduce. The sentence "no second drive was placed beside the RO60 lite tandem" is correct and the claim does not overreach. One number does
  not reproduce: "a second circle of at most 9 to 19 mm" for bodies of 76 and 82 mm at stations 50 to 150. From `a3_fit_survey.json`
  `sections.by_station[*].second_circle`: the 76 mm body leaves 13.2 to 18.7 mm and the 82 mm body 7.2 to 11.7 mm over those 11 stations. The
  maximum for the 82 mm body is 11.7, not 9; the 80.5 mm body lies between the two, so its maximum is about 13 to 14 mm. The direction and
  the conclusion are unchanged (nothing larger than 19 mm), but the quoted lower end understates the room by about 2.7 mm.
- C21: a7 rerun identical: 27 geometries, 0.77 D / 0.89 A at sag, motor margin 6.26 mm at station 100; none admissible with keep-out, 0.42 mm short.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | test_ankle_package.py reproduces the 12 ENVELOPE ankle rows; 70/70 tests pass; trial counts 594/938/1038 |
| C2 | upheld | a1 rerun json identical; 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6, speeds, RMS, power match (left-limb window-edge caveat is upstream) |
| C3 | upheld | a1 rerun: A/D 6 and 7 %, DF spike 182.0 vs 22.5, top 5 % on D from 2 of 17 subjects (AB07 77 %), 13 on A |
| C4 | upheld | trial numbers reproduce; the literature figure is stated as unverified context with nothing resting on it |
| C5 | upheld | a3 rerun json identical; margins, circles, 0.50 mm against the section file, 39.2/39.0 mm |
| C6 | upheld | a3 rerun identical: 43.5 mm at the centre line, none 20 or 25 mm off, 13.5 mm for the 6 mm pair |
| C7 | upheld | a2 rerun identical: AKE90-8 2.18/1.86, 1.75/1.38, pair 1.22/1.05, T_rep=peak 1.57/1.36; AKA60-6 exclusion stated |
| C8 | upheld | a2 and a5 rerun identical json; RO100 lite 0.89/1.02, RI85-PH 1.18/1.34, fitting kits 2.12 to 5.28 on D |
| C9 | upheld | a4 rerun identical (580 combinations, 2.66 D / 3.06 A); ie sweep limit stated, extremes deferred to C15 |
| C10 | upheld | a4 and a2 rerun identical: stacked RI75-PH 1.72 on D with no ie, 2.69 with full ie; no arrangement keeps 5 mm; scope (single-kit stacks) stated in C20 |
| C11 | upheld | a4 rerun identical: RI50 68 to 82 N m of ie torque, no stacked arrangement keeps 5 mm |
| C12 | upheld | a6 rerun identical: 134.1 to 89 N m, 2.63 to 2.24, 1.19 to 0.97, bias spring A split 0.76/2.44; edge-of-grid and widened-grid disclosure is in the claim |
| C13 | upheld | a5 rerun identical: smallest-n entries and housed margins 7.8/7.1/6.2, 7.7/4.6, 6.0/4.8, 3.1/2.4, 3.0/2.0 |
| C14 | upheld | a5 rerun identical: trunnion best 4.49 mm (0.95 at sag) and 3.33 mm, nothing admissible |
| C15 | upheld | a7 rerun identical json and my independent per-stride recomputation gives 0.905 D / 1.052 A at n = 3; rests on 0.23 mm fit over [est.] housing, a best-of-grid pick and 0.1 mm knee clearance, all stated in the claim |
| C16 | upheld | a7 rerun: u_life 1.14, required 11502 N vs 10.1 kN, 3463/4151 N, side 788/956 N, spring case 6450 N with 0.79/0.99 at sag |
| C17 | upheld | a7 rerun: N 46/41/32/11, T_rep 298/205/74, T_cont 99/25 |
| C18 | upheld | a7 and a5 rerun: 1.915 kg at 138 mm, 0.553 kg m^2; 2.237 kg at 137 mm, 0.644 kg m^2; RO100 lite 1.55 kg |
| C19 | upheld | verdict change reproduces (0.90 D / 1.05 A at n = 3, 0.71 / 0.83 at n = 4); my per-stride run shows A's fail is 2 of 1976 left-limb strides (1.052, 1.002), D's worst 0.905, so "few stride-limbs" and "no discriminating check" are right |
| C20 | weakened | ie rod range and the 49/113 N m load numbers reproduce, but "second circle at most 9 to 19 mm" does not: a3 gives 13.2 to 18.7 mm (76 mm body) and 7.2 to 11.7 mm (82 mm body); the objective's "what the undriven hinge is instead" stays unanswered, as the claim says |
| C21 | upheld | a7 rerun identical: 27 geometries, 0.77 D / 0.89 A at sag, 6.26 mm at station 100, 0.42 mm short with the keep-out |
