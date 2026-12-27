STATE: base 5645613 (memo 164's branch) | light study asked by Joe, no pull request | tests: see the commit | dirty no

# Memo 166: a shoulder that keeps her shape

**Corrected by [memo 166b](memo166b-slimmer-shoulder.md):** the pictures here hang the arm from the model's joint, 42 mm too far forward, and the drive is now slimmer.

![Her skin over the drive found](memo166-assets/over-the-drive.jpg)

![Her arm against a human's in four poses](memo166-assets/poses.jpg)

## Decision summary

**One layout passes the looks tests I could run, on paper.** It is a pitch and roll drive with cables and wheels inside, and it moves her arm more like a human's than today's design in the raised poses. It does not yet leave the ribs room for a fall onto her side, and that is what would most likely stop it.

- **How it works.** Joe is right that two bearings cannot share one point: with both axes through today's point the arm cannot even hang. The way out is to move both axes about 30 mm in, forward and up from the top of the arm, and to slide the pitch wheel down its axis into the front of the chest, clear of the roll wheel.
- **How it looks.** With the arm hanging, the skin moves out 7 mm on the skin the earlier fits used, and about 21 mm in one place, the fold at the front of the armpit, on her sculpt with the arms lowered. The top picture shows both. Joe judges it.
- **How it moves.** Today's fixed centre already puts a raised arm 8 to 101 mm from a human's, because a human's shoulder blade and collarbone carry the joint. On the 12-person data this layout is nearer when reaching (36 mm against 46), out to the side (53 against 74) and overhead (77 against 101). It is worse for hand to face (26 to 33 against 8 to 29) and in walking (9 to 13 against 0 to 7).
- **Joe's guess about offsets.** Half right. An offset does not compound in most poses and cancel in a few. Its direction decides: about half the directions tried help every raised pose, and the other half hurt them. With the arm near hanging, nearly every offset hurts a little.
- **What fails.** The ribs have to go in 14 mm for the layout itself, and 34 mm to keep today's 45 mm of side-fall travel. With the pitch motor outside the ribs too, that becomes about 53 mm.
- **Bearings.** It has room for the bearing thread's pick, two plain 6805 ball bearings 20 mm apart on each axis. It does not need the crossed roller ring.
- **Found on the way.** The videos draw her shoulders narrower than her sculpt. Even today's 58 mm joint would stick 27 to 33 mm out of the shoulder the videos show.

**Decision for Joe:** does her shoulder still look right over this layout? If yes, I recommend one more study, on the ribs and the side fall, before any part is bought.

**What would change this:** a side-fall answer that needs the 34 mm rib dent, a real skin that will not stretch over the armpit fold, or ropes that will not run through the 25 mm hole in the pitch bearings.

## 1. How her arm moves against a human's

Distance of her shoulder and elbow from a human's with the arm pointing the same way, in mm. The first number uses the 12-person average, the second one recorded person.

| Pose | Today | This layout |
|---|---|---|
| Hanging | 0 / 0 | 0 / 0 |
| Walking, arm back | 0 / 0 | 11 / 11 |
| Walking, arm forward | 7 / 2 | 13 / 9 |
| Reaching forward | 46 / 25 | 36 / 23 |
| Hand to face | 29 / 8 | 33 / 26 |
| Out to the side | 74 / 44 | 53 / 26 |
| Overhead | 101 / 59 | 77 / 33 |

Neither source covers an arm swung back, so the human is taken not to move there. The one-person data stops at about 130 degrees, so its overhead numbers are too small.

![What each offset does](memo166-assets/offsets.png)

These are single gaps of 5, 10, 15 and 20 mm between pitch and roll and between roll and twist, each both ways: 16 in all. In the raised poses 7 or 8 of the 16 bring the arm nearer to a human's with the 12-person data, and 5 to 8 with the one-person data. Walking forward it is 3 of 16, and walking back none.

Moving both axes freely, the best average over all the poses is:

| Largest shift | 12-person data | One person |
|---|---|---|
| None (today) | 41 mm | 23 mm |
| 5 mm | 36 | 20 |
| 10 mm | 31 | 18 |
| 15 mm | 26 | 18 |
| 20 mm | 23 | 18 |

The cost is 2 to 8 mm of extra movement in walking. No offset gets close to a human overhead. Only a moving collarbone would do that.

## 2. How thick looks right

![Today and three thicknesses](memo166-assets/thicker-shoulders.jpg)

This is her sculpt with the arms lowered, then 5, 10 and 15 mm added all round the shoulder. I set no limit.

Her sculpt stands with its arms out. Lowering them leaves a squarer shoulder than a person's, and the videos round it off and narrow it. How far each part would stick out of each version, with 5 mm of cover, arm hanging:

| | Skin the fits used | Sculpt, arms lowered | As the videos draw her |
|---|---|---|---|
| Today's 58 mm joint | 0 (by design) | 0 | 33 mm |
| This layout | 7 mm | 21 mm (front armpit fold) | 25 mm |

The three disagree because nobody has sculpted her with the arms down. The skin the fits use joins the arms-out chest to a hanging arm, so its armpit is fuller than the lowered sculpt's. Memos 152 to 164 use the same skin and share this doubt. Her shoulder with the arms down needs settling once, by Joe, before a fit can be trusted to a few millimetres.

## 3. What fits inside

![The layout inside her](memo166-assets/inside.png)

The notch at the top of the shoulder is the seam between the chest and arm surfaces, not a real gap.

"Lost" is the share of arm directions blocked. All rows include 2 mm of clearance and 5 mm of width for the yoke.

| Drive | Skin out, worst / hanging | Lost | Ribs in | Verdict |
|---|---|---|---|---|
| **Rope wheels, plain 6805 bearings 20 mm apart** | **10 to 11 / 7 mm** | 0 % | 14 to 15 mm | The bearing thread's pick, about 33 USD a bearing. The pictures show this one |
| Rope wheels, bearings touching (7904 pair, 18 mm long) | 7 to 8 / 6 mm | 0 % | 8 mm | Smaller. The matched pairs list at about 302 to 983 USD |
| Rope wheels, crossed roller rings | 5 to 7 / 5 mm | 0 % | 5 to 6 mm | Smallest, dear, needs an accurate housing |
| Bearings alone, no drive | 7 / 6 mm | | | Taking the wheels away saves nothing: the bearings fill the same room |
| Gear reducer (50 mm strain wave) in the roll joint | 6 / 5 mm | 0 % | 4 mm | Fits, but Joe dislikes strain wave gears |
| Worm on the pitch axis | 11 / 11 mm | | | Cannot be pushed back by hand; moves less like a human in one source |
| Push rod along the pitch axis | 18 / 9 mm | | 10 mm | Fails on looks |
| Rod or screw from the upper arm or collarbone | | | | At least 106 mm and 13 mm too long (memo 152) |

How far the axes move matters most (rope wheels, roller rings):

| Axes may move | Skin out | Arm directions lost |
|---|---|---|
| Not at all | arm cannot hang | 19 % |
| 10 mm | 12 mm | 6 % |
| 15 mm | 10 mm | 5 % |
| 25 mm in each of two directions | 5 to 7 mm | 0 % |

Memo 164 was right that both joints fail with the axes at today's centre. This moves the centre.

## 4. What fails or is not settled

1. **Side fall.** Rib dent against the travel left for the arm to move in: 14 mm for none, 31 for 30 mm, 34 for 45 mm (what today's ribs leave), 37 for the 60 mm the design reserves.
2. **Motors.** Lined up outside the ribs, the 69 mm pitch motor needs a 31 to 36 mm dent, or 53 to 56 with 45 mm of fall travel. Otherwise the pitch and roll motors stay in the chest as today.
3. **Raised arm.** If the cover over the joint moves with the arm, the worst pose is 9 mm out on the grid check, not 8. The top picture shows only the hanging arm.
4. **Not in the layout:** the stop that takes a fall, the collarbone mount, the twist motor, the strength of the thin parts, how real skin stretches, and how roll's two ropes run through the 25 mm bearing hole.
5. **Rope life.** Memo 164's estimate of about two months still stands.
6. **Bearing loads.** The bearing study did not run axes that miss the shoulder's centre sideways. This layout does, by about 30 mm, so the 2.1 to 3.1 times margin that thread gives needs a rerun. The torque to hold the arm rises 3 to 4 %: pitch 8.7 to 9.0 N·m, roll 12.1 to 12.4.

## 5. Second checks

| Number | First way | Second way |
|---|---|---|
| Skin out, hanging / worst | 7.1 / 9.9 mm (surface points, 88 directions) | 6.9 / 8.2 mm (1.5 mm grid, 48 directions) |
| Parts running into each other or the arm | none | none |
| Ribs in, no fall travel | 14.3 mm | 14.1 mm |
| Repeat searches from other random starts | 9.9 mm | 10.1, 10.5, 11.1 mm |
| Today's holding torque | 8.68 / 12.06 N·m (adr-0025) | 8.66 / 12.05 N·m |
| Human path | 12-person average | One person: same direction of change in every raised pose, about half the size |

Not refereed.

## 6. My mistakes and choices

- My first thickness pictures used the videos' rounded shoulder, so "+10 mm" was measured from the wrong shoulder. I caught it when the drawn skin came out only 12 mm outside the joint instead of 34, and redrew them on the sculpt.
- My first search left out the ribs, the link to the arm and roll's ropes. I ran it again with them.
- The two human sources differ by up to a factor of two or more. I show both and average neither.
- I scaled the human paths to her size by the distance from the notch of the breastbone to the shoulder, 200 mm.
- The 12-person source averages over directions of lift. The difference between forward and sideways comes from the one-person recording.
- Parts are plain cylinders: 48 mm wheels (3:1 on a 15 mm drum, 1.5 mm rope, memo 164), 27 mm long with the two bearings inside, using the wheel as the housing. Only the rope groove needs the full 48 mm, so a stepped wheel would be a little smaller. The arm is a 24 mm neck, then a 44 mm core.
- The 25 mm limit on moving each axis is mine, chosen before the search, not tuned.

## Sources

- Shoulder centre in 12 people: Zhang et al. 2020, https://pmc.ncbi.nlm.nih.gov/articles/PMC7374450/
- One recorded person: the rmr-solver recordings, https://github.com/ComputationalBiomechanicsLab/rmr-solver, run through Seth's shoulder blade model in OpenSim
- Collarbone and shoulder blade by bone pins, 12 people: Ludewig et al. 2009, https://pmc.ncbi.nlm.nih.gov/articles/PMC2657311/ (agrees in direction)
- Arm poses in daily tasks: Gates et al. 2016, https://pmc.ncbi.nlm.nih.gov/articles/PMC4690598/
- Bearings: memo 165 and its thread. Wheels, ropes and motors: memos 152, 156 and 164.

Scripts and results: `experiments/memo166-shoulder-shape/`. No bone meshes are included.
