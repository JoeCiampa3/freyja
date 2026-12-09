# dg-002-knee: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-002-knee.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

P1 evidence so far (numbers from `package/kneelib.py` on `package/data/knee_trials_*.npy`, 2570 stride-limbs, emitted on the PC by
`package/emit_knee_trials.py`): knee extension moment, p95 / max of per-trial peaks, limbs pooled: basis A (method A_filtered) 94.9 / 159.0 N m
at 1.4 m/s and 114.3 / 174.9 at 1.6 m/s; basis D (dataset-direct, scaled) 67.3 / 82.8 and 80.6 / 96.5. Peak speed 7.12 / 7.86 and
7.53 / 8.75 rad/s. Pooled RMS torque 25.5 and 29.6 N m (A), 20.3 and 23.4 (D).

## Approaches

### A1. The load basis (record 0003)

Idea: state which walking series sizes the knee (A, D, or D with A as a sensitivity), the speeds and statistics (adr-0009 D1 to D4 as written),
the non-walking rows the gait data cannot give (stairs, sit-to-stand, from literature as `[design]` values) and the fall basis for the knee zone
(adr-0037: 260 J, cap from the series). Scorer: not a mechanism; it sets the demand every other approach is scored against, so both bases are
carried through every approach and the record names one. Kill criterion: none (a decision, not a hypothesis); the record fails review if a number
in it has no script or source. Cost: 30 min.

### A2. An integrated geared actuator (AKH70 family, AKE, AK), any placement, any added ratio

Idea: the catalog's integrated modules, with a free external ratio (a linkage or belt), since Joe puts these first. Expected: disproven on Demand.
The first screen has every integrated entry failing the envelope row at its best external ratio on both bases (best AKE90-8 u = 2.11 on A,
1.22 on D; AKH70-48 9.04 / 5.11). Kill criterion: as the ticket says, a closable row u > 1 for every integrated entry on both bases at every
ratio, including the ideal variable ratio (a per-sample bound no linkage can beat). The sensitivity to adr-0009 D6's T_rep default is reported,
not used. Cost: 30 min.

### A3. Coaxial at the knee: a frameless motor with a compact reducer (or an integrated module) on the knee axis

Idea: the simplest chain (`fixed_ratio`). Expected: disproven on Fit or left with no fall stroke home: the knee's inscribed radius at t = 5 mm is
41.7 mm (data/falls/room.json), an AKH70 is 45 mm, and the fall stroke (28 mm at 20 kN) wants the hard core at the axis under about 23 mm radius.
Kill criterion: oracle margin below 3 mm (5 mm minus the ticket's 2 mm) for every candidate disc at the knee union over the walking range, or no
stroke home at any cap in the series. Cost: 30 min.

### A4. Thigh screw and lever: frameless motor in line with a ball or roller screw in the thigh, a crank on the shank

Idea: the legacy concept's family (`ballscrew_lever`), re-sized: the legacy RI70 with a 2 mm lead and a 25 mm crank (N about 71 to 78) needs 505 to
621 rad/s at the motor against a no-load speed of 410 on 48 V. A bigger motor (RI85-PH, RI100, RO100 class) with a 4 to 5 mm lead and a 30 to
35 mm crank lands at N about 40 to 50. The crank's ratio varies with knee angle; the question is whether one crank covers the walking rows and
what it leaves at deep flexion. Scorer: Demand on the real ratio profile with the screw's inertia; Fit for the motor cylinder, the screw and the
crank sweep by the oracle, with and without a hip module reserved in the top of the thigh; fall: the knee axis keeps a small hard core.
Kill criterion: no geometry with every closable row u <= 1 on both bases and margin >= 3 mm. Cost: 90 min.

### A5. Thigh screw and tendon: the same motor and screw pulling an antagonist cable pair over a round knee pulley

Idea: constant ratio over the full range (N = 2 pi R / L), where the crank's ratio collapses toward the range ends. Scorer as A4; cable tension and
bend ratio on the pulley checked against a cited rope. The chain is a screw feeding a constant-radius output, which adr-0035's element list does
not hold as one element; the record would have to ask for it. Kill criterion: as A4, or a cable that cannot take the tension at the pulley radius
the envelope allows. Cost: 45 min.

### A6. Thigh rotary: frameless motor and a reducer high in the thigh, a cable pair or belt down to a knee pulley

Idea: mass as high as possible, a `fixed_ratio` then a `cable_pair`. Scorer as A4. Expected weakness: the last stage carries the full joint
torque on a pulley of at most about 38 mm radius (4.5 kN at 1.5 x 114 N m), and the reducer has no catalog entry. Kill criterion: as A4. Cost: 45 min.

## Pruned in P1

- **A7. Remote drive from the pelvis or torso through a Bowden cable.** At 1.5 x 114.3 N m on a pulley of at most 41.7 mm radius the tension is
  at least 4.1 kN (2.9 kN on basis D). The run crosses the hip, whose flexion range alone adds about 150 degrees of wrap: with mu = 0.1 [est.]
  the efficiency is exp(-0.1 x 2.6) = 0.77 each way and it changes with hip angle, so the knee's torque and backdrive depend on hip pose. The
  pelvis volume is contested by the hip (dg-001) and the spine (dg-003). Pruned.
- **A8. Motor in the shank.** A 1 kg knee drive at the calf (0.52 m from the hip) adds 0.27 kg m^2 to the leg's swing inertia about the hip,
  against 0.04 kg m^2 at mid-thigh (0.20 m): 6.8 times more, about 13 to 18 % of the leg's own inertia [est.] against 2 %. The calf's inscribed
  radius at t = 5 mm is 43 to 44 mm (shank stations 80 to 160), under an RI100's 52 mm, and the shank is where the ankle drive has to go. Pruned.
- **A9. A four-bar (polycentric) knee to trade ratio against angle.** Memo 11's T5 bins put the walking extension-moment peak at 20 to 45 degrees
  of flexion and the speed peak at 25 to 50 degrees: the two peaks share an angle band, so a ratio that varies with angle cannot separate them.
  A4 carries the one variable-ratio linkage worth scoring (a single crank). Pruned as its own approach.
- **A10. A parallel spring to take the stance peak.** It changes what the motor sees, not where the drive goes; it needs a gait re-solve to
  score. Moved to `ideas.md`.

## Joe

Joe did not answer J1. His standing rule for Daedalus runs (project chat, 2026-12-09) is that Daedalus runs independently, including while he is
asleep, and that the research product is reviewed by him at the end before anything enters the project. Under that rule Daedalus answered J1
himself: A1 to A6 `approve`, in the order A1, A2, A3, A4, A5, A6; A7 to A10 `prune`. Reason for the order: A1 sets the demand everything else is
scored on, A2 and A3 are cheap and expected to close two branches, and A4 is the family the legacy design sits in.
