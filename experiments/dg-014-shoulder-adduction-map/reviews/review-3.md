# Athena review 3: dg-014-shoulder-adduction-map, commit eb941996

## Result in brief

The geometry and the map reproduce exactly. C10, recomputed for this round, is false in two statements when read against the package's own data,
and its elbow numbers are wrong. C2's low-flexion anchors put the upper arm 100 mm inside the chest, so they cannot support the direction
C2 and C8 draw from them. The keep-out corrections to C12, C13 and C14 hold.

## Reruns (scratch copy, envelope cache present)

| run | result |
|---|---|
| `contact_map.py`: fine, finer, spacing2 with extras, keep-out 120 / 145 / 195 | all six JSON byte-identical, grids differ by 0.0 mm |
| `adduction_map.py` | no differences; 47.1, 25 rows, 0.786 / 1.372 |
| `treatments.py` | identical apart from timing (T3c step ratio 1.51 mine, 1.42 committed) |
| `pytest tests` | 18 passed |

The default 4 mm run was not rerun; no claim rests on it. My probe scripts are under `scratch/`.

## Added checks

**C10 against `data/spacing2/contact_map.json#/sensitivity_ier_elbow_reference_arm`.**

- "At elbow 135 or 157 and rotation 60 or 67.1 the arm is in the body over the whole scanned range at every flexion angle but one": false.
  (60, 135) has a limit at fe -57.3, -50 and 30 to 172 (for example +4.7 at fe 60, +9.0 at fe 80, +3.3 at fe 170). (67.1, 135) has one at
  nearly all of the same angles. (60, 157) has one at fe 70 to 100. Only (67.1, 157) is clear at fe 90 alone.
- "1 to 4 of the 35 combinations are never clear at each flexion angle": false. At fe 90 the count is 0.
- "bending the elbow ... lowers the limit by up to 2.4 degrees behind the body and by up to 5.6 above fe 130": the file gives 6.13 at fe 140
  (27.97 straight, 21.84 at elbow 90). It also raises the limit by up to 2.96 at fe 160, which is not stated.
- The elbow is sampled at 0, 45, 90, 135, 157 only. At 5 degree elbow steps the drop behind the body is 4.06 degrees (fe -40, elbow 80), not 2.4.
- What holds: the elbow changes nothing from fe 0 to 120 at rotation 0 (5 degree elbow steps). Rotation at 5 degree steps, run up to
  fe 95 before my probe hit its time limit, gives -1.5 to +7.2, against the stated -2.1 to +7.1.

**C2's supplementary anchors, posed on the model** (upper arm and forearm, arm straight):

| fe, aa | depth, mm, keep-out 95 | keep-out 195 |
|---|---|---|
| 20, 74.0 | 101.0 (upper arm in thorax) | 100.7 |
| 45, 68.5 | 100.9 | 97.9 |
| 90, 47.1 | 52.4 | 0.4 |

No shoulder-blade motion or soft tissue accounts for a humerus 100 mm into the rib cage. Either the reprint's 75 degrees or its conversion to
(fe, aa) is wrong. I did not open the standard. "It says the joint's own end at low flexion is past 47.1" is unsupported, and so is "on the
low side" in C8. Which way the constant 47.1 errs away from fe 90 is unknown.

**C9 against the keep-out.** Depth at (90, 47.1) is 52.4 / 41.8 / 30.9 / 0.4 mm at keep-out 95 / 120 / 145 / 195. C9 gives 52.4 with no
keep-out caveat. At 195 the remaining gap is below the 2 mm grid.

**C12, C13 at exact poses** (not bilinear): B1 largest depth 17.11 mm at 95 and 5.52 mm at 195; task depths 25.35 / 12.06 / 16.46 / 9.58 at 95
and 11.15 / free / free / free at 195. Task depths are unchanged with elbow 120 at rotation 0. All as claimed.

**C19 cost.** The table lookup alone is 1.4 us against a step of about 18 us. "No cost resolved" stands.

## Ticket, judged as written

- G1: not met (C1 says so).
- G2: the zero pose reads as colliding, hand 23.7 mm in the thigh. The whole-arm line misses the 1.0 degree gate (1.33). The forearm line
  cannot converge at its steps. All stated.
- G3: not met inside (-17.5, -15), table under by up to 17.6 degrees. Stated in C11, but `data/adduction_map.json#/table/passes` still reads
  `true`, because the step intervals are excluded by a 6 degree threshold (`STEP_DEG`) that carries no `[design]` tag in any claim.
- G5 and the negotiable list: the ticket allows the model's two angles or ISB plane and elevation "as long as both are given for the picture".
  `figures/adduction_map.png` gives only `shoulder_fe` and `shoulder_aa`. There is no ISB axis, grid or label.
- G4: the options are compared. No reader of the map was run on the repo's runner, and the draft record takes (b), which the ticket's second
  disproof criterion rules out. C20 says so.
- Deliverables: the draft record sends "the exact sheet edit" to a memo that is not in the package. The ticket asks for cell, old value,
  new value and note text. The snapshot gives the cell (`'MuJoCo Reference'!G88`, value 0); the draft does not.
- Frozen list: no crossing found. Template and model are untouched in the export as far as a copy without history can show
  (`shoulder_aa` range -182.7 to 0); variants are built in memory; adr-0025's axis is read, not moved.
- Sources: no paper was opened. Source values are checked only against the package's own extraction.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | 137.1 - 90 = 47.1, but G1 is not met: paper not read directly, zero assumed, passive or active unresolved. |
| C2 | weakened | 45.0 and 40.7 follow from the recorded values; the 74.0 / 68.5 anchors are 101 mm inside the chest (100.7 at keep-out 195), so "the joint's end at low flexion is past 47.1" does not follow. |
| C3 | upheld | Reruns byte-identical; table values 0.05/0.50/0.38, 0.21/1.33/0.38, 0.07/7.87/0.06 match the JSON; misses are stated. |
| C4 | upheld | 1.47 mm at bin 90 and -0.04 at 95 reproduce; the code picks the keep-out before any sweep; fragility disclosed. |
| C5 | upheld | 23.7 mm, -2.48 with the hand, largest drop 4.06 at fe -7.5, range -10 to 2.5 all reproduce. |
| C6 | upheld | Free line reruns identical: 13.6 / 0.0 / -1.5 / 28.1 / 17.2, switch to forearm on head at 147.5. |
| C7 | upheld | 22.8 / 30.5 / 47.0 and forearm 60.4 reproduce across the keep-out reruns. |
| C8 | weakened | Rows and steps reproduce; "on the low side at low flexion" rests on C2's anchors, which are not reachable on this body. |
| C9 | weakened | 52.4 reproduces but is specific to keep-out 95 and not said so: 41.8 at 120, 30.9 at 145, 0.4 (below grid resolution) at 195. |
| C10 | refuted | "Never clear at every flexion angle but one" and "1 to 4 of 35 never clear at each angle" are contradicted by the package's own data (0 at fe 90); elbow drop is 6.13 not 5.6, and 4.06 not 2.4 behind at 5 degree elbow steps. |
| C11 | upheld | 25 rows, 0.79 / 1.37, 17.6 under inside the step; the G3 failure is stated. |
| C12 | upheld | Depths confirmed at exact poses; "other shoulder past free at every keep-out, 11 to 25 mm, other three become free" holds. |
| C13 | upheld | 92/70/46/8 points and 17.0 to 5.3 mm reproduce (exact: 17.11, 5.52); 9 past the hard line. |
| C14 | upheld | 72.8 mm; 34.7 / 30.9 / 27.9 / 22.9 reproduce, and the reversal at 195 is now stated. |
| C15 | upheld | Margin 0.0 and a box ending at 0 excluding free poses up to 28.1 follow from the map. |
| C16 | upheld | Margin 47.1, 46.6 degrees and 96.9 mm reproduce in the rerun. |
| C17 | upheld | Parent-filter finding and -11.3 to 48.5 reproduce in the rerun of `adduction_map.py`. |
| C18 | upheld | Non-convex region; slope 0.204 and -4.1 degrees match. |
| C19 | upheld | 0.04 / 0.66 / 0.41 / 1.13 reproduce; no cost resolved (my ratio 1.51 against T1 1.09). |
| C20 | upheld | 4.72 against 6.45 N m and the cap giving 0.0 / 0.0 mm reproduce; the disproof under the ticket's criterion is stated. Neither reader was run. |
| C21 | weakened | The listed elements are there and the labels are corrected, but the ticket requires ISB plane and elevation for the picture and it has neither. |
