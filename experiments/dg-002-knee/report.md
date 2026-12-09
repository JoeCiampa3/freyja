# dg-002-knee: report (P4)

Ticket: `docs/briefs/daedalus/dg-002-knee.md`. Claims and scripts: `package/`. The proposed records are `decisions/0003-knee-load-basis.md` and
`decisions/0014-knee-actuation-concept.md`; the memo for Joe is `docs/memos/memo102-knee-concept-and-load-basis.md`.

## Decision summary

- The knee is best driven from the thigh: a frameless motor in line with a screw, pushing a crank behind the knee. With an RI85-PH, a 16 mm
  screw and a 30 mm crank every walking row passes on basis D (worst 0.79, the same at a 10 % bus sag), the housed motor keeps 14.4 mm, and
  the front of the knee stays free for the fall stroke.
- That is on basis D (the dataset's own moment). Basis A is 1.41 to 1.42 times higher; on it the same drive has 1.52 and the one motor that
  passes (RO100 lite) fits only bare. One published measurement sits 2 % from D and 47 % under A.
- No integrated geared module passes under adr-0009 as written. The AKH70s are out by 5 times. The AKE90-8 alone would pass D if its
  datasheet peak could be used every stride.
- Nothing that passes fits on the knee axis with 5 mm, and the fall stroke needs the front of the knee: the joint's hard core must stay
  within 35.8 mm of the axis at 40 kN, 21.8 mm at 20 kN.
- One crank's ratio falls from 47 at 66 degrees to 7.6 at 140 degrees: 34 N m at T_rep at a deep squat.
- The knee's fall stroke home is named and conditional; no cap is shown, because no knee axle, bearing or absorber is designed.
- Proposed: record 0003 (basis D sizes, A reported; stairs and sit-to-stand as [design] rows; no powered rise from deep flexion in v1) and
  record 0014 (thigh motor, rigid link to a posterior crank, slim knee axis, thigh-fixed absorber at the front of the knee).

## Results ranked

| Approach | State | The number that decides |
|---|---|---|
| A4 thigh screw and lever | promising on Demand and Fit on basis D; fall home named, not shown | worst row 0.79 (D), 1.52 (A); margin 14.4 mm |
| A1 load basis | recommendation: D | D 1.02 x and A 1.47 x one independent mean |
| A3 coaxial at the knee | abandoned: not promising, not disproven | best bare margin of a row-passing body 4.14 mm; no linear stroke home |
| A5 tendon over a knee pulley | abandoned | 5.6 kN of tension at the pulley a 20 kN fall stroke allows |
| A6 rotary reducer in the thigh | abandoned | no catalog reducer of the class; stand-in passes D by 5 %, 1.1 kg |
| A2 integrated geared module | disproven as adr-0009 is written | best 1.24 (D), 2.14 (A); linkage bound 1.06 (D) |

## What failed and why

- A2: the envelope row. A geared entry's T_rep is its continuous torque (adr-0009 D6), and the AKH70s also lack the speed (35 and 105 rpm
  no-load against a knee that swings at 8.75 rad/s). The ticket's disproof condition holds: every integrated entry, both bases, every ratio.
- A3: fails Promising (5 mm) for every body that passes the rows. The ticket's disproof conditions do not hold for the bare RI85-PH, so it
  is abandoned, not disproven.
- A4 on basis A: the envelope row at swing speed; the motors that pass A do not fit in line with a stated housing.
- The legacy RI70 drive: speed (ratio 71 against 46.8 allowed).

## What looked promising, and the next check

- A4 with the RI85-PH. Next checks, in order of what they could overturn: (1) the thigh fit on the envelope that follows adr-0047's sheet
  edit (memo 104); (2) a knee joint layout that shows the core inside 35.8 mm and, if it can, 21.8 mm; (3) a catalog entry for the screw so
  the life row closes; (4) a stair and a sit-to-stand simulation to replace the [design] rows; (5) the A to D gap.
- The AKE90-8 across the thigh with a rod linkage, if CubeMars will state a repeated-peak rating.

## Cost of each negotiable item crossed

- **The hip's thigh volume** (negotiable): not crossed. The reference keeps the top 120 mm free and reports the station ranges.
- **Full range** (negotiable): crossed. One crank gives 34 N m at T_rep at 140 degrees. Gains: one link, no part in the fall zone, no dead
  centre in range. Gives up: a powered rise from deep flexion (record 0003 D5 puts that to Joe).
- **Catalog scope** (negotiable): crossed for the screw (one vendor's 16 mm ball screw, read through a text extraction) and for the A6
  stand-in reducer. Gains: a life row and a mass for A4; a comparison for A6. Gives up: both rest on numbers not yet in the repo's catalog,
  so the life row does not close under adr-0009 D6.
- **The knee drop height** (negotiable): not crossed; 0.55 m is reported as a sensitivity (hard core 30.8 mm at 40 kN, 11.8 mm at 20 kN).

## Athena's final verdict table (review 4, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | 7 tests pass and a1 reproduces the ENVELOPE rows and counts 594/938/1038; arrays are trusted by manifest hash only |
| C2 | upheld | a1 rerun is byte-identical; 94.9/159.0, 67.3/82.8, 114.3/174.9, 80.6/96.5 and the speeds and RMS values match |
| C3 | upheld | 1.41 and 1.42; 193 of 1038 (18.6 %), 11 subjects, top five all AB15 left |
| C4 | upheld | a2 rerun is byte-identical; 2.14/1.24, 2.00/1.15, 1.86/1.06, 9.42/5.32, 9.07/5.12 |
| C5 | upheld | a2 reproduces 0.98/0.57, 1.45/0.83, 1.60/0.92, 3.14/1.77, 3.02/1.71, labelled a sensitivity |
| C6 | upheld | kit u and N values reproduce (0.85, 0.90, 0.97 on A; 0.69, 0.72, 0.95 on D; RI70 2.36/1.32) |
| C7 | upheld | a5_a6 rerun: 410/8.75 = 46.9, 410/7.53 = 54.4, 591 to 687 rad/s at N = 78.5; geometry flagged unsourced |
| C8 | upheld | all 13 margins and the disc and sideways figures reproduce; the claim now matches the ticket's 3 mm and u > 1 disproof conditions; the "no reducer in the catalog" wording needs "of the knee's torque class" |
| C9 | upheld | 49.75/45.0 mm room and 21.8/35.8 mm cores (11.8/30.8 at 0.55 m) reproduce; the flexed room is flagged as constant by construction and only a linear radial stroke is claimed |
| C10 | upheld | all rows reproduce (0.79, 0.70, 0.53, 0.47, 0.86; margins 14.4, 7.8, 13.8 mm); D-only and in-sample are stated; life rests on an unverified rating, as tagged |
| C11 | upheld | N 22.2/47.1/25.3/7.6 and torques 211/114/34 N m reproduce (a4_lever, byte-identical) |
| C12 | upheld | 3.1 mm housed best; 196 bare fits with 12 passing A (0.88); 1.37/1.34/1.51; RI115-PH has none; hedged both ways |
| C13 | upheld | a4_thigh_fit rerun is byte-identical; station ranges match |
| C14 | upheld | 7881/5559 N and 4795/3382 N reproduce; no cable rating is claimed |
| C15 | weakened | u 0.95/1.35 and masses reproduce, but the CSG limits are unverified and 5 % from the D pass, the roll-up scopes differ, and "no reducer catalog" overstates (catalog/reducers has 3 small entries) |
| C16 | upheld | fan radius 0.0 mm at five flexions; the crank tip is 95 degrees outside the fan edge; no core designed, as stated |
| C17 | upheld | 44.8 vs D 45.8 vs A 65.9 reproduces; the claim says only that it sides with D and lists its limits |
| C18 | upheld | standing 0.78/0.79 matches DIGEST; stair and sit-to-stand numbers and the mass-only scaling are now stated; the "no source" wording against sources.md's citations is a labelling wart, not a wrong number |
| C19 | upheld | now says no stroke home is shown; zero-pose room, empty fan and conditional core limits reproduce; the 60 kN interface is costed; undesigned core and absorber are stated |
| C20 | upheld | a4_holdout reproduces 0.79/0.79, 0.75/inf, 173 of 173 and 168, 173 and 117 of 250 |

## Questions for Joe

1. Does basis D size the knee, with basis A reported beside it? (Recommended: yes.)
2. Is a powered rise from below about 120 degrees of knee flexion outside v1? (Recommended: yes.)
3. Are 103 N m for stair descent and 65 N m for sit-to-stand acceptable stand-in rows until both are simulated? (Recommended: yes.)
4. Should the AKE90-8 be pursued with CubeMars for a repeated-peak rating, or left as the fallback? (Recommended: fallback.)
5. Should the PR carry the goal directory into main, or only the two records and the memo? (Recommended: all of it, so the numbers reproduce.)

## Run

Daedalus on Fable (cloud thread), Athena on Sonnet (fresh subagent per round, through `fy agents package`). Four rounds, stopped at the cap:
9 / 12 / 16 / 19 upheld of 15 / 18 / 20 / 20 claims, none refuted. Athena's rounds took 12, 9, 9 and 10 minutes and 151k, 129k, 115k and 91k
tokens. Wall clock: P1 about 45 min, P2 about 60 min, P3 about 80 min, P4 about 30 min. One PC job (trial emission, 49.9 s of compute).
