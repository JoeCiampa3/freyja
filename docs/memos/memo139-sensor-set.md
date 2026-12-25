STATE: base ebe0deb3bdbd | brief architecture sha256:1b95d98f2eda, ariadne sha256:80f142218342 | snapshot sha256:08f442c49af1 | tests not run | dirty yes

# Memo 139: which sensors Freyja v1 needs (Daedalus dg-010-sensor-set)

Branch `claude/project-thread-gw7nuv`, cloud. Daedalus on Fable, Athena on Sonnet, three review rounds. The STATE line was taken with
`fy state --no-run --no-build` before the final commit; no test was run because only `experiments/dg-010-sensor-set/` and this memo
changed (overnight rules: targeted checks only). Nothing here merges to main except through a Hephaestus integration brief.

## Decision summary

Freyja's walking controller runs today on perfect simulator state. This run asked what the real body must carry to supply that
state, and found a set that does it on paper for about 5,100 USD and 0.4 kg, with one sharp caveat about how tightly the controller
balances.

What it means for Freyja:
- Tilt sensors (IMUs) cannot tell the body where its weight is over its feet well enough. The answer has to come from the joint
  angles of the leg standing on the floor, so **the ankle encoder is the most important sensor on the body**.
- The recommended set: a precise ring encoder on every hip, knee, ankle and lower-spine joint; a cheap chip encoder on every other
  joint, locked ones included; two IMUs (pelvis and L1, as Joe fixed); four small load cells under each foot.
- No sensor set gives heading or place in the room, and none measures joint torque. The controller must live without both in v1.

| Number | Value | Compared with |
|---|---|---|
| Tilt accuracy needed to place the body by IMU alone | 0.10 deg | best IMU read: 0.5 deg moving (chosen part 0.8) |
| Body position error with the recommended encoders | 4.6 to 4.7 mm per axis, 6.1 to 6.3 mm as a radius | controller's margin: 5 mm |
| Same, with the ring encoders self-calibrated | 0.8 to 1.9 mm | 5 mm |
| Foot force error at lift-off | 7.1 N | limit 8.0 N; the controller's contact line is 32 N |
| Data bus load on a leg, classic CAN / CAN FD | 122 to 149 % / 45 % | limit 50 % |
| Set size | 49 sensors, 4 small boards, 0.40 kg, 0.11 l | largest share of a segment: feet 4.1 % |

Decisions for Joe:
1. **Take the draft record 0027 as the direction?** Recommended: yes as a direction (which joints get which class of sensor, CAN FD,
   load cells in the feet), not yet as final part numbers.
2. **The 5 mm balance margin is at the edge of what encoders can support.** Recommended: ask the controller thread what the walk loses
   at a 10 to 15 mm margin, and plan on self-calibrating the ring encoders either way.
3. **Give Harmonia the sensor rows now?** Recommended: yes; they are small and ready to copy in (`package/sensor-allowances.yaml`).

What would change the conclusion: a real sole that does not lie flat to about 0.1 deg; a chip encoder that cannot be calibrated once
assembled; a drive board without a second encoder input or CAN FD; a walk that needs measured joint torque.

How solid: the referee reran every script three times with identical numbers. The inputs are maker figures read through a
summarising fetch, not raw data sheets. The last round ended 13 upheld, 5 weakened, 3 refuted; the refuted ones were wrong sentences
(one a factor of ten), corrected afterwards and not refereed again.

![The recommended sensor set and what each option costs](memo139-assets/summary.png)

## Findings

1. **The body's position over its feet must come from the leg encoders, not an IMU.** 1.53 mm of centre of mass per 0.1 deg at the
   support ankle, 0.84 at the knee, 0.22 at the hip. An IMU would need 0.10 deg of tilt; the best read is 0.5 deg.
2. **The controller's 5 mm margin is at the edge.** With the ring encoder as installed the error is 4.55 to 4.72 mm per axis and
   6.05 to 6.28 mm as a radius. A sole 0.03 deg off flat, uncalibrated small encoders or uncompensated motor-encoder ripple each
   break it. Self-calibrated rings give 0.8 to 1.9 mm.
3. **Load cells in the feet do the contact job; motor current cannot be shown to.** 7.1 N at lift-off against an 8 N limit; the
   32 N contact line is 1 N m at a leg joint, inside friction.
4. **Classic CAN is out; CAN FD on five buses works** (45 % on a leg). The computer's two CAN ports are not enough.
5. **Locked joints need sensing to about a degree** (0.13 mm per 0.1 deg at the thoracic joint), and have no drive to read a sensor,
   so they need small reader boards.
6. **As the scorer was written, no set passes**: time and delivered torque have no sourced error figure. The recommended set passes
   on the other seven quantities, per axis.
7. **Not buyable today as drawn:** the chip encoder on a board, the converter and reader boards (to be made), the IMU's carrier, and
   the right version of the load cell (not confirmed). Buyable with stock: the ring encoder, the IMU module, the I2C load cell.

## Tolerances chosen, and why

All set in `proposal.md` before any result, none changed after: foot force 8.0 N one sigma (a quarter of the controller's 31.85 N
contact line); centre of mass 5 mm at three sigma (the controller's own margin); capture point 15 mm at three sigma (the controller's
contact inset); joint angle bound 0.25 deg (a quarter of the gates' 1.0 deg overshoot rule); bus load 50 %. A maker's accuracy bound
is read as a uniform error (bound / sqrt 3); the stricter readings are reported beside it. The position check is read per axis, a
choice made during the run and stated as such.

## Where everything is

`experiments/dg-010-sensor-set/report.md` (results, costs, my mistakes, the referee's final table), `package/0027-sensor-set.md`,
`package/sensor-list.md`, `package/sensor-allowances.yaml`, `package/claims.md`, `reviews/review-1.md` to `review-3.md`.

## Questions for Joe

1. Take record 0027 as the direction? Recommended: yes, as a direction.
2. May the controller thread test a 10 to 15 mm balance margin? Recommended: yes.
3. Copy the sensor rows into Harmonia now? Recommended: yes.
4. Should a later run cover the head's cameras and microphones? Recommended: with the cognitive suite's records.
5. A small bench buy, one of each sensor (about 300 USD)? Recommended: yes, before the foot and ankle are designed.

## My mistakes

Listed in full in `report.md`. The ones that matter: I did not run my own scorer as written in round 1; I repeated the "sensor with
nothing to read it" mistake on the locked joints; one number in the draft record was ten times too high until round 3; and the
corrections made after the last round have not been refereed.
