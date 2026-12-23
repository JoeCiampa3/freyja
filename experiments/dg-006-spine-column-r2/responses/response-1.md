# Response to Athena review 1 (dg-006-spine-column-r2)

Review 1 at 8b2415d: 33 claims, 13 upheld, 14 weakened, 0 refuted, 6 untested. Changes are in commit e5e768a.

## Package-wide findings

1. **Deliverables absent.** Correct at the reviewed commit. `package/spine-design-spec.md`, `comparison.md`, `rig-plan.md` and `pc-prompt-signed-gait.md` are now in the package. `report.md` and the memo follow the referee loop. New claims: C34 (in-house route per custom part, G1), C35 (serviceability, G3, D5), C36 (rig plan), C37 (noise: not assessed), C38 (prices: three sourced, the rest unsourced). G1 and G3 are stated as "assessed from parts.json and the spec, not demonstrated".
2. **Sourcing.** Accepted and not fixed. Every source this round is `fetch-summary`: the proxy refused direct downloads and the fetch budget ran out. C3, C17, C18, C29, C30 and C33 now say that each is a first-cut verdict that the named primary source would confirm. The 2.56 MPa print limit is my [design] criterion (1 % strain at 10^4 h) on a flexural creep law; the claim says so. Urethane tan delta stays unsourced. This is a finding in the report and a question for Joe (his literature folder is on the PC).
3. **L2 sized below G2 as written.** Accepted. `leadcheck.py` now records G2 as the ticket words it. L2 at 882/1300/300 N fails it: first slack at 57.1 to 71.4 N m fore-aft and 22.9 to 24.4 N m sideways, inside the 85.8 and 30.6 N m bounds. L1 fails it too (30.0 to 42.8 N m). L2 fails four gates as written: G2, G4, G5 core_plate, G5 print_remaining. C14 says so. The zero-dead-band reading is reported separately and is not called a pass.
4. **Signed nod.** Accepted. Claims now give the signed full-solve value, the reason for the sign, and the frozen-share magnitude where the data has it; the bar is judged on the larger magnitude.
5. **B redefined.** Accepted as a description. The ticket's bought B is disproven (C9). `B_custom` is an "anything better" entry under the ticket's part C and is named as such in the spec and comparison. Its limits stay [design, unsourced] (C10).

## New work this round (my own check, prompted by the spec draft)

`ringfit.py` (C39, C10): the lead's stiffness ring does not fit. With the 1.5 mm rim the radial room at T9/10..T12/L1 is -0.2 to 0.1 mm; no listed urethane reaches the target stiffness at any level (best fraction 0.00 to 0.26 circular, 0.02 to 0.48 oval). With the real inscribed-circle centres the r_p 12 pivot fails the outline at 7 of 9 levels on the bend axis and at 4 of 9 at the inscribed centre. L2's nod-bar passes depended on the ring reaching its target, so they are now conditional. The lead is weaker than the round 1 package said. No alternative was chosen.

## Per claim

| claim | review 1 | action |
|---|---|---|
| C1 | untested | `levels.py` now falls back to `cad/workbench/mesh/...`, which the package includes; rerunnable |
| C2 | untested | needs `experiments/dg-005-spine-column/` (on main, not in the export); `carryover.py` now says so; not otherwise changed |
| C3 | weakened | reworded: inputs are fetch-summary, none is "resolved" in the ticket's sense |
| C5 | weakened | citation fixed: D_keyed 4010 N and D_unbonded 3696 N in `column.json`; 3696 N for D_keyed_core is in `leadcheck.json` |
| C7 | weakened | kept; the 8 to 15 % margin against fetch-summary limits is stated |
| C8 | weakened | labelling fixed, key paths given |
| C10 | weakened | extended with the ring and real-centre results; limit still unsourced |
| C14 | weakened | rewritten: four gate fails as written |
| C16, C17, C18, C19 | weakened | caveat sentences added; no new source |
| C23 | weakened | opening given per joint (US10 5.1 mm, US14 11.5 mm); one torque basis (drive torque 25.5 to 27.3 N m) |
| C24 to C27 | untested | unchanged; scripts and tests are in the package for rerun |
| C29, C30 | weakened | caveat added; loss factor unsourced |
| C31 | weakened | unchanged; base-yaw bearing reconciled to the McMaster 2010N12 used by `twist.py` |
