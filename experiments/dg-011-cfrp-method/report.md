# dg-011-cfrp-method: report (memo 140)

Branch `claude/project-thread-5m7u3m`. Ticket `docs/briefs/daedalus/dg-011-cfrp-method.md` (sha256 71ece97f86bb). Products:
`package/0019-amendment-cfrp-draft.md` (the method, as draft sections D6 to D10 for adr-0019; adr-0019 itself is not edited),
`package/coupon-plan.md`, `package/claims.md` (C1 to C20), `package/figures/summary.png` and `holes.png`.

## Decision summary

Verdict against the ticket: **promising, with stated limits**. A method exists that one person can run, that is safe on every
published case it was scored on once the scatter margin is applied, and that is within about twice of the truth on most of them.
It is not proven for loads that are not along a strip, and its fatigue part rests on thin data.

- **Laminates: test the laminate itself, check strain along the fibres.** Five coupon types per laminate, no ply tests, no ply
  failure rule. On 24 published coupon sets the cautious ("design") value sits 1.09 to 1.21 below the average at 90 % coverage
  and 1.20 to 1.49 at the 99 % the draft gives legs and pelvis (bar: 1.0 to 2.0). That is the rule on its own coupons, so it
  cannot fail there; what it buys is not needing the two textbook routes, which did fail: first ply failure is up to 3.76 times
  too careful, the fibre-strain shortcut predicts up to 30 % too much.
- **Holes need a stated read.** The coupon's open-hole value is unsafe for a bigger hole (16 to 34 % too much on a published
  series). Reading the fibre strain a fixed distance in from the edge (0.56 mm there, found from the laminate's own two coupons)
  follows holes two to eight times bigger within +0.1 to +3 %.
- **Forged carbon: its own plain and notched strips, stress on what is left beside the notch.** 1.13 to 1.62 on 21 published
  cases at 90 % coverage. The metal habit of reading the peak is 2.1 to 4.3 times too careful. The compression half of this rule
  was shaped by the cases it is scored on.
- **Fatigue: two straight lines from one published data set, anchored on Joe's static coupons.** After adr-0019's factor 1.5 a
  leg part may cycle at 36 % of its design value if the cycle only pulls and 15 % if it ever pushes. No test point read lies
  beyond 1e6 cycles; adr-0019 asks for 5e7 and 1e8.
- **Cost:** 50 coupons per laminate, 40 per forged wall thickness; a 50 kN frame (with small strips for fibre-rich laminates) or
  100 kN.
- **A room-temperature laminating resin leaves no thermal margin** (limit at most 19 to 26 C). The recipe needs a post-cure.

Decisions for Joe: see Questions. What would change the conclusion: hand-layup scatter above about 15 % (the 99 % class is then
starved whatever the coupon count); a shear or two-axis test that the fibre-strain check gets wrong; fatigue data past 1e6 cycles
steeper than the lines; raw source files disagreeing with the web summaries every number here came through.

![How close each rule comes to published tests](package/figures/summary.png)

(Summary picture: 90 % coverage, laminate rows scored with a separately measured compression modulus; see C18 for the rest.)

![A bigger hole is weaker than the coupon's hole says](package/figures/holes.png)

## Results, ranked

r = measured average strength / predicted. Below 1.00 unsafe, above 2.0 more than twice too careful. Design values at 90 / 95 /
99 % coverage, published coupon counts.

| # | rule | cases | average values | design values | status |
|---|---|---|---|---|---|
| 1 | Laminate, own coupons, strain along fibres (D6) | 24, its own coupons | 0.95 to 1.04 | 1.09 to 1.21 / 1.13 to 1.29 / 1.20 to 1.49 | adopted; not tested on an unseen load |
| 2 | Hole, two reads (D6c) | 4 hole sizes, one laminate, tension | 1.00 to 1.10 | 1.17 to 1.59 over all coverages | adopted |
| 3 | Forged, plain and notched strips, net section (D7) | 21 | 0.90 to 1.30 (3 below 1) | 1.13 to 1.62 / 1.19 to 1.76 / 1.31 to 2.09 | adopted; 9 compression cases not blind |
| 4 | Hardest laminate stands in for softer ones (D6e) | 16 | 0.88 to 1.88 (5 below 1) | 1.02 to 2.38 / 2.54 / 2.91 | stopgap only |
| 5 | Fatigue lines (D8) | 8 points that failed or may have | fitted: 1.05 to 1.27 | | adopted for want of better; weakest part |
| 6 | Fibre strain from a one-direction strip | 6 | 0.77 to 1.08 (5 below 1) | 4 of 6 below 1 at 90 % | rejected, unsafe |
| 7 | First ply failure, Tsai-Wu | 12 | 0.87 to 2.60 (3 below 1) | 1.01 to 3.76, 7 above 2 | rejected, wasteful |
| 8 | Full peak stress at holes | 12 laminate, 14 forged | 1.45 to 2.11; 1.79 to 3.24 | 1.71 to 2.57; 2.14 to 4.31 | rejected, wasteful |
| 9 | Coupon's open-hole value for any hole size | 3 bigger holes | 0.75 to 0.86 | below 1 on 2 of 4 at 90 and 95 % | rejected, unsafe |
| 10 | One strain cap for every life (G2) | 8 | 2.5 to 4.5 | | rejected, wasteful |

Scorer S3 and S4 (C12, C13, C19): the adopted laminate rule measures 6 things per laminate, 3 of them with strain reading or a
compression fixture, against 9 and 7 for first ply failure; usable share of the average at 10 coupons and 10 % scatter is 76 /
71 / 60 % at the three coverages.

## What failed and why

- **First ply failure.** The weak transverse ply value and its large scatter govern; the laminate carries on long after.
- **Fibre strain.** A laminate with many plies along the load fails in compression at a lower strain than a one-direction strip
  or a softer laminate does. The same effect makes a softer laminate's coupons unsafe for a harder one (up to 41 % too much).
- **My first hole rule.** I scored a nominal rule and wrote a point-wise check; with the hole in the model it counted the hole
  twice (Athena, round 1: r up to 4.99). The hole-size series then showed the coupon value itself is unsafe for bigger holes.
- **Plain-coupon rule for forged carbon in compression.** Unsafe at every compression hole (0.78 to 0.96); hence the notched strip.
- **A fitted hole distance carried between laminates.** 0.71 to 1.12 mm over eight fits; carried across it predicts up to 21 %
  too much. Kept only inside one laminate.

## What looked promising, and the next check

- The stand-off hole read. Next check: one open-hole compression strip with a second hole size, and one laminate that is not
  quasi-isotropic (both are optional coupons in the plan).
- The fibre-strain check under shear or two-axis load: argued, not scored. Next check: a +-45 strip from the first panel.
- The fatigue lines: three open-hole strips cycled at the allowed share for 1e6 cycles, then pulled (plan, last section).
- The forged rule in compression: a forged data set that did not shape it. None found; Joe's own F2 and F4 strips are the test.

## Cost of each negotiable item crossed

- **Failure criterion** (negotiable): no ply criterion at all. Cost: every structural laminate needs its own 50 coupons; a new
  laminate cannot be checked from ply data. The stand-in rule softens that at up to 2.4 to 2.9 times too careful.
- **Knock-down factors** (negotiable): design value = average x (1 - k x scatter), scatter never below 6 %, coverage by
  adr-0019's two reliability classes. Cost at 10 coupons and 10 % scatter: 29 % of the average in the 95 % class, 40 % in the
  99 % class, before the factor 2.
- **Coupon types and count** (negotiable): 5 laminate types and 4 forged types, 10 each from 3 panels. Cost: 50 and 40 coupons,
  loads up to 46 kN (71 kN for a fibre-rich laminate on standard strips, 54 kN forged).
- **Frozen items:** none crossed. adr-0019's metal factors are unchanged and reused (2 static, 1.5 fatigue); adr-0019 is not
  edited; own tests only (adr-0021 D6b) is kept. Athena noted that the stand-in rule D6(e) sits close to "only its own tests" and
  read it as not a crossing, since the coupons are still Joe's own process.

Levers found (for `docs/levers.md`; not added from this branch, which stays in its own paths; none pulled):

| lever | now | what relaxing it buys | what it costs | source |
|---|---|---|---|---|
| Reliability class for carbon members | 99 % legs and pelvis, 95 % elsewhere, as for metal | One 90 % basis: usable share 76 % instead of 60 % of the average (10 coupons, 10 % scatter) | adr-0019's own reason for 99 %: one robot, no spare | C12 |
| Working life for carbon members that see compression | 5e7 and 1e8 cycles (adr-0019 D2) | At 1e6 cycles the allowed share is 27 % of the design value instead of 15 % and 13 % | A real cycle count per member, or a part that is replaced on schedule | C11 |
| Scatter floor | 6 % | A 4 % process keeps 5 to 8 points more of its average at 10 coupons | The floor guards a small sample that looks better than it is | C12 |

## Findings outside the gates

- A room-temperature laminating resin has no thermal margin: dry glass transition onsets 46.7 to 53.9 C for one common resin's
  four hardeners, less the 28 C margin (which is meant below the wet value) gives at most 18.9 to 26.1 C (C14).
- A maker's flexural strength for forged carbon is 1.67 times its tensile strength; a bend test alone overstates a wall (C10).
- No published scatter for hand or wet layup was found; one paper puts wet layup at 58 to 76 % of autoclave prepreg (C14).
- Bought tubes and plates on a "typical" value: 63 % of the printed number in the 95 % class; not usable in the 99 % class (D10).

## Questions (each answerable in a sentence)

1. Take the draft as the direction for adr-0019's carbon sections, staying proposed until the first coupons exist? Recommended: yes.
2. Carbon on adr-0019's 95 and 99 % classes, or one 90 % basis? Recommended: keep the classes; it costs 16 points of usable
   strength on legs and pelvis.
3. Coupon testing: buy a frame now, or send the first panel's coupons (4 per type) to a lab to learn the scatter first?
   Recommended: lab first; the scatter decides whether 10 coupons per type is enough and what frame is worth buying.
4. Run a PC job to pull the raw source files and check the web-summary numbers (NCAMP tables, Feraboli, AR-01/24, the Bristol
   hole series)? Recommended: yes, before the draft is accepted.
5. Should carbon fatigue carry its own scatter factor, as adr-0019 gives metal a reliability factor? Recommended: leave open
   until a fatigue data set with scatter is read; the lines are already an envelope.

## My mistakes

- Scored a nominal hole rule and wrote a point-wise one (round 1), then wrote a strain read and scored the stress form (round 2).
- Quoted 90 % coverage scores for a method that prescribes 95 and 99 % (round 1).
- Wrote "overpredicts by" as 1 - r in four places; frame size below my own largest load; dropped the proposal's shear check, S3
  and G2 without saying so (round 1).
- Applied a wet-glass-transition margin to dry onsets and used 2 of 4 hardener entries (round 2).
- The plan did not measure the compression modulus my scores used (round 2), nor any forged modulus (round 3).
- Counted the non-blind forged cases as 6, then 5; they are 9 (rounds 2 and 3).
- P1 estimate that a quasi-isotropic coupon transfers to other laminates held in tension only.

## Models, rounds and clock

Daedalus: Fable. Athena: Sonnet, a fresh subagent each round, prompt from `fy agents package` passed verbatim, three rounds (the
cap). Three Opus helpers read the sources in P2 with one shared schema. P1 about 30 min; P2 and P3 together about 165 min of a
180 min budget. `fy agents verdicts`: cap after 3 rounds. Corrections made after review 3 (`responses/response-3.md`) are not
refereed.

| Round | Upheld | Weakened | Refuted | Untested |
|---|---|---|---|---|
| 1 (16 claims) | 9 | 5 | 1 | 1 |
| 2 (20 claims) | 13 | 6 | 1 | 0 |
| 3 (20 claims) | 16 | 2 | 1 | 1 |

The refuted claim in all three rounds is C15, the draft text itself: each round found errors in how the method was written
down, fewer and smaller each time. Round 3's were a missing strain reading on the forged coupons, two percentages quoted from
the wrong scoring, and three wrong sentences in the coupon plan.

## Athena's final verdicts (round 3, unedited)

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun: 24 laminate and 23 forged cases, none skipped. |
| C2 | upheld | Rerun: theory/measured modulus 0.961 to 1.048 over 12. |
| C3 | upheld | Rerun: Tsai-Wu 0.87 to 2.60 average (3 below 1), 1.01 to 3.76 design (7 of 12 above 2); max-stress 0.97 to 3.02. |
| C4 | upheld | Rerun: one-direction strip 0.77 to 1.08 (5 of 6 below 1), design 4 of 6; cross-ply-backed 0.83 to 1.37 (7 of 12), design 3. |
| C5 | upheld | Rerun: 0.95 to 1.04 average, 1.09 to 1.32 design, 1.09 to 1.21 with one modulus; circular, as stated. |
| C6 | upheld | 0.87 to 2.90, three below 1.00 (MTM45-1 tension), reproduced. |
| C7 | upheld | (a) to (d) reproduce at 90 %; they use a separate compression modulus, so (b) is milder than under the draft's rule (0.71 average, 0.81 design). |
| C8 | weakened | (a) to (d) reproduce; (e) is self-contradictory: its "12 holes" blind set holds the 5 compression holes it calls not blind, and the notched coupon binds only in compression, so the new part of (c) has no blind test. |
| C9 | upheld | 25 strength CVs 0.03 / 0.08 / 0.19; 11 modulus CVs 0.05 to 0.19. |
| C10 | upheld | 500/300 = 1.67 and 192/257 = 0.75 against the entries; maker test marked indicative. |
| C11 | upheld | Rerun: slopes 0.094 / 0.070 / 0.051, classes 5/3/9, r 1.05 to 1.27, shares at three lives match; limits stated. |
| C12 | upheld | k-factor table recomputed: 0.86/0.76/0.65, 0.83/0.71/0.56, 0.76/0.60/0.40; published CV ranges match `basis.json`. |
| C13 | upheld | 45.8 / 30.0 / 20.6 / 13.5 / 71.3 / 32.1 / 42.6 / 53.8 / 46.5 kN and 3.7 mm reproduce. |
| C14 | untested | "Not found" statements cannot be checked from the package; wet-layup, void, margin and four Tg onset numbers match their entries (limit 18.9 to 26.1 C), sources not opened. |
| C15 | refuted | Coupon plan records no forged strain though D7(e)/D9.1 need the modulus; D6(e) gives 34 %/18 % where its own rule gives 41 %/23 %; "54 % ... below or at 50 %" is false; "6 to 10 points"/"4 to 5" false; no claim ids in the coupon plan. |
| C16 | weakened | Table reproduces (15/15/14, 15/14/12, 21/21/19, 4 of 4); but 9 of 21 forged cases are not blind, not 5, and the other 12 are identical to the approved F1. |
| C17 | upheld | Rerun: d0 0.56/0.66 mm; nominal 1.10, 0.86, 0.76, 0.75; stand-off 1.024/1.001/1.031/0.86; combined design 1.17 to 1.59; 0.95; 3.83/2.29/1.58. One QI laminate, tension, as stated. |
| C18 | upheld | `coverage.json` reproduces every listed figure; the one-modulus rows lack n = 10 (my run: max 1.54 and 2.70, none below 1). |
| C19 | upheld | Counts re-derived from their `why` lists (9/7/3, 6/5/2, 6/3/2, 7/4/2, 5/3/2); they are `[design]`; the forged modulus it counts is missing from the plan (C15). |
| C20 | upheld | Rerun: r 2.5 to 4.5 at 8 points; G1/G2 3.2, 2.0, 2.7, 1.15, 2.6, 1.0. |
