# Body plans brief 2 (for Claude Code): place the parts, Harmonia level 1

Ariadne track. Written 2026-12-21 by Hephaestus from the dispatch brief Joe approved that day ("Harmonia level 1: place the parts",
memo 136), before any placing code exists. Joe may change it afterwards. Cloud; no new dependency.

## Why

Level 0 adds up volumes. It cannot say whether the parts physically fit together. Level 1 puts every part of a segment inside that
segment's real shape at once and answers in millimetres. It places parts; it does not choose between designs. It is not the Daedalus
optimization (`rm.v1-placement-optimized`).

## 1. What counts as a fit

The unit of work is a segment's **content**: its allowances, its fit-out's tenants and what the chosen splits host in it. Contents repeat
across body plans, so each distinct content is placed once. A body plan's placed result is its worst segment.

Every placement gets one number, the **slack** s: the largest amount, in mm, by which every rule below could be tightened at once. Zero or
more is a fit. A negative slack is how many millimetres short the best placement found is.

| Rule | Margin that must be at least 0 at slack s | Reason |
|---|---|---|
| Skin | distance to the skin, less 5 mm, less s | the policy's shell is t5, and every placing analysis in the repo reads it so |
| Part to part | gap between surfaces, less 5 mm, less s | the policy's `clearance_mm`, as one gap and not one on each part, as in records 0010, 0014 and 0016 |
| Spine column | gap to `data/envelope/reserved/<body>.yaml`, less its 5 mm, less s | the shape every placing analysis reads since memo 115 |
| Ribcage | gap to the cage wall, less 5 mm, less s; the wall is the 7 mm cover of `cage_cover.json` and is 8 mm deep | Joe's cover (memo 109b); 8 mm is the bone-sized rib depth in `docs/levers.md`. A part is wholly inside or wholly outside |
| Zones | a tenant with a `zone` stays in it; one without may go inside the cage, or in the shoulder or back zone; no hardware in the breasts or the skin over the ribs | `bodyplan/zones.yaml` |
| Segment planes | no part crosses its segment's end planes or the shoulder plane; no extra slack is asked there | the neighbour moves |

- A part given only as a volume already includes its clearance (level 0's rule), so it asks 0 mm, not 5, of other volume-only parts and of
  the ribs. Between two parts the larger demand holds.
- Level 0 grows every part by 5 mm on its own, which is stricter: 10 mm between two motors. That reading is met exactly when s is 5 or
  more, so one number serves both, and the board says which plans reach it.
- Pairs: a midline segment's paired drives (shoulder, hip) are mirror images. The three neck units and three spine actuators are free singly.
- **Not checked, and said wherever a fit is reported:** joint motion, cables and their bends, brackets, assembly order, heat, loads.

## 2. What is fixed and what floats

`bodyplan/placement.yaml` (`placement-rules/1`, authored) gives every tenant a role. A tenant with no role stops the run.

| Role | Meaning | Tenants |
|---|---|---|
| `fixed` | its place is given by its job | joint spheres on the hip centres |
| `axis` | it slides along a given line and may do nothing else | adr-0025's pitch unit on shoulder axis 1; the hip rotation unit on the thigh's long axis |
| `near` | free within a stated distance or station range and tilt of its joint | hip units, hip cable stages, neck units, knee and ankle motors, yaw unit, elbow reservation |
| `attached` | rigid with another part | knee and ankle screws |
| `float` | anywhere allowed | battery, compute, cooling, power distribution, spine actuators, Bowden-driven shoulder units |
| `reserve` | empty room that hardware must stay out of | fall strokes, the shoulder's swept volume |
| `spread` | no shape: it fills gaps | harness, comms, drivetrain, torque box, waist link, padding |
| `wall` | structure already in the rules above | thorax frame, spine column, shell and skin |

- **A floating motor is never reported as a plain fit.** Each content lists its tenants whose transmission is not placed, and the board
  prints "motors only" beside the result.
- `spread` tenants are checked by volume: after placing, the room left in the zone (or the segment) outside every part and its clearance
  must hold them. A placement that leaves too little is not a fit, and the board gives the numbers.

## 3. Parts with a volume and no shape

Each gets one to three proposed shapes of the same volume, tagged `estimate`, in `placement.yaml`. The search may use any of them and reports
which it used. For every leading content, each such part is rerun one shape at a time, and once 20 % smaller. The spread of slack is
the answer to "how much does this rest on a guess".

## 4. The search

- Each start draws a random pose for every free part (Sobol positions in the allowed region, uniform directions) and one shape and
  zone choice each. All rule violations are then pushed out together by gradient descent on surface samples against the distance fields.
- The best starts are refined by raising s in steps until it cannot be held. The best is **verified** with the envelope oracle at 1 mm samples.
  Only the verified number is reported.
- Budget: a fixed number of starts and iterations, not a wall clock, so that a run repeats exactly. Two independent seeds, 0 and 1.
  Default 256 starts a seed, the best 12 refined.
- Three outcomes. **fits**: verified s >= 0 and the spread check passes. **impossible**: proved, by one of: a fixed or axis part breaks a
  static rule over its whole travel; a part's inscribed ball is larger than the largest ball its region holds; the parts' volume exceeds
  their region's. **no fit found**: neither; the best slack and what binds it are given, and it is not a proof.
- Where nothing fits, each part is left out in turn. The part whose removal buys the most millimetres is what is in the way.

## 5. The run file

- `bodyplan/placements/pl.<12 hex>.json`, schema `placement-run/1`, tracked, sorted keys, no timestamp and no wall time.
- The key hashes: the content's tenants, their placement rules, the policy's shell and clearance, the envelope ledger's
  `inputs_sha256_12`, the reserved spine registry, the cage wall file, the search settings and a solver version typed in the code.
- Holds: the outcome, slack, both seeds' slacks, every pose, every rule's margin and the binding pair, the spread check, what is not placed.
- `fy bodyplan place` runs only keys that have no file. `fy bodyplan place --board` writes `bodyplan/derived/level1.json`
  (`bodyplan-level1/1`) and `bodyplan/PLACEMENT.md` from the committed runs and says which contents have none.
- **No test rebuilds a placement.** Tests use small synthetic segments and check committed files for shape and currency only.
- Code lives in `tools/placement/`, because `tools/bodyplan` may not import the envelope or read a cache (CONVENTIONS section 2).

## 6. Gates, fixed before any result

- **P1 synthetic.** Four made-up cases: (a) one cylinder in a tube, exact slack known, reached within 0.5 mm; (b) three cylinders that must
  stack, exact slack known, within 1.0 mm; (c) a part too big for its region reads `impossible`; (d) two parts that each fit alone and
  cannot together, with no proof available, reads `no fit found` with the exact shortfall within 1.0 mm.
- **P2 oracle.** The search's own slack and the verified slack agree within 1.0 mm (half a voxel) on every committed run.
- **P3 shank.** Record 0016's four-kit pose is re-scored on today's envelope with these rules. The search must do at least as well,
  less 0.25 mm. The record says 5.48 mm of skin, so a fit is expected; anything else is a finding.
- **P4 hip.** Record 0010's placement is re-scored in the same way in the pelvis. The search must do at least as well, less 0.25 mm.
- **P5 seeds.** The two seeds' slacks are within 1.0 mm, or the content is marked "not converged" with both numbers.
- **P6 keys.** The same inputs give the same bytes. Changing a shape, a rule or an envelope hash gives a new key.
- **P7 cage.** The wall used here gives the inside-cage volume of `cage_cover.json` (cavity plus frame) within 1 %.

A missed gate is reported with its number. No rule, shape or tolerance is changed after a result to pass one.

## 7. Order

1. The cage wall as a table (`analysis/cage_wall.py`, `data/skeleton/cage_wall.json`), so runs need no skeleton download.
2. `rm.v1-placement-one-segment`: the shank, whose answer record 0016 already gives, then P4 in the pelvis.
3. `rm.v1-placement-trunk`: every distinct content of the thorax, abdomen and pelvis, ranked by slack.
4. `rm.v1-placement-full-body`: the remaining segments' contents, and all 288 body plans ranked.

## Out of scope

Changing `policy.yaml`, `allowances.yaml`, `zones.yaml`, a split, a fit-out, the model or the sheet; choosing an architecture; joint sweeps;
`tools/testkit`, `tools/state` and the controller. If nothing fits, the memo says what is in the way, by how much, and which levers exist.
