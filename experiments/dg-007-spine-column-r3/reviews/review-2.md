# Athena review 2: dg-007-spine-column-r3 at 7423799165ed

Referee: Athena (Sonnet). Judged against the ticket text, not the package's restatement. Scratch copy only.

## What I did

- **Reruns now work.** Round 2's code is vendored in `package/r2/`; no `experiments/dg-006-*` tree exists in the scratch copy, so C77 (runs without round 2's tree) is demonstrated by my runs. I backed up `package/data`, then reran, in order: `rom.py`, `materials.py`, `springs.py` (90 s), `spring_fit3.py` (139 s), `lead_column.py` (62 s), `twist_design.py`, `twist_fit.py --choice-only`, `bom.py`, `build_spring_model.py`, and diffed every json with a 1e-6 relative tolerance.
- **Not rerun:** `spring_room.py`, `detail.py`, `spring_fit2.py`, full `twist_fit.py` (about 12 min; the choice-only run only rebuilds from the saved `twist_fit.json`, so it is not an independent geometry check), `shoot_spring_model.js`. Claims that rest only on those are `untested`. `spring_fit3.py` reads the saved `spring_fit2.json`, so its reproduction does not validate spring_fit2.
- **Tests:** `pytest tests` 1047 passed, 15 skipped (135 s) before my reruns. After my reruns `test_claims.py` has 2 failures (below).

## Rerun results

- Identical (no numeric difference): `rom`, `materials`, `springs`, `twist_choice`, `twist_fit`, `bom`, `tolerances`, `spring_model_check`. `twist_design` differs only in a `case` label (frame 46 vs 154, `forward bend (return)` vs `forward bend`), no number.
- `spring_fit3`, `spring_set`, `lead_column` differ in 43, 12 and 8 leaves. The numbers match to 1e-3 (a tie flips one value by 0.001 deg). The rest are **worst-hold labels on exact ties**. The worst redistribution in `springs_off` and `best_buildable` is 14.63 / 20.39 deg in several holds at once (all stop-bound), and the rerun names a different hold: `side lean 30` where the package says `hang lean 30` (`reach lean 30` for `springs_off` on the other side of the tie). Two claim check lines then fail on my rerun: C6 (`worst_hold == "hang lean 30"`) and C8 (same). The package fixed the same float-noise problem for the C7 dead band by snapping, but not for these labels. The README's "run twice, no file changed" holds only on the author's machine and ordering. The numbers are reproducible, the labels are not.
- The headline numbers reproduce exactly: reference 5.4298 deg / 16.2144 mm (C1); stops only 14.01 deg / 37.22 mm and 3.815 deg dead band (C6, C7); stock set 11.07 deg / 27.94 mm (C8); `A1|invivo|1200` 9.47 deg / 29.02 mm, cable 4.06 (C14); the BOM total of 1169 parts and 2.076 kg (C57); the stock-set squeeze (C63).

## Findings against the ticket

1. **The "in-vivo" junction basis is still partly cadaver and unsourced.** The package now tags it `compilation` and gives a sensitivity: the forward floor at 75 deg lean is 0.95 deg (low limits), 6.62 (representative) or 11.79 (high limits), against the 5.4 target. The C3/C13/C14 headlines ("no spring set can clear the floor", "no setting beats 5.4/16 on the literature basis", 0.5511 share error at T11/12) rest on the representative values and an unsourced 60/40 flexion split. The package states this itself; the size of these conclusions is not established, so I weaken them. Side-bend results are in vivo and stand.
2. **The ticket's promising test cannot be reached, and the package says so.** `lead_column.json` `promising_part_a.pass` is false in all three cases, as C74 says. The fallback the ticket describes (memo 121's 5.4 deg with stops setting limits) is not reachable by buildable hardware: stops only is 14.01 deg (2.6x). That contradicts the ticket's fallback premise and is correctly reported as a finding.
3. **Two numbers for the stock set's dead band.** C8 and `spring_set.json` give 0.07734 deg; C72 and `lead_column.json` give 0.07777 deg for the same "stock that fits" set. Different pipelines (non-detailed and detailed column) and both fail the bar. Neither is wrong but the claims do not reconcile them.
4. **Round 2 basis A1 at 1600 N** (trade_curve[22]) beats 5.4 / 16 (4.42 deg / 13.36 mm, cable 4.51, walking sealed nod 0.9465) while missing the 25 % share gate by 0.0011 (0.2511). C13 words this correctly ("on round 2's basis some do"), but it means the ticket's reference is beaten on the basis the ticket was written on by continuous springs that do not fit (C21 to C25). The fit studies (`spring_room`, `spring_fit2`) decide that, and I did not rerun them.
5. **G5 bearing rating is fetch-summary.** 6805-2RS C0 = 3.15 kN (NSK product page). Static factor 3150/1973 = 1.597 against a [design] 1.5, so a rating 6 % lower fails. The ticket asked for sourced ratings; the package marks G5 null as written. Honest, but the ticket's twist "promising" is not shown. The 45 mm spacing is the least that passes this bar, so the chosen design sits exactly at the margin.
6. **Level choice rests on a self-set threshold.** T9/10 is rejected on a 0.23 mm rib gap against a [design] 1 mm rule (T9/10 would also take 6 deg of forward-back out of the column), plus the package's reading of "above the bend-tendon anchors". The ticket lists T9/10 as a candidate to score. It was scored, but the pass/fail line that decides it is the package's own. A 0.23 mm gap on meshes with a stated 1 mm accuracy is not distinguishable from T8/9's 1.94 mm by that accuracy alone, so "T9/10 fails" is not shown.
7. **Axis uncertainty drives the loads.** The T8/9 axis is derived with methods that spread 17.2 mm (larger than the 14.35 mm half-depth) and leans 11.8 deg. By my arithmetic the lean contributes about 12 N m of the 29.3 N m twist (60.6 N m bend x sin 11.8 deg = 12.4; 17.0 + 12.4 = 29.4). The tj cross-check (216 cases, 0.0005 N m) tests the load calculation, not the axis. No sensitivity of the bearing load or the 1.60 static factor to the axis direction is given. This is the check that would settle whether the 1.60 margin is real.
8. **Circularity.** The slider page is checked against the Python solver it was ported from (26 cases, 0.0 diff). This validates the port, not the physics (C4 says so). The loads check against the sim's `tj` rows is independent. The memo 121 reference reproduction (C1) is independent of the spring model.
9. **Frozen and deliverables.** Lead family kept; no crowns/discs; no crossed rollers; stock bearings; T1 to T9 rigid apart from the split; I saw nothing touching `tools/`, sim or Harmonia in the package. The "Joint limits" frozen item (model ranges from `freyja.xml`) is not discussed against the 30.9 deg joint range or the 32.9 deg stop; I did not check it. Present: spec, comparison, rom-table, bom, test-plan, spring-model.html (one literal range input; sliders appear to be built in JS; overlay toggle exists), twist-fit views. Missing from the export: `report.md`. The seven new levers (C11) are not in `docs/levers.md` (0 hits for bell crank, outrigger, custom-wound), which the ticket required ("add new levers with number and source"). BOM prices nothing; the ticket asked for prices where listed (disclosed).
10. **Sources.** Every maker item is `fetch-summary` or unsourced (C69). Cup allowables are `borrowed` (C49); UHMW pad long-term allowable is `borrowed` from POM's creep factor (C40). G1's one failure rests on a pocket tolerance the package labels a guess (C55). All disclosed; none is upgraded to a decision-grade source.

## Numbers I recomputed by hand

- C12: 0.5 x 144 N/mm x 9.5 mm^2 = 6.50 J (json 6.513); L4/5 over T9/10 = 6.513/0.6956 = 9.36.
- C14: cable 4.06/4.0 = 1.015, margin 1.6 %.
- C32 and C64: 33/30.9 = 1.068; 33/28.9 = 1.142; 24.9 + 4.0 = 28.9; 14.3 + 13.1 = 27.4.
- C33: 29.31/17.03 = 1.72; 1.5 x 29.31 = 43.97.
- C34: 3150/1973 = 1.597.
- C41: tube 25 x 16 mm, I = 15958 mm^4; bending at 90.8 N m = 71.1 MPa; shear from 44 N m = 17.2 MPa; von Mises about 77.7 against the package's 77.5 (the earlier mislabel is fixed).
- C42: 32.9 deg / 0.077 m = 427 deg/m.
- C6: 14.01 / 5.43 = 2.58.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | upheld | springs.py rerun: 5.4298 deg / 16.2144 mm, reproduced true; springs.json identical |
| C2 | upheld | rerun identical; worst cases are side lean (in vivo); claim hedges the junction basis itself |
| C3 | weakened | floor is 0.95 / 6.62 / 11.79 deg over the table's limits; size rests on a compilation and an unsourced 60/40 split; only direction holds |
| C4 | upheld | 26 cases 0.0 deg diff reproduced; validates the port against its own source, as the claim says |
| C5 | upheld | spring_fit3 rerun: verdict fallback, 4 levels not fitting, 888.6 g; depends on unrerun spring_fit2 and ratings fetch-summary |
| C6 | weakened | numbers reproduce (14.01 / 37.22 / 20.39 deg) but worst_hold label flips on a tie on rerun (side/reach lean 30, not hang lean 30); check line fails |
| C7 | upheld | lead_column rerun: dead band 3.815, 8 jumps, friction 3.788 and 1.85 deg hysteresis, ring 0.0 |
| C8 | weakened | numbers reproduce but worst_hold label flips on rerun (check line fails); G2 0.07734 here vs 0.07777 in C72 for the same set |
| C9 | upheld | spring_fit3 rerun identical on canal room 8.18 to 12.82 mm and front-stack overrun 19.17 to 40.22 mm |
| C10 | upheld | rerun identical: 5.076 deg / 16.29 mm, cable 2.84, net axial force zero |
| C11 | upheld | seven levers present in json; grep finds none in docs/levers.md as claimed (but the ticket asked for them to be added) |
| C12 | upheld | 0.5 x 144 x 9.5^2 = 6.50 J vs 6.513; ratio 9.4 |
| C13 | weakened | numbers reproduce; the "no setting beats it on the literature basis" half rests on the cadaver-weighted junction basis the claim itself flags |
| C14 | weakened | 9.47 / 29.02, cable 4.06 reproduce; the 0.5511 miss sits on the unsourced-split junction forward share |
| C15 | upheld | springs.json identical; standing 2848 N, spring change -87.8 to +65.6 N |
| C16 | upheld | springs.json identical; dead band 0.0, slack at 59.2 N m, stiffness 32.2 vs 65.4 N m/deg |
| C17 | upheld | springs.json identical; claim read and consistent with A1.coupling |
| C18 | untested | claim text not examined beyond json identity with the rerun |
| C19 | untested | sensitivity claim not examined beyond json identity with the rerun |
| C20 | untested | stock-match claim not examined beyond json identity with the rerun |
| C21 | untested | needs spring_room.py (not rerun) |
| C22 | untested | needs spring_room.py (not rerun) |
| C23 | untested | needs spring_room.py (not rerun) |
| C24 | untested | needs spring_fit2.py (not rerun) |
| C25 | untested | spring_fit2.py not rerun; the -934 N lift-off is not independently checked |
| C26 | untested | spring_fit2/detail not rerun |
| C27 | untested | spring_fit2 geometry not rerun |
| C28 | untested | compares two unrerun room studies |
| C29 | untested | A2 rejection rests on recalled strain limits per the claim; not examined |
| C30 | untested | A3 result not examined beyond json identity with the rerun |
| C31 | upheld | twist_design rerun identical: 17.2 mm method spread against 14.35 mm half-depth; claim is a statement of the spread |
| C32 | upheld | 33/30.9 = 6.8 %, 33/28.9 = 14.2 %; twist_design rerun identical |
| C33 | upheld | 29.31/17.03 = 1.72, 1.5 x 29.31 = 43.97; the 11.8 deg lean accounts for about 12 N m of it (finding 7) |
| C34 | weakened | 3150/1973 = 1.597 against 1.5 on a fetch-summary C0; a rating 6 % lower fails; ticket G5 requires sourced |
| C35 | untested | thin-ring factor uses an unsourced composite rule per the claim; not examined |
| C36 | weakened | T9/10 rejected on a [design] 1 mm rib rule with a 0.23 mm gap inside the meshes' stated 1 mm accuracy; and a package reading of the Frozen text |
| C37 | untested | full twist_fit.py geometry not rerun (choice-only rebuilds from the saved fit) |
| C38 | untested | rib cut volumes (4698 mm3, plus or minus 30 %) from unrerun voxel geometry |
| C39 | untested | visibility and jog depend on the unrerun fit and images; numbers 26.82 / 9.03 mm appear in twist_choice |
| C40 | weakened | long-term UHMW allowable is `borrowed` from POM and unconservative per the claim; the 5.1x margin rests on no UHMW creep figure |
| C41 | upheld | recomputed von Mises 77.7 vs 77.5 MPa and bending-only 71.1 vs 71.5 MPa; allowable 226.7 |
| C42 | upheld | 32.9 / 0.077 = 427 deg/m; the limit is recalled and the claim treats it as open |
| C43 | untested | mill capability against adr-0022/0024 not checked |
| C44 | untested | detail.py not rerun |
| C45 | untested | detail.py not rerun |
| C46 | untested | preload search not rerun; the squeeze 2941 N appears in rerun lead_column output |
| C47 | untested | detail.py not rerun; the 10 MPa gate is round 2's [design, unsourced] |
| C48 | upheld | lead_column rerun: springs add at most 3.9 % standing, +30.4 % / +41.8 % at peak, which is why the +36 / +58 % ratios overstate standing |
| C49 | weakened | Ertalyte move rests on borrowed and recalled creep factors; ticket asked sourced limits |
| C50 | untested | an absence of a source cannot be checked here |
| C51 | untested | plate yield self-tagged unsourced; detail.py not rerun |
| C52 | untested | detail.py not rerun |
| C53 | untested | detail.py not rerun |
| C54 | untested | detail.py not rerun |
| C55 | weakened | G1 FAIL reproduces (bom.py rerun identical) but turns on a plus or minus 0.02 mm band the package calls a guess; passes at 0.05 mm |
| C56 | untested | tolerance budget rests on a guessed print tolerance; not rerun |
| C57 | upheld | bom.py rerun: 1169 parts, 162 kinds, 2.076 kg; unpriced as the claim says (ticket wanted prices where listed) |
| C58 | untested | BOM row content not checked |
| C59 | upheld | lead_column rerun reproduces ring reference 5.30 deg / 16.4 mm and standing squeeze 2941 N |
| C60 | upheld | lead_column rerun identical except 0.001 deg tie noise |
| C61 | upheld | lead_column rerun identical for reversal, nod and stiffness (differences only in tie labels) |
| C62 | upheld | lead_column rerun identical for pivot pressure per cup |
| C63 | upheld | rerun printed standing +3.9 %, peak +30.4 % / +41.8 % |
| C64 | upheld | 24.9 + 4.0 = 28.9, + 6.0 = 30.9; 14.3 + 13.1 = 27.4; rom.py identical |
| C65 | weakened | the 37 deg forward-back loss (26.7 %) sums White and Panjabi's mostly in vitro values; side bend and twist are in vivo |
| C66 | upheld | rom.py identical; 14 of 37 rows flagged; T9/10 (3.3 - 6)/6 = -45 % |
| C67 | upheld | the coverage gap (4.0 / 7.6 deg against 12.68 to 13.87 deg in the model) does not depend on the fetch-summary 7.65 deg; rom.py identical |
| C68 | untested | inherits unrerun inputs |
| C69 | untested | proxy refusal unverifiable here |
| C70 | untested | summary of tags, not recounted |
| C71 | upheld | Pearcy-Portek-Shepherd listed as absent in `inputs/literature/index.md` |
| C72 | upheld | lead_column rerun: gates fail as listed (G1, G2, G4, G5); all stay failing, so the narrower gate wording cannot flip a result |
| C73 | upheld | twist_choice identical; G4 as written FAIL (10.5 / 12.25 / 70 of 77 mm) and G5 null are reported as such; the reshaped-block pass is costed and left to Joe |
| C74 | upheld | promising_part_a.pass false in all three cases in rerun lead_column.json |
| C75 | upheld | claim says not met as written; twist_choice identical, with the 6 % bearing margin and the Joe acceptance stated |
| C76 | upheld | scope statement; consistent with what I found missing (report.md, levers.md entries, prices) |
| C77 | upheld | all reruns ran in a tree with no dg-006 directory, using only `package/r2/` |

Path: experiments/dg-007-spine-column-r3/reviews/review-2.md
