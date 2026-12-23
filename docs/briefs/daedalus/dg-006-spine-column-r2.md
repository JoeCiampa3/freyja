---
id: dg-006-spine-column-r2
title: Second round on the spine column, against Joe's review of round 1, so Hephaestus can build the 3D spine model from one complete spec
placement: cloud
daedalus_model: fable
athena_model: sonnet         # Joe's model plan (2026-12-08): Athena on Sonnet; never Daedalus's model
budget:
  p1_minutes: 60             # [design]
  p2p3_minutes: 360          # [design] paper and scripts plus one mesh regeneration; no sim or envelope runs
  usage_share: 0.15          # [design] as round 1
  rounds: 3
---

# dg-006-spine-column-r2: the spine column, round 2

The spine review thread (Claude, Opus) wrote this ticket on 2026-12-14 at Joe's request, from `docs/briefs/daedalus/TEMPLATE.md`, after Joe
reviewed round 1. Joe asked for the run to start without his line-by-line OK on this text. His standing rule of 2026-12-09 applies:

- Daedalus runs on his own and answers J1 himself, with the reasoning recorded.
- Daedalus puts no card to Joe mid-run.
- Joe reviews only the final product.

Where this text is wrong about what Joe wants, that is a finding for his review, not a licence. Daedalus runs on Fable, plans and writes the
product, while Opus subagents do the bulk scripting, sourcing and geometry (Joe's choice, 2026-12-14). Athena referees on Sonnet.

## Objective

**Round 1.** Round 1 (dg-005-spine-column, memo 118, merged to main as PR 122) audited the spine design doc and wrote a spec for the 3D model.
Its lead column has:

- printed vertebrae with a hardened steel crown rolling on a flat plate at each level;
- six drive tendons and a looped spring cable;
- strap flexion stops;
- twist at the junction only, through a two-U-joint shaft in the canal.

**Joe's review.** Joe reviewed it on 2026-12-14 and approved none of memo 118's five decisions. His review is in the input
`joe-review-of-round-1.md`; read it first. It adds requirements round 1 never had:

- every custom part is built in house;
- the bend tendons are preloaded, with no lost motion when the load reverses;
- no bonded or sealed per-level assemblies;
- a permanent wiring sheaf through the spine, or the volume cost of routing it elsewhere;
- shock damping;
- humanlike movement first in the twist choice.

He judged that neither the crown column nor the disc column is ready for Hephaestus.

**This goal** compares the column candidates again against the full set of requirements. Its product is one standalone spec that supersedes
round 1's, complete enough that a Hephaestus brief can take it as its source for the 3D spine model. Joe said his own points are "far from
holistic": examine anything else pertinent, and say what you added and why.

**A. Carry over and recheck.**

- Treat round 1's 31 claims (`experiments/dg-005-spine-column/package/claims.md`) as inputs. Reuse what holds, and rerun a script wherever a
  new requirement changes its number. Name every round 1 claim this round overturns.
- Athena weakened five claims (C6, C7, C21, C23, C24) for unsourced inputs or stale meshes. Resolve them where a source or the regenerated
  meshes allow.
- The numbers in `joe-review-of-round-1.md` were computed in a thread without a referee. Recompute any you use.

**B. The joint at each level.** Score at least these three families. Each gets bend tendons preloaded against each other, and front-to-back
lever ratios matched wherever the joint allows.

1. **D, cast urethane disc with a centre passage for the sheaf.**
   - Start from round 1's share-matched hard set (`K1.share_matched_set`, spec section 3.4).
   - Vary hardness, plan shape, thickness, pocket and pre-compression.
   - Variants that limit squash are welcome, such as a rigid core that bottoms out under high squeeze.
2. **K, round 1's crown on a flat plate (K2b), in 17-4 PH.**
   - Contain the grease in a way that meets the serviceability rule.
   - Move the insert about 2 mm forward, out of the canal.
   - Handle the lever ratio, which changes with pose.
   - Give the full in-house route, including the heat treatment.
3. **B, a bought spherical plain bearing with a bore at each level.**
   - This revives the design doc's route 1, discrete ball joints. A bored bearing passes the sheaf on the axis and gives a fixed pivot with no
     nod.
   - Add an elastic element, for example a cast urethane ring, to set each level's share and add damping.
   - The review thread added this family. Joe has not seen it, so say plainly if it should not lead.
4. **Anything better you find**, except crossed-cylinder rollers (Joe ruled them out).

The number that decides D: the disc column's nod under record 0049's governing load with the shafts held and the bend tendons preloaded
against each other. In an antagonistic pair the front tendon unloads as the back one loads. The change in squeeze for a given moment may
therefore be much smaller than in round 1's one-sided case, which gave 7.3 to 7.8 deg. Compute it; do not assume either answer.

**C. The twist mechanism.** Humanlike movement comes first (Joe). Compare these options; each check below applies to every one of them.

1. **Round 1's U-joint shaft.** Two Cardan joints and a slider in the canal, from the block to T12. Check:
   - the combined angle on each joint under full forward plus full side bend (about 4.3 deg);
   - the rated torque at that angle from a real catalogue curve, because Joe asked whether load capacity depends on pose;
   - the backlash, which was unsourced in round 1;
   - the slider travel and the clearance to the canal wall;
   - the canal against the sheaf;
   - how the shaft detaches.
2. **A single twist joint.** A driven revolute about the column's axis at one level, which must still let that level bend. T9/10 is the
   baseline; also try T10/11 to T12/L1. Work out:
   - its bearing;
   - its height stack;
   - its stops;
   - how the tendons and the sheaf pass it;
   - how it detaches.
3. **Spiral (helical) tendons that twist every level together.** These were in round 1's negotiable list and were never carried. Score them
   if P1 finds them worth it.

For each option, report:

- the per-level twist against the in-vivo distribution, using round 1 spec section 2 and the design doc:
  - T9/10 2.7, T10/11 2.6, T11/12 1.3 and T12/L1 0.5 deg each way (Fujimori 2012);
  - the lumbar: 4 to 12 deg each way in total in vivo, where round 1 built 1.0 deg of facet clearance per level;
- the largest twist at any one level;
- the rotation rib 10 must absorb, since its front sits on the block through costal cartilage and its back on T10;
- how visible the twist step is under the skin;
- the walking twist gap. Round 1 drives 6.6 deg each way; the gait model's stride peak is 12.7 to 13.9 deg (p95) and 7.5 to 8.0 (median);
- where the twist input sits (block or T12). Placing it is Harmonia's job;
- its serviceability.

**D. Everything else the lead column needs.** Carry over round 1's part B list (tendon pattern, joint per level, preload, stops, drive
geometry, tube mouths and cable type, walking lock, interfaces, rig, still open), and add the following.

1. **Tendons and preload.**
   - Size the antagonistic preload so that no bend tendon goes slack within the reversal bound (item 10).
   - Decide whether the tendons now supply the squeeze and the spring loop goes.
   - Match the lever ratios per level, profile the pulleys, and treat the side pair the same way.
   - Report the standing and peak squeeze.
2. **The print under constant squeeze.**
   - Give the standing and peak stress on the printed vertebrae with the new preload.
   - Find creep data for PETG and design to it; round 1's 25 % sustained-load rule was unsourced.
   - Say whether PETG on Joe's printer is enough. If it is not, say what a stronger material such as PA12-CF would need: printer capability
     and the rm.v1-printing-qualified branch.
3. **Damping.** Find loss factors from a source. Then estimate:
   - (i) the share of a heel-strike or stumble shock that reaches the block;
   - (ii) the trunk's wobble in pitch and roll on the held column: natural frequency and damping ratio, with 29.3 kg above the LSJ, against
     the stride and step frequencies at 1.4 m/s.

   Visible wobble also counts as movement likeness.
4. **The wiring sheaf.**
   - Find the largest continuous passage each candidate gives from the pelvis end into the block.
   - Give the passage's length change and twist over the full range.
   - Check it against the twist mechanism, and leave room for a connector at each segment.
   - Use 12 mm as the reference diameter `[design]`; Joe sets the real size later.
   - For a candidate with no passage in the spine, estimate the conduit volume it moves into the thorax.
5. **Serviceability.**
   - Count the bonded joints; the target is none.
   - Find the worst-placed wear part. Count the parts and cables that must come off to replace it.
   - Say whether one vertebra can be replaced without unstringing the column (slotted tubes, split vertebrae, or similar).
   - Say whether the column needs grease.
   - Write the stringing, preloading and zeroing procedure with Joe's hand tools, including how he measures cable tension in house.
6. **Building in house.**
   - For each custom part: its process on Joe's equipment, the tightest tolerance it needs against what that process holds, and the
     qualification it waits on.
   - For bought parts: an indicative price.
   - Anything that would be outsourced: flag it with a price scale.
7. **Mass and part counts**, including any conduit moved out of the spine.
8. **Stops.**
   - Keep round 1's strap flexion stops and spinous extension stops unless the numbers say otherwise. Joe leaned toward the straps.
   - Recheck their loads with the new preload.
   - Round 1's idea "stops as the shape-setter, on purpose" (its `ideas.md`) may be used to make the loaded curve more humanlike within one
     actuator per axis.
9. **Combined-axis loads** for the lead: record 0049's corner cases, up to 12 % above single-axis.
10. **Load reversal in walking.**
    - `sim/benchmarks/spine_gait.json` holds unsigned per-stride peaks only. Bound the reversal from what is there.
    - If that bound decides the preload, write a prompt for Joe's PC that reruns `sim/scripts/spine_loads.py gait` with signed histories. It
      needs the Camargo data, which is on the PC.
11. **Carry and update from round 1, where the lead changes them:** sensing (IMU on L1), the walking lock and free levels, the first moving
    level as a parameter, tube mouths, and cable type. Synthetic tendons allow smaller pulleys; Harmonia should hear about that, but the
    choice is not made here.
12. **Noise**, qualitatively: stops landing, cables in tubes, contacts, and how to quiet each.

**E. The first rig.** Plan the cheapest one-level rig that settles the lead against its runner-up, built with Joe's tools and bought parts.

- Say what to build and what to measure: nod under preload, lost motion at reversal, damping by free decay or drop, and share stiffness.
- Give pass and fail numbers for each measurement.
- Say what each candidate's rig needs. Joe noted that the crown can't be tested without cutting steel.

**The final product.**

- **`experiments/dg-006-spine-column-r2/package/spine-design-spec.md`**: one standalone spec that supersedes round 1's.
  - It opens with a table of what changed from round 1 and why.
  - It is written plainly, with numbers in tables, and every value cites a claim. Joe asked on 2026-12-09 for summaries and decision asks in
    plain language.
  - A Hephaestus brief must be able to take it as its source with few open questions.
- **`package/comparison.md`**: the candidates against the scoring vector, one table for the joint and one for the twist mechanism, in Joe's
  order of priority.
- **`package/rig-plan.md`**.
- **The charter's `report.md`.**
- **`docs/memos/memo121-spine-column-r2.md`.** Its plain decision summary also re-answers memo 118's five questions in the light of this
  round, so that Joe answers one list.
- **A pull request against main** for Joe's review. As with dg-005, this dispatch overrides the charter's "no `docs/memos/` number, never a
  PR against main".

## Scorer

**Hard gates.** Each is pass or fail and is never traded against the vector.

- **G1, in house.** Every custom part has a route on Joe's equipment (adr-0021; the shop list in `joe-review-of-round-1.md` section 4), with
  the qualification it waits on named. No custom part is outsourced. Bought catalogue parts are fine (adr-0021 D2).
- **G2, no lost motion.** No bend tendon goes slack within the reversal bound (D10), in forward and back bend or in side bend.
- **G3, no bonded or sealed per-level assembly.** Glue is allowed only on the grease side of a loose cover (Joe).
- **G4, fit.** The column fits inside the fitted vertebra outlines (memo 115's column) and the body.
- **G5, strength.** Every cable has at least 4 on its breaking load `[design]` (round 1 ran 4.1 to 5.4). The print stays within its sourced
  long-term strength at standing squeeze and within its short-term strength divided by 1.5 at peak `[design]`. Every contact stays within its
  material's limit. Every U-joint or bearing stays within its rating at its operating angle.

**The vector.** Never collapse it into a single number. Report it in Joe's order of priority, movement first.

1. **Movement likeness.**
   - (m1) Each level's share error per axis, unloaded and in record 0049's holds. Round 1's loaded worst was 4.7 deg.
   - (m2) The largest jump between neighbouring levels' angles, against the in-vivo jump (kinks).
   - (m3) The twist distribution, the largest twist at one level, and rib 10's rotation.
   - (m4) The total range per axis against in vivo.
   - (m5) Visible motion the drives do not command: nod at the governing and at the walking p95 load, dead band at reversal, and trunk wobble
     in walking.
2. **Function.**
   - (f1) Squeeze, standing and peak, with print stress and creep margin.
   - (f2) Damping: loss factor, the share of a shock that reaches the block, and the wobble damping ratio.
   - (f3) Margins on cables, contacts, stops, and U-joints or bearings.
3. **Build.**
   - (b1) Custom parts by process, and the tightest tolerance each needs against the process's capability.
   - (b2) The qualifications the build waits on.
   - (b3) The price scale of the bought parts.
4. **Service.**
   - (v1) Bonded joints.
   - (v2) Parts and cables off for the worst replacement.
   - (v3) Grease.
   - (v4) Time to restring and preload, as a class.
5. **Wiring.**
   - (w1) The passage size.
   - (w2) Its length change.
   - (w3) Its conflict with the twist mechanism.
   - (w4) The volume moved out of the spine.
6. **Mass and parts.** Mass, part count and distinct-part count.

## Promising

A whole-column candidate is promising when it meets all of these. A candidate is a joint family, a twist mechanism, a tendon layout, a preload
and a set of stops.

- It passes G1 to G5.
- Its nod at the governing load with the shafts held is at most 3.0 deg `[design]`. That is round 1's working margin; Joe has not set a
  number.
- Its nod at the walking p95 load is at most 1.0 deg `[design]`.
- Each level's unloaded share of each axis is within ±25 % of its in-vivo share (round 1's test).
- Every cable stays at or above its maker's minimum bend radius at full range, with flares that fit inside the vertebra.

The twist mechanism has no numeric bar. Rank the options with movement likeness first, and recommend one.

## Disproven

A candidate is disproven in any of these cases:

- **A custom part it needs has no in-house route.** The report then says what outsourcing that part would take, for Joe to judge.
- **No preload removes lost motion** without breaking G5 through print stress or creep.
- **It cannot fit the twist mechanism and a passage of the reference size** without a bonded assembly, and has no costed conduit
  alternative.

If every candidate fails, that is the headline. Then:

- name the least-bad route;
- name which lever in `docs/levers.md`, or which frozen item, would rescue it, for example a second bend drive;
- never pull a lever. Add any new lever to `docs/levers.md` with its number and source.

## Frozen

`docs/agents/frozen.md`, plus the following.

**Joe's design decisions, as frozen in round 1:**

- The four zones.
- T1 to T9 rigid by default and built as one piece, with every vertebra below it a separate part.
- The first moving level at T7/8, T8/9 or T9/10, kept as a parameter.
- Full spine motion in V1, with an active LSJ in walking and the rest sealed by hand. There is no lock mechanism.
- One actuator per axis, with hard stops on the vertebrae.
- The spinous processes serve as extension stops and as visible anatomy.
- Ribs 1 to 7 and the sternum form the heavy ring, with nothing mounted on ribs 8 to 12.
- Printed vertebrae in V1.
- Actuator selection and placement are not decided here.
- The fitted skeleton as committed.

**Joe's rulings of 2026-12-14** (`joe-review-of-round-1.md` section 1):

- Every custom part is built in house.
- The bend tendons are preloaded.
- No bonded or sealed per-level assembly. Glue only on the grease side of a loose cover.
- Humanlike movement comes first in the twist choice.
- No crossed rollers.
- 17-4 PH is an acceptable steel.

**Neither memo 118 nor round 1 decided anything.** Round 1's recommendations are inputs, not decisions.

**Options only, never decisions:**

- Joe's modular input-shaft idea.
- The strap flexion stops (Joe leans yes).
- Conduits in the thorax or on the front of the spine.

## Negotiable

Cost each crossing in the report.

- The joint family: D, K, B, or another that is not a crossed roller.
- Disc material, hardness and shape, and hybrids.
- Tendon count, layout and material, and whether the spring loop stays.
- The preload level, within the gates.
- The twist mechanism and its level.
- The first moving level.
- The stop design.
- How many levels stay free in walking.
- The print material. PETG is what Joe prints today; cost anything else in printer and qualification.
- Departures from the fitted vertebra shapes. The cost is the visible difference under the skin, using memo 115's spinous-tip depths.
- The sheaf's reference diameter.

## Inputs

Pin all geometry and data by commit: main at 63f36a1 or later. Record the commit in `status.json`. Do not use copies in the project files
where a committed version exists (round 1 lesson, C27).

- **Joe's review.** `/mnt/project-files/spine-design/round2/joe-review-of-round-1.md`, copied into
  `experiments/dg-006-spine-column-r2/inputs/` in the first commit. Read it first.
- **Round 1, on main.**
  - `experiments/dg-005-spine-column/`: `report.md`, `ideas.md`, `package/spine-design-spec.md`, `package/claims.md`, `package/data/`
    (including `tables.md` and `candidates.json`), `package/scripts/` (`levels.py`, `audit.py`, `candidates.py`, `spinelib.py`) and `tests/`.
  - `docs/memos/memo118-spine-column-review.md`.
  - The round 1 ticket, `docs/briefs/daedalus/dg-005-spine-column.md`.
- **The design doc.**
  - `experiments/dg-005-spine-column/inputs/spine-design-doc.md`. It is the same file as
    `/mnt/project-files/spine-design/spine-design-doc-2026-12-13.md`, sha256 ff79be5f529a.
  - The live Claude Doc, read-only: https://claude.ai/artifact/LMMP1dAjhyY7pyyzaEAcQD.
- **Loads.**
  - `decisions/0049-spine-load-basis.md` (accepted) and `decisions/0050-design-walk-1p4.md` (accepted: 1.4 m/s is the only sizing walk).
  - Memos 117, 117b, 117c and 117d.
  - `sim/benchmarks/spine_articulation.json` and `spine_gait.json`.
  - Mass above the LSJ: 29.3 kg.
- **Skeleton.**
  - `data/skeleton/spine_column.json`, `torso_fit.json`, `ribcage_fit.json`, and memos 108, 112, 112b, 112c and 115.
  - The mesh copies in `/mnt/project-files/skeleton/` are stale below L1, by up to 19.1 mm at L5 (C27). Regenerate the lumbar meshes with
    `analysis/torso_skeleton_fit.py`:
    - `--source`: the BodyParts3D v3.0 STLs. Get them with a sparse clone (`git clone --filter=blob:none --no-checkout` of
      github.com/Kevin-Mattheus-Moerman/BodyParts3D, then check out the STL paths the script reads). `gh api` is refused for that repo.
    - `--pelvis-source`: `/mnt/project-files/skeleton/source/vh_f_pelvis_NIH3D.stl`.
    - The body mesh `cad/workbench/mesh/freyja-body-v3-workbench.obj` is tracked.
  - Check that the regenerated `torso_fit.json` matches the committed one, and do not commit the regenerated file. If regeneration fails,
    shift the copies onto the committed level centres in `spine_column.json` and report the residual.
  - T10 to T12 come from the memo 108 ribcage meshes (`/mnt/project-files/ribcage/`). Round 1 found the copies matched the committed fit
    above L2 (C27). Check them against `spine_column.json` the same way.
- **Workshop.** `decisions/0021-process-plan.md`, `0022-dmc2-qualification-protocol.md` and `0024-provisional-design-rules.md`.
- **Levers.** `docs/levers.md`.
- **Rules.** `CLAUDE.md`, `CONVENTIONS.md` and `docs/OVERVIEW.md`.
- **Literature.**
  - Joe's PDFs are on his PC, not in the cloud.
  - Read primary sources in full: maker data sheets and papers, downloaded and text-extracted where possible. Do not rely on a fetch tool's
    summary; round 1 left three inputs unsourced that way.
  - Inputs that are still unsourced stay marked `unsourced`: the Pearcy 1984 forward and back split per lumbar level, the U-joint backlash
    and catalogue rows, the print's long-term strength, and the 4 mm cable's breaking load.
  - Prior art is listed in the design doc. Add anything better.

## Out of scope

Round 1's list:

- actuator selection, sizing and placement (say where each input sits; Harmonia places);
- the neck;
- the ribcage beyond the block's interface;
- fall design;
- controllers;
- any change to the sim, the sheet, the model, `tools/` or `analysis/`;
- any edit to an accepted record;
- Harmonia files;
- building the 3D model or any Fusion CAD.

Also out of scope for this round:

- crossed-cylinder rollers;
- the sheaf's electrical content (only its passage is in scope);
- running sims (a PC prompt for the signed gait rerun is in scope; running it is not).

Ideas outside the goal go in `ideas.md`.
