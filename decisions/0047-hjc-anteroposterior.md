---
id: adr-0047
status: accepted
date: 2026-12-08
links: [adr-0038, adr-0039, adr-0040]
---
## Context

adr-0039 D1 took the hip joint centre's (HJC) lateral offset from Hara et al. 2016 and kept Dumas 2007 Table 1, scaled by the pelvis factor k, for its anterior-posterior (AP) and vertical coordinates. Memo 97 put Hara's data beside those two (`analysis/hjc_ap.py`, `data/hip/hjc_ap.json`): the 60 skeletally mature women of Supplementary Data 1, bilateral mean per subject, ordinary least squares on height, read at Freyja's 1700 mm. Joe asked for this record after memo 97 (the project thread, 2026-12-08: "I'll go with your recommendations").

**The frames.** Hara's HJC is given from the midpoint of the two ASIS, in the conventional gait model's pelvis frame, whose transverse plane holds the ASIS and PSIS (paper, Methods, "Data processing"). Dumas's RASIS and MPSIS share y = -13 mm in its ISB pelvis frame, so its transverse plane is the same plane. Dumas's HJC from the ASIS midpoint is (HJC - RASIS) x k. Both are independent of pelvic tilt.

**The numbers at 1700 mm** (`data/hip/hjc_ap.json`):

| | Hara fit | 95% CI / PI | resid SD | Dumas x k (the model) | model minus fit |
|---|---|---|---|---|---|
| AP from the ASIS midpoint | -48.26 mm | ±2.18 / ±11.42 | 5.60 | -34.80 | +13.46 mm, +2.40 SD |
| vertical from the ASIS midpoint | -80.15 mm | ±2.04 / ±10.66 | 5.23 | -84.35 | -4.20 mm, -0.80 SD |

**The two pelvises are not the same shape.** Hara defines pelvic depth as the distance from the midpoint of the two ASIS to the midpoint of the two PSIS (paper, Table 1, read 2026-12-08 from the PDF Joe uploaded), measured on CT bone. That is Dumas's RASIS-to-MPSIS distance, (87 + 108) x k = 205.6 mm. Hara's women at 1700 mm average 147.5 mm (resid SD 7.0). The 58 mm difference is not a definition mismatch. Dumas 2007's landmarks come from Reed et al.'s data, which were not CT bone positions, and Hara notes that soft tissue over the ASIS and PSIS makes measured depth systematically larger than bony depth (paper, Discussion, citing Sangeux, its reference 12). Soft tissue alone is unlikely to explain 58 mm; this record does not resolve which Dumas landmark is off.

So the AP correction depends on the landmark it is anchored to. From the ASIS midpoint, the model's HJC is 13.5 mm too far forward. From the PSIS midpoint it is 71.6 mm too far forward (Dumas 170.8 against Hara's 99.2 mm, the difference of the two fits). The model has no ASIS or PSIS of its own. It places the HJC from the lumbosacral joint (LJC), 56.94 mm ahead of it (`thigh_right_pos_x`), and Hara gives no LJC.

## Decision

Proposed; Joe to accept, amend or decline each point.

**D1.** **Anchor at the ASIS midpoint.** It is Hara's own origin, it is the landmark nearest the HJC, and it is the only one of the two that Hara's coordinates are reported from. The HJC's AP coordinate becomes Hara's -48.26 mm from the ASIS midpoint, with ±2.2 mm (95% CI of the mean) and ±11.4 mm (95% PI). The ASIS stays Dumas x k relative to the LJC, so the HJC moves 13.46 mm back relative to the LJC: `thigh_right_pos_x` goes from 56.94 to 43.47 mm.

**D2.** **k is not recomputed.** ADR 0038's pelvis length (LJC to the sagittal projection of the HJC, normalised by Dumas's 107 mm) stays on Dumas's HJC, as Dumas's BSIPs are defined on it. Recomputing it on the moved HJC would shorten the pelvis length from 112.82 to about 107.3 mm and rescale every segment. As in adr-0039 D1 for the lateral offset, the joint position and the BSIP normaliser are allowed to come from different sources, and this record says so.

**D3.** **The vertical stays Dumas x k.** -4.2 mm is 0.80 residual SD, inside the prediction interval, and Hara's vertical comes from the same ASIS anchor whose depth disagreement is unresolved.

## Consequences

- The sheet change, applied by Joe (the preprocessor syncs the sheet; nothing here edits it): the committed HJC's ISB x in 'MuJoCo Reference' row 56, which 'MuJoCo Positions '!B12 reads, from 54 x k to (Dumas RASIS x 87 x k) + Hara's -48.26 mm. The exact cells are to be read from the workbook's formulas before the change, as adr-0039's Amendments line of 2026-12-06 did for the lateral cells.
- The hip line moves 13.5 mm back relative to the LJC. Memo 95 said a move over 20 mm would change record 0040's conclusion. This one does not, and adr-0040's trunk-joint placement is otherwise unchanged.
- The model, every run, `sim/runs/DIGEST.md`, `ENVELOPE.md`, the gait records and the envelope (the thigh's x on the leg line through the knee does not move; the trunk's offset from the hip line does) go stale and are regenerated in one propagation run, as for adr-0039 D1.
- Expected direction, not computed: the sagittal moment arm of the trunk's weight about the hip grows by about 13.5 mm in standing. The standing hip flexion-extension torque from `stand_static` (+3.88 N m at memo 95) moves by roughly the above-pelvis weight times 13.5 mm, on the order of 5 N m.

## Rejected options, and why each one died

**Keep Dumas's AP (status quo).** +2.40 residual SD from the only data set with an error bar, and the BSIP coherence that argued for it does not need the joint to sit there (D2).

**Anchor at the PSIS midpoint (71.6 mm).** It moves the hip far beyond memo 95's 20 mm. It inherits the depth disagreement at its worst.

**Scale Hara's AP by pelvic depth (Hara's -0.317 of depth on Dumas's 205.6 mm, -65.2 mm).** It applies Hara's proportion to a Dumas depth that Hara's own data say is 58 mm too large.

## Amendments
- 2026-12-09. Accepted by Joe, D1 to D3 as written (the project thread: "0047 is good, I have read and approve it"). The sheet edit under Consequences is his to apply; the snapshot, model, runs, gait records and envelope follow it in one propagation run on his PC (memo 104). The value to type is Hara's fit at 1700 mm to two decimals, -48.26 mm (`data/hip/hjc_ap.json#/fits/ap/at_design_stature_mm`, -48.259816), so `thigh_right_pos_x` becomes 87 x k - 48.26 = 43.47 mm at k 1.054395.
