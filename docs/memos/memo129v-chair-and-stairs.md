# Memo 129v: She stands up from a chair and climbs stairs

`STATE: base e9f01f2a30d0 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5401/5492 | dirty yes`

Three tests fail in this run: the two known font tests of the workbench's top bar in the cloud, and one timing test that passes when it runs alone. The rest of the gap is skipped tests and expected failures. Dirty is this memo and the results, not yet committed.

## Decision summary

- **What this means for Freyja.** She stands up from a chair, sits down again, and walks up and down stairs without a hand rail. Going down stairs asks more of her knees than anything but catching herself from a shove. The sideways ankles need 27 N m on stairs, more than in any earlier task (20 in turning). Everything else stays at or below what the fast walk or a catch step already needs.
- **The numbers that matter**, torque held for 20 ms, in N m:

| | chair | stairs up | stairs down | walking at 1.4 m/s | people on stairs, up / down |
|---|---|---|---|---|---|
| knee | 86 | 102 | **150** | 129 | 61 / 45 |
| forward hip | 87 | 102 | 138 (her limit) | 138 (her limit) | 47 up |
| ankle | 19 | 103 | 94 | 121 | 78 / 67 |
| lower back | **139** | 81 | 90 | 60 | not measured there |
| sideways hip | 4 | 87 | 74 | 76 | 29 / 53 |
| sideways ankle | 0.3 | 27 | 26 | 16 | not listed |

The largest of both stairs and all three seats. People's numbers are the mean peak moments per kilogram of body weight in [this study](https://pmc.ncbi.nlm.nih.gov/articles/PMC9219291/table/tbl3), times her 64.9 kg.

- **How weak may the motors be?** With at most 125 N m at the knees she still gets down both stairs, with 110 she falls. The forward hips may be as weak as 95 N m on stairs. I tried one joint at a time, and only on the perfect body; imperfect ones need some reserve.
- **Imperfect bodies.** All of the 24 I tried manage the chair and both ways on the stairs. At first 6 of 24 fell going down, and 2 of 24 while sitting down. The walks are about as good as before: of 100 known bodies 92 manage every task (95 before), of 100 new ones 96 stay up at 1.4 m/s (97 before), and of 50 with larger errors 36 (29 before).
- **Decisions for you.**
  1. **Merge this?** I recommend yes. All gates pass at both timesteps, and the motor sizing of the old tasks does not move.
  2. **Which pass limits for the chair and the stairs?** They are on the card in the thread. I recommend: the three seat heights and the ordinary stairs become gates, the steep stairs stay a report.
  3. **What next?** I recommend writing record 0054, which your roadmap has waiting: the controller's loads become the basis for sizing every joint. The controller now covers standing, shoves, walking, turning, carrying, the chair and stairs. You said at the start that this is what it is for.
- **What would change the picture.** She is told where the chair and the first step are, and how high the steps are. Nothing here finds them with a camera. A step told 1 cm wrong is fine, 2 cm is not.

![What the chair and the stairs ask of each joint](memo129-assets/loads_129v.png)

## 1. The chair

![Standing up and sitting down](memo129-assets/chair_129v.webp)

She sits on seats of 40, 43 and 46 cm, the usual height of dining chairs ([IKEA gives 40 to 48 cm](https://www.ikea.co.id/en/inspirations/dining-chair-size-guide-for-your-home)). Her arms hang and don't push. All 9 runs work, at both timesteps.

- **She rises in 1.7 s and sits down in 1.2 s.** She leans forward and leaves the seat while her weight is still behind her feet, with enough speed to carry on over them, as people do. With her weight over her feet first she would have to lean her chest 80 degrees.
- **The lower back works hardest, 139 N m**, because it holds the leaning trunk. That is below the 208 N m of the hardest catch step.
- **She lands softly**, at 5 cm/s or less.
- **What she can't do.** Below about 38 cm, or with her feet too far in front, there is no way up without swinging, and she refuses instead of trying.

## 2. The stairs

![Up and down the ordinary stairs](memo129-assets/stairs_129v.webp)

Four steps, one foot per step, no rail. Ordinary stairs are 17 cm high and 29 cm deep. The steep ones, 19.6 and 25.4 cm, are the steepest the US home building code allows ([Boise's leaflet](https://www.cityofboise.org/media/14405/437-treads-risers_march-2022.pdf)). All 12 runs work, at both timesteps. She takes 1.05 s per step; people take about 0.6 s.

**Going down is the hard way.** She lands on the ball of the foot and lets herself down with the knee that stays behind. That knee holds 150 N m, about three times what a person's does. I see three reasons, and measured only the first: she leans her pelvis 42 degrees forward (at 8 degrees the knee needed more and she landed with 1.9 times her weight). She is slower, so she stays longer on a bent knee. And she has no rail.

**How weak the legs may be**, perfect body, one start each:

| | ordinary, down | steep, down | steep, up |
|---|---|---|---|
| knees at most 140 N m | works | works | works |
| 125 | works | works | works |
| 110 | falls | falls | works |
| forward hips at most 110 | works | works | works |
| 95 | works | works | works |

**What is not clean yet.** In one of three starts on the steep stairs up, one ankle goes 1.9 degrees past its stop for 0.06 s, and the knee reaches its limit of 158 N m for a moment. Going down, one toe goes 1.8 degrees past its stop for 5 ms. The toes have no motor, only a spring. The gates allow 1 degree.

## 3. Imperfect bodies

The perfect body had passed everything before I tried the imperfect ones, and they showed four weaknesses. Each body has all errors at once except bumps, and measures itself while standing first.

| bodies 0 to 23 | at first | now |
|---|---|---|
| chair, up and down | 2 of the first 8 | 24 of 24 |
| stairs up | 24 of 24 | 24 of 24 |
| stairs down | 18 of 24 | 24 of 24 |

- **Her lower back was never measured.** Her pelvis is light and sits between the hips' and the back's torques. When the back is a few percent weaker than she thinks, it tips by 25 to 30 degrees while she rises. She now measures the back like the legs while she stands, to within 3 %. All six bodies I had seen fall stood up once told the true value.
- **On the way down the heel must be down before the weight comes.** If the weight came while the heel was still a millimetre up, the floor pushed her back at the ball of the foot, and she tipped over backwards. Now the ankle first puts the heel down.
- **Small errors grow while she stands on one foot.** So with both feet down she now waits for her weight when it lags, and hurries when it is ahead.
- **On slippery floors her feet slid away as she sat down.** Once the seat carries her, her feet are light, and she pushed them sideways as if they were not. On the two most slippery floors, 0.51 and 0.53, they slid 15 cm and she fell off the seat. She now counts on less grip there.

**Steps that are not as high as she was told.** She is told one height for all steps. If it was 5 mm wrong she fell in half of the runs, because after four steps that adds up to 2 cm. Now each foot that carries her tells her how high its step really is:

| told wrong by | before | now |
|---|---|---|
| 5 or 10 mm in height | 2 of 8 | 8 of 8 |
| 20 mm in height | not run | 2 of 4 |
| 1 or 2 cm in where the stairs begin | 8 of 8 | 8 of 8 |

On imperfect bodies the toes brush the next step lightly on the way up, with 9 to 19 N, on 22 of 24 bodies, and go 1 to 5 degrees past their stop. Nobody falls over it. If the stairs begin 1 or 2 cm nearer than she was told, she brushes them harder, with up to 190 N going down.

## 4. The gates and the 100 bodies

All seven gates pass at both timesteps (the harness, standing, catch steps, slow walk, fast walk, turning and carrying). The worst torque of each joint over all of them is the same as in memo 129u. The hidden cases differ, because their seed follows the version.

| imperfect bodies that stay up | now | memo 129u |
|---|---|---|
| 100 known bodies, every task | 92 | 95 |
| at 1.4 m/s | 95 | 96 |
| slow walk | 98 | 97 |
| circle | 95 | 98 |
| standing shoves | 98 | 98 |
| 100 new bodies at 1.4 m/s | 96 | 97 |
| 50 new bodies with errors 30 % larger, at 1.4 m/s | 36 | 29 |

The walks themselves have not changed, only what each body measures about itself. Every joint is measured as well as before or slightly better. Still, five of the known bodies came out differently: 30, 35, 71 and 91 fall now and did not before, and 21 no longer falls. To see what is luck, I ran those five from four other starts:

| | now | memo 129u |
|---|---|---|
| 71, circle | **0 of 4** | 4 of 4 |
| 35 and 91, circle | 7 of 8 | 8 of 8 |
| 30, at 1.4 m/s | 4 of 4 | 4 of 4 |
| 21, slow walk | 3 of 4 | 3 of 4 |

So body 71 is really worse. Her circle is on a knife's edge: with memo 129t she always fell, with 129u never. Her right forward hip was measured almost exactly right last time, by luck, and is 0.8 % off now. Because I had picked those five for being different, I also ran the circle with 40 new bodies that nobody picked: 39 stay up now and 38 before. So the circle has not got worse in general.

With errors 30 % larger, 36 of 50 stay up, 29 before. Nine bodies got better and two worse. Pure luck would give a split that uneven about once in 15 tries, so knowing her back's strength probably helps there, but I have not proved it.

## 5. How far to trust it

- **The seat is simpler than a chair.** Its front edge lies under her hip joints, so her thighs carry nothing. That makes the loads a little too high, which is the safe side.
- **Her soles creep** about 5 mm per rise without a force on them. This comes from how the simulator holds a contact, not from her.
- **The solver has no answer now and then**, at most 5 of about 4,500 control steps in one run. Then she drops a rule for that step, first the ankles' stop.
- **The numbers I chose** are in `sim/scenarios/proto/chair.yaml` and `stairs.yaml`, each with its reason; those marked BY TRIAL were tried in simulation. No gate, no limit and no model file changed.

## 6. My mistakes

- **I told you that neither task needs stronger legs than walking.** That is wrong for the knees going down: 150 N m held against 129. It is true only in the sense that she stays inside the knee limit I gave her for the fast walk, 158 N m.
- I started the long official runs three times before I tried imperfect bodies. All three were wasted.
- For the falls at the chair I first suspected the seat, the joint stiffness, the plan and the solver. None of it was the cause. Telling her the true strength of single joints, one at a time, found it in minutes.
- For the falls down the stairs I first tried weaker knees, more grip at the toes and waiting before each step. Comparing the forces she plans with those the floor really gives showed the heel at once.
- My first test for the heel passed even without the fix, because I had switched off only half of it.
