# Body plans brief 3: parts that are held (Harmonia level 1, second run)

For Hephaestus, in the cloud, memo 148. Follows `body-plans-brief2.md` (memo 136). Joe asked for it on 2026-12-23 ("yes please") and for the
run after it. The options, the rules and the gates below were fixed before any result. This is a placement run with fixed options, not a search
for the best body plan; that Daedalus goal stays on hold.

## Why

Memo 136 placed bare motors: 0 of 288 body plans fit, the best 15.7 mm short in the chest. The limbs "fit" with no bone, bearing, driver board
or mount in them, and a part could float. A body that passes those rules might still not bolt together. This run puts the missing parts in, asks
that every part can be held, and tries Joe's new ideas: small battery packs, a slimmer rigid upper spine, and one motor per spine bend.

## 1. What goes in (sizes from memo 143, not accepted by Joe: everything not `known` is an estimate and says so)

New splits and fit-outs, ids ending in what they are, all `proposed`. The bare-motor splits and fit-outs of memo 107 to 115 become `retired`
with their reason. They stay in the repo, and setting them back to `proposed` restores them.

| Subject | Options | Contents |
|---|---|---|
| `sys.spine` | 3 layouts x 2 gear ratios = 6 | forward-back: one AKE90-8 with a board and a cable stage; side bend: one AKH70-48 at 3:1; twist: one AK60-39 in the chest; the two bend shafts with sectors and bearings |
| `sys.battery` | 6 small packs in the chest; 4 chest and 2 belly; 2 chest and 4 belly | 39 P50B cells as six half-voltage strings, each pack with its own 3 mm walls and a sixth of the BMS |
| `sys.compute` | 1 | Jetson T5000 on the carrier, heat sink and fan |
| `jnt.shoulder` | 1 | pitch AK10-9, roll AK60-39, both in the chest by Bowden; yaw RI30 in the arm |
| `jnt.cervicothoracic` | rigid in v1; three AK45-36 | |
| `jnt.hip` | 1 | AKE90-8 at 3.35:1 in the pelvis, 4.2:1 in the thigh, 3:1 on the thigh axis, each with a board |
| `jnt.knee` | 1 | RI85 housed, 16 mm screw, board |
| `jnt.ankle` | 3 kits; 4 kits | RO60 stack housed, screw, rod, board |
| `jnt.elbow` | RI30 on a screw; K044050 on a screw | |

That is 6 x 3 x 2 x 2 x 2 = 144 body plans.

**Spine layouts**, in the coordinator's order: `belly`: forward-back motor in the belly on the pelvis, side motor in the pelvis flat behind its
shaft; `pelvis`: both motors in the pelvis; `split` (a rough fit check, nobody has studied it): forward-back in the pelvis, side bend in the chest on the
piece below the T8/9 twist joint, inside a room that turns 31 degrees each way against the ribcage.

**Gear ratios**, from memo 143's follow-up `one_motor.py` at worst friction with the cables moved in: 4.0:1 if the 1.5 factor is checked
against the motor's momentary peak (proposed to Joe, not decided), 5.65:1 with the rule as it stands. With a 44 mm drum the big pulley is 176 or
249 mm across. Its swept half disc is placed, 24 mm wide.

**Allowances** take memo 143's harness and comms figures and the sensor rows of `experiments/dg-010-sensor-set/`. Power distribution becomes
itemised boxes. The torque box and waist link keep their larger old figures, since memo 143 leaves fall loads out. The catch-rig hardpoint goes
to 0 l (memo 136 decision 3; Joe's rig is an external harness).

## 2. The rules added to brief 2's

- **Mounting zone.** Every motor carries a mounting plate on its output face, 6 mm thick and 3 mm wider all round than the motor, and its
  output drum. In front of the plate, 20 mm of clear air at the motor's diameter for a hex key and the bolts: no other part and no bone in
  it. Two air zones may overlap, and air may cross the skin and the ribs.
- **Held.** The plate (for a box or a pack, any face) comes within 25 mm of something that can carry it. A 6 x 60 mm 7075 bracket cantilevered
  25 mm carries 4 kN at 280 MPa (yield about 500). What can carry: in the chest the ribs and the rigid spine T1 to T9; in the pelvis the fitted hip bones and
  sacrum; in a limb its bone tube; in the belly the pelvis's top rim or the chest's lower rim, and nothing on the lumbar vertebrae, which move.
- **Limb bones.** A straight tube from joint to joint at memo 143's size (34 mm thigh and shank, 22 mm arm). A motor stands beside it, or in line
  with it: then a 4 mm casing round the motor is the bone there, and the motor's centre is within 15 mm of the bone's line.
- **Built-in mounts** (Joe's idea). Battery packs and the computer may touch the ribs. Every other part keeps 5 mm.
- **Slim upper spine.** T1 to T8 become a 40 mm tube on the vertebral bodies' line with no cable allowance and a 12 mm fin back to each spinous
  tip, so that the ridge that shows through the skin stays where it is. T9 to L5 keep the column and its 10 mm allowance.
- **Bending.** A belly part held by the pelvis stays under the chest's lower plane at full bend (42 degrees forward over L2/3 to L5/S1, 11 back, 18 to each
  side; `spine_model.json` stops). One held by the chest stays above the pelvis's top plane. Belly parts held by different ends are not checked
  against each other in the bend.
- The pelvis has no designed frame. The torque box stays litres to be found, and the fitted bones only say where a mount could be.

## 3. What is asked besides

- Each segment's leading contents again with one thing changed: a part left out (battery, computer: Joe's off-body idea), 4.0 against 5.65,
  the held rule off, the bending rule off, the upper spine as it was, packs that keep 5 mm from the ribs.
- The best trunk drawn, with what is still in the way.

## 4. Gates, fixed before any result

- **H1 synthetic.** (a) A part that must be within reach of a wall gives up exactly the slack the reach costs, within 0.5 mm; (b) a turned or offset piece
  is measured as the oracle measures it, within 0.1 mm; (c) an air zone keeps a solid out and lets another air zone in; (d) the in-line and
  beside choices each find their known answer within 1 mm.
- **H2 oracle.** Search and verified slack within 1.0 mm on every run; misses are named, not hidden.
- **H3 held.** Every placed part's gap to its holder is in its run file and at most 25 mm, measured on the holder itself, within half a voxel (1 mm).
- **H4 seeds.** Two seeds within 1.0 mm, or marked "not converged".
- **H5 volumes.** Every kit piece is its tenant's volume within 2 %.
- **H6 repeat.** The same inputs give the same bytes.

A missed gate is reported with its number. No size, rule or tolerance is changed after a result to pass one.

## 5. Sensors

The recommended set's rows go into `bodyplan/allowances.yaml`. The living list and the set it is generated from move to `data/sensors/`, since
`experiments/` is read-only. Draft record 0027 goes to `decisions/` as `proposed`.

## Out of scope

`policy.yaml`, `zones.yaml`, the model, the sheet, accepting any record, cable paths, assembly order, heat, the strength of ribs as mounts, the shoulder
gimbal's motion, and choosing a body plan.
