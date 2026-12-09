---
id: adr-0039
status: accepted
date: 2026-12-06
links: [adr-0002, adr-0007, adr-0038]
---
## Context

Roadmap leaf `rm.v1-hip-registration-decided` (ADR 0007 D11, memo 39 item 6b). The model puts the right hip joint centre (HJC) 92.43 mm from the midplane; the envelope's "mesh HJC" is 75.95 mm (`data/envelope/hip_registration.json`; memo 39 quotes 75.60 for the v2 sculpt). The conform translates the leg so that the mesh's 75.95 point lands on the model's 92.43, so in the model frames the thigh body sits 16.5 mm lateral of where the pelvis body ends at the hip plane (lateral skin distance from the HJC 87.75 mm in the thigh frame, 71.22 mm in the pelvis frame; the check's flag is 5 mm). Two questions are tangled in that 16.5 mm: where Freyja's HJC is, and how the sculpt is registered to it. This record answers both.

**Where each number came from.** The 92.43 mm is Dumas et al. 2007 Table 1's female HJC, (54, -93, ±88) mm from the lumbosacral joint, Reed-based and with no published error bar, times the pelvis factor k = 112.387 / 107 = 1.0503 (ADR 0038). It was committed in September 2026 (ADR 0002, the sheet's Joint Sources row) for coherence with the Dumas pelvis BSIPs, and the chat that committed it ("Anthropometric reference document structure", 2026-09-20) cited as corroboration that 2 x 88 = 176.0 mm is within 0.4 mm of the 175.6 mm inter-HJC then live. That comparison used the unscaled 88. The October scaling (ADR 0038) moved the model's value to 92.43, so the corroboration no longer holds: the model's inter-HJC is 184.86 mm, 9.3 mm wider than the figure it was checked against, and nothing re-ran the check. ADR 0002's own rationale line still reads **[CONFIRM reason]**. The coherence argument also does not reach the lateral coordinate: the Dumas pelvis length, the BSIP normaliser, is lumbosacral joint to the sagittal projection of the HJC, and ADR 0038's stature closure uses the HJC's x and y only, so the lateral offset enters no mass, centre of mass, inertia or length.

The 175.6 mm (87.8 per side) came from "Modeling HJC position accuracy" (2026-07-14): a height-only regression fitted in chat to the raw data in Hara et al. 2016's Supplementary Data 1, which Joe had uploaded. It was frozen for the Fusion model in July and never entered the repo. The older 173.2 mm "locked" inter-HJC (86.6 per side) traces to a June 2026 chat outside this project; its derivation is not recoverable here, and the 240 mm inter-ASIS width once paired with it was back-computed from it through Harrington and is circular. The sheet already records 173.2 as retired.

The 75.95 mm is not an HJC estimate. It is the area centroid of the right half of the sculpt's horizontal section at the HJC height (`register.py`, `centroids["hjc"]`), 66 mm above the crotch, where the section is the pelvis, not a thigh. Nothing in its derivation refers to a joint. Memo 28 used it as the leg's section centre for the shear, and memo 39 named it the mesh's HJC.

**An independent estimate with an error bar.** The Hara supplement prints the full data set: 157 cadaveric full-body CTs, HJC localised to 1.1 mm (SD 0.3) of a sphere fit, in an ASIS-midpoint frame whose lateral axis gives the HJC's distance from the midplane directly, independent of pelvic tilt. `data/hip/sources/hara2016.yaml` extracts the 60 skeletally mature women (16 to 40 years), both sides; the extract reproduces the paper's Table 1 group means to rounding in every column except one (the 30 adult women's heights average 162.8 cm in the data, Table 1 prints 162; pinned in `tests/test_hjc_lateral.py`). `analysis/hjc_lateral.py` regresses the bilateral mean lateral offset on height, the predictor because Freyja's stature is a specification with no input error. Result (`data/hip/hjc_lateral.json`): 16.23 + 0.04210 x height, residual SD 3.69 mm, r = 0.58, heights 1500 to 1770 mm, so 1700 mm is inside the data. At 1700 mm: **87.8 mm, 95% CI of the mean ±1.4 mm, 95% prediction interval for one woman ±7.5 mm.** This reproduces the July figure, so the chat arithmetic was right. Against that distribution the sheet's 92.43 is +4.6 mm, +1.26 residual SD, outside the mean's CI; 3 of the 60 women (5%) sit at or above it at any height. The section centroid is -11.8 mm, -3.21 SD. Harrington 2007's single-variable ML equation, 0.33 PW + 7.3, under-predicts these 60 women by 5.8 mm on average (the July chat said 5.8); applied to the sheet's inter-ASIS width (Dumas LASIS, 238 mm x k = 250.0 mm) it gives 89.8 mm, but that width is +1.4 SD above what these women's heights predict (223.4 mm, SD 18.7), so Harrington-on-Dumas inherits a wide pelvis and its bias in opposite directions; it is a cross-check, not an estimate. Hara's published leg-length equation (8 + 0.086 LL, both sexes pooled) is 3.9 mm low on these women and needs epicondyle and malleolus offsets Freyja's model does not define; not used.

Error budget on 87.8 mm, stated plainly: sampling ±1.4 mm (95%); the heights are supine CT-table lengths of the deceased, and the supplement warns they may be inaccurate, at 0.042 mm of offset per mm of height (a 50 mm height bias moves the result 2.1 mm); the cohort is Australian with race not recorded, against Dumas's US reference women and Freyja's Scandinavian target, a bias this data cannot measure. Left-right asymmetry within a woman has SD 4.5 mm, which is why the bilateral mean is the response.

## Decision

1. **Freyja's HJC lateral offset is 87.8 mm from the midplane** (inter-HJC 175.6 mm), from `data/hip/hjc_lateral.json#/at_design_stature/hjc_lateral_mm`, carried with ±1.4 mm (95% CI of the mean) and ±7.5 mm (95% prediction interval, the inter-individual spread). The HJC's anterior-posterior and vertical coordinates stay Dumas 2007 Table 1 scaled with the pelvis; only the lateral coordinate changes, and no BSIP, length or stature closure uses it. The sheet change this needs is listed under Consequences and is applied by Joe, not by this record.
2. **Registration at the hip is mesh-native.** The conform does not translate the sculpt laterally at the HJC node: the shear's lateral target there is the section's own centroid, so the pelvis and thigh bodies stay one surface (memo 39 measured a 0.5 mm step when the mesh places the thigh). The thigh frame's origin is the model's HJC, placed in that unmoved sculpt at the decided lateral offset; it is not the section centroid. Below the hip the shear runs, as now, to the model's knee and ankle on the vertical leg line, so the thigh's shear between hip and knee changes by the difference between the hip section centroid and the HJC (11.8 mm at 87.8 mm); the rebuild reports the new shear.
3. **The section centroid is renamed in code and reports** from "mesh HJC" to what it is, the hip-plane section centroid, so that no later reader takes it for a joint centre.
4. The hip check (`fy envelope hip`) keeps its 5 mm flag; after the change it must report a step under 5 mm in all three quantities, and the closure within 0.5% (ADR 0007 D10).

## Consequences

The sheet changes, proposed for Joe to apply (the preprocessor syncs the sheet; nothing here edits it). Old to new, per cell:

| Cell | Old | New |
|---|---|---|
| 'MuJoCo Reference'!E56 (committed HJC, ISB Z, m) | `=F36/1000*$B$51` (0.0924307) | `=D45/1000` (0.0878) |
| 'MuJoCo Reference'!G56 (committed HJC, MJC y, m) | `=-F36/1000*$B$51` (-0.0924307) | `=-D45/1000` (-0.0878) |
| 'MuJoCo Reference'!A56 (row label, matched by 'MuJoCo Positions ' B32:B40) | "★ HJC rel LJC — COMMITTED (Dumas-internal)" | "★ HJC rel LJC — COMMITTED (Dumas AP/SI; lateral Hara 2016, adr-0039)": it must keep "HJC rel LJC" and "COMMITTED" for the lookups |
| 'MuJoCo Reference'!D45 (Hara lateral, mm) | 87.8 | unchanged; it becomes the committed lateral value |
| 'MuJoCo Reference'!D36:I36 (Dumas HJC source landmark) | (54, -93, 88) and MJC copies | unchanged: Dumas's published value; `register.py` asserts it |
| 'MuJoCo Reference'!A38, A39, E45 and 'Joint Definitions'!E2, M2 and 'Joint Sources & Conventions'!B6 | text naming Dumas-internal as the committed HJC | text naming Dumas for AP and SI and Hara 2016 (adr-0039) for the lateral offset |

'MuJoCo Positions '!C12 needs no edit: it is `=$B$33`, an INDEX/MATCH on column G of the COMMITTED row, so it follows G56 to -0.0878. Its integrity check B48 stays OK because E56 and G56 move together, and B52 (model minus Hara inter-HJC) reads 0.0.

After the sheet change: the snapshot's `thigh_right_pos_y` (and the mirrored left) moves 4.63 mm medially; the model, every run, `sim/runs/DIGEST.md`, `ENVELOPE.md` and the gait records go stale and are regenerated; the thread's rework queue shows what consumed the hip position. Expected direction, not computed: the single-stance hip ab/adduction moment arm shortens by about 5% (4.6 of about 90 mm), so frontal-plane hip demand falls by a similar fraction. `tests/test_envelope_register.py` lines 28 and 29 assert 92.43 and a zero `lateral_y_minus_dumas_times_k_mm`; they change in the same commit as the snapshot, the second to assert the documented -4.63 mm departure. ADR 0002's HJC row and its **[CONFIRM reason]** line, and ADR 0007 D11's hip item, get Amendments lines pointing here when this record is accepted.

Registration (Decision 2 and 3) is a code change to `tools/envelope/register.py` (`make_registration`: the HJC node's lateral target) and `hipcheck.py`, with the pelvis and thigh ledgers rebuilt and the closure rechecked against 0.5% in the same commit, as the roadmap leaf requires. It is independent of Decision 1 and closes the step at either lateral value. Until it lands, the cost of the status quo is this: a part placed in the thigh frame near the hip, M2 included, is checked against skin 16.5 mm further out than the pelvis body says it is, so the oracle over-reports lateral clearance at the hip by up to 16.5 mm.

With Decision 1 the lateral soft tissue from HJC to skin at the hip plane becomes 163.6 - 87.8 = 75.8 mm (71.2 mm at 92.43), and the room between the two HJCs inside the pelvis shrinks by 9.3 mm. Hip work drawn to 184.9 mm inter-HJC is stale.

## Rejected options, and why each one died

**Keep 92.43 mm (Dumas 2007 scaled).** No published error bar; +1.26 residual SD from the only data set with one; its September corroboration was against the unscaled 88 mm and lapsed when ADR 0038 scaled it; the BSIP-coherence argument for it does not reach the lateral coordinate. It remains a plausible individual woman, which is why this is a recommendation and not a correction of an error.

**Register the HJC to the mesh's 75.95 mm.** It is a soft-tissue section centroid, not a joint centre; at -3.21 SD it is below every one of the 60 women (lowest 76.5 mm, at any height). Moving the thigh frame origin to it (memo 39's "alternative shear target") puts the hip's rotation axis 12 to 16 mm medial of any anatomical estimate.

**Keep the sheet's lateral offset as the shear target (status quo).** It forces the soft-tissue centroid onto the joint centre and opens a 16.5 mm step between the pelvis and thigh bodies (11.8 mm even at 87.8 mm), over-reporting clearance for thigh-mounted hip parts.

**Harrington 2007 on the sheet's inter-ASIS width (89.8 mm).** Biased -5.8 mm on these women, and fed a Dumas pelvis width +1.4 SD wide for the stature; the two errors partly cancel, which is not a basis for a value. Its bias-corrected form (95.6 mm) inherits the wide pelvis alone.

**Hara 2016's published leg-length equation (84.3 mm at an estimated leg length of 887 mm).** Pooled across sexes and 3.9 mm low on these women; its input needs epicondyle and malleolus positions the model does not define.

**The MakeHuman rig's hip joint.** A skinning armature placed for deformation, with no imaging or regression behind it and no error bar (July chat).

**173.2 mm inter-HJC.** Derivation not recoverable; the inter-ASIS width paired with it was derived from it; already retired in the sheet.

## Amendments

- 2026-12-06. Accepted by Joe (option "87.8 mm (Hara 2016 regression)" on the decision put to him in the project thread). The sheet edit listed under Consequences is his to apply; the snapshot, model, envelope code and their tests follow it.
- 2026-12-06. Factual correction: the sheet changelog under Consequences replaced. The first version was written from the connector's values only and named 'MuJoCo Positions '!C12 and a new Design Inputs row; the workbook's formulas (read from an xlsx export) show C12 is a lookup on 'MuJoCo Reference' row 56, and the Hara value already sits in D45, so the change is two formula cells in row 56.
- 2026-12-07. Numbers only, no decision changes: with k re-closed by adr-0040 D6 (1.0504 to 1.0544), Dumas's 88 mm x k is 92.79 mm, not 92.43, so the departure of the decided 87.8 mm from it is 4.99 mm, and that candidate's z residual is 1.35 SD, not 1.26 (`data/hip/hjc_lateral.json`). The decided 87.8 mm does not depend on k.
- 2026-12-08. Implementation, no decision changes: D2 and D3 are in `tools/envelope/register.py` (`HIP_LATERAL_TARGET = "section"`) and `hipcheck.py`; the hip check reports steps of +0.0, -0.2 and -0.4 mm against the 5 mm flag, the thigh shear falls from 68.94 to 58.44 mm and the closure is +0.022% (memo 97). The Hara AP and vertical coordinates are reported beside Dumas's in `data/hip/hjc_ap.json`; D1's choice of Dumas for them is unchanged.
