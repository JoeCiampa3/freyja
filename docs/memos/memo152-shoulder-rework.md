STATE: base 7684ad0 | Daedalus goal dg-016-shoulder-rework, ticket docs/briefs/daedalus/dg-016-shoulder-rework.md | tests not run (a research branch; charter) | dirty no

# Memo 152: can the shoulder motors leave the ribcage?

![The three places tried for the shoulder motors](memo152-assets/layout.png)

## Decision summary

- **Not at today's shape.** I found no layout that takes a shoulder motor out of the ribs with its power route worked out.
- **Your "curve the fall zone around the motor" idea comes closest.** Behind the shoulder, beside the path the joint takes in a side fall, a 69 mm,
  260 g motor is about 3 mm short today. With the ribs in 10 mm it fits, and its straight line to the joint is clear.
- **The catch:** that motor carries roll only if the cable path wastes 10 % or less (I estimate 20 %, nobody has measured it), or pitch only with a slower arm.
- **A motor right at the shoulder, in the fall's way, does not work.** It is 2 mm short, and the joint could move only 1.5 to 5 mm in a side fall, against 45 today.
- **The two roll screws do not fit.** In the collarbone: at least 13 mm too long and in the arm's way. In the upper arm: at least 106 mm too long.
- **Ball and socket on cables:** the best version found holds 88 % of the arm poses, never all.
- **What helps without a shape change:** one motor type (87 mm, 570 g) for pitch and roll, on open cables instead of Bowden conduits. Per side that is
  0.38 l and 1.14 kg, against 0.79 to 0.86 l and 1.69 to 2.34 kg today. The motors stay inside the ribs, and their cable routes are not designed yet.
- **Smaller pitch motor:** the 69 mm motor keeps the full 1 kg if the empty arm slows from 332 to 180 degrees per second, or 0.5 kg at 222.
- **Two problems in the current design:** in a side fall the joint hits the ribs after 45 mm, not the 60 reserved. And the yaw motor is run at 48 V on a 24 V rating.

**Decisions for you**

1. Drop the motor in the fall's way, both roll screws and the cable ball and socket? *Recommended: yes.*
2. Take one motor type on open cables as the shoulder's direction, starting with a bench test of how much a cable path wastes? *Recommended: yes.*
3. Next time the ribs change, test a 10 mm dent behind each shoulder? *Recommended: yes, as a test and not a commitment.*

**What would change this:** a measured cable loss under 10 %, or ribs that come in behind the shoulders.

## What each smaller pitch motor costs

Today she moves 1 kg at 180 deg/s and the empty arm at 331.8 deg/s. Her range of motion does not change with any of these.

| Motor | Size, mass | Payload | Empty-arm speed |
|---|---|---|---|
| AKE80-8 | 87 x 32 mm, 570 g | 1 kg | 331.8 deg/s |
| AKE60-8 | 69 x 25 mm, 260 g | 1 kg | 180 deg/s |
| AKE60-8 | same | 0.5 kg | 221.8 deg/s |
| AKE50-8 | 61 x 22.5 mm, 190 g | none | 221.8 deg/s |

The 1 kg row needs a cable path that keeps more than 80 % of the power; the 0.5 kg row, 75 %. The AKE60-8 is rated at 24 V only, so it needs a 24 V supply.

## Findings

1. **Everything outside the ribs fights the side fall.** With a hard motor in line, the joint needs 85 to 92 mm to the ribs. There are 45. That is why
   the only place left is beside the path.
2. **The arm sweeps most of the joint.** It crosses both ends of the pitch axis and 79 % of the 58 mm joint ball. Cables can enter only near the collarbone
   and must turn inside the ball. Nobody has drawn that yet, for the current design either.
3. **Open cables are what shrink the motors.** The estimate for the pitch path is 91 to 95 % against 37 to 59 % for the conduits. If the open path kept only
   70 %, the 87 mm motor would just miss on pitch (3 % over).
4. **The current pitch motor is fine on load** if its drum shrinks (ratio 2.23 instead of 1.76). At today's drum it is 11 % over at the worst conduit friction.
5. **The 42 mm shoulder mismatch does not matter here.** Memo 154 shows this study already uses the mesh's joint.
6. **Wider arms (+10 and +20 mm) do not help the shoulder**, and the upper-arm screw still does not fit.

## Tolerances I chose

| Choice | Value | Why |
|---|---|---|
| Room for mounts round a motor | 3 mm on the radius and each end | tool and bracket room, `[design]`. The verdict is sensitive: without it both motors just fit outside the ribs today |
| Gap to the ribs, to the midline | 2 mm each | `[design]` |
| The arm's hard core | 22 mm radius | `[design]`, 44 mm parts box |
| Losses | 2 % per idler, 5 % per stepped idler, 10 % per ball screw | assumed, no measured source; repeated at 70 % overall |

## How solid

- Three referee rounds. Final: 20 claims upheld, 11 weakened, 1 refuted. The main result held each time and every rerun matched.
- **Corrected after the last round, so not refereed:** the distances outside the ribs. I had tried too few motor angles, which made the misses look up to 4 mm worse.
  The referee's own numbers agree with the new ones to about 1 mm.
- Not computed: the load on a motor or the joint in a fall, yaw, and whether the other chest parts fit around the two motors.

## My mistakes

- The first inside-the-ribs layout had the left and right motors overlapping.
- I called a straight line a worked-out path, and judged the current design more harshly than my own layouts. Both were caught by the referee.
- I tested the 42 mm shift without checking which joint the data already used.
- I only skimmed `CONVENTIONS.md` and did not read `docs/OVERVIEW.md`.

Report: `experiments/dg-016-shoulder-rework/report.md`. Corrections: `responses/response-3.md` there. New levers for `docs/levers.md`, not added because this
run may not edit it: the ribs in 10 mm behind the shoulders, and arm speed against pitch motor size.
