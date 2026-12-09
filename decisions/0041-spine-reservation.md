---
id: adr-0041
status: proposed
date: 2026-12-09
links: [adr-0007, adr-0025, adr-0040, adr-0047, adr-0005]
---
## Context

v2 aims at an actuated spine. `data/envelope/reservations.yaml` reserves three AKH70-size modules for it in v1's trunk: diameter 90 mm, length 81.5 mm, 1.4 kg each, 5 mm clearance, 1,555,442 mm3 in all. The roadmap node `rm.v1-spine-reservation-decided` asks which body holds them, where, and the density the rest of that body must then carry, with a deferral trigger: if no body holds them with a density the rest can carry, fall back to a simpler v2 spine and say so here. The reservation blocks the pelvis and torso structures, the harness and the battery.

`fy envelope reserve` had searched vertical modules at one height (memo 39): pelvis at 17.0 mm of skin margin with the rest at 1.717 kg/l, thorax at 13.5 mm and 1.052 kg/l, abdomen none. Both placements are on main under `data/envelope/reserved/`.

The work behind this record is the research goal `dg-003-trunk` (`experiments/dg-003-trunk/report.md`, claims in `package/claims.md`, memo 103). It scored placements with the envelope's own oracle (`tools/envelope/oracle.clearance_union`, the committed caches `envelope-cache-d06247595f10`), free module axes, and three gates: 5 mm from the skin (adr-0007 D4), 5 mm between modules, and 5 mm from the shoulder's axial channel (adr-0025 D8(a): the joint ball, R_B 28.55 mm, swept 60 mm medially along the clavicle member from the shoulder centre of `data/shoulder/room.json`). Its harness reproduces main's inner volumes, corridor and both placements' margins (17.92 and 14.24 mm by the exact oracle). A referee (Athena, three rounds) reran every script and got byte-identical placement files; every claim this record uses was upheld.

**Frame.** Positions below are in the frame of the envelope's trunk caches: x forward from the mesh hip line, y left, z up from the zero-pose CJC plane, mm. Thorax 0 to -330.0, abdomen to -457.6, pelvis to -555.7. The CAD workbench frame (memo 100) is this plus (hjc_x, 0, cjc_z) = (56.937, 0, 1429.840) at main's snapshot. adr-0047 leaves the hip line where it is in the mesh, so a skin-fixed point keeps these coordinates and its workbench x is `hjc_x + constant`.

**What was found.**

| arrangement | skin margin | shoulder channel | rest density | column LSJ to CJC | lumbar spine line clear |
|---|---|---|---|---|---|
| main, thorax (vertical) | 14.2 mm | **-0.2 mm** | thorax 1.04 kg/l | 10 mm | 147 mm |
| main, pelvis (vertical) | 17.9 mm | 373 mm | pelvis 1.70 | 70 mm | 21.0 mm |
| **t3**: three in the thorax, axes lateral | **48.0 mm** | 28.9 mm | thorax 1.04 | 0 mm | 51.9 mm |
| tp: thorax pair + pelvis midline, axes lateral | 28.3 mm | 6.2 mm | thorax 1.10, pelvis 1.83 | 54 mm | 32.4 mm |
| m2p: midline stack, two thorax + one pelvis | 45.8 mm | 72.0 mm | thorax 1.10, pelvis 1.83 | 0 mm | 28.5 mm |
| p3: three in the pelvis, pair behind the hips | 17.9 mm | 375 mm | pelvis 1.70 | 30 mm | 28.7 mm |
| t3t: three in the thorax around a 24 mm tube | 13.7 mm | 9.7 mm | thorax 1.04 | 27 mm | 12.0 mm |

With no modules the bodies are at 1.18 (thorax), 0.66 (abdomen) and 1.85 kg/l (pelvis). "Lumbar spine line" is the sculpt-stance LJC to TJC of adr-0040. Main's thorax placement fails the shoulder gate: module 2 is 0.2 mm inside the channel and module 3 0.4 mm outside it, where 5 mm is asked. The abdomen holds one module at most by mass (two weigh 2.8 kg against its 2.665 kg) and that one lies on the lumbar spine line. A pair coaxial with the lumbosacral lateral axis passes 12.5 mm through the skin (0.2 mm with adr-0047's hip position). The hip research goal reports that main's pelvis pair sits directly above each hip joint centre, where hip hardware wants to be. It also reports (2026-12-09, after this goal's hand-over) that every arrangement here with a module in the pelvis collides with its recommended hip layout, by 5.0 to 11.5 mm, and that the arrangement with none is the one it needs.

## Decision

Proposed; Joe to accept, amend or decline each point.

**D1. The thorax holds all three modules.** The deferral trigger is not met: the rest of the thorax carries 1.043 kg/l (12.895 kg in 12.36 l), less than its 1.181 kg/l with nothing reserved.

**D2. They lie with their axes lateral (along y), at these nominal centres:** one on the midline at (28.44, 0, -227.5) and a mirrored pair at (3.94, ±43.57, -134.0). Workbench: (hjc_x + 28.44, 0, cjc_z - 227.5) and (hjc_x + 3.94, ±43.57, cjc_z - 134.0). Least distance to the skin 48.0 mm, between modules 5.6 mm, to the shoulder channel 28.9 mm; the clavicle member keeps its 13.36 mm radius. Joe may move them when he places them in CAD: a moved placement stands if it passes the same three gates, and it replaces these numbers by an amendment.

**D3. The pelvis and the abdomen hold none.** The pelvis stays at 1.852 kg/l and its volume above the hip joints stays free for the hip.

**D4. Main's thorax placement is withdrawn** because it violates adr-0025 D8(a). Main's pelvis placement is not adopted.

**D5. What this arrangement gives up is the straight column to the neck** (0 mm, against 10 mm for main's thorax placement), and its midline module lies across the thorax part of the sculpt-stance spine line. v1's thorax is rigid from the TJC to the CJC, so nothing has to move there; structure and harness between the waist and the neck route around the modules. If Joe wants a straight corridor kept, the alternative is **tp**: a pair at (11.44, ±74.07, -136.5) and one on the pelvis midline at (19.94, 0, -509.0), axes lateral, modules 28 mm clear of the whole spine line, at the cost of 19.6 mm of margin, a module in the pelvis (1.83 kg/l) and 6.2 mm to the shoulder channel. The hip research goal (dg-001, proposed record 0010) reports that tp's pelvis module does not fit beside its recommended hip layout: that layout fits with 4.1 mm to spare when the pelvis is empty and is 5.3 mm short beside the module (its claims C19 to C22, first-stage search values good to a few mm, not checked here). So tp and that hip layout exclude each other as they stand.

## Consequences

- `data/envelope/reserved/thorax.yaml` no longer describes the reservation and `fy envelope reserve` cannot write D2 (it searches vertical modules at one height). A builder brief authors the D2 poses in the registry, or extends the tool to take a pose per module, and removes or marks the pelvis file. Until then every "modules on" result on main is of the withdrawn placement.
- The shoulder results that depend on the thorax modules are rerun on the new registry: shoulder packaging (its r_c pin has been red since memo 96c pending this placement), `fy drive map jnt.shoulder`, then the roll preload question (280 N against the map's 288.5 N).
- `rm.v1-torso-structure`, the harness and the battery plan around three 90 x 81.5 mm cylinders lying across the chest between z = -89 and -273 mm below the CJC plane, and get the whole abdomen and pelvis back.
- adr-0047: nothing in D2 moves in the skin. Workbench x follows `hjc_x`. The clearance from the modules to the lumbar spine line goes from 51.9 to 51.5 mm on the predicted line.
- The centre of mass of the thorax moves (-1.7, 0.1, +1.4) mm at first order with the modules at D2, against (-3.7, 0.3, +9.3) for main's placement.
- Hand-over for CAD: `experiments/dg-003-trunk/package/HANDOVER.md` and `package/data/handover/` (parameter rows `sp_t3_m<n>_x/_y/_z`, keep-outs, sections). Nothing there has been opened in Fusion; the first import is its test.
- For `rm.v1-pelvis-structure`, from the hip goal: its recommended layout lays two actuator cans flat across the pelvis between 46 and 90 mm above the hip line, so the load path from the lumbosacral joint to the hips passes in front of, behind or above them. Reported there, not checked here.
- Open, not decided here: whether trunk parts are placed by translating the zero-pose frames (adr-0007 D9, what the envelope tools and the workbench do) or in the frames posed by the sculpt stance (adr-0040 D5). The two differ by 22 / 59 / 81 mm in x at the LJC / TJC / CJC. D2 is stated against the skin, which both agree on.
- Open, not decided here: the three modules are the v2 spine's. Whether v1's lumbosacral drive may use any of that volume is `rm.v1-lsj-concept`'s question (adr-0005 says the flexion hinge alone may need more than one such unit).

## Rejected options, and why each one died

**Keep main's thorax placement.** 0.2 mm inside the shoulder's axial channel; 14.2 mm of margin where 48.0 mm is available.

**The pelvis (main's placement, or p3 with the pair behind the hips).** The rest of the pelvis must carry 1.70 kg/l in a body already at 1.85, margin 17.9 mm, and the hip wants the volume. The research goal's 1.5 kg/l bar [design] fails the pelvis with or without modules, so the bar itself decides nothing; the comparison with the thorax does.

**A split with one module in the pelvis (tp, m2p).** Kept as D5's alternative for the corridor. As the default it costs margin and pelvis density for a column v1 does not need.

**Three in the thorax around a spine tube (t3t).** A 24 mm tube leaves 13.7 mm of margin, no better than today; a 56 mm tube leaves no arrangement at all, and the skin itself comes within 11.4 mm of the spine line near the neck.

**The abdomen.** One module at most by mass, on the lumbar spine line, in the zone that bends.

**Modules coaxial with the lumbosacral joint.** Through the skin by 12.5 mm.

**Fall back to a simpler v2 spine.** The trigger is not met (D1).
