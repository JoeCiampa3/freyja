STATE: base aed80e809d18 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3784/3856 | dirty yes (cloud, 2 workers; dirty: this memo's work)

# Memo 113: the hip and lumbar joints sit about 21 mm too far back in the body because nothing anatomical places them front to back

No brief. Joe asked (the project thread, 2026-12-12) why the model's lumbosacral joint (LJC) and hip joint centres (HJC) look too far back
against Freyja's body mesh, after memo 112c's skeleton fit put the lumbar spine and sacrum out through her back skin. Read and measure
only: nothing in the model, the sheet or the records was changed. Cloud, Opus.

## Decision summary

- **The joints are in the wrong place; her lower back is not the problem.** The front-to-back place of the hip and lumbar joints in the
  body was never measured. The hip is put at the middle of the body's cross-section at hip height, a soft-tissue point, the same
  shortcut we already removed for the hip's side-to-side place (record 0039).
- **Her body at the pelvis is the right size.** Compared with 1986 US Army women of her height and weight (ANSUR II):
  - Depth through the buttocks: 220.8 mm, women 219.0 ± 11.5.
  - Hip width: about 341 mm, women 345.8 ± 14.9.
  - Her waist is thin: 174.6 mm deep, women 192.5 ± 16.6 (1.1 SD thin). This matters only for the upper lumbar spine (below).
- **Moving the joints forward fixes the pelvis; how far is set by the back of the pelvis.** Real women have about 20 mm of tissue over
  the back of the pelvis (the PSIS, the "dimples"; ultrasound, 211 students). Freyja's pelvis gets that at **21 mm forward** (likely range
  13 to 29). There:
  - The PSIS sit 20 mm deep (now 2), the sacrum 9 mm under the skin (now 8 out), the front points of the pelvis (ASIS) 13 mm deep (now 28).
  - No pelvis bone is outside the skin (now 6.6 ml).
  - Her hip, knee and ankle come close to one vertical line (29 mm off now, 8 mm after).
- **Record 0047 is not the cause.** The female pelvis on the model's joints agrees with the hip study record 0047 used: hip 46 mm behind
  the ASIS against 48 ± 11. Undoing 0047 only tips the pelvis.
- **Knock-on effect: her standing belly segment becomes more upright,** 11.9° forward lean today to **3.4°**. The neck and chest joints
  stay where they are in the body. All six placement checks still pass. That tilt feeds the overall scale factor k, which falls about 0.15 %.
- **Not fixed by this: the upper lumbar spine (L2, L3) stays only about 5 mm under the skin** against about 20 mm in a hospital MRI study.
  That comes from how the skeleton fit bends the lumbar spine toward its top vertebra, and from her thin waist. It belongs to the
  skeleton and sculpt work, not to the joints.
- **Decisions for Joe:**
  1. Accept record 0048: the hip sits 21 mm ahead of the cross-section middle. **Recommended.** It changes no part of the
     model itself, only where the model sits inside the body.
  2. If yes, take the new belly lean (3.4°) into the sheet as before (record 0040's rule), which re-closes k. **Recommended**, as for
     memo 104b. The alternative is to keep 11.9° and accept that the stance no longer matches the placement.
  3. If yes, run the code change and the propagation as one PC run, like memo 104b. The prompt is ready (below).
- **What would change this:** a measured ASIS soft-tissue depth over about 25 mm or under about 5 mm in lean women. Either would argue for
  a smaller or larger move than 21 mm. A PSIS depth far from 20 mm would do the same, at 1.15 mm of move per mm of depth.

## Findings

1. **The hip's front-to-back place in the body is the hip-plane section centroid.** The workbench `hjc_x` is `leg_hjc_mx` = 20.63 mm,
   which is `data/envelope/leg_R_trial.json#/section_centroids_before_shear_mm/hjc/0`: the area centroid of the right half of the sculpt's
   horizontal section at the HJC height (874.2 mm). `trunk_joints._frame` gives the trunk frame's constant dx = -20.631 mm from the same
   point, and `bodies.build_body` shears the trunk bodies so that the point lands on the knee section's vertical. That right-half section
   runs from x = -90.3 (buttock) to 124.0 (groin); its centroid is near its middle. Every trunk joint hangs off it: the LJC is
   `thigh_right_pos_x` = 43.47 mm behind it, rotated by the pelvis tilt. adr-0040's open item 2 named this ("the x analogue of what ADR
   0039 fixed laterally") and it was never done.

2. **The sculpt is ANSUR-sized at the pelvis and 1.1 SD thin at the waist.** ANSUR II female public file (sha256 ed7e800aa97a, the one
   `data/ansur2/ratios.json` was built from, read from Joe's clone), n = 1986, least squares on stature and weight, read at the sculpt's
   1698.95 mm and 65 kg. Sculpt sections restricted to |z| < 175 mm to drop the hands.

   | Measure | Sculpt | ANSUR II women | z |
   |---|---|---|---|
   | Buttock depth (max over 850 to 960 mm) | 220.8 (at 902 mm) | 219.0, SD 11.5 | +0.2 |
   | Hip breadth (840 mm) | about 341 | 345.8, SD 14.9 | -0.3 |
   | Waist depth at omphalion height (1035.8 mm) | 174.6 | 192.5, SD 16.6 | -1.1 |

   Depth alone cannot say whether the thin waist is at the front or the back.

3. **A rigid forward move of the joints, and the pelvis with them, shares a fixed room between front and back.** I reran memo 112c's
   fit (`analysis/torso_skeleton_fit.run`, NIH pelvis, BodyParts3D lumbar) with the workbench `hjc_x` and `ljc_x` both moved forward by
   0 to 30 mm in 5 mm steps (`docs/memos/memo113-assets/sweep.py`, results `sweep.json`). The 0 mm row reproduces memo 112c exactly.
   Skin depth, mm, positive under the skin:

   | Forward | ASIS r / l | PSIS r / l | Symphysis | Sacrum | L1 / L2 / L3 / L4 / L5 spinous | Pelvis out (ml) |
   |---|---|---|---|---|---|---|
   | 0 | 27.3 / 29.2 | 1.6 / 1.8 | 29.2 | -8.2 | 12.6 / -1.1 / -5.5 / -2.7 / -1.1 | 6.6 |
   | 5 | 24.8 / 25.6 | 5.9 / 6.2 | 26.4 | -3.7 | 12.6 / 0.5 / -3.0 / 0.4 / 2.9 | 2.5 |
   | 10 | 21.1 / 22.0 | 10.2 / 10.5 | 23.7 | 0.8 | 12.6 / 2.1 / -0.5 / 3.5 / 6.9 | 0.4 |
   | 15 | 17.3 / 18.4 | 14.5 / 14.9 | 20.5 | 4.8 | 12.6 / 3.6 / 2.0 / 6.7 / 10.7 | 0.0 |
   | 20 | 13.8 / 14.7 | 18.9 / 19.2 | 16.7 | 8.0 | 12.6 / 5.2 / 4.5 / 9.8 / 14.5 | 0.0 |
   | 25 | 10.1 / 10.1 | 23.2 / 23.5 | 12.8 | 11.3 | 12.6 / 6.8 / 7.0 / 12.9 / 18.4 | 0.0 |
   | 30 | 5.3 / 5.5 | 27.5 / 27.8 | 8.9 | 14.7 | 12.6 / 8.4 / 9.5 / 16.0 / 22.2 | 0.2 |

   ASIS plus PSIS depth is 29 to 33 mm in every row. So the misfit at the pelvis is how the room is shared, which is placement, not a
   missing depth. The greater trochanters stay 11.6 to 12.4 mm deep at every shift (lateral, so the move does not touch them; Town 2023
   gives 35 to 40, a separate side-to-side question noted in memo 112).

4. **The published back tissue puts the move at 21 mm; the trunk tilt follows.**
   - PSIS: Lockwood, Kondrashova and Johnson 2015 (J Osteopath Med 115(11):648-653, ultrasound, 211 first-year students): women's skin to
     sacral base 39.0 mm, PSIS to sacral base 19.0 mm, so skin to PSIS about 20.0 mm. That is a difference of two means, and no SD is
     printed. The mean PSIS depth reaches 20 mm at **21.1 mm** forward. Targets of 13 and 27 mm give 13.0 and 29.2 mm. At 21.1 mm: ASIS
     13.0 / 13.7, PSIS 19.9 / 20.1, symphysis 15.8, sacrum 8.7, iliac crest top 27.5, spinous L1 to L5 12.6 / 5.6 / 5.1 / 10.5 / 15.4.
   - Lumbar spine: Jang and Park 2014 (J Korean Neurosurg Soc 55(5):261-266, MRI, 100 adults aged 19 to 84, men to women 1:1.22) give
     skin depth at L1-2 to L5-S1 of 19.1, 20.4, 24.9, 28.5, 29.9 mm, thicker in women (p < 0.05); no SD in the text. I did not fit to
     these. The upper lumbar tips barely move with the joints (L2 0.3 mm per mm of shift, L5 0.8), so they would ask for 35 to 50 mm,
     past where the ASIS reaches the skin (about 35 mm). Their cohort is also older, mixed-sex and probably scanned lying down.
   - ASIS: no published skin depth found from here (four searches; Richolt-type navigation papers on tandfonline and PMC10019907 would not
     load). That is the main gap. See "What would change this".
   - Tilt: `tools/envelope/trunk_joints.run` with the trunk frame's dx moved by 21 mm (`memo113-assets/tj.py`, N = 60). The 0 mm row
     reproduces the committed abdomen 11.908°. At 21 mm the CJC and TJC keep their sculpt positions (they come from the neck and back
     landmarks), and the LJC moves 21 mm forward. The abdomen tilt goes to **3.425°**; thorax 3.819° and head 2.465° are unchanged;
     G1 to G6 all pass; the LJC's skin margin in the sculpt stance goes from 60 to 80 mm.

5. **Weak corroboration: the leg line straightens.** In the workbench frame the hip, knee and ankle section centres are at x = 20.6,
   50.0 and 36.9 mm. With the hip 21 mm forward the hip-to-knee lean is 8.3 mm instead of 29.4. A standing leg's joint centres are close
   to one vertical. I count this as weak: the knee and ankle values are section centroids too.

6. **Record 0047 is consistent with the female pelvis and is not implicated.** On the model's joints the NIH pelvis gives the HJC 46 mm
   behind and 71 mm below its ASIS midpoint (Hara 2016 women at 1700 mm: 48 ± 11, 80 ± 11) and a bony depth of 148.7 mm (Hara 147.5 ± 7)
   (memo 112c). Undoing 0047 alone turned the pelvis 6.8° (tilt -4.77 to 2.07) and left L2 to L5 outside the skin (memo 112c what-if).

7. **The upper lumbar shortfall is separate.** At 21 mm, L2 and L3 sit 5.6 and 5.1 mm deep against about 20 published, while L1 (12.6,
   placed by the memo 108 rib warp from the skin) does not move. The lumbar fit blends L2 to L5 between that L1 and the joint-placed
   pelvis, so the upper vertebrae follow L1 more than the joints. Combined with the 1.1 SD thin waist (finding 2), this is a skeleton-fit
   and sculpt question, not a joint one.

## The record and the run that follows

Record 0048 (`decisions/0048-hip-line-ap-in-the-sculpt.md`): D1 the HJC is 21 mm anterior of the hip-plane section centroid (±8 mm);
D2 only the registration moves, not the model or the sculpt; D3 adr-0040's placement is rerun and its abdomen tilt follows (3.4°),
which goes to the sheet under adr-0040 D4 and D6.

Joe accepted it as written on 2026-12-12 (the project thread: "I accept 0048 as written"). At his request the accepted file, with its
Amendments line, was written into his clone untracked and is committed by the PC run, not by this branch. His sheet edit is
'Design Inputs'!B24 from 11.9 to 3.4.

The PC run is memo 113b. It does the code change, tests first (`register.py`'s HJC AP target and every reader of the hip line), then the k
re-closure propagation, modelled on memo 104b: build, runs, gait, envelope rebuild, analyses, workbench and skeleton chain, thread
impact, cache push and tests, with the same noise / cause / unexplained classification. Prompt: `/mnt/project-files/hip-line-ap/pc-propagation-prompt.md`.

## Tolerances and choices I made

- PSIS target 20 mm, from two means in Lockwood 2015. I assumed an SD of 7 mm to state the ±8 mm band, because the paper prints none.
  This is an assumption, not a measurement.
- I did not use the ASIS, the sacrum or the lumbar tips as targets. The ASIS has no source, the sacrum point sits in the buttock cleft,
  and the lumbar tips are dominated by the fit's blend (finding 7).
- ANSUR regressions include weight at 65 kg, because Freyja's mass is specified and ANSUR women average BMI 25.5 against her 22.5.
- The sweep moves the pelvis rigidly with the joints (both `hjc_x` and `ljc_x` by the same amount), which is what D1 does.

## My mistakes

- I first wrote the consequence for k backwards in the draft record ("k rises"). A more upright abdomen lengthens the vertical stack,
  so k falls. I corrected it before committing, and checked it against memo 104b's same-direction change.
- My first sweep launch failed after 70 s because the temp copy lacked the code files that the fit hashes. The rerun is the one
  reported.

## Questions for Joe

1. Accept record 0048 as written (D1 to D3)? Recommended yes. **Answered: accepted, 2026-12-12.**
2. Take the 3.4° abdomen tilt into B24 (re-closes k, PC run), or keep 11.9° for now? Recommended: take it, in the same PC run.
   **Answered: B24 to 3.4, PC run.**
3. Do you know of, or can you upload, a source for soft tissue over the ASIS in lean women? It is the one number that could narrow the
   21 ± 8 mm.

Sources: [Lockwood 2015, J Osteopath Med](https://jom.osteopathic.org/?p=1412); [Jang and Park 2014, J Korean Neurosurg Soc
(PMC4130951)](https://pmc.ncbi.nlm.nih.gov/articles/PMC4130951); ANSUR II female public data (Joe's local copy, sha256 ed7e800aa97a).
