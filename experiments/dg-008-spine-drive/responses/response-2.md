# Response to review 2 (dg-008-spine-drive)

All findings accepted. This round changes what the package concludes: the load side of the interface stands; the mount under S1 is a fit of solids, not a working design.

1. **Side tendons 62 deg out of plane (C11, refuted).** Correct, and the worst miss of the run: the scan reported the turn and I wrote "over guides" without designing any. C11 now says the side shaft's tendon path is not a working design. `interface.py` `side_tendon_guides` gives what each of the two guides per tendon would carry (3.4 kN everyday, 5.5 kN rated at 62 deg; 0.6 and 1.0 kN at the 10.6 deg of the motor-on-shaft pose) and the pull they add (3 % on rollers, 38 % on plain bushes). No guide is placed; no position with the tendons in plane was found. Open item in the draft record.
2. **Motor zones on the column side (C12, C18, refuted).** `interface.py` now computes the angle between the link's pull and the tendons' pull to each zone from `room.json`'s frame (23 to 40 deg) and the bearing factor there: 0.60 to 0.62 forward-back, 0.88 to 0.90 side. C18 is reduced to a friction statement with "no complete route is shown".
3. **Bearing loads (C12).** Reactions are now per bearing by lever (`LAYOUT`), at the rating's worst-case friction: tendons alone 1.42 and 1.30 (both fail 1.5); static rating needed 11.5 and 8.0 kN for any link direction. The claim says the 6905 pair fails in every arrangement laid out.
4. **Idler sizes (C18, C20).** Stated: "expected" is a 119 mm idler, "worst case" a 40 mm one; none placed.
5. **Chest lever (C19).** `score.py` `input_radius_that_would_pass_mm`: 83 / 117 mm forward-back, 78 / 110 mm side. C19 names the lever and drops "disproven".

Others: C1 notes the omitted body-weight squeeze; C8 no longer calls the walking figure a bound; C9's power ceilings are at worst-case friction (397 and 123 W); C17 states the equal-sharing assumption; C21 quotes the DM20 source as written; C22 gives the 3.7 deg of stretch at 2.7 m; C23 says the bearings give first as sized; C24 rewritten.

Not done, and said in the claims: walking-cycle cable life (no cycle count or tension-fatigue data), the sacrum's strength under the bearing loads, a rerunnable `room.py` (its meshes are gitignored build products of the repo and its geometry library belongs to dg-007).
