# dg-015-hips-spine-base: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-015-hips-spine-base.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

## The scorer

A concept is a list of parts in the pelvis frame E (mm, x forward, y left, z up, origin on the hip line at the top of the pelvis). It is scored in this order,
and a later line is only worth reading when the earlier ones pass.

1. **Fit, one room.** `package/scripts/roomfield.py` builds a field on a 4 mm grid: how far a point of a pelvis-fixed part is inside every rule that does not
   depend on another part. The rules are 5 mm inside the skin at every sampled hip pose (the pelvis and belly grids as they stand and the thigh's grid turned
   with the thigh), 5 mm from the reserved lumbar column at its upright pose and its eight bent poses, under the chest's lower face at the full bends, and
   outside the fall rooms. Shell and clearance are `bodyplan/policy.yaml`'s 5 and 5. Harmonia's segment end planes do not bind, with one exception: the
   pelvis's floor. A pelvis-fixed part stays above the hip plane, except in a strip 30 mm either side of the midline `[design]`, where the thighs do not
   sweep; memo 137's own tendon disc crosses the hip plane by 3.8 mm, and memo 148 let the spine sets cross it.
2. **The room kept free at each hip joint.** A ball at each hip centre, radius a variable of the goal: 53.3 mm (memo 148, the corners of memo 143's cable
   wheels), 45 mm (record 0010, proposed), less, or none.
3. **Clearance between parts**, 5 mm, and over the motion of the links they ride on (`fitlib.py`).
4. **Path, added on 2026-12-23 from Joe's note relayed by the coordinator.** Every drive is scored with its whole path from motor to joint drawn as
   parts: the axis the motor turns about, the rope, band or link and the plane it lies in, guides, bearings. A drive whose path is only assumed does not
   count as fitting, and a concept with one such drive is not called promising.
5. **Loads.** adr-0009 D4's balance rows on published ratings only: the factored demand against T_rep inside the unit's torque and speed boundary, the
   recurring peak, the tail against T_mom, and heat against T_cont. A gearless kit takes T_rep = T_pk (adr-0046). Hips: the 938 strides at 1.4 m/s
   (record 0050), both torque bases; the controller's 224 N m landing is not used. Spine: memo 147's settled shaft torques.
6. **Cable or band bend, screw and bearing loads**, where the drive has them.
7. **Whether Joe can make, assemble and service it**, in words.

Mounts: a plate where the motor is bolted through a plate (memo 148's 6 mm, 3 mm wider). Tool room is checked only for a concept that has passed 1 to 4.

## Approaches

### A. Slots first, then paths
Do not place motors freely and look for a path afterwards. Scan where a motor of each size has room and which way its axis can point (`roomfield.py`),
then build drives only from slots whose axis lines up with a shaft. Expected: a map with pictures, a few slots for the large motors. Kill: none; it is
the map every other approach reads. Cost: 20 minutes.

### B. Hip flexion driven from the thigh, the two short-travel hip axes from the pelvis
Probe 1 showed one AKE90-8 with its drum does not fit the pelvis even alone. So the flexion motor goes to the thigh, which forces flexion to be the last
hip axis (turn, side swing, flexion). Expected: loads change little (`hiploads.py`), the thigh holds the motor. Kill: the flexion drive fails its rows in
the new order, or the thigh does not hold it. Cost: 40 minutes.

### C. Spine bend drives without the large wheel
Screws on the two shafts in place of the 164 to 230 mm pulleys: a crank and screw, or a screw lying along a tangent of a small arc with bands. Expected:
the loads pass on kit motors; fit is the open question. Kill: no layout within 5 mm of fitting with the joint rooms. Cost: 60 minutes.

### D. Levers, one at a time
For whichever of B and C misses: the joint room radius, the forward-back ratio (4:1 against 5.65:1), the shafts' place, the floor rule. Kill: none.
Cost: 30 minutes.

## Pruned in P1

- **Record 0010's layout with smaller or arc-only hip wheels.** One AKE90-8 with plate and drum, alone in the pelvis and belly as one room, misses by
  1.9 mm with a 45 mm joint room and 10.1 mm with 53.3 (`/tmp` probe, repeated by `roomfield.py`'s slot scan: no place at any joint room down to 35 mm
  for the stack with its drum across the body or fore and aft). An arc-only wheel does not change what the motor needs.
- **Turned hip axes (0010's -27 deg) as the fix.** They move the wheel's sweep, not the motor's size; the motor is what misses.
- **Motor housings as structure, as the only change.** Dropping the 6 mm plate buys 6 mm of length on a part that misses by more with its drum.
- **Two motors on the forward-back shaft, or a gear on the shaft.** Two AKH70-48 with a 30 mm disc and bearings are 230 mm long against a 98 mm
  corridor between the joint rooms at shaft height; Joe is wary of two motors (project memory, 2026-12-23) and no seller is known for the gear.
- **Crank and screw in line.** A 66 deg stroke on a 55 mm crank is 60 mm of travel; with nut, bearings and rod end the unit is 157 to 217 mm from pin to
  rear before its motor, against 186 mm of room fore and aft on the midline. Carried forward only as approach C's tangent form.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

**J1, answered by Daedalus under Joe's standing rule of 2026-12-09 (no card to Joe mid-run):** approve A, B, C and D, in that order. Reasons: A is cheap
and stops the other three from repeating memo 148's free placement; B and C attack the two parts that miss alone; D is what the ticket asks for when
nothing fits. The scorer's line 4 is the coordinator's reading of Joe's message of 2026-12-23 16:42Z and is taken as written.
