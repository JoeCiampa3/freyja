STATE: base 9e830769b78c | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3783/3856 | dirty yes (cloud, 2 workers; dirty: this memo's work)

# Memo 112c: the NIH female pelvis fitted in place of the male one, and the skeleton re-anchored at T12/L1 = 1149 mm

No brief. On 2026-12-12 Joe chose option A on memo 112b's card: re-anchor the skeleton fit's T12/L1 at 1149 mm and keep the model's TJC.
He added the NIH 3D female pelvis (`vh_f_pelvis`, one ASCII STL). He asked that its rotation be found by the fit rather than trusted from
the file, and that it be fitted to the mesh and its posture.

## Decision summary

- **The female pelvis fits Freyja much better than the male one.** She is placed on the same three joints (both HJCs and the LJC), and the
  skin is only a check:
  - Bone outside the skin: **6.6 ml**, against 33 ml for the male.
  - The iliac crests are now 6 to 20 mm under the skin. The male's were 1 to 4 mm outside it. Town 2023 measures the crest at 21 to 25 mm.
  - The PSIS are 1.6 and 1.8 mm under the skin. The male's were 6 mm outside.
  - Hip centre from the ASIS midpoint: 46 mm back and 71 mm down. Hara's women are 48 ± 11 and 80 ± 11. The male gave 56 and 93.
  - Pelvic depth (ASIS to PSIS): 148.7 mm. Hara's women are 147.5 ± 7.
- **One spot is still out: the back of the sacrum, 8 mm outside the skin.** The male's sacrum was 3 mm under. Tipping the pelvis forward
  does not clear it: at 15° of extra tilt, 9 of 21108 vertices are still out. This is the mesh's buttock cleft against a real sacrum. I
  left it as fitted.
- **The orientation was found, not assumed.** The pelvis was registered onto the male from all 24 axis-aligned starts:
  - The best start wins clearly: 6.3 mm residual against 10.5 for the runner-up.
  - Scale 0.998. The NIH pelvis is the same size as the male source.
  - Your hand rotation was already within **1.0°** of the anatomical frame.
  - The posture comes from the joints, not the file: the side-view tilt is solved from the HJCs and LJC. It also turns 1.4° in yaw and
    0.6° in roll so that the two sockets are level and square.
- **Re-anchoring done.** T12/L1 now sits at 1149 mm:
  - Lumbar column: 173 mm (was 133; women 179 ± 13). L1 to L5 are 96 to 108 % of their source height (were 69 to 78 %).
  - Inside the cage: 9.11 l fitted (was 8.97). At your 7 mm cover: **9.77 l** (was 9.43).
  - Thorax frame allowance 1.06 to 0.99 l. Lower ribs in the abdomen 0.04 to 0.01 l.
  - Leading plan: chest 66.6 to **66.2 %**, abdomen 60.8 to 60.0 %. Board unchanged at 24 clear, 104 tight, 160 over.
- **Decisions for Joe:**
  1. Keep the NIH pelvis (recommended). The male stays in the code for comparison only.
  2. Confirm the NIH entry's licence (below). I could not reach 3d.nih.gov from here.
  3. The sacrum 8 mm out of the skin: accept it (recommended). The alternative is to treat the buttock cleft as a mesh issue for the
     sculpt work later.
- **What would change this:** a hip-socket method that disagrees by more than about 5 mm. The two methods here differ by 3.7 and
  4.9 mm (finding 3). Or a different female pelvis with a much deeper sacrum.

## Findings

1. **Registration.** `tools/skeleton/register.py`: principal axes, then each of the 24 proper axis-aligned turns starts a trimmed (90 %)
   similarity ICP, then the best start is polished on every point.
   - The first version matched one way only. Its scale collapsed to **0.17**: the female pelvis shrank onto one patch of the male. I
     reproduced the collapse on synthetic shells (scales 0.11 and 0.08) and made the ICP match both ways. A test pins this.
   - Result: scale 0.9983, polished residual 5.16 mm, best start 6.34 against runner-up 10.50 mm, turn from the file 1.0°.
   - The four pieces by size: right hip bone 278.4 ml, left 280.4 ml, sacrum 135.8 ml, coccyx 2.3 ml. The male's three are 746.8 ml.
2. **What the fit is and is not.** The registration only orients the pelvis and seeds its landmarks. Placement is the memo 112 PelvisMap
   from the female's own anchors to Freyja's HJCs and LJC. It has one sagittal scale (1.077, male 1.080), one tilt (-4.77°, male +5.40°)
   and one lateral scale (1.025, male 1.087).
   - The female needs much less widening. Her inter-ASIS is 226.9 mm against the model's 250.6 (Dumas × k). The male gave 254.0.
   - Anchor residuals: 0.0 mm at both HJCs and at the LJC in side view. The LJC is 0.2 mm off laterally.
   - Anterior pelvic plane tilt is 8.2°. The male gave -4.6°.
3. **Hip centres on her own sockets.** Each was found in two steps:
   - The male femoral head centre was carried over by a local match of the bone within 45 mm.
   - A sphere was then refit on the female's socket: points within 3 mm of the sphere, 15 passes.
   - Socket radii are 23.6 and 23.5 mm, against the male femoral heads' 23.0 and 23.1.
   - The carried point and the refit centre differ by 3.7 mm (right) and 4.9 mm (left). That is the method uncertainty, and I used the
     refit.
   - On the male, the same carry-and-refit idea (with a normals filter) lands within 1.2 mm of its own femoral head. On the female,
     normals are noisy because the mesh shows slice steps about 3 mm apart.
   - Her sockets sit 11 to 16 mm further forward on the pelvis than the male's.
   - Window 45 mm: in prototyping, the results moved 3 mm or less over windows of 30 to 60 mm. I chose 45 before seeing the fit result,
     as about one socket's span.
4. **LJC.** The L5/S1 disc is not bone, so its centre is carried over from the male only (window 45 mm). The female's lies 3.9 mm
   behind and 2.5 mm below the male's on the registered pelvis.
   - The male-fitted L5 meets her sacrum: closest 0.4 mm, overlap 0.18 ml.
   - L5's own L5/S1 and hers differ by 0.7 mm laterally.
5. **Skin check** (signed depth, positive under the skin):

   | Landmark | Female (mm) | Male, memo 112 (mm) |
   |---|---|---|
   | ASIS right / left | 27.3 / 29.2 | 12.9 / 9.8 |
   | PSIS right / left | 1.6 / 1.8 | -5.6 / -6.1 |
   | Iliac crest top right / left | 19.9 / 15.3 | -2.9 / -4.4 |
   | Iliac crest lateral right / left | 9.3 / 5.8 | -1.4 / -3.8 |
   | Back of the sacrum | -8.2 | 2.8 |
   | Pubic symphysis | 29.2 | 28.3 |

   - Bone outside the skin: pelvis 6.6 ml (was 33.0), lumbar 0.5 ml. The L5 spinous process is 1.1 mm out; it was 0.7 mm under before
     the re-anchor.
   - Vertices outside at the fit: 587 of 21108 (2.8 %), against the male's 910 of 15542 (5.9 %).
6. **Against the model.** Fitted ASIS minus the model's ASIS (Dumas × k): (-7.7, -10.0, -10.1) mm. The male's was (-9.2, +20.9, ...).
   The model's mid-PSIS is still 47 mm behind the fitted one, outside her skin. This supports record 0047 again.
7. **Re-anchor.**
   - `analysis/ribcage_fit.py` maps T12/L1 to `tjc_audit.json`'s mean, 1149.0 mm. The fitted T12/L1 lands at 1147.9.
   - The audit now takes its lumbar lean from its own memo 108 refit, not from `torso_fit.json`, so nothing feeds back. Its estimates are
     unchanged: 1158.1, 1139.2 and 1149.6 mm.
   - Cage enclosure 8.968 to 9.112 l. Cavity t0 8.139 to 8.311 l. Frame t0 0.842 to 0.810 l.
   - At the 7 mm cover: frame 1.065 to 0.990 l, inside 9.434 to 9.768 l.
   - Abdomen ribs and cartilage 0.0385 to 0.0121 l.
   - Sternum front, minimum cover 2.5 mm out of the skin (was 0.2 out); median 4.6 mm (was 5.8).
8. **Allowances and board.** Frame 0.99 l (mass 2.5 kg kept). Lower ribs 0.01 l and 0.02 kg (at the same 1.3 kg/l).
   - The seed test's deltas are hand-checked on row 1: 66.645 - 0.07/14.4257 = 66.160, and 60.752 - 0.03/4.0163 = 60.005. Both match
     the build.
   - Counts are unchanged: 24 clear, 104 tight, 160 over, 0 blocked.

## Tolerances and choices

- ICP trim 90 %, set before the first run. The result does not hinge on it: the winner's margin over the runner-up is 1.66×.
- The landmark window (45 mm) and the sphere keep band (3 mm) are explained in finding 3.
- Hip squaring: the smallest turn about the HJC midpoint. This is needed because the PelvisMap turns only in side view and the model's
  HJCs are mirror images. Without it the HJC residuals were ±2.3 mm.
- I made no other tolerance or geometry change.

## My mistakes

- I matched one way only in the first ICP version (scale 0.17). The collapse was caught by checking the scale, not the residual.
- `HipSquare`'s test was written in the same step as the class, not run red first.
- The first rerun of the audit's mean refit used the unrounded mean (1148.97). The ribcage fit reads the rounded 1149.0, so they differed
  by 0.6 ml. The audit now refits at the value it writes.

## Open questions for Joe

1. Keep the NIH pelvis? (Recommended: yes.)
2. The NIH entry's licence. NIH 3D states one per entry. It is recorded as unconfirmed in `data/skeleton/ATTRIBUTION.md` and
   `torso_fit.json`.
3. The sacrum's back 8 mm out of the skin: accept it as fitted (recommended), or log it for the sculpt.

## Files

- New: `tools/skeleton/register.py`, `tests/test_skeleton_register.py`.
- Changed: `tools/skeleton/geometry.py` (ASCII STL, connected pieces) and `tools/skeleton/torso.py` (NIH pieces, socket refit,
  HipSquare).
- Changed: `analysis/torso_skeleton_fit.py` (`--pelvis-source`), `analysis/ribcage_fit.py` (T12/L1 from the audit) and
  `analysis/tjc_audit.py` (the lean from its own refit; the mean refit at the written value).
- Regenerated: `data/skeleton/*.json` and `*.png`, `bodyplan/derived/level0.json` and `bodyplan/STATUS.md`.
- Edited: `bodyplan/allowances.yaml` (frame and lower ribs), `tests/test_bodyplan_seed.py` (the deltas) and `tests/test_skeleton_torso.py`.
- Docs: `docs/levers.md` (the T12/L1 lever moved to Pulled) and `data/skeleton/ATTRIBUTION.md`.
- `CONVENTIONS.md`: the rows for `analysis/`, `data/skeleton/` and `tools/skeleton/` name register.py, ASCII STL and `--pelvis-source`.
- The meshes are in `/mnt/project-files/skeleton/` and `/mnt/project-files/ribcage/`. Replace both sets in CAD: the ribcage moved up with
  the re-anchor.
