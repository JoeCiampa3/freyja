# L4/5 pivot rig CAD: findings and design choices (thread "Model the single pivot rig in CAD", 2026-12-20)

Running log for the next memo (133c) and the spine round that follows. Joe models; Claude guides.

## Findings (problems with the round 3 column design, not just the rig)
1. Tendon bosses stand up to ~18 mm outside the bone (logged G4 fail); back bosses may sit too close to the skin. Lever is set per level, so routing inside the bone cuts stiffness as lever squared.
2. Back mouths at L4/5 kink 13.4 / 13.8 deg with no room for the 50 mm (25 d) bend radius (logged G5 fail).
3. Mouth bushes load PETG at 2.41 MPa standing against a 2.56 MPa creep criterion (94 %); criterion is a design guess (no compressive creep data for printed PETG).
4. Tube-to-plate joint was never specified. Chosen here: Ø16 x 1 mm counterbore; tube bears on a 1 mm ledge (~47 mm2, 62 MPa standing, 78 at 3695 N, 113 at peak + 1.6 kN vs 160 allowable).
5. Plate-tube-plate stack alone lifts off at ~23 N m (3330 N squeeze x ~7 mm ledge radius), next to phase A's 13.6-20 N m friction moment. With 4 x M3 clamping, opening ~50 N m: far below the column's lumbar design moments (121-214 N m, record 0049). The vertebra's internal moment path (tendon bosses -> PETG -> plates -> pivot) has never been checked. Column-level open item.
6. Bolt room: the L4 plate (~36 x 48 mm) fits M3 only at (x +/-6, z +/-15) with ~3 mm wall; smaller thoracic/upper-lumbar vertebrae will be worse. 5 mm plates leave no room for countersinks, washers or low heads on the pivot faces.
7. Memo 133's cup geometry tilted the whole cup 5.39 deg with the bore on the bench axis: back wall 2.40 mm, front 3.70 (prediction said 3.00), and a tilted bottom that floats 0.6 mm / digs 1.9 mm into the plate.
8. Centre tie clears the bores by only 0.19 mm over the range; rope contact would add friction to the A1 measurement. Radius the bore mouths; check for rub marks.
10. Bolt heads: in the real column every plate is a pivot plate, so clamp-screw heads or tips land on a joint face; on the rig both heads go on the outer (non-joint) plates. Real-column plate fastening is open.
11. Centre tie is a negative spring: when L4 tilts, the taut rope runs from the tilted top anchor to the fixed lower guide, off the pivot centre by ~(a b/(a+b)) sin(theta) (a ~30 mm top anchor above the pivot, b ~36 mm lower guide below) = ~16 mm x sin(theta), so T x d ~0.95 N m/deg at 3330 N, pushing further into the bend (9.5 N m at 10 deg vs A1 expected friction 11-16.2 N m). It is conservative: it shifts the A1 loop's centreline but not its width, so friction = half the up/down gap is unaffected; log angle and tension on every A1 point and subtract. Near the forward stop the joint may run to the stop on its own.
12. Rope geometry: with the lower anchor ~200 mm down (cell), the rope hits the bottom of the dome bore at ~7-10 deg. Fix: guide bush (~5.5 mm, radiused) in the base plate just under L5, cell below as planned.
13. Top anchor needs about +/-12 deg swivel (3 deg leveling washers bind). Chosen: PTFE-lined spherical plain bearing pressed in the lever bar (McMaster 2995K31/K32). Its liner friction (~mu 0.05-0.1 x 3330 N x ball radius, ~1-2 N m) is non-conservative and DOES add to the A1 loop width; report it as an uncertainty.
9. Mesh-section sketch of the dished endplate at the plate face is empty (plane in the disc space); plate outlines drawn by hand ~1 mm inside the body.

## Design choices made in this thread [design, CAD thread]
- Cup: flat bottom on the cup plate (y -12.7468), only the rim plane tilted 5.39 deg forward; 3.00 mm wall at the bore edge all round; lip ~1.6 mm, ~1.8 mm below the pivot centre.
- Cup plate: 2 mm Al collar around the cup (ID = seat_od 27, top at y -5, 2 mm below the lowest lip point); slip fit (pocket 27 +0.02/+0.05, cup 27 -0.02/0); no glue.
- Bench outer plates parallel to the pivot plates (L4 top at y 17.25, L5 bottom at y -26.45), not the L3/4 and L5/S1 tilts; L5 adapter loses its 11.9 deg wedge; tubes square-cut, 10.0 and 10.7 mm (incl. two 1 mm sockets).
- Phase A first (Joe, card 2026-12-20): printed spacer pucks (plate outline, 0.3 mm shorter than the tube so the squeeze stays in metal and PETG creep cannot enter the A2 creep reading); plates clamped by M3 screws from the outer plates into through-tapped pivot plates, screw tips stopping short of the pivot faces.
- L4 clamp screws at (x +/-6, z +/-15), tapped through the dome plate; L5 at x -12 (back) and +6.5 (front), z symmetric, tapped through the cup plate outside the collar; heads with washers in 1 mm counterbores on the outer plates.
- Plates symmetric about the midplane (Joe's preference); 0.5 mm chamfers everywhere except the tube ledges.
- User params added: tube_l4 8.0032, tube_l5 8.7032, r_rim 11.8677.

- U bridge: a single 12 mm plate cannot take the vertical Ø13 hole for the M12 rod. Changed to twin cheeks (two 12 mm U plates, ~35 mm gap so the 25.4 mm cell hangs between them) + a 70x40x12 bearing block under both bottom bars (block bending ~35 N m, ~36 MPa in 6061). The cell hangs free; it never rests on the bar.
- Tie simplification proposed 2026-12-21: S-cell + clevis + thimble/clips stack ~190-250 mm under the base plate (U inside height 140). Proposed: swageless (screw-on) wire-rope terminals with threaded studs at both ends (no swager, no thimble/clips) + a through-hole (donut / load washer) cell under the bridge block in the nut stack, replacing the hanging S-cell. Tie geometry (guide bush under L5) and negative spring unchanged. Check: terminal thread size (M6-M8 typical for 5 mm rope), stud length >= ~80 mm or coupler, donut ID >= stud.
