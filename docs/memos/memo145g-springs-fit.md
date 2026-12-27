# Memo 145g: stock springs for the one-pin cable spine

STATE: not run. Side branch (`claude/project-thread-n36n2e`), no pull request. Sizing calculation only, not refereed. Follows memo 145f.

## Decision summary

- Joe chose to check whether the springs fit.
- **Stock die springs fit at the middle three forward joints and nearly fit at the other two.** One pair per joint, left and right behind the pins, 20 or 25 mm across, 25 to 50 mm long.
- **Why this works when round 3 (memo 124) did not:** round 3 kept springs inside the outline of the bones. Beside the spine there is 48 mm or more across, under the skin, where a person has back muscle. One-pin joints also need springs at five levels, not nine, so each spring can hang down past the next level.
- **Two clashes left.** T9/10: the end fitting runs into a lower rib and the arm of the next pair. L5/S1: the pair reaches about 55 mm down into the pelvis and overlaps the best upright place for a hip motor by about 16 mm.
- **Motors:** forward-back 148 N m with the 1.5 factor, so one AKH70-48 needs 2.1:1 (155 rated). Side bend unchanged at 118 N m.
- **Looks partway down, empty hands (38 deg):** outline 17 mm off a human's, shape 9 mm. Without springs 56 and 14.
- **Spring life:** each stays inside Misumi's own deflection limit for 1 million uses; the target is 730,000 bends.
- **Cost and weight:** about 0.6 kg of springs. Comparable HPC springs list at 5 to 11 each, currency not stated in our extract, so roughly 100 for ten.
- **Still open and now the biggest risk: cable life.** Back cables about 4 times better, 10 to 100 needed.
- Recommendation: work on cable life before drawing parts.

![Springs](memo145-assets/spring-places.png)

## The set

| Joint | Spring, two each | Behind the pin | Sideways | Shortens | Torque at full bow |
|---|---|---|---|---|---|
| T9/10 | Misumi SWB20-40 | 20 mm | 46 | 6.1 mm | 48 N m |
| T11/12 | SWB25-25 | 26 | 50 | 3.7 | 93 |
| L1/2 | SWB25-30 | 30 | 36 | 4.5 | 109 |
| L3/4 | SWH25-50 | 38 | 38 | 8.9 | 103 |
| L5/S1 | SWH25-45 | 50 | 38 | 8.3 | 140 |

- The top joint needs only 48 N m, not 110: the worst joint is then 3.0 deg off its even share. With no spring at T9/10 it is 9.0 deg and the shaft needs 184 N m.
- Spring figures: `data/maker-extracts/spine-r4/springs.md` (Misumi page 2-367 to 2-370). The 1 million deflection is 0.8 of the 300,000 one, as in the catalogue's rows.
- Room is the distance to the standing skin less 5 mm, to the settled cable centres less 10 mm, to a 48 mm vertebra body, and at the ribs to the bone less 2 mm. The skin field is on a 5 mm grid, so each figure is good to a few mm.
- In a full bow, half bow, lean back, side lean and a mix, the skin stays at least 14 mm clear of every spring.
- The springs add up to about 600 N to the pins, since their pull sits closer in than the drive cable's. Each needle bearing then sees about 5.0 kN with the 1.5 factor against 5.51.
- Empty-handed, the front cables must pull her down with up to about 39 N m.

## Also tried

- **All springs in the pelvis on long cables.** It works on paper, but shares the bend less evenly (6.7 deg off), needs about 52 J of springs with 33 mm of travel, and the pelvis is already short of room.
- **Springs inside the bone outline.** Too narrow at T9/10 (12 to 17 mm).

## Not checked

- Arms, rods, brackets and end fittings as real parts.
- Whether anything else planned for the belly wants this room.
- How the four sideways joints share a lean.
- Rattle when the rods go slack in a lean back.
