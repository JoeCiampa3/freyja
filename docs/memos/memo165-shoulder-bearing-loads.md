# Memo 165: What the shoulder bearings carry, and the smallest ones that can

`STATE: base d2d84c0a21c5 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 5269/5279 | dirty no`

The base is the commit that records the loads. The test count is from the `fy test` before it (1393 passed, 2 failed and 8 skipped in 77 files; 3876 tests reused in 203 files), typed into the line because `docs/STATE.md` is left as main has it. The two failures are the known font tests of the workbench's top bar, which fail only in the cloud.

## Decision summary

- **What this means for Freyja.** One bearing per axis is strong enough. Nothing in the loads asks for a spaced pair. The trouble is room: two strong enough rings on the crossing pitch and roll axes need a joint about 84 mm across, and today's is 58 mm. Joe's worry is right, and the bearings alone show it, before any wheels. The 84 mm is a measurement of today's idea, not a proposal to make the shoulder that big.
- **Joe's guess holds.** The moment sets the size. The arm's radial and axial loads are under 80 N, about 6 to 9 % of what the bearing feels from the arm. Holding 1 kg still gives about 60 % of the peak moment. Quick starts, stops and walking give the rest.
- **One addition to the guess:** the pull of the drive cables is the second load, seven to nine times the arm's own radial and axial load. That part is an estimate, because the wheels are not chosen.
- **The numbers that matter** (at the shoulder centre, 1 kg in the hand, the worst case being walking at 0.5 m/s while moving the arm):

| Axis | Radial | Axial | Moment | Moment 40 mm out | Reference: motor torque on that axis |
|---|---|---|---|---|---|
| Pitch | 58 N | 60 N | **17.7 N m** | 19.0 | 10.8 N m |
| Roll | 79 N | 51 N | **14.6 N m** | 16.5 | 17.4 N m |
| Twist | 63 N | 79 N | **19.1 N m** | 16.6 (down the arm) | 7.9 N m |

- **Whatever axes we choose,** no bearing at the shoulder centre sees more than 82 N or 19.9 N m from the simulated arm. That number survives a change of layout.
- **Bearing pick, changed after Joe read this: two ordinary 6805 ball bearings per axis,** 25 mm bore x 37 mm outside x 7 mm wide each, 20 mm apart, 27 mm long in all. They carry 2.1, 2.7 and 3.1 times the load on pitch, roll and twist. See finding 9.
- **The smallest single rings that are strong enough** (bore x outside x width): 25 x 41 x 8 mm on pitch and roll (THK RB2508, 50 g), 20 x 36 x 8 mm on twist (RB2008, 40 g).
- **Falls are not covered.** The fall cap is 20 kN and these rings are rated 3 to 4 kN. A separate stop has to take falls, as records 0025 and 0037 already say, and it has not been designed.
- **Decided by Joe, 27 December:** the simulated loads go into the repo as a generated file beside the other shoulder data. The cable pull and everything resting on it stay out.
- **What would change the conclusion:** bigger or smaller cable wheels, a stumble or faster walk that beats these loads, or axes that do not cross at one point.

![What loads the bearing](memo165-assets/what-loads-the-bearing.png)

![Strength against room](memo165-assets/strength-against-room.png)

## Findings

**1. The moment is what sizes the bearing.** On a 27 mm rolling circle the arm's moment counts as 1080 to 1410 N of load, and its radial and axial loads together as 85 to 101 N. Largest moment about any direction at the shoulder:

| Case | Moment |
|---|---|
| 1 kg held still, worst pose | 12.1 N m |
| Quick start and stop strokes, 1 kg, 180 deg/s | 18.0 |
| The same strokes, empty, 222 deg/s | 10.4 |
| Simulated movements, standing, 1 kg | 14.6 |
| Simulated movements, walking 0.5 m/s, 1 kg | 19.9 |
| Simulated movements, walking, empty | 10.7 |

These are 20 ms means, as in memo 161. The unaveraged peaks are 101 N and 20.8 N m.

**2. Moving a bearing away from the centre costs little strength.** Each 20 mm along its own axis changes the moment by about 0.6 N m on pitch, 0.8 to 1.4 on roll and 1.2 on twist. Twist gains by moving down the arm. So distance is a question of room, not strength.

| Moment, N m, worse side | 0 mm | 20 mm | 40 mm | 60 mm |
|---|---|---|---|---|
| Pitch | 17.7 | 18.3 | 19.0 | 19.6 |
| Roll | 14.6 | 15.3 | 16.5 | 17.9 |
| Twist, down the arm | 19.1 | 17.8 | 16.6 | 15.4 |

**3. ESTIMATE: cable pull is the second load.** With 48 mm wheels (memo 164) and both strands kept tight, the two strands together pull 450 N on pitch and 724 N on roll. Roll's strands run along the pitch axis, so they also push that 724 N through the pitch bearing. A wheel standing 15 mm to one side of its bearing adds 6.8 N m on pitch and 10.9 on roll, so the wheel should sit in line with the bearing. Joe's idea of using the bearing's housing as the drum does exactly that.

**4. A single ring is strong enough; thin ones are not.** The table gives how many times the load each can carry before its static rating. I asked for 2.

| Bearing (bore x outside x width, mm) | Pitch | Roll | Twist | Outside with housing |
|---|---|---|---|---|
| THK RAU2005, 20 x 31 x 5 | 0.6 | 0.7 | 0.9 | 38 mm |
| THK RB2008, 20 x 36 x 8 | 1.4 | 1.6 | **2.1** | 46 mm |
| THK RAU3005, 30 x 41 x 5 | 1.1 | 1.3 | 1.8 | 48 mm |
| THK RB2508, 25 x 41 x 8 | **1.95** | **2.2** | 3.0 | 51 mm |
| THK RAU4005, 40 x 51 x 5 | 1.7 | 1.9 | 2.9 | 58 mm |
| Kaydon KAA10XL0 four-point, 25 x 35 x 5 | 0.6 | 0.7 | 0.9 | 41 mm |
| Kaydon KAA15XL0 four-point, 38 x 48 x 5 | 1.1 | 1.2 | 1.8 | 53 mm |
| Pair: two NSK 7904C back to back, 20 x 37 x 18 | 2.5 | 3.3 | 3.5 | 43 mm |
| Pair: two 6805, 20 mm apart, 25 x 37 x 27 | 2.1 | 2.7 | 3.1 | 43 mm |

Pitch and roll include the estimated cable pull with the wheel in line. Twist has none, its motor being in the arm. RB2508 on pitch is 2.5 % short of 2 and I report it as such. The back-to-back 7904C set is narrower in diameter than RB2508 and stronger, at 18 mm wide instead of 8.

At 60 mm from the centre RB2508 gives 1.84 on pitch and 1.97 on roll, and RB2008 on twist, down the arm, gives 2.5.

**5. Two strong enough rings on crossing axes do not fit 58 mm.** If one ring sits at the centre, the other has to stand past its housing. Two RB2508 then need the second ring 29 mm from the centre and a joint 84 mm across. Two RB2008 need 77 mm. The only size that fits, 15 x 26 x 5, carries 0.4 of the pitch load. Memo 164 found 85 mm for the crossing wheels, so bearings and wheels ask for about the same joint, and the bearing does not have to add to it if it sits inside its own wheel (an RB2008 with its housing is 46 mm, inside a 48 mm wheel; an RB2508 is 51 mm and is not). I drew no new layout; that waits for Joe.

**6. Twist has room.** Its bearing sits down the upper arm, where about 44 mm is free. RB2008 is 36 mm bare. With THK's least aluminium housing it is 45.6 mm, 1.6 over, so the housing wall has to be shared with the arm's structure.

**7. If the motors push far past the arm's needs, they overload these rings.** Record 0053 lets a motor reach 4 times the arm's peak until one is chosen. RB2508 reaches its static rating when all motors push 2.0 times on pitch and 2.3 on roll at once. The motor choice has to bring a torque limit of about 2 times with it, or the bearing grows to 30 x 55 x 10 mm.

**8. Thin rings come loose, thicker ones can be preloaded.** THK's RAU rings are listed with 0 to 15 um of clearance and no preload. For the 20 mm size that is roughly 0.7 mm of play at the hand (estimate). The RB rings can be ordered preloaded.

**9. Price and machining turn the pick from one ring to a plain pair.** The rings are bare: they need a stiff housing and a clamp flange, and the fit affects how the rollers load up, which Joe doubts their shop can hold. Joe also rules out second-hand bearings, because of counterfeits and used parts sold as new. Prices seen on 27 December 2026:

| Per axis | Price new | Why |
|---|---|---|
| Two NSK 6805 | about 66 USD (33 each) | the pick: common size, preload set by a nut or shims; costs 27 mm of length |
| THK RB2508 ring | 262 USD at a US dealer | strong enough, needs an accurate housing |
| Matched NSK 7904C pair | 302 to 983 USD | stronger, preload ground in, too dear new |

Two such pairs on crossing axes need about 106 mm, more than the rings' 84, so this pick makes room harder. Neither fits 58 mm. The layout has to solve that.

## Where the loads live and how they go stale

- **Where:** `data/shoulder/joint_loads.json`, beside the other shoulder data, not in the upper-arm characterization file. That file describes one segment, whatever drives it. These loads change with the drive axes.
- **What marks it stale:** its hash covers the axis directions, the arm's masses, the design speeds, the payload and the simulated movements. When one moves, `fy test` fails, and `python analysis/shoulder_joint_loads.py --check` names what moved. A test turns the pitch axis and confirms that it is named.
- **How the other files do today:** the shoulder files with an input hash are caught by `fy test`. The simulated movements in `data/shoulder/arm_runs/` are not: they record the controller they came from, but nothing compares it. Their recorded hash already differs from main's controller. I reran all 70 movements on main and the torques are identical, so nothing is wrong today. The app and `thread/STATUS.md` flag none of the shoulder data files.
- **In the repo file:** simulated or computed from sourced inputs only. **Kept out, here and in the project files:** cable pull, motor ceilings, bearing factors, play and life.

## How it was checked

- The moment MuJoCo reports across the shoulder matches the hinge torques to 0.019 N m over all 70 movements (limit set at 0.05, about 0.3 % of the peak).
- The rerun torques equal memo 161's committed ones exactly.
- Holding 1 kg gives 12.074 N m, the figure `demand.json` already had by another route.
- The stroke force matches a numerical second derivative of the arm's centre of mass.
- Six tests, in `tests/test_shoulder_joint_loads.py`.

## Choices I made

- **Static factor 2:** THK prints 1 to 2 for normal load and 2 to 3 for impact. 2 is where they meet.
- **Housing wall 0.6 of the bearing's section height,** THK's least; 3 mm for the pairs.
- **Four-point rings:** the three load shares are added up straight, the careful reading, since Kaydon's three ratings do not hold at the same time.

## Not covered

- Walking at 1.4 m/s, stumbles and falls.
- Life. At the peak load held all the time, RB2508 gives about 2.0 million turns on pitch, against the 0.5 million that a million 1 kg lifts need (estimate). The 50 million arm swings under constant cable pull are not checked and could decide the size.
- Bearing friction and stiffness.
- Maker ratings were read through a tool that summarises web pages. Check them on the maker's sheet before buying.

## My mistakes

- I wrote the tests after the scripts, not first.
- My first message to Joe gave the ring sizes without saying which number was the bore, and Joe read the bores as outside diameters. I then recommended the 7904 pair on surplus prices.
- My first force capture sampled every fourth step and was redone at every step. The forces were also stored transposed at first; both were fixed before any number here.

## Sources

- THK Cross-Roller Ring catalogue: https://rmkmechatronik.de/wp-content/uploads/2024/12/THK-Cross-Roller-Ring-Catalog.pdf
- Kaydon Reali-Slim: http://www.kaydonbearings.com/RealiSlim_open_bearings_KAA_typeX.htm
- NSK 7904C: https://www.nsk.com/engineering/7904c-sp-acbb-st-c.html ; 6805 from the bearing inputs of pull request 103 (NSK brochure).
- Prices: 6805 https://rodavictoriausa.com/producto/6805-zz-nsk-6805zz-single-row-deep-groove-bearing-skf-koyo-61805-2z/ ; RB2508 https://rodavictoriausa.com/producto/thk-crossed-roller-bearings-rb2508-uuc0/ ; 7904C https://www.qualitybearingsonline.com/7904CTRDULP3NSK-Precision-Angular-Contact20x37x9mm/ and https://www.motion.com/products/sku/00115608
