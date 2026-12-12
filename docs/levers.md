# Levers

The constraints that could be relaxed when Freyja's parts do not fit. Each lever records the setting it has now, what relaxing it would buy,
what we would give up, and who decides. Joe sets the rank. Until a lever is ranked, nobody pulls it.

Why this file exists (Joe, 2026-12-11): the body is heavily constrained, perhaps over-constrained, and no lever that gives up something
important should be pulled before the whole picture is laid out. When a fit fails after several attempts, read this list to see which
constraints could be relaxed and at what price. It is also the living record of what v1 gives up (Joe, 2026-12-10): when a lever is pulled,
its row says so, with the date and the memo.

How to use it:

- Add a lever when you find one. Give the number it moves (litres, chest points, kilograms) and name the source: a memo, a record or a
  file. "Chest points" are percentage points of the thorax fill of Harmonia's leading plan (`bodyplan/STATUS.md`). They read against
  the 75 % (clear) and 85 % (tight) lines.
- Never pull a lever from this file. Joe pulls it. Then the row moves to "Pulled", with what was given up.
- Numbers go stale. Each row names the memo its number came from. Re-measure before you lean on it.

State at memo 109c: the leading plan's chest is at 66.6 % (clear). The best plan with the real shoulder was at 83.6 % (memo 110, before the
cage zones).

## Open levers

Rank: Joe's order, where 1 is pulled first. "–" means not ranked yet.

| Rank | Lever | Now | What relaxing it buys | What it costs | Source |
|---|---|---|---|---|---|
| – | Back fall stroke | 0.6 l reserved in the chest | 0.6 l, about 4.2 chest points | No measurement yet shows where a backward fall lands first. The buttock zone in the pelvis may take it, and the back zone holds only 0.28 l. | adr-0044; memo 109b |
| – | Fall energy credit | Every zone sized for 540 J: all the energy of falling from standing, no credit for knees, hands or bracing | A lower design energy shrinks every stroke in proportion. Freyja's own effective mass at the contact is the route the rules already allow (fall inputs brief, T2, held). | For a chest-first rigid fall, effective mass likely gives little: a rigid topple puts close to all 540 J into the chest. Crediting behaviour (bracing, crouching) needs a superseding record and a v2 controller. | adr-0037 D1(b), D1(c), D2(e) |
| – | Fall force cap | No cap set for the chest; the series is 10, 20 or 40 kN | A higher cap needs less stroke: 113, 57 or 29 mm for 540 J | Higher force through the ribs, the sternum, the spine mounts and every part in the cage. See the next row. | adr-0037 D2 |
| – | Ribcage strength vs rib size | Ribs at bone size, printed for v1, CFRP for v2 (Joe, 2026-12-11) | Bone size frees 1.07 l against ribs 3 mm thicker (inside 9.43 l against 8.36 l at the 7 mm cover), about 7.4 chest points | First-order estimate (memo 109b reply, not a design): a bone-sized solid CFRP rib section, about 8 mm deep by 13 mm high, loaded as a ring, sees about 2300 MPa at 40 kN shared by 5 rings, about 1150 MPa at 20 kN and about 570 MPa at 10 kN. Usable CFRP strength with the 1.5 factor is roughly 600 to 1000 MPa. Deeper ribs, more rings sharing the load, a sternal plate or a front-to-back strut each lower it. A sternum-to-spine strut takes the load end-on: a CFRP tube 30 mm across, 2 mm wall, 150 mm long sees about 230 MPa at 40 kN and buckles near 500 kN, in about 0.1 l through the middle of the cage (best as the compute or spine keel). Then the open question moves: 40 kN stops the upper body at roughly 60 to 100 g, which every part (compute, cells, spine gearboxes, about 10 kN or more of shear from the pelvis and abdomen) must survive or be routed around. Needs FEA on the fitted cage and drop tests on moulded ribs before anyone relies on it. | memo 109b; `data/skeleton/cage_cover.json` |
| – | Skin cover over the ribs | 7 mm (Joe, 2026-12-11) | 5 mm gives +0.20 l inside (9.63 l against 9.43 l), about 1.4 chest points | Ribs show more under the skin. Less skin to absorb impacts. | `data/skeleton/cage_cover.json` |
| – | Where the shoulder roll units go | Not placed (0.89 l, no zone) | The shoulder zone, 2.52 l, holds the pitch units and their sweep at 41.5 %. Adding the roll units puts it at 76.8 %. | Room in the shoulder zone for anything else. | memo 109b |
| – | Where the neck units go | Not placed (0.99 l, no zone) | Inside the cage at 44.3 % has the room | Room inside the cage | memo 109b |
| – | Real shoulder or placeholder | Memo 86's real shoulder (AK10-9 pitch plus AKE90-8 roll, Bowden-driven from the chest) | The adr-0025 placeholder costs the chest 13.4 points against 21.3 for the real one | The real shoulder is the one with sourced parts | memo 110 |
| – | Spine fully functional in v1 | Joe's intent: the full spine built in v1, locked during gait. The spine modules take 2.16 l in the chest. | Rigid thoracic and cervical spine in v1 (what the roadmap and record 0041 D5 say now) frees most of that | Spine behaviour in v1. The conflict between Joe's intent and 0041 D5 is still open. | body plans memo 107; record 0041 |
| – | Compute form | Thor on a carrier board (0.73 l) | – | The dev kit instead costs about 5 chest points (the second plan, 76.0 %, is tight) | `bodyplan/STATUS.md` |
| – | Battery size and place | In the abdomen | A smaller pack (2P instead of 3P or 4P) frees abdomen room | Run time | body plans memo 107 |
| – | Mass budget | 65 kg target, checked loosely | Moving mass between segments is the first lever; it is cheap while the whole-body centre of mass shifts little | Load and actuator demand rise with mass | Joe, 2026-12-10 |
| – | v1 performance specs | Arm speed, gait speed, actuator demand as specified | Smaller actuators, fewer units | What v1 can do. Joe wants each step recorded here, so it can't become an uncontrolled slide. | Joe, 2026-12-10 |
| – | Where the thoracic joint sits on the spine | The model's TJC (Dumas 2015's abdomen, 121 mm x k) sits at the fitted T12/L1, so the lumbar column from the LJC is 133 mm: the vertebrae are squashed to about 75 % of their height | An anatomical lumbar column (178 mm for this pelvis; women 179 ± 13 mm, Hay 2015) gives the lumbar zone about 45 mm more height for the waist joints and the spine mechanism | The thorax gets about 45 mm shorter between its joints: chest room, the ribcage fit of memo 108 and the cage zones move with it, and the trunk joints of record 0040 change | memo 112 |
| – | The body's outer form | A hard constraint (README) | Everything | The look and proportions. Last resort, Joe only. | README |

## Pulled

| Date | Lever | Setting chosen | What was given up | Source |
|---|---|---|---|---|
| 2026-12-11 | Rib size | Bone size, printed for v1, CFRP later | Fall strength in v1 (ribs carry no designed fall load until the CFRP swap) | memo 109b |
| 2026-12-12 | Chest fall stroke lives in the breasts | The breast padding is the chest's stroke home; the separate 0.6 l leaves the chest (about 4.2 points); the 0.4 kg mass claim stays | Breast padding is now load-bearing protection, not only shape. It works only at a high cap (about 39 mm usable against 29 mm at 40 kN, 57 mm at 20 kN), so the ribs, sternum, strut and every part in the chest must carry that cap in v2. A fall onto the sternum that misses the breasts is not covered. The cap itself is not set (adr-0044 D2). | memo 109c |
| 2026-12-11 | Skin over the ribs | 7 mm, the ribs as the shell | Thickness of soft tissue over the ribs (human: about 7 to 20 mm by region) | memo 109b |
