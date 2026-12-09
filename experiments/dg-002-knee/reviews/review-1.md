# dg-002-knee: review 1 (Athena)

Commit 44c15247631dad50e660811940f81aaeeba4d987. Read: ticket, proposal, package (claims.md, sources.md, all scripts, outputs), the repo records the claims cite (adr-0009, 0044, 0046, `data/falls/room.json`, `sim/runs/ENVELOPE.md`, `sim/benchmarks/gait_extract.json`, the catalog entries, `docs/agents/frozen.md`).

## What I ran

- `python -m pytest experiments/dg-002-knee/tests -q`: 7 passed.
- Re-ran a1, a2 (about 7 min), a3, a4_lever, a5_a6 in the scratch copy; `a4_thigh_fit` outputs were taken from the shipped json after checking the code. Every regenerated `out/*.json` is byte-identical to the shipped one (`cmp`, six files). So the arithmetic is reproducible from the shipped trials and cache.
- Not reproducible here: the trial arrays themselves (`emit_knee_trials.py` needs the PC's processed dataset). I checked them against what the repo commits instead. `sim/benchmarks/gait_extract.json` holds only summary stats (knee_left D max 96.46, p95 79.0). `ENVELOPE.md` knee_left maxima are 159.0 (1.4 m/s, A) and 174.9 (1.6 m/s, A). The package's pooled maxima are 159.0, 174.9, 82.8 and 96.5 (D), so they match; the right-limb p95 and max are pinned by the tests. The arrays are consistent with the committed rows but are a new stride-level file made on the PC. The ticket froze "the committed gait extract" as the walking data. I treat this as a flag for Joe, not a crossing: the summary stats match and no run was made in the cloud.
- Own probes: (1) in-line fit of RO100 lite and RI115-PH with and without the `[est.]` housing allowance; (2) speed sensitivity of the C10 reference drive on basis D.

## Findings that change verdicts

1. **C10 sits at the no-load speed.** The package's own output prints `max speed / no-load 1.00` for the RI85-PH reference; the json value is 0.9976. Scaling the knee speed by 1.05 (or 1.10) makes the envelope row `inf` (a sample beyond no-load cannot be met). u = 0.72 holds only because the fastest sample carries little torque. The claim lists the row values and not this margin. adr-0009 D4 marks the 48 V boundary provisional until the minimum bus voltage exists, and a few percent of sag removes the pass. The claim does not mention it.
2. **C10 and the ticket's "Fall" and "Demand" scoring.** The claim says only that no part lies in the fan. It names no stroke home, mechanism or cap, and no adr-0037 D5 load-path order. Promising item 3 asks for a named stroke home whose room holds s_res at a cap in the series. The stairs and sit-to-stand numbers are scaled by mass only (1.58 N m/kg and 1.0 N m/kg times 64.935 kg). The ticket asks for scaling to 170 cm and 65 kg, and the D basis itself uses a leg-length ratio. The stairs angle band (40 to 90 degrees) is a guess, as sources.md says. The pass is on basis D only; A fails at 1.37. That is allowed only if D is the recommended basis. No claim in the package makes the basis choice by "a check that can tell the two rows apart" (ticket, promising, load-basis part). C3 gives the A/D ratio of 1.41 and the subject spread. It does not give an independent source or a discriminating test. The ENVELOPE.md note that D is the sizing basis until the ankle gain is explained is the only support, and it is the same dataset. Walking-basis choice, recurrence class, bounded duration and share of powered time (adr-0009 D1, D5) per case, and the fall case's loaded path are required by the ticket and are not in any claim. They are untested here, not refuted.
3. **C12 is an artefact of the housing allowance and the grid.**
   - `kneegeom.housing` adds 5 mm wall each side and 24 mm of length for an outrunner. That is `[est.]` and carries no sensitivity.
   - With the bare catalog dimensions, the RO100 lite in line has margins of 7.3, 6.6 and 4.9 mm at stations 160, 200 and 240 (housed: 2.1, 1.2). The RI115-PH bare is 3.8, 3.0 and 1.2 mm; its housed 5.3 mm at station 100 is the only pass.
   - The trunnion grid runs only 160 to 240 mm above the knee, which is the top 160 mm of the thigh excluded. In-line housed margins at stations 100 to 120 are 7.7 to 5.2 mm for the RO100 lite. So "no screw-and-lever drive on the grid passes" holds for the grid as built. It does not support the wider reading that these motors cannot be placed.
   - The ticket's negotiable rule asks for each result with and without the hip volume. The grid applies a hip reserve of about 160 mm without saying so.
4. **C7 uses a maximum as a requirement.** N = 78.5 is the crank's best-angle ratio. A crank's ratio is lower at every other angle (C11 shows 24.5 to 53.4 for a similar crank). Multiplying p95 and maximum knee speed by the maximum N gives an upper bound on motor speed, not what the motor needs. The "legacy" parameters (RI70, 2 mm lead, 25 mm crank) have no source in the repo (grep of decisions, thread, roadmap and docs found none). The claim as written is an overstatement. The RI70's separate failure at its best fixed ratio (2.36 A, 1.32 D) is real (C6, C8).
5. **C5's scope sentence is wrong.** "For one entry only" is contradicted by the package's own table. With T_rep = peak, D-basis u is 0.57 (AKE90-8), 0.83 (AK10-9 V3) and 0.92 (AK10-9 V2). The AKE90-8 on A at 0.98 uses the `[est.]` stage efficiency 0.90.
6. **C9's conclusion is wider than its evidence.** The numbers reproduce (49.75 mm ray, 45.0 mm band, 21.8 and 35.8 mm cores, -5.2 mm at 10 kN, 50.64 vs 51.03 mm at the zero pose). The room.json inscribed-radius variant (41.68 mm) would be tighter, so the reading used is the generous one. "Approach A3 has no stroke home at any cap" holds for a radial linear layer between a hard core on the axis and the shell. adr-0044 D2 allows an arc, a hinged or split structure and a crushable shell. None was tried for the coaxial case. The flexed-knee rule is `[est.]`, as the claim says.

## Checks by number

- **C1 and C2.** The a1 output reproduces every cited figure (counts 594, 938 and 1038; 94.9 / 159.0, 67.3 / 82.8, 114.3 / 174.9, 80.6 / 96.5; speeds; RMS 25.5, 29.6, 20.3 and 23.4; angle ranges).
- **C3.** Ratios are 94.9/67.3 = 1.41 and 114.3/80.6 = 1.42. The exceedance counts are 147 of 938 and 193 of 1038 (18.6 %), over 14 and 11 subjects. All five largest A peaks at 1.6 m/s are AB15 left. The sentence "not a few bad strides" sits beside "the top five are one subject" and is a framing choice, not a contradiction.
- **C4 and C6.** The a2 table reproduces. AKE90-8 is 2.14 / 1.24 real and 2.00 / 1.15 lossless, linkage bound 1.86 / 1.06. AKH70-48 is 9.42 / 5.32 and AKH70-16 is 9.07 / 5.12. No geared entry is at or under 1 on either basis.
  - The rule applied (T_rep = T_cont for geared entries, T_mom for kits) is adr-0009 D6 and adr-0046 D1 as written. The catalog entries cite no repeated-peak rating.
  - Kits: RI115-PH 0.85 A / 0.49 D, RO100 lite 0.90 / 0.58, RO100 standard 0.97 / 0.72, RI100 0.69 D (1.22 A), RI85-PH 0.72 D (1.24 A), RO80 lite 0.95 D, RI70 2.36 / 1.32. The ideal variable-ratio bound for the AKE90-8 is 0.80 / 0.44, which passes. The package says no linkage can reach it.
- **C8.** All fourteen margins reproduce. RI85-PH at 4.14 mm and RO80 lite at 2.99 mm are inside one 2 mm voxel of the 5 mm line, so the oracle would call them marginal. Under the ticket's kill line (3 mm), RI85-PH, RO80 lite (2.99, 0.01 short) and AKE80-8 are not "disproven by the fit". The claim itself does not say they are; the conclusion in C9 rests on the stroke.
- **C10 and C11.** Every number in the claim reproduces (0.72, 0.64, 0.48, 0.44 on D; 1.37 on A; life 0.81; nut force 2497 / 3079 N; stroke 63 mm; margins 9.1, 7.2 and 12.5 mm; N 24.5, 53.4, 29.8 and 8.4). The torque and continuous torque by angle in C11 reproduce.
- **C13.** The station ranges match the json (RI85-PH in line 150 to 320; RI100 in line 150 to 200 and across 180 to 240; AKE90-8 across 180 to 260; AKH70-48 in line 170 to 310).
- **C14.** The tensions reproduce (1.5 x 114.3 / 0.0218 = 7.88 kN). The claim gives no cable rating, so the proposal's A5 kill ("a cable that cannot take the tension") is not scored. The numbers are arithmetic on C9's radius.
- **C15.** The u values and masses reproduce (0.95 D / 1.35 A; 1.51 kg against 1.36 kg). The CSG-25-50 limits (127 / 72 / 242 N m, 1.1 kg) came from a text extraction that sources.md says should be checked against the PDF. I could not check them. The comparison puts a no-housing reducer pair against a roll-up that includes 0.70 kg of `[est.]` housing and hardware. That is unequal, but the claim says "before any housing".

## Standard checks

1. Ticket parameters: the recommended basis, t = 5 mm, the 260 J / 10-20-40 kN series, factors and speeds are used as written. The knee range claimed (-6 to 147 degrees in the grid) covers the walking range. The 0.55 m drop-height sensitivity, which the ticket lists as negotiable, appears in no claim. The ticket's frozen 260 J is used.
2. Circularity: basis D is derived from the same Camargo trials that A reads. The package never checks either against an independent walking source. Loads and rows use the same trial arrays that choose the geometry grid.
3. Baseline fairness: A2 gives the geared units a free fixed ratio and the ideal bounds, which is fair. C15 compares unlike mass scopes, as above.
4. Frozen items: adr-0009, 0035 and 0046 as written; the shell t = 5 mm; the 260 J / series. No crossing found beyond the walking-data note above.
5. Citations: stairs and sit-to-stand rows are `[design]` from two papers read through text extractions; the screw catalog figures and the life formula are `[source needed]` as sources.md says. All other new numbers are tagged `[est.]` or cited. The legacy drive's parameters have no source.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | tests pass; a1 reproduces the cited ENVELOPE rows for both limbs by maxima and the right limb by p95; arrays not regenerable here and are a new stride-level file beyond the committed extract |
| C2 | upheld | all demand figures reproduced from a1 output and byte-identical json |
| C3 | upheld | 1.41 and 1.42; 147 and 193 exceedances over 14 and 11 subjects; AB15 left tops the five largest A peaks |
| C4 | upheld | a2 reproduces min geared u 2.14 A / 1.24 D, lossless 2.00 / 1.15, linkage 1.86 / 1.06, AKH70 9.42 / 5.32 and 9.07 / 5.12; rule is adr-0009 D6 and adr-0046 D1 as written |
| C5 | weakened | numbers reproduce, but "one entry only" is false: AKE90-8 0.57 D, AK10-9 V3 0.83 D and V2 0.92 D all flip; the AKE90-8 0.98 A rests on the `[est.]` stage efficiency |
| C6 | upheld | a2 reproduces every u and N listed, binding row envelope; RI70 2.36 / 1.32 |
| C7 | weakened | N = 78.5 is the crank's maximum, so 591 to 687 rad/s is an upper bound, not a need; the legacy lead and crank have no source in the repo |
| C8 | upheld | all margins reproduced; literal claim (below 5 mm) holds, but RI85-PH 4.14 and RO80 lite 2.99 are within one voxel and above or at the 3 mm kill line |
| C9 | weakened | 49.75 / 45.0 mm room and the 21.8 / 35.8 mm cores reproduce; "no stroke home at any cap" holds only for a linear radial layer, which adr-0044 D2 does not require, and the flexed rule is `[est.]` |
| C10 | weakened | every number reproduces, but motor speed is 0.9976 of no-load on the pass (5 % faster gives inf) and is not flagged; passes on D only; no stroke home, mechanism or load path named; stairs and sit-to-stand scaled by mass only |
| C11 | upheld | N 24.5 / 53.4 / 29.8 / 8.4 and torques 237 / 134 / 38 and 15 N m reproduced from a4_lever output |
| C12 | weakened | with bare catalog dimensions the RO100 lite fits in line at 7.3 and 6.6 mm (stations 160, 200) against 2.1 housed; the result rests on an `[est.]` +10 mm OD and +24 mm length allowance and on a grid that starts 160 mm below the hip |
| C13 | upheld | station ranges for RI85-PH, RI100, AKE90-8 and AKH70-48 match `out/a4_thigh_fit.json` |
| C14 | upheld | tensions 7.88 / 5.56 kN at 21.8 mm and 4.80 / 3.38 kN at 35.8 mm reproduce; the claim gives numbers only and scores no cable rating |
| C15 | weakened | u 0.95 D / 1.35 A and masses reproduce, but the CSG-25-50 limits are unchecked extracted values and the mass comparison sets a no-housing pair against a roll-up with 0.70 kg of `[est.]` housing |
