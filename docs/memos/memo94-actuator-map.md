STATE: base a7a0de526080 | brief architecture sha256:686e416885e1, ariadne sha256:80f142218342 | snapshot sha256:830c0525744a | tests 3267/3362 | dirty yes

**About this line.** Dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. Tests: `fy state` ran 29 files and reused 160 (3267 passed, 1 failed, 94 skipped of 3362). The one failure is `tests/test_thread_csv.py::test_gs5_every_recorded_hash_still_matches`, which fails on main before this brief (T0; the pipeline guards brief owns it). `fy test --all` was not run: no brief asked and no TRACE HOLE was reported.

# Memo 94: actuator map brief: the drive files, the map generator and the shoulder's drive

Brief: `docs/briefs/ariadne/actuator-map-brief.md` (sha256 prefix `80f14221834217cf`, LF; matched the prompt). Run in a Linux cloud session on Joe's choice (2026-12-06), after PRs 82 and 85 merged. The prompt carried five rulings the brief predates; they are quoted where they apply. Memo number 94 as the coordinator assigned it (92 is held by the pipeline guards run, 93 is PR 85's).

## Decision summary

**The map works, and the shoulder has its first generated actuator map.** `fy drive map jnt.shoulder` turns `demand.json`'s gimbal-axis trials into torque and speed at each actuator's own output: pitch and roll through their Bowden cables, roll through its preloaded pair, yaw provisionally direct. Every gate the brief set passes. One finding changes how far memo 86's roll and pitch margins can be trusted, and needs your ruling.

| Number | Value | Reference |
|---|---|---|
| G3: gimbal reproduces memo 72 from MuJoCo's hinge torques | 3.7e-14 N·m worst; rates 2.9e-15 rad/s | tolerance 1e-6 N·m and 1e-9 rad/s |
| Roll preload needed (D5(a), both basis rows) | **265.4 N**; proposed 270 N, least slack margin 4.6 N | memo 86 sized the cable at the no-preload tension τ/r |
| Roll taut-side tension at 270 N | 535.4 N at the capstan; 755 N (μ 0.10) and 1012 N (μ 0.20) at the drum | 2.5 mm D12 DM20, 8200 N, safety factor 3: 2733 N allowed |
| Port ratio, efficiency (nominal / bound μ) | pitch 1.689, η 0.638 / 0.428; roll 1.456, η 0.709 / 0.529; yaw 1, η 1 | memo 86: N 1.6885 (pitch), 1.4556 (roll) at μ 0.10 |
| Roll port torque range, loaded | −15.08 to +4.68 N·m nominal; −20.20 to +6.27 N·m bound | memo 86 roll hold at the actuator 11.69 N·m |
| **Omitted: preload friction in the roll conduit** | up to **3.2 N·m (μ 0.10), 6.7 N·m (μ 0.20)** at the roll drum | 21 % and 33 % of the roll port's peak |

Decisions for you, each with my recommendation:
1. **Approve the shoulder drive file's values** (Result 5 lists every one). Recommend approve, with the preload at 270 N.
2. **Preload friction (finding 1).** The Bowden element, like the packaging screen before it, carries one strand's tension. With a 270 N preload both strands rub, and the drum needs up to 2 P r_drum sinh(μ Σθ) more: 3.2 N·m at μ 0.10, 6.7 N·m at μ 0.20 on roll. adr-0035 D6(c) makes any roll or pitch sizing row with less margin than that "within the friction bound". Recommend a one-element follow-up: give `bowden` an optional preload and map the pair exactly (it is closed form, no new physics), rather than carrying the bound. That is a change to an admitted type, so it is yours to ask for.
3. **Pitch's cable.** The brief's pitch chain has no cable pair, so pitch carries no preload. If pitch is also a closed loop (a Bowden pull cable cannot push), it needs a `cable_pair` like roll, and the same friction bound (3.8 / 8.3 N·m at a 270 N preload). Recommend adding a `cable_pair` to pitch once you confirm it is a closed loop.
4. **Recurrence.** Both basis rows are marked recurring, as my proposal; the shoulder has no load-basis record to say so. Recommend accepting, since everyday arm motion is the basis's meaning.

What would change the conclusion: a sourced conduit μ above 0.20; the bench showing the preloaded Bowden pair behaves otherwise than the capstan equation per strand; a demand regeneration that adds rows (the map covers only the two basis rows).

## Findings

1. **The preload's conduit friction is omitted, and it is large.** (Decision 2.) The element and memo 86's screen both model one strand at tension F = τ / r_cap. A preloaded pair with both strands taut needs, at the drum, r_drum (F cosh(μΣθ) + 2 P sinh(μΣθ)) rather than r_drum F e^(μΣθ): more by r_drum sinh(μΣθ)(2P − F) ≥ 0, at most 2 P r_drum sinh(μΣθ) at F = 0. With P = 270 N, r_drum 20.147 mm and Σθ 167.55°: 3.227 N·m at μ 0.10 and 6.732 N·m at μ 0.20. The drive file states it under `omits` (adr-0035 D6(a)). Memo 86's roll utilizations (0.34 / 0.40) and pitch's (0.66 / 0.81) do not include it; pitch at μ 0.20 has 0.19 of margin, which a bound of this size could consume.
2. **The model's own shoulder chain is singular at 90° of abduction, and the abduction strokes pass through it.** The hinges compose as fe (−y), aa (+x), ier (+z); at aa = −90° the first and third axes align. Three samples per case sit on it exactly (σ_min of the hinge matrix 0.0, `checks/gimbal/*/hinge_chain_singular_samples`), and hinge rates near them are unbounded for a finite arm speed. That is why demand must enter at the gimbal's output (adr-0035 D4), not only a convenience: hinge-side trials of these strokes do not exist. The gimbal itself is far from singular: σ_min(A) ≥ 0.318 over every sample, per-axis gains 1.0 to 2.283 (memo 72: 2.28).
3. **demand.json keeps no joint angles.** It stores τ and q̇ per sample, not q. The adapter recomputes q from each stroke's definition through `shoulder_demand.Stroke` and checks it reproduces the stored q̇: worst difference 4.9996e-5 rad/s against the half-step of demand.json's 1e-4 rounding (5.0e-5, plus 1e-9). It passes, with almost no room, which is what rounding predicts. τ and q̇ entering the map are the stored values.
4. **No sample is singular** (the brief's watch item): σ_min(A) ≥ 0.318 in both cases; memo 72's folded-arm region is not in the trials.
5. **No trial has hinges sampled at different instants or a missing Δt.** All three axes share the s grid; Δt = T_s / 100 per stroke.
6. **The static hold is not a mapped case.** demand.json's static values are per-axis maxima over R, not simultaneous samples of the three axes, so they cannot enter a coupled map (adr-0009 D2(a)). The hold needs simultaneous samples (a pose grid) before it can.
7. **The pre-existing failure** `tests/test_thread_csv.py::test_gs5_every_recorded_hash_still_matches` fails on main before this work (T0); the pipeline guards brief owns it.

## Result 1: the gimbal reproduces memo 72 (G3)

Five orientations drawn inside the model's shoulder ranges (seed 11), elbow at 0 and 90 degrees, set through `shoulder_fe_right`, `shoulder_aa_right` and `shoulder_ier_right` in MuJoCo with contacts and constraints off:
- the element's own model-chain orientation against MuJoCo's `xmat`: 2.4e-16;
- MuJoCo's `qfrc_inverse` on the three hinges, mapped through `gimbal` (τ_q = J⁻ᵀ τ_hinge), against `shoulder_demand.py`'s a_j · M at rest: **3.7e-14 N·m** (tolerance 1e-6);
- a random humerus angular velocity's hinge rates mapped (J θ̇) against A⁻¹ ω: **2.9e-15 rad/s** (tolerance 1e-9).

This admits `demand.json`'s trials at the gimbal's output (adr-0035 D4); the drive file names the test under `admitted_by`.

## Result 2: per port, ratio and efficiency over the trials, and the rows covered

The map covers two `demand.json` speed rows, the basis rows of `data/shoulder/inputs/packaging.yaml#/speed_rows`: **loaded, 180 deg/s with the design payload (1 kg)**, and **unloaded, 331.8 deg/s with none**: 94 trials each (47 strokes × elbow 0 and 90), 101 samples per trial, 18,988 samples per axis. Not mapped: 221.8, 360, 540 and 720 deg/s, and the nominal payload. They are in `demand.json` and become cases by adding them to the drive file.

| Port | Chain | Ratio (actuator / joint speed) | η nominal (μ 0.10) | η bound (μ 0.20) | Port torque, loaded, nominal | bound |
|---|---|---|---|---|---|---|
| pitch | `pitch_bowden` | 1.6885 (constant) | 0.6379 | 0.4284 | −5.28 to +9.54 N·m | −7.87 to +14.21 N·m |
| roll | `roll_pair`, `roll_bowden` | 1.4556 (constant) | 0.7091 | 0.5293 | −15.08 to +4.68 N·m | −20.20 to +6.27 N·m |
| yaw | `yaw_direct` (provisional) | 1 | 1 | — | −6.01 to +0.98 N·m | — |

Unloaded: pitch −2.88 to +8.06 (bound −4.29 to +12.00), roll −12.84 to +5.14 (bound −17.21 to +6.88), yaw −3.19 to +1.42 N·m. Speeds at the ports: pitch 0 to 12.02 rad/s loaded, 0 to 22.15 unloaded; roll −4.11 to +3.34 and −7.58 to +6.15; yaw −4.51 to +6.40 and −8.32 to +11.79 rad/s.

Every ratio is constant because every element downstream of the gimbal is linear; the pose dependence lives in the gimbal (per-axis rate gains 1.0 to 2.283 over the samples).

## Result 3: the roll preload

- Required by adr-0035 D5(a) over every sample of both recurring cases: **265.42 N** (max |τ₂| = 15.567 N·m at r_cap 29.326 mm).
- Proposed: **270 N** (the requirement rounded up to 10 N); least slack-side margin 4.58 N.
- Taut-side tension at the worst sample: 535.42 N at the capstan. Through the conduit to the drum, on one strand: 755 N at μ 0.10 and 1012 N at μ 0.20 (× e^(μΣθ) / η_cap).
- Memo 75's cable (Marlow D12 DM20, 2.5 mm, 8200 N spliced) at its safety factor 3 allows 2733 N: utilization 0.37 at μ 0.20. memo 86's own worst for the placed roll unit was 1002.9 N (μ 0.20). The preload does not raise the peak: at the least preload the taut side carries P + |τ|/2r = |τ|/r, what the no-preload screen assumed. It does keep both strands at ≥ 4.6 N everywhere, and it is what creates finding 1's friction.
- A preload mutated to 0.99 of the requirement fails the check (G6).

## Result 4: the friction variants

| Element | Case | bound − nominal, |τ| at the port, driving (max) | driven (min) |
|---|---|---|---|
| pitch_bowden | loaded | +4.67 N·m | −0.66 N·m |
| pitch_bowden | unloaded | +3.94 N·m | −0.49 N·m |
| roll_bowden | loaded | +5.12 N·m | −0.95 N·m |
| roll_bowden | unloaded | +4.36 N·m | −0.76 N·m |

The bound is never below the nominal where the actuator drives, nor above it where driven (G7: order violation 0.0 in every case). The roll pair and the gimbal carry no friction; yaw's `direct` none.

## Result 5: every parameter in `drives/jnt.shoulder.yaml`, for approval

| Element | Parameter | Value | Address or source |
|---|---|---|---|
| gimbal | u1 | (−0.43809, −0.57088, 0.69439) | `data/shoulder/axis_search.json#/basins/1/u1` |
| gimbal | hinge_axis_1..3 | (0,−1,0), (1,0,0), (0,0,1) | `thread/derived/jnt.shoulder.json#/hinge_axes/shoulder_{fe,aa,ier}_right/axis` (the model's own) |
| pitch_bowden, roll_bowden | r_cap | 29.326 mm | `data/shoulder/packaging.json#/capstan/r_max_mm` (memo 70's disc rule) |
| pitch_bowden | r_drum | 17.368 mm | `packaging.json#/chest/pitch/candidates/1/rescreen/on/best/r_cap=29.33|mu=0.10/r_drum_mm` (memo 86, placed AK10-9) |
| pitch_bowden | bend | 228.18° | same row, `bend_deg` (151.622° fixed + 76.56° at P) |
| roll_bowden | r_drum | 20.147 mm | `packaging.json#/chest/roll/candidates/0/rescreen/on/best/r_cap=29.33|mu=0.10/r_drum_mm` (memo 86, placed AKE90-8) |
| roll_bowden | bend | 167.55° | same row, `bend_deg` (61.622° fixed + 105.93° at P) |
| both bowdens | capstan_efficiency | 0.95 | `data/shoulder/inputs/packaging.yaml#/capstan/efficiency/value` ([design, packaging brief]) |
| both bowdens | mu | 0.10 nominal, 0.20 bound | `packaging.yaml#/bowden/mu/value/0` and `/1` (source_needed in its home) |
| roll_pair | radius | 29.326 mm | as r_cap |
| roll_pair | preload | **270 N** | typed: [design, this brief's proposal] D5(a)'s requirement rounded up to 10 N |
| yaw_direct | — | — | provisional: the yaw concept is open |

Prompt ruling 3 asked for every value that differs from memo 75's: memo 75 placed the AKE90-8 on pitch and gave no pitch drum; its roll ran at 360 / 720 with its own placement. Every Bowden value above (r_drum, bend) is memo 86's placement; r_cap (29.326 mm), η_cap (0.95) and μ (0.10 / 0.20) are unchanged since memo 75. Both r_drum values are memo 86's nominal-μ optimum; at μ 0.20 memo 86 picked different drums (17.502 roll, 14.246 pitch). The drive holds one geometry (adr-0035 D3: no committed variants), so the bound variant is the μ 0.20 friction on the μ 0.10 drum. The addresses index the candidate list (`candidates/0`, `/1`): a packaging rebuild that reorders it makes the map stale by hash, not silently wrong.

## Gate table

| Gate | Where | Measured | Tolerance | Result |
|---|---|---|---|---|
| G1 power balance | every type on fixtures; every shoulder sample | fixtures within tolerance (asserted per type, both variants); shoulder 4.5e-16 rel. worst (`checks/power_balance`) | 1e-9 rel. | pass |
| G2 round trip | gimbal on the D3 grid (681,345 orientations); ballscrew on its grid | gimbal 1.3e-14 (orientation), 3.0e-14 rad (angles, 70 lock poses excluded); ballscrew ≤ 1e-12 rad | 1e-12 | pass |
| G3 gimbal vs memo 72 | 5 poses × 2 elbows | 3.7e-14 N·m; 2.9e-15 rad/s | 1e-6 N·m; 1e-9 rad/s | pass |
| G4 identity | direct | exact | 0 | pass |
| G5 ballscrew | fixture grid −60 to 100°, 0.5° | ratio vs closed form ≤ 1e-12 rel.; Jacobian vs central difference (step 1e-6 rad) ≤ 1e-7 rel.; F L / 2π = τ to 1e-12 | as brief | pass |
| G6 preload | roll, 18,988 recurring samples | margin +4.58 N at 270 N; 0.99 × requirement fails | ≥ 0 | pass |
| G7 friction variants | both Bowdens, both cases | order violation 0.0 | none | pass |
| G8 mirror | gimbal, 400 random poses | left = right to ≤ 1e-12; mirrored axes = the model's left axes exactly | 1e-12 | pass |
| G9 mutations | every type: sign flip, transposed Jacobian | each fails G1 (> 1e-3), except the transposed identity of `direct` and `cable_pair`, which is vacuous (J = 1) and recorded as such | — | pass |
| G10 determinism | the shoulder map | two builds byte-identical (`fy test --all` only); committed = fresh build | bytes; float noise across platforms | pass on Linux; the Windows check is pending |

## Tolerances and constants I chose

- `mapper.G1_ABS` = 1e-12 W: the floor of G1's relative residual where both powers are numerically zero (a static hold, a zero torque). The map's powers are 1e-3 W and up where they are not zero.
- `mapper.ROUND`: the map keeps θ to 1e-9 rad, ω and τ to 1e-7, tensions to 1e-5 N. `demand.json` already rounds τ and q̇ to 1e-4, so these lose nothing; G1 is computed before rounding.
- `shoulder_adapter.QDOT_ROUND` = 0.5e-4 rad/s plus 1e-9: half of `demand.json`'s rounding step, the most two exact computations of one rate can differ after it. `T_REL` = 1e-9: `demand.json` writes T_s to 10 significant digits.
- `gimbal.LOCK` = 1e-12: cos of the model chain's middle angle below which its inverse takes the locked branch (an exact 90° pose of the grid). `gimbal.SINGULAR` = 1e-6, the brief's.
- Test seeds and grids: G3 seed 11 (the demand script used 0 for its own G3); fixture states seed 5, 7 and 13, 257 to 400 samples; the ballscrew grid −60 to 100° at 0.5°. Chosen before any run.
- The ballscrew fixture: a = 40 mm, θ₀ = 20°, pivot (80, −95) mm, lead 2 mm, η_s 0.9, all [design, fixture]. My first pivot, (−120, −25) mm, put a dead centre inside the grid, so h was not invertible there; I moved the pivot to keep the grid on one side of both dead centres (stated in the test), not to make a number pass.
- The G9 "transposed Jacobian" for a one-coordinate element multiplies by J instead of dividing (the transpose-for-inverse confusion of the n-dimensional case). For J = 1 it changes nothing; `vacuous_mutations` records that for `direct` and `cable_pair`.

## What the files are

- `tools/drives/`: `elements.py` (the formulation, the registry, `direct`, `fixed_ratio`), `gimbal.py`, `cable.py` (`bowden`, `cable_pair`), `ballscrew.py`, `drivefile.py` (loader and validity), `adapters.py` (`trials/1`) and `shoulder_adapter.py` (`shoulder-demand/1`), `mapper.py`, `cli.py`. `fy drive validate|map <joint id>`.
- `docs/schemas/drive-1.schema.json`, `drive-map-1.schema.json`; CONVENTIONS sections 2 and 8 (T1's commit, rule 7).
- `drives/jnt.shoulder.yaml` (authored, a proposal) and `data/drives/jnt.shoulder.json` (generated, 3.5 MB, 1087 lines: each kinematics row and trial on one line).
- Tests: `test_drives_core.py`, `test_drives_gimbal.py`, `test_drives_cable.py`, `test_drives_shoulder.py`, `test_drives_ballscrew.py`; `test_fy.py` gained the `drive` dispatch.

## My mistakes

- I wrote `tools/drives/cable.py` before `tests/test_drives_cable.py`, and `ballscrew.py` before running its test once to watch it fail (I ran it after, without the module, and all 9 failed). Rule 1 asks for the test first; for T3 the order was reversed.
- I wired `fy drive` into `tools/fy/cli.py` before adding its dispatch test to `test_fy.py`.
- While the first full `fy test` ran, I edited `tools/fy/cli.py`, `tests/test_fy.py` and briefly `CONVENTIONS.md` in the same tree, so that run's records did not describe the tree I first committed. I reverted those files and reran `fy test` for the CLAUDE.md commit.
- Two of my own tests were wrong on first run (a trial-level key that lives on the kinematics row; a G6 rare-case fixture whose "recurring" torque needed more than its preload) and one fixture had parameters in the wrong argument; fixed in the tests, not the code.
- My T2 commit message first said 13 tests passed in `test_drives_gimbal.py`; it is 10. I amended the message before pushing.
- My first `hinge_ik` returned garbage at the model chain's exact 90° lock (G2 failed by 1.73 there); fixed with the locked branch.

## Questions for Joe

1. Approve the drive file's values (Result 5), the 270 N preload included?
2. Map the preloaded Bowden pair exactly (finding 1, decision 2), or carry the bound and apply D6(c)'s flag?
3. Is pitch's Bowden a preloaded closed loop (decision 3)? If so, pitch gains a `cable_pair` and a preload.
4. Accept both basis rows as recurring (decision 4)?
5. Should the information rows (221.8, 360, 540, 720 deg/s) become mapped cases, marked rare or information, or stay out of the map?

## Test economy observations

- Removing a file from `tests/`, or a top-level directory from the repo, invalidates nearly every record ("tests/test_drives_core.py disappeared", "drives disappeared"): my reverting of work-in-progress files for the first commit made `fy test` rerun 118 of 184 files, 57 minutes, 3436 s of it `test_envelope_arm_independence.py` alone on 2 workers. Adding a test file did not: T1 to T5 each reran 27 to 52 files in 1.4 to 7.2 minutes.
- A background `fy test` stopped by this session's 30-minute limit lost the records of the 117 files it had finished; the next run reran them. Records are written only at the end of a run.
- `tests/test_ui_render.py::test_g_b8_frames_at_300_records` failed once on a frame-interval gate (median 66.7 ms against 3 × 16.7) while `test_envelope_arm_independence.py` held both other CPUs, and passed on the rerun: a timing gate that load can fail.
- The map's inputs hash covers `tools/drives/*.py`, so any edit to the library stales `data/drives/jnt.shoulder.json` (T5 rebuilt it; only `inputs` changed). That is the convention working, and it means a library edit needs a map rebuild in the same commit.
