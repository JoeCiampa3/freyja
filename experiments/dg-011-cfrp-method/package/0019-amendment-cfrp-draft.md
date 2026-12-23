# Draft amendment to adr-0019: carbon fibre (D6 to D10)

**Status: draft, proposed by dg-011-cfrp-method (memo 140). Not part of adr-0019 until Joe adds it. adr-0019 itself is not edited.**
It answers adr-0019 D2 ("CFRP needs a method of its own before it is used") and adr-0006 D2(f) (no composite check passes until that
method exists), for roadmap node `rm.v1-cfrp-method`.

Tags as in adr-0019: **[design]** a choice with no source; **[source]** a cited value. Every source value here was read through a
summarising fetch, not from the raw file, and carries `fetch-summary`; the entry ids are in `package/data/sources/*.yaml`. A claim
number (C*n*) points into `package/claims.md`, where the script and the number are named. Numbers tagged [design] are choices
and have no claim.

**Which coverage the scores are quoted at.** The scorer was fixed at 90 % coverage before any method was run. This draft
prescribes 95 % and 99 % (D6b). The scores of the rules this draft adopts (own coupons, one laminate standing in for another,
the hole reads, forged carbon) are therefore given at all three, from `data/results/coverage.json` and `hole_size.json` (C17,
C18). Scores of rejected rules are quoted at the scorer's 90 % unless a line says otherwise; C18 has them at the other two.
Raising the coverage lowers the design value, so it can only move a score away from "unsafe" and towards "too careful".

What stays as adr-0019 has it: the load cases (D1), the static factor 2 and the fatigue factor 1.5, the working lives N, Miner's
rule, the two reliability classes, the stiffness limits (D3), verification and proof (D4), and the generated spec (D5).

## D6 Laminates made in house (continuous fibre, the recipe of rm.v1-composites-recipe)

**(a) The allowables come from coupons of the laminate itself.** For each structural laminate the recipe names (its plies, their
order, its cure), flat coupons are cut from panels made exactly as the parts are, with the long side along the direction that has
the largest share of fibres. Five coupon types give the values a check needs:

| coupon | gives | used for |
|---|---|---|
| plain strip in tension, with the strain measured | tension strength, laminate modulus, tension failure strain | tension checks; the stiffness the FEA model must reproduce |
| plain strip in compression | compression strength (no strain reading: the compression failure strain is this strength over the tension coupon's modulus) | compression checks |
| strip with a centred hole, tension | open-hole tension strength (gross section) | tension checks at holes and cut-outs; the read distance d0 of (c) |
| strip with a centred hole, compression | open-hole compression strength | the same in compression |
| short beam in three-point bending | apparent interlaminar shear strength | through-thickness shear; a quality check on every panel |

No ply strength is measured and no ply failure rule is used. Reason: on 24 published cases neither textbook route is both safe and
economical. First ply failure (Tsai-Wu) is up to 3.76 times too conservative on design values at 90 % coverage and 5.53 at 99 % (7 of 12
cases above 2 at every coverage) and still unsafe on three compression cases with average values; the fibre-strain shortcut predicts up to 30 % more
strength than was measured (C3, C4). A laminate's own coupons are right by construction. What the method then costs is the gap
between a coupon's average and its design value (C5, C18):

| coverage | measured average over design value, the 24 published coupon sets |
|---|---|
| 90 % (the scorer) | 1.09 to 1.21 |
| 95 % (arms, torso, head, neck) | 1.13 to 1.29 |
| 99 % (legs, pelvis) | 1.20 to 1.49 |

(Scored as (c) words the check, with the tension modulus for every check. Scored with a separately measured compression modulus,
which the plan does not ask for, the tops are 1.32, 1.40 and 1.61.)

**(b) Design value.** For each coupon type: design value = mean x (1 - k x CV), with CV the measured coefficient of variation but
never less than 6 % [design: the floor the handbook's modified-CV rule uses, `fetch-summary`, read from printed pairs only], and k
the exact one-sided tolerance factor for the number of coupons at 95 % confidence. Coverage follows the member's reliability class
in D2: 99 % for legs and pelvis, 95 % for arms, torso, head and neck [design: this reuses D2's classes, so a carbon member and a
metal member in the same place answer to the same reliability figure]. At least 10 coupons per type, from at least 3 panels laid
up on different days [design]. With 10 coupons and 10 % scatter the design value is 71 % of the mean in the 95 % class and 60 %
in the 99 % class; at 15 % scatter, 56 % and 40 % (C12). Below 50 % the method calls the sample starved [design]. More coupons
help little there (99 % class at 15 % scatter: 49 % with 18 coupons, 54 % with 30), so the cure is a process with less scatter.
(C12.)

**(c) The check: strain along the fibres.** At every checked point the laminate's in-plane strain (membrane plus bending, at both
faces) is resolved along each fibre direction the laminate has. The strain along a fibre direction must not exceed

- tension: (tension design value / coupon modulus) / 2,
- compression: (compression design value / coupon modulus) / 2,

under the governing static case of D1, where 2 is D2's static factor, unchanged. "Coupon modulus" is the tension coupon's
modulus in both lines: it is the only modulus measured, and the model's stiffness is scaled to it (D9.1), so a model strain times
that modulus is the stress the coupon carried. A laminate is a few per cent softer in compression than in tension; under a given
load that changes neither side of the comparison.

*At a hole or cut-out* the strain is never read at the edge, and the open-hole value is never compared with a strain that already
contains the hole (that counts the hole twice, which D2 forbids). One of two reads applies:

1. **A hole no larger than the coupon's hole** (6 mm in the plan), with at least the coupon's width of material per hole diameter:
   the strain the section would have without the hole (the hole left out of the model), against the open-hole design value over
   the coupon modulus, over 2. A smaller hole is treated as the coupon's hole.
2. **A larger hole or cut-out, or any hole that is in the model:** the largest strain along any fibre direction on the line d0
   in from the edge, searched round the whole hole, against the *plain* value above. d0 is found on the laminate's own open-hole
   coupon: model that coupon with the same mesh rule at its average failure load, and d0 is the distance in from the edge at
   which this read equals the plain coupon's average failure strain (tension and compression each have their own). The mesh has
   at least three elements across d0 [design]. On the published series d0 found this way is 0.56 mm (`cfrplib.fit_d0_strain`,
   closed-form field for a quasi-isotropic laminate). The textbook stress form of the same idea gives 0.66 mm on that series and
   0.71 to 1.12 mm on eight other fits; a d0 from the stress form must not be used in the strain read: it puts the rule 5 % on
   the unsafe side on its own coupon (C7, C17).

Why two: on one published laminate tested with holes of 3.2 to 50.8 mm, read 1 with the 6.4 mm coupon predicts 16 to 34 % more
strength than holes two to eight times larger showed; read 2 lands within +0.1 and +3 % of those three on average values, and
predicts 16 % too much for the hole half the coupon's size, where read 1 is 10 % on the safe side. The two together: 1.00 to 1.10
on average values, 1.17 to 1.59 on design values over all three coverages, none unsafe, none above 2 (C17). That series is
tension only and one laminate; no compression series was read, so read 2 in compression rests on the rule's form alone [open].

*Hidden damage and ply ends* [design, no test read]: on any member a knock could have damaged without it showing, and at the end
of a ply, the open-hole design values replace the plain ones, compared with the section strain as in read 1 (at a ply end: the
strain of the thinner side, one laminate thickness away from the step). Holes closer than three diameters to each other, and
holes loaded by a fastener, are judged by test, not by this rule.

*In-plane shear and off-axis load.* With rule (d) every laminate has fibres at +45 and -45, so shear shows up as strain along
those fibres and the check above covers it; the coupon, cut along the fibre-rich direction, then stands in for a direction with
fewer fibres, which is the safe direction of (e). This is an argument, not a score: no shear, two-axis or off-axis test was read.
The approved proposal had a separate shear-strain check with its own coupon; it is dropped here for that reason, and the +-45
strip stays in the plan as an optional coupon for a laminate at the 10 % minimum.

The factor 2 is on ultimate failure, because a laminate has no yield. In 9 of 12 published unnotched cases the resulting working
strain is also below the textbook first-ply-cracking strain; in the 3 tension cases of the material with the weakest transverse
ply it is above it, by 9 to 15 % at 90 % coverage, by up to 12 % at 95 % and up to 4 % at 99 % (C6, C18). So factor 2 does not
promise a crack-free matrix at the static peak. It is a rare case (D1a); the cyclic loads are held far lower by D8.

**(d) Laminate rules** [design, common practice, no source read]: fibres in the 0, +45, -45 and 90 directions, each at least 10 %
of the plies; balanced and symmetric about the mid-plane; no block of equal plies thicker than the coupon had.

**(e) One laminate standing in for another.** Coupon values of laminate A may be used for laminate B of the same material and
cure only if A has at least B's share of fibres in the checked direction and at least B's thickest block of equal plies. In the
published data the hardest laminate's values were safe for the two softer ones in 16 of 16 cases on design values at every
coverage, but at a price: up to 2.38 times too careful at 90 % (15 of 16 within 2.0), up to 2.54 at 95 % (15 of 16), up to 2.91
at 99 % (14 of 16), scored with the tension modulus as (c) has it; with a separate compression modulus 2.51, 2.68 and 3.07 (15,
14 and 12 of 16). On average values the same transfer is unsafe in 5 of 16 (C7a), so the design margin is what carries it. The reverse, a softer laminate's values used for a harder one, predicted up to 41 % too much strength
on average values (6 of 8 cases) and 23 % on design values at 90 % coverage (3 of 8), scored with the tension modulus as (c)
has it (34 % and 18 % with a separate compression modulus) (C7, C18). The same evidence is why coupons
are cut along the fibre-rich direction. Standing in is a stopgap that costs weight; a laminate that matters gets its own coupons.

**(f) Through the thickness.** Interlaminar shear by hand calculation (1.5 x shear force / section area for a rectangular section)
against the short-beam design value over 2. A loaded corner (a shell bent open or closed) is not covered until a corner coupon is
tested [design]. Bonded joints stay with test (adr-0006 D2f). A bolt bearing on a laminate needs a bearing coupon; until then
fasteners load metal inserts or fittings, not the laminate [design].

**(g) Temperature.** Coupons are tested dry at room temperature, so the values hold only where the part stays at least 28 C below
the resin's *wet* glass transition [source: `compositesworld-env.mol-margin`, the handbook wording was not read]. One common
room-temperature laminating resin prints, for its four hardeners and without post-cure, dry glass transition onsets of 47 to
54 C (`west-105.tg-onset.*`). Even taking those dry figures as if they were wet, the limit is 19 to 26 C, and the wet value is
lower still by an amount no source read here gives: no margin at all beside a warm motor. The recipe must name a cure and a
measured or printed wet glass transition that puts the limit above the part's hottest neighbour (C14).

## D7 Forged carbon (compression-moulded chopped fibre)

**(a) Its own coupons, at the part's thickness.** Strips moulded by the recipe at the thinnest structural wall the parts will
have, 38 mm wide: the width of the published strips this rule was scored on, which was 0.75 of that material's chip length and
4.5 chip widths. Chips no longer than 50 mm [design]. A loaded feature narrower than 38 mm needs a strip of its own width: the
one narrower published compression strip carried 74 % of the reference (C8). Four types:
plain tension, plain compression, tension with a hole one third of the width, compression with the same hole. Design values by
D6(b). Published strips of one material scattered 3 to 19 % (median 8 %), the thinnest (1.93 mm) 19 % (C9).

**(b) Allowable.** In tension and in compression separately: the smaller of the plain design value and the notched coupon's
design value divided by (1 - hole/width), that is, the stress on what is left beside the hole.

**(c) The check: principal stress, on the net section at a notch, never the notch peak.** Away from a notch: the largest
principal stress (tension) and the smallest (compression) at the point, surface included, against (b) over 2. At a hole or notch:
the stress the net section carries by hand formula from the section's force and moment (force over net area, plus moment over
the net section's modulus), against (b) over 2; the FEA peak at the notch is not compared with the allowable. Only strips pulled
or pushed along their length were scored; a notch in bending is the same rule by argument, not by test [open]. On the 21
published cases that are not themselves the coupons, this rule is safe on design values in all of them at every
coverage: 1.13 to 1.62 too careful at 90 %, 1.19 to 1.76 at 95 %, 1.31 to 2.09 at 99 % with the published counts (2 of 21 above
2.0) and 1.24 to 1.90 at the plan's 10 coupons (none above). On average values 3 of the 21 are unsafe, the lowest at 0.90. The
metal habit of reading the full peak is 2.14 to 4.31 times too careful at the 14 holes at 90 % coverage (2.48 to 5.57 at 99 %);
the plain-coupon net-section rule alone predicts up to 29 % too much strength at holes in compression on average values and 7 %
on design values at 90 % coverage (C8, C18). The notched coupon was added after that failure was seen on these same cases. It
governs in all 9 predictive compression cases and in none of the 12 tension cases, so everything it adds to the approved
plain-coupon rule sits in cases that shaped it: the compression half of this rule has no blind test. The 12 tension cases are
the plain-coupon rule unchanged, and blind: 1.20 to 1.62 on design values at 90 % coverage. von Mises is not used: tension and compression
strengths differ (257 against 349 MPa in the reference family).

**(d) Bending coupons do not give tension values.** A maker's sheet for a commercial forged material prints flexural strength
1.67 times its tensile strength (C10). A three-point bend test alone would overstate what a wall in tension carries.

**(e) Nothing is borrowed.** The one home-process figure read (192 MPa, no test standard) is 75 % of the published
prepreg-chip value (C10); adr-0021 D6(b) already forbids borrowed values. Stiffness checks use the coupon's mean modulus, with the
note that the modulus of published strips scattered 5 to 19 % between specimens (C9).

**(f) Temperature.** D6(g) applies to forged carbon unchanged.

## D8 Fatigue (laminates and forged carbon)

Nobody runs 5e7 cycles at home, so the shape of the life line comes from published tests and the anchor from Joe's coupons.

**(a) The line.** For each cyclic load block of D1(b), take the peak tension strain and the peak compression strain of the cycle
(stress for forged carbon). Each must not exceed

  (design value of that sign, notched where D6(c) or D7(c) says notched) x share(N) / 1.5

where 1.5 is D2's fatigue factor, N is D2's life for the member, and

- share(N) = 1 - 0.06 x log10(N) when the cycle never goes into compression,
- share(N) = 1 - 0.10 x log10(N) when any part of the cycle is compressive,
- forged carbon: the second line, and never above 0.40.

[design: each slope is the smallest round value that keeps every failure point read from one published open-hole data set on the
safe side; the data needed 0.051, 0.070 and 0.094 (C11).] At D2's lives this allows, after the factor 1.5:

| life (adr-0019 D2) | pull only | any push in the cycle, and forged |
|---|---|---|
| 1e6, arm payload lifts | 43 % of the design value | 27 % |
| 5e7, legs and arm swing | 36 % | 15 % |
| 1e8, pelvis, torso, head | 35 % | 13 % |

**(b) What this rests on, and what it does not.** 17 points from one laminate system, all read in one fetch, none beyond 1e6
cycles; the two longest lives in D2 lie 1.7 and 2 decades past the last test point (C11). The line is a straight extension on a
log axis, which falls faster than the power-law shape usually fitted to such data, but that is an argument, not a test. Forged
carbon rests on one survivor (42 % for 1e6 cycles) and no failure point. Interlaminar and bonded modes have no data read at all:
they take the "any push" line [design, unsourced]. The line has no scatter or reliability term of its own: adr-0019 applies a
reliability factor to a metal's fatigue strength, and here the only reliability figure is the coverage inside the static design
value the line is anchored on. Whether carbon needs a separate fatigue scatter factor is open, and no fatigue scatter was read.
This is the weakest part of the method.

**(c) Mean stress.** The Goodman line of D2 is not used for carbon fibre; the two shares, chosen by whether the cycle goes into
compression, replace it [design]. Miner's rule across blocks stays.

## D9 How a carbon check enters an FEA result (amends adr-0006 D2f and D5)

1. **Stiffness.** A laminate enters the model as one orthotropic material whose constants come from laminate theory, scaled so the
   theory reproduces the tension coupon's modulus. Theory alone was within -4 % and +5 % of the measured modulus in 12 published
   cases (C2), which is a 5 % strain error if left unscaled. Forged carbon enters as isotropic with the coupon's mean modulus.
2. **What is read.** Laminates: the in-plane strain tensor at both faces at each check location, not von Mises stress. Forged
   carbon: principal stresses, and section forces across the net section at notches.
3. **The result step** (where adr-0006 D5c already puts fatigue) resolves strain along each fibre direction and writes per case:
   the governing direction, location, strain, allowable and utilisation.
4. **Holes.** Either the hole is left out of the model and the section strain at its place is compared with the open-hole value
   (D6c read 1, small holes only), or the hole is in the model and the strain is read d0 in from its edge and compared with the
   plain value (read 2). Never the open-hole value against a strain read near a modelled hole: on the published 6.4 mm coupon
   that mistake is 3.8 times too careful at the edge and still 1.6 times at 3 mm in, at 90 % coverage (C17).
5. **Not read:** strain at a free edge or closer to a hole edge than d0, at a ply step itself, or within one thickness of a
   coupling face; these are singular or unresolved in a homogenised model. Interlaminar checks are hand calculations (D6f).
6. **Buckling** stays with adr-0006 D2(c), still open; thin carbon walls make it more pressing, and nothing here closes it.

## D10 Bought tubes and plates (adr-0021 D6f)

A maker's "typical" value is an average of unknown scatter. It enters as a mean with 10 % scatter and 6 coupons assumed
[design], which by the table of C12 gives a design value of 63 % of the printed number in the 95 % class, and the member is
proof-loaded to 1.25 times its governing static load as D4 describes. In the 99 % class the same assumption gives 49 %, below the
starved line of D6(b): a leg or pelvis member is not designed on a typical value. A maker's stated minimum with its basis may be used as the
design value. Coupons cut from the bought lot and treated by D6(b) replace both.

## Consequences

- rm.v1-composites-recipe and rm.v1-forged-recipe can now name their coupon tests: the list is `package/coupon-plan.md`.
- The coupon tests set the load frame (C13). A 50 kN frame breaks quasi-isotropic 25 x 2 mm strips (up to 46 kN) and forged
  strips up to 3.7 mm thick. A laminate with half its plies along the load needs up to 71 kN at that size, so it goes on
  15 x 1.5 mm strips (32 kN) or a 100 kN frame; a 38 x 4 mm forged strip needs 54 kN, and forged strips stay 38 mm wide.
  The recipe record chooses the frame or outsourcing (adr-0021 Consequences).
- Each extra structural laminate costs 50 coupons, each forged wall thickness 40.
- Open: a blind test of the forged rule in compression; the fatigue basis beyond 1e6 cycles; holes in compression at a size other than the coupon's; any shear or two-axis
  test of the fibre-strain check; a corner coupon and a bearing coupon; the hand-layup scatter no source gave; the buckling
  factor of adr-0006 D2(c).

## Rejected options, and why each one died

Design-value figures in this list are at the scorer's 90 % coverage; C18 has them at 95 and 99 %.

- *First ply failure from ply strengths.* 2.21 times too conservative at the median on design values, 3.76 at worst, because the
  weak transverse ply value and its large scatter govern (C3).
- *Fibre strain from a one-direction strip.* For the one material with a one-direction strip value: unsafe in 5 of 6 unnotched
  cases on average values, predicting up to 30 % too much, and in 4 of 6 on design values at 90 % coverage. With the fibre
  strength backed out of a cross-ply laminate instead (both materials): 7 of 12 on average values, 3 of 12 on design values (C4).
- *Full peak stress at holes.* 1.71 to 2.57 times too conservative for laminates, 2.14 to 4.31 for forged carbon (C7, C8).
- *A fitted distance in from the hole edge (point stress), carried from one laminate to another.* The fitted distance ranged from
  0.71 to 1.12 mm over eight fits and carrying it across predicted up to 21 % too much (C7). Kept only inside one laminate,
  fitted from that laminate's own two coupons (D6c read 2).
- *The open-hole coupon value for a hole of any size.* Predicts 16 to 34 % too much for holes two to eight times the coupon's
  (C17).
- *One strain cap for every life instead of the fatigue lines.* Set where the lines end, it is 2.5 to 4.5 times too careful at
  all eight published points that failed or may have failed (5 labelled failures, 3 of unclear outcome) (C20).
- *Vendor or textbook values for an in-house laminate.* adr-0021 D6(b).
- *Goodman line with an endurance value.* Not scored: no script draws a Goodman line. The reason given is the pattern in the
  one data set read, where the slope needed is 0.051 per decade for tension-only cycles and 0.070 to 0.094 once the cycle
  includes compression (C11); a single line through the tensile strength cannot show that. Beyond that set it is `unsourced`.
