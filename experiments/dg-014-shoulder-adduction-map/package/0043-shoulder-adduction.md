---
id: adr-0043
status: proposed
date: 2026-12-23
links: [adr-0002, adr-0007, adr-0025, adr-0042]
---
## Context

This record closes `rm.v1-shoulder-adduction-defined`. The sheet's shoulder adduction row is a deliberate 0, so `shoulder_aa` runs from
-182.7 to 0 degrees and the standing arm sits on its stop (memo 25 item 4). adr-0002 says the value is pose dependent and is to be built
from a known horizontal flexion value. Joe's question (chat, 2026-10-31): the hanging arm cannot adduct, a flexed arm can; how far, and as
a function of what?

The shoulder's hinges are `shoulder_fe`, then `shoulder_aa`, then `shoulder_ier`, so the adduction axis follows the arm: at 0 degrees of
flexion `shoulder_aa` is frontal-plane adduction, at 90 it is horizontal adduction.

Evidence (goal dg-014, memo 149; every number below is a claim of `experiments/dg-014-shoulder-adduction-map/package/claims.md`):

- **The joint's own end.** Moromizato et al. 2016 (J Physiol Anthropol 35:23, Table 1) measured horizontal flexion in 36 women: 137.1
  degrees, SD 9.2. Measured from 90 degrees of abduction, that is 47.1 degrees past the sagittal plane with the arm at 90 degrees of
  flexion. The Japanese measurement standard's reference value gives 45.0; the same paper's men 40.7. No source was found that tabulates
  this limit against flexion.
- **The body in the way.** With the frozen skin (adr-0007, adr-0042) taken as hard, the arm straight and the shoulder joint centre fixed,
  the upper arm first touches the chest at 0.0 degrees of adduction hanging, 13.6 at 90 degrees of flexion and 28.1 at 135; from 147.5
  degrees of flexion the forearm meets the head (17.2 at 172). This is the **free line**.
- **Past the free line the upper arm presses into the chest**, starting just under the armpit. How far it can go depends on shells that
  are not designed: moving the edge of the tested skin from 95 to 145 mm below the joint centre moves the line at 90 degrees of flexion
  from 13.6 to 30.5. The joint's own 47.1 at 90 would need the skins 52.4 mm inside each other.
- **The forearm sets a second line.** The forearm meets the thigh at 0.9 degrees hanging, the belly and chest from there to 60 degrees of
  flexion, the head from 127.5. The smaller of this and the joint's 47.1 is the **hard line**.
- **Daily cross-body tasks sit between the two lines.** Touching the other shoulder (flexion 52, adduction 17; Sheikhzadeh 2008) needs the
  upper arm's skin 25 mm inside the chest's; three more tasks need 10 to 16 mm.

## Decision

**D1. Definition.** The sheet's shoulder adduction row is horizontal adduction past the sagittal plane with the arm at 90 degrees of
flexion. With flexion first and adduction second in the chain, that is the adduction end of `shoulder_aa` directly. The row's plane
becomes "Transverse (at 90 deg flexion)". It is the joint's own end, not the pose-dependent limit.

**D2. Value.** Ceiling 47.1 degrees (Moromizato 2016, Table 1, women: horizontal flexion 137.1, SD 9.2, n = 36, less 90). The MuJoCo limit
FINAL is the ceiling, 47.1, as for the other shoulder rows. The functional-demand column takes "8 to 17 (at 52 to 62 deg flexion)": the
four daily tasks found with a plane of elevation past 90 (Sheikhzadeh 2008; Gates 2016). The exact sheet edit is in the memo; Joe makes it.

**D3. The pose-dependent limit is a map, not a number.** `data/shoulder/adduction_map.json` holds, per flexion angle, the free line and the
hard line, as a table of 25 rows read linearly (inside its one step interval, the lower end). They cut the box into three zones:

- **free**, up to the free line: nothing touches;
- **pressing**, between the lines: the upper arm is into the chest; reachable only if the shells there give way or are cut back;
- **blocked**, past the hard line: the forearm is in the body, or the joint is past its own end.

The map is for the straight arm at zero rotation with the rest of the body at the model's zero pose, right side, mirrored for the left.

**D4. In v1, tools treat the free line as the limit for commanded poses.** A pose in the pressing zone is reported, not served. The
pressing zone is carried as an open requirement on the shoulder and chest shells: the daily tasks need 10 to 25 mm of give there.

**D5. Who reads the map.**

- (a) An advisory check compares the arm poses of the latest committed posture runs (`stand_static`, `hold_pose`) with the two lines. A
  pose counts as past the free line when it is more than 2.0 degrees past it: one envelope voxel (2 mm) at the 95 mm edge of the tested
  skin is 1.2 degrees, and the table's own error is 0.8.
- (b) `rom_sweep` is left as it is. It moves one joint at a time over 99 percent of its range with the others at neutral, so after the
  sheet edit its adduction leg goes to 46.6 degrees with the arm hanging, 96.9 mm inside the body. That leg is a single-axis sweep on the
  gantry by inverse dynamics, not a pose the body can take; its gravity torque stays under the abduction side's. The check in (a) reports
  it under that name and does not fail on it. The alternative, ending the sweep at the free line (0.0 with the arm hanging), would make
  `check.sim.rom_reachable` fail unless that check were changed, and is not taken.
- (c) Anything that commands the arm in combined poses (the controller's arm targets, later inverse kinematics) reads the same function.

**D6. Nothing enforces the map inside the simulation yet.** The joint stop stays a box. A stop taken from the table at every step follows
the free line within 0.7 degrees and needs no template change; it is added with the first task that commands combined shoulder poses.
Fixed tendons cannot hold the map (its allowed region is not convex), and the model's own contact does not stop the upper arm on the
thorax (MuJoCo does not collide a body with its parent).

**D7. Deferred, not dropped** (from the node): the limit's dependence on rotation and elbow bend (a bent, internally rotated arm meets the
body far earlier than this map says), a measured shape for the joint's own end away from 90 degrees of flexion, clavicle and scapula
motion, and the other shoulder rows' use as a box.

## Consequences

- `rm.v1-rom-gaps-filled` is unblocked once this record is accepted; it closes when Joe enters D2 and rebuilds.
- After that build `shoulder_aa` runs from -182.7 to 47.1. The standing arm is 47.1 degrees from its adduction stop instead of on it, so
  `stand_static`'s smallest limit margin and `hold_pose`'s `limit_hit_fraction` move (the toes still stand on their stop). The snapshot's
  hash changes, so every thread output is regenerated; the only record that reads the key is `jnt.shoulder`.
- `data/shoulder/inputs/axis_search.yaml` S2 (cross-body, "from memory ... until decision 0043 exists") takes its source from D2: plane
  137.1 at 90 degrees of elevation. It is a sensitivity entry; the gimbal's axes do not move.
- **For adr-0025, reported, nothing changed.** 92 of the 109 points on the required set's cross-body edge (plane 105) lie past the free
  line, by up to 9.7 degrees and 17 mm. The gimbal's lower singular direction (flexion 32, adduction 35) is 72.8 mm inside the body for a
  straight arm and 34.7 degrees from the nearest free pose, against 25.98 degrees over the required set.
- **For the envelope, reported.** At the model's zero pose the mesh hand's thumb is 23.7 mm inside the thigh. The hand is left out of the
  map's arm for that reason.

## Rejected options, and why each one died

- *Keep 0.* The standing pose stays on a stop, and the box forbids every cross-body pose including the free ones.
- *Frontal-plane adduction from neutral as the row.* At 0 degrees of flexion the limit is the body, not the joint; the model's own body
  gives that limit (0.0), a goniometer value gives the subject's.
- *The box at 47.1 and nothing else.* The box is past the free line at every flexion angle and nothing would say where the body is:
  `rom_sweep`'s 46.6 degrees with the arm hanging would read as a reachable pose.
- *Fixed tendons.* Tendon ranges keep a convex region; a cut steep enough to follow the front of the map forbids 0 adduction at 20 degrees
  of extension.
- *The model's own contact.* Its primitive shapes stop the forearm 4 to 64 degrees later than the free line and never stop the upper arm
  on the thorax.
- *A limit surface over rotation and elbow now.* About a thousand times the poses of this map, for a v1 whose arm swings in flexion.

## Open items

- Joe checks the Moromizato row on the paper's own page when he enters it: the value was read through a text-extracting fetch, twice, with
  the same numbers, and the paper's Methods do not state the zero of horizontal flexion (the "less 90" is the Japanese standard's
  definition).
- Boone and Azen 1979 could not be read; if Joe has the paper, its horizontal flexion row is the cross-check.
- The pressing zone's requirement on the shells (D4) is entered when the shoulder is designed.
