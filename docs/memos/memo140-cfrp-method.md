STATE: base f7320da50374 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests not run | dirty yes

# Memo 140: how we prove a carbon fibre part is strong enough (Daedalus dg-011-cfrp-method)

Branch `claude/project-thread-5m7u3m`, cloud, no pull request (overnight rules). Daedalus on Fable, Athena on Sonnet, three
review rounds (the cap). The STATE line was taken with `fy state --no-run --no-build` before the final commit; only
`experiments/dg-011-cfrp-method/`, the ticket copy and this memo changed, so only the goal's own test file was run (11 passed).
Nothing here enters adr-0019 or anything else except through Joe and a Hephaestus brief.

## Decision summary

adr-0019 says carbon fibre needs a strength method of its own before any carbon part can pass a check. This run wrote that
method as a draft addition to adr-0019 (sections D6 to D10) and a list of the test strips ("coupons") it needs. It is ready to
steer the two recipe nodes. It is not ready to be accepted as a rule: no strip has been made or broken, and every published
number came through a web summary, not the original file.

What it means for Freyja:
- **A carbon laminate is proven by breaking strips of that same laminate**, not by calculating from single-ply data. Both
  textbook calculations failed against published tests: one wastes up to 3.8 times the strength, the other is unsafe by up to
  30 %.
- **The check on a part is simple:** from the FEA, take the stretch along each fibre direction and compare it with what the
  strips survived, less a margin for scatter, with adr-0019's factor 2. Holes get their own strip and a stated place to read.
- **Forged carbon gets its own strips at the part's wall thickness**, plain and with a hole. Reading the peak stress at a notch,
  as for metal, wastes 2 to 4 times the strength.
- **Repeated load is the weak part.** The rule is a cautious straight line through one published data set that stops at a
  million cycles; legs need fifty million.
- **A room-temperature resin will not do** near anything warm: the usable limit comes out at 19 to 26 C at best.

| Number | Value | Compared with |
|---|---|---|
| Recommended laminate rule: real strength over what the rule allows, 24 published strip sets | 1.09 to 1.21 (1.20 to 1.49 for legs and pelvis) | target 1.0 to 2.0; textbook first-ply rule 1.01 to 3.76 |
| Fibre-strain shortcut, cases unsafe | 5 of 6, up to 30 % too optimistic | target 0 |
| Hole bigger than the test strip's hole, read the simple way | 16 to 34 % too optimistic | read a fixed distance in from the edge: within +0.1 to +3 % |
| Forged carbon, recommended rule, 21 published strips | 1.13 to 1.62 | metal habit (peak stress): 2.14 to 4.31 |
| Share of its strength a leg part may see every step (5e7 cycles) | 36 % if it only pulls, 15 % if it ever pushes | no test point beyond 1e6 cycles |
| Strips to make | 50 per laminate, 40 per forged wall thickness | strength kept at 10 strips and 10 % scatter: 71 % (arms, torso), 60 % (legs, pelvis) |

Decisions for Joe, each with my recommendation:
1. **Take the draft as the direction for carbon in adr-0019, kept "proposed" until the first strips exist?** Yes. The recipe
   nodes can then name their tests.
2. **Should carbon answer to the same reliability classes as metal (95 % arms and torso, 99 % legs and pelvis)?** Yes, keep them.
   It costs 16 points of usable strength on legs and pelvis against a single 90 % basis, for the reason adr-0019 already gives:
   one robot, no spare.
3. **Buy a test frame now, or send the first panel's strips to a lab?** Lab first. Four strips per type from one panel show the
   scatter of your own layup, which no source gave and which decides everything else: the strip count, the frame (50 or
   100 kN), and whether leg parts in carbon are worth it at all.
4. **Run a PC job to fetch the original source files and check my numbers against them?** Yes, before the draft is accepted.

What would change the conclusion: layup scatter above about 15 % (leg and pelvis parts then keep under half their strength
however many strips are made); a test under shear or two-way load that the fibre-stretch check gets wrong (none was found to
score); fatigue data past a million cycles that falls faster than my lines; original files that disagree with the summaries.

![How close each rule comes to published tests](memo140-assets/summary.png)

Each bar is the range, over the published tests, of real strength divided by what a rule predicts. Left of the solid line a rule
is unsafe. Right of the dashed line it wastes more than half the strength. Blue feeds the rule with average strip results;
orange with the cautious value the method uses (drawn here at 90 % coverage; the legs' 99 % moves orange further right). Bottom
left: why 10 strips per type. Bottom right: the two fatigue lines and the grey region where nothing has been tested.

![A bigger hole is weaker than the coupon's hole says](memo140-assets/holes.png)

One laminate tested with five hole sizes. Orange: using the test strip's hole value for any hole. Blue: reading the stretch a
fixed distance in from the hole edge, which is what the draft now prescribes for larger holes.

## Findings

1. **Own-laminate strips are the only laminate route that was both safe and not wasteful.** Design value over measured average:
   1.09 to 1.21 at 90 % coverage, 1.13 to 1.29 at 95 %, 1.20 to 1.49 at 99 % (claims C5, C18). This is the rule on its own
   strips, so it shows only that the scatter margin covers the 5 % stiffness error of laminate theory (C2). No published case
   tests it under a load that is not along the strip.
2. **First ply failure (Tsai-Wu) is safe only with cautious inputs, and then 2.21 times too careful at the median, 3.76 at
   worst;** 7 of 12 cases above 2 at every coverage (C3).
3. **The fibre-strain shortcut is unsafe:** 5 of 6 cases on averages, 4 of 6 on design values (C4). A laminate with many plies
   along the load fails in compression at a lower strain than a softer one. For the same reason strips of a softer laminate
   must never stand in for a harder one (up to 41 % too optimistic); the reverse is safe but up to 2.4 to 2.9 times too careful
   (C7, C18).
4. **Holes.** The first draft did not say where the strain is read; with the hole in the model it counted the hole twice
   (Athena, round 1). A published series with holes of 3.2 to 50.8 mm then showed the strip's open-hole value is unsafe for
   bigger holes. Two reads now: hole left out of the model and the open-hole value, for holes up to the strip's hole (6 mm in
   the plan); hole in the model and the plain value read 0.56 mm in from the edge, for bigger ones. Together 1.00 to 1.10 on
   averages, 1.17 to 1.59 on design values (C17). One laminate, tension only.
5. **Forged carbon.** Own plain and notched strips, stress on what is left beside the notch: 1.13 to 1.62 at 90 %, 1.31 to 2.09
   at 99 % with the published strip counts (C8, C18). The notched strip was added after the plain-strip rule failed at every
   compression hole, so the compression half has no blind test; the 12 tension cases are blind (1.20 to 1.62). Published scatter
   3 to 19 %, median 8 %; thin (1.9 mm) strips 19 % (C9). A maker's bending strength is 1.67 times its tensile strength (C10).
6. **Fatigue.** share(N) = 1 - 0.06 x log10(N) for pull-only cycles, 1 - 0.10 x log10(N) once the cycle pushes, forged never
   above 0.40, then adr-0019's 1.5. The slopes are the smallest round values that keep 8 points of one data set safe (needed:
   0.051, 0.070, 0.094); 5 of those points are labelled failures, 3 are unclear; none lies past 1e6 cycles (C11). A single strain
   cap for all lives is safe but 2.5 to 4.5 times too careful (C20).
7. **Strips and frame.** 10 per type from 3 panels. Loads up to 46 kN for a balanced laminate on a 25 x 2 mm strip, 71 kN for
   one with half its plies along the load (32 kN on a 15 x 1.5 mm strip), 54 kN for a 38 x 4 mm forged strip (C13).
8. **Not found:** any scatter figure for hand or wet layup; fatigue data past 1e6 cycles; a woven-fabric data set with strips
   and laminates together; a shear or two-way load case with strip data; design-code factors (C14).

## Tolerances chosen, and why

- **Scatter floor 6 %** on every design value: the floor the aerospace handbook's rule appears to use (read from printed pairs,
  not from the rule's text). It stops a small sample that happens to look tight from being believed.
- **Confidence 95 %, coverage 95 or 99 %** by adr-0019's two classes; the scorer ran at 90 % as the proposal fixed, and every
  adopted rule is reported at all three.
- **10 strips per type, 3 panels:** from 6 to 10 buys 4 to 10 points of usable strength, from 10 to 18 another 2 to 5.
- **"Starved" below 50 %** of the average: my line for "fix the process, do not design on this".
- **Fatigue slopes 0.06 and 0.10, forged cap 0.40:** rounded up from the data, not tuned to a result I wanted; they are fitted,
  and the memo says so.
- **Hole read: three elements across d0; 6 mm strip hole; three hole diameters between holes:** my choices, no source.
- None of these was chosen by tuning toward a pass. adr-0019's 2 and 1.5 are untouched.

## Where everything is

- The method: `experiments/dg-011-cfrp-method/package/0019-amendment-cfrp-draft.md`. The strips:
  `package/coupon-plan.md`. Claims C1 to C20: `package/claims.md`. Report with the referee's final table: `report.md`.
- Scripts (`package/scripts/run_all.py` runs all), source extracts (`package/data/sources/`, 747 entries, all read through a
  summarising fetch), results (`package/data/results/`), tests (`tests/test_cfrp_method.py`, 11 passed).
- Reviews and my answers: `reviews/review-1..3.md`, `responses/response-1..3.md`.
- Levers found (reliability class for carbon, working life of carbon members under compression, the scatter floor) are listed in
  `report.md` for `docs/levers.md`; this branch stays in its own paths and did not add them. None is pulled.

## Questions for Joe

The four decisions above, and one more: should carbon fatigue carry its own scatter factor, as adr-0019 gives metal a
reliability factor? My recommendation: leave it open until a fatigue data set with scatter is read.

## My mistakes

- I scored one hole rule and wrote another, twice (rounds 1 and 2). The referee caught both.
- I quoted 90 % coverage scores for a method that prescribes 95 and 99 %.
- Four percentages were computed the wrong way round, a frame size was below my own largest load, and I dropped three things
  the approved proposal promised (a shear check, the usability counts, the strain-cap comparison) without saying so. All are
  now computed by script, corrected, or stated as dropped.
- I applied a temperature margin meant for a wet resin to dry datasheet values, and used two of four entries.
- The strip plan did not measure two stiffness values the method needs (found in rounds 2 and 3).
- The corrections after round 3 have not been seen by the referee.
