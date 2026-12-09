# dg-004-ankle: ledger

Daedalus's attempt log. Athena never reads it.

## P1 (cloud, about 50 min)

- Deviations from the charter, forced by the dispatch and the harness, as in dg-002-knee: the branch is `claude/project-thread-tpodhk`, not
  `exp/daedalus-dg-004-ankle` (the session may push to no other branch); J1 answered by Daedalus under Joe's standing rule; the final memo is
  `docs/memos/memo105-*.md` and a PR against main is Joe's review vehicle. The branch is stacked on the knee goal's branch (PR 102, head ef30586),
  because the knee's package and proposed records are inputs and are not on main yet.
- Model-mix trial (Joe, 2026-12-09): Fable plans, prunes, judges, words claims and reviews; Opus subagents write the scripts from briefs. Every
  delegation is logged below with what came back and what was reworked.
- No PC job needed: the hip goal's export (`exp/daedalus-dg-001-hip-arch` at 38013596, `package/data/trials_walk_treadmill.npy`, 1285 strides x
  100 frames x 66 channels) already holds both ankle hinges' angle, speed, method A torque and the dataset's moment per kg, with stance flags. It
  has no ground force channel, so a centre-of-pressure bound on inversion torque cannot be computed from it.
- P1 numbers were my own inline pass over that file (not committed as a script); `proposal.md` quotes them and P2's a1 replaces them.
- Surprise against the knee: bases A and D differ by 4 to 6 % at the ankle (41 % at the knee). The basis question is nearly moot here; the
  unverified inversion torque (47 to 50 N m at the instant of the plantarflexion peak) is the demand question that matters.

## P2 (cloud, about 200 min)

- Eight Opus delegations, each from a written brief, tests first: (1) trial extraction, `anklelib`, a1 demand; (2) a2 catalog screen;
  (3) a3 fit survey and `anklegeom`; (4) a4 lever (A3, A4, A5); (5) a6 spring; (6) a5 tandem; (7) a7 slider-crank; (8) a7's three
  referee sections in round 2. About 120k to 236k tokens and 4 to 51 minutes each, 1.43 M tokens in all. No code was rewritten by me.
- Brief errors of mine that the agents caught: push-off loads the rod in tension, not compression (a4); standing is 0.30 N m from
  `stand_static`, not 1.8 from `hold_pose` (a6); no heel pin pair exists at 20 mm either side (a3).
- My P1 estimate that one RI85-PH passes at a ratio near 50 was wrong: 1.18 (D), 1.34 (A).
- Every approved approach failed by the time a2, a3 and a4 were back: modules on demand, single kits on demand or fit, pairs on fit.
  The tandem (n kits on one shaft) was my addition at that point, as a variant of A3; then the trunnion cost it the fit (4.49 mm), and the
  fixed screw with a connecting rod was the second addition. Both are outside the proposal's list and are flagged in the memo.
- The spring grid was widened twice toward the preloaded bias spring after results. Disclosed in C12; the spring is rejected.
- Agents run in parallel shared 4 CPUs: a2 and a6 took about 20 min of compute instead of 8.
- Three agents used a heredoc or sed once against the brief and verified the edit themselves.
- The stairs source was not obtained (two rate-limited fetches). The row is open.

## P3 (four rounds, about 140 min)

- Round 1: 13 upheld, 5 weakened (C4, C7, C9, C12, C15), all wording or coverage. Fixed by rewording and by a7's `ie_range`,
  `no_knee_keepout` and `threshold_sensitivity`; C19 to C21 added.
- Round 2: 19 upheld, 2 weakened (C19: the spikes are not the binding samples; C20: no second drive was placed beside the tandem).
- Round 3: 20 upheld, 1 weakened (C20: I quoted 9 to 19 mm from a rounded table; the json gives 13.2 to 18.7 and 7.2 to 11.7).
- Round 4: 20 upheld, 1 weakened (C20: the phrase "beside an 80.5 mm body" matches no computed case; the hinge is not designed). Cap.
- The session stalled about 90 minutes on an API error between rounds; nothing was lost.

## P4 (about 60 min)

- C20's phrase reworded after the cap. No referee has read the rewording.
- Record 0016 written as proposed. Three of its figures first came from the wrong reference (n = 4 picked on D instead of on A) and were
  corrected against `out/a7_slider.json` before the commit: ratio 32 to 46, 133 N m continuous and 398 N m at T_rep at neutral.
- Athena's open items outside the claims are carried into the report's next checks (stride window edge, structure section on the rod's own
  line, the [est.] housing).
