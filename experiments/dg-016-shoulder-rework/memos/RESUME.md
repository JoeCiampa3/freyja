# dg-016-shoulder-rework: resume note

State when written: P2 done, P3 (Athena) starting. Branch `claude/project-thread-bkynml`, memo 152, no pull request (overnight rules).

- Setup in a fresh container: `python -m venv .venv`, install `requirements.txt`, `python tools/fy envelope cache pull`.
- Run order: `package/scripts/p1_numbers.py`, `scorecard.py`, `layout.py`, `fig_sections.py`, `fig_layout.py` (`ball_socket.py` is the helper's, 7 min).
- Claims: `package/claims.md` (C1 to C25). Lead layout: two AKE80-8 inside the ribs on open cables. Verdict: no layout takes a motor out of the ribs at today's shape.
- Referee loop: `python tools/fy agents package dg-016-shoulder-rework --include data/envelope/cache/thorax.npz --include data/envelope/cache/upper_arm_R.npz`, pass the printed prompt verbatim to a fresh Sonnet subagent, then `fy agents collect dg-016-shoulder-rework --round N`, answer in `responses/response-N.md`, `fy agents verdicts`.
- Still to do after the last round: `report.md`, `docs/memos/memo152-shoulder-rework.md`, the one page at the project's review shelf (`holiday-window/review-shelf/memo152.md`) with `package/figures/layout.png`, status phase `j2-awaiting-joe`, push.
