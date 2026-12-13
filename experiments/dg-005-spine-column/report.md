# dg-005-spine-column: report

Goal: pick holes in the cable-strung spine concept (the design doc of 2026-12-13), fill its gaps, and hand Hephaestus a spec for the 3D
spine model. Ticket `docs/briefs/daedalus/dg-005-spine-column.md`. The spec is `package/spine-design-spec.md`; the claims behind it are
`package/claims.md` (C1 to C31); the plain summary for Joe is `docs/memos/memo118-spine-column-review.md`.

## Decision summary

- **The concept survives, with three changes.** A column of separate vertebrae strung on cables, one drive per axis, hard stops on the
  vertebrae: none of that failed. What changed is what sits between the vertebrae, what the stops are, and what the stops do.
- **Hole 1: the joints do not set the bend's shape under load. The stops and the tendon layout do.** The doc says the same moment reaches
  every level, so the discs share the bend out. Under load the moment at T9/10 is 0.40 of the moment at L5/S1, so no single tendon matches
  it. Holding the model's poses, the worst level sits 4.7 deg from its share (6.2 to 6.4 deg with rubber discs), the junction ends up to
  8.9 deg from its target on an 8.9 deg range, and a level rests on a stop in 13 of 18 mid-range holds (C2, C13).
- **Hole 2: the rubber discs let the trunk nod 7.3 to 7.8 deg under the governing tendon force**, against the doc's 2 to 3 deg, and need
  2.6 kN or more of constant squeeze to stay closed (C1, C29). A hardened steel crown rolling on a flat plate at each level brings the
  nod to 2.0 to 2.4 deg at a 1.2 kN squeeze (C11, C12, C16). The crown is the lead; a matched hard-disc set is kept as the alternative.
- **Hole 3: a front rim is the wrong flexion stop.** It would see up to 8.6 kN across a gap of 0.4 to 0.5 mm at the junction. A strap
  behind the joint carries at most 1.07 kN and adjusts three times finer (C14).
- **Smaller holes.** A universal joint at every disc does not fit (34 mm joint, 27.6 mm pitch; C6). One fixed pulley per axis leaves
  12 deg of lost motion; a profiled pulley and a take-up leave 5.2 deg, more than the nod, and that is not solved (C21). Walking twist
  (a stride peak of 12.7 to 13.9 deg each way at p95 in the model, median 7.5 to 8.0) cannot come from the free lumbar levels, which are
  not driven in twist; the junction's drive gives 6.6 deg each way (C7). Three encoders and one IMU do not give
  the column's shape (C8). The lumbar mesh copies in the project files are up to 19.1 mm behind the committed fit (C27).
- **Referee.** Three rounds on Sonnet. Final: 26 claims upheld, 5 weakened, none refuted. The five reproduce; their inputs are unsourced
  or rest on the stale lumbar meshes.
- **Decisions for Joe** are the five questions at the end. Recommended in one line: build the model with crowns and strap stops, accept
  a load-dependent shape, drive twist at the junction only, free three levels for walking, add an IMU on L1.
- **What would change the conclusion.** Rig A (one level, L4/5): if the crown's measured stiffness is not within 20 % of squeeze times
  radius, or it creeps sideways under 300 N, the lead falls back to the disc set or to ball joints.

## Results, ranked

Scores are the ticket's vector, never collapsed. Each row is a number from `package/data/candidates.json`.

| Score | K2b: crowned rocker (lead) | K1: the doc's disc, matched hard set | K3: ball joints and springs (fallback) |
|---|---|---|---|
| Share of range, unloaded | by construction (C12) | 25 % uniform lever, 18 % tapered | friction 0.59 of the spring moment |
| Worst level error under load | 4.69 deg (tapered behind lamina) | 6.37 deg uniform, 6.15 deg tapered | not solved |
| Nod under the governing tension | 2.01 deg (PA12-CF), 2.36 deg (PETG) | 7.25 to 7.79 deg at 50 mm | not scored |
| Constant squeeze needed | 1200 N `[design]` | 2600 to 3865 N | 1200 N |
| Print bearing stress at rest | 2.7 MPa | about 6.2 MPa (above PETG's 3.4 sustained) | as K2b |
| Parts | 175 of 29 kinds, about 0.85 kg | 166 of 28 kinds | K2b plus 72 |
| Ticket's four tests | pass as written; share fails under load | pass in PA12-CF only; share fails under load | fallback, not needed |

Part A, the doc's eight claims and one extra: two hold (C5 kink and flare numbers; C7 splints, with three free levels), four hold in
part (C1 squeeze replaces glue, C3 edge strain, C4 tendon force and nod, C8 sensing), and three are wrong as written (C2 shared moment,
C6 a joint per disc, C9 "cables add little twist stiffness": they give 108 N m/rad per level at the preload against 17.9 for a soft
disc). The compression-fatigue claim inside C3 is untested: no cycle-life source for rubber in pure compression was found.

Part B, first-cut values per level, are in the spec and `package/data/tables.md`: crown radii 37 to 277 mm; six tendons (two 4 mm 7x19
steel cables each at the back and front, one each side) plus one looped 3 mm spring cable, eight tubes per vertebra; tendon peaks 3100,
3411 and 2011 N with factors 5.4, 4.9, 4.1; one spring of at most 40 N/mm on an equalising pulley; flares at most 8.3 mm long and 0.70 mm
deep; input shafts 349 N m (bend), 101 N m (side), 16.9 N m (twist) at the smallest pulleys the cable allows.

## What failed, and why

- **K2a, a ball in a cup inside a soft ring.** Pivot friction is 0.66 to 2.24 of the ring's restoring moment, so the ring cannot set
  anything (C10).
- **The soft full-footprint disc (60A).** Edge strain 46 to 66 % at the governing load against a 35 % limit, at every level (C1).
- **A front rim as the flexion stop.** 8.6 kN, sub-0.6 mm gaps at the junction (C14).
- **One universal joint per disc.** The joint is longer than four of the pitches (C6).
- **A fixed stepped pulley for the forward-and-back pair.** The contacts roll toward the working tendon, so the idle tendon is 3.1 mm
  tight to 7.1 mm slack over the range (C21).
- **Holding each level within 25 % of its share under load.** Failed for every layout tried: five back-lever layouts, three preloads,
  crowns and discs (C13). This is not an exhaustive search. The mechanism is general: one tension times one lever cannot match a moment
  profile whose ratio runs from 0.40 to 0.80 across the poses.
- **My own first tools.** The first crown rule (radius = travel / range) ignored the tendon levers. The first score (residual over
  capacity) gave every layout the same 4.75 because its worst case used the front tendon. Both were replaced before any claim was
  written. Three P1 hand estimates were wrong by up to 3 times and are corrected in the claims file.

## What looked promising, and the next check

- **The crown (K2b).** Next: Rig A, the spec's section 13. One level, about a day of printing and one hardened crown.
- **Pedicle tendon tubes.** Worst error -5.11 deg but a level on a stop in only 4 of 18 holds against 13. Better in a lean, worse when
  carrying. Next: the model's check 10 and Rig B.
- **A higher preload.** 2400 N brings the worst error to 4.09 deg; it doubles the resting stress on the print. Next: the creep coupon.
- **A bias tension in the idle tendon pair** for the lost motion (about 200 N `[design]`). Next: Rig B.
- **A second IMU on L1.** It splits every angle into a junction part and a lumbar part, which is the split that varies with load.

## Cost of each negotiable item crossed

| Item | What changed | Gains | Gives up |
|---|---|---|---|
| Lead build | Rubber disc to hardened crown on plate | Nod 7.3 to 2.0 deg; preload 2.6 kN to 1.2 kN; stiffness set by geometry | Nine hardened crowns with three radii each, junction ones held to about 0.02 mm; contact stress up to 1752 MPa; a shear keeper (facet pads); no damping from rubber |
| Cable count and layout | Doc's undecided count to 6 tendons + 1 looped spring cable, back tendons tapered 32.0 to 43.4 mm | Factors of 4 or more; the preload from one spring with no drive load | Eight tubes per vertebra; back lever below the doc's 50 mm (tendon force up to 3100 N) |
| Flexion stop | Front rim to strap behind the joint | Stop force 8.6 kN to 1.07 kN; 0.13 to 0.17 deg per 0.1 mm of adjustment against 0.47 to 0.51 | Nine straps with adjusters; a soft part in the stop path |
| Twist drive | Shaft the whole length to junction only | Two joints that fit (68 mm in an 87.6 mm run); 3.6 mm of slide against 20.4 | Driven twist 6.6 deg each way against 12.1; the twist input sits at the block or T12 (a placement question, not decided here); lumbar facets carry 377 to 1050 N |
| Free levels in walking | The doc's two or three to three | 12.6 deg of side bend against the model's 7.8 to 8.9 | 33 deg of forward bend left free; drives must hold while walking |
| Fitted vertebra shapes | Fill between the spinous processes | Extension stops at 0.7 to 3.9 mm gaps | 8.3 to 12.9 mm of fill at the four junction levels, 17.1 to 30.8 mm under the skin where the tips are 7.4 to 12.9 mm under it: the tips do not move, the grooves between them shorten. A geometric estimate; lumbar values unreliable (C27) |

No frozen item was crossed. One is under strain: "one actuator per axis" holds for the forward-and-back pair only with a profiled pulley
and a take-up, and with 5.2 deg of lost motion at a load reversal (question 2).

## Athena's final verdict table

Round 3, commit 0eaedf7, copied unedited from `reviews/review-3.md`.

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun matches data byte for byte: 2600 N, 4054 N, 6.33 mm, 7.25 deg; 2600/421 mm2 = 6.2 MPa against PETG 3.4 MPa, stated. |
| C2 | upheld | 57.7/142.9 = 0.404; 42.6/12.7 = 3.35; friction order checked by hand (exp(-0.105) = 0.90). The moment profile errs against the claim. |
| C3 | upheld | 34.9 % and 69.8 % hand-checked; fatigue correctly left untested. |
| C4 | upheld | 2854 N; 1.95 and 1.64 factors and 5.84, 0.84 deg reproduce from the script. |
| C5 | upheld | 8.0 and 13.3 deg, 25 d and 40 d, 12.9 mm flare and 0.73 reproduce. |
| C6 | weakened | Arithmetic reproduces; joint rows "matched by order" and backlash are unsourced. |
| C7 | weakened | Numbers reproduce (6.9, 12.6, 4.0 to 7.6 deg), but the lumbar flexion/extension splits are recalled Pearcy ratios. |
| C8 | upheld | Counting argument of 6 signals against 27 angles; 258 x sin 10 deg = 44.8 mm. |
| C9 | upheld | 1200 x 30^2 / 10 = 108 and 4054 x 900 / 10 = 365 N m/rad hand-checked. |
| C10 | upheld | 1.2 and 4.05 N m reproduce at the tagged mu 0.1; conclusion stated as `[design]`-conditional. |
| C11 | upheld | The 24 tests pass, including exact rolled-geometry checks to 1e-4. |
| C12 | upheld | Radii reproduce; the claim itself says s1 = 0 is by construction and points to C13. |
| C13 | upheld | 4.69, -8.9, 13/18, 6.37, 6.15, 6.69, 6.05, 4.09 and 5.65 deg reproduce; the headline is limited to the layouts tried. |
| C14 | upheld | 8.6 kN and 1.07 kN hand-checked; gaps reproduce. |
| C15 | upheld | Factors 5.4, 4.9 and 4.1 reproduce from the scaled 8.34 kN breaking load. |
| C16 | upheld | 0.79 + 0.32 + 0.11 mm over 34.9 mm = 2.0 deg; PETG 2.36 reproduces; margin to the band's 3 deg is thin at some variants. |
| C17 | upheld | Contact pressures reproduce from the script; 1.6 x yield is tagged `unsourced`; the 4200 MPa limit is cited. |
| C18 | upheld | 307/1200 = 0.26 against the sourced 0.16 greased steel. |
| C19 | upheld | Back cable factor 8.34/3.1 = 2.7; pattern verdicts reproduce. |
| C20 | upheld | Spring and preload figures reproduce and are tagged `[design]`; the pulley kinematics are not independently derived. |
| C21 | weakened | Numbers reproduce, but the profile is fitted to the loaded holds only and uses stale lumbar geometry. Reversal lost motion of 5.2 deg exceeds the 2.0 to 2.4 deg nod; one shaft per axis is kept by two added mechanisms. |
| C22 | upheld | 7.6 deg, 8.3 mm, 0.70 mm and 17.0 % reproduce. |
| C23 | weakened | Reproduces, but the facet loads (377 to 1050 N) rest on facet positions from stale meshes, with unsourced backlash and joint rows. |
| C24 | weakened | Stresses reproduce (2.7 and 10.2 MPa); the 25 % sustained fraction is `unsourced` and the 24 mm flange is `[design]`. |
| C25 | upheld | 175 parts, 29 kinds and 0.85 kg reproduce; the 150 g allowance is tagged. |
| C26 | upheld | T8/9 (292 mm, 194 parts, 2.23 to 2.63 deg) and T7/8 (318 mm, 213 parts, 2.45 to 2.90 deg) reproduce. |
| C27 | upheld | Offsets 3.0, 7.6, 13.9 and 19.1 mm reproduce; `levels.py` output is byte-identical. |
| C28 | upheld | 69.9 + 20.1 = 90 deg; the 57.1 deg column forward range reproduces. |
| C29 | upheld | The K1 share-matched baseline reproduces. The "changes no outer surface" wording is now backed by C30's depths. K1's PETG failure is carried through. |
| C30 | upheld | Junction fill depths reproduce (17.1 to 30.8 mm under the skin against tips at 7.4 to 12.9 mm). It is an estimate that assumes the skin follows the tip line, and the claim says so. Lumbar rows are flagged unreliable in the claim. |
| C31 | upheld | 112 mm x 3100 N = 347 N m (349 reported); 50 mm x 2011 N = 101 N m; the 25 d minimum is consistent with C5. |

Round by round: round 1, 18 upheld and 11 weakened; round 2, 22 and 9; round 3, 26 and 5. None refuted in any round. One sentence was
added to the spec after round 3 (the nod's thin margin in PETG), and the spec's walking-twist paragraph was corrected after round 3 (it
had called the model's 12.7 deg stride peak a peak-to-peak figure). Both are in response 3 and no referee has read either.

## Questions for Joe

1. **Crowns or discs as the lead build?** Recommended: crowns in the 3D model, and both on Rig A, which settles it for the cost of one
   printed level.
2. **Is a bend whose shape changes with load acceptable, given strap stops that set its limits?** Recommended: yes. The only fixes found
   are a second drive on the bending axis (which also removes the 5.2 deg of lost motion) or a drive per zone, and both cross
   "one actuator per axis".
3. **Twist driven at the junction only (6.6 deg each way), with its input at the block or T12?** Recommended: yes for V1. It is a
   placement constraint Harmonia must be told about; the alternative shaft does not fit.
4. **Walking: free the bottom three levels, and leave the junction's twist free and driven?** Recommended: yes, with the gait's trunk
   twist capped at what the column gives (6.6 deg each way under control), and the gait rows rerun that way in the spine-loads work.
5. **Add a second IMU on L1?** Recommended: yes.

Not questions, but Hephaestus needs them before the model: regenerate the lumbar meshes from the committed fit (C27), and take PA12-CF
as the material for anything loaded past the preload until a creep coupon says otherwise.

## Models, rounds, clock

| Role | Model | What it did |
|---|---|---|
| Daedalus | Fable 5.2, high effort, one cloud thread | Ticket reading, proposal, all mechanics after the geometry script, claims, responses, spec, report, memo |
| Subagents | Opus, three in parallel, once | `levels.py` and its tests (per-level geometry from the meshes); the two source files (about 76 searches) |
| Athena | Sonnet, a fresh subagent per round through `fy agents package` | Three reviews: about 3 minutes and 92 to 101 thousand tokens each |

| Phase | Wall clock | Budget | Notes |
|---|---|---|---|
| P1 explore | 13 min | 60 | J1 answered by Daedalus under Joe's standing rule of 2026-12-09 |
| P2 execute | 55 min | 360 with P3 | 19 min of it the three parallel Opus agents |
| P3 referee loop | 25 min | | three rounds, stopped on the cap |
| P4 report | about 95 min | | about 5 min of writing; the rest is the one `fy test` (219 files, 5336.5 s, 3820 passed, 0 failed) |

Turn counts were not logged per phase; `status.json` carries estimates (22, 40, 45 tool rounds). The clock in `status.json` was kept by
hand and ran up to 8 minutes ahead; the table above is from the commit times.

## The process itself: what worked and what did not

Joe asked for this, as a possible pattern for later design work.

**Worked.**

- **A design doc as the input, a list of its claims as part A.** Turning prose into eight numbered claims, each with one script and one
  verdict, found two of the three biggest holes within 45 minutes of the start and the third within the hour. The doc's own arithmetic was mostly right; its premises were not.
- **Fill the gaps in the same run (part B).** The audit's failures pointed straight at the replacements: the friction number killed the
  ball-in-cup and suggested rolling; the load profile forced a shape solver, and the solver produced the main finding.
- **Parallel Opus agents for the bounded jobs** (mesh measurement, sourcing): 19 minutes of wall clock for three jobs the thread would otherwise have
  done one after another, and no rework of their code.
- **A referee on a cheaper model.** Each Sonnet round took 3 minutes and found real gaps: an unfair baseline (K1 was not given a
  share-matched disc set), stale numbers in a claim, a missing visible-cost number, and the weak argument for one actuator per axis.
  Weakened verdicts fell 11, 9, 5.
- **A spec written against the claims.** Every value in the spec cites a claim id, so the referee's verdicts carry over to the spec.

**Did not work, or cost more than it should.**

- **Hand estimates in P1.** Three magnitudes were wrong (3.4 times, not ten; 7.25 deg, not ten; a wall thickness). They would have
  misled J1 had Joe been asked. A 20-line script in P1 would have been cheaper than the corrections.
- **Sources.** The fetch tool summarises pages, so table values needed second checks; Springer and DLR pages were unreachable; three
  inputs stayed unsourced through three rounds (Pearcy's per-level split, joint backlash, the print's sustained-load fraction). A
  PC session with Joe's literature folder would have closed the first.
- **Inputs were stale.** The mesh copies in the project files are older than the committed fit (19.1 mm at L5). A goal that depends on
  geometry should pin a commit, not a file copy.
- **The referee cannot see the frozen list being strained**, only crossed. The lost-motion problem came out because the script printed
  it, not because the scoring vector asked for it. A ticket for a mechanism should score backlash and lost motion explicitly.
- **Bookkeeping.** The ledger's times and the status clock were kept by hand and were wrong twice. `fy test` was run once at the end
  rather than before every commit, as the dispatch allowed and CLAUDE.md rule 1 does not.
- **Tooling friction.** `fy agents new` wants an empty directory while the dispatch asked for the inputs first; `fy agents package
  --include` takes files, not directories; a fresh referee needs a Python with scipy on the path.
- **Static, first-order, one axis at a time.** Good enough to rank and to write a spec; not a substitute for the 3D model and the rig.
  The spec says where (section 12, section 13).

**For the next design goal.** Keep the two-part ticket (audit, then fill). Pin geometry by commit. Put "lost motion", "parts that must
be bought hardened or ground" and "what the drive must hold at rest" in the scoring vector. Ask for a rig test with pass and fail numbers
in every spec: it is what turns the open questions into a week of work rather than another review.
