STATE: base 25577f4e7b04 | brief architecture sha256:bd2d997fe5e8, ariadne sha256:209767059445 | snapshot sha256:492fe816e6d8 | tests 2715/2718 | dirty yes

(dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. `fy state` reported the full suite run on this tree content without repeating it: 2690 passed, 28 skipped in 852 s under `fy test`; 2715/2718 as `fy state` counts, 3 standing skips; no xfail.)

# Memo 75: shoulder packaging: do real actuators fit each gimbal axis, roll first (adr-0025 D4(f))

Brief: `docs/briefs/ariadne/shoulder-packaging-brief.md`, sha256 `209767059445…`, matching the prompt (LF, no mismatch). One group, one checkpoint, reached. Commits: 34339eb (T0a, the catalog pruned), 25577f4 (T1 and T2 together, rule 10, said before the commit; mistake 4), then this memo with `docs/STATE.md`. No web candidate became a catalog entry (finding 9), so there is no third commit. Nothing in the model, sheet, template, `pre_processor`, `tools/envelope/`, `reservations.yaml`, any registry, decision record, roadmap node or thread record changed. Nothing stamped. Joe answered five method questions this session; each answer is in `data/shoulder/inputs/packaging.yaml` where it acts.

## Decision summary

- **What this means for Freyja.** At adr-0025's provisional speed rows, with adr-0009's T_rep = T_cont default, **roll fits, yaw fits only in the chest, and pitch has no candidate**.
  - **Roll** (R1): the 1.4 kg AKE90-8 in the chest drives a 2.5 mm Dyneema pair at a 29.3 mm capstan.
  - **Yaw**: no catalog unit fits the upper arm (Y1, Y2). A chest-mounted one by Bowden (Y3) fits the chest. But its two extra conduits do not fit the clavicle corridor with the spine reservation on.
  - **Pitch**: fails every option with every CubeMars unit. It passes only if the speed rows drop or the swings count as rare.
- **Numbers**, each beside its reference:
  - **Roll** at μ = 0.10:
    - utilization **0.85** (envelope row) against the 1.25 factor already inside it;
    - capstan **29.3 mm** (the ball's thin disc), drum **18.4 mm** (passing 17.1 to 21.6);
    - cable tension at the capstan **1067 N** loaded peak, **411 N** static (adr-0025 D4(f) estimated ~1.6 kN and ~0.6 kN at 20 mm);
    - at the actuator after the conduit **1505 / 580 N**.
  - **Roll at μ = 0.20 fails**: **1.14**. Conduit friction costs **2.7 N·m** of the 10.7 N·m continuous hold at μ = 0.10, and **6.3 N·m** at 0.20.
  - **Corridor** (memo 70 M4, c = 25, reservations on): **+0.72 mm** left with the roll pair. **−0.92 mm** with roll and yaw (four conduits). At c = 15, −0.06 mm even for roll alone. With reservations off: +5.4 and +3.8 mm.
  - **Pitch, closest candidate**: the AKE90-8 by Bowden (P3), **1.13** at μ = 0.10. Coaxial at the joint (P1) the best unit's radius exceeds memo 70's window budget by **38 mm** (49 mm against R_w 11.0 mm over its 61.7 mm length).
  - **Yaw** (Y3): AK10-9 at **0.83** (μ 0.10), placed with **0.9 mm** margin. The lighter AK80-9 (490 g) is at 0.88 with 1.7 mm. In the arm, every unit that passes the screen overruns the skin by **19 to 33 mm**: Ø ≥ 79 mm against an inscribed Ø of about 70 mm.
  - **Keep-out**: Δθ_res recomputed **15.34°** (adr-0025 D7(c): 15.3°). Memo 71's ball-only paths reproduced to **0.0001 mm**.
- **Decisions for Joe** (recommendation first):
  1. **Pitch.** Lower the unloaded row from 720 to **540 deg/s** (adr-0025 D4(e), your downsizing clause). Recommended: **yes**. At 360 loaded / 540 unloaded the AKE90-8 by Bowden passes pitch at **0.79**, and it still passes roll (0.57). Classing the swings as rare instead passes three pitch candidates, but that is adr-0009's class rule, not a row.
  2. **Yaw placement** (adr-0025 D4(c)): Y3, thorax-fixed, is the only option that passes, and only with the reservations off. This needs your ruling, together with the spine reservation (rm.v1-spine-reservation-decided). Recommended: **hold D4(c)** until the spine decision. The corridor, not the actuator, is the binding item.
  3. **μ.** Source a lined-conduit coefficient before anything rests on roll. Roll passes at 0.10 and fails at 0.20, and both are `source_needed`.
- **What would change this:** a T_rep from CubeMars or the bench (every swing row now sits on T_cont); a sourced recurrence class for the swing rows; m2 moved (the corridor); a lined conduit and its μ; c sourced (the corridor at c = 15 fails roll alone).

## Gates

| Gate | Result | Numbers |
|---|---|---|
| G1 addresses | pass | Every demand figure equals `data/shoulder/demand.json` at its address (static, the 360 deg/s loaded peaks, the peak speeds); the brief's table reproduced to its digits (8.7 / 12.1 / 4.7; 20.5 / 31.3 / 9.8; 27.4 / 42.2 / 9.0). Every catalog value in the output equals its entry's front matter (47 entries). Raising AK70-10's rated torque 8.3 → 9.3 moves its yaw row; scaling yaw's static hold by 1.5 raises its thermal row |
| G2 address hashing | pass | In a root holding only the declared files: a demand-file edit in `/D1/entries` or `/gates`, a catalog entry's notes or Markdown body, a note in the inputs file, and `room.json#/unheld_sheet` leave the hash; a static hold, one torque sample, a rated torque, `capstan/r_min` and R_B move it |
| G3 transmission | pass | For 50 random (τ, ω) at μ Σθ = 0, 0.2, 0.74: the chain by tensions equals the closed form to ≤ 1e-9; P_act − P_joint − capstan loss − conduit loss ≤ 1e-9 W; braking multiplies by the losses, the hold divides |
| G4 synthetic fit | pass | Cylinder against a cylinder component (r 45, clearance 5), parallel at gaps 3 and 11.5 mm and tilted 30°: within the oracle's 1 mm sampling. Against the keep-out's analogue: rim 12.67 mm analytic, member side 11.00 mm analytic, both within 1 mm. The keep-out is never above memo 71's moved parts' distance at 400 points and within 0.5 mm of the least over 1,471 poses |
| G5 keep-out | pass | c = 25, i = 0, reservations on, ball only: forward 90° R 89.5833 (fall_arc 89.5833); lateral 0° R 112.5 (112.5), A-A 22.1302 (22.1303), A-B 22.5 (22.5); worst difference 0.0001 mm (tol 0.1) |
| G6 determinism | pass | The test's fresh build is byte-identical to the build committed before it (1,167,573 bytes); no absolute path or timestamp |

Joe signs off this table.

## Roll: R1 (the brief's order)

The chain at the placement with reservations on (best margin). The rows the brief names, μ = 0.10 / 0.20:

| Item | μ = 0.10 | μ = 0.20 |
|---|---|---|
| bend: corridor to axis 1 + at P | 61.6 + 105.9 = 167.6° | same |
| conduit loss e^(μΣθ) | 1.340 | 1.795 |
| capstan | 29.33 mm (8 mm fails the cable's bend bound: r ≥ 12.5 mm) | same |
| tension at the capstan, loaded peak / static / unloaded peak | 1067 / 411 / 1440 N | same |
| tension at the actuator | 1505 / 580 / 2030 N | 2016 / 777 / 2720 N |
| cable (Marlow D12 DM20, spliced, 3 ×) | 2.5 mm, 8.2 kN, utilization 0.74 | 2.5 mm, utilization 0.995 |
| conduit | Aircraft Spruce B-7, Ø5.56 mm | same |
| AKE90-8 KV35 at 48 V, drum 18.4 mm (N = 1.60) | **0.848** (envelope); recurring peak 0.84, speed 0.82, thermal 0.24 | **1.136** (envelope) |
| continuous hold at the actuator / of which friction | 10.66 / 2.70 N·m | 14.28 / 6.33 N·m |
| friction at the loaded peak | 7.0 N·m | 16.4 N·m |
| copper loss of the hold (K_m 0.674 × 8) | 3.9 W | 7.0 W (memo arithmetic) |

- **The chest placement.** AKE90-8 (Ø107.5 × 43.5 mm, 1.4 kg), centre (88.7, −34.3, −241.0) mm, 204 mm from P. Least margin 6.0 mm: the conduit capsule to m1. The actuator's own margin is 20.1 mm and the keep-out's 103 mm.
  - The feasible placement with the least bend is at (86.7, 35.7, −237.0): bend at P 87.0°, Σθ 148.6°. The fit is 0.04 mm (conduit to m1), the screen 0.82 at μ = 0.10 and 1.06 at μ = 0.20.
  - Reservations off: 8.2 mm, the conduit to the skin.
- **Corridor.** Residual inside memo 70's M4 capsule after the 1.5 mm tube wall, two Ø5.56 conduits and the Ø6 harness (equal-circle bound, so the residual is a lower bound):

| c (mm) | on | off |
|---|---|---|
| 15 | −0.06 | 5.79 |
| 25 | **+0.72** | 5.40 |
| 35 | 1.50 | 3.84 |

- So R1 passes with reservations on at c = 25 and 35, and **fails by 0.06 mm at c = 15**, which is adr-0025 D8(c)'s open risk at the edge of c's range.
- **Candidates.** Only the AKE90-8 passes roll. The next, AK10-9, is 1.47 at μ = 0.10. The roll table holds every entry.

## Pitch

- **P1, coaxial at the joint.** Fails, as expected. No unit is under the window budget: AK10-9 radius 49 mm against R_w 11.0 mm (S, reservations on) or 18.8 mm (N) over its 61.7 mm length, margin −38 mm. It also fails the screen at N = 1 (1.90).
- **P2, on the member near P.** Not fitted: no unit passes the screen through a 1:1 to 4:1 stage. Closest are RI115-PH at 1.64 (k = 4) and AK10-9 at 1.72 (k = 1.16). The belt's own check cannot close in any case, because the brief gives no belt cross-section.
- **P3, chest by Bowden.**
  - The fixed bend is 61.6 + 90 = 151.6° before the bend at P, so the conduit loss is at least e^(0.1 × 2.65) = 1.30.
  - Closest is AKE90-8 at **1.13** (μ 0.10) and 1.47 (μ 0.20). It passes only without friction (0.92 at μ = 0).
- **The pitch bore.** No pitch candidate has a bore. Only the AKH70-48 has one (7 mm), against the Ø11.1 mm the two roll conduits need. So for any of them the roll pair routes around the pitch stage.

**Step 3, the three closest pitch candidates** (every failing row, as shortfall and ratio):

| Candidate, option | Row: demand / capability | Shortfall |
|---|---|---|
| AKE90-8, P3 Bowden, μ 0.10, N 0.756 | envelope 1.129; recurring peak 1.114 | 12.9 % and 11.4 % over |
| RI115-PH (48 V), P2 stage k = 4 | envelope 1.637; recurring peak 1.615 | 63.7 % and 61.5 % over |
| AK10-9 V3, P1 direct | envelope 1.901; recurring peak 1.875; fit: radius 49 against R_w 11.0 | 90 % and 88 % over; 38 mm over |

The rows of each are in `packaging.json#/screen`.

## Yaw

| Option | Screen | Fit | Mass left in the arm |
|---|---|---|---|
| Y1, coaxial at 45 mm below the SJC | AK10-9 (0.76), AKA10-9 (0.87) pass direct | skin −25.8 and −26.8 mm at 45 mm; best anywhere −23.7 mm; the member margin −30.8 mm by construction (part.arm.upper_member is a Ø30 tube on the axis) | 0.94 to 1.06 kg |
| Y2, lower, stage 1:1 to 4:1 | 11 pass (RI115-PH 0.53 at k = 4, RO100 0.73, AK80-9 0.75 at 1.74, …) | every one overruns the skin by 18.7 to 30.8 mm at its best position | as Y1 |
| Y3, chest by Bowden | 7 pass at μ 0.10 (AKE90-8 0.63, AK10-9 0.78, AK80-9 0.82, AKA10-9 0.83, AK70-10 0.94, AK80-8 1.00) | after R1 is placed: AK10-9 0.92 mm (to m3), AK80-9 1.74, AK70-10 5.41 (but its rescreen at its own bend is 1.05), AK80-8 1.15 (1.15 rescreened); the corridor then fails on (−0.92 mm) | 0 (0.49 to 0.96 kg moves to the chest) |

- **Y1 and Y2 leave no length to report.** Neither fits, so the free length above the elbow's centre (193.5 mm for an AK10-9 with its top at the SJC) is moot.
- **Y3, at the placed AK10-9:**
  - Σθ = 61.6 + 64.0 (the bend into the capstan plane about axis 3, worst over R: 90° less memo 66's 25.98°) + 76.6 at P = **202.2°**.
  - Screen 0.83 at μ = 0.10 and 1.01 at μ = 0.20.
- **Y3's coupling to q1 and q2.** With the conduits run to the humeral stage it is 0 for an ideal conduit (its shape does not change the inner length). With bare cable from the pitch stage:
  - up to 27.2 mm over q1's 233° (offset 6.7 mm, the four-conduit bore bundle), i.e. 53° of yaw;
  - up to 65.5 mm over q2's 128° (offset 29.3 mm, the capstan radius), i.e. one degree of yaw per degree of q2.
  - So Y3's conduits must end on the humeral stage.
- **Memo 72's decision 5** counted the yaw actuator in the upper arm's mass budget. Moving it to the chest only lowers the demand, so nothing is recomputed.
- **The radius dip.** It is **skin**, not a cut, at its station; nearby, the oracle is limited by a region artefact, not skin (finding 6).

| Station (below the SJC) | Ledger cheb_r_t5 | Oracle disc at the ledger's centre | Binds |
|---|---|---|---|
| 100 (64 mm) | 32.71 | 3.23 | region cut (2 samples) |
| 110 (74 mm) | 32.01 | 14.14 | region cut (2 samples) |
| **120 (84 mm)** | **19.21** | **16.48** | **skin (10 samples)**, 2 region-cut |
| 130 (94 mm) | 21.11 | 18.03 | region cut (2 samples) |
| 140 (104 mm) | 30.67 | 30.50 | skin (42) |

The ledger itself labels station 120 its one pinch (prominence 13.9 mm).

## Shortfalls: the speed rows and the recurrence class

Worst row per (loaded, unloaded) row pair, deg/s, for each axis's best candidates (`packaging.json#/sensitivity`); rare = the swings rare (thermal, tail and speed rows only):

| Candidate, option | 180/180 | 180/360 | 180/540 | 180/720 | 360/360 | 360/540 | 360/720 | rare |
|---|---|---|---|---|---|---|---|---|
| pitch AKE90-8, P3, μ 0.10 | 0.32 | 0.46 | 0.72 | 1.13 | 0.64 | **0.79** | 1.13 | 0.72 |
| pitch AK10-9, P1 direct | 0.71 | 0.71 | 1.18 | 1.90 | 1.43 | 1.43 | 1.90 | 0.85 |
| pitch RI115-PH, stage | 0.61 | 0.61 | 1.02 | 1.64 | 1.23 | 1.23 | 1.64 | 0.54 |
| roll AKE90-8, R1, μ 0.10 | 0.23 | 0.33 | 0.52 | 0.76 | 0.46 | 0.57 | 0.76 | 0.53 |
| roll AK10-9, R1, μ 0.10 | 0.54 | 0.54 | 0.91 | 1.47 | 1.09 | 1.09 | 1.47 | 0.67 |
| yaw AK10-9, Y3, μ 0.10 | 0.29 | 0.41 | 0.53 | 0.77 | 0.55 | 0.68 | 0.78 | 0.58 |

(Bowden rows at the fixed part of the bend; the placement's bend at P adds to it.)

- The 720 deg/s unloaded row is what fails pitch.
- At 360/540 the AKE90-8 serves pitch at 0.79 and roll at 0.57, so one part type serves both. The pitch figure excludes the bend at P, about 80°, so it is optimistic until placed.
- With the swings rare, every listed candidate passes.

## Findings

1. **The verdict rests on two defaults, both stated, neither sourced.**
   - **T_rep = T_cont.** Every swing row checks the 1.25 × swing peak against the continuous rating.
   - **The swing rows' recurrence class.** adr-0025 D4(e) gives none; the brief takes them as recurring.
   - For roll the binding row is the envelope: (1.25 × 42.2 N·m unloaded peak, at speed) against T_cont = 55 N·m through the chain. That is why the 1.4 kg AKE90-8, a unit adr-0025 D4(d) would call AKH70-class in all but name, is the only roll unit.
   - adr-0009 names T_rep = T_cont as "the heaviest [design] rule in the record and the first thing vendor data or the bench should replace".
2. **The capstan at 8 mm is not buildable with a sourced cable.** Marlow's 8 to 10 × d sheave guidance, at the 10 end (Joe's ruling), puts r ≥ 12.5 mm for 2.5 mm DM20. Every r_cap = 8 mm row fails geometry: the brief's 8 mm floor is below the bound for every cable the screen needs. The tension at 8 mm would also need 5 to 6 mm DM20.
3. **The free drum (my first build).** With r_drum free, frameless motors (RI115-PH, RO100, RI85-PH) "passed" roll and yaw at chain ratios of 13 to 35, i.e. drums of 0.6 to 2.2 mm. I stopped and asked; the bend bound now limits both the drum and the capstan.
4. **The corridor carries the roll pair, not two pairs.** Four conduits leave −0.92 mm at c = 25 with reservations on (−1.70 at c = 15, −0.14 at c = 35). So R1 with Y3 fails adr-0025 D8(c)'s corridor while m2 sits where it does. With reservations off every count to six passes at c ≥ 25 (six: +2.86 mm).
5. **Yaw cannot sit in the upper arm with any catalog unit.**
   - The smallest unit that passes the yaw screen is Ø79 mm, against the ~70 mm inscribed diameter of the proximal arm (cheb_r_t5 32 to 35 mm) and t = 5.
   - adr-0025 D4(c) places yaw there. Only Y3 passes, so D4(c) needs your ruling (the brief's own condition).
6. **Region pinholes in the upper arm's field** (`data/envelope/cache/upper_arm_R.npz`).
   - Single unlabelled voxels sit inside the arm near its axis, where 7 of 8 neighbours are labelled and sd ≈ 35 mm. Each makes `in_region` false at points the skin holds by 30 mm.
   - At stations 100 and 110 they cap the oracle's disc at 3.2 and 14.1 mm, where the skin allows about 32.
   - It is a `tools/envelope` artefact (on the stop list: not changed). It made no verdict here: Y1 and Y2 fail on skin by about 20 mm. But any later coaxial fit in the arm will meet it.
7. **No decision record fixes the 48 V bus.** The only mention is adr-0037's Consequences prose. The screen used the entries' rated voltages, all 48 V for the passing units.
8. **The sources are thinner than they look.**
   - The cable is Marlow D12 DM20 (datasheet, spliced strengths).
   - The D/d of 10 is Marlow's general sheave advice, which names aramids and not DM20.
   - The conduit is an unlined galvanized-steel housing (B-7), never sold for Dyneema. A fibre rope in an unlined steel housing will see wear and a μ that neither row may cover.
   - μ itself is unsourced.
   - The commercial 7x19 steel table I first sourced was dropped at your instruction.
9. **Step 2 of Candidates produced no catalog entry.**
   - For pitch I searched for housed actuators and found RobStride 04 (40 N·m rated at 50 rpm) and MyActuator RMD-X10 V3 (190 rpm no-load). Both have reseller-only figures, no official datasheet, and both are below the ~272 rpm pitch needs at k ≥ 1.
   - The one route that reaches the motor rows is CubeMars' own RI115-PH with a ~6.8:1 reduction at η 0.95 (u 0.96, lossless). Neugart's PLE 060 offers 7:1, but I could not read its i = 7 row (the PLE 080, 2.1 to 3.2 kg, is not offered at 7:1).
   - So no candidate had the published values the brief requires, and I wrote no entry. Step 3 follows, from the CubeMars set.
10. **The screen leaves out the actuator's own inertia** (no map is built; adr-0009 D3 adds it per candidate). For scale, memo arithmetic: the AKE90-8 at N = 1.60 reflects 0.055 kg·m² to the roll joint, about 9.5 % of the arm's 0.58 kg·m² (memo 72 finding 10). The AK10-9 for yaw reflects 0.0096 kg·m².
11. **The screen's samples are demand.json's kept every-4th samples.** Their peaks sit up to 8.5e-4 N·m below the trials' own 401-sample peaks (memo 72: refinement moves them ≤ 6.9e-4). Negligible against every margin here.
12. **`catalog/README.md` is empty (0 bytes).** The brief asks it to be read. `_SCHEMA.md` carries the format. Each entry cites a product URL, not a datasheet page (adr-0009 D6 asks for "datasheet and page").
13. **Suspect fields read:** one, `cubemars-ro40-kv140-lite` `motor.km_nm_per_sqrt_w`. It enters only that entry's copper-loss figure, and the unit fails every axis. Six RI-PH entries lack their 24 V torques and speeds, so they were screened at 48 V only.
14. **`field.Segment.in_region` still recasts the whole grid per call** (memo 71 finding 9). The script casts once (`Region`, pinned equal to `in_region` on 40,000 points). That and an exact pruned pre-screen cut a placement from 91 to 28 s.
15. **Pre-existing hook warning, unchanged:** `rm.v1-upper-arm-char-file` names `work.upper-arm-characterization`, which is not a work item.

## Tolerances and choices

- **From the brief:** the factors; the stage's 1 to 4 at 0.95; the capstan's 8 mm floor and 0.95; μ 0.10 and 0.20; the cable factor 3; the Ø6 harness; the 1.5 mm wall; t; the 60 mm axial travel; G1 to G6's tolerances.
- **From Joe this session:**
  - 2 mm voxels × 64 Fibonacci directions, the best few re-checked by the oracle;
  - the straight-segment conduit path;
  - the equal-circle bundle bound;
  - the thin-disc capstan and the union keep-out;
  - Dyneema DM20 from Marlow, with Marlow's sheave rule or mine.
- **Mine,** each set before the build that reports it:
  - 3 verified placements per direction ("the best few");
  - D/d = 10, the upper end of Marlow's 8 to 10;
  - the ratio scan at 0.01 (it resolves the optimum only);
  - the conduit capsule not checked against the keep-out (it enters the member at P by design) nor against other conduits (they meet at P; the corridor bookkeeping takes them);
  - the static hold taken as motoring (friction paid, as the brief says);
  - out-of-range samples infinite in the envelope and tail rows (adr-0009: outside the boundary);
  - the cable sized at the actuator's end of the conduit, on the largest tension of both rows and the hold;
  - the drum bounded above by the actuator's own radius ("its room");
  - placement order R1, then P3, then Y3, each placed part joining the fixed set;
  - the screen's fits run only for units passing at μ = 0.10 (the optimistic row) at the fixed part of the bend, then re-screened at the placement's bend.
- **G6 is one build per test run** against the committed file, itself a build. Two builds in one test would add about 8 minutes on one worker.

## My mistakes

1. **The free drum** (finding 3). I built the Bowden screen with r_drum unbounded and saw drums under the cable's own radius only in the dry run. Then I asked.
2. **A defect the hull test caught.** The screen's reduction to the Pareto front was not exact where a dominating sample lay beyond no-load speed: the envelope value was understated, though the verdict was not, since the speed row failed there. My own brute-force test caught it before the commit. Those samples are now outside the boundary, as adr-0009 says.
3. **Two of my own tests were wrong first.** G1's 1e-4 against the decimated samples (finding 11), and one G4 analytic value that ignored the cylinder's obliquity. Both were fixed in the tests; the code did not change for them.
4. **Rule 10.** T1 and T2 are coupled: G1, G5 and G6 test the committed output, which holds the fits. I built them together and said so only before committing, not before building.
5. **The first section address used `cheb_r_t5`; the column is `cheb_r_t5_mm`.** The dry run's resolver stopped it.
6. **The tests were written before the script was in the repo** and failed at collection there. But much of the script was drafted in scratch first, so "test first" held for the repo, not for the design.

## Questions for Joe

1. Sign off the gate table.
2. Pitch: lower the unloaded row to 540 deg/s (recommended), class the swings rare, or hold pitch open?
3. Yaw: rule on adr-0025 D4(c) now (Y3), or wait for the spine reservation, which decides whether a second pair fits the corridor?
4. μ for a lined conduit, and a conduit made for fibre rope: can you source both? Roll passes at 0.10 and fails at 0.20.
5. The 8 mm capstan floor: drop it, since no sourced cable bends that tightly?
6. The arm's region pinholes (finding 6): a `tools/envelope` item, when?
7. A record for the 48 V bus (finding 7)?

## Appendix: the screen over every candidate

The worst row's utilization at the best rated voltage and ratio; "pass" passes; — means a sample beyond no-load speed (the speed row fails); (geom) means the Bowden chain's bend bound fails. Bowden columns at r_cap 29.33 mm and the fixed part of the bend (before the bend at P). From `data/shoulder/packaging.json#/screen`.

### roll (axis 2)

| id | g | Ø × L mm | Bowden μ 0.10 | Bowden μ 0.20 |
|---|---|---|---|---|
| cubemars-ak10-9-v2-kv60 | 960 | 98 × 61.7 | 1.47 | 1.64 |
| cubemars-ak10-9-v3-kv60 | 940 | 98 × 61.7 | 1.47 | 1.64 |
| cubemars-ak40-10-kv170 | 185 | 53 × 37 | 20.37 | 22.68 |
| cubemars-ak40-10-v3-kv170 | 190 | 53 × 40.2 | 20.37 | 22.68 |
| cubemars-ak45-10-kv75 | 260 | 53 × 43 | 15.40 | 17.15 |
| cubemars-ak45-10-v3-kv75 | 262 | 53 × 45.2 | 18.80 | 20.93 |
| cubemars-ak45-36-kv80 | 340 | 55 × 54 | — | — |
| cubemars-ak45-36-v3-kv80 | 349 | 55 × 56.5 | — | — |
| cubemars-ak60-39-v3-kv80 | 750 | 79 × 67 | 3.13 | 3.49 |
| cubemars-ak60-6-v1.1-kv140 | 368 | 79 × 39.5 | 8.80 | 9.80 |
| cubemars-ak60-6-v3-kv80 | 380 | 79 × 43 | 8.80 | 9.80 |
| cubemars-ak70-10-kv100 | 621 | 89 × 50.25 | 3.19 | 3.55 |
| cubemars-ak70-9-v3-kv60 | 540 | 89 × 49 | 3.11 | 3.47 |
| cubemars-ak80-6-kv100 | 485 | 98 × 38.5 | 4.41 | 4.91 |
| cubemars-ak80-64-kv80 | 850 | 98 × 61.9 | 2.15 | 2.40 |
| cubemars-ak80-8-kv60 | 575 | 98 × 43.9 | 2.65 | 2.95 |
| cubemars-ak80-9-v3-kv100 | 490 | 98 × 38.5 | 2.94 | 3.27 |
| cubemars-aka10-9-kv60 | 1060 | 100 × 70 | 2.04 | 2.27 |
| cubemars-aka60-6-kv80 | 460 | 80 × 51.2 | 8.80 | 9.80 |
| cubemars-ake40-6-kv90 | 140 | 51 × 24.5 | 14.69 | 16.36 |
| cubemars-ake50-8-kv110 | 190 | 61.2 × 22.5 | 10.58 | 11.79 |
| cubemars-ake60-8-kv80 | 260 | 69 × 25 | 5.99 | 6.67 |
| cubemars-ake80-8-kv30 | 570 | 87 × 32 | 3.04 | 3.39 |
| cubemars-ake90-8-kv35 | 1400 | 107.5 × 43.5 | 0.76 pass | 0.80 pass |
| cubemars-akh70-16-v1-kv41 | 879 | 90 × 60.5 | 2.53 | 2.81 |
| cubemars-akh70-48-v1-kv41 | 1396 | 90 × 80.5 | — | — |
| cubemars-ri100-kv105 | 500 | 104 × 26 | 15.00 | 16.70 |
| cubemars-ri115-ph-kv40-connector | 1108 | 115 × 42 | 4.81 | 5.35 |
| cubemars-ri115-ph-kv40-welded | 1108 | 115 × 41 | 4.81 | 5.35 |
| cubemars-ri20-kv600 | 20 | 25 × 14.5 | 1098.82 | 1223.59 |
| cubemars-ri30-kv260 | 40 | 38 × 14 | 347.38 | 386.83 |
| cubemars-ri50-kv100 | 180.8 | 54 × 27 | 45.66 | 50.85 |
| cubemars-ri60-kv120 | 155.9 | 60 × 23 | 46.44 | 51.71 |
| cubemars-ri70-kv95 | 270.4 | 76 × 24 | 28.11 | 31.30 |
| cubemars-ri75-ph-kv70-connector | 348 | 70 × 36.2 | 22.05 | 24.56 |
| cubemars-ri75-ph-kv70-welded | 348 | 70 × 34 | 22.05 | 24.56 |
| cubemars-ri80-v2-kv75 | 411 | 85 × 27 | 18.23 | 20.30 |
| cubemars-ri85-ph-kv85-connector | 411 | 85 × 32 | 13.22 | 14.72 |
| cubemars-ri85-ph-kv85-welded | 411 | 85 × 31.5 | 13.22 | 14.72 |
| cubemars-ro100-kv55-lite | 525 | 108.3 × 28 | 6.61 | 7.36 |
| cubemars-ro100-kv55-standard | 710 | 113.5 × 36.2 | 6.62 | 7.37 |
| cubemars-ro40-kv140-lite | 60 | 46.3 × 13 | 132.38 | 147.41 |
| cubemars-ro50-kv108-lite | 105 | 61.7 × 14.5 | 88.11 | 98.12 |
| cubemars-ro60-kv115-lite | 195 | 70.5 × 15 | 33.02 | 36.77 |
| cubemars-ro60-kv115-standard | 248 | 73.8 × 23 | 32.98 | 36.73 |
| cubemars-ro80-kv105-lite | 265 | 88.6 × 17.7 | 20.32 | 22.63 |
| cubemars-ro80-kv105-standard | 352 | 92.6 × 26.4 | 20.31 | 22.62 |

### pitch (axis 1)

| id | g | Ø × L mm | direct | stage | Bowden μ 0.10 | Bowden μ 0.20 |
|---|---|---|---|---|---|---|
| cubemars-ak10-9-v2-kv60 | 960 | 98 × 61.7 | 1.90 | 1.72 | 2.25 | 2.93 |
| cubemars-ak10-9-v3-kv60 | 940 | 98 × 61.7 | 1.90 | 1.72 | 2.25 | 2.93 |
| cubemars-ak40-10-kv170 | 185 | 53 × 37 | 26.32 | 17.42 | 22.75 | 29.64 |
| cubemars-ak40-10-v3-kv170 | 190 | 53 × 40.2 | 26.32 | 17.42 | 22.75 | 29.64 |
| cubemars-ak45-10-kv75 | 260 | 53 × 43 | — | — | — | — |
| cubemars-ak45-10-v3-kv75 | 262 | 53 × 45.2 | — | — | — | — |
| cubemars-ak45-36-kv80 | 340 | 55 × 54 | — | — | — | — |
| cubemars-ak45-36-v3-kv80 | 349 | 55 × 56.5 | — | — | — | — |
| cubemars-ak60-39-v3-kv80 | 750 | 79 × 67 | — | — | — | — |
| cubemars-ak60-6-v1.1-kv140 | 368 | 79 × 39.5 | 11.40 | 5.88 | 7.66 | 9.98 |
| cubemars-ak60-6-v3-kv80 | 380 | 79 × 43 | 11.40 | 5.15 | 6.71 | 8.74 |
| cubemars-ak70-10-kv100 | 621 | 89 × 50.25 | 4.12 | 2.49 | 3.25 | 4.24 |
| cubemars-ak70-9-v3-kv60 | 540 | 89 × 49 | 4.02 | 3.62 | 4.72 | 6.15 |
| cubemars-ak80-6-kv100 | 485 | 98 × 38.5 | 5.70 | 2.06 | 3.34 | 4.36 |
| cubemars-ak80-64-kv80 | 850 | 98 × 61.9 | — | — | — | — |
| cubemars-ak80-8-kv60 | 575 | 98 × 43.9 | 3.42 | 2.77 | 3.59 | 4.67 |
| cubemars-ak80-9-v3-kv100 | 490 | 98 × 38.5 | 3.80 | 1.93 | 2.52 | 3.28 |
| cubemars-aka10-9-kv60 | 1060 | 100 × 70 | 2.11 | 2.22 | 2.83 | 3.68 |
| cubemars-aka60-6-kv80 | 460 | 80 × 51.2 | 11.40 | 5.20 | 6.76 | 8.81 |
| cubemars-ake40-6-kv90 | 140 | 51 × 24.5 | 19.01 | 16.67 | 21.72 | 28.30 |
| cubemars-ake50-8-kv110 | 190 | 61.2 × 22.5 | 13.68 | 12.42 | 16.06 | 20.93 |
| cubemars-ake60-8-kv80 | 260 | 69 × 25 | — | — | 10.79 | 14.05 |
| cubemars-ake80-8-kv30 | 570 | 87 × 32 | — | — | 5.55 | 7.24 |
| cubemars-ake90-8-kv35 | 1400 | 107.5 × 43.5 | — | — | 1.13 | 1.47 |
| cubemars-akh70-16-v1-kv41 | 879 | 90 × 60.5 | — | — | — | — |
| cubemars-akh70-48-v1-kv41 | 1396 | 90 × 80.5 | — | — | — | — |
| cubemars-ri100-kv105 | 500 | 104 × 26 | 19.44 | 5.12 | 11.37 | 14.82 |
| cubemars-ri115-ph-kv40-connector | 1108 | 115 × 42 | 6.22 | 1.64 | 3.65 | 4.75 |
| cubemars-ri115-ph-kv40-welded | 1108 | 115 × 41 | 6.22 | 1.64 | 3.65 | 4.75 |
| cubemars-ri20-kv600 | 20 | 25 × 14.5 | 1425.47 | 375.12 | 833.34 | 1085.80 |
| cubemars-ri30-kv260 | 40 | 38 × 14 | 450.15 | 118.46 | 263.45 | 343.26 |
| cubemars-ri50-kv100 | 180.8 | 54 × 27 | 58.98 | 15.52 | 34.63 | 45.12 |
| cubemars-ri60-kv120 | 155.9 | 60 × 23 | 60.02 | 15.79 | 35.22 | 45.88 |
| cubemars-ri70-kv95 | 270.4 | 76 × 24 | 36.39 | 9.58 | 21.32 | 27.77 |
| cubemars-ri75-ph-kv70-connector | 348 | 70 × 36.2 | 28.51 | 7.50 | 16.73 | 21.79 |
| cubemars-ri75-ph-kv70-welded | 348 | 70 × 34 | 28.51 | 7.50 | 16.73 | 21.79 |
| cubemars-ri80-v2-kv75 | 411 | 85 × 27 | 23.59 | 6.21 | 13.83 | 18.02 |
| cubemars-ri85-ph-kv85-connector | 411 | 85 × 32 | 17.11 | 4.50 | 10.03 | 13.06 |
| cubemars-ri85-ph-kv85-welded | 411 | 85 × 31.5 | 17.11 | 4.50 | 10.03 | 13.06 |
| cubemars-ro100-kv55-lite | 525 | 108.3 × 28 | 8.55 | 2.25 | 5.01 | 6.53 |
| cubemars-ro100-kv55-standard | 710 | 113.5 × 36.2 | 8.55 | 2.25 | 5.02 | 6.54 |
| cubemars-ro40-kv140-lite | 60 | 46.3 × 13 | 171.06 | 45.01 | 100.40 | 130.81 |
| cubemars-ro50-kv108-lite | 105 | 61.7 × 14.5 | 114.04 | 30.01 | 66.82 | 87.07 |
| cubemars-ro60-kv115-lite | 195 | 70.5 × 15 | 42.76 | 11.25 | 25.04 | 32.63 |
| cubemars-ro60-kv115-standard | 248 | 73.8 × 23 | 42.76 | 11.25 | 25.01 | 32.59 |
| cubemars-ro80-kv105-lite | 265 | 88.6 × 17.7 | 26.32 | 6.93 | 15.41 | 20.08 |
| cubemars-ro80-kv105-standard | 352 | 92.6 × 26.4 | 26.32 | 6.93 | 15.40 | 20.07 |

### yaw (axis 3)

| id | g | Ø × L mm | direct | stage | Bowden μ 0.10 | Bowden μ 0.20 |
|---|---|---|---|---|---|---|
| cubemars-ak10-9-v2-kv60 | 960 | 98 × 61.7 | 0.76 pass | 0.76 pass | 0.78 pass | 0.87 pass |
| cubemars-ak10-9-v3-kv60 | 940 | 98 × 61.7 | 0.76 pass | 0.76 pass | 0.78 pass | 0.87 pass |
| cubemars-ak40-10-kv170 | 185 | 53 × 37 | 9.45 | 5.07 | 6.22 | 7.74 |
| cubemars-ak40-10-v3-kv170 | 190 | 53 × 40.2 | 9.45 | 5.07 | 6.22 | 7.74 |
| cubemars-ak45-10-kv75 | 260 | 53 × 43 | — | — | — | — |
| cubemars-ak45-10-v3-kv75 | 262 | 53 × 45.2 | — | — | — | — |
| cubemars-ak45-36-kv80 | 340 | 55 × 54 | — | — | — | — |
| cubemars-ak45-36-v3-kv80 | 349 | 55 × 56.5 | — | — | — | — |
| cubemars-ak60-39-v3-kv80 | 750 | 79 × 67 | — | — | — | — |
| cubemars-ak60-6-v1.1-kv140 | 368 | 79 × 39.5 | 4.09 | 1.72 | 2.11 | 2.63 |
| cubemars-ak60-6-v3-kv80 | 380 | 79 × 43 | 4.09 | 1.50 | 2.03 | 2.53 |
| cubemars-ak70-10-kv100 | 621 | 89 × 50.25 | 1.48 | 0.85 pass | 0.94 pass | 1.14 |
| cubemars-ak70-9-v3-kv60 | 540 | 89 × 49 | 1.44 | 1.06 | 1.29 | 1.61 |
| cubemars-ak80-6-kv100 | 485 | 98 × 38.5 | 2.05 | 0.77 pass | 1.02 | 1.27 |
| cubemars-ak80-64-kv80 | 850 | 98 × 61.9 | — | — | — | — |
| cubemars-ak80-8-kv60 | 575 | 98 × 43.9 | 1.23 | 0.89 pass | 1.00 pass | 1.25 |
| cubemars-ak80-9-v3-kv100 | 490 | 98 × 38.5 | 1.36 | 0.75 pass | 0.83 pass | 0.92 pass |
| cubemars-aka10-9-kv60 | 1060 | 100 × 70 | 0.87 pass | 0.87 pass | 0.83 pass | 1.02 |
| cubemars-aka60-6-kv80 | 460 | 80 × 51.2 | 4.09 | 1.56 | 2.03 | 2.53 |
| cubemars-ake40-6-kv90 | 140 | 51 × 24.5 | 6.82 | 4.87 | 5.97 | 7.43 |
| cubemars-ake50-8-kv110 | 190 | 61.2 × 22.5 | 4.91 | 3.62 | 4.43 | 5.52 |
| cubemars-ake60-8-kv80 | 260 | 69 × 25 | — | — | 2.98 | 3.71 |
| cubemars-ake80-8-kv30 | 570 | 87 × 32 | — | — | 1.52 | 1.89 |
| cubemars-ake90-8-kv35 | 1400 | 107.5 × 43.5 | — | — | 0.63 pass | 0.63 pass |
| cubemars-akh70-16-v1-kv41 | 879 | 90 × 60.5 | — | — | — | — |
| cubemars-akh70-48-v1-kv41 | 1396 | 90 × 80.5 | — | — | — | — |
| cubemars-ri100-kv105 | 500 | 104 × 26 | 6.98 | 1.66 | 3.46 | 4.31 |
| cubemars-ri115-ph-kv40-connector | 1108 | 115 × 42 | 2.23 | 0.53 pass | 1.11 | 1.38 |
| cubemars-ri115-ph-kv40-welded | 1108 | 115 × 41 | 2.23 | 0.53 pass | 1.11 | 1.38 |
| cubemars-ri20-kv600 | 20 | 25 × 14.5 | 511.73 | 121.54 | 253.68 | 315.88 |
| cubemars-ri30-kv260 | 40 | 38 × 14 | 161.60 | 38.38 | 80.20 | 99.86 |
| cubemars-ri50-kv100 | 180.8 | 54 × 27 | 21.18 | 5.03 | 10.54 | 13.13 |
| cubemars-ri60-kv120 | 155.9 | 60 × 23 | 21.55 | 5.12 | 10.72 | 13.35 |
| cubemars-ri70-kv95 | 270.4 | 76 × 24 | 13.07 | 3.10 | 6.49 | 8.08 |
| cubemars-ri75-ph-kv70-connector | 348 | 70 × 36.2 | 10.23 | 2.43 | 5.09 | 6.34 |
| cubemars-ri75-ph-kv70-welded | 348 | 70 × 34 | 10.23 | 2.43 | 5.09 | 6.34 |
| cubemars-ri80-v2-kv75 | 411 | 85 × 27 | 8.47 | 2.01 | 4.21 | 5.24 |
| cubemars-ri85-ph-kv85-connector | 411 | 85 × 32 | 6.14 | 1.46 | 3.05 | 3.80 |
| cubemars-ri85-ph-kv85-welded | 411 | 85 × 31.5 | 6.14 | 1.46 | 3.05 | 3.80 |
| cubemars-ro100-kv55-lite | 525 | 108.3 × 28 | 3.07 | 0.73 pass | 1.52 | 1.90 |
| cubemars-ro100-kv55-standard | 710 | 113.5 × 36.2 | 3.07 | 0.73 pass | 1.53 | 1.90 |
| cubemars-ro40-kv140-lite | 60 | 46.3 × 13 | 61.41 | 14.58 | 30.56 | 38.06 |
| cubemars-ro50-kv108-lite | 105 | 61.7 × 14.5 | 40.94 | 9.72 | 20.34 | 25.33 |
| cubemars-ro60-kv115-lite | 195 | 70.5 × 15 | 15.35 | 3.65 | 7.62 | 9.49 |
| cubemars-ro60-kv115-standard | 248 | 73.8 × 23 | 15.35 | 3.65 | 7.61 | 9.48 |
| cubemars-ro80-kv105-lite | 265 | 88.6 × 17.7 | 9.45 | 2.24 | 4.69 | 5.84 |
| cubemars-ro80-kv105-standard | 352 | 92.6 × 26.4 | 9.45 | 2.24 | 4.69 | 5.84 |
