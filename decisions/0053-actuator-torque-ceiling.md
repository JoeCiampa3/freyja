---
id: adr-0053
status: accepted
date: 2026-12-14
links: [adr-0009, adr-0019, adr-0036, req.upper_arm.actuator_torque_ceiling]
---
## Context

adr-0019 D1(a) sizes a segment's structure to T_pk of every actuator that acts across it or is mounted on it, read from the actuator's record. Until an actuator is selected there is no T_pk, so the actuator-peak case, usually the governing static case, cannot be written, and the structure waits on actuator selection. Joe wants the order the other way round: the requirements feed the actuator's selection and its location (memo 120, thread "Define the upper arm requirements", 2026-12-14). This record gives the structure a stand-in torque before selection, and says what happens when the selected actuator exceeds it. It was decided by Joe in that thread: the multiplier on a decision card, the rest in his message of 2026-12-14 04:43 UTC.

Tags are as in 0019: **[design]** is a choice with no source; **[derived]** is computed from repo data.

## Decision

**D1 The ceiling.** Until actuator j's selection record gives T_pk,j, a segment's structure is designed to the torque ceiling T_ceil,j = 4 × T_dem,j, at j's output, in place of T_pk,j in 0019 D1(a) [design: Joe, 2026-12-14]. Everything else in 0019 D1(a) holds: all actuators on the segment at once, with the signs that maximise stress.

**D2 The demand it multiplies.** T_dem,j is the peak, not the RMS, of the demand torque at j's output: the largest absolute torque over every case and friction variant of the joint's drive map (`data/drives/<joint>.json`, `ports`), read by address. Where a joint has no drive map yet, the largest hinge-axis moment of its segment characterization's inertial and static rows stands in until the map exists, and the requirement record says so [design].

**D3 Why 4.** Across the 53 actuator entries in `catalog/actuators/` that give both, the datasheet peak torque is 2.0 to 3.44 times the rated torque, median 3.0 [derived: memo 120b]. 0009 D4 asks a task-class actuator for at least 1.25 times the demand on its repeated-peak rating, which defaults to the continuous rating (0009 D6). An actuator that just passes therefore has T_pk of about 1.25 × 3.0 = 3.75 times the demand. 4 covers the median candidate without constraining the choice to it.

**D4 Factors stack.** The factors of 0019 D2 apply on top of the ceiling, unchanged. The ceiling stands in for a load; the factor is margin on material and analysis, and the two cover different unknowns.

**D5 At selection.** When j is selected, T_pk,j replaces T_ceil,j as 0019 D1(a) states.
- T_pk,j ≤ T_ceil,j: nothing moves.
- T_pk,j > T_ceil,j: the segment's structure is flagged for redesign. Its static checks are rerun with T_pk,j, and the structure is redesigned where any misses. The selection record states the excess. [Joe, 2026-12-14]

No software or firmware torque cap is credited at any point, before or after selection (0036; 0019 D1(a); 0009 Consequences). A cap may still be used in operation; it moves no structural number.

**D6 Scope.** Every segment whose actuators are not yet selected, the upper arm first (`req.upper_arm.actuator_torque_ceiling`).

## Consequences

- The upper arm's actuator-peak requirement can be written now. Its demands at 4×: shoulder pitch 15.99 → 64.0 N·m, roll 18.30 → 73.2 N·m, yaw 6.02 → 24.1 N·m (`data/drives/jnt.shoulder.json`), and the elbow 6.34 → 25.4 N·m from the characterization's S3 row at the elbow, interim until the elbow drive map exists. These are of the order of the 60 N·m the shoulder-lateral fall case puts on the shoulder interface, so the ceiling costs little structure.
- The ceiling becomes an input to actuator selection: a candidate with T_pk above it carries the cost of a structural redesign, which the selection record weighs (0009 D8: "the structural cost of T_pk under 0019").
- A drive-map change moves T_dem and so the ceiling, through the addresses.
- 0019 is not amended: this record fills the gap before its D1(a) can be read, and D5 returns to it.

## Rejected options, and why each one died

- *A software torque cap when T_pk exceeds the ceiling.* A stall, a jam or a fault still delivers T_pk; 0036 and 0019 credit no behaviour. Scrapped by Joe, 2026-12-14.
- *RMS demand as the base.* RMS sizes heat; a structure fails on peak.
- *3× demand.* Below the 3.75× of a median just-passing actuator, so most selections would trigger a redesign.
- *5× demand.* Covers the highest-ratio catalog units with room to spare, at more structure than the median candidate needs.
- *The ceiling with the factor folded in.* The structure would yield at the ceiling, with no margin left for material or analysis.
- *Waiting for selection.* It puts the structure, and the requirements that should feed selection, behind the choice they inform.

## Amendments

- 2026-12-26. The demands D1 multiplies move; the rule does not.
  - **Elbow.** Its stand-in becomes 8.5 N·m (was S3's 6.34), by adr-0008's Amendment of the same date (Joe): ceiling 34.0 N·m, was 25.4. D2's stand-in rule takes the characterization's rows, which hold a still body; the design torque replaces them until the elbow drive map exists.
  - **Shoulder.** By D2's addresses, after the shoulder drive map was rebuilt at 221.8 deg/s with the simulated arm movements (adr-0025 Amendments, 2026-12-26): pitch 13.09 → 52.4 N·m (was 15.99 → 64.0), roll 16.54 → 66.2 (was 18.30 → 73.2), yaw 7.86 → 31.4 (was 6.02 → 24.1).
    - Pitch and roll are at the motor's side of the cable. They fell because the slower empty arm lets the placed motors gear down further, not because the joints need less.
    - If the speed cut is reversed, all three are read again.
  - Cause: memo 161 and Joe, 2026-12-26.
