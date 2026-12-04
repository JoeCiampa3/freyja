---
id: adr-0024
status: accepted
date: 2026-12-03
links: [adr-0006, adr-0019, adr-0021]
---
## Context

This record closes rm.v1-provisional-design-rules. It sets the rules every v1 design is drawn to before the DMC2 is qualified: nominal tolerances, bore and fit conventions, location and thread conventions, design-for-the-mill limits, and which features wait for measured capability. It gates design only. rm.v1-design-rules (adr-0023) later confirms or amends each rule against the qualified mill, without superseding this record, and before anything is cut. It is part-agnostic.

Settled in chat with Joe on 2026-12-03. State of play:
- The DMC2 has not cut anything except its own bed facing, which left a height error of several thousandths of an inch along X (rm.v1-dmc2-qualified is open).
- Travel is 12 in X, 7 in Y and 5.5 in Z, with 6.25 in from table to spindle.
- The vise has a 4 in opening and jaws about 2.9 in wide.
- Tooling on hand:
  - 3-flute carbide end mills for aluminium, 1 to 6 mm;
  - 4-flute coated carbide for steel, the same sizes;
  - 4 mm ball mills;
  - a 4 mm chamfer mill;
  - a 10 mm insert mill;
  - 3 mm and 5 mm reamers.
- Threads are hand-tapped today. Joe intends to move to thread milling.
- Metrology on hand is calipers and a 0.0001 in dial indicator. Micrometers and bore gauging are to be bought when a part or the DMC2 protocol needs them, and not before (adr-0021 D2b).
- adr-0021 makes the DMC2 the machining process and 6061-T6 the default alloy, and defers press fits to rm.v1-press-fits.

The rule values live in `data/design_rules/rules.yaml` (D9), so CAD and characterization can inherit them by address. This record holds the reasoning. Where the two disagree, this record governs and the file is corrected in the same commit.

Tags are as in adr-0008: [design], [source: ...], [source needed], [derived].

## Decision

**D1 Standards.** Metric throughout. Fits are ISO 286. Every tolerance not stated on a drawing is ISO 2768-mK [design], which gives ±0.2 mm from 6 to 30 mm and ±0.3 mm from 30 to 120 mm [source: ISO 2768-1, class m].

**D2 Assumed capability until measured** [design, all values]:
- feature position within one setup, ±0.05 mm;
- feature position between setups, ±0.1 mm, unless the drawing shows a datum scheme that carries the relation across setups;
- interpolated bore diameter, ±0.03 mm, with roundness 0.02 mm;
- reamed bores, H7, in the reamer sizes on hand only (D5);
- faced surfaces, flat to 0.05 mm over 100 mm;
- surface finish, Ra 3.2 µm in general and Ra 1.6 µm on seats.

A feature drawn tighter than these is allowed and is tagged under D8.

**D3 Bearing and motor seats.**
- (a) **The default seat** is a clearance fit with an anaerobic retaining compound. The diametral clearance comes from the chosen compound's datasheet [source needed: the compound, chosen with the first seat].
- (b) **Interference and transition fits** wait for rm.v1-design-rules and rm.v1-press-fits (D8).
- (c) **Axial position** is set by shoulders and clamp rings, never by the fit.
- (d) **Preload** of angular-contact pairs is set by bought or ground spacers, never by a machined dimension.
- (e) **Temperature.** Every fit is checked at both ends of a 10 to 40 °C operating range [design]. Aluminium grows about 0.01 mm more than steel across 20 K on a 47 mm seat [derived: 47 mm × (23 − 12) × 10⁻⁶ /K × 20 K].
- (f) **Serviceability.** Any seat that may ever be serviced uses a low-strength retaining grade [design]. Releasing a high-strength grade takes heat near 250 °C [source needed: the compound's datasheet], which would damage a frameless motor's windings and magnets.

**D4 Coaxial bores.** Bores that must share an axis (a bearing pair, a motor and its support) are machined in one setup, from one side where the geometry allows. Coaxial bores across setups are tagged under D8.

**D5 Location at interfaces.**
- (a) Every interface between parts is located by two dowels: one in a round reamed hole and one in a slot or as a diamond pin, so the joint is not overconstrained [design].
- (b) Dowels are bought hardened. Holes are reamed H7. Dowels are 3 mm or 5 mm, the reamers on hand. Another size needs a reamer bought for the record that requires it (adr-0021 D2b).
- (c) A dowel slips into one part and is retained in the other with retaining compound, until press fits are qualified.

**D6 Threads.**
- (a) Metric coarse, M2.5 to M6, drawn by size and class (6H) and not by process. Hand tapping or thread milling may make them. A thread mill is bought when the first design needs a thread it makes better [design].
- (b) A tapped hole in 6061 has at least 2 × D of full-thread engagement [design].
- (c) A thread on an interface's load path, or one taken apart more than occasionally, uses a steel helical insert or becomes a through-bolt with a nut [design]. A high-strength screw (12.9) strips an aluminium thread long before the screw yields.
- (d) Medium-strength threadlocker unless the joint's record says otherwise.
- (e) Preload, separation and bearing checks are hand calculations (adr-0006 D2g).

**D7 Design for the mill.**
- (a) **Machine envelope** [source: Joe, 2026-12-03]:
  - travel 304.8 mm in X, 177.8 mm in Y and 139.7 mm in Z;
  - 158.75 mm from table to spindle;
  - vise opening 101.6 mm, jaw width about 73.7 mm.

  Every setup's stock, workholding and tool stack must fit within these with margin. A part wider than the vise opening needs a fixture or table clamping, named in the part's records.
- (b) **Tools.** The smallest general-purpose tool is 3 mm [design], so internal vertical corners have a radius of at least 1.6 mm. The 1 mm and 2 mm tools cut only local features (small slots, reliefs, engraving) to a depth of at most 2 × D [design], until the cut test (rm.v1-dmc2-cut-test) records parameters for them.
- (c) **Depths and walls** [design]:
  - pocket depth at most 4 × the tool diameter;
  - drilled depth at most 6 × the hole diameter;
  - walls at least 1.5 mm, or 1.0 mm locally where short.
- (d) **No undercuts**, except what a slot, keyseat or chamfer cutter can reach.
- (e) **Setups.** Normally three or fewer. Datum faces A, B and C are cut first, and every critical feature is dimensioned from them.

**D8 Features that wait for the qualified mill.** A design may use any of these:
- interference or transition fits;
- interpolated bores tighter than D2's band;
- coaxial bores across setups;
- positional tolerance tighter than ±0.05 mm;
- any dimension that the shop's metrology cannot measure to a tenth of its tolerance [design].

Each use is tagged in the part's records. rm.v1-design-rules rechecks every tagged feature before the part is cut. The measurement rule applies now: calipers cannot verify D2's bore band. So the first design that relies on a sized bore, or rm.v1-dmc2-metrology, whichever comes first, buys the bore gauging it needs. Nothing is bought ahead of that.

**D9 Where the values live.** `data/design_rules/rules.yaml` (`design-rules/1`), authored. Every value is `{value, unit, source}`, with the source a clause of this record (the form of `data/characterization/inputs/`). A CAD binding or a characterization inherits a rule by address, so an amendment by adr-0023 makes the consuming work stale through the thread's hash mechanism. adr-0023 confirms or amends this file and this record together.

## Consequences

- rm.v1-provisional-design-rules closes on acceptance. With rm.v1-elbow-actuator-selected and rm.v1-upper-arm-requirements, it unblocks rm.v1-upper-arm-connectors.
- The connector record (adr-0020) takes its dowels from D5, its fasteners and inserts from D6, and its seat conventions from D3.
- The DMC2 protocol (adr-0022) tests D2's bands and D7(b)'s tools, so that adr-0023 has a measured number for every rule here.
- CONVENTIONS needs a row for `data/design_rules/` (authored, `design-rules/1`). It goes on the list for Claude Code's next brief, so it doesn't collide with work in progress on the primary machine.
- Open:
  - the retaining compound and its clearance and release temperature (D3a, D3f), chosen with the first seat;
  - the vise's height, for D7(a)'s Z stack;
  - thread-mill and bore-gauge purchases, triggered as D6(a) and D8 state.

## Rejected options, and why each one died

- *Press-fit bearing seats from the start.* They need bores held to a few microns, which the DMC2 has not shown it can cut and the shop cannot measure. A failed press fit scraps the part.
- *Tolerances from the machine's catalogue specification.* The node requires the rules to come from the process plan now and from measurement later. A catalogue number is neither.
- *Tapped 12.9 screws straight into aluminium on load paths.* The thread strips well below the screw's preload.
- *Three dowels, or two round holes.* Overconstrained. The joint is located by machining error rather than by design.
- *Buying metrology ahead of a part.* It contradicts adr-0021 D2(b). Gauging is bought when a design or the protocol needs it.
- *Values only in prose.* CAD and characterization could not inherit them by address, and an amendment would not mark dependent work stale.
