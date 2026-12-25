# dg-013-spine-construction: proposal (P1)

Goal ticket: `docs/briefs/daedalus/dg-013-spine-construction.md` (sha256 8b64c0fc7ea5). Memo 144. Branch
`claude/project-thread-zmmssi` (the project thread's branch; the harness allows no other, so `exp/daedalus-*` is not used). Daedalus on
Fable, Athena on Sonnet.

## What P1 read

Round 3's spec sections 5, 7, 17 and 18, `detail.json`, `detail_route.py` and `detail_geom.py` (how the 17.9 mm was measured), the CAD
thread log (13 findings), memo 137's summary (drive, unreviewed), memo 143's shelf page (context only), record 0049, and the committed
3D spine model (`data/skeleton/spine_model.json`, `spine_skin.json`). The bone meshes were regenerated from BodyParts3D; all four
sha256 prefixes match the committed fit records (5c7ab4dc7df0, 4bdb437b0b77, b5572660f204, f9aa755e34b4).

## The scorer (ticket: "Daedalus proposes one in P1")

One script, `package/scripts/score.py`, on one shared library, `conlib.py`. A layout is a table: per level T9/10 to L5/S1 and per
tendon, the tube centre [ap, ml] on the disc plane, the boss radius (metal or print outside the cable), the cable, and the mouth part.
For every level and every boss it reports, and for every level it passes or fails:

| # | Measure | How | Bar |
|---|---|---|---|
| S1 | Reach outside the bone | largest 3D distance from the bone surface (T8 to sacrum) over the boss surface, top mouth to bottom mouth, round 3's `grown_protrusion` measure on a 0.5 mm distance field; also as a share of that vertebra's body depth and width | 10.0 mm (memo 115's allowance, ticket) |
| S2 | Gap to the skin | nearest skin distance from every boss, bush and bare cable span, upright and with every level on its V1 stop: forward, back, side each way, forward+side, back+side, twist each way. Skin posed by the committed skin weights (`spine_skin.json`, linear blend). | 5.0 mm (adr-0007's shell t; the envelope is the skin less 5 mm) |
| S3 | Canal | distance from the bush (metal) to the canal void in both endplate sections | 1.0 mm (round 3) |
| S4 | Stiffness kept | per level and axis, sum of EA r^2 over the cables against round 3's layout | reported per level (ticket asks for the trade, not a bar) |
| S5 | Loads carried | round 3's own column solver (`springlib`, vendored) rerun on the layout's levers: least cable factor at x1.12 over the holds and full-range poses | 4.0 (round 3's bar, C6) |
| S6 | Cable bend and life | per mouth: flare length for the cable's bend radius against the room; kink; a relative life index (D/d) | flare fits; 25 d unless a sourced rule says less |
| S7 | Vertebra load path | free body of each vertebra at the worst hold and stop case: moment and shear that the print, the plate joint and the fasteners must pass, against their capacity | factor 1.5 on the factored loads of record 0049 |
| S8 | Make and service | counted: custom parts and set-ups added, DMC2 or print, whether a cable can be restrung without opening a vertebra | reported, no bar |

A layout is **promising** when S1, S2, S3, S5, S6 and S7 pass at all ten vertebrae. The gate words are the ticket's.

## Back-of-envelope before any run

Boss radius today: 8 mm bush / 2 + 1.5 mm print = 5.5 mm. Worst reach 17.9 mm (front, L2), so the front bosses are 7.9 mm over.

| Lever | Largest gain at the front of L2 | Enough alone? |
|---|---|---|
| No printed wall outside the bush (metal boss, r 4.0) | 1.5 mm | no |
| 3 mm cable, 6 mm bush, metal (r 3.0) | 2.5 mm | no |
| Bare cable between two plate ears (r 2.0 at mid height) | 3.5 mm at mid height only | no |
| Tube moved in 7.9 mm | 7.9 mm, front lever 25.0 to 17.1 mm, stiffness x0.47 if the back follows at 0.57 | yes, at a 53 % stiffness cost |

No single lever closes the front. A combination per level is needed, so the search is over combinations, level by level.

## Approaches

| id | Idea | Expected scorer behaviour | Kill criterion | Cost |
|---|---|---|---|---|
| A0 | Baseline: round 3's layout re-measured by this scorer | reproduces 17.9 mm, -1.17 mm, 8 of 9 pad overlaps within 0.5 mm | a mismatch over 1 mm stops the run until explained | 30 min |
| A1 | Slim boss: metal mouth, no print outside (r 4.0), same cable, same levers | S1 gains 1.5 mm everywhere; fails front and side | n/a (a component of the others) | with A0 |
| A2 | Thinner cable, more of them (3 mm 7x19, doubled) | S1 gains 2.5 mm; S5 needs a sourced breaking load; S6 flares 25 % shorter | cable factor under 4.0 with the doubled count | 30 min |
| A3 | Tubes moved in until S1 passes, ratio 0.57 kept, per level | passes S1 by construction; S4 drops to about 0.45 to 0.8 per level; S5 may fail | reported per level whatever it gives (this is the trade the ticket asks for) | 40 min |
| A4 | Free front-to-back ratio per level (the front comes in, the back stays) | keeps more stiffness in extension holds; changes the pulley step | n/a | with A3 |
| A5 | Back bosses moved sideways into the lamina and facet mass | S1 and S3 pass at the back; pads freed | no ml position with reach under 10 and canal over 1 mm | 30 min |
| A6 | Side tubes: in to the body wall, or metal ears | S1 passes; side stiffness cost | side cable factor under 4.0 (it is the least today, 4.63) | with A3 |
| A7 | Two zones: its own layout for T9 to T12 and for L1 to S1 | lets the small upper levels keep less lever, since their ranges and moments are smaller | n/a | with A3 |
| A8 | Plate ears: the bushes sit in ears of the aluminium end plates, bare lined cable between them | S1 at mid height drops to the cable; S7 improves (no print in the tendon path); mouth creep item closes | ear stress over 160 MPa, or the ear cannot reach the back cables past the canal | 45 min |
| A9 | Load path of the vertebra (problem 6): free body, then joint options (through bolts, one-piece spool, ears) | a number for the moment the stack must really pass, against 23 and 50 N m | n/a | 45 min |
| A10 | Mouths and pads on the chosen layout (problem 5) | flares and pad overlaps recomputed | n/a | 30 min |
| A11 | Drive side (problem 7): what the chosen boss layout does to memo 137's side angle, bearing load and cable life | a table, no redesign | n/a | 20 min |

## Pruned in P1, with the number

- **Front cables buried inside the body wall** (tube centre 5.5 mm inside the rim): front lever about 15 - 5.5 - 1.5 = 8 to 11 mm
  against 19 to 28 mm, stiffness about 0.2 of today's. Kept only as the end of A3's sweep, not as its own approach.
- **Side tubes moved back to the pedicle root**: off the bend axis by about 17 mm, so both side cables change length in a forward
  bend and the one side pulley cannot feed them. Excluded as a drive change (out of scope).
- **One mid-line front cable**: the body front is furthest forward on the mid-line, so reach gets worse, and the pair's redundancy goes.
- **A larger allowance**: not an approach; it is the ticket's Disproven output and is reported level by level if nothing passes.
- **New column concept, springs, twist joint, motors**: out of scope by the ticket.

## Joe

J1 answered by Daedalus under Joe's standing rule of 2026-12-09 (no card mid-run; the ticket repeats it). Decision: approve A0 to A11
as listed, in this order: A0, then A1/A2/A3/A4/A6/A7 as one level-by-level search, A5, A8, A9, A10, A11. Reason: no approach is
expensive, the first six share one search, and the ticket names each of them in "What to try". Nothing was pruned that the ticket
names.
