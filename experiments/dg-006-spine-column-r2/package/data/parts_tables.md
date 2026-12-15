# dg-006 parts and mass tables (ticket D7)

Written by `package/scripts/parts.py` (no hand editing). Rules in the script's docstring; every constant has a source or a [design] tag in parts.json.

## Family totals (twist mechanism and K's outside conduit excluded)

| Family | Column variant | Mass kg | Parts | Kinds | Custom parts | Custom by process | Priced bought cost | Bought rows without a price |
|---|---|---|---|---|---|---|---|---|
| D_keyed | D_keyed matched, keyed faces, largest area | 0.827 | 335 | 38 | 107 | assembled 27, cast 54, printed 26 | 0 | 10 of 10 |
| D_keyed_aluminium_rings | D_keyed matched, keyed faces, largest area | 0.858 | 335 | 38 | 107 | assembled 27, cast 54, milled aluminium 18, printed 8 | 0 | 10 of 10 |
| B | B matched | 1.540 | 209 | 30 | 89 | assembled 27, cast 54, printed 8 | 0 | 11 of 11 |
| K | K crown (round 1 K2b, insert 2 mm forward) | 1.253 | 252 | 32 | 99 | assembled 27, cast 45, milled 17-4 + heat treat 18, printed 9 | 0 | 11 of 11 |
| D_keyed_core | leadcheck.json carried D_keyed_core | 0.895 | 343 | 39 | 107 | assembled 27, cast 54, milled aluminium 18, printed 8 | 0 | 11 of 11 |
| B_custom_core | leadcheck.json carried B_custom_core | 0.858 | 208 | 54 | 125 | assembled 27, cast 54, milled POM 9, milled aluminium 27, printed 8 | 0 | 8 of 8 |

Round 1 K2b (C25): 175 parts, 29 kinds, 0.85 kg, including the twist shaft (3 parts, 2 kinds), a spring loop and a 150 g allowance.

| Family | Parts vs R1 | Kinds vs R1 | Mass vs R1 kg | With Cardan shaft: parts | kinds | mass kg |
|---|---|---|---|---|---|---|
| D_keyed | +160 | +9 | -0.023 | +163 | +11 | +0.123 |
| D_keyed_aluminium_rings | +160 | +9 | +0.007 | +163 | +11 | +0.153 |
| B | +34 | +1 | +0.690 | +37 | +3 | +0.835 |
| K | +77 | +3 | +0.403 | +80 | +5 | +0.548 |
| D_keyed_core | +168 | +10 | +0.045 | +171 | +12 | +0.190 |
| B_custom_core | +33 | +25 | +0.008 | +36 | +27 | +0.153 |

## D_keyed (D_keyed matched, keyed faces, largest area)

Cables per group: back 2 x 4 mm (targets.json r2.cables); front 2 x 4 mm (targets.json r2.cables); side 1 x 4 mm (targets.json r2.cables)

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 38.98 | 311.8 | made | printed | - | mean of 8; less a 14 mm bore over the body height |
| tendon back, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon front, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon side (left + right), 4 mm 7x19 | 2 | 1 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| threaded tension adjuster (swage stud) | 6 | 1 | 8.00 | 48.0 | bought | bought | - |  |
| adjuster locknut | 6 | 1 | 2.00 | 12.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 48 | 1 | 0.71 | 34.1 | bought | bought (cut to length) | - | 6 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| cast urethane disc | 9 | 9 | 11.70 | 105.3 | made | cast | - | per level: T9/10 95A 11.9 mm, T10/11 95A 12.5 mm, T11/12 95A 12.9 mm, T12/L1 95A 13.5 mm, L1/2 95A 18.7 mm, L2/3 80A 14.3 mm, L3/4 80A 18.5 mm, L4/5 80A 20.5 mm, L5/S1 80A 23.2 mm |
| disc end ring (printed PETG) with cast-in keys | 18 | 9 | 1.44 | 25.9 | made | printed | - | one design per level, used top and bottom [design] |
| M3 ring screw | 72 | 1 | 0.60 | 43.2 | bought | bought | - |  |
| M3 heat-set insert | 72 | 1 | 0.40 | 28.8 | bought | bought | - |  |
| centre liner tube for the sheaf (PTFE) | 9 | 1 | 2.10 | 18.9 | bought | bought (cut to length) | - |  |

## D_keyed_aluminium_rings (D_keyed matched, keyed faces, largest area)

Cables per group: back 2 x 4 mm (targets.json r2.cables); front 2 x 4 mm (targets.json r2.cables); side 1 x 4 mm (targets.json r2.cables)

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 38.98 | 311.8 | made | printed | - | mean of 8; less a 14 mm bore over the body height |
| tendon back, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon front, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon side (left + right), 4 mm 7x19 | 2 | 1 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| threaded tension adjuster (swage stud) | 6 | 1 | 8.00 | 48.0 | bought | bought | - |  |
| adjuster locknut | 6 | 1 | 2.00 | 12.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 48 | 1 | 0.71 | 34.1 | bought | bought (cut to length) | - | 6 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| cast urethane disc | 9 | 9 | 11.70 | 105.3 | made | cast | - | per level: T9/10 95A 11.9 mm, T10/11 95A 12.5 mm, T11/12 95A 12.9 mm, T12/L1 95A 13.5 mm, L1/2 95A 18.7 mm, L2/3 80A 14.3 mm, L3/4 80A 18.5 mm, L4/5 80A 20.5 mm, L5/S1 80A 23.2 mm |
| disc end ring (milled 2 mm aluminium) with cast-in keys | 18 | 9 | 3.11 | 56.0 | made | milled aluminium | - | one design per level, used top and bottom [design] |
| M3 ring screw | 72 | 1 | 0.60 | 43.2 | bought | bought | - |  |
| M3 heat-set insert | 72 | 1 | 0.40 | 28.8 | bought | bought | - |  |
| centre liner tube for the sheaf (PTFE) | 9 | 1 | 2.10 | 18.9 | bought | bought (cut to length) | - |  |

## B (B matched)

Cables per group: back 2 x 4 mm (targets.json r2.cables); front 2 x 4 mm (targets.json r2.cables); side 1 x 4 mm (targets.json r2.cables). Pivot: INA GE12-AW (default (column.json names no catalogue pivot)).

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 31.98 | 255.8 | made | printed | - | mean of 8; less a 14 mm bore over the body height; less the pivot pockets (35 mm wide, pivot height 13 mm less the disc space, half to each vertebra) [design] |
| tendon back, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon front, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon side (left + right), 4 mm 7x19 | 2 | 1 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| threaded tension adjuster (swage stud) | 6 | 1 | 8.00 | 48.0 | bought | bought | - |  |
| adjuster locknut | 6 | 1 | 2.00 | 12.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 48 | 1 | 0.71 | 34.1 | bought | bought (cut to length) | - | 6 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| bored spherical pivot INA GE12-AW | 9 | 1 | 72.00 | 648.0 | bought | bought | - |  |
| hardened washer (each side of the pivot) | 18 | 1 | 13.09 | 235.7 | bought | bought | - |  |
| hollow stud / tube | 9 | 1 | 6.20 | 55.8 | bought | bought (cut tube) | - | bore 10 mm: the sheaf passage through the pivot shrinks below the 12 mm reference |
| retaining ring DIN 471 | 9 | 1 | 0.50 | 4.5 | bought | bought | - |  |
| cast urethane ring | 9 | 9 | 5.14 | 46.3 | made | cast | - |  |

## K (K crown (round 1 K2b, insert 2 mm forward))

Cables per group: back 3 x 4 mm (column.json sizing passing_option (back)); front 3 x 4 mm (column.json sizing passing_option (front)); side 3 x 4 mm (column.json sizing passing_option (left)). Spring loop: none (the tendons supply the squeeze).

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 43.94 | 351.5 | made | printed | - | mean of 8; solid |
| tendon back, 4 mm 7x19 | 3 | 0 | 20.95 | 62.8 | bought | bought (cut to length) | - | 343.4 mm each; column.json sizing passing_option (back) |
| tendon front, 4 mm 7x19 | 3 | 0 | 20.95 | 62.8 | bought | bought (cut to length) | - | 343.4 mm each; column.json sizing passing_option (front) |
| tendon side (left + right), 4 mm 7x19 | 6 | 1 | 20.95 | 125.7 | bought | bought (cut to length) | - | 343.4 mm each; column.json sizing passing_option (left) |
| threaded tension adjuster (swage stud) | 12 | 1 | 8.00 | 96.0 | bought | bought | - |  |
| adjuster locknut | 12 | 1 | 2.00 | 24.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 96 | 1 | 0.71 | 68.1 | bought | bought (cut to length) | - | 12 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| crown insert (17-4 PH, H900) | 9 | 9 | 18.97 | 170.7 | made | milled 17-4 + heat treat | - | one crown shape per level (round 1) |
| plate insert with 24 mm flange (17-4 PH, H900) | 9 | 1 | 18.97 | 170.7 | made | milled 17-4 + heat treat | - |  |
| loose grease cover | 9 | 1 | 2.00 | 18.0 | bought | bought | - | one boot stock [design] |
| take-up idler pulley | 1 | 1 | 12.00 | 12.0 | bought | bought | - |  |
| take-up spring | 1 | 1 | 6.00 | 6.0 | bought | bought | - |  |
| take-up axle screw | 1 | 1 | 3.00 | 3.0 | bought | bought | - |  |
| take-up bracket (printed) | 1 | 1 | 8.00 | 8.0 | made | printed | - |  |

## D_keyed_core (leadcheck.json carried D_keyed_core)

Cables per group: back 2 x 4 mm (targets.json r2.cables); front 2 x 4 mm (targets.json r2.cables); side 1 x 4 mm (targets.json r2.cables)

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 37.46 | 299.7 | made | printed | - | mean of 8; less a 16 mm bore over the body height; bore = the aluminium tube's outside diameter |
| tendon back, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon front, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon side (left + right), 4 mm 7x19 | 2 | 1 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| threaded tension adjuster (swage stud) | 6 | 1 | 8.00 | 48.0 | bought | bought | - |  |
| adjuster locknut | 6 | 1 | 2.00 | 12.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 48 | 1 | 0.71 | 34.1 | bought | bought (cut to length) | - | 6 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| cast urethane disc | 9 | 9 | 11.51 | 103.6 | made | cast | - | per level: T9/10 95A 17.9 mm, T10/11 95A 18.5 mm, T11/12 95A 18.9 mm, T12/L1 95A 19.5 mm, L1/2 80A 18.7 mm, L2/3 80A 18.3 mm, L3/4 80A 18.5 mm, L4/5 80A 20.5 mm, L5/S1 80A 23.2 mm |
| M3 ring screw | 72 | 1 | 0.60 | 43.2 | bought | bought | - |  |
| M3 heat-set insert | 72 | 1 | 0.40 | 28.8 | bought | bought | - |  |
| centre liner tube for the sheaf (PTFE) | 9 | 1 | 2.42 | 21.8 | bought | bought (cut to length) | - |  |
| aluminium centre tube 16 x 13 mm 6061 | 8 | 1 | 3.70 | 29.6 | bought | bought (cut to length) | - | one per printed vertebra; lengths per vertebra in leadcheck.json core_tubes |
| aluminium end plate = keyed disc ring (3 mm 6061, milled, keys milled in) | 18 | 9 | 4.16 | 74.9 | made | milled aluminium | - | one design per level, used top and bottom [design]; replaces the printed or aluminium rings |

## B_custom_core (leadcheck.json carried B_custom_core)

Cables per group: back 2 x 4 mm (targets.json r2.cables); front 2 x 4 mm (targets.json r2.cables); side 1 x 4 mm (targets.json r2.cables). Pivot: custom dome and POM cup r_p 12 mm (leadcheck.json job5).

| Part | Count | Kinds | Unit g | Mass g | Made/bought | Process | Unit price | Note |
|---|---|---|---|---|---|---|---|---|
| printed vertebrae T10..L5 | 8 | 8 | 37.46 | 299.7 | made | printed | - | mean of 8; less a 16 mm bore over the body height; bore = the aluminium tube's outside diameter; dome and cup sit in the disc space and the end-plate recesses |
| tendon back, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon front, 4 mm 7x19 | 2 | 0 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| tendon side (left + right), 4 mm 7x19 | 2 | 1 | 20.95 | 41.9 | bought | bought (cut to length) | - | 343.4 mm each; targets.json r2.cables |
| threaded tension adjuster (swage stud) | 6 | 1 | 8.00 | 48.0 | bought | bought | - |  |
| adjuster locknut | 6 | 1 | 2.00 | 12.0 | bought | bought | - |  |
| cable tube liner (PTFE) | 48 | 1 | 0.71 | 34.1 | bought | bought (cut to length) | - | 6 per vertebra |
| flexion strap | 9 | 1 | 1.50 | 13.5 | made | assembled | - |  |
| side strap | 18 | 1 | 1.50 | 27.0 | made | assembled | - |  |
| spinous stop screw | 9 | 1 | 2.00 | 18.0 | bought | bought | - |  |
| spinous stop pad (cast urethane) | 9 | 1 | 0.50 | 4.5 | made | cast | - |  |
| facet pad (cast urethane) | 36 | 1 | 0.30 | 10.8 | made | cast | - |  |
| cast urethane ring | 9 | 9 | 5.14 | 46.3 | made | cast | - |  |
| aluminium centre tube 16 x 13 mm 6061 | 8 | 1 | 3.70 | 29.6 | bought | bought (cut to length) | - | one per printed vertebra; lengths per vertebra in leadcheck.json core_tubes |
| aluminium end plate (3 mm 6061, milled) | 18 | 9 | 5.94 | 107.0 | made | milled aluminium | - | one outline per level [design] |
| aluminium dome on the upper plate (r_p 12 mm, bored 14) | 9 | 9 | 3.85 | 34.6 | made | milled aluminium | - | milled with its plate or screwed to it [design]; counted as its own part |
| POM cup on the lower plate (r_p 12 mm) | 9 | 9 | 5.23 | 47.1 | made | milled POM | - |  |

## Add-ons (not in the family totals)

| Add-on | Mass g | Parts | Kinds | Priced bought cost | Bought rows without a price | Rows |
|---|---|---|---|---|---|---|
| cardan_shaft_set | 145.2 | 3 | 2 | USD 324.00 | 1 of 2 | U-joint Ruland US10; telescoping shaft with slider |
| single_twist_joint_set | 73.7 | 8 | 3 | GBP 8.62 | 1 of 2 | needle thrust cage INA AXK2542; thrust washer INA AS2542; bearing retainer (milled aluminium) |
| flexible_shaft | 40.0 | 1 | 1 | 0 | 1 of 1 | flexible shaft |
| base_yaw_bearing | 198.5 | 1 | 1 | 0 | 1 of 1 | McMaster 2010N12 face-mount crossed-roller bearing |
| K_wiring_conduit_outside_spine | 9.0 | 1 | 1 | 0 | 1 of 1 | 16 mm conduit, 300 mm (volume moved into the thorax 60.3 cm3) |

## Notes

- prices are per currency, never converted (no sourced rate); a row with no sourced price is counted in bought_rows_without_price
- cable rows carry kinds 0 except the last, which carries one kind per cable diameter (one stock cut to length)
- mass of printed parts at 100 % infill [design]; levels.json meshes are not closed (boundary edges), so bone volumes are approximate

