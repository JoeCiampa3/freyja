STATE: base 1ad83bc45f12 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests 3836/3865 | dirty yes (Joe's PC, 12 workers; dirty: this memo and the adr-0040 Amendments line)

# Memo 113b: record 0048 propagated on Joe's PC: the hip line 21 mm forward in the sculpt, the abdomen tilt 3.4 deg (k 1.052736 -> 1.051120)

Prompt: memo 113b (Hephaestus, Ariadne, Joe's PC, 12 workers). Branch `claude/hip-line-ap-pc`, eight commits (this memo the last). Classes used throughout:
**(a)** B24 11.9 -> 3.4 and the k re-closure 1.052736097 -> 1.051119859 (r = 0.998464726, -0.1535 %); **(b)** the 21 mm hip line of
adr-0048 D1, with the spine pins held to the sculpt (your option A); **noise** <= 1e-9 relative, or a hash, banner or inputs key only.
No change was left unexplained.

## Decision summary

- **What it means for Freyja.** Record 0048 is in.
  - The hip and lumbar joints now sit 21 mm further forward in her body, and the abdomen stands at 3.4 deg. Every length is 0.15 % shorter.
  - The pelvis bone is now inside the skin everywhere, and the lumbosacral joint has 20 mm more room behind it.
  - The cost falls on three things that are placeholder spine modules or knife-edge fits: the hip fall zone, the chest pitch actuator
    and the yaw S-D45 box.
- **Numbers that matter**, each beside its reference:
  - PSIS **20.0 / 20.3 mm** under the skin (memo 113 expected about 20; memo 112c 1.6 / 1.8). Sacrum **8.8 mm under** (112c: 8.2 out).
    Pelvis bone outside the skin **0.0 ml** (112c: 6.6).
  - LJC / TJC / CJC skin margins **80 / 52 / 16.0 mm** (60 / 50 / 17.1; memo 113 expected the LJC at 80).
  - Standing: lean **0.787 deg** forward (memo 104b 0.265); hip **0.08 N m** (2.11); lower back **8.60 N m** (13.03).
  - Envelope closure **-0.350 %** (-0.187 %, limit 0.5 %); 35 of 35 gates (memo 104b: 34).
  - Hip fall room with the spine modules **24.3 mm**, against the **29 mm** stroke of the 40 kN cap (memo 106b: 34.3, 40 kN fit).
  - Shoulder roll Bowden preload needed **283.4 N** against your **280 N** (memo 106b: 284.0).
  - Cage at your 7 mm cover **9.74 l** (memo 112c: 9.77). Board **24 / 104 / 160**, unchanged. Leading plan chest **66.3 %** (66.2).
- **Decisions for you:**
  1. Hip fall zone with the modules in the pelvis has no cap (finding 3). Recommend: accept for now. It is the placeholder's geometry;
     re-check when the spine becomes Harmonia components.
  2. Chest pitch actuator no longer places with the reservations on (finding 4). Recommend the same: no change now; re-check with the
     Harmonia spine. It fitted at 4 of 192 spots by 0.02 mm before.
  3. yaw_concepts S-D45 now holds 3 concepts on a 0.01 to 0.03 mm margin, and two tests say it is empty (finding 5). Recommend:
     restate the two tests to the measured 3 concepts, with the knife-edge in the comment, and rerun `arm_speed_sources`.
  4. test_agents_toy's planted claim needs re-placing (margin 1.924 < 2.0). Recommend re-planting it with a margin that does not
     ride on k.
  5. The thorax frame allowance (0.99 l, authored) cites a cage number that is now 0.98 l (finding 14). Recommend updating it to 0.98
     (-0.07 points on every thorax fill, no band changes).
- **What would change this:** a hip-line offset other than 21 mm within record 0048's +-8 mm moves findings 1 to 4 with it. The
  Harmonia spine components replacing the placeholder modules rewrite findings 3, 4 and 13.

## Findings

1. **`fy envelope reserve` stopped on memo 106's pinned spine modules, and your option A fixed it exactly.**
   - The pins in `data/envelope/reservations.yaml` are in each trunk body's segment frame, which follows the model's joints. Under
     adr-0048 D1 the sculpt's trunk sits 21 mm further back in that frame, so the bodies moved back around the pins.
   - Before the correction: pelvis margin 17.0 -> 2.5 mm; the thorax's left-front module 3.95 mm outside the skin. reserve wrote
     `reserved/pelvis.yaml` before stopping; I restored it with `git checkout`.
   - Your ruling (option A, 2026-12-12): every pinned centre x - 21.0 mm, a frame correction, not a design change (commit b50422c).
     Margins after: pelvis 17.0, thorax 13.0 mm, memo 106's to the bit. No layout searched or tuned. The unpinned search's best,
     reported beside and not used, is the mirrored thorax layout at 14.0 mm (memo 106: 13.5).
   - Hole: the reserve products (`reserved/*.yaml`, `reservations_result.json`) record no inputs hash, so nothing flagged them stale
     after the shift. A later change of the hip line or k would leave them silently stale again.

2. **The back fall room did not gain the 21 mm memo 113 expected: reading_a 56.38 -> 56.40 mm.**
   - Memo 113 measured +21 with the occupant fixed in the model frame. Under option A the occupant (the thorax spine module) moves
     with the sculpt, so skin-to-module is unchanged. The back ray's origin moved x 0.69 -> -21.31 mm (b); reading_b (no modules)
     95.10 -> 94.11 mm.
   - The 21 mm went where record 0048 put it: the pelvis bone (finding 15) and the LJC margin (60 -> 80 mm).

3. **Hip fall room, reading_a (spine modules in the pelvis): 34.30 -> 24.29 mm, under the 29 mm stroke of the 40 kN cap: no cap fits.**
   - Memo 106b: 34.30 mm, cap 40 kN, s_res 29 mm. Now `lowest_cap_kN`, `s_res_mm` and `claim_released_kg` are null.
   - Cause (b) with option A, reproduced to 0.01 mm: the reading's ray runs laterally at x = 0, the model's hip line, which is now
     21 mm further forward in the sculpt. Module m2 (a 90 mm cylinder, held to the sculpt at x 8.09 mm in the pelvis ledger frame) is
     now 8.09 mm from the ray in x instead of 29.09, so the ray meets it at 84.36 + sqrt(45^2 - 8.09^2) = 128.62 mm from the midline,
     not 118.69: skin-to-module 162.91 - 128.62 = 34.29 (was 162.99 - 118.69 = 44.30), less the 5 mm clearance and the 5 mm shell.
   - reading_b (nothing reserved) 157.99 -> 157.91 mm. The spine reservation is a placeholder for the Harmonia components, so this
     is a property of the placeholder, but it is the first fall zone with no cap. Your call (question 2).

4. **The chest pitch actuator no longer places with the spine reservations on.**
   - Memo 106b: `chest.pitch.placed` cubemars-ake80-8-kv30, reservations on, at 4 of 192 candidate spots. Its best spot had a 1.57 mm
     skin margin and a 0.02 mm prescreen margin. Now 0 of 10 candidates place with the reservations on; `placed` is null.
   - With the reservations off, all 10 candidates still place at 192 of 192 spots, as before. Roll still places (ake90-8-kv35, on)
     and so does yaw (ak60-39-v3-kv80, on; 8 spots, was 4).
   - Mechanism: the prescreen admitted the old 4 spots by 0.02 mm. Its sample grid is fixed in the ledger frame, whose x moved 21.0 mm
     in the sculpt (grid phase x 0.27 -> 0.13 mod 2 mm), and its z origin is the CJC plane, which k and the tilt moved. So this is a
     sampling knife-edge driven by (a) and (b) together; I did not separate them (a separate packaging run is 9 minutes per variant).
   - The keep-out point P moved 75.98 -> 54.76 mm in the ledger frame: -21.22 = -21.0 (b) - 0.22 (a), the same place in the sculpt.
   - No test reads `chest.*.placed`, and memos 106 and 106b did not report it, so nothing went red. The shoulder drive map reads only
     the pitch and roll rescreen rows (candidates 1 and 0), which were rerun. Your call (question 3).

5. **yaw_concepts: S-D45 gains 3 concepts (memo 106: 0); two tests red, left red.**
   - The 45 mm baseline box goes [81.94, 130.0] mm, 48.06 long -> [81.94, 172.0] mm, 90.06 long.
   - r_box at stations 131 to 172 mm goes 22.07 -> 22.51 to 22.53 mm, against the 22.5 mm a 45 mm box needs: a 0.01 to 0.03 mm margin
     on the arm ledger rebuilt at k 1.051120 (a). Memo 96c recorded the same knife-edge the other way (22.5 -> 22.1).
   - The two tests (test_asb_gb3_the_d45_box..., test_asb_gb3_k044s_values...) assert that S-D45 is empty ("no K044 stack and reducer
     fits"). That is a claim, not a printed number, so I did not restate it under the memo-96b ruling.
   - Downstream: `analysis/arm_speed_sources.py` reads `yaw_concepts.json`; not rerun (not in the prompt). Your call (question 4).

6. **The upper-arm ledger's raster pinhole moved from station 130 to 110 (memo 81 F1, memo 106 F5).**
   - cheb_r_t5 at 110: 32.28 -> 17.81 mm, its centre [1.14, 8.68] -> [-12.85, 23.72]; at 130: 24.49 -> 31.50 mm (pinhole gone).
   - yaw_room G-A2: the pinhole rule's disc at 110 is 15.31 mm against the ledger's 17.81 (-2.50, voxel 2.0): the gate still fails,
     so memo 106 F5's strict xfail still holds. Its reason text still says "at 130"; I left the marker as is.
   - The pins moved: region-held disc 0.89 -> 1.28 mm at 100, 0.0 -> 14.14 mm at 110. Shoulder packaging's ledger pinch station
     130 -> 110 follows.

7. **Memo 106 finding 6's strict xfail removed (test_characterization_geometry), by its own condition.**
   - The marker: "remove when a rebuild moves it off the step". Station 40's lateral skin distance is 34.21 mm, no longer the
     0.25 mm step multiple 34.00, so it is labelled skin and the first lateral skin ray is at 40, as the test asserts. Pin 33.97 -> 34.21.

8. **test_bias: one strict xfail now XPASSes; the marker stays, per your ruling.**
   - At abdomen 3.4 deg: held ankle torque 2.531 N m at kp 1000 > 2.003 at kp 2000 (static 0.299), so
     test_the_held_ankle_torque_falls_as_the_gain_rises passes (memo 104b: 1.306 < 1.636).
   - The other test still fails: the ankle's hold-minus-static shrinks (2.232 -> 1.704 N m) but the hip's grows (0.015 -> 0.046).
   - The removal condition, "when the hold's gain dependence is explained", is not met: the ankle's order flipped with the stance, the
     hip's did not, and nothing explains either. The marker stays and test 1 is a red XPASS(strict).

9. **test_agents_toy: the planted dg-000 claim (t = 2 mm) now has a 1.924 mm margin, short of the 2.0 it needs; left red.**
   - Cause (a): the upper arm is 0.39 mm shorter. The plant is a fixed fixture; re-placing it is a design choice for the toy's owner.

10. **The shoulder roll Bowden preload still falls short: 283.43 N needed against your 280 N.** Memo 106b: 284.01. Roll pair: 269.26
    needed, margin 10.74 N (memo 106b: 269.81, 10.19). The drive map's g6 strict xfail still holds.

11. **Closure (gate 7) -0.187 % -> -0.350 %, limit 0.5 %.** Sum -85.8 ml, of which -80.8 ml is every body x k_new / k_old; the
    remaining 0.01 % is consistent with re-voxelising the trunk at a new grid phase after the shift, not proven. 35 of 35 gates pass.

12. **Trunk joints at the new stance:** abdomen 3.432 deg placed against the sheet's 3.4 (tolerance 0.37); G1 skin margins
    LJC / TJC / CJC 60 / 50 / 17.088 -> 80 / 52 / 16.0 mm (memo 113 expected the LJC 60 -> 80); G6 -2.827 mm against 3.0.

13. **Shoulder fall arc: the spine reservation no longer binds the arm at rest (a knife-edge, cause a).**
    - With the reservations on, thorax module m2 touched the c = 25 mm arm capsule at rest by -0.0135 mm; now it clears by +0.0696 mm.
      The 0.083 mm is k: the modules moved -21.141 mm in the model frame (-21.0 option A, -0.141 k) and the M4 node -21.22 (-21.0, -0.22).
    - Rows binding at rest with the reservations on: R 15 -> 0, A-A 33 -> 22, A-B 24 -> 16, now equal to the reservations-off counts.
      R rows with a cap: 210 -> 219; A-A: 125 -> 133. 82 s_avail / seam leaves flip between 0 and the 112.5 mm run limit as a result.
    - G1 (memo 70's M4 lengths): 185.924 / 176.404 / 166.940 mm, within 0.1 of the restated 185.9 / 176.4 / 166.9 (a).

14. **The cage and the board barely moved; one authored allowance now sits 0.01 l above its source.**
    - Cage (cage_cover.json): fitted enclosure 9.11 -> 9.04 l (memo 112c 9.11); at your 7 mm cover the cavity is 9.77 -> 9.74 l and
      the frame 0.990 -> 0.978 l. T12/L1 mean 1149.0 -> 1151.3 mm (tjc_audit), 45.5 mm above the TJC.
    - The trunk ledgers' usable volume (step 4): thorax 14.4257 -> 14.3916, abdomen 4.0163 -> 4.0117, pelvis 5.1156 -> 5.1020 l. The
      partition planes are at the model's joints, which moved in the sculpt (b) and tilted (a); not a pure x r^3.
    - Board: 288 plans, 24 clear / 104 tight / 160 over / 0 blocked, as memo 112c. Leading plan chest 66.2 -> 66.3 %, abdomen
      60.0 -> 60.1 %. The claims did not change: each fill is the same litres over the new usable volume. test_bodyplan_seed asked
      for a hand recomputation of two rows before its table changes; rows 1 and 4 agree with the build to 0.0005 points on every
      segment (gate 0.01), so the appendix stays as printed and the test carries it onto the live ledgers.
    - `bodyplan/allowances.yaml`'s thorax frame is 0.99 l and cites `cage_cover.json#/cover/7/volumes/t0/frame_l`, which is now 0.9775.
      I did not change your input; at 0.98 every thorax fill falls 0.07 points (question 5). The lower ribs' source is 0.0110 l,
      still 0.01.

15. **The skeleton fit lands where memo 113 said it would.**
    - PSIS 1.6 / 1.8 -> 20.0 / 20.3 mm under the skin (memo 113: about 20 / 20; women about 20 mm). ASIS 27.3 / 29.2 -> 13.1 / 13.9
      (about 13 / 14). Sacrum 8.2 out -> 8.8 under (about 8.7 under). Symphysis 29.2 -> 16.0.
    - Bone outside the skin: pelvis 6.6 -> 0.0 ml, lumbar 0.5 -> 0.0; outside the 5 mm shell 8.4 -> 0.4 ml. The male pelvis for
      comparison 33.0 -> 12.9 ml.
    - Pelvic tilt sensitivity: 0 vertices outside from 0 to 5 deg of extra tilt (was 587 at 0); the count rises past 6 deg.
    - HJC from the fitted ASIS midpoint 45.7 back and 71.2 down (Hara women 48 +- 11, 80 +- 11; 112c 45.8 / 71.3); pelvic depth
      148.4 mm (women 147.5 +- 7).
    - New: the model's own ASIS (from the HJC by the regression) is 0.6 mm outside the skin (was 13.1 under). Nothing reads it as a
      gate; noted for the sculpt work.


## Per-file table (step 5 and step 6 products)

| File | Moved | Class | What moved |
|---|---|---|---|
| data/hip/hjc_lateral.json | 7 of 31 numbers | a | Dumas z residual SD 1.31 -> 1.27 (88 mm x k) |
| data/hip/hjc_ap.json | 12 of 50 | a | AP minus regression 13.5 -> 13.6 (13.573); SD 2.41 -> 2.42; vertical -4.07 -> -3.94 |
| data/envelope/sculpt_stance_statics.json | 20 of 28 | a | design row lsj 4.323 -> 4.312, hip 1.914 -> 1.900, knee 2.518 -> 2.508, cj 0.331 -> 0.330 N m; sculpt stance above-pelvis CoM x rel HJC 23.51 -> 9.50 mm (the abdomen 8.5 deg more upright), lean 0.274 -> 0.784 deg |
| data/falls/room.json | 144 of 296 | a, b | findings 2 and 3; shoulder inboard variants 179.18 -> 164.81 (corridor, reproduced); buttock variant 2 +21.00; back variant 2 +1.01; zone stations x -21.0 (b) |
| tests/fixtures/falls/room_pre_t1.json | 161 leaves followed | a, b | the follow-rule of memo 96b; 9 leaves that differ from the pre-T1 build left, as before |
| data/shoulder/axis_search.json | 0 numbers | noise | inputs key only |
| data/shoulder/demand.json | 505000 of 634119 | a | all within about 0.3 %; G1 5.0042 / 3.4496 / 1.8950 N m |
| data/shoulder/room.json | 620 of 2683 | a, b | M4 node x 75.98 -> 54.76 (-21.0 b, -0.22 a); lengths -0.29 mm (a) |
| data/shoulder/fall_arc.json | 6333 of 12033 | a, b | finding 13; G1 lengths 185.924 / 176.404 / 166.940 |
| data/shoulder/packaging.json | 15016 of 25327 | a, b | finding 4; P 75.98 -> 54.76; pinch station 130 -> 110 (finding 6); demand table -0.15 to -0.29 % |
| data/shoulder/yaw_room.json | 1195 of 2336 | a | G-A2 (finding 6); worst-baseline column: tube 6.31 -> 6.95 mm outer, so the area rule's wall 6.154 -> 4.039 mm and 1608 -> 1242 MPa |
| data/shoulder/yaw_elbow_room.json | 1316 of 2125 | a | end station 268.81 -> 268.42; cylinders re-placed on the new ledger (D30: room 4.75 -> 3.15 mm, harness now lateral; all fit) |
| data/shoulder/yaw_concepts.json | 60393 of 72604 | a | finding 5; fraction-rule concepts 228 -> 204 |
| data/characterization/upper_arm_flexion_clearance.json | 268 of 472 | a | binding points re-placed; no clearance moved > 1 mm |
| data/characterization/upper_arm.json | 4888 of 13211 | a | sections 293.4; distal room row 260 -> 270 (row 270 no longer has a step-multiple ray); volume 0.8351 -> 0.8346 l; lateral worst 678.82 -> 683.28 N m (contact depth 34.00 -> 34.21) |
| data/drives/jnt.shoulder.json | 259608 of 400330 | a | finding 10; port torques within 1 % |
| cad/workbench/* | params, mesh | a, b | hjc_x = leg_hjc_mx + 21.0; 15 points within 3.4e-13 mm of the model |
| data/skeleton/torso_fit.json | | b | finding 15 |
| data/skeleton/{tjc_audit,ribcage_fit,cage_cover}.json | | a, b | finding 14; T12/L1 mean 1149.0 -> 1151.3 mm |
| bodyplan/derived/level0.json, STATUS.md | | a, b | the trunk ledgers' usable volume (finding 14); bands unchanged |

## Runs and gait (step 3, commit 03ff289)

- stand_static: hip R/L 2.107 / 2.111 -> 0.080 / 0.093 N m; lsj 13.027 -> 8.599; tj 4.805 -> 5.219; cj 0.497 -> 0.556; knee
  0.294 / 0.292 -> 1.413 / 1.406; ankle 0.299 unchanged; lean 0.265 -> 0.787 deg forward.
- hold_pose: hip 2.177 / 2.163 -> 0.161 / 0.170; lsj 13.322 -> 8.541; ankle 1.755 / 1.765 -> 2.146 / 2.159 N m.
- rom_sweep: 0 of 135 metrics moved more than 1 %.
- Gait (walk_treadmill 998 s, walk_treadmill_sculpt 742 s; 1285 subject-strides each, no skips): no `meets` flag changed.
  ENVELOPE.md: 138 of 1106 cells moved more than 1 %, every leg worst case within 1 %. Above the pelvis, p95 at 1.4 m/s: lsj_fe
  92.1..93.2 -> 83.6..84.5, tj_fe 61.2..62.8 -> 53.0..54.5, cj_fe 9.9..10.3 -> 8.8..9.1 N m.

## Envelope (step 4, commits bde6080 and b50422c)

- Gates 35 of 35 (memo 104b: 34 of 35, the arms' 3b failed). Closure -0.350 % (finding 11).
- Thigh shear (b): 58.44 mm / 8.333 deg -> 51.20 mm / 7.324 deg. Hip-to-knee lean in x 8.39 mm (29.39 on the old centroid target;
  memo 113 predicted 8).
- Hip checks under the 5 mm flag: signed +0.026 -> +0.052, lateral -0.232 -> -0.315, step -0.444 mm.
- Trunk joints (finding 12). G2 -1.91 -> -1.955; G3 0.773 -> 3.408; G4 -20.783 -> -20.523 (limit 60.83); G5 -0.267 -> -8.568.
- Offsets: zero-pose skin margins at the stack +19 to +21 mm (b). Stance CJC 14.327 -> 13.051 mm, with the ankle lean 11.901 ->
  5.765 (the shell is 5).
- Corridor best column d -5 -> -25 mm (b; 5 mm grid), minimum diameter 70, corridor 56 mm, both unchanged.
- Reserve: finding 1.
- Examples (model-frame poses): pelvis box 37.12 / -11.63 -> 16.13 / -16.29; with the poses moved -21 mm to keep their sculpt place:
  37.12 / -11.59. The rest is (a).

## Skeleton and the board (step 6, commit 1ad83bc)

See findings 14 and 15. BodyParts3D at 2c83c69 (`--source`) and the NIH female pelvis (`--pelvis-source`) were read from outside
the repo; the two helper files in the repo root were never staged, and they are deleted at the end of this run.

## Thread and rework queue (step 7)

- `fy thread build`: 74 files, 0 changed; 36 records, 2 work items, rework 2, errors 0, warnings 0.
- `fy thread impact snapshot#/stand_abdomen_tilt_deg`: no work item and no output reads the tilt directly. It reaches the work
  items through k: through every length and inertia in the snapshot.
- `fy thread why`:
  - work.upper-arm-cad (stale since its 2026-10-27 stamp): 1 address, upper_arm_right_length 0.255235 -> 0.255422 m.
  - work.upper-arm-characterization (stale since 2026-12-06): 46 addresses. 34 snapshot (the forearm and hand lengths, CoMs and
    inertias), 5 in upper_arm_R.yaml (length 291.23 -> 293.42, joint station 36 -> 38, inputs hash), 2 in the sections CSV (hw_lat
    at 40: 34.3 -> 34.21), 2 in the flexion clearance, 2 in the fall room, 1 forearm inputs hash.
- Both items were stale before this branch (rework 2 at its base). Nothing stamped, no record changed.

## Envelope cache (step 8)

`fy envelope cache push`: pushed 10 files, 266.8 MB, as **envelope-cache-4d0cae31273a** (60 s). `fy envelope cache key` agreed: the
local cache matches the committed ledgers.

## Tests

- Step 9 `fy test` (12 workers, PowerShell): ran 57 files, reused 2798 tests in 157; 1061 passed, 4 failed, 4 skipped, 3 xfailed;
  353.0 s; no TRACE HOLE in any run of this branch. `fy state`: ran 7 files, reused 3727 tests in 207; 136 passed, 4 failed; 208.8 s;
  tests 3836 / 3865.
- The 4 reds, each a finding left for you: test_yaw_concepts 2 (finding 5), test_agents_toy's planted claim 1 (finding 9), test_bias's
  gain-order test 1, an XPASS against its strict xfail (finding 8).
- Memo 111's five strict xfails:
  - Four still hold: packaging r_c 13.36 mm; roll preload, now 283.43 N; the yaw-room pinhole, now at 110, with its reason text
    still saying 130; the agents-toy cylinder.
  - The fifth, the station-40 ray, is removed by its own condition (finding 7).
  - test_bias's second gain-order test still xfails.

Pins moved under the memo-96b ruling, each with its old value in a comment, are listed in the step commits (03ff289, bde6080,
7183b64, 1ad83bc). Two strict-xfail changes: memo 106 F6 removed by its own condition (finding 7); test_bias kept (finding 8).

## Times (Joe's PC, 32 logical CPUs, 12 workers)

| Step | What | Time |
|---|---|---|
| 1 | code; fy test (no record current in this clone: 214 files) | 1244.5 s |
| 2 | fy build; fy test (129 files) | about 3 s; 577.4 s |
| 3 | gait 998 + 742 s; fy test (214 files after a PATH change, then 59) | 1216.5 + 341.4 s |
| 4 | envelope 734 s (build 235.8, gates 266.6, hip 100.8, free 68.5, corridor 20.7, reserve 18.0, rest 23.6); fy test (90 files) | 454.4 s |
| 4b | reserve after option A 25.3 s; fy test (57 files) | 414.7 s |
| 5 | analyses about 1590 s (packaging 545.9, fall arc 528.5, shoulder room 250.8); fy test (75 files) | 923.3 s |
| 6 | generators 335.5 s (tjc_audit 148.1, ribcage_fit 78.2, cage_cover 59.6, skeleton fit 48.0); fy test over 5 and 6 (38 files) | 799.0 s |
| 7, 8 | thread build, impact, why; cache push | seconds; 60 s |
| 9 | fy test (57 files), fy state (7 files) | 353.0 s; 208.8 s |

## Mistakes

1. During the fy test of commit b50422c I called `--help` on the analyses to read their arguments. hjc_lateral, hjc_ap and
   sculpt_stance_statics take none, so they ran and rewrote their outputs mid-run. I kept those files out of that commit, and step
   5's proper rerun was byte-identical.
2. I ran fy test from PowerShell after earlier runs from Git Bash. PATH is part of every record, so step 3's run reran all 214
   files (1216.5 s instead of a few hundred). Every later run was from PowerShell.
3. I edited a test_gait_extract pin after step 3's fy test and had to rerun fy test (341.4 s) before committing.
4. In step 4 I ran trunk-joints before the corridor; trunk_joints.json records the corridor's best d, so I reran it (4.0 s).
5. Commit d3d573a's red tally says test_cad_workbench "15 + 11 errors"; its log says 4 failed + 11 errors. The totals in that
   message (75 failed, 20 errors) are right.
6. I edited demand.yaml and the fall arc's MEMO70 lengths while the step 5 runner was going, so I had to stop it before packaging
   and rerun the fall arc.
7. My first recomputation of memo 84's table took the mu = 0.00 Bowden tables; the mismatch showed it before any edit.
8. The first fy test of step 5 ran before every pin had moved. The packaging table test stops at its first row, so I learned axes 2
   and 3 only on that run. I folded the next run into step 6's.

## Questions for Joe

The five decisions in the summary, plus:
6. adr-0040 has two `## Amendments` headings (lines 60 and 62, from before this branch). I added this run's line under the second
   and left the duplicate.
