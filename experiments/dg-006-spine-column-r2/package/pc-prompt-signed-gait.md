# Code prompt: signed walking moments for the spine's reversal bound, on Joe's PC (memo N)

Run on Joe's PC (Windows) in a Claude Code session in the freyja clone, in its own worktree. Track: Ariadne. Role: Hephaestus. Needs the processed Camargo arrays the gait spec points to (`walk_treadmill`), as `sim/scripts/spine_loads.py gait` already uses them. No Fusion, no sheet.

Memo number: **N**, assigned by the dispatcher; do not pick one. Branch: a new branch from `origin/main` (for example `claude/spine-gait-signed`). Read first: `CLAUDE.md`, `CONVENTIONS.md` (the generated-files table row for `sim/benchmarks/spine_gait.json`), `decisions/0049-spine-load-basis.md`, `decisions/0050-design-walk-1p4.md` and `sim/scripts/spine_loads.py`.

## Why

dg-006 (the spine column, round 2) sizes the bend tendons' preload so that no tendon goes slack inside the walking reversal bound (gate G2). `sim/benchmarks/spine_gait.json` holds only unsigned per-stride peaks: `gait_task` calls `gait_extract.joint_metrics`, whose `peak_torque_nm` is the largest absolute torque over the stride. From that the only defensible bound is plus and minus the peak (dg-006 claim C5). At 1.4 m/s it gives a standing squeeze of 3.7 to 4.7 kN for every joint family, and on the lead column a tendon still goes slack at 68.6 N m inside the 85.8 N m bound (claims C5, C6, C14). Signed histories show how far the forward and back moment really reverses within a stride. Where a moment keeps one sign, the idle tendon needs no preload against it, so the preload, the squeeze on the print and the pivot pressure may all fall.

## What to compute

For each speed in the gait spec (1.4 m/s is the only sizing speed, adr-0050 D1; 0.5 and 1.6 m/s are references), each trunk mode in `GAIT_VARIANTS` (`counter_rotate`, `first_harmonic median`, `hold_pitch`) and each joint in `GAIT_JOINTS` (`lsj_fe`, `lsj_lat`, `lsj_ax`, `tj_fe`, `tj_lat`, `tj_ax`), over every subject-stride, using the same torque history `gait_task` already builds (`dynamics.inverse_frame` over `gait.N_FRAMES` frames, the joint row `qfrc[:, dof]`, about the model's hinge axes as the module docstring defines them):

1. Per stride, the signed minimum and the signed maximum torque. Across strides, the median, p5, p95, min and max of each.
2. The fraction of strides in which the torque changes sign, and the number of sign changes per stride (median, p95, max).
3. Per stride, the largest magnitude on the minority-sign side: the smaller of |min| and max when the torque changes sign, else 0. This is the true reversal bound. Across strides: median, p95, max.
4. The torque at the instants the joint velocity (`qd[:, dof]`) changes sign, the largest magnitude per stride. Across strides: median, p95, max.
5. The simultaneous pair: per stride, the signed `tj_*` torque at the frame of the signed `lsj_*` peak, for the same axis (fe with fe, lat with lat). Across strides: median, p95, max of the ratio tj / lsj at that instant. The per-level moment profile then need not assume both peaks at once with the same sign.
6. The amplitudes of the first four harmonics of each torque history at the stride frequency (the stride's `N_FRAMES` unique samples are one period). Across strides: median, p95, max of each. The second harmonic is the step frequency; dg-006 uses these for the trunk wobble estimate (claim C30).

## Where it goes

- A NEW generated file, `sim/benchmarks/spine_gait_signed.json`, written by the script with a new schema name (suggest `spine-gait-signed/1`). Give it the same banner keys as `gait_loads` (`generated_by`, `inputs` from `inputs_hash`, `schema`, `spec`, `attribution`, `statistic`), sorted keys, LF, no timestamps, written through `dumps`.
- Add a subcommand (suggest `gait-signed`) or a flag beside `gait` in `main`. Do NOT change `joint_metrics`, `gait_table`, `gait_loads`, `GAIT_FILE`, `spine_gait.json` or its schema: other code reads them. Put the signed reductions in new functions.
- Add the new file to the generated-files table in `CONVENTIONS.md` in the same commit as the code (CLAUDE.md rule 7), and say so in the commit message.

## Rules

- Tests first (CLAUDE.md rule 1), in `tests/test_spine_loads.py` or a new test file. Write each, watch it fail, then implement:
  - a synthetic history (an offset sine plus its second harmonic) gives the signed min and max, the sign-change count, the minority-side magnitude and the four harmonic amplitudes you can compute by hand;
  - a one-sign history gives a minority magnitude of 0 and no sign change;
  - on the real run, each stride's max(|signed min|, signed max) equals that stride's `peak_torque_nm`, so the median, p95 and max across strides reproduce `spine_gait.json` to its 2-decimal rounding;
  - `spine_gait.json` is byte-identical before and after the run.
- Run `tools/agents/wait-idle.ps1` before the run. Run `python sim/scripts/spine_loads.py gait-signed --workers N --write`, then `python tools/fy test`, then `python tools/fy state`. Time each step.
- Never hand-edit a generated file. No change to the model, the template, `pre_processor`, the sheet, `sim/local_config.json`, any accepted record (0049, 0050) or any `experiments/` file. Stage by explicit path, read `git diff --cached --stat`, and put the `fy test` ran and reused counts in each commit message.

## Stop and ask (CLAUDE.md rules 3 and 4)

- The stride count at 1.4 m/s is not 469 for each mode, or the consistency test above fails by more than rounding: report the numbers, do not commit the data file, stop.
- The signed torque needs a change to the model, `retarget`, `gait_extract` or the dataset mapping, or a frame has to be dropped or clipped.
- A new dependency is needed.
- A result contradicts record 0049, memo 117 or dg-006's claims (for example a signed max above the unsigned p95 peak): report the measured number and stop.

## Report back

Write `docs/memos/memoN-spine-gait-signed.md`: the STATE line, then a plain decision summary of about 15 lines, then findings, numbers, the tests, the times and your own mistakes. Push the branch, open a PR against main, stop. The summary carries this table at 1.4 m/s, filled for every mode, for lsj_fe, lsj_lat, tj_fe and tj_lat (and lsj_ax, tj_ax below it):

| Mode | Joint | Plus/minus peak used now, p95 / max (N m) | Signed max p95 | Signed min p5 | Minority-side p95 / max | Strides that reverse | tj / lsj at the lsj peak, median |
|---|---|---|---|---|---|---|---|
| first_harmonic median | lsj_fe | 85.79 / 108.32 | | | | | |
| counter_rotate | lsj_fe | 84.54 / 106.86 | | | | | |
| hold_pitch | lsj_fe | 41.42 / 49.84 | | | | | |
| first_harmonic median | lsj_lat | 30.55 / 35.95 | | | | | |
| counter_rotate | lsj_lat | 21.03 / 27.93 | | | | | |
| hold_pitch | lsj_lat | 18.94 / 27.97 | | | | | |

The first column's values are today's unsigned p95 and max at 1.4 m/s (`spine_gait.json`, as read into dg-006's `reversal.json`). Add the same table at 0.5 and 1.6 m/s, labelled `reference speed, not for sizing` at 1.6 m/s (adr-0050 D2). Then add one paragraph: by how much the minority-side p95 is smaller than the peak it replaces, per mode and axis, and whether any moment keeps one sign through most strides.
