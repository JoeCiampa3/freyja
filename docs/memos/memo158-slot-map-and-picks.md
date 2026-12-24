# Memo 158: which motor fits where, and a way to work with provisional choices

STATE: base fead9131c7f0 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4961/5050 | dirty no

**Review: light.** Reading time about five minutes. One small thing to decide.

## Decision summary

- **Harmonia now has working picks.** A pick is a choice we work with for now: what it is, why, and what would reopen it. It is not a decision. It hides nothing for good and never removes a body plan. To undo one, change one word in a file.
- **The first pick is yours: the spine's side-bend drive stays out of the pelvis.** 48 of the 144 body plans carry it.
- **Today that pick moves the problem more than it solves it.** The pelvis gets 3.9 mm easier (16.1 mm short, was 20.0), but the drive then sits in the chest, which gets 24.5 mm harder (39.7 mm short, was 15.2). It pays off only if the shoulder motors leave room up there, or if the drive becomes much smaller.
- **Your slower bow is on the same page, as a working assumption:** 1.5 s with empty hands, not 1 s. The next pelvis study will use it. No recorded load has changed.
- **Harmonia now has the slot map.** It shows, for 14 motors in 12 rooms, how much room each has alone and which way its shaft can point.
- **Today's side-bend motor fits nowhere in the trunk**, even alone: it misses by 8.2 mm in the chest, 19.6 in the belly and 6.1 in the pelvis and belly together. So getting it out of the pelvis also needs a flatter motor.
- **Flat motors do fit.** The AKE80-8 (87 mm across, 32 mm thick) has 7 to 13 mm to spare in the chest, belly and pelvis. Whether a flat motor is strong enough for side bend is not checked here.
- **One gap in Harmonia turned up.** It holds the lower spine still inside the pelvis. Letting it bend costs a motor there about 0.5 to 5 mm.

![Where each motor has room](memo158-assets/slot-map.png)

**Decision for you** (answered on 2026-12-24)

1. *Keep the side-bend pick switched on?* Recommended: yes. The shoulder study (memo 156) and a flatter side-bend drive are what will prove it right or wrong. If the chest still has no room after both, reopen it.
   **Your answer: yes, keep it on.** You know it is worse on paper. It is part of a wider plan to get the shoulder motors out of the ribcage, at least pitch and ideally roll too, so that side bend can have the room. There is no layout for that yet, and picks exist so we can explore such a direction without giving anything up.

**What would change this.** A fit here is only a place to start. The drum, the cables, the screwdriver room and the other parts are not in the map. A miss is firm for that motor shape.

## How to use it

| You want to | Do this |
|---|---|
| Read the picks | `bodyplan/PICKS.md`, or the "Working picks" fold in the app's Harmonia tab |
| See only the plans that match | the switch "only plans with the working picks" above the board, or `python tools/fy bodyplan place --picks` |
| Undo a pick or an assumption | set `status: open` in `bodyplan/picks.yaml`, then `python tools/fy bodyplan picks` |
| Read the slot map | `bodyplan/SLOTS.md`, or click a body segment in the app |
| Try another motor | add a line to `bodyplan/slots.yaml`, then `python tools/fy bodyplan slots` |

![The Harmonia tab with the picks on](memo158-assets/app.png)

Two directions are listed as "under study, not picks": the shoulder pitch motor at the shoulder, and the hip's forward-back motor in the thigh, which you doubt.

## Findings

### 1. What the pick costs and buys

| Segment, best plan's shortfall | With the pick | Other plans |
|---|---|---|
| Pelvis | 16.1 mm | 20.0 mm |
| Chest | 39.7 mm | 15.2 mm |
| Belly, thigh, shank, upper arm | the same | the same |

The best plan with the pick is 39.7 mm short, against 21.3 mm for the best of all. Its rank is 97 of 144. All numbers are memo 148's placement runs; nothing was placed again.

The chest number is for the cable drive with the shoulder motors still in the ribs. Memo 151's screw drive is smaller and has not been tried at the top of the spine.

### 2. The motors that matter, room by room

Spare room in mm with the motor alone in the room. Below zero it does not fit however it is turned.

| Motor | Chest, inside ribs | Belly | Pelvis | Pelvis with belly | Thigh, in line with the bone |
|---|---|---|---|---|---|
| Side bend today, AKH70-48 | -8.2 | -19.6 | -6.8 | -6.1 | +9.8 |
| Hips and spine forward-back, AKE90-8 | +1.1 | -16.0 | -4.4 | +5.0 | +7.4 |
| Shoulder pitch today, AK10-9 | -3.5 | -12.2 | -4.2 | -1.1 | +7.6 |
| Shoulder roll and spine twist, AK60-39 | -2.8 | -7.2 | +1.3 | +1.3 | +15.7 |
| Flat candidate, AKE80-8 | +9.9 | +7.9 | +7.3 | +12.6 | +19.3 |
| Flat candidate, one RO60 lite in a housing | +12.2 | +11.3 | +10.2 | +15.0 | +22.5 |
| Small flat candidate, AKE60-8 | +15.1 | +14.5 | +14.9 | +18.9 | +28.2 |

"Pelvis with belly" reads the two as one room with no wall between them.

- **The rooms we keep free are what costs in the pelvis.** Without the balls round the hips, the fall zones and the spine's mounting plate, the same motors would have 38 to 73 mm. So shrinking those rooms helps more than shrinking a motor. I did not split the gain between the three.
- **Nothing fits between the ribs and the skin.** The closest is the small elbow motor, 4.2 mm short.
- **The upper arm takes only the small motors in line with the bone**, and the shank's ankle drive misses alone by 3.9 mm (three motors stacked) or 5.0 mm (four).

### 3. Harmonia holds the lower spine still in the pelvis

Its pelvis and belly rules keep the hips' motion clear but not the spine's bending inside the pelvis. I reran memo 151's own script both ways: with the spine held straight, the three motors I tried gain 0.5 to 4.8 mm. Example: in memo 151's map the hip motor pointing fore-aft has 2.7 mm with the spine still and is 0.8 mm short when it bends. So read pelvis numbers under about 5 mm as undecided. I changed no rule. **I would add the bending to Harmonia with the next hip study**, because it changes every pelvis run.

### 4. The slower bow is an assumption, not a pick

A pick says which body plans to look at. A bow time is in no body plan, so I gave it a list of its own: the number to use, the recorded one, what it costs and what would reopen it. By memo 157 it lets one small motor drive the forward-bend screw, which goes from 3.8 mm short to 2.0 mm to spare on its own. It reopens if the bow looks too slow to you, if the controller needs a faster bend, if the pivot test finds less friction, or if the next pelvis study drops the screw drive.

The slower arm is not on the list, because you have not decided it. I also added two rows to `docs/levers.md` from memo 157: the bow time and the rule for repeated motor peaks. Neither lever is pulled.

## Where the numbers come from

- **Motor sizes:** the catalog pages and body plan files named on each line of `bodyplan/slots.yaml`. The housed RO60 and RI motors are our estimates, since they are sold as bare kits.
- **Mounting:** a 6 mm plate, 3 mm wider than the can, or a 4 mm casing in line with a bone. Both are memo 148's estimates.
- **Rules:** the same skin, ribs, bones, kept-free rooms and 5 mm gaps as memo 148's placements.
- **Search:** centres every 6 mm, refined to 0.75 mm; 13 shaft directions, each free to lean up to 12 degrees.
- **"Too close to call" is 1.5 mm.** It covers the 4 mm distance grid. It was set before the last comparison below, not fitted to it.

To go deeper: the idea and the first map are in memo 151; the placement rules are in memo 148; the terms are in `CONVENTIONS.md`, "Working picks and the slot map".

## Checks

- **Against memo 148's placement runs**, which may turn a motor any way: no motor in a run beats the map by more than 1.2 mm (13 motor and segment pairs). That is why a miss beyond 1.5 mm is firm.
- **Against the exact geometry checker** at a third of the best places: where a motor fits, the two agree within 0.3 mm, except the hip motor in the chest (1.1 against 0.3, already in the undecided band). Misses are understated by up to 13 mm, so a deep miss is worse than it looks. 47 places checked.
- **Against memo 151:** a like-for-like rerun, made before I let shafts lean, gave 3 to 8.5 mm more room in the pelvis than memo 151 for the motors both tried. Part is the spine bending (finding 3). The rest is probably memo 151's coarser search, which I did not prove.
- **The picks change no result:** a test checks that no run, board number or plan status depends on them.

**Tests.** `fy test`: 1503 passed and 2 failed in 80 files; 3547 tests in 187 files reused; 452 s. The two failures are the known cloud ones in `tests/test_workbench.py` (the top bar at 1100 and 1280 px, a font difference), not from this work.

## My mistakes

- The first map held limb motors by the wrong point and did not let them lean with the bone, so it disagreed with the placement runs by up to 8 mm. The comparison test caught it.
- An earlier version let thin parts hide inside a motor, and read the spine wrongly where the pelvis meets the belly. Every room was scanned again after each fix.
