STATE: base 63f36a120b22 | brief architecture sha256:a65d8252c141, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3883/3955 | dirty no

# Memo 120: the upper arm's requirement records, and the format for every segment's

Hephaestus, Ariadne track, `rm.v1-upper-arm-requirements`. No brief: the thread "Define the upper arm requirements" planned the work
with Joe, and his two decision cards of 2026-12-13 are its scope. Cloud, branch `claude/project-thread-iko1ly` from `origin/main`
`63f36a1`. Opus 5.5, 2026-12-13.

## Decision summary

- **The upper arm now has its requirements.** There are 12 records in `requirements/`. They are the repo's first. Each one says what the
  upper-arm CAD must meet: the room it fits in, the elbow's range, its mass, the two interfaces, the loads it must carry and the stiffness
  it should have. All 12 are `proposed`. They become the yardstick when Joe signs off the node.
- **Almost no number is typed.** 10 of the 12 point at the characterization file, and one points at the sheet's mass. So when those
  values move, the requirement moves with them. The one typed value is the advisory 1 mm wrist deflection. It exists only in the prose
  of adr-0019 D3.
- **The numbers that matter:**

  | Quantity | Value | Reference |
  |---|---|---|
  | Elbow travel | −4.7° to 157° | adr-0008 D4 |
  | Inner room | 0.83 L | inside a 5 mm shell (adr-0007 D4) |
  | Mass | ≤ 1.43 kg | the sheet's target; 0.12 kg is claimed so far, by the placeholder tube |
  | Static payload | 12.1 N·m at the shoulder | with 1 kg in the hand |
  | Hardest swing | 14.6 N·m | row S3 |
  | Falls | 30 kN | rating along the load line, 3 cases (adr-0008 D6(f)) |
  | Wrist deflection | 1 mm | advisory |

- **The actuator-peak case is left out, by Joe's choice.** It usually sets an arm's strength. It needs the peak torque of every actuator
  that loads the upper arm: the elbow, shoulder yaw, pitch and roll. None is chosen yet. A new roadmap leaf,
  `rm.v1-upper-arm-actuator-peak-req`, adds that record later. `rm.v1-upper-arm-designed` now waits on it.
- **The format is set.** It is `requirement/1`, a small schema chosen by Joe: a value is either your number or a link. `fy thread build`
  checks every file in `requirements/`, and `thread/STATUS.md` lists them. CONVENTIONS section 8 is updated in the same commit.
- **Decisions for Joe:**
  1. Read the 12 records. If they are right, sign off `rm.v1-upper-arm-requirements` and set the records `active`. Recommended: yes,
     after reading the room and strength records.
  2. The shoulder has no "actuator selected" node; the new leaf waits on the shoulder map instead. Recommended: add
     `rm.v1-shoulder-actuators-selected`, covering pitch, roll and the custom yaw, at the next roadmap pass.
  3. Mass is a hard limit here, but ADR 0002 calls total mass "a target, not a lock". Recommended: keep it hard. The budget already flags
     OVER, and an advisory mass would let the arm creep up.
- **What would change this:** a different shoulder load path (adr-0025 D7(e)) moves the off-line moment that is still open; a sourced
  loaded arc moves the payload rows; choosing any actuator adds the peak record.

## Findings

1. **A blocker owed since 2026-11-13 was never applied.** adr-0045's Consequences and the upper-arm characterization brief both say
   `rm.v1-upper-arm-requirements` must wait on `rm.v1-elbow-actuator-selected`. The node was `ready` without it. Joe chose to split the
   node instead of blocking it (card, 2026-12-13): the new leaf carries the actuator blocker, and this node does not.
2. **adr-0045 names one actuator, but adr-0019 counts four.** adr-0045 D1 says the actuator-peak case enters once "the actuator" (the
   elbow) is chosen. adr-0019 D1(a) takes T_pk of every actuator that acts across or is mounted on the segment, all at once. For the
   upper arm that is the elbow drive, shoulder yaw (in the proximal upper arm, adr-0025 D4(c)), and pitch and roll across the shoulder.
   The new leaf's text follows 0019. No record is edited.
3. **No roadmap node exists for selecting the shoulder actuators.** adr-0025 says yaw's selection joins the blockers of
   `rm.v1-upper-arm-designed`. No node can carry it. This is decision 2.
4. **The interface wrenches list the backward hand-arm fall only through a tie note.** The shoulder interface's rows name
   `lc.fall-hand-arm`, with the note "tied within 0.001 N with lc.fall-hand-arm-backward". The fall record therefore names all three
   cases in `load_cases`. Nothing is wrong, but a validation that reads only the wrench rows would not see the backward case by name.
5. **CONVENTIONS section 3's open item on tracing requirements to load cases** ("revisited with the first `req.` file") is only half
   done. A requirement can now name its load cases, and the build checks that they exist. The unsourced-consumption rule still does not
   reach a work item through a requirement. I left it. The fall cases are all flagged, and adr-0019 D5 already says a spec row on a
   flagged case is not closed on simulation alone.

## What was built

- `docs/schemas/requirement-1.schema.json`. Required fields: id, segment, kind (rom, room, mass, interface, strength, fatigue,
  stiffness), statement, bound (max, min, range, inside, at, carry), exactly one of `value` or `address`, unit, source (decision clauses
  or addresses), rationale, verified_by and status. Optional: `advisory`, `load_cases`, `open` and `notes`.
- `tools/thread/store.py` loads `requirements/*.yaml`. `tools/thread/build.py` `_check_requirements` checks the schema, the
  references, the sources and the address. Four error codes: `requirement-schema`, `requirement-ref`, `requirement-source` and
  `requirement-address`. `tools/thread/render.py` adds a Requirements table to `thread/STATUS.md`, and STATUS's inputs hash takes each
  `req.<id>#`. `tools/thread/readset.py` adds `requirements/` to the pre-commit guard's read set.
- Limit: an address into `thread/derived/` cannot be checked yet, because the derived documents are built after the check. No
  requirement uses one.
- The 12 records: `elbow_travel`, `room`, `flexion_clearance`, `mass_max`, `shoulder_interface`, `elbow_interface`,
  `strength_payload`, `strength_swing`, `strength_falls`, `fatigue_swing`, `fatigue_lifts` and `wrist_deflection`. Each open item from
  the characterization is carried as `open` on the record it belongs to: the SJC's bar, the off-line moment on the shoulder mounts, the
  loaded arc's bounds and the backward fall's energy script.
- The roadmap: the new leaf, plus `rm.v1-upper-arm-designed` blocked by it. Counts went from 227 nodes to 228, with ready 19 and blocked
  97. Roadmap nodes are edited under a brief by the CONVENTIONS rule. Here, Joe's card stands in for the brief.

## Choices I made, and why

- Each requirement belongs to one segment (`segment`) and not to a part. The parts don't exist yet: `part.arm.upper_member` is still the
  bridge test tube.
- Strength and fatigue are separate records even where they read the same rows. They use different statistics, factors and cycle
  counts (adr-0019 D1(b), D2), and validation will check them separately.
- No tolerance was chosen. No factor or margin appears in any record (adr-0019 D5).

## Tests

- New: `tests/test_thread_requirements.py`, 14 tests. I wrote it first and watched it fail
  (`Build` had no `requirements`). It passed once the loader and the check were in. The repo-records test failed until the 12 records
  were written.
- First `fy test` in a fresh cloud box: no records, so all 222 files ran, 2 at a time, in 4710 s. Result: 3880 passed, 3 failed, 72
  skipped, 5 xfailed. Nothing was adopted from the shared records (`FY_SHARE_DIR`: 0 files). The 3 failures were all caused by this change:
  - `test_thread_addr.py`: its fixture wrote a bare `{id, value, unit}` requirement. That no longer passes the build, so the derived
    outputs were not built. The fixture is now a valid `requirement/1` record, and the test's own assertions are unchanged.
  - `test_ui_schemas.py`, 2 tests: the schema list missed the new file while it was untracked. One test asserted the "None yet" state
    of the requirements library. Both now assert the 12 records.
- The re-run selected 36 files: 622 passed and 3 failed, with 3333 tests in 186 files reused, in 181.2 s. Two of the failures were the
  `test_ui_schemas.py` ones before the edit. The third, `test_ui_library.py` g_c3, failed on this memo's placeholder STATE line.
- Final: the STATE line above. The command was `fy state`, which ran and reused the tests listed there.

## Mistakes

- My first draft cited adr-0025 D6 for "interfaces use the envelope SJC". That clause is D5(a). The build's new source check would not
  have caught it, because D6 exists. I fixed it by reading the record.
