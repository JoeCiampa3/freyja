---
id: adr-0025
status: accepted
date: 2026-11-29
links: [adr-0007, adr-0008, adr-0009, adr-0036, adr-0037, adr-0042, adr-0044, adr-0045]
---
## Context

This record closes rm.v1-shoulder-concept. It fixes the v1 shoulder's kinematics, where its actuators sit, its zero and sign conventions, the shoulder joint centre the interfaces use, and the stroke home, cap and reserved stroke of the two fall zones it owns under adr-0044 D3: the lateral shoulder zone (540 J) and the hand-and-arm zone (430 J). It also carries the hand-and-arm zone's backward scenario (Joe, 2026-11-04). The concept was settled in chat with Joe between 2026-11-16 and 2026-11-29; this record writes it down.

Evidence:
- **Memo 66: axis search.** A fixed-centre gimbal can keep its singular line at least 28.9° from every required humeral direction; the model's own chain manages 0°.
- **Memo 67: the required set.** Gates 2016 Table 1 gives per-task peaks only, so the B1 box stays the required set.
- **Memos 68 to 70: shoulder room.**
  - The envelope's shoulder joint centre is 37.79 mm anterior of the model's.
  - No serial roll actuator and no coaxial chest or back motor fits.
  - The joint-local disc budget about axis 1 is 27.4 mm radius over 20 mm and 20.8 mm over 40 mm.
  - The clavicle corridor is tight.
- **Memo 71: fall arcs.** It measured stroke paths about and along the clavicle against the spine reservation.
- **Memo 72: demand.** Per-axis speed and torque on the basin-2 gimbal, closed form, checked against MuJoCo and by energy balance. It also closes memo 71's G4.

Tags are as in adr-0008.

## Decision

**D1 No shoulder-girdle DOF in v1.**
- The joint centre is fixed to the thorax in normal use.
- The thorax reserves nothing for a girdle DOF. Adding one later is a thorax revision.

**D2 Kinematics.**
- (a) A three-axis gimbal with all axes intersecting at the shoulder joint centre (SJC):
  - axis 1 fixed in the thorax;
  - axis 2 perpendicular to axis 1, carried by it;
  - axis 3 along the humerus.
- (b) Axis 1 is memo 66's basin 2: u1 = `data/shoulder/axis_search.json#/basins/1/u1`, about (−0.438, −0.571, 0.694) for the right arm in the thorax frame. Its upper end points up, behind and lateral; its lower end down, forward and medial. Over the required set R (memo 66):
  - worst angle to the singular line 25.98°;
  - rate gain: 3.15 as a bound on the whole joint-rate vector (1/σ_min), but **2.28 for any one axis** (axes 1 and 3; axis 2 is exactly 1 everywhere) (memo 72 D1, finding 1);
  - q1 span 233°, q2 span 128°.
  - The high-shelf reach (S1) and hand-behind-head (S3) clear by more than 40°.
- (c) Basin 1 (28.89°) was declined. It loses S1 (10.2° from the singular line, gain 8) and needs a 354° q1 span.
- (d) Folded arms (S4, a patch from memory) is not a requirement (Joe, 2026-11-29).
  - Memo 72 found its corner (140, 46) 1.80° from basin 2's lower singular end, gain 31.9 per axis. The hand estimate of about 20° was wrong.
  - Many folded-arm poses lie far from the singular line, so if folded arms ever becomes a requirement, it is sourced and checked against u1 first. Until then the region near the lower end is a pose the controller avoids, not one the hardware must serve.
- (e) The required set is B1 as memo 66 used it. Its overstatement and its contralateral 105° edge are recorded in memo 66 and carried here.

**D3 Conventions.** Right arm, thorax model frame (x anterior, y left, z up).
- **Neutral.** q = 0 is the neutral hanging arm: humerus down, elbow at 90°, forearm anterior (ISB zero axial rotation). Each zero is a body-relative pose, not a world orientation.
- **Axes.**
  - a1 = u1, oriented to its upper end.
  - a2(0) = unit(u1 × d0), where d0 = (0, 0, −1) is the distal humerus direction at neutral; a2 rotates with q1.
  - a3 is the humerus axis pointing proximally, a3(0) = (0, 0, 1).
- **Orientation.** R(q) = R(u1, q1) R(a2(0), q2) R(a3(0), q3) applied to the neutral humerus frame, right-handed about each axis.
- **Sense at neutral** (memo 72):
  - +q1 moves the elbow anterior and lateral: elevation in the plane φ = 52.5°, with an internal-rotation component of 0.694.
  - +q2 moves the elbow anterior and medial: elevation in the plane φ = 142.5° (cross-body, toward the lower singular end).
  - +q3 is internal rotation (`checks/joint_polarity.yaml`).
- **Axial convention of the map.** Anatomical axial rotation is swing-twist: ISB φ + ψ, which puts pure flexion and pure abduction at zero axial rotation (Joe, 2026-11-29; memo 72 finding 3). Static maxima agree with the other two definitions to 1.1e-4 N·m.
- **Neutral is not perpendicular to u1.** At neutral the humerus is 46° from u1's lower end. memo 66's q2 offset of about 44° appears here as a stop offset, not as the zero.
- **Left side.** The y-mirror, with clinical senses preserved.
- **Simulation.** The sim is not re-chained. Hardware-axis quantities come from a map between the anatomical pose and the gimbal. Re-chaining waits for the first arm task simulated in combined shoulder poses (adr-0043's deferral).

**D4 Actuation and placement.**
- (a) **Axis 1 (pitch):** a hollow actuator driven from the thorax side. It is coaxial with axis 1 at the joint, inside the disc budget (R_20 27.4 mm, R_40 20.8 mm, memo 70), or offset with a belt toward the off-axis chest room (memo 70's free-sphere hint: radius 42.5 mm, 149 mm from the SJC).
- (b) **Axis 2 (roll):** driven from the thorax by a cable pair routed through the pitch bore, close to axis 1: a twisted pair or Bowden cables. Pitch-roll coupling is then second order and symmetric. No differential is needed.
- (c) **Axis 3 (yaw):** an actuator in the proximal upper arm. Its selection joins the blockers of rm.v1-upper-arm-designed (rm.v1-shoulder-concept's node body).
- (d) **Sizing.** All three are small actuators: nothing on the arm needs AKH70-class torque. Design intent is a 1 kg payload plus the arm's own mass, with speed and articulation over torque; the arm must never look speed-limited. The shoulder is task class (adr-0009 D4). Falls do not size the actuators (D7).
- (e) **Demand** (memo 72; at the hinge, no factor, adr-0009 D1).

  *Speed rows* [design, provisional; Joe, 2026-11-29]:
  - **Loaded, 1 kg:** 360 deg/s peak arm speed.
  - **Unloaded:** 720 deg/s.
  - Neither row has a source. The only sourced figure is Rosenberg 2024: an effortless hand-behind-head movement, about 161 deg/s peak (memo arithmetic from an 85.7 deg/s mean; ten healthy 60-year-olds). The nearest daily-task figure, 100 to 221 deg/s from a secondary citation of Valevicius 2019, is unverified.
  - If actuators that serve these rows do not fit (D4f), the rows are lowered by Joe's ruling. Loaded motion is not meant to be fast. Torque scales with roughly ω² above about 300 deg/s.

  Per axis, axes 1 / 2 / 3, at memo 72's worst over R, the axial box and the elbow range, payload held everywhere [design]:

  | | pitch | roll | yaw |
  |---|---|---|---|
  | peak speed, 360 deg/s (rad/s) | 14.3 | 6.3 | 14.3 |
  | peak speed, 720 deg/s (rad/s) | 28.7 | 12.6 | 28.7 |
  | static, 1 kg (N·m) | 8.68 | 12.06 | 4.74 |
  | swing peak, 1 kg at 360 deg/s (N·m) | 20.5 | 31.3 | 9.8 |
  | swing peak, unloaded at 720 deg/s (N·m) | 27.4 | 42.2 | 9.0 |
  | peak power, 1 kg at 360 deg/s (W) | 126 | 116 | 50 |

  - 1/σ_min bounds the whole rate vector at 3.15 × the arm's speed. No single axis exceeds 2.28 ×.
  - Roll carries almost all the gravity moment and is the torque axis. Pitch is the power axis. Yaw needs pitch's speed at about a third of roll's torque. Yaw's static case is 4.74 N·m, not the elbow's 5.00, because the upper arm's centre of mass is 18.6 mm posterior of its axis.
  - Memo 72's 720 deg/s loaded rows (61.5 / 95.0 / 25.1 N·m, 806 W on pitch) are on file and do not size anything.
  - For scale only, a crude ω² scaling at 220 deg/s loaded gives roughly 13 / 19 / 7 N·m [memo arithmetic].
  - The (τ, q̇) samples per trial are in `data/shoulder/demand.json` for adr-0009's envelope row.
- (f) **Placement check** [PENDING: packaging brief]. Each axis gets a candidate small-actuator envelope against its room:
  - pitch: the axis-1 disc budget, or a belt to the off-axis room;
  - roll: the actuator in the chest, with the cable path through the pitch bore and the clavicle corridor;
  - yaw: the proximal upper arm, whose inscribed radius is 32 to 35 mm from 45 to 75 mm below the SJC (`data/envelope/upper_arm_R_sections.csv`, `cheb_r_t5`), beside the elbow drive. The dip to 19 to 21 mm at 85 to 95 mm is to be checked as fold or cut artefact.
  - **Roll's cable is the likely binding item.** At 31.3 N·m on a capstan of about 20 mm radius, the cable tension is about 1.6 kN (static 12.1 N·m: about 0.6 kN), through a corridor 16 to 19 mm across with the spine reservation on [memo arithmetic].
- (g) **Ruled out:**
  - a serial roll actuator riding on the axis-1 stage (memo 70 answer 1: 6.7 mm of disc over a 90 mm window);
  - a motor coaxial with axis 1 in the chest or back with a shaft to the joint (memo 70 answer 2: the axis passes 2.84 mm from the axillary skin at s = −74 mm);
  - a bevel differential (D4b makes it unnecessary).

**D5 The shoulder joint centre.**
- (a) **Interfaces use the envelope's SJC.** That is the mesh SJC carried through the trunk registration (shoulder room brief, Amendment 1 R1), which is adr-0042 D1's shoulder node: (51.60, −192.33, −77.57) mm in the thorax model frame, computed, never typed. It is the thorax side of the thorax–shoulder interface and the origin of the upper arm's shoulder frame (adr-0045 D3a).
- (b) **The model's SJC is 37.79 mm posterior of it.**
  - The model's `upper_arm_right` position comes from the sheet's 'MuJoCo Positions '!B9, Dumas 2007 Table 1's SJC in the torso frame scaled by 1.0626: 13.81 mm anterior of the CJC. The offset is sourced.
  - The error is the zero pose: it stands every Dumas segment frame upright on a vertical stack above the lumbar joint, which sits 56.7 mm behind the hip. Nothing in the sheet sets the torso's standing inclination.
  - The model's SJC is therefore 8.5 mm from the back skin; the mesh's is mid-depth.
  - This record does not fix the model. Fixing its posture from the mesh is a separate item (Joe, 2026-11-28).
- (c) **u1 is stated in the hardware thorax frame.** A posture fix that rotates the model's thorax frame relative to the body triggers a rerun of memo 66's search on the rotated required set. As a trunk rotation it would be about 5 to 6° (37.8 mm over about 380 mm), and 25.98° has margin for that.

**D6 The clavicle and the sternal joint.** One per side.
- (a) **Kinematics.** The shoulder module hangs on a clavicle member with a spherical sternal joint.
  - The joint locks spin about the member's axis.
  - The member is telescoping, so the SJC has three small translational freedoms: two by rotation about the sternal joint, one along the member.
  - All three are held rigid in normal use by preloaded detents and yield only in a fall.
- (b) **Pivot position.** The pivot is the Dumas SUP landmark, scaled, at a lateral offset c [source needed] and set deeper than the notch: memo 70's node ball is 11.8 to 13.75 mm, bound by skin. Memo 71 ran c = 15, 25 and 35 mm and insets i = 0, 15 and 30 mm. Numbers below are at c = 25 mm with the spread over c stated.
- (c) **The yielding element acts at a lever, not in the ball.** At 20 kN on a 167 mm lever the pivot sees about 3.35 kN·m; holding that by detents in a ball of about 20 mm radius needs about 170 kN tangential. An element near the member's lateral end sees about the cap.
- (d) **Normal loads stay far below the detents.** In normal use the pivot sees the shoulder's reaction moment (at most 31 N·m at the loaded speed row, D4e) plus the arm's weight and inertial force on the 167 mm lever: about 140 N·m all told, even at the unloaded 720 deg/s row [memo arithmetic]. The detent holds about 3.35 kN·m, more than 20 times that. The detents must not creep or chatter under service vibration [design requirement; unchecked].
- (e) **Load path.** A fall force on the arm reaches the clavicle through the SJC: at fall forces the gimbal's torque limits (slip clutch or passive torque limit per axis, adr-0037 D5 level 2) make the joint a near-pin [design]. The gimbal's bearings are bypassed (adr-0037 D5 level 1). A secondary contact engages under overload deflection and carries the load from the humeral side to the clavicle side around the bearings, in any arm pose.
  - Indicated, not decided: a spherical bypass concentric with the SJC. It works in every pose because the joint ball is pose-invariant (memo 70's B, R_B 29.33 mm).
- (f) **Placement of the axial stroke.** The axial stroke sits in each member (P-A of memo 71).
  - The shared transverse element (P-B) is rejected: the two members meet at the sternum after 2c − r_R − r_L, which is 23.3 mm at c = 25 against the 28.1 mm needed even at 40 kN, and 46.4 mm only at c = 35.

**D7 Fall zones: mechanism, cap, stroke** (adr-0044 D2).

(a) **Modes and cases.** For a force f on the SJC:
- a = f · (−u_c) is the share along the member (compression positive);
- ℓ = |(SJC − P) × f| is the lever about the pivot (memo 71).

| Case | Zone | E | a | ℓ (mm) | Stroke mode |
|---|---|---|---|---|---|
| forward arrest, arm flexion 60 to 150° | hand-and-arm | 430 J | −0.31 to −0.07 | 168 to 176 | rotation about P |
| backward arrest, arm extension 30 to 57.3° | hand-and-arm | 430 J | 0.30 to 0.31 | 167 to 168 | rotation about P |
| sideways arrest, abduction 60 to 120° | hand-and-arm | 430 J | 0.71 to 0.95 | 55 to 125 | axial in the member |
| lateral, shoulder first, γ −15 to 45° | lateral shoulder | 540 J | 0.83 to 0.98 | 38 to 97 | axial in the member |

The direction families are [design] (memo 71 inputs). For the lateral zone γ = 0 governs, pure medial, because no landing posture is credited (adr-0036).

(b) **Cap.** F_cap = 20 kN for both zones. Under adr-0044 D2 it is the lowest value in the series at which the stroke home holds s_res, given two things:
- **(i) The excursion limit [design].** The shoulder module may move at most s_res at 20 kN along the force: 45 mm for the arm cases, 57 mm for the lateral case. 10 kN would move the shoulder 90 mm (29 to 37° about the pivot) or 112.5 mm medially. Nothing yet shows the shoulder's shell and its seam with the thorax allow that. The limit is a statement about the shell, which does not exist; it is verified when the shoulder shell is designed or mocked up (Consequences).
- **(ii) The geometry of memo 71.**
  - Rotation paths, joint ball only, with the spine reservations on, reach at least 57 mm in every forward and backward direction, at every c and inset. That is above 20 kN's 45 mm. The least is forward 150° at c = 35, which binds on m2. The clavicle member itself binds on m2 at rest because memo 70 sized it tangent; D8(c) sizes it with clearance.
  - Axial paths reach 112.5 mm with the spine modules absent, but only 22.1 mm with `part.spine.m2` as placed. So the lateral cap holds only under D8(a).

(c) **Reserved strokes.** s_res = 1.25 E / (η F_cap) with η = 0.6 (adr-0037 D2a, D2d), rounded up to the next millimetre (adr-0037 D3):
- **Hand-and-arm.** 45 mm along the force. In rotation that is Δθ_res = 1.25 E / (η T_cap) with T_cap = F_cap × ℓ_min, where ℓ_min is the shortest lever of the forward and backward families:
  - at c = 25: T_cap 3.35 kN·m and Δθ_res 15.3°;
  - over c = 15 to 35: 3.55 to 3.14 kN·m and 14.5° to 16.3°.
  - The sideways arrest uses the axial stroke, 45 mm of the 57 mm reserved.
- **Lateral shoulder.** 57 mm along the force, which is 60 mm along the member at a = 0.95.
- **Direction.** Rotation is reserved in every direction perpendicular to the member, covering the posteromedial forward arc and the anteromedial backward arc (adr-0008 D6c). Axial travel is reserved medially.

(d) **The yield surface must be round.** The contact force at yield must be F_cap, within the tolerance of the absorber's characteristic, in every direction of the D7(a) families. A mechanism with two independent modes, each capped for its pure direction, yields higher at oblique directions [derived, memo 71 geometry, c = 25, T_cap 3.35 kN·m and the axial element at 20 kN]:
- sideways 120°: 26.8 kN;
- lateral 45°: 24.1 kN;
- lateral −15°: 23.3 kN;
- sideways 60°: 21.3 kN.
The worst is up to about 1.35 × F_cap. A yield force above the cap breaks the interface rating (D7e). One below it needs more stroke than reserved, because s_res assumes η F_cap.
- Indicated, not decided: a single absorber acting on the SJC's displacement in any direction, one per side, serving both zones, with the sternal joint and telescoping member as its guide.
- If the detail design cannot meet a round surface, the rating rises to 1.5 × the worst oblique yield force by a superseding record, and the strokes are re-derived.

(e) **Ratings** (adr-0037 D4a):
- the thorax–shoulder interface and the load path from the SJC to the sternal joint: 1.5 × 20 = 30 kN in every direction of D7(a);
- the upper arm's proximal structure and the bypass of D6(e): the same, for the cases whose contact is the upper arm (adr-0045 D5).
- adr-0008 D6(f)'s 30 kN axial rating on the elbow stop and upper-arm column stands.
- The moment on the shoulder mounts (adr-0008 D6h) is set by the shoulder detail design. [Open]

(f) **Backward arrest.** This record carries it as a scenario of the hand-and-arm zone, a direction adr-0044 D4 could not add by Revisions.
- **Energy.** 430 J, assumed equal to the forward case (adr-0008 D6c) [design: assumed]. A rough heel-pivot check gave 420 to 427 J for arms leaning toward the feet. It is not in a committed script; fall-inputs brief T2 would commit it and stays held.
- **Direction.** Anteromedial at the shoulder.
- **Stroke.** 45 mm along the force, in rotation (D7c).
- `lc.fall-hand-arm-backward` cites this clause.

(g) **Flag of lc.fall-shoulder-lateral on seg.upper_arm: structural.** This replaces adr-0045 D5(e)'s provisional "clearance constraint". The case strikes the upper arm's skin (memo 59 finding 7), and under D6(e) the force passes through the upper arm's proximal structure and the bypass into the clavicle. The upper-arm characterization's Group L assumes the old flag, so its brief is amended before Group L runs.

(h) **Housing and mass claim** (adr-0037 D6, D7).
- The absorbers belong to the clavicle, which is thorax structure. So both zones' reservations are housed in the thorax, and the hand-and-arm zone moves from upper_arm to thorax.
- At 20 kN, per 0037 D7's element, rounded up to the next 0.05 kg:
  - lateral shoulder: standoff 40 mm, 0.117 kg, claim 0.15 kg per unit (was 0.20);
  - hand-and-arm: standoff 30 mm, 0.072 kg, claim 0.10 kg per unit (was 0.15).
- The claims are kept per zone even if one absorber serves both (D7d), because a claim is a lower bound and may be released later but not grown.
- The thorax claim becomes 0.50 kg and the upper arm's 0. The total goes from 3.50 to 3.30 kg.

**D8 Requirements this record places on other work.**
- (a) **Spine reservation** (rm.v1-spine-reservation-decided). If a spine module sits in the thorax, it leaves clear the shoulder module's axial channel: the joint ball swept 60 mm medially along the member, plus the module's clearance.
  - As placed, m2's clearance surface meets the ball after 22.1 mm.
  - The channel needs about 34 mm more along the path, memo arithmetic from 56.3 against 22.1 mm.
  - Until the spine reservation is decided, the lateral zone's cap holds on this requirement and is not shown by geometry.
- (b) **Swept-volume reservation.** The module and member, swept over the reserved strokes (the rotation cone to Δθ_res and the axial channel to 60 mm), become a `reserved` component in the thorax registry, generated from memo 71's paths. Every later thorax part, including the roll actuator, the pitch actuator's mount and the harness, is checked against it.
- (c) **The clavicle member.**
  - It carries the 30 kN rating.
  - It houses the axial stroke and passes the roll cable and harness.
  - With m2 as placed, its radius is at most 8.7 mm at rest (memo 70 M4, reservations on), and memo 71 found it tangent to m2. It is sized with a stated clearance to m2. [Open risk: whether a member that small carries the rating, the absorber and the cable. A CFRP tube is the candidate (Joe); honeycomb fill would raise its crush force and close its bore to the cable.]
- (d) **Shell seam.** The shoulder shell and its seam with the thorax shell allow the module's excursion over every reserved stroke. That is D7(b)(i)'s limit, stated here as a requirement on the shell design.

## Consequences

- adr-0037 gains two Revisions entries pointing here, per adr-0044 D2: each zone's first cap at 20 kN, its reserved stroke, its housing moved or confirmed in the thorax, and its claim released. adr-0044 D4's tests apply to the backward direction only through this record, which is a new record.
- adr-0045 D5(e)'s flag moves (D7g). `upper-arm-characterization-brief.md` gains an amendment before Group L: lc.fall-shoulder-lateral is structural; G-L6's row changes; and the backward case reads D7(f).
- rm.v1-fall-case-arm-backward is unblocked once this record is accepted.
- The lateral zone's cap rests on D8(a) until rm.v1-spine-reservation-decided closes. If that decision cannot clear the channel, this record is superseded for the lateral zone: either a higher cap (40 kN needs about 6 mm more than m2 leaves) or a different stroke home.
- Every stroke figure here is an upper bound on room: memo 71's fixed set holds reservations only.
- The yaw actuator in the upper arm joins the blockers of rm.v1-upper-arm-designed. The upper arm's room must hold it beside the elbow drive.
- Memo 72's demand feeds rm.v1-shoulder-actuator-map later. This record carries no factor and selects nothing.
- The model's SJC offset (D5b) affects the sim's arm placement and whole-body centre of mass. It is about 3 mm anterior once fixed (estimate). It changes nothing here.

## Rejected options, and why each one died

- *A shoulder-girdle DOF in v1.* Not needed for v1's tasks; it costs thorax volume and an actuator. Adding it later is a thorax revision, accepted.
- *Basin 1 for axis 1.* It loses the high shelf and needs a 354° q1 span (D2c).
- *A bevel differential with both motors in the thorax.* The cable roll makes it unnecessary, and memo 70 shows no coaxial room for its inputs.
- *A serial roll actuator on the axis-1 stage.* It does not fit (memo 70).
- *A coaxial pitch motor in the chest.* There is no shaft path past the axilla (memo 70).
- *Re-chaining the sim to the hardware axes now.* No simulated task needs combined shoulder poses yet.
- *The model's SJC as the interface centre.* It sits 8.5 mm from the back skin (D5).
- *Rotation alone as the lateral stroke home.* A medial force passes 55 mm from the pivot, needing about 59° for 57 mm; the force at a torque cap grows as the lever shrinks.
- *A linear stroke in the shoulder shell for the lateral zone.* 14.3 mm of room against 29 mm even at 40 kN (memo 59).
- *One shared axial element between the sternal joints.* The members meet after 23.3 mm at c = 25 (D6f).
- *Detents inside the spherical joint.* kN·m-class torque on a small ball (D6c).
- *10 kN caps.* Room allows them with m2 moved, but the shoulder would travel 90 to 112 mm (D7b).
- *40 kN caps.* They would fit if m2 moved about 6 mm, but put 60 kN through the clavicle, sternum and gimbal bypass, and the arm's 30 kN rating would have to rise.
- *Two independent yield modes each capped at F_cap.* Up to 1.35 × F_cap at oblique directions (D7d).

## Open

- c, the sternoclavicular offset [source needed]. The levers, T_cap and Δθ_res move with it.
- The placement check (D4f), and with it roll's cable tension through the corridor.
- A source for the loaded speed row (D4e). The unloaded row is sourced (Amendments, 2026-12-02, second entry). Valevicius 2018, the tasks' paper, may give the objects' masses.
- Axis-3 span and the mechanical stops of all three axes over R.
- How the humerus's room is shared between yaw and the elbow drive (memo 81 findings 2 and 3), and the column's route past the elbow's flexion keep-out M3.
- The shoulder mounts' moment rating (adr-0008 D6h).
- The member's feasibility (D8c) and the round yield surface (D7d), both for the shoulder detail design.
- Fall-inputs brief T2 (backward energy script), held.

## Amendments

- 2026-11-29. Factual correction; no decision changes. D7(h) said "The thorax claim becomes 0.50 kg". The 0.50 kg is the two zones' share: 0.30 kg lateral shoulder and 0.20 kg hand-and-arm. The thorax's total fall claim, with the back and chest zones, becomes 1.30 kg (was 1.20). The upper arm's goes from 0.30 kg to 0, and the total from 3.50 to 3.30 kg, as stated. Cause: Claude's check while writing adr-0037's Revisions entry.
- 2026-11-29. D4(e) and D4(f), after memo 75 (the placement check); Joe's rulings.
  - **(1) The unloaded speed row becomes 540 deg/s** (was 720), under D4(e)'s downsizing clause. It is still [design] and provisional: a sourced arm speed replaces it, and it may go lower. The loaded row stays 360 deg/s with 1 kg. At 360 / 540, memo 75's best candidates are:
    - pitch: AKE90-8 by Bowden (P3) at 0.79, excluding the bend at the pivot, which is not yet placed;
    - roll: the same unit at 0.57, both at μ = 0.10.
  - **(2) Yaw stays in the upper arm** (D4(c) stands). Thorax-fixed yaw (memo 75's Y3) is rejected, because the thorax is needed for compute, battery, the spine actuators and the spine column. No catalog unit fits the arm: every one that passes the screen is Ø79 mm or more, against the proximal arm's inscribed diameter of about 70 mm. Yaw is therefore a custom actuator, long and thin, along the humerus: a frameless motor with a custom or catalogue reducer. Its concept is open.
  - **(3) D4(f) is closed for roll, provisionally.** R1 passes with the AKE90-8 (1.4 kg, external driver) at μ = 0.10, and fails at 0.20 on the 720 row. μ is unsourced.
  - **(4) D8(c) is partly realised.** The corridor carries the roll pair with +0.72 mm to spare at c = 25 with the reservations on, and fails by 0.06 mm at c = 15. A second pair does not fit while m2 sits where it does.
  - **(5) Pitch's pass depends on its placement.** The 360 / 540 figure excludes the bend at the pivot, so pitch's pass is provisional until a placement run includes it.
  - Cause: memo 75 and Joe, 2026-11-29.
- 2026-12-02. D4(e), D4(f) and the Open list, after memo 81 (the yaw concept brief, Group A); Joe's ruling on the speed row.
  - **(1) The loaded speed row becomes 180 deg/s with 1 kg** (was 360), under D4(e)'s downsizing clause: fast loaded swings are omitted from v1. The unloaded row stays 540 deg/s. Both stay [design] and provisional until a sourced arm speed replaces them. 180 deg/s is the closest row to the one sourced figure, Rosenberg 2024's peak of about 161 deg/s (memo 72). Every screen from here runs at 180 / 540.
  - **(2) Factual correction to D4(f) and the 2026-11-29 entry (2).** The proximal arm's "inscribed radius 32 to 35 mm" ("inscribed diameter of about 70 mm") is the radius about the section's own centre. Axis 3 runs 6 to 9 mm lateral of that centre from 44 to 114 mm below the SJC, so the lateral skin sets the room for anything turning about axis 3: a radius of 24.0 to 25.5 mm at t = 5 (memo 81 finding 2). After the column's 1.5 mm wall, the longest coaxial box is about Ø44 over 100.7 mm, from 44.3 to 145 mm below the SJC, with the yaw stage proxy; nothing of Ø46 or more has a usable length.
  - **(3) The Open item "the dip at 85 to 95 mm below the SJC: fold or cut artefact" is closed: neither.** It is an unlabelled hole of 5 voxels inside the arm's cache, about 32 mm from the skin (memo 81 finding 1). The ledger's rows 120 and 130 are wrong by it until `tools/envelope`'s pinholes are fixed; the coaxial room is not.
  - **(4) The elbow's flexion keep-out M3 reaches axis 3** from about 145 mm below the SJC and covers it from 192 mm to the elbow zone (memo 81 finding 3). So the Ø44 box is the humerus's only coaxial room, and yaw and the elbow drive compete for it. The new Open item replaces the closed one.
  - Cause: memo 81 and Joe, 2026-12-02.
- 2026-12-02 (second entry). D4(e), after memo 83 (the arm speed source brief, Group A); Joe's rulings, by chat.
  - **(1) The unloaded basis row becomes 331.8 deg/s** (was 540) [sourced floor]. It is Valevicius et al. 2019 (accepted manuscript, open; `data/shoulder/sources/valevicius2019.yaml`), Table 2, Cup Transfer, Movement 3, shoulder flexion/extension, the mean of per-trial peak angular velocities, 221.8 deg/s, plus 2 SD (55.0 deg/s, between participants): 331.8 deg/s, about the 97.5th percentile of participants' mean peaks if they are normal (assumed; the paper gives no distribution). Rows 132 and 133 of the YAML. 540 deg/s stays in the speed family as the expressive row, information only.
  - **(2) The loaded basis row stays 180 deg/s with 1 kg** [design]. The paper prints no object mass and does not separate the reach from the transport, so it neither supports nor refutes it. 221.8 deg/s (R1) enters the family as information.
  - **(3) What the row is.** It comes from pick-and-place tasks in 20 healthy adults (mean age 25.8). It is a floor for lifelike motion, not a ceiling: gesture and waving are not in the paper. Taking it as the basis gives up fast expressive arm motion in v1, as far as 540 exceeds it.
  - **(4) The mapping.** The paper's velocities are rates of Cardan angles. The shoulder flexion/extension rate is taken as the humerus's peak angular speed (memo 83's direct mapping). If abduction is the middle angle, the humerus turns at least 0.880 times as fast at that instant (cos 28.4°), so at least 291.9 deg/s at the new row: the mapping decides no row.
  - **(5) Factual correction.** D4(e)'s "100 to 221 deg/s from a secondary citation of Valevicius 2019, unverified" is verified against the manuscript: shoulder flexion/extension 100.4 (Cup, Movement 2) to 221.8 (Cup, Movement 3).
  - **(6) Checks.** Memo 83's Group A gate table is accepted. Two of its cells, 221.8 ± 55.0 and 178.7 ± 54.2 (Table 2, PDF page 31), were checked by Claude against the PDF on 2026-12-02, with the table's other shoulder and trunk cells for Cup Transfer; all match the YAML. That is Claude's reading of one page, not an independent second reader.
  - Cause: memo 83 and Joe, 2026-12-02.
- 2026-12-03. D4(c) and D4(f), after memo 84 (the arm speed source brief, Group B); Joe's rulings.
  - **(1) No yaw concept passes at the sourced basis** (180 deg/s with 1 kg; 331.8 deg/s unloaded), under the hold-by-brake sensitivity, or in a Ø45 box. The closest concepts fail only on defaults: the motor's T_rep = T_cont (adr-0009 D6) and maxon's continuous input speed taken as a maximum. adr-0046 replaces the first for frameless kits.
  - **(2) The Ø45 box with Parker's K044 is closed.** The box is 97.67 mm long with no radial margin, and no concept passes in it.
  - **(3) Pitch and roll at 180 / 331.8, report only:** every top-three pitch entry passes (7 of 9 failed at 180 / 540), and roll's pass at lower utilisation. The packaging rerun at the sourced basis is the shoulder rerun brief's Group B.
  - **(4)** Memo 84's gate table is accepted.
  - Cause: memo 84 and Joe, 2026-12-03.
- 2026-12-26. D4(e), after memo 129p (the controller's arm movements) and memo 161; Joe's ruling on the speed row.
  - **(1) The unloaded basis row becomes 221.8 deg/s** (was 331.8). It is Valevicius 2019's mean of per-trial peaks without the 2 SD (R1; the 2026-12-02 second entry, (1)), so about half of the participants peak faster in that task. The loaded row stays 180 deg/s with 1 kg. 331.8 deg/s becomes information. Joe: reopen the cut if it does not meaningfully change the class of the shoulder's motors. It does so only with (5), so the cut stands with (5).
  - **(2) The simulated arm movements join the strokes as demand.** `data/shoulder/arm_runs/loaded.json` and `unloaded.json` hold the controller's five movements, standing and at 0.5 m/s, at both basis rows. The drive map takes them at the model's hinges and carries them to D2's axes by the gimbal element: a change of coordinates, with no change to the model.
  - **(3) Walking loads exceed the strokes'.** With 1 kg, pitch / roll / yaw see 10.8 / 17.4 / 7.9 N·m walking against 10.3 / 15.6 / 6.0 in the strokes.
  - **(4) Report only.** `data/shoulder/motor_class.json` holds which motor passes on each axis at both speeds, with the condition of (1).
  - **(5) The slow-down** (Joe, 2026-12-26) [design]. No motor axis turns faster than 1.75 times the row's arm speed: 388 deg/s at the unloaded row, 315 at the loaded one. D2(b)'s gain is 2.28 at worst over R, so the arm itself slows where the humerus is within 34.8° of axis 1's line (asin 1/1.75). That is a cone about each end: up, behind and lateral; and down, forward and medial, which holds D2(d)'s folded arms.
    - It is a controller rule. 1.75 is the most the sagittal strokes reach, so they keep full speed. 2.0 and 1.5 were also tried: at 2.0 the 69 mm motor is at 94 to 105 %, so 1.75 is also about where it starts to pass (memo 161).
    - The motor comparison of (4) applies it. The drive map and the packaging check do not yet: their strokes run at full speed, which asks more of the motors, not less.
    - D4(d)'s "the arm must never look speed-limited" gives way inside the two cones. `docs/levers.md` lists what is given up.
  - **(6) The axes stand.** Joe confirmed D2's axis 1 as the working axis and may revisit the gimbal for its cost, 2026-12-26.
  - Cause: memo 129p, memo 161 and Joe, 2026-12-26.
