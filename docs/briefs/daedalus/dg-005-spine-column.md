---
id: dg-005-spine-column
title: Pick holes in the cable-strung spine concept and fill its gaps, so Hephaestus can build the 3D spine model from a complete spec
placement: cloud
daedalus_model: fable
athena_model: sonnet         # Joe's model plan (2026-12-08): Athena on Sonnet; never Daedalus's model
budget:
  p1_minutes: 60             # [design]
  p2p3_minutes: 360          # [design] a paper-and-script goal, no sim or envelope runs
  usage_share: 0.15          # [design] Joe budgets Daedalus at about 2 to 3 runs a week
  rounds: 3
---

# dg-005-spine-column: review and complete the spine column concept

Written by the spine design thread (Claude, Opus) on 2026-12-13 at Joe's request, from `docs/briefs/daedalus/TEMPLATE.md`. Joe's standing
rule of 2026-12-09 applies: Daedalus runs on his own, answers J1 himself with the reasoning recorded, puts no card to Joe mid-run, and Joe
reviews only the final product. Joe did not approve this text line by line. Where it is wrong about what he wants, that is a finding for his
review, not a licence.

## Objective

Joe and Claude worked out a spine concept in a discussion thread (2026-12-11 to 2026-12-13). It is recorded in the design doc pinned under
Inputs. The next step is a builder brief (Hephaestus) for a 3D model of the moving column. The model has three jobs: shape the vertebrae so
each hard stop engages where intended, check every cable's bend at every tube exit, and give each cable's length change per pose. Joe wants
to hand that builder a complete spec with few ambiguities or unanswered questions. This goal produces that spec.

**A. Pick holes.** Check every claim and first estimate in the doc's "Design routes" section, and the numbers under it, by first-order
calculation, source or a small script. Mark each one as **holds** (with the number), **wrong** (with the corrected number) or **untested**
(with what would test it). At least these:

1. Squeeze replaces glue. What pre-tension keeps every disc closed (no lift-off at any edge) under record 0049's governing moments, and what
   column compression results?
2. Through-cables put the same moment on every level, so the discs set how the bend is shared. Check this, including friction at the tube
   exits and the effect of gravity and arm loads along the column.
3. Disc edge strain at full range (the doc estimates about 35 % for a 40 mm x 10 mm disc at 10 degrees), and the claim that elastomers loaded
   only in compression have long fatigue lives.
4. Tendon force (about 2.9 kN at a 50 mm lever under 143 N m) and tendon-stretch nod (the doc's 2 to 3 degree first estimate).
5. Cable kink at the tube exits under twist (8 degrees at 30 mm from the centre, 13 degrees at 50 mm, T9/10, 10 mm gap) and the flare rule
   (a bend diameter of 20 to 40 times the cable diameter).
6. The torque shaft as a chain of universal joints carrying about 17 N m, one joint per disc.
7. Splints that seal the column for walking while the bottom two or three levels stay free as the base joint (LSJ).
8. Sensing from three encoders on the drive shafts plus an IMU on the T1 to T9 block.

**B. Fill the gaps.** Give concrete first-cut values per level for the moving column, from the first moving level down to L5/S1. Treat the
first moving level as a parameter (T7/8, T8/9 or T9/10) and show what changes with it. Each value needs its reason, its source or a `[design]`
tag, and what would change it.

1. **Cable pattern.** The count, the angular position and radius of each cable in each vertebra, which cables are passive springs and which
   are actuation tendons, and how they end at the block and at the pelvis. Score at least Joe's examples, which are examples and not a
   decision: 4 (front, back, one on each side), 2 on each side, and 6 (two front, two back, one on each side). Add any better pattern found.
2. **Disc per level.** Plan shape (depth and width), thickness, pocket depth, hardness and material (cast urethane, silicone, natural rubber,
   printed TPU or another). Size the discs so each level's share of each axis's stiffness matches the in-vivo range shares in the doc's
   per-level table, and so the edge strain at full range stays within a stated limit.
3. **Pre-tension and spring rates.** The total pre-tension, the spring rate per cable by position (directional tuning, including back-biased
   pre-tension that carries the standing forward-bend moment), the tuning range, and the column compression that results.
4. **Stops per level and axis.** The angle at which each stop engages and the feature that stops it: front rims or a check cable for
   flexion, spinous processes for extension, facets for twist and side bend. Give the pad material, and say how the fitted human vertebra
   shapes must change to get there.
5. **Actuation geometry.** Tendon lever arms, capstan radii (a stepped pulley where front and back offsets differ), tendon and cable forces
   under record 0049, the torque shaft and its per-joint angles, and the column's input interface as shafts. Do not choose actuators or say
   where they sit.
6. **Tube exits and cable type.** Flare radius and length per cable position from the per-level angles, and the cable material (steel, a
   low-creep synthetic such as Vectran, or another) with creep and bend-fatigue numbers.
7. **Walking lock.** The splint concept, which levels stay free for the LSJ and why (record 0049's walking rows, Crosbie 1997 in the doc),
   and how a splint attaches.
8. **Interfaces.** The block's bottom face as a standard vertebra interface (so the first moving level can move by reprinting the block),
   the pelvis end, and the canal size for wiring.
9. **The dry rig.** What to build first and what to measure, with pass and fail numbers.
10. **Still open.** What can't be decided on paper, each item with a recommended answer and what would settle it.

**The final product** has four parts:

- A complete revision of the design doc as one markdown file, `experiments/dg-005-spine-column/package/spine-design-spec.md`. A Hephaestus
  brief must be able to take it as its source with few open questions. Write it plainly: Joe asked on 2026-12-09 for summaries and decision
  asks in plain language, with the numbers in tables.
- The charter's `report.md`.
- `docs/memos/memo118-spine-column-review.md`.
- A pull request against main for Joe's review. As with dg-003, this dispatch overrides the charter's "no `docs/memos/` number, never a PR
  against main": the PR is Joe's review of the product, and he merges or closes it.

## Scorer

**A.** Each claim is scored holds, wrong or untested, with its governing number and that number's source or script.

**B.** Daedalus proposes a scoring vector for whole-column candidates in P1. A candidate is a cable pattern, a disc set, a pre-tension and a
set of stop angles. The vector has at least these entries, and it is never collapsed into a single weighted number:

- (s1) Each level's stiffness share error against its in-vivo range share, per axis.
- (s2) The margin to disc lift-off at record 0049's governing single-axis moments with the splints off.
- (s3) The largest disc edge strain at full in-vivo range.
- (s4) The largest cable bend at a tube exit against the cable's rated bend radius.
- (s5) The part count and the distinct-part count.
- (s6) The column mass.
- (s7) Whether it fits inside the fitted vertebra outlines (memo 115's column) and the body envelope.

## Promising

A column candidate is promising when it meets all of these:

- Every disc stays closed (no lift-off) at 1.0 times record 0049's governing single-axis moments with the splints off [design].
- Each level's share of each axis's in-vivo range is matched within ±25 % [design].
- Disc edge strain at full in-vivo range stays within the limit Daedalus sources for the chosen elastomer under low-cycle loading.
- Every cable stays at or above its maker's minimum bend radius at full range, with flares that fit inside the vertebra.

## Disproven

A candidate is disproven in either of these cases:

- No pre-tension keeps the discs closed under the governing moments without exceeding the discs' compressive limit or the strength of
  printed-filament vertebrae.
- The cables can't meet their rated bend radius at full range with flares that fit the vertebra.

If the cable-strung concept itself fails, that is the headline finding, and the fallback (discrete ball joints) is then checked to the same
depth.

## Frozen

`docs/agents/frozen.md`. For this goal, also Joe's decisions in the doc's "Decisions so far" table:

- The four zones.
- T1 to T9 rigid by default and built as one piece, with every vertebra below it a separate part.
- The first moving level at T7/8, T8/9 or T9/10. It is a parameter here. If the work forces a choice, that is a finding.
- Full spine motion in V1, with an active LSJ in walking and the rest of the spine sealed by hand. There is no lock mechanism.
- One actuator per axis, with hard stops on the vertebrae.
- The spinous processes as extension stops and visible anatomy.
- Ribs 1 to 7 and the sternum as the heavy ring, with nothing mounted on ribs 8 to 12.
- Printed-filament vertebrae in V1.

Also frozen:

- Actuator selection and placement are not decided here, because they are Harmonia fit-outs. Joe's modular input-shaft idea in the doc is an
  option, not a decision.
- The fitted skeleton (memo 112c's re-anchored fit, memo 115's column) as committed.

## Negotiable

Each crossing is costed in the report.

- The lead build itself. The cable-strung disc column is Joe's current lead, not a commitment. A better route may be argued with numbers, and
  discrete ball joints are the named fallback.
- Cable count, layout and material, and disc material, shape and hardness.
- The flexion stop: front rims or a check cable.
- The twist drive: a torque shaft, spiral tendons, or a single twist joint under the block.
- How many levels stay free for the LSJ in walking.
- Departures from the fitted human vertebra shapes. The cost is the visible difference under the skin: quantify it where possible, using
  memo 115's spinous-tip depths.

## Inputs

- **The design doc, pinned.** `/mnt/project-files/spine-design/spine-design-doc-2026-12-13.md`, copied into
  `experiments/dg-005-spine-column/inputs/spine-design-doc.md` in the first commit. The export drops three figures:
  - the zone sketch;
  - the per-level chart, whose data is the doc's per-level table;
  - the one-level cross-section, which is described by the "One level, drawn" text and its key (1 tube, 2 disc in pockets, 3 front rims as
    the flexion stop, 4 spinous processes as the extension stop, 5 facets as the twist and side-bend stop, 6 canal for wiring, 7 cable end
    with a coil spring and a nut).

  The live doc, read-only, is https://claude.ai/artifact/LMMP1dAjhyY7pyyzaEAcQD.
- **Loads.** `decisions/0049-spine-load-basis.md` (proposed, PR 120, branch `claude/project-thread-nbsigc` until it merges), memos 117 and
  117b, `sim/benchmarks/spine_articulation.json` and `spine_gait.json`. Mass above the LSJ is 29.3 kg. 1.4 m/s is now the top walking speed
  (Joe, 2026-12-13).
- **Fitted skeleton.**
  - Memos 108, 112, 112b, 112c and 115.
  - `data/skeleton/ribcage_fit.json` and `torso_fit.json`.
  - The meshes are gitignored. Copies are in `/mnt/project-files/skeleton/` and `/mnt/project-files/ribcage/`.
  - The BodyParts3D source can be fetched by sparse clone: `git clone --filter=blob:none --no-checkout` of
    github.com/Kevin-Mattheus-Moerman/BodyParts3D, then check out the needed STL paths (`gh api` is refused for that repo).
- **Cage.** Memos 109, 109b and 109c (cage zones, ribs at bone size, 7 mm cover).
- **Rules.** `docs/OVERVIEW.md`, and `CONVENTIONS.md` for source discipline.
- **Literature.** The PDFs are on Joe's PC, not in the cloud. The doc carries the cited numbers and their sources. Prior art is listed in the
  doc (DLR 2016, Ali and Abdullah 2025, Aldebaran WO2013178772A1); add anything better found.

## Out of scope

- Actuator selection, sizing and placement.
- The neck.
- The ribcage beyond the block's interface.
- Fall design (sacrificial bonds and the fall load path).
- Controllers.
- Any change to the sim, the sheet, the model, `tools/` or `analysis/`.
- Any edit to an accepted record.
- Harmonia files.
- Building the 3D model itself, or any Fusion CAD. That is Hephaestus's next brief. First-order scripts and simple geometry checks inside the
  package are welcome.

Ideas outside the goal go in `ideas.md`.
