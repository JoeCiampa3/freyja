# dg-002-knee: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (cloud, about 45 min)

- Deviations from the charter, forced by the dispatch and the harness: the branch is `claude/project-thread-rvc775`, not `exp/daedalus-dg-002-knee`
  (the session may push to no other branch); J1 was answered by Daedalus under Joe's standing rule (see `proposal.md`); the final memo is
  `docs/memos/memo102-*.md` and a PR against main is Joe's review vehicle (the dispatch asks for both).
- Raw gait data cannot be reached from the cloud (the dataset hosts are blocked). `package/emit_knee_trials.py` ran on Joe's PC in its own
  worktree (49.9 s, 12 workers) and committed `package/data/knee_trials_{0p5,1p4,1p6}.npy` and `knee_trials.json`: 2570 stride-limbs.
- Cross-check, not a claim: the hip goal (dg-001, branch `exp/daedalus-dg-001-hip-arch`, commit 6b4215d) exported the same strides by its own
  script. Its knee channels agree with mine frame by frame to the int16 rounding: angle 0.005 deg, speed 0.0005 rad/s, torque A 0.005 N m,
  torque D 0.005 N m (with D = per-kg moment x 64.935 kg x leg-length ratio). The two files' `spec_sha256` differ (9da7d4a14e5a there,
  4f1ee8497051 here): mine hashes the file as checked out on Windows, so line endings are the likely cause; the numbers agree, not chased.
- First screen (fixed ratio, best ratio per entry, both speeds): numbers in `proposal.md` A2 and A4.
- Known wart: `emit_knee_trials.py`'s last print fails when `--out` is outside the repo (`relative_to`); the arrays are written before it.
