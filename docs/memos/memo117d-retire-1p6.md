STATE: pending (filled from `fy state` before the last commit)

# Memo 117d: 1.6 m/s retired across the repo (record 0050)

Joe, project thread, 2026-12-13 20:10Z: "can you run the follow up on this branch and I will merge it after its ready?", the follow-up
memo 117c listed after he retired 1.6 m/s from the design envelope. Cloud, Opus. Branch `claude/project-thread-nbsigc` (PR 120).

## Decision summary

- **Done.** 1.4 m/s is v1's only walking sizing speed, written down as record **0050** (accepted on Joe's 18:23Z decision). 1.6 m/s stays
  computed as a reference: nothing was deleted and no gait run changed.
- **The load envelope** (`sim/runs/ENVELOPE.md`) now labels every 1.6 m/s row and finding `reference speed, not for sizing`, as 0.5 m/s
  rows carry `acceptance speed, not for sizing`. 29 table rows and 4 findings carry the new label; no number in the envelope moved.
- **Leg stiffness** (record 0019 D3, accepted) now takes its load at 1.4 m/s. Record 0050 D3 amends it, and 0019 has an Amendments line
  pointing there, as CONVENTIONS section 8 requires for a rule change.
- **The 1.6 m/s load case** (`lc.walk-1p6`, proposed) now says it is a reference case and not a sizing speed.
- **The numbers that matter** (dataset's scaled sagittal p95, 1.4 against 1.6 m/s): hip 66.7 against 78.9 N m, knee 67.1 against 80.4,
  ankle 127.4 against 133.7; spine walking flexion 84.5 against 108.0. Bending still sets the spine (142.7 N m, record 0049).
- **Not changed here, on purpose:** the proposed hip, knee and ankle records (0010, 0003 and 0014, 0016) live on their own PRs (103, 102,
  104). Record 0050 D4 says each re-reads its walking demand at 1.4 m/s when it is reviewed. Editing them here would conflict with those
  branches.
- **Decision for Joe:** none needed to merge. One choice I made that you could reverse: 1.6 m/s still counts when the gait pipeline picks
  which calculation method agrees with the dataset (`gait.baseline_methods`). That choice sizes nothing, and changing it would need a PC gait
  run. Recommendation: leave it.
- **What would change this:** a decision to walk faster than 1.4 m/s again. The 1.6 m/s rows are on file, so that would be a new record and
  no rerun.

## What changed

| File | Change |
|---|---|
| `sim/scripts/runs_report.py` | `GAIT_REFERENCE_SPEEDS = ("1.6",)` and `REFERENCE_LABEL`; every table cell and finding at 1.6 m/s carries the label; the gait section gets one paragraph naming the reference speed, adr-0050 and the one sizing speed; the acceptance paragraph now says "the sizing speed is 1.4" |
| `sim/runs/ENVELOPE.md` | regenerated (`fy runs envelope`): 36 lines added, 34 removed, all labels or the two paragraphs |
| `decisions/0050-design-walk-1p4.md` | new, accepted: D1 1.4 m/s is the fastest design walk; D2 1.6 kept as a labelled reference; D3 amends 0019's leg stiffness load; D4 what the other load bases do |
| `decisions/0019-structural-method.md` | Amendments section, one line pointing to 0050 D3; the Decision text is not rewritten |
| `thread/records/lc.walk-1p6.yaml` | purpose: "a reference case kept on file and not a sizing speed"; notes cite adr-0050; stays proposed |
| `docs/OVERVIEW.md` | locomotion target: up to 1.4 m/s (was 1.4 to 1.6) |
| `docs/levers.md` | the 2026-12-13 Pulled row points to adr-0050 and this memo |
| tests | `tests/test_runs_report.py`: new `ReferenceSpeedEnvelope` (7 tests); three existing tests that matched `"| 1.6 |"` or "sizing speeds are 1.4 and 1.6" updated to the new wording. `tests/test_thread_real.py`: one test for the load case |

Generated: `thread/derived/lc.walk-1p6.json`, `thread/dossiers/lc.walk-1p6.md`, `thread/graph.json`, `thread/STATUS.md` (`fy thread build`).

Not changed: `sim/scripts/gait.py` (`ACCEPTANCE_SPEEDS` stays `("0.5",)`; see the decision above), the gait spec and every run, the
diagnostics that default to 1.4 and 1.6, record 0049 (already sized at 1.4 in memo 117c), CONVENTIONS.md (no schema or convention changed:
the label is report wording, and the band logic at 1.6 m/s is that of a sizing speed).

## Tests

Written first and watched fail: 7 of the new and updated `test_runs_report.py` tests failed before `runs_report.py` changed (two of the new
ones pass on old code by construction: an extract without 1.6 m/s, and the band-miss case); the load-case test failed before the record
changed. After: `test_runs_report.py` 64 passed, `test_thread_real.py` 12 passed.

## Mistakes

- The first edit of `lc.walk-1p6.yaml` broke its YAML (an apostrophe inside a single-quoted string); `fy thread validate` caught it.
- Two of the new tests were wrong on first run (a 1.6 inside a cell value matched the speed filter; a comparison picked up the envelope's
  header), fixed in the tests, not the code.
