STATE: base 6de9e152275a | brief architecture sha256:e5018ff61b80, ariadne sha256:80f142218342 | snapshot sha256:a5b1487ee863 | tests 3367/3477 | dirty yes

# Memo 97: the hip registered on the mesh (adr-0039 D2 to D4), and Hara's AP and vertical HJC

## Decision summary

- **What it means for Freyja.** The pelvis and thigh bodies now read the same hip. The conform no longer slides the sculpt 11.85 mm sideways at the hip; the thigh frame's origin is the model's HJC (87.8 mm, adr-0039 D1) placed in the unmoved sculpt. A hip part placed in the thigh frame is now checked against the skin that is really there: the oracle was over-reporting lateral room at the hip by 11.97 mm.
- **Numbers that matter:**
  - hip-plane step between the bodies: **-0.4 mm** (was -11.97; flag 5 mm, adr-0039 D4).
  - signed skin depth of the model's HJC: **74.74 mm thigh frame, 74.78 mm pelvis frame** (was 86.14 and 74.78).
  - lateral skin distance from the HJC at the hip plane: **75.98 / 75.76 mm** (was 87.75 / 75.78; adr-0039 predicted 75.8).
  - thigh shear between hip and knee: **58.44 mm, 8.32 deg** (was 68.94 mm, 9.79 deg).
  - volumes: thigh 6.4433 l against 6.4441 under the old target (-0.012%), pelvis 5.5640 l unchanged; closure **+0.022%** (gate 0.5%, was +0.025%).
  - Hara 2016 HJC from the ASIS midpoint at 1700 mm: **AP -48.3 mm, vertical -80.1 mm**; the model (Dumas x k) is -34.8 and -84.4, so its hip is **13.5 mm (2.40 residual SD) too far forward** and 4.2 mm (0.80 SD) low.
- **Decisions for Joe:**
  1. Merge this PR only after the PC run in `pc-propagation-prompt` (memo 97b) has replaced the cloud-built products with Windows ones and pushed the cache. Recommend yes.
  2. Finding 2: `analysis/fall_room.py` stops ("buttock: the row's centre is not in the right half"). Recommend letting fall_room take the posterior ray from the right half of the pelvis section, rather than from the ledger's whole-section Chebyshev centre, which flipped to the left buttock on a 1 mm voxel-phase change.
  3. Finding 3: the AP coordinate. Recommend opening a record (proposed) that moves the HJC's AP to Hara's -48.3 mm from the ASIS midpoint, keeping Dumas's vertical. It shifts the hip line 13.5 mm back, under memo 95's 20 mm threshold, so record 0040's conclusion stands either way.
- One red turned green: test_envelope_arm_independence passes (memo 96 had it failing on main).
- **What would change this:** a Windows rebuild whose thigh shear or volumes differ from these beyond the last printed digit; or Hara's pelvic depth turning out to be ASIS-to-PSIS as Dumas defines it (finding 4), which would make the frames disagree and the AP comparison need a correction.

## Findings

1. **adr-0039 D4 holds.** All three quantities are under the 5 mm flag and the flag is down (`data/envelope/hip_registration.json`):

   | Quantity | Before (main) | Now |
   |---|---|---|
   | signed skin distance at the HJC, pelvis minus thigh frame | -11.36 mm | +0.04 mm |
   | lateral skin distance at the HJC plane, pelvis minus thigh | -11.97 mm | -0.22 mm |
   | lateral step of the right-half sections at the hip plane | -11.97 mm | -0.44 mm |
   | pelvis body origin, y in the conformed mesh | -11.85 mm | 0.00 mm |
   | thigh body origin, y | -87.80 mm | -87.80 mm |

   The remaining 0.2 to 0.4 mm is the 2 mm voxel grid and the 1 mm station step (`hipcheck.STEP_IN_MM`). Closure: 52.7270 l of bodies against the mesh's 52.7155 l, +0.022% (`trunk_bodies.json`, gate 0.5%, ADR 0007 D10).

2. **fall_room stops on a Chebyshev tie in the pelvis ledger.** The pelvis section is nearly symmetric, so its largest inscribed circle has two near-equal positions, one per side. Not moving the trunk by 11.85 mm changed the voxel phase by 1.85 mm (11.85 mod 2), and from station 50 down the ledger's Chebyshev centre now sits in the left half (station 50: cy +49.39, r 101.59 mm; before cy -49.58, r 101.76). `fall_room.posterior` requires a right-half centre and raises. I did not patch it: it is a method choice. `data/falls/room.json` is left as committed (stale: its hip origins are the old ones), and `tests/test_fall_room.py` errors (7). Recommended fix in decision 2 above.

3. **The model's HJC is 13.5 mm too far forward against Hara's women.** `analysis/hjc_ap.py` (new, `data/hip/hjc_ap.json`) fits Hara's raw data as `hjc_lateral.py` does: 60 skeletally mature women, bilateral mean, OLS on height. At 1700 mm:

   | | Hara fit | 95% CI / PI | resid SD | Dumas x k (model) | model minus fit |
   |---|---|---|---|---|---|
   | AP from ASIS midpoint | -48.26 mm | ±2.18 / ±11.42 | 5.60 | -34.80 | +13.46 mm, +2.40 SD |
   | vertical | -80.15 mm | ±2.04 / ±10.66 | 5.23 | -84.35 | -4.20 mm, -0.80 SD |

   The frames match: Hara's origin is the ASIS midpoint with the ASIS-PSIS plane transverse; Dumas's RASIS and MPSIS share y = -13 mm, so its transverse plane is the same, and its HJC from the ASIS midpoint is (HJC - RASIS) x k. If the HJC took Hara's AP and the LJC and ASIS stayed Dumas's, the hip line moves 13.5 mm back relative to the LJC; memo 95 said a move over 20 mm would change record 0040's conclusion, so it does not. Nothing in the model changed (rule 3).

4. **The two pelvises disagree on depth, and I cannot say by how much.** Dumas's ASIS-to-PSIS distance is (87 + 108) x k = 205.6 mm. Hara's `pelvic_depth_mm` at 1700 mm is 147.5 mm (resid SD 7.0). Normalised by depth, Hara's HJC sits at -0.317 (SD 0.034) of it, Dumas's at -0.169. The extract does not record Hara's definition of pelvic depth (the PDF is outside git), so this may be a definition difference and not a 58 mm disagreement. Until it is read from the paper, finding 3 rests on the ASIS midpoint being the same landmark in both, which it is by definition, not on the depths.

5. **What moved downstream.** Thigh only, as D2 says:
   - thigh worked examples: components feasible 33.40 → 33.91 mm, colliding 37.49 → 32.47, outside -33.28 → -35.65; the rod gate 5 feasible 16.63 → 12.96, infeasible -8.19 → -11.90 (pins updated in `test_envelope_occupancy_cli.py`, both still feasible and infeasible as intended). The sections at station 275 sit 3.7 mm further medial in the thigh frame (11.85 x 125/400).
   - foreign pod: groin unit margin -22.99 mm, unchanged (it reads the pelvis and model frames).
   - free thigh ledger: free volume 5.6756 → 5.6748 l, largest free sphere 110.0 → 109.41 mm.
   - pelvis: voxel phase only. Box example infeasible -11.75 → -11.67 mm (pin updated in `test_envelope_frames.py`); min inscribed radius 99.16 → 99.35 mm; spine modules in the pelvis 1.03 mm to the right (y 0.67 → -0.36), same arrangement; thorax arrangement unchanged (station 133).
   - shank, foot, abdomen, thorax, head and neck, arms: identical values; only the inputs hash moved (finding 6).

6. **Hashes.** The leg and trunk ledgers' inputs hash now includes the hip target (`trial.legs_hash_extra`, the trunk's `"hip"` key, in `cli.py` and `gates.py`), so a cache built under the old target cannot pass as current. The arms' hash does not include it: their fields do not depend on it. The committed leg and trunk products here are **Linux-built** (legs ff8b352beb1c, trunk 9846bfb1480d); the arm products are the committed Windows ones, reverted because only their hash moved. In this cloud clone that leaves the arm caches on a Linux hash, which is why test_envelope_liveorigin (3) and test_envelope_product_hashes (1) fail here; on Joe's PC after `fy envelope build` they pass. The gates products carry the Linux gates hash, as in memo 96.

## What was built

- `tools/envelope/register.py`: `HIP_LATERAL_TARGET = "section"`; `make_registration(..., hip_target)` sets the HJC node's lateral target to the hip-plane section centroid (D2), or the sheet's offset (`"model"`, the rejected status quo, kept for the report). The leg line and the thigh origin stay at the sheet's 87.8 mm.
- `tools/envelope/hipcheck.py`: `registration_numbers` gives the section centroid, the thigh shear under both targets, and the bodies rebuilt under the status quo; `frame_numbers` reports `hip_section_centroid_from_midline_mm` and `model_hjc_minus_hip_section_centroid_mm` in place of `mesh_hjc_separation_from_midline_mm` and `hip_spacing_difference_mm` (D3). `alternative_shear_target` became `status_quo_shear_target`.
- D3 renames: two comments in `trunk.py` and `trunk_joints.py`; `analysis/hjc_lateral.py` reads the new key (its output changed only in that source string). `tests/test_hip_registration.py` fails on any unquoted "mesh HJC" in `tools/envelope/`.
- `analysis/hjc_ap.py`, `data/hip/hjc_ap.json`, `tests/test_hjc_ap.py`.
- `docs/envelope-component-contract.md`'s hip paragraph rewritten; adr-0039 got an Amendments line (implementation, no decision change).

Tolerances I chose: `test_hip_registration` holds the status-quo volumes to the ledgers' within 0.1% (the measured difference is 0.012% thigh, 0.0003% pelvis; a re-sheared thigh is re-voxelised, so equality is not expected). Every other limit is adr-0039's or an existing test's.

## Tests

`fy state` (fresh cloud clone, so no records: every file ran) on 6de9e15: 198 files, 3367 passed, 31 failed, 7 errors, 72 skipped; 4117.5 s, 2 at a time. Every red file, by cause:

- **The downstream propagation this PR hands to the PC run** (memo 97b): shoulder_room (2), shoulder_fall_arc (1), shoulder_packaging g2 and g6 (2), yaw_room (1), yaw_elbow_room (1), elbow_flexion_clearance (1), analysis_inputs_hash (5), envelope_liveorigin (3), envelope_product_hashes (1). Each names a stale output or a cache-ledger hash mismatch: the trunk caches changed bytes (origin) and, in this clone only, the arm caches carry the Linux hash while the committed arm ledgers keep the Windows one.
- **fall_room** (7 errors): finding 2.
- **On main already**, checked on a main worktree in this session: shoulder_packaging g5 (delta_theta_res 13.36 against 8.68) and drives_shoulder g6 (the roll loop's preload, memo 96c's roll-preload finding). test_bias (2): memo 96 finding 7.
- **The rework queue until Joe stamps** work.upper-arm-characterization and work.upper-arm-cad: characterization_file gf5, thread_csv, thread_hook, ui_graph (3), ui_impact (2), ui_why (2).

One file turned green: **test_envelope_arm_independence passes** (3 passed, 3973 s). Memo 96 reported it failing on main: displacing the arm vertices changed the thigh volume. With the hip section no longer moved 11.85 mm outward, no arm vertex enters the thigh field. I did not dig further.

Targeted runs while iterating: test_envelope_register 19 passed (4 failed before the change), test_hip_registration 10 passed, test_hjc_ap 7 passed (failed at collection before the script existed), test_envelope_frames and test_envelope_occupancy_cli 23 passed after the two pins.

## Mistakes

- My first cloud build left the trunk hash without the hip key; I noticed the pelvis values moved under an unchanged hash, added the key and rebuilt (16 min lost).
- Two pins in `test_hjc_ap.py` were typed from a hand estimate (2.41 SD, -4.3 mm) before the script existed; the script gives 2.40 and -4.2, and the pins now hold the script's values.

## Questions for Joe

1. The fall_room fix (finding 2): right-half posterior ray, as recommended, or another rule?
2. The AP coordinate (finding 3): open a proposed record to take Hara's AP, or keep Dumas's for coherence with the BSIPs?
3. Hara's definition of pelvic depth (finding 4): can you read it from the supplement on your PC (data/literature/hara2016-srep37707-s1.pdf)?

## Addendum (2026-12-08, after Joe's rulings)

- Joe accepted all three recommendations. Finding 4 is settled from the paper (the PDF Joe uploaded): Hara's Table 1 defines pelvic depth as the distance from the ASIS midpoint to the PSIS midpoint, measured on CT bone, which is Dumas's RASIS-to-MPSIS distance. **The 58 mm difference is real, not a definition mismatch.** It means the AP correction depends on the anchor: 13.5 mm from the ASIS midpoint, 71.6 mm from the PSIS midpoint. `decisions/0047-hjc-anteroposterior.md` (proposed) anchors at the ASIS midpoint, keeps k on Dumas's HJC, and keeps the vertical. `analysis/hjc_ap.py`'s caveat now states the definition (`data/hip/hjc_ap.json` regenerated; only that string changed).
- Finding 2's fix (a right-half posterior ray in `fall_room`) goes to the PC run (memo 97b), which has the Windows caches it must be built on.
