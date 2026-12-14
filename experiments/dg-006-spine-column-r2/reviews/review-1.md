# Athena review 1: dg-006-spine-column-r2 at 8b2415d

## What I checked and how

Scratch copy only. Read the ticket, the proposal and `package/claims.md` (33 claims). I reran, in dependency order, `reversal.py`, `column.py`, `leadcheck.py` (about 7 min), `twist.py`, `sheaf.py`, `dynamics.py` and `parts.py`. All ran clean and overwrote the package's `data/` files. I read the rerun JSON against the claim text.

I could not rerun two scripts:

- `levels.py` needs `inputs/meshes/`, which is not in the export.
- `carryover.py` needs the round 1 package `experiments/dg-005-spine-column/`, which is not in the export.

C1 and C2 therefore rest on the package's own `levels.json`, `carryover.json` and `fullres_check.json`. I read those but did not regenerate them.

### Reproduced

| Claim | Rerun number |
|---|---|
| C14 | L2 preload 882 / 1300 / 300 N, standing 2782 N, walking p95 nod 0.9707 sealed / 0.8536 unsealed, fails G4, G5 core_plate, G5 print_remaining |
| C15 | L1 preload 483 / 600 / 300 N, standing 1683 N |
| C4 | Nod table rows 24.51 / 0.76 / -2.05 / -1.33 deg |
| C23 | Joint angles 6.133 / 6.74 / 7.567 deg, slider stroke 3.677 deg |
| C5 | Walking-mode bounds 85.79 / 108.32 N m |
| C5 | B 4010 N and K 4684 N standing squeeze |

### Package-wide findings the claims do not carry

1. **Required deliverables are absent.**
   - The ticket's final product is `package/spine-design-spec.md`, `package/comparison.md`, `package/rig-plan.md`, `report.md` and the memo.
   - The package holds `claims.md`, `data/`, `scripts/`, `sources/`, `figures/` and `tests/`. Nothing else is present.
   - Part E (rig) and the ticket's D5 (serviceability, stringing procedure), D6 (per-part process and tolerance, prices) and D12 (noise) have no claim.
   - Neither G1 (in-house route per custom part) nor G3 is a claim. The G1 and G3 pass flags in `leadcheck.json` are hand-written strings (`"note": "...waits on its qualification", "pass": true`), not checks.
2. **Sourcing breaks the ticket's explicit instruction.**
   - The ticket says "Read primary sources in full ... Do not rely on a fetch tool's summary".
   - `sources/materials.md` states that every entry is `fetch-summary`, none is `pdf-text`, and table rows may be mis-aligned.
   - The decisive inputs all rest on that: PETG compressive yield 22.5 MPa, the Romeijn creep law (flexural, not compressive), the cable breaking load, the urethane strain limits and the U-joint ratings.
   - Creep: the 2.56 MPa long-term gate that fails every print is a `[design]` 1 % in 10^4 h criterion on a flexural law. That is a choice, not a source.
   - Urethane tan delta is unsourced ("derived/recalled"), yet the ticket asked for sourced loss factors.
3. **L2 is sized below G2 as the package itself reads G2.**
   - C5 says G2 as written (85.8 N m p95 bound) needs 3.7 to 4.7 kN standing squeeze.
   - The carried L2 sits at 2782 N, sized to G2 at the hold_pitch p95 (about 41 N m) plus a nod rule.
   - `carried.B_custom_core.also.g2_p95_85_8` shows 4167 N standing and a fail list that adds `G5 pivot_pressure` to the three in C14. Its walking nod is 0.59.
   - L2's "G2 pass" in `gates` is therefore against a bound a factor of two below the one C5 derives.
4. **The "nod" is signed, and the bar is met by cancellation.**
   - Full-solve nods are -0.53 / -1.33 deg, because the shape term (-2.05 deg on D) cancels stretch and squash.
   - The ticket's 3.0 deg bar is about the block's visible tilt. A negative result means the redistribution reverses the sign. The per-level errors (m1 up to 3.06 deg for L2, 8.50 deg for L1) are the real movement-likeness cost and are correctly reported.
5. **B was redefined.**
   - The ticket's B is a bought bored spherical plain bearing. C9 finds none fits, which is a valid disproof.
   - The carried L2 is `B_custom`, a milled aluminium dome in a milled POM cup that does not exist in the ticket's list. It also needs a new 6061 core tube with plates.
   - These are allowed under the negotiable list but the bought-B result is not what L2 is.
   - The POM contact pressure limit (10 MPa), the POM creep and the 6061 properties are `unsourced` / recalled.

## Per-claim notes

- **C1.** Not regenerable here (no mesh, `levels.py` untestable). `levels.json` is internally consistent. The T7 centre fails the decimated-mesh tolerance at 1.05 mm (disclosed). Verdict untested.
- **C2.** Needs round 1's package, which is absent. 9 + 12 + 10 = 31 adds up. The classification into "overturned" reads like narrative, for example C18's friction argument. Verdict untested.
- **C3.** Package itself says one resolved and four partly resolved. The ticket asked to resolve them with sources. Fetch-summary is not a resolution, and C6/C7/C24 stay unsourced. Weakened as a "resolved" statement.
- **C4.** Table rows reproduce exactly. The claim is correct that the lumped model is not the nod. Upheld.
- **C5.** Reversal modes reproduce, as do B 4010 N and K 4684 N. The claim cites `column.json` `design_points` / `gates` for "D_keyed 3696 N". My rerun gives D_keyed 4009.9 N and D_unbonded 3695.9 N there. 3696 is D_keyed_core in `leadcheck.json` (`also.g2_p95_85_8`, standing 3695.9). The citation is wrong, but the number exists elsewhere. The squeeze bound itself rests on an unsigned-peak bound (the ±peak assumption), which the package acknowledges. Weakened.
- **C6.** Dead-band and stiffness-ratio numbers are in `leadcheck.json` job2 and match in form. The claim "G2 as written is stricter than no lost motion" is an interpretation. Upheld for the numbers, not independently re-derived. I give upheld.
- **C7.** The strain limits are from `targets.json` elastomer rows (fetch-summary); the 60D row has a mis-aligned compression-set value (null) and a 0.05 static limit. Failure ratios 1.08 to 1.15 are close to the limits, so a source error of 15 % flips the verdict. I confirmed `every_level_passes` false on rerun. Weakened.
- **C8.** `column.json` / `leadcheck.json` structure present. The break-even 20 N m and 8.41 deg numbers I did not individually reproduce beyond C15's rerun. Weakened because the D_keyed 3696 / 4010 labelling is inconsistent (see C5).
- **C9.** Rerun gate B shows `passing_every_level: []`. The maker's axial-load ratios are fetch-summary. Upheld.
- **C10.** Pivot pressure and fit numbers are in `job5_custom_pivot`. The POM 10 MPa limit is unsourced and `[design]`, so the "passes pressure at r_p 12" result is untested against any real limit. The claim says "untested", which is honest. Weakened, since the limit is the whole finding.
- **C11.** Rerun K: G5 cable factor 1.557, peak stress 24.9 MPa. The tension swings (13952 / 2569 N) I did not recompute separately. The disproof route (mismatch cannot reach 0 with a crown) matches the ticket's rule 2. Upheld.
- **C12.** The ratio 0.57 and the lever lists reproduce (32.3 to 48.8 back; 18.4 to 27.8 front). Upheld.
- **C13.** Reproduced via C14 / C15 data (L2 3.06 loaded, L1 8.50 loaded). The "stiffer ring would not help" argument rests on the energy share from `dynamics.py`. Upheld.
- **C14.** The numbers reproduce. The claim omits that G2 is passed only at the hold_pitch bound, and at the 85.8 N m bound L2 needs 4167 N and also fails pivot pressure (package finding 3). Weakened.
- **C15.** Reproduces. Upheld.
- **C16.** Stresses on the aluminium core are from recalled properties, which the claim states. Plate stress 584 MPa at 3 mm is a thin-plate Kirchhoff estimate, a finding of the form "needs 4.36 mm". Weakened (unsourced aluminium).
- **C17.** The fetch-summary inputs and the `[design]` 1 % creep criterion decide every print verdict. Package discloses it. The claim "the correct property is compressive" is right. Weakened.
- **C18.** The retention numbers depend on a flexural creep law applied to compression, which the package marks unsourced. Weakened.
- **C19.** Cable factors reproduce (K 1.557, B 5.998). The 8.34 kN is a fetch-summary row; the ticket itself lists the 4 mm breaking load as `unsourced`. Weakened.
- **C20.** Stop loads (1346 / 1031 / 915 N) and stop stress 26.9 MPa reproduce from `remaining_print_loads`. Upheld.
- **C21.** Pulley and torque numbers reproduce (back 87.7, front 50.0, ratio 0.57; B shaft 114.3 N m, L2 113.4 N m). Upheld.
- **C22.** The twist likeness table is from `twist.py`; I rechecked only the cardan joint rows. Upheld.
- **C23.** The joint angles reproduce (6.13, 6.74, 7.57 deg), so the ticket's 4.3 deg is overturned. Two issues:
  - The claim says every sourced joint needs the canal opened about 5.1 mm. In the rerun US14 needs 11.5 mm and the lamina goes negative.
  - The rating comparison switches between a 16.9 N m twist load and a 27.3 N m drive torque.
  - The conclusion "no sourced joint fits and carries the torque" holds (US14 carries it at 1.16 to 1.24 x but does not fit). Ratings are fetch-summary and the basis is unstated. Weakened.
- **C24.** The 3-joint chain and the flexible-shaft radii come from `twist.json`. I did not recompute the 34.8 deg. Fetch-summary inputs. Untested.
- **C25.** The 2.63 to 14.20 x step ratios and kink angles are from `twist.json`. I rechecked the structure, not the tendon-kink geometry. Untested.
- **C26.** The spiral correction (27.4 % vs 46.7 % loss) is the claim's own derivation of the lead's hand check. The corrected wrap definition is plausible but not independently checked. Untested.
- **C27.** The base-yaw step 15.1 mm / 9.25 x in vivo follows `twist.json`. The crossed-roller moment rating is unsourced, and the ticket has ruled crossed rollers out as a joint family (the option here is a twist bearing, which is allowed). Untested.
- **C28.** Reruns of `sheaf.py` write `sheaf.json` and the key numbers in the claim (13.0 mm bore, zero length change) are consistent with the centre-route design. Connector sizes are unsourced. Upheld on passage geometry.
- **C29.** The shock claim (transmissibility 1.01 to 1.04) holds by construction (rigid taut tendons). The ticket asked for a sourced loss factor and the package's tan delta is `unsourced`. The reference 0.21 to 0.30 human value is a different quantity. Weakened.
- **C30.** The natural frequencies and the damping ratio of 0.005 to 0.007 rest on the unsourced loss factor and recalled eta. The package marks B and K yaw rows as lower bounds. Weakened.
- **C31.** The mass and part counts come from `parts.py`; I did not recompute them. The claim compares against round 1's K2b including a 150 g allowance. Weakened (apples to oranges, as the claim admits).
- **C32.** The walking-lock numbers come from `leadcheck.json` job1. 12.6 deg of side bend against 8.92 deg is plausible and the gap-block margins are listed. Upheld.
- **C33.** It is an accurate list of what is fetch-summary and what is unsourced, which is itself the finding of package finding 2. Upheld as a disclosure and nothing more.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | untested | levels.py cannot rerun (meshes not exported); levels.json read only, T7 centre fails its own tolerance at 1.05 mm |
| C2 | untested | carryover.py needs round 1's package, absent in the export; counts sum to 31 but classifications not rederived |
| C3 | weakened | the five weakened inputs are still fetch-summary or unsourced, so none is resolved as the ticket required |
| C4 | upheld | column.py rerun reproduces nod rows 24.51 / 0.76 / -2.05 / -1.33 deg |
| C5 | weakened | reversal bounds, B 4010 N and K 4684 N reproduce, but "D_keyed 3696 N" is D_unbonded's value in column.json (D_keyed is 4010 N) |
| C6 | upheld | leadcheck.json job2 dead-band and stiffness-ratio rows regenerate as quoted |
| C7 | weakened | fails reproduce but by 8 to 15 % over limits taken from a fetch-summary table with a mis-aligned 60D row |
| C8 | weakened | break-even 20 N m not reproduced separately, and D_keyed squeeze is labelled inconsistently (3696 vs 4010 N) |
| C9 | upheld | rerun gate B passing_every_level is empty; ratings are fetch-summary |
| C10 | weakened | pressure verdict hinges on an unsourced 10 MPa POM limit that the claim itself calls untested |
| C11 | upheld | rerun K cable factor 1.557 and peak print stress 24.9 MPa; mismatch cannot reach 0 |
| C12 | upheld | ratio 0.57 and the lever lists reproduce exactly |
| C13 | upheld | L2 3.06 deg and L1 8.50 deg loaded errors reproduce in leadcheck.json |
| C14 | weakened | numbers reproduce, but G2 passes only at the hold_pitch bound; at the 85.8 N m bound L2 needs 4167 N and also fails pivot_pressure |
| C15 | upheld | L1 preload 483 / 600 / 300 N, standing 1683 N reproduce |
| C16 | weakened | core stresses use recalled, unsourced 6061 properties; plate stress 584 MPa not independently checked |
| C17 | weakened | every print verdict rests on a fetch-summary compressive yield and a flexural creep law with a [design] 1 % criterion |
| C18 | weakened | retention percentages apply a flexural creep law to compression, marked unsourced |
| C19 | weakened | K 1.557 and B 5.998 reproduce, but the 8.34 kN breaking load is fetch-summary and the ticket lists the 4 mm row as unsourced |
| C20 | upheld | stop loads 1346 / 1031 / 915 N and 26.9 MPa pad stress reproduce |
| C21 | upheld | pulley radii 87.7 / 50.0 mm and shaft torque 113 to 114 N m reproduce |
| C22 | upheld | cardan_junction likeness rows regenerate from twist.py |
| C23 | weakened | angles 6.13 / 6.74 / 7.57 deg reproduce, but the 5.1 mm opening is wrong for US14 (11.5 mm) and the torque basis shifts between 16.9 and 27.3 N m |
| C24 | untested | joint-chain angle and flexible-shaft radii not independently recomputed |
| C25 | untested | single-joint step ratios and tendon-kink angles not independently recomputed |
| C26 | untested | corrected capstan wrap and quarter-turn tension not independently derived |
| C27 | untested | base-yaw step read from twist.json only; bearing moment rating unsourced |
| C28 | upheld | sheaf.py reruns clean; 13.0 mm bore through the tube and zero centre-route length change are consistent |
| C29 | weakened | transmissibility near 1 holds by construction, but the ticket's sourced loss factor is absent (tan delta unsourced) |
| C30 | weakened | natural frequencies and zeta 0.005 to 0.007 rest on an unsourced loss factor |
| C31 | weakened | mass and parts not recomputed; the round 1 comparison includes a 150 g allowance and a twist shaft that this round excludes |
| C32 | upheld | walking-lock and free-level numbers match leadcheck.json job1 |
| C33 | upheld | accurate disclosure list of fetch-summary and unsourced inputs, consistent with sources/*.md |
