# dg-005-spine-column: referee review 3 (Athena)

Commit 0eaedf7. Scratch copy only. I read the ticket, proposal, claims, scripts, data, tests, and reviews 1 and 2 (they sit beside this file). I read no notes, ledger or branch.

## What I ran

- Copied `package/data/` aside, then reran `audit.py`, `candidates.py` and `levels.py --mesh-dir <absolute path>`. `diff -rq` against the copy shows no differences. Every number in `data/` reproduces byte for byte. The meshes ship in `inputs/meshes`.
- `pytest tests`: 24 passed (33.6 s). The tests check rolling stiffness and pivot instability against exact rolled geometry, and the level extraction.
- Hand checks:
  - 142.7 / 0.05 = 2854 N.
  - Edge strain, tilt only: 20 mm x 0.1745 / 10 mm = 34.9 %. Doubled by the squeeze that keeps the edge closed: 69.8 %.
  - 108 N m/rad = 1200 N x 30^2 mm^2 / 10 mm. With the 4054 N column load it is 365.
  - 59.5 N m / 6.9 mm is about 8.6 kN.
  - C28: 69.9 + 20.1 = 90 deg, and record 0049 line 21 gives the lumbosacral flexion limit as 69.9 deg.
  - Friction over 60 deg of wrap at mu 0.1 is exp(-0.105) = 0.90. That is the right order for the claimed 6.5 to 18.5 % over a full bend and twist.
- Re-derived C30's "skin over the stop". In `data/candidates.json` it is skin depth of the two tips (committed `data/skeleton/spine_column.json`, 7.4 to 12.9 mm at T9 to L1) plus the stop's distance ahead of the tip line. The junction rows read 17.1, 26.9, 27.7 and 30.8 mm, which matches the claim. The stop sits 8.2 to 18.9 mm ahead of the tip line. L4/5 and L5/S1 come from the stale meshes.
- Spec against claims: the spec's counts (175 parts, 0.85 kg, 3100 N, 1200 N, 6.6 deg, 5.2 deg) match `claims.md`. I found no divergence.

## Findings against the ticket

1. **Round 2 findings 1 and 2 stay closed.** K1 has a share-matched baseline (C29), so K1 against K2b is a like-for-like comparison. K1 is "not disproven" only in PA12-CF. The package states that PETG fails at 2.6 to 3.9 kN (6.2 MPa against the 3.4 MPa sustained figure, whose 25 % fraction is `unsourced`).
2. **Round 2 finding 3 (visible cost) is now addressed in C29 and C30.** The package gives depths against memo 115's tip depths, and I reproduced them.
   - The ticket asks for this cost "where possible", and a number is now there.
   - It remains a geometric estimate. The skin is assumed to follow the tip line, and nothing is rendered.
   - The package says so and defers the check to the 3D model. This is acceptable for a spec.
   - The lumbar rows are unreliable (C27, stale 3 to 19 mm). The claim says so.
3. **C21 (one actuator per axis, frozen).** The package keeps one shaft per axis by adding a profiled pulley and a 2.0 mm sprung take-up.
   - The profile is fitted to 26 loaded holds, not to the pose space.
   - Reversal lost motion of 5.2 deg exceeds the 2.0 to 2.4 deg nod budget.
   - Lumbar crown geometry is stale.
   - This is disclosed, not settled. It is the weakest frozen-item argument in the package.
4. **Unsourced chains still carry C6, C7, C23 and C24.** These are the recalled Pearcy splits, the 0.5 to 1.0 deg joint backlash, the Huco rows "matched by order", the PETG 25 % sustained fraction, and facet positions from stale lumbar meshes. All are tagged. The arithmetic reproduces. A builder cannot rely on the inputs without the confirmations the package lists.
5. **C13 generality.** The headline is limited to "layouts tried": five lever layouts, three preloads, one cable pattern. The mechanism argument (tension x lever is the same on every level, while the load profile runs 0.40 to 0.80 across poses) is sound. Generality is argued, not tested. `moment_at` puts all mass above the thoracolumbar joint above every level. That is `[design]`, and it errs against the package's conclusion (it understates the mismatch).
6. **C16 "inside the doc's 2 to 3 deg".** The 2.01 and 2.36 deg figures are at K2b's 34.9 mm mean lever. At the preload-600 and pedicle-lever variants the PETG nod reaches 2.83 deg. That is still inside the band, but with little margin.
7. **Scorer s1 = 0 for K2b** is by construction (C12), which the claim says. The tests that can fail are s9 (C13) and the 25 % share test in C29. K2b fails the latter under load, and the package reports it.
8. **Frozen items.** I found no unmarked crossing. The lead build, the stop type and the twist drive are costed negotiables. The fitted skeleton is used as committed. Actuators are not chosen.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | Rerun matches data byte for byte: 2600 N, 4054 N, 6.33 mm, 7.25 deg; 2600/421 mm2 = 6.2 MPa against PETG 3.4 MPa, stated. |
| C2 | upheld | 57.7/142.9 = 0.404; 42.6/12.7 = 3.35; friction order checked by hand (exp(-0.105) = 0.90). The moment profile errs against the claim. |
| C3 | upheld | 34.9 % and 69.8 % hand-checked; fatigue correctly left untested. |
| C4 | upheld | 2854 N; 1.95 and 1.64 factors and 5.84, 0.84 deg reproduce from the script. |
| C5 | upheld | 8.0 and 13.3 deg, 25 d and 40 d, 12.9 mm flare and 0.73 reproduce. |
| C6 | weakened | Arithmetic reproduces; joint rows "matched by order" and backlash are unsourced. |
| C7 | weakened | Numbers reproduce (6.9, 12.6, 4.0 to 7.6 deg), but the lumbar flexion/extension splits are recalled Pearcy ratios. |
| C8 | upheld | Counting argument of 6 signals against 27 angles; 258 x sin 10 deg = 44.8 mm. |
| C9 | upheld | 1200 x 30^2 / 10 = 108 and 4054 x 900 / 10 = 365 N m/rad hand-checked. |
| C10 | upheld | 1.2 and 4.05 N m reproduce at the tagged mu 0.1; conclusion stated as `[design]`-conditional. |
| C11 | upheld | The 24 tests pass, including exact rolled-geometry checks to 1e-4. |
| C12 | upheld | Radii reproduce; the claim itself says s1 = 0 is by construction and points to C13. |
| C13 | upheld | 4.69, -8.9, 13/18, 6.37, 6.15, 6.69, 6.05, 4.09 and 5.65 deg reproduce; the headline is limited to the layouts tried. |
| C14 | upheld | 8.6 kN and 1.07 kN hand-checked; gaps reproduce. |
| C15 | upheld | Factors 5.4, 4.9 and 4.1 reproduce from the scaled 8.34 kN breaking load. |
| C16 | upheld | 0.79 + 0.32 + 0.11 mm over 34.9 mm = 2.0 deg; PETG 2.36 reproduces; margin to the band's 3 deg is thin at some variants. |
| C17 | upheld | Contact pressures reproduce from the script; 1.6 x yield is tagged `unsourced`; the 4200 MPa limit is cited. |
| C18 | upheld | 307/1200 = 0.26 against the sourced 0.16 greased steel. |
| C19 | upheld | Back cable factor 8.34/3.1 = 2.7; pattern verdicts reproduce. |
| C20 | upheld | Spring and preload figures reproduce and are tagged `[design]`; the pulley kinematics are not independently derived. |
| C21 | weakened | Numbers reproduce, but the profile is fitted to the loaded holds only and uses stale lumbar geometry. Reversal lost motion of 5.2 deg exceeds the 2.0 to 2.4 deg nod; one shaft per axis is kept by two added mechanisms. |
| C22 | upheld | 7.6 deg, 8.3 mm, 0.70 mm and 17.0 % reproduce. |
| C23 | weakened | Reproduces, but the facet loads (377 to 1050 N) rest on facet positions from stale meshes, with unsourced backlash and joint rows. |
| C24 | weakened | Stresses reproduce (2.7 and 10.2 MPa); the 25 % sustained fraction is `unsourced` and the 24 mm flange is `[design]`. |
| C25 | upheld | 175 parts, 29 kinds and 0.85 kg reproduce; the 150 g allowance is tagged. |
| C26 | upheld | T8/9 (292 mm, 194 parts, 2.23 to 2.63 deg) and T7/8 (318 mm, 213 parts, 2.45 to 2.90 deg) reproduce. |
| C27 | upheld | Offsets 3.0, 7.6, 13.9 and 19.1 mm reproduce; `levels.py` output is byte-identical. |
| C28 | upheld | 69.9 + 20.1 = 90 deg; the 57.1 deg column forward range reproduces. |
| C29 | upheld | The K1 share-matched baseline reproduces. The "changes no outer surface" wording is now backed by C30's depths. K1's PETG failure is carried through. |
| C30 | upheld | Junction fill depths reproduce (17.1 to 30.8 mm under the skin against tips at 7.4 to 12.9 mm). It is an estimate that assumes the skin follows the tip line, and the claim says so. Lumbar rows are flagged unreliable in the claim. |
| C31 | upheld | 112 mm x 3100 N = 347 N m (349 reported); 50 mm x 2011 N = 101 N m; the 25 d minimum is consistent with C5. |
