# dg-004-ankle: Athena review, round 1

Commit 2eca167e. Judged against `docs/briefs/daedalus/dg-004-ankle.md` as written. Scratch copy only.

## What I ran

All seven scripts were rerun from scratch in the scratch copy (a1, a2, a3, a4, a5, a6, a7), and the 67 package tests (all pass, 4.9 s).
Every regenerated `out/*.json` equals the committed one (a numeric diff at 1e-3 relative found 0 differences in all seven files).
Every number I spot-checked in claims C1 to C18 against the console output of the rerun matches the claim text. The weaknesses below are therefore
about what the numbers mean, not about arithmetic.

Checks done:

- **C1**: `test_ankle_package.py` passes. It recomputes each `ankle_pdflex` row of `sim/runs/ENVELOPE.md` from the arrays (|peak| p95 and max for A,
  mean/p95/max for D) with ATOL 0.06. Hashes and stride counts are tested. Not circular for the ENVELOPE rows: they come from the pipeline, the arrays from
  the export.
- **C2 to C4**: a1 console output. 1.4 m/s A 135.5/160.9, D 127.7/149.9; 1.6 m/s A 143.9/177.0, D 134.1/151.6; speeds 6.35/7.57 and 6.16/6.70; power;
  ie 47.1/113.1 and 49.0/78.0; ratio at the PF peak 0.138/0.154 median, 0.381/0.407 p95. All as claimed.
  Statistic note: C2 and C3 use the plantarflexion-direction peak, ENVELOPE.md prints |peak|. Per side, a1 prints 127.8 (right, 1.4, A) where
  ENVELOPE.md has 128.2. They differ because of the 182.0 N m dorsiflexion spike; C3 says so. Consistent, but the ticket's "statistic" for the load case
  is therefore not the row a reader will find in ENVELOPE.md.
- **C5, C6**: a3 rerun, byte-identical json. Section circle 85.0 to 86.9 mm at stations 50 to 150, 39.5 at 350, max |r - csv| = 0.50 mm. The fit uses the
  oracle's own `clearance` and `Segment.signed_distance` (anklegeom.py). The moved foot is the stated union assumption, not an oracle result.
- **C7, C8**: a2 rerun. All 56 catalog entries are loaded; 46 scored, 7 skipped (AKA60-6: no cited rotor inertia; six Parker K-series kits: ratings only
  at 340 V, 0.3 to 1.2 N m, irrelevant to a 135 N m joint). The ticket's disproof wording is "every candidate in the catalog that fits", so skipping
  these is harmless, but C7's "every integrated geared actuator in the catalog" is one entry short (AKA60-6). My own check of the speed cap:
  RI75-PH no-load 3360 rpm = 351.9 rad/s / 7.565 = 46.5 (claim 47); RI85-PH 4080 rpm gives 56.5 (claim 56).
- **C9 to C11**: a4 rerun, identical. 580 RI75-PH combinations, best 2.66 D / 3.06 A.
- **C12**: a6 rerun (850 s). All headline cells reproduce. The holdout lines are what weaken it (below).
- **C13, C14**: a5 rerun (822 s). Every n-table entry and fit margin matches.
- **C15 to C18**: a7 rerun (145 s). Reference geometries, margins (5.23, 5.48 mm), u rows, 339/123 and 81/82 counts, N 46/41/32/11, T_rep
  298/205/74, life 1.14 with required Ca 11502 N, nut force 3463/4151 N, side load 788/956 N, mass 1.92 kg at 138 mm and 0.55 kg m^2 (n = 3), and the n = 4
  reference at CoM 137 mm and 0.644 kg m^2. All match.

## Findings that change a verdict

1. **The walking range in the fit is truncated in inversion-eversion (C9, C15).** The ticket requires the range the concept claims to cover "at least the
   walking range of the trials". a4's `IE_SET` is -25 to +17 degrees, which is the 1st to 99th percentile of the trials (-25.5/+16.7 at 1.4 m/s). The
   trials reach -41.6 and +31.8 degrees at 1.4 m/s (C4 itself prints -41.6). pf is swept -37 to +27, which does cover the trial min and max (-36.8,
   +27.01). So pf is covered to the extremes and ie is not. a3's own rod sweep, which does go to ie +20, finds a fixed-anchor rod at -7.8 mm margin
   at pf -37 / ie +20, and -3.1 and -0.3 mm at pf -37 and -20 with ie 0. Those use a different anchor (43.5 mm behind, 35 mm below the axis, against
   a4's pins at 0 to 5 mm height), so they are not a contradiction of C9's 5.3 mm at 40 mm lever. They do show the answer depends on the ie range, and
   the package does not show the margin at +20 or beyond for the a4/a7 geometry. "Keeps 5 mm over the walking range of both hinges" is not tested at
   the trial extremes of ie.
2. **C12's preloaded-bias result does not hold up under the package's own holdout.** The claim "makes two RI75-PH pass (0.63 D, 0.99 A)" is the
   in-sample pick. a6's holdout line for that case on A reads `0.76/2.44, 0.99/0.79` (pick on half 0, in-sample 0.76, held out 2.44). Basis D holds
   (0.55/0.67, 0.63/0.60). At 0.5 m/s the same spring gives thermal u 1.25 to 1.30 for one RI75-PH or RI70, and the swing-phase peak torque
   rises from 2 to 11 N m to 71 to 72 N m. The claim reports the standing penalty (53 N m) but not the held-out failure or the 0.5 m/s row. Also, the grid
   (q0 down to -30, k = 50) was widened twice after results put the optimum at the edge, and the best spring is still at the edge (EDGEq0 flagged in
   most rows); the package says so. The sentence "(1.26 and 1.01 on the held-out halves)" belongs to the RI85-PH only; the RI75-PH held-out values
   are 2.26 and 2.11, and the sentence reads as if it covered both.
3. **C15 passes the ticket's four rows only inside a [design] tandem model, and the frozen-list cost is not stated.** n = 3 and n = 4 RO60-lite kits on one
   shaft are "more actuators than hinges", which adr-0035 D2 (frozen in the ticket) says needs a load-sharing rule in a decision record. The package
   models equal sharing from a rigid shaft and one current command, and excludes thermal interaction between stators. The negotiable item it crosses
   (catalog scope: an element with no catalog entry, costed as one `source needed` with a vendor figure) is not costed for the tandem, the guide,
   or the connecting rod. In its favour: the thermal row has room (0.67 for n = 3, centre trunnion, in the a5 compromise; 0.54 at n = 4), so a
   thermal coupling penalty up to about 1.5x would not change the verdict. The envelope row binds at 0.90 and 0.71. The reference geometries sit on
   the package's own limits (0.1 mm from the knee keep-out, rod angle 13.6 and 14.7 of 15 degrees, n = 4 body tilt at the search bound), so the "passes"
   has no tolerance left. The knee share (negotiable item 1) is reported as "knee 0.1 mm" for the keep-out only; C15 gives no motor margin
   without the keep-out, which the ticket asks for ("fit with and without it"); C5 does give the with and without spans for the in-line single bodies.
4. **C4's literature half is thin.** The Sun 2018 figures were read from an automated page summary, not the PDF, and the same source's plantarflexion
   moment is about a third of this dataset's per kg, so its scale is suspect. The claim says it settles nothing, which is honest, but it leaves the ticket's
   question ("what the inversion-eversion demand is worth") answered only by a bracket from method A, which ENVELOPE.md marks unverified. A
   bracket is allowed (negotiable item), costed as the range of the result across it; that costing exists (ie_scale 0 to 1 columns). The one
   cited number cannot be rechecked here.

## Gaps against the ticket (not claims, so not scored)

- No claim names the recommended load basis (A or D) or the statistic that sizes the ankle. The ticket asks for it, and "each choice between candidate rows
  is made by a check that can tell them apart". C3 gives candidate checks (A holds DF spikes D does not; D's top 5 % come from 2 of 17 subjects, AB07
  77 %), but no decision follows from them in the package. The ticket's promising test (2) is stated "on the basis the load-case part recommends", so
  it cannot be applied. C15 passes on D at n = 3 and on both at n = 4.
- Stairs: sources.md says the table was requested twice and "not served". That is "not obtained", not the ticket's "no source" (the statement that none
  exists). The record must not say the latter.
- What the undriven inversion-eversion hinge is "instead" (ticket objective 1) is not a claim. The a4 "ie-locked" variants exist; the 47 to 50 N m
  eversion at push-off (C4) is not discussed against a locked or sprung hinge.
- Life row: adr-0009's life row is not among the four rows the ticket says can close at concept level, so C16's 1.14 does not change the ticket's
  "promising" tests. It is an extra finding, correctly labelled as such; the ticket's tests 1 to 3 are met by the n = 4 reference_A geometry on
  both bases (u 0.71 D, 0.83 A, margin 5.48 mm), subject to findings 1 and 3.
- Validity of the circular-check type: the walking trials are used both to pick the reference geometry (best of a grid on the same trials) and to
  score it. The package reports a subject-split holdout for D at n = 3 (0.84 to 0.90 and 0.90 to 0.84) and A at n = 4 (0.76 to 0.84, 0.83 to 0.77); in each
  case the passing set on the pick half is the same set that passes on the other half (123/123; 114/114; 82/82), so the holdout is nearly vacuous but
  not contradicted. The 0.90 at n = 3 has 10 % headroom, and the ticket's "u <= 1" has no sag in it (the sag is the package's [design] 0.90 speed
  factor, applied as a second check).

## Frozen items

t = 5 mm held (oracle on the 5 mm caches). adr-0009 factors and adr-0046's T_rep rule are used as written (FACTOR table in anklelib). adr-0001: no toe
drive and no foot volume used (heel pin only). No gait run in the cloud. Trial arrays are read by hash. Not respected without a cost: adr-0035's rule
for more actuators than hinges (finding 3).

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | test_ankle_package.py reproduces all 12 A and D rows of ENVELOPE.md within 0.06 N m; hashes and counts pass; 67/67 tests pass |
| C2 | upheld | a1 rerun reproduces 135.5/160.9, 127.7/149.9, 143.9/177.0, 134.1/151.6, speeds, RMS, power and angles; statistic is PF-direction peak, not ENVELOPE's \|peak\| |
| C3 | upheld | a1 rerun: A/D 1.061 and 1.073 at p95; DF spike 182.0 vs D 22.5; top 5 % of D at 1.6 m/s is 52 strides from 2 of 17 subjects, AB07 77 % |
| C4 | weakened | trial numbers reproduce exactly; the one literature figure (Sun 2018) is read from a page summary, its plantarflexion scale is a third of the dataset's, and it was not re-read |
| C5 | upheld | a3 rerun identical to committed json: all 17 margins, section circles, 0.50 mm vs the section file, 39.2/39.0 mm passage |
| C6 | upheld | a3 rerun: 43.5 mm at y = 0, none at +-20 or +-25, 13.5 mm for the 6 mm pair at +-15 |
| C7 | weakened | numbers reproduce (AKE90-8 2.18/1.86, 1.75/1.38, pair 1.22/1.05, AKH70-48 8.81/7.52) but "every integrated actuator" excludes AKA60-6 (no rotor inertia cited) and the claim does not say so |
| C8 | upheld | a2 rerun: RO100 lite 0.89/1.02, RI115-PH 0.90/1.04, RO100 std 0.98/1.12, RI85-PH 1.18/1.34, kits that fit 2.12 to 5.28 (D); speed caps 46.5 and 56.5 check by hand |
| C9 | weakened | a4 rerun identical (best 2.66 D, 3.06 A; tension 5.4 kN; 5.3 mm at 40 mm lever) but the 5 mm rod margin is swept to ie -25..+17 only, the 1st to 99th percentile, not the trials' -41.6..+31.8 |
| C10 | upheld | a4 rerun identical: best stacked RI75-PH pair 1.72 D with no ie, 2.69 with full ie; lower motor misses 5 mm (-13 mm) and RI50 rod collides |
| C11 | upheld | a4 rerun identical: RI50 small drive holds 68 to 82 N m of ie torque; every stacked arrangement fails B6 by 17 to 25 mm |
| C12 | weakened | in-sample cells reproduce (0.67, 0.55, 0.77; 2.63 to 2.24; 1.19 to 0.97), but the two-RI75-PH pass on A (0.99) fails its own holdout (0.76 in-sample, 2.44 out), 0.5 m/s thermal is 1.25 to 1.30, and the "held-out" figures quoted are RI85-PH only |
| C13 | upheld | a5 rerun: every smallest-n entry and housed-fit margin (7.8/7.1/6.2, 7.7/4.6, 6.0/4.8, 3.1/2.4, 3.0/2.0) matches, RI75 n = 3 D sag 1.00 |
| C14 | upheld | a5 rerun: lever search best 4.49 mm (n = 3, 0.95 D sag) and 3.33 mm (n = 4), nothing admissible |
| C15 | weakened | numbers reproduce exactly (0.90 D, 1.05 A at n = 3; 0.71/0.83 at n = 4; 5.23 and 5.48 mm; 339/123/0 and 81/82), but the tandem is a [design] model not costed under adr-0035 D2 or catalog scope, the references sit on their limits, the ie range is truncated, and the no-knee fit is not given |
| C16 | upheld | a7 rerun: u_life 1.14, required Ca 11502 vs 10.1 kN, 3463/4151 N, side load 788/956 N, spring case 6450 N and 0.79/0.99; zero geometries pass life |
| C17 | upheld | a7 rerun: N 46/41/32/11, T_rep 298/205/74, T_cont 99/25; DIGEST.md stand_static ankle_pdflex 0.30 N m confirmed |
| C18 | upheld | a7/a5 rerun: 1.92 kg at 138 mm and 0.553 kg m^2 (n = 3); n = 4 reference 137 mm, 0.644 kg m^2; mass lines other than catalog motors are [est.] and tagged so |
