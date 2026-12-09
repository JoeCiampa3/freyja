# dg-001-hip-arch: response to review 1

Review 1: 13 upheld, 7 weakened, 3 untested, none refuted. Claim ids are kept; the text of C2, C8, C15, C20, C21, C22 and C23 changes for round 2.

## Accepted

- **Finding 1 (C23): "promising by the ticket as written" was wrong.** The ticket's F includes "clears the pelvis reservations of `data/envelope/reserved/pelvis.yaml`". No layout does, A5 included. I had scored F with the reservation removed (stated in the proposal, answered by me at J1) and then called the result "as written". C23 now says: by the ticket as written A5 is open, F unmet against the reservation; the reading with the reservation removed is labelled as that. Two packs were added to put a number on F as written for the recommended layout (pelvis and carrier, turned -27 degrees) against the reservation at the base commit's hip and at adr-0047's. Result: 9.96 mm short with `m_F` -0.80 at the base commit's hip, 10.41 mm short with `m_F` 0.72 at adr-0047's, the joint sphere left out of the reservation term (the sphere alone overlaps module 2 by 44 mm). C23 now leads with this: by the ticket as written no approach is promising and the reservation is the reason. `status.json` no longer marks A5 promising.
- **Finding 2 (C8, C23): the 0.957 is a knife edge.** Agreed, and it was already the reason the report calls A5 open. C8 now states the speed row at the bare optimum (0.973 and 0.985 on the two-point line, 0.996 on the chart) beside the number.
- **Finding 3 (C15, C20): the rotation unit's ratio stage is not placed, and under the chart the menu's pick is a third AKE90-8 can that was never packed.** Agreed. A pack with an AKE90-8 can as the rotation unit was added. It fits: +3.11 mm, `m_F` 8.29. C15 and C20 now say that no ratio stage, cable or pulley is placed on any axis and that "fits" means the cans and the joint sphere. The proposal's sentence that a unit on the thigh axis drives rotation "without a transmission" was P1's expectation and is wrong for every unit that closes: all need a ratio (C15).
- **Finding 4 (C22): the fit hinges on the joint sphere's radius.** Agreed; it is in C22 and goes into the record and the memo as a stated dependence.
- **Finding 5 (C14): the bare optimum does not generalise to the fastest walkers.** Agreed. It is the same fact as finding 2 and is why the recommendation is made at the speed-margin point.
- **Finding 7: K is not generously met.** The ticket's definition gives 0.633; the ratio of smallest to largest singular value is 0.468. The record states both.
- **The carrier is not one of the ticket's two owners.** Agreed; it is this goal's third owner, checked against the rigid union of the pelvis and the turned thigh skin over every pose. C20 says so.

## Not accepted, with the reason

- **Finding 10 (C2): "moving the hip centre changes the lever arm of the knee and foot reaction about the hip".** It would, if the legs stayed attached to a pelvis that stayed in place. They do not: the retarget places the model so that the midpoint of its two hip joint centres follows the dataset's hip midpoint (`sim/scripts/retarget.py`, `root_ref = "hip_midpoint"`, functions `dataset_hip_mid_lab` and `model_hip_mid`; `sim/scripts/gait_extract.py` passes it). Moving the hip joint centre in the pelvis therefore moves the pelvis and the trunk relative to the legs; the legs, the feet and the force's point of application stay where they were, and no lever arm about the hip changes. The PC run agreed (every hip and knee channel equal; only the three lumbosacral torques moved). C2 now cites the code. It stays not reproducible from the package, and "untested" is the right verdict for it.

## Not rerun by the referee (C6, C13, C17, C21, C22)

Nothing to change in the claims. The commands and times are in the table at the top of `claims.md`; every study resumes from its results file, so one entry can be deleted and recomputed alone (for example one turn of the scan, one family of the coupled study, one pack).

## Changes for round 2

- `claims.md`: C2, C8, C15, C20, C21, C22, C23 as above.
- `study_fit.py`: three packs added (`hip/ake90-8x2+ak80-64/PC/base/turn-27`, `.../PC/r0047/turn-27`, `hip/ake90-8x2+ake90-8/PC/none/turn-27`).
- `status.json`: A5 from promising to open (state `running`, the schema has no `open`; the reason is in `why`).
