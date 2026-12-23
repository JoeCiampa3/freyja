# Draft amendment to adr-0019: carbon fibre (D6 to D10)

**Status: draft, proposed by dg-011-cfrp-method (memo 140). Not part of adr-0019 until Joe adds it. adr-0019 itself is not edited.**
It answers adr-0019 D2 ("CFRP needs a method of its own before it is used") and adr-0006 D2(f) (no composite check passes until that
method exists), for roadmap node `rm.v1-cfrp-method`.

Tags as in adr-0019: **[design]** a choice with no source; **[source]** a cited value. Every source value here was read through a
summarising fetch, not from the raw file, and carries `fetch-summary`; the entry ids are in `package/data/sources/*.yaml`. A claim
number (C*n*) points into `package/claims.md`, where the script and the number are named.

What stays as adr-0019 has it: the load cases (D1), the static factor 2 and the fatigue factor 1.5, the working lives N, Miner's
rule, the two reliability classes, the stiffness limits (D3), verification and proof (D4), and the generated spec (D5).

## D6 Laminates made in house (continuous fibre, the recipe of rm.v1-composites-recipe)

**(a) The allowables come from coupons of the laminate itself.** For each structural laminate the recipe names (its plies, their
order, its cure), flat coupons are cut from panels made exactly as the parts are, with the long side along the direction that has
the largest share of fibres. Five coupon types give the values a check needs:

| coupon | gives | used for |
|---|---|---|
| plain strip in tension, with the strain measured | tension strength, laminate modulus, tension failure strain | tension checks; the stiffness the FEA model must reproduce |
| plain strip in compression | compression strength and failure strain | compression checks |
| strip with a centred hole, tension | open-hole tension strength (gross section) | tension checks at holes, cut-outs, fasteners and ply ends |
| strip with a centred hole, compression | open-hole compression strength | the same in compression |
| short beam in three-point bending | apparent interlaminar shear strength | through-thickness shear; a quality check on every panel |

No ply strength is measured and no ply failure rule is used. Reason: on 24 published cases neither textbook route is both safe and
economical. First ply failure (Tsai-Wu) is up to 3.76 times too conservative on design values and still unsafe on three compression
cases with average values; the fibre-strain shortcut overpredicts by up to 23 % (C3, C4). A laminate's own coupons are right by construction,
and their design values sit 1.09 to 1.32 below the measured averages (C5).

**(b) Design value.** For each coupon type: design value = mean x (1 - k x CV), with CV the measured coefficient of variation but
never less than 6 % [design: the floor the handbook's modified-CV rule uses, `fetch-summary`, read from printed pairs only], and k
the exact one-sided tolerance factor for the number of coupons at 95 % confidence. Coverage follows the member's reliability class
in D2: 99 % for legs and pelvis, 95 % for arms, torso, head and neck [design: this reuses D2's classes, so a carbon member and a
metal member in the same place answer to the same reliability figure]. At least 10 coupons per type, from at least 3 panels laid
up on different days [design]. With 10 coupons and 10 % scatter the design value is 71 % of the mean in the 95 % class and 60 %
in the 99 % class; at 15 % scatter, 56 % and 40 % (C12). Below 50 % the method calls the sample starved: make more coupons or
lower the scatter before designing on it [design].

**(c) The check: strain along the fibres.** At every checked point the laminate's in-plane strain (membrane plus bending, at both
faces) is resolved along each fibre direction the laminate has. The strain along a fibre direction must not exceed

- tension: (tension design value / coupon modulus) / 2,
- compression: (compression design value / coupon modulus) / 2,

under the governing static case of D1, where 2 is D2's static factor, unchanged. Within three hole diameters of a hole, cut-out,
fastener or the end of a ply, and on any member a knock could have damaged without it showing, the open-hole design values replace the plain ones
[design: the three diameters; the published hole data are one hole size in one strip width, so the rule covers holes up to the
tested diameter-to-width ratio and no larger]. A hole larger than tested, or closer than three diameters to another, is modelled
and judged by test, not by this rule.

The factor 2 is on ultimate failure, because a laminate has no yield. In 9 of 12 published unnotched cases the resulting working
strain is also below the textbook first-ply-cracking strain; in the 3 tension cases of the material with the weakest transverse
ply it is 8 to 13 % above it (C6). So factor 2 does not promise a crack-free matrix at the static peak. It is a rare case (D1a);
the cyclic loads are held far lower by D8.

**(d) Laminate rules** [design, common practice, no source read]: fibres in the 0, +45, -45 and 90 directions, each at least 10 %
of the plies; balanced and symmetric about the mid-plane; no block of equal plies thicker than the coupon had.

**(e) One laminate standing in for another.** Coupon values of laminate A may be used for laminate B of the same material and
cure only if A has at least B's share of fibres in the checked direction and at least B's thickest block of equal plies. In the
published data the hardest laminate's values were safe for the two softer ones in 16 of 16 cases on design values, at a cost of
up to 2.51 times (15 of 16 within 2.0); the reverse, a softer laminate's values used for a harder one, was unsafe by up to 26 %
on average values (6 of 8 cases) and 15 % on design values (3 of 8) (C7). The same evidence is why coupons are cut along the fibre-rich direction.

**(f) Through the thickness.** Interlaminar shear by hand calculation (1.5 x shear force / section area for a rectangular section)
against the short-beam design value over 2. A loaded corner (a shell bent open or closed) is not covered until a corner coupon is
tested [design]. Bonded joints stay with test (adr-0006 D2f). A bolt bearing on a laminate needs a bearing coupon; until then
fasteners load metal inserts or fittings, not the laminate [design].

**(g) Temperature.** Coupons are tested at room temperature, so the values hold only where the part stays at least 28 C below the
resin's glass transition [source: `compositesworld-env.mol-margin`, the handbook wording was not read]. Two common room-temperature
laminating resins print a glass transition onset of 52 to 54 C without post-cure (`west-105.tg-onset.*`), which leaves a limit of
24 to 26 C: no margin at all beside a warm motor. The recipe must name a cure and a measured or printed glass transition that puts
the limit above the part's hottest neighbour.

## D7 Forged carbon (compression-moulded chopped fibre)

**(a) Its own coupons, at the part's thickness.** Strips moulded by the recipe at the thinnest structural wall the parts will
have, as wide as the narrowest loaded feature or wider than three chip lengths, whichever the part needs [design]. Four types:
plain tension, plain compression, tension with a hole one third of the width, compression with the same hole. Design values by
D6(b). Published strips of one material scattered 3 to 19 % (median 8 %), the thinnest (1.93 mm) 19 % (C9).

**(b) Allowable.** In tension and in compression separately: the smaller of the plain design value and the notched coupon's
design value divided by (1 - hole/width), that is, the stress on what is left beside the hole.

**(c) The check: principal stress on the net section, not the peak.** The largest principal stress (tension) and the smallest
(compression), averaged over the load-carrying section at a notch, against (b) over 2. The FEA peak at a notch is not compared
with the allowable. On the 21 published cases that are not themselves the coupons, this rule is safe on design values in all of them, 1.13 to 1.62
conservative; the metal habit of reading the full peak is 2.14 to 4.31 times too conservative at the 14 holes; and the
plain-coupon net-section rule alone is unsafe at holes in compression by up to 22 % on average values and 7 % on design values (C8). von Mises is not used: tension and compression strengths differ (257 against 349 MPa in the
reference family).

**(d) Bending coupons do not give tension values.** A maker's sheet for a commercial forged material prints flexural strength
1.67 times its tensile strength (C10). A three-point bend test alone would overstate what a wall in tension carries.

**(e) Nothing is borrowed.** The one home-process figure read (192 MPa, no test standard) is 75 % of the published
prepreg-chip value (C10); adr-0021 D6(b) already forbids borrowed values. Stiffness checks use the coupon's mean modulus, with the
note that local modulus scattered 17 to 19 % in the published work.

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
they take the "any push" line [design, unsourced]. This is the weakest part of the method.

**(c) Mean stress.** The Goodman line of D2 is not used for carbon fibre; the two shares, chosen by whether the cycle goes into
compression, replace it [design]. Miner's rule across blocks stays.

## D9 How a carbon check enters an FEA result (amends adr-0006 D2f and D5)

1. **Stiffness.** A laminate enters the model as one orthotropic material whose constants come from laminate theory, scaled so the
   theory reproduces the tension coupon's modulus. Theory alone was within -4 % and +5 % of the measured modulus in 12 published
   cases (C2), which is a 5 % strain error if left unscaled. Forged carbon enters as isotropic with the coupon's mean modulus.
2. **What is read.** Laminates: the in-plane strain tensor at both faces at each check location, not von Mises stress. Forged
   carbon: principal stresses, and section forces across the net section at notches.
3. **The result step** (where adr-0006 D5c already puts fatigue) resolves strain along each fibre direction, picks plain or
   open-hole values by D6(c), and writes per case: the governing direction, location, strain, allowable and utilisation.
4. **Not read:** strain at a free edge, at a ply end or within one thickness of a coupling face; these are singular in a
   homogenised model. Interlaminar checks are hand calculations (D6f).
5. **Buckling** stays with adr-0006 D2(c), still open; thin carbon walls make it more pressing, and nothing here closes it.

## D10 Bought tubes and plates (adr-0021 D6f)

A maker's "typical" value is an average of unknown scatter. It enters as a mean with 10 % scatter and 6 coupons assumed, which
gives a design value of 63 % of the printed number in the 95 % class and 49 % in the 99 % class [design], and the member is
proof-loaded to 1.25 times its governing static load as D4 describes. A maker's stated minimum with its basis may be used as the
design value. Coupons cut from the bought lot and treated by D6(b) replace both.

## Consequences

- rm.v1-composites-recipe and rm.v1-forged-recipe can now name their coupon tests: the list is `package/coupon-plan.md`.
- The coupon tests need a tension and compression frame of about 46 kN for a 25 x 2 mm strip of a strong laminate, or about 21 kN
  with 15 x 1.5 mm strips (C13). The recipe record chooses the frame or outsourcing (adr-0021 Consequences).
- Each extra structural laminate costs 50 coupons, each forged wall thickness 40.
- Open: the fatigue basis beyond 1e6 cycles; a corner coupon and a bearing coupon; the hand-layup scatter no source gave; the
  buckling factor of adr-0006 D2(c).

## Rejected options, and why each one died

- *First ply failure from ply strengths.* 2.21 times too conservative at the median on design values, 3.76 at worst, because the
  weak transverse ply value and its large scatter govern (C3).
- *Fibre strain from a one-direction strip.* Unsafe in 7 of 12 unnotched cases on average values, by up to 23 %, and in 4 of 12
  on design values (C4).
- *Full peak stress at holes.* 1.71 to 2.57 times too conservative for laminates, 2.14 to 4.31 for forged carbon (C7, C8).
- *A fitted distance in from the hole edge (point stress), carried from one laminate to another.* The fitted distance ranged from
  0.71 to 1.12 mm over eight fits and carrying it across was unsafe by up to 17 % (C7).
- *Vendor or textbook values for an in-house laminate.* adr-0021 D6(b).
- *Goodman line with an endurance value.* Carbon laminates are weaker in cycles that include compression than a line through the
  tensile strength shows; the two-share rule states that directly.
