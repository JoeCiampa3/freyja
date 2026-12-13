# dg-005-spine-column: response to review 1

Review 1: 18 upheld, 11 weakened, none refuted, none untested. Every finding is answered below. Nothing was dropped; a changed claim counts
as a change for the stop rule.

| Finding | Answer | What changed |
|---|---|---|
| 1. Ticket B2 not delivered for the doc's concept; K1 baseline unfair | Accepted. | `candidates.py` `k1_share_matched` searches the audit's own disc sweep for a set matched for share. One exists: share error 25 % (uniform lever), 18 % (tapered levers), squash 6.80 mm, up to 3865 N to stay closed. It goes through the same under-load test: 6.37 and 6.15 deg. C29 rewritten: K1 is promising by the ticket's tests. C13 now quotes the matched set. |
| 2. K2b's s1 = 0 is by construction | Accepted. | C12 says so in words and points to C13 as the test that can fail. C29 no longer says K2b "meets the four tests": two do not apply to it. The crossing of the negotiable lead build is costed in C29 (nod, hardened inserts, shear keeper, profiled pulley, 9 parts; nothing visible). |
| 3. C16 components stale, 35 mm lever not stated | Accepted: my error, the text was written from an earlier run. | C16 gives the script's parts (0.79, 0.32 or 0.53, 0.11 mm) and the 34.9 mm lever, says the result sits inside the doc's own 2 to 3 deg, and gives K1 at the same lever (10.4 deg). |
| 4. K1's 2600 N against printed strength | Accepted. | C1: about 6.2 MPa on the smallest passing disc, above PETG's 3.4 MPa sustained figure and below PA12-CF's 13.1 MPa. K1 clears the ticket's print-strength clause in PA12-CF only. |
| 5. "No layout" overstated | Accepted. | C13 reads "none of the layouts tried" and lists what was tried and what was not (stop angles were not varied). It adds the reason the result is general. |
| 6. Unsourced chains under C6 and C7 | Accepted as standing. No source was found in the run for Pearcy's per-level split or for joint backlash; the catalogue rows are marked for confirmation. | C23 repeats the caveat. The spec lists both as open items with the check that settles each. C6 and C7 stay as weakened. |
| 7. Stale lumbar meshes behind C12, C14, C23 | Accepted as standing. Regenerating the meshes needs the repo's fit tools on the committed column, which is outside this goal's write scope. | C12, C23 and C30 name the dependence. The spec makes mesh regeneration the first step of the Hephaestus brief. |
| 8. Frozen "one actuator per axis" against C21; spinous stops not costed | Accepted. | C21: a pulley profiled to the even-motion curve cuts the mismatch from 10.2 mm to 2.0 mm, taken up by a sprung idler; one actuator per axis is kept, at the price of up to 5.2 deg of lost motion at a load reversal. New C30 costs the spinous changes: 8.3 to 12.9 mm of fill at the junction, tips unchanged. |
| 9. Minor: 1.64 is at 2854 N | Accepted. | C4 gives both (1.95 at 2400 N, 1.64 at 2854 N). The 142.7 and 142.9 N m difference is the interpolation to the L5/S1 disc height, 0.6 mm below the model's joint; left as is. |
| C17: no allowable contact stress cited | Accepted. | `targets.json` contact: hardened bearing steel 4200 MPa (ISO 76 as quoted by JTEKT). C17 gives the yield strength needed (1095 MPa at peak, 699 MPa at preload) and the factor of 2.4. |
| C23: facet loads not checked against strength | Accepted. | C23: 4.7 to 13.1 MPa on an 80 mm2 pad against 13.4 MPa (PETG) and 52.2 MPa (PA12-CF); 5.3 MPa if moved to 20 mm. |
| C24: sustained fraction unsourced | Standing. No creep data was found for the two filaments. | The spec's open list asks for a 1000 hour creep coupon at 3 MPa. |

Changed claims: C1, C4, C12, C13, C16, C17, C21, C23, C29. New: C30. The spec (`package/spine-design-spec.md`) is added in this round's
package.
