# dg-006-spine-column-r2: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-006-spine-column-r2.md`. One section per surviving approach: the idea, the expected scorer behaviour, the
kill criterion and the estimated cost. Approaches crossed out in P1 are listed at the end with the numbers that killed them.

Every number here is a P1 figure from `package/scripts/p1_explore.py` (run on round 1's committed data) or is marked as a hand estimate.
P2 replaces all of them with the package's scripts on regenerated geometry and sourced inputs.

## What P1 found

P1 ran one small script instead of hand estimates (round 1 lesson). The script lumps the column into one joint by virtual work, with
every level turning by its share of the range. It holds the shafts, preloads the back and front tendon pairs against each other, and
steps through the load until a tendon goes slack. Inputs: round 1's levers (share-weighted back 37.0 mm, front 22.1 mm), two 4 mm 7x19
cables per pair over 300 mm (3979 N/mm a pair), and round 1's share-matched disc set (420 N/mm for the whole column in squeeze).

1. **Two taut tendons pin the squash as well as the bend.** With both pairs taut, a moment raises one tension and lowers the other by
   nearly the same amount, so the squeeze on the joints barely changes. The disc column then nods 0.95 deg at the governing load,
   the same as a rigid joint (0.92 deg). Round 1's 7.3 to 7.8 deg was the one-sided case. The ticket's guess was right.
2. **That only lasts while the idle tendon is still taut.** The front pair goes slack when the moment reaches about 0.066 m times its
   preload (0.056 m for the back pair in a back-bending load). Past that point the disc column is one-sided again and loses about 1 deg
   per 11 N m. A disc column with a 1000 N front preload and no side preload nods 6.7 deg at the governing load; with 2000 N it nods
   0.95 deg. A rigid joint nods 1.4 deg and 0.9 deg in the same two cases.
3. **So the families differ in how much preload they need, and the preload lands on the prints all the time.** A disc column needs the
   front pair at about 1500 to 2000 N (standing squeeze about 2.4 to 4.4 kN with the back and side pairs) to keep its nod under 3 deg.
   A rigid-pivot column needs only what the load reversal in walking asks. With the widest bound the committed gait data allows (the
   moment swings between plus and minus its p95 peak, 85.8 N m), that is also about 1300 to 1500 N a pair, so about 2.4 to 4 kN of
   standing squeeze for any family. The signed gait histories would very likely lower this for the rigid pivot and not for the disc.
4. **The preloaded side tendons help the disc.** They sit on the bend axis, so squash unloads them: with 600 N in each, the disc
   column at a 1000 N front preload nods 2.2 deg in place of 6.7.
5. **A rolling crown cannot be preloaded rigidly.** Round 1's best profiled pulley leaves 2.0 mm of length mismatch between the pairs
   (C21). At 3979 N/mm that is about 8 kN in a rigid loop. A crown column therefore needs a sprung take-up, and a take-up is lost motion.
   P2 tests whether any crown layout gets the mismatch near zero. If none does, the crown family is disproven by the ticket's second
   disproof rule.
6. **Matched lever ratios look feasible on fixed pivots.** A front lever of 0.63 times the back lever fits round 1's windows at the top
   four levels with at most a 1 mm change to a boss (hand check on round 1's table). P2 does this per level on regenerated geometry.

What this means for the plan: the deciding inputs are the reversal bound, the long-term strength of the print in compression (round 1
used a tensile layer strength and an unsourced 25 % rule), and how a bought bored pivot fits each level. P2 starts with those.

## Scoring vector

The ticket's vector as written (m1 to m5, f1 to f3, b1 to b3, v1 to v4, w1 to w4, mass and parts), in Joe's order, never collapsed.
Hard gates G1 to G5 are pass or fail. Two definitions P1 had to pin down, both `[design]`:

- **Nod** is the block's rotation with the shafts held, from cable stretch and joint squash, with every level's share of the motion
  frozen (the lumped model above). The change of shape between levels under load is scored apart from it, as m1 and m2.
- **Reversal bound** is the range of walking moment over which no bend tendon may go slack (G2). From unsigned stride peaks the only
  defensible bound is plus and minus the peak. P2 reports the preload for the p95 peak and for the maximum, per trunk mode.

## Approaches

### A1. Carry over round 1 (ticket part A)

- **Idea.** Regenerate the lumbar meshes from the committed fit, rerun round 1's `levels.py` and `candidates.py` on them, and mark each of
  the 31 claims as holds, changed (new number) or overturned. Source the five weakened claims' inputs (C6, C7, C21, C23, C24).
- **Scorer.** Ticket part A: every reused number has a script or a source; every overturned claim is named.
- **Kill.** None.
- **Cost.** About 40 minutes: one geometry agent, three source agents.

### A2. D: cast urethane disc with a centre passage

- **Idea.** An unbonded hard disc (80A to 95A) at every level with a 12 mm or larger centre hole for the sheaf. The four tendon groups
  are preloaded against each other and supply the squeeze that keeps the disc closed, so the spring loop goes. Lever ratios matched per
  level; one stepped pulley per axis. Variants: hardness, plan shape, thickness, pocket, a rigid centre sleeve that limits squash.
- **Scorer.** Passes G2 by preload. Nod about 1 deg at the governing load if the standing squeeze is about 3 to 4 kN. Best on damping
  (f2) and wiring (w1). Risk on f1: the print and the disc both carry the full squeeze all the time, so creep and compression set
  decide it.
- **Kill.** No preload keeps the nod at or under 3.0 deg and every tendon taut inside the reversal bound without breaking G5 on the
  print's sourced long-term strength or the disc's sourced static strain limit.
- **Cost.** About 60 minutes of scripting.

### A3. B: a bought bored spherical pivot with a urethane ring

- **Idea.** A catalogue spherical plain bearing with a lined (grease-free) ball, or a hardened spherical washer pair, on the column's
  centre line at each level, with the sheaf through its bore. The pivot carries the squeeze. A cast urethane ring around it, pressed
  between the vertebrae by the assembly, sets the level's share and adds damping; it carries none of the squeeze. Preloaded, ratio-matched
  tendons as in A2.
- **Scorer.** Passes G2 with the least preload. Nod 0.9 to 1.9 deg at any preload. No grease and no custom steel if a catalogue part
  fits. Risks: the pivot's friction (ball radius times squeeze times its friction coefficient) against the ring's moment, which round 1
  found too high for a ball in a cup (C10); the axial rating of a radial bearing; whether a bore of 12 mm plus a stud fits the junction
  bodies (29 to 31 mm deep) and the disc spaces (5.9 to 11.5 mm); the bearing's tilt limit against 12.7 deg at L4/5; less damping
  than a disc.
- **Kill.** No catalogue pivot both fits every level and carries the peak squeeze within its rating; or its friction moment exceeds
  the ring's moment at full range at the standing squeeze (the level would not return).
- **Cost.** About 60 minutes: one source agent for catalogue rows, then scripting.

### A4. K: round 1's crown on a plate, in 17-4 PH

- **Idea.** As round 1, with the insert moved 2 mm forward, a loose grease cover, the in-house 17-4 route, and the preload question
  answered: a sprung or hard-stopped take-up, a re-profiled pulley, or constant-lever crown shapes.
- **Scorer.** Best on nod without preload. Expected to fail G2 (finding 5) and to be worst on build, service, wiring and damping.
- **Kill.** The ticket's second disproof rule: no preload removes lost motion without breaking G5.
- **Cost.** About 30 minutes; mostly a rerun of round 1's script with the preload added.

### A5. Twist options (ticket part C)

- **Idea.** Score on one script: (a) the two-joint Cardan shaft in the canal from the block to T12; (b) a single driven twist joint at
  T9/10, and at T10/11 to T12/L1; (c) spiral tendons across the junction only. With a spherical pivot every level is free to twist, so
  for families B and D the facet gaps and the cables' twist stiffness set the distribution, and the mechanism only has to carry torque
  from the block to T12. With D or B the sheaf is on the bend axis and the canal is free for the shaft.
- **Scorer.** No numeric bar. Rank by m3 first: per-level twist against Fujimori 2012, the largest twist at one level, rib 10's rotation.
- **Kill.** None; a recommendation is required.
- **Cost.** About 45 minutes.

### A6. The lead column's remaining details and the rig (ticket parts D and E)

- **Idea.** For the lead and its runner-up: preload and squeeze, print stress and creep, damping and wobble, the sheaf's passage and
  length change, serviceability, in-house routes, mass and parts, stops, combined-axis loads, the reversal bound and the PC prompt,
  sensing, noise, and a one-level rig with pass and fail numbers.
- **Scorer.** The vector's function, build, service, wiring and mass rows.
- **Kill.** None.
- **Cost.** About 90 minutes.

## Pruned in P1

- **Spiral tendons along the whole column.** Hand estimate, to be confirmed by one function in the twist script: a tendon at a 25 mm
  radius wrapping a quarter turn over the 265 mm column has a helix angle of 8.4 deg and gives 3.7 N mm of torque per newton, so
  16.9 N m needs 4.6 kN. A full turn needs 1.3 kN but wraps 6.3 rad in its tube and loses 47 % of its tension at a friction coefficient of
  0.1, and its tube crosses every other tendon tube. A junction-only wrap stays in A5.
- **A Cardan joint at every level.** Round 1's C6 stands: the joint is 34 mm long and four level pitches are shorter.
- **A spring in series with a bend tendon to hold the preload.** Round 1's C19: a 40 N/mm spring pays out 39 mm at the governing load.
- **Crossed-cylinder rollers.** Ruled out by Joe.
- **A second bend drive.** Frozen (one actuator per axis). It stays in `ideas.md` from round 1 and is the lever to name if every
  family fails.

## Joe

Answered by Daedalus under Joe's standing rule of 2026-12-09 (no card to Joe mid-run; the ticket says Daedalus answers J1 himself).

- A1 `approve`. A2 `approve`. A3 `approve`. A4 `approve`, as a scored comparison that is expected to fail G2. A5 `approve`.
  A6 `approve`.
- Order: A1 first (geometry and sources feed everything), with the column solver for A2 to A4 started in parallel on round 1's data and
  rerun when the regenerated levels land; then A5 and A6.
- Reasoning. The ticket requires at least the three joint families and the three twist options to be scored, so none of A2 to A5 can be
  pruned in P1 whatever the lumped model says. P1's findings change the order of work, not the list: the reversal bound, the print's
  long-term compressive strength and the catalogue fit of a bored pivot decide between D and B, so they are sourced first. K is kept
  because Joe's review asks for its in-house route and its preload answer on the record, and because the disproof must be shown by
  script, not asserted.
