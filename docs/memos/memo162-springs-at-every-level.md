# Memo 162: tuned springs at all nine two-way levels

STATE: not run. Light study, no pull request, no referee. Main torque numbers were computed two ways. Nothing bought.

## Decision summary

- **Forward-back just misses the no-pulley mark.** Worst case with the 1.5 factor goes from 290 to 159 N·m; a drum with no pulley needs about 150 (memo 163). With the springs' own 10 % tolerance it is 155 to 169.
- **It can never get clearly under 150 by springs alone.** Walking with a straight back needs 148, and a spring does nothing while the back is straight.
- **Side bend just reaches its mark**, 160 against about 160 (155 to 161 with the tolerance).
- **Everyday torque** (likely friction, no factor): forward-back 184 to 81, side 101 to 85.
- **The springs must sit in front of the spine.** No set was found that fits behind it at all nine levels. In front, a full set of stock springs clears the skin, ribs, cables, pelvis bones and each other.
- **The price is the belly.** Springs and arms take 0.56 l and sweep about 1.1 of the 1.9 l in front of the lower spine. The electronics planned there had 0.9 mm to spare (memo 148), so they would have to move.
- **The back bends far more evenly.** Partway down, the worst joint is 1.5 deg off an even share, against 10.6 with no springs.
- **New rule for the controller:** with 1 kg in each hand she must round her back past about 30 deg of lean. Chest level, straight back and payload needs 215 N·m factored, springs or not.
- **Today's numbers were too high.** The drive code counted the back and front cable preload twice. Corrected: 290 (not 295) and 187 (not 219).
- Recommendation: keep the dome-and-cup joints and put springs in front the lead, if the electronics can leave the belly. That is the one question to settle before drawing it.

![Springs in front](memo162-assets/springs-in-front.png)

## Joe's guess: do springs cut torque twice?

Half right. It depends on which side they are on. Friction at the shaft, N·m, worst friction, 1.5 factor:

| | Forward-back | from standing preload | from drive cable | from springs | Side |
|---|---|---|---|---|---|
| No springs | 45 | 18 | 26 | 0 | 79 |
| Springs in front | 18 | 17 | 7 | -13 | 61 |
| Same springs behind | 48 | 17 | 10 | +13 | 67 |

- Less cable pull does mean less friction. But a spring behind the joint squeezes it as a cable does, which gives the saving back. A spring in front pushes the joint apart, so both savings are real.
- The three parts are at the joint that sets the torque, which is not the same joint in each row, and guide friction is outside them, so they do not add up exactly.
- **The standing preload cannot drop because of the springs.** It is there for standing and walking, when the springs are idle. The slack side cable already goes loose in walking.

## The set (one each side, Misumi, stock)

| Level | Spring | Ahead of joint | Sideways | Hangs |
|---|---|---|---|---|
| T9/10 | SWH16-20 | 36 mm | 21 mm | down |
| T10/11 | SWB20-40 | 42 | 63 | up |
| T11/12 | SWB16-20 | 46 | 39 | up |
| T12/L1 | SWB18-20 | 50 | 18 | down |
| L1/2 | SWB20-70 | 50 | 51 | down |
| L2/3 | SWB16-55 | 50 | 27 | down |
| L3/4 | SWB25-50 | 26 | 48 | up |
| L4/5 | SWB18-55 | 42 | 18 | down |
| L5/S1 | SWB20-60 | 50 | 63 | up |

- About 0.75 kg of springs. Full bow plus full side bend stays within Misumi's 300,000-use deflection, about 4 years at 200 bends a day.
- Another set, with two levels behind, reached 155 forward-back but fights her more when empty-handed (61 against 32 N·m).
- With empty hands the front cables must pull her down with up to 32 N·m (35 at worst friction).

## Checks

- **Second method:** a step-by-step bend and return where joints stick and slip, with no rule that every level must move. Worst case 207 to 138 forward-back, 129 to 93 side. Lower than the headline because joints may return one after another; same direction. The headline keeps the stricter rule used so far.
- **Skin:** at least 5 mm over every spring, standing, bowed, back, sideways and bow with side lean, with the skin bent too. Least gap to a rib 0.4 mm beyond the 2 mm kept, between neighbours 0.3 mm beyond the 1 mm kept: paper-tight.
- **Pelvis:** 3.3 mm beyond the 2 mm kept. 59 mm from the hip joint centre, against the 53 to 58 mm kept free there. The hip motors' bodies were not checked.
- **Against a human back** (outline / shape, mm): lean 60 empty 80 / 27 without springs, 53 / 14 with, 49 / 12 if perfectly even. A full bow stays 72 / 18 either way: every joint is at its stop, and the rigid chest causes it. Springs do not fix that.
- **Behind the spine:** at 200 N·m forward-back, 3 to 4 of the nine levels had no place. The best near miss (240 N·m, floating ribs left out) was 3.3 mm short in total. A search, not a proof.

## Not checked

- Arms as real parts. At L5/S1 the arm carries about 59 N·m where it meets the vertebra.
- Whether the chest's contents leave room for the top four pairs, and whether the ribs clear them when she twists.
- Drives, drum and cable route. Cable life with the lower pull.
- A side bend also pushes her backwards; levels end up as much as 2.9 deg off partway over.
- The 148 comes from the spine locked straight at 1.4 m/s; with the trunk held upright by the controller it is 71.

## Mistakes

- My first picture showed the edge of my own grid as the belly skin. The first belly-room figures were wrong and were redone before this memo.
- My first springs-in-a-bow skin check used the standing skin; it was redone with the skin bent.
