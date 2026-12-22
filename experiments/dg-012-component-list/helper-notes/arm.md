# arm: shoulder, elbow, neck and the arm segments

## What I found

1. **Nothing obtainable fits the upper arm with both a yaw drive and an elbow drive in line.** The shortest pair is the RI30 yaw unit
   (94.0 mm) and the RI30 elbow screw (112.8 mm): 206.8 mm in all, 32.8 mm more than the measured room below the yaw unit. Even on a
   straight line to the elbow zone, ignoring the elbow's own flexion clearance, it is 20.3 mm too long.
2. **Every elbow option has the torque and speed.** Worst use is 0.90 (RI30), 0.72 (Parker K044050) and 0.84 (maxon). Only room fails.
   The RI30 screw in an arm with no yaw unit would have 120 mm of slim room from 100 mm below the shoulder, against its 112.8 mm.
3. **Yaw: no option passes.** The RI30 at its 24 V rating passes the drive map's trials (0.77) but not the fastest pose of the required
   set: 6468 rpm against 6240, 3.7 % over (memo 85 found the same). It fits (94 mm in 106.1 mm). The K032100 passes on
   torque and speed, but no brake fits: 21.5 mm over. The AK45-36 V3 is 11 mm too wide and stops at 137 deg/s of arm speed in the worst pose.
4. **Pitch in the chest works as a closed loop.** One pull cable cannot reverse. I ran a preloaded loop (190 N). At conduit friction 0.20
   the AK10-9 V3 goes from 0.86 (single cable) to 0.92; at 0.10 it is 0.57. Four conduits and the harness pass the clavicle with
   3.8 mm to spare at c = 25 mm.
5. **Roll in the chest passes easily.** AKE90-8 0.42. The lighter AK60-39 V3 (0.75 kg against 1.40 kg) passes at 0.93, but no search has
   placed it together with the pitch unit. The AKH70-16 is 2.7 % short of speed.
6. **Pitch on the joint does not fit.** Every unit strong enough is 98 mm across or more; the room about axis 1 is 54.8 mm across. The nearest smaller
   one, the AKE80-8, is 8 % short of torque and 16.1 mm too large in radius.
7. **Roll by screw has the smallest hardware** (0.38 to 0.43 l and about 1 kg for both sides), peak nut force 574 N. It has no home: record 0025
   D4(g) rules out riding on the pitch stage and D4(b) says cable.
8. **No housed geared unit fits a 44 mm bore at the elbow.** The narrowest that meets the load is the AK45-36, 55 mm across, 11 mm too wide
   (0.99, 24 V only). So there is no `arm-elbow-geared.yaml`.
9. **The neck has no load basis.** The stand-in is the head held horizontal: 6.54 N m. Harmonia's AK60-6 placeholder is 51 % over even
   with 2:1 cables. An AK45-36 V3 at 2:1 passes at 0.57, but no head speed is set, so speed is unchecked. No neck drive concept exists.
10. **A fall sweeps more room than Harmonia keeps.** Swinging the joint ball and clavicle 15.3 deg every way, plus 60 mm inward, covers
    1.45 l per side (0.19 l of it filled at rest). Harmonia holds 0.6 l. My figure includes space outside the chest skin, so it is an upper value.

## Concepts, one line each

Best option of each concept. Chest figures count both sides, arm figures one side; parts are the option's rows times count. Shoulder
capstans, conduits, mounts and drivers are included; joint bearings and bones are not.

| Concept | Parts | Chest l / kg | Upper arm l / kg | Worst margin | What does not fit |
|---|---|---|---|---|---|
| Pitch, chest Bowden (AK10-9 V3) | 14 | 1.14 / 2.32 | 0 | 0.92 | fits its search; Harmonia's whole chest is still short |
| Pitch, on the joint (AK10-9 V3) | 4 | 1.02 / 2.03 | 0 | 0.72 | radius 21.6 mm over |
| Roll, chest Bowden (AKE90-8) | 16 | 1.16 / 3.64 | 0 | 0.42 | fits its search |
| Roll, screw (K044100) | 14 | 0.43 / 0.96 | 0 | 0.85 | 139 mm long, 48.5 mm across; no home |
| Yaw, geared in line (RI30) | 7 | 0 | 0.13 / 0.45 | 1.04 | speed 3.7 % over; fits with 12.1 mm to spare |
| Elbow, screw (RI30) | 8 | 0 | 0.09 / 0.19 | 0.90 | 32.8 mm over below the RI30 yaw unit |
| Elbow, screw (K044050) | 8 | 0 | 0.20 / 0.29 | 0.72 | 57.2 mm over; also 4.5 mm wider than the 44 mm room |
| Elbow, screw (maxon) | 7 | 0 | 0.15 / 0.53 | 0.98 (feed force) | 90.1 mm over |
| Ball and socket with cables (parked) | - | - | - | - | no geometry, cable count or load map exists |

## What would close each miss (levers, none pulled)

- **Yaw speed:** CubeMars confirming 48 V for the RI30; or an unloaded limit of 320 deg/s in place of 331.8; or a speed limit only near the
  gimbal's singular line, which leaves the RI30 good for 731 deg/s elsewhere. The AK45-36 would still be 6 % too slow with that last limit.
- **Yaw and elbow length:** 33 mm. The brake is 17 mm of it. Dropping the brake needs the motor to hold 0.165 N m, 2.2 times the RI30's
  rating, so it needs a self-locking stage.
- **Girth lever:** 11 mm more diameter admits the AK45-36, for the elbow on torque, not for yaw on speed. It does not shorten anything.
- **Not in `docs/levers.md`:** the elbow pulley radius. 15 mm instead of 18 mm saves 8.5 mm of travel and raises cable force from 371 to 445 N
  and motor load by 20 %, which puts the RI30 at about 1.08.
- **Pitch on the joint:** a slower or lighter loaded swing by 8 % admits the AKE80-8 on torque; it still does not fit.
- **Neck:** a tilt limit. At 45 deg the head needs 4.62 N m, at 30 deg 3.27 N m.

## For the structure helper

`data/derived/arm_forces.json` has the joint peaks (10.3 / 15.6 / 6.0 / 6.34 N m), 0053's ceilings, cable and screw forces, the 20 kN cap and
30 kN rating with axial shares and levers per fall family, the clavicle's 176.4 mm length and 13.36 mm largest radius, the elbow stop (30 kN,
320 N m) and the head moment.

## Blockers

- Shoulder torque limiters (one per axis) and the contact that carries a fall past the bearings: required or indicated by 0025, nothing chosen.
- Fall absorbers: mass claims only (0.15 and 0.10 kg per side); no element, supplier or real size.
- v2 wrist, finger and face motors: never sized. The forearm is left free of drives; it holds 0.426 l inside a 5 mm shell.
- Head cameras and microphones: memo 139 left them as placeholders; v1 has no vision.
- Brake: Kendrion publishes no price; whether one can be bought is unknown. Parker's kits likewise.
- EPOS4 50/5 is the only board small enough for the arm and stops at 50 V nominal, 56 V absolute, against 54.6 V from a full 13S pack.

## Doubts and weak points

- **`passes` in my shortlists needs both margins and room.** Coverage in the scorer reads a stated miss as covered.
- **Estimates.** Mounts, housings, pulleys, levers and the gimbal's mass are rules of thumb (`arm_sizes.json#rules`); no part is designed.
  My chest rows include 24 without a sourced size, so the scorer's chest gate cannot reach 100 % with them.
- **Lengths are light.** They leave out the motor-side encoder (perhaps 5 mm), couplings and any adjustment, so the misses are if anything larger.
- **The RI30 elbow screw wears.** KSS SG0801 at 371 N gives about 92,000 full elbow cycles. The lead 2 mm screw gives about 5 million but needs a bigger motor.
- **Efficiencies assumed:** screw 0.85 (lead 1) and 0.90 (lead 2), elbow cable 0.95, neck cable 0.90. Conduit friction is unsourced in the repo; I used its upper value, 0.20.
- **Roll screw:** the static hold uses a 24 mm effective lever, my choice. The geometry covers the trials' 119 deg, not the required 128 deg; the lever would shrink further at the ends.
- **Elbow rows are single peaks**, with torque and speed taken together (conservative) and the 1 kg hold taken as continuous.
- **Parker speeds at 48 V are derived** from Ke, Kt and resistance, not Parker ratings.
- **A finding against memo 86.** It had the AKE90-8 11.24 mm short for pitch and the AK10-9 at 0.917 mm. The committed `packaging.json`,
  regenerated since (last by memo 115), places both with about 8.1 mm, and names the AKE90-8 for pitch and even a unit for yaw.
  `drives/jnt.shoulder.yaml` still describes the AK10-9 at pitch. That search knows the skin, reservations and spine, not Harmonia's battery or computer.
- **margins.py** reads a missing speed as no limit, so the Parker catalog entries would show envelope 0. I feed it copies with a derived 48 V line
  (`sources/arm-parker-*.md`). It also checks only the trials' speeds, so I added `speed_over_required_set`.

## Not done

Yaw driven from the chest (Harmonia's third split) has no shortlist: Joe's variants and 0025 D4(c) keep yaw in the arm. EC-i 40 with GP 42 C
was not run as an option. No price was collected for the CubeMars units beyond the catalog's.

Rerun: `arm_entries.py`, `arm_map.py`, `arm_build.py`, then `score.py` (about a minute). `arm_map.py` reproduces the committed pitch and roll
ports exactly (`arm_screen.json#selftest_*`, difference 0.0).
