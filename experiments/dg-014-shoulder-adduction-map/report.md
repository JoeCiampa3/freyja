# dg-014-shoulder-adduction-map: report

## Decision summary

Shoulder adduction stops being a 0 placeholder and becomes two things. The sheet gets one number, the joint's own end: **47.1 degrees**
(how far women bring a horizontal arm across the body, Moromizato 2016: 137.1 less 90; the Japanese standard's reference value gives
45.0). The repo gets a **map over flexion** that says where Freyja's own body is in the way, because for most of the range the body stops
the arm long before the joint does.

| what | value | beside |
|---|---|---|
| sheet value (joint's end) | 47.1 deg | 0 today; 45.0 standard reference; 40.7 men |
| first touch of the chest, arm hanging | 0.0 deg | today's box ends at 0 too |
| first touch, arm forward at 90 | 13.6 deg | 47.1 joint end; 22.8 to 30.5 if 25 to 50 mm more of the arm's top is cut back |
| first touch, best case (arm at 135) | 28.1 deg | never reaches 47.1 |
| give needed to touch the other shoulder | 25 mm | 11 mm at the far end of the keep-out sensitivity |
| table that carries the map | 25 rows, within 0.8 / 1.4 deg | gate 2.0; one 2.5 degree wide step is off by up to 17.6, safe side |

Decisions for Joe, each with the recommendation:

1. **Accept record 0043 and type 47.1** after reading the row on the paper's page. Recommended: yes.
2. **The range sweep.** Once 47.1 is in, `rom_sweep` moves the hanging arm 46.6 degrees inward, 97 mm into the chest. Recommended: leave
   it (it is a contact-off range test and its torque stays under today's worst case) and let the new check name that leg. The ticket I
   wrote called this a disproof; the alternative is to cap the sweep at the map and change `check.sim.rom_reachable`.
3. **Treat the free line as the limit for commanded poses in v1**, and carry the zone past it as a requirement on the shoulder and chest
   shells. Recommended: yes.

What would change the conclusion: the paper's row reading differently on the page; a decision to cut back much more of the upper arm's
top than the rule's 95 mm (the upper-arm numbers all move with it); or a v1 that commands bent, rotated arm poses, which this map does
not cover.

## Results, ranked

1. The joint's end, 47.1 (C1). Read twice through a fetch tool, same numbers; the same table's rotation rows are the ones already in the
   sheet. G1 is not met as written: the paper's page was not read directly and its starting position is assumed.
2. The free line (C3, C6, C7): the reference arm's first contact, converged at 2 mm (0.05 / 0.50 / 0.38 degrees against a gate of 1.0).
   Upheld three times, byte-identical reruns.
3. The hard line and the table (C8, C11): upheld, with the step stated.
4. The model does not collide the upper arm with the thorax at all (C17): parent and child. The box is the only adduction stop in a run.
5. A stop read from the table each step follows the free line within 0.7 degrees with no template change (C19).
6. The required set of adr-0025 asks for poses past the free line (C13), and the gimbal's lower singular direction is deep in the body
   (C14). Both depend on the keep-out; C14's conclusion reverses at 195 mm.

## What failed and why

- A2, a published envelope for the joint's own end over flexion: nothing readable was found. The constant 47.1 away from 90 degrees of
  flexion is a design choice, and which way it errs is unknown.
- The standard's supplementary adduction value (75 degrees at 20 or 45 of flexion), which I used in rounds 2 and 3 to say the constant is
  "on the low side": Athena posed it and the arm is 101 mm inside the chest. Either the reprint's value or my conversion is wrong. It
  supports nothing and is withdrawn.
- T3a (the model's own contact) and T3b (fixed tendons) cannot hold the map (C17, C18).
- The 4 mm default grid fails convergence. The whole-arm line with the hand misses the gate where the hand meets the thigh.
- Boone and Azen 1979 could not be read.

## What looked promising, and the next check

- T3c, the table-driven stop: the next check is to run it on the repo's runner in a scenario that commands combined shoulder poses.
- A map over rotation and elbow for the bent arm: the next check is a 5 degree elbow and rotation grid at the task poses.
- The joint's end as a constant plane of elevation (137.1) instead of a constant adduction angle: not tried.

## Cost of each negotiable item crossed

| item | what it gains | what it gives up |
|---|---|---|
| hand left out of the reference arm | a zero pose that does not read as colliding (thumb 23.7 mm in the thigh otherwise) | the line is up to 4.1 degrees too generous from fe -10 to 2.5 if the hand is rigid |
| keep-out by a rule on the zero pose (95 mm) | no judgement in the number | fragile: the next bin is clear by 0.04 mm; 5 mm moves the fe 90 line 2.6 degrees; every upper-arm number moves with it |
| hard skin, 0 mm | one unambiguous line | real shells give; 10 mm of give adds 2 to 7 degrees |
| joint end constant over flexion | one sheet number | unknown error away from fe 90 |
| straight arm at zero rotation | a two-angle map a table can carry | no protection for a bent and rotated arm |
| table by a greedy rule, 6 degree step threshold | 25 rows | inside one 2.5 degree interval the hard line reads up to 17.6 degrees low; G3 not met there |
| picture in the model's two angles only | one readable picture | the ticket asked for ISB plane and elevation as well; not given |
| ticket's second disproof criterion, option (b) taken | no change to an existing check | a committed run that moves the arm through the body, by the ticket's own wording a disproof |

## Corrections after the last review (not refereed)

- C10 was refuted on my wording. What the data says: with the elbow straight, rotation moves the limit between 2.1 below and 7.1 above
  the map's value. At zero rotation, bending the elbow changes nothing from fe 0 to 120, lowers the limit by up to 4.1 degrees behind
  the body (Athena's 5 degree elbow grid; 2.4 on mine) and by up to 6.1 above fe 130. With the elbow at 135 or more and rotation at 60
  or more, some combination is never clear over the scanned range at every flexion angle except 90; it is not true that all of them
  are. At elbow 157 and rotation 67.1 the limit at fe 90 is -39.6.
- C9: the 52.4 mm at (90, 47.1) is at the ruled keep-out; 41.8 at 120 mm, 30.9 at 145, 0.4 at 195.
- C2, C8: "on the low side at low flexion" is withdrawn (above).
- The sheet edit, which Athena noted was missing: cell `'MuJoCo Reference'!G88` (key `shoulder_adduction`), 0 to 47.1; the Joint ROM
  row's ceiling 47.1, functional "8 to 17 (at 52 to 62 deg flexion)", FINAL 47.1, plane "Transverse (at 90 deg flexion)", source
  "Moromizato 2016 Table 1, women, horizontal flexion 137.1 less 90".
- `table/passes` reads true with the step interval excluded by the 6 degree threshold; that threshold is a design choice.
- The clock: P2 was 33 minutes by commit times, not the 75 first written.

## Athena's final verdict table (review 3, unedited)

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

## Questions

1. Does the row on the paper's page read 137.1 (9.2) for women, and does the paper give the starting position?
2. Is 95 mm the right amount of the upper arm's top to leave to the joint, or will the shoulder cap take more?
3. Leave `rom_sweep` as it is, or cap it at the map and change `check.sim.rom_reachable`?
4. Is the free line the v1 limit for commanded poses?

## Run

Daedalus on Fable, Athena on Sonnet (three rounds: 8/11/2, 14/7/0, 16/4/1 upheld/weakened/refuted), two Opus helpers in P2 (geometry,
literature). Stopped on the round cap. Wall clock: P1 35 min, P2 33 min, P3 243 min (the three reviews took 105, 30 and 70 minutes), so
P2 and P3 ran 36 minutes over the ticket's 240. Turns are not counted by the harness; the status file's turn numbers are estimates.
