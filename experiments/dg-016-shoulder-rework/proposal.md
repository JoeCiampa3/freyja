# dg-016-shoulder-rework: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-016-shoulder-rework.md` (memo 152). Numbers below are from `package/scripts/p1_numbers.py`
(`package/data/p1_numbers.json`) and `package/scripts/fig_sections.py` (`package/figures/sections.png`), on main 7684ad0 with envelope cache
`envelope-cache-a7afe1727753`. Frame: thorax model body frame, x anterior, y left, z up, mm, right arm.

## What the first picture and numbers say

- **There is a pocket outside the ribs right at the joint.** Largest sphere with 5 mm under the skin and 2 mm off the ribcage wall: radius
  44.8 mm, centred 22.1 mm medial of the shoulder joint centre (SJC). The joint ball that clears every arm pose (R_B 28.94 mm) sits inside it.
  Nothing else outside the ribs is thicker than about 30 mm.
- **The collarbone line runs inside the ribcage wall for its medial 95 to 100 mm** of 176.4 mm, then crosses the wall into the pocket.
- **The lateral fall stroke of adr-0025 D7 is already short against the ribcage Joe chose (memo 109b):** the joint ball travels 45.0 mm
  along the collarbone before it comes within 2 mm of the wall; D7 reserves 57 mm. Finding, reported, not fixed here.
- **Demand at the joint** (180 deg/s with 1 kg; 331.8 deg/s unloaded): pitch 10.29 N·m peak, 8.69 hold, 13.12 rad/s; roll 15.58 peak, 12.07
  hold, 5.21 rad/s; yaw 6.02 peak, 4.74 hold, 11.79 rad/s.
- **Without Bowden conduits the motors shrink.** Through an open cable stage on pulleys (efficiency 0.95, the packaging inputs' capstan value)
  the baseline's own screen passes 21 catalog units on pitch and 19 on roll. Smallest geared units: pitch AKE80-8 (87 x 32 mm, 0.57 kg, ratio
  1.13 to 1.5), AK60-6 V3 (79 x 43, ratio 4.5 to 4.9), AK80-9 (98 x 38.5, ratio 1.5 to 4.5), AK60-39 (79 x 67, ratio 0.57 to 0.75); roll
  AKE60-8 (69 x 25, 0.26 kg, ratio 4.1 to 4.4, a 24 V rating), AKE80-8 (ratio 1.7 to 3.8), AK60-39 (ratio 0.86 to 1.88).
- **But motor-sized cylinders barely fit the pocket even before the joint and the fall stroke claim it** (bound: thorax or joint ball, axis
  along u1 or along the collarbone, best centre within 110 mm of the SJC): 60 x 40 mm +7.0 mm, 50 x 60 +2.4, 76 x 43 +0.1, 40 x 100 -3.7,
  AK80-9 -5.0, AK70-10 -9.7, AK60-39 -12.2, AK10-9 -24.4.
- **The first axis cannot follow the collarbone:** the collarbone line is 0.45 deg from a required arm direction (u1: 25.98 deg).

## Scorer (the same card for the baseline and every layout)

`package/scripts/scorecard.py`, rows S1 to S7. A layout is **promising** only if every row passes; a row with any element assumed fails S1.

| Row | What is computed | Pass |
|---|---|---|
| S1 path | every element from each motor to its joint, with its geometry; over the whole (q1, q2) range: cable length change (common and differential), wrap and fleet angles, twist, guide count, friction as an efficiency | every element computed; no strand slack or overlong beyond its take-up; wraps stay on their pulleys |
| S2 poses | the gimbal's least angle to the required set (unchanged where u1 is kept) and the drive's own stroke against the q1 and q2 spans | 25.98 deg kept; strokes cover 233 and 128 deg |
| S3 loads | the baseline's screen (adr-0009 D4 as `analysis/shoulder_packaging.py` applies it, its factors, published ratings only) at the path's ratio and efficiency, over demand.json's trials | worst row u <= 1 |
| S4 fall | travel available to everything that rides with the joint along adr-0025 D7's directions; inertial load on each motor mount; what the drive does while the member strokes | travel >= the baseline's own; mount loads stated |
| S5 room | margin of every part, with a stated mount allowance, to the skin less 5 mm, the ribcage wall, the spine column, the arm's sweep over the required set and each other; litres inside the ribcage against the baseline | every margin >= 0 at today's shape |
| S6 shape | nothing past the skin less 5 mm; a second line at +10 and +20 mm upper-arm diameter for arm parts | no part outside |
| S7 make and service | custom gears, outsourced parts, distinct motor types, parts Joe must machine and to what fit, access for cable change | no outsourced custom part; no custom gear |

Tolerances are stated in the script and not tuned: rib gap 2 mm, mount allowance 3 mm on a motor's radius and 6 mm on one end [design].

## Approaches

### A1. Baseline on the card (adr-0025, memo 86, memo 143)
Pitch AK10-9 and roll AK60-39 (or AKE90-8) in the chest by Bowden; yaw in the arm. Expected: S3 pass, S5 fail in the chest (memo 148: pitch
motors -8.2 mm alone), S1 fail in part (pitch's single pull cable, conduit route across the collarbone pivot not placed). Cost: 20 min.

### A2. Pitch at the shoulder (Joe 1): a motor in the pocket, riding the collarbone's end
Motor axis parallel to u1, offset medially, short closed cable loop to a pitch pulley on u1 (fixed centres, both on the same bracket).
Variants by motor (AKE80-8, AK60-6 V3, AK80-9, a 60 mm frameless with a stage). Expected: S1 and S3 pass; S5 decides; S4 is the real test,
because the motor sits where the joint strokes in a fall. Kill: no variant with S5 >= 0 beside the joint and the arm's sweep, or fall travel
below the baseline's 45 mm with no rib window. Cost: 60 min.

### A3. Roll in the collarbone (Joe 2): a screw in the moving half of the member, cables through the pitch bore
A ball screw along the collarbone; the nut pulls a cable pair that turns 61.6 deg onto u1, runs through a hollow pitch hub (pure twist as pitch
moves), and wraps a roll pulley at the joint. With and without the static hold on a brake or self-locking screw (the yaw precedent, memo 84's
S-H). The member telescopes into a sleeve inside the ribs in a fall, so the actuator rides with the joint. Expected: S1 computable in closed
form; S3 passes only with a 50 to 60 mm motor or with S-H; S4 and S5 decide. Kill: twist length change beyond a spring take-up of 2 mm, or no
motor and screw on published ratings inside a 58 mm tube 82 mm long (the room between the joint ball and the sleeve). Cost: 60 min.

### A4. Both motors fixed on the medial half of the collarbone (Daedalus)
The fall stroke stays as it is; pitch and roll actuators sit on the non-moving half of the member, inside the top corner of the ribcage, and
drive open cables along the telescoping member. Not out of the ribs, but on a fixed line with a worked path and no conduit. Expected: S1, S3,
S4 pass; S5 compared in litres with A1. Kill: more litres inside the ribs than A1. Cost: 40 min.

### A5. Roll as a linear actuator in the upper arm (Joe 3): what blocked it and what changed
A length and diameter ledger with real parts (memo 143's rows, memo 86's yaw unit) at +0, +10 and +20 mm, in series and centred. Expected:
fails on length at every diameter (coaxial room 100.7 mm; roll 105 to 140, yaw 94, bearing 10, elbow 100 to 130). No sweep. Cost: 20 min.

### A6. Ball and socket on cables (Joe 4)
Wrench closure over the required set for 4 to 6 cables with attachments held inside the body, wrapping on the ball, and a count of motors
against the gimbal's three. Expected: fails on coverage of the required set and on motor count and room. Run by one helper. Cost: 45 min.

## Pruned in P1

| Idea | Number that killed it |
|---|---|
| First axis along the collarbone, motor coaxial in the member | 0.45 deg from a required direction (rate gain unbounded); u1 has 25.98 deg |
| Pitch motor coaxial with u1 at the joint | disc budget about u1 is 27.4 mm radius over 20 mm, 20.8 over 40 (memo 70); smallest passing geared unit is 79 mm across |
| Roll motor riding on the pitch stage | memo 70: 6.7 mm of disc over a 90 mm window; the joint ball is 28.94 mm |
| Two motors and a cable differential in the pocket | two 79 to 87 mm discs against a pocket 89.6 mm across that also holds the joint |
| A chest-fixed motor in the pocket beside the fall channel | the channel (ball, 57.9 mm across) leaves a ring 15.9 mm thick |
| A ring motor round the collarbone | bore must pass the 57.9 mm ball; the pocket is 89.6 mm; no catalog ring motor of 10 N·m class is that thin |
| Spherical parallel linkage (two or three chest motors, axes through the SJC) | q1 span 233 deg and arcs to 172 and 182.7 deg; a spherical five-bar is singular at 180 deg of span; inputs need coaxial room the chest side does not have (memo 70) |
| A fourth, scapula-like axis | one more actuator per side; the ticket's budget rule |

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Answered by Daedalus under Joe's standing rule of 2026-12-09 (the ticket's "Running it": answer J1 yourself and record the reasoning; no card).
- A1 approve (the reference every other card is read against).
- A2 approve, A3 approve: Joe's first two candidates, and together they are the only route that takes both motors out of the free chest volume.
  A2 and A3 are scored separately and as one layout.
- A4 approve: the fallback if the fall stroke rules out A2 and A3.
- A5 approve as a ledger only: the ticket says not to repeat the old sweep.
- A6 approve, by one helper with its own script: Joe asked for it by name, so it gets numbers, not an argument.
- Order: A1, A2, A3, A4, A5, A6. Arm specs, the waist and the upper arm's diameter are not changed; the +10 and +20 mm lines are reported apart.
