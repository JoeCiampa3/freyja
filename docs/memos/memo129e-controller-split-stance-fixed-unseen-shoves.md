# Memo 129e: the split stance is fixed; unseen shoves still fail about 1 in 40, and the main cause needs a step planner (M2, session 3, passes 11 and 12)

STATE: base dbce6404138d | brief architecture sha256:0253aa703783, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4351/4427 | dirty yes (this memo, uncommitted)

## Decision summary

- **What this means for Freyja.** The fault of memo 129d is fixed: after the long forward catch step she now comes to rest 48 mm inside her support (it was 24 mm, with a two-second drift), and all 48 published shoves pass at the frozen timestep and at half of it. Standing passes 51 of 51 at both. What is left is on the unseen shoves: 164 of 168 pass at the frozen timestep and 162 of 168 at half, over seven draws. M2's gate wants a whole draw clean, and its half-timestep repeat wants no verdict to change. Three of the seven draws do both. So an official rerun today is close to a coin flip, and I have not run one.
- **Why the rest fail (pass 12, measured, no code change).** Three separate causes:
  1. **Which foot steps first is decided too early.** On a shove 25 to 45 degrees off straight ahead, the step starts 64 ms into the 100 ms shove, when the controller expects the capture point to end 149 mm ahead; it ends 263 mm ahead. With the wrong foot chosen she needs four or more steps. No fixed rule gets it right: "far foot first" (today) fails one unseen shove at 25 degrees; "near foot first" fixes that one and fails five others at 41 to 45 and 139 degrees. Two fixes were tried and withdrawn for that reason.
  2. **A 2 ms re-touch at lift-off.** On one backward shove the lifting foot is pressed back onto the floor with 38 N for under 2 ms. Whether that fails the run turns on the 1 N line of the contact rule I chose in memo 129d: the force between the two touches is 1.1 N at the frozen timestep (one contact, pass) and 0.91 N at half (two contacts, fail).
  3. **Extra steps on near-straight shoves of about 0.42 m/s** (two draws). Not diagnosed.
- **The numbers that matter.**

| | now (dbce640) | before | note |
|---|---|---|---|
| capture point's margin in the split stance, least | 47.9 to 49.0 mm | 24.4 mm; -2.9 mm and a fall at half the timestep | all three seeds, three timesteps |
| drift speed in the split stance, worst | 0.034 m/s | 0.098 m/s | rest line 0.05 |
| published shoves, frozen / half timestep | 48 of 48 / 48 of 48 | 48 / 46 | my runs |
| stand gate, frozen / half timestep | 51 of 51 / 51 of 51 | 51 / not run | my runs |
| unseen shoves, frozen / half timestep (7 draws) | 164 of 168 / 162 of 168 | 91 of 96 on four of them at frozen | 4 draws mine, 3 the builder's |
| draws clean at both timesteps | 3 of 7 | | of the two draws never run before: 1 of 2 |

- **One decision for you: what to do about M2.** (This replaces the card of memo 129d; its fix is done.)
  1. **Recommended: go on to walking (M3) and fix the first-foot fault there.** Walking needs a step planner that plans steps ahead and re-plans them every control step. Cause 1 needs exactly that: a choice of foot that is revisited while the shove is still acting. I would build it once, for both, and rerun M2 with it as attempt 2. Until then M2 stands as "passed on attempt 1, with a half-timestep finding that is fixed in practice but not officially rerun".
  2. Rerun M2 now, counted as attempt 2: about an even chance of a clean pass at both timesteps on a fresh draw. A miss would cost an attempt and tell us nothing new.
  3. Keep working on M2 before any walking: causes 2 and 3 are probably a pass each; cause 1 is the planner work of option 1 done under M2's name. Estimate two to four sessions, uncertain.
- **What would change the conclusion.** If the walking planner turns out not to cover a standing start (a shove while standing still is a different entry than a shove during a stride), cause 1 needs its own work and option 3 was the right order. I put that risk at about one in three.

## 1. Pass 11: the split stance (commit dbce640)

Cause, measured by the builder on `push-000-1p00` seed 1. After the catch step the balance target ("aim") jumped to the landed foot and then walked home at 0.1 m/s to the midpoint between the front sole and the rear foot's toe strip: a 172 mm walk that ended at 7.14 s, which is the reversal memo 129d saw at 7.2 s. That midpoint lay 44.6 mm inside a band about 90 mm wide. On the way the plan could not put the centre of pressure where the balance law asked: the rear foot stands on its ball, about 33 degrees heel-up, its toe spring presses 170 to 250 N onto the floor, and the posture terms on the rear ankle and knee pull the realised centre of pressure 25 to 37 mm off the law's. That error pushed the capture point 40 to 48 mm toward the edge of the band.

Fix, two switches and no tuned numbers:
- `stand_split_deepest`: in a stance on a ball, home is the point between the two feet that lies deepest inside her support (55 mm deep, and 20 mm from where the shove's motion ends, against the midpoint's 110 mm). The builder sampled 101 points; I replaced that with the exact point, the same for a left and a right step.
- `stand_aim_feedforward`: the balance law is told how fast its target is moving, so the capture point no longer trails a moving target by 67 mm.

Tried and dropped by the builder: either switch alone (speed 0.066 to 0.072 m/s, or a fall), damping the rear ankle only (falls), a target limited by the rear foot's load (speed 0.058 to 0.071 m/s).

An older test pinned the midpoint. I changed its target to the deepest point and marked it `INTENT CHANGED` with the reason. Caveat the builder raised and I accept: at rest the capture point sits about 20 mm from the target with the centring term at its 30 mm cap, held there by the rear foot's toe-spring load. The cleaner fix is to stop holding the rear heel 33 degrees up on a straight leg; that is posture work for the walking milestone.

## 2. Pass 12: the unseen shoves (no code change)

**Cause 1, the first foot.** `af99bfd7 held-2` (25.4 degrees, 0.431 m/s, 0.99 of the limit): the step trigger fires at 7.928 s, 64 ms into the shove, with the capture point 7 mm outside her support, ahead and to the left. Both feet's landing spots score zero error, so the tie rule picks the foot further from the capture point, the right. It lands within 1 mm of its aim, but the capture point is by then 263 mm ahead, not the 149 mm predicted, and sits at the very edge of the long diagonal stance (depth -5, +1 and -3 mm on the three failing runs). More steps follow; she falls or ends with 9 to 12 contacts. Forced to step the left foot first, all four runs pass with one catch step and a squaring step. The published neighbour `push-045-1p00` rides the same mechanism and passes only by using all three steps the gate allows.

Attempt 1 (rank the feet by their whole landing error): fixes held-2, published step gate 42 of 48 (both 45-degree diagonals fall on every seed: the near foot lands 400 mm wide and the capture point drifts behind it). Attempt 2 (a narrower tie rule): fixes held-2, published 48 of 48 at both timesteps, but draw 72cfeae7 falls from 24 to 20. Both withdrawn; the second is kept as a patch in the project folder. An existing test encodes today's choice at exactly held-2's geometry, so any fix that steps the left foot there changes that test's intent.

**Cause 2, the re-touch.** `3f9a2c71 held-4` seed 1 (162.7 degrees, 0.375 m/s): at lift-off the foot is still 2.4 mm into the soft floor and rising at 0.02 m/s; 1.8 ms later all four of its contact points are pushed back on with 38 N. Which part of the lift-off command does that was not established. The contact rule merges two touches when the force between them never fell below 1 N: here it is 1.1 N at the frozen timestep and 0.91 N at half. I chose that 1 N line (memo 129d section 4); this case sits on it. I am not moving the line: the push-back is a real defect and should be removed in the controller.

**Cause 3.** `58469072 held-1` (1.4 degrees, 0.418 m/s) and `6a0b0a10 held-1` (7.6 degrees, 0.417 m/s): four or five steps with a 2 to 3 ms contact. Not diagnosed. Memo 129d finding 3 (the knee fold loading the standing foot's toe at lift-off) was seen again at second lift-offs in pass 12, and may be part of it.

## 3. Unseen draws on dbce640

| draw | frozen | half | failing case |
|---|---|---|---|
| 3f9a2c71 | 24 | 23 | held-4 seed 1 (cause 2) |
| 72cfeae7 | 24 | 24 | |
| af99bfd7 | 22 | 21 | held-2 (cause 1) |
| d814e00f (the official draw of memo 129d) | 24 | 24 | |
| 58469072 | 23 | 22 | held-1 (cause 3) |
| dbce6404 (never run before) | 24 | 24 | |
| 6a0b0a10 (never run before) | 23 | 24 | held-1 seed 0 (cause 3) |
| total | 164 of 168 | 162 of 168 | |

The first four are my runs, the last three the builder's on the same commit. af99bfd7 and 58469072 are kept because they fail, so "3 of 7 clean" is pessimistic; the two fresh draws give 1 of 2. All seven are now used.

## 4. Gates

No official gate was run since memo 129d. `proto_harness.json`, `proto_stand.json` and `proto_step.json` are stale against dbce640 (the controller changed); `tests/test_proto_results.py` reports that as a warning. The roadmap still shows M2 as passed from the d814e00 result. M2 attempts used: 1 of 5.

## 5. Tolerances and parameters

- Pass 11's test targets, fixed by me before the pass: from 1.0 s after the touchdown, margin at least 35 mm (measured 48), speed at most 0.05 m/s (the gate's rest line; measured 0.034), no further step.
- `stand_split_deepest`, `stand_aim_feedforward`: switches, no numbers.
- Nothing else changed. The contact rule's 1 N and 20 ms stand.

## 6. Mistakes

- **Mine: I called it "the last known fault".** I told you on 2026-12-19 that the remaining failures were one lift-off wobble at about 3 %. Pass 12 found three causes, and the largest is not at lift-off at all. I had taken the builder's earlier one-line diagnosis (memo 129d finding 3) as established without a measurement of my own.
- **Mine: the 1 N line has a knife edge I did not look for.** I checked the 20 ms window's sensitivity (5, 10, 20 ms) in memo 129d and not the force line's.
- **Mine: pass 12's brief asked for too much.** Three unrelated failing shoves in one pass; the builder spent its budget on the first.
- **Builder's, pass 12:** attempt 2's guard run was stopped after two of four draws once it had failed; stand was not run under either attempt; one used draw outside my list was run (186429e5 held-1, the case behind today's rule). All reported by the builder. Nothing from pass 12 is in the tree.

## 7. What is next

On your answer. If option 1: M3's step planner, with a standing start as its first test so that cause 1 is in scope from the first day, then M2 again as attempt 2, then E1 to E3 and Checkpoint B. The standing-knee run for your main PC (memo 134) is independent of all of this.
