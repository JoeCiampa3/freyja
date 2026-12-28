# Memo 129s: She knows where her balance point is

`STATE: base 7c39f5ff44a9 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5228/5319 | dirty yes`

Three tests fail in this run. Two are the known font tests of the workbench's top bar in the cloud. The third counts drawn frames per second (`test_ui_render` g_b8), and passes when it has the machine to itself. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** Imperfect bodies now walk almost as well as the perfect one. With every error switched on at once, 93 of the 100 known bodies manage every task instead of 69, and of 100 bodies she had never met 95 stay up at 1.4 m/s instead of 82. She needs nothing new for it: the same 33 seconds of standing, the same sensors.
- **The tilt was only half of it.** Even told her tilt exactly, she was 2 to 3 mm wrong about where her own balance point is, because her leg sensors and the weights of her parts are a little off too. She measured both already but did not use them. Now she does, and is 0.3 mm wrong instead of 2.7.
- **I was wrong in memo 129r.** I wrote that a sole tips on bumps while she measures. The floor is flat there. A sole tips because the edge that carries more weight sinks in a little, up to 0.7 degrees. She can work that out from the load cells under her feet, and now does.
- **The numbers that matter:**

| | now | memo 129r |
|---|---|---|
| known bodies that manage every task: both walks, circle, four shoves | **93 of 100** | 69 of 100 |
| slow walk, 0.5 m/s | 99 | 87 |
| circle | 97 | 83 |
| fast walk, 1.4 m/s | 94 | 82 |
| all four shoves | 98 | 98 |
| 100 new bodies, fast walk | **95 of 100** | 82 of 100 |
| 50 new bodies with errors 30 % larger, fast walk | 31 of 50 | 18 of 50 |
| mean speed of those that stay up in the fast walk | 1.33 m/s | 1.33 m/s |
| how wrong she is about her balance point, middle of 200 bodies | 0.3 mm | 2.7 mm |
| tilt error, middle of 200 bodies | 0.09° | 0.12° |
| time the controller needs for one answer in the fast walk, on one core of the cloud machine (a real robot allows 2 ms) | 8 ms | not measured |

- **Decisions for you.**
  1. **Merge this?** I recommend yes. Of 700 runs on the known bodies three got worse (bodies 34, 39 and 77 in the fast walk) and 41 got better. No controller file changed.
  2. **What next?** I recommend making the controller fast enough for a real robot. In the fast walk it needs about 8 ms for an answer, and more than 24 ms once in twenty, and a real robot allows 2. Imperfect bodies are no longer the bottleneck: the most that is left to gain there is 5 or 6 of 100. The other choice is to teach her to react better to bumps and slips, which is what still brings her down.
- **What would change the picture.** All of this is simulation. How far a sole sinks in depends on the simulated floor contact; she solves for it herself, so a real rubber sole may differ, but it has to sink in steadily with load, not creep. The weights she finds are right together, not one by one (section 2).

![Bodies that stay up, and how well she knows her balance point](memo129-assets/balance_point_129s.png)

## 1. Why the soles are not level

She finds her tilt from the floor: the floor is level, so her soles are, and her leg angles then give the pelvis. I recorded the true angle of each sole beside what she measured, on 19 practice bodies in 638 places. The soles were tipped by up to 0.7 degrees, on a level floor.

The angle follows the load. Sideways it is 0.0034 degrees for every newton that the outer edge carries more than the inner one; that explains all but 0.03 of 0.19 degrees. Front to back it is 0.0018 degrees per newton, level when the front carries 11 % of the load more than the back; that explains all but 0.02 of 0.13 degrees. So three numbers more are solved for together with everything else, instead of taking the soles as level.

## 2. Why a perfect tilt is not enough

When she stands, her balance point has to be over the middle of the pressure under her feet. A tilt error, two hip sensors off by a tenth of a degree and a left arm that is heavier than she thinks all move it sideways by the same few millimetres, and standing cannot tell them apart. What standing does tell her exactly is their sum.

| sideways error of her balance point, 19 practice bodies | mm |
|---|---|
| told her true tilt | 2.2 |
| told her true tilt and true leg angles | 2.3 |
| corrected by what she measures: tilt and legs, not weights | 2.2 |
| corrected by what she measures: tilt, legs and weights | 0.24 |

**What she does not learn is any single weight.** The worst part of a body was 25 % off before with the larger errors, and it is still about 25 % off after. The weights are only right as a whole, for standing. That is what the balance needs, but these numbers must not be used as a weighing of her parts.

The correction sits between her sensors and the controller, as before. New is that the controller starts with a model of her that weighs what she measured. No controller file changed, so the gates of memo 129r still hold.

## 3. What brings her down now

I took the practice bodies with errors 30 % larger that still fall, and told the controller the true tilt, angles, weights and motor strengths.

- **Slow walk (0.5 m/s): bumps.** Four of 24 fell. Told every true value, three of them still fell. With the bumps gone, all three walked.
- **Fast walk (1.4 m/s): slippery floor and bumps.** Eight of 24 fell. Told every true value, six still fell. Two of those walked once the bumps were gone. The other four are the four bodies with the most slippery floors, friction 0.37 to 0.39, and they fall with the bumps gone or with full-strength motors as well. Every body with friction over 0.45 and bumps under 7 mm stayed up.

So better measuring can add at most two of 24 here. The next gains are in how she reacts to a foot that lands higher, lower or slips.

## 4. The 200 bodies

- **Known bodies, task by task**, now and before: slow walk 99 and 87, circle 97 and 83, fast walk 94 and 82, shoves 98 and 98. The circle to the left, which was worse before (37 of 50), is now as good as to the right: 49 and 48 of 50.
- **Who still falls.** Eleven of the 200 bodies fall in the fast walk. Four of them (54, 79, 119 and 160) had to step before they could measure anything, so they walk uncorrected. Of the other seven, five have bumps over 7 mm.
- **Three known bodies and one new one fall now and did not before** (34, 39, 77 and 116). All four have bumps over 7 mm. In the other direction 15 known and 14 new bodies fell before and stay up now.
- **With errors 30 % larger, 31 of 50 stay up instead of 18**, and nobody got worse. The 19 that fall fit section 3: ten could not measure themselves at all, because they had to step at the first try. The other nine all have friction of 0.41 or less, or bumps over 9 mm.
- **The forward hips** are measured as well as before: 0.7 % wrong in the middle known body, 0.8 % in the middle new one.
- **The tilt itself got only a little better**, from 0.12 to 0.09 degrees. The gain comes from the balance point.

![One body before and after](memo129-assets/balance_point_walk_129s.webp)

*Known body 24 in the slow walk. Left with the old measuring, she falls after 8.9 seconds. Right with the new one, she finishes.*

## 5. How it was done

- **Tolerances I chose.** How far a sole may tip per newton before it is measured: 0.005 degrees sideways, 0.003 front to back, 0.0003 per newton on the whole foot. These are rounded up from the first three practice bodies and were not tuned after that.
- **Bodies.** Everything was built on practice bodies (1020 and up). The 100 known and 100 new bodies were run once, at the end.
- **Not run again:** the gates, the experiments and the shove map, because none of their inputs changed (`fy test` checks that).
- **Check:** the committed code repeats the trial walk of practice body 1050 exactly (27.46 s, 1.345 m/s).

## 6. My mistakes

- Memo 129r, section 5: the sole that tips "on a bump". See above.
- I expected the slow walk to gain most, because true tilt had helped three of four fallen bodies there. On the 24 practice bodies with larger errors it gained only one, and I nearly concluded that it does not help there. On the 100 known bodies it gained twelve. With larger errors other things bring her down first.
- My first version of the new test compared data in which the made-up body speeds up without the floor pushing it, so the solver looked wrong when the test was. The poses in the two new tests now stand still.
