# Memo 129u: She feels bumps and slippery floors through her feet

`STATE: base f52ffcabccaf | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5335/5425 | dirty yes`

Two tests fail in this run, the known font tests of the workbench's top bar in the cloud. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** Bumps and slippery floors rarely bring her down any more at 1.4 m/s. Before, a flat floor with little grip or bumps of 15 mm did so every time. It costs nothing in the motors. What it does not do is help bodies with much larger errors.
- **What she does differently.** She used to believe that the floor is level and has good grip. Now each foot that carries weight tells her how high the floor is under it, a foot that slides tells her the floor is slippery (in the slow walk only a slide over 13 mm), and when a hole tips her forward she puts the next foot down sooner. Nothing new is needed on the robot: she uses the load cells in her feet, her joint sensors and her tilt sensor.
- **The numbers that matter:**

| stays up | now | memo 129t |
|---|---|---|
| 1.4 m/s on 10 mm bumps, floors never used before | **12 of 12** | 7 |
| 1.4 m/s on 15 mm bumps | **10 of 12** | 0 |
| 1.4 m/s on a flat slippery floor, friction 0.30 to 0.40 | **12 of 12** | 0 |
| 100 new imperfect bodies at 1.4 m/s | **97** | 92 |
| 100 known imperfect bodies, every task | 95 | 92 |
| 50 new bodies with errors 30 % larger, at 1.4 m/s | 29 | 29 |

For comparison: US tile standards ask for a friction of at least 0.42, measured wet, where people walk on wet tiles ([Daltile on ANSI A137.1](https://daltile.com/DCOF)). So 0.30 to 0.40 is a floor that would fail that test.

- **Decisions for you.**
  1. **Merge this?** I recommend yes. All seven gates pass at both timesteps, and the worst load on every joint stays the same to within 1 %.
  2. **What next?** I recommend standing up from a chair and climbing stairs. Your roadmap wants the motors sized for both, no gate contains them yet, and they probably ask the most of the knees. The other choice is to work on what still brings her down: sideways falls in the slow walk on 15 mm bumps, and bodies with a weak sideways hip.
  3. **Not a question, only a notice:** when the new body model (270 mm upper arm) is on main, I set the arms to hang 8 degrees outward, as you chose, and run every gate and body on it. That comes before anything else.
- **What would change the picture.** All of this is simulation. The bumps are smooth, about as long as her foot, and each foot stands on one tilted patch, not on an edge or a pebble. A rubber sole on a wet floor may start to slide more gently than here, and then she notices it later.

![Floors and bodies on which she stays up, before and now](memo129-assets/floors_129u.png)

## 1. Why she fell on bumps

Bump heights in this memo are from the lowest to the highest point of the floor.

**The toe that was still on the floor.** When a foot leaves, it rolls over its toe. Her plan takes that toe as off the floor once its tip is 5 mm above it. On a bump the foot stands a few millimetres higher or tilted, so the tip passed 5 mm while the toe still carried 200 to 300 N. The plan then pushed with a leg it believed to be in the air. Now a sole that carries at least 30 % of her weight tells her the slope and height of the floor under it, within about 30 ms, and the 5 mm count from the floor under that toe.

**The next foot came too late.** A hole tips her forward. In one typical fall she went from 1.4 to 1.8 m/s in three steps: each step was longer, but landed on time for a normal walk, which was too late. Now, when her balance runs more than 2 cm ahead of the plan, the next step comes sooner, by up to 25 %. This is only for the fast walk.

**The slow walk still falls sideways.** On the floors where the slow walk fails, she mostly tips to the side: after one step that lands too wide, the next foot lands 3 to 6 cm too close to the middle, and she falls over it. Neither fix above reaches that, and I have not solved it.

## 2. Why she fell on slippery floors

Her plan counts on a friction of 0.6. Below about 0.45 the foot slid, and she kept pushing as if it held.

- **Always planning for a slippery floor is worse.** With 0.35 all the time she stayed up on only 2 of 12 floors with 15 mm bumps and good grip, because she then has less force left to catch herself.
- **So she starts out trusting the floor and changes her mind.** The first time a loaded foot moves faster than 5 cm/s for three control steps (6 ms), she plans with 0.35 until she stops. Then she manages both kinds of floor. On a flat floor with friction 0.35 she notices about two seconds after she sets off; on the same floor with good grip she never does.
- **In the slow walk, small slides don't count.** On 10 mm bumps with friction 0.35 her feet slide up to 12 mm at a time in the slow walk, and she stays up. In the five walks I measured that ended in a fall, three circles and two fast walks, the longest slide was 30 to 177 mm. So at 0.5 m/s she reacts only once a foot has slid 13 mm. This falls to nothing at 1.2 m/s, where the first small slide is already the start of a fall.
- **She does not measure the friction itself.** I tried, from the forces while sliding. It came out as 0.2 on a floor of 0.35, and she fell because she barely dared to push.

## 3. Floors she had not practised on

An otherwise perfect body, on floors 400 to 411. Nothing was chosen on them, and they first ran after the controller was fixed.

| | floor | stays up now | memo 129t |
|---|---|---|---|
| 1.4 m/s | 5 mm bumps, good grip | 12 of 12 | 12 of 12 |
| 1.4 m/s | 10 mm bumps, good grip | 12 of 12 | 7 of 12 |
| 1.4 m/s | 15 mm bumps, good grip | 10 of 12 | 0 of 12 |
| 1.4 m/s | 20 mm bumps, good grip | 4 of 12 | 0 of 12 |
| 1.4 m/s | 10 mm bumps, friction 0.35 | 11 of 12 | 0 of 12 |
| 1.4 m/s | flat, friction 0.45 | 4 of 4 | 4 of 4 |
| 1.4 m/s | flat, friction 0.30 to 0.40 | 12 of 12 | 0 of 12 |
| slow walk | 15 mm bumps, good grip | 6 of 12 | 2 of 12 |
| slow walk | 10 mm bumps, friction 0.35 | 12 of 12 | 12 of 12 |
| slow walk | flat, friction 0.30 | 4 of 4 | 4 of 4 |
| circle | 15 mm bumps, good grip | 11 of 12 | 6 of 12 |
| circle | 10 mm bumps, friction 0.35 | 9 of 12 | 10 of 12 |
| circle | flat, friction 0.30 | 4 of 4 | 0 of 4 |

**On bumps that are also slippery the circle has not got better:** 9 of 12 now, 10 before. On floors 300 to 311 it was 11 and 9 with the second version, so I see no difference there. Everywhere else she does as well as before or better. One floor in twelve more or less is chance.

![Before and now on a slippery floor](memo129-assets/slippery_floor_129u.webp)

*A flat floor with friction 0.35, at 1.4 m/s. Left, the controller of memo 129t slides and falls after 6.6 seconds. Right, she feels the slide and finishes the walk.*

## 4. The imperfect bodies

Each body has all errors at once, measures itself while standing, and walks on its own floor, with friction from 0.5 to 1.0 and bumps up to 10 mm.

| bodies that stay up | now | memo 129t |
|---|---|---|
| 100 known bodies, every task | 95 | 92 |
| at 1.4 m/s | 96 | 94 |
| circle | 98 | 97 |
| slow walk | 97 | 97 |
| standing shoves | 98 | 98 |
| 100 new bodies, at 1.4 m/s | 97 | 92 |
| 50 new bodies with errors 30 % larger, at 1.4 m/s | 29 | 29 |

Of the known bodies, 19, 34 and 39 now finish the fast walk and 71 the circle; 73 falls in the fast walk and did not before. To see what is luck, I walked the nine bodies that differ at 1.4 m/s, known and new, from five other starts: 38 of 45 walks stay up now, 24 with memo 129t's controller. Body 73 stays up in 3 of 5 now and 5 of 5 before, so it may really be a little worse; 34, 128 and 179 never made it before and make 11 of 15 now. Body 71 finishes the circle in 5 of 5, before in none. Bodies 54 and 79 fall in everything, now as before: they have to take a step before they can measure themselves.

**With errors 30 % larger there is no gain: 29 of 50, as before.** Six bodies got better and six got worse. From three other starts these twelve stay up in 23 of 36 walks now and 20 of 36 before, so that is luck and not a gain. The floor is not the main problem of these bodies: 8 of the 21 that fall walk on nearly flat floors (bumps under 5 mm) with friction above 0.45. With memo 129t the bodies that fell had more slippery floors than the others. That link is gone now, and what goes with a fall most, though loosely, is a weak sideways hip motor. The simulation itself broke down in one of the 21 (body 146), and I count that as a fall. With memo 129t's controller that happened once too, in body 116 of the new ones.

**The first version was worse in the circle, and I replaced it.** It also turned each sole towards the slope it felt. In the known bodies' circles, 14 and 20 fell and had not before. From five other starts they fell in 6 of 10 circles, with memo 129t's controller in none of the 8 I ran. Switching the parts off one by one showed that turning the soles was the cause. With only the felt height (the second version) they stay up in 10 of 10, and the fast walk is about as good:

| fast walk, 28 practice bodies, all with bumps of 7 mm or more | first start | second start |
|---|---|---|
| second version: height only | 26 | 25 |
| first version: soles turned to the slope too | 26 | 27 |
| first version without the quicker step | 22 | not run |
| memo 129t | 23 | not run |

**The second version was worse in the slow walk, and I corrected that too.** It reacted to every small slide in the slow walk as well. On floors 300 to 311, 10 mm bumps with friction 0.35, she stayed up on 7 of 12, with memo 129t's controller on 12 of 12. Without that reaction she stayed up on 25 of 25 practice floors. With the 13 mm rule the slow walk manages 24 of 24 new practice floors, and the fast walk 7 of 8 instead of 6 of 8.

## 5. The gates

All seven gates pass at both timesteps. The hidden cases differ from memo 129t's, because their seed follows the version.

**The motor sizing does not move.** Over all gates together, the worst torque of every joint is the same as in memo 129t to within 1 %, because it comes from standing and catch steps on a level floor, where nothing changed. In single gates a few small torques moved, the most in the sideways ankle in the fast walk, from 17.4 to 18.8 N m held for 20 ms.

## 6. How it was done

- **Numbers I chose**, all on practice floors 200 to 211 with bumps of 10 to 20 mm and friction 0.3 to 1.0: 30 ms and 30 % of her weight for feeling the floor, 5 cm/s for 3 control steps for a slide, not counting the first 40 ms after a landing, friction 0.35 after a slide, 3 % sooner per centimetre beyond 2 cm, at most 25 %. The 13 mm are just above the longest slide I saw in five slow walks and two circles that stayed up (12 mm); in the five that fell it was 30 mm or more. I also tried 8 mm in the slow walk (1 of 3 floors) and planning with 0.45 instead of 0.35 (circle on friction 0.30: 3 of 4 instead of 4 of 4). With the first version I also tried 3 cm/s for the slide, and friction 0.30 after it: each stayed up on 6 of 8 floors instead of 7, which is no real difference.
- **The controller is as quick as before.** Side by side on the same cloud machine, one answer in the fast walk takes 1.9 ms in the middle with both versions, one in twenty over 2.9 ms (2.8 before), the slowest 5 ms. This machine is faster today than in memo 129t, where the middle was 2.9 ms.
- **No gate, no limit and no model file changed.** Standing and catch steps use none of this.
- **Bodies.** The practice bodies are numbers 1300 to 1381. The first version also ran on the 100 known and 100 new bodies in the fast walk (94 and 96 stayed up), and the second on all of them (95 of the known managed every task; 97 of the new stayed up). The falls in the known bodies' circle and on floors 300 to 311 led to changes, so those are no untouched tests any more. The final floors, 400 to 411, are, and nothing was chosen from the new bodies.

## 7. My mistakes

- I first blamed the knees for the falls on bumps, because their torque was high just before. The test for that switched off the limits of other joints too. Done properly, stronger knees change nothing.
- I first built two more things in: taking the load on a toe into account directly, and lowering a late foot faster. Without them she did as well or better, so they are out.
- When three known bodies (48, 59 and 73) fell in the fast walk with the first version, I first concluded that the quicker step was to blame, because without it they stayed up in nine of nine walks. But I had picked them because they had fallen. The practice bodies, which nobody picked, showed the opposite.
- I then guessed that a tipping foot passes for a sloping floor, and let her stop learning the slope once the foot has settled. That made the circle worse, 0 of 10.
- The trial gates and the official gates passed with the first version, circle included. They run on a level floor and cannot show this weakness. Only the 100 bodies did.
- The second version's flaw in the slow walk showed only on the fresh floors, and I ran those last. So the gates and the bodies had to run a third time. From now on fresh floors come right after the gates, in every walk.
