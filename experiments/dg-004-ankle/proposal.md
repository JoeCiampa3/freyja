# dg-004-ankle: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-004-ankle.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

P1 evidence (my own first pass over the hip goal's exported strides, `exp/daedalus-dg-001-hip-arch` at 38013596, 1285 subject-strides, both limbs;
P2's `a1_demand.py` replaces every number here with a scripted one):

- Plantarflexion moment, 95th percentile / maximum of per-stride peaks, N m: at 1.4 m/s 128 to 142 / 143 to 182 on basis A and 124 to 137 /
  136 to 150 on basis D; at 1.6 m/s 137 to 148 / 152 to 177 (A) and 132 to 139 / 142 to 152 (D). The two bases differ by 4 to 6 %, against the
  knee's 41 %. The peak is plantarflexion in 97 to 100 % of strides and falls at low speed (median 1.1 to 1.7 rad/s).
- Peak speed 6.1 to 6.4 / 6.7 to 7.6 rad/s. Peak positive power (95th percentile) 433 to 505 W (A), 393 to 461 W (D). Pooled RMS torque
  44 to 49 N m: twice the knee's.
- Inversion-eversion (method A only, marked unverified in `sim/runs/ENVELOPE.md`): 47 to 50 / 71 to 113 N m, and 44 to 49 N m (95th percentile)
  at the instant of the plantarflexion peak, so the two hinges peak together. RMS 10 to 11 N m. Speed up to 6 rad/s.
- Space (`data/envelope/shank_R_sections.csv`, t = 5 mm): the calf holds an inscribed circle of 85 to 88 mm diameter from station 40 to 170 mm
  below the knee, 65 mm at station 250, 39.5 mm at station 370 (the leg's narrowest section) and 46 mm at the ankle. The foot's whole inner
  volume is 0.37 l.

What these say before any script: the ankle is the leg's hardest joint on power and heat, not on basis. A single 85 mm frameless motor at a ratio
near 50 looks able to carry plantarflexion (1.5 x 139 = 208 N m at T_rep 5 N m needs N >= 46 with a 0.9 stage; its no-load speed allows N <= 56).
Two 70 to 76 mm motors sharing both hinges sit on a knife edge once inversion is added to each rod (N >= 45 against N <= 47 for the RI75-PH).
Only one 85 mm body fits across the calf, and whatever is chosen has to reach the foot through a 39.5 mm hole.

## Scorer (proposed, and approved at J1 below)

The ticket's four heads, made concrete:

- **Demand.** adr-0009 D4's envelope, recurring-peak, tail and thermal rows for a balance joint, per actuator, after the map, with the candidate's
  rotor inertia added per sample; the worse of 1.4 and 1.6 m/s row by row. Plantarflexion on both bases (A, D). Inversion as a bracket, because
  its only series is unverified: method A's series times 0, 0.5 and 1. A concept's verdict is stated at each bracket point.
- **Fit.** Every solid at 5 mm in the oracle on `shank_R` and `foot_R`, outside the knee crank's sweep at the top of the shank (stated, from
  adr-0014's reference geometry), over the walking range of both hinges. The mesh has one pose; the rule for a moved foot is stated as an
  assumption with its number.
- **Passage.** At stations 300 to 409 mm: the rods' section with 5 mm kept, and the largest circle left for a structural tube beside them.
- **Cost.** Mass by station (and its swing inertia about the hip), non-catalog parts, catalog price.

## Approaches

### A1. The governing load case (part of record 0016)

Idea: state which walking series and statistic size plantarflexion (A or D; they are 4 to 6 % apart, so check whether the choice changes any
verdict at all), what inversion-eversion demand a concept must carry (the bracket, a literature figure scaled to Freyja beside it, and the instant
it coincides with the plantarflexion peak), standing from `stand_static`, and stairs from a cited source or "no source". Kill criterion: none
(a decision, not a hypothesis); fails review if a number has no script or source. Cost: 30 min.

### A2. Integrated geared modules (AKH70, AKE, AK families), on the axis or through cranks and rods, any ratio

Idea: the catalog's integrated units, one for plantarflexion or two sharing both hinges through pushrods (the common humanoid layout), with a free
external ratio. Expected: disproven on Demand as the knee's were. adr-0009 D6 rates a geared unit's repeatable torque at its continuous torque:
the recurring-peak row alone asks 1.5 x 139 = 208 N m, against 74 (AKH70-48) and 55 (AKE90-8), and an external ratio that lifts torque costs speed
the AKH70-48 does not have (3.7 rad/s no-load against 7.6). On the axis nothing fits: 46 mm of room against 90 mm bodies. Kill criterion: the
ticket's (a closable row u > 1 for every integrated entry, both bases, every ratio, alone and as an equal pair). The sensitivity to the T_rep
default is reported, not used. Cost: 30 min.

### A3. One screw drive in the calf for plantarflexion, a rod to a lever at the heel; inversion not driven

Idea: the knee's drive again (frameless motor in line with a ball screw, adr-0035's `ballscrew_lever`), one per ankle, pushing a rod down the back
of the shank to a lever behind the ankle axis. Inversion-eversion is left as a sprung passive hinge, or locked. Scorer: Demand on the real lever
ratio over the walking range; Fit of the motor, screw and rod; Passage of one rod. Expected: passes Demand on plantarflexion with the RI85-PH;
the open questions are the fit of a 91 mm housed body in an 87 mm calf, the screw's life at twice the knee's force, and what is lost with an
undriven inversion axis. Kill criterion: no geometry with every closable row u <= 1 on both bases and margin >= 3 mm (5 mm less the ticket's
2 mm). Cost: 60 min.

### A4. Two equal screw drives in the calf, two rods, both hinges driven in parallel

Idea: the two actuators push two rods to two points on the foot behind the ankle, left and right of the heel line. Pushing together plantarflexes,
pushing apart inverts: both hinges driven, each motor carrying half the plantarflexion load plus or minus the inversion load. The map is a 2 x 2
pose-dependent Jacobian (adr-0035's `differential` family, or a new type). Scorer: Demand per actuator from simultaneous samples at each bracket
point; Fit of two motors staggered along the calf with one rod passing the lower motor; Passage of two rods. Expected: decided by fit (two 76 mm
bodies do not sit side by side in 87 mm, and a staggered pair needs a bypass) and by the inversion bracket. Kill criterion: as A3. Cost: 90 min.

### A5. An unequal pair: one large drive for plantarflexion and one small drive mostly for inversion

Idea: A3's drive on the heel line plus a small screw drive on a second rod offset to one side. The Jacobian is still 2 x 2 but lopsided: the big
motor does the push-off work, the small one (RI50 or RI60 class, 54 to 60 mm) steers. Scorer as A4. Expected: the small motor's row is set by
inversion torque at low power (1.5 x 50 N m on a 25 mm arm is 3 kN at under 50 W); fit is easier than A4 if the small body sits where the calf
narrows. Kill criterion: as A3. Cost: 45 min (shares A4's scripts).

### A6. A spring in parallel with the drive (an Achilles spring), on A3 to A5

Idea: a one-way spring that engages in dorsiflexion and returns the energy at push-off. The joint's net torque and motion are unchanged, so the
trials score it directly: the motor sees the net torque less the spring's. Scorer: the change in each Demand row against spring stiffness and
engagement angle, picked on one half of the subjects and checked on the other; what it does to the screw's life row; what it costs at the ends of
the range and in swing. Expected: a large cut in the recurring peak and RMS (the human ankle is spring-like in mid-stance), which may let a
smaller motor pass or bring a second basis inside. Kill criterion: none of its own (a modifier); it is reported as promising only if it changes a
verdict of A3 to A5, and its cost is the element adr-0035 does not admit. Cost: 45 min.

## Pruned in P1

- **A7. Remote drive from the thigh or pelvis across the knee.** The rod or cable must cross a knee that flexes 78 degrees in walking, so it
  either changes length with knee angle or runs through the knee axis, where adr-0014 D3 keeps the joint's core within 35.8 mm and puts the knee
  crank between the bearing sides. At 208 N m on a 35 mm heel lever the run carries 5.9 kN. The thigh already holds the hip's module (top 120 mm)
  and the knee drive (stations 150 to 320). Pruned.
- **A8. The actuator in the foot.** The foot's whole inner volume at 5 mm is 0.37 l and 65 mm tall; one housed RI85-PH is a 91 x 56 mm cylinder,
  0.36 l. A 1 kg body at the foot (0.87 m from the hip) adds 0.76 kg m^2 to the leg's swing inertia against 0.27 kg m^2 at the calf, and it takes
  every heel strike (5e7 in the working life). Pruned.
- **A9. A cable instead of a rod (an Achilles tendon pulled by the screw).** A cable only pulls. Plantarflexion is the large load, but the trials
  also hold dorsiflexion moments (heel strike, toe clearance), so a second cable or a return spring is needed, and a preload adds to a screw force
  that is already twice the knee's. One rod carries both directions in the same corridor. Pruned as its own approach.
- **A10. Hydraulic or pneumatic drive.** The catalog holds no entry of either kind and the repo no method to rate one. Pruned.
- **A11. A series spring.** It changes what the controller sees and the motor's speed trace, not where the drive goes; scoring it needs a
  dynamic model of the drive. Moved to `ideas.md`.

## Joe

Joe did not answer J1. His standing rule for Daedalus runs (project chat, 2026-12-09) is that Daedalus runs independently, including while he is
asleep, answers the J gates himself, and that the research product is reviewed by him at the end before anything enters the project. Under that
rule Daedalus answered J1 himself: the scorer above `approve`; A1 to A6 `approve`, in the order A1, A2, A3, A4, A5, A6; A7 to A11 `prune`.
Reason for the order: A1 sets the demand everything is scored on, A2 is cheap and expected to close the catalog's integrated modules, A3 is the
knee's proven family, A4 and A5 share one set of scripts, and A6 only matters once A3 to A5 have verdicts to change.
