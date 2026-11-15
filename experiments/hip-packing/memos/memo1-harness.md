Branch `exp/hippack-opus` | base 140aed970206 (main) | tests: 35 passed, 0 failed (70 s) (`experiments/hip-packing/tests`, slow tests included)

# Memo 1: hip packing search, Checkpoint A (the harness)

## Decision summary

- **Checkpoint A is done; no family has been searched yet**, so which family comes closest is Checkpoint B's question. The harness scores any candidate in one number (mm), names
  the binding term and item, and agrees with the oracle to within 0.74 mm (gate: the 2 mm voxel) on 50 random 10-part candidates, about 100 times faster (0.38 s against 38.6 s, medians).
- **G-P0 PASS, G-P1 PASS** (all five sub-checks); provenance complete except the bearings, which are all `unsourced` (the catalogue sites could not be read; list below).
- **The binding constraint across families is already visible: reserved spine module 2 sits on the right hip.** `fy envelope reserve` put it at (85.8, -83.3) mm in the pelvis
  frame, 30 mm from the right HJC in plan, its bottom face on the hip plane. At 133.8 deg flexion (the model's limit) the upper thigh swings up into it:
  1.97 of the 2.30 l of the thigh's inner envelope in the top 100 mm is carried into a spine module's 5 mm clearance by the sweep (89% of the top 50 mm, 81% of the next
  50, 10% at 100 to 150 mm, none below). Every family's thigh-borne hardware near the hip pays this, and every
  pelvis-fixed housing above the right HJC sits inside the module.
- **Relaxation that would matter most** (for Joe, not to be changed by Code): the spine module placement. The reserve search maximized the modules' own skin margin (17 mm) with
  no hip module in view; a placement chosen with the hip present is the obvious next question. Second: the flexion range used for packing (133.8 deg).
- **What I would try next**: run Checkpoint B as briefed (three families, 45 min each, six workers); expect `reserved` and `self` to bind, and report the module-2 relaxation
  as the smallest one for the best of each family.
- **What would change this**: a different spine reservation, or a flexion limit near 90 deg, would empty most of the pocket and turn the search into an ordinary skin-and-clearance
  problem.

## Gate table

| Gate | Result | Numbers |
|---|---|---|
| G-P0 oracle returns signed margins and the binding point | PASS (from the code) | `oracle.clearance` / `clearance_union`: `margin_mm` (signed, positive inside), `pose_index`, `shape`, `point_mm`, `station_mm`; `occupancy.component_margins`: `margin_mm` = signed distance - clearance, `point_mm`, both pose indices |
| G-P0 time per 10-part candidate, 590-pose sweep | measured | oracle 38.6 s (median of 50; max 55.5); surrogate score 0.38 s (median; max 1.21); surrogate with every pair exact, no clearance cut, 1.06 s. Six logical CPUs; the G-P1 script (a few seconds) ran once during this run |
| G-P0 surrogate agreement, 50 random candidates | PASS | 500 skin and 4500 pair margins (self, reserved, left hip, over the 590 poses); largest difference 0.22 mm (skin), 0.74 mm (pairs); signed range -0.18 to +0.74 mm (the surrogate's 2 mm samples read high, as a coarser sampled minimum must); tolerance 2.0 mm (voxel). `results/gp0.json` |
| G-P1 (a) feasible candidate scores exactly 0 | PASS | score 0.0; the oracle confirms (`test_a_feasible_candidate_is_confirmed_by_the_oracle`) |
| G-P1 (b) skin + spine violation names both | PASS | binding terms `reserved`, `skin`; binding items `out` (skin), `on_spine` / spine_module_2 (reserved) |
| G-P1 (c) one mutation test per hard term | PASS, 8 of 8 | violation with the term on / score with it off: skin 26.52 / 0, self 6.00 / 0, reserved 44.75 / 0, left_hip 3.74 / 0, wall 1.00 / 0, rom 10.47 / 0, conditioning 10.00 / 0, transmission 4.00 / 0; each candidate violates only its own term |
| G-P1 (d) 20 perturbations, 0.5 mm / 0.5 deg | PASS | base score 11.86 mm (skin 2.24, self 9.62); largest change 0.23 mm; bound 2.0 mm |
| G-P1 (e) same seed, byte-identical | PASS | two DE runs (seed 11) identical bytes, a third (seed 12) differs; family build + score repeat byte-identically |
| Provenance table | gaps listed | actuators cited; every bearing row `unsourced`; four [design] transmission numbers; aluminium density unsourced |
| Stop rule | not triggered | fixes needed: (c) 1 (a fixture too close to the skin), (d) 1 (a fixture far from the boundary); no check failed three times |

## What was built

Under `experiments/hip-packing/` (README there lists the modules). A **candidate** is a list of oracle primitives (cylinder, capsule, box), each on a **level** of a three-joint
chain about the HJC: 0 the pelvis, 3 the thigh, 1 and 2 the links between. Everything is stored in the pelvis model frame at neutral. A physical chain is any three orthonormal
axes through the HJC; the 590 thigh orientations of `fy envelope foreign`'s default sampling (taken from `foreign.foreign_poses` itself, so MuJoCo and `joint_polarity.yaml`
decide) are decomposed onto the chain, which gives each level's rotation at each sample and M = dq_model/dp. A test pins the model's own chain to the model angles (to 1e-6 deg)
and the level transforms to `foreign_poses` (to 1e-6 mm). The limits are read from the model: flexion -31 to 133.8, adduction -40.5 to 25.6, rotation -44.2 to 44.4 deg.

**Score** = sum of eight terms in mm, zero feasible (`hippack/scoring.py`):

1. skin: per part, max(0, 5 - skin margin) + slab overrun, at neutral, in the union of pelvis and thigh. A level-0 part is checked as `check --segment pelvis,thigh_R`, any
   other as `check --segment thigh_R,pelvis`; the reimplementation is the arithmetic of `oracle.clearance_union` (agreement below).
2. self: every pair not joined by design keeps max(clearance_a, clearance_b); same level static, different levels over the sweep.
3. reserved: every part against the three spine modules (5 mm), over the sweep for parts not on the pelvis (a thigh part can swing into the pelvis).
4. left hip: level-0 parts against the mirror (y -> -y) of every level-0 part, itself included.
5. wall: each housing wall and member section, max(0, 3.0 - wall).
6. rom: the sweep spans the model's limits (asserted by test); each cable drum's travel against its usable wrap, deficit in degrees times the drum radius.
7. conditioning (coupled only): (0.5 - floor) x 100 mm when the floor of sigma_min(M E^-1) over the sweep is below 0.5.
8. transmission: ratio R/r >= 1 (deficit times r), D/d >= 24 on capstan, drum and idler (deficit times d), capstan and pulley not overlapping.

**Surrogate.** Pair distances are surface samples of one part against the other's analytic signed distance, both ways, as `occupancy.component_margins` does, at 2 mm instead
of the oracle's 1 mm. It is exact to that sampling: a branch and bound over the sweep visits poses in order of a sphere-cover lower bound and refines only poses whose bound
(spheres, then a 6 mm pass less its 4.24 mm cover) could beat the best value so far or the clearance. Two corrections went in on the way: overlapping sphere covers bound
nothing about overlap depth, so they are floored at minus the larger bounding radius (a signed distance never goes below minus the inradius); and `einsum` was replaced by
batched matmul. On random family candidates (20 to 32 parts, heavy overlaps everywhere) the score takes 2.5 to 17 s; on G-P0's 10-part candidates 0.38 s median.

**Families** (`hippack/families.py`), one builder: a bearing station per joint (two rows back to back, or one `-DB` row; housing OD = D + 2 wall, width = rows x B + wall),
a hollow shaft on the distal level spanning every coaxial piece, one drive per joint (coaxial, or a capstan on the actuator driving a drum on the joint by a closed cable loop with
two tangent spans), and a star of members (capsules, radius and wall genes) per level from its root (the anchor on the pelvis and thigh, the shaft exit on links 1 and 2) to
each housing and actuator. A drum fixed to the housing side of its joint gets a hub to the housing. A test checks on random candidates of every family that joined
primitives touch (gap at most 0.5 mm) and that every part reaches the pelvis anchor through them.

- A (Joe's concept as a family): a1 in the transverse plane at psi (30 to 60 deg, 45 nominal) from anterior toward medial, a2 its transverse normal, a3 the rotation axis.
  M1 on the pelvis drives J2 and M2 on link 2 drives J1, each cable crossing the other joint over an idler coaxial with it, tangent to the drum at the crossing point (the
  idler sits R_drum along its axis and the drum r_idler along its own, so no free span). Coupling E[t, m] = +-r_idler/R_drum, the sign the routing gene (open or figure-8).
  With equal radii and opposite routings E is sqrt(2) times a rotation and sigma_min(E^-1) = 0.707 on the model's axes (tested). **My reading**: Joe's "thigh-mounted" M2
  rides on link 2, which turns with the thigh in flexion and adduction but not in rotation, because a cable from a part that turns with the rotation joint would have to cross
  it. Confirm or correct.
- B (serial): the model's axes and order, each actuator on the proximal side of its joint, coaxial or by cable (gene).
- C (mine, thigh-borne serial): the same axes, both AKH70 on link 2 below the hip, the flexion drive crossing the adduction joint over an idler (coupled), the rotation actuator
  on the thigh. Why it might pack better than A and B: the pelvis has 97.7 mm between the lumbosacral joint and the hip plane and spine module 2 above the right HJC, while the
  upper thigh's inner envelope is deep (largest skin depth 88 mm at the hip plane, 69 mm at 110 mm down); C leaves the pelvis only the first bearing station and the flexion
  drum. Its cost is moving mass, the coupling, and the flexion pocket, which it meets head on.
- Not built: a belt family (the Gates minimum-pulley source could not be read) and linkages.

Discrete choices are integer genes (`integrality`): the AKH70 variant (48 or 16), the rotation actuator (AK70-10, AK80-9, AKH70-16), each joint's bearing row (28 rows), coaxial
or cable (B), motor side, crossing signs, routing.

**Rotation actuator.** AK70-10 (24.8 N m peak, 0.621 kg, Ø89 x 50.25 mm), with AK80-9 and AKH70-16 as alternatives the search may pick. The AKE90-8 (Joe's earlier input) is
catalogued and not searched (170 N m, 1.40 kg, Ø107.5 mm: oversized, as Joe judged). Whether 24.8 N m is enough for hip rotation is a load question this experiment does not ask.

## Pocket

`scripts/pocket.py`, `results/pocket.json`: the thigh's inner envelope (skin depth >= 5 mm, thigh-first union, 4 mm grid), each point carried over the 590 poses and tested
against the three spine modules less their 5 mm clearance.

| Depth below the HJC | Inner volume (l) | Swept into a spine module (l) | Fraction | Flexion at the worst pose (median) |
|---|---|---|---|---|
| 0 to 50 mm | 1.292 | 1.154 | 0.89 | 90 deg |
| 50 to 100 mm | 1.012 | 0.818 | 0.81 | 133.8 deg |
| 100 to 150 mm | 0.727 | 0.071 | 0.10 | 133.8 deg |
| 150 to 200 mm | 0.675 | 0 | 0 | - |

Of the top 100 mm, 0.33 l stays clear: 0.16 l lateral of y = -40 mm (thigh frame), 0.17 l between y = -40 and +40, essentially none medial. A Ø90 x 81.5 mm AKH70 is 0.52 l, so no
AKH70 fits in the top 100 mm of the thigh under this reservation. Read with care: the thigh's own flesh is swept the same way, so this measures the reservation against the flexion
range, not a property of any hip design.

## Every [design] choice and tolerance, and why

| Value | Where | Why |
|---|---|---|
| t = 5 mm | skin | adr-0007 D4 default shell (the brief) |
| wall >= 3.0 mm | wall | the brief [design, provisional, Joe] |
| sigma floor 0.5 | conditioning | the brief [design, Joe's 0.500] |
| 100 mm per unit of sigma | conditioning scale | 0.1 below the floor weighs like a 10 mm clash, a member section's size |
| 2 mm part-to-part, cables 2 mm | self, left hip | machining and assembly slack at this scale; loads are not modelled, so it is not a deflection allowance |
| angles convert at the drum radius | rom | the travel deficit is cable length on that drum |
| 2 mm / 6 mm samples | surrogate | 2 mm: cover 1.41 mm, under the 2 mm agreement gate; 6 mm: screening only, its cover subtracted |
| cable 1.5 mm 7x19, D/d >= 24 | transmission | Loos & Co table (D/d 23.8 to 24.7 per row, my arithmetic); the size is a hip-scale guess, strength unchecked |
| groove pitch 1.2 d, 2 dead wraps, drum usable wrap 300 deg, flanges 1 mm | transmission, rom | [design], unsourced: typical capstan practice, stated so the sizes are reproducible |
| pelvis anchor (-15, -70, -50) mm, pelvis frame | structure | the posterior right pelvis behind spine modules 1 and 2, skin depth > 15 mm (tested): where a torque box would take the load. The pelvis has no designed structure |
| thigh anchor (15, -10, -200) mm, thigh frame | structure | on the thigh's section centre line; the thigh member runs from here up the axis |
| aluminium 2.70 g/cm3, discs 40% fill, hollow shafts 3 mm wall | mass | reported only; density unsourced in this session |
| touch <= 0.5 mm | structure test | the oracle's sampling on curved faces |
| HIP_ZONE 25 mm | registration-sensitive flag | adr-0007 D5 joint zone h |

Section adequacy of the members is not checked (the brief); the members are represented, not sized.

## Provenance (catalog.yaml)

Cited: AKH70-48 (catalog file, drawing, cubemars.com product page: 222 N m, 1396 g, Ø90 x 81.5 mm, all three match); AKH70-16 (the comparison table on the AKH70-48 page; its
own page not read); AK70-10, AK80-9, AKE90-8 (cubemars.com product pages; their sizes are labelled "motor dimensions"); Loos & Co for D/d.
Read off the drawing: the 1 mm output step, read as inside the 81.5 mm overall (reading error about 1 mm; the capstan is placed against the 81.5 mm face).

**Unsourced, used, to be read before any design depends on them**: all 28 bearing rows (d, D, B are ISO 15 series values and the C, C0 and masses SKF's as I recall them;
SKF's product pages render client-side and returned only "SKF", NTN returned HTTP 403); aluminium density; groove pitch, dead wraps, usable wrap. Not read at all: Gates GT2/GT3
minimum pulley (HTTP 403), a Dyneema bend ratio (not found on the pages read).

## Not modelled (every memo)

Loads and strength (section adequacy, bearing life, cable strength); the battery, electronics and the pelvis torque box; the left leg (left-thigh against right-thigh parts is not
modelled; the left hip enters only as the mirror of the right's pelvis-fixed parts); fasteners, wiring and assembly access; machinability on the DMC2 beyond the minimum wall.
Also: skin at neutral only (adr-0007 D5: ROM interference belongs to the sim), so a part on link 1 or 2 inside the thigh is not checked against the thigh's skin as it turns;
a cable's twist where it crosses a joint at an angle other than 90 deg (all crossings here are perpendicular).

## Findings

1. **Spine module 2 is over the right HJC** and the flexion sweep carries the upper thigh into it (Pocket). Its placement came from `fy envelope reserve`, which maximized the
   modules' skin margin alone. This is the brief's "do not change the reservations because a result looks wrong" case: reported, not changed.
2. **The brief file is tracked on main** (committed in 140aed9); the brief says it stays untracked. No action taken.
3. **The two unions disagree about where the other body is by 16.5 mm laterally** (pelvis-first places the thigh at the mesh's hip spacing, thigh-first places the pelvis by the
   same offsets from the other side; the model's HJC is 92.43 mm from the midline, the mesh's 75.6 mm). A level-0 part straddling the hip plane and a thigh part at the same
   place are therefore judged against differently placed skins. This is adr-0007 D11's open item; binding points within 25 mm of the hip plane will be flagged
   `registration-sensitive` in Checkpoint B.
4. The score on random family candidates is 2.5 to 17 s, so a 45 min single-process search sees a few hundred candidates per family. Checkpoint B should run the population on
   six processes (`updating="deferred"` keeps the result identical) and may need a coarse-only screening mode for the first generations; that would be a surrogate change and
   gets its own agreement check.
5. **Outside the task (CONVENTIONS 9.9):** the pre-commit hook, on this branch's first commit (4601ac8), printed `warning criterion-unknown: roadmap/nodes/rm.v1-upper-arm-char-file.md:
   node rm.v1-upper-arm-char-file cannot be evaluated: work.upper-arm-characterization is not a work item in thread/graph.json`. Nothing under `roadmap/` or `thread/` changed on
   this branch, so it is main's state at 140aed9 (the Ariadne upper-arm work names a work item the thread does not have yet). Not touched.

## My mistakes

- The first surrogate refined every pose of every pair at 2 mm: 12 to 54 s per family candidate. Fixed by branch and bound; the values did not change (3641.2, 2072.7 ... before and after).
- In the branch and bound I first used sphere bounds for overlapping parts, which can underestimate a deep overlap and prune the pose that holds it. Caught on reading the code back,
  before any result depended on it; fixed by the floor above.
- Two G-P1 fixtures were placed by guess and missed (the left-hip part against the posterior skin; the "near boundary" candidate 57.6 mm violated, mostly into spine module 2).
  Both re-placed after a probe of a few positions. The probe for the second is what showed the pocket.
- The first family build left the capstan 1 mm off the actuator face and drums on the housing side not touching their housing; the structure test caught both.

## Questions for Joe

1. Spine module 2: keep the reservation as is for Checkpoint B (my recommendation: yes, and report the smallest relaxation of its position per family), or rerun
   `fy envelope reserve` with the hip in view first?
2. Family A: is M2 on link 2 (above the rotation joint) your concept, or was M2 on the thigh proper with the cables crossing the rotation joint?
3. The bearing ratings are unsourced (the sites block automated reads). Accept them for the search and read them when a candidate is chosen (recommended), or paste the rows?
4. Checkpoint B budget: 45 min per family with six processes. OK?

Session wall clock: about 1 h 40 min from the worktree (11:40) to this memo; the G-P0 run was 33 min of it. Gate checks that needed a fix: 2 (G-P1 c and d, one each).
