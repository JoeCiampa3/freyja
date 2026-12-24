# dg-016-shoulder-rework: resume note

Saved 2026-12-23 about 19:25Z, when usage ran out. Branch `claude/project-thread-bkynml`, memo 152, no pull request (overnight rules).

## Where it stands

- P1 and P2 done. Athena round 1 is in `reviews/review-1.md`: 8 upheld, 14 weakened, 3 refuted (C20, C21, C23). The negative result stands: no layout takes a chest motor out of the ribs with a worked path.
- The scripts already carry the fixes for round 1, and `package/data/scorecard.json`, `layout.json` and `smaller_pitch.json` are rerun with them. **`package/claims.md` is still the round 1 text and does not match the data yet.** `package/figures/layout.png` is also from before the rerun (`fig_layout.py` reads keys that `layout.py` no longer writes: `inside.layout.pitch_hub_mm`, `pole_idler_mm`, `inside.pitch.in_the_pulley_plane_parallel_to_u1`).

## Numbers after the fixes (layout.json, scorecard.json, smaller_pitch.json)

- Lead layout on a two-sided body: one pair fits inside the ribs, pitch 160.5 mm from the joint (+0.1 mm), roll 142.0 mm (+0.3 mm); clear of the left twin by 16.6 and 74.0 mm. Only lines of sight are checked (`inside.corridors`): pitch clear (4.9 mm to the arm sweep), roll not clear (-2.2 mm). `paths_worked_out` is false.
- Fall: 45.0 mm along the member is 42.75 mm along the force, cap 26.3 kN; 60 mm along the member is reserved. Rotation: the ball meets the ribs at 13.6 degrees in 4 of 24 directions, 15.3 reserved. In the rotation falls the corridors' ends move apart by up to 28 to 35 mm, so the cables do not simply go slack.
- Pocket: unchanged (-6.2 mm any axis, -14.5 parallel to the pitch axis). With the ribs in 30 mm the best of 36 directions within 30 degrees gives 36.5 mm of ball travel past the motor (16.0 straight).
- Wider arm, if the hard column grows with it (27 and 32 mm): pocket -6.2 and -6.9, pole idler -15.1 and -20.1, pitch corridor +1.7 and -1.8, roll corridor -6.6 and -11.0, screw tube -16.4 and -21.4.
- Collarbone screw: longest rider 77.5 mm at the 60 mm member stroke (check `scorecard.json#/A3/S3_loads`).
- Smaller pitch motors (Joe's line of 18:55Z): the AKE60-8 (69 x 25 mm, 260 g, 0.093 l) carries pitch on two cable stages with 1 kg if the unloaded speed is 180 deg/s (u 0.907; fails at 221.8, u 1.05), and with 0.5 kg at 221.8 deg/s (0.864). It fits the pocket today (+0.7 mm) and leaves 8 mm of fall travel. Nothing smaller carries any payload. For roll the same unit is u 1.121 at ratio 4.37.

## Next steps, in order

1. Rewrite `package/claims.md` as round 2 from the data above (keep claim ids; fix C1, C2, C3, C6, C11 to C13, C15, C17, C19, C20 to C25; add yaw unchanged and open, pursue/park/drop per candidate, smallest closing change, smaller pitch motors).
2. Update `fig_layout.py` to the new keys, redraw, look at it.
3. Write `responses/response-1.md`, update `ledger.md` and `status.json`, `fy agents status-check`, commit, push.
4. Round 2: `python tools/fy agents package dg-016-shoulder-rework --include data/envelope/cache/thorax.npz --include data/envelope/cache/upper_arm_R.npz`, pass the printed prompt verbatim to a fresh Sonnet subagent (about 25 min), `fy agents collect dg-016-shoulder-rework --round 2`, commit review, prompt, manifest.
5. `report.md`, `docs/memos/memo152-shoulder-rework.md`, the one page at the project's review shelf (`holiday-window/review-shelf/memo152.md`) with `package/figures/layout.png`, status phase `j2-awaiting-joe`, `fy agents verdicts`, push, one message to Joe.

Setup in a fresh container: `python -m venv .venv`, install `requirements.txt`, `python tools/fy envelope cache pull`.
