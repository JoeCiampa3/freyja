---
id: adr-0048
status: accepted
date: 2026-12-12
links: [adr-0039, adr-0040, adr-0047, adr-0038]
---
## Context

Memo 112c fitted the NIH female pelvis and the BodyParts3D lumbar spine inside the sculpt on the model's own joints (both hip joint centres, HJC, and the lumbosacral joint, LJC). The bone came out too far back: the L2 to L5 spinous tips 1 to 5.5 mm outside the back skin, the sacrum 8 mm out, the posterior superior iliac spines (PSIS) 1.6 and 1.8 mm under the skin, and the anterior superior iliac spines (ASIS) 27 to 29 mm deep. Joe asked which is wrong, the joints' front-to-back place in the sculpt or the sculpt's lower back (the project thread, 2026-12-12). Memo 113 is the audit.

**Where the joints' front-to-back place comes from.** Nothing anatomical places it. The sculpt is registered to the model at the hip (`tools/envelope/register.py`, `trunk_joints._frame`): the model's HJC goes on the area centroid of the right half of the sculpt's horizontal section at the HJC height (`data/envelope/leg_R_trial.json#/section_centroids_before_shear_mm/hjc`, x = 20.63 mm in the workbench frame, `cad/workbench/params.json` `hjc_x`). The trunk bodies are sheared so that this centroid lands on the knee section's vertical (the "hip line"), and every trunk joint hangs off it: the LJC is `thigh_right_pos_x` (43.47 mm, adr-0047) behind it, rotated by the design tilt. That centroid is a soft-tissue centroid of buttock, groin and hip, the same kind of point adr-0039 D3 renamed when it removed it from the lateral coordinate. adr-0040 open item 2 already named the anterior-posterior (AP) case: "the x analogue of what ADR 0039 fixed laterally".

**What the audit measured** (memo 113; skin depth positive under the skin; the fitted pelvis and lumbar spine moved with the joints, rigidly, in steps of 5 mm from 0 to 30 mm).

| Joints forward | ASIS r/l | PSIS r/l | sacrum back | L2 / L3 / L4 / L5 spinous | pelvis bone outside skin |
|---|---|---|---|---|---|
| 0 (as is) | 27.3 / 29.2 | 1.6 / 1.8 | -8.2 | -1.1 / -5.5 / -2.7 / -1.1 | 6.6 ml |
| 10 | 21.1 / 22.0 | 10.2 / 10.5 | 0.8 | 2.1 / -0.5 / 3.5 / 6.9 | 0.4 ml |
| 20 | 13.8 / 14.7 | 18.9 / 19.2 | 8.0 | 5.2 / 4.5 / 9.8 / 14.5 | 0.0 ml |
| 30 | 5.3 / 5.5 | 27.5 / 27.8 | 14.7 | 8.4 / 9.5 / 16.0 / 22.2 | 0.2 ml |

The sum of ASIS and PSIS depth stays at 29 to 33 mm at every shift: that is the sculpt's room around this pelvis, and a shift only shares it out between front and back.

**The sculpt at pelvic level is the right size.** Against ANSUR II women (1986, regressed on stature and weight, read at the sculpt's 1699 mm and 65 kg): buttock depth 220.8 mm against 219.0 (SD 11.5), hip breadth about 341 against 345.8 (SD 14.9). The waist is shallow: 174.6 mm at the omphalion height against 192.5 (SD 16.6), -1.1 SD.

**Published soft tissue at the back.** Lockwood, Kondrashova and Johnson 2015 (J Osteopath Med 115(11):648, ultrasound, 211 students): women's skin to sacral base 39.0 mm and PSIS to sacral base 19.0 mm, so skin to PSIS about 20 mm (difference of means; no SD printed). Jang and Park 2014 (J Korean Neurosurg Soc 55(5):261, MRI, 100 adults 19 to 84, 1:1.22 men to women): skin depth over the lumbar interspaces 19.1 (L1-2), 20.4, 24.9, 28.5, 29.9 mm (L5-S1), women thicker than men (p < 0.05); no SD printed in the text. No published ASIS skin depth was found from here (four searches; two candidate papers would not load).

**The pelvis-to-joint geometry is not what is wrong.** On the model's joints the NIH pelvis puts the HJC 46 mm behind and 71 mm below its ASIS midpoint (Hara 2016 women at 1700 mm: 48 ± 11 and 80 ± 11) and its bony depth is 148.7 mm (Hara 147.5 ± 7). Undoing adr-0047 alone (HJC 13.5 mm forward, LJC kept) tilts the pelvis 6.8 degrees and leaves L2 to L5 outside the skin (memo 112c's what-if). The fault is the place of the whole joint set in the sculpt.

## Decision

Proposed; Joe to accept, amend or decline each point.

**D1.** **The hip line is 21 mm anterior of the hip-plane section centroid.** The model's HJC sits in the unmoved sculpt 21 mm (ISB x) ahead of the right half section's area centroid at the HJC height, at the centroid's lateral and vertical place as now. The 21 mm is where the female pelvis on the model's joints has a mean PSIS skin depth of 20 mm (Lockwood 2015 women): 21.1 mm by interpolation of the sweep above, stated to the millimetre because the target has no published SD. Carried with ±8 mm: an assumed 7 mm SD on the PSIS depth (Lockwood prints none) over the sweep's 0.87 mm of PSIS depth per mm of shift. PSIS targets of 13 and 27 mm give 13 and 29 mm.

**D2.** **Only the registration moves.** The model, its joints relative to one another, the sheet's lengths, k and adr-0047's HJC-from-LJC offset are unchanged by D1. The sculpt is not moved (adr-0040 D1). The constant enters `register.py` as the HJC node's AP target (as adr-0039 D2 did laterally), and from there the trunk frame (`trunk_joints._frame`), the trunk bodies' shear, `fy envelope offsets`, the CAD workbench (`hjc_x`, `ljc_x`) and the skeleton fit.

**D3.** **adr-0040's placement is rerun on it, and its tilt follows.** In the sculpt the CJC and TJC do not move (they come from the neck and back landmarks); the LJC moves 21 mm forward with the hip. adr-0040's placement then gives a standing abdomen tilt of 3.4 degrees, not 11.9 (memo 113 finding 4: `trunk_joints.run` with the frame shifted, N = 60; all six gates pass; thorax 3.8 and head 2.5 unchanged). Under adr-0040 D4 and D6 that value goes to 'Design Inputs'!B24 and the k closure, a sheet edit for Joe.

## Consequences

- Expected, not computed: k falls by about 0.15 % (the abdomen's vertical projection in the closure grows by about 2.4 mm out of about 1550; memo 104b's 16.6 to 11.9 degrees moved k -0.16 % the same way), so every scaled length shrinks by that ratio: a k re-closure propagation like memo 104b, on Joe's PC (the envelope cache, Windows ledgers and the gait data live there).
- Every trunk envelope result moves by 21 mm in x relative to the model: the pelvis, abdomen and thorax oracle bodies, the corridor, reservations, fall room (the back gains 21 mm, the front loses 21 mm), shoulder packaging where it reads the thorax body, the trunk offsets and the Harmonia fills that read them. The rework queue lists them.
- The thigh's shear between hip and knee shrinks: in the sculpt the hip, knee and ankle section centres go from 20.6 / 50.0 / 36.9 mm to 41.7 / 50.0 / 36.9 mm in x, so the hip-to-knee lean falls from 29.4 to 8.3 mm (memo 113 finding 5, a weak corroboration).
- The skeleton fit (memo 112c) is rerun: PSIS about 20, ASIS about 13, sacrum 8.7 under the skin (was 8.2 out), bone outside the skin 0.0 ml.
- Not fixed by D1: the upper lumbar spinous tips stay shallow (L2 5.6, L3 5.1 mm against about 20 published). That is the lumbar fit's blend toward the memo 108 L1 (12.6 mm deep) and the sculpt's shallow waist (-1.1 SD), and is left to the skeleton and sculpt work.

## Rejected options, and why each one died

**Keep the section centroid (status quo).** It is a soft-tissue centroid with no anatomical basis, the error adr-0039 removed laterally; it puts the PSIS 2 mm under the skin against about 20 published and the bone 6.6 ml outside the skin.

**Deepen the sculpt's lower back instead.** At pelvic level the sculpt matches ANSUR II (buttock depth +0.2 SD, hip breadth -0.3 SD), and the room around the pelvis (ASIS plus PSIS depth, 29 to 33 mm) is the same at every shift, so the misfit at the pelvis is a placement error, not a missing depth. Re-sculpting to meet a joint also breaks adr-0040 D1.

**Undo adr-0047.** It tilts the pelvis without moving it (memo 112c what-if) and its basis, Hara's 60 women, is unchanged; the NIH pelvis agrees with it (46 against 48 mm).

**Balance the ASIS and PSIS depths (about 15 mm forward).** It needs an ASIS soft-tissue depth, which was not found in a source; equal depths front and back is a convenience, not a measurement.

**Fit the lumbar spinous depths (Jang 2014).** They would ask for 35 to 50 mm, because the upper lumbar fit hardly moves with the joints (L2 0.3 mm per mm); the population is older, mixed-sex and scanned lying down; and the ASIS would reach the skin at about 35 mm.

## Amendments

- 2026-12-12. Accepted by Joe as written, D1 to D3 (the project thread: "I accept 0048 as written"). D3's sheet edit, 'Design Inputs'!B24 11.9 to 3.4, is his to apply; the registration change (D2) and the k re-closure propagation follow in one run on his PC (memo 113b).
