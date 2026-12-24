# dg-016-shoulder-rework: report

![The three places tried for the shoulder motors](package/figures/layout.png)

## Decision summary

- **Answer to the ticket: disproven at today's shape.** No layout takes a shoulder motor out of the ribcage with every path worked out.
- **The nearest way out of the ribs** is one 69 mm motor per side behind the shoulder, beside the fall path. It is about 3 mm short today and fits
  with the ribs moved in 10 mm. Its straight line to the joint is clear and stays outside the ribs.
- **That motor's catch.** It carries roll only if the cable path loses 10 % or less (this study's estimate: 20 %), or pitch only with a slower
  arm. It is rated at 24 V only.
- **A motor right at the shoulder, in the fall's way, is out.** It is 2 mm short, and the joint could then move 1.5 to 5 mm in a side fall instead of 45.
- **The best improvement that needs no shape change:** one motor type (AKE80-8, 87 mm) for pitch and roll, on open cables instead of
  Bowden conduits. 0.38 l and 1.14 kg per side against 0.79 to 0.86 l and 1.69 to 2.34 kg. The motors stay inside the ribs and their routes are not designed.
- **Roll screws are out:** in the collarbone at least 13 mm too long and in the arm's way; in the upper arm at least 106 mm too long.
- **Cable ball and socket is out:** the best found holds 88 % of the poses.
- **Two findings against the accepted design:** the joint ball meets the ribs after 45 mm in a side fall (60 reserved), and yaw's motor is run at 48 V on a 24 V rating.
- **What would change this:** a measured cable-path efficiency, or a ribcage that comes in about 10 mm behind the shoulders.

## Results, ranked

| Layout | Fits today | Loads | Fall | Path | Verdict |
|---|---|---|---|---|---|
| Two AKE80-8 inside the ribs, open cables | yes, by 0.1 to 0.3 mm | pass (u 0.87, 0.72); pitch fails at 0.70 efficiency | unchanged | lines of sight only; roll's touches the arm's sweep | **pursue** as a volume and mass saving |
| One AKE60-8 behind the shoulder | 3.0 mm short; +1.2 with the ribs in 10 mm | roll needs efficiency 0.90; pitch needs a slower arm | keeps the full stroke | line of sight clear by 16 to 20 mm | **park** |
| AKE80-8 at the shoulder, in line with the fall | 2.0 mm short | pitch passes | 1.5 to 5 mm left of 45 | short loop | **drop** |
| Roll screw in the collarbone | 12.9 mm too long, 11 to 15 mm into the arm's sweep | pass | takes the stroke | turn onto the pitch axis is blocked | **drop** |
| Roll screw in the upper arm | 106 to 127 mm too long before the elbow | pass | no effect | short | **drop** |
| Ball and socket on cables | outside the skin in most poses | 84 to 88 % of poses | not checked | search only | **drop** |

Wider arm, +10 and +20 mm: nothing at the shoulder gets better. If the arm's hard core grows with it, the fit in the fall's way gets 1.0 and 1.4 mm
worse (review 3's figures) and the inside motors' lines come 3 and 7 mm closer to the arm. The upper-arm screw still does not fit.

## Smaller pitch motors and what each costs (Joe's added question)

Today: 1 kg in the hand at 180 deg/s, empty arm at 331.8 deg/s. Range is not affected; a cable loop does not care about range.

| Motor | Size | Mass | What she keeps | What she loses |
|---|---|---|---|---|
| AKE80-8 | 87 x 32 mm | 570 g | everything | nothing |
| AKE60-8, two cable stages | 69 x 25 mm | 260 g | 1 kg | empty-arm speed 332 to 180 deg/s (46 % slower); needs efficiency above 0.80 |
| same | | | empty-arm speed 222 deg/s | half the payload (0.5 kg) and a third of the speed |
| AKE50-8, two cable stages | 61 x 22.5 mm | 190 g | empty arm at 222 deg/s | all payload |

No other smaller motor in the catalog carries any of these rows, except the bare RI85, which carries no payload.

## What failed and why

- Everything outside the ribs competes with the fall stroke. A hard motor in line needs 85 to 92 mm between joint and ribs; there are 45.
- The arm sweeps both ends of the pitch axis and 79 % of the joint ball, so cables can only enter near the collarbone and must turn inside the 58 mm
  ball. Nobody has drawn that, for this study's layouts or for the baseline.

## Next checks

1. A bench measurement of an open cable path's efficiency, with the twisted pair in it. It decides the pitch margin and whether the 69 mm motor can carry roll.
2. A to-scale layout of the inside of the joint ball.

## Cost of each negotiable touched (reported, none pulled)

| Item | Gains | Gives up |
|---|---|---|
| Ribs in about 10 mm behind the shoulder | room for one 69 mm motor per side outside the ribs; 61 mm of fall travel instead of 45 | chest volume, up to 0.28 l per side at 15 mm if the whole wall near the shoulder moves; a local dent was not tried |
| Arm speed or payload | a pitch motor at half the volume | see the table above |
| Upper arm +10 to +20 mm | nothing at the shoulder | looks; closer lines |

The first two are new for `docs/levers.md`; this run may not edit that file.

## Questions for Joe

1. Drop the three ideas that cannot fit (motor in the fall's way, both roll screws) and the cable ball and socket? Recommend yes.
2. Take one motor type on open cables as the shoulder's direction, starting with the cable bench measurement? Recommend yes.
3. When the ribs are next changed, test a 10 mm dent behind each shoulder? Recommend yes, as a test and not a commitment.

## Athena's final verdict table (round 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | rerun: 44.8 mm radius, 22.1 mm medial, ball 6.2 mm past; second pocket declared unsearched |
| C2 | upheld | rerun 45.0 mm; 1.25 x 540 / (0.6 x 0.04275) = 26.3 kN; with the [design] 2 mm rib gap |
| C3 | upheld | rerun: 25.98 deg, 32.2 to 50.2 mm, 20.8 %, 37.2 and 59.9 deg |
| C4 | upheld | rerun: 0.794 / 0.860 l, 1690 / 2340 g; memo 148's figure is declared unchecked |
| C5 | weakened | 0.689 / 1.111 / 0.877 reproduce, but the cited card still marks baseline S3 pass = false on the frozen-drum row |
| C6 | upheld | pitch_bowden and roll_bowden both r_cap 28.936; preload 280 N set against the check in the drive file |
| C7 | upheld | rerun: 0.853, 0.871, 1.029; efficiencies assumed |
| C8 | upheld | rerun: 1.104, 0.972, 0.722, 0.769, 0.751 |
| C9 | upheld | 0.380 l, 1140 g against 0.794 to 0.860 l, 1690 to 2340 g; motors only |
| C10 | weakened | does not fit with mounts holds, but best margin is -2.1 mm, not -6.2, and the bare motor fits (+1.5) |
| C11 | refuted | at the refined place the bare motor clears the ball by 0.9 mm with 1.5 mm of travel (5.0 at the bare optimum); overlap with mounts 2.1, not 6.1 |
| C12 | weakened | "does not rescue" holds; the 87 mm fits from about 8 mm relief, travel 9.0 / 21.5 not 6.5 / 16.0, so caps about 131 / 55 kN not 182 / 74 |
| C13 | weakened | reproduces at the package's places; at better places riding travel is 9.0 / 15.5, not 6.0 / 17.5 |
| C14 | upheld | rerun: 0.99 / 0.51 mm, 16.5 deg, 1.7 mm; zero differential by symmetry |
| C15 | upheld | rerun: 90.4 to 124.2 mm against 77.5, sweep -11.4 to -15.5; the length allowances are [design] |
| C16 | upheld | rerun -10.1, 0 of 24; my stations 30 to 50 mm clear by at most 1.1 mm, still under 3 |
| C17 | upheld | rerun: 101.1, 205.8 to 257.1 over, 0 / 12 / 106 mm; the yaw unit plus bearing alone is also 2.9 mm over |
| C18 | upheld | rerun identical: 6 / 11 / 12.5 % plain, 57 / 84 / 86 % winding; a search, stated as such |
| C19 | upheld | rerun 86.5, 87.4, 88.3 %; hanging arm 0 of 9 twists recomputed; 127 to 159 mm |
| C20 | upheld | rerun: +0.1 / +0.3, 160.5 / 142.0 mm, twins 16.6 / 74.0; "does not clearly miss" is stated |
| C21 | upheld | rerun matches; correctly says no path exists |
| C22 | weakened | negative stands; pocket is 2.1 short not 6.2, behind-shoulder 3.0 not 4.0, so the "best first" order of those two is wrong |
| C23 | weakened | other rows reproduce; pocket row is -2.1 / -3.1 / -3.5 at refined axes, so a wider arm does cost pocket fit at +10 |
| C24 | upheld | rerun: u 0.938 to 1.273, +0.7 mm, 8.0 mm; 24 V only per catalog |
| C25 | weakened | the +1.2 at 30 mm is a place in front of the chest (behind: +0.6); pocket at the mesh shoulder refines to -5.8, not -8.2 |
| C26 | upheld | rerun: 0.907, 1.050, 1.563, 0.864, 0.812, 0.840, 0.940 and the efficiency rows; 25 smaller units |
| C27 | upheld | RI30 catalog rating is 24 V only; yaw_concepts.yaml tags 48 V source_needed; memo 86 passes it at 48 V only |
| C28 | upheld | rerun: 4 of 24, 13.6 deg |
| C29 | weakened | arithmetic holds at the package's travels (better places give 9.0 / 21.5 mm); motor and joint loads not computed, 92 / 85 mm is the reserved stroke plus thickness |
| C30 | weakened | drops survive on the fall, C15, C17, C19; "blocked by size" for the pocket and "needs the ribs moved in" for the small motor rest on a 2.1 and 3.0 mm miss inside a 3 mm design allowance |
| C31 | weakened | 15 mm closes the 69 mm miss but is not the smallest: +1.2 at 10 mm, zero crossing about 7 mm; the other entries hold |
| C32 | weakened | a place exists and is short with mounts, but by 3.0 not 4.0 (87 mm: 13.4 not 14.6; 30 mm relief -0.3 not -2.0); fits from about 7 mm, and bare at 0; pole line fails the 3 mm clearance |

C5, C10 to C13, C22, C23, C25 and C29 to C32 were corrected after this table; the corrections are not refereed (`responses/response-3.md`).

## Models, rounds and clock

Daedalus: Fable through the round 2 package, Opus 5.6 after it. Athena: Sonnet, three rounds (the cap): 8/14/3, 21/6/4, then 20/11/1
(upheld/weakened/refuted). Helpers in P2: one Opus, one Sonnet. P1 about 35 min; P2 about 95 min; P3 about 230 min, usage pause not counted.
