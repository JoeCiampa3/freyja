# Athena review 1: dg-007-spine-column-r3 at 48b63c66

Referee: Athena (Sonnet). Judged against the ticket text, not the package's restatement.

## What I could and could not check

- **Reruns are impossible in this scratch copy.** Every solver-bearing script (`rom.py`, `springs.py`, `spring_room.py`, `detail.py`, `spring_fit2/3.py`, `twist_design.py`, `twist_fit.py`, `bom.py`, `build_spring_model.py`; transitively `lead_column.py` through `springlib`/`spring_room`) imports round 2's `experiments/dg-006-spine-column-r2/package/scripts/` (`spinelib`, `springlib`). That tree is not in the export. Result: `tests/test_rom.py`, `test_bom.py`, `test_spring_model.py`, `test_lead_column.py::test_one_hold_rerun` and `test_twist_fit.py::test_rerun_chosen_point` error on import or missing file. Check 4 (rerun) is therefore not met for any solver claim; those claims are `untested`, not upheld. This is an environment limit, not a finding against the package, but a decision cannot rest on them from this review. The package's own statement "steps 1-9, 10a-14 run twice, no file changed" is Daedalus's, not verified here.
- What did run: `tests/test_claims.py` 884 passed (every number in the claims text equals the json value it cites; 0.8 s). This only shows text and json agree. `test_materials.py` 5 passed. I recomputed by hand from the json the arithmetic claims listed below.
- Meshes were present (`inputs/meshes`) but no mesh-based script can run without the round 2 import.

## Missing deliverables (ticket "The final product")

Not in the commit I was given: `package/spine-design-spec.md`, `package/comparison.md`, `report.md`. Present: `rom-table.md`, `bom.md`, `test-plan.md`, `spring-model.html` (sliders, overlay toggle code, self-referential check json), `twist-fit/` (axis derivation, views). The ticket calls the spec "the only source the Hephaestus 3D-model brief needs"; without it, and without the comparison, the product is incomplete as submitted. The memo and PR are outside the export and not judged. No `docs/levers.md` entries were added (C11 says so honestly; the ticket asks that new levers be added with number and source, and the package lists seven).

## Findings against the ticket

1. **"In-vivo" basis is partly in vitro (hits C2, C3, C13, C14, C65, C66).** The junction forward-back totals that set the in-vivo shares (T9/10 6 deg, T10/11 9, T11/12 12, T12/L1) come from White and Panjabi Table 2-3, which `rom_sources.json` itself describes as "representative, mostly in vitro, sources not given per value", yet `rom.json` and `rom-table.md` tag them `primary` and the package calls the basis "in vivo". The flexion/extension split (0.6/0.4) is `unsourced`. Pearcy-Portek-Shepherd (the lumbar split) is absent (C71 is right). The headline "the same hardware is twice as far from the human on the in-vivo basis" and "stop floor 6.62 deg at forward 75 deg lean exceeds 5.4" (C3) depend on these cadaver-weighted numbers, which are 45 to 68 % below round 2's. Direction of the conclusion (junction stops are tight) is plausible; its size is not established. The ticket's Promising test references "in-vivo share"; the package cannot show its table is that.
2. **G4 is redefined for the twist joint (C73, C75).** Ticket G4: "Inside the fitted vertebra outlines on the real outline (not diameters), the body, and under the skin over the spinous row." The package passes G4 on "skin >= 5 mm, not visible behind the spinous envelope, rib clearance >= 1 mm" and moves the departure from the bone outline (10.5 mm) and canal intrusion (12.25 mm) to "open items, reported not gated". Its own numbers: shaft inside vertebral bodies for 7 of 77 mm; 4 ribs re-rooted and cut (4698 mm3, plus/minus 30 %); spinous row jogs 26.8 mm at full twist. The ticket's lead wording was "running up into the rigid block, which becomes its housing". Joe's visibility test is satisfied in the package's reading, so this is a defensible call, but "Promising met" (C75) is stated more strongly than the gate as written supports.
3. **G5 bearing rating is not sourced (C34, C73, C75).** Ticket G5: "every ... bearing within its sourced rating". 6805-2RS C0 = 3.15 kN is `fetch-summary` (NSK product page; no maker PDF). Static factor 3150/1973 = 1.60 against 1.5, so a rating 6 % lower fails; the package's twist-fit README says so. The ticket explicitly asked for primary sources and said a fetch summary "counts only as fetch-summary". A G5 "pass" cannot be recorded on it.
4. **Sources.** Ticket: maker data as PDFs where the proxy allows. Package: proxy refused every maker host; 164 of 164 spring rows, bearing rows and 84 of 98 material properties are `fetch-summary` or unsourced. Spring fatigue life (G5) is "not shown". The BOM prices nothing (ticket: prices where listed) and uses SPIROL, HPC and NSK part numbers on fetch-summary only. These gaps are disclosed.
5. **Fair baseline for the springs.** The ticket's fallback is "memo 121's shape (5.4 deg) with stops setting limits". The package finds stops-only gives 14.0 deg / 37.2 mm (C6) because the ring does not fit, i.e. the ticket's fallback number is not reachable by the buildable hardware. That contradicts the ticket and is correctly reported as a finding. I could not rerun it.
6. **Material limits.** The package fixes its own `[design]` allowable (1 % strain at 10^4 h) and moves the cup to Ertalyte TX on a limit "borrowed from POM's creep factor and recalled" (C49); its own note says that factor is unconservative for UHMW. The anti-twist UHMW pad sees 34.8 MPa (C40); the allowable it was sized against is not shown to me and materials.md says UHMW fails creep as a cup (ratio 3.0). G1 for the column fails on a cup pocket tolerance of plus/minus 0.02 mm that detail.json calls "a guess" (C55); a failing gate on a guessed number is weak either way.
7. **Frozen items.** Lead joint family kept; no crowns or discs; T1-T9 rigid kept; no crossed rollers; stock bearings; nothing under `tools/`, sim or Harmonia touched in what I saw. Posterior-spring placement, count and lever layout, the twist level, the bearing arrangement and the 1.5 factor on twist are negotiable; each is costed in claims. Choice of T8/9 over T9/10 uses a `[design]` rib-clearance rule of 1 mm (T9/10 is 0.23 mm) and a reading of "above the bend-tendon anchors" that excludes T9/10 as the first moving level (C36); the ticket named T9/10 as a candidate to be scored, and it was.
8. **Circularity.** I found none in the spring and twist loads: twist loads were checked against the sim's `tj` rows over 216 cases to 0.0005 N m (C33), an independent check. The slider page is checked against the same Python solver it was ported from (C4), so it validates the port, not the physics; the package says so.

## Numbers I recomputed from the json

- C33: 29.31 / 17.03 = 1.72; 43.97 / 29.31 = 1.50. Right.
- C34: 3150 / 1973 = 1.597. Right (rating unsourced).
- C32 and C64: 33/30.9 = 1.068, 33/28.9 = 1.142; 24.9 + 4.0 = 28.9, 24.9 + 6.0 = 30.9. Right. Caveat: Fujimori (supine, pelvis belted) and Pearcy (standing, different subjects) are added, T1-S1 is not measured whole, and the design takes the high end.
- C42: 32.9 deg / 0.077 m = 427 deg/m. Right.
- C41: bending-only stress for a 25 x 16 mm tube at 90.8 N m is 71.1 MPa; the reported "von Mises" 71.5 MPa matches bending alone, while adding the 44.0 N m twist (about 17 MPa shear) would give about 78 MPa. Both are far below the 226.7 MPa allowed, so no decision moves, but the label is off.
- C12: 0.5 x 144 N/mm x (9.5 mm)^2 = 6.5 J at L4/5, matching 6.513 J. Right.
- C37, C39: 7.0 of 77 mm, 12.25 mm canal, 10.5 mm departure, 26.82 mm and 9.03 mm jog all appear in `twist_choice.json` `gates.open_items`.
- C66: 14 of 37 rows flagged; T9/10 (3.3 - 6)/6 = -45 %. Right.
- C72, C74: `lead_column.json` `cases.*.gates.promising_part_a.pass` is false for no_springs, stock_that_fits and the ring reference; failing items match the claim text.

## Verdicts

| claim | verdict | reason |
|---|---|---|
| C1 | untested | needs round 2's solver (absent in export); text matches json only |
| C2 | weakened | "in-vivo" junction fe totals come from White and Panjabi (mostly in vitro, unsourced flex/ext split), tagged primary |
| C3 | weakened | stop floor rests on the same in-vitro-weighted junction ranges; size of floor not established |
| C4 | untested | check runs the page solver against a port of the same Python; round 2 import missing, not rerun |
| C5 | untested | fit of stock units needs mesh and round 2 libs; not rerun; ratings fetch-summary |
| C6 | untested | solver result, not rerun; note it contradicts the ticket's 5.4 deg fallback and is reported as a finding |
| C7 | untested | friction sweep not rerun |
| C8 | untested | not rerun |
| C9 | untested | room limits need meshes and round 2 libs; not rerun |
| C10 | untested | hypothetical couple not rerun |
| C11 | upheld | none of the seven levers appears in `docs/levers.md` (grepped); claim of non-entry is true |
| C12 | upheld | 0.5 x 144 x 9.5^2 = 6.5 J matches 6.513 J |
| C13 | weakened | verdict on the in-vivo basis inherits the basis problem (finding 1); round 2-basis part not rerun |
| C14 | weakened | share error 0.55 and the redistribution comparison are on the in-vivo basis (finding 1) |
| C15 | untested | not rerun |
| C16 | untested | not rerun |
| C17 | untested | not rerun |
| C18 | untested | not rerun |
| C19 | untested | not rerun |
| C20 | untested | not rerun; catalogue rows fetch-summary |
| C21 | untested | geometry on meshes, not rerun |
| C22 | untested | geometry on meshes, not rerun |
| C23 | untested | not rerun |
| C24 | untested | not rerun |
| C25 | untested | not rerun |
| C26 | untested | not rerun; POM limit fetch-summary |
| C27 | untested | not rerun |
| C28 | untested | not rerun |
| C29 | weakened | leaf rejected against an unsourced 1.5 % strain limit and by cable failures at full-share sizing; no sizing between full-share and none tried |
| C30 | untested | not rerun |
| C31 | untested | axis derivation not rerun; package itself reports 17.2 mm method spread, so the axis is not pinned |
| C32 | upheld | 33/30.9 = 1.068 and 33/28.9 = 1.142; derivation caveats (mixed postures, high end) stated in the claim |
| C33 | upheld | 29.31/17.03 = 1.72; 43.97/29.31 = 1.50 from json |
| C34 | upheld | 3150/1973 = 1.597 as stated; claim tags the rating fetch-summary; see finding 3 for what it cannot support |
| C35 | upheld | claim says the ring rating is unpublished and rule unsourced; json has `moment_rating` null |
| C36 | weakened | T9/10 excluded by a [design] 1 mm rib rule and a wording reading; ranking metrics are the package's |
| C37 | upheld | 7.0 / 77 mm, 12.25 mm canal, 10.5 mm departure in `twist_choice.json` |
| C38 | untested | voxel cut volumes not rerun |
| C39 | upheld | 26.82 mm and 9.03 mm jog present in `gates.open_items.jog`; disclosed |
| C40 | weakened | 34.8 MPa on a UHMW pad with no shown allowable; own materials note says UHMW creeps; dome-key failure 335 MPa not rerun |
| C41 | weakened | stress labelled von Mises equals bending alone (71.1 recomputed); with 44 N m torque about 78 MPa; margin large so no decision moves |
| C42 | upheld | 32.9 deg over 0.077 m = 427 deg/m; limit is recalled and the claim treats it as open item |
| C43 | untested | mill capability against adr-0022/0024 not rerun |
| C44 | untested | geometry not rerun |
| C45 | untested | geometry not rerun |
| C46 | untested | preload search not rerun |
| C47 | untested | not rerun; all limits fetch-summary or [design] |
| C48 | untested | not rerun |
| C49 | weakened | cup move to Ertalyte TX rests on borrowed and recalled creep factors; ticket asked sourced limits |
| C50 | untested | absence of a source cannot be checked here; claim is self-limited |
| C51 | untested | plate yield is self-tagged unsourced; not rerun |
| C52 | untested | not rerun |
| C53 | untested | not rerun |
| C54 | untested | not rerun |
| C55 | weakened | G1 failure rests on a plus/minus 0.02 mm pocket tolerance detail.json calls a guess |
| C56 | untested | tolerance budget rests on a [guess] print tolerance; not rerun |
| C57 | weakened | BOM complete in count but nothing priced and every bought line fetch-summary; ticket asked prices where listed |
| C58 | untested | BOM row content not checked beyond json presence |
| C59 | untested | not rerun (needs round 2 libs) |
| C60 | untested | not rerun |
| C61 | untested | not rerun |
| C62 | untested | not rerun |
| C63 | untested | not rerun |
| C64 | upheld | 24.9+4.0 = 28.9 and 24.9+6.0 = 30.9 recomputed; mixed-posture caveat is in the claim |
| C65 | weakened | 37 deg fe (26.7 %) rigid-block loss is built on White and Panjabi mostly in vitro values tagged primary |
| C66 | upheld | 14 of 37 rows flagged and -45 % at T9/10 recomputed from `rom.json` |
| C67 | untested | walking coverage numbers not rerun; 7.65 deg is fetch-summary |
| C68 | untested | test-plan numbers inherit unrerun items |
| C69 | untested | tag counts not recounted; proxy refusal unverifiable here |
| C70 | untested | summary of tags; not independently checked |
| C71 | upheld | Pearcy-Portek-Shepherd absent per `inputs/literature/index.md`; the Pearcy-Tibrewal paper present is a different paper |
| C72 | upheld | gate lists match `lead_column.json` failing items; underlying values not rerun |
| C73 | weakened | G4 and G5 pass as worded only by narrowing G4 and accepting a fetch-summary rating (findings 2, 3) |
| C74 | upheld | `promising_part_a.pass` is false in all three cases in `lead_column.json` |
| C75 | weakened | "promising met" needs G4 as narrowed and a fetch-summary bearing rating with 6 % margin; G2 null |
| C76 | upheld | scope statement; consistent with the C15/C46/C59 history |

Path of this review: experiments/dg-007-spine-column-r3/reviews/review-1.md
