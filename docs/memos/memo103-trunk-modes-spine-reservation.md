# Memo 103: trunk modes and the spine reservation (research goal dg-003-trunk)

STATE: base 0db9491cf9d3 | brief architecture sha256:4919c5693a8f, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3524/3612 | dirty no

Branch `claude/project-thread-hkay5v`. Daedalus (researcher) on Fable in the cloud, refereed by Athena on Sonnet over three rounds. The run was
autonomous under Joe's rule of 2026-12-09: no questions mid-run, Joe reviews the product. The product is two **proposed** decision records
(`decisions/0005-trunk-modes.md`, `decisions/0041-spine-reservation.md`), this memo, and the Fusion hand-over in
`experiments/dg-003-trunk/package/`. Nothing in the model, the sim, the sheet or `tools/` was changed.

## Decision summary

**Where the spine modules go.** The three reserved modules fit best in the chest, lying sideways: 48 mm clear of the skin, where today's
placement has 14 mm. Today's chest placement also breaks the shoulder rule (it touches the space the shoulder joint needs), so it has to move in
any case. The hips and belly stay free. The one thing given up is a straight open column from the waist to the neck.

**How the trunk walks.** Of the three trunk behaviours the repo has, v1 should walk with the waist joint cancelling the hips' side-to-side roll
and twist (`counter_rotate`). Holding the spine rigid loads the side-bend actuator five times as much for nothing.

**What the waist actuators must carry today:** about 121 N m forward-back, 38 N m side-bend, 5 N m twist at a fast walk. Side-bend and twist each
fit one AKH70-48. Forward-back does not fit one.

**The finding worth your attention.** In every trunk behaviour the repo has, the chest nods forward and back with the hips at each step, and
forcing it to do that is what costs 120 N m. If the forward-back joint instead holds the chest steady, my model says the load halves, to 55 to
63 N m. Nothing independent confirms that yet. One small code change and one gait run on your PC would.

| The number | Value | Compare with |
|---|---|---|
| Skin clearance of the modules, chest, sideways | 48.0 mm | 14.2 mm today; 5 mm minimum |
| Gap to the shoulder's keep-out | 28.9 mm | 5 mm rule; today's placement is 0.2 mm inside it |
| Density the rest of the chest must carry | 1.04 kg/l | 1.18 with nothing reserved; pelvis option 1.70 |
| Side-bend load, counter-rotating / human-like | 22 / 38 N m | 113 N m rigid |
| Forward-back load, any current mode | 120 N m | 55 to 63 N m if the chest is held steady (unconfirmed); 16 N m standing |
| One AKH70-48 | 74 N m continuous, 222 N m peak | forward-back needs 181 N m of repeatable peak today |

**Decisions for you** (each record lists its points D1, D2, ... to accept, amend or decline):

1. **Record 0041, spine reservation.** Recommended: accept. Chest, sideways, at the positions in the record (arrangement `t3` in the hand-over).
   The alternative if you want a straight corridor to the neck is `tp`: a pair in the chest and one in the pelvis, 28 mm of clearance.
   Added after the hip run answered: `tp`'s pelvis module does not fit beside the hip layout that run recommends (5 mm short, by its own
   first-pass numbers), so choosing `tp` means changing the hip layout. The chest-only arrangement is the one the hip needs.
2. **Record 0005, trunk modes.** Recommended: accept. Walk in `counter_rotate`; size on 121 / 38 / 5 N m today; revisit the forward-back number
   when the steady-chest mode has been run.
3. **Run the steady-chest check now?** Recommended: yes, before the waist-joint concept starts. It decides whether forward-back needs one actuator
   class or two. It is one builder brief plus `fy gait walk_treadmill --write-extract` on the PC.
4. **Which frame do trunk parts live in?** Two accepted records disagree (below, finding 9). Recommended: keep what the tools and the workbench do
   (plain translation) and amend record 0040's D5. The module positions here are given against the skin, which both agree on.
5. **Is the reserved volume for v2 only?** Recommended: yes for now; let the waist-joint concept ask for it if it needs it.

**What would change these conclusions:** the steady-chest run coming out above 63 N m (then forward-back stays a two-actuator problem) or well
below 55; a vendor figure for the AKH70-48's repeatable peak torque (83 N m or more makes one unit enough with the chest held steady); the hip
work claiming or freeing pelvis volume; you wanting the neck corridor.

## For the Fusion session

Start with `experiments/dg-003-trunk/package/HANDOVER.md`. It lists the files, the frame and five arrangements (`t3`, `tp`, `m2p`, `t3t`, `p3`) as
ready parameter rows (`sp_<id>_m<n>_x/_y/_z`, written as `hjc_x + ...` and `cjc_z - ...` so they follow the hip-position change of record 0047).
The trunk skin and the 5 mm shell as meshes are in the project files (`dg-003-trunk/trunk_skin.obj`, `trunk_shell.obj`), not in the repo.
The CAD workbench thread reports you are switching the workbench to ISB axes (y up, z right); the files ending `_isb` are the same data for that
workbench, and HANDOVER.md says which to use. **None of it has been opened in Fusion.** The first import is the test. If you place modules by hand, send the three centres and axes back and
they can be scored in seconds.

## Findings

1. **Today's chest placement touches the shoulder's keep-out.** Module 2 is 0.20 mm inside adr-0025 D8(a)'s axial channel and module 3 is
   0.39 mm outside; the rule asks 5 mm. (`run_b1.py`; claim C2, upheld.)
2. **Sideways modules fit the chest with 48 mm of margin.** Midline module at (28.44, 0, -227.5), pair at (3.94, ±43.57, -134.0) in the skin
   frame; pair gap 5.6 mm; shoulder channel 28.9 mm; clavicle member radius untouched at 13.36 mm; thorax rest density 1.043 kg/l. Cost: free
   column from the LSJ to the CJC 0 mm, and the midline module lies across the thorax part of the sculpt-stance spine line. The lumbar part of
   that line stays 51.9 mm clear. (C3, upheld.)
3. **The pelvis is the worst body for them.** 1.70 to 1.84 kg/l for the rest with modules, 1.85 with none. My 1.5 kg/l bar fails it either way, so
   the bar says nothing; the comparison with the chest does. The hip goal also reports that main's pelvis pair sits above each hip joint. (C4.)
4. **A corridor to the neck costs margin.** Keeping modules 28 mm off the whole spine line leaves no all-chest arrangement; the best split has
   28.3 mm of margin and one pelvis module. The skin itself is within 11.4 mm of the spine line at the neck. (C5, C6, C7.)
5. **Two ideas that failed.** Modules coaxial with the waist joint pass 12.5 mm through the skin. The belly holds one module at most by mass, and
   that one sits on the spine line. (C8, C9.)
6. **Rigid costs five times the side-bend load of counter-rotating.** 113.3 against 22.1 N m p95 at 1.6 m/s; 43.6 against 8.0 N m RMS. The
   human-like reference in the repo sits between, at 38.0. (C13, C22, C25.)
7. **Forward-back is 120 N m in every current mode, and most of it is the chest being made to nod with the hips.** Gravity alone 29.8 N m,
   plus the hips' linear acceleration 58.8, plus their rotation 119.4. Holding the chest's pitch: 55.5 N m (57.3 with human-like roll and yaw,
   62.9 at 80 % tracking). Model only. (C14, C23, C24; the sizing answer built on it, C26, was weakened by the referee.)
8. **Whether one AKH70-48 is enough for forward-back depends on one vendor number.** adr-0009's rule compares 1.5 x p95 with the repeatable peak
   torque and defaults that to the continuous rating (74 N m): u = 2.45 today, 1.13 to 1.27 with the chest held. Against the catalogue peak
   (222 N m) everything passes. A two-actuator differential for forward-back and side-bend sits at 1.31 / 1.22 today and 0.65 to 0.83 with the
   chest held. (C15, C16, C17.)
9. **Two accepted records place trunk parts differently.** adr-0007 D9 (and the envelope tools, and the workbench) translate the zero-pose
   frames. adr-0040 D5 says parts are placed in the frames posed by the sculpt stance. They differ by 22 / 59 / 81 mm in x at the LJC / TJC /
   CJC. Everything here is judged against the skin and handed over by the first convention, with skin outlines in the same frame.
10. **The package reproduces the pipeline.** Rigid torques to 2e-5 N m of the exported ones; every p95 and maximum of the committed extract for
    all three modes to 0.0004 N m; standing 16.154 against 16.15 N m. (C12, C21, C22.)
11. **Record 0047's hip move barely matters here.** Mode rows move 1.2 N m at most (first-order check); the modules do not move in the skin;
    clearances to the lumbar spine line change (chest 51.9 to 51.5 mm, pelvis option 28.7 to 15.3). (C20.)
12. **The human comparison is weak and unverified.** One table (Sibson et al. 2024, Sci. Rep. 14:234, Table 4). Side-bend RMS: human 7.6 to
    9.7 N m, between my steady mode (6.8) and the human-like reference (11.2 to 13.4). Forward-back RMS is 1.7 to 1.9 times the human value in
    the best mode. Twist is not comparable (no arm swing in the model). The referee could not open the paper in any round. (C19, untested.)

## What the referee said

Final table (review 3, in `experiments/dg-003-trunk/report.md` unedited): 24 claims upheld, 3 weakened, 1 untested, none refuted. Weakened:
the two mode answers (C25, C26: my walking mode and my sizing row contradicted each other, and the forward-back row has no independent check)
and the hand-over (C28: untested in Fusion; "mesh frame" means the envelope cache frame, not raw MakeHuman coordinates). Records 0005 and 0041 were
written after that review and to it: 0005 sizes on the current modes and keeps the steady-chest number as a finding with a trigger.

## Tolerances and design numbers I chose

- 1.5 kg/l "promising" bar for rest density: [design], set before any run; it turned out not to discriminate (finding 3).
- 28 mm spine tube radius (a 56 mm corridor): [design], used only to explore the corridor trade; not a gate of the ticket or of record 0041.
- Breast cap: the midline front skin at each height, [design]; it never bound (nearest module 18.8 mm behind it).
- 80 % and 50 % tracking rows: a sensitivity, not a controller model.
- Search step 2 mm coarse, polish to 0.5 mm; scores by the oracle at 1 mm. The shoulder gap was rechecked at 0.02 mm: 0.008 mm difference.
- No tolerance was changed after seeing a result.

## My mistakes

- The goal ticket's test for a "promising" mode used the catalogue peak torque where adr-0009 uses the repeatable peak. Every mode passed it, so it
  decided nothing. I kept the ticket as written and reported both.
- I proposed sizing on the steady-chest mode's side-bend row without checking the human-like reference the repo already holds; the referee found
  it (38 against my 23 to 30 N m). Then my walking mode and sizing row disagreed with each other; the referee found that too.
- The first claims file omitted the free-column score of the chest arrangement (0 mm), and one committed data file was stale.
- The first human comparison used two different statistics and left out the axis that disagreed.
- I guessed in planning that today's chest placement sat in the breast volume. It does not.
- One scratch file was first created with a shell heredoc, against rule 1, and rewritten with the editor at once.

## Tests

- `python -m pytest experiments/dg-003-trunk/tests`: 17 passed.
- Baseline `fy test` on this branch before any file outside `experiments/` and the ticket changed (cloud, 2 workers, cold cache): 3524 passed,
  15 failed, 73 skipped in 202 files, 3759 s. The 15 are in `test_bias` (2), `test_characterization_file`, `test_drives_shoulder` (g6),
  `test_shoulder_packaging` (g5), `test_thread_csv`, `test_thread_hook`, `test_ui_graph` (3), `test_ui_impact` (2), `test_ui_library`,
  `test_ui_why` (2); none is under `experiments/`. Memo 99b lists 14 reds on main on the PC; I did not match them one by one.
- `fy test` on the records, this memo and the hand-over (cloud, 2 workers; a container restart made every file rerun): 3524 passed, 15 failed,
  73 skipped in 202 files, 3586 s. The 15 failures are the baseline's 15, the same test ids in the same 10 files; nothing new is red. `fy state`
  after it reran 15 files (the 10 with failures and the 3 the tracer cannot follow among them) and reused 187 (STATE line above).
