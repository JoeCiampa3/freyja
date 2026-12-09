# dg-002-knee: response to review 1

Review 1: 9 upheld (C1 to C4, C6, C8, C11, C13, C14), 6 weakened (C5, C7, C9, C10, C12, C15), none refuted. Every weakening is accepted; none is
argued. What changed for round 2:

- **C5** ("one entry only" was false). Reworded to the three entries that flip on basis D (AKE90-8, AK10-9 V3, AK10-9 V2), with the note that the
  AKE90-8's 0.98 on A sits within the [est.] stage efficiency of failing.
- **C7** (78.5 is the crank's best angle; the legacy geometry has no repo source). Reworded around a bound that needs no geometry: the RI70's
  no-load speed allows N <= 46.8 at walking's fastest sample against the stated "about 71". The geometry is now called unsourced in the repo.
  `a5_a6_checks.py` prints the bound.
- **C9** ("no stroke home at any cap" held only for a linear radial layer). Narrowed to a linear stroke; says the other mechanisms adr-0044 D2
  admits were not examined for A3. Added the ticket's 0.55 m drop sensitivity (360 J: hard core 11.8 mm at 20 kN, 30.8 mm at 40 kN).
  `a3_knee_fit.py` now computes s_res from adr-0037's formula and checks it against the record's 55 / 28 / 14 mm.
- **C10** (the pass ran at 0.9976 of no-load speed and did not say so; fall and load path not named; stairs scaled by mass only). The reviewer is
  right that round 1's reference was fragile: its selection rule (lowest worst row on basis A) pushes the ratio until the motor runs at no-load
  speed. `a4_lever.py` now reports two references per motor and states both rules in its docstring: `reference_A` (the old rule) and
  `reference_D` (lowest worst row on basis D with the motor's cited speeds scaled to 0.90). C10 is now `reference_D`: 0.79 at nominal and at the
  sag, fastest sample at 0.89 of no-load. The mass-only scaling of the stairs and sit-to-stand rows is stated in the claim. The fall side is the
  new C16.
- **C12** (the result rested on the [est.] housing and on a grid that started 160 mm below the hip). The grid now reaches a trunnion 250 mm above
  the knee (station 150), and a kit with no housed position is searched again with bare catalog dimensions and marked so. Reworded: basis A is
  met by the RO100 lite only if its housing fits inside about 2 mm of radial allowance; not shown met, not shown impossible.
- **C15** (unchecked extraction; unlike-for-like mass). Says the limits are unchecked; compares motor plus reducer with motor plus screw and nut,
  both without housing (1.51 against 0.80 kg).
- **C8** (upheld) gained one sentence: the bare RI85-PH disc's margin when it is pushed sideways to leave room for a reducer on the axis.
- **C11** (upheld) now quotes `reference_D`'s numbers, since C10 changed geometry.

New claims, from the review's list of gaps:

- **C16**: the C10 drive has no point in the fall contact fan (new check in `a4_thigh_fit.py`). It does not claim the knee joint's own core
  meets 21.8 mm; nothing here designs an axle or a bearing.
- **C17**: an independent source for the basis question (Lerner et al. 2013): basis D's subject-mean peak is 1.02 times the literature value at
  1.4 m/s, basis A's 1.47 times.
- **C18**: the recurrence class, duration and share of powered time per case, as a [design] classification with the rules cited.

Not changed, and why:

- The reviewer notes the trial arrays are a new PC-emitted file and not the committed gait extract. The committed extract holds summary
  statistics only; adr-0009's rows need every sample. C1 ties the arrays to the tracked rows. This goes to Joe in the memo as a note.
- The stairs and sit-to-stand rows stay mass-scaled; the sources' statures were not read, and the claim now says so.
