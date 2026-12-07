STATE: base 9ed71e31d317 | brief architecture sha256:e5018ff61b80, ariadne sha256:80f142218342 | snapshot sha256:830c0525744a | tests 3311/3416 | dirty yes

**About this line.** Dirty: this memo, untracked when `fy state` ran, and `docs/STATE.md`. Tests: `fy state` ran 29 files and reused 162 (3311 passed, 6 failed, 99 skipped of 3416). The 6 failures are `tests/test_envelope_product_hashes.py` (memo 92's T6): its gates rule recomputes `arm_bodies.json` and `trunk_bodies.json`'s inputs as 03883b89ae43 on Linux against the recorded 5082ffd500dc from Windows, and it fails the same way on main 4822fad. `fy test --all` was not run: no brief asked and no TRACE HOLE was reported.

# Memo 94b: the preloaded Bowden pair, mapped exactly (memo 94 decision 2)

Second memo on the actuator map branch (CLAUDE.md rule 6: the same number, next letter). Joe ruled on memo 94 on 2026-12-07: decisions 1 and 2 approved, 3 open (it depends on architecture that is still undecided; Joe expects remote cable drive to be worth its added complexity), 4 yes. Decision 2's approved option was the one-element follow-up: give `bowden` an optional preload and map the closed loop exactly instead of carrying the bound. Run in the Linux cloud while Joe restructures his drives.

## Decision summary

**The roll Bowden now carries both strands of its preloaded loop, and the map includes the friction memo 94 could only bound.** The roll port's torque goes up wherever the load is light; the peak, set by the loaded stroke, does not change, because at that sample one strand of the loop goes slack and the single-strand map already held. One new finding: the roll loop's preload rule, counting the joint capstan's efficiency, needs 279.4 N, not 265.4 N. At the approved 270 N, 67 of 18 988 recurring samples run with one strand slack.

| Number | Now | memo 94 |
|---|---|---|
| Roll port torque, loaded, nominal μ 0.10 | −15.08 to **+6.87** N·m | −15.08 to +4.68 N·m |
| Roll port torque, loaded, bound μ 0.20 | −20.20 to **+10.84** N·m | −20.20 to +6.27 N·m |
| Roll port torque, unloaded, nominal / bound | −13.23 to +7.23 / −18.01 to +11.24 N·m | −12.84 to +5.14 / −17.21 to +6.88 N·m |
| Preload friction at the roll drum, worst sample | 3.227 N·m (μ 0.10), 6.732 N·m (μ 0.20) | bound 3.227 / 6.732 N·m: reached, at zero load |
| Roll loop preload needed, after η_cap 0.95 | **279.4 N**; 67 slack samples at 270 N | 265.4 N (the cable pair's check, without η_cap) |
| Pitch | unchanged (no preload) | |

Decisions for you:
1. **Roll preload (new finding 1).** Recommend raising the roll preload from 270 N to 280 N, the next 10 N above 279.4 N, by the same rounding rule you approved. Every recurring sample then keeps both strands taut. It costs 2 ΔP r_drum sinh(μΣθ), 0.12 N·m (μ 0.10) or 0.25 N·m (μ 0.20) more at the drum, and 10 N more on the taut side (545 N against 2733 N allowed). The alternative is to keep 270 N and accept that the loop goes slack for 67 samples at the peak of the loaded stroke. The map is exact either way. I have not changed the value you approved.
2. **Pitch (memo 94 decision 3) stays open.** If pitch turns out to be a closed loop, it needs a `cable_pair` and a `preload` on `pitch_bowden`, and the map handles it with no new code.

What would change this: a sourced conduit μ above 0.20, or the bench showing that the strands of a preloaded loop do not each follow the capstan equation. The model treats both strands through one conduit bend sum Σθ.

## Findings

1. **The cable pair's preload check ignores the capstan's efficiency; the loop's own check does not.** `cable_pair` gives the tensions as P ± τ/(2 r_cap) (adr-0035 D5), and its check needs 265.42 N. The Bowden applies η_cap at the joint capstan by the power quadrant (adr-0009 D2(c)), exactly as memo 86's screen does, so the strand difference entering the conduit is F = τ/(r_cap η_cap) where the actuator drives. The loop stays taut while |F|/2 ≤ P, which needs max |F|/2 = **279.389 N** over the recurring samples. At 270 N, **67 of 18 988** samples (all in `loaded`, none in `unloaded`) have one strand slack. On those samples the Bowden maps the single strand, which is exact for a slack loop. It is continuous with the taut form at the boundary: r_drum (F cosh s + 2P sinh s) = r_drum F e^s at P = F/2. So the peaks barely move with P. The two checks disagree because they put η_cap in different places. Joe approved 270 N against the 265.4 N figure, so I report this and have not changed the value. The map reports it at `checks/preload_loop/roll_bowden` (`pass: false`, `required_N` 279.389225, `slack_samples` 67). `checks/preload/roll_pair` still passes, with a least margin of 4.58 N.
2. **The preload's friction sits on the light-load samples, not on the peak.** At the most negative roll torque (−20.20 N·m, bound) the loop is slack, so the port's negative extreme is unchanged. The positive extreme, on the light-load side, rises by 2.19 N·m (nominal) and 4.57 N·m (bound). In the unloaded case the loop stays taut everywhere, and both extremes grow (−17.21 to −18.01 N·m at the bound). The per-sample preload friction (`extras/roll_bowden/preload_friction_Nm`) peaks at exactly memo 94's bound, 3.227 / 6.732 N·m, reached where the joint torque is zero.
3. **Where friction can reverse the port torque.** On a driven sample the actuator's torque is r_drum (F cosh s − 2P sinh s), which changes sign once friction outweighs the load: the joint backdrives, but the actuator must still push. memo 94's G7 check compared |bound| with |nominal| per quadrant, and that comparison fails there through no fault of the map. G7 now compares the signed torque along the motion, σ (τ_bound − τ_nominal) ≥ 0. Without a preload this is the same test as before (the pitch numbers are unchanged). With one, it holds wherever the loop is taut, because d/ds [−|x| cosh s + 2P r_drum sinh s] ≥ 0 when |x| ≤ 2P r_drum, which is the taut condition. Order violation: 0.0 on both Bowdens in both cases.
4. **A static hold (ω = 0) carries the friction against the load.** At ω = 0 the sense of motion is undefined. I take the D2(c) convention that a hold counts as driving, so σ = sign τ, and the friction adds. That is the larger demand. A real hold can be helped by stiction instead.

## What changed

- `tools/drives/cable.py`: `bowden` takes an optional `preload` (N). The taut closed form is r_drum (F cosh s + σ 2P sinh s), with s = μΣθ. A slack loop falls back to the single-strand map. The element adds:
  - `preload_friction_Nm`, a per-sample extra;
  - `sense`, the sense of motion that friction opposes;
  - `strand_tensions` and `expected_power`, the strand-by-strand chain that G1 checks the map against;
  - `preload_loop/<id>`, a map check;
  - G7 in signed form;
  - `summary_extra` (`preload_N`, and a note that `eta_range` is the single strand's).
- `tools/drives/elements.py`: elements now have `optional` parameters. `tools/drives/drivefile.py` accepts them.
- `tools/drives/mapper.py`: `residual` uses an element's `expected_power` when it has one.
- `CONVENTIONS.md` section 8 (the Drive file and Drive map shapes): "exactly the parameters the type reads" now names optional parameters, and `power_balance` names the strand-chain route. Joe owns the file; I edited it in the same commit as the change (rule 7).
- `drives/jnt.shoulder.yaml`:
  - `roll_bowden.preload` addresses `roll_pair`'s preload in the same file (`#/actuators/1/chain/0/params/preload/value`), so the two cannot drift apart;
  - `roll_bowden`'s `omits` entry is gone, now that the friction is mapped;
  - the header, the preload source and `recurrence_source` record rulings 1 and 4;
  - pitch's `omits` records that ruling 3 is open.
- `data/drives/jnt.shoulder.json` was regenerated by `fy drive map jnt.shoulder`: 188 trials in 2 cases, power balance worst 4.61e-13 (unloaded/52/roll_bowden/nominal).

## Tests (tests/test_drives_cable.py, 9 added; 25 passed, 1 skipped)

- **Independent route.** The closed form is checked against an RK4 integration of each strand's dT/dφ = ±μT along the conduit (4000 steps, my tolerance 1e-11 relative). The fixture holds both taut and slack samples (preload 150 N against a fixture |F|/2 of up to 259 N). The test passes at both μ.
- **P = 0** gives exactly the single-strand map, array for array.
- **Preload friction** equals the difference from the single-strand map within 1e-12 N·m, stays within 2P r_drum sinh s, and reaches that bound at zero joint torque.
- **G1** by the mapper's rule, through `expected_power`, is within 1e-9 at both μ. **G9:** a sign flip and a transposed ratio each give a residual above 1e-3.
- **G7, signed:** the check holds on every fixture sample, and `map_checks` reports an order violation of 0.0.
- **Drive file:** `preload` is accepted as an optional `bowden` parameter in N, and kN is refused by name.
- **The loop's own D5(a):** slack count, required preload and recurring-only selection.

Tolerances I chose: RK4_REL 1e-11 (RK4 at 4000 steps over μΣθ ≤ 0.59, about 100× double precision, not tuned) and the 1e-12 N·m identity checks (the same arithmetic by two routes).

## My mistakes

- Memo 94 sized the preload with the cable pair's τ/(2r) and did not cross-check it against the Bowden's own η_cap placement. Mapping the loop exactly is what exposed it (finding 1).
- My first version of the drive-file test passed typed values without a `source`. I fixed the test, not the code.

## Questions for Joe

1. Raise the roll preload to 280 N (recommended) or keep 270 N with 67 slack samples?
2. Pitch's closed loop: still yours, once the architecture settles.

## Ruling (Joe, 2026-12-07): roll preload raised to 280 N

Joe chose 280 N on decision 1. `drives/jnt.shoulder.yaml` carries 280 N, sourced to `checks/preload_loop/roll_bowden/required_N` (279.389 N), and the map is regenerated. `preload_loop/roll_bowden` now passes, with 0 of 18 988 samples slack. `preload/roll_pair` has a least margin of 14.58 N and a taut side of 545.42 N. Power balance worst is 4.09e-14. New test: `tests/test_drives_shoulder.py::test_g6_the_roll_loop_stays_taut_through_the_conduit_after_eta_cap`.

The roll port torque at 280 N, as nominal μ 0.10 / bound μ 0.20 ranges, replaces the 270 N figures in the decision summary above:

| Case | Nominal (μ 0.10) | Bound (μ 0.20) |
|---|---|---|
| Loaded | −15.09 to +6.99 N·m | −20.22 to +11.09 N·m |
| Unloaded | −13.35 to +7.35 N·m | −18.26 to +11.49 N·m |

The loaded peak moved by only 0.01 to 0.02 N·m. The loop is now taut at the peak, and at the slack boundary the taut form equals the single-strand form.
