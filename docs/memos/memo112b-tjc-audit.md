STATE: base 9d0ee6beeda8 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3772/3845 | dirty yes (cloud, 2 workers; dirty: this audit)

# Memo 112b: the TJC is not at Freyja's T12/L1. Her T12/L1 is about 45 mm higher

No brief: Joe asked for this in the project thread on 2026-12-12, after memo 112. In CAD he saw the TJC at the bottom of what looked like
T11. He would accept passing the 133 mm lumbar room to the spine design thread if that is where the TJC belongs, and otherwise wanted it
audited rather than accepted.

## Decision summary

- **What Joe saw.** The TJC touches the bottom of T12 (0.8 mm away), level with the T12/L1 disc and 14 mm behind its centre. The memo
  108 spine mesh ends at L1, so the lowest bone in CAD is L1. The one above it, which looks like T11, is T12.
- **Why that confirms nothing.** Memo 108 mapped heights so that the fitted T12/L1 lands at the TJC's height. The TJC sitting on T12/L1
  is how the fit was built, not a check of it.
- **Three estimates that do not use the TJC** put her T12/L1 at **1158, 1139 and 1150 mm**, against the TJC's **1103.7 mm**:
  - From her 10th rib: her ANSUR II tenth-rib height plus the skeleton's own rise from its 10th rib's lowest point to T12/L1 (58 mm).
    This one is ±19 mm.
  - From trunk proportions: the skeleton's own split of L5/S1-to-C7/T1, laid between her LJC and CJC.
  - From lumbar length: her LJC plus women's mean lumbar length, 179 ± 13 mm (Hay 2015).
  - All three are 35 to 54 mm above the TJC. **Mean: 45 mm above, about 1.3 lumbar levels.**
- **A fourth, separate check agrees.** Memo 108's fit puts her 10th rib's lowest point at 1053 mm. Her ANSUR tenth-rib height is
  1102 ± 19 mm, so the fitted rib is **49 mm too low (2.6 SD)**. Refit with T12/L1 at the mean, it is 13 mm low (0.7 SD).
- **Why.** The model's TJC is Dumas's boundary between thorax and abdomen. It sits at the 10th-rib level (Dumas 2015 puts his spine
  landmark at the 10th rib 1 mm below the TJC). In the skeleton the 10th rib's lowest point is level with L2, 58 mm below T12/L1. So
  Dumas's TJC is near L1/L2, not T12/L1. Memo 108 treated the two as the same point.
- **What changes if the fit is re-anchored** (T12/L1 at 1149 mm, the model untouched):
  - The lumbar column becomes **173 mm** (was 133; women 179 ± 13).
  - Inside the cage: **+0.14 l** (8.97 to 9.11 l on memo 108's basis).
  - The lower ribs nearly leave the abdomen (0.039 to 0.012 l).
  - The sternum comes 2.5 mm out of the skin at one station (was 0.2).
- **Decision for Joe:** re-anchor the skeleton fit's T12/L1 at 1149 mm and keep the model's TJC where it is (recommended). The fit is a
  drawing of her anatomy, and the TJC is the sim's segment boundary, so they can differ. This means rerunning memo 108's fit, memo 109's
  cover and zone numbers, the abdomen's lower-ribs allowance and memo 112's lumbar. The alternatives are moving the model's TJC too (a full
  propagation run, not recommended), or keeping everything as it is.
- **For the spine design thread, either way:** measure the junction and lumbar zones from the anatomy, not from the model's TJC. The model's
  TJC is about L1/L2.
- **What would change this:** a skeleton whose 10th rib sits differently relative to T12/L1 (the source is one man), or ANSUR's
  tenth-rib landmark meaning something other than the bony rib's lowest point.

## Findings

1. **Where the TJC is on the memo 108 spine.** TJC (24.5, 1103.7, 0). Fitted T12: y 1086.8 to 1139.4, body centre (36.4, 1122.3); nearest
   vertex 0.8 mm. L1: body centre 1089.7, nearest 5.4 mm. T11: nearest 31.7 mm. The TJC minus the fitted T12/L1 disc centre: (-14.2, -1.9,
   0) mm.

2. **What the model's TJC height is.** `data/envelope/trunk_joints.json`: the TJC is a least-variance mix of two estimates, 78.5 % the
   neck estimate (the CJC less the sheet's thorax length, Dumas 313 mm x k) and 21.5 % the back estimate (RR10 at the ANSUR II tenth-rib
   height, Dumas 2015 Table 1 abdomen frame). The tenth-rib height on her is 1101.75 mm (ratio 0.6485 x stature, SD 18.8 mm). Both
   estimates are Dumas's segmentation, and Dumas 2015 puts MSR10, the spine at the 10th rib, 1 mm below the TJC.

3. **The skeleton's own 10th rib** (`source`): the lowest point of each 10th rib is at 1025.4 mm, 57.9 mm below the T12/L1 disc (1083.3),
   between the L2 (1034.4) and L3 (1001.9) body centres. That agrees with the textbook subcostal plane, the lowest costal margin, at L3.

4. **The three estimates** (`estimates_t12_l1_height_mm`):

   | estimate | T12/L1 height, mm | above the TJC, mm | spread |
   |---|---|---|---|
   | 10th rib: 1101.75 + 57.9 x 0.9724 (her LJC-to-CJC over the source's) | 1158.1 | 54.4 | ±18.8 (ANSUR SD) |
   | proportion: L5/S1-to-C7/T1 split of the source, between her LJC and CJC | 1139.2 | 35.5 | one skeleton |
   | lumbar: LJC + 179 mm x cos 17.6 deg (the fitted column's lean now) | 1149.6 | 45.9 | ±12.4 (Hay SD) |
   | mean | 1149.0 | 45.2 | |

5. **The ribcage refit at each** (`refits`, memo 108's wide method, only the T12/L1 height changed; the memo 108 row reproduces
   `ribcage_fit.json` to the last digit):

   | T12/L1 set at, mm | 1103.7 (memo 108) | 1139.2 | 1149.0 | 1158.1 |
   |---|---|---|---|---|
   | fitted 10th rib lowest, mm (ANSUR 1101.75 ± 18.8) | 1053.2 | 1080.8 | 1088.5 | 1095.6 |
   | lumbar chord LJC to T12/L1, mm (women 179 ± 13) | 132.8 | 164.2 | 172.9 | 181.0 |
   | the TJC, lumbar levels below T12/L1 | 0.08 | 1.09 | 1.31 | 1.48 |
   | inside the cage, thorax, l | 8.968 | 9.141 | 9.112 | 9.108 |
   | bone-size frame, l | 0.842 | 0.827 | 0.810 | 0.796 |
   | cavity at bone size, l | 8.139 | 8.324 | 8.311 | 8.321 |
   | abdomen ribs + cartilage, l | 0.039 | 0.016 | 0.012 | 0.008 |
   | front midline skin to bone, min / median, mm | -0.2 / 5.8 | -1.9 / 4.5 | -2.5 / 4.6 | -2.8 / 4.8 |
   | side (90 deg) min / median, mm | 13.1 / 23.4 | 11.0 / 24.7 | 10.1 / 21.5 | 10.9 / 21.1 |

   These are on memo 108's basis (ribs where the warp puts them). Harmonia now uses memo 109b's ribs moved out to 7 mm under the skin
   (inside 9.43 l). That number would move by about the same amount but has not been recomputed.

## How it works

`analysis/tjc_audit.py`, with three small functions in `tools/skeleton/torso.py` (`t12_l1_from_rib10`, `t12_l1_from_proportion`,
`t12_l1_from_lumbar_length`). It calls memo 108's own `load`, `body_masks` and `volumes`, and rebuilds the wide warp with T12/L1 mapped
to each height. It writes `data/skeleton/tjc_audit.json` and `tjc_audit.png` (side views, memo 108 and the mean). It writes no meshes and
changes no committed fit.

## Choices I made

- **The model's TJC can stay.** It is Dumas's segment boundary, and his inertial parameters are defined on it. Moving it would be a
  model change with a full propagation run, and the skeleton fit does not need it.
- **I recommend the mean (1149 mm)** of three estimates that fail in different ways. The 10th-rib one is the most direct but carries
  ANSUR's ±19 mm. The proportion one rests on one man's spine. The lumbar one borrows the current lean. The fourth check, the fitted 10th
  rib against ANSUR, does not depend on the choice: memo 108's placement is 2.6 SD low on it.
- **The 0.9724 scale** in the 10th-rib estimate is her LJC-to-CJC height over the source's L5/S1-to-C7/T1. Without it the estimate
  would be 1.6 mm higher.

## My mistakes

- Memo 108 (mine, two days ago) equated Dumas's TJC with T12/L1 and used it to pin the ribcage's height. I wrote there that the
  TJC check was "independent of the trunk chain" for front-to-back and sideways only, but I never said that the heights were set by it,
  and that is the part that was wrong.
- The audit's first run labelled vertebral levels from a list that stopped at L1, so it reported "L1" for points at L2. I replaced it
  with a count of lumbar levels before writing anything up.

## Process

- `CONVENTIONS.md` (rule 7): the analysis row and the `data/skeleton/` row name `tjc_audit.py` and its outputs; a generated-file row.
  `docs/levers.md`: memo 112's lever row is rewritten as "Where T12/L1 sits in the skeleton fit", with these numbers.
- Tests: three for the estimate functions (written first, failed on import), two for the committed audit (the memo 108 row reproduces
  `ribcage_fit.json`; the mean is the mean of the estimates and is the one refit). `tests/test_skeleton_torso.py`: 18 passed.
- fy state (cloud, the envelope cache pulled): 39 files ran (755 passed, 2 skipped, 0 failed, 148 s), 3095 tests in 174 files reused;
  3772 passed, 0 failed in all.

## Questions for Joe

1. Re-anchor the skeleton fit's T12/L1 at 1149 mm and rerun what depends on it (recommended), move the model's TJC too, or keep it?
