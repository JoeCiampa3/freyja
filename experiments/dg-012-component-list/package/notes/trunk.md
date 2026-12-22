# Trunk helper notes (chest, belly, pelvis, spine drives, driver boards)

## Findings

1. **The battery choice and the driver boards do not agree.** A full 13S pack is 54.6 V. CubeMars's own board for the AKE90-8 takes 18 to 52 V, and so does the second CubeMars manual read (AK60-6 V3 class); both are named "12S". The moteus x1 and n1 stop at 54 V, the ODrive S1 at 50.5 V, the X242 computer carrier at 48 V. Boards that do take 13S and can carry the big motors: ODrive Pro (58 V, 100 A peak, USD 229) and Flipsky 6.7 Pro (60 V; the maker itself calls only 4S to 12S safe). maxon's EPOS4 60/20 has headroom (72 V absolute) but peaks at 40 A. The built-in boards of AK60-39, AK80-64, AK10-9 and AKH70 were not read, but are the same family. **Lever, not in `docs/levers.md`: a 12S pack** (50.4 V full) brings the CubeMars, moteus and S1 boards inside their limits (the S1 by only 0.1 V, the X242 carrier still not), and removes 3 cells of 39 (702 to 648 Wh at 3P). Cost: 7.7 % less bus voltage, so less top speed, and every catalog margin at 48 V would need redoing.
2. **The forward-back motor gap is not 222 against 253.** That compares a peak rating with a torque that already has the 1.5 factor in it. By adr-0009: the tail row (178 N m, factor 1.0, against 222) passes at 0.84. What fails is the repeated load against the continuous rating, because no repeated-peak rating exists: 253 against 74 N m, u = 3.43, and the 125 N m hold (thermal 2.11). Two AKH70-48 on the shaft: 1.72. Three: 1.15. No catalog unit passes direct on this shaft, up to three.
3. **With one further stage or a gear, every spine axis passes.** Of 33 catalog units with 48 V data (1 to 3 on a shaft, 147 combinations an axis), 55 pass forward-back, 85 side, 113 twist.

| Option | Worst u | Set, l | Set, kg | Motor play at the shaft, arcmin (budget) |
|---|---|---|---|---|
| FE a: RO100 lite kit + CSG-32-100 strain wave gear on the shaft | 0.76 | 1.82 | 4.49 | none (2.2) |
| FE b: one AKE90-8 + 5.2:1 cable stage | 0.94 | 1.47 | 3.19 | 1.7 |
| FE c: two AKE90-8 + 2.6:1 cable stage | 0.93 | 1.52 | 4.09 | 3.5, over |
| Side a: RO100 lite + CSG-25-100 | 0.30 | 1.28 | 2.69 | none (1.9) |
| Side b: AK80-64 + 4.2:1 cable | 0.96 | 0.97 | 1.67 | 2.6, over |
| Side c: AKE90-8 + 5:1 cable | 0.68 | 1.13 | 2.63 | 1.8 |
| Twist a: AK60-39 V3 + 2.8:1 cable from the chest | 0.95 | 0.52 | 1.05 | 5.4 (12) |
| Twist b: AK80-64 + 2:1 | 0.66 | 0.70 | 1.22 | 5.4 |
| Twist c: AKE90-8 + 1.25:1 | 0.92 | 0.73 | 2.03 | 7.2 |

   Harmonia's stand-in is 0.52 l and 1.4 kg an axis, with no driver, mount or stage. The two strain wave sets count the kit's volume twice (0.26 l each).
   The play column is the gearbox alone; cable stretch and stage play come on top. Memo 137's budget is a proposal (its decision 1), so it is reported, not used to fail an option.
4. **FE option b passes on paper only.** Its wheel is 212 mm across (side c: 204 mm). I did not check it against the pelvis; I expect it not to fit. Its 40 mm drum is D/d 12.6 on the 3.18 mm cable, where memo 137 C27 reads 5,600 to 13,900 bends of life. The same life warning holds for FE c and side b and c. The strain wave options have no such cable, and let the side shaft sit where its tendons turn 10.6 degrees, not 62.
5. **Power distribution is about three times Harmonia's figure.** Contactor, e-stop relay, fuses, 48 to 24 V converter and brake resistor add to 1.26 l and 1.07 kg against 0.4 l and 0.5 kg, half of it the converter as sold (0.66 l). With a board-mount converter it is about 0.76 l (estimate). The belly had 2.9 mm of slack with 0.4 l.
6. **The 700 Wh battery is 1.9 l, not 1.6** (3.27 kg against 3.3). With 1 mm webs, 5 mm at the cell ends and a 3 mm wall it is a 119 x 186 x 86 mm block, or 96 x 119 x 166. Harmonia's one-layer shape (190 x 111 x 75.8 mm) leaves 5.7 mm for the cells' end strips, insulation and both walls together.

## Factors: how I read memo 137

- "Rated" = the load x 1.5, solved at worst-case pivot friction (mu 0.22). The 1.5 is adr-0009 D4's balance envelope factor (memo 137 `constants.json`, `load_factor`). It is already inside.
- "Everyday" = the same load, unfactored, at expected friction (mu 0.15): 166.8 / 108.8 N m, twist 25.5 (its sizing set).
- `margins.py` multiplies by 1.5 itself. So I feed it rated / 1.5 (168.5 / 119.2 / 30.2 N m): the envelope and peak rows then see exactly 253 / 179 / 45.4, once.
- Unfactored at worst-case friction is 178.5 and 135.9 N m, more than rated / 1.5, because the preload's friction does not scale with the load. It enters the tail row only.
- Recurring: the bends, holds and walking holds (record 0049 D2: bending is recurring). Rare: my worst-friction case only.
- Thermal: a hold is a continuous case (0049 D2), so its RMS is its value: 125.2 (leaning 90 degrees, 1 kg a hand), 66.9 (side), 30.2 (twist corner). Walking has peaks only (86 / 31 / about 8); no RMS is in the repo, and it is below the hold. Memo 137's 9.9 N m twist walking maximum is under the same hold.
- Twist is rated on a combined corner that record 0049 calls a check only. On its own sizing number (25.5) the demand is 16 % lower.
- Speed: 2.23 rad/s goes with the brisk empty bend, not the payload bend that sets the torque. I rebuilt both moves (minimum jerk, moments between the record's holds). Check: peak power 264 W against memo 137's 276 W, side 73 against 74. The friction line through memo 137's solved rows misses by up to 5.7 N m forward-back and 7.1 side, and the side rows were scaled up by 1.14 to land on the rating.

## Strain wave options: two doubts

- Reading of the freeze. adr-0046 lets a gearless kit use its peak as repeated peak. If a kit behind a gear counts as a geared unit (T_rep = T_cont), forward-back lands at u = 1.01 (1 % over) and side at 0.66, wave generator inertia included (`data/derived/trunk_strict.json`).
- Efficiency 0.70 is my estimate; the maker prints graphs. At 0.60: 0.89, or 1.15 on the strict reading.
- Gear torques are the maker's published ratings: repeated peak 433 and 204 N m against 253 and 179 (0.58, 0.88); average 281 and 140 against 1.25 x hold (0.56, 0.60). Length is from memory, and no single-unit price or seller was read, so both options are marked obtainable: unknown.

## Run time

No power budget exists in the repo (searched `docs/`, `decisions/`, `sim/`, `bodyplan/`; memo 125 lists the "power budget" node as held). The three powers are my assumptions; 90 % of the charge used.

| Pack | Cells | Mass, kg | One layer, l | 150 W | 250 W | 400 W |
|---|---|---|---|---|---|---|
| 468 Wh (2P) | 26 | 2.18 | 1.36 | 2.8 h | 1.7 h | 1.1 h |
| 702 Wh (3P) | 39 | 3.27 | 1.91 | 4.2 h | 2.5 h | 1.6 h |
| 936 Wh (4P) | 52 | 4.36 | 2.55 | 5.6 h | 3.4 h | 2.1 h |

The computer alone may draw 40 to 130 W of that.

## What Harmonia does not carry today

Without the hip, shoulder and neck rows, which the other two helpers own.

| | Chest | Belly | Pelvis |
|---|---|---|---|
| Not carried at all | 0.02 l, 0.03 kg (encoders, reader) | 0.21 l, 0.28 kg (battery board, bus capacitors) | 0.24 l, 0.93 kg (encoders, tendon guides, shaft hubs) |
| Carried as a lump, now itemised | 0.16 l, 0.18 kg (hubs, IMU, twist sector) | 1.31 l, 1.28 kg (power distribution, tendons) against 0.4 l, 0.5 kg | 0.57 l, 1.58 kg (spine shafts, sectors, bearings, hub, IMU) against 0.55 l, 0.55 kg |
| Harness against Harmonia | 0.31 against 0.15 l | 0.16 against 0.10 | 0.17 against 0.05 |
| Drives | twist set 0.52 to 0.73 l | none | both bend sets 2.4 to 3.1 l, 4.9 to 7.2 kg, against two stand-ins of 1.04 l, 2.8 kg |

Pelvis: Harmonia's 0.5 l and 0.5 kg spine-drivetrain lump holds the volume of the shaft hardware but a third of its mass. The pelvis was already 6.4 mm short with three bare stand-ins; these sets are two to three times their volume.

## Blockers and open answers

- **E-stop architecture** (rm.v1-power-architecture): what the relay cuts. Bus current: 1 kW steady, 3 kW peak is my assumption; a 50 A contactor covers 2.3 kW continuous.
- **Fall force cap** (adr-0044 D2) holds the chest, back, buttock and hip pads at "estimated".
- **Catch-rig mount**: memo 136 says Joe called the rig an external harness on 12 December, yet the allowance is still 0.05 l. One word closes it.
- **Bus type**: CAN FD (ODrive Pro) or classic CAN (CubeMars, maxon).
- **Stacked kits on one board**: unknown. Rows should count one board a kit.
- **Lumbosacral encoders**: memo 139 counts three for one joint; the column has nine levels.
- Heights and masses of the T5000 module and the X242 are on neither page read. No BMS was chosen.

## Levers not in `docs/levers.md`

12S pack (finding 1). Computer capped at 70 W: cooling 0.53 to 0.36 l. Board-mount converter: 0.66 to 0.15 l (estimate). Drive play budget at the bend shafts: opens the light geared options (memo 137 names it too). Payload bend as a rare case instead of recurring (0049 D2) would move it to the tail row, which one AKH70-48 already passes.

## Not done, and doubts about my own work

- No option was placed in the pelvis or chest.
- The two shaft bearing sizes that carry a stage's pull (6305 and 6205 envelopes) are from general knowledge; no maker rating was read. Two 6906 pass forward-back (5.0 against 4.8 kN) only with the drive on the shaft, and miss side by 6 %.
- Cable factors in the stage rows leave the preload out.
- Harness, hubs, fuses, relay, resistor, capacitor and mounts are estimates. The harness count assumes run lengths and 45 % fill.
- `frame` is settled for volume, not for its 2.5 kg.
- The contactor's outline came from unlabelled drawing figures, and 100 g looks light for that box.
- I used all 25 fetches, so the BMS, the brake resistor and the fuses have no source.
- Shared scripts: no bug found. `margins.py` does not score a reducer as its own element (adr-0009 D2d); `trunk_spine_screen.py` does it for the strain wave units.
- The scorer adds both housing and kit for the frameless options, hence the double count above.

Rerun order: `trunk_spine_loads.py`, `trunk_spine_screen.py` (about 4 minutes), `trunk_sizes.py`, `trunk_rows.py`, `trunk_strict.py`, `score.py`.
