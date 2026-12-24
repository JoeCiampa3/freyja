# dg-016-shoulder-rework, Athena review, round 2 (commit 7dc299c)

## Headline

1. **The negative survives.** No claim of a layout with a chest motor out of the ribs and every path worked out; I found none either.
2. **The baseline is failed unfairly (C5).** Its pitch drum is frozen at the mu 0.10 optimum and then charged mu 0.20 friction. With the ratio free in range, as every open-cable row is screened, the same AK10-9 passes at the bound: u 0.877 at N 2.23, not 1.111.
3. **The 69 mm motor is not an arm-spec lever on roll (C24).** It passes roll at today's demand at whole-path efficiency 0.90 (u 0.99, ratio 4.37) and fits the pocket with today's ribs (+0.7 mm). So "one roll motor outside the ribs" hangs on an unmeasured efficiency and on the fall (8 mm travel), and was never put on the card.
4. **The distances to closure are wrong for both screws (C15, C31).** Collarbone: a 12.5 mm pulley gives 90.9 mm, not 124.2. Upper arm: the package's own coaxial room is 101 mm, so the miss is at least 127 mm, not 35 to 65.
5. **Yaw's only route runs a 24 V motor at 48 V (C27).** That crosses the frozen item "no motor rating beyond its data sheet", for the baseline and every layout, and the package does not say so.

## What I ran

- Reran `p1_numbers.py`, `scorecard.py`, `layout.py`, `smaller_pitch.py`, `ball_socket.py` on a copy, with the `requirements.txt` pins and a fresh grid cache. All five JSON outputs match the package's (no difference above 0.1 %). Figure scripts not rerun.
- My own checks used the package's `geom.py`, `scorecard.py`, `layout.py` and the repo load screen. Temporary scripts and environment removed afterwards.
- No circular validation found.

## Checks behind the verdicts

**Baseline pitch (C5).** `card_A1` screens at `N, N` from `jnt.shoulder.json#/summary` (1.761, drum 16.436 mm, memo 86's mu 0.10 optimum) with the drive's bound eta 0.365. AK10-9, eta 0.365, ratio free 0.6 to 2.31: passes, u 0.877 at N 2.23, N_pass 1.96 to 2.31. Drum 14.246 (memo 86's own mu 0.20 drum): u 0.963, pass. Memo 86 reports 0.6624 / 0.8092, pass at both. The 1.111 is a property of one frozen drum. Every cable layout gets `ratio_grid(n_lo, n_hi)`. Whether the 2.23 drum places in the chest was not checked. Roll rows stand.

**AKE60-8 roll (C24).** u against whole-path efficiency at ratio 4.37: 0.95: 0.938 pass; 0.90: 0.990 pass; 0.866: 1.029; 0.837: 1.064; 0.795: 1.121; 0.70: 1.273. "About 89 % of today's at best" holds only at the assumed 0.795, which is not a best case. The package's `p1_numbers.json` already passes it (ratio 4.11 to 4.41). Fit: +0.66 mm at column radius 22, 27 and 32; -0.37 mm at the body-mesh joint centre. All these margins are inside the 2 mm lattice.

**AKE60-8 pitch (C26).** "Carries 1 kg at 180 deg/s on two stages" is u 0.907 at eta 0.9025; u 1.023 at 0.80 and 1.169 at 0.70. The claims file's header says every open-cable row is repeated at 0.70; C26's and C24's are not.

**Collarbone screw (C15).** Same formula, motors and screen, pulley radius 12.5 to 22 mm (12.5 is the package's rope bend bound). Shortest passing without brake: RO60 lite at 12.5 mm, 90.9 mm long, 74.5 mm tube (u 0.59 to 0.74). Same RI50 and 58 mm tube: 102.9 mm (u 0.82). With brake: RO50 90.4 mm, 65.7 tube. All still exceed 77.5 mm, so "drop" survives, by 13 to 25 mm, not 46.7. Nut force is 1.76 times higher at 12.5 mm and no screw rating is screened, here or in the package. `scorecard.json` also has the 124.2 mm tube 9.8 mm into the spine column, which no claim states.

**Upper-arm screw (C17, C31).** Coaxial room 101 mm (`by_arm_diameter`, `yaw_room.json`), starting 44 mm below the joint. In series 328 to 358 mm; without the elbow drive 228 mm. "35 to 65 mm too long" subtracts the whole joint-to-elbow distance, 293.4 mm, as if all of it were usable. The miss is 227 to 257 mm, or 127 mm without the elbow.

**Roll idler (C16).** The package tries one station, 4.5 mm past the pole. I swept -10 to 50 mm along u1: at 30 to 50 mm the 12.5 mm wheel clears the sweep by +0.5 to +1.1 mm (under the 3 mm path clearance). The strand to it would still run through the axis segment 32.2 to 50.2 mm that C3 puts inside the column. Conclusion holds. The lateral pole is outside the thorax skin field.

**Pocket (C10, C12, C31).** Relief 11, 12, 13, 14 mm: AKE80-8 -0.71, -0.29, +0.26, +0.63. "About 13" holds. A joint pitch-and-roll search (up to 6 pitch places per axis) gives roll -16.3 at 15 mm and -2.3 at 30 mm (package, greedy: -16.1, -5.0). "Does not fit" holds, barely at 30.

**Lead layout (C20).** Resampled at 1 mm against the exact fields: pitch wall margin -0.22 mm (package +0.1), roll +1.9, fall reservation +22 / +19, midline +7 / +36. Within the stated resolution. The claim already says "does not clearly miss".

**Yaw (C27).** `inputs/yaw_concepts.yaml#/voltage_variants`: "the RI30 is rated at 24 V ... CubeMars has not stated 48 V operation". The catalog entry's only rating row is 24 V. Memo 86: "only the RI30 (48 V) + GP 32 HP 51:1 takes a brake", and the CubeMars yaw route is still gated on that question. adr-0025's 2026-12-03 (1) entry: no yaw concept passed at the sourced basis (before adr-0046).

**Fall on the motor and joint (C29).** 1.25 x 540 / (0.6 x stroke) reproduces 182, 74 (and 148 kN at 8 mm). It is the design cap of a crushing member with its 0.6 efficiency, not the load a hard motor and the joint see. No joint, bearing or motor load is computed, and no required crush room is derived, which is what Joe's idea 1 asks for. Catalog bearing loads are null for both motors, so "no rating" holds.

## Against the ticket's text

- **Frozen:** yaw at 48 V (above). Accepted records, skin and joint limits are unchanged.
- **Yaw path:** named, not computed. No layout can meet "every path worked out" or "published motor ratings" on it.
- **"As many as possible":** a roll-only move to the pocket with a smaller unit was not scored.
- **Disproven, "how far each misses and the smallest change that would close it":** wrong for both screws (C15, C31).
- **+10 / +20 mm line:** now given (C23).

## Checks that would settle the open points

- Card A1 S3 with the drum free, then the placement at that drum.
- A card for AKE60-8 roll in the pocket: idler geometry, a sourced or bench efficiency, fall travel.
- The screw ledger over pulley radius, with screw load ratings.
- A yaw row on published ratings only.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | rerun: 44.8 mm radius, 22.1 mm from the joint centre, ball reaches 6.2 mm past; second pocket declared unsearched |
| C2 | upheld | rerun: 45.0 mm; 1.25 x 540 / (0.6 x 0.04275) = 26.3 kN; with the [design] 2 mm rib gap |
| C3 | upheld | rerun: 25.98 deg both ends, 32.2 to 50.2 mm, 20.8 %, 37.2 and 59.9 deg |
| C4 | upheld | rerun: 0.794 / 0.860 l, 1690 / 2340 g; memo 148's figure is declared unchecked and stays untested |
| C5 | refuted | pitch "fails at the bound" only with the drum frozen at the mu 0.10 optimum; ratio free: u 0.877 pass; memo 86's own mu 0.20 drum: 0.963 pass |
| C6 | upheld | both capstans address r_max 28.94 in the drive map; pitch is one pull cable with open/closed undecided |
| C7 | upheld | rerun: u 0.853, 0.871, 1.029; efficiencies assumed |
| C8 | upheld | rerun: 1.104, 0.972, 0.722, 0.769, 0.751; load screen only |
| C9 | upheld | 0.380 l and 1140 g against 0.794 to 0.860 l and 1690 to 2340 g; motors only |
| C10 | upheld | rerun: -6.2, -14.5, -28.4 to -35.1 mm, AK10-9 no place |
| C11 | upheld | rerun 0.0 mm; it is a rest overlap at the one best-margin place, as the claim says |
| C12 | upheld | rerun numbers match; joint search still misses roll (-16.3, -2.3 mm) |
| C13 | upheld | rerun: 6.0 and 17.5 mm; straight travel only |
| C14 | upheld | rerun: 0.99 / 0.51 mm, 16.5 deg, 1.7 mm; zero differential is by symmetry; take-up not designed |
| C15 | refuted | "smallest ... 124.2 mm, 46.7 too long" is false: a 12.5 mm pulley gives 90.9 mm (RO60) or 102.9 mm (RI50, same tube); still over 77.5, so drop survives |
| C16 | upheld | rerun -10.1 mm, 0 of 24; other stations clear the wheel by at most 1.1 mm and the strand still crosses C3's column |
| C17 | weakened | length blocks; the diameter argument is for the 124.2 mm unit only, a 102.9 mm unit is under the 106 mm coaxial room at +20 |
| C18 | upheld | rerun identical: 5.9 / 11.4 / 12.5 % plain, 57 / 84 / 86 % winding; a search, stated as such |
| C19 | upheld | rerun: 86.5, 87.4, 88.3 %; 127 to 159 mm; 2802 W flagged as not comparable |
| C20 | upheld | rerun; twin 16.6 / 74.0 mm; pitch wall margin is -0.22 mm at 1 mm sampling, inside the stated 2 mm resolution |
| C21 | upheld | rerun: lengths, clearances and end-distance changes match; correctly states no path exists |
| C22 | weakened | the negative stands; its screw misses (46.7, 35 to 65 mm) are wrong and a roll-only pocket option was never scored |
| C23 | upheld | rerun matches all rows; pocket row is for the AKE80-8 only |
| C24 | refuted | AKE60-8 roll passes today's demand at eta 0.90 (u 0.99); "89 % at best" is the 0.795 assumption; the pitch 1.485 and +0.7 mm parts hold |
| C25 | upheld | rerun: -8.2 mm, 52.0 mm; scoped to the AKE80-8 pocket (the AKE60-8's +0.7 becomes -0.37) |
| C26 | weakened | numbers reproduce; the 1 kg pass needs eta above about 0.80 (u 1.023 at 0.80, 1.169 at 0.70), sensitivity row omitted |
| C27 | weakened | unit identified, but it passes only at 48 V on a motor rated 24 V, a crossed frozen item, not stated |
| C28 | upheld | rerun: 4 of 24, 13.6 deg |
| C29 | weakened | arithmetic holds; it is a crush-member design cap, not what the motor and joint take; required crush room not derived |
| C30 | weakened | at today's ribs the pocket is blocked by size and torque, not fall "more than size"; screw drop rests on a wrong length; lead pitch still fails at eta 0.70 |
| C31 | refuted | upper-arm miss is at least 127 mm, not 35 to 65; the screw's "closing changes" leave it 11.4 mm into the sweep and 9.8 mm into the spine column |
