# Memo 148: with mounts, bones and boards in, nothing fits, and the parts themselves must change

STATE: base c6364c69708d | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4892/4980 | dirty no

## Decision summary

- **What this is.** Memo 136 placed bare motors. This run gives every motor its mounting plate, room for a screwdriver and something solid to bolt to, and adds the limb bones, bearings, driver boards, small battery packs, the slim upper spine and the new spine drives.
- **None of the 144 new body plans fits, and under these rules none can.** The best is **21.3 mm** short (0 or more is a fit). Bare motors were 15.7 mm short in memo 136, or 18.4 with the measuring fix below.
- **Better packing cannot save them.** Several parts miss even with the segment to themselves: the front-back spine shaft and its pulley by **15 mm**, the hip motors by **10 mm**, the shoulder pitch motors by **8 mm**. By volume alone the pelvis would need at least **102 %** of its room.
- **The pelvis is the hardest knot.** The front-back spine shaft and the wheels at the two hip joints want the same place.
- **Battery and computer outside the body is not enough.** The chest goes from **15.7 to 7.9 mm** short. The shoulder motors are what is left.
- **The belly can work.** With a smaller 24 V converter and the switch box split in two, its electronics fit with **0.9 mm** to spare, if no motor or battery pack is in it.
- **Arms and shanks are close** (1.6 and 5.4 mm short). **The thigh is not** (20.5 mm): three motors and a wheel stand in a row on one bone.

![The best trunk](memo148-assets/trunk1.png)

**Decisions for you** (all answered on 2026-12-23, see "Your answers" below)

1. *Design the hips and the base of the spine together, before any more placing?* Recommended: yes, as the next Daedalus goal. It is one mechanism fighting over one spot, and no placement run can settle it.
2. *Shoulder motors: look for smaller or relocated pitch motors next?* Recommended: yes, as a second goal. They limit the chest even when it is otherwise nearly empty.
3. *Where the battery and electronics live.* Recommended: power electronics in the belly with a smaller converter; keep two battery layouts alive (six packs in the chest, or four there and two in the belly) and drop the one with four in the belly; nothing outside the body yet, since that does not rescue the chest.
4. *Side-bend motor at the top of the spine (your question).* Recommended: drop it. It is at least 34 mm short with the chest to itself.
5. *Retire the 288 old bare-motor plans, and set the catch-rig mount to zero (still open from memo 136)?* Recommended: yes to both. Only you can retire plans.

The 1.5 safety factor on the spine bends does not decide anything here: without it the front-back drive is 15 mm short alone, with it 30 mm. I would leave that choice until the pelvis has a design.

**What would change this.** A smaller hip wheel, or one that only needs the arc it swings through (I kept a whole ball free round each hip joint). A thinner drum on the spine motor. Real sizes in place of memo 143's estimates, which you have not accepted.

## Your answers, 2026-12-23

1. **Hips and spine base together: yes.** Running as the Daedalus goal dg-015. You want the hip's torque, speed and bearing loads for its three axes first, and the 53 mm ball round the hip checked for being too big.
2. **Smaller or moved shoulder pitch motors: yes,** with what they would cost in motion. Running as dg-016.
3. **Where the electronics live: on hold** until you have a clear picture of the converter, the switch box and the brake resistor. Nothing here has changed.
4. **Side-bend motor at the top of the spine: not dropped.** You want to keep the option of a bend motor in the chest there, since moving both pairs of shoulder motors out of the ribcage could make room. Its two layouts stay in Harmonia as `proposed`.
5. **Both approved and done.** The 288 bare plans are retired (9 fit-outs, 18 splits). The 24 plans that paired the old chest with the new legs went with that chest, so **144 plans remain**. The catch-rig mount is zero (it was 0.05 l and 0.1 kg). I ran the 12 chest placements and the nine chest questions that carried it again: every part landed in the same place with the same shortfall, and the chest has 0.05 l more room to spare.

The neck is shelved while you think: both the rigid neck and the motorised one stay in Harmonia.

## Findings

### 1. Which parts miss on their own

![Each part alone](memo148-assets/alone.png)

A part below zero here cannot fit in any plan under these rules, whatever else moves. For the two spine shafts and the top-of-spine drive this is a proof along their line; for the free parts it is the best of a search.

### 2. Every segment

| Segment | Content | Short (−) or spare (+), mm | Bare motors, memo 136 |
|---|---|---|---|
| Upper arm | elbow on an RI30 / on a Parker K044050 | −1.6 / −5.8 | +4.5 |
| Shank | 3 / 4 ankle motors | −5.4 / −8.3 | +2.5 / +1.6 |
| Thigh | two hip axes, knee, boards | −20.5 | +5.6 to +6.6 |
| Pelvis | hip motors only | −10.3 | +4.3 |
| Pelvis | plus the front-back drive at 4:1 | −16.1 | −1.4 (another motor) |
| Pelvis | front-back motor in the belly, side motor in the pelvis, 4:1 | −20.0 | |
| Pelvis | both motors in the pelvis, 4:1 | −26.7 | −6.4 (three motors) |
| Pelvis | any layout at 5.65:1 | −30.5 | |
| Belly | power electronics only | −13.1 | +2.9 (one block of 0.4 l) |
| Belly | plus 2 / 4 packs | −17.3 / −24.9 | −22.9 (whole battery) |
| Belly | plus the front-back motor, with 0 / 2 / 4 packs | −21.3 / −23.5 / −25.6 | |
| Chest | 6 / 4 / 2 packs, rigid neck | −20.8 / −15.7 / −15.2 | −15.7 (whole battery) |
| Chest | the same with neck motors | −22.1 / −19.4 / −19.2 | |
| Chest | side-bend drive at the top of the spine | −39.8 | |

Your order of spine layouts holds: motor in the belly beats both in the pelvis by 5.4 mm in the whole plan (−21.3 against −26.7), and the top of the spine is out.

### 3. The pelvis

![The pelvis](memo148-assets/pelvis.png)

- I keep a ball of 53 mm radius free round each hip joint, for the 100 mm wheel the hip cable drives (memo 143). With those two balls gone the hip motors alone go from 10.3 mm short to **6.2 mm to spare**, and with the front-back drive from 16.1 to 10.9 short.
- Without the front-back shaft, the hips and the motor that drives it are still 10.9 mm short. So two things have to give: the hip wheels' room and the drive's size.
- Switching off the rule that parts must be held wins nothing.

The pulley size is what the drive can change. The shaft with a 249 mm pulley (5.65:1) is 30 mm short alone, with 176 mm (4:1) 15, with 140 mm 8, with 120 mm or less 6: then the shaft itself meets the hip wheels' room. A 30 mm drum in place of 44, as on the hips, gives 4:1 with 120 mm, at some cost in cable life.

### 4. The chest

Asked of the chest with four packs. These searches are shorter than the full runs, so gains under about 4 mm are noise: leaving out the twist motor read 19.1 mm short, and leaving something out cannot really make things worse.

| Change | Short, mm |
|---|---|
| as listed | 15.7 |
| battery, computer and its cooling outside the body | **7.9** |
| shoulder pitch motors gone | 12.3 |
| all four packs gone | 12.5 |
| computer gone | 15.0 |
| shoulder roll motors gone | 15.0 |
| parts need not be held | 17.0 (noise) |
| the upper spine as it was, not slimmed | 18.0 |
| packs and computer kept 5 mm off the ribs | 18.6 |

Your two ideas help in the right direction, each by 2 to 3 mm, which is inside the noise: the slim upper spine (it frees about 0.34 l) and mounts built into the ribs.

### 5. The belly

The converter in memo 143's list is a 191 x 86 x 40 mm enclosed supply, and it is 11 mm short alone. Bare 200 W bricks of 58 x 37 x 10 mm exist.

| Belly | As listed | Small converter | Switch box in two | Both |
|---|---|---|---|---|
| electronics only | −13.1 | −3.9 | −11.0 | **+0.9** |
| plus 2 packs | −17.3 | | | −5.4 |
| plus 4 packs | −24.9 | | | −11.9 |
| plus the front-back motor | −21.3 | | | −15.5 |

So your idea of small packs filling gaps does not work in the belly, where each pack is 1.4 mm short even alone. In the chest a pack alone has 9 mm to spare, and there it helps.

### 6. The thigh

Each part fits alone, but the row does not. The second hip motor, the rotation wheel, the rotation motor, and the knee motor with its screw all sit in line with the bone.

| Thigh without | Short, mm |
|---|---|
| nothing left out | 20.5 |
| the second hip motor | 12.7 |
| the rotation wheel | 9.1 |
| the rotation motor | 7.0 |
| the knee motor and screw | 5.2 |

No single part is enough. This belongs in the same design round as the hip.

### 7. A measuring fault, found and fixed

The first picture of the best chest showed two shoulder motors sharing one centre, which the numbers called 18 mm of overlap. The measure looked only at the parts' outsides, so a part swallowed by another read as barely touching, and the search used that. Now the parts' middles count too. All 33 mounted contents and every question were run again. The fix changes no fit into a miss or back.

It touches memo 136 as well. Searched again with the fix, its numbers move a little and its conclusions stand:

| Memo 136 content | Stored | With the fix |
|---|---|---|
| Best whole plan's chest | −15.7 | −18.4 |
| Emptiest real chest | −9.2 | −10.1 |
| Pelvis with one spine motor | −1.4 | −2.3 |
| Pelvis with three | −6.4 | −10.7 |

I left its stored runs as they were, with a note on the board.

## Gates

| Gate | Result |
|---|---|
| H1 synthetic cases, H5 volumes, H6 repeat | pass |
| H2 search and check agree within 1 mm | **missed by 18 of 62 runs**: twelve by 1.2 to 2.7 mm, and the six top-of-spine chests by 5.4 mm. The worse number is the one reported |
| H3 every placed part within reach of what holds it | **missed by 24 of 396 parts**, by up to 19 mm, all in plans that do not fit |
| H4 two seeds within 1 mm | 9 of 30 contents are not converged, all in the belly and chest, by up to 4.2 mm. The better number is used and both are in `PLACEMENT.md` |

- **H2.** Same cause as in memo 136, I think: the search samples every 4 mm and the check every 1 mm, where shapes overlap deeply. The test names the misses, so a new one fails.
- **H3.** "Short by 20 mm" means every rule gives 20 mm at once, and the 25 mm reach gives with the others. So in a short plan a part may stand further from its bone than a bracket allows. Nothing that fits does.

## What was built

| What | Where |
|---|---|
| The brief, its options, rules and gates fixed before any result | `docs/briefs/ariadne/body-plans-brief3.md` |
| 144 new body plans, all `proposed`: 9 fit-outs and 19 splits | `bodyplan/fitouts/`, `bodyplan/splits/` |
| The rules: mounting zone, tool room, held, limb bones, slim upper spine, bending | `bodyplan/placement.yaml`, `tools/placement/` |
| The fitted pelvis and sacrum as shapes a mount may reach | `analysis/pelvis_bone.py`, `data/skeleton/pelvis_bone.json` |
| The sensor list's editable home, with memo 139's numbers unchanged | `data/sensors/sets.yaml`, `analysis/sensor_list.py` |
| Sensor record 0027, still `proposed` | `decisions/0027-sensor-set.md` |
| Memo 136's shortfalls measured again | `analysis/overlap_recheck.py` |
| Every placement and the ranking | `bodyplan/placements/`, `bodyplan/PLACEMENT.md` |

`CONVENTIONS.md` changed with it: the paths, `restates` (a fit-out that states an allowance itself, so that it is not counted twice) and the words mounted, bare, held, grip, tool room and overlap. `policy.yaml`, `zones.yaml`, the model and the sheet are unchanged. `allowances.yaml` changed only in the catch-rig row, by your answer 5.

When you read this memo there were 456 body plans: 288 bare ones from before, 144 mounted, and 24 that paired the old chest-only spine with the new legs. Since your answer 5 only the 144 are live. The old plans' runs stay in `bodyplan/placements/`, because memo 136 is built on them.

## Where this departs from the brief

- **The bare plans waited for you.** The brief says `retired`; `CONVENTIONS.md` says that is yours to set. They were retired after your answer 5.
- **The sensor rows sit in the new fit-outs, not in `allowances.yaml`.** In `allowances.yaml` they would have changed all 288 old plans and their stored runs.
- **The catch-rig allowance (0.05 l) stayed in the first round of runs,** until your answer 5.

## What I chose, and why

- **Mounting plate** 6 mm thick and 3 mm wider all round than the motor: room for a bolt ring. **Tool room** 20 mm: a short hex key and the bolt head. **Reach** 25 mm: a 6 x 60 mm 7075 bracket carries 4 kN at 280 MPa there, against a yield of about 500.
- **Slim upper spine**: a 40 mm tube at T1 to T6 and 52 mm at T7 and T8, where the twist joint's bearings sit, plus a 12 mm fin out to each spinous tip.
- **Short searches where the answer is settled.** Where a part misses by more than 5 mm with the segment to itself, the run uses 8 starts instead of 32, since no arrangement of the others can save it.
- **Zones.** The mounted collarbones and the arm's fall sweep are in Harmonia's shoulder zone; the computer, its cooling, the small packs, the harness and the comms parts are inside the ribs. No zone file changed.
- **The small converter's case** (70 x 50 x 25 mm) is my estimate around a 57.9 x 36.8 x 10.1 mm brick ([Mornsun VCB4824QBO-200WR3](https://digikey.cn/en/products/detail/mornsun-america-llc/VCB4824QBO-200WR3/16181871), 36 to 75 V in, 200 W; listed as not for new designs, so it shows the size exists, not the part to buy).

## My mistakes

- **The overlap measure.** I ran all 33 contents and a third of the questions with memo 136's measure before a picture showed two shoulder motors sharing one centre. Every number here is from the rerun.
- **Two starting rules for the hips were wrong.** I first allowed the thigh's hip motor only beside the bone, though the brief allows it in line, and fixed the rotation wheel right under the hip. Both were corrected before any recorded result.
- **The upper spine tube** was first 40 mm all the way, too thin for the twist joint's bearings.
- **The brief** says the rigid spine that can hold parts runs to T9. The twist joint is at T8/9, so it is T1 to T8.

## Not checked

Cable paths, bracket shapes and strength, ribs as mounts, assembly order, heat, and joint motion other than the spine's bend over the belly. Belly parts held by the pelvis are not checked against those held by the chest while she bends. The pelvis has no designed frame. The head's ballast and the hands are left out. Shapes known only by their volume are my guesses, and memo 143's sizes are mostly estimates that you have not accepted.

## Tests

- The full run (255 files, 4 at a time in the cloud, 4052 s) had 4798 passed and 7 failed in 4 files. Two are the known top-bar width reds of `test_workbench.py` (cloud fonts). Three in `test_ui_library.py` came from this clone (shallow history, and record 0027 not yet tracked) and pass now. One in `test_parallel.py` timed out at 60 s beside three heavy files and passes alone in 4.5 s.
- The seventh was mine: `test_skeleton_column.py` pinned the old upper spine volume (0.5435 l) on every spine split. It still does for the three older splits. The mounted ones are held to 0.229 l, and a new test recomputes the tube and fins from the shapes the placement keeps clear.
- The run after that: 44 files run, 215 reused, 804 passed, and only the two top-bar reds failed.
- After your answers and two merges of main: 48 files run, 214 reused, 901 passed, 3 failed. Two are the top-bar reds. The third, a frame-time check in `test_ui_render.py`, sometimes fails when other work runs beside it (so did `test_ui_graph.py` once). Both pass with one test file at a time, which leaves only the two top-bar reds.
- `test_bodyplan_seed.py` held the old bare plans to hand sums. It still does, on the seed as it was before you retired them. A new test checks that nothing retired is in a live plan and that both top-of-spine layouts are still open.
