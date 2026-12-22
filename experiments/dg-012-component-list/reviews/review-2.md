# dg-012-component-list: Athena review 2 (commit 5c122397)

## What was run

- Copy of the export under `_athena/copy`; reran the leg maps, `leg_build`, `arm_entries`, `arm_map`, `arm_build`, the trunk scripts,
  `struct_sections`, `struct_bearings`, `struct_build`, `margins.py` per shortlist, `r1_cable_strength`, `score.py`, the four `build_*.py`.
  All exit 0; `diff -rq` of `experiments/` against the untouched export: no difference. The numbers reproduce. The findings below are in
  the rules inside the scripts, in the labelling, and in claim text that no longer matches the derived files.
- Recomputed S1 with two exclusions; read the margin, score, cable and decision-value scripts, the load bases, `drivers.yaml`, the
  structure and bearing JSON, the shortlists' `fit_state`, records 0053 and the frozen list.
- Not checked: maker numbers against maker pages (all `fetch-summary`), memo 137 `constants.json`, conduit packing, drawing figures.

## Findings, largest first

1. **The sourced share counts guesses as sources.** `bodyplan/allowances.yaml` says of itself "Every number here is a first guess", and
   each entry is `confidence: estimate`. The leg and arm rows cite it as `source_kind: repo`, which S1 counts. The trunk rows citing the
   same file are labelled `estimate` (`thorax.shell-skin`, `abdomen.shell-skin`, `pelvis.shell-skin`, `thorax.catch-rig-hardpoint`
   against `thigh.shell-skin`, `shank.harness`, `forearm.harness`, `thigh.knee-fall-absorber`). 36 rows cite
   `experiments/dg-010-sensor-set/...` on an unmerged, unreviewed branch: the files are not in this commit, and `score.py` checks only the
   path prefix. Recomputed (all rows / rows of no option / thigh / pelvis / shank): as claimed 57.6 / 64.3 / 63.4 / 49.3 / 70.4 %; without
   the absent files 48.0 / 48.7 / 52.1 / 37.3 / 59.3 %; also without the allowance and placement guesses 42.7 / 31.3 / 47.9 / 34.3 /
   51.9 %. The body figure shows the hand as "Known", 100 % sourced; two of its three rows are allowance guesses.
   Also: the scorer's `derived` check only tests that the `#key` exists; the bearing rows point at `pick/s0`, a safety factor, not a size.
2. **Driver voltage.** C4 says only two boards read are rated above 54.6 V. `data/drivers.yaml` has five with `ok_13s: true`: ODrive Pro
   58 V, Flipsky 60 V, maxon EPOS4 60/20 60 V (72 V absolute), SOLO UNO 58 V, SOLO PICO 58 V. `build_decision_value.json` itself lists all
   five under `boards_ok_by_cells/13S`.
3. **Decision value of the bones is an artifact.** `build_decisions.py` takes the smallest and largest `range` entry of each structure row.
   Case (c) entries are ADDED volume round an actuator; (a) and (b) entries are whole-tube volume. The femur's "smallest" is 0.158 l
   (added) and its "largest" 2.053 l (an empty 81 mm, 2 mm wall tube, listed as "lightest"). That one row is 3.79 of the thigh's 4.13 l and
   of the 6.74 l total. 6.74 l is not the worth of an answer of Joe's.
4. **Structure text does not match the JSON.**
   - CFRP round the RI85 knee kit: 2 mm wall, 0.203 l added (`members/femur/c/knee-ri85/CFRP 0/90`). The claimed 1.5 mm and 0.16 l are the
     7075 case.
   - At Kt = 2 (`members/tibia/with_kt_2`, computed and not reported) the tibia has NO passing section in any of the three materials
     (7075 solid bar u 1.13). The claimed section has `kt_room` 1.00: any hole or bond fails it.
   - The claimed humerus 22 x 4.5 is at u 1.20 at the high edge of the fall moment on the elbow bar
     (`members/humerus/u_at_high_elbow_moment`: 6061 1.211, 7075 1.204), also not reported.
   - 6008 bearing static safety at the hip is 0.68 (axis 1), 0.77 (axis 2), 0.78 (rotation), not "0.77 to 0.87".
5. **Stale or wrong figures.**
   - Hip rotation set is 0.794 l, 2.162 kg and nothing else; "0.69 to / 2.02 to" is the review-1-era single-rope set, which failed rope
     strength.
   - Spine: there are seven cable stages (fe 2, side 2, twist 3), not six, and all seven need two or three strands.
   - Spine set pairs: the 2.54 l smallest pair is `spine-fe.2xake90-cable2.6` (1.518) + `spine-lat.ro100-csg25` (1.026). The option over
     play budget in it is the forward-back one; the side one is the strain wave with no play figure. The 5.7 kg pair is a different pair.
   - Side motor peaks "504 to 1200 against 543.6": 504 does not exceed.
   - A stairs RMS "under 60 %" of peak closes the 4 mm screw only; the 5 mm lead needs under 56.5 % (`component-list.md` says 57 %).
6. **Hip `does-not-fit` rests on a sufficient condition used as a necessary one.** The bound 49.06 mm is ball radius plus slack from a pack
   search with no wheel. A 35 mm wide wheel of 50.25 mm radius is not a ball: that a 50 mm ball does not fit does not show the disc
   collides. Axis 1 (1.2 mm over) is undecided; `not-placed` is what the evidence supports.
7. **Gate.** The ticket's gate is "every row sized with a source, and every driven joint there has at least one passing option OR a stated
   miss in numbers". The knee has a stated miss, so the second half is met; `score.py` computes it that way. C2 says both halves fail.
8. **Bus voltage beyond the hip** (claims are stated at 48 V, so not held against them): envelope u at 43.2 / 39 V:
   `pitch.ak10v3-bowden` 2.05 / unbounded, `roll.ak60-39-bowden` 1.80 / unbounded, `spine-fe.ro100-csg32` 1.59 / unbounded,
   `hiprot.ak10v3-cable6` and `ple080` unbounded. The best chest pitch, chest roll and forward-back spine options do not survive 43.2 V.

## Outside the claims, against the ticket

- "At most three options per driven joint": shoulder pitch and roll have six each (two concepts of three).
- "One page for Joe ... and at most three decisions": the package has the body figure and an 11-line decision-value table; no page with at
  most three decisions is in it.
- Frozen items: T_rep = T_cont for geared units is respected; 0053 exceedances are flags under D5, not exclusions; no accepted record or
  Harmonia file is edited in the export (not verifiable against history, which I do not have).

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | refuted | Counts reproduce, but "sourced" includes self-declared first guesses (labelled `estimate` in trunk, `repo` in limbs) and 36 rows citing files absent from the commit: 57.6 / 64.3 % becomes 42.7 / 31.3 %. |
| C2 | weakened | Gate not met (S1 short, confirmed). "On both halves" is false: the ticket and `score.py` accept a stated miss, which the knee has. |
| C3 | upheld | Seven `settled` rows, chest and belly, repo sources with dated choices; three carry 0 or near-0 mass and allowances mark the frame `estimate`. |
| C4 | refuted | Five boards read are rated above 54.6 V, not two (EPOS4 60/20, SOLO UNO, SOLO PICO omitted). 14 of 42 and 10 assumed reproduce. |
| C5 | upheld | All 42 sets have five entries or a stated "none needed"; S3 = 1.0 reproduces. |
| C6 | upheld | 3.43, 1.72, 1.15, tail 0.84 reproduce; best direct forward-back row of 48 screened is 1.148. |
| C7 | weakened | Nine u values, tendons 2.3 to 8.6 and play figures reproduce; "five of the six cable stages" is wrong: seven of seven. At 43.2 V the 0.76 option is 1.59. |
| C8 | upheld | 1.01 and 1.15 (T_cont, eta 0.70 / 0.60) reproduce from `trunk_strict.json`; obtain `unknown` confirmed. |
| C9 | weakened | 2.54 to 3.44 l and 5.7 to 8.0 kg reproduce; the statement about which option is in the smallest pair is wrong for the volume pair. |
| C10 | upheld | Five rows sum to 1.264 l and 1.07 kg against 0.4 l, 0.5 kg; three of the five are estimates. |
| C11 | upheld | 3P 1.909 l, 3.27 kg, 702 Wh; 2P 1.358 l; 4P 2.546 l. |
| C12 | upheld | 1.205/1.225, 1.070/1.223, 0.913/0.892, 0.873/0.997, rope 0.92, one of 17 folds on axis 2 reproduce; 48 V only, ratios fitted on the judged strides, as said. |
| C13 | weakened | 5.69, 1.21, 1.048, drum bearing reproduce; "does-not-fit" for axis 1 (1.2 mm over a ball-radius proxy, no wheel searched) is not shown. |
| C14 | weakened | 1.545, 0.589, 0.92 and the three misses reproduce; the set is 0.794 l / 2.162 kg, and the lower ends 0.69 l / 2.02 kg have no source in the package. |
| C15 | weakened | All u values, 1.03 nearest kit and 0.71 two-kit reproduce; "under 60 % closes the row" is false for the 5 mm lead (56.5 %). |
| C16 | upheld | 0.881/0.955, 0.698/0.756, screw life 0.777/0.832, 1.042 at 39 V reproduce. |
| C17 | upheld | 169.3 mm (2.8 over) and 264.8 mm (77.2 over), 0.91, 0.84, 1.14 reproduce; no pair fits. |
| C18 | upheld | 1.037, 21.5 mm, 11 mm reproduce; yaw sets using the brake-held basis carry a brake except the AK45-36, which fails anyway. |
| C19 | upheld | 0.96, 0.92, 0.67, 0.93, 21.6 mm reproduce at 48 V; the same pitch option is 2.05 at 43.2 V, not in the claim. |
| C20 | upheld | 6.54 N m stand-in, AK60-6 1.513, AK45-36 0.567; no speed row, as stated. |
| C21 | weakened | 7075 strength sections and deflections reproduce at Kt = 1; CFRP knee casing is 2 mm / 0.20 l not 1.5 / 0.16; tibia has no section at Kt 2 and the humerus section is 1.20 at the high fall moment, neither reported. |
| C22 | weakened | Hip and spine exceedances and femur 34 to 42 mm reproduce; the side range starts at 504 N m, which does not exceed 543.6. |
| C23 | weakened | Needle and tapered picks reproduce (lowest 1.67); 6008 at the hip is 0.68 to 0.78, not 0.77 to 0.87. |
| C24 | upheld | 0.273, 0.213 to 0.264, 0.474, 0.425 kg reproduce; 0.43 exists at 60 mm only (no 50 mm 6061 tube passes). |
| C25 | weakened | 1.67, 1.23, 0.82, 0.43, 1.36 reproduce; the bone line (0.76, 6.74 l) mixes added volume with whole-tube volume and overstates by construction. |
| C26 | upheld | 31 of 42, 3 room-checked, 14 do not fit, 9 of 15 files reproduce; "do not fit" includes the two proxy-based hip primaries (see C13). |
