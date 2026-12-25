# Memo 133b: Joe's calls on memo 133, and the search for a PET-P creep curve

STATE: base b0679f709e92 | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342, hephaestus sha256:71878a3cc6ea | snapshot sha256:08f442c49af1 | tests 4328/4404 | dirty yes (0056 and this memo, uncommitted)

Tests: `fy test` in the fresh worktree `../freyja-spine-bench` ran all 243 files: 4328 passed, 0 failed, 76 skipped, 5 xfailed, 1356.6 s on 4 workers. Memo 133 had 25 skips. The extra skips are the Camargo, gait, retarget and toe files, whose gitignored local data is not in a fresh worktree. None of them reads 0056 or a memo. `fy state` then ran 11 files (311 passed, 1 xfailed) and reused 4097 tests in 232.

## Decision summary

- **What it means.** Joe has made the five calls memo 133 asked for (2026-12-19). They are written into adr-0056: an updated A1 row, plus a dated entry under Amendments. 0056 stays proposed. Accepting it under D5 (c) is still Joe's, and it can now be accepted with B2 and B5 gated rather than wrong.
- **The calls, as recorded:**
  a. A1 expects **11.0 to 16.2 N m** (from r_p f_zone 24.99 mm), not 13.6 to 20.0 (30.9 mm, T9/10's radius). A1 still passes on mu. Joe asked for friction to be logged per level or per group of levels. The friction radius differs between levels (f_zone 2.0827 at L4/5, 2.3465 at T9/10, both at r_p 12), so each measured mu is logged with its level's r_p f_zone.
  b. B2's stiffness and slack check counts only after phase B has measured the series compliance (tendon stretch against load) and the stiffness has been predicted again with it. The rope-only 1281 / 377 N m/deg are upper bounds until then. The lost-motion check counts as written.
  c. B5 counts only against a sourced compressive creep curve for Ertalyte TX, or for a similar PET-P grade. **None was found in public sources** (below). Without one, B5 is a measurement with no predicted pass.
  d. The 7.0 x 14.03 mm spinous pad, 4.75 mm lower, is accepted at **0.96 mm** clearance against the 1 mm rule.
  e. Joe saved "Freyja L45 Bench" (Freyja project, Rigs folder; 214 parameters, cup pre-tilt included), after the overnight restart lost the first, unsaved build.
- **The creep search, in numbers.** The maker's current datasheets for Ertalyte TX and TX FG give no creep value, only ISO 604 compressive stress at 1 / 2 / 5 % strain: **31 / 60 / 102 MPa**. B5 needs creep strain at about **10.2 MPa** over 168 h. The only creep number found anywhere is a third-party listing's "tensile creep modulus (1000 h) 23.0 MPa, ISO 899-1", with no stress or temperature. That is unusable, and implausible as a modulus against a tensile modulus of 3300 MPa.
- **Decision for Joe:** ask Mitsubishi Chemical Advanced Materials technical support for Ertalyte TX (or standard Ertalyte PET-P) compressive creep at 23 °C, about 10 MPa, 1 to 1000 h (**recommended**; Code cannot send it). The alternative is to accept B5 as a measurement now.
- **What would change this.** A maker curve showing creep under 0.1 % at 10 MPa and 7 days makes B5 passable as written. A curve near the borrowed criterion confirms the 30 % bound, and B5's 10 % is then the wrong threshold for this joint, not the joint's fault.

## Sources read for B5 (2026-12-19)

| Source | What it gives | Creep |
|---|---|---|
| mcam.com Ertalyte TX PET-P product page | "very good creep resistance", qualitative | none |
| mcam.com datasheet "GEP Ertalyte TX FG PET-P" (2 pages, issued 2026) | ISO 604 31 / 60 / 102 MPa; tensile modulus 3300 MPa; flexural 3160 MPa | none |
| mcam.com datasheet "GEP Ertalyte TX PET" (linked from the product page) | the PDF did not decode in the fetch | not read |
| theplasticshop.co.uk Ertalyte TX sheet (Quadrant, 2011) | the PDF did not decode in the fetch | not read |
| sushengpolymer.com listing "Quadrant EPP Ertalyte TX" | tensile creep modulus (1000 h) 23.0 MPa, ISO 899-1, no stress or temperature; ISO 604 24 / 47 / 95 MPa | unusable |
| SpecialChem Ertalyte PET-P | "creep test in tension" listed behind a login | not read |

Two PDFs that did not decode were not checked page by page. The TX FG sheet that did decode is the current one of the same family, and has no creep row. Scribd hosts an "Ertalyte EN" brochure that may carry the old Quadrant deformation-under-load graph. It was not fetched, and a value read off a graph image would need Joe's sign-off as a source anyway.

## What changed in the repo

- `decisions/0056-spine-pivot-test-plan.md`: in D6, the A1 row's expected moment is now 11.0 to 16.2 N m, with a pointer to the Amendments. There is a new Amendments entry dated 2026-12-19 with the five calls and the creep search. Nothing else changed: no D6 threshold, D2's text and the status are as they were.
- This memo.

## Mistakes

- At the user's "go ahead and get started on part 2", I read "part 2" as step 2 of my recovery steps (the rebuild), not Part B. I said so at the time, and Part B is not started.
- The rebuild ran from a new worktree, `../freyja-spine-bench`, because the main checkout is on another session's branch (`claude/controller-standing-knee-ref`). Its gitignored `cad/workbench/mesh` was copied from the main checkout, and the lumbar hash matched the package (`4bdb437b0b77`).
- After Joe's save, Fusion shows a second, active document, "Untitled", unsaved, with the same 214 `l45_` parameters and 2 meshes. Code ran `fy cad bench` once, so where this copy came from is not known. Code did not close it.

## Questions for Joe

1. Will you send the creep request to MCAM, or accept B5 as a measurement?
2. The open "Untitled" copy in Fusion: close it without saving, unless it is yours.
3. Accept 0056 under D5 (c) now (B2 and B5 gated as above), or after the creep answer? Part B of the brief waits on this memo and on your go.

Joe's answers (2026-12-19): (1) B5 runs as a measurement; Joe has emailed the maker, and the reply may take days. (3) 0056 is accepted (07ea3be), and Part B may start. (2) was not answered: the "Untitled" copy is Joe's to close.

## Part B so far (added 2026-12-19, before Checkpoint B)

Done:
- 006e029: an Amendments entry in 0056 on B5, holding it as a measurement until a sourced creep curve arrives.
- 21c5ddb: T6, the build pack, `data/spine_bench/l45_build.md` from `analysis/spine_pivot_build.py`, with 13 tests.

Blocked:
- **T4 and T5 wait on Joe's solids.** The saved "Freyja L45 Bench" holds 0 B-rep bodies and 0 components, only the 7 layout sketches and 2 bone meshes (a read-only inventory through the bridge). T4 binds "each part Joe modelled", and T5 reads their STL exports. Neither can run until the parts exist.
- **Finding: the brief's part records do not fit the thread schema.** `docs/schemas/thread-record-2.schema.json` allows a part id of exactly two dotted segments, `^part[.][a-z0-9_-]+[.][a-z0-9_-]+$`. The brief's `part.spine.l45_bench.l4` has three. The schema also requires `housed_in` (a body segment) and `mass` on every part. Since "only active and proposed parts claim mass" (`tools/thread/edges.py`), a proposed bench part would claim mass in a body segment's budget, although it is a test article. No records were created. Options: (a) ids `part.spine_bench.<name>` with `housed_in` a segment and `mass` addressed at the sidecar, accepting that the claim counts against the body; (b) a schema change: a `rig` or `test_article` kind, or an optional `housed_in` for parts marked as not on the body (Joe's call: rule 7, a CONVENTIONS edit in the same commit); (c) no part records for the bench, only the work item `work.spine-l45-cad` with `of` a segment. Code recommends (b).

Choices made in T6, for Joe to confirm:
- The bench has **4 end plates**: the dome plate on L4's lower face, the cup plate on L5's upper face, and two plain ones, L4's upper (it carries the lever) and L5's lower (the adapter bolts to it), as the layout draws them. The fastener counts rest on this: 8 dowels, 16 M3 inserts, 16 M3 screws, by bom.json's own rule (3 screws and 2 dowels per plate, 1 screw per pad), which reproduces the column's 36 / 90 / 98.
- The fixture rows (plates, base plate, adapter, lever, centre tie, disc-spring stack) carry no material or process. They are Joe's fixture design, not in the round 3 package.

Roadmap: since 07ea3be, the build warns `done-out-of-order: rm.v1-spine-pivot-plan is done while blocker rm.v1-spine-design-review is not`. This is for Joe; Code changed no node.

Next session: when Joe has modelled the parts, ask how they are structured (one component per part id in the bench document, or one document each), settle the records question above, then do T4, T5 and Checkpoint B (memo 133c).
