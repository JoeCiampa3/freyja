# dg-004-ankle: Athena review, round 2

Commit 53238a17. Judged against `docs/briefs/daedalus/dg-004-ankle.md` as written. Scratch copy only. Round 1 (`review-1.md`) was read; this round checks
that the five revised claims (C4, C7, C9, C12, C15) and the three new ones (C19 to C21) say what the data say.

## What I ran

- `pytest experiments/dg-004-ankle/tests`: 70 passed (4.8 s).
- All seven scripts rerun from scratch in the scratch copy (a1, a2, a3, a4, a5, a6, a7). A numeric diff of every regenerated `out/*.json` against the committed
  one at 1e-3 relative: 0 differences in all seven files. Console numbers of each rerun match the claim text wherever I looked (list per claim below).
  Caveat on independence: a7 reads the committed `a5_tandem.json`; I also reran a5, which reproduces it, so the chain is closed.
- An independent recomputation of the headline row, not using a7's geometry code: I took the n = 3 `reference_D` ratio table (N at -62.1, -37, -20, 0, 15, 25 degrees
  = 11.3, 31.6, 40.7, 46.1, 46.4, 45.2), interpolated it linearly over pf angle, and fed it with the 3 x RO60 lite tandem, eta 0.90 and the screw inertia through
  `anklelib.map_1dof` and `rows`. Result: envelope row 0.905 on D (claim 0.904) and 1.054 on A (claim 1.049); recurring peak 0.80 / 0.86, thermal 0.64 / 0.68. The
  interpolation error is the whole difference. So the 0.90 / 1.05 are not an artefact of a7's kinematics code.
- Catalog counts behind C7: 21 `geared_actuator` and 5 `quasi_direct_drive` entries in `catalog/actuators/`; 46 scored, AKA60-6 and the six Parker kits skipped
  (a2 prints the reasons). C7 now says "20 of 21", which is right.
- ENVELOPE.md: the sentence C19 quotes ("until the ankle gain is explained the sizing basis ... is the dataset-direct column") is there (line 95), and the current
  OLS slope and peak-ratio columns for the ankle read 1.02 to 1.04 and 1.04 to 1.07, so the gain is now small.
- DIGEST.md `stand_static` ankle_pdflex 0.30 N m: confirmed (C17).

## What I found that the claims do not say

1. **What binds on basis A at n = 3 is two strides.** Using the same recomputation: of 1976 stride-limbs at 1.4 and 1.6 m/s, basis A has stride-level envelope
   u > 0.95 in 6 (AB21 left 1.054 at 1.6 m/s and 0.959 at 1.4; AB15 left 1.004; AB09 left 0.98; AB19 left 0.977 and 0.955), and only two exceed 1.0. The 99th
   percentile of the per-stride maximum u is 0.93 on A and 0.87 to 0.88 on D; D's single worst stride is 0.905. All six A strides are left-limb. The binding
   A sample is a push-off value of -176.4 N m at 9 degrees dorsiflexion, not one of the dorsiflexion spikes (see C19).
2. **The per-stride windows cut the push-off for the left limb.** In `ankle_trials_*.npy` the argmax of the plantarflexion torque falls in frames 90 to 99 for
   424 of 469 left strides (1.4 m/s) and in frames 0 to 9 for 45; right strides peak in frames 40 to 49. The wrap jump |tau[0] - tau[99]| averages 6.7 to 8.2 N m on
   the left against 1.5 to 1.6 on the right (adjacent-frame mean 2.4). 7 to 8 % of all strides (76 of 938 at 1.4, 72 of 1038 at 1.6) have the peak at frame 0 or 99.
   This is upstream of the package (the same arrays reproduce ENVELOPE.md, C1), so it is shared with the pipeline, but it means the per-stride peaks, the p95 and the
   0.90 binding sample are taken from windows whose edge sits in the push-off. The strides whose peak is at the edge have mean peak equal to the overall mean (104.9
   against 105.0 at 1.4 m/s, D), so I see no sign of a large bias, but nothing in the package checks it. The check that would settle it: re-segment the left limb at
   its own heel strike and compare the per-stride peaks.
3. **The section left for structure (ticket Promising 3) is stated generically, not for the reference.** C5's 39.0 mm beside one 10 mm rod is a free-rod, free-tube
   optimum over stations 250 to 409; I confirmed with `anklegeom.second_room` that a 39 mm circle and a 10 mm rod with 2 mm between them coexist at station 360
   (second circle 12.4 mm), so the number is sound. But the reference rod's own line (pin 36 mm behind the axis, 199 mm rod, 10 mm) is checked only for its 5 mm margin
   (7.9 mm), not for what circle it leaves at station 370.
4. **Fit of the reference rests on an `[est.]` housing allowance with 0.23 mm to spare.** Motor margin of `reference_D` is 5.23 mm for 5 mm required, with a 5 mm
   allowance around the outrunner and 4 mm per extra kit, both unsourced. The sensitivity in C15(c) is reassuring (a 6 mm skin rule leaves 175 geometries and
   best D-at-sag 0.908), which is about 1 mm of allowance error.
5. **Stairs.** `sources.md` still says the table was requested twice and not served. The ticket's accepted outcomes are a cited source scaled to Freyja or the
   statement that none exists; "not obtained" is neither. No claim covers it, so no verdict, but the record may not say "no source".

## Claim by claim

- **C1.** Tests pass; hashes and counts tested. Not circular for the ENVELOPE rows. Upheld.
- **C2.** a1 rerun: 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6; speeds 6.35/7.57 and 6.16/6.70; RMS 46.7, 47.8, 44.8, 45.2; power 434/517, 503/639,
  400/497, 458/548; stance share 99.9 to 100 %; angle at peak p5 to p95 7.8 to 22.2; speed medians 0.90 to 1.64 rad/s; walking range -37 to +27, p1 to p99 -19.1 to
  +21.8. Upheld, subject to finding 2.
- **C3.** a1: A/D 1.061 and 1.073 at p95; DF spike 182.0 against 22.5; 52 strides at 1.6 m/s from 2 of 17 subjects, AB07 77 %; on A 13 subjects. Upheld.
- **C4.** a1: 47.1/113.1 and 49.0/78.0; eversion 80.0 and 82.3 %; 15.6/43.2 and 18.2/47.2; ratios 0.138, 0.154, 0.381, 0.407; angle minima -41.6 and -30.6. The
  claim now says outright that the one published figure was read from a page summary, that its plantarflexion scale is a third of this dataset's, and that nothing
  rests on it; the arithmetic (0.11 x 64.9 = 7.1 N m, 0.11/0.37 = 0.30) is right. I did not re-read the paper (not available inside the scratch copy). As a claim of
  "this is method A's number and it is unverified" it holds. Upheld.
- **C5.** a3 rerun identical; all 17 margins, all section circles, 0.50 mm against the section file, 39.2 / 39.0 mm. Upheld.
- **C6.** a3 rerun identical: 43.5 mm at the centre line, none at 20 or 25 mm off, 13.5 mm for a 6 mm pair at 15 mm. Upheld.
- **C7.** a2 rerun identical: AKE90-8 2.18 / 1.86, 1.98 / 1.69, 1.75 / 1.38, pair 1.22 / 1.05, T_rep = peak 1.57 / 1.36; AKH70-48 8.81 / 7.52. AKA60-6 exclusion now
  stated. Upheld.
- **C8.** a2 and a5 rerun: RO100 lite 0.89 / 1.02, RI115-PH 0.90 / 1.04, RO100 std 0.98 / 1.12, RI85-PH 1.18 / 1.34, fitting kits 2.12 to 5.28 on D; margins -10.7 and
  -12.4; speed caps checked by hand in round 1. Upheld.
- **C9.** a4 rerun identical: RI75-PH 580 combinations, best 2.66 D and 3.06 A; RI70 2.97 / 3.45; RI60 4.55 / 5.31; tension 5417 N; lever margins 16.9, 11.7 ...; the
  wording now states that the swept ie range is the 1st to 99th percentile and that the extremes were not swept for this drive. Upheld.
- **C10, C11.** a4 and a2 rerun identical (1.72 D with no ie, 2.69 with full ie; RI50 68 to 82 N m; lists (c) and (d) empty). Upheld for the single-motor stacks tested.
- **C12.** a6 rerun identical: joint 134.1 to 89, RMS 45.2 to 25, DF peak 15 to 38; RI75-PH 2.63 to 2.24; RI85-PH 1.19 to 0.97 with held-out 1.26 and 1.01 (the
  `q0>=0` family, RI85-PH, as the revised sentence says); preloaded bias in-sample 0.63 D, 0.99 A and A held-out 0.76 / 2.44 (the log's `all` family line for the RI75-PH
  two-drive case), 0.5 m/s thermal 1.25 to 1.32. Round 1's complaint is fixed. Upheld.
- **C13, C14.** a5 rerun identical; every smallest-n entry, fit margin, 4.49 / 3.33 mm and 0.95 reproduces. Upheld.
- **C15.** Every figure reproduces (a7 rerun identical): worst rows 0.90 D / 1.05 A (n = 3) and 0.71 / 0.83 (n = 4); margins 5.23 and 5.48 mm; rod 7.9 mm; tube 8.7;
  339 / 123 / 0 and 81 / 82; N 32 to 46 (31.6 at -37, 46.4 at +15); omega/omega0 0.58; holdouts (D 0.84 to 0.90, 0.90 to 0.84; A 0.76 to 0.84, 0.83 to 0.77); ie range
  at the model limits and the trials' extremes (rod 8.2 / 6.9 and 8.3 / 6.9 mm, 45 degrees either way, 290 of 339 and 73 of 81); no keep-out 339 to 349 and 81 to 82,
  best u and margin unchanged; threshold table (best D-at-sag 0.90 to 0.925); RI75-PH and RI70 n = 3 at sag 1.01 / 1.12 and n = 4 missing the fit by 0.42 / 0.35 mm.
  My independent recomputation agrees (0.905 / 1.054). Round 1's four objections are answered inside the claim: ie extremes swept, keep-out with and without, the
  D2 and catalog-scope costs stated, the references' limits stated. Open items are findings 1, 2 and 4 above and the fact that the pick is best-of-grid on the same
  trials with a holdout that selects the same passing set (123/123 and 114/114), so the 0.90 has about 10 % of headroom and no more evidence than that. The claim
  says all of this except finding 2. Upheld.
- **C16.** a7 rerun: life 1.139 (required 11502 N against 10.1 kN at 5 mm lead), nut force 3463 / 4151 N, side load 788 / 956 N, spring case 6450 N and 0.79 / 0.99 at
  sag. Upheld. (The life row is not one of the ticket's four closable rows, as round 1 noted.)
- **C17.** N 46 / 41 / 32 / 11, T_rep 298 / 205 / 74, T_cont 99 / 25, stand 0.30. Upheld.
- **C18.** 1.915 kg at 137.97 mm, 0.553 kg m^2 (n = 3); 2.237 kg at 137.1 mm, 0.644 kg m^2 (n = 4); catalog motor mass 0.585 kg; the 1.55 kg RO100 figure is in the
  a5 log. Everything but the motors is `[est.]` and tagged. Upheld.
- **C19.** The verdict change is real: 0.904 against 1.049 at n = 3 on D and A, reproduced two ways. The check the claim offers does not act on it. The dorsiflexion
  spikes (182.0 against 22.5 N m) are not what binds the n = 3 envelope row on A (the binding sample is a -176.4 N m push-off value), and the 6 to 7 % difference of
  the p95 peaks is too small to explain 17 % on the row; the row differs because A's maximum push-off stride is 17 % above D's (177.0 against 151.6 at 1.6 m/s) and the
  verdict hangs on two strides (finding 1). What actually supports D is the repo's own sentence in ENVELOPE.md and the claim says so; it also says no outside
  measurement was read. As a statement that the choice is made "by a check that can tell them apart", it is weak: the cited check separates the two series at a
  place that does not decide the concept. The numbers in it all reproduce. Weakened.
- **C20.** The inversion hinge being undriven is the concept's own consequence and the ie rod range is verified (C15). But "no arrangement of a second drive in the
  calf fits (C10, C11)" is shown only for stacks of RI50 to RI85 single-kit drives with screw-and-trunnion kinematics in a3/a4. Neither a4 nor a7 places a second drive
  under or beside the carried-forward tandem (grep for `ro60`/`tandem` in a4 returns nothing), and a3's stack table has no RO60 row. The housed tandem is 80.5 x 77 mm
  at station 80, and the circle is 78 to 86 mm down to station 200. The statement is probably true, but for the concept actually carried forward it is untested.
  Weakened.
- **C21.** a7 rerun: four RI75-PH, 27 admissible geometries, best 0.77 D / 0.89 A at sag, margin 6.26 mm at station 100, body 28.4 mm inside the keep-out; with the
  keep-out zero admissible, miss 0.42 mm; RO60 lite unchanged (7.76 mm, 0.904). Upheld.

## Frozen items and the ticket's thresholds

t = 5 mm held (oracle on the 5 mm caches, section agreement 0.50 mm). adr-0009 factors and adr-0046's T_rep (peak for a frameless kit) are used as written. adr-0001:
the foot volume is not used (a heel pin only). No gait run. Arrays are read by hash. adr-0035 D2 (more actuators than hinges needs a load-sharing rule in a record):
the tandem is one shaft with equal sharing, which is the package's [design]; it is costed in C15, not written as a rule. Catalog scope: one `source needed` each for
the screw, nut, guide, rod and shaft is stated in C15. The knee share is costed (with and without) in C15(b) and C21. Not every number is cited: stairs has neither a
source nor "no source", the 5 mm / 4 mm housing allowances and the 0.90 sag are tagged `[est.]` / `[design]` as required.

Ticket tests: Promising 1 and 2 are met by the n = 4 `reference_A` on both bases (0.71 D, 0.83 A, margin 5.48 mm) and by the n = 3 `reference_D` on D only; Promising 3
is met for the rod (7.9 mm) and not stated for the structure section at the reference. No Disproven condition holds: a passing, fitting concept exists inside the
package's own models. Whether the models are good enough to carry the decision is a separate matter (findings 2 and 4, and the tandem's thermal coupling, which is
not modelled; the thermal row has room, 0.64 at n = 3).

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | test_ankle_package.py reproduces the 12 ENVELOPE ankle rows within 0.06 N m; 70/70 tests pass; a1 rerun json identical |
| C2 | upheld | a1 rerun: 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6, speeds, RMS, power, angles all match; 7 to 8 % of strides peak at the window edge (unchecked) |
| C3 | upheld | a1 rerun: A/D 1.061 and 1.073; DF spike 182.0 against 22.5; top 5 % on D from 2 of 17 subjects (AB07 77 %), 13 on A |
| C4 | upheld | trial numbers reproduce (47.1/113.1, 49.0/78.0, 15.6/43.2, ratios 0.14 to 0.41); the literature half is now stated as unverified context, nothing rests on it |
| C5 | upheld | a3 rerun identical to committed json; margins, circles 85.0 to 86.9 / 39.5 mm, 0.50 mm against the section file, 39.2 / 39.0 mm, and the 39 mm circle plus 10 mm rod coexist at station 360 |
| C6 | upheld | a3 rerun identical: 43.5 mm at the centre line, none 20 or 25 mm off, 13.5 mm for the 6 mm pair |
| C7 | upheld | a2 rerun identical (AKE90-8 2.18/1.86, 1.75/1.38, pair 1.22/1.05); 21 geared and 5 QDD in the catalog, AKA60-6 exclusion now stated |
| C8 | upheld | a2 and a5 rerun: RO100 lite 0.89/1.02, RI115-PH 0.90/1.04, RI85-PH 1.18/1.34, fitting kits 2.12 to 5.28; margins -10.7 and -12.4 |
| C9 | upheld | a4 rerun identical (580 combinations, 2.66 D / 3.06 A, 5417 N tension); the ie sweep limit is now stated and its extremes deferred to C15 |
| C10 | upheld | a4 and a2 rerun identical: 1.72 D with no ie, 2.69 with full ie; lists (c) and (d) empty; covers single-kit stacks only (see C20) |
| C11 | upheld | a4 rerun identical: RI50 68 to 82 N m of ie torque; no stacked arrangement keeps 5 mm |
| C12 | upheld | a6 rerun identical: 134.1 to 89 N m, RMS 0.55, 2.63 to 2.24, 1.19 to 0.97 (held-out 1.26 and 1.01, RI85-PH only), bias spring A held-out 0.76/2.44, thermal 1.25 to 1.32 at 0.5 m/s |
| C13 | upheld | a5 rerun identical: every smallest-n entry and housed margin (7.8/7.1/6.2, 7.7/4.6, 6.0/4.8, 3.1/2.4, 3.0/2.0), RI75 n = 3 D sag 1.00 |
| C14 | upheld | a5 rerun identical: best lever 4.49 mm (0.95 at sag) and 3.33 mm, nothing admissible |
| C15 | upheld | a7 rerun identical and my interpolated-ratio recomputation gives 0.905 D / 1.054 A; ie extremes, keep-out and threshold sensitivities reproduce; rests on a 0.23 mm fit margin over an [est.] housing and a best-of-grid pick |
| C16 | upheld | a7 rerun: u_life 1.139, required 11502 N against 10.1 kN, 3463/4151 N, side load 788/956 N, spring case 6450 N with 0.79/0.99 at sag |
| C17 | upheld | a7 rerun: N 46/41/32/11, T_rep 298/205/74, T_cont 99/25; stand_static 0.30 N m confirmed in DIGEST.md |
| C18 | upheld | a7 and a5 rerun: 1.915 kg at 137.97 mm and 0.553 kg m^2; 2.237 kg at 137.1 mm and 0.644 kg m^2; 0.585 kg of catalog motor; RO100 1.55 kg |
| C19 | weakened | the verdict change reproduces (0.904 against 1.049) but the cited check (DF spikes, 6 to 7 % at p95) does not act on it: A's fail is two strides' push-off values (AB21 1.054, AB15 1.004), and D rests on the repo's ENVELOPE sentence, not on a discriminating check |
| C20 | weakened | ie rod range and the passive-hinge load numbers reproduce, but "no arrangement of a second drive fits" is tested only for RI-family stacks; no script places a second drive with the RO60 tandem the concept carries |
| C21 | upheld | a7 rerun: 27 geometries, 0.77 D / 0.89 A at sag, margin 6.26 mm at station 100, 28.4 mm inside the keep-out; zero admissible with it, 0.42 mm short; RO60 lite unchanged |
