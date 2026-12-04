---
id: adr-0021
status: accepted
date: 2026-12-03
links: [adr-0006, adr-0019, adr-0036]
---
## Context

This record closes rm.v1-process-plan. It settles which processes and materials make v1 parts, the make-or-buy rule, when machining is outsourced or a lathe is justified, and which processes need a qualification branch before they make a functional part. It also names the alloy for the DMC2 cut test (rm.v1-dmc2-cut-test).

The Workshop sector note already held the approach. Design for the mill without a lathe, as a soft rule. Buy whatever costs about the same or less to buy. Outsource only on bench evidence. Scope purchases to what a record requires, because the shop competes with the actuators for budget. This record adopts that approach and adds the rest.

Settled in chat with Joe on 2026-12-03. State of play:
- The DMC2 is the only machine tool. There is no lathe. It is not yet qualified (rm.v1-dmc2-qualified).
- The shop has an FDM printer (Elegoo Neptune 4 Plus, currently PLA and PETG), a vacuum pump bought for composite work, a drill press and an arbor press.
- adr-0008 D6(f)'s first-order column check already assumes 240 MPa yield.
- adr-0019 requires cited allowables from a stock entry for every check, and has no CFRP method yet.
- adr-0006 sends bonded joints to test.
- Joe wants to make CFRP parts in-house, tubes first and later shells such as the pelvis, using printed or bought tooling, prepreg or wet resin, and vacuum.

Tags are as in adr-0008: [design], [source: ...], [source needed], [derived].

## Decision

**D1 Functional and non-functional parts.** A functional part is one that carries a v1 load or sets a v1 interface. Every process that makes a functional part is qualified first (Workshop sector note). Rigs, fixtures, mockups, moulds, mandrels, guards and covers are not functional parts, and their processes need no qualification [design]. A rig that carries the robot or a person is load-tested in its own right (rm.v1-trial-rig-built).

**D2 Make or buy.**
- (a) Bearings, fasteners, dowels, shafts, standard sections, and anything else that costs about the same or less to buy than to make, are bought [design].
- (b) A purchase is scoped to what a record requires. Each bought item gets a catalog entry (rm.v1-bought-parts).
- (c) Structural stock is bought with a mill certificate where the supplier offers one [design]. adr-0019's allowables are the specified minimums of the temper and product form, which assume genuine material.

**D3 Machining.**
- (a) **The DMC2 is the machining process** for metal parts. Parts are designed for the mill, so round features are interpolated or reamed, as rm.v1-dmc2-bores qualifies them.
- (b) **No lathe, as a soft rule.** It is revisited only under D4.
- (c) **Alloy.** 6061-T6 is the default structural alloy [design]. It is the easiest stock to source and machine, and it matches the 240 MPa adr-0008 D6(f) assumed [source needed: the specified minimum for the product form, entered in its stock entry]. 7075-T6 is used part by part where a check needs its strength, and that part's records say so. Each alloy, temper and product form has its own stock entry before any check uses it (adr-0019 D5).
- (d) **Cut test.** rm.v1-dmc2-cut-test runs in 6061-T6.

**D4 Outsourcing and the lathe.**
- (a) Machining is outsourced when either of these holds:
  - a bench test shows the shop cannot hold a requirement;
  - Joe rules, for a given part, that a turned feature's milled equivalent would compromise the design more than an outsourced order costs.
  The ruling is recorded in the part's records [design].
- (b) A lathe is considered when cumulative outsourced turning spend approaches the cost of a suitable lathe and its tooling [design].

**D5 Printing.**
- (a) **Non-functional printing is unrestricted** (D1): mockups, fixtures, guards, covers, and practice moulds and mandrels. A printed mockup of a designed part, made to check fit and form before metal is cut, needs no qualification.
- (b) **A printed functional part** needs rm.v1-printing-qualified first. That stub is expanded only when a design names one, and is retired if none does.
- (c) **Moulds for heated cures.** A mould used above its material's softening point is not a mould. PLA and PETG are limited to room-temperature cures and low post-cures. A cure above that needs a mould material whose softening point is above the cure temperature [design], or bought metal tooling. Printing such materials may need an enclosure or a different printer. The composite recipe (D6) names the cure, and so names the tooling.

**D6 Composites.**
- (a) **Layup is a planned in-house process**, for tubes first and shells later. It has a qualification branch (rm.v1-composites-qualified), which covers:
  - a CFRP strength and fatigue method added to adr-0019;
  - one fixed recipe with its test plan, recorded before the first coupon;
  - tooling;
  - coupon and tube tests, with fibre fraction and void content measured;
  - the allowables entered as a stock entry;
  - bonded-joint qualification.
- (b) **No in-house composite goes into a functional part** until that branch passes [design]. A homemade laminate's properties depend on its process and maker, so only its own tests can supply adr-0019's allowables.
- (c) **Bonded joints** between composite members and metal fittings are qualified by test (adr-0006 D2f), as part of the same branch.
- (d) **Tubes** are laid up on bought metal mandrels, not printed ones [design]. Their dimensions and surface set the tube's bore.
- (e) **Forged (chopped-fibre) carbon** is for non-structural shells and covers [design]. Its structural use needs its own recipe and tests, because its properties are near-isotropic and scattered, well below unidirectional layups.
- (f) **Bought composite members.** A bought tube or plate with vendor data is a bought part under D2 and may be used in a functional part. It still needs adr-0019's CFRP method, and its joints still need D6(c).
- (g) **The first part does not wait on layup.** The upper arm's first build is machined 6061-T6, or uses a bought tube with vendor data, whichever its design chooses. An in-house tube may replace it later behind the same connectors.

**D7 Composite dust.** Trimming, drilling or sanding CFRP produces conductive, abrasive dust. None is done without dust extraction at the cut and a respirator [design]. None is done on the DMC2 until a dust plan covers its ways, spindle and electronics.

**D8 Qualification branches.** These processes have a branch:
- DMC2 machining (rm.v1-dmc2-qualified);
- press fits (rm.v1-press-fits);
- composites with bonding (rm.v1-composites-qualified, expanded with this record);
- printing of functional parts (rm.v1-printing-qualified, a stub until a design names a printed functional part).

No other process makes a functional part in v1 without a record amending this one.

## Consequences

- rm.v1-process-plan closes on acceptance, which unblocks rm.v1-provisional-design-rules, rm.v1-dmc2-cut-test (its other blockers aside), rm.v1-printing-qualified, rm.v1-composites-qualified and rm.v1-trial-rig-built.
- rm.v1-composites-qualified is expanded into leaves: the CFRP method, the recipe, tooling, coupons, and bonded joints.
- rm.v1-upper-arm-mockup is added under rm.v1-upper-arm-structure, and rm.v1-upper-arm-fabricated waits on it, so fit and form are checked in plastic before metal is cut.
- Stock entries are needed for 6061-T6 in each product form the first designs use, before their checks: E, ν and density (adr-0006 D3e), and yield, S-N and reliability values (adr-0019).
- The coupon tests need a load frame. The recipe record chooses between rm.v1-load-rig and outsourced testing. Coupon tests may need more capacity than the upper arm's proof load, so rm.v1-load-rig's capacity is set with both in view.
- Open:
  - the mould material, enclosure and cure heat source, all set by the recipe;
  - whether forged carbon is ever structural in v1;
  - the shells' design method (ply layout around inserts and load introductions), needed before the pelvis or any structural shell is laid up.

## Rejected options, and why each one died

- *Qualifying layup before the first part.* It would put a coupon campaign, a new adr-0019 method and bond tests on the critical path of the Ariadne benchmark. The benchmark can be made from qualified or bought material while the composite branch runs in parallel.
- *Homemade composites on vendor or textbook allowables.* Fibre fraction, voids and cure vary with process and maker, so a datasheet does not describe the part. adr-0019 needs citable allowables.
- *Printed mandrels for tubes.* The mandrel sets the bore and must survive the cure. A bought metal rod or tube does both at no qualification cost.
- *7075-T6 as the default.* Higher cost and worse corrosion behaviour for strength most parts won't need. It remains available part by part.
- *Buying a lathe now.* No v1 part yet needs turning that the mill or a bought part cannot provide. D4(b) sets when to revisit.
- *Mist or air blast in place of flood on the DMC2.* Declined by Joe on 2026-11-14 for aluminium without proper chip evacuation. It is not revisited here.
- *Machining CFRP on the DMC2 without a dust plan.* The dust attacks the ways and electronics of the only machine tool.
