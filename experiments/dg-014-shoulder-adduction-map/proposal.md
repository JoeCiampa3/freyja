# dg-014-shoulder-adduction-map: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-014-shoulder-adduction-map.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

Geometry used below. Right arm, model chain fe then aa: the humerus direction in the thorax frame (x anterior, y left, z up) is
d = (cos a sin f, sin a, -cos a cos f), with f flexion and a adduction (positive toward the midline). So f is a longitude about the
left-right axis and a is the latitude out of the sagittal plane. ISB plane phi and elevation theta (axis_search.yaml's convention) map by
d = (sin theta sin phi, -sin theta cos phi, -cos theta). Horizontal adduction past the sagittal plane at 90 degrees of elevation is a itself
at f = 90. The gimbal's lower singular end, -u1 = (0.438, 0.571, -0.694), is at f = 32.3, a = 34.8 degrees.

## Approaches

### A1. Two-part map: the body in the way (computed) and the joint's own end (sourced), the limit is the smaller

- Idea. For each flexion angle, sweep adduction on the model and find first contact between the arm's skin (upper arm, forearm, hand from
  the envelope cache) and the rest of the body's skin (thorax, abdomen, pelvis, head and neck, both thighs), hard on hard. Cap the result
  with the joint's own limit, anchored on the sourced horizontal adduction at 90 degrees. Report which of the two binds at each flexion.
- Expected scorer behaviour. G2 by construction (one script, a saved penetration grid, convergence by halving). G1 from Moromizato Table 1
  females and Boone and Azen. G3 by a short table (piecewise linear over flexion).
- Back of envelope. Hanging arm: the hand is beside the thigh, so the limit is within a few degrees of 0 and may be negative (the mesh was
  an A-pose turned straight down, adr-0042 D4). At f = 90 the straight arm has no body in front of it until far past the midline, so the
  joint binds (40 to 50 degrees). Overhead the head is in the way: shoulder 170 mm off the midline, head half width 75 mm, arm radius
  40 mm, lever about 250 mm gives roughly asin(55/250) = 13 degrees.
- Kill criterion. G2's convergence fails, or the zero pose reads as deep collision everywhere (then the envelope's arm bodies cannot carry
  a contact map and that is the finding).
- Cost. One script, about 10k surface points x 7k poses x 6 bodies; minutes on 4 CPUs.

### A2. The joint's own limit from a published three-dimensional range envelope

- Idea. Take a published humerothoracic envelope (Engin and Chen's sinus cone, Haering 2014, or Lenarcic and Umek's coupled limits) and
  read its medial edge in (f, a). Use it for the shape of the joint cap in A1 instead of a constant.
- Expected scorer behaviour. G1 only if the envelope's numbers can be read from the paper itself. Otherwise it stays a shape check on A1.
- Kill criterion. No envelope readable from its own text, or its convention cannot be mapped to (f, a) without a guess.
- Cost. Literature time only.

### A3. One box value and nothing else (the node's option C)

- Idea. Enter horizontal adduction at 90 degrees of flexion as the sheet value and add no map.
- Expected scorer behaviour. Passes G1. Fails the ticket's "lets the arm pass through the body in a run the repo already makes" unless no
  committed run goes there; A1's grid says how deep (rom_sweep sweeps aa at f = 0).
- Kill criterion. A1's grid shows penetration in a committed run's poses.
- Cost. None beyond A1; it is the baseline every treatment option is compared with.

### Treatment options, scored under G4 once a map exists

T0 keep 0. T1 box value only (A3). T2 box value plus the map as a data file that checks, sweeps and the controller read. T3 the map
enforced in the simulation, tried on an in-memory variant of the model two ways: T3a contact pairs between arm and trunk geoms, T3b fixed
tendons whose range is a linear cut in (fe, aa).

## Pruned in P1

- **The display skin (`sim/models/freyja_skin.json`) as the contact geometry.** Its own header says display only, nothing from it enters a
  result; the frozen skin is the envelope (docs/agents/frozen.md, first row). Zero cost saved, one rule kept.
- **A goniometer value for frontal-plane adduction from neutral (the node's option B).** At f = 0 the limit is the body, not the joint
  (Joe's chat, 2026-10-31); a goniometer value there measures the subject's trunk. The model's own body is available, so A1 computes it.
- **A full limit surface over all three shoulder angles and the elbow.** 3 more dimensions at 5 degree steps is about 46 x 130 x 34 x 33
  = 6.7 million poses, 1000 times A1's grid, for a v1 that swings the arm in flexion. Rotation and elbow enter as sensitivities only.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Answered by Daedalus under Joe's standing rule of 2026-12-09 (project memory: "Daedalus and the coordinator have full creative freedom on
in-run decisions (answer J-gates ourselves, no cards to Joe mid-run)"); no card was posted.

- A1: approve, first.
- A2: approve, second, as the shape of A1's joint cap; a shape check only if no envelope can be read from its own text.
- A3: approve as the baseline for G4.
