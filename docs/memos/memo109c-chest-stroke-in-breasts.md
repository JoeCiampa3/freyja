STATE: base ad6be19bfec0 | brief architecture sha256:892d421ea68b, ariadne sha256:80f142218342 | snapshot sha256:933100a9c2a0 | tests 3706/3795 | dirty yes (this memo and docs/STATE.md)

# Memo 109c: the breasts are the chest's fall stroke

Follows memo 109b on the same branch. Joe's card of 2026-12-12, "Yes, breasts are the chest stroke": the breast padding is the chest's
stroke home, and the separate 0.6 l chest stroke leaves the thorax budget. The back stroke stays.

## Decision summary

- **What it means for Freyja.** The chest frees 0.6 l. The leading plan's chest goes from 70.8 % to **66.6 %**, and a second plan (the
  Thor dev kit instead of the carrier board) is now clear too, at 71.8 %. The board: **2 clear, 6 tight, 4 over** (it was 1, 6, 5).
- **Why it can work.** A forward fall from standing is sized at 540 J (adr-0037 D1(b)). The breasts are 40 to 58 mm deep over the ribs at
  their fullest and stand 25 to 38 mm proud of the skin over the sternum between 1217 and 1277 mm, so on a flat floor they land first. At about
  75 % usable depth they give about 39 mm. A 40 kN cap needs 29 mm (s_res), so 540 J fits; a 20 kN cap needs 57 mm, which does not.
- **What it commits.** Only where the stroke lives. The cap is not set: adr-0044 D2 leaves it to the record that designs the torso
  structure. The 0.4 kg mass claim (adr-0044 D6, the 40 kN element) stays, now zoned in the breasts.
- **What it costs (in `docs/levers.md`, Pulled).** Only a high cap works, so in v2 the ribs, the sternum and everything in the chest
  must survive it. First-order: bone-sized CFRP rib rings in bending are about 1.5 to 3 times over at 20 to 40 kN. A sternum-to-spine strut
  (CFRP tube 30 by 2 mm, 150 mm) carries 40 kN at about 230 MPa and buckles near 500 kN. Then the open question is the 60 to 100 g on the
  upper body. A fall onto the sternum that misses the breasts is not covered.
- **Decisions for Joe:** none new. The back stroke (0.6 l) stays until someone shows where a backward fall lands first.
- **What would change this:** a breast padding design whose usable stroke is under 29 mm, or a structure record that cannot carry
  40 kN, would put the 0.6 l back or force a lower cap with more stroke (sternal give).

## Changes

- `bodyplan/allowances.yaml`: `chest-fall-zone` volume 0.6 to **0.0 l**, mass 0.4 kg kept, zone `breast`, source naming this memo.
- `tests/test_bodyplan_seed.py`: every thorax fill moves a further 0.6 / 14.4257 = 4.1592 points (row 1: 70.804 to 66.645, checked on the
  board); bands, counts and order updated; the leader's breast zone holds the stroke at 0 l, and unzoned drops from 3.0778 to 2.4778 l.
  Written first and seen failing (3 failed, 8 passed), then the data change.
- `bodyplan/derived/level0.json`, `bodyplan/STATUS.md`: rebuilt (`fy bodyplan build`).
- `docs/levers.md`: the lever moved to Pulled, with what it gives up. The rib strength row now includes the strut and the 60 to 100 g point.
- No decision record changed. adr-0044's chest zone still has no cap. The owning node, rm.v1-torso-structure, must cite this choice when it
  sets the cap.

## Numbers

Leader `bp.14fc71adb020`: thorax 66.645 %, abdomen 60.752 %, pelvis 65.686 %, clear. Zones: inside 44.327 %, shoulder 41.475 %, breast
95.091 % (0.8 l padding, stroke 0 l; filled solid, clear to 100 %), back 17.979 %, rib cover 0 %. Unzoned 2.4778 l: neck units 0.9892,
roll units 0.8886, back stroke 0.6.

## Tests

`fy test` before ad6be19 ran 41 files and reused 169 (3062 tests): 715 passed, 17 failed (the 17 known cloud reds in 12 files), 3 skipped, 249.3 s. `fy state` after it reused 174 files and ran 36; tests 3706/3795, the same 17 reds.
