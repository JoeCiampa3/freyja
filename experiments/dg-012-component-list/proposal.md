# dg-012-component-list: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-012-component-list.md` (sha256 fa02de0ddbdc). This run gathers information; it places nothing and ranks no
body plan. Branch `claude/project-thread-6q06wh` (the thread's assigned branch; `exp/daedalus-*` is not pushable from this thread, as for
dg-008 and dg-010).

## State found at the start (main 385bfb7)

- Accepted and usable as walls: 0008 (elbow load basis), 0019 (structural method), 0025 (shoulder concept), 0035 (map method),
  0049 (spine load basis), 0050 (1.4 m/s sizing walk), 0053 (torque ceiling 4 x demand).
- **Not on main, status proposed, on unmerged branches:** 0010 hip (`origin/claude/project-thread-tvkasd`), 0003 and 0014 knee
  (`origin/claude/project-thread-rvc775`), 0016 ankle (`origin/claude/project-thread-tpodhk`), 0041 spine reservation
  (`origin/claude/project-thread-hkay5v`). All four were sized before 0050 (at 1.6 m/s). They are candidates, as the ticket says.
- Unreviewed: memo 137 (`origin/claude/project-thread-he1d85`), memo 139 (`origin/claude/project-thread-gw7nuv`). Rows that lean on
  them are marked `depends_unreviewed`.
- Harmonia's list (`bodyplan/`): 10 fit-outs, 9 split files, allowances for 10 segments. No limb has a structure tenant; no driver board
  exists anywhere; `sp.elbow.upper-arm-room` is a reservation, not a part.

## The scorer (ticket: "Daedalus proposes one in P1")

`package/scripts/score.py` reads `package/data/components/*.yaml` and `package/data/shortlists/*.yaml` and writes `package/score.md`.
Per segment and for the whole body:

- **S1 sourced size.** Share of rows that have a size (shape or volume) AND a source of kind `repo`, `maker`, `fetch-summary` or
  `derived` (a script in the package). `estimate` and `none` do not count. A row with `status: unknown` must carry a `blocker`.
- **S2 margins by script.** Share of shortlist options whose every reported margin names a script in `package/scripts/` and whose number
  the scorer can re-read from that script's output file under `package/data/derived/`. A margin copied from a memo counts as 0.
- **S3 whole set.** Share of shortlist options whose set lists all five of motor, drive train, driver board, mount, bearings, each with a
  size and mass (an explicit `none needed: <why>` counts). The set's volume and mass are summed by the scorer, not typed.
- **S4 obtainable.** Share of rows and options marked `buy-single` or `in-house`. `moq` (minimum order), `custom-outsourced` and
  `unknown` fail; the ticket freezes "no outsourced custom parts".
- **Coverage.** Driven v1 joints with at least one passing option, or a stated miss with its number and the lever that would close it.

Gates, as the ticket words them. **Promising:** S1 = 100 % for chest, belly, pelvis and thigh (a row may be `unknown` only with a blocker
that is one of Joe's open answers, and then it counts against S1 and is listed), and Coverage complete for the joints housed there.
**Disproven (per joint):** no obtainable actuator and drive train meets the joint's load basis. The scorer cannot be passed by
re-labelling: `status`, `source_kind` and `obtain` are checked against fixed vocabularies and every `derived` source must resolve to a file.

Expected behaviour before work: the draft list scores S1 about 0.3 on the trunk (most rows are estimates), S3 = 0 (no driver, mount or
bearing anywhere), Coverage 0 of 14 joint groups.

## Approaches

### A1 One machine-readable list, generated tables
Idea: every part is one row in `package/data/components/<segment>.yaml` (part, count, shape, mass, range with the arrangement each end
assumes, what fixes its location, source, status, obtainability, Harmonia state). The readable list, the Harmonia-ready rows
(`package/harmonia-rows.proposed.yaml`) and the body picture are generated from it. Sizes come from repo files first, maker pages second.
Scorer: moves S1 and S4. Kill: none; this is the product. Cost: about 90 min, three helpers by body region.

### A2 Shortlists by recomputation, not by quoting
Idea: one shared margin script (`package/scripts/margins.py`, adr-0009 D4 rows with T_rep = T_cont, no repeated-peak credit, vendor
torque-speed line at the rated voltage) run against a load-basis table per joint (`package/data/load_basis.yaml`). Hip, knee and ankle:
vendor the earlier goals' trial exports and chain scripts from their branches and rerun at 1.4 m/s only (0050); where a trial export has
no speed label or is not reachable from the cloud, the row keeps the 1.6 m/s number, marked conservative, with the blocker stated.
Spine axes: memo 137's shaft demands (253 / 179 / 45.4 N m, speeds 2.23 / 0.90 / 1.26 rad/s) against the whole catalog with and without
a further stage. Shoulder and elbow: per surviving concept, not chosen. Neck: both cases. Driver boards: maker pages for every motor family.
Scorer: moves S2, S3, Coverage. Kill per joint: the Disproven gate. Cost: about 150 min.

### A3 Structure by script
Idea: `package/scripts/structure.py` sizes a round tube for each limb bone, the clavicle and the waist link, and a box section for the
pelvis frame, under 0019's cases with 0053's ceilings (4 x demand where no actuator is chosen) and the fall cases in `data/falls/`, for
three arrangements: aluminium tube, CFRP tube with nothing inside, CFRP tube large enough to house the actuator (Joe, 2026-12-22: the
bone then adds almost no volume). Each bone is reported as a range with the arrangement each end assumes. Bearings: static and dynamic
load from the same cases against catalogue ratings of stock deep-groove, angular-contact and needle bearings.
Scorer: moves S1 for the structure rows. Kill: a bone whose smallest passing section does not fit its segment's narrowest inscribed
circle is reported as a miss, not resized. Cost: about 60 min.

### A4 What each open decision is worth
Idea: for each open answer (neck moves, battery run time, shoulder concept, elbow concept, hip rotation unit, spine motors on the shaft,
knee torque method, ankle kit count, bone arrangement), compute from the list how many rows, litres and kilograms change between its
cases. Rank by litres in the chest and pelvis first, since that is where no plan fits.
Scorer: none directly; product 4. Cost: about 20 min, after A1 to A3.

## Pruned in P1

- **Re-run Harmonia's placement with the new rows.** Out of scope by the ticket ("placing parts"); a full-chest run is 10 to 20 min of one
  core per content and there are 288 plans.
- **A new 1.4 m/s gait export from the Camargo data.** The cloud cannot reach the data (memory `knee.md`); a PC job in a no-wait
  overnight run would stall the goal. Existing exports are reused and their speed coverage is stated.
- **A new shoulder, elbow or neck concept.** Out of scope ("a new joint concept"). Surviving concepts only: adr-0025's chest Bowden;
  Joe's 2026-12-15 variants (pitch direct in the shoulder zone, yaw and elbow in series in the arm, roll by screw); the parked ball and
  socket (dg-009, if its branch exists).
- **FEA of bones.** A 293 mm tube under a bending moment closes by hand formula to a few percent; adr-0019's factors cover the rest.
- **Sourcing by quote.** No supplier is written to; a part is `buy-single` only when a maker or distributor page lists a single-unit price.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Joe's standing rule of 2026-12-09 (project memory; restated in the ticket's "Running it"): Daedalus answers J1 itself and records the
reasoning; no card mid-run. **J1, answered by Daedalus, 2026-12-22 10:25Z:**

- A1 approve. A2 approve. A3 approve. A4 approve. Order: A1 and A2 together by body region (chest, belly, pelvis; then thigh; then shoulder
  and upper arm; then the rest), A3 alongside, A4 last.
- Reasoning: the four approaches are the ticket's four products, so pruning one drops a product. The only real choice was whether A2
  recomputes or quotes; recomputing is what makes the 1.4 m/s change (0050) and the "no repeated-peak rating" freeze visible, and the
  ticket's scorer asks for it by name.
- Joe's note relayed at dispatch (2026-12-22): bone size is flexible and depends on the architecture; give a range and state which
  arrangement each value assumes. A3 is built on that.
