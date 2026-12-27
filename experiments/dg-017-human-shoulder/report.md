# dg-017-human-shoulder: report

**Result against the ticket: `Promising` is not met.** One lead (A) passes motion, reach, loads and skin; its ropes, bearings, side-fall stop and motor places are not done, and it needs more than one concession.

- **There is a promising way, but it is not a finished design.** One extra hinge behind the ribs, where a shoulder blade sits, carries the whole shoulder and turns as the arm rises.
- **It moves much more like a human.** Overhead, her shoulder ends up 15 mm from where a human's would be, against 101 today and 77 for the layout from memo 166. Reaching is 12 mm (46 today) and out to the side 25 (74 today).
- **It hides better.** The skin moves out 2 mm, against 6 for memo 166b's layout. With the arm hanging you can't tell it from your sculpt.
- **It needs a third motor per shoulder.** The hinge takes up to 25 N·m and about 215 degrees per second. The motors only fit inside the ribs. They take 0.77 l a side, against 1.59 l planned today, but I only tested an empty chest.
- **Side falls get worse.** Giving the joint 45 mm to move in a fall dents the ribs by 59 mm, against 31 for memo 166b's layout.
- **The ball and socket still fails.** Letting the socket move doesn't rescue it: the best version holds 85 % of arm poses, against 83 % with a fixed socket.
- **Your numbers are logged.** Moving a collarbone and the shoulder on it takes up to 31 N·m, 64 degrees per second and 17 W. Holding it in neutral with 1 kg takes 20 N·m, and no power if a brake holds it.
- **Her shoulder joint may be in the wrong place.** It sits 7 mm outside the tip of her own shoulder. In a human it sits inside, perhaps 2 to 3 cm further in.

**Decisions for Joe**

1. Check where her shoulder joint should sit before detailing any shoulder? *Recommended: yes, first. It would change every layout.*
2. Study the hinge's side fall and its motors next, and keep memo 166b's layout as the fallback? *Recommended: yes.*
3. Allow shoulder motors inside the ribs, if they take half of today's room? *Recommended: yes, for that study only.*

**What would change this:** a joint that moves 25 mm in (the hinge still moves better, but its skin gets worse than a fixed joint's), a chest with no room for three motors, or no way to stop a side fall.

## Ranked

| Rank | Layout | Off a human, 12 people, mm | Misses the bar by | Smallest change that would close it |
|---|---|---|---|---|
| 1 | One hinge behind the ribs (A) | 12 / 25 / 15 | ribs in 19 mm, 59 with 45 mm of fall travel; three motors inside the ribs, tested in an empty chest; roll's ropes, turning wheels and bearings undrawn | a side-fall stop that does not need the travel, and 0.77 l of chest a side |
| 2 | Memo 166b's fixed layout | 36 / 54 / 77 | does not move nearer to a human than memo 166; ribs in 10 mm, 31 with the fall; motors not placed | the same stop, and accepting its motion |
| 3 | Ball and socket on the hinge | as A | 85 % of poses at best, 95 % needed | none found |

## What failed and why

- **Motors on the moving part.** An AKE80-8 dents the ribs by 46 mm, 55 with 45 mm of fall travel. The AKE60-8 fits with 25 (39) but is rated under the load. Long thin drives need 34 mm or more.
- **A motorised collarbone.** Two hinges need two more motors and leave the arm's cone at 94 degrees against 96. One hinge follows a human less well than the hinge behind the ribs.
- **The rolling socket.** It buys 6 mm at most.
- **Ball and socket.** C22; not rerun by the referee, because it needs dg-016's code.

## Costs, by negotiable item crossed

- **Record 0025 D1 (no girdle freedom in v1).** Gains two thirds of the motion error on the 12-person data and 4 mm of skin. Costs a third motor (570 g), a hinge with bearings, and ropes that pass through it.
- **The ribs' shape.** 19 mm in where roll's turning wheels pass; 59 with 45 mm of fall travel.
- **The outside shape.** 2 mm on the fits' skin. On the sculpt bent to each pose, 7 hanging, 25 reaching, 30 overhead. The skin over the blade must be free to move with it.
- **Number of motors.** Two to three for these axes, before the twist motor.
- **The axes and their centre.** Within 10 mm of the shoulder's centre, so today's loads carry over within the referee's 10 %.

## Requirements and the anatomy check

`package/requirements.md`. The numbers and their sources: `package/data/human_shoulder.yaml`.

## Levers seen, for docs/levers.md if Joe agrees

- A girdle hinge behind the ribs: see above.
- The shoulder joint's distance from the midline: 192.5 mm now, 185.8 at the sculpt's shoulder tip, 158.9 in the mesh's own rig.

## Athena's last verdict table, unedited

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun identical: 18 recordings, 153.4-163.6 mm; 12-person path 140.5-176.4 mm about the pivot. |
| C2 | upheld | 6.7 and 1.7 mm reproduce; rig 158.9 matches memo 154's script; ANSUR figure stays unchecked and is flagged so. |
| C3 | upheld | Rerun identical (25.9/30.8 N m, 64/52 deg/s, 14.9/17.2 W, 19.55 N m hold) at the stated 1 kg riding; wider power is 20 W not 19, and 3 kg riding adds 6-9 N m. |
| C4 | weakened | AK10-9 size is an outside number used in hinge.py with no yaml entry; immaterial to any claim. |
| C5 | upheld | paths.py rerun identical: 23/26/36, 1/7/7, 46/74/101, 25/44/59, tilted 23/31/36 and 11/16/11. |
| C6 | upheld | hinge.py 110 rerun identical, two of three seeds, 84.3 mm; in-sample; "9" is 8.4. |
| C7 | upheld | Misses reproduce; gradient on the required directions <= 1.14 except the hanging pole itself (arm azimuth undefined, hinge near 0); neighbour pairs 1.06. |
| C8 | upheld | cone.py identical: 95.7 to 81.9 (blade), 93.5 (two hinges). |
| C9 | upheld | Fit and check_all reruns identical: 2.1 mm (2.4 like for like), none lost, 28.7 deg; fixed 8.3 mm, 33/47/80 and 17/22/40. |
| C10 | upheld | All four seeds refit identically; 2.3/2.1/5.5/2.3 mm, like for like 3.5/2.4/6.0/4.1, dent 16.1-18.6, none lost. |
| C11 | upheld | Fixed free 60 mm rerun 6.0 mm; locked hinge geometry 3.3-5.9 mm at 4.0-7.7 deg. |
| C12 | upheld | check_fit identical: 2.8 mm, 0 ml overlap, 18.0 mm, 42 directions; shares the room fields. |
| C13 | upheld | 18.6 mm reproduces; holds at zero side-fall travel only (C19 gives the fall). |
| C14 | upheld | check_hinge identical (0 ml); my separate rope-run check is clear. |
| C15 | weakened | Hinge, roll, pitch figures reproduce, but the "memo 166 layout 14/16" is today's harness with the offsets dropped (14.8/16.8 with them), pitch hold differs 0.6 not 0.3, and pitch reaches 12-14 N m on larger samples. |
| C16 | upheld | drive_check identical; my 1000-per-span samples give roll 90-96 %, hinge torque 66-68 % and speed to 81 %; 40-80 deg 115-117 %. Rotor inertia (about 3 %) omitted. |
| C17 | weakened | Holds at zero side-fall travel (new seeds agree), which the claim does not state; with 45 mm, AKE60-8 needs 38.9 mm not 25 and AKE80-8 55 not 46. |
| C18 | upheld | Seeds 1 and 5 rerun at 0.4 mm (the wheel alone); 5 of 8 stored pass; map reaches 330 mm; passing motors clear the zones where the zone lattice reaches (up to 27 % of one motor lies below it). |
| C19 | upheld | check_fit: 58.5 mm hinge, 37.1 mm fixed at 45 mm; memo 166b's table gives 31. |
| C20 | upheld | 94 deg, 89.3 % thinned, 92.0 % on 799, 4.0 deg. |
| C21 | upheld | My seeds 2, 3: 22-26/43-48/34-41 against 58/67-70/113; skin 8.3/11.9/12.7 against 7.4/6.9/7.2 like for like; 0.6 and 0.5 % lost. Note the fit keeps the room and scores a point 25 mm inboard. |
| C22 | untested | Stored files aggregate to 23.0-85.1 against 24.9-83.2 %, but ball_moving.py cannot run without dg-016's code. |

After this round C3, C15 and C17 were reworded to carry the referee's numbers; nobody has reviewed that wording. The table above is of the text before it.

## Questions

1. Check where her shoulder joint should sit before detailing any shoulder? Yes, first.
2. Study the hinge's side fall and motors next, with memo 166b's layout as the fallback? Yes.
3. Allow shoulder motors inside the ribs for that study? Yes.

## Run

Daedalus: Claude Opus 5.6. Athena: Claude Sonnet, three rounds, stopped at the cap. Clock, my estimate from commit times: P1 25 min, P2 35, P3 110 (90 of them the referee), P4 15. Round 3's prompt gave the commit as its first 12 characters instead of all 40; otherwise it is the printed text.
