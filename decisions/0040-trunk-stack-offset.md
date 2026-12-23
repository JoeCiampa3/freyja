---
id: adr-0040
status: accepted
date: 2026-12-06
links: [adr-0004, adr-0007, adr-0038, adr-0039, adr-0042]
---
## Context

Roadmap leaf `rm.v1-trunk-offset-decided` (ADR 0007 D11, memos 37 and 39). The model stacks the abdomen, thorax and head and neck on one vertical at zero x above the lumbosacral joint (LJC), which Dumas 2007 puts 56.7 mm behind the hip joint centre (HJC) (54 mm x 1.0503, ADR 0038). No source sets that zero: it is the template's construction. Against the sculpt, the zero-pose stack is 69.9 / 92.1 / 38.6 mm behind the section centroids at the LJC / TJC / CJC planes, and 12.2 mm outside the skin at the TJC (`data/envelope/trunk_offsets.json`). The design stance (pelvis 12 degrees, ADR 0004) brings it to 35.2 mm behind the hip line, +10.3 mm inside the skin at the TJC. The corridor sweep's best column is at -5 mm (`data/envelope/corridor_result.json`). The spread of the offset along the trunk (53 mm between the TJC and the CJC) shows that the mismatch is the spine's curve, which one x shift cannot remove, and the section centroid is the wrong target anyway (at the TJC the thorax section includes the breasts). The same defect is behind ADR 0039's 16.5 mm hip step and memo 39's 37.9 mm shoulder mismatch: a section centroid was taken for a joint centre, and the stick's sagittal geometry was a convention.

Joe's framing (the project thread, 2026-12-06): the mesh is the only shape source and is not moved to fit the model; the model's neutral pose should come from joint positions found in the mesh; lengths stay the sheet's; a re-sculpt is acceptable where the lengths disagree, done programmatically (adr-0042's targets), never to move a joint. A success gate is to be proposed and the tests verified against it.

**What the sources give.** Dumas, Robert, Cheze and Verriest 2015 (Int. Biomech. 2:113-118), Table 1, female: C7 at (-61, 28) and the suprasternale (SUP) at (49, -35) mm in the thorax frame (origin the CJC, Y along TJC to CJC); MSR10 at (-53, -1) in the abdomen frame (origin the TJC, Y along LJC to TJC). They are surface landmarks of the McConville 1980 / Young 1983 subjects. The table prints means only; no SD of any landmark is published, in this paper or the transcription in `data/envelope/dumas2015_table1_female.json` (checked against the PDF Joe supplied). Dumas 2015 p.114 also gives the female TJC regression (83 degrees to the T12-to-T8 vector, 53% of the C7-to-SUP depth), which needs T8 and T12, landmarks ANSUR II does not give. The CJC, LJC and SJC regressions trace to Reed et al. 1999, completed for women in Dumas 2007's appendix.

**What was built** (`tools/envelope/trunk_joints.py`, `fy envelope trunk-joints`, `data/envelope/trunk_joints.json`; memo 95). C7 is read on the sculpt's back midline at the ANSUR II cervicale height, SUP on the front midline at the suprasternale height. The two-point similarity carrying Table 1's pair onto the sculpt's places the CJC and the thorax axis; the scale is the sculpt's thorax depth over the table's, as the Reed-type regressions use it. The TJC is the CJC less the sheet's thorax length along that axis; the LJC is the model's in the design stance; the head axis runs CJC to the sculpt's vertex. Monte Carlo (N = 200, seed 0): the three ANSUR landmark-height SDs, the registration's HJC height SD and the design tilt's SD (3.90 degrees, ADR 0004). Not in it, because nothing publishes them: the reference women's spread about Table 1's means, the hip line's anterior-posterior error, and how far MakeHuman's posture is a real standing posture.

**Results** (x from the hip line, z from the HJC, mm; SD from the Monte Carlo). CJC (+12.4 SD 6.3, 550.3 SD 7.7), 2.0 mm below the decided CJC anchor; TJC (-9.5 SD 29.8, 222.3); LJC (-35.2, 107.3). Segment tilts forward of vertical: abdomen 12.6 (SD 13.9), thorax 3.8 (SD 6.0), head and neck 2.5 (SD 1.3) degrees, pelvis 12 (ADR 0004). The abdomen measures 117.8 mm LJC to landmark TJC against the sheet's 127.1 (Monte Carlo SD 19.5). The sculpt's thorax depth is 124.3 mm, 0.981 of Table 1's unscaled 126.8 (0.934 of it scaled by the sheet's 1.0503). MSR10 predicted from the placed TJC lands 18.6 mm behind the sculpt's back skin (SD 34.3) and 5.9 mm above the ANSUR II tenth-rib height (SD 18.8). In the sculpt stance the model's joints sit +44.0 / +38.0 / +28.6 mm inside the skin at the LJC / TJC / CJC (design stance +44 / +12 / +18; zero pose +26 / -14 / +2; 2 mm raster, horizontal-section distance, within 3 mm of the 3D figures of `trunk_offsets.json` where both exist).

## Decision

Proposed; Joe to accept, amend or decline each point.

**D1.** **The sculpt is never moved to meet a joint.** Joints are placed inside the unmoved sculpt from published landmark-to-joint relations with the sculpt's own landmarks, and every length stays the sheet's (ADR 0007 D1). This extends ADR 0039 D2 from the hip's lateral coordinate to the trunk.

**D2.** **The trunk joints are placed by `fy envelope trunk-joints`** as described in the Context: CJC and thorax axis from C7 and SUP (Dumas 2015 Table 1), TJC by the sheet's thorax length along the axis, LJC from the model's pelvis in the design stance, head axis to the vertex. The result file is the record of the placement, with its Monte Carlo and its gates.

**D3.** **The success gates** are fixed in the tool before its first run on the sculpt and tested (`tests/test_envelope_trunk_joints.py`): G1 every model trunk joint in the sculpt stance at least the design shell (5 mm, ADR 0007 D4) inside the skin; G2 the landmark CJC within 1 SD of the decided CJC anchor; G3 the abdomen's measured length within 2 Monte Carlo SDs of the sheet's (a miss calls for a re-sculpt with the nape-to-waist or waist-to-hip targets, never a stance change); G4 MSR10 predicted within 2 Monte Carlo SDs (floor 2 mm) of the back skin; G5 the stance within the model's lsj_fe range; G6 the vertex in the sculpt stance within 3 mm of the stature (ADR 0038 decision 4). Result: G1 to G5 pass; G6 fails at -4.0 mm (a strict xfail, D6).

**D4.** **The sculpt stance becomes the design standing posture** when this record is accepted: the pelvis tilted by ADR 0004's 12 degrees, then the lumbosacral, thoracic and cervical joints offset so the abdomen, thorax and head and neck take the sculpt's tilts (lsj_fe +0.58, tj_fe -8.76, cj_fe -1.35 degrees; the pose in `data/envelope/trunk_joints.json`). The model's bodies, masses, inertias and zero pose do not change; only the standing pose does. Until then it is available beside the design stance (`stand_pose: sculpt` in a gait spec; `analysis/sculpt_stance_statics.py`), and switching `stand_static`, `hold_pose`, `fy envelope offsets` and the gait default to it is the model node's work, not this leaf's (the node text says so).

**D5.** **Stage 4 trunk parts are placed in the sculpt stance** (the model frames of ADR 0007 D9, posed by D4). Until D4 is switched over, the design stance remains the reference (memo 37) and every trunk result prints the frame it used.

**D6.** **The stature closure follows the stance.** ADR 0038 closes k on vertical heights with the pelvis tilt alone; with the trunk tilted the vertex stands 4.0 mm below 1700 mm (G6). The fix is ADR 0038's own rule applied to the new stance (add each trunk segment's vertical projection to the closure), a sheet change for Joe. Until then G6 is a strict xfail naming this record.

## Consequences

- Standing statics (`data/envelope/sculpt_stance_statics.json`, both stances leaned so the CoM is over the ankle, as `stand_static`): the above-pelvis CoM moves from 14.2 mm behind the HJC to 15.1 mm ahead of it; the whole-body CoM from 25.4 to 10.3 mm behind it; the lumbosacral flexion-extension torque from -5.04 to -14.07 N m (2.8x); hip flexion-extension 3.88 to -0.28 N m; knee -3.60 to -1.30 N m; ankle unchanged at 0.30 N m. The design stance's row reproduces `stand_static` (run.20261028-1653) to 0.006 N m. Standing loads are small either way; the lumbosacral figure is the one that sizes anything.
- Gait: `sim/scenarios/gait/walk_treadmill_sculpt.yaml` is `walk_treadmill` standing in the sculpt stance. It needs the processed Camargo data, which lives on Joe's machine, so it was not run here. Method B (Freyja's own dynamics, trunk rigid at the standing pose) is the method it can move.
- Envelope: the stack in the sculpt stance is 14.4 mm ahead of the hip line at the CJC, -7.5 at the TJC and -35.2 at the LJC, against the corridor's best column at -5 mm; the stack axis is inside the skin everywhere (G1). The corridor and the reservations were computed on the design stance and are not rerun.
- The app's Tools menu shows the sculpt with these joints and the three stacks (`#/tools/trunk-joints`): a check by eye.
- `rm.v1-trunk-offset-decided` is done when this record is accepted.

**Open, in order of what they would change.**
1. The TJC is the weakest number: SD 29.8 mm in x, because it hangs 329 mm below a two-landmark fit at the neck. MSR10 says it sits about 19 mm further forward. A second, independent TJC from MSR10 at the ANSUR tenth-rib height, combined with the first by inverse variance, would roughly halve that SD; not done here, because adding an estimator after seeing the result is a choice Joe should make first.
2. The hip line's anterior-posterior position is still the registration's knee-section vertical, the x analogue of what ADR 0039 fixed laterally. Hara 2016's extract (PR 82) gives the HJC 45.1 mm (SD 6.3, 120 hips of 60 women) behind the ASIS midpoint; with the ASIS located on the sculpt that would place the hip line, and the LJC with it, anatomically. It belongs with ADR 0039's registration change.
3. The independent ANSUR height draws ignore the correlation between the cervicale and suprasternale heights, which the ratios file does not carry; the thorax and abdomen tilt SDs are therefore upper bounds.

## Rejected options, and why each one died

**Shear the sculpt's trunk onto the stack.** About 90 mm at the TJC in the zero pose: it would reshape the sculpt to fit a stick no source supports (D1).

**One rigid forward shift of the stack (memo 39's recommendation, about 30 mm).** It cannot remove a 53 mm spread along the trunk, and it moves the joints by a number fitted to centroids, not to anatomy.

**Fit the stack to the section centroids.** The centroid is not a joint: at the TJC the thorax section includes the breasts and the centroid sits 35 mm ahead of the hip line, where no spine is.

**Re-sculpt the trunk lengths first.** The abdomen's 9.3 mm shortfall is inside its 2-SD band (G3); re-sculpting to 1.000 would fit noise. The adr-0042 tooling stays the remedy if G3 ever fails.

**Keep the status quo (zero x offsets, design stance as reference).** The zero-pose stack is outside the skin at the TJC; the design stance leaves it 12 mm inside; neither is placed by any source.

## Amendments

## Amendments

- 2026-12-07. Accepted by Joe as written (the project thread). D4's switch of the design standing posture to the sculpt stance is a propagation (stand_static, the sims and envelopes that read the stance) not yet run; it is to be done after this record's branch merges, together with open item 1 (the second TJC estimate from MSR10), which Joe asked for then. D6's k re-closure is his sheet change.
- 2026-12-07. Open item 1 done before the merge, as Joe asked: the TJC is the least-variance combination of the neck estimate (D2) and a back estimate (RR10's height at the ANSUR II tenth-rib height, MSR10 on the back midline). It moves the TJC 10.8 mm forward and tilts the abdomen 16.6 degrees, not 12.6; D4's pose is the one in `data/envelope/trunk_joints.json` (lsj_fe +4.60, tj_fe -12.78, cj_fe -1.35), and D6's vertex shortfall is 6.3 mm, not 4.0 (memo 95, addendum). No gate changed.
- 2026-12-09. D4's standing abdomen tilt becomes 11.9 degrees ('Design Inputs'!B24, Joe's sheet edit), from 16.6. After adr-0047 moved the hip joint centre 13.465 mm back, this record's own placement gives 11.85 degrees (Monte Carlo mean 12.06, SD 3.51), and at 16.6 the standing CJC sat 4.0 mm inside the neck skin, under ADR 0007 D4's 5 mm shell (memo 104, finding 1). Through D6 the tilt enters the k closure, so k falls about 0.16% (1.054395 to about 1.05272); the propagation is memo 104b. Thorax 3.8 and head and neck 2.5 degrees are unchanged.
- 2026-12-12. D4's tilt is now 3.4 deg, after record 0048, memo 113b ('Design Inputs'!B24, Joe's sheet edit, record 0048 D3, from 11.9). With the hip line 21 mm forward in the sculpt (record 0048 D1), this record's own placement gives 3.432 degrees (Monte Carlo mean 3.62, SD 3.33) and the sculpt-stance skin margins LJC / TJC / CJC 80 / 52 / 16.0 mm (were 60 / 50 / 17.1). Through D6, k re-closes 1.052736 -> 1.051120 (-0.154%). Thorax 3.8 and head and neck 2.5 degrees are unchanged (placed 3.819 and 2.465).
