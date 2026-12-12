STATE: base 788850af1c5a | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3752/3825 | dirty yes (cloud, 2 workers; dirty: this branch's work)

# Memo 112: the rest of the torso skeleton fitted inside Freyja: lumbar spine, pelvis and femurs

No brief: Joe asked for this in the project thread on 2026-12-12 ("continue building the skeleton out within the body mesh ... the rest of
the torso, including the spine through the abdomen and also the pelvis. It would help me visualize where parts will go"). Arms, legs and
head were optional; the femurs came cheap and are in, the arms and head are not.

## Decision summary

- **What it means for Freyja.** The whole torso skeleton now sits inside her body mesh in the CAD workbench frame: the memo 108 ribcage
  and thoracic spine (not moved), and below them L2 to L5, 18 discs, the sacrum, both hip bones and both femurs. The pelvis is placed by
  the model's own joints: both hip joint centres (record 0047) and the lumbosacral joint (LJC). So what you see in Fusion is where the
  model's joints actually are. Render: `data/skeleton/torso_fit_views.png`.
- **The pelvis fits the joints well.** Placing it on the three joints needs almost the same scale in side view and across (1.080 and
  1.087) and a 5.4 degree tilt. Its bony depth, ASIS to PSIS, is **150 mm, against Hara's 147.5 mm for women** (SD 7). The HJC sits
  **56 mm behind the fitted ASIS (Hara 48, prediction interval ±11)** and 93 mm below it (Hara 80 ±11, so 2.6 mm outside: a male pelvis is
  taller). The ASIS lies **10 to 13 mm under the skin**.
- **The lumbar spine is short in the model.** The LJC to the fitted T12/L1 is **133 mm**. This pelvis's own lumbar spine would be
  **178 mm**, and women measure **179 ± 13 mm** (Hay 2015, CT, 77 women). To bridge the gap, L2 to L5 are squashed to **69 to 78 %** of
  their height. The model's abdomen is Dumas's 121 mm times k, so the joints are right for the model, but they don't match a real spine.
  Her waist sits 20 mm higher than the fit puts the source's waist, which points the same way. This is in `docs/levers.md` now.
- **The male pelvis pokes through her skin along the top of the iliac crests and at the back (PSIS), by up to about 10 mm.** That is
  33 ml of bone. A woman has about 21 to 25 mm of tissue over the crest (Town 2023, mixed sex). Tilting the pelvis forward does not clear
  it: at best, 11 degrees, 285 of 15,542 points are still outside. The cause is shape. The source is male and there is no free female
  skeleton. The femur's greater trochanter sits 12 mm under the skin, against 35 to 40 mm (SD about 14) in the same study.
- **Dumas's PSIS lands 55 mm outside her back skin.** This backs record 0047: Dumas's pelvic depth (205.6 mm) does not fit her, and the
  bony fit agrees with Hara.
- **Decisions for Joe:**
  1. Keep the pelvis on the model's joints and accept the crest showing through the skin in the meshes (recommended: it is a reference,
     and the robot's pelvis structure won't copy the crests). The other option is to reshape the upper pelvis to her skin, which means
     guessing a female crest.
  2. The short lumbar spine: keep the model as it is and pass the 133 mm to the spine design thread as the room its lumbar zone has
     (recommended), or open a check of where the TJC should sit on the spine (the new lever). That check changes the chest.
- **What would change this:** a female skeleton source, or moving the LJC or TJC.

Meshes for Fusion: `cad/workbench/mesh/skeleton/freyja-skeleton-{lumbar,discs,pelvis,femurs}.obj` (gitignored, about 2.7 MB, also in the
project files under `skeleton/`). Insert Mesh, units mm, at the origin, in the "Freyja Workbench" document, beside memo 108's
`cad/workbench/mesh/ribcage/*.obj` and `freyja-body-v3-workbench.obj`.

## Findings

1. **The pelvis on the model's joints** (`pelvis_map`). Anchors: the source's femoral head centres and its L5/S1 disc centre (the volume
   centroid of the disc) onto the mesh-posture HJCs (20.6, 874.2, ±87.8 mm) and LJC (-1.4, 979.0, 0) of `cad/workbench/params.json`. The
   residual is 0.0 mm at both hips. The LJC is 0.0 mm off in side view and 0.8 mm off sideways, which is the source's own left-right
   asymmetry. Side-view scale 1.0799, lateral 1.0873, tilt 5.40 degrees (the top of the pelvis turned backward relative to the source).

2. **Against the model's pelvis and Hara** (`against_model`). I rebuilt the model's ASIS and PSIS in the mesh posture: Dumas 2007's
   RASIS (87, -13, ±119) and MPSIS (-108, -13, 0) mm times k (1.052736 = pelvis_len / 107), from the LJC, turned by the -12.0 degrees that
   take the zero-pose LJC-to-HJC vector onto the mesh-posture one (lengths agree to 0.0002 mm).

   | | fitted (bone) | model (Dumas x k) | reference |
   |---|---|---|---|
   | ASIS, right, mm | (76.2, 967.5, 125.4) | (85.3, 946.6, 125.3) | fitted is 9.2 mm behind, 20.9 mm above |
   | ASIS under the skin | 12.9 mm (left 9.8) | 13.1 mm | |
   | inter-ASIS width | 254.0 mm | 250.6 mm | |
   | PSIS midpoint | (-74.0, 967.6, -0.7) | (-115.5, 989.3, 0) | model's is 55.5 mm outside the skin |
   | pelvic depth, ASIS mid to PSIS mid | 150.0 mm | 205.6 mm | Hara women 147.5, SD 7.0 |
   | HJC from the ASIS midpoint, AP | -56.3 mm | -48.26 (record 0047) | Hara -48.26, PI ±11.42 |
   | HJC from the ASIS midpoint, vertical | -93.2 mm | -84.35 | Hara -80.15, PI ±10.66 |
   | anterior pelvic plane tilt | 4.6 deg, the ASIS behind the symphysis | | |

   The pelvic frame is Hara's and Dumas's: origin at the ASIS midpoint, x from the PSIS midpoint toward it, z along the ASIS line.

3. **The lumbar column** (`lumbar`). LJC to fitted T12/L1: 132.8 mm. The source's own: 165.0 mm, 178.2 mm at the pelvis's side-view
   scale. Hay 2015: 179 ± 13 mm, women, CT, the straight length of the lumbar curve, about T12 to S1. Vertebral body heights, fitted over
   source: L1 0.877 (memo 108's warp), L2 0.769, L3 0.776, L4 0.755, L5 0.691. The map is squashed, not folded: the smallest height
   stretch along the column is 0.73.
   Waist: her narrowest torso section is at 1080 mm (half-width 103.3). The source's narrowest is at 1030 mm, level with its L2. The fit
   carries that to 1060.3 mm, 19.7 mm below hers. A woman's waist need not sit at the same vertebra as a man's, so this is weak evidence.

4. **Bone against the skin** (`landmarks`, signed depth, positive under the skin, mm). ASIS 12.9 / 9.8. Symphysis 28.3 / 28.7.
   Greater trochanter 11.9 / 12.0. Sacrum, its most posterior point, 2.8. Lumbar spinous processes L1 10.6, L2 0.1, L3 -1.8, L4 1.0,
   L5 0.7. The source's own L1 to L3 spinous processes are 3 to 4 mm outside the source's own skin, so part of this comes from the data.
   Iliac crest top -2.9 / -4.4, its most lateral point -1.4 / -3.8, PSIS -5.6 / -6.1.
   By voxel: pelvis bone outside the skin 33.0 ml, outside the t5 shell 36.2 ml more. The sampled points outside the skin are a median
   4.0 mm and at most 9.6 mm out. Lumbar 0.0 ml outside the skin, 0.7 ml inside the 5 mm shell. Discs and femurs 0.
   Tilt sweep (`pelvis_tilt_sensitivity`, turned forward about the hip axis, 0.5 degree steps to 15): outside vertices 910 at the fit,
   least 285 at 11 degrees, never 0. So no tilt clears the crest.

5. **Bone volumes in Harmonia's segments** (2 mm grid, t5 shell). My grid gives the pelvis segment 5.159 l against the ledger's
   5.116 (+0.9 %), and the abdomen 4.080 l against 4.016 (+1.6 %, as memo 108 found). Pelvis segment: hip bones and sacrum 0.586 l,
   femoral heads and necks 0.055 l. Abdomen: lumbar 0.135 l, discs 0.040 l, pelvis (crests) 0.118 l, lower ribs and cartilage 0.039 l
   (the 0.04 l allowance of memo 109b). Nothing here changes an allowance. Harmonia has no bony pelvis tenant: the pelvis's torque box,
   0.8 l, is the robot's structure.

6. **Femurs** (`femur_map`). Head centre onto the HJC, knee centre (middle of the condyles' box) onto the mesh-posture KJC
   (50.0, 472.7, ±138.3). Scale 1.020, turned 11.0 degrees (the mesh stands with her legs apart). The twist about the shaft is the
   source's, not fitted. The left KJC is the right one mirrored.

7. **The ribcage did not move.** The script rebuilds memo 108's warp and refuses to run if any memo 108 bone ends up anywhere else.
   Rerunning `analysis/ribcage_fit.py` on the same source in this container reproduced `ribcage_fit.json` and `.png` byte for byte.

## How it works

`analysis/torso_skeleton_fit.py` with `tools/skeleton/torso.py` (method in its docstring). Source: the same BodyParts3D v3.0 male as memo
108, 22 more parts (L2 to L5, 18 discs C7/T1 to L5/S1). FMA's "intervertebral disk of the Nth vertebra" is the disc below it: I checked
each disc's height against the vertebral bodies.

1. Memo 108's slice warp (wide) is rebuilt from the same stations and height map. C7 to L1, the cage and the girdle keep its vertices.
2. Pelvis (hip bones, sacrum): a side-view similarity (one scale, one rotation) plus its own lateral scale, fixed by the HJC midpoint,
   the inter-HJC width and the LJC.
3. L2 to L5 and the discs from L1/L2 down: both maps mixed linearly between the L1/L2 disc (all warp, so L2 meets memo 108's L1) and the
   L5/S1 disc (all pelvis map). The heights are evened out along the column, so the squash is spread over the four vertebrae.
4. Femurs: head to HJC, knee to KJC, one scale, the smallest rotation.
5. Checks: signed skin depth by exact point-to-triangle distance and a ray parity test; bone volumes on a 2 mm grid from y 440 mm.

## Choices I made

- **The joints place the pelvis, the skin only checks it.** This is the reverse of the ribcage. You asked for consistency with the hip
  registration, and the pelvis carries the hip actuators. The joints fixed it with almost no distortion (scales 1.080 and 1.087).
- **The LJC is the L5/S1 disc centre.** Dumas's LJC comes from Reed 1999, which puts it at L5/S1.
- **A linear blend with even heights for the lumbar.** My first version mixed the two maps without evening the heights, which squashed
  L2 to 0.64 and the column to 0.52. Evening out gives 0.69 to 0.78. It's not a tolerance; nothing was tuned toward a number.
- **The femurs are in, the arms and head are not.** The femur needed two landmarks the model already has (HJC, KJC) and shows the
  trochanters next to the hip actuators. The arms and neck would need new fits against poses that don't match the source.
- **The literature numbers** are for context only. None gates anything. Hay 2015 (PLoS ONE 10:e0133685, Table 1); Town 2023 (PLoS ONE
  18:e0283012, DXA, horizontal, younger adults, sexes pooled); Hara 2016 through record 0047.
- **One new lever** in `docs/levers.md`: where the TJC sits on the spine.
- **A roadmap leaf** `rm.v1-torso-skeleton-fit` under the body plans node, done by `data/skeleton/torso_fit.json`.

## My mistakes

- I first labelled the discs from a guess at the FMA numbering and got most of them wrong (two lumbar discs were called neck discs), and
  my download list held four ids that are not discs. I checked every disc's height against the vertebral bodies and relabelled them
  before any result was written.
- I first ran the fit with the uneven blend (above).

## Process

- `CONVENTIONS.md` (rule 7, said here): the analysis, `data/skeleton/` and `tools/skeleton/` layout rows and a generated-file row for
  `torso_fit.json`, `torso_fit.png`, `torso_fit_views.png`. `.gitignore`: `cad/workbench/mesh/skeleton/`. `data/skeleton/ATTRIBUTION.md`
  names the second script and its meshes.
- Tests: `tests/test_skeleton_torso.py`, written first (failed on import), 13 passed: the maps on synthetic anchors, the even blend, the
  femur map, the rotation, the landmark finder, the signed skin depth, and the committed result's anchors, landmarks and ignore rule.
- fy test, in a fresh cloud container with `FY_SHARE_DIR` set (it adopted nothing: no shared record matched this clone): all 212 files
  ran, 3736 passed, 4 failed, 86 skipped, 6 xfailed, 3597 s on 2 workers. The 4 reds were in `test_envelope_arm_bodies.py` and
  `test_analysis_inputs_hash.py`, which ran before I pulled the envelope cache (`fy envelope cache pull`, envelope-cache-3a4b5e4c3ca9)
  and could not find `data/envelope/cache/*.npz`. The rerun after the pull ran 15 files (258 passed, 4 xfailed, 0 failed, 440 s) and
  reused 3570 tests in 197 files. None of the reds read a file this branch changes. `fy state` with the memo in the tree: 26 files ran
  (403 passed, 1 skipped, 0 failed, 95 s), 3428 tests in 186 files reused; 3752 passed, 0 failed in all.

## Questions for Joe

1. Pelvis crests through the skin: keep (recommended) or reshape the upper pelvis?
2. Lumbar length: pass 133 mm to the spine design thread (recommended), or check where the TJC should sit?
