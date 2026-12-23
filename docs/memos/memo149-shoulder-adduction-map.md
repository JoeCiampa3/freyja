# Memo 149: how shoulder adduction is treated

STATE: base d6c55d4fbdd6 | brief architecture sha256:1b95d98f2eda, ariadne sha256:97e5b717332b | snapshot sha256:08f442c49af1 | tests 4809/4889 | dirty no

## Decision summary

- **What this is.** Shoulder adduction was a 0 placeholder. This memo proposes one number for the sheet and puts a map in the repo that says how far the arm can cross the body at each flexion angle. Research goal dg-014 produced it, a referee checked it in three rounds, and this branch puts it where the model's tools read it. Nothing in the sheet, the template or the model changed.
- **The sheet number is 47.1 degrees.** It is how far women bring a horizontal arm across the body (Moromizato 2016: 137.1, less 90). The Japanese standard's reference value gives 45.0. Today's value is 0.
- **Freyja's own body stops the arm long before that.** With hard skin the straight arm first touches the chest at 0 degrees hanging, 13.6 at 90 degrees of flexion and 28.1 at best (arm at 135). It never reaches 47.1.
- **So the limit is a map, not a number.** Below the "free line" nothing touches. Between it and the "hard line" the upper arm is pressed into the chest. Past the hard line the forearm is in the body or the joint is past its end. The picture below is the map.
- **Daily cross-body reaches sit in the pressing zone.** Touching the other shoulder needs the arm's skin 25 mm inside the chest's (11 mm if far more of the arm's top is cut back). That is a requirement on the shoulder and chest shells, not on the joint.
- **The table that carries the map** has 25 rows and is within 0.8 and 1.4 degrees of the computed lines (gate 2.0), except one 2.5 degree wide step where it reads up to 17.6 degrees low, on the safe side.
- **The model does not stop the arm at the chest at all.** MuJoCo never collides the upper arm with the thorax. The joint's box is the only stop, so a new advisory check now holds the standing runs to the map.

Decisions for you:

1. **Accept record 0043 and type 47.1 in the sheet?** I recommend yes, after you read the row on the paper's own page. The steps are under "The sheet edit".
2. **The range sweep.** Once 47.1 is in, `rom_sweep` moves the hanging arm 46.6 degrees inward, 97 mm into the chest. I recommend leaving it: it is a contact-off range test, and its torque there (4.7 N m) stays under today's worst case (6.45 N m). The new check names that leg. The other option is to cap the sweep at the map, which means changing `check.sim.rom_reachable`. The research ticket I wrote called an arm through the body a disproof, so this recommendation goes against my own ticket and the referee said so.
3. **Use the free line as the limit for commanded arm poses in v1?** I recommend yes, with the pressing zone carried as a shell requirement for when the shoulder is designed.

What would change this: the paper's row reading differently on its page; a shoulder cap that takes much more than the top 95 mm of the upper arm (every upper-arm number moves with that); or a v1 that commands bent, rotated arm poses, which this map does not cover.

## The map

![How far the arm can adduct at each flexion angle](memo149-assets/adduction_map.png)

![What the poses look like](memo149-assets/poses.png)

The second picture is from the research run's first, coarser grid. It is there to show the poses, not for its numbers.

## Findings

1. **The joint's own end is 47.1 degrees, measured at 90 degrees of flexion only.** Moromizato et al. 2016, J Physiol Anthropol 35:23, Table 1, women: horizontal flexion 137.1 (SD 9.2, n = 36). The same table's rotation rows are the ones already in the sheet. Men: 40.7. Standard reference: 45.0. Carrying 47.1 to every other flexion angle is a design choice; which way it errs is unknown.
2. **The paper's row was not read on its page.** It was read twice through a tool that extracts text, with the same numbers both times. The paper's hosts are barred from the cloud machine. The paper does not state the starting position; "less 90" is the Japanese standard's definition. The repo's own sheet spec calls the paper's protocol passive.
3. **The free line.** 13.6 degrees at full extension (-57.3), 0.0 hanging, a dip to -1.5 at 17.5 of flexion, 13.6 at 90, 28.1 at 135, 17.2 overhead. The upper arm on the chest sets it up to 145 of flexion, the forearm on the head above that. It is converged: halving the angle steps moves it 0.05 degrees, halving the skin spacing 0.38 (gate 1.0). The referee's reruns were byte-identical.
4. **The free line depends on one choice: how much of the arm's top belongs to the joint.** Near the shoulder the arm and chest overlap by construction, so the top of the upper arm is left out of the contact test. A rule on the hanging arm puts that at 95 mm below the joint centre. At 90 degrees of flexion the line is 13.6 for 95 mm, 22.8 for 120, 30.5 for 145 and 47.0 for 195. The rule is sharp: the next 5 mm is clear by 0.04 mm.
5. **The hard line.** The joint's 47.1 binds behind the body and from 65 to 125 of flexion. Between, the forearm meets the pelvis, thigh, belly and chest (0.9 hanging, 17.8 at 30, 45.3 at 60). Above 127.5 the forearm meets the head. It has two real steps, where a new part of the body comes into the forearm's path.
6. **Four daily tasks are past the free line.** Other shoulder 25.3 mm deep, other ear 12.0, perineal care 16.4, deodorant 9.6 (Sheikhzadeh 2008; Gates 2016). With 145 mm left out, two become free. With 195 mm, three do and the other shoulder still needs 10.8 mm.
7. **For adr-0025, reported, nothing changed.** 92 of the 109 points on the required set's cross-body edge are past the free line, up to 17 mm deep (46 points and 8 mm with 145 mm left out). The gimbal's lower singular direction is 72.8 mm inside the body and 34.7 degrees from the nearest free pose, against 25.98 over the required set; with 195 mm left out that becomes 22.9, which is inside.
8. **The model never collides the upper arm with the thorax.** They are parent and child, and MuJoCo skips that pair. Its primitive shapes do stop the forearm, between 11 degrees early and 49 degrees late.
9. **A stop read from the table at each step works.** In a trial it followed the free line within 0.7 degrees with no template change. Fixed tendons cannot, because the allowed region is not convex. Neither is in this branch; the record defers the stop to the first task that commands combined shoulder poses.
10. **The map is for a straight arm at zero rotation.** Rotating a straight arm moves the limit between 2.1 degrees below and 7.1 above. Bending the elbow at zero rotation changes nothing from 0 to 120 of flexion. A bent and rotated arm is not covered: with the elbow at 157 and 67 degrees of inward rotation the limit at 90 of flexion is -39.6 against 13.6.
11. **The mesh hand's thumb is 23.7 mm inside the thigh at the zero pose.** The hand is left out of the map's arm for that reason. With the hand counted the line is up to 4.1 degrees lower, only between -10 and 2.5 of flexion.

## The sheet edit (yours; I did not make it)

Read the row first: Moromizato 2016, Table 1, "Shoulder horizontal flexion", Female mean and SD. It should read 137.1 and 9.2.

| where | now | new |
|---|---|---|
| 'Joint ROM', shoulder adduction row, plane | (as it is) | Transverse (at 90 deg flexion) |
| same row, ceiling | 0 | 47.1 |
| same row, functional | (empty or 0) | 8 to 17 (at 52 to 62 deg flexion) |
| same row, FINAL | 0 | 47.1 |
| same row, source | (the note on E21) | Moromizato 2016 Table 1, women, horizontal flexion 137.1 (SD 9.2, n 36) less 90; decision 0043 |
| 'MuJoCo Reference'!G88 (snapshot key `shoulder_adduction`) | 0 | 47.1, if it does not already follow the row above |

I do not know whether G88 is a formula or a typed value.

What happens when you build after that, as far as I checked without doing it:

- `shoulder_aa` runs from -182.7 to 47.1. The map file stays current: a test shows the adduction range is not among the values the map reads from the model.
- `tests/test_scenarios.py::test_no_joint_ends_near_a_limit` expects the standing shoulder on its stop (`limit_hit_fraction` 1.0). It will fail and its shoulder clause should go. That is the point of the change.
- `rom_sweep`'s adduction leg goes to 46.6 degrees. `sim/runs/ENVELOPE.md`'s range column changes; its worst torque should not (static 4.72 N m at that end against 6.45). `check.sim.rom_reachable` still passes. The new check passes and names the leg.
- The CAD workbench parameter `rom_sh_add` follows the snapshot, and the thread regenerates (`jnt.shoulder` reads the key).
- `data/shoulder/inputs/axis_search.yaml` S2 says "from memory ... until decision 0043 exists". Once the record is accepted its source becomes plane 137.1 at 90 of elevation. I left it alone because the record is only proposed.

I did not run the repo with 47.1 in the snapshot. There may be other tests that pin today's 0.

## What is in the repo now

| file | what it is |
|---|---|
| `decisions/0043-shoulder-adduction.md` | the record, status proposed |
| `data/shoulder/inputs/adduction_map.yaml` | authored inputs, each with its source |
| `analysis/shoulder_adduction_map.py` | writes the map from the inputs, the model and the envelope cache (about 7 minutes on 4 CPUs) |
| `data/shoulder/adduction_map.json`, `.png` | the map: 93 flexion angles, the 25-row table, the tasks, the adr-0025 numbers |
| `sim/scripts/shoulder_limits.py` | the reader: `free_limit(flexion)`, `hard_limit(flexion)`, `zone(flexion, adduction)`, `free_margin(...)`. It needs only the JSON |
| `checks/sim_checks.py` | `check.sim.shoulder_adduction_map`, advisory |
| `experiments/dg-014-shoulder-adduction-map/` | the research: ticket, claims, scripts, three reviews, report |
| `CONVENTIONS.md` section 2 | the two layout rows that list the new files (rule 7: edited in the same commit; no schema or rule changed) |

The check reads the newest `stand_static` and `hold_pose` runs for the current model. It takes each arm's largest adduction against the smallest free line over the flexion that arm used. Today both arms hang at 0 and the table's free line there is 0.23, so the margin is 0.23 degrees and it passes.

`rom_sweep`, `check.sim.rom_reachable`, the template and the pre-processor are untouched. No existing check was loosened.

## Tolerances chosen and why

- **Contact tolerance 0 mm**, hard skin on hard skin. Stated in the ticket before the map was computed. With 5 mm of clearance the line at 90 of flexion is 10.5; with 10 mm of give, 19.7.
- **Keep-out 95 mm**, by a rule that reads the hanging arm only. I did not move it when the dip below zero appeared; that would have been tuning. Finding 4 carries what it costs.
- **Table gate 2.0 degrees**, from the ticket. The row-picking rule stops at three quarters of it, and a change over 6 degrees between neighbouring angles counts as a step, not a slope. Both of those are my choices.
- **Check tolerance 2.0 degrees.** It is the table's gate, written before the map existed. Say it plainly: it is also larger than the free line's 1.5 degree dip between 2.5 and 32.5 of flexion, so a straight arm at 0 adduction there is not flagged. With a tolerance of 0 it would be. I first justified 2.0 with an argument made after the map (voxel size plus table error). The referee caught it and I withdrew that argument.

## What the referee did

Athena (Sonnet) ran three rounds: 8 upheld, 11 weakened, 2 refuted; then 14, 7, 0; then 16, 4, 1. Her findings that changed the result:

- Round 1: the model does not collide the upper arm with the thorax (I had claimed its contact line). The "box plus map" option does nothing by itself to `rom_sweep`.
- Round 2: three conclusions leaned on the keep-out and one reverses at 195 mm. The check's tolerance looked tuned.
- Round 3: my wording of the bent-arm numbers overstated the data (refuted). A reference value I had used to say "47.1 is on the low side at low flexion" puts the arm 101 mm inside the chest, so it supports nothing.

Two of the ticket's own gates are not met as written: the source was not read on its page, and the table is off inside one step.

## Questions I answered myself during the run

- Is the hand part of the reference arm? No (finding 11).
- Which grid is the reference? 2 mm skin spacing, 2.5 degrees of flexion. 4 mm fails convergence.
- Is the upper-arm contact a hard limit? No. That is why there are two lines.
- Is the joint's end a constant over flexion? Yes, for lack of any source for its shape.
- Move the keep-out because of the dip? No.
- Cap `rom_sweep`? No, because it would fail an existing check. It is decision 2.
- Ask you to open the paper's hosts for the cloud machine? No. Two reads agree and you will see the page.
- Update `axis_search.yaml` S2 now? No, not while the record is proposed.

## My mistakes

- I claimed the model's own contact stops the arm, without checking that the upper arm and thorax can collide at all.
- I claimed the box-plus-map option passed both of my own disproof tests. It did not pass the second.
- I quoted convergence for the wrong arm in round 1, and tabulated the bent-arm numbers from a grid that had failed convergence.
- I wrote two sentences about the bent arm that my own data contradicts, and two wrong elbow numbers (5.6 for 6.1; 2.4 where a finer elbow grid gives 4.1).
- I used the standard's 75 degree value without posing it.
- I first computed the sweep's torque with contacts on and got 173 N m. The runner has contacts off; it is 4.72.
- The first status file said phase 2 took 75 minutes. By commit times it took 33. The referee rounds took 105, 30 and 70 minutes, so the run went 36 minutes over the ticket's 240.
- A script that rewrote the claims stopped on an assertion before saving, and I lost a few minutes finding that nothing had been written.
- The research picture gives the model's two angles only. The ticket also asked for plane and elevation.

## Tests

- Tests first: the reader's 9 tests, the check's 14 and the generator's 14 were each seen failing before their code existed.
- `fy test`, a full run in the cloud (250 of 255 files had no record to reuse; 2 at a time; 5819.6 s): 4781 passed, 4 failed, 86 skipped, 7 expected failures. Two of the four are the known top-bar width tests that fail only on the cloud's fonts. The other two were the app's library tests, which list the tracked decision records while 0043 was still untracked.
- `fy test` again with the files staged: 610 passed, 2 failed, 2 skipped in 37 files; 4319 tests in 223 files reused. The 2 are the same top-bar width tests.
- The research goal's own 18 tests pass. They are not part of `fy test` (charter).
- `CLAUDE.md` gains the new cloud timing (5819.6 s with 2 workers), as its own rule asks when a memo measures one.
- Not run: the repo with 47.1 in the snapshot; the generator on Windows (its sweep uses `tools/parallel`, which the repo already uses there).
