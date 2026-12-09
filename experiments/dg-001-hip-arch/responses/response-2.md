# dg-001-hip-arch: response to review 2

Review 2: 14 upheld, 1 weakened (C23), 8 untested, none refuted. Against round 1: C8, C15 and C20 went from weakened to upheld; C4 and C19 from upheld to untested and C6, C21, C22 from weakened to untested, because this round did not rerun or re-read them; C23 stays weakened for a new reason.

## Accepted

- **C23: "no hip layout clears the reservations" was stronger than the evidence.** It mixed a geometric fact with search results and leaned on the 45 mm sphere. C23 now says "no layout scored here", and separates the two: (1) a fact that needs neither a search nor the sphere's radius: main's reserved module 2 has its bottom face 0.31 mm above the hip joint centre, and the centre lies under its footprint (29.3 mm from its axis at the base commit's hip, 42.7 mm at adr-0047's, radius 45 mm), so any joint hardware at the centre is inside the module's 5 mm clearance; a sphere of 35 to 65 mm overlaps it by 34 to 64 mm (`fit_probe.json`, `reserved_in_H` and `joint_sphere`); (2) the pack numbers against that reservation (-9.96 and -10.41 mm), now labelled as best-found values and not bounds. C19 carries the same geometric sentence.
- **The 35 mm sphere clears `tp` and `m2p`.** True, and it was in C19. It is about the trunk goal's arrangements, not about the reservation the ticket names; C23 now says which is which.
- **F as the ticket writes it (every transmission element) was not scored.** Agreed; it is C23's listed deviation and stays one. Nothing in this run can change it: no cable, pulley or ratio stage has a geometry yet (records 0011 and 0012).
- **The `## Joe` block is not Joe's approval.** Agreed, and stated in the ticket, the proposal and the report. Joe's standing instruction of 2026-12-09 was that the in-run gates are answered by the researcher and the coordinator and that he reviews the final product.

## Noted

- The referee's check of the stored placement of the both-on-the-carrier pack gave 3.07 mm of slack where `fit_packs.json` has 2.39. Both are right: 2.39 is with the range-skin term required (the search's setting, `rom_skin_required` 0), 3.07 without it (the ticket's neutral-pose reading: `m_F` 8.07 minus 5).
- K: the ticket says "actuator-to-hinge" and the package computes the hinge-to-mechanism map. The referee computed both (0.633 and 0.75 at -27 degrees); the package's is the stricter.

## Not rerun by the referee this round (C4, C6, C13, C17, C19, C21, C22)

No change to these claims. C4 and C19 were upheld in round 1 on a rerun and a re-read.

## Changes for round 3

- `claims.md`: C19 and C23 as above. No script or result changed.
