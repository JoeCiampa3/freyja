# dg-002-knee: response to review 3

Review 3: 16 upheld, 4 weakened (C8, C15, C18, C19), none refuted. C9, C10 and C17 moved to upheld; C20 was upheld on first reading. Each
remaining weakening is accepted. What changed for round 4, the last round under the ticket's cap:

- **C8.** The reviewer is right twice over. At the ticket's 3 mm kill line the bare RI85-PH fits and passes basis D at a fixed ratio, so neither
  disproof condition holds as written, and my round 3 reading ("fitting" = the 5 mm scorer) was mine, not the ticket's. A3 is now stated as not
  promising and not disproven, and its state in `status.json` moves from `disproven` to `abandoned` with that reason.
- **C18.** My error: 1.5 N m is DIGEST's `hold_pose` row; `stand_static` gives 0.78 and 0.79 N m. Corrected. (CLAUDE.md says standing loads
  come from `stand_static`; I read the wrong table.) The stair and sit-to-stand numbers are now in the claim, with the statement that they are
  scaled by mass only and that the ticket's stature scaling was not possible.
- **C19.** "Shows it at 40 kN" overstated it. Rewritten in three parts: named, shown, conditional. The 60 kN interface rating a 40 kN cap
  implies is costed by pointing at adr-0037 D7's element (its formula carries n = 1.5), and the claim says the load path behind it is not sized.
- **C15** is unchanged and stays weakened: an unchecked extraction, 5 % from failing on basis D. A6 was abandoned, and nothing in the proposed
  records rests on the unit's numbers.

On the three ticket items the review still lists as uncovered: the adr-0037 D5 order is in C19 (bypass, the first level); the 0.55 m drop is
costed against the C10 concept in C19 (core within 30.8 mm at 40 kN); and no concept meets Promising item 3 as a demonstration, which C19 now
says in its first sentence. The report and the proposed record carry that as an open item, not as a result.
