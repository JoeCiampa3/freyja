# Athena review 1: dg-014-shoulder-adduction-map, commit 6edcc4fd

## Result in brief

The geometry code reproduces exactly. The reference free line survives independent convergence checks. One claim is false (C17: the model has no upper-arm to thorax contact at all), one treatment conclusion does not survive (C20), and several numbers come from a different arm or a weaker test than the claim says.

## Reruns (in the scratch copy, envelope cache as supplied)

| script / run | result |
|---|---|
| `contact_map.py` fine (2.5 deg) and finer (1.25 deg), 2 mm | grids differ by 0.0 mm, JSON byte-identical |
| `contact_map.py --spacing-mm 2` with extras, and default 4 mm | JSON byte-identical |
| `adduction_map.py` | 47.1; 25 rows; G3 errors 0.786 / 1.372; no diff seen |
| `treatments.py` | all angles identical; only wall-clock fields differ |
| `pytest tests` | 18 passed |

## G2 convergence, checked on the lines the map actually uses

The package's convergence block tests the free line WITH hand on a 5 deg grid, not the reference (no-hand) free line or the forearm (hard) line.

At 185 flexion angles (1.25 deg step):

| line | aa step 0.5 to 0.25 | spacing 2 to 1 mm | flexion 2.5 to 1.25 (interpolation at new angles) |
|---|---|---|---|
| free | 0.04 | 0.44 | 0.32 |
| forearm | 0.08 | 0.14 | hard line: 4.07 at fe -16.25 (over the 1.0 gate); raw forearm 10.3 at 126.25, hidden by the joint cap |

The free line passes G2. The hard line does not at its step near fe -16.5.

`data/spacing2` itself reports `over_1_deg_at_fe_deg: [-12.5]`, 1.33 deg (1.71 at 4 mm). C3 does not mention it.

## C17: the primitive-contact premise is false

`upper_arm_right`'s parent is `thorax`. MuJoCo's parent filter is on (`mjDSBL_FILTERPARENT` not set, `nexclude` 0), so this pair never collides.

`mj_geomDistance` between the upper-arm and thorax geoms, with no upper-arm contact reported in any of these poses:

| (fe, aa) | distance, mm |
|---|---|
| (0, 0) | -45.0 |
| (0, 47) | -98.4 |
| (90, 47) | -54.5 |
| (-30, 47) | -65.8 |

The upper arm on the thorax is the pair that sets the free line from fe -57.3 to 145. A free-dynamics run does not stop it. The "model contact line" in C17 and T3a is forearm and hand only. "Every geom in the model collides" is wrong for exactly the pair that matters.

## C20: T2 is not what it says

`sim/controllers/rom_sweep.py` prescribes each joint to 0.99 of `model.jnt_range`, with inverse dynamics and no map reader. Under T2 the model range is the same as under T1 (47.1), so `rom_sweep` still drives the arm to 46.6 deg at fe 0, 96.9 mm into the body. That is the ground on which C16 disproves T1.

T2 also needs the box changed (sheet edit, `fy build`, a regenerated model), and needs tools that read the data file, none of which exist. It changes a committed run's poses, which C20 does not state. T2 was not run or implemented.

## The keep-out drives the upper-arm results

The keep-out comes from the last 5 mm bin with thorax depth above 0. The next bin reads -0.04 mm, so the choice of 95 rather than 100 rests on 0.04 mm and a `[design]` bin width. My recomputation at 2 mm, 2.5 deg flexion step:

| keep-out, mm | free at fe 0 | free at fe 90 | B1 points past free (of 109) | B1 depth, mm | four task depths, mm | free-zone angle to singular end |
|---|---|---|---|---|---|---|
| 90 | -0.86 | 11.7 | 97 | 18.0 | 26.0 / 13.2 / 17.5 / 10.8 | 35.6 |
| 95 | 0.02 | 13.6 | 92 | 17.0 | 25.3 / 12.0 / 16.4 / 9.6 | 34.7 |
| 100 | 0.81 | 16.2 | 85 | 16.1 | 24.7 / 10.1 / 14.7 / 8.5 | 33.9 |
| 120 | 0.90 | 22.8 | 70 | 13.2 | 23.4 / 4.2 / 9.5 / 3.8 | 30.8 |
| 145 | 0.90 | 30.6 | 47 | 8.0 | 20.7 / -2.0 / 4.1 / -2.8 | 27.3 |

5 mm of keep-out moves the free line by about 2 to 2.6 deg. The negative dip in C6 disappears at 100 (at fe 0; sign depends on 5 mm).

C7 discloses the sensitivity for the line. C12 and C13 state their counts and depths without it.

## Table (G3) on a 0.25 deg grid

- Free: largest error 0.84 deg. Passes.
- Hard: 1.38 deg outside the step interval. Inside (-17.5, -15), the table is up to 17.1 deg under the computed value (at fe -17.25), with 7 sample angles from -17.25 to -15.75 over 2 deg.

C11 says "4.7 under" from its single check angle. The ticket's G3 says "within 2.0 degrees at every flexion angle". The hard line fails that, on the safe side.

## Sensitivity (C10): wrong arm and wrong spacing

C10's numbers come from the 4 mm run (which failed the package's own spacing test) with the hand included, while the reference arm excludes the hand. Recomputed at 2 mm without the hand:

| quantity | C10 | reference arm |
|---|---|---|
| largest change, rotation ±60, elbow 0 | 5.5 | 4.8 (7.3 over the model's full -99.6 to 67.1) |
| range at fe 90 | 14.4 to 19.4 | 13.6 to 18.2 |
| elbow 90, rotation 60, fe -30 / -20 / -10 / 0 | "in contact over the whole scanned range" | limits -26.8 / -33.7 / -33.1 / -19.6 (false) |
| worst limit found | -32.8 (fe 150) | -39.6 (fe 40, rotation 67.1, elbow 135) |

The elbow does change nothing from fe 20 to 90 at rotation 0. Confirmed.

## T3c (C19) measures against its own input

"Rest within 0.04 deg of the free line" compares the rest angle with the same table that set the stop. Against the computed contact line at the same nine angles, rest minus computed runs from -0.66 to +0.32. C19 also does not say that T3c was simulated with contacts disabled. With contacts on, the sweep maximum is the same 0.41.

## Sources

I did not open any paper (I stayed inside the scratch copy). Moromizato's female external and internal rotation (94.5, 67.4, passive, n 36) match `stage2g-sheet-spec.md`. The 137.1 row is checked only against the package's own extraction.

G1 asks for the paper's own text and the starting position. The package's route is a small-model extraction, the paper states no starting position and no zero, and `passive` has no quoted words in `sources.yaml`.

`sources.md` also reports a JARM supplementary test of 75 deg from vertical at 20 or 45 deg of flexion, which its author converts to 74 and 69 deg of second-hinge adduction. That is far above both the constant 47.1 and the hard line there. C1, C2 and C8 do not mention it.

## Other checks

- Left arm as an obstacle (omitted by the package, though the ticket says "the rest of the body"): hung at the zero pose, it never binds before the body at any 2.5 deg flexion angle. The omission is harmless for the free line.
- `rom_sweep` numbers, memo 25 item 4, C9 (52.4 mm), C14 (72.8 mm, 34.7, 25.98) and C18 (slope 0.208, -4.1) reproduce.
- Ticket deliverables not in the package: draft record 0043, the written sheet edit (cell, old, new, note), a recommendation document, and the "report" that C5 and the ticket's negotiable list say carries the cost of each crossing. These are not claims, so they get no verdict, but the objective is not met without them.
- G2 as written ("at the zero pose the arm does not read as colliding") fails with the hand (23.7 mm). C5 states this. The hand was then removed from the reference arm, a `[design]` choice whose cost appears in no file.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | weakened | Arithmetic is right and the rotation rows match the repo, but G1 is not met as written: small-model extraction, no starting position, zero assumed, paper not checkable here. |
| C2 | weakened | 45.0 and 40.7 follow from the recorded values; omits the JARM 75 deg at 20/45 flexion in its own `sources.md`; Klopcar "at most 10" holds only under a flexion-first reading that is not that paper's product order. |
| C3 | weakened | Reference free line passes (0.04 / 0.44 / 0.32), but the quoted test is the with-hand line at shared angles only, omits its own 1.33 deg miss at -12.5, and the hard line misses by 4.07 deg at -16.25. |
| C4 | weakened | 95 mm reproduces, but hinges on -0.04 mm in the next 5 mm bin and 5 mm moves the line about 2.6 deg at fe 90; "before any map" is unverifiable; the 38 mm peak is in the 25 to 30 bin, not 20 to 25. |
| C5 | upheld | 23.7 mm thumb-segment depth at station 590 and -2.5 deg reproduce (digit identity not checked); G2's zero-pose test fails with the hand, as stated. |
| C6 | upheld | 13.6 / 0.0 / -1.5 / 28.1 / 17.2 and the binding switch at 145 to 147.5 reproduce; arm depth at aa 0 in the dip range is 0.1 to 2.9 mm; the dip is specific to keep-out 95 (see C4). |
| C7 | upheld | Contact station 95.01 to 95.21; 22.8 / 30.6 / 47.0 and forearm 60.4 reproduce; 5 mm clearance is -0.9 to -3.6 and 10 mm give +1.8 to +6.6 over flexion. |
| C8 | weakened | Numbers reproduce, but the 47.1 cap applied from extension to overhead is an untagged extrapolation of a value measured at fe 90, and its own JARM anchors disagree. |
| C9 | upheld | 52.4 mm reproduces; the free line stays below 47.1 at fe 90 up to keep-out 145; the shoulder-blade explanation is uncited. |
| C10 | weakened | Numbers are from the non-converged 4 mm with-hand run; the reference arm gives 4.8, 13.6 to 18.2, worst -39.6, and is not in contact over the whole range at fe -30 to 0. |
| C11 | weakened | Free 0.84 passes; the hard table is up to 17.1 deg under inside the step (not 4.7), so G3's "every flexion angle" fails there. |
| C12 | weakened | Depths reproduce at 95 mm, but straight-arm depths for bent-elbow tasks, and two of four tasks become free at keep-out 145 (undisclosed). |
| C13 | weakened | 92 / 9.7 / 17.0 / 9 reproduce, but past-free runs 97 to 47 and depth 18 to 8 mm for keep-out 90 to 145. |
| C14 | upheld | 72.8 mm and 34.7 deg reproduce; free-zone angle stays 27.3 to 35.6 (above 25.98) across keep-out 90 to 145. |
| C15 | upheld | Margin 0.0 matches memo 25 item 4; a box ending at 0 excludes all positive free poses. |
| C16 | upheld | `rom_sweep.py` confirmed to prescribe 0.99 x 47.1 = 46.6 at fe 0; 96.9 mm and 60 percent reproduce. |
| C17 | refuted | Upper arm and thorax are parent-child and filtered: 45 to 98 mm of overlap with no contact, so the model does not stop the upper arm and its "contact line" omits the governing pair. |
| C18 | upheld | Linear tendon cuts keep a convex set and the region is not convex; slope 0.208 and -4.1 deg reproduce. |
| C19 | weakened | 0.04 is against the stop's own table; against the computed line the error is up to 0.66 deg; contacts-off is not stated. 0.41 reproduces; the cost ratio is noise, as stated. |
| C20 | refuted | T2 has T1's model box, so `rom_sweep` still goes 96.9 mm into the body; it needs a box/model change and runner readers that do not exist, and was never run. |
| C21 | weakened | The figure holds the listed elements, but "free: nothing touches" is printed over the arm-swing caption and both are illegible there, which fails "readable without the text" at that spot. |
