# Response to review 2 (dg-014-shoulder-adduction-map)

Review 2: 14 upheld, 7 weakened, none refuted. Every finding is taken. Claim ids are unchanged.

| claim | finding | what changed |
|---|---|---|
| C1 | "passive or active not stated" contradicts `passive` in sources.yaml and sources.md | The two reads disagree: the first recorded passive, the second found no statement in the Methods. The field is marked unresolved in both files for the Moromizato rows, and C1 says so. It cannot be settled from this machine. |
| C2 | the 135 reference value rests on reprints; nothing external could be checked | Not changeable here. C2 already says it is a reference value read in a reprint. It stays weakened. |
| C10 | grid stopped at elbow 90 and rotation 60 | Sensitivity rerun over the model's own ranges (rotation -99.6 to 67.1, elbow 0 to 157, 35 combinations). "Bending the elbow costs nothing" now holds only at zero rotation, fe 0 to 120. A bent and rotated arm is in the body over the whole scanned range at every flexion angle but one. My -39.6 at fe 90 is at elbow 157; Athena's -9.9 was at elbow 145. |
| C12 | "20 mm or more at every keep-out tried" false at 195 mm | `data/keepout195` added as a grid; the claim tabulates all four keep-outs. Touching the other shoulder needs 11 to 25 mm; the other three become free. The claim says what 195 mm is (98 of 293 mm of upper arm left in the test). |
| C13 | "8 to 17 mm at every keep-out" false at 195 mm | Tabulated: 92, 70, 46, 8 points; 17.0 to 5.3 mm. |
| C14 | conclusion reverses at 195 mm | Stated: 34.7, 30.9, 27.9, 22.9 degrees; holds up to 145 mm, fails at 195. |
| C21 | "hip, belly and thigh" label wrong over much of the zone; hand exclusion not on the figure | Label is now "forearm meets the trunk or thigh"; the free label says the hand is not counted. |

Not claims, taken all the same:

- **The ticket's second disproof criterion and option (b).** Athena is right that, read as written, leaving `rom_sweep` alone is
  disproven. C20 and the draft record now say so in those words. New number: the sweep runs with contacts off, and the static torque at
  the adduction end is 4.72 N m against the abduction side's 6.45 N m, so the envelope's worst-case torque does not move. The draft
  still takes (b) and puts the choice to Joe; the report states it as a crossed criterion.
- **The 2.0 degree advisory threshold.** It was written with a justification made after the map (voxel plus table error). That
  justification is removed. The threshold is the ticket's G3 gate, fixed before the map. The record now says it also clears the 1.5
  degree dip, and what a tolerance of 0 would flag.
- **C5's promised cost.** Added to the claim and the map (`#/hand_left_out`): up to 4.1 degrees at fe -7.5, over half a degree only
  from fe -10 to 2.5.
- **C18's slope.** 0.204, corrected.
- **D4 and the gimbal paragraph of the draft record** carry the keep-out dependence.

Not changed: the keep-out (95 mm, by its rule), the hand's exclusion, every gate. G1 and G3 are still reported as not met where they
are not met.

Reruns: `contact_map.py --spacing-mm 2` (new sensitivity grid), `--keepout-offset-mm 100`, `adduction_map.py`, `treatments.py`. Tests: 18 passed.
