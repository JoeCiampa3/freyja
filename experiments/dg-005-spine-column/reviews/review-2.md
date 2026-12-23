# dg-005-spine-column: referee review 2 (Athena)

Commit c7e25fd. Scratch copy only; I read the ticket, proposal, claims, package scripts, data, tests and review-1 (it sits beside this file). No notes, ledger or branch read.

## What I ran

- `audit.py` and `candidates.py` rerun in the scratch copy: `data/` byte-identical to the committed copy (`diff -rq`, no differences).
- `levels.py --mesh-dir <absolute path>` rerun: `data/levels.json` byte-identical (`cmp`). The documented relative path `../../inputs/meshes` fails when run from the scratch root (it resolves outside it); it works with an absolute path. Minor.
- `pytest tests`: 24 passed (33 s).
- Hand checks: 142.7/0.05 = 2854 N; 42.6/12.7 = 3.35; 2600 N/421 mm2 = 6.2 MPa; 4 mm 7x19 break 4.69 x 16/9 = 8.34 kN, so two cables over 3100, 3411 N give 5.4, 4.9 and one over 2011 N gives 4.1; 4.69/2.4 = 1.95, 4.69/2.854 = 1.64; 2.08/2.854 = 0.73; 258 mm x sin 10 deg = 44.8 mm; 108 N m/rad = 1200 N x (30 mm)^2 / 10 mm; bottom-three side bend 5.7+4.3+2.6 = 12.6; 59.5 N m / 6.9 mm = 8.6 kN; 1752/1.6 = 1095 and 1119/1.6 = 699 MPa; K2b `s8_parts_mm` 0.79 + 0.32 + 0.108 = 1.218 mm over the 34.9 mm lever = 2.00 deg.
- Independent Hertz recomputation of C17's contact pressures (sphere on flat, E* = 115 GPa, R = sqrt(R_flex x R_side) from `levels`): preload 463 to 1111 MPa against the script's 464 to 1119; peak 724 to 1740 against 727 to 1752. Differences under 1 % except L5/S1 (705 against 729, 1104 against 1142; the script evidently uses a slightly different radius there). Conclusion unchanged.
- C16 text was stale in round 1 and now matches the JSON. C4's factor of 1.95 at 2400 N and 1.64 at 2854 N is fixed. C1 now says 2600 N exceeds PETG's sustained figure. C13 now says "none of the layouts tried". C12 now states s1 = 0 is a design equation. Round-1 findings 2, 3, 4, 5, 9 are closed.

## Findings against the ticket

1. **Ticket B2 baseline (round-1 finding 1) is now addressed.** K1 has a share-matched set (C29: 90A to 95A, 5.9 to 17.5 mm, share error 25 % uniform lever / 18 % tapered, 6.80 mm squash, preload up to 3865 N). I did not re-derive the per-disc selection, but the JSON rows reproduce (squeeze to stay closed 2720 to 3865 N, strain 13.7 to 18.7 %). K1 vs K2b is now a fair comparison of discs that were each sized for the ticket's tests. The K1 tendon-squash nod (7.25 to 7.79 deg) is the discriminator, and it reproduces.
2. **Not disproven for K1 only in PA12-CF.** The ticket's Disproven test names printed-filament vertebrae. At 3865 N preload K1 stresses are above PETG's 3.4 MPa sustained figure (unsourced fraction) and PETG is the spec's first-cut print material for K2b. The package says so (C1); it is a real material crossing for K1 and not a gate K1 clears silently.
3. **"Changes nothing visible" (C29) is not shown.** C30 fills 8.3 to 12.9 mm gaps between spinous processes at the four junction levels and trims 5.6 mm at L1/2. The ticket asks for the visible difference under the skin to be quantified against memo 115's tip depths. The package argues the tips do not move and stops; the infill between processes is the visible anatomy (the processes are frozen as "visible anatomy"). The cost is not quantified (volume, surface depth, change in the groove profile). Lumbar values also rest on the stale meshes (C27: 3.0 to 19.1 mm off).
4. **Frozen "one actuator per axis" (C21).** The package keeps it with a profiled pulley and a sprung take-up (2.0 mm). That is one shaft per axis, but two extra mechanisms. The profile is fitted to the loaded holds in the case set, not the full pose space. Lost motion at a reversal is 5.2 deg, larger than the 2.0 deg nod it is meant to beat, and the number comes from lumbar crown geometry with stale positions. Disclosed, not settled.
5. **Unsourced chains still carry C6, C7, C23, C24.** Pearcy flexion/extension splits (recalled), joint backlash (0.5 to 1.0 deg), Huco rows "matched by order", the PETG 25 % sustained fraction, facet positions from stale meshes. All are tagged in the claims. They limit what a builder can rely on; they are not hidden.
6. **Moment profile.** `moment_at` treats all mass above the thoracolumbar joint as above every moving level (`[design]`). That overstates the moment at T9/10 (part of the thorax mass sits below it), so the mismatch in C2 and C13 is understated; the direction is conservative for the package's conclusion.
7. **C13 generality.** "The cause is general" is argued from five lever layouts, three preloads and one cable pattern; the claim's headline is properly limited to "tried". The mechanism argument (tension x lever on every level vs a load profile that changes pose to pose, 0.40 to 0.80) is sound; the generality is not tested.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun gives 2600 N, 4054 N, 6.33 mm, 7.25 deg; 2600/421 = 6.2 MPa above PETG's 3.4 MPa, now stated. |
| C2 | upheld | 57.7/142.9 = 0.404; 42.6/12.7 = 3.35; moment profile is `[design]` and errs against the claim. |
| C3 | upheld | 34.9 %, 69.8 %, 27.9 mm hand-checked; fatigue correctly left untested. |
| C4 | upheld | 2854 N, 1.95 and 1.64 factors, 5.84, 0.84 deg reproduce; the 1.64/1.95 misattribution is fixed. |
| C5 | upheld | 8.0 and 13.3 deg, 25 d and 40 d, 12.9 mm flare, 0.73 reproduce. |
| C6 | weakened | Fit arithmetic reproduces but rests on catalogue rows "matched by order" and unsourced backlash. |
| C7 | weakened | Numbers reproduce (6.9, 12.6, 4.0 to 7.6 deg) but lumbar splits are recalled Pearcy ratios, `unsourced`. |
| C8 | upheld | Counting argument 6 against 27; 258 x sin 10 deg = 44.8 mm. |
| C9 | upheld | 1200 x 900 / 10 = 108 N m/rad hand-checked; comparison figures reproduce. |
| C10 | upheld | 1.2 and 4.05 N m friction reproduce at the tagged mu 0.1; conclusion is `[design]`-conditional and stated so. |
| C11 | upheld | Independent exact-geometry tests pass (24 passed), agreement to 1e-4. |
| C12 | upheld | Claim itself states s1 = 0 is by construction and names C13 as the real test; radii reproduce; lumbar values flagged first cut. |
| C13 | upheld | 4.69, -8.9, 13/18, 6.37, 6.15, 6.69, 6.05, 4.09 deg reproduce; wording is limited to the layouts tried; generality is an argument, not a test. |
| C14 | upheld | 59.5 N m / 6.9 mm = 8.6 kN and /55.6 mm = 1.07 kN hand-checked; gaps reproduce. |
| C15 | upheld | Factors 5.4, 4.9, 4.1 reproduce from the 8.34 kN scaled from the sourced 3 mm row. |
| C16 | upheld | Components now sum: 0.79 + 0.32 + 0.108 = 1.218 mm / 34.9 mm = 2.00 deg; PETG 2.36 reproduces. |
| C17 | upheld | Independent Hertz gives 463 to 1111 (preload) and 724 to 1740 MPa (peak), within 1 % of the script except L5/S1; 1.6 x yield is tagged `unsourced`, the 4200 MPa limit is cited. |
| C18 | upheld | 307/1200 = 0.26 reproduces against sourced 0.16 greased steel. |
| C19 | upheld | Back cable factor 2.7 = 8.34/3.1 hand-checked; pattern verdicts reproduce. |
| C20 | upheld | Spring, preload and droop figures reproduce from the script and are tagged `[design]`; pulley kinematics not independently derived. |
| C21 | weakened | Numbers reproduce, but the profiled pulley and take-up are fitted to the loaded cases only, rest on stale lumbar geometry, and 5.2 deg of reversal lost motion exceeds the nod budget; "one actuator per axis kept" is asserted. |
| C22 | upheld | 7.6 deg, 8.3 mm, 0.70 mm and 17.0 % reproduce; 50 mm = 25 d x 2 mm half-diameter rule as sourced. |
| C23 | weakened | Reproduces, but facet loads (377 to 1050 N) depend on facet positions from stale lumbar meshes, backlash and joint rows are unsourced. |
| C24 | weakened | Stresses reproduce; the 25 % sustained fraction is `unsourced` and the 24 mm flange is `[design]`. |
| C25 | upheld | 175 parts, 29 kinds, 0.85 kg reproduce; 150 g allowance tagged `[design]`. |
| C26 | upheld | T8/9 (292 mm, 194 parts, 2.23 to 2.63 deg) and T7/8 (318 mm, 213 parts, 2.45 to 2.90 deg) reproduce. |
| C27 | upheld | Offsets 3.0, 7.6, 13.9, 19.1 mm are in `levels.json`; levels.py rerun is byte-identical. |
| C28 | upheld | 69.9 + 20.1 = 90 deg; 57.1 deg column forward range reproduces. |
| C29 | weakened | K1 baseline is now share-matched and the figures reproduce, but "changes nothing visible" is unsupported given C30's 8 to 13 mm infill between processes with no visible-depth cost, and K1's PETG strength failure is only partly carried through. |
| C30 | weakened | Gap and fill numbers reproduce, but the ticket's required quantified visible cost (against memo 115) is argued not measured, and lumbar numbers use stale meshes. |
| C31 | upheld | 112 mm x 3100 N = 347 (349 reported) and 50 mm x 2011 N = 101 N m reproduce; 25 d pulley minimum is consistent with C5. |
