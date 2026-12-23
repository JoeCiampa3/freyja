# Freyja spine design

Dec 12, 2026 · @Joe

## Purpose

This is the working notebook for Freyja's spine: ideas, decisions, sourced numbers and open questions. It is a discussion document, not a spec. Once the design settles, it moves into the repo with a brief for Claude Code. No code or placement work comes from it until then, and no placement is committed before Harmonia covers every segment.

## Decisions so far

Joe decided these in the spine design thread on 2026-12-12 and 2026-12-13.

| Topic | Decision |
| --- | --- |
| V1 scope | The spine has full motion in V1. It locks only during gait. |
| Fallback | If the spine causes serious trouble, it does not block V1. Build only the actuation gait needs. |
| T1 to T9 | Rigid with the ribcage by default. Revisit only if a high-fidelity digital clone shows the difference is readily noticeable. |
| Four zones | Approved: neck, T1 to T9 cage block, T10 to L1 junction, lumbar. |
| T10 to L1 junction | Not twist-only. It may also flex, extend and bend sideways, by whatever amount the real spine does there. This holds whether it uses discrete joints or a continuum. |
| First twist joint | At T7/8, T8/9 or T9/10, just below the ring of ribs 1 to 7 and the sternum. The exact level is settled later in the design. |
| Ribcage | 1:1 ribcage, printed filament in V1, CFRP in V2 or later. Upper ribs and sternum are the heavy load bearers. Lower ribs may be compliant. |
| Build (current lead) | A cable-strung column: vertebrae threaded on tensioned cables, with unbonded, replaceable rubber discs between them. This is the current lead, not a full commitment. Discrete ball joints are the fallback. |
| Drive concept | One actuator per axis drives the whole column, with hard stops on the vertebrae setting each level's limits. No per-level control. |
| Actuator placement | Left open on purpose as Harmonia fit-outs. Only how the actuators drive the spine is designed here. The spine and pelvis bodies themselves are close to fixed. |
| Walking | Keep an active base joint (LSJ) in gait, because gait benefits from it, and seal the rest of the spine until the controllers are better and she has proven she can walk. There is no lock mechanism: the spine is locked by hand in V1, which is a platform to iterate from, not an autonomous robot. |
| Parts | The T1 to T9 block is one piece, and every vertebra below it is its own part. Vertebra shapes start from the human bones already fitted in the CAD model. The spinous processes double as extension stops and as visible anatomy. The neck is out of scope for now. |
| Materials | Printed filament vertebrae in V1, with forged carbon considered once the shapes stop changing. |
| Deferred | Whether vertebra connections should be sacrificial in a fall waits for fall modelling. |

Record 0041 (spine reservation, proposed on PR 100) was never accepted and is not on main. It says the thoracic and cervical spine are rigid in V1, which conflicts with the V1 scope above.

## The four zones

&#91;embedded content: four spine zones · side view, schematic, not to scale\]

The cage block (grey) carries the sternum and ribs 1 to 9. Ribs 10 to 12 attach to the junction vertebrae, so they must flex when the junction moves. The heavy ribs 1 to 7 form the ring that takes fall loads.

## Range of motion by zone

With T1 to T9 rigid, Freyja keeps about half the thoracic forward-and-back bend (15° of 32°) but only a third of the thoracic twist (7° of 21° to each side). The lumbar spine cannot make up the twist, because it turns only 4 to 12° to each side in life. Most trunk twist therefore has to come from the T10 to L1 junction.

How to read the numbers: forward bend is flexion plus extension, as a total. Side bend and twist are to one side. A "level" is the joint between two neighbouring vertebrae. The block's levels are T1/2 to T8/9 (8 levels). The junction's are T9/10 to T12/L1 (4 levels).

| Zone | Forward and back bend (total) | Side bend (one side) | Twist (one side) | Sources and confidence |
| --- | --- | --- | --- | --- |
| Neck, skull to C7/T1 | 102° (6 to 16° per level) | 5 to 11° per level, 3° at skull/C1 | 34 to 40° at C1/C2 alone, then 2 to 8° per level | In vivo, pooled review. Textbook agrees below C2 and gives C1/C2 40° per side |
| T1 to T9 cage block | 16.8° (1 to 4° per level) | 9.9° (0.8 to 1.7° per level) | 14.3° (1.2 to 2.5° per level) | All three in vivo: healthy adults, CT, lying down |
| T10 to L1 junction | 14.9° (3.3 to 4.2° per level) | 7.9° (1.6 to 2.3° per level) | 7.1° (2.7° at T9/10, down to 0.5° at T12/L1) | Same as the block |
| Lumbar, L1/2 to L5/S1 | 63° (10 to 15° per level) | 17 to 23° | 4 to 12° | In vivo. Two sources bracket side bend and twist |

Sources: neck from [Lindenmann 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9794546/) (its Figure 2) and White and Panjabi 1990 (Tables 2-1, 2-2). Thoracic bend from [Morita 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3940794). Thoracic twist from [Fujimori 2012](https://www.researchgate.net/publication/228444320_Kinematics_of_the_Thoracic_Spine_in_Trunk_Rotation_In_Vivo_3-Dimensional_Analysis) and side bend from [Fujimori 2014](https://doi.org/10.1016/j.spinee.2013.11.054), both on healthy men moving as far as they can. Lumbar from [Widmer 2019](https://doi.org/10.1007/s10439-019-02252-x) (pooled in-vivo studies) and Pearcy and Tibrewal 1984 (biplanar X-ray). The textbook's thoracic figures run 1.4 to 4.6 times these in-vivo values, so it is used only for the neck. Xu 2022 reports 8 to 17° of lumbar twist per level, far outside every other source, so it is left out.

&#91;embedded content: Morita 2013 (bend), Fujimori 2014 (side bend), Fujimori 2012 (twist); in vivo CT, per-level means\]

Twist peaks at T9/10, right at the block's lower edge, and falls to almost nothing at T12/L1.

What this means for the design:

- **Twist is the motion the rigid block costs most.** A human spreads its twist through T6 to T11. Freyja would put it all at the junction, so the twist looks lower and more concentrated. The lumbar spine cannot take over, since it twists only 4 to 12° to each side. This is the first thing the digital clone should test.
- **Forward bend and side bend each lose about half.** Both are spread thin through the block, 1 to 4° per level, so the loss may be hard to see. T1/2 and T2/3 carry 6.5° of the forward bend, and the neck zone's base could take that share.
- **The junction should do all three motions.** Its human share is about 15° of bend, 8° of side bend and 7° of twist to each side.

## Where the first twist joint can go

The highest practical twist joint sits just below the last rib that is stiffly tied to the sternum. With the T1 to T9 block, that is T9/10.

- **Ribs 1 to 7 and the sternum make a closed ring.** A twist joint between two of their vertebrae would turn the spine while the sternum holds the rib fronts still. The ring would lock it unless the ribs or their joints give.
- **Ribs 8 to 10 reach the sternum only through the shared cartilage strip.** A joint at T8 to T10 only has to move that flexible link. Ribs 11 and 12 float, so nothing resists a joint there.
- **It matches the human.** T6 to T11 is where people twist most, with the peak at T9/10. T7/8 or T8/9 would also work if ribs 8 and 9 hang on flexible links.
- **Fall loads.** A joint inside the heavy ring would carry chest-fall loads through the actuator. Below the ring, the ring hands the load to a solid block first.
- **Space.** A joint inside the cage takes room from compute.
- **The limit.** The walking data show T7 swinging about 13° more than T1. No layout reproduces that without some give inside the ring.

## Motion during walking

In walking, the top of the chest barely turns, but the middle of the back swings about 15° each stride. That is about three times the pelvis's swing. The numbers below are the twist from one extreme to the other in 201 healthy adults on a treadmill at 5 km/h ([Huthwelker 2023](https://www.unimedizin-mainz.de/fileadmin/kliniken/physik_therapie/Dokumente/Praevention/IPTPR/Huthwelker_Reference_values_gait_HMS_2023.pdf)).

| Point on the back | Zone | Twist per stride |
| --- | --- | --- |
| T1 | Top of the cage block | 1.8° |
| T7 | Middle of the cage block | 14.6° |
| T12 | Junction | 8.8° |
| L1 | Junction and lumbar boundary | 7.8° |
| L4 | Lumbar | 5.8° |
| Pelvis | Below the spine | 5.2° |

The study measured the skin over the spine, not the bones, so take T7 as approximate. The authors also have forward-bend and side-bend data, but have not published them yet.

In that study the twist differs by about 13° between T1 and T7, which are both inside the rigid block. If that is real, a rigid block cannot show it.

**A second study finds much less motion inside the trunk.** It used markers on the ribs as well as the spine, treated T1 to T6 as one piece, and measured how the regions below it moved against each other. Its subjects were 108 adults aged 20 to 82, walking at their own pace, 1.3 m/s on average (Crosbie 1997, *Gait & Posture* 5:6–12). The numbers are peak to peak per stride, so each side is about half.

| Region | Side bend | Forward and back bend | Twist |
| --- | --- | --- | --- |
| Lower thoracic: T6 to about T12, against T1 to T6 | 7.0° | 2.5° | 4.0° |
| Lumbar, against the pelvis | 9.0° | 3.5° | 4.5° |
| Pelvis, against the ground | 6.0° | 3.5° | 4.0° |

What this means for Freyja:

- **Walking asks little of the spine.** Every region moves less than 5° to each side. That is well inside the junction's human range of 15° bend, 8° side bend and 7° twist.
- **Side bend is the biggest spine motion in walking, not twist.**
- **The junction can cover the lower thoracic share.** That region spans T6 to T12, so part of it sits in the rigid block, and the junction would have to supply all of it.
- **The two studies disagree on twist.** The skin study suggests the mid-back swings 13° more than T1. The marker study suggests about 2° each way between regions. The digital clone should check whether the difference is visible.
- **Locking the spine in gait gives up these few degrees,** and the chest then turns with the pelvis. Record 0005 (proposed) assumed the trunk counter-rotates while walking, so the two need reconciling.

## Ribcage

The plan is a heavy upper ring and compliant lower ribs. Anatomy supports it, and the junction joints need it. The ribcage is what makes the thoracic spine stiff. In cadaver tests, removing the front of the ribcage almost doubled the twist (+94%) and added about half again to forward bend (+52%) and side bend (+42%) ([Liebsch 2017](https://pmc.ncbi.nlm.nih.gov/articles/PMC5453693)).

| Ribs | Front connection | Back connection | Role in Freyja |
| --- | --- | --- | --- |
| 1 to 7 with the sternum | Each joins the sternum through its own short cartilage | Cage block | Heavy load ring. Fall loads enter here through the breasts and sternum. In humans this is also where breathing moves most |
| 8 and 9 | Shared cartilage strip up to rib 7 | Cage block (T8, T9) | Stiff ribs on a flexible front strip |
| 10 | Shared cartilage strip up to rib 7 | Junction (T10) | Must move. Its front hangs on the block and its back on a moving vertebra |
| 11 and 12 | None (floating) | Junction (T11, T12) | Free ends. They ride on the junction vertebrae |

**Ribs barely bend. The joints do the moving.** In a cadaver study of whole ribcages, rib strain stayed under 1% while the spine bent and twisted ([Liebsch 2019](https://doi.org/10.1016/j.jbiomech.2019.07.041)). The motion was at the rib-to-spine joints and in the gaps between ribs. In the lower front of the cage (ribs 8 to 12), those gaps squeezed or stretched by more than 10%. The least motion was around T4 to T6, and rib-to-sternum angles stayed under 2°.

**Breathing moves the upper ribs most.** In a deep breath, the sternum rises 18 to 19 mm (Beyer 2017) and the first ribs rotate about 15° upward. The motion gets smaller further down the cage ([Luu 2021](https://doi.org/10.1152/japplphysiol.01046.2020)). In a quiet breath, the ribs turn only about 1 to 1.5°. There are still no good in-vivo numbers for rib motion during walking.

Design consequences:

- **"Compliant" should mean jointed, not bendy.** Use stiff ribs on pivots at the spine end and a flexible front strip, as the body does.
- **Mount nothing to ribs 8 to 12.** Anything in the lower chest (battery, cooling) hangs from the block or the spine.
- **Compute sits high in the cage,** behind the heavy ring.
- **The flank is less protected in a side fall.** That is a V2 question.
- **Visible deep breathing would need the heavy ring itself to move** (the sternum rising about 18 mm). A fully rigid ring rules that out. Quiet breathing is only a degree or so.

## Design routes

Joe's framing (2026-12-12), leaving the neck aside: the spine connects the pelvis to the thorax and carries whatever is left of the walking and stumble ground forces after the pelvis. Load, range, speed and torque are not the hard part. The hard part is making something that bends the way a human spine does without driving each level on its own.

### Route 1: discrete joints (Joe)

- Each level is a joint with 1 to 3 DOF. For example, the cage levels twist only, the lower lumbar bends and side-bends, and the rest sit in between.
- For: no novel system whose success is unknown until it's built. Easier to lock for walking.
- Against: hard to package and make if many levels are copied faithfully. Heavy if the bearings are rated for falls. Joe doubts that many bearings share load predictably.
- Variant: a string of ball joints, which is simpler, lighter and cheaper than bearings. The vertebrae then do more of the constraining.
- Claude's notes: joints stacked in a column are in series, so each one carries the full load and there is no load-sharing question. The load is mostly compression, which rod ends or a ball in a polymer cup can carry at a few grams each (the 2025 printed spine below uses rod ends). Free ball joints have no springs, so the shape between the stops is left to friction, and springs would have to be added.

### Route 2: continuum (Joe)

- One continuous joint, held to 3 DOF and driven by 3 actuators. For example, an elastomer layer inside a shell.
- For: light, cheap, easy to replace and more tolerant of falls. It can be hollow for a cable bundle. There is no stack of bearings to design, model and maintain.
- Against: it's unknown how much prior work exists. The vertebrae may have to be more complex to hold the motion to what we want. The core could turn out easy or hard to make.
- Claude's notes: prior work exists (see below). Tendons that pull to bend the column also squeeze it with the same force, about 2.9 kN in the governing bend (see Sizing). A rubber core soft enough to bend easily will also squash and creep under that load.

### Route 3: vertebrae with bonded rubber discs (Claude)

- Rigid printed vertebrae with thin rubber discs bonded between them. This is route 2 cut into slices, and it's how a real spine is built.
- Thin bonded rubber layers are stiff when squeezed and soft when tilted or twisted. That's the principle behind laminated elastomeric bearings, which carry helicopter rotor hubs. It answers route 2's squeeze problem.
- Each disc's size, thickness and hardness set that level's stiffness on each axis, so the bending shape is designed in rather than left to chance.
- No bearings, a hole down the middle for cables, stops on the vertebrae, and cheap to reprint.
- Risks: rubber stiffness drifts with temperature and age, the bonds can fail, and twist needs its own drive.
- Claude's lean: the lead candidate, with route 1 as the fallback.

### Route 3b: cable-strung column (Joe, 2026-12-12)

- Joe's concerns with route 3: bonding the discs to printed or forged-carbon vertebrae strongly enough for normal bending loads, and whether rubber discs can take repeated bending and twisting without damage building up.
- His proposal: several stainless or aluminium tubes through each vertebra, with tuned elastic cables running through every vertebra. The cables are the springs **and** the connection. Rubber discs between the vertebrae act as shock absorbers and as a replaceable bearing surface. Each cable has one tuning device, which could be as simple as a screw.
- His worry: every level shares the same cables, so the elasticity may come out uniform. Extra cables or outside springs for regions like the lumbar would add complexity.

Claude's notes:

- **Squeeze replaces glue.** Cable pre-tension keeps every disc in compression. Bending only shifts the squeeze from one edge to the other, so a disc never goes into tension and nothing can peel, as long as the pre-tension exceeds what bending takes away. Segmental concrete bridges work the same way: blocks threaded on tensioned cables, with interlocking keys on the faces. The discs sit unbonded in shallow pockets in each vertebra, the pockets stop them sliding or spinning, and swapping one means slackening the cables. This works for filament and forged carbon alike.
- **The discs set the shape.** A through-cable has the same tension along its whole length, so it pushes back with the same moment at every level. The cables therefore set the overall stiffness but not where the spine bends. Each disc decides how much its own level gives (thinner, softer or narrower gives more), which tunes each level without extra cables. An oval disc tunes the two bends separately: its front-to-back depth sets forward bend and its width sets side bend.
- Correction to the stiffness picture: the lumbar must be **softer** in forward bend (about 10° per level, three times the junction) and stiffer only in twist. The stops can set the twist limit.
- **Fatigue.** Rubber that is only ever compressed lasts tens of millions of cycles (engine mounts, bridge bearings), because cracks grow from tension. Walking is gentle: the spine is locked and the demand is under 5° per region. The design case is a full forward bend. A 40 mm disc 10 mm thick, bent 10°, is squeezed about 35% at its edge, and a thicker disc reduces that.
- Steel cable with a coil spring under the tuning screw: the spring sets the stiffness, the screw sets the pre-tension, and steel doesn't creep.
- Flare and line the tube ends, because a cable dragging over a sharp edge at every level adds friction.
- Cables are weak sideways, so shear between vertebrae has to go through the disc pockets and the stops.
- Open: how much pre-tension keeps every disc closed under the governing 143 N·m bend, and what that squeeze adds to the column load.

### One level, drawn

&#91;embedded content: one level of the cable-strung column · side view and top view, schematic\]

The discs set where the spine bends, the cables set how stiff it is in each direction, and the stops set how far it goes. The flexion stop on the front rims is Claude's proposal. In people, ligaments rather than bone stop forward bend, so the alternative is a check cable that goes taut at the limit.

### Directional tuning (Joe)

- Cables at different positions don't need the same springs, so stiffness can differ by direction at no extra cost.
- It helps in two ways. Bend and side bend can get different overall stiffness, and the back cables can carry more pre-tension than the front. Her upper body's weight sits in front of the spine, so standing loads it into forward bend all the time. Stronger back cables can carry that load, the way back ligaments and muscle tone do, so the motors don't have to.
- Cables add little twist stiffness. Twist stiffness comes from the discs in their pockets, and the twist limit from the facets.

### 3D spine model (Joe)

- Eventually, a 3D model of the column with three jobs: shape the vertebrae so each hard stop triggers where we want it; check the bend radius of every cable at every tube exit (the off-axis cable load); and give each cable's length change per pose, which the actuators and the tuning need.
- It can be the same model as the digital clone that tests a rigid versus a moving T1 to T9 block.

### Parts plan (Joe)

- The T1 to T9 block is one piece, and every vertebra below it is its own part. The neck is out of scope for now.
- Start from the human vertebra shapes already fitted in our CAD model, and iterate, especially on the stops.
- The spinous processes do double duty, as extension stops and as the visible bumps down her back.
- Claude's notes: give the block's bottom face the same interface as a vertebra (disc pocket and tube pattern). Then moving the first joint anywhere between T7/8 and T9/10 means reprinting the block, not redesigning the column. The block is also where the rib heads attach and where the sternum-to-spine strut would land.
- Keep the human outer surface as a mesh for looks, and cut the exact features (pockets, tube bores, stop faces) into it as CAD features. Use the re-anchored lumbar fit from the skeleton work (173 mm).
- The fitted bones come from BodyParts3D, a male skeleton scaled to her, under a share-alike licence. That's fine for building her, but the share-alike terms would carry over if the derived CAD were ever published.

### How the actuators drive it (2026-12-13)

- Bending: one antagonistic cable pair per bend (forward/back and side). One motor per pair is enough: both cables wrap one capstan, so one winds in while the other pays out. A second motor per pair would only add adjustable stiffness, which the spring cables already give.
- Cable travel equals the cable's distance from the centre times the total bend in that plane. So a capstan of that same radius turns exactly as far as the spine bends. If the front and back cables sit at different distances, use a stepped pulley.
- Twist (torque shaft): a motor that only turns the bottom vertebra spins the whole column as one lump on that joint. To spread the twist, it has to be delivered to the top of the column (the block) while the motor braces against the pelvis. Every disc in between then carries the same twisting load and gives its share. The shaft runs up the centre line, passes loosely through every vertebra, and is fixed only to the block. It is a chain of small universal joints, one at each disc, so it bends with the spine without winding up. On the centre line, bending barely changes its length and twist doesn't push it sideways. A short slip at one end takes up disc squeeze.
- Option only, not a decision, and it must not constrain Harmonia (Joe): the spine as a module with input shafts on orthogonal axes (for example a capstan at the pelvis end and one at the block end), with all cable tension set inside the module by its own screws. A motor then couples to a shaft either directly or remotely. Joe considers a remote cable drive undesirable, because it adds cables in series, each with its own tensioner. Claude adds the torque shaft as a third input.

### Locking for walking (2026-12-13)

- Joe: a lock mechanism adds mass, volume and complexity exactly where they aren't wanted. V1 is a platform to iterate from, not an autonomous robot, so manual locking is acceptable. His idea is blocks placed between the vertebrae's contact points, removed to unlock.
- Record 0005's plan, per Joe: keep a base joint (LSJ) active in walking, because gait benefits from it, and keep the full spine sealed until the controllers are better and she has proven she can walk.
- Claude: make the blocks bolt-on splints that bridge neighbouring vertebrae, so they lock all three axes without relying on cable tension. Splint everything except the bottom two or three levels, and the same motors drive those free levels as one base joint. L5/S1 alone has too little side bend for walking: 2.6° each way, against about 4.5° in Crosbie's lumbar data.
- A software lock (motors holding position) is easy to control, but it heats the motors for the whole walk and leaves the tendon-stretch wobble. Splints are stiffer and cost nothing.

### Sensing (2026-12-13)

- An IMU on the T1 to T9 block, read against the pelvis, plus three encoders, one per axis. Encoders sit on the drive shafts rather than the motors, which skips the gearbox backlash.
- The encoders give the total bend on each axis. They can't see tendon stretch, or exactly how the discs share the bend (which the disc model predicts). The block IMU catches both.

### Per-level motion and what it does to the cables

Full range per level in living adults. Walking uses only a fraction of it. Thoracic levels come from Morita 2013, Fujimori 2014 and Fujimori 2012. Lumbar levels come from Widmer 2019, with Pearcy 1984 giving the low end of the twist range.

| Level | Bend, forward + back | Side bend, each way | Twist, each way |
| --- | --- | --- | --- |
| T7/8 | 1.9° | 1.7° | 2.3° |
| T8/9 | 2.7° | 1.3° | 2.5° |
| T9/10 | 3.3° | 1.6° | 2.7° |
| T10/11 | 3.6° | 1.8° | 2.6° |
| T11/12 | 3.8° | 2.3° | 1.3° |
| T12/L1 | 4.2° | 2.2° | 0.5° |
| L1/2 | 9.9° | 5.2° | 1–2.3° |
| L2/3 | 11.5° | 5.7° | 1–2.2° |
| L3/4 | 12.2° | 5.7° | 1.5–2.2° |
| L4/5 | 14.7° | 4.3° | 1.5–2.6° |
| L5/S1 | 14.3° | 2.6° | 1–2.8° |

- Twist doesn't wring the cables. It shoves them sideways in each gap by (distance from the centre) × (twist angle). At T9/10, a cable 30 mm from the centre moves 1.4 mm, which over a 10 mm gap makes an 8° kink at each tube exit. At 50 mm from the centre it's 13°.
- Bending kinks each exit by about half the level's bend, so 5 to 7° at most, in the lumbar. Twist is the harder case for the cables.
- A big radius over a small angle is just a shallow trumpet. Steel cable wants a bend diameter of roughly 20 to 40 times its own. For a 2 mm cable that's a 20 to 40 mm radius, which over 15° is a flare only 5 to 10 mm long and about 1 mm deep.
- Other ways to ease it: a longer free gap between tube ends, cables closer to the centre at the most-twisting levels, or a low-creep synthetic cable such as Vectran, which generally handles tight bends better than steel. Walking is locked, so big-angle cycles are rare.
- These are rough numbers, assuming a 2 mm cable and a 10 mm gap. The 3D spine model gives the real ones.

### Shared idea: one actuator per axis (Joe)

- Vertebral shells over the column, each bonded to its own part of it, with hard stops of different sizes. One actuator per axis drives the whole spine, and mixing the three gives any pose without controlling each level.
- The behaviour can be predicted from the geometry, and a 3D print can verify it. Hand cranks allow a dry test with no actuators and no body.
- The stops are what the facet joints do in a person. The lumbar facets face sideways and block twist, which is why lumbar twist is only 4 to 12° per side. The change happens around T11/T12, inside the junction.
- Claude's addition: **springs set the shape, stops set the limits.** With free joints and only stops, the loosest level moves first. A spring at each level, with stiffness inversely proportional to that level's human range, spreads one pull across the levels in human proportion, and every level reaches its stop at about the same time.
- A tendon running the full length at a fixed distance from the centre sets the total bend exactly: the length pulled equals that distance times the sum of the level angles. The springs only decide how the total is shared.
- Catch: outside loads shift that share a little. When she leans forward, gravity adds more bend at the bottom than at the top. People do the same, and the dry test with a weight on top will show whether it's visible.

### Twist drive

- A tendon running down the side can bend the column but can't twist it.
- Option A: carry torque down the middle, with a shaft from a pelvis motor up to the cage that is flexible in bend and stiff in twist.
- Option B: two tendons wound as opposite spirals.
- Option C (fallback): a single twist joint just under the cage (T7/8 to T9/10), giving up the spread.
- Options A and B keep one motor per axis.

### Sizing (first numbers)

- Spine loads (record 0049, being locked in PR 120, 2026-12-13): bending moves govern every axis, at about 143 N·m forward bend (a calm reach with 1 kg in each hand), 60 to 66 N·m side bend and about 17 N·m twist. Walking loads are lower, and 1.4 m/s is now the top walking speed. This replaces the earlier record 0005 walking figures (121 / 38 / 5.4 N·m at 1.6 m/s).
- A tendon 50 mm behind the column then pulls about 2.9 kN, and the column carries the same in compression on top of the body's weight. A longer lever (60 to 80 mm on a vertebra's back process) cuts both in proportion. The torque shaft has to carry about 17 N·m.
- Wherever the tendons hold the load (the free base levels in walking, or any held pose), tendon stretch shows up as trunk nod. As a first estimate, a 3 mm steel cable about 30 cm long stretches 2 to 3 mm at 2.4 kN, which is roughly 2 to 3° at a 50 mm lever. This needs checking.

### Dry test rig

- First build: T9 down to the sacrum (about 30 cm), printed and on a base, with a hand crank for each axis and a weight on top to stand in for the upper body.
- A marker on each vertebra lets a phone photo give the per-level angles, to check against the range table above.

### Deferred

- Whether the vertebra bonds are sacrificial (breaking in a fall and allowing over-rotation) or built to survive: decide once fall modelling exists. Waiting costs little.

### Springs as elastic cables (Joe)

- Cables with tuned elasticity as the per-level springs: light, compact, and in some cases easy to build in. The 2025 printed spine used TPU cords this way, and ligaments do the same job in a person.
- Cables only pull, so each level needs pre-tensioned pairs on opposite sides to spring back both ways. The pre-tension adds squeeze on the column.
- Straight vertical cables give almost no twist stiffness. To spring the twist they have to cross diagonally, like the crossed fibres in a disc.
- Rubbery cords lose tension over time. A tension screw, or a short steel spring in each line, keeps them tunable.
- A cable spanning one level tunes that level alone, while longer cables couple levels together. This turns route 1's free ball joints into sprung ones. In route 3 the cables can trim the discs.

### Vertebra material, later versions (Joe)

- Forged carbon (pressed chopped fibre) instead of printed filament. As a rough guide it is 3 to 6 times stronger than printed PETG or PLA, about 10 times stiffer, and about 25% denser (around 1.55 against 1.25 g/cm³). Hand-pressed parts land at the low end.
- Its main gain for a spine is that it doesn't creep under constant cable and tendon tension the way printed plastic does.
- Watch-outs: weak seams form where the flow meets around holes, so drill the holes afterward or plan the flow. Each vertebra shape needs its own mould, about 8 or 9 below the cage, which could be aluminium cut on Joe's mill. It cracks rather than bends, so the stop faces need polymer pads.
- Claude's view: switch once the printed shapes stop changing.

### Prior work

- DLR, Reinecke et al. 2016 (ICRA): [a humanoid spine built from a tendon-driven elastic continuum](https://elib.dlr.de/109889/) of silicone.
- [Ali & Abdullah 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC12749162) (Scientific Reports): a printed 5-vertebra PETG spine with rod-end ball joints, TPU elastic cords and mechanical limits. Two motors drive bend and side bend through push-pull cables, and twist is driven separately. It reaches −30° to 65° bend and ±30° side bend, holds 15 kg passively, and runs open loop.
- Aldebaran patent [WO2013178772](https://patents.google.com/patent/WO2013178772A1) (2013): a bending rod threaded through ball joints (2 DOF each, twist blocked, about 10° each), driven by two double-acting cylinders. The rod spreads the curvature evenly along the column.
- Continuum robots are an established field. Webster and Jones (2010, IJRR) review the constant-curvature kind.

## Open questions

- [ ] Should the neck zone's base take T1/2 and T2/3 (6.5° of forward bend)?
- [ ] Spine build: current lead is the cable-strung column with unbonded discs (Joe, 2026-12-13, not a full commitment), with discrete ball joints as the fallback, and over how many levels.
- [ ] Visible breathing in V1: none, quiet only (about 1° of rib motion), or deep (the ring itself moves)?
- [ ] Gait: answered by Joe (2026-12-13). V1 walks with an active base joint (LSJ) and the rest of the spine sealed. The sims still need to show what the sealed spine costs against record 0005's counter-rotation.
- [ ] Digital clone test plan: rigid versus moving block in walking twist, full voluntary twist, forward bend and reaching.
- [ ] Fall load path: in a 40 kN chest fall, spine actuators may see about 10 kN of shear unless a stop carries it.
- [ ] Record 0041 needs replacing or rewriting to match the V1 scope decision.
- [ ] Twist drive: a torque shaft down the middle, spiral tendons, or one twist joint under the cage?
- [ ] Lock stiffness in walking: how much trunk nod does tendon stretch allow at the free base levels, and is a brake on the column itself needed?
- [ ] Off-axis cable load at the tube exits: review the bend radii with the 3D spine model.
- [ ] How the spine locks for walking. Joe's direction (2026-12-13): no lock mechanism; manual blocks between vertebrae in V1, removed later. Claude's refinement: bolt-on splints, leaving the bottom two or three levels free as the base joint (LSJ) that record 0005 wants. Splint design is open.
- [ ] How she knows her spine's shape. Rec: three encoders, one per axis, on the drive shafts rather than the motors; a model for how the discs share the bend; an IMU on the T1 to T9 block, read against the pelvis. No per-level sensors in V1.
- [ ] Settled on the dry rig: disc material, hardness and shape per level; cable spring rates and pre-tension; flexion stop on padded rims or a check cable.
- [x] Lumbar twist per level. Pooled in-vivo data give 4 to 12° to each side for the whole lumbar spine. Xu 2022 is an outlier.
- [x] Upper neck per level. C1/C2 carries 34 to 40° of twist to each side, about two thirds of the neck's twist.
- [x] Thoracic side bend per level. In vivo, 9.9° per side in the block and 7.9° in the junction (Fujimori 2014).
- [x] Spine motion in walking, all three planes. Under 5° to each side per region (Crosbie 1997).
- [x] Lumbar room: the torso skeleton fit found only 133 mm from the lumbar joint to T12/L1, against about 179 mm in women. Closed: Joe chose the re-anchored fit, which gives 173 mm. This sets how many lumbar joints fit.
- [x] Where the actuators sit is left open on purpose (Joe, 2026-12-13). It is a Harmonia fit-out choice, and this doc only defines how actuators drive the spine. The spine and pelvis bodies themselves are close to fixed.

## Ideas log

| Date | Idea | From |
| --- | --- | --- |
| 2026-12-12 | Heavy ribs 1 to 7 and sternum as the fall-load ring. Compliant lower ribs for realism | Joe |
| 2026-12-12 | Keep T1 to T9 rigid by default. Build a high-fidelity digital clone, possibly from CAD geometry, to check rigid versus moving before committing | Joe |
| 2026-12-12 | Two build routes: discrete joints (or a string of ball joints) versus a continuum (an elastomer layer inside a shell). See Design routes | Joe |
| 2026-12-12 | Vertebral shells with hard stops of different sizes, so one actuator per axis drives the whole spine. Hand-crank dry test before any actuators | Joe |
| 2026-12-12 | Sacrificial versus surviving vertebra bonds: decide after fall modelling | Joe |
| 2026-12-12 | A spring at each level, with stiffness inversely proportional to that level's range, so one pull spreads in human proportion and the stops only set the limits | Claude |
| 2026-12-12 | Route 3: printed vertebrae with bonded rubber discs, which are stiff when squeezed and soft when tilted | Claude |
| 2026-12-12 | Per-level springs as cables with tuned elasticity | Joe |
| 2026-12-12 | Forged carbon vertebrae in later versions, instead of printed filament | Joe |
| 2026-12-12 | Cable-strung column: tubes through each vertebra, tuned cables through every level as springs and connection, unbonded replaceable discs between, one tuning screw per cable | Joe |
| 2026-12-12 | Tune each level by disc shape (depth, width, thickness, hardness), since through-cables put the same moment on every level | Claude |
| 2026-12-13 | Option only, not a decision: the spine as a module with input shafts on orthogonal axes, with cable tension set inside it, so a motor couples directly or remotely | Joe |
| 2026-12-13 | Lock the spine for walking with removable blocks between vertebrae, with no lock mechanism | Joe |
| 2026-12-13 | Bolt-on splints, leaving the bottom two or three levels free as the base joint for walking | Claude |

## Sources

Sources read for this doc:

- [Fujimori 2012, thoracic twist in vivo](https://www.researchgate.net/publication/228444320_Kinematics_of_the_Thoracic_Spine_in_Trunk_Rotation_In_Vivo_3-Dimensional_Analysis)
- [Morita 2013, thoracic bend in vivo (CT)](https://pmc.ncbi.nlm.nih.gov/articles/PMC3940794)
- [Widmer 2019, lumbar kinematics review](https://doi.org/10.1007/s10439-019-02252-x)
- Pearcy and Tibrewal 1984, lumbar side bend and twist in vivo, *Spine* 9(6)
- [Lindenmann 2022, cervical motion review](https://pmc.ncbi.nlm.nih.gov/articles/PMC9794546/)
- White and Panjabi 1990, *Clinical Biomechanics of the Spine*, 2nd ed., Tables 2-1 to 2-4
- [Xu 2022, lumbar motion in vivo (dual fluoroscopy)](https://pmc.ncbi.nlm.nih.gov/articles/PMC9643460/)
- [Huthwelker 2023, spine twist in walking](https://www.unimedizin-mainz.de/fileadmin/kliniken/physik_therapie/Dokumente/Praevention/IPTPR/Huthwelker_Reference_values_gait_HMS_2023.pdf)
- [Liebsch 2019, rib cage kinematics in vitro](https://doi.org/10.1016/j.jbiomech.2019.07.041)
- [Liebsch 2017, ribcage removal in cadavers](https://pmc.ncbi.nlm.nih.gov/articles/PMC5453693)
- [Liebsch and Wilke 2022, ribcage review](https://pmc.ncbi.nlm.nih.gov/articles/PMC9240654)
- [Wilke 2017, thoracic flexibility in cadavers](https://pmc.ncbi.nlm.nih.gov/articles/PMC5433776)
- Beyer 2017, sternum and rib kinematics in breathing, *Journal of Biomechanics* 64
- [Luu 2021, rib movement in breathing](https://doi.org/10.1152/japplphysiol.01046.2020)
- [Biomechanics of the thorax review](https://pmc.ncbi.nlm.nih.gov/articles/PMC4534848/)
- [Fujimori 2014, thoracic side bend in vivo](https://doi.org/10.1016/j.spinee.2013.11.054)
- Crosbie, Vachalathiti and Smith 1997, patterns of spinal motion during walking, Gait & Posture 5

PDFs are in freyja/data/literature.

Still wanted: any in-vivo study of rib motion during walking.
