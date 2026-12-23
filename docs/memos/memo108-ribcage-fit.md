STATE: base b53e1596b06b | brief architecture sha256:3b7929affb81, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3657/3747 | dirty yes (cloud, 2 workers; dirty: this branch's work)

# Memo 108: a published ribcage fitted to Freyja, and the room it leaves

No brief: Joe asked for this in the project thread on 2026-12-10 (fit a published skeleton to the mesh, isolate the torso, use the ribcage
as the thorax frame), and chose on a decision card to swap the result into Harmonia and to have Harmonia check the cage interior.

## Decision summary

- **What it means for Freyja.** A real ribcage and thoracic spine, stretched to her skin, now sit in the CAD workbench frame. The ribcage
  fits without poking out anywhere, and it splits the chest into two very different rooms: **inside the cage** (where compute and the
  spine modules want to be) and **between the cage and the shell** (padding, fall zones, shoulder parts).
- **The room inside the cage is the real limit.** The chest has 14.4 l inside the shell. Only 9.0 l is inside the ribcage, and 7.3 l is
  left once the ribs are 3 mm thicker than bone. The leading plan puts about 6.1 l of parts there: **82 % full**. If her upper ribs are
  as narrow as her lower ones suggest, the cage holds 6.1 l and the same parts fill it completely (99 %).
- **The frame estimate grew a little:** 1.5 l became 1.76 l (plus 0.11 l of lower ribs in the belly). On the Harmonia board the leading
  plan moves from 73.9 % (clear) to **75.7 % (tight)**; no plan is clear now. Today's arrangement (battery in the chest) is parked at 86.7 %.
- **The CJC really is too far forward.** The fitted spine puts C7/T1 **32 mm behind** the model's CJC (the skin check in the workbench
  said about 25 mm), and T12/L1 14 mm in front of the TJC. Two independent methods now agree.
- **The sternum sits right under the skin** (6 mm median, 0 mm at the closest). A 5 mm shell over the sternum leaves no room: the frame
  will be the shell there, which suits a visible sternum.
- **Decisions for Joe:**
  1. Upper rib width: keep the **wide** fit (recommended; its side soft tissue, 20 to 27 mm, looks like a slim woman's) or the narrow one.
  2. Run the drafted **cage-zones brief** (recommended), which makes Harmonia check inside and outside the cage separately.
  3. Shoulder roll units and neck units: inside the cage or outside? Recommended: **roll units outside** (behind the shoulder blades),
     neck units inside. That puts the cage at 57 % and the outer band at 91 %.
  4. Send the CJC finding to the trunk-offset work (record 0040), which owns the trunk posture.
- **What would change this:** a female skeleton source (this one is male, scaled to her skin), or a different shell thickness at the chest.

Meshes for Fusion: `cad/workbench/mesh/ribcage/freyja-ribcage-{ribs,cartilage,sternum,spine,girdle}.obj` (gitignored, about 7 MB, in
Joe's clone and in the project files under `ribcage/`). Insert Mesh, units mm, at the origin, in the "Freyja Workbench" document; they
overlay `freyja-body-v3-workbench.obj`.

## Findings

1. **Inside the cage: 8.97 l of the thorax's 14.42 l (t5); 7.35 l left after a 3 mm frame.** Counted on a 2 mm grid between the envelope's
   thorax planes (y 1099.51 to 1426.45 mm). The same grid reproduces the envelope ledger's t5 volume, 14.4248 l against 14.4257 l (and t3,
   t8, t10 within 0.4 %), so the frame and the arm cut are the envelope's.

   | Thorax, l | wide fit | narrow fit |
   |---|---|---|
   | inner shell t5 | 14.42 | 14.42 |
   | inside the cage (hull of ribs, cartilage, sternum) | 8.97 | 7.44 |
   | between cage and shell | 5.46 | 6.98 |
   | frame as bone / +2 / +3 / +4 mm | 0.84 / 1.42 / 1.76 / 2.12 | 0.68 / 1.19 / 1.49 / 1.81 |
   | cavity left at +3 mm | 7.35 | 6.09 |

   Abdomen (its planes LJC to TJC): the lower ribs enclose 1.21 l; ribs and cartilage at +3 mm are 0.11 l. My abdomen t5 is 4.080 l against
   the ledger's 4.016 l (+1.6 %, not chased; the thorax matches exactly).

2. **The leading plan, split by side of the cage** (my reading of where each tenant must sit; not a placement):
   inside: neck units 0.99, shoulder roll units 0.89, Thor carrier 0.73, cooling 0.60, spine modules 2.16, spine drivetrain 0.50, harness
   0.15, comms 0.05: **6.06 l, 82.5 % of 7.35 (99.4 % on the narrow fit)**. Outside: breast padding 0.80, chest and back fall zones 1.20,
   shoulder pitch units 0.44, their fall sweep 0.60, catch-rig hardpoint 0.05: **3.09 l, 56.7 % of 5.46**. Moving the roll and neck units
   out: inside 4.18 l (56.9 %, narrow 68.6 %), outside 4.97 l (91.1 %, narrow 71.2 %). Moving only the roll units out: inside 5.17 l
   (70.4 %), outside 3.98 l (73.0 %).

3. **CJC 31.5 mm forward of the fitted C7/T1 (32.1 narrow); TJC 14.2 mm behind the fitted T12/L1.** Heights agree within 2 mm (they set
   the height map). The fit never uses the joint centres front-to-back or sideways, so this is independent of the trunk chain. It matches
   the workbench skin check (CJC 19 mm behind the front of the neck, about 25 mm too far forward; LJC and TJC a little far back).

4. **Skin to bone** (radial, cage and spine, stations 1110 to 1410 mm; wide fit): front midline median 5.8 mm, minimum -0.2 mm (the
   sternum touches the skin at one station); 30 deg 26.6 / 6.6; side 23.4 / 13.1; back-side (120 deg) 28.3 / 11.3; back midline 14.9 /
   7.8. Bone outside the t5 shell: 1.9 ml, at the sternum. On the narrow fit the side is 49 mm median, which is too much tissue for a
   slim woman; this is why I recommend wide.

5. **Frame allowances changed** (Joe's choice): thorax frame 1.5 l to **1.76 l** (mass kept at 2.5 kg; mass does not gate), new abdomen
   allowance `lower-ribs` **0.11 l, 0.15 kg** (about 1.3 kg/l, a solid printed rib). Board: 12 plans, 0 clear, 5 tight, 7 over (was 1, 5, 6).
   Leader `bp.14fc71adb020` 75.657 % thorax (was 73.854 %); abdomen 62.5 % (was 59.8 %).

6. **Weak checks, not used:** the fitted humeral head sits 20 mm above and 21 mm inside the workbench SJC (68 mm inside on the narrow
   fit); the arms are not part of the fit and her arm pose differs. The fitted femoral head is 9 mm behind and 15.5 mm inside the HJC; the
   stations start at y = 1000 mm, so below that the scales are held flat and the pelvis is not fitted. Neither says anything about the joints.

## How it works

`analysis/ribcage_fit.py` with `tools/skeleton/`. Source: BodyParts3D v3.0, one adult male, 67 parts (24 ribs, 16 costal cartilages,
sternum in 3, C7 to L1, clavicles, scapulae, humeri, hip bones, sacrum, femurs, skin), CC BY-SA 2.1 JP (`data/skeleton/ATTRIBUTION.md`;
the raw files stay outside the repo, `--source`).

1. Heights: piecewise linear through femoral head to `hjc_y`, T12/L1 to `tjc_y`, C7/T1 to `cjc_y` (BodyParts3D 820.1, 1083.3, 1385.0 mm
   to Freyja 874.2, 1103.7, 1432.5). Her thorax is 9 % longer than the source's, her lumbar-pelvic stretch 13 % shorter.
2. Every 10 mm of her height (1000 to 1480), both skins are cut and the torso loop read (the largest loop holding the midline, so arms
   and the source's inner skin layers never count). Front-to-back: scale by the ratio of midline depths, about each skin's midline centre
   (0.77 to 0.93); this also carries her posture. Sideways: scale by the ratio of half-widths (0.71 to 0.92 where both are arm-free).
   Values are smoothed over 60 mm.
3. The source's arms are pressed against its chest from 1153 mm (its height) up, so its chest width is hidden there. Two rules bracket it:
   narrow holds the last measured side scale (0.77); wide takes the source's torso width as its rib width plus the side soft tissue measured
   below (20.2 mm) and her own width while her arms are clear (to 1290 mm), holding it above.
4. Volumes on a 2 mm grid; the cage's inside is the convex hull of the cage bones per 2 mm row (bones within 8 mm).

## Choices I made

- **BodyParts3D over Z-Anatomy.** Z-Anatomy is built from BodyParts3D, so the geometry is the same; BodyParts3D comes as one STL per
  bone with FMA ids and loads headless with numpy, no Blender. Both are male; I found no free, detailed female skeleton.
- **A slice-by-slice stretch, not a smooth 3D warp.** I first fitted a thin-plate spline through 2192 skin point pairs (breast region
  excluded). Its checks were fine at the spine, but it pushed ribs 1 mm through her skin at the back-right of the chest, where the source's
  pressed arms leave no skin to match, and halved the soft tissue elsewhere. The slice stretch is easier to explain and never did that.
- **Arm-merge line, 175 mm half-width:** arm-free torsos here are at most 164 mm (Freyja) and 166 mm (source); merged ones at least 186 mm.
- **60 mm smoothing:** about two rib spacings, so one rib's section never sets a station alone. Not tuned.
- **3 mm thickening for the allowance,** 2 and 4 mm reported. A mid rib (about 8 x 13 mm) becomes about 14 x 19 mm: a printable section
  that still reads as a rib under the skin. Joe's choice of rib section replaces it.
- **Meshes gitignored** (7 MB of share-alike data), following the trunk meshes of memo 103, and decimated to 2 mm (223k triangles).
- **A new roadmap leaf** `rm.v1-ribcage-fit` under the body plans node, done by `data/skeleton/ribcage_fit.json`.

## My mistakes

- I started `fy test` before Joe's card came back and killed it when the allowance change made it stale. No effect on the result.
- The first fit (thin-plate spline) was the wrong tool for a source with its arms against its chest; I saw it only in the skin-to-bone check.

## Process

- Carried in, at Joe's ask: the Harmonia roadmap nodes from PR 108's follow-up (`rm.v1-ariadne-body-plans`, `rm.v1-body-plans-level0`,
  `rm.v1-body-plans-placement`, and `rm.v1-torso-structure` now blocked by the body plans node). Roadmap: 219 nodes, 0 errors.
- `CONVENTIONS.md`: layout rows for `tools/skeleton/` and `data/skeleton/`, the analysis row, and the generated-file row.
- The cage-zones brief draft is in the project files: `body-plans/cage-zones-brief-draft.md`.
- Tests (cloud, fresh container): a full `fy test` ran all 208 files (3627 passed, 24 failed, 3557 s); my two reds (the Harmonia seed
  test's expected fills, which Joe's allowance change moves, and the environment inventory, which my first draft's `BP3D_STL_DIR` broke)
  are fixed, the seed test now pinned per plan. The rerun: 944 passed, 17 failed in 52 files, 156 files reused. The 17 are the known cloud
  reds of memo 103 (characterization_file, drives_shoulder 2, shoulder_packaging g5, thread_csv, thread_hook, ui_graph 3, ui_impact 2,
  ui_library, ui_why 2) plus three that read the envelope cache I pulled into this container (`envelope-cache-3a4b5e4c3ca9`):
  agents_toy, characterization_geometry, yaw_room. None reads a file this branch changes.
