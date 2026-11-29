STATE: base dbeab1ff0b86 | brief architecture sha256:bd2d997fe5e8, ariadne sha256:25f2b9d64e36 | snapshot sha256:492fe816e6d8 | tests 2641/2644 | dirty yes

(dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. `fy state` ran the full suite on this tree: 2641 passed, 0 failed, 3 skipped, 26 `inputs` tests not run again; no xfail.)

# Memo 73: the arm's backward fall case recorded, the hand-and-arm zone moved to the thorax, and the upper arm's fall flags set by adr-0025 (Checkpoint E)

Brief: `docs/briefs/ariadne/upper-arm-characterization-brief.md`, Amendment 2, T7e and T7f. sha256 `25f2b9d64e36…`, matching the prompt's 25F2B9D64E36 (LF, no mismatch). One checkpoint, reached. T7e and T7f are coupled (the inputs test reads the cases T7e writes), so they are one commit (rule 10), said before building. Nothing in the model, template, `pre_processor`, sheet, `tools/`, decision records, roadmap nodes or any other thread record changed. Nothing stamped. No record set `active`.

## Decision summary

- **What this means for Freyja.** The thread now says what adr-0025 decided about the arm in a fall. All three arm and shoulder fall cases strike the upper arm (`contact_in`), and none is housed there: the absorbers are clavicle structure, so the thorax houses both zones. The backward arrest on one arm exists as its own proposed case. In the upper arm's inputs, all three cases are now **structural**; none is a clearance constraint and none is provisional. Group L can start once you sign off `rm.v1-fall-case-arm-backward`.
- **Numbers** (each beside its reference):
  - `seg.upper_arm` `fall_cases`: **[]** (was [lc.fall-hand-arm]). `fall_contacts`: **3 cases** (was 2). G-E2 asks for exactly this.
  - `seg.thorax` `fall_cases`: **5** (was 3; it gains exactly the two hand-and-arm cases). The other 8 segments are byte-identical to HEAD.
  - Thread: **35 records** (was 34), **0 errors, 0 warnings**. 13 load cases. `work.upper-arm-cad` still `current`. Rework 0.
  - Backward energy: **430 J**, equal to the forward case, assumed (adr-0008 D6(c)). The only check is the heel-pivot estimate, 420 to 427 J, and no committed script backs it.
  - Ratings carried in the inputs: **30 kN** on both new contact points (adr-0025 D7(e), adr-0008 D6(f): 1.5 × 20 kN).
  - Full suite: **2615 passed, 0 failed** (804 s), and 2641 / 0 failed under `fy state`. Memo 72's figure was 2629 / 0 failed.
- **Decisions for Joe** (recommendation first):
  1. Sign off `rm.v1-fall-case-arm-backward`. Recommended: **yes**. G-E1 to G-E6 all pass.
  2. Confirm the backward case's `structural` flag rests on D7(e) read with adr-0045 D5(e)'s definition (finding 3). No clause uses the word for that case. Recommended: **accept**.
  3. Two stale sentences remain in case notes: lc.fall-hand-arm and lc.fall-shoulder-lateral still say their zone "has no cap yet" (finding 4). Recommended: **allow a notes-only edit** at the start of Group L.
  4. Make the `analysis/` scripts hash the values they read, not whole files (finding 1). Recommended: **yes**, as a small item before Group L. This session re-ran four generators (about 13.6 minutes) to move four banner hashes. One of the four was already stale at HEAD, from your adr-0037 edit.
- **What would change this:** a sourced backward energy (fall-inputs brief T2) other than 430 J. Or the detail design failing D7(d)'s round yield surface, which raises the 30 kN rating by a superseding record. Either way, the inputs file and the case go stale together.

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G-E1 | pass | `fy thread build`: 35 records, 1 work item, rework 0, errors 0, warnings 0. `tests/test_fall_cases.py::test_the_real_store_builds_clean_with_the_eight_cases` asserts both lists are empty. |
| G-E2 | pass | `seg.upper_arm`: `fall_cases` [], `fall_contacts` [lc.fall-hand-arm, lc.fall-hand-arm-backward, lc.fall-shoulder-lateral] (`tests/test_thread_contact.py::test_gs3_and_ge2_…`). |
| G-E3 | pass | `seg.thorax` `fall_cases` goes from [back-backward, chest-forward, shoulder-lateral] to those plus lc.fall-hand-arm and lc.fall-hand-arm-backward; its `fall_contacts` is unchanged. Abdomen, foot, forearm, hand, head_neck, pelvis, shank and thigh: `fall_cases` and `fall_contacts` byte-identical to HEAD's committed derived files (measured), and to a build with T7e undone (`test_ge3_only_the_thorax_gains_and_only_the_two_hand_arm_cases`). |
| G-E4 | pass | lc.fall-hand-arm `sourced`: adr-0037 D3, adr-0008 D5, adr-0025 D7(h), all resolved and admissible. lc.fall-hand-arm-backward `sourced`: adr-0025 D7(f), adr-0008 D6(c), both resolved and admissible. |
| G-E5 | pass | `tests/test_characterization_inputs.py`: 34 passed. Setting the lateral flag back to `clearance` (`provisional: true`) in the file itself fails 2 tests: `…clause_states[fall_flags/lc.fall-shoulder-lateral]` and `…not_provisional`. The committed `test_ge5_…` makes the same mutation in memory, with the old sources and with the new one, and both fail. |
| G-E6 | pass | Full suite before the commit: 2615 passed, 29 skipped (26 on unchanged inputs, 3 standing), 0 failed, 804 s. `fy state` on dbeab1f: 2641 passed, 0 failed, 3 skipped. No stamp written. `work.upper-arm-cad` `current`, baseline 20261027-2231. Records changed: lc.fall-hand-arm (edited), lc.fall-hand-arm-backward (new). No other record. |

## Findings

1. **Two generated shoulder files went stale on edits that changed no value they read; I regenerated them** (rule 9: a defect in a path Joe uses).
   - `analysis/shoulder_room.py` hashes the whole bytes of `data/characterization/inputs/upper_arm.yaml`, because it reads `/shell/value` from it. `analysis/shoulder_fall_arc.py` hashes the whole bytes of `thread/records/lc.fall-hand-arm.yaml`, because it reads `/source/energy_j`, and it also hashes `room.json`'s banner.
   - So T7f's new entries staled `data/shoulder/room.json`, and T7e's notes, evidence and housing staled `data/shoulder/fall_arc.json`. Neither value they read moved: the shell is still 5 mm and the energy still 430 J. I confirmed the two causes by hashing with HEAD's bytes of the two files, which reproduces the committed `8fd447abb757` and `5891f5b01a5a`.
   - Without regeneration, G-B5 and G6 (the rebuild tests, which run here because `data/envelope/cache/` exists) fail, and with them G-E6. I ran each script unchanged: `shoulder_room.py` took 313 s and `shoulder_fall_arc.py` 430 s. The diffs are the banner lines only: room.json `inputs` `8fd447abb757` to `b8f77f409ac9`; fall_arc.json `inputs` `5891f5b01a5a` to `075097398cea` and `room_json_inputs` the same as room.json. No other byte changed.
   - The first full suite (881 s: 3 failed, 2613 passed, 28 skipped) found two more:
     - `data/characterization/upper_arm_flexion_clearance.json`. `analysis/elbow_flexion_clearance.py` hashes the whole inputs file for the same reason. Regenerated in 69 s: `inputs` `23355616cd86` to `97ff0244ac17`, banner only.
     - `data/falls/room.json`. **This one is pre-existing at HEAD, not mine.** `analysis/fall_room.py` hashes `decisions/0037-fall-design-basis.md`. Your commit e986629, which added adr-0037's 2026-11-29 Revisions entries, moved that hash. The committed `d4e6ad415fb6` is reproduced exactly with adr-0037 as it was before e986629, and HEAD's tree gives `8067e18fb863`. So `tests/test_fall_room.py::test_g3_…` already failed on 00f8ffa. Regenerated in 5 s, banner only.
   - I did not ask before this. It is not on the brief's stop list or `CLAUDE.md`'s, it rewrites generated files only through their own scripts, and it changes no value. But it does read the envelope cache through two scripts this brief does not name, so you should know.
   - Recommendation: hash the canonical JSON of each resolved address (the thread's own address hash), not the file. Then a notes edit, or a new inputs entry, no longer forces 12 minutes of cache work.
2. **The fall arc's backward family reads the forward case's energy.** `shoulder_fall_arc.ENERGY["hand_arm"]` is `lc.fall-hand-arm#/source/energy_j`, and it serves the forward, sideways and backward families. Now that lc.fall-hand-arm-backward exists, the backward family should read that case's address. The two are equal (430 J), so no number moves today. If T2 of the fall-inputs brief ever sources a different backward energy, `fall_arc.json` would not go stale. Not changed here, because it is outside T7e and T7f.
3. **No clause names the backward case's flag in words.** The brief gives `structural`, sourced to adr-0025 D7(f) and D7(e). D7(f) creates the case and says nothing about the flag. D7(e) rates "the upper arm's proximal structure and the bypass of D6(e) … for the cases whose contact is the upper arm". By adr-0045 D5(e)'s definition ("A *structural load* passes through the segment's structure"), that makes the case structural. The word itself appears only in D7(g), which is about the lateral case.
   - The inputs test checks that the label appears in its clause's phrase. I did not borrow D7(g)'s phrase for the backward case. Instead the test gains `IN_WORDS`: one entry, the backward flag, where the phrase must state the label in words ("proximal structure"). A second test, `test_the_structural_definition_…`, pins D5(e)'s definition in adr-0045. This follows the "no payload" precedent for S1's 0 kg.
   - `provisional: false` on the backward flag is my choice: the brief does not say, and neither clause attaches a proviso to the flag. The 430 J is an assumption, but that belongs to the case's energy, not to the flag.
4. **Stale prose in two case notes.** lc.fall-hand-arm's notes still say "The hand-arm zone has no cap yet; the cap and stroke are set by the owning record (adr-0044 D3), rm.v1-shoulder-concept". lc.fall-shoulder-lateral's say the same of the shoulder zone. adr-0025 D7(b) set both caps at 20 kN. The brief allowed one sentence in lc.fall-hand-arm's notes and no edit at all to lc.fall-shoulder-lateral, so both stand as written. Prose only: no address, hash or work status depends on it.
5. **The lateral contact cites D7(g), and its station is not typed.** The brief lists "contact at memo 59's station (upper_arm_R s = 40, lateral normal), rating 30 kN …, source adr-0025 D7(e)". D7(e) states the rating, not the contact, so the contact entry cites D7(g) ("The case strikes the upper arm's skin (memo 59 finding 7)"). Its value is the label "the upper arm's skin". The station is named in `at` in words, and it is not typed as 40 mm, because `data/falls/room.json` holds it. Typing it would be a second home, and `test_nothing_an_address_holds_is_typed` forbids any length above 10 mm in the file. G-L6 reads the station, normal and skin depth by address.
6. **The lateral rating's direction is narrower than D7(e).** D7(e) rates 30 kN "in every direction of D7(a)". For the lateral zone that means γ from −15 to 45°. The inputs carry "along the inward contact normal", as the brief and G-L6 say, which is γ = 0, the governing direction by D7(a). Whether Group L should also report the γ family's off-normal wrenches at the shoulder frame is a question for L's T0. It is not a contradiction.
7. **Earlier gate tests were rewritten to the new state.** G-S3's test asserted `seg.upper_arm` `fall_cases` == [lc.fall-hand-arm] and `fall_contacts` == the two old cases. `tests/test_fall_cases.py`'s table housed lc.fall-hand-arm in the upper arm and had seven cases. Amendment 2's G-E2 supersedes both. The old G-S3 state is still asserted, as the counterfactual inside `test_ge3_…` (the store with T7e undone).
8. **adr-0025 D7(h)'s claim move touches no thread budget.** The thread's mass budget counts parts only (`tools/thread/build.py`, `_claim`). The zone claims of adr-0037 D7 are in no record, so moving 0.30 kg of claim off the upper arm changes no budget row. Nothing to do; recorded so nobody looks for it.
9. **CONVENTIONS section 7 and the code disagree on memos.** Section 7 says a memo that cites a thread record changes the line references in the thread's dossiers at the next `fy thread build`. But `tools/thread/refs.py` builds from `roadmap/nodes/` only (`BUILD_DIRS`), and says memos are "never part of a build". The code is the safer rule, so the sentence looks outdated. Your file: not edited.
10. **`fy state` did not reuse `fy test`'s full run.** The full suite passed under `fy test` on the working tree. I then committed exactly that content (dbeab1f; the hook rebuilt the thread with 0 files changed). `fy state` still ran the suite again, about 13 minutes. Either the two commands key the tree differently, or a dirty-tree run is not recorded as a full run. I did not dig into it. It costs one suite per checkpoint.

## The record diffs

**lc.fall-hand-arm** (edited):
- `zone_in`: `seg.upper_arm` becomes `seg.thorax`.
- Added `contact_in: seg.upper_arm`.
- `evidence` gains `{kind: decision, record: adr-0025, clause: D7(h)}`.
- `notes` gains one sentence: "The zone's housing moved from the upper arm to the thorax under adr-0025 D7(h), because its absorbers are clavicle structure, and its contact stays the upper arm's (contact_in, adr-0045 D5)."

**lc.fall-hand-arm-backward** (new, `proposed`):
- `source`: zone `hand-arm`; direction "backward arrest on one arm; no sharing"; `energy_j: 430`; `energy_basis`: "assumed equal to the forward case (adr-0008 D6(c))".
- `zone_in: seg.thorax`, `contact_in: seg.upper_arm`, `independent_source_required: true`.
- `evidence`: adr-0025 D7(f), adr-0008 D6(c).
- `purpose`: "Fall arrested backward on one arm, with no sharing between arms."
- `notes`, in lc.fall-hand-arm's style:
  - the energy is an assumption, and "sourced" does not mean validated;
  - the cap and stroke are adr-0025's (D7(b), (c), (f)), housed in the thorax (D7(h)), with the upper arm as contact;
  - no sharing (adr-0037 D1(c));
  - 430 J is assumed equal to the forward case, and no committed script backs it (fall-inputs brief T2, held);
  - the heel-pivot check gave 420 to 427 J and covers arms leaning toward the feet only.

## The inputs diff (`data/characterization/inputs/upper_arm.yaml`)

| Entry | Before | After | Source | Phrase the test finds |
|---|---|---|---|---|
| `fall_flags/lc.fall-shoulder-lateral` | clearance, provisional true (adr-0037 D5, adr-0045 D5(e)) | structural, provisional false | adr-0025 D7(g) | "Flag of lc.fall-shoulder-lateral on seg.upper_arm: structural." |
| `fall_flags/lc.fall-hand-arm-backward` | absent | structural, provisional false | adr-0025 D7(f), D7(e) | "the upper arm's proximal structure and the bypass of D6(e): the same, for the cases whose contact is the upper arm" (in words, finding 3) |
| `fall_contact_points/lc.fall-shoulder-lateral/contact` | absent | "the upper arm's skin", `at` memo 59's station along its lateral normal | adr-0025 D7(g) | "The case strikes the upper arm's skin" |
| `fall_contact_points/lc.fall-shoulder-lateral/rating` | absent | 30 kN along the inward contact normal | adr-0025 D7(e) | "1.5 × 20 = 30 kN in every direction of D7(a)" |
| `fall_contact_points/lc.fall-hand-arm-backward/contact` | absent | wrist | adr-0008 D5 | "0.515 m, the wrist, is the design case" |
| `fall_contact_points/lc.fall-hand-arm-backward/rating` | absent | 30 kN, axial compression along the hand-to-shoulder line | adr-0008 D6(f), adr-0025 D7(e) | "rated 1.5 × 20 = 30 kN" |

Every value equals its clause's number or label. No tolerance was chosen in this session.

## Files in the commit

- Records: `thread/records/lc.fall-hand-arm.yaml`, `thread/records/lc.fall-hand-arm-backward.yaml` (new).
- Inputs: `data/characterization/inputs/upper_arm.yaml`.
- Tests: `tests/test_fall_cases.py`, `tests/test_thread_contact.py`, `tests/test_characterization_inputs.py`.
- Generated by `fy thread build`: `thread/STATUS.md`, `thread/graph.json`, `thread/derived/` (lc.fall-hand-arm, lc.fall-hand-arm-backward new, seg.thorax, seg.upper_arm), `thread/dossiers/` (the same four).
- Generated by their own scripts, banner lines only (finding 1): `data/shoulder/room.json`, `data/shoulder/fall_arc.json`, `data/characterization/upper_arm_flexion_clearance.json`, and `data/falls/room.json` (stale at HEAD already).

## Timings

- T0: `fy thread build` 0.7 s. `fy test --quick` 171 s, 1129 passed, on HEAD 00f8ffa. My test edits started after collection, so the run saw HEAD's tests.
- The three affected test files: 3.4 s.
- `analysis/shoulder_room.py` 313 s, `analysis/shoulder_fall_arc.py` 430 s, `analysis/elbow_flexion_clearance.py` 69 s, `analysis/fall_room.py` 5 s.
- First full suite: 881 s, 3 failed (the three rebuild tests of finding 1), 2613 passed, 28 skipped.
- Second full suite (the commit's): 804 s, 2615 passed, 29 skipped, 0 failed, on 6 logical CPUs (memo 72: 848 s on 6). `CLAUDE.md`'s timing line is not changed: 804 s is inside the stated "about 14 minutes".
- `fy state` ran the full suite a third time instead of reporting the 804 s run on the same tree content (finding 10).

## My mistakes

- I edited test files while the T0 quick baseline was running. The run had already collected, so its numbers are HEAD's, but the overlap should not have happened.
- I found finding 1 piecemeal. The first two files surfaced when a regeneration refused to run, and the next two only from a 15-minute full suite. One grep for every `input_files` list that names `data/characterization/inputs/` or `thread/records/` would have found all of them except the pre-existing `data/falls/room.json`.

## Questions for Joe

1. Sign off `rm.v1-fall-case-arm-backward`? (Decision 1.)
2. The backward flag's basis, as read in finding 3?
3. A notes-only edit to lc.fall-hand-arm and lc.fall-shoulder-lateral for the outdated "no cap yet" sentence (finding 4): at Group L's start, or under its own brief?
4. Address-level input hashes for `shoulder_room.py` and `shoulder_fall_arc.py`, and repointing the fall arc's backward family at lc.fall-hand-arm-backward (findings 1 and 2): when, and under which brief?
5. Group L, G-L6: the 30 kN along the normal only, or also the D7(a) γ family (finding 6)?
6. CONVENTIONS section 7's sentence on memos and dossiers (finding 9): delete it, or change the code back?
