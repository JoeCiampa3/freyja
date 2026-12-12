STATE: base af9f9af3e275 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3706/3795 | dirty yes (this memo and docs/STATE.md)

# Memo 109b: Joe's ribcage choices on the board (bone-sized ribs, 7 mm of skin, the outer band's regions)

Follows memo 109 on the same branch. Joe's answers of 2026-12-11 in the project thread: decision 1 accepted as written, and keep the
split of the outer band into the shoulder region, the breasts, the back and the skin over the ribs; decision 2 (against my recommendation):
**bone-sized ribs**, printed from filament for v1, CFRP later when falls matter; decision 3: **7 mm of skin over the ribs, the ribs being
the shell there** (his own tissue is thinner than 10 mm, and ribs showing under the skin is how they look in people). Decision 4 (falls) is
queued: Joe doubts v1 can design for falls inside this envelope, and asked not to send it to the fall work now.

## Decision summary

- **What it means for Freyja.** With the ribs at bone size and 7 mm under the skin, the space inside the ribcage is **9.43 l, up from
  7.35 l** (+2.08 l, +28 %), and the ribs take 1.06 l instead of 1.76 l. The leading plan's chest drops from 75.7 % to **70.8 %**, and that
  plan is now **clear** (the board: 1 clear, 6 tight, 5 over; it was 0, 5, 7).
- **The chest now has five zones**, each saying what it may hold: inside the cage 9.43 l (anything); shoulder region above the armpit
  2.52 l (shoulder drive parts and girdle structure); breasts 0.84 l (padding only); back beside the shoulder blades 0.28 l; skin over the
  ribs 0.30 l (nothing). The last three are what is left of a human's soft tissue; only the first two take hardware.
- **Leading plan, zone by zone:** inside 44.3 % (77.0 % if every unplaced part went inside); shoulder 41.5 % with the pitch units and their
  sweep (76.8 % if the roll units go there too); breasts 95.1 % (the 0.8 l padding nearly is the breast); back 18 % (the catch-rig
  hardpoint).
- **Not placed yet (3.08 l):** the roll units 0.89, the neck units 0.99, and the chest and back fall strokes 0.6 + 0.6, which wait on the
  falls decision. If v1 drops the fall strokes, the chest goes to 62.5 %.
- **Decisions for Joe:**
  1. Accept `banded: false` for the breasts (filled solid, so clear up to 100 % instead of tight at 85 %). Recommended: **accept**;
     otherwise the padding alone makes every plan over.
  2. The back zone's use: I proposed the catch-rig hardpoint and thin parts only. Recommended: **accept**, or say what belongs there.
  3. Falls (your decision 4), when you get to it: keep or drop the 1.2 l of chest and back fall strokes for v1.
- **What would change this:** a rib section drawn in CAD (the frame volume is the bone's, grown with the cage's perimeter, an estimate), the
  breast and shoulder regions drawn instead of my angle rules, or a shell decision between the ribs (finding 4).

## Findings

1. **The analysis at 7 mm** (`data/skeleton/cage_cover.json`, cover "7", bone size): inside 9.4342 l, frame 1.0649 l, outer band 3.9379 l =
   shoulder 2.5179 + breast 0.8413 + back 0.2781 + rib cover 0.3007. As fitted the band was 5.4571 = 2.5179 + 0.8413 + 0.6749 + 1.4230, so
   moving the ribs out took 1.12 l from the skin layer and 0.40 l from the back, and nothing from the shoulder or the breasts (both held).
2. **Board.** Leader `bp.14fc71adb020`: thorax 70.804 %, abdomen 60.752 %, pelvis 65.686 %: clear. Second, `all-thorax / abdomen /
   devkit-thorax`, 75.980 % (tight by 0.98 points). The battery in the chest with the carrier board is now tight (81.9 %), no longer over.
   Every plan's zones are clear; the bands are the segments' (a test checks it).
3. **Hand sums (the seed test).** Leader inside: compute 0.726 + cooling 0.6 + spine modules 2.1559 + drivetrain 0.5 + harness 0.15 + comms
   0.05 = 4.1819 l / 9.4342 = 44.327 %; shoulder 1.0443 / 2.5179 = 41.475 %; breast 0.8 / 0.8413 = 95.091 %; back 0.05 / 0.2781 = 17.979 %;
   unzoned 3.0778 l. Memo 109's G2 (memo 108's sums) was met at f38d578 and is recorded in the test's comment; the zones it measured no
   longer exist.
4. **"The ribs are the shell" is open between the ribs.** The board counts the cage's inside as the hull of the ribs, so the gaps between
   ribs are inside. Something has to back the skin across those gaps (a membrane, a thin shell between ribs, or the skin itself). The
   thorax's shell-and-skin allowance (1.5 kg, no volume) is unchanged; it may drop if the ribs carry the skin.
5. **Joe's subsegment idea.** Zones do what separate torso subsegments would, without new segments, fit-outs or joints: a fit-out still
   describes the whole thorax, and each part says which zone it uses. I recommend staying with zones.

## Changes

- `analysis/cage_cover.py`: a 7 mm cover; the outer band split per cover into `regions_l` (breast, shoulder, back, rib_cover) by the same
  angle rules as the holds, plus the back's start at the fitted shoulder blade's lowest point (1232.97 mm); the figure shows the 7 mm wall.
  The skin layer is the remainder, so the four sum exactly to the band.
- `bodyplan/zones.yaml`: reads `cage_cover.json` with `cover: 7, frame_mm: 0`; zones inside-cage, shoulder, breast (`banded: false`),
  back, rib-cover, each with a `use`. Schema `zones/1` gains `use` and `banded` (optional; old files unchanged).
- Tenant zones: breast padding to breast; pitch units and their fall sweep to shoulder; catch-rig hardpoint to back; the chest and back fall
  strokes now carry no zone (they were outside-cage; the breast zone cannot also hold the 0.6 l chest stroke: 1.4 l in 0.84 l).
- `bodyplan/allowances.yaml` (Joe's choices): frame 1.76 to **1.06 l** (cage_cover.json cover 7, t0; mass kept at 2.5 kg); lower ribs 0.11 to
  **0.04 l**, 0.15 to 0.05 kg (bone size).
- `CONVENTIONS.md`: the zone terms name `use` and `banded`; the `data/skeleton/` row names the regions.

## Choices I made

- **Region rules are the hold rules** of memo 109 (breast y 1180 to 1300 mm at 10 to 80 deg; shoulder above the axilla at 45 to 135 deg)
  plus back beyond 135 deg from the shoulder blade's lowest point up. Not tuned. The shoulder region is everything above the armpit at the
  side, out to the shoulder cut (192.77 mm from the midline), which is what the envelope gives the thorax.
- **Frame mass kept at 2.5 kg** although the volume fell 40 %: mass does not gate, and printed ribs have no mass estimate yet.

## My mistakes

- None new that changed a number. I first read your "decision 4" as my decision 4; it was my decision 3 (the cover), and the falls question
  is the one you queued.

## Process

- Tests: `fy test` before af9f9af ran all 210 files (the container restart lost the records): 3706 passed, 17 failed (the 17 known cloud reds in 12 files), 72 skipped, 2 xfailed, 3022.6 s. `fy state` after it reused 174 files and ran 36; the same 17 reds.

## Questions for Joe

1. Decisions 1 and 2 above, then falls.
2. Should Harmonia's next segments (the expansion thread, memo 110) use zones the same way, for example the pelvis inside and outside the
   hip bones?
