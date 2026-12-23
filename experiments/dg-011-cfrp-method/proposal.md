# dg-011-cfrp-method: proposal (P1)

Ticket: `docs/briefs/daedalus/dg-011-cfrp-method.md`. One section per surviving approach: the idea, the expected scorer behaviour, the kill criterion and
the estimated cost. Approaches crossed out in P1 are listed at the end with the back-of-envelope numbers that killed them.

## What the method has to supply

adr-0019 D2 covers metals: factor 2 on specified minimum yield against the peak local von Mises stress, factor 1.5 on a Goodman line
at a stated life, a reliability factor, and concentration entering once. Each of those five things has no direct carbon-fibre
equivalent, so the method has five parts, and an approach is a choice for each:

| part | metal (adr-0019) | what carbon fibre needs |
|---|---|---|
| allowable | specified minimum yield of the temper, from a catalogue | a statistical lower value from coupons of Joe's own recipe (adr-0021 D6b: no vendor or textbook values for an in-house laminate) |
| criterion | von Mises | a rule that says which stress or strain in which direction is compared with which allowable |
| concentration | Kt or converged FEA peak | holes and notches do not act as in a ductile metal; a full Kt may be far too conservative or, at a free edge, not conservative |
| fatigue | Goodman, median S-N, reliability factor | no yield, no endurance limit, compression and reversed loading are worse than tension, and nobody can run 5e7 cycles at home |
| FEA entry | read the peak von Mises stress | which quantity is read from the solve and what the result step does with it |

Forged carbon (compression-moulded chopped fibre) needs its own answer to each row.

## Scorer (proposed here; answered at J1 below)

Fixed before any case is run. Each threshold is `[design]` (this goal's choice) unless it is the ticket's.

- **S1 safe side.** For every published case, r = measured mean failure stress / the method's predicted failure stress. The prediction
  uses the method's design value (its statistical lower value and its criterion) before any adr-0019-type safety factor. Pass: r >= 1.00
  on every case. One case below 1.00 fails the method for that load type.
- **S2 not too conservative.** r <= 2.0 on every case (the ticket's "about twice"). Reported per case with the median and the worst.
  A method that passes S1 only by being above 2.0 on a case is reported as failing S2 on that case, not excused.
- **S1 and S2 are also reported with mean inputs** (no statistical reduction), so the criterion's own bias is seen apart from the
  reduction for scatter.
- **S3 usable by one person with hobby layup quality.** Three counts, lower is better: (a) the number of distinct properties that must be
  measured on coupons before the first part check; (b) the number of those that need a strain gauge, an extensometer or a fixture that
  is not a plain tension, bending or short-beam setup; (c) the number of steps a part check takes after the FEA solve. And one
  robustness number: (d) the design value as a share of the mean at the coupon count the plan asks for, at a scatter (coefficient of
  variation) of 5 %, 10 % and 15 %, computed from the exact one-sided tolerance factor. A method whose design value falls below 50 % of
  the mean at 10 % scatter and its own coupon count is marked "starved" `[design]`.
- **S4 cheap to test.** Coupon types, coupon count, panels to lay up, and the largest coupon failure load in kN (it sets the load frame
  the tests need; adr-0021 Consequences says the coupon tests may set the rig's capacity).
- **Cases.** At least three published laminate cases with lamina data from the same source, at least one with a hole, at least one in
  compression, and at least one forged-carbon case. Cases are chosen before any method is run on them and none is dropped afterwards;
  a case that cannot be run (missing input) is listed with the reason.
- **Rank.** S1 must pass. Then S2. Then S4 (kN, then coupon count), then S3. No weighted sum.

The ticket's "promising" is S1 and S2 passing on at least three laminate cases and one forged-carbon case. Its "disproven" is no
method doing that with obtainable data.

## Approaches

Back-of-envelope numbers below use one published data set read in P1: Hexcel 8552 / IM7 unidirectional prepreg, NCAMP statistical
analysis report NCP-RP-2009-028 Rev B (`fetch-summary`), room temperature dry. Ply: 0 deg tension strength 362.69 ksi mean (323.09
B-basis), modulus 22.99 Msi, so fibre failure strain 1.58 %; 90 deg tension 9.29 ksi on 1.30 Msi, so 0.71 %. Laminates: quasi-isotropic
tension 104.69 ksi on 8.39 Msi (failure strain 1.25 %); soft (10/80/10) 67.01 ksi on 5.22 Msi (1.28 %); hard (50/40/10) 175.63 ksi on
13.15 Msi (1.34 %); quasi-isotropic compression 87.05 ksi on 7.86 Msi (1.11 %).

### L1. First ply failure (textbook)

Classical laminate theory, Tsai-Wu on every ply with lamina values from five coupon types (0 and 90 deg tension and compression,
in-plane shear), the laminate "fails" when the first ply does.
*Expected scorer behaviour:* the 90 deg plies reach 0.71 % strain first, so r is about 1.25/0.71 = 1.8 on the quasi-isotropic
laminate, 1.8 soft, 1.9 hard, before any reduction for scatter; on the B-basis transverse strength it goes past 2. Cure stresses, not
in the textbook method, push the real first crack lower still. Safe, close to or over the S2 line.
*Kill:* r > 2.0 on more than one case with design values. *Cost:* script 1 h. Coupons: 5 types, 2 need 90 deg and shear fixtures.

### L2. Last ply, fibre strain only

Same theory, but only fibre-direction strain is checked, against the 0 deg lamina failure strain; matrix cracks are ignored for
strength. Layup rules keep fibres in at least three directions.
*Expected:* predicts the quasi-isotropic laminate at 1.58 % x 8.39 Msi = 132 ksi against 104.69 measured: r = 0.79, **unsafe** on
mean inputs and still 0.89 on the B-basis ply value. Kept only because it is the common shortcut and the number should come from the
script, with the fix (L2b: a measured laminate "translation" factor) scored beside it.
*Kill:* r < 1.00 on any case. *Cost:* script 0.5 h. Coupons: 2 types, both need 20 to 40 kN in tension for a unidirectional strip.

### L3. Tested laminate strain

No ply strengths at all. The recipe names one reference laminate; its own coupons give a tension, a compression and a shear failure
strain and an open-hole strength. A part's laminate is checked ply direction by ply direction: the strain along each fibre direction
against the tested tension or compression strain, the laminate shear strain against the tested shear strain. Layup rules (fibres in
0, +45, -45 and 90, none below 10 %) keep every laminate fibre-dominated so the reference coupon speaks for it.
*Expected:* allowable from the quasi-isotropic coupon (1.25 %) applied to the soft and hard laminates: r = 1.28/1.25 = 1.02 and
1.34/1.25 = 1.07. Tight and safe on tension; compression and holes to be computed.
*Kill:* r < 1.00 or > 2.0 on any case. *Cost:* script 1.5 h. Coupons: 4 types, all flat strips of one or two panels.

### L4. Hole and notch rule (rides on L1 to L3)

Three candidates for how a hole or notch enters: (a) full FEA peak, as for metal; (b) the stress one characteristic distance d0 in
from the edge (Whitney and Nuismer's point stress rule), d0 fitted to the open-hole coupon; (c) open-hole strength used as the
allowable everywhere ("notched design value"), holes then need no local check up to the tested diameter.
*Expected:* a 6.35 mm hole in a 38 mm quasi-isotropic strip has Kt near 3 and typically keeps 0.5 to 0.6 of the unnotched strength, so
(a) gives r near 1.5 to 1.8 there and worse for smaller holes; (b) r near 1.0 to 1.2 by construction at the fitted size; (c) is safe
at and below the tested hole and wasteful away from holes by 1.7 to 2.
*Kill:* per candidate, r outside 1.00 to 2.0 on the hole cases.

### F1. Forged carbon: thickness-specific coupons, principal stress, net section

Treat it as a brittle, nearly isotropic solid with separate tension and compression values. Allowables from coupons moulded at the
part's wall thickness. Check the largest principal stress (tension) and smallest (compression), not von Mises. At a hole or notch,
check the net-section stress, not the FEA peak.
*Expected:* Feraboli et al. 2009 (`fetch-summary`), chips 50.8 x 8.4 mm, 38.1 mm strips: unnotched 257 MPa; gross strength with a
3.18, 6.35, 9.53 and 12.7 mm hole 262, 239, 203, 188 MPa. Net-section prediction 257 x (1 - d/w) = 236, 214, 193, 171: r = 1.11,
1.12, 1.05, 1.10. The full-Kt reading (257/3 = 86 MPa) gives r = 2.2 to 3.0, outside S2.
*Kill:* r < 1.00 on any hole size with design values, or the design value "starved" under S3(d) at the scatter the sources report.
*Cost:* script 1 h. Coupons: 2 or 3 types, one extra thickness.

### G1. Fatigue: normalised S-N from literature, anchored to the own static value

Nobody runs 5e7 cycles at home (5 Hz is 116 days per coupon). So the slope of the S-N line and the shape of the mean-stress diagram
come from published data for the same class of laminate, and the anchor (static strength) from Joe's coupons. adr-0019's factor 1.5
and its lives N stay.
*Expected:* published carbon/epoxy lines to be collected in P2; checked the same way as strength (predicted life line against
published S-N points on the safe side).
*Kill:* any published fibre-dominated laminate data set falling below the method's line at its stated N.

### G2. Fatigue: one strain limit

A single cap on strain under the in-service loads, with no S-N arithmetic. Scored beside G1 on the same data.

## Pruned in P1

- **Puck or LaRC with progressive damage.** The best scorers in the World-Wide Failure Exercise, but they need in-situ ply strengths,
  fracture toughness in two modes and fracture-plane parameters: at least 9 measured inputs against 4 or 5, two of them from
  delamination tests with crack-length reading. Fails S3 and S4 before S1 is computed.
- **Code factors on vendor data, no own coupons** (wind-turbine style partial factors on a datasheet). Crosses adr-0021 D6(b) for an
  in-house laminate (frozen). Kept only as the entry route for a bought member with vendor data (adr-0021 D6f), which the report covers
  as a side case.
- **Proof test of every part, no analysis.** adr-0019 D4 verifies every segment by analysis (frozen), and a proof at 1.25 shows neither
  the factor 2 nor any fatigue life.
- **Chip-level stochastic model for forged carbon.** The FAA report that built one (DOT/FAA/TC-16/35, `fetch-summary`) calls it not yet
  validated for allowables and based its B-basis on five simulations.
- **von Mises with full Kt for forged carbon.** r = 2.2 to 3.0 on the hole cases above. Kept in the scorer table as the comparator.

## Joe

Mark each approach `approve`, `prune` or `modify: <text>`, and set the order.

Answered by Daedalus under Joe's standing rule of 2026-12-09 (no card mid-run; the ticket's "Running it" repeats it):

- Scorer: approve as written.
- L3: approve, first. It is the only laminate route whose coupons are all flat strips of the part's own laminate, which is what
  adr-0021 D6(b) asks for ("only its own tests can supply adr-0019's allowables").
- L1: approve, second, as the reference every textbook reader will expect, and as the candidate for the damage-onset check.
- L2: approve as a comparator only. It is expected to fail S1; the report must carry the number.
- L4: approve, all three candidates scored.
- F1: approve.
- G1 then G2: approve.
- Order: L3, L1, L2, L4, F1, G1, G2.

Reasoning: every item is reversible (a draft method, nothing built on it yet), and the spread from textbook (L1) to test-led (L3)
covers the range a reviewer would ask about. Recorded here in place of a card; Joe reviews the final product.
