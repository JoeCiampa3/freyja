STATE: base 655c3be8 | brief none (project thread, 2026-12-29) | snapshot sha256:08f442c49af1 | tests: see the end | dirty no

# Memo 172: a female skeleton inside the new body, and where it puts her shoulder

No brief. Joe asked for it in the project thread (2026-12-29): refit the bones to the new body, keep them under the inner skin, use a female skeleton if one can be
had, and set the shoulder joint from the bones with the arm length checked. Cloud, Opus. **The model, the sheet, the envelope and the CAD workbench are unchanged.**
They change after the sheet does, and the sheet is Joe's.

![Her shoulder joint today and from the bones](memo172-assets/shoulder-joint.png)

## Decision summary

- **She has a female skeleton now.** The ribs, breastbone, spine, collarbones, shoulder blades and upper arm bones come from a whole-body CT scan of the woman whose
  pelvis was already in the model. They match the scan to about 1 mm.
- **Every one of those bones is inside the inner skin**, using the skin depth for each body region. The old bones stuck out by up to 10 mm at the shoulder.
- **The shoulder joint moves 24 mm in, 16 mm up and 9 mm forward** in the body. It is good to about 10 to 15 mm, mostly along the line of the arm.
- **Her upper arm is 280 mm from shoulder to elbow; the sheet says 255.** Published women her height average about 270. Her outside shape doesn't change: the joint
  sits higher inside the shoulder.
- **The twist motor fits.** On the new joint there is a clear 61 mm core from 30 to 150 mm below the shoulder. On today's joint it is 60 mm or less.
- **The chest leans too far forward in the sheet** (3.8 degrees; the joints we placed give 1.0, memo 154). The new bones agree with the correction.

| | Today | From the bones | Compare with |
|---|---|---|---|
| Shoulder joint, out from the middle | 192.5 mm | 168.6 mm | 172 mm (memo 167f, male bones, provisional) |
| Shoulder joint, height in the body | 1349 mm | 1365 mm | 1378 mm (male bones) |
| Shoulder to elbow | 255 mm | 280 mm | about 270 mm (de Leva 1996, women, scaled to 1.70 m) |
| Joint to the arm's middle line | 12.7 mm | 10.3 mm | 0 would be ideal |
| Worst bone against the inner skin | 9.6 mm outside | 0.04 mm inside | must not be negative |

**Superseded the same day by memo 172b: you picked a 270 mm upper arm, so use the table there, not this one.**

**Decision for you: change these sheet cells?** *Recommended: yes, all together.*

| Cell | What | Now | Type |
|---|---|---|---|
| 'Design Inputs'!B25 | chest lean, standing (degrees) | 3.8 | 1.0 |
| 'MuJoCo Reference'!B55 | shoulder, forward of the neck joint (m) | formula, 0.0138 | -0.0075 |
| 'MuJoCo Reference'!D55 | shoulder, above the neck joint (m) | formula, -0.0776 | -0.0697 |
| 'MuJoCo Reference'!E55 | shoulder, sideways (m) | formula, 0.1925 | 0.1686 |
| 'MuJoCo Reference'!F55, G55, H55 | the same three in the model's axes | formulas on row 37 | =B55, =-E55, =D55 |
| 'BSIP Reference'!D10 | upper arm length (mm) | =$B$32*k_scale, 255.4 | 280.5 |

Dumas's own numbers (row 37 and B32) stay as they are, so the source stays readable. The cells I listed first ('MuJoCo Positions '!B9 to D9, 'MuJoCo Reference'!C19) only link to these.

**Tried on a copy of the sheet.** The untouched copy rebuilds today's model exactly. With the edits the model compiles at the same 64.9 kg. The upper arm's own inertia goes up 21 %
(same mass, 10 % longer). The body scale k moves 0.04 %, from the lean, and carries every other length with it by the same amount.

**Don't type them yet.** The mesh's joint is computed from the same shoulder cells (memo 154), so the code has to be changed first. I will say when.

**What would change this:** a measured shoulder position in a standing woman, or an upper arm length you would rather have. Each 10 mm of arm length moves the joint
10 mm along the arm.

## Findings

Frame: the CAD workbench, mm: x forward, y up, z to her right, in the mesh's posture.

**1. The source.** The University of Denver's copy of the Visible Human Female CT (CC BY 4.0), 1727 slices of 1 mm at 0.72 mm a pixel. BodyParts3D's labelled bones were
moved onto her bone surfaces, so each part keeps its name and a clean closed mesh.
- Distance to the scan's bone surface: median 0.8 to 1.4 mm by part, 90 % within 2.7 mm, except cartilage and the lower humerus.
- Volumes against a direct count on the scan: right ribs 12 to 41 % low (the ninth is the worst), collarbone 4 % high, shoulder blade 5 % low. So the ribs are a little thin.
- The ribs number correctly: 12 pairs, T1 at 1450 mm of the scan and T12 at 1206. **She has six lumbar vertebrae, not five**; HuBMAP's model of her says the same. The lumbar
  spine therefore stays the current one.
- Left and right: the liver side of the scan and the pelvis fit both point the same way, but neither is strong evidence. It would only swap her nearly symmetric sides.
- Left ribs, collarbone, shoulder blade and humerus are mirrored from the right, which fitted better.

**2. The torso fits her body almost without help.** Heights run through T12/L1 and C7/T1, at a scale of 1.058. The ribs keep that scale sideways until her torso gets narrow; there they
stop 15 mm inside the skin (7 mm of cover, 8 mm of the muscle seen on the scan). Only L1's spine tip needed a push, 1.5 mm. The cage is 136 mm to each side at its widest.

**3. The shoulder is a tight fit.** The collarbone has to pass between the first two ribs and a 4 mm cover.
- The bones ended at a scale of 1.015, below the cage's 1.058. The collarbone clears the ribs by 1.7 mm and the shoulder blade by 2.7 mm. I aimed for 3 mm. There is no room there for the muscle a
  person has.
- The collarbone is 135 mm long and swept back 18 degrees. Standing women: 143 mm (SD 13) and 23 degrees (SD 5), memo 154.
- After the fit the collarbone was pushed in 0.15 mm and the humerus 3.0 mm, at the elbow.

**4. How far to trust the joint.** Five refits with one assumption changed each:

| Change | Forward | Up | Out | Shoulder to elbow |
|---|---|---|---|---|
| As fitted | 24.4 | 1365.2 | 168.6 | 280.5 |
| Bones drawn to scale 1.00 | 12.4 | 1366.6 | 153.6 | 291.4 |
| Bones drawn to scale 1.10 | 24.8 | 1364.0 | 169.4 | 279.0 |
| 6 mm clear of the ribs, not 3 | 30.3 | 1373.7 | 157.8 | 293.9 |
| Shoulder blade turned 10 degrees less | 24.8 | 1366.7 | 168.4 | 281.7 |
| Shoulder blade turned 10 degrees more | 24.2 | 1363.7 | 168.9 | 279.0 |

An earlier version of the same fit, which let the shoulder blade touch a rib, gave (21.7, 1354.4, 172.6) and 270 mm. So the joint stays near the arm's middle line, and what is uncertain is how
far up that line it sits: 270 to 294 mm from the elbow.

**5. This corrects what I told the coordinator earlier today.** I had said the October arm stretch (record 0042) might have made the arm about 26 mm too long. It did not: with the stretch the arm is
within about 4 % of published women. Without it, it would be about 5 % short. The body shape you picked stays as it is.

**6. The neck joint is ahead of the bones.** The model's neck joint is 31 mm in front of the scan's C7/T1 disc. The lean correction takes that to 15 mm. Memo 154 set a similar gap aside because the
male fit squeezed front to back; this one does so less at mid-chest but still does near the neck (0.6 to 0.8 above 1380 mm), so I leave it as a finding and change nothing.

**7. The current pelvis and lumbar meshes have to be made again.** The copies in the project files stick out of her back by up to 20 mm at the sacrum. They probably predate record 0048,
which moved the hips 21 mm forward. They are not judged here.

## Choices I made

| Choice | Value | Why |
|---|---|---|
| Muscle over the side ribs | 8 mm | read off the scan, 8 to 10 mm |
| Bone to rib, least gap aimed for | 3 mm | they may not touch; no room is reserved for muscle (Joe) |
| Pose the shoulder is drawn to | collarbone 18 degrees lower, blade turned 7 degrees | her shoulders are shrugged on the scan; the mesh's arm is lifted about 20 degrees more |
| Weights of that pull | 8 to 20 degrees, 3 % scale | loose, so the skin and ribs decide |
| Largest push after the fit | 6 mm | more would mean the fit is wrong, so it stops |

None was changed after seeing the joint it gave, except that the fit now checks every bone point against the ribs, not a sample. That moved the joint 12 mm (finding 4).

## What happens after the sheet

1. `bodies.py` and `arms.py`: the mesh's shoulder joint gets its own stated place, from `data/skeleton/skeleton_refit.json`. `trunk_joints.py`: the chest lean from the placed joints.
   `shoulder_adduction_map.py`: the arm at the mesh's joint. The skin's shoulder ramp goes.
2. Everything that names v3 moves to v4, and the flat 5 mm becomes the regional cover.
3. You change the sheet. Then `fy build`, the envelope, shoulder, fall and spine analyses, the skeleton, the body plans, the CAD workbench parameters and mesh, and the standing runs.
4. The controller's gates are rerun. The gait loads need your PC (Camargo data).

A short record would amend 0025 D5, 0040 and 0042. I will draft it with step 1.

## Limits and mistakes

- The scan is of a 59-year-old woman lying down. Her pose, not her bone shape, is what the shoulder fit has to undo.
- Her elbows lie at the edge of the scan, so her own upper arm length was not measured.
- The de Leva figure is the paper's Table 4 (women 275.1 mm at 173.5 cm, so 269.6 mm at 170 cm), read through a text-extracting fetch of the paper.
- My first fit sampled the shoulder blade and missed a contact with the fourth rib. My first arm-length figure (247 mm) used the elbow of the unstretched arm. Both are fixed.
- I did not look at any picture of the body; the bones and numbers above are what was checked. How she looks is yours to judge in Blender.

## Tests

`tests/test_envelope_cover.py` 6, `tests/test_makehuman_v4.py` 3 and `tests/test_skeleton_girdle.py` 7 pass. `fy test`: 1098 passed, 2 failed, 2 skipped in 54 files; 4239 tests in
231 files reused. The two failures are `tests/test_workbench.py`'s top-bar width cases, the known cloud red (fonts, memo 135). `fy state` was not run: `docs/STATE.md` stays as main has it, so
the line at the top was written by hand.
