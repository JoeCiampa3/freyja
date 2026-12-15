---
id: dg-007-spine-column-r3
title: Third round on the spine column - posterior springs to share the bend, a two-bearing twist shaft inside the block, and the vertebra design inputs the 3D model needs
placement: cloud
daedalus_model: fable
athena_model: sonnet         # Joe's model plan (2026-12-08): Athena on Sonnet; never Daedalus's model
budget:
  p1_minutes: 60             # [design]
  p2p3_minutes: 360          # [design] as round 2; scripts and geometry, no sim or envelope runs
  usage_share: 0.15          # [design]
  rounds: 3
---

# dg-007-spine-column-r3: the spine column, round 3

Written 2026-12-15 by the round 2 thread ("Rework the spine column design, round 2") from round 2's result
(memo 121, PR 130) and Joe's answers to it on 2026-12-14/15 in that thread. Joe approved it with edits on 2026-12-15 (overlay toggle, any stock
supplier, derive the twist axis and fit the bearings rather than posit them). His standing rule of 2026-12-09 applies: Daedalus runs on his own, answers J1 himself with the reasoning recorded, puts no card to Joe mid-run, and Joe reviews only the final
product. Where this text is wrong about what Joe wants, that is a finding for his review, not a licence. Daedalus on Fable plans and writes
the product; Opus subagents do the bulk scripting, sourcing and geometry; Athena referees on Sonnet.

## Objective

**Where round 2 left it.** No column passed every gate as written (memo 121). Steel crowns and urethane discs are out under preload. The
lead is a fixed pivot per level: a milled aluminium dome (sphere radius 12 mm) in a milled POM cup, on a short 16 x 13 mm aluminium tube
through each printed vertebra with an aluminium end plate at each end, front levers at 0.57 of the back. It has zero dead band at reversal,
0.5 deg of nod, 0.86 kg and a 13 mm centre passage for the wiring sheaf. Its open holes:

1. **Nothing shares the bend between levels.** One cable pair drives nine pivots. The ring meant to set each level's stiffness does not fit
   (C39: -0.2 to 0.1 mm of room at the junction). Without it levels fall onto their stops one by one. With a working ring the worst loaded
   case (lean 60 deg, hanging) still puts 5.4 deg of the 38 deg bend into L4 to S1 that a human carries higher, shifting the chest about
   16 mm. Joe: that 5.4 deg is the FALLBACK; try to fix it first.
2. **The pivot seat breaks the real bone outline** at 7 of 9 levels on the bend axis; 0.8 to 2.5 mm forward it fits 8 of 9 (C39).
3. **Twist.** No bought U-joint fits the canal and carries the torque. Round 2's provisional single joint at T9/10 gives only 7.1 deg each
   way and kinks the cables. Joe wants FULL human twist range now, so no later version has to redesign the spine.
4. **First-cut detail fails:** 3 mm end plates (4.4 mm needed), tube-mouth bearing on the print, stop pads 2 times over.
5. **Sources.** Every round 2 source was a fetch summary.

**This goal** closes those holes for the lead column and produces the design inputs the 3D vertebra model needs. It does not reopen the
families round 2 ruled out.

**A. Posterior springs that share the bend (Joe likes this; it is the main job).**
- Per-level springs on the posterior elements, like the ligaments: one between neighbouring spinous processes for forward and back bend
  (40 to 50 mm of lever), one each side between transverse processes for side bend (about 30 mm). Preloaded so each works both ways.
  Compare against any better placement found, including front placement where it fits.
- Size rate, preload, travel and solid height per level and axis from the share target (in-vivo share of each axis), so the column bends
  like a curve through mid-range, not stop by stop. Round 2's hand figures for scale only: junction about 500 N/mm over 1.5 mm (disc-spring
  stacks), lumbar 90 to 270 N/mm over up to 10 mm (die springs).
- Prefer stock parts Joe can order singly, from any stock supplier (Misumi, McMaster-Carr, a maker's distributor and so on): die springs,
  disc springs, spring cartridges. Name supplier part numbers and sourced ratings.
- Score what the springs cost: added squeeze (their preload adds to the column's), effect on G2 (no lost motion), nod, walking wobble and
  damping, fatigue life at walking cycles, fit inside the outline and under the skin (the spinous row is visible), and service.
- Re-run m1 and m2 in record 0049's holds and report the whole-column shape error the same way memo 121's thread did: per-level error, the
  lower-versus-upper redistribution in degrees, and the chest shift in mm. The 5.4 deg / 16 mm case is the reference to beat.
- Build the spring-effect model so a person can use it: the column solver with springs as parameters, and a standalone HTML page in the
  package with sliders (rates, preloads, positions, pose and load) that shows the column's side view and the per-level angles. It has a
  toggle that overlays the human spine's motion for the same pose and total bend (in-vivo per-level shares, sourced), so the discrepancy
  is visible level by level (Joe, 2026-12-15). It must not touch `tools/` or the app.

**B. The twist joint inside the block, built for full range.**
- Lead (Joe, 2026-12-15): a hollow shaft fixed to the lower piece (the vertebra carrying the bend-tendon anchors) running up into the rigid
  block, which becomes its housing, with **two stock deep-groove bearings** spaced along it (stock items from any supplier, orderable
  singly; Misumi is Joe's usual source for bearings; no specialty bearings). The bearings turn the bending moment into a radial couple (force about moment / spacing). The shaft bore carries the wiring.
  It sits above the cable anchors, so it carries no cable squeeze: only the upper body's weight and its bending and twist moments.
- Alternative: a thin-section four-point-contact ring around body and canal (INA CSXA020 / CSXA025 class) from the round 2 thread's
  first-cut fit. No crossed rollers (Joe).
- **Find the twist axis first.** Derive where the joint's axis should run, its position and direction in the body, from in-vivo data on
  the thoracic and thoracolumbar axis of axial rotation (sourced) and the fitted skeleton, and say how sure that is. It is not obvious from
  the bones, and its direction decides how hard the upper bearing is to fit inside the body.
- **Do not assume bearing sizes; fit them.** Size the bearings from the loads, then place shaft, bearings and housing on that axis in the
  fitted skeleton and the body mesh (`cad/workbench/mesh/freyja-body-v3-workbench.obj`), and report the clearances. Joe's visibility test:
  a bearing larger than the vertebral body is acceptable if it stays inside the envelope of the spinous processes as seen under the skin,
  because those are what show. Produce views (images) of the fit in the body for Joe to judge.
- The joint level is a parameter: T7/8, T8/9 or T9/10. Score each.
- Range: full in-vivo thorax-to-pelvis twist each way, sourced (round 2's figure: about 33 deg each way T1 to S1, of which T9 to S1 is
  14.8 deg). State how much the joint must take given the column's own twist and T1 to T9 rigid. No cap at 7 deg (Joe).
- Loads at the joint level from record 0049 (`spine_articulation.json` `tj_*` rows are T12/L1, an upper bound: 101 N m flexion, 55 to 65
  side, 17 twist), with the 1.5 factor on bends. Compute the real values at the chosen level.
- Logistics to solve and score: bearing sizes, spacing and housing inside the block and cage room (Harmonia's zones next to the spine);
  rib 9 (its head sits at the T8/9 disc and its front joins the cage, so it crosses a T8/9 joint and must flex or be jointed, like rib 10);
  the spinous process of the vertebra above, which hangs behind the one below (clearance over the full range); the facets at that level;
  the visible jog in the spinous row at full range; where the drive input sits (Harmonia places it; say where it must connect) and its
  torque; how the column levels below are kept from twisting undriven (round 2: open junction facets allow up to 6.6 deg under 16.9 N m).

**C. The lead column's detail, to model-ready first cuts.**
- Move the pivot seat to fit the real outline; rerun the lever layout keeping front/back 0.57 (or say why not).
- POM cup: sourced long-term pressure, creep and wear limits for POM (and a lined or PTFE-filled alternative) against 9.6 MPa standing and
  14.0 MPa peak. If POM fails, name what passes and can still be made in house.
- End plates, tube-mouth bushes and stop pads (stop faces with a replaceable urethane or UHMW/PTFE pad, also for later forged CF
  vertebrae; Joe asked how forged CF wears against itself: source it).
- The tolerance each custom part needs, against the DMC2's capability under decisions/0022 (what Joe must qualify first).
- Cable routing: tubes, flares and bend radii through the moved levers, and the sheaf passage at a bend radius that passes every level
  (round 2: a 12 mm sheaf fails four levels at a 96 mm bend radius).
- A first BOM for the whole column (custom parts by process, bought parts with sourced part numbers and prices where listed).

**D. Spine range of motion, as hard numbers.** One sourced table of in-vivo range per axis per level and per zone (neck out of scope),
voluntary and in walking, with the V1 target beside each and what T1 to T9 rigid gives up. Joe wants these to become requirement and
characterization records later; this goal writes the table only, no records.

**E. Plan, not build, the first physical test.** Joe judged a bench rig premature until the vertebra design exists. Write the plan as a
sequence: one joint as proof of concept, then a three-level rig, with what each settles, the parts, and what must be designed or qualified
first. No dates.

**The final product.**
- `package/spine-design-spec.md`: supersedes round 2's spec; the only source the Hephaestus 3D-model brief needs. Every value cites a claim
  or is marked open.
- `package/comparison.md`: spring options and twist options against the scorer.
- `package/spring-model.html` and its script: the slider model from part A, with the human-spine overlay.
- `package/twist-fit/`: the twist axis derivation and the views of shaft and bearings in the skeleton and body mesh.
- `package/rom-table.md` (part D), `package/bom.md` (part C), `package/test-plan.md` (part E).
- `report.md`, `docs/memos/memoN-spine-column-r3.md` (memo number from the coordinator), and a PR against main.

## Scorer

**Hard gates.** Pass or fail, never traded against the vector.

- **G1, in house.** Every custom part has a route on Joe's equipment (adr-0021), with the qualification it waits on named. Bought
  catalogue parts are fine, and Joe prefers stock items orderable singly (Misumi).
- **G2, no lost motion (reworded, Joe 2026-12-14).** No dead band at a load reversal within the reversal bound. A tendon may go slack at a
  peak if it costs stiffness, not position; report the first-slack moments and the stiffness while slack. Use the signed gait bound from
  memo 123 (`sim/benchmarks/spine_gait_signed.json`) if it is on main; otherwise the unsigned p95 as round 2 did, and say so.
- **G3, no bonded or sealed per-level assembly.** Glue only on the grease side of a loose cover.
- **G4, fit.** Inside the fitted vertebra outlines on the real outline (not diameters), the body, and under the skin over the spinous row.
- **G5, strength.** Cables at least 4 on breaking load `[design]`; print within its sourced long-term strength at standing squeeze and
  short-term / 1.5 at peak `[design]`; every contact, spring and bearing within its sourced rating, springs within their fatigue rating at
  walking cycles.

**The vector**, never collapsed, in Joe's order: movement (m1 per-level share error and the whole-column redistribution and chest shift;
m2 kinks; m3 twist distribution, range and the visible jog; m4 range per axis against part D's table; m5 nod, dead band, wobble), function
(f1 squeeze and print margins, f2 damping, f3 margins), build (b1 processes and tolerances, b2 qualifications, b3 prices), service (v1 to
v4), wiring (w1 to w4), mass and parts.

## Promising

A spring set is promising when, with the lead column, it passes G1 to G5 and makes every level's unloaded share within plus or minus 25 %
of its in-vivo share, keeps the loaded redistribution in record 0049's holds below memo 121's 5.4 deg and 16 mm, and keeps nod within
3.0 deg governing and 1.0 deg at walking p95 `[design]`, all as magnitudes (no credit for sign cancellation, round 2 lesson).

A twist joint is promising when it passes G1 to G5 at full range, fits with rib 9 and the spinous row handled, and needs only stock bearings.

## Disproven and the fallback

- If no spring set fits and works, the fallback is memo 121's shape (5.4 deg worst redistribution) with stops setting the limits; say so
  and name the lever that would rescue the springs.
- If no two-bearing shaft fits at any level, report the thin-section alternative and what the shaft would need from Harmonia's space.
- Never pull a lever. Add new levers to `docs/levers.md` with number and source.

## Frozen

`docs/agents/frozen.md`, round 2's frozen list (dg-006 ticket), and Joe's answers to memo 121:

- The lead joint family is round 2's fixed pivot (dome in cup on short aluminium tubes). Not final, but this round does not reopen crowns
  or discs.
- G2 is "no lost motion at reversal" (above).
- Walking: the bottom three levels free. No 7 deg cap on trunk twist.
- A second IMU on L1.
- Twist: one joint inside the rigid block, above the bend-tendon anchors, built for full range. The block may split at that joint (Joe's
  own proposal); everything else about T1 to T9 rigid stands.
- No crossed rollers. Stock bearings preferred over specialty ones.
- Printed vertebrae in V1, with metal inserts where the squeeze or a bearing needs them. Forged CF is a later version.
- Actuator selection and placement are Harmonia's.

**Options only, never decisions:** strap flexion stops; Joe's modular input-shaft idea; the skinned-body viewer (a separate code thread if
Joe starts it; not this goal).

## Negotiable

Cost each crossing: spring type, placement and count; the pivot seat position and lever layout; the twist joint level and bearing
arrangement; stop design; print material; departures from the fitted vertebra shapes (cost: visible difference under the skin); the sheaf
diameter.

## Inputs

Pin by commit: main after PR 130 (round 2) and PR 132 (memo 123, the signed gait bound) merge. If either is still open, use its head
and say so.

- Round 2: `experiments/dg-006-spine-column-r2/` (report, spec, comparison, claims, data, scripts, tests, ideas), memo 121, and the round 2
  thread's answers to Joe (summarised above; the thread is "Rework the spine column design, round 2").
- Round 1: `experiments/dg-005-spine-column/`, memo 118.
- Loads: records 0049 and 0050, `sim/benchmarks/spine_articulation.json`, `spine_gait.json`, and `spine_gait_signed.json` (memo 123) if
  merged.
- Skeleton: `data/skeleton/` as committed. Regenerate meshes with round 2's route (`experiments/dg-006-spine-column-r2/package/scripts/
  levels.py` falls back to `cad/workbench/mesh/...`); never use the stale copies in `/mnt/project-files/skeleton/`.
- Harmonia: `bodyplan/` zones beside the spine inside the cage, for the twist bearing housing (read only).
- Workshop: decisions 0021, 0022, 0024; `/mnt/project-files/spine-design/round2/joe-review-of-round-1.md` section 4 (shop list).
- **Literature: primary sources.** Before dispatch, a job on Joe's PC (`pc-prompt-literature-tables.md` in this folder) extracts the
  tables this goal needs from `data/literature` into `data/literature-extracts/spine-r3/` on branch `claude/spine-r3-literature` (fetch it
  by name; read those files as primary sources with their page references). It covers: Pearcy 1984 per-level
  lumbar split (scan: render pages), Fujimori 2012/2014, Fujii 2007, Crosbie 1997, White & Panjabi tables 2-1 to 2-4. Maker data
  (Misumi springs and bearings, INA thin-section, POM and urethane data sheets) is fetched as PDFs and text-extracted where the proxy
  allows. A fetch-tool summary counts only as `fetch-summary` and must be marked so.

## Out of scope

Round 2's list (actuator selection and placement, the neck, the ribcage beyond the block interface except rib 9's crossing, fall design,
controllers, any change to the sim, sheet, model, `tools/` or `analysis/`, accepted records, Harmonia files, building the 3D model or CAD),
plus: building any physical part; writing requirement or characterization records; the skinned-body viewer. Ideas outside the goal go in
`ideas.md`.
