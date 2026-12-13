# dg-005-spine-column: referee review 1 (Athena)

Commit 656632f. Scratch copy only. I read the ticket, proposal, claims, package scripts, data and tests. I read no notes, ledger or branch.

## What I ran

- `audit.py` and `candidates.py` rerun: `data/` is byte-identical to the committed copy (`diff -rq`, no differences). Every number in `claims.md` that I looked up is in the JSON.
- `pytest ../../tests`: 23 passed (32 s). `test_rolling_stiffness_matches_exact_geometry` rebuilds the rolled-crown geometry independently of the closed form and agrees to 1e-4, so C11 is not circular.
- I hand-checked: 142.7/0.05 = 2854 N; edge strain 0.1745 x 20 / 10 = 34.9 % (69.8 % with the squeeze that keeps it closed, 27.9 mm for 25 %); 4 mm 7x19 break 8.34 kN = 4.69 x 16/9 (scaled from the sourced 3 mm row), so factors 5.4 / 4.9 / 4.1 reproduce; 2 mm break 2.08 / 2.854 = 0.73; front-rim 59.5 N m / 6.9 mm = 8.6 kN and strap 59.5 / 55.6 mm = 1.07 kN; flare 4 mm at 15 deg = 12.9 mm; K1 s9 tapered 6.05 deg, uniform 6.69 deg, K2b worst 4.69 deg in 13 of 18 cases.

## Findings against the ticket

1. **Ticket B2 is not delivered for the doc's concept.** B2 asks for a disc plan shape, thickness, pocket depth, hardness and material sized so each level's stiffness share matches in-vivo (within +/-25 %). C29 admits "a share-matched hard-disc set was not searched for". K1 was built from the "kindest" disc per level (least squash), so its 43 % share error is a property of that selection, not of the discs-in-pockets concept. The K1 vs K2b comparison (C13, C29) is therefore not a fair baseline. The claim that K1 "is not promising" is a conclusion about one disc choice.
2. **K2b's s1 = 0 is by construction.** Crown radii are set by R = c x lever / range (C12), then s1 is scored on the stiffness those radii give. This is a design equation, not a test. The test that could fail (C13, shares under load) fails for K2b: 4.69 deg worst level, level on a stop in 13 of 18 cases, -8.9 deg on an 8.9 deg junction range. C29's statement that K2b "meets the ticket's four tests as written" is true only because the disc-based tests (lift-off, edge strain) are vacuous with no disc and the share test is the construction. The package does flag the harder test as failed, which is honest. The ticket's "Promising" is only half applicable to K2b, so the lead is a negotiable crossing (disc material), costed in mass and parts (C25) but not in the visible difference under the skin.
3. **C16 internal inconsistency.** The claim text gives components 0.68 mm cable stretch, 0.28 / 0.46 mm print squash, 0.09 mm contact approach. `candidates.json` gives 0.79, 0.32 / 0.53, 0.108 mm. The 2.01 / 2.36 deg totals are what the script produces, but they come from dividing by the mean tapered back lever (about 35 mm, `lever_mean`), not the 50 mm used in A4 and for K1's 7.25 deg. The quoted components do not sum to the quoted angle at either lever. The totals reproduce, the stated parts are stale. The 2.01 deg also lands in the doc's own 2 to 3 deg range, so "K2b fixes the nod" amounts to a comparison with K1's squash, not with the doc's estimate.
4. **K1 preload vs printed strength.** C1 gives 2600 N as the K1 preload and C24 gives 3.4 MPa PETG sustained strength (the fraction is `unsourced`) with 2.7 MPa at 1200 N. At 2600 N the stress under the flange scales to about 5.9 MPa, above the sustained figure. The ticket's Disproven test ("without exceeding ... the strength of printed-filament vertebrae") is therefore not cleared for K1 in PETG, and the package does not say so.
5. **C13 "no layout" is overstated.** Five lever schemes, one cable pattern, three preloads were tried. Stop angles were not optimised and no stiffer-than-share layout was searched. The trend (6.37 / 5.65 / 4.69 / 4.09 deg) says the conclusion probably holds, but "no layout" is not tested.
6. **Unsourced chains.** Pearcy flexion/extension and lateral splits (C7), joint backlash 0.5 to 1.0 deg (C6), the Huco rows "matched by order; confirm" (C6), PETG sustained fraction (C24), moment interpolation from the model's two trunk joints with all mass treated as above every level (`[design]`, C2 and every s9 number; this overstates upper-level moment, which narrows the mismatch, so C2 is conservative). All are tagged; they weaken C6 and C7, whose verdicts rest on them.
7. **Stale lumbar meshes (C27).** Body centres 3.0 to 19.1 mm off at L2 to L5. Level sizes (disc depth, pitch, canal) for the lumbar levels, and everything that scales with them (crown radii, flare, squash, shaft fit, spinous gaps), carry that error. The package says so; I note that C12, C14 and C23's lumbar numbers are first-cut only.
8. **Frozen items.** "One actuator per axis": C21 finds one stepped pulley cannot hold the forward/back pair (idle tendon 3.1 mm short to 7.1 mm long). The package gives no resolution that keeps one actuator per axis, so the frozen item is not shown to be met for K2b. The spinous stops (frozen as extension stops and visible anatomy) need gaps of 0.70 to 3.94 mm against fitted gaps of 3.3 to 13.8 mm and a 2.6 mm overlap (C14): a departure from the fitted shapes with no spinous-tip depth cost in the claims. Printed vertebrae, T1 to T9 rigid and the four zones are respected.
9. **Minor.** Governing moment is 142.7 N m in the preamble and 142.9 N m at L5/S1 in C2 (interpolation). C4 says the doc's 2400 N check has a factor of 1.64 on break; 1.64 is at 2854 N (4.69 / 2.854), and 2400 N gives 1.95. The conclusion is unchanged.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun reproduces 2600 N, 4054 N, 6.33 mm, 7.25 deg (6.33/50). Caveat: 2600 N exceeds the 3.4 MPa PETG sustained figure (finding 4). |
| C2 | upheld | 57.7 / 142.9 = 0.404; residual 42.6 N m = 3.4 x 12.7 reproduces; moment profile is a `[design]` interpolation that errs conservative. |
| C3 | upheld | 34.9 % and 69.8 % and 27.9 mm hand-checked; fatigue correctly left untested. |
| C4 | upheld | 2854 N and 0.84 / 2.46 deg reproduce; the 1.64 factor is at 2854 N, not 2400 N (finding 9). |
| C5 | upheld | 8.0 / 13.3 deg and 25 d / 40 d reproduce; 12.9 mm flare hand-checked. |
| C6 | weakened | Fit arithmetic reproduces but rests on catalog rows flagged "confirm" and unsourced backlash. |
| C7 | weakened | Numbers reproduce, but the lumbar splits come from recalled Pearcy ratios (`unsourced`). |
| C8 | upheld | 6 signals against 27 angles is a counting argument; the 45 mm shift reproduces. |
| C9 | upheld | N r^2 / gap = 108 N m/rad hand-checked (1200 x 900 / 10); against 17.9 and 238 reproduces. |
| C10 | upheld | 1.2 / 4.05 N m reproduce at the tagged mu 0.1; the conclusion is tagged `[design]`. |
| C11 | upheld | Independent exact-geometry test agrees with N(R - gap/4) to 1e-4. |
| C12 | weakened | s1 = 0 is by construction (finding 2); radii depend on stale lumbar sizes (finding 7). |
| C13 | weakened | Numbers reproduce (4.69, -8.9, 13/18, 6.05, 6.69, 4.09), but "no layout" is not searched (finding 5). |
| C14 | upheld | 8.6 kN and 1.07 kN hand-checked; gap figures reproduce. |
| C15 | upheld | Factors 5.4, 4.9, 4.1 reproduce from the 8.34 kN 4 mm figure, scaled from the sourced 3 mm row by d^2. |
| C16 | weakened | Totals 2.01 / 2.36 deg reproduce but the quoted components differ from the script (0.79, 0.32 / 0.53, 0.108 mm) and use a 35 mm lever (finding 3). |
| C17 | weakened | Pressures reproduce, but they use a `[design]` equivalent radius and cite no allowable contact stress for "must be hardened". |
| C18 | upheld | 307 N / 1200 N = 0.26 reproduces; 0.16 greased friction sourced. |
| C19 | upheld | One back cable factor 2.7 (8.34 / 3.1) hand-checked; other pattern verdicts reproduce. |
| C20 | upheld | Reproduces from the script; spring and droop figures are tagged `[design]`; I did not independently derive the pulley kinematics. |
| C21 | upheld | Reproduces; it is a finding against the frozen one-actuator rule that the package does not resolve (finding 8). |
| C22 | upheld | 7.6 deg and 8.3 mm reproduce (flare uses kink + 2 deg); 50 mm minimum radius = 25 d / 2 for 4 mm. |
| C23 | weakened | Reproduces, but the facet loads 377 to 1050 N depend on facet positions from the stale lumbar meshes and are not checked against facet strength. |
| C24 | weakened | Stresses reproduce; the 25 % sustained fraction is `unsourced` and flange size is `[design]`. |
| C25 | upheld | 176 parts and 0.85 kg reproduce; the 150 g allowance is tagged `[design]`. |
| C26 | upheld | The T8/9 and T7/8 variants reproduce (292 and 318 mm, 196 and 216 parts, nod 2.23 and 2.45 deg lower bound). |
| C27 | upheld | Offsets 3.0 to 19.1 mm are what `levels.json` reports; the staleness is disclosed. |
| C28 | upheld | 69.9 + 20.1 = 90 deg and the 57.1 deg column range reproduce. |
| C29 | weakened | K1 baseline not share-matched (finding 1), K2b "meets the tests" is by construction (finding 2), K1 preload vs print strength unstated (finding 4). |
