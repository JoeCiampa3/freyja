# dg-003-trunk: report

Phase P4. Three referee rounds (the cap); final verdicts 24 upheld, 3 weakened, 1 untested, 0 refuted. Claims: `package/claims.md`. Hand-over for
Fusion: `package/HANDOVER.md`. Every number below is a claim's (C-number) and is in the named file under `package/data/`.

## Decision summary

1. **Spine reservation.** The thorax placement on main fails the shoulder rule: one module is 0.2 mm inside the shoulder's axial channel, the rule
   asks 5 mm clear (C2). It has to move whatever else is decided.
2. With the module axes free, **three modules fit in the thorax lying sideways with 48.0 mm to the skin** (14.2 mm today), 28.9 mm from the shoulder
   channel, and the rest of the thorax at 1.04 kg/l (1.18 with no modules) (C3). The price: no straight column from the pelvis to the neck (0 mm).
3. If a straight 56 mm corridor to the neck matters more, the best found is a thorax pair plus one module on the pelvis midline: 28.3 mm margin,
   54 mm column, 6.2 mm from the shoulder channel (C6).
4. **The pelvis is the wrong body by the ticket's own bar:** 1.70 to 1.84 kg/l with modules against 1.5 [design], and 1.85 with none, so the bar says
   the pelvis is already full (C4). The abdomen holds one module at most (C8). The deferral trigger (no body can carry them) is **not** met: the
   thorax can.
5. **Trunk modes.** Of the envelope's three modes v1 should walk in `counter_rotate`. Rigid loads the lateral hinge five times as much for nothing
   (113 against 22 N m p95 at 1.6 m/s; continuous-rating use 0.74 against 0.14) (C13, C25).
6. **Sizing row today, from the frozen modes: 120.8 / 38.0 / 5.4 N m** (flexion / lateral / axial, p95 at 1.6 m/s; `first_harmonic`, the pipeline's
   human-like reference, which is `counter_rotate` plus the human roll and yaw the trunk really keeps) (C22, C26's fallback).
7. **The finding that could halve the flexion row:** in all three envelope modes the trunk pitches with the pelvis. If the flexion hinge holds the
   trunk's pitch instead, its row falls from 120 to 55 to 63 N m (C13, C23, C24). This is this package's model only; nothing independent checks it.
8. By adr-0009's default rule (peak allowance = continuous rating, 74 N m for the AKH70-48) the flexion hinge needs more than one such unit in every
   mode: u = 2.45 today, 1.13 to 1.27 with the pitch held. By the ticket's looser rule everything passes. The gap is a vendor number (C15, C16).
9. The referee's last objection stands and shaped this summary: my round-3 answers picked a walking mode and a sizing row that did not agree. The
   records propose one consistent pair (items 5 and 6) and name the trigger that moves both (item 7 confirmed in the pipeline).
10. What would change the conclusions: a real pitch-holding mode coming out above 63 or far below 55 N m; a vendor T_rep for the AKH70-48; Joe
    wanting the neck corridor (then item 3, not item 2); the hip run claiming or freeing pelvis volume.

Reference values beside the numbers that matter: skin margin 48.0 mm against 14.2 mm (thorax on main) and the 5 mm shell; thorax rest density 1.04
against 1.18 kg/l with no modules; shoulder channel gap 28.9 mm against the 5 mm rule and -0.2 mm on main; lateral hinge 22 N m (counter_rotate) and
38 N m (human-like) against 113 N m rigid; flexion 120 N m against 55 to 63 N m with the pitch held and a standing load of 16.15 N m; the AKH70-48's
74 N m continuous and 222 N m peak.

## Results, ranked

**B, the reservation** (`data/candidates.json`, 38 scored arrangements; `data/handover/shortlist.json`). Oracle frame, mm.

| id | where | axes | skin margin | shoulder channel | rest density (holding bodies) | column LSJ-CJC | lumbar line clear | verdict by the ticket |
|---|---|---|---|---|---|---|---|---|
| t3 | thorax: midline (28.4, 0, -227.5) + pair (3.9, +-43.6, -134.0) | lateral | 48.0 | 28.9 | thorax 1.04 | 0 | 51.9 | feasible, promising |
| m2p | midline stack: thorax (31.9, 0, -253), (7.9, 0, -141) + pelvis (13.9, 0, -509) | lateral | 45.8 | 72.0 | thorax 1.10, pelvis 1.83 | 0 | 28.5 | feasible, not promising (pelvis density) |
| tp | thorax pair (11.4, +-74.1, -136.5) + pelvis midline (19.9, 0, -509) | lateral | 28.3 | 6.2 | thorax 1.10, pelvis 1.83 | 54 | 32.4 (28.3 to the CJC) | feasible, not promising (pelvis density) |
| p3 | pelvis: midline (41.9, 0, -498.5) + pair (-21.6, +-71.1, -514.5) | vertical | 17.9 | 375 | pelvis 1.70 | 30 | 28.7 | feasible, not promising (pelvis density) |
| t3t | thorax around a 24 mm tube: (65.9, 0, -275) fore-aft + pair (-8.1, +-63.1, -129) vertical | mixed | 13.7 | 9.7 | thorax 1.04 | 27 | 12.0 on the whole line | feasible, promising; margin as thin as today |
| main, pelvis | (-18.9, -0.4, -514.6), (29.1, +-84.4, -514.6) | vertical | 17.9 | 373 | pelvis 1.70 | 70 | 21.0 | feasible, not promising |
| main, thorax | (-24.1, 2.9, -133), (11.9, -87.1, -133), (23.9, 86.9, -133) | vertical | 14.2 | **-0.2** | thorax 1.04 | 10 | 147 | **infeasible (gate 3)** |

**A, the modes** (`data/modes.json`; p95 over strides of the stride-peak torque, N m, flexion / lateral / axial; u by adr-0009's default with one
AKH70-48 per hinge).

| mode | in the envelope | 1.4 m/s | 1.6 m/s | u at 1.6 m/s | two-actuator differential, u |
|---|---|---|---|---|---|
| rigid | yes | 97.0 / 94.7 / 17.8 | 119.4 / 113.3 / 21.4 | 2.42 / 2.30 / 0.43 | 2.02, 2.08 |
| counter_rotate (pipeline) | yes | 98.0 / 21.3 / 1.8 | 120.0 / 22.1 / 2.0 | 2.43 / 0.45 / 0.04 | 1.31, 1.21 |
| first_harmonic (human-like roll and yaw) | yes, reference | 99.1 / 30.0 / 4.8 | 120.8 / 38.0 / 5.4 | 2.45 / 0.77 / 0.11 | 1.31, 1.22 |
| level (three hinges hold the trunk) | no, this package | 54.0 / 19.0 / 1.9 | 55.5 / 22.7 / 2.1 | 1.13 / 0.46 / 0.04 | 0.68, 0.65 |
| level at 80 % | no | 59.8 / 23.9 / 3.9 | 62.9 / 29.6 / 5.0 | 1.27 / 0.60 / 0.10 | 0.75, 0.83 |
| level at 50 % | no | 72.0 / 48.7 / 8.9 | 82.2 / 59.2 / 11.0 | 1.67 / 1.20 / 0.22 | 1.18, 1.29 |
| human-like roll and yaw, pitch held (`fh_level`) | no | 54.4 / 30.2 / 5.2 | 57.3 / 38.6 / 5.9 | 1.16 / 0.78 / 0.12 | 0.67, 0.69 |

Static rows: standing 16.15 N m flexion (this package 16.154); range-of-motion holds 78.05 / 48.66 / 0.06 N m, which held continuously is 1.32 of
one unit's continuous rating on flexion (C21). The package reproduces the pipeline on all three of its modes to 0.0004 N m (C12, C22).

## What failed, and why

- **A module pair coaxial with the lumbosacral lateral axis** (so the reserved modules could be the joint): 12.5 mm through the skin, 0.2 mm through
  with adr-0047's hip position (C9). The waist is too narrow front to back at the joint.
- **A 28 mm tube kept free through the thorax with all three modules there**: nothing fits (C5). The skin itself comes within 11.4 mm of the spine
  line near the neck, so that tube was never available.
- **The ticket's 1.5 kg/l bar** does not separate a pelvis with modules from one without (C4). It was my [design] number, set before any run.
- **The ticket's mode thresholds** (factored p95 against the peak torque) pass every mode and so decide nothing (C16). My mistake in the ticket:
  adr-0009 compares against T_rep, not the peak.
- **A3, a one-harmonic synthetic pelvis** (P1): 62 against 95 N m; pruned as circular to tune.
- **My P1 guess** that main's thorax placement sat in the breast volume: wrong, it is 20 to 68 mm behind the cap (C10).
- **The human comparison** (C19): flexion RMS is 1.7 to 1.9 times the one published table in the best mode, the axial row is not comparable (no arm
  swing in the model), and no referee could open the source.

## What looked promising, and the next check

1. **A pitch-holding trunk mode in the pipeline.** One builder brief: add a mode to `sim/scripts/retarget.py` in which `lsj_fe` holds the trunk's
   stride-mean pitch (with counter_rotate's or first_harmonic's roll and yaw), rerun `fy gait walk_treadmill --write-extract` on the PC, compare its
   flexion row with 55.5 (level), 57.3 (`fh_level`) and 62.9 N m (80 %). This is the check that decides the flexion actuator class.
2. **The two-actuator differential** for flexion and lateral bending: u = 0.67 to 0.83 with the pitch held, 1.2 to 1.3 without (C17, C23). It is an
   illustration, not adr-0035's map; it belongs to `rm.v1-lsj-concept`.
3. **t3 in Fusion**: the first import of `fusion_parameters.csv` and the meshes is the test of the hand-over (C28).
4. **A vendor T_rep** for the AKH70-48: 83 N m or more passes the pitch-held flexion row on one unit; 181 N m would be needed today (C15).

## Cost of each negotiable item crossed

- **Module orientation (crossed: lateral axes).** Gains 33.7 mm of skin margin in the thorax (48.0 against 14.2) and clears the shoulder channel by
  28.9 mm. Gives up the vertical column (0 mm against 10 mm on main's thorax placement) and `fy envelope reserve`'s present output, which writes
  vertical modules at one height only: the registry entry has to be authored or the tool extended.
- **One body or a split (kept one body in the recommendation; split offered as tp and m2p).** A split buys the 54 mm column and a 28 mm clearance on
  the whole spine line. It costs 19.6 mm of margin, puts one module in the pelvis (1.83 kg/l) and comes within 6.2 mm of the shoulder channel.
- **The breast cap (not crossed).** No shortlisted module is forward of the cap; the nearest is 18.8 mm behind it (C10). The cap as defined here
  (midline front skin) is permissive, as the referee noted; it never bound.
- **The hip's fore-aft position (both given).** Placement: only the clearances to the lumbar spine line move (t3 51.9 to 51.5 mm; p3 28.7 to 15.3;
  tp 28.3 to 21.9). Modes: 1.15 N m at most on any p95, first order (C20). Workbench x of every skin-fixed point is written `hjc_x + constant`.

## Athena's final verdict table (review 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | `run_b1.py` rerun byte-identical: volumes 14.4780 / 4.0228 / 5.1244 l, column 70.0, margins 17.92 and 14.24 mm. |
| C2 | upheld | Channel gaps -0.20 and +0.39 mm for the committed thorax modules reproduced; pelvis passes gates 1 to 3. |
| C3 | upheld | `candidates.json` byte-identical: margin 47.97, pair gap 5.64, channel 28.94, member 13.36, density 1.0432, column 0.0, tube -29.89 / 51.89. |
| C4 | upheld | Pelvis rest density 1.695 to 1.844 over the rerun rows and 1.852 with no module. |
| C5 | upheld | `tube_trade.json` byte-identical (47.97, 25.65, 17.72, 13.72, 9.72, nothing at 20 mm or more); wording states the [design] tube. |
| C6 | upheld | Margin 28.34, column 54.0, channel gap 6.20 mm; `check_fine.py` rerun gives the same 0.008 mm maximum difference, no verdict changed. |
| C7 | upheld | `b1_baseline.json` byte-identical; lumbar 28.33, full 11.36, adr-0047 prediction 34.26; stack test passes. |
| C8 | upheld | Abdomen single module 37.70 mm, -0.7 mm tube, 12.16 mm with the lumbar tube; 2.8 kg against 2.665 kg. |
| C9 | upheld | Joint-coaxial pair -12.50 mm and -0.23 mm (adr-0047) in the byte-identical `candidates.json`. |
| C10 | upheld | `[g0_ticket]` and `[g1_cap_member]` rows equal per family; largest cap excess -18.8 mm; tube trade -4.8 mm at 16 mm. |
| C11 | upheld | Margin 17.89, clearance 28.71 (15.33 with adr-0047), column 30.0, top face 0.14 mm below the plane. |
| C12 | upheld | Rigid-vs-export maximum 1.5e-5 N m, hip_cr-vs-hip-export 0.003 N m, both inside the 0.01 and 0.1 N m criteria. |
| C13 | upheld | p95 rows reproduce (rigid 119.4 / 113.3 / 21.4; hip_cr 120.0 / 22.1 / 2.0; sagittal 55.4 / 113.8 / 21.5; level 55.5 / 22.7 / 2.1). |
| C14 | upheld | Gravity, plus-linear and full p95s reproduce at both speeds (29.8 / 58.8 / 119.4 at 1.6 m/s). |
| C15 | upheld | u = 1.5 x p95 / 74 reproduces (rigid 2.42 / 2.30 / 0.43; level flexion 1.13); T_rep default disclosed with flip values 83.2 and 180.0 N m. |
| C16 | upheld | Ticket-rule rigid flexion 0.807, factor 222/74 = 3.0, level p95 speeds 1.09 / 1.61 / 1.66 rad/s reproduce. |
| C17 | upheld | Differential illustration reproduces and is labelled an illustration of adr-0009 D2. |
| C18 | upheld | Angle extremes and p95 swings reproduce from `modes.json` (6.1 / 6.9, 12.4 / 13.7, 16.6 / 19.3 deg); rigid swing 0.0. |
| C19 | untested | Model side reproduces exactly; every human value comes from a source I could not reach (HTTP 403), and the claim says only the author read it. |
| C20 | upheld | `shift_root` rerun gives largest p95 change 1.155 N m over rigid and level at three speeds; first-order limits stated. |
| C21 | upheld | Standing lsj_fe 16.154 vs 16.15 N m (0.023 %), ROM holds 78.05 / 48.66 / 0.06, thermal 0.27, 1.32 and 0.82 reproduce. |
| C22 | upheld | Largest difference against `gait_extract.json` 0.00027 N m (rigid, counter_rotate) and 0.0004 N m (first_harmonic); `modes.json` checks key reproduces. |
| C23 | upheld | 80 %, 50 % and `fh_level` rows reproduce (62.9 / 29.6 / 5.0; 82.2 / 59.2 / 11.0; 57.3 / 38.6 / 5.9); labelled a sensitivity. |
| C24 | upheld | hip_cr flexion 120.0 vs rigid 119.4 with p95 speed 0.00 rad/s; sagittal 55.4, differing from rigid in one hinge's rule only. |
| C25 | weakened | Numbers reproduce, but rigid's rejection rests on adr-0009's [design] T_rep (the ticket's rule passes every mode), support (c) is untested, and the answer is inconsistent with C26's flexion sizing row (120.0 vs 62.9 N m in the recommended mode). |
| C26 | weakened | Rows reproduce, but flexion is model-only with no independent check, 1.7 to 1.9 times the one human RMS, from a pitch-holding mode v1 does not have, and the sizing row is a hybrid maximum over three modes. |
| C27 | upheld | `s5_com` rows reproduce for all five arrangements; the 41 to 62 mm forward and 36 to 41 mm below range holds (41.3 to 61.7; 35.7 to 41.3). |
| C28 | weakened | The "mesh frame" delivered is the cache frame, not the raw MakeHuman frame the ticket's wording points at; `Value` columns match their expressions, but section outlines were not regenerated here and nothing was imported into Fusion. |

Her hand-back message counted five weakened; her table has three and is the record. C19 was untested in all three rounds (the publisher refused her
proxy).

## Questions for Joe

1. Reserve the thorax with sideways modules (t3), or keep a straight corridor to the neck and accept one module in the pelvis (tp)?
2. Is a pitch-holding trunk mode wanted in the pipeline now (one builder brief and one PC gait run), before the lumbosacral concept starts?
3. Trunk parts in CAD: placed by pure translation of the zero-pose frames (adr-0007 D9, what the envelope tools and the workbench do) or in the model
   frames posed by the sculpt stance (adr-0040 D5)? They differ by 22 / 59 / 81 mm in x at the LJC / TJC / CJC.
4. Are the three reserved modules meant to be the v2 spine only, or may v1's lumbosacral drive use that volume?
5. Is 1.5 kg/l the right bar for "a density the rest can carry", given the pelvis is at 1.85 with nothing reserved in it?

## Run facts

Daedalus on Fable (high effort), Athena on Sonnet (fresh subagent per round, the packaged prompt verbatim), cloud placement; the stride export ran on
Joe's PC through the hip goal's thread. Rounds: 3 (cap). Wall clock: P1 12 min, P2 62 min, P3 72 min; turns about 45 / 95 / 110. Two container
restarts, no work lost. J-gates answered by Daedalus under Joe's standing rule of 2026-12-09 (no cards mid-run): J1 (the proposal) and every in-run
choice are in `ledger.md`. Baseline `fy test` on this branch before any non-experiment file changed: 3524 passed, 15 failed, 73 skipped (the 15 are
main's known reds, none under `experiments/`).
