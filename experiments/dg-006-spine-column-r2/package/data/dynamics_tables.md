# dg-006 dynamics tables (ticket D3, D12)

Written by `package/scripts/dynamics.py` (no hand editing). First-order linear estimates; model and assumptions in the script's docstring.
Urethane loss factor from rebound 30 to 50 % via eta = -ln(R)/pi (recalled, unsourced; tan delta unsourced): low 0.221, high 0.383. Steel cable and solid steel 0.01 [design], PETG 0.03 [design].

## Inertia above the lumbosacral joint (sim/models/freyja.xml, qpos0)

| Mass kg | CoM above LSJ m | CoM forward m | I pitch kg m2 | I roll kg m2 | I yaw kg m2 | m g h N m/rad |
|---|---|---|---|---|---|---|
| 29.315 | 0.2842 | 0.0086 | 3.517 | 3.762 | 0.445 | 81.7 |

## Shock (i): axial, pelvis to block

| Family | Preload | eta PU | Case | K axial N/mm | f_n Hz | eta eff | |T| 9-25 Hz avg | |T| max in band | Pulse 20 ms | Pulse 50 ms |
|---|---|---|---|---|---|---|---|---|---|---|
| B | sized | low | taut | 15543 | 115.9 | 0.017 | 1.02 | 1.05 | 1.14 | 1.08 |
| B | sized | low | joints_alone | 5114 | 66.5 | 0.030 | 1.08 | 1.16 | 1.56 | 1.15 |
| B | sized | high | taut | 15543 | 115.9 | 0.017 | 1.02 | 1.05 | 1.14 | 1.08 |
| B | sized | high | joints_alone | 5114 | 66.5 | 0.030 | 1.08 | 1.16 | 1.56 | 1.15 |
| B | half_preload | low | taut | 15543 | 115.9 | 0.017 | 1.02 | 1.05 | 1.14 | 1.08 |
| B | half_preload | low | joints_alone | 5114 | 66.5 | 0.030 | 1.08 | 1.16 | 1.56 | 1.15 |
| B | half_preload | high | taut | 15543 | 115.9 | 0.017 | 1.02 | 1.05 | 1.14 | 1.08 |
| B | half_preload | high | joints_alone | 5114 | 66.5 | 0.030 | 1.08 | 1.16 | 1.56 | 1.15 |
| D | sized | low | taut | 10564 | 95.5 | 0.012 | 1.04 | 1.07 | 1.30 | 1.08 |
| D | sized | low | joints_alone | 135 | 10.8 | 0.205 | 1.41 | 4.97 | 0.72 | 1.42 |
| D | sized | high | taut | 10564 | 95.5 | 0.014 | 1.04 | 1.07 | 1.30 | 1.08 |
| D | sized | high | joints_alone | 135 | 10.8 | 0.355 | 1.13 | 2.99 | 0.69 | 1.33 |
| D | half_preload | low | taut | 10564 | 95.5 | 0.012 | 1.04 | 1.07 | 1.30 | 1.08 |
| D | half_preload | low | joints_alone | 135 | 10.8 | 0.205 | 1.41 | 4.97 | 0.72 | 1.42 |
| D | half_preload | high | taut | 10564 | 95.5 | 0.014 | 1.04 | 1.07 | 1.30 | 1.08 |
| D | half_preload | high | joints_alone | 135 | 10.8 | 0.355 | 1.13 | 2.99 | 0.69 | 1.33 |
| K | sized | low | taut | 14608 | 112.3 | 0.015 | 1.03 | 1.05 | 1.16 | 1.09 |
| K | sized | low | joints_alone | 4179 | 60.1 | 0.028 | 1.10 | 1.21 | 1.62 | 1.15 |
| K | sized | high | taut | 14608 | 112.3 | 0.015 | 1.03 | 1.05 | 1.16 | 1.09 |
| K | sized | high | joints_alone | 4179 | 60.1 | 0.028 | 1.10 | 1.21 | 1.62 | 1.15 |
| K | half_preload | low | taut | 14482 | 111.9 | 0.015 | 1.03 | 1.05 | 1.17 | 1.09 |
| K | half_preload | low | joints_alone | 4053 | 59.2 | 0.027 | 1.10 | 1.22 | 1.63 | 1.14 |
| K | half_preload | high | taut | 14482 | 111.9 | 0.015 | 1.03 | 1.05 | 1.17 | 1.09 |
| K | half_preload | high | joints_alone | 4053 | 59.2 | 0.027 | 1.10 | 1.22 | 1.63 | 1.14 |

Human reference: L3 / shank peak 0.21 (barefoot) to 0.30 (shod) in walking (S18). That ratio is shank to L3 and includes heel pad, knee, hip and pelvis; the column's figure is pelvis to block only.

## Rotational transient: pelvis pitch or roll jerk to block

| Family | eta PU | Axis | f_n Hz | |T| 9-25 Hz avg | Pulse 20 ms | Pulse 50 ms |
|---|---|---|---|---|---|---|
| B | low | pitch | 8.0 | 0.553 | 0.62 | 1.37 |
| B | low | roll | 3.8 | 0.074 | 0.31 | 0.76 |
| B | high | pitch | 8.0 | 0.553 | 0.62 | 1.37 |
| B | high | roll | 3.8 | 0.074 | 0.31 | 0.76 |
| D | low | pitch | 7.9 | 0.533 | 0.62 | 1.37 |
| D | low | roll | 3.8 | 0.074 | 0.31 | 0.76 |
| D | high | pitch | 7.9 | 0.533 | 0.62 | 1.37 |
| D | high | roll | 3.8 | 0.074 | 0.31 | 0.76 |
| K | low | pitch | 7.0 | 0.333 | 0.55 | 1.25 |
| K | low | roll | 3.8 | 0.076 | 0.31 | 0.76 |
| K | high | pitch | 7.0 | 0.333 | 0.55 | 1.25 |
| K | high | roll | 3.8 | 0.076 | 0.31 | 0.76 |

## Wobble (ii): trunk on the held column

| Family | Preload | eta PU | Axis | K N m/deg | f_n Hz | eta mix | zeta | zeta Coulomb (B, 1 deg) | Exc Hz | DMF | M walk (share-wt) N m | Amplitude deg | Amplitude at LSJ value deg | Slack moment N m | Tendon slack in walk |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| B | sized | low | pitch | 156.1 | 7.99 | 0.011 | 0.005 | 0.011 | 2.0 | 1.067 | 64.5 | 0.445 | 0.592 | 67.0 | yes |
| B | sized | low | roll | 39.2 | 3.82 | 0.011 | 0.006 | 0.047 | 1.0 | 1.074 | 19.5 | 0.555 | 0.868 | 30.6 | no |
| B | sized | high | pitch | 156.1 | 7.99 | 0.011 | 0.005 | 0.011 | 2.0 | 1.067 | 64.5 | 0.445 | 0.592 | 67.0 | yes |
| B | sized | high | roll | 39.2 | 3.82 | 0.012 | 0.006 | 0.047 | 1.0 | 1.074 | 19.5 | 0.555 | 0.868 | 30.6 | no |
| B | half_preload | low | pitch | 156.1 | 7.99 | 0.011 | 0.005 | 0.006 | 2.0 | 1.067 | 64.5 | 0.445 | 0.592 | 33.5 | yes |
| B | half_preload | low | roll | 39.2 | 3.82 | 0.011 | 0.006 | 0.023 | 1.0 | 1.074 | 19.5 | 0.555 | 0.868 | 15.3 | yes |
| B | half_preload | high | pitch | 156.1 | 7.99 | 0.011 | 0.005 | 0.006 | 2.0 | 1.067 | 64.5 | 0.445 | 0.592 | 33.5 | yes |
| B | half_preload | high | roll | 39.2 | 3.82 | 0.012 | 0.006 | 0.023 | 1.0 | 1.074 | 19.5 | 0.555 | 0.868 | 15.3 | yes |
| D | sized | low | pitch | 153.6 | 7.92 | 0.010 | 0.005 | - | 2.0 | 1.068 | 64.5 | 0.453 | 0.602 | 65.6 | yes |
| D | sized | low | roll | 39.2 | 3.82 | 0.011 | 0.006 | - | 1.0 | 1.074 | 19.5 | 0.556 | 0.869 | 30.5 | no |
| D | sized | high | pitch | 153.6 | 7.92 | 0.010 | 0.005 | - | 2.0 | 1.068 | 64.5 | 0.453 | 0.602 | 65.6 | yes |
| D | sized | high | roll | 39.2 | 3.82 | 0.012 | 0.006 | - | 1.0 | 1.074 | 19.5 | 0.556 | 0.869 | 30.5 | no |
| D | half_preload | low | pitch | 153.6 | 7.92 | 0.010 | 0.005 | - | 2.0 | 1.068 | 64.5 | 0.453 | 0.602 | 32.8 | yes |
| D | half_preload | low | roll | 39.2 | 3.82 | 0.011 | 0.006 | - | 1.0 | 1.074 | 19.5 | 0.556 | 0.869 | 15.3 | yes |
| D | half_preload | high | pitch | 153.6 | 7.92 | 0.010 | 0.005 | - | 2.0 | 1.068 | 64.5 | 0.453 | 0.602 | 32.8 | yes |
| D | half_preload | high | roll | 39.2 | 3.82 | 0.012 | 0.006 | - | 1.0 | 1.074 | 19.5 | 0.556 | 0.869 | 15.3 | yes |
| K | sized | low | pitch | 119.5 | 6.98 | 0.010 | 0.005 | - | 2.0 | 1.089 | 64.5 | 0.595 | 0.792 | 71.0 | no |
| K | sized | low | roll | 39.8 | 3.85 | 0.010 | 0.005 | - | 1.0 | 1.073 | 19.5 | 0.546 | 0.855 | 31.0 | no |
| K | sized | high | pitch | 119.5 | 6.98 | 0.010 | 0.005 | - | 2.0 | 1.089 | 64.5 | 0.595 | 0.792 | 71.0 | no |
| K | sized | high | roll | 39.8 | 3.85 | 0.010 | 0.005 | - | 1.0 | 1.073 | 19.5 | 0.546 | 0.855 | 31.0 | no |
| K | half_preload | low | pitch | 119.2 | 6.97 | 0.010 | 0.005 | - | 2.0 | 1.090 | 64.5 | 0.597 | 0.794 | 35.4 | yes |
| K | half_preload | low | roll | 39.4 | 3.83 | 0.010 | 0.005 | - | 1.0 | 1.073 | 19.5 | 0.552 | 0.864 | 15.4 | yes |
| K | half_preload | high | pitch | 119.2 | 6.97 | 0.010 | 0.005 | - | 2.0 | 1.090 | 64.5 | 0.597 | 0.794 | 35.4 | yes |
| K | half_preload | high | roll | 39.4 | 3.83 | 0.010 | 0.005 | - | 1.0 | 1.073 | 19.5 | 0.552 | 0.864 | 15.4 | yes |

Human reference (S25 trunk damping 33 to 48 N m s/rad, muscle): on this column's pitch stiffness and inertia it would give zeta 0.095 to 0.135; on the human trunk's own 590 N m/rad, zeta 0.37 to 0.52 at f_n 1.91 Hz. In vitro disc loss angle 3.4 to 7.7 deg at 1 Hz (S28) means eta 0.06 to 0.14 for the passive segment alone.

Dynamic magnification at the stride and step harmonics (sized preload, eta PU low):

| Family | Axis | f_n Hz | 1 Hz (stride x1) | 2 Hz (stride x2, step x1) | 3 Hz (stride x3) | 4 Hz (stride x4, step x2) | 6 Hz (step x3) | 8 Hz (step x4) |
|---|---|---|---|---|---|---|---|---|
| B | pitch | 7.99 | 1.016 | 1.067 | 1.164 | 1.335 | 2.294 | 90.691 |
| B | roll | 3.82 | 1.074 | 1.378 | 2.612 | 10.188 | 0.681 | 0.295 |
| D | pitch | 7.92 | 1.016 | 1.068 | 1.167 | 1.342 | 2.343 | 45.561 |
| D | roll | 3.82 | 1.074 | 1.379 | 2.619 | 10.009 | 0.679 | 0.294 |
| K | pitch | 6.98 | 1.021 | 1.089 | 1.226 | 1.489 | 3.827 | 3.188 |
| K | roll | 3.85 | 1.073 | 1.371 | 2.554 | 12.130 | 0.697 | 0.301 |

Check: frozen-share stiffness from column.json's nod table (governing share-weighted moment / frozen-share nod at the design preload) against this script's:

| Family | Variant | K from table N m/rad | K this script N m/rad | Source used |
|---|---|---|---|---|
| B | B matched | 8944 | 8942 | derived (frozen-share model, this script) |
| D | D matched, free-slip faces, least squash | 8799 | 8800 | derived (frozen-share model, this script) |
| K | K crown (round 1 K2b, insert 2 mm forward) | 6861 | 6847 | derived (frozen-share model, this script) |

Energy shares of the pitch stiffness (sized, fraction of K):

| Family | cable | disc_pu | ring_pu | print_petg | steel_hertz | geometric |
|---|---|---|---|---|---|---|
| B | 0.988 | 0.000 | 0.002 | 0.011 | 0.000 | -0.000 |
| D | 0.999 | 0.001 | 0.000 | 0.000 | 0.000 | -0.000 |
| K | 0.982 | 0.000 | 0.000 | 0.012 | 0.002 | 0.005 |

## Sensitivity (sized preload, eta PU low)

| Family | Scaled | Factor | Axial f_n Hz | Axial |T| 9-25 avg | Pitch f_n Hz | Roll f_n Hz | Pitch zeta |
|---|---|---|---|---|---|---|---|
| B | tendon | 0.5 | 94.5 | 1.036 | 5.65 | 2.66 | 0.006 |
| B | tendon | 1.0 | 115.9 | 1.024 | 7.99 | 3.82 | 0.005 |
| B | tendon | 2.0 | 149.8 | 1.014 | 11.28 | 5.44 | 0.005 |
| B | joint_axial | 0.5 | 105.9 | 1.029 | 7.96 | 3.82 | 0.005 |
| B | joint_axial | 1.0 | 115.9 | 1.024 | 7.99 | 3.82 | 0.005 |
| B | joint_axial | 2.0 | 133.6 | 1.018 | 8.02 | 3.82 | 0.005 |
| D | tendon | 0.5 | 68.0 | 1.073 | 5.58 | 2.65 | 0.005 |
| D | tendon | 1.0 | 95.5 | 1.036 | 7.92 | 3.82 | 0.005 |
| D | tendon | 2.0 | 134.7 | 1.018 | 11.23 | 5.44 | 0.005 |
| D | joint_axial | 0.5 | 95.2 | 1.036 | 7.92 | 3.82 | 0.005 |
| D | joint_axial | 1.0 | 95.5 | 1.036 | 7.92 | 3.82 | 0.005 |
| D | joint_axial | 2.0 | 96.1 | 1.035 | 7.93 | 3.82 | 0.005 |
| K | tendon | 0.5 | 90.1 | 1.040 | 4.94 | 2.70 | 0.005 |
| K | tendon | 1.0 | 112.3 | 1.025 | 6.98 | 3.85 | 0.005 |
| K | tendon | 2.0 | 147.1 | 1.015 | 9.85 | 5.46 | 0.005 |
| K | joint_axial | 0.5 | 104.0 | 1.030 | 6.95 | 3.85 | 0.005 |
| K | joint_axial | 1.0 | 112.3 | 1.025 | 6.98 | 3.85 | 0.005 |
| K | joint_axial | 2.0 | 127.4 | 1.020 | 7.02 | 3.85 | 0.005 |

## Other column.json variants (sized, summary)

| Variant | Family | Axial f_n taut | Axial f_n joints alone | Pitch f_n | Roll f_n | Pitch zeta (PU low) | (PU high) |
|---|---|---|---|---|---|---|---|
| B round 1 layout | B | 115.9 | 66.5 | 6.91 | 3.82 | 0.005 | 0.005 |
| D matched, bonded-formula faces, least squash | D | 95.6 | 11.0 | 7.92 | 3.81 | 0.005 | 0.005 |
| D round 1 layout, free-slip faces, least closure squeeze | D | 95.5 | 10.7 | 6.86 | 3.81 | 0.005 | 0.005 |

## Yaw

- B: no torsion stiffness in column.json (no key containing 'torsion' or 'twist_stiffness'); yaw not estimated
- D: no torsion stiffness in column.json (no key containing 'torsion' or 'twist_stiffness'); yaw not estimated
- K: no torsion stiffness in column.json (no key containing 'torsion' or 'twist_stiffness'); yaw not estimated

## Noise (D12, qualitative)

| Source | Mechanism | Families | How to quiet it | Tag |
|---|---|---|---|---|
| flexion strap reaching its length | the strap snaps taut; the level's angular velocity is arrested over the strap's stretch; a stiff strap gives a short, high force pulse that rings the printed vertebra | D, B, K | a strap with some elastic lead-in (urethane-backed or a sprung anchor); the drive slows before the column's range (soft limit in the controller); rest the strap on a pad | qualitative |
| spinous (extension) stop landing | printed or screw head meets the pad; with a hard pad the impact is a click; energy is the level's share of the block's kinetic energy at the landing speed | D, B, K | cast urethane pad (80A) on the stop screw instead of a hard pad; controller slow-down near the end of range | qualitative |
| side strap reaching its length | as the flexion strap, in side bend | D, B, K | as the flexion strap | qualitative |
| cables in tube liners | stick-slip of the 7x19 strand at the tube mouths when the tension changes slowly under a kink (squeak, tick); strand wires rubbing the liner at each step | D, B, K | PTFE liners with radiused (flared) mouths; dry-film or PTFE-coated cable; keep tension changes away from zero (preload does this) | qualitative |
| tendon going slack and taut | a slack cable slaps its tube and snaps taut on reversal (lost motion is also a knock) | any family whose preload does not cover the reversal (K at sized cable count; any family at half preload if a tendon slackens) | preload above the reversal bound (G2) | qualitative |
| crown rolling on plate | steel-on-steel rolling contact under kN squeeze: low noise if clean and greased, grit or fretting gives a grinding tick; a sprung take-up can chatter | K | grease under a loose cover; keep grit out; damp the take-up spring | qualitative |
| bored spherical pivot | stick-slip of the liner at low sliding speed under the constant squeeze (creak), most at slow bends and reversals | B | PTFE-lined maintenance-free pivot (ELGOGLIDE-type) with lower static-kinetic difference; the urethane ring in parallel damps the slip | qualitative |
| disc on its end rings | an unbonded disc creeping on its rings under shear (squeak of urethane on a smooth face) if the keys have play | D | keys cast in with no clearance; textured ring faces | qualitative |
| facet pads touching in twist | printed surfaces knocking at the twist limit | D, B, K | urethane facet pads (already in the list) | qualitative |
| drive and pulleys | gear mesh and cable on pulley; outside the column | all | outside this estimate | qualitative |

Trunk kinetic energy at 1.4 rad/s: 3.45 J (I pitch 3.52 kg m2); upper bound if a stop had to arrest the whole trunk; with the drive slowing the shaft first, the stop sees the level's share of the relative motion only (qualitative).

## Outside this estimate

- the drives' own impedance: the shafts are 'held' by actuators; gearbox, belt and controller compliance in series lower every frequency here
- tube-mouth friction (round 1 C2/C22: 6.5 to 17 % of tension) as a damper
- soft tissue, skin and the shell
- yaw unless a torsion stiffness is in column.json

